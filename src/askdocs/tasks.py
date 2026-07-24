import asyncio
import uuid

from celery.utils.log import get_task_logger

from askdocs.celery_app import celery_app
from askdocs.services import ingestion

logger = get_task_logger(__name__)


@celery_app.task(autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def ingest_document(document_id: str) -> None:
    """Sync Celery task driving the async ingestion pipeline in its own event loop."""
    logger.info("ingesting document_id=%s", document_id)
    asyncio.run(ingestion.ingest(uuid.UUID(document_id)))
