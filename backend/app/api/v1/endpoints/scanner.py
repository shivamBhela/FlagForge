import uuid
from typing import Annotated, List, Optional, Dict
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.models.organization import OrganizationMember
from app.models.code_intelligence import Repository, Scan, FlagReference
from app.models.project import Project
from app.services.scanner import CodeScanner
from app.services.scanner_auth import get_organization_repository_token
from app.services.github_client import GitHubApiError
from app.api.deps import require_org_member, require_org_admin, require_org_developer

router = APIRouter()


class RepositoryCreate(BaseModel):
    name: str
    repo_url: str
    default_branch: str = "main"
    language: str = "typescript"
    project_id: Optional[uuid.UUID] = None


class ScanTriggerRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    commit_sha: str = Field(default="HEAD", min_length=1, max_length=40)
    branch: Optional[str] = Field(default=None, min_length=1, max_length=100)


@router.get("/organizations/{org_id}/repositories")
async def list_repositories(
    org_id: uuid.UUID,
    membership: Annotated[OrganizationMember, Depends(require_org_member)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    stmt = select(Repository).where(Repository.organization_id == org_id).order_by(Repository.created_at.desc())
    repos = (await db.execute(stmt)).scalars().all()
    return repos


@router.post("/organizations/{org_id}/repositories", status_code=status.HTTP_201_CREATED)
async def create_repository(
    org_id: uuid.UUID,
    repo_in: RepositoryCreate,
    membership: Annotated[OrganizationMember, Depends(require_org_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    try:
        CodeScanner.validate_public_github_repository_url(repo_in.repo_url.strip())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if repo_in.project_id is not None:
        project = (await db.execute(select(Project.id).where(
            Project.id == repo_in.project_id,
            Project.organization_id == org_id,
        ))).scalar_one_or_none()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found in this organization")
    repo = Repository(
        organization_id=org_id,
        project_id=repo_in.project_id,
        name=repo_in.name.strip(),
        repo_url=repo_in.repo_url.strip(),
        default_branch=repo_in.default_branch.strip() or "main",
        language=repo_in.language.strip() or "typescript",
    )
    db.add(repo)
    await db.commit()
    await db.refresh(repo)
    return repo


@router.get("/organizations/{org_id}/repositories/{repo_id}")
async def get_repository(
    org_id: uuid.UUID,
    repo_id: uuid.UUID,
    membership: Annotated[OrganizationMember, Depends(require_org_member)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    stmt = select(Repository).where(
        Repository.id == repo_id,
        Repository.organization_id == org_id,
    )
    repo = (await db.execute(stmt)).scalar_one_or_none()
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found in this organization",
        )
    return repo


@router.delete("/organizations/{org_id}/repositories/{repo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_repository(
    org_id: uuid.UUID,
    repo_id: uuid.UUID,
    membership: Annotated[OrganizationMember, Depends(require_org_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    stmt = select(Repository).where(
        Repository.id == repo_id,
        Repository.organization_id == org_id,
    )
    repo = (await db.execute(stmt)).scalar_one_or_none()
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found in this organization",
        )
    await db.delete(repo)
    await db.commit()
    return None


@router.post("/organizations/{org_id}/repositories/{repo_id}/scan")
async def trigger_scan(
    org_id: uuid.UUID,
    repo_id: uuid.UUID,
    scan_in: ScanTriggerRequest,
    membership: Annotated[OrganizationMember, Depends(require_org_developer)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    # Verify repository exists and belongs to this organization (IDOR protection)
    stmt = select(Repository).where(
        Repository.id == repo_id,
        Repository.organization_id == org_id,
    )
    repo = (await db.execute(stmt)).scalar_one_or_none()
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found in this organization",
        )

    try:
        github_token = await get_organization_repository_token(db, org_id, repo.repo_url)
    except GitHubApiError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    scanner = CodeScanner(db=db, organization_id=org_id)
    scan = await scanner.execute_scan(
        repository_id=repo_id,
        commit_sha=scan_in.commit_sha,
        branch=scan_in.branch or repo.default_branch or "main",
        github_token=github_token,
    )
    return scan


@router.get("/organizations/{org_id}/scans")
async def list_scans(
    org_id: uuid.UUID,
    membership: Annotated[OrganizationMember, Depends(require_org_member)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    stmt = select(Scan).where(Scan.organization_id == org_id).order_by(Scan.created_at.desc())
    scans = (await db.execute(stmt)).scalars().all()
    return scans


@router.get("/organizations/{org_id}/flag-references")
async def list_flag_references(
    org_id: uuid.UUID,
    membership: Annotated[OrganizationMember, Depends(require_org_member)],
    db: Annotated[AsyncSession, Depends(get_db)],
    flag_key: Optional[str] = None,
):
    stmt = select(FlagReference).where(FlagReference.organization_id == org_id)
    if flag_key:
        stmt = stmt.where(FlagReference.flag_key == flag_key)
    refs = (await db.execute(stmt.order_by(FlagReference.created_at.desc()))).scalars().all()
    return refs
