import math
from typing import Any, Dict, Optional


class HybridAIExplanationEngine:
    """Creates a deterministic advisory explanation from explicitly supplied evidence."""

    @staticmethod
    def generate_incident_explanation(
        flag_key: str,
        environment_name: str,
        score: Optional[float],
        factors: Dict[str, Any],
    ) -> Dict[str, Any]:
        telemetry_available = bool(factors.get("telemetry_available"))
        services = sorted(set(factors.get("affected_services") or []))
        evidence = []
        missing = []

        if telemetry_available:
            evidence.append({
                "source": "tenant_telemetry_aggregates",
                "request_count": factors.get("request_count"),
                "error_rate": factors.get("error_rate"),
                "p95_ms": factors.get("p95_ms"),
                "window_count": factors.get("window_count"),
            })
        else:
            missing.append("No matching telemetry observations are available.")

        valid_score = score is not None and math.isfinite(float(score))
        if valid_score:
            score = float(score)
            evidence.append({
                "source": "tenant_risk_assessments",
                "assessment_id": factors.get("risk_assessment_id"),
                "risk_score": score,
                "risk_band": factors.get("risk_band"),
                "factors": factors.get("risk_factors") or {},
            })
        else:
            score = None
            missing.append("No saved risk assessment is available for this flag and environment.")

        incident_record = factors.get("incident")
        if incident_record:
            evidence.append({"source": "tenant_incidents", **incident_record})
        else:
            missing.append("No matching incident record is available.")

        if services:
            evidence.append({"source": "tenant_telemetry_aggregates", "affected_services": services})
        else:
            missing.append("Affected services could not be established from matching telemetry.")

        if score is None and not telemetry_available:
            summary = (
                f"Insufficient evidence to explain flag '{flag_key}' in '{environment_name}'. "
                "No matching telemetry or saved risk assessment is available."
            )
        elif score is None:
            summary = (
                f"Evidence is available for flag '{flag_key}' in '{environment_name}', "
                "but no saved risk score is available. Review the evidence and missing items below."
            )
        else:
            summary = (
                f"The latest saved assessment for flag '{flag_key}' in '{environment_name}' "
                f"scored {score:.2f}/100. This is a deterministic advisory result, not a causal finding."
            )

        recommendations = []
        if not telemetry_available:
            recommendations.append("Ingest authenticated telemetry for this flag and environment before interpreting runtime health.")
        if not valid_score:
            recommendations.append("Run Release Guardian after verifying the selected flag and environment.")
        if services:
            recommendations.append(f"Review telemetry observations for: {', '.join(services)}.")
        if not services:
            recommendations.append("Add trace or metric attribution before concluding which services are affected.")
        if not incident_record:
            recommendations.append("Record an incident with the observed event details if an incident occurred.")

        return {
            "flag_key": flag_key,
            "environment": environment_name,
            "risk_score": score,
            "risk_score_source": "tenant_risk_assessments" if valid_score else None,
            "summary": summary,
            "affected_services": services,
            "evidence": evidence,
            "missing_evidence": missing,
            "recommended_actions": recommendations,
            "explanation_type": "DETERMINISTIC",
            "ai_mode": "DETERMINISTIC_EVIDENCE_BASED",
            "is_authoritative": False,
            "advisory_only": True,
        }
