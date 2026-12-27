# Requirements completion register — super-ai-assistant

| Field | Value |
|---|---|
| Repository | [Souravsuvro/super-ai-assistant](https://github.com/Souravsuvro/super-ai-assistant) |
| Default branch | `main` |
| Visibility | public |
| Primary language | Python |
| Last push seen | 2026-04-06 |
| Audit date | 2026-12-27 |
| Auditor | Requirements pass under the github-ops rules. Tree, README, and open PRs. Not a runtime test. |
| Source of truth | This file for scope. Existing non-boilerplate `AGENTS.md` / `CLAUDE.md` / `PLANNING.md` still win on contributor mechanics. |

## Purpose

Python multi-agent platform. Phase 1 only: Marketing Campaign Engine (LangGraph, FastAPI, Streamlit).

- **Live:** No production URL.
- **Host:** Run from this repo. CI workflow exists (`.github`). Not a Vercel frontend.
- **Stack evidence:** Python 3.11+, LangGraph, FastAPI, Streamlit, ChromaDB. `pyproject.toml`, `requirements.txt`, `tests/`, `src/`.
- **GitHub description:** Super AI Assistant — Unified self-evolving AI platform: automation, marketing, coding, CRM, research & more. Phase 1: Marketing Campaign Eng

## How a human or an agent must use this file

1. Do not start work that has no requirement ID below.
2. If the task is missing, add a requirement with status `NOT_STARTED` in the same PR, before the code.
3. Do not move a requirement to `DONE` without evidence (path, test command, or URL).
4. Status values: `DONE`, `PARTIAL`, `NOT_STARTED`, `FROZEN`, `OUT_OF_SCOPE`, `OPEN`, `UNVERIFIED`.
5. `OPEN` means an existing branch or pull request already tracks it. Do not start a second solution.
6. Do not merge to the default branch unless the owner explicitly says to merge.
7. Bot branches are not product branches: `dependabot/*`, `imgbot`, `gh-pages`. Never commit product work onto them.

## Branches at audit time

Human or long-lived branches (this register is committed here):

- `main` **(default)**

Bot or publish branches (left untouched on purpose):

- None.

## Register

### REQ-SAA-001 — Phase 1 boundary

- **Status:** `PARTIAL`
- **Priority:** P0
- **Statement:** The only committed product phase is the Marketing Campaign Engine: Orchestrator, Copy, Visual, Adapter, Quality, Blog. Human review pauses the graph. Later phases (CRM, coding agent, full self-evolution) shall not be started inside this tree.
- **Rationale:** The README titles Phase 1. The name 'super' tempts unbounded scope.
- **Acceptance:**
  - [x] README defines the six-node pipeline and the review pause
  - [ ] Nodes not executed in this audit
- **Evidence:** README.md Overview.
- **Stop rule:** Do not add phases 2–N. Do not rename the pipeline.

### REQ-SAA-002 — PEP 8 and Python style

- **Status:** `PARTIAL`
- **Priority:** P0
- **Statement:** All Python in this repository shall follow PEP 8 (4-space indent, snake_case, import order, docstrings on public modules). Project line length is 88 if Black is configured, else 79. `python-pep8-reviewer` applies only here and to other Python files, never to JS/TS repos.
- **Rationale:** This is the only Python product repo. Style drift makes reviews noisy.
- **Acceptance:**
  - [x] `pyproject.toml` exists so tool config has a home
  - [ ] flake8/black not run in this audit
- **Evidence:** Tree: `pyproject.toml`, `src/`, `tests/`.
- **Stop rule:** Do not reformat with a JS prettier config. Do not disable lint to go green.

### REQ-SAA-003 — LLM routing and cost

- **Status:** `PARTIAL`
- **Priority:** P0
- **Statement:** Tiered routing shall stay Groq, then DeepSeek, then Claude, selected by task. Every call shall record tokens and USD. Keys stay in the environment, with `.env.example` as the template.
- **Rationale:** README cost model.
- **Acceptance:**
  - [x] README documents the three tiers and cost tracking
  - [x] `.env.example` exists
- **Evidence:** README key capabilities.
- **Stop rule:** Do not hard-code API keys. Do not send every task to the most expensive tier.

### REQ-SAA-004 — Human review is mandatory

- **Status:** `DONE`
- **Priority:** P0
- **Statement:** The graph shall pause at the review node. Approve and reject stay available from the dashboard or CLI. There shall be no auto-publish path.
- **Rationale:** Marketing copy must not ship unreviewed.
- **Acceptance:**
  - [x] README documents the pause
- **Evidence:** README.md.
- **Stop rule:** Do not remove the interrupt.

### REQ-SAA-005 — Tests exist and must keep passing

- **Status:** `PARTIAL`
- **Priority:** P1
- **Statement:** The `tests/` directory shall stay. A change to graph nodes or cost accounting needs a test update. This audit did not run pytest.
- **Rationale:** CI badge is linked from README.
- **Acceptance:**
  - [x] `tests/` and `.github` exist
- **Evidence:** Root tree; README CI badge.
- **Stop rule:** Do not delete tests to silence CI.

## Toolchain — what is allowed to touch this repository

These tools are connected to the owner. They are not all in scope here.

| Tool | Rule for this repo |
|---|---|
| GitHub (`github-ops`) | Source of truth. Read this register before editing. Do not merge to the default branch, force-push, delete branches, or close issues without an explicit instruction. |
| Python PEP 8 reviewer | Applies. Run it on Python changes. |
| Vercel | Not evidenced at the repo root. Do not add Vercel as a drive-by. |
| Netlify | Not evidenced. Do not add Netlify beside an existing host. |
| Figma | Design reference only if a file URL is already in the repo. Do not redesign the UI from a blank file. |
| HyperFrames by HeyGen | Video only if a requirement ID in this register asks for video. |
| Metricool, Canva, Gamma | Marketing side-tools. Do not import their exports as application source, and do not put client tokens in git. |
| Whop | Not a payment rail unless a requirement names Whop. |
| ClickUp, Excalidraw, Google Drive | Notes, diagrams, and assets. They do not override this register. Do not dump Drive folders into the repo. |
| Wix | Only if this register or `wix.config.json` / `wix-blocks/` says this is a Wix app. |

If a tool is not named by a requirement, leave it alone.

## Verification note

This audit did not install dependencies, run test suites, or click through production. `DONE` means the repository already documents or contains the artifact. `PARTIAL` means the contract is written and the behavior was not re-executed. Re-check before telling a client the feature is finished.
