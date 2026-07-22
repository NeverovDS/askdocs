from celery.utils.log import get_task_logger

from askdocs.celery_app import celery_app

logger = get_task_logger(__name__)


@celery_app.task
def ping() -> str:
    """Trivial task to prove the Celery wiring end to end."""
    return "pong"


@celery_app.task
def add(a: int, b: int) -> int:
    return a + b


@celery_app.task
def ingest_document(document_id: str) -> None:
    """Stub — real parse/chunk/embed/store lands in slice 4."""
    logger.info("ingest_document received document_id=%s", document_id)
