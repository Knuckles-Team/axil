# AXIL-RELEASE — Requirements

Governing spec: [spec.md](spec.md).

| ID | Requirement | Acceptance |
|---|---|---|
| `AXIL-RELEASE-R001` | **One version, changed by one tool (rollup).** The repository carries its version in one source and `autoversioner` changes every place that mirrors it. Depends: AXIL-RELEASE-R001.1. | Rolls up its child rows. |
| `AXIL-RELEASE-R001.1` | **The version has one source and one tool.** The version lives in the project metadata and `autoversioner` keeps every other place equal. Trigger: When a maintainer runs `autoversioner bump` or `autoversioner check`. Outcome: every place that carries the version agrees, or the command names the place that does not. Refuses: DRIFT. Caller chain: `pyproject.toml` version → `autoversioner bump` → every place; `axil/__init__.py` reads the installed metadata. Shape: `pyproject.toml`, `uv.lock`, `axil/__init__.py`. Depends: none. | `tests/test_init_dynamics.py::test_version_format` |
