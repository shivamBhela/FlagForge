import base64
import os
import stat
from pathlib import Path

import pytest

from scripts.ensure_env import SECRET_KEYS, ensure_env


TEMPLATE = """APP_SECRET_KEY=GENERATE_WITH_SETUP_PS1
ENCRYPTION_KEY=GENERATE_WITH_SETUP_PS1
DATABASE_URL=postgresql+asyncpg://flagforge:GENERATE_WITH_SETUP_PS1@postgres:5432/flagforge
POSTGRES_PASSWORD=GENERATE_WITH_SETUP_PS1
FLAGSMITH_POSTGRES_PASSWORD=GENERATE_WITH_SETUP_PS1
FLAGSMITH_DJANGO_SECRET_KEY=GENERATE_WITH_SETUP_PS1
FLAGSMITH_WAREHOUSE_CREDENTIALS_SECRET=GENERATE_WITH_SETUP_PS1
OTEL_INGEST_TOKEN=GENERATE_WITH_SETUP_PS1
REDIS_URL=redis://redis:6379/0
"""


def _paths(tmp_path):
    template = tmp_path / ".env.example"
    target = tmp_path / ".env"
    template.write_text(TEMPLATE, encoding="utf-8")
    return target, template


def _values(path):
    result = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            result[key] = value
    return result


def test_new_environment_replaces_placeholders_with_secure_independent_values(tmp_path):
    target, template = _paths(tmp_path)
    assert ensure_env(target, template) == "created"
    values = _values(target)
    assert all(values[key] and "GENERATE_WITH_SETUP_PS1" not in values[key] for key in SECRET_KEYS)
    assert values["POSTGRES_PASSWORD"] != values["FLAGSMITH_POSTGRES_PASSWORD"]
    assert ":" + values["POSTGRES_PASSWORD"] + "@" in values["DATABASE_URL"]
    assert len(base64.urlsafe_b64decode(values["ENCRYPTION_KEY"])) == 32
    if os.name == "posix":
        assert stat.S_IMODE(target.stat().st_mode) == 0o600


def test_existing_environment_preserves_valid_secrets_and_repairs_only_placeholders(tmp_path):
    target, template = _paths(tmp_path)
    target.write_text(
        "APP_SECRET_KEY=TEST_ONLY_KEEP_APP_SECRET_VALUE\n"
        "ENCRYPTION_KEY=GENERATE_WITH_SETUP_PS1\n"
        "DATABASE_URL=postgresql+asyncpg://flagforge:GENERATE_WITH_SETUP_PS1@postgres:5432/flagforge\n"
        "POSTGRES_PASSWORD=TEST_ONLY_KEEP_POSTGRES_PASSWORD\n"
        "FLAGSMITH_POSTGRES_PASSWORD=TEST_ONLY_KEEP_FLAGSMITH_PASSWORD\n"
        "CUSTOM_SETTING=preserve-this\n",
        encoding="utf-8",
    )
    assert ensure_env(target, template) == "repaired"
    values = _values(target)
    assert values["APP_SECRET_KEY"] == "TEST_ONLY_KEEP_APP_SECRET_VALUE"
    assert values["FLAGSMITH_POSTGRES_PASSWORD"] == "TEST_ONLY_KEEP_FLAGSMITH_PASSWORD"
    assert values["CUSTOM_SETTING"] == "preserve-this"
    assert values["DATABASE_URL"].count("GENERATE_WITH_SETUP_PS1") == 0
    assert all("GENERATE_WITH_SETUP_PS1" not in values[key] for key in SECRET_KEYS)


def test_fully_configured_environment_is_left_unchanged(tmp_path):
    target, template = _paths(tmp_path)
    ensure_env(target, template)
    before = target.read_text(encoding="utf-8")
    assert ensure_env(target, template) == "preserved"
    assert target.read_text(encoding="utf-8") == before


@pytest.mark.skipif(os.name != "posix", reason="Symbolic-link safety is POSIX-specific")
def test_symbolic_link_env_is_rejected_without_modifying_target(tmp_path):
    target, template = _paths(tmp_path)
    real = tmp_path / "real.env"
    real.write_text("USER_DATA=untouched\n", encoding="utf-8")
    target.symlink_to(real)
    with pytest.raises(ValueError, match="symbolic-link"):
        ensure_env(target, template)
    assert real.read_text(encoding="utf-8") == "USER_DATA=untouched\n"
