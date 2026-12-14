import json
from threading import Lock
from time import monotonic
from urllib.error import URLError
from urllib.request import HTTPRedirectHandler, build_opener
from urllib.request import Request as UrlRequest
from uuid import UUID

import jwt

from shelfpilot_api.errors import ApiError

ALGORITHMS = ("ES256", "RS256")
MAX_JWKS_BYTES = 64 * 1024


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args: object, **kwargs: object) -> None:
        return None


class TokenVerifier:
    def __init__(self, issuer: str) -> None:
        self.issuer = issuer
        self.keys: dict[tuple[str, str], jwt.PyJWK] = {}
        self.expires = 0.0
        self.refresh_after = 0.0
        self.refresh_failed = False
        self.lock = Lock()

    def fetch_keys(self) -> dict[tuple[str, str], jwt.PyJWK]:
        url = self.issuer + "/.well-known/jwks.json"
        with build_opener(NoRedirect()).open(
            UrlRequest(url, headers={"Accept": "application/json"}),
            timeout=3,
        ) as response:
            data = response.read(MAX_JWKS_BYTES + 1)
        if len(data) > MAX_JWKS_BYTES:
            raise ValueError("Oversized key set.")
        entries = json.loads(data)["keys"]
        if not isinstance(entries, list) or len(entries) > 32:
            raise ValueError("Invalid key set.")
        keys = {}
        for entry in entries:
            if not isinstance(entry, dict):
                raise ValueError("Invalid key.")
            algorithm = entry.get("alg")
            kid = entry.get("kid")
            if (
                algorithm in ALGORITHMS
                and isinstance(kid, str)
                and (entry.get("use") in (None, "sig"))
            ):
                key = (kid, algorithm)
                if key in keys:
                    raise ValueError("Duplicate signing key.")
                keys[key] = jwt.PyJWK.from_dict(entry, algorithm=algorithm)
        return keys

    def signing_key(self, kid: str, algorithm: str) -> jwt.PyJWK:
        with self.lock:
            now = monotonic()
            expired = now >= self.expires
            lookup = (kid, algorithm)
            if (expired or lookup not in self.keys) and now >= self.refresh_after:
                self.refresh_after = now + 5
                try:
                    self.keys = self.fetch_keys()
                except (URLError, OSError, ValueError, KeyError, TypeError, jwt.PyJWTError):
                    self.refresh_failed = True
                else:
                    self.expires = monotonic() + 300
                    self.refresh_failed = False
            key = self.keys.get(lookup) if monotonic() < self.expires else None
            if key is not None:
                return key
            if self.refresh_failed:
                raise ApiError(503, retryable=True)
            raise ApiError(401)

    def verify(self, token: str) -> UUID:
        try:
            if len(token) > 8192:
                raise ValueError("Oversized token.")
            header = jwt.get_unverified_header(token)
            algorithm = header.get("alg")
            kid = header.get("kid")
            if algorithm not in ALGORITHMS or not isinstance(kid, str) or not kid:
                raise ValueError("Invalid header.")
            key = self.signing_key(kid, algorithm)
            claims = jwt.decode(
                token,
                key.key,
                algorithms=[algorithm],
                issuer=self.issuer,
                audience="authenticated",
                options={"require": ["iss", "aud", "exp", "sub"]},
            )
            return UUID(claims["sub"])
        except (jwt.PyJWTError, ValueError, TypeError, AttributeError):
            raise ApiError(401) from None
