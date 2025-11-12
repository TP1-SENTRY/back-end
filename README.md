# Sentry - Weapon Detection Backend (FastAPI)

This repository contains a starter backend for Sentry, a weapon-detection system. It uses FastAPI, SQLAlchemy and Pydantic v2 with a Domain/Infrastructure structure.

Quick start

1. Create a virtual environment and activate it (Windows PowerShell):

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
pip install -r requirements.txt
```

3. Run the app with uvicorn:

```powershell
uvicorn app.main:app --reload
```

The app will create a local SQLite DB file named `sentry.db` in the root of the project.

API endpoints (examples):
- GET /health
- Users: /users/
- Reports: /reports/

Notes
- This scaffold provides fully working CRUD for Users and Reports implemented with SQLAlchemy models and FastAPI routers.
- Other modules (cameras, maps, analytics) are placeholders to be implemented following the same pattern.
