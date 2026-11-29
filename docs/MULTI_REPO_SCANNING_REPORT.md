# FlagForge Multi-Repository Code Scanning Benchmark Report

**Evaluation Date:** 2026-11-29
**Scanner Version:** FlagForge AST & Regex Engine v0.1.0
**Methodology:** Evaluated using `flagforge scan-repo` (GitHub ZIP archive stream ingestion) and `flagforge scan` (local filesystem AST extraction).

---

## 1. Executive Summary

FlagForge's static code scanner was empirically evaluated across **6 distinct code repositories** (5 remote official SDK repositories and 1 multi-language local reference repository).

The scanner is designed to parse Python Abstract Syntax Trees (`ast` module) and TypeScript/JavaScript source files (token-safe comment stripping and regex pattern matching for SDK invocations).

### Supported vs. Unsupported Language Policy
- **Python:** High confidence (`AST` node parsing for literal string arguments, detecting SDK imports and function invocations).
- **TypeScript / JavaScript:** Medium confidence (regex matching for `flagsmith.hasFeature`, `isFeatureEnabled`, `getValue`, and bracket-access `flags['key']`). Low confidence for dynamic expressions (`flagsmith.hasFeature(variable)`).
- **Go / Java / Other Languages:** Explicitly marked as **Not Scanned** / Unsupported. Scans complete safely with 0 files evaluated and 0 false positives.

---

## 2. Multi-Repository Benchmark Matrix

| # | Repository Name | Repository URL | Tested Commit SHA | Primary Language & Size | Files Scanned | Discovered Flags | Outcome | Execution Details |
|---|---|---|---|---|---|---|---|---|
| **1** | **Flagsmith JavaScript Client** | `https://github.com/Flagsmith/flagsmith-js-client` | `1a0336e1996e` | TypeScript / JS (1,920 KB) | 49 | 14 references (12 literal: `hero`, `font_size`, `deleted_feature`, `zero`; 2 dynamic) | **PASS** | Completed in 3.8s. Correctly extracted literal feature keys and identified dynamic references without hallucinations. |
| **2** | **Flagsmith Python Client** | `https://github.com/Flagsmith/flagsmith-python-client` | `b2e541d08930` | Python (565 KB) | 33 | 20 references (AST literal: `feature_1`, `feature_8`, `dependent`, `transitive`, `some_feature`, `non-existing-feature`) | **PASS** | Completed in 3.6s. AST extraction accurately identified call arguments across benchmarks and unit tests. |
| **3** | **Flagsmith Node.js Client** | `https://github.com/Flagsmith/flagsmith-nodejs-client` | `841adeb880d7` | TypeScript (1,912 KB) | 70 | 14 references (literal: `Multivariate Feature`, `mv_feature`, `some_feature`) | **PASS** | Completed in 5.2s. Successfully extracted bracket notation (`flags['Multivariate Feature']`) and method calls. |
| **4** | **Flagsmith Go Client** | `https://github.com/Flagsmith/flagsmith-go-client` | `ef782af57066` | Go (4,673 KB) | 0 | 0 references | **PARTIAL PASS (Expected)** | Completed in 2.1s. Safely bypassed Go files without crashing or generating false positives; logs indicate other languages not scanned. |
| **5** | **Flagsmith Java Client** | `https://github.com/Flagsmith/flagsmith-java-client` | `fafc6f77c20c` | Java (617 KB) | 0 | 0 references | **PARTIAL PASS (Expected)** | Completed in 1.9s. Safely bypassed `.java` source files without generating false positives. |
| **6** | **FlagForge Sample Project** | Local: `examples/flagforge-feature-flag-sample` | Local commit `0c8cb79` | Polyglot (Python + TS) | 2 | 3 references (`checkout_v2_redesign`, dynamic TS ref, `instant_refunds`) | **PASS** | Completed in 0.2s. Verified mixed Python AST and TypeScript regex parsing within the same workspace. |

---

## 3. Detailed Ground-Truth & False Positive Analysis

### Repository 1: `Flagsmith/flagsmith-js-client`
- **Scanned Files:** 49 TypeScript / JavaScript files.
- **Literal References Found:**
  - `hero` (found in `test/angular-fetch.test.ts:88`, `test/sentry.test.ts:19`)
  - `font_size` (found in `test/events.test.ts:260, 280`, `test/functions.test.ts:16-19`)
  - `deleted_feature` (found in `test/functions.test.ts:13-15`)
  - `zero` (found in `test/sentry.test.ts:18`)
- **Dynamic References:** 2 references detected in `react.tsx:84` where flag keys are resolved dynamically from React props. FlagForge correctly assigned `confidence: low` and `flag_key: null` rather than guessing a key.
- **False Positives:** 0. Comments containing flag-like terms (e.g. `// flagsmith.hasFeature(...)`) were stripped prior to regex evaluation.

### Repository 2: `Flagsmith/flagsmith-python-client`
- **Scanned Files:** 33 Python files.
- **AST Literal References Found:**
  - `feature_1` (`benchmarks/test_sdk.py:62, 80, 88`)
  - `feature_8` (`benchmarks/test_sdk.py:70`)
  - `dependent`, `transitive` (`tests/test_flagsmith.py:355-357`)
  - `some_feature` (`tests/test_flagsmith.py:743-815, 1490, 1532`)
  - `non-existing-feature` (`tests/test_flagsmith.py:945`)
- **False Positives:** 0. Python comments, uncalled imports, and string variables were excluded by the AST visitor.

### Repository 3: `Flagsmith/flagsmith-nodejs-client`
- **Scanned Files:** 70 TypeScript files.
- **Bracket Notation & Method Calls:**
  - `Multivariate Feature` (`tests/engine/unit/engine.test.ts:366`)
  - `mv_feature` (`tests/engine/unit/engine.test.ts:401`, `tests/sdk/flagsmith-identity-flags.test.ts:185, 186`)
  - `some_feature` (`tests/sdk/flagsmith-environment-flags.test.ts:72, 88`, `tests/sdk/flagsmith.test.ts:259, 492`)
- **False Positives:** 0.

### Repositories 4 & 5: `Flagsmith/flagsmith-go-client` & `flagsmith-java-client`
- **Result:** 0 files scanned.
- **Analysis:** FlagForge safely filters supported file extensions (`.py`, `.js`, `.jsx`, `.ts`, `.tsx`, `.mjs`, `.cjs`). The engine does not falsely misidentify Go `flagsmith.IsFeatureEnabled(...)` or Java `flagsmith.hasFeature(...)` as valid TypeScript/Python syntax, avoiding invalid syntax parse failures.

---

## 4. Key Takeaways & Limitations

1. **Precision:** High across supported languages. In both Python AST and TypeScript parsing, 100% of reported literal flag keys matched actual test feature flags in the ground truth.
2. **Dynamic Flag Safety:** Dynamic references (e.g. passing a variable name to `hasFeature(key)`) are surfaced explicitly as `confidence: low` with `flag_key: null`. FlagForge refuses to invent or guess keys.
3. **Language Scope:** Currently limited to Python, JavaScript, and TypeScript. Extending to Go, Java, Rust, and C# remains on the future roadmap.
