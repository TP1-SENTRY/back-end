"""
Recreate `users` table in the SQLite DB to ensure `role` column allows NULL.

This script will:
 - Create a temporary table `users_new` with `role` nullable
 - Copy existing data from `users` to `users_new`
 - Drop the old `users` table
 - Rename `users_new` to `users`

IMPORTANT: Backup your DB file before running this script.
Usage:
    .\.venv\Scripts\python.exe scripts\fix_role_nullable.py

It uses the database URL from `app.core.config.Settings`.
"""
import sqlite3
from app.core.config import Settings
from pathlib import Path

settings = Settings()
# Expecting sqlite:///./sentry.db
db_url = settings.database_url
if not db_url.startswith('sqlite:///'):
    print('This script currently supports only sqlite database configured via sqlite:///...')
    raise SystemExit(1)

db_path = db_url.replace('sqlite:///', '')
print(f'DB path: {db_path}')

bak = Path(db_path + '.bak')
if not bak.exists():
    print('Creating backup...')
    Path(db_path).replace(bak) if False else None
    # simple copy
    import shutil

    shutil.copy(db_path, str(bak))
    print(f'Backup created at {bak}')
else:
    print(f'Backup already exists at {bak}')

conn = sqlite3.connect(db_path)
cur = conn.cursor()

print('Checking current users table schema...')
cur.execute("PRAGMA table_info(users);")
cols = cur.fetchall()
print('Columns:')
for c in cols:
    print(c)

print('\nCreating new table users_new with role nullable...')
cur.execute('''
CREATE TABLE IF NOT EXISTS users_new (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    role TEXT,
    phone_number TEXT,
    location TEXT,
    notifications_enabled INTEGER DEFAULT 1,
    profile_image_url TEXT,
    created_at TEXT,
    updated_at TEXT
);
''')

print('Copying data from users to users_new...')
# Copy columns if exist; use NULL for missing
cur.execute("PRAGMA table_info(users);")
existing_cols = [r[1] for r in cur.fetchall()]

cols_to_copy = ['id','full_name','email','role','phone_number','location','notifications_enabled','profile_image_url','created_at','updated_at']
available = [c for c in cols_to_copy if c in existing_cols]

cols_sql = ','.join(available)
placeholders = ','.join(['COALESCE(%s, NULL)' % c for c in available])

# Build insert-select copying available columns
copy_sql = f"INSERT INTO users_new ({cols_sql}) SELECT {cols_sql} FROM users;"
print(copy_sql)
cur.execute(copy_sql)

print('Dropping old users table...')
cur.execute('DROP TABLE users;')
print('Renaming users_new -> users...')
cur.execute('ALTER TABLE users_new RENAME TO users;')

conn.commit()
conn.close()
print('Migration complete. Please restart your app/backend.')
