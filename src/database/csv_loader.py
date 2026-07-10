"""Seeds the SQLite DB from the CSV files in /data on first run."""
import csv
import os

from src import config
from src.database.sqlite_db import DisasterDB
from src.models.schemas import Resource


def seed_if_empty(db: DisasterDB):
    if db.count_resources() > 0:
        return
    if not os.path.exists(config.RESOURCES_CSV):
        return
    with open(config.RESOURCES_CSV, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            resource = Resource(
                resource_id=row["resource_id"],
                type=row["type"],
                quantity=int(row["quantity"]),
                location=row["location"],
                lat=float(row["lat"]),
                lon=float(row["lon"]),
                status=row.get("status", "available"),
            )
            db.upsert_resource(resource)
