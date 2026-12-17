# AXIL-RELEASE — Implementation plan

Governing spec: [spec.md](spec.md). Rows: [requirements.md](requirements.md).

## Summary

The repository keeps its version in the project metadata. `autoversioner` reads that source, finds every mirror from metadata, and changes them together.

## Technical Context

- **Language/Version**: as the repository.
- **Primary Dependencies**: `autoversioner`, a command run at release time.
- **Storage**: the files of this repository.
- **Testing**: the bound test.
- **Target Platform**: as the repository.
- **Project Type**: as the repository.
- **Performance Goals**: not applicable.
- **Constraints**: none.
- **Scale/Scope**: one repository.

## Constitution Check

The repository constitution adds no rule against one version source; the change passes.

## Project Structure

The change edits the files named in the row Shape.

## Phase 0: Research

The unknowns and their resolutions are in [research.md](research.md).

## Phase 1: Design

- **Owner.** This repository owns its version; `autoversioner` owns the arithmetic.
- **Cohesion.** One source, one tool.
- **Dependency direction.** The repository does not import `autoversioner`.
- **Interface depth.** One command.
- **Special cases.** None.
- **State.** None.
- **Environment.** A maintainer machine or a release job.

## Phase 2: Task approach

Tasks follow the rows.

## Complexity Tracking

none

## Build contract

The repository gates and the bound test must pass.

## Production caller chain

`pyproject.toml` version → `autoversioner bump` → every place; `axil/__init__.py` reads the installed metadata.

## Cross-repo seams

none
