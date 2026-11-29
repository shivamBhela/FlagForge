import uuid
import math
from typing import Annotated, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.models.organization import OrganizationMember
from app.models.organization import OrgRole
from app.models.guardian import RolloutPolicy, PolicyMode, RiskAssessment
from app.services.risk_engine import DeterministicRiskEngine
from app.services.release_guardian import ReleaseGuardianEngine
from app.api.deps import require_org_member, require_org_admin

router = APIRouter()


class PolicyUpdate(BaseModel):
    mode: Optional[PolicyMode] = None
    weight_dependency_impact: Optional[float] = Field(None, ge=0.0, le=1.0, allow_inf_nan=False)
    weight_error_anomaly: Optional[float] = Field(None, ge=0.0, le=1.0, allow_inf_nan=False)
    weight_latency_anomaly: Optional[float] = Field(None, ge=0.0, le=1.0, allow_inf_nan=False)
    weight_change_criticality: Optional[float] = Field(None, ge=0.0, le=1.0, allow_inf_nan=False)
    weight_rollout_velocity: Optional[float] = Field(None, ge=0.0, le=1.0, allow_inf_nan=False)
    max_error_rate_threshold: Optional[float] = Field(None, gt=0.0, le=1.0, allow_inf_nan=False)
    max_p95_latency_ms: Optional[float] = Field(None, gt=100.0, le=60000.0, allow_inf_nan=False)
    critical_risk_threshold: Optional[float] = Field(None, ge=0.0, le=100.0, allow_inf_nan=False)
    kill_switch_enabled: Optional[bool] = None

    @model_validator(mode="after")
    def validate_weights(self):
        weights = [
            self.weight_dependency_impact,
            self.weight_error_anomaly,
            self.weight_latency_anomaly,
            self.weight_change_criticality,
            self.weight_rollout_velocity,
        ]
        if all(w is not None for w in weights):
            total = sum(weights)
            if abs(total - 1.0) > 0.01:
                raise ValueError(f"Sum of policy weights must equal 1.0 (current sum: {total:.3f})")
        return self


class RollbackRequest(BaseModel):
    flag_key: str
    environment_name: str = "production"
    reason: str = "Manual trigger or safety threshold exceeded"


@router.get("/organizations/{org_id}/policy")
async def get_policy(
    org_id: uuid.UUID,
    membership: Annotated[OrganizationMember, Depends(require_org_member)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    policy = (await db.execute(select(RolloutPolicy).where(
        RolloutPolicy.organization_id == org_id,
        RolloutPolicy.project_id.is_(None),
    ))).scalar_one_or_none()
    if policy is not None:
        return policy
    return {
        "id": None,
        "organization_id": org_id,
        "project_id": None,
        "name": "Default Platform Safety Policy",
        "mode": PolicyMode.AUTOMATIC.value,
        "weight_dependency_impact": 0.30,
        "weight_error_anomaly": 0.25,
        "weight_latency_anomaly": 0.20,
        "weight_change_criticality": 0.15,
        "weight_rollout_velocity": 0.10,
        "max_error_rate_threshold": 0.05,
        "max_p95_latency_ms": 500.0,
        "critical_risk_threshold": 75.0,
        "min_telemetry_samples": 50,
        "kill_switch_enabled": True,
    }


@router.put("/organizations/{org_id}/policy")
async def update_policy(
    org_id: uuid.UUID,
    policy_in: PolicyUpdate,
    membership: Annotated[OrganizationMember, Depends(require_org_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    engine = DeterministicRiskEngine(db=db, organization_id=org_id)
    policy = await engine.get_or_create_policy()

    updates = policy_in.model_dump(exclude_unset=True)
    weight_fields = (
        "weight_dependency_impact", "weight_error_anomaly", "weight_latency_anomaly",
        "weight_change_criticality", "weight_rollout_velocity",
    )
    proposed_weights = [updates.get(field, getattr(policy, field)) for field in weight_fields]
    if any(not math.isfinite(float(weight)) for weight in proposed_weights) or not math.isclose(
        sum(proposed_weights), 1.0, abs_tol=0.01
    ):
        raise HTTPException(status_code=422, detail="Risk policy weights must sum to 1.0 after the update.")

    for k, v in updates.items():
        setattr(policy, k, v)

    await db.commit()
    await db.refresh(policy)
    return policy


@router.post("/organizations/{org_id}/guardian/evaluate")
async def evaluate_risk(
    org_id: uuid.UUID,
    flag_key: str,
    membership: Annotated[OrganizationMember, Depends(require_org_member)],
    db: Annotated[AsyncSession, Depends(get_db)],
    environment_name: str = "production",
):
    engine = DeterministicRiskEngine(db=db, organization_id=org_id)
    return await engine.evaluate_risk(
        flag_key=flag_key,
        environment_name=environment_name,
        persist=membership.role != OrgRole.VIEWER,
    )


@router.post("/organizations/{org_id}/guardian/rollback")
async def execute_rollback(
    org_id: uuid.UUID,
    req: RollbackRequest,
    membership: Annotated[OrganizationMember, Depends(require_org_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    engine = ReleaseGuardianEngine(db=db, organization_id=org_id)
    try:
        action = await engine.execute_verified_rollback(
            flag_key=req.flag_key,
            environment_name=req.environment_name,
            reason=req.reason,
            executed_by=membership.user.email if membership.user else "AdminUser",
        )
        return action
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except NotImplementedError as e:
        raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=str(e))
