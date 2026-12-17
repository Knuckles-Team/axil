# AXIL-RELEASE — Release

Owner: autoversioner. Cross-repo IDs: none.

## Delivery mapping

Component: release
Part: geniusbot.release — Release

## User Scenarios & Testing

### User Story 1 - Release with one version (Priority: P1)

A maintainer cuts a release. The version must be the same in every file that carries it, so a published package and its lock never disagree.

**Acceptance Scenarios**:

1. **Given** a repository whose places agree, **When** the maintainer bumps the version, **Then** every place carries the new version.
2. **Given** a place that disagrees, **When** the maintainer checks, **Then** the command names that place and exits 1.

### Edge Cases

- A file that duplicated the version is deleted or reads it from the installed package metadata.

## Requirements

- **FR-001**: One source holds the version and one tool changes it everywhere. Rows: `AXIL-RELEASE-R001.1`.

## Success Criteria

- **SC-001**: After a bump, `autoversioner check` exits 0. Rows: `AXIL-RELEASE-R001.1`.

## Assumptions

- `autoversioner` is installed from the package index.
