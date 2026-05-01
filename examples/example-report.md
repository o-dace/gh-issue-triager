# Triage report for `owner/example-repo`

**Summary:** 3 bug, 2 feature, 1 question (6 issues total)

| Priority | Kind | # | Title | Duplicate of | Rationale |
|:---|:---|---:|:---|:---:|:---|
| high | bug | [#42](https://example.com/42) | App crashes when CSV file is empty | — | Stack trace in body indicates an unhandled IndexError on empty input. |
| high | bug | [#47](https://example.com/47) | NullPointerException on startup with custom config | — | Crash on startup is a release-blocking severity. |
| medium | bug | [#51](https://example.com/51) | App crashes opening empty file (regression) | #42 | Same reproduction steps and stack trace as #42. |
| medium | feature | [#39](https://example.com/39) | Add dark mode toggle | — | Cosmetic enhancement; no impact on existing workflows. |
| medium | feature | [#48](https://example.com/48) | Support exporting to Parquet | — | Useful for data-pipeline users; non-blocking. |
| low | question | [#44](https://example.com/44) | How do I configure the cache directory? | — | Likely docs gap; no code change needed. |
