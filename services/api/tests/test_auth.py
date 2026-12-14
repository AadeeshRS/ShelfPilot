from time import time
from uuid import uuid4

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from shelfpilot_api.auth import TokenVerifier
from shelfpilot_api.errors import ApiError

ISSUER = "https://project.example/auth/v1"


@pytest.mark.parametrize("algorithm", ["ES256", "RS256"])
def test_verifier_rejects_bad_claims_and_refreshes_rotated_key(algorithm: str) -> None:
    first = (
        ec.generate_private_key(ec.SECP256R1())
        if algorithm == "ES256"
        else rsa.generate_private_key(public_exponent=65537, key_size=2048)
    )
    subject = uuid4()
    verifier = TokenVerifier(ISSUER)
    jwk = jwt.PyJWK.from_json(
        jwt.get_algorithm_by_name(algorithm).to_jwk(first.public_key()),
        algorithm,
    )
    verifier.fetch_keys = lambda: {("first", algorithm): jwk}  # type: ignore[method-assign]
    claims = {"sub": str(subject), "exp": time() + 120, "aud": "authenticated", "iss": ISSUER}
    assert verifier.verify(jwt.encode(claims, first, algorithm, {"kid": "first"})) == subject
    for changed in (
        {"exp": time() - 10},
        {"aud": "other"},
        {"iss": "https://other.example"},
        {"sub": "invalid"},
    ):
        with pytest.raises(ApiError) as denied:
            verifier.verify(jwt.encode(claims | changed, first, algorithm, {"kid": "first"}))
        assert denied.value.status == 401
    with pytest.raises(ApiError) as denied:
        verifier.verify(jwt.encode(claims, "x" * 32, "HS256", {"kid": "first"}))
    assert denied.value.status == 401
    second = (
        ec.generate_private_key(ec.SECP256R1())
        if algorithm == "ES256"
        else rsa.generate_private_key(public_exponent=65537, key_size=2048)
    )
    with pytest.raises(ApiError) as denied:
        verifier.verify(jwt.encode(claims, second, algorithm, {"kid": "first"}))
    assert denied.value.status == 401
    rotated = jwt.encode(claims, second, algorithm, {"kid": "next"})
    with pytest.raises(ApiError) as denied:
        verifier.verify(rotated)
    assert denied.value.status == 401
    verifier.refresh_after = 0
    new_jwk = jwt.PyJWK.from_json(
        jwt.get_algorithm_by_name(algorithm).to_jwk(second.public_key()),
        algorithm,
    )
    verifier.fetch_keys = lambda: {("next", algorithm): new_jwk}  # type: ignore[method-assign]
    assert verifier.verify(rotated) == subject


def test_verification_unavailable_fails_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    key = ec.generate_private_key(ec.SECP256R1())
    verifier = TokenVerifier(ISSUER)

    def unavailable() -> None:
        raise TimeoutError

    monkeypatch.setattr(verifier, "fetch_keys", unavailable)
    with pytest.raises(ApiError) as denied:
        verifier.verify(jwt.encode({}, key, "ES256", {"kid": "first"}))
    assert denied.value.status == 503
