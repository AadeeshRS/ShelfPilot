import json
import os
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from shelfpilot_api.config import Settings
from shelfpilot_api.database import build_engine
from shelfpilot_api.domain import Planogram
from shelfpilot_api.seed import PROFILES, seed_identity
from shelfpilot_api.seed_domain import seed_domain
from sqlalchemy import Engine

ROOT = Path(__file__).resolve().parents[5]


@pytest.fixture(scope="session")
def ids() -> dict[str, UUID]:
    file = ROOT / "contracts/fixtures/seed_manifest.json"
    return {key: UUID(value) for key, value in json.loads(file.read_text())["seed_ids"].items()}


@pytest.fixture(scope="session")
def subjects() -> dict[str, UUID]:
    return {profile: uuid4() for profile in PROFILES}


@pytest.fixture(scope="session")
def migration_engine() -> Iterator[Engine]:
    url = os.getenv("MIGRATION_DATABASE_URL")
    if not url or not os.getenv("PHASE1_TEST_API_DB"):
        pytest.skip("Run scripts/check-phase1.py for a disposable migrated database.")
    engine = build_engine(Settings(_env_file=None, database_url=url))
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def seeded(
    migration_engine: Engine,
    ids: dict[str, UUID],
    subjects: dict[str, UUID],
) -> None:
    for _ in range(2):
        with migration_engine.begin() as db:
            seed_identity(db, ids, subjects)
            manifest = json.loads((ROOT / "contracts/fixtures/seed_manifest.json").read_text())
            scan = manifest["images"][0]["expected"]["scan"]
            fixture = Planogram.model_validate(scan["evidence_metadata"]["planogram_snapshot"])
            seed_domain(db, ids, fixture, datetime.fromisoformat(manifest["test_clock"]))
