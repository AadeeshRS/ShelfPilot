import os
from uuid import UUID

import pytest
from fastapi import Header
from fastapi.testclient import TestClient
from shelfpilot_api.identity import verified_subject
from shelfpilot_api.main import create_app
from sqlalchemy import Engine, text

pytestmark = pytest.mark.integration


def test_domain_task_isolation_and_transitions(
    seeded: None,
    migration_engine: Engine,
    ids: dict[str, UUID],
    subjects: dict[str, UUID],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DATABASE_URL", os.environ["PHASE1_TEST_API_DB"])
    app = create_app()

    def test_subject(authorization: str = Header()) -> UUID:
        return subjects[authorization]

    app.dependency_overrides[verified_subject] = test_subject
    client = TestClient(app)
    manager = {"Authorization": "MANAGER", "If-Match": '"1"'}
    associate = {"Authorization": "ASSOCIATE", "If-Match": '"2"'}
    store = f"/v1/stores/{ids['DEMO_STORE']}"
    task = f"{store}/tasks/{ids['HISTORICAL_TASK']}"
    try:
        assert len(client.get(store + "/catalog", headers=associate).json()["items"]) == 12
        assert len(client.get(store + "/shelves", headers=associate).json()["items"]) == 2
        planogram = f"{store}/shelves/{ids['SHELF_A1']}/planogram"
        assert client.get(planogram, headers=associate).json()["id"] == str(ids["PLANOGRAM_V1"])
        for denied in ("SAME_TENANT_DENIED_STORE", "FOREIGN_STORE"):
            assert client.get(f"/v1/stores/{ids[denied]}/tasks", headers=manager).status_code == 403
        assert client.get(store + "/tasks", headers=associate).json()["items"] == []
        assert (
            client.patch(task, headers=associate, json={"status": "IN_PROGRESS"}).status_code == 404
        )
        for profile in ("INACTIVE_MEMBER", "FOREIGN_TENANT"):
            response = client.patch(
                task, headers=manager, json={"assignee_user_id": str(ids[profile])}
            )
            assert response.status_code == 422, response.json()
        response = client.patch(
            task, headers=manager, json={"assignee_user_id": str(ids["ASSOCIATE"])}
        )
        assert response.status_code == 200, response.json()
        assert response.json()["version"] == 2
        stale = client.patch(task, headers=manager, json={"assignee_user_id": None})
        assert stale.json()["error"]["details"] == {"current_version": 2}
        assert (
            client.patch(task, headers=associate, json={"assignee_user_id": None}).status_code
            == 403
        )
        assert client.patch(task, headers=associate, json={"status": "DONE"}).status_code == 409
        assert (
            client.patch(task, headers=associate, json={"status": "IN_PROGRESS"}).status_code == 200
        )
        associate["If-Match"] = '"3"'
        assert client.patch(task, headers=associate, json={"status": "DONE"}).status_code == 200
        assert (
            client.get(store + "/tasks?status=DONE", headers=associate).json()["items"][0][
                "version"
            ]
            == 4
        )
        metrics = client.get(store + "/metrics/summary", headers=manager)
        assert metrics.json()["tasks_done"] == 1
        assert client.get(store + "/metrics/summary", headers=associate).status_code == 403
        with migration_engine.connect() as db:
            assert db.execute(
                text("SELECT count(*),sum(on_hand) FROM inventory_snapshots")
            ).one() == (12, 192)
            assert db.scalar(text("SELECT count(*) FROM audit_events")) == 3
        with app.state.engine.connect() as db:
            assert not db.scalar(text("SELECT has_table_privilege('tasks','INSERT')"))
            assert not db.scalar(text("SELECT has_table_privilege('inventory_snapshots','UPDATE')"))
    finally:
        app.state.engine.dispose()
