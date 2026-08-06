# askdocs

A production-style **RAG (Retrieval-Augmented Generation) knowledge-base API**: upload
documents into collections, then ask questions and get streamed answers with citations,
backed by semantic search over pgvector.

Built to be honest about the engineering, not just the happy path: background ingestion
with retries and idempotency, JWT auth with per-owner isolation, a swappable embedding/chat
provider (a free local one for development, OpenAI for real answers), rate limiting, and
integration tests + CI.

## Stack

FastAPI · PostgreSQL + pgvector · SQLAlchemy 2.0 (async) · Alembic · Celery + Redis ·
Pydantic v2 · argon2 + JWT · OpenAI API · Docker · GitHub Actions

## How it works

```
upload → Celery worker: parse → chunk (tokens) → embed (batched) → store vectors
                                                                          │
ask → embed question → vector search (HNSW, cosine) → prompt → LLM → stream (SSE) → citations
```

- **Ingestion is async**: upload returns `202 Accepted` immediately; the document moves
  through `pending → processing → ready | failed`, tracked in its status.
- **Search and generation are separate**: `POST …/search` returns ranked chunks;
  `POST …/chat` streams an answer and returns deterministic citations.
- **Models are behind interfaces**: set `ASKDOCS_EMBEDDING_PROVIDER` / `ASKDOCS_CHAT_PROVIDER`
  to `fake` (default, no key, deterministic) or `openai`.

## Running locally

Requires Docker (for Postgres + Redis) and [uv](https://docs.astral.sh/uv/).

```bash
cp .env.example .env          # optional: defaults work out of the box
uv sync                       # install deps into .venv
docker compose up -d          # Postgres (pgvector) on :5433, Redis on :6380
uv run alembic upgrade head   # create tables + HNSW index

uv run uvicorn askdocs.main:app --reload            # API on :8000, docs at /docs
uv run celery -A askdocs.celery_app:celery_app worker --loglevel=info   # background worker
```

On macOS the worker needs `--pool=solo` (fork safety), or set
`OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES`.

## Try it

With the API and worker running, open **http://localhost:8000/ui** — a small built-in
page to register, upload a document, and watch a streamed answer with citations. The full
interactive API is at [`/docs`](http://localhost:8000/docs).

Or drive it with `curl`:

```bash
API=http://localhost:8000

# 1. register, then sign in for a token
curl -s -X POST $API/v1/auth/register -H 'content-type: application/json' \
  -d '{"email":"you@example.com","password":"demopass123"}'
TOKEN=$(curl -s -X POST $API/v1/auth/login -H 'content-type: application/json' \
  -d '{"email":"you@example.com","password":"demopass123"}' | jq -r .access_token)

# 2. create a collection
CID=$(curl -s -X POST $API/v1/collections -H "authorization: Bearer $TOKEN" \
  -H 'content-type: application/json' -d '{"name":"handbook"}' | jq -r .id)

# 3. upload a document — ingestion runs in the background (202 Accepted)
curl -s -X POST $API/v1/collections/$CID/documents \
  -H "authorization: Bearer $TOKEN" -F file=@handbook.txt

# 4. once its status is "ready", ask — the answer streams back (SSE) with citations
curl -sN -X POST $API/v1/collections/$CID/chat \
  -H "authorization: Bearer $TOKEN" -H 'content-type: application/json' \
  -d '{"message":"How long do refunds take?"}'
```

On the default `fake` provider the pipeline is real (chunking, embeddings, vector search,
citations), but the answer text is a placeholder — configure OpenAI keys (below) for real
answers.

## Development

```bash
uv run ruff check      # lint
uv run ruff format     # format
uv run pytest          # tests (needs the Postgres container up)
```

## Using real OpenAI models

Get an API key at [platform.openai.com](https://platform.openai.com), add a small prepaid
balance, then in `.env`:

```
ASKDOCS_OPENAI_API_KEY=sk-...
ASKDOCS_EMBEDDING_PROVIDER=openai
ASKDOCS_CHAT_PROVIDER=openai
```

Switching the embedding provider requires re-uploading documents: existing chunks were
embedded with the previous model, and vectors from different models are not comparable.

## License

MIT — see [LICENSE](LICENSE).
