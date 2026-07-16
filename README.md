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
```
