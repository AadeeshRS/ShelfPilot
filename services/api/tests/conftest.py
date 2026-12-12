from collections.abc import Iterator
from pathlib import Path

import pytest
from shelfpilot_api.config import get_settings


@pytest.fixture(autouse=True)
def isolated_settings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[None]:
    for name in (
        "APP_ENV",
        "INFERENCE_MODE",
        "LLM_PROVIDER",
        "IMAGE_MAX_BYTES",
        "DATABASE_URL",
        "REDIS_URL",
    ):
        monkeypatch.delenv(name, raising=False)

    monkeypatch.chdir(tmp_path)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
