# FlagForge CLI

The companion CLI gives developers a terminal workflow for source inspection and read-only release checks. For provider commands it delegates to the [official Flagsmith CLI](https://github.com/Flagsmith/flagsmith-cli); FlagForge is not an upstream plugin or fork.

## Install

Install the official Flagsmith CLI separately for provider commands, then install FlagForge from the repository root:

    python -m pip install -e ./cli
    flagforge --help

The CLI package requires Python 3.11+. It does not install the official provider CLI or configure your credentials automatically.

## Commands

    flagforge init [--api-url URL]
    flagforge doctor
    flagforge flags list
    flagforge flags inspect NAME
    flagforge flags audit
    flagforge scan [PATH]
    flagforge scan-repo https://github.com/OWNER/REPOSITORY [--ref BRANCH_TAG_OR_SHA]
    flagforge dependencies
    flagforge diff SOURCE TARGET [--no-input]
    flagforge sync --dry-run
    flagforge risk assess --flag KEY [--environment NAME]
    flagforge cleanup preview
    flagforge monitor
    flagforge report [--path PATH] [--format json|markdown]
    flagforge github pr

### Source scanning

Scan local code and a public GitHub repository without running its contents:

    flagforge scan ./src
    flagforge scan-repo https://github.com/Flagsmith/flagsmith-js-client
    flagforge scan-repo https://github.com/Flagsmith/flagsmith-js-client --ref 0123456789abcdef0123456789abcdef01234567
    flagforge report --path ./src --format markdown

The scanner supports Python AST and JavaScript/TypeScript patterns for the Flagsmith client APIs covered by tests. Literal references include path and line; dynamic calls are labeled unresolved instead of assigning a guessed key. Generated/dependency directories, environment files, large files and unsafe archive paths are excluded.

GitHub archive scanning uses HTTPS GitHub zipballs and bounded downloads. Public repositories do not require credentials when GITHUB_TOKEN is unset. Use --ref with a branch, tag or commit to pin a scan; a full commit SHA makes the input reproducible. Private repository access has not been independently verified; never place a token in a repository URL or commit. The optional GITHUB_TOKEN environment variable must be narrowly scoped and is never printed by FlagForge.

### Flagsmith provider workflows

Flagsmith reads and environment comparisons use the official CLI's supported commands and local authentication. The diff command compares source and target enabled/value state without changing either environment. If keys are not set through the expected environment variables, an interactive prompt hides them; automation can use --no-input to fail without prompting.

    flagforge flags list
    flagforge flags inspect checkout_v2_redesign
    flagforge diff Development Staging --no-input
    flagforge sync --dry-run

The CLI does not mutate feature flags. Sync is dry-run only. The repository's actual Flagsmith authentication and synchronization state is documented in the dated verification report.

### Other commands

- dependencies builds file edges only from found literal references.
- cleanup preview is informational and does not edit source files.
- risk assess and monitor need FlagForge API context through environment configuration.
- github pr explains the reviewed workflow; it does not create a PR.

## Tests

From the repository root:

    python -m unittest discover -s cli/tests -v

Tests cover command parsing, source patterns, dynamic references, comments, generated/secrets exclusions, archive traversal and URL validation, mocked provider environment comparison, and credential redaction. They do not prove live provider or private repository connectivity.
