# AXIL-RELEASE — Test specification

Governing spec: [spec.md](spec.md).

## Row test entries

- `AXIL-RELEASE-R001.1`: `tests/test_init_dynamics.py::test_version_format` observes that the version is read from one source.

## Failure modes

| Row | Invalid input | Missing dependency | Concurrency or race | Partial failure | Retry and idempotency | Timeout or limit | Authz boundary | Upgrade, migration, rollback |
|---|---|---|---|---|---|---|---|---|
| `AXIL-RELEASE-R001.1` | n/a: the version comes from the project metadata | n/a: the test needs no other package | n/a: one process reads files | n/a: the test writes nothing | n/a: a read repeats identically | n/a: local files only | n/a: no principal is served | n/a: no stored state |
