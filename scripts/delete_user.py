"""Delete a user by email from the DB.

Usage:
    .\.venv\Scripts\python.exe scripts\delete_user.py user@example.com
"""
import sys
from app.core.database import SessionLocal
from app.users.infrastructure.models import UserModel


def main():
    if len(sys.argv) < 2:
        print("Usage: python scripts/delete_user.py user@example.com")
        return

    email = sys.argv[1]
    session = SessionLocal()
    try:
        user = session.query(UserModel).filter(UserModel.email == email).first()
        if not user:
            print(f"No user with email {email} found.")
            return
        print(f"Deleting user: {user.email} (id={user.id})")
        session.delete(user)
        session.commit()
        print("Deleted.")
    except Exception as e:
        session.rollback()
        print("Error deleting user:", e)
    finally:
        session.close()


if __name__ == '__main__':
    main()
