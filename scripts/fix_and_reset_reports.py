"""Fix reports schema and reset data.

- Adds `title` and `description` columns to `reports` table if they don't exist.
- Calls `scripts/reset_reports.py` to replace report rows with fixed samples.

Usage:
    ./.venv/Scripts/python.exe scripts/fix_and_reset_reports.py
"""
import os
import sys

# Ensure project root is on sys.path so `import app...` works when running script directly
SCRIPT_DIR = os.path.dirname(__file__)
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app.core.database import engine
from sqlalchemy import text
import sys

from importlib import import_module


def table_columns(conn, table_name: str):
    res = conn.execute(text(f"PRAGMA table_info('{table_name}')")).fetchall()
    # PRAGMA table_info returns rows with columns: cid, name, type, notnull, dflt_value, pk
    return [row[1] for row in res]


def add_column(conn, table_name: str, column_sql: str):
    print(f"Adding column with SQL: {column_sql}")
    conn.execute(text(column_sql))


def main():
    conn = engine.connect()
    try:
        cols = table_columns(conn, 'reports')
        print('Existing report columns:', cols)
        to_add = []
        if 'title' not in cols:
            to_add.append("ALTER TABLE reports ADD COLUMN title TEXT")
        if 'description' not in cols:
            to_add.append("ALTER TABLE reports ADD COLUMN description TEXT")

        if not to_add:
            print('No schema changes required for reports table.')
        else:
            for sql in to_add:
                add_column(conn, 'reports', sql)
            print('Schema updated.')

    except Exception as e:
        print('Error inspecting or altering reports table:', e)
        sys.exit(1)
    finally:
        conn.close()

    # Now import and run reset script
    try:
        mod = import_module('scripts.reset_reports')
        if hasattr(mod, 'reset_reports'):
            print('Running reset_reports.reset_reports() to replace report data...')
            mod.reset_reports()
            print('Data reset complete.')
        else:
            print('reset_reports module found but no reset_reports() function.')
    except Exception as e:
        print('Error running reset_reports:', e)
        sys.exit(1)


if __name__ == '__main__':
    main()
