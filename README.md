# IntelliMac.ai — Autonomous AI-Powered SDLC Automation Platform

IntelliMac.ai is an enterprise SDLC automation system built with **LangGraph**, **FastAPI**, **RAG (Retrieval-Augmented Generation)**, and a **Modern Web Dashboard**. It automates the transition from informal natural language software ideas into validated Software Requirement Specifications (SRS), orchestrates human-in-the-loop stakeholder reviews, decomposes requirements into detailed engineering tasks, and generates multi-service code repositories matching enterprise standards.

---

## 🧠 Architecture

```
User Idea
   │
   ▼
Requirement Analysis Agent  ◄── (Clarification Loop — Human Gate)
   │
   ▼
Requirement Generation Agent (SRS v1.0)
   │
   ▼
Stakeholder Review & Refinement Engine  ◄── (Human-in-the-loop dynamic cross-dependency alignment)
   │
   ▼
Approval Checkpoint Gate
   │
   ▼
Development Planning Agent (Task Decomposition)
   │
   ├───────────────┼───────────────┐
   ▼               ▼               ▼
Backend Agent  Frontend Agent  Database Agent  ◄── RAG Engine (Corporate Security, API & DB rules)
   │               │               │
   └───────────────┼───────────────┘
                   ▼
       Testing & API Spec Agents
                   │
                   ▼
         Generated Repository  ◄── (Download as .zip)
```

**LangGraph State Machine** (`backend/app/graph/sdlc_graph.py`): every user action resumes the
graph via a single router that inspects project state — approval status, pending stakeholder
edits, and unanswered clarifications — before routing to the correct node. This keeps the whole
pipeline inside one state machine instead of imperative per-endpoint calls.

**LLM-first agents with deterministic fallback** (`backend/app/agents/`): each agent calls a
configured LLM provider (OpenAI / Groq / Gemini) with a validated, structured prompt. If no API
key is set or the upstream call fails, the agent transparently falls back to an intelligent
template-based generator, so the platform is fully functional with **zero external services**.

**RAG Engine** (`backend/app/rag/`): a dependency-free vector store embeds corporate guidelines
(word tokens + character n-grams via the hashing trick) and retrieves the most relevant security,
DB, API and testing policies by cosine similarity before code generation.

**Persistence** (`backend/app/core/persistence.py`): projects survive restarts — every state
transition is written to `data/projects/<id>.json` and reloaded on startup.

---

## 🚀 Quick Start Guide

### 1. Install dependencies
```bash
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
```

### 2. (Optional) Configure an LLM provider
Copy `.env.example` to `.env` and add **any one** API key — the platform auto-detects the provider
and powers every agent (clarification questions, SRS, refinement, planning, code generation):

```bash
# Use GROQ (free tier available): https://console.groq.com
GROQ_API_KEY=gsk_...

# Or use OpenAI / Google Gemini instead
# OPENAI_API_KEY=sk-...
# GEMINI_API_KEY=...
```

To force a specific provider or model, set `LLM_PROVIDER` / `LLM_MODEL` (see `.env.example`).
Without any key the platform runs on deterministic generators. Verify the active engine at
[http://localhost:8000/api/status](http://localhost:8000/api/status) — the dashboard also shows a
green **GROQ** badge in the header when an LLM is connected.

Any natural-language idea works — the presets on the dashboard are only optional shortcuts.
The default model for GROQ is `llama-3.3-70b-versatile` (override with `LLM_MODEL=`).

### 3. Run the backend & web dashboard
```bash
./venv/bin/python run.py
```

### 4. Open the dashboard
Open [http://localhost:8000](http://localhost:8000). Start a new idea (or use a preset),
answer the clarification questions, review the SRS, submit stakeholder refinements, approve the
gate, and download the generated repository as a `.zip`.

---

## 🔌 API Overview

| Method | Endpoint | Description |
| ------ | -------- | ----------- |
| POST | `/api/projects` | Create a project & run requirement analysis |
| POST | `/api/projects/{id}/clarify` | Submit clarification answers → generate SRS |
| POST | `/api/projects/{id}/refine` | Apply stakeholder edits → re-sync SRS |
| POST | `/api/projects/{id}/approve` | Approval gate → plan tasks → generate code |
| GET | `/api/projects` | List projects |
| GET | `/api/projects/{id}` | Get full project state |
| DELETE | `/api/projects/{id}` | Delete a project |
| GET | `/api/projects/{id}/export` | Download generated repository as `.zip` |
| GET | `/api/projects/{id}/stream` | SSE live log stream |
| GET/POST | `/api/rag/guidelines` | Inspect / extend the RAG knowledge base |

Interactive API docs at [http://localhost:8000/docs](http://localhost:8000/docs).

---

## 🧪 Testing

```bash
./venv/bin/python -m pytest tests/ -q
```

The suite covers agent fallbacks (idempotency, refinement versioning/deduping, artifact types),
the RAG retrieval ranking, and the full HTTP pipeline including guards and the repo export.

---

## 📁 Project Layout

```
backend/
  app/
    core/          # config, LLM client, persistence
    agents/        # base + 5 specialized SDLC agents
    graph/         # LangGraph state machine & resume router
    models/        # pydantic schemas
    rag/           # vector store + enterprise knowledge base
    main.py        # FastAPI application
  static/          # web dashboard (HTML/CSS/JS)
tests/             # pytest suite
run.py             # launcher
```
