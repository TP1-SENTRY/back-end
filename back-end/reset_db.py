r"""Reset the SQLite database used by the app.

Usage (from project root, with the venv python):
    .\.venv\Scripts\python.exe reset_db.py

This will drop all tables and recreate them based on SQLAlchemy models.
"""
import sys

print("Resetting database...")

try:
    # Import app DB objects
    from app.core.database import engine, Base
except Exception as e:
    print("Failed to import app.core.database:", e)
    sys.exit(1)

# Drop all tables (works even if DB is in use by dropping from schema)
try:
    Base.metadata.drop_all(bind=engine)
    print("Dropped all existing tables.")
except Exception as e:
    print(f"Warning: Could not drop tables: {e}")

# Recreate the schema fresh
try:
    Base.metadata.create_all(bind=engine)
    print("Database schema recreated successfully.")
    print(r"Ready! Start the server: .venv\Scripts\python.exe -m uvicorn app.main:app --reload")
except Exception as e:
    print("Failed to create DB schema:", e)
    sys.exit(1)
