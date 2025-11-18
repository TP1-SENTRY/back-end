"""Dump reports from the database and print as JSON.
Run from project root (backend folder) with PYTHONPATH set to the project root:

    $env:PYTHONPATH = (Get-Item .).FullName
    python scripts\dump_reports.py

"""
import json
from app.core.database import SessionLocal
from app.reports.infrastructure.models import ReportModel

def main():
    session = SessionLocal()
    try:
        rows = session.query(ReportModel).all()
        out = []
        for r in rows:
            out.append({
                'id': r.id,
                'weapon_type': r.weapon_type,
                'status': r.status,
                'timestamp': r.timestamp,
                'location': r.location,
                'latitude': r.latitude,
                'longitude': r.longitude,
                'image_url': r.image_url,
                'reported_by': r.reported_by,
                'assigned_to': getattr(r, 'assigned_to', None),
            })
        print(json.dumps(out, indent=2, default=str))
    finally:
        session.close()

if __name__ == '__main__':
    main()
