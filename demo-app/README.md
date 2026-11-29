# FlagForge Demo Application

The Demo Application is a containerized microservice that simulates real-world feature flag evaluation traffic, OpenTelemetry metric generation, and synthetic dependency topologies.

---

## Purpose

When evaluating or demonstrating FlagForge locally without an active production microservice fleet:
1. It exercises the FlagForge feature-flag evaluation workflow.
2. It generates trace and metric data (latency, error rates, invocation counts) instrumented with the OpenTelemetry SDK.
3. It exports OTLP telemetry via gRPC / HTTP to the local OpenTelemetry Collector, which forwards tenant-attributed metrics to the FlagForge Backend.

---

## Architecture & Instrumentation

- **Language:** Python 3.11+
- **Telemetry:** `opentelemetry-api`, `opentelemetry-sdk`, `opentelemetry-exporter-otlp`
- **Simulation Loop:** A continuous, configurable worker that periodically evaluates seeded feature flags (`payment_v2`, `dark_mode`, `ai_recommendations`, `new_checkout_flow`).
- **Failure Injection:** Simulates transient error spikes and latency regressions based on simulated flag rollout percentages.

---

## Running the Demo App

### In Docker Compose (Recommended)
The demo app runs automatically as part of the `observability` and `full` profiles in Docker Compose:
```bash
docker compose --profile full up -d demo-app
```

### Standalone Local Execution
```bash
cd demo-app
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt  # If requirements file exists, or install opentelemetry packages
python main.py
```

### Environment Variables
- `OTEL_EXPORTER_OTLP_ENDPOINT`: URL of the OpenTelemetry Collector (default: `http://localhost:4318/v1/metrics`).
- `SERVICE_NAME`: Service identity reported in telemetry (default: `flagforge-demo-app`).
- `ORGANIZATION_ID`: Tenant ID to attribute telemetry data to in multi-tenant environments.
