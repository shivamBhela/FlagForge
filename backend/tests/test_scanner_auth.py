import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock
import pytest
from app.services import scanner_auth


class _Result:
    def __init__(self, value): self.value = value
    def scalar_one_or_none(self): return self.value


class _FakeDb:
    def __init__(self, connection): self.connection, self.statement = connection, None
    async def execute(self, statement):
        self.statement = statement
        return _Result(self.connection)


@pytest.mark.asyncio
async def test_scanner_uses_only_org_connection_selected_for_exact_repo(monkeypatch):
    connection = SimpleNamespace(repository_full_name="Acme/private-service", credential_type="APP_INSTALLATION")
    db = _FakeDb(connection)
    get_client = AsyncMock(return_value=SimpleNamespace(token="installation-token"))
    monkeypatch.setattr(scanner_auth, "get_client_for_connection", get_client)
    monkeypatch.setenv("GITHUB_TOKEN", "global-token-must-be-ignored")
    token = await scanner_auth.get_organization_repository_token(
        db, uuid.uuid4(), "https://github.com/acme/private-service.git"
    )
    assert token == "installation-token"
    get_client.assert_awaited_once_with(connection)
    assert "github_connections.organization_id" in str(db.statement)


@pytest.mark.asyncio
async def test_scanner_does_not_borrow_org_token_for_a_different_repo(monkeypatch):
    connection = SimpleNamespace(repository_full_name="Acme/allowed-service", credential_type="FINE_GRAINED_PAT")
    db = _FakeDb(connection)
    get_client = AsyncMock()
    monkeypatch.setattr(scanner_auth, "get_client_for_connection", get_client)
    token = await scanner_auth.get_organization_repository_token(
        db, uuid.uuid4(), "https://github.com/acme/other-private-service"
    )
    assert token is None
    get_client.assert_not_awaited()


@pytest.mark.asyncio
async def test_public_repo_scan_needs_no_github_connection(monkeypatch):
    db = _FakeDb(None)
    get_client = AsyncMock()
    monkeypatch.setattr(scanner_auth, "get_client_for_connection", get_client)
    token = await scanner_auth.get_organization_repository_token(
        db, uuid.uuid4(), "https://github.com/Flagsmith/flagsmith-js-client"
    )
    assert token is None
    get_client.assert_not_awaited()
