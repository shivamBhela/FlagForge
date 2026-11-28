"use client";

import React, { useEffect, useState } from "react";
import { useAuth } from "@/lib/auth-context";
import { api } from "@/lib/api";
import {
  ShieldAlert,
  AlertTriangle,
  Lock,
  Zap,
  Sliders,
  Radio,
} from "lucide-react";

export default function ReleaseGuardianPage() {
  const { currentOrg } = useAuth();
  const [policy, setPolicy] = useState<any | null>(null);
  const [riskAssessment, setRiskAssessment] = useState<any | null>(null);
  const [selectedFlag, setSelectedFlag] = useState("checkout_v2_redesign");
  const [evaluating, setEvaluating] = useState(false);

  const loadData = async () => {
    if (!currentOrg) return;
    try {
      const pol = await api.guardian.getPolicy(currentOrg.id);
      setPolicy(pol);
      const risk = await api.guardian.evaluateRisk(currentOrg.id, selectedFlag);
      setRiskAssessment(risk);
    } catch (e) {
      // Ignore
    }
  };

  useEffect(() => {
    if (!currentOrg) return;
    let ignore = false;
    const fetchData = async () => {
      try {
        const pol = await api.guardian.getPolicy(currentOrg.id);
        const risk = await api.guardian.evaluateRisk(currentOrg.id, selectedFlag);
        if (!ignore) {
          setPolicy(pol);
          setRiskAssessment(risk);
        }
      } catch {
        // Keep the last successful assessment visible when a refresh fails.
      }
    };
    void fetchData();
    return () => {
      ignore = true;
    };
  }, [currentOrg, selectedFlag]);

  const weights = riskAssessment?.factors?.model?.weights || {};
  const weightPercent = (key: string, fallback: number) =>
    Math.round(((weights[key] ?? fallback) as number) * 100);
  const telemetrySufficient = riskAssessment?.factors?.telemetry_confidence === "SUFFICIENT";
  const dependencyEvidence = riskAssessment?.factors?.dependency_impact;
  const velocityEvidence = riskAssessment?.factors?.rollout_velocity;

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-[#1e293b]">
        <div>
          <h1 className="text-xl font-bold text-white flex items-center gap-2">
            <ShieldAlert className="w-5 h-5 text-emerald-400" />
            <span>Release Guardian & Deterministic Safety Engine</span>
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Deterministic risk evaluation and policy review. Remote rollback is disabled; risk remains advisory in every policy mode.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <span className="text-[11px] px-2.5 py-1 rounded-full font-mono bg-[#151e2e] text-slate-300 border border-[#1e293b]">
            Policy: {policy?.mode || "MONITOR"} (advisory only)
          </span>
          <span className="text-[11px] px-2.5 py-1 rounded-full bg-amber-500/10 text-amber-400 border border-amber-500/20">
            Rollback unavailable
          </span>
        </div>
      </div>

      <div className="p-3 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-300 text-xs flex items-center gap-2">
        <AlertTriangle className="w-4 h-4 shrink-0" />
        <span>No remote flag change will be attempted. Risk results are advisory and do not authorize a rollback.</span>
      </div>

      {/* Risk Score Spotlight */}
      {riskAssessment && (
        <div className="p-6 rounded-2xl bg-[#0c121e] border border-[#1e293b] flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="space-y-2">
            <div className="flex items-center gap-2">
              <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Deterministic Risk Score — {selectedFlag}
              </span>
              <span
                className={`text-[10px] px-2 py-0.5 rounded font-bold uppercase border ${
                  riskAssessment.risk_band === "LOW"
                    ? "bg-emerald-500/10 text-emerald-400 border-emerald-500/20"
                    : riskAssessment.risk_band === "MODERATE"
                    ? "bg-blue-500/10 text-blue-400 border-blue-500/20"
                    : "bg-rose-500/10 text-rose-400 border-rose-500/20"
                }`}
              >
                {riskAssessment.risk_band} RISK
              </span>
            </div>
            <div className="text-4xl font-extrabold text-white">
              {riskAssessment.calculated_score}{" "}
              <span className="text-sm text-slate-500 font-normal">/ 100</span>
            </div>
            <p className="text-xs text-slate-400">
              Action Recommendation: <strong className="text-white">{riskAssessment.recommended_action}</strong>
            </p>
            <p className={`text-xs mt-2 ${riskAssessment.factors?.telemetry_confidence === "SUFFICIENT" ? "text-emerald-400" : "text-amber-400"}`}>
              Telemetry confidence: {riskAssessment.factors?.telemetry_confidence || "Unknown"}
              {riskAssessment.factors?.telemetry_request_count !== undefined && ` (${riskAssessment.factors.telemetry_request_count} requests)`}
            </p>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 text-center text-xs font-mono">
            <div className="p-3 rounded-lg bg-[#151e2e] border border-[#1e293b]">
              <div className="text-slate-400 text-[10px]">Dependency ({weightPercent("dependency_impact", 0.30)}%)</div>
              <div className="text-white font-bold mt-1">{dependencyEvidence?.value ?? "Unavailable"}</div>
              <div className="text-slate-500 text-[9px] mt-1">Score input: {dependencyEvidence?.score_input ?? riskAssessment.dependency_score}; {dependencyEvidence?.evidence_status || "unknown"} evidence</div>
            </div>
            <div className="p-3 rounded-lg bg-[#151e2e] border border-[#1e293b]">
              <div className="text-slate-400 text-[10px]">Error anomaly ({weightPercent("error_anomaly", 0.25)}%)</div>
              <div className="text-white font-bold mt-1">{telemetrySufficient ? riskAssessment.error_anomaly_score : "Unavailable"}</div>
              <div className="text-slate-500 text-[9px] mt-1">{telemetrySufficient ? `Measured score: ${riskAssessment.error_anomaly_score}` : `Conservative score input: ${riskAssessment.error_anomaly_score}`}</div>
            </div>
            <div className="p-3 rounded-lg bg-[#151e2e] border border-[#1e293b]">
              <div className="text-slate-400 text-[10px]">Latency anomaly ({weightPercent("latency_anomaly", 0.20)}%)</div>
              <div className="text-white font-bold mt-1">{telemetrySufficient ? riskAssessment.latency_anomaly_score : "Unavailable"}</div>
              <div className="text-slate-500 text-[9px] mt-1">{telemetrySufficient ? `Measured score: ${riskAssessment.latency_anomaly_score}` : `Conservative score input: ${riskAssessment.latency_anomaly_score}`}</div>
            </div>
            <div className="p-3 rounded-lg bg-[#151e2e] border border-[#1e293b]">
              <div className="text-slate-400 text-[10px]">Criticality ({weightPercent("change_criticality", 0.15)}%)</div>
              <div className="text-white font-bold mt-1">{riskAssessment.criticality_score}</div>
              <div className="text-slate-500 text-[9px] mt-1">{riskAssessment.factors?.change_criticality?.basis || "Environment heuristic"}</div>
            </div>
            <div className="p-3 rounded-lg bg-[#151e2e] border border-[#1e293b]">
              <div className="text-slate-400 text-[10px]">Rollout velocity ({weightPercent("rollout_velocity", 0.10)}%)</div>
              <div className="text-white font-bold mt-1">{velocityEvidence?.value ?? "Unavailable"}</div>
              <div className="text-slate-500 text-[9px] mt-1">Conservative score input: {velocityEvidence?.score_input ?? riskAssessment.velocity_score}; {velocityEvidence?.evidence_status || "insufficient"} evidence</div>
            </div>
          </div>
        </div>
      )}

      <div className="p-6 rounded-xl bg-[#0c121e] border border-[#1e293b] space-y-3">
        <h2 className="text-base font-bold text-white flex items-center gap-2">
          <Lock className="w-4 h-4 text-amber-400" />
          <span>Safety boundary</span>
        </h2>
        <p className="text-xs text-slate-400">
          The API stores risk and policy records. Provider mutation, state snapshots, and verified rollback are not available; no policy mode changes a remote flag.
        </p>
      </div>
    </div>
  );
}
