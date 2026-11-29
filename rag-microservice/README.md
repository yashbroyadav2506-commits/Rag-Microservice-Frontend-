# RAG Microservice: Document Q&A

A document question-answering application that lets users chat with their uploaded documents.

## Tech stack

- **Groq** for language-model inference.
- **Qdrant Cloud** for per-user vector collections.
- **Streamlit** for the user interface.

## Features

- JWT bearer authentication with one-hour access tokens and SQLite-backed accounts.
- Qdrant Cloud collections scoped to individual users.
- PDF, TXT, DOCX, and CSV ingestion with source citations.
- Authenticated GitHub repository ingestion through a background task.
- Retrieval-augmented question answering with source citations.
- Streamlit chat interface and Docker Compose deployment.
- Local Hugging Face embeddings and Groq-powered language-model responses.

## Local setup

Requires Python 3.10+, a [Groq API key](https://console.groq.com/), and Qdrant Cloud credentials.

```powershell
cd rag-microservice
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:GROQ_API_KEY = "your-groq-api-key"
$env:QDRANT_URL = "https://your-cluster-url"
$env:QDRANT_API_KEY = "your-qdrant-api-key"
$env:JWT_SECRET_KEY = (& python -c "import secrets; print(secrets.token_urlsafe(48))")
```

In one terminal, start the API:

```powershell
uvicorn app.main:app --reload
```

In another terminal, start the chat UI:

```powershell
streamlit run frontend.py
```

Open `http://localhost:8501`. Choose **Create account** to register; the same credentials can be used to log in later. Use `BACKEND_URL` (or the legacy `API_URL`) to point the UI at a non-local API (default `http://localhost:8000`).

The API is also available at `http://localhost:8000/docs`. `POST /register` (`/auth/register`) and `POST /login` (`/auth/login`) accept JSON `{ "username": "...", "password": "..." }` and return a bearer token. Authenticated requests to `POST /ingest`, `POST /ingest_repo`, and `POST /query` require `Authorization: Bearer <token>`. Repository ingestion accepts `{ "repo_url": "https://github.com/owner/repository" }` and returns `202 Accepted` while indexing runs in the background. Query requests use `{ "question": "..." }` and return an answer with source citations.

Set `JWT_SECRET_KEY` to a random secret of at least 32 characters. Do not use a development secret in production. Account data defaults to `auth.db`; override its location with `AUTH_DB_PATH`.

## Managed Qdrant Cloud

Create a cluster in [Qdrant Cloud](https://cloud.qdrant.io/) and set its URL and API key in the environment:

```dotenv
QDRANT_URL=https://2c15222f-aded-4b18-ad91-4cf046c9cf8a.us-east-1-1.aws.cloud.qdrant.io
QDRANT_API_KEY=your-qdrant-api-key
```

Restart the API after changing these settings. The application creates a collection named `user_{user_id}_docs` for each user on first use, using the configured embedding dimensions, cosine distance, and a payload index for user namespace filtering. All API replicas must use the same Qdrant cluster, embedding model, collection naming convention, and `JWT_SECRET_KEY`. Existing Chroma data or data in an older shared Qdrant collection is not migrated automatically; re-ingest the source documents.

Qdrant provides shared vector storage, but the current account store is SQLite. For multiple API replicas to share user accounts as well, move accounts to a shared database such as PostgreSQL.

## Cloud deployment

The root `render.yaml` defines the backend as a Render Blueprint, sets the Docker build context to `rag-microservice`, uses `app/Dockerfile`, and attaches a persistent disk at `/var/data`. Create the Blueprint from the repository. Enter `QDRANT_API_KEY`, `GROQ_API_KEY`, and `JWT_SECRET_KEY` in Render when prompted; these secrets are intentionally not stored in the repository. The Qdrant URL and database path are configured by the Blueprint.

Keep API keys and JWT secrets in Render's environment settings, never in source control. Re-ingest documents after moving from Chroma; existing local vectors are not copied to Qdrant.

Deploy the Streamlit frontend repository ([Rag-Microservice-Frontend-](https://github.com/yashbroyadav2506-commits/Rag-Microservice-Frontend-)) separately to Streamlit Community Cloud, selecting `frontend.py` as the app file. In the app's **Settings → Secrets**, set:

```toml
BACKEND_URL = "https://<your-render-service>.onrender.com"
```

The frontend also accepts `BACKEND_URL` as an environment variable and continues to support `API_URL` for existing deployments. Use the Render service's public HTTPS URL with no trailing slash.

## Docker Compose

Set `JWT_SECRET_KEY` and `GROQ_API_KEY` in the shell or a `.env` file, then run:

```powershell
docker compose up --build
```

The API is available at `http://localhost:8000` and the UI at `http://localhost:8501`. Docker stores account data in the local `data` directory; vector data is stored in the configured Qdrant Cloud collections.

## Document namespaces

Uploaded chunks are tagged with the authenticated user's immutable ID and stored in that user's Qdrant collection. Retrieval also filters by the owner ID. Documents already present in ChromaDB or an older shared Qdrant collection are not automatically copied; re-ingest the source documents.
