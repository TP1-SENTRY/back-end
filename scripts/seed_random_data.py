"""Seed script: clears key tables and inserts random sample data.

Usage (from project root virtualenv):
    .\.venv\Scripts\python.exe scripts\seed_random_data.py

This will DELETE rows from users, reports, cameras, maps and insert sample rows.
Be careful: this modifies your DB file.
"""
from datetime import datetime, timedelta
import random
from app.core.database import SessionLocal

from app.users.infrastructure.models import UserModel
from app.reports.infrastructure.models import ReportModel
from app.cameras.infrastructure.models import CameraModel
from app.maps.infrastructure.models import MapModel


def clear_tables(session):
    print("Clearing existing data...")
    # Order: child -> parent, but simple delete works here
    session.query(ReportModel).delete()
    session.query(CameraModel).delete()
    session.query(MapModel).delete()
    session.query(UserModel).delete()
    session.commit()


def seed_users(session):
    print("Seeding users...")
    users = [
        UserModel(full_name="Admin User", email="admin@example.com", role="ADMIN", phone_number="+10000000001"),
        UserModel(full_name="Security Guard", email="guard@example.com", role="SECURITY", phone_number="+10000000002"),
        UserModel(full_name="Citizen One", email="citizen@example.com", role="CITIZEN", phone_number="+10000000003"),
    ]
    session.add_all(users)
    session.commit()


def seed_cameras(session):
    print("Seeding cameras...")
    cams = [
        CameraModel(name="Local Camera", type="LOCAL", connected=True, stream_url=None, ip_address=None, last_active=str(datetime.utcnow())),
        CameraModel(name="Entrance IP Cam", type="IP", connected=True, ip_address="http://192.168.1.100", stream_url="http://192.168.1.100/capture", last_active=str(datetime.utcnow() - timedelta(minutes=5))),
        CameraModel(name="Parking IP Cam", type="IP", connected=False, ip_address="http://192.168.1.101", stream_url="http://192.168.1.101/capture", last_active=None),
    ]
    session.add_all(cams)
    session.commit()


def seed_maps(session):
    print("Seeding maps...")
    locs = [
        MapModel(latitude=-34.6037, longitude=-58.3816, label="Plaza Central", description="Main plaza", type="INCIDENT"),
        MapModel(latitude=-34.6090, longitude=-58.3800, label="Camera 1", description="Entrance camera", type="CAMERA"),
        MapModel(latitude=-34.6100, longitude=-58.3820, label="Patrol Point", description="Night patrol location", type="PATROL"),
    ]
    session.add_all(locs)
    session.commit()


def seed_reports(session):
    print("Seeding 4 fixed reports...")
    # Create 4 fixed, fictitious reports matching the Swagger schema
    fixed = [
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

    objs = []
    for r in fixed:
        objs.append(
            ReportModel(
                id=r.get('id'),
                title=r.get('title'),
                description=r.get('description'),
                weapon_type=r.get('weapon_type'),
                status=r.get('status'),
                timestamp=r.get('timestamp'),
                location=r.get('location'),
                latitude=r.get('latitude'),
                longitude=r.get('longitude'),
                image_url=r.get('image_url'),
                reported_by=r.get('reported_by'),
                assigned_to=r.get('assigned_to'),
            )
        )

    session.add_all(objs)
    session.commit()


def main():
    print("Starting seed_random_data...")
    session = SessionLocal()
    try:
        clear_tables(session)
        seed_users(session)
        seed_cameras(session)
        seed_maps(session)
        seed_reports(session)

        ucount = session.query(UserModel).count()
        rcount = session.query(ReportModel).count()
        ccount = session.query(CameraModel).count()
        mcount = session.query(MapModel).count()

        print(f"Seed complete: users={ucount}, reports={rcount}, cameras={ccount}, maps={mcount}")
    except Exception as e:
        print("Error during seeding:", e)
    finally:
        session.close()


if __name__ == "__main__":
    main()
