import os
from time import time
from uuid import UUID, uuid4

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient
from shelfpilot_api.auth import TokenVerifier
from shelfpilot_api.identity import StoreScope
from shelfpilot_api.main import create_app
from sqlalchemy import Engine, text

pytestmark = pytest.mark.integration


def test_identity_isolation(
    seeded: None,
    migration_engine: Engine,
    ids: dict[str, UUID],
    subjects: dict[str, UUID],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    issuer = "https://test.example/auth/v1"
    key = ec.generate_private_key(ec.SECP256R1())
    verifier = TokenVerifier(issuer)
    jwk = jwt.PyJWK.from_json(jwt.algorithms.ECAlgorithm.to_jwk(key.public_key()), "ES256")
    monkeypatch.setattr(verifier, "fetch_keys", lambda: {("test", "ES256"): jwk})
    monkeypatch.setenv("DATABASE_URL", os.environ["PHASE1_TEST_API_DB"])
    app = create_app()
    app.state.verifier = verifier

    @app.get("/test/{store_id}")
    def scope(current: StoreScope) -> str:
        return current.role

    def bearer(subject: UUID) -> dict[str, str]:
        token = jwt.encode(
            {
                "sub": str(subject),
                "aud": "authenticated",
                "iss": issuer,
                "exp": time() + 120,
                "role": "ADMIN",
            },
            key,
            "ES256",
            {"kid": "test"},
        )
        return {"Authorization": f"Bearer {token}"}

    try:
        client = TestClient(app)
        assert client.get("/v1/me").json()["error"]["code"] == "UNAUTHENTICATED"
        assert client.get("/v1/me", headers=bearer(uuid4())).status_code == 403
        inactive = bearer(subjects["INACTIVE_MEMBER"])
        assert client.get("/v1/me", headers=inactive).json()["memberships"] == []
        assert client.get("/v1/stores", headers=inactive).json() == {"items": []}
        associate = bearer(subjects["ASSOCIATE"])
        store = ids["DEMO_STORE"]
        second = ids["SAME_TENANT_DENIED_STORE"]
        assert client.get("/v1/me", headers=associate).json() == {
            "user_id": str(ids["ASSOCIATE"]),
            "display_name": "Avery Patel",
            "memberships": [
                {"store_id": str(store), "store_name": "Market Street", "role": "ASSOCIATE"}
            ],
        }
        assert client.get("/v1/stores", headers=associate).json() == {
            "items": [
                {
                    "id": str(store),
                    "name": "Market Street",
                    "code": "MKT",
                    "timezone": "America/Chicago",
                }
            ]
        }
        assert client.get(f"/test/{store}", headers=associate).json() == "ASSOCIATE"
        for denied in (second, ids["FOREIGN_STORE"]):
            assert client.get(f"/test/{denied}", headers=associate).status_code == 403
        with app.state.engine.connect() as db:
            assert db.scalar(text("SELECT count(*) FROM store_memberships")) == 5
            assert not db.scalar(text("SELECT has_table_privilege('store_memberships','UPDATE')"))
            assert not db.scalar(text("SELECT has_schema_privilege('public','CREATE')"))
        with migration_engine.begin() as db:
            db.execute(
                text("""
                INSERT INTO store_memberships (store_id,user_id,role)
                VALUES (:store,:user,'MANAGER')
            """),
                {"store": second, "user": ids["ASSOCIATE"]},
            )
            db.execute(
                text("""
                UPDATE store_memberships SET active=false WHERE store_id=:store AND user_id=:user
            """),
                {"store": store, "user": ids["ASSOCIATE"]},
            )
        try:
            assert client.get(f"/test/{second}", headers=associate).json() == "MANAGER"
            assert client.get(f"/test/{store}", headers=associate).status_code == 403
        finally:
            with migration_engine.begin() as db:
                db.execute(
                    text("""
                    DELETE FROM store_memberships WHERE store_id=:store AND user_id=:user
                """),
                    {"store": second, "user": ids["ASSOCIATE"]},
                )
                db.execute(
                    text("""
                    UPDATE store_memberships SET active=true WHERE store_id=:store AND user_id=:user
                """),
                    {"store": store, "user": ids["ASSOCIATE"]},
                )
    finally:
        app.state.engine.dispose()
