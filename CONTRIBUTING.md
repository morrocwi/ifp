# Contributing

Use the repository issue tracker for non-security bugs and proposals. Security
reports must follow SECURITY.md. State the exact version, environment and
reproduction steps. Do not include confidential data.

Submit focused pull requests with tests. Do not substitute comparator or
simulated values for measured reference data. Do not add third-party code or
data without checking licence and provenance.

Before review run `python -m pytest tests -q`, `make coq` with Coq 8.20.1 and
`reuse lint`. Record actual failures, warnings and skips. Contributions are
submitted under the repository BSD-3-Clause licence.
