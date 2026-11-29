# Multi-Repository Scanner Evaluation

**Run date:** 2026-11-29\
**FlagForge source commit:** `845285f1d77d196d49f4b26af0792012fe256c2d`\
**Method:** Download and scan each public repository archive at a pinned full commit SHA. Repository source was scanned as data; it was not executed.

## Results

| Repository | Language | Pinned upstream SHA | Archive | Supported files | References (literal / dynamic) | Unique literal keys | Elapsed |
| --- | --- | --- | ---: | ---: | ---: | --- | ---: |
| `Flagsmith/flagsmith-js-client` | TypeScript | `1a0336e1996e02d9fbebfe7d7085afb94237406d` | 11,161 kB | 49 | 12 / 2 | `deleted_feature`, `font_size`, `hero`, `zero` | 1.57 s |
| `Flagsmith/flagsmith-python-client` | Python | `b2e541d089303cb4cd3493a74665fa4964ac9472` | 565 kB | 33 | 20 / 0 | `dependent`, `feature_1`, `feature_8`, `non-existing-feature`, `some_feature`, `transitive` | 1.39 s |
| `Flagsmith/flagsmith-nodejs-client` | TypeScript | `841adeb880d75829ab0e034a69a4041bdfa6da16` | 1,912 kB | 70 | 14 / 0 | `Multivariate Feature`, `mv_feature`, `some_feature` | 1.75 s |
| `Flagsmith/flagsmith-go-client` | Go | `ef782af57066cbe705314af6812e5a198acdc1e3` | 4,673 kB | 0 | 0 / 0 | — | 1.24 s |
| `Flagsmith/flagsmith-java-client` | Java | `fafc6f77c20c927b42e2a664b9775c6017a57faa` | 617 kB | 0 | 0 / 0 | — | 1.25 s |

The local polyglot sample scanned 2 supported files and returned the literal references `checkout_v2_redesign` and `instant_refunds`, plus one dynamic reference whose key cannot be determined statically.

## Reproduction

From the repository root, run the CLI against a full immutable upstream commit SHA:

```powershell
python cli/flagforge_cli.py --json scan-repo https://github.com/Flagsmith/<repository> --ref <full-commit-sha>
```

The exact source revision matters: repository default branches move over time. Public archive requests were retried without the inherited GitHub token after the token-backed request was rejected by GitHub. No token value was printed or recorded. The anonymous public archive requests succeeded.

## Interpretation and limits

- These are reproducibility and capability observations, not a precision/recall benchmark. No complete manually verified ground-truth dataset was constructed, so accuracy, recall, and false-positive rates are not claimed.
- The scanner reported no supported source files or references in the sampled Go and Java repositories. This reflects current language coverage, not proof that those repositories contain no feature-flag references.
- Dynamic references are reported separately because their runtime key cannot be inferred from a static source scan.
- Archive sizes and elapsed times are observations from this run and can vary by network, host, and upstream archive state.
- Scanning public upstream repositories is not a live Flagsmith connection or synchronization test.
