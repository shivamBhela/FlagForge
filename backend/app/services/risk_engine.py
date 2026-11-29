import math
import uuid
import logging
from typing import Dict, Any, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.base import utc_now
from app.models.guardian import (
    RolloutPolicy,
    RiskAssessment,
    RiskBand,
    PolicyMode,
)
from app.services.dependency_engine import DependencyEngine
from app.services.telemetry_pipeline import TelemetryPipeline

logger = logging.getLogger("risk-engine")


def classify_risk_score(score: float) -> tuple[RiskBand, str]:
    """Map a bounded score to its documented release-safety band and action."""
    if not math.isfinite(float(score)) or score < 0 or score > 100:
        raise ValueError("Risk score must be a finite value between zero and one hundred.")
    if score < 30.0:
        return RiskBand.LOW, "ALLOW_ROLLOUT"
    if score < 50.0:
        return RiskBand.MODERATE, "PROCEED_WITH_CANARY"
    if score < 75.0:
        return RiskBand.HIGH, "MANUAL_APPROVAL_REQUIRED"
    return RiskBand.CRITICAL, "MANUAL_APPROVAL_REQUIRED"


class DeterministicRiskEngine:
    """Calculates deterministic, auditable risk scores (0-100) using configurable mathematical weights."""

    def __init__(self, db: AsyncSession, organization_id: uuid.UUID):
        self.db = db
        self.organization_id = organization_id

    async def get_or_create_policy(
        self,
        project_id: Optional[uuid.UUID] = None,
        create: bool = True,
    ) -> RolloutPolicy:
        """Retrieves active policy or seeds default configuration."""
        stmt = select(RolloutPolicy).where(RolloutPolicy.organization_id == self.organization_id)
        if project_id:
            stmt = stmt.where(RolloutPolicy.project_id == project_id)
        policy = (await self.db.execute(stmt)).scalar_one_or_none()

        if not policy:
            policy = RolloutPolicy(
                organization_id=self.organization_id,
                project_id=project_id,
                name="Default Platform Safety Policy",
                mode=PolicyMode.AUTOMATIC,
                weight_dependency_impact=0.30,
                weight_error_anomaly=0.25,
                weight_latency_anomaly=0.20,
                weight_change_criticality=0.15,
                weight_rollout_velocity=0.10,
                max_error_rate_threshold=0.05,
                max_p95_latency_ms=500.0,
                critical_risk_threshold=75.0,
                min_telemetry_samples=50,
                kill_switch_enabled=True,
            )
            if not create:
                return policy
            self.db.add(policy)
            await self.db.commit()
            await self.db.refresh(policy)

        return policy

    async def evaluate_risk(
        self,
        flag_key: str,
        environment_name: str = "production",
        project_id: Optional[uuid.UUID] = None,
        persist: bool = True,
    ) -> RiskAssessment:
        """Evaluates release risk using the deterministic formula:
        risk = 0.30*dependency_impact + 0.25*error_anomaly + 0.20*latency_anomaly + 0.15*change_criticality + 0.10*rollout_velocity
        """
        policy = await self.get_or_create_policy(project_id, create=persist)

        # 1. Dependency impact component
        dep_engine = DependencyEngine(self.db, self.organization_id)
        blast = await dep_engine.calculate_blast_radius(flag_key)
        dependency_sufficient = bool(blast.get("has_evidence"))
        measured_dependency_impact = float(blast["impact_score"]) if dependency_sufficient else None
        # Missing a dependency graph is an uncertainty penalty, never a zero-risk measurement.
        dependency_score_input = measured_dependency_impact if measured_dependency_impact is not None else 100.0

        # 2. Telemetry metrics component
        telem_pipe = TelemetryPipeline(self.db, self.organization_id)
        telem = await telem_pipe.get_metrics_for_flag(flag_key, environment_name)

        telemetry_sufficient = (
            telem["has_telemetry"]
            and telem["total_requests"] >= policy.min_telemetry_samples
            and telem.get("has_latency_histogram", False)
            and telem.get("avg_p95_ms") is not None
            and math.isfinite(float(telem.get("avg_error_rate", float("nan"))))
            and math.isfinite(float(telem.get("avg_p95_ms", float("nan"))))
            and float(telem.get("avg_error_rate", -1)) >= 0
            and float(telem.get("avg_p95_ms", -1)) >= 0
        )
        if not telemetry_sufficient:
            # Unknown production behavior is not evidence of health. Keep the
            # score deterministic and conservative, and require manual review.
            err_anomaly = 100.0
            lat_anomaly = 100.0
        else:
            # Defensive error threshold handling
            err_thresh = policy.max_error_rate_threshold if (policy.max_error_rate_threshold and policy.max_error_rate_threshold > 0) else 0.05
            err_rate = float(telem["avg_error_rate"])
            err_anomaly = min(100.0, max(0.0, (err_rate / err_thresh) * 100.0))

            # Defensive latency threshold handling
            lat_thresh = policy.max_p95_latency_ms if (policy.max_p95_latency_ms and policy.max_p95_latency_ms > 100.0) else 500.0
            lat_diff = max(1.0, lat_thresh - 100.0)
            p95_val = float(telem["avg_p95_ms"])
            lat_anomaly = min(100.0, max(0.0, ((p95_val - 100.0) / lat_diff) * 100.0))

        # 3. Change criticality & rollout velocity
        is_prod = "prod" in environment_name.lower()
        change_criticality = 80.0 if is_prod else 25.0
        # The current provider sync stores only snapshots, not timestamped rollout transitions.
        # Keep the measured value unavailable and apply a conservative 100/100 model input.
        measured_rollout_velocity = None
        velocity_score_input = 100.0

        weights = [
            policy.weight_dependency_impact,
            policy.weight_error_anomaly,
            policy.weight_latency_anomaly,
            policy.weight_change_criticality,
            policy.weight_rollout_velocity,
        ]
        if any(not math.isfinite(float(weight)) or float(weight) < 0 or float(weight) > 1 for weight in weights):
            raise ValueError("Risk policy weights must be finite values between zero and one.")
        if not math.isclose(sum(weights), 1.0, abs_tol=0.01):
            raise ValueError("Risk policy weights must sum to 1.0.")

        # Deterministic formula calculation
        score = (
            policy.weight_dependency_impact * dependency_score_input
            + policy.weight_error_anomaly * err_anomaly
            + policy.weight_latency_anomaly * lat_anomaly
            + policy.weight_change_criticality * change_criticality
            + policy.weight_rollout_velocity * velocity_score_input
        )
        if math.isnan(score) or math.isinf(score):
            score = 100.0
        else:
            score = round(min(100.0, max(0.0, score)), 2)

        # A critical score remains advisory; rollback has no provider-side
        # concurrency guarantees and still requires a human decision.
        band, action = classify_risk_score(score)

        if not telemetry_sufficient:
            action = "MANUAL_APPROVAL_REQUIRED"

        assessment = RiskAssessment(
            id=uuid.uuid4(),
            created_at=utc_now(),
            updated_at=utc_now(),
            organization_id=self.organization_id,
            project_id=project_id,
            flag_key=flag_key,
            environment_name=environment_name,
            calculated_score=score,
            risk_band=band,
            dependency_score=round(dependency_score_input, 2),
            error_anomaly_score=round(err_anomaly, 2),
            latency_anomaly_score=round(lat_anomaly, 2),
            criticality_score=round(change_criticality, 2),
            velocity_score=measured_rollout_velocity,
            factors={
                "affected_services": blast.get("affected_services", []),
                "dependency_impact": {
                    "value": measured_dependency_impact,
                    "score_input": dependency_score_input,
                    "evidence_status": "SUFFICIENT" if dependency_sufficient else "INSUFFICIENT",
                    "affected_components": blast.get("affected_components", []),
                    "affected_services": blast.get("affected_services", []),
                },
                "error_rate": telem.get("avg_error_rate") if telemetry_sufficient else None,
                "p95_ms": telem.get("avg_p95_ms") if telemetry_sufficient else None,
                "policy_mode": policy.mode.value,
                "telemetry_confidence": "SUFFICIENT" if telemetry_sufficient else "INSUFFICIENT",
                "telemetry_request_count": telem.get("total_requests", 0),
                "telemetry_window_count": telem.get("samples_count", 0),
                "telemetry_evidence": {
                    "source": "tenant_telemetry_aggregates",
                    "status": "SUFFICIENT" if telemetry_sufficient else "INSUFFICIENT",
                    "request_count": telem.get("total_requests", 0),
                    "window_count": telem.get("samples_count", 0),
                },
                "change_criticality": {
                    "score_input": change_criticality,
                    "basis": "Environment-name heuristic: production-like environments receive a higher review score.",
                    "environment_name": environment_name,
                },
                "rollout_velocity": {
                    "value": measured_rollout_velocity,
                    "score_input": velocity_score_input,
                    "evidence_status": "INSUFFICIENT",
                    "reason": "Timestamped rollout transitions are not stored; current synchronized state is not rollout history.",
                },
                "model": {
                    "version": "deterministic-risk-v2",
                    "weights": {
                        "dependency_impact": policy.weight_dependency_impact,
                        "error_anomaly": policy.weight_error_anomaly,
                        "latency_anomaly": policy.weight_latency_anomaly,
                        "change_criticality": policy.weight_change_criticality,
                        "rollout_velocity": policy.weight_rollout_velocity,
                    },
                },
                "rollback_available": False,
            },
            recommended_action=action,
        )
        if persist:
            self.db.add(assessment)
            await self.db.commit()
            await self.db.refresh(assessment)
        return assessment
