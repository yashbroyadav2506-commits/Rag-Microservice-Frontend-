# Codebase Copilot

Codebase Copilot is a retrieval-augmented chat application for exploring GitHub repositories. Sign in, ingest a public repository, then ask questions about its code in natural language. Answers include source citations that identify the indexed file paths.

The application has a Streamlit frontend and a FastAPI backend. User accounts are stored in SQLite; embeddings and indexed code are stored in Qdrant Cloud.

## Features

- Username/password registration and login with one-hour JWT bearer tokens.
- Per-user Qdrant collections and retrieval filters.
- Authenticated, background ingestion of public GitHub repositories.
- Source indexing for `.py`, `.js`, `.jsx`, `.ts`, `.tsx`, `.md`, `.html`, and `.css` files.
- File-path citations displayed with chat answers.
- Bright and dark themes, adjustable interface and response font sizes, and quick prompts for explaining code, investigating bugs, and suggesting tests.
- A document-ingestion API for PDF, TXT, DOCX, and CSV files. The current Streamlit UI focuses on GitHub repository ingestion and does not include a document upload control.

Repository ingestion uses a shallow clone and skips `.git`, `node_modules`, `venv`, `.venv`, `dist`, and `build` directories. The current UI notes that small-to-medium repositories are best suited to the free tier.

## Technology

- **FastAPI** for the authenticated API.
- **Streamlit** for the chat interface.
- **LangChain** for retrieval, chunking, and answer generation.
- **Qdrant Cloud** for vector storage.
- **Hugging Face `all-MiniLM-L6-v2`** for embeddings.
- **Groq** for chat completions (`openai/gpt-oss-120b`).
- **GitPython** for cloning public GitHub repositories.

## Local setup

Requires Python 3.10+, Git, a [Groq API key](https://console.groq.com/), and a Qdrant Cloud cluster with its URL and API key.

From the repository root, enter the application directory and install dependencies:

```powershell
cd rag-microservice
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create a local `.env` file in `rag-microservice` with:

```dotenv
GROQ_API_KEY=your-groq-api-key
QDRANT_URL=https://your-qdrant-cluster-url
QDRANT_API_KEY=your-qdrant-api-key
JWT_SECRET_KEY=replace-with-a-random-secret-at-least-32-characters-long
```

Keep `.env` private; it is excluded from Git. Generate a strong JWT secret, for example:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Start the backend and frontend in separate terminals from the `rag-microservice` directory:

```powershell
uvicorn app.main:app --reload
```

```powershell
streamlit run frontend.py
```

Open `http://localhost:8501`. Choose **Create account** to register, then log in. The sidebar is shown after login. Use its **Ingest Repository** control to submit a public GitHub URL. The API accepts the job in the background; wait for indexing to finish before asking repository questions.

The frontend uses `http://localhost:8000` by default. To connect it to another backend, set `BACKEND_URL` in the Streamlit environment or secrets. `API_URL` is also supported for compatibility. For Streamlit secrets, use:

```toml
BACKEND_URL = "https://your-api.example.com"
```

## API

The interactive API documentation is available at `http://localhost:8000/docs`.

| Endpoint | Authentication | Description |
| --- | --- | --- |
| `POST /register` or `POST /auth/register` | No | Create an account and return a bearer token. |
| `POST /login` or `POST /auth/login` | No | Log in and return a bearer token. |
| `POST /ingest_repo` | Bearer token | Start indexing a GitHub repository. Returns `202 Accepted`. |
| `POST /ingest` | Bearer token | Upload and index a PDF, TXT, DOCX, or CSV document. |
| `POST /query` | Bearer token | Answer a question using the signed-in user's indexed content. |

Repository ingestion request:

```json
{
  "repo_url": "https://github.com/owner/repository"
}
```

Question request:

```json
{
  "question": "Where is the application configured?"
}
```

Successful query responses contain an `answer` string and a `sources` list. Repository sources are file paths relative to the repository root. All ingestion and query endpoints require `Authorization: Bearer <access-token>`.

## Configuration and storage

| Variable | Required | Purpose |
| --- | --- | --- |
| `GROQ_API_KEY` | Yes | Authenticates model requests to Groq. |
| `QDRANT_URL` | Yes | Qdrant Cloud cluster URL. |
| `QDRANT_API_KEY` | Yes | Authenticates with Qdrant Cloud. |
| `JWT_SECRET_KEY` | Yes | Signs access tokens; must contain at least 32 characters. |
| `AUTH_DB_PATH` | No | SQLite account database path; defaults to `auth.db` in the working directory. |
| `BACKEND_URL` | No | API base URL used by the Streamlit frontend; defaults to `http://localhost:8000`. |
| `API_URL` | No | Legacy alias for `BACKEND_URL`. |

On first use, the API creates a Qdrant collection named `user_{user_id}_docs` for each account. Retrieved documents are filtered by owner ID. Repository chunks include file-path and language metadata. The current retriever uses the three most relevant chunks for each answer.

SQLite account data is local to the API instance. Use persistent storage in hosted environments. Existing vectors in Chroma or older Qdrant collections are not migrated automatically; re-ingest the source repositories and documents.

## Docker Compose

From `rag-microservice`, provide `GROQ_API_KEY`, `QDRANT_URL`, `QDRANT_API_KEY`, and `JWT_SECRET_KEY` in the environment or a local `.env` file, then run:

```powershell
docker compose up --build
```

The API is available at `http://localhost:8000`; the Streamlit UI is at `http://localhost:8501`. Compose persists SQLite data under `rag-microservice/data` and uses the configured Qdrant Cloud collections for vectors.

## Cloud deployment

The repository-root [`render.yaml`](../render.yaml) defines the Render Blueprint for the API, uses `rag-microservice/app/Dockerfile`, and mounts a persistent disk at `/var/data`. Create a Blueprint from the repository and provide `QDRANT_API_KEY`, `GROQ_API_KEY`, and `JWT_SECRET_KEY` through Render's secret environment-variable prompts. Do not commit credentials.

Deploy the Streamlit app separately to Streamlit Community Cloud using `rag-microservice/frontend.py` as the app file. Set `BACKEND_URL` in the app's **Settings → Secrets** to the public HTTPS URL of the Render API, without a trailing slash.
