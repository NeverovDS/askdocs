# askdocs

RAG knowledge-base API: upload documents into collections, ask questions, get answers with citations backed by semantic search.

**Status: work in progress** — project skeleton, built in public.

## Planned stack

FastAPI · PostgreSQL + pgvector · SQLAlchemy 2.0 (async) · Celery + Redis · OpenAI API · Docker · GitHub Actions → AWS

## Development

```bash
uv sync            # install deps into .venv
uv run pytest      # tests
uv run ruff check  # lint

uv run uvicorn askdocs.main:app --reload
# → http://127.0.0.1:8000/health, interactive docs at /docs
```

## Docker

```bash
docker build -t askdocs .
docker run -p 8000:8000 askdocs
```
