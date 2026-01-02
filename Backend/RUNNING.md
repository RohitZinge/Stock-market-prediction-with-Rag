# Running the Backend Services

This folder contains two FastAPI services:

- Main backend: `Backend/app` (stock prediction API) — serves on port 8000
- RAG backend: `Backend/rag/backend` (RAG chat + ingestion) — serves on port 8100

Quick start (Windows PowerShell):

1. Create/activate a virtual environment in `Backend`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install merged requirements:

```powershell
pip install -r requirements-merged.txt
```

3. Start both services (opens two PowerShell windows):

```powershell
./run_all.ps1
```

Or start services individually:

```powershell
./run_main_backend.ps1
./run_rag.ps1
```

Notes:
- RAG service uses FAISS and sentence-transformers which may require additional build tools on Windows.
- If you prefer separate environments for each service, create two venvs under `rag/backend/venv` and `Backend/.venv`.
