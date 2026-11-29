# Source-scanning example

This source-only project demonstrates how FlagForge finds literal Python and TypeScript feature-flag calls and reports a dynamic key without guessing its value. It uses a small mock client interface and has no credentials or runtime installation requirements.

## Files

- src/checkout.ts calls two Flagsmith-style feature checks, including a variable key.
- src/refunds.py shows a Python Flagsmith-style feature check.

From the FlagForge repository root:

    python cli/flagforge_cli.py scan examples/flagforge-feature-flag-sample
    python cli/flagforge_cli.py dependencies

The scan reads files as text and never executes them. Expected literal keys include checkout_v2_redesign and instant_refunds; the variable reference is labeled dynamic. See docs/MULTI_REPO_SCANNING_REPORT.md for the separately measured public-repository scans.