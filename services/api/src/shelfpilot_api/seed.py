import argparse
import json
from datetime import datetime
from pathlib import Path
from uuid import UUID

from sqlalchemy import Connection, text
from sqlalchemy.exc import SQLAlchemyError

from shelfpilot_api.config import get_settings
from shelfpilot_api.database import build_engine
from shelfpilot_api.domain import Planogram
from shelfpilot_api.seed_domain import seed_domain

PROFILES = {
    "ASSOCIATE": ("Avery Patel", "ASSOCIATE", True),
    "MANAGER": ("Morgan Lee", "MANAGER", True),
    "ADMIN": ("Jordan Kim", "ADMIN", True),
    "OTHER_ASSOCIATE": ("Sam Rivera", "ASSOCIATE", True),
    "INACTIVE_MEMBER": ("Casey Hall", "ASSOCIATE", False),
}


def seed_identity(db: Connection, ids: dict[str, UUID], subjects: dict[str, UUID]) -> None:
    if not {"ASSOCIATE", "MANAGER"} <= subjects.keys() <= PROFILES.keys():
        raise ValueError("Map at least the demo associate and manager; use known profile names.")
    if len(set(subjects.values())) != len(subjects) or set(subjects.values()) & set(ids.values()):
        raise ValueError("Provider subjects must be distinct and different from demo row IDs.")
    db.execute(
        text("""
        INSERT INTO tenants (id, name) VALUES (:id, :name) ON CONFLICT (id) DO NOTHING
    """),
        [
            {"id": ids["DEMO_TENANT"], "name": "ShelfPilot Demo"},
            {"id": ids["FOREIGN_TENANT"], "name": "Separate Demo Tenant"},
        ],
    )
    db.execute(
        text("""
        INSERT INTO stores (id, tenant_id, name, code, timezone)
        VALUES (:id, :tenant, :name, :code, 'America/Chicago') ON CONFLICT (id) DO NOTHING
    """),
        [
            {"id": ids[store], "tenant": ids[tenant], "name": name, "code": code}
            for store, tenant, name, code in (
                ("DEMO_STORE", "DEMO_TENANT", "Market Street", "MKT"),
                ("SAME_TENANT_DENIED_STORE", "DEMO_TENANT", "River District", "RVR"),
                ("FOREIGN_STORE", "FOREIGN_TENANT", "North Point", "NPT"),
            )
        ],
    )
    for profile, subject in subjects.items():
        name, role, active = PROFILES[profile]
        db.execute(
            text("""
            INSERT INTO users (id, auth_subject, display_name) VALUES (:id, :subject, :name)
            ON CONFLICT (id) DO NOTHING
        """),
            {"id": ids[profile], "subject": subject, "name": name},
        )
        existing = db.scalar(
            text("SELECT auth_subject FROM users WHERE id = :id"), {"id": ids[profile]}
        )
        if existing != subject:
            raise ValueError(f"Existing provider subject for {profile} differs.")
        db.execute(
            text("""
            INSERT INTO store_memberships (store_id, user_id, role, active)
            VALUES (:store, :user_id, :role, :active) ON CONFLICT DO NOTHING
        """),
            {"store": ids["DEMO_STORE"], "user_id": ids[profile], "role": role, "active": active},
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed local demo identities and domain data.")
    parser.add_argument("--subjects", required=True, type=Path, help="Private profile-to-UUID JSON")
    parser.add_argument(
        "--manifest", type=Path, default=Path("contracts/fixtures/seed_manifest.json")
    )
    args = parser.parse_args()
    settings = get_settings()
    if settings.migration_database_url is None:
        parser.error("MIGRATION_DATABASE_URL is required.")
    engine = build_engine(
        settings.model_copy(update={"database_url": settings.migration_database_url})
    )
    try:
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        ids = {name: UUID(value) for name, value in manifest["seed_ids"].items()}
        fixture = Planogram.model_validate(
            manifest["images"][0]["expected"]["scan"]["evidence_metadata"]["planogram_snapshot"],
        )
        subjects = {
            name: UUID(value)
            for name, value in json.loads(args.subjects.read_text(encoding="utf-8")).items()
        }
        with engine.begin() as db:
            seed_identity(db, ids, subjects)
            seed_domain(db, ids, fixture, datetime.fromisoformat(manifest["test_clock"]))
    except (OSError, KeyError, TypeError, ValueError, SQLAlchemyError):
        parser.exit(1, "Demo seed failed. Check the subject mapping, migration and seed role.\n")
    finally:
        engine.dispose()
    print("Demo identity and domain seed complete.")


if __name__ == "__main__":
    main()
