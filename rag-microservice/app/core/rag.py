import os
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from git import Repo
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.document_loaders import CSVLoader, Docx2txtLoader, TextLoader
from langchain_core.documents import Document
from langchain_groq import ChatGroq
from langchain_classic.chains import RetrievalQA
from langchain_text_splitters import Language, RecursiveCharacterTextSplitter
from app.db.vector_store import get_user_filter, get_vector_store
from dotenv import load_dotenv

load_dotenv()


def process_document(file_path: str, user_id: str, original_filename: str) -> int:
    """Loads a supported document and stores its chunks in the owner's namespace."""
    extension = os.path.splitext(original_filename)[1].lower()
    loaders = {
        ".pdf": PyPDFLoader,
        ".txt": lambda path: TextLoader(path, encoding="utf-8-sig"),
        ".docx": Docx2txtLoader,
        ".csv": lambda path: CSVLoader(path, encoding="utf-8-sig"),
    }
    loader_factory = loaders.get(extension)
    if loader_factory is None:
        raise ValueError(f"Unsupported file format: {extension}")

    loader = loader_factory(file_path)
    documents = loader.load()
    for document in documents:
        document.metadata["source"] = original_filename

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len,
    )
    chunks = text_splitter.split_documents(documents)
    if not chunks:
        raise ValueError("The uploaded document does not contain any text to index.")
    for chunk in chunks:
        chunk.metadata["user_id"] = user_id

    vector_store = get_vector_store(user_id)
    vector_store.add_documents(chunks)
    return len(chunks)


def process_github_repo(repo_url: str, user_id: str | int) -> int:
    """Clone a GitHub repository and index supported source files for its owner."""
    normalized_repo_url = repo_url.strip()
    parsed_url = urlsplit(normalized_repo_url)
    repository_parts = parsed_url.path.strip("/").removesuffix(".git").split("/")
    if (
        parsed_url.scheme != "https"
        or parsed_url.hostname != "github.com"
        or parsed_url.username is not None
        or parsed_url.password is not None
        or parsed_url.query
        or parsed_url.fragment
        or len(repository_parts) != 2
        or any(part in {"", ".", ".."} for part in repository_parts)
    ):
        raise ValueError("repo_url must be an HTTPS URL for a GitHub repository.")

    supported_languages = {
        ".py": ("python", Language.PYTHON),
        ".js": ("javascript", Language.JS),
        ".jsx": ("javascript", Language.JS),
        ".ts": ("typescript", Language.TS),
        ".tsx": ("typescript", Language.TS),
        ".md": ("markdown", Language.MARKDOWN),
        ".html": ("html", Language.HTML),
        ".css": ("css", None),
    }
    ignored_directories = {".git", "node_modules", "venv", ".venv", "dist", "build"}
    owner_id = str(user_id)

    with tempfile.TemporaryDirectory(prefix="rag_repo_") as temporary_directory:
        repository_directory = Path(temporary_directory) / "repository"
        Repo.clone_from(normalized_repo_url, str(repository_directory), depth=1)

        chunks = []
        for root, directories, filenames in os.walk(repository_directory):
            directories[:] = [
                directory
                for directory in directories
                if directory.lower() not in ignored_directories
            ]
            for filename in filenames:
                extension = Path(filename).suffix.lower()
                language_info = supported_languages.get(extension)
                if language_info is None:
                    continue

                source_path = Path(root) / filename
                if source_path.is_symlink():
                    continue
                relative_path = source_path.relative_to(repository_directory).as_posix()
                content = source_path.read_text(encoding="utf-8", errors="replace")
                if not content.strip():
                    continue

                language_name, splitter_language = language_info
                if splitter_language is None:
                    splitter = RecursiveCharacterTextSplitter(
                        chunk_size=1000,
                        chunk_overlap=200,
                        length_function=len,
                    )
                else:
                    splitter = RecursiveCharacterTextSplitter.from_language(
                        splitter_language,
                        chunk_size=1000,
                        chunk_overlap=200,
                        length_function=len,
                    )

                document = Document(
                    page_content=content,
                    metadata={
                        "user_id": owner_id,
                        "file_path": relative_path,
                        "language": language_name,
                        "source": relative_path,
                    },
                )
                chunks.extend(splitter.split_documents([document]))

        if not chunks:
            raise ValueError("The repository contains no supported source files to index.")

        get_vector_store(owner_id).add_documents(chunks)
        return len(chunks)


def get_answer(question: str, user_id: str) -> dict[str, object]:
    """Retrieves relevant chunks from one owner's namespace and generates an answer."""
    vector_store = get_vector_store(user_id)

    llm = ChatGroq(
        temperature=0,
        groq_api_key=os.getenv("GROQ_API_KEY"),
        model="openai/gpt-oss-120b",
    )

    qa_chain = RetrievalQA.from_chain_type(
        llm=llm,
        chain_type="stuff",
        retriever=vector_store.as_retriever(
            search_kwargs={"k": 3, "filter": get_user_filter(user_id)}
        ),
        return_source_documents=True,
    )
    result = qa_chain.invoke({"query": question})

    sources = []
    for doc in result["source_documents"]:
        file_path = doc.metadata.get("file_path")
        if isinstance(file_path, str) and file_path:
            citation = file_path
        else:
            source = doc.metadata.get("source", "Unknown")
            citation = os.path.basename(source)
        page = doc.metadata.get("page")
        if isinstance(page, int):
            citation = f"{citation} (Page {page + 1})"
        sources.append(citation)

    return {
        "answer": result["result"],
        "sources": list(dict.fromkeys(sources)),
    }