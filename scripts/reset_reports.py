"""Reset reports table: delete all reports and insert fixed sample reports.

Usage (from project root virtualenv):
    ./.venv/Scripts/python.exe scripts/reset_reports.py

This will DELETE all rows from `reports` and insert 4 fixed sample reports.
Be careful: this modifies your DB file.
"""
import os
import sys
from datetime import datetime

# Ensure project root is on sys.path so `import app...` works when running script directly
SCRIPT_DIR = os.path.dirname(__file__)
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app.core.database import SessionLocal
from app.reports.infrastructure.models import ReportModel

FIXED = [
    {
        "id": "rpt-1",
        "title": "Asalto en calle",
        "description": "Persona reportó un asalto cerca de la entrada principal.",
        "weapon_type": "AK-47",
        "status": "PENDING",
        "timestamp": str(datetime.utcnow()),
        "location": "Av. Javier Prado Este 6295",
        "latitude": -34.6037,
        "longitude": -58.3816,
        "image_url": None,
        "reported_by": "citizen@example.com",
        "assigned_to": None,
    },
    {
        "id": "rpt-2",
        "title": "Disparo reportado",
        "description": "Vecinos escucharon disparos en la cuadra.",
        "weapon_type": "MP5",
        "status": "RESOLVED",
        "timestamp": str(datetime.utcnow()),
        "location": "Av. Javier Prado Este 6300",
        "latitude": -34.6040,
        "longitude": -58.3820,
        "image_url": None,
        "reported_by": "guard@example.com",
        "assigned_to": "admin@example.com",
    },
    {
        "id": "rpt-3",
        "title": "Robo en tienda",
        "description": "Robo a mano armada dentro de tienda de conveniencia.",
        "weapon_type": "M24",
        "status": "PENDING",
        "timestamp": str(datetime.utcnow()),
        "location": "Av. Javier Prado Este 6310",
        "latitude": -34.6050,
        "longitude": -58.3830,
        "image_url": None,
        "reported_by": "citizen@example.com",
        "assigned_to": None,
    },
    {
        "id": "rpt-4",
        "title": "Persona con arma",
        "description": "Se vio a una persona portando un arma en la calle.",
        "weapon_type": "Glock",
        "status": "IN_PROGRESS",
        "timestamp": str(datetime.utcnow()),
        "location": "Av. Javier Prado Este 6320",
        "latitude": -34.6060,
        "longitude": -58.3840,
        "image_url": None,
        "reported_by": "admin@example.com",
        "assigned_to": "guard@example.com",
    },
]


def reset_reports():
    session = SessionLocal()
    try:
        print("Deleting existing reports...")
        session.query(ReportModel).delete()
        session.commit()

        print("Inserting fixed reports...")
        objs = []
        for r in FIXED:
            objs.append(
                ReportModel(
                    id=r.get("id"),
                    title=r.get("title"),
                    description=r.get("description"),
                    weapon_type=r.get("weapon_type"),
                    status=r.get("status"),
                    timestamp=r.get("timestamp"),
                    location=r.get("location"),
                    latitude=r.get("latitude"),
                    longitude=r.get("longitude"),
                    image_url=r.get("image_url"),
                    reported_by=r.get("reported_by"),
                    assigned_to=r.get("assigned_to"),
                )
            )
        session.add_all(objs)
        session.commit()

        print(f"Reset complete. reports={session.query(ReportModel).count()}")
    except Exception as e:
        print("Error resetting reports:", e)
    finally:
        session.close()


if __name__ == "__main__":
    reset_reports()
