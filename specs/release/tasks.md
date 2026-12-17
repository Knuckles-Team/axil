# AXIL-RELEASE — Implementation tasks

Governing spec: [spec.md](spec.md). Design: [plan.md](plan.md). Rows: [requirements.md](requirements.md).

- [x] T001 [US1] AXIL-RELEASE-R001.1 Keep the version in `pyproject.toml` only. The `autoversioner` command changes every place that carries it, the lock records the same value, and the bound test in `tests/test_init_dynamics.py` fails when the two disagree or a retired bump configuration file returns.
