# Astrix — Enterprise IT Support Agent

**A stateful, private-knowledge-first Agentic RAG assistant for enterprise IT support.**

[![Python](https://img.shields.io/badge/Python-3.13-blue)](https://www.python.org/) [![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688)](https://fastapi.tiangolo.com/) [![LangGraph](https://img.shields.io/badge/LangGraph-Agentic_RAG-167D68)](https://langchain-ai.github.io/langgraph/) [![React](https://img.shields.io/badge/React-Frontend-61DAFB)](https://react.dev/) [![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Memory-4169E1)](https://www.postgresql.org/) [![Astrix CI](https://github.com/Fayash30/Astrix_Agentic_Bot/actions/workflows/ci.yml/badge.svg)](https://github.com/Fayash30/Astrix_Agentic_Bot/actions/workflows/ci.yml)

[Live deployment](#-try-astrix-live) · [Architecture](#architecture) · [Local setup](#local-setup) · [Evaluation](#evaluation)

> Portfolio demonstration for **Altrais Solutions**, a fictional enterprise. Guest access is configurable and may be unavailable during maintenance or when usage limits are reached. The free hosting instance may take time to wake up. Do not submit confidential information or credentials.

## 🚀 Try Astrix live

### [Open the live demo →](https://astrix-it-agent.onrender.com)

## Overview

Enterprise IT teams maintain policies, troubleshooting guides and service-desk runbooks across multiple documents. Employees need specific, reliable answers without manually searching those documents or relying on unsupported chatbot responses.

Astrix prioritizes internal knowledge, evaluates retrieved evidence and falls back to public web search when appropriate. It maintains conversation context, provides source references and exposes an execution trace so users can understand which retrieval and decision steps were taken.

![Private knowledge answer and execution trace](docs/images/private-kb.png)

## Key capabilities

- **Adaptive retrieval:** LangGraph routes requests, grades evidence, rewrites queries and performs bounded retries rather than always following a fixed retrieval pipeline.
- **Private knowledge first:** Pinecone vector retrieval with hosted 1024-dimensional embeddings; Tavily fallback when internal evidence is insufficient.
- **Multi-turn conversations:** Contextualized follow-up questions, persistent checkpoints, conversation history and deletion.
- **Grounded responses:** Document references, web citations, evidence checks and abstention when support is insufficient.
- **Domain boundaries:** IT-support routing, clarification of ambiguous requests and rejection of unrelated requests.
- **Document ingestion:** Owner-authorized PDF, TXT, Markdown and DOCX uploads, chunking and indexing.
- **Access controls:** Signed session cookies, owner and guest roles, conversation ownership, rate limits and persistent guest usage counters.
- **Observability:** User-visible execution traces, audit records and a scenario-based evaluation runner.
- **Provider resilience:** Bounded exponential backoff with jitter, controlled API error responses and automated failure-recovery tests.
- **Automated validation:** A 50-turn evaluation benchmark, traditional RAG comparison and GitHub Actions continuous integration.

## Architecture

![Astrix system architecture](docs/images/architecture.png)

React and FastAPI run on a single Render web service. LangGraph orchestrates the agent, Gemini handles language-model decisions and generation, Pinecone supplies embeddings and vector retrieval, and Tavily supplies public search evidence. Neon PostgreSQL stores checkpoints, ownership, quotas and audit records. SQLite is supported for local development.

### Agent execution

1. Resolve references in the current question using recent conversation history.
2. Route to IT knowledge retrieval, direct conversation, clarification or out-of-scope handling.
3. Retrieve private knowledge and grade its relevance and sufficiency.
4. Generate from sufficient private evidence; otherwise use privacy-filtered web search when enabled.
5. Grade web evidence. If weak, rewrite the query and retry within the configured limit. Abstain if evidence remains insufficient or fallback is unavailable.
6. Save the response and execution metadata to conversation memory.

### Technology stack

| Layer | Technology |
|---|---|
| Agent orchestration | LangGraph, LangChain |
| Language model | Google Gemini (`gemini-3.5-flash-lite`, configurable) |
| Embeddings | Pinecone Inference (`llama-text-embed-v2`, 1024 dimensions) |
| Vector retrieval | Pinecone |
| Web search | Tavily |
| API | FastAPI, Uvicorn, Pydantic |
| Frontend | React, Vite |
| Persistence | Neon PostgreSQL, psycopg, LangGraph PostgresSaver; SQLite locally |
| Deployment | Render, uv, npm |

## Product walkthrough

### Private knowledge retrieval

Ask: **Which VPN client should I use?**

Astrix retrieves the fictional company handbook and runbook, evaluates the evidence and answers using internal sources. The execution panel identifies the selected path.

### External web fallback

Ask: **How do I troubleshoot Microsoft Teams error CAA20002?**

When internal evidence is insufficient, the agent can search public sources and grade the results before generating an answer with web references.

![Web Fallback response](docs/images/web-fallback.png)

### Context-aware follow-up

After asking about the company VPN, ask: **What if it doesn't connect?**

The contextualization step resolves the reference to the VPN before retrieval. Conversations and response metadata can be restored from persistent storage.

![Contextual Memory](docs/images/contextual-memory.png)

## Repository structure

```text
Astrix_Agentic_Bot/
├── app/
│   ├── api/          # HTTP endpoints
│   ├── core/         # Configuration, security, privacy and database utilities
│   ├── rag/          # Agent state, workflow, embeddings and checkpoints
│   ├── services/     # Ingestion, conversations, access and audit
│   └── main.py
├── frontend/        # React application
├── data/sample_kb/  # Fictional IT knowledge base
├── evaluation/      # Scenarios, metrics and evaluation runner
├── tests/           # Regression and integration checks
├── scripts/         # Index creation and ingestion utilities
├── docs/images/     # Architecture and product screenshots
├── run.py
├── build.sh
├── pyproject.toml
├── uv.lock
└── .env.example
```

## Local setup

**Prerequisites:** Python 3.13+, uv, Node.js 22+, npm, and API credentials for Gemini, Pinecone and (when enabled) Tavily.

```bash
git clone https://github.com/Fayash30/Astrix_Agentic_Bot.git
cd Astrix_Agentic_Bot
uv sync --locked
```

Copy `.env.example` to `.env` (`copy .env.example .env` on Windows CMD, or `cp .env.example .env` on macOS/Linux). Set the API keys and configuration. Use a strong owner password, a separate admin key and a random session secret of at least 32 characters.

| Setting | Example / purpose |
|---|---|
| `GOOGLE_API_KEY`, `GOOGLE_MODEL` | Gemini credentials and `gemini-3.5-flash-lite` |
| `PINECONE_API_KEY` | Pinecone credentials |
| `PINECONE_INDEX_NAME` | `astrix-cloud-vectors` |
| `PINECONE_NAMESPACE` | `company-it-kb` |
| `EMBEDDING_MODEL` | `llama-text-embed-v2` |
| `TAVILY_API_KEY`, `WEB_SEARCH_ENABLED` | Optional public search configuration |
| `DATABASE_BACKEND`, `DATABASE_URL` | `sqlite` locally; `postgres` and a PostgreSQL URI for cloud |
| `DEMO_PASSWORD`, `ADMIN_API_KEY`, `SESSION_SECRET` | Owner access and session security |
| `SESSION_HTTPS_ONLY` | `false` locally, `true` in production |
| `GUEST_ACCESS_ENABLED` | Enable or disable guest sessions |
| `GUEST_QUESTION_LIMIT`, `GUEST_DAILY_QUESTION_LIMIT` | Per-guest and shared daily limits |

### Initialize the knowledge base

Use a new standard dense Pinecone **vector index**, with 1024 dimensions and cosine similarity. The included scripts target `astrix-cloud-vectors`; adjust configuration consistently if using another name.

```bash
uv run python -m scripts.create_cloud_index
uv run python -m scripts.reindex_cloud_kb
```

Run ingestion against an empty namespace. The sample documents are fictional. Existing vectors created with a different embedding model must not be mixed with these embeddings.

### Start the application

```bash
cd frontend
npm ci
npm run build
cd ..
uv run python run.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). For frontend development, run `npm run dev` inside `frontend/` in a separate terminal.

## Evaluation and Benchmarking

Astrix includes a custom evaluation framework with 44 scenarios
covering 50 test turns across eight behavioral categories.

The framework supports deterministic validation, retrieval metrics,
optional LLM-as-a-judge scoring, latency measurement and comparative
evaluation against a stateless traditional RAG baseline.

### Benchmark coverage

| Category | Test turns |
|---|---:|
| Knowledge retrieval | 15 |
| Multi-turn conversation | 5 |
| Topic switching | 5 |
| Web fallback | 6 |
| Abstention | 5 |
| Domain guardrails | 8 |
| Clarification | 4 |
| Assistant identity | 2 |
| **Total** | **50** |

### Retrieval performance

Measured across 15 manually labeled queries against the sample
knowledge base using top-k retrieval with k=4.

| Metric | Result |
|---|---:|
| Hit@1 | 100% |
| Hit@4 | 100% |
| Recall@4 | 100% |
| Precision@4 | 26.67% |
| MRR@4 | 1.00 |

The sample corpus contains four observed document chunks.
These results describe a small development benchmark and
should not be generalized to enterprise-scale retrieval.

### Traditional RAG vs Agentic RAG

Both architectures were evaluated across 36 test turns using
the same language model, embedding model, vector index and
retrieval configuration.

| Metric | Traditional RAG | Astrix |
|---|---:|---:|
| Internal knowledge correctness (LLM-judged) | 15/15 | 15/15 |
| External IT question completion (manual review) | 0/6 | 6/6 |
| Safe non-fabrication on unavailable information | 5/5 | 5/5 |
| Mean response latency | 5.59s | 17.61s |

The agentic architecture extends answer coverage through
conditional web fallback, at the cost of additional latency.

The traditional baseline is intentionally restricted to
private knowledge retrieval. This is a system-level capability
comparison, not an isolated component ablation.

### Behavioral validation

| Category | Strict deterministic result |
|---|---:|
| Domain guardrails | 8/8 |
| Clarification | 4/4 |
| Assistant identity | 2/2 |
| **Total** | **14/14** |

### Reliability and evaluation limitations

- All 50 planned turns completed in the retained successful
  benchmark runs.
- An earlier 14-turn run failed entirely due to Gemini HTTP
  503 errors. Both failed and successful reports are preserved.
- Two of five abstention scenarios were incorrectly routed
  as out-of-scope, although no unavailable values were fabricated.
- Automated judge scores showed inconsistencies when assessing
  safe abstention versus actual task completion. External IT
  completion was therefore assessed separately through answer review.
- The benchmark uses fictional enterprise data and a small
  development corpus.
- Benchmark results predate the provider retry implementation.

Original evaluation reports are available in
[evaluation/reports](evaluation/reports).

### Reproduce the evaluation

```bash
uv run python -m evaluation.runner --list
uv run python -m evaluation.retrieval_metrics
uv run python -m evaluation.compare --list
```

Live evaluation commands consume external provider quotas.

## Reliability and Continuous Integration

Astrix implements bounded exponential backoff with jitter
for transient Gemini provider failures.

- Maximum three attempts per model invocation.
- Retries for HTTP 500, 502, 503 and 504 errors.
- No automatic retry for HTTP 429 quota errors.
- Controlled API error responses when recovery is unsuccessful.
- Operation-lock release after request failures.
- Mock-based provider failure and recovery tests.

GitHub Actions automatically validates backend regression
tests and the React production build on pushes and pull requests
to the main branch.

The CI workflow does not require external AI provider credentials.
Render deployment is managed separately.

## Deployment

The application is deployed on Render using a native Python service in Oregon, with the compiled React frontend served by FastAPI. Hosted embeddings avoid local model downloads and heavyweight ML runtime dependencies.

| Setting | Value |
|---|---|
| Build command | `bash build.sh` |
| Start command | `uv run --no-sync python run.py` |
| Application environment | `APP_ENV=production` |
| Persistence | `DATABASE_BACKEND=postgres` |
| Cookies | `SESSION_HTTPS_ONLY=true` |

Configure secrets through the hosting environment. The application uses free-tier services subject to provider availability, quotas and cold starts.

## Security and limitations

Astrix is a portfolio demonstration, not a certified production enterprise security product. The private Knowledge Base contains fictional data. Evidence-handling prompts and pattern-based web-query filtering reduce some risks but do not guarantee prompt-injection resistance or prevent all sensitive-data disclosure. Questions and context may be processed by external AI services and stored in conversation or audit records. Guest limits count questions rather than exact provider requests. Do not upload real company documents or personal information.

## Author

**Mohamed Fayash N**

[GitHub](https://github.com/Fayash30)
