# Axil

<p align="center">
  <img src="docs/assets/brands/axil-logo-v1.png" alt="Axil logo" width="220">
</p>

<p align="center">
  <b>The desktop cockpit for Arbora.</b><br>
  <sub>A unified, visual control deck over the Arbora multi-agent ecosystem.</sub>
</p>

[![GitHub Repo stars](https://img.shields.io/github/stars/Knuckles-Team/axil)](https://github.com/Knuckles-Team/axil/stargazers)
[![GitHub forks](https://img.shields.io/github/forks/Knuckles-Team/axil)](https://github.com/Knuckles-Team/axil/forks)
[![GitHub contributors](https://img.shields.io/github/contributors/Knuckles-Team/axil)](https://github.com/Knuckles-Team/axil/graphs/contributors)
[![GitHub license](https://img.shields.io/github/license/Knuckles-Team/axil)](LICENSE)
[![GitHub last commit (by committer)](https://img.shields.io/github/last-commit/Knuckles-Team/axil)](https://github.com/Knuckles-Team/axil/commits/main)
[![GitHub issues](https://img.shields.io/github/issues/Knuckles-Team/axil)](https://github.com/Knuckles-Team/axil/issues)
[![GitHub top language](https://img.shields.io/github/languages/top/Knuckles-Team/axil)](https://github.com/Knuckles-Team/axil)
[![PyPI - Version](https://img.shields.io/pypi/v/axil)](https://pypi.org/project/axil/)
[![PyPI - Downloads](https://img.shields.io/pypi/dd/axil)](https://pypi.org/project/axil/)
[![PyPI - License](https://img.shields.io/pypi/l/axil)](https://pypi.org/project/axil/)
[![Build](https://github.com/Knuckles-Team/axil/actions/workflows/release.yml/badge.svg)](https://github.com/Knuckles-Team/axil/actions/workflows/release.yml)
[![Documentation](https://img.shields.io/badge/docs-GitHub%20Pages-blue)](https://knuckles-team.github.io/axil/)

<p align="center">
  <a href="https://knuckles-team.github.io/axil/">Documentation</a> ·
  <a href="https://knuckles-team.github.io/axil/overview/">Architecture</a> ·
  <a href="https://knuckles-team.github.io/axil/concepts/">Concepts</a>
</p>

![A conversation in Axil: the steps of the agent, its answer and a piece of code. All data is made up.](docs/assets/screenshots/talk.png)

| | |
|---|---|
| ![Fleet: connectors, tasks of agents and approvals](docs/assets/screenshots/fleet.png) | ![Services: one card for each connected service](docs/assets/screenshots/dashboard.png) |
| ![Agents: each one takes a task](docs/assets/screenshots/deck.png) | ![Usage and cost by model](docs/assets/screenshots/usage.png) |

More pictures: [the gallery](https://knuckles-team.github.io/axil/screenshots/).

<!-- video:start -->
<!-- video:end -->

## Overview

Axil is the desktop application of the ecosystem. It reaches data and agents only
through [Arbora](https://knuckles-team.github.io/arbora/), the one door for served
operations, admission and authentication. It integrates every specialist agent and MCP package in the fleet
into a single-pane-of-glass user interface, offering 1-click execution, embedded
hybrid terminals, zero-nesting visual layouts, and a zero-trust hardware
protection layer.

Axil provides a centralized graphical cockpit designed to eliminate tedious click-through fatigue. It maps specialist agent parameter schemas directly to custom QSS-themed form widgets on the fly.

Operators can trigger actions, monitor running terminal inputs via the embedded `tuig`, and secure dangerous CLI calls using the Zero-Trust Tool-Guard interceptor.

## Key Capabilities

- Dynamic, schema-driven control panels for every specialist agent and MCP package in the fleet.
- An embedded hybrid terminal (`xterm.js`) for interactive, in-cockpit sessions.
- A zero-trust Tool-Guard that intercepts and confirms sensitive mutations before execution.
- Ask-Data (NL→Query), engine metrics/PromQL, and federated search through Arbora.
- A fleet supervisory cockpit: worker topology and the ActionPolicy approval inbox.

## Table of Contents
1. [Overview](#overview)
2. [Key Capabilities](#key-capabilities)
3. [Features](#-features)
4. [Architecture](#-architecture)
5. [Installation](#-installation)
6. [Usage](#-usage)
7. [Packaging & Executables](#-packaging--executables)
8. [Documentation References](#-documentation-references)
9. [License](#-license)

---

## ✨ Features

* **Work in a folder**: The first view is a conversation with an agent in a folder of your machine. It reads by itself and asks before each change, command and call. The work is done by the companion program `tuig`, with the same rules as in the terminal.
* **One flat navigation**: Work, Knowledge, Operations and World.
* **Dynamic Card Schema Grid**: PySide6 widgets are built automatically from specialist agent tool specifications.
* **Embedded Hybrid Terminal**: Hosts local `xterm.js` to run interactive terminal loops directly in the cockpit.
* **Zero-Trust Security Tool Guard**: Prompts native authorization dialogs to review arguments before executing dangerous mutations.
* **Runnable Background Workers**: Utilizes thread pools (`QThreadPool`) to prevent GUI freezes during execution loops.
* **Visual Trading Dashboard**: Snappy native C++ charting engine (`PySide6.QtCharts`) with OHLCV candlestick/line toggles, strategy indicator overlay crossovers (MACD/RSI), orderbook bids/asks depth volumes, and thread-safe crypto news feeds.
* **Ask Data**: Ask a question in plain English; `query.nl` plans a read-only query and returns its rows.
* **Federated Search**: One question over the graph and every admitted connected source.


---

## 🏛️ Architecture
Axil is a PySide6 GUI client. It holds no store and no agent logic. It calls Arbora through `arbora.client`. Arbora fronts Medulla (the knowledge engine) and the Meristem in-run harness.

```mermaid
graph TD
    subgraph GUI ["Axil Cockpit (PySide6)"]
        Sidebar["Navigation"]
        Talk["Conversation in a folder"]
        Companion["Companion program tuig --pipe"]
        GridDeck["Central Dynamic Card Grid"]
        ToolGuard["Tool Guard Modal Interceptor"]
        TerminalPanel["xterm.js WebEngine Panel"]
    end

    subgraph Backend ["Arbora (the one door)"]
        Discovery["Agent Specialist Discovery"]
        Executor["Background Agent Worker Loop"]
        KG["Medulla knowledge engine"]
    end

    Sidebar --> GridDeck
    Sidebar --> Talk
    Talk <-->|Lines of JSON| Companion
    Companion -->|Conversation, sign-in| Executor
    GridDeck -->|Introspect Schemas| Discovery
    GridDeck -->|Trigger Safe Action| Executor
    GridDeck -->|Sensitive Action| ToolGuard
    ToolGuard -->|Operator Approved| Executor
    TerminalPanel -.->|Interactive Terminal| Executor
```

Detailed architectural diagrams and component breakdowns are located in the [Documentation Overview](docs/overview.md).

---

## 🛠️ Installation

### 1. Modern Virtual Environment (via uv)
Create a virtual environment and sync standard requirements:
```bash
# Setup virtual environment
uv venv

# Sync requirements
uv pip sync requirements.txt
```

### 2. Standard pip
Install standard stable packages:
```bash
pip install axil
```

Install with all ecosystem plugins:
```bash
pip install axil[all]
```

---

## 🌍 Environment Variables

Axil can be configured using environment variables or a `.env` file in the
project root (see [`.env.example`](.env.example) for the complete reference).
Every variable the desktop or its gate scripts reads is documented below:

| Variable | Description | Default / Example |
|----------|-------------|-------------------|
| `QT_QPA_PLATFORM` | Headless Qt platform (set to `offscreen` for CI/CD or Docker) | `offscreen` |
| `TERM` | Terminal type for the embedded terminal emulator (terminal input) | `xterm-256color` |
| `_MEIPASS` | PyInstaller temp directory for the bundled app context (bundled-runtime input) | *bootloader-set* |
| `_MEIPASS2` | Secondary PyInstaller temp directory for the bundled app context (bundled-runtime input) | *bootloader-set* |
| `ARBORA_URL` | Address of the Arbora server | *local server* |
| `ARBORA_TOKEN` | Bearer token; wins over the sign-in of the window | *none* |
| `AGENT_SIGN_IN_CLIENT` | Public client of the sign-in | `arbora-desktop` |
| `AGENT_UTILITIES_ROOT` | Workspace root override for the agent-utilities gate | *workspace search* |
| `AGENT_UTILITIES_PRIVACY_IDENTIFIERS` | Comma-separated sensitive-identifier override for the privacy gate | *ambient + git identity* |
| `USER` | Account name read by the privacy gate (OS-set; falls back to the resolved OS user) | *OS user* |
| `LOGNAME` | Login name read by the privacy gate (OS-set; falls back to the resolved OS user) | *OS user* |
| `USERNAME` | Windows-style account name read by the privacy gate (OS-set; falls back to the resolved OS user) | *OS user* |
| `PATH` | Executable search path inherited by gate subprocesses | *OS path* |
| `COMMAND_LOG` | CI test-harness log sink (set by the test plumbing at run time) | *run-time* |
| `PRE_COMMIT_HOME` | pre-commit cache location, printed by the privacy gate forensics | *pre-commit default* |

---

## 🚀 Usage

Launch the desktop window:
```bash
uv run axil
```

Start in a folder, or go on with its newest conversation:
```bash
uv run axil ~/work/shop
uv run axil ~/work/shop --resume
```

To run in headless or virtual Linux environments (CI/CD):
```bash
QT_QPA_PLATFORM=offscreen uv run axil
```

Validate the packaging targets without building anything with the `axil-package` entry point:
```bash
uv run axil-package --check
```

---

## 📦 Packaging & Executables

### PyInstaller Compiling
Compiling Axil as a single standalone executable:
```powershell
python -m pip install --upgrade pyinstaller
git clone https://github.com/Knuckles-Team/axil.git axil
cd axil
python -m venv .venv
./.venv/Scripts/activate
python -m pip install -r ./requirements.txt
python -m pip install -r ./build-requirements.txt
python -m pip install --upgrade pandas scipy numpy pydantic
pyinstaller --name axil `
  --log-level DEBUG `
  --onefile --windowed `
  --paths "./axil" `
  --icon='./axil/img/axil.ico' `
  --recursive-copy-metadata=opentelemetry_api `
  --recursive-copy-metadata=opentelemetry_sdk `
  --recursive-copy-metadata=opentelemetry_exporter_otlp_proto_grpc `
  --exclude-module pygame `
  --exclude-module tkinter `
   ./axil/axil.py
```

### Windows Setup Installer
Generate a Windows MSI setup package:
```bash
iscc "./packaging/windows/setup.iss"
```

---

## 📚 Documentation References
For deep architectural guidelines and code documentation, explore:
* [docs/index.md](docs/index.md) — Documentation Entrypoint & Quickstart.
* [docs/overview.md](docs/overview.md) — Detailed Architecture & Security Guardrails.
* [docs/concepts.md](docs/concepts.md) — Concept Registries (`CONCEPT:GB-GBOT.cockpit.gbot` through `8.0`).

Start at the [Axil documentation](https://knuckles-team.github.io/axil/) for the
hosted, always-current version of the same material.

---

## Contributing

See [AGENTS.md](AGENTS.md) for contribution and validation guidance.

## 📄 License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
