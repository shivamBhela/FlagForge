import uuid
from typing import Annotated, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.models.organization import OrganizationMember
from app.models.incident import Incident, RollbackAction, AuditLog
from app.models.guardian import RiskAssessment
from app.services.ai_explanation import HybridAIExplanationEngine
from app.services.telemetry_pipeline import TelemetryPipeline
from app.api.deps import require_org_member

router = APIRouter()


@router.get("/organizations/{org_id}/incidents")
async def list_incidents(
    org_id: uuid.UUID,
    membership: Annotated[OrganizationMember, Depends(require_org_member)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    stmt = select(Incident).where(Incident.organization_id == org_id).order_by(Incident.created_at.desc())
    return (await db.execute(stmt)).scalars().all()


@router.get("/organizations/{org_id}/rollback-actions")
async def list_rollback_actions(
    org_id: uuid.UUID,
    membership: Annotated[OrganizationMember, Depends(require_org_member)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    stmt = (
        select(RollbackAction)
        .where(RollbackAction.organization_id == org_id)
        .order_by(RollbackAction.created_at.desc())
    )
    return (await db.execute(stmt)).scalars().all()


@router.get("/organizations/{org_id}/audit-logs")
async def list_audit_logs(
    org_id: uuid.UUID,
    membership: Annotated[OrganizationMember, Depends(require_org_member)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    stmt = select(AuditLog).where(AuditLog.organization_id == org_id).order_by(AuditLog.created_at.desc())
    return (await db.execute(stmt)).scalars().all()


@router.get("/organizations/{org_id}/incidents/explain")
async def explain_incident(
    org_id: uuid.UUID,
    flag_key: str,
    membership: Annotated[OrganizationMember, Depends(require_org_member)],
    db: Annotated[AsyncSession, Depends(get_db)],
    environment_name: str = "production",
):
    risk = (await db.execute(
        select(RiskAssessment)
        .where(
            RiskAssessment.organization_id == org_id,
            RiskAssessment.flag_key == flag_key,
            RiskAssessment.environment_name == environment_name,
        )
        .order_by(RiskAssessment.created_at.desc())
        .limit(1)
    )).scalar_one_or_none()
    incident = (await db.execute(
        select(Incident)
        .where(
            Incident.organization_id == org_id,
            Incident.flag_key == flag_key,
            Incident.environment_name == environment_name,
        )
        .order_by(Incident.created_at.desc())
        .limit(1)
    )).scalar_one_or_none()
    telemetry = await TelemetryPipeline(db=db, organization_id=org_id).get_metrics_for_flag(
        flag_key=flag_key,
        environment_name=environment_name,
    )
    score = risk.calculated_score if risk is not None else None
    factors = {
        "telemetry_available": telemetry.get("has_telemetry", False),
        "request_count": telemetry.get("total_requests") if telemetry.get("has_telemetry") else None,
        "error_rate": telemetry.get("avg_error_rate") if telemetry.get("has_telemetry") else None,
        "p95_ms": telemetry.get("avg_p95_ms") if telemetry.get("has_latency_histogram") else None,
        "window_count": telemetry.get("samples_count") if telemetry.get("has_telemetry") else None,
        "affected_services": telemetry.get("affected_services", []),
        "risk_assessment_id": str(risk.id) if risk is not None else None,
        "risk_band": risk.risk_band.value if risk is not None else None,
        "risk_factors": risk.factors if risk is not None else None,
        "incident": ({
            "incident_id": str(incident.id),
            "title": incident.title,
            "severity": incident.severity.value,
            "status": incident.status.value,
            "description": incident.description,
        } if incident is not None else None),
    }
    return HybridAIExplanationEngine.generate_incident_explanation(
        flag_key=flag_key,
        environment_name=environment_name,
        score=score,
        factors=factors,
    )
