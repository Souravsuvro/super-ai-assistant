# Super AI Assistant

> A unified, self-evolving AI platform — Phase 1: Marketing Campaign Engine

[![CI](https://github.com/Souravsuvra/super-ai-assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/Souravsuvra/super-ai-assistant/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.3+-green.svg)](https://langchain-ai.github.io/langgraph/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

## Overview

**Super AI Assistant** is a production-ready, multi-agent AI platform built with [LangGraph](https://langchain-ai.github.io/langgraph/), FastAPI, and Streamlit.

**Phase 1** ships the **Marketing Campaign Engine** — a 6-agent LangGraph workflow that takes a campaign brief and produces platform-optimised copy, image prompts, and an SEO blog post, all with human-in-the-loop review and cost-tracked LLM routing.

### Key Capabilities

| Feature | Detail |
|---|---|
| 6-agent LangGraph pipeline | Orchestrator → Copy → Visual → Adapter → Quality → Blog |
| Tiered LLM routing | Groq (free) → DeepSeek ($0.14/M) → Claude ($3/M) — auto-selects by task |
| Human-in-loop review | Graph pauses at review node; approve/reject via dashboard or CLI |
| RAG memory | ChromaDB + HuggingFace embeddings, indexes brand guidelines & product data |
| REST API | FastAPI with async endpoints, thread-safe campaign management |
| Streamlit dashboard | Visual campaign builder, cost monitor, review panel |
| Cost tracking | Per-call token + USD tracking across all LLM tiers |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    LangGraph Campaign Workflow                   │
│                                                                 │
│  ┌─────────────┐    ┌──────────┐    ┌──────────────┐           │
│  │ Orchestrator│───▶│  Copy    │───▶│   Visual     │           │
│  │  (Tier 1)   │    │ (Tier 2) │    │  (Tier 1)    │           │
│  └─────────────┘    └──────────┘    └──────┬───────┘           │
│                                            │                    │
│  ┌─────────────┐    ┌──────────┐    ┌──────▼───────┐           │
│  │    Blog     │◀───│ Quality  │◀───│   Adapter    │           │
│  │  (Tier 2)   │    │ (Rules)  │    │  (Python)    │           │
│  └──────┬──────┘    └──────────┘    └─────────────-┘           │
│         │                                                       │
│         ▼                                                       │
│  ┌─────────────┐    ┌──────────────────────────────┐           │
│  │Human Review │───▶│  INTERRUPT → Streamlit/CLI   │           │
│  │  (Pause)    │    │  approve/reject/feedback      │           │
│  └─────────────┘    └──────────────────────────────┘           │
└─────────────────────────────────────────────────────────────────┘
```

### LLM Tier Routing

| Tier | Model | Cost / M input tokens | Used For |
|---|---|---|---|
| **Tier 1** | Groq Llama 3.3 70B | **$0.00 (free)** | Routing, orchestration, image prompt refinement |
| **Tier 2** | DeepSeek V3.2 | **$0.14** | All copy generation, blog writing |
| **Tier 3** | Claude Sonnet 4.5 | **$3.00** | Final polish, client-facing communication |

The `LLMRouter` auto-selects the cheapest tier that meets quality requirements for each task.

---

## Project Structure

```
super-ai-assistant/
├── src/
│   ├── config.py              # Pydantic-settings configuration
│   ├── llm_router.py          # Tiered LLM routing + cost tracking
│   ├── state.py               # CampaignState TypedDict (LangGraph state)
│   ├── agents/
│   │   ├── orchestrator.py    # Tier 1: parses brief, loads RAG context
│   │   ├── copy_agent.py      # Tier 2: generates all platform copy
│   │   ├── visual_agent.py    # Tier 1: refines image prompts
│   │   ├── adapter_agent.py   # Pure Python: validates limits, formats
│   │   ├── quality_agent.py   # Rules-based: brand safety, completeness
│   │   └── blog_agent.py      # Tier 2: SEO blog post (1000-1500 words)
│   ├── graph/
│   │   ├── routing.py         # Conditional edge functions
│   │   └── workflow.py        # Full LangGraph with interrupt + MemorySaver
│   ├── rag/
│   │   ├── indexer.py         # ChromaDB + HuggingFace embeddings indexer
│   │   └── retriever.py       # Similarity search retriever (lru_cache)
│   └── memory/
│       └── rag_retriever.py   # Proxy to rag.retriever
├── api/
│   └── main.py                # FastAPI REST API (port 8000)
├── dashboard/
│   └── app.py                 # Streamlit UI (port 8501)
├── data/
│   ├── products.json          # Brand product data (Friends Cars, Crystal Cars, SaaS)
│   └── brand_guidelines.md   # Tone, colours, platform rules
├── scripts/
│   ├── index_data.py          # CLI: index brand data into ChromaDB
│   └── run_campaign.py        # CLI: run a campaign end-to-end
├── tests/
│   ├── test_llm_router.py     # LLM router + cost tracker tests
│   ├── test_state.py          # CampaignState aggregation tests
│   ├── test_adapter_agent.py  # Pure Python adapter tests
│   └── test_quality_agent.py  # Rules-based quality check tests
├── .github/workflows/ci.yml   # GitHub Actions CI
├── .env.example               # Environment variable template
├── pyproject.toml             # Project metadata + dev dependencies
└── requirements.txt           # Pinned production dependencies
```

---

## Quick Start

### 1. Clone and install

```bash
git clone https://github.com/Souravsuvra/super-ai-assistant.git
cd super-ai-assistant

python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env and add your API keys
```

Required keys:

```env
GROQ_API_KEY=gsk_...         # Free — https://console.groq.com
DEEPSEEK_API_KEY=sk-...      # https://platform.deepseek.com
ANTHROPIC_API_KEY=sk-ant-... # https://console.anthropic.com (optional for Phase 1)
```

### 3. Index brand knowledge

```bash
python scripts/index_data.py
# → Indexes data/products.json and data/brand_guidelines.md into ChromaDB
```

### 4a. Run via CLI (no server needed)

```bash
python scripts/run_campaign.py \
  --product "Friends Cars" \
  --platforms facebook,instagram,linkedin \
  --tone professional

# Interactive mode (guided prompts):
python scripts/run_campaign.py --interactive

# Skip human review (CI/batch mode):
python scripts/run_campaign.py --product "Crystal Cars" --no-review
```

### 4b. Run via API + Dashboard

```bash
# Terminal 1 — Start the FastAPI backend
uvicorn api.main:app --reload --port 8000

# Terminal 2 — Start the Streamlit dashboard
streamlit run dashboard/app.py

# Open http://localhost:8501 in your browser
```

### API endpoints

```
POST /api/v1/campaigns           # Start a new campaign
GET  /api/v1/campaigns/{id}      # Get campaign status / results
POST /api/v1/campaigns/{id}/review  # Submit human review (approve/reject)
GET  /api/v1/health              # Health check
```

Example request:

```bash
curl -X POST http://localhost:8000/api/v1/campaigns \
  -H "Content-Type: application/json" \
  -d '{
    "product_name": "Friends Cars",
    "target_audience": "Business travellers in London",
    "platforms": ["facebook", "instagram", "linkedin"],
    "tone": "professional",
    "key_message": "Premium airport transfers with guaranteed punctuality"
  }'
```

---

## Platforms & Character Limits

| Platform | Caption | CTA | Notes |
|---|---|---|---|
| Facebook | 2,200 chars | 25 chars | Link posts preferred |
| Instagram | 2,200 chars | N/A | Up to 30 hashtags |
| LinkedIn | 3,000 chars | 100 chars | Professional tone |
| WhatsApp | 1,000 chars | N/A | No markdown |
| Email | Unlimited | 60 chars | HTML supported |

---

## Development

### Run tests

```bash
pytest tests/ -v --cov=src --cov-report=term-missing
```

### Lint

```bash
ruff check src/ api/ scripts/ tests/
ruff format src/ api/ scripts/ tests/
```

### Type check

```bash
mypy src/ api/
```

---

## Roadmap

| Phase | Status | Description |
|---|---|---|
| **Phase 1** | ✅ **Current** | Marketing Campaign Engine (6 agents, RAG, human-in-loop) |
| **Phase 2** | 🔜 Planned | Personal OS — task management, scheduling, email drafting |
| **Phase 3** | 🔜 Planned | SWE Agent — autonomous code generation, PR reviews |
| **Phase 4** | 🔜 Planned | Self-evolution — agents that write and deploy new agents |

---

## Technology Stack

- **[LangGraph 0.3+](https://github.com/langchain-ai/langgraph)** — multi-agent orchestration, human-in-loop via `interrupt()`
- **[FastAPI](https://fastapi.tiangolo.com/)** — async REST API
- **[Streamlit](https://streamlit.io/)** — rapid dashboard UI
- **[ChromaDB](https://www.trychroma.com/)** — local vector store for RAG
- **[Sentence Transformers](https://www.sbert.net/)** — `all-MiniLM-L6-v2` embeddings (free, CPU)
- **[Groq](https://console.groq.com)** — Tier 1 free inference (Llama 3.3 70B)
- **[DeepSeek](https://platform.deepseek.com)** — Tier 2 ultra-low-cost generation (V3.2)
- **[Anthropic Claude](https://www.anthropic.com/)** — Tier 3 high-quality polish

---

## Inspired By

- [content-cue-agent](https://github.com/AnisurRahmann/content-cue-agent) — 6-agent marketing architecture
- [marketing-agent-mini](https://github.com/AnisurRahmann/marketing-agent-mini) — human-in-loop pattern
- [open-swe](https://github.com/langchain-ai/open-swe) — SWE agent patterns (Phase 3)
- [Dex personal OS](https://github.com/davekilleen/Dex) — personal AI OS (Phase 2)

---

## License

MIT License — see [LICENSE](LICENSE) for details.

---

## Author

**Sourav Suvra** · [souravsuvra007@gmail.com](mailto:souravsuvra007@gmail.com) · [GitHub](https://github.com/Souravsuvra)
