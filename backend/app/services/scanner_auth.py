"""Tenant-scoped GitHub credentials for repository scanning."""
import uuid
from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.github import GitHubConnection
from app.services.github_client import get_client_for_connection
from app.services.scanner import CodeScanner


async def get_organization_repository_token(
    db: AsyncSession, organization_id: uuid.UUID, repository_url: str
) -> Optional[str]:
    """Return a credential only for the exact repository selected by this organization.

    Public scans need no connection. A process-wide GITHUB_TOKEN is never consulted;
    private scans require this tenant's selected fine-grained PAT or App installation.
    """
    owner, repository = CodeScanner.validate_public_github_repository_url(repository_url)
    requested = f"{owner}/{repository}".casefold()
    connection = (
        await db.execute(
            select(GitHubConnection).where(
                GitHubConnection.organization_id == organization_id,
            )
        )
    ).scalar_one_or_none()
    if connection is None or not connection.repository_full_name:
        return None
    if connection.repository_full_name.casefold() != requested:
        return None
    client = await get_client_for_connection(connection)
    return client.token
