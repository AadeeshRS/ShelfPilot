"""Test issuer used by the disposable Phase 1 walkthrough."""

import json
import os
import secrets
from pathlib import Path
from time import time

import jwt
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import FastAPI, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

ISSUER = "http://127.0.0.1:8001/auth/v1"
KEY_ID = "shelfpilot-test-only"


def create_issuer() -> FastAPI:
    path = Path(os.environ["PHASE1_TEST_ACCOUNTS"])
    accounts = json.loads(path.read_text(encoding="utf-8"))
    key = ec.generate_private_key(ec.SECP256R1())
    jwk = jwt.algorithms.ECAlgorithm.to_jwk(key.public_key(), as_dict=True)
    refresh_tokens: dict[str, dict[str, str]] = {}
    issuer = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    issuer.add_middleware(
        CORSMiddleware,
        allow_origins=["http://127.0.0.1:3000", "http://localhost:3000"],
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    @issuer.get("/auth/v1/.well-known/jwks.json")
    def keys() -> dict:
        return {"keys": [jwk | {"kid": KEY_ID, "alg": "ES256", "use": "sig"}]}

    @issuer.post("/auth/v1/token")
    async def token(request: Request, grant_type: str = Query()) -> JSONResponse:
        body = await request.json()
        account = None
        if grant_type == "password":
            for item in accounts.values():
                if body.get("email") == item["email"] and secrets.compare_digest(
                    str(body.get("password", "")),
                    item["password"],
                ):
                    account = item
                    break
        elif grant_type == "refresh_token":
            account = refresh_tokens.pop(str(body.get("refresh_token", "")), None)
        if account is None:
            return JSONResponse(
                status_code=400,
                content={"code": "invalid_credentials", "msg": "Invalid credentials."},
            )
        expires = int(time()) + 600
        claims = {
            "iss": ISSUER,
            "aud": "authenticated",
            "sub": account["subject"],
            "exp": expires,
            "iat": int(time()),
            "role": "authenticated",
        }
        access = jwt.encode(claims, key, "ES256", {"kid": KEY_ID})
        refresh = secrets.token_urlsafe(32)
        refresh_tokens[refresh] = account
        return JSONResponse(
            {
                "access_token": access,
                "refresh_token": refresh,
                "expires_in": 600,
                "expires_at": expires,
                "token_type": "bearer",
                "user": {
                    "id": account["subject"],
                    "email": account["email"],
                    "aud": "authenticated",
                    "role": "authenticated",
                    "app_metadata": {},
                    "user_metadata": {},
                    "created_at": "2026-11-04T06:00:00Z",
                },
            },
            headers={"Cache-Control": "no-store"},
        )

    @issuer.post("/auth/v1/logout")
    def logout() -> Response:
        return Response(status_code=204)

    return issuer
