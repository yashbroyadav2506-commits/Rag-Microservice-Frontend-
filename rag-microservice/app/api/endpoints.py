import os
import tempfile
from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from app.core.auth import (
    authenticate_user,
    create_access_token,
    create_user,
    ensure_jwt_configured,
    get_current_user,
)
from app.core.rag import get_answer, process_document, process_github_repo

router = APIRouter()

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx", ".csv"}


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=64, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(min_length=8, max_length=256)


class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)


class RepoRequest(BaseModel):
    repo_url: str = Field(min_length=1, max_length=2048)


def _token_response(user: dict[str, str]) -> dict[str, str]:
    return {
        "access_token": create_access_token(user["id"]),
        "token_type": "bearer",
        "username": user["username"],
    }


@router.post("/auth/register", status_code=status.HTTP_201_CREATED)
@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(credentials: Credentials):
    ensure_jwt_configured()
    user = create_user(credentials.username, credentials.password)
    return _token_response(user)


@router.post("/auth/login")
@router.post("/login")
def login(credentials: Credentials):
    ensure_jwt_configured()
    user = authenticate_user(credentials.username, credentials.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return _token_response(user)


@router.post("/ingest")
async def ingest_document(
    file: UploadFile = File(...),
    current_user: dict[str, str] = Depends(get_current_user),
):
    """Uploads and indexes a PDF, TXT, DOCX, or CSV document for the current user."""
    filename = os.path.basename(file.filename or "")
    extension = os.path.splitext(filename)[1].lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Supported file types are PDF, TXT, DOCX, and CSV.",
        )

    temporary_path = ""
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=extension) as temporary_file:
            temporary_path = temporary_file.name
            while content := await file.read(1024 * 1024):
                temporary_file.write(content)
        chunk_count = await run_in_threadpool(
            process_document, temporary_path, current_user["id"], filename
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    finally:
        await file.close()
        if temporary_path and os.path.exists(temporary_path):
            os.remove(temporary_path)

    return {
        "message": "Document indexed successfully.",
        "filename": filename,
        "chunks": chunk_count,
    }


@router.post("/query")
async def query_documents(
    request: QueryRequest,
    current_user: dict[str, str] = Depends(get_current_user),
):
    """Answers a question using only the current user's ingested documents."""
    return await run_in_threadpool(get_answer, request.question, current_user["id"])


@router.post("/ingest_repo", status_code=status.HTTP_202_ACCEPTED)
async def ingest_github_repository(
    request: RepoRequest,
    background_tasks: BackgroundTasks,
    current_user: dict[str, str] = Depends(get_current_user),
):
    """Starts indexing a GitHub repository for the authenticated user."""
    background_tasks.add_task(
        process_github_repo,
        request.repo_url,
        current_user["id"],
    )
    return {"message": "Repository indexing started."}
