import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from langchain_core.documents import Document
from app.core import rag


class DocumentIngestionTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.vector_store = Mock()
        self.vector_store_patch = patch(
            "app.core.rag.get_vector_store", return_value=self.vector_store
        )
        self.vector_store_patch.start()

    def tearDown(self):
        self.vector_store_patch.stop()
        self.temporary_directory.cleanup()

    def test_txt_and_csv_are_chunked_and_tagged_with_owner(self):
        cases = (
            (".txt", "notes.txt", "Personal notes for indexing."),
            (".csv", "rows.csv", "name,value\nAda,analytical engine\n"),
        )
        for extension, filename, content in cases:
            with self.subTest(filename=filename):
                path = Path(self.temporary_directory.name) / f"upload{extension}"
                path.write_text(content, encoding="utf-8")
                count = rag.process_document(str(path), "user-123", filename)
                self.assertGreater(count, 0)
                chunks = self.vector_store.add_documents.call_args.args[0]
                self.assertTrue(chunks)
                self.assertTrue(all(chunk.metadata["user_id"] == "user-123" for chunk in chunks))
                self.assertTrue(all(chunk.metadata["source"] == filename for chunk in chunks))
        self.assertEqual(self.vector_store.add_documents.call_count, 2)

    def test_docx_loader_is_supported_and_empty_documents_are_rejected(self):
        path = Path(self.temporary_directory.name) / "upload.docx"
        path.write_bytes(b"test")
        loader = Mock()
        loader.load.return_value = [Document(page_content="Word document contents.")]
        with patch("app.core.rag.Docx2txtLoader", return_value=loader):
            self.assertEqual(rag.process_document(str(path), "user-123", "report.docx"), 1)

        loader.load.return_value = []
        with patch("app.core.rag.Docx2txtLoader", return_value=loader):
            with self.assertRaisesRegex(ValueError, "does not contain any text"):
                rag.process_document(str(path), "user-123", "report.docx")

    def test_query_retrieval_is_filtered_to_the_requested_owner(self):
        retriever = Mock()
        self.vector_store.as_retriever.return_value = retriever
        chain = Mock()
        chain.invoke.return_value = {
            "result": "Answer",
            "source_documents": [
                Document(
                    page_content="Source",
                    metadata={
                        "source": "main.py",
                        "file_path": "app/main.py",
                        "user_id": "user-123",
                    },
                )
            ],
        }
        with (
            patch("app.core.rag.ChatGroq"),
            patch("app.core.rag.RetrievalQA.from_chain_type", return_value=chain),
        ):
            result = rag.get_answer("Question", "user-123")

        self.vector_store.as_retriever.assert_called_once_with(
            search_kwargs={"k": 3, "filter": rag.get_user_filter("user-123")}
        )
        self.assertEqual(result, {"answer": "Answer", "sources": ["app/main.py"]})

    def test_github_repo_indexes_supported_files_with_metadata_and_cleans_up(self):
        clone_locations = []

        def clone_repository(url, destination, depth):
            self.assertEqual(url, "https://github.com/example/project.git")
            self.assertEqual(depth, 1)
            clone_locations.append(Path(destination).parent)
            repository = Path(destination)
            (repository / "src").mkdir(parents=True)
            (repository / "node_modules" / "vendor").mkdir(parents=True)
            (repository / ".git").mkdir()
            (repository / "src" / "main.py").write_text(
                "def answer():\n    return 'hello'\n", encoding="utf-8"
            )
            (repository / "README.md").write_text(
                "# Sample project\n", encoding="utf-8"
            )
            (repository / "styles.css").write_text(
                "body { color: black; }\n", encoding="utf-8"
            )
            (repository / "settings.json").write_text(
                '{"ignored": true}', encoding="utf-8"
            )
            (repository / "node_modules" / "vendor" / "hidden.js").write_text(
                "console.log('ignored');", encoding="utf-8"
            )
            (repository / ".git" / "config.js").write_text(
                "console.log('ignored');", encoding="utf-8"
            )

        with (
            patch("app.core.rag.Repo.clone_from", side_effect=clone_repository),
            patch(
                "app.core.rag.get_vector_store",
                return_value=self.vector_store,
            ) as store,
        ):
            chunk_count = rag.process_github_repo(
                "https://github.com/example/project.git", 123
            )

        self.assertGreater(chunk_count, 0)
        store.assert_called_once_with("123")
        chunks = self.vector_store.add_documents.call_args.args[0]
        indexed_paths = {chunk.metadata["file_path"] for chunk in chunks}
        self.assertEqual(indexed_paths, {"src/main.py", "README.md", "styles.css"})
        self.assertTrue(all(chunk.metadata["user_id"] == "123" for chunk in chunks))
        self.assertEqual(
            {chunk.metadata["language"] for chunk in chunks},
            {"python", "markdown", "css"},
        )
        self.assertTrue(
            all(
                chunk.metadata["source"] == chunk.metadata["file_path"]
                for chunk in chunks
            )
        )
        self.assertFalse(clone_locations[0].exists())

    def test_github_repo_rejects_non_github_urls(self):
        with patch("app.core.rag.Repo.clone_from") as clone:
            with self.assertRaisesRegex(ValueError, "HTTPS URL for a GitHub repository"):
                rag.process_github_repo("file:///local/repo", 123)

        clone.assert_not_called()


if __name__ == "__main__":
    unittest.main()
