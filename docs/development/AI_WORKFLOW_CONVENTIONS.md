# AI Workflow Conventions

These notes complement the canonical [PROJECT_RULES.md](../../PROJECT_RULES.md). Keep guidance model-independent and subordinate to the canonical rules.

## Plan at the scale of the request

- Handle ordinary work directly with one focused plan when useful.
- Do not create phases, waves or roadmaps by default.
- Use a roadmap only when requested or when a genuinely large milestone has real dependencies.
- Add dependency groups only when they clarify ordering or safe parallel work.

## Use helpers deliberately

- Work directly for a contained change.
- Delegate only when requested or when independent work materially benefits from parallel help.
- Review actual helper output and repeat relevant verification before accepting changes.

## Preserve evidence and safety

- Inspect repository state and references before editing or moving files.
- Verify with the narrowest meaningful tests, then run related regression checks.
- Distinguish real integrations, mocks, synthetic data and historical checks.
- Keep credentials, local configuration and generated test artifacts out of Git.
- Never claim a test, integration or deployment passed without current evidence.

## Project context

- `.gsd/` contains the project's state, requirements, roadmap and historical planning notes.
- `.gemini/` contains optional Gemini-specific instructions.
- Bundled Antigravity workflow and subagent-definition directories are intentionally not part of this repository.
- Tool-specific notes in `docs/development/ai-adapters/` must not override `PROJECT_RULES.md`.
