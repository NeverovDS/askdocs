from celery import Celery

from askdocs.config import get_settings

settings = get_settings()

celery_app = Celery(
    "askdocs",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["askdocs.tasks"],
)
