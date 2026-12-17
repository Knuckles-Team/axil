# AXIL-RELEASE — Research

## Grounding

- Existing row: AXIL-RELEASE-R001.
- Caller: `axil/__init__.py:1` reads the installed package metadata.

## Assumptions

- A-1: A duplicate of the version is derived or deleted. Status: decided D-1. Decision: delete it or read the installed metadata.

## Decisions

- D-1: A copy of the version in a second file drifts. It is deleted, or it reads the package metadata, so the tool has one place to change.

## Gap sweep

- crud: n/a: the tool edits files and keeps no records.
- consumers: n/a: no other repository reads this version through a file.
- config: AXIL-RELEASE-R001.1 (the one source).
- docs: n/a: the README links the package badge, not a version line.
- observability: n/a: the command prints its result.
- security-privacy: n/a: local files only.
- performance: n/a: one repository.
- deploy: n/a: a tag publishes through the shared pipeline.
- non-goals: n/a: versions across repositories belong to repository-manager.

## Contradictions

- same-repo: none found.
- cross-repo-index: none found with pipelines-hook spec-id-index.
- constitution: none found.
- ecosystem-boundaries: none found.

## Alternatives

- Keep a bump configuration file. Rejected: it duplicated the version and drifted.

## Review

- Author: an agent run on 2026-12-17.
- Reviewer: owner review pending; a different reviewer runs spec-red-team.
- R-1: the rollup needs a bound test. Closed by: AXIL-RELEASE-R001.1
