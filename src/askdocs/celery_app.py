from celery import Celery

from askdocs.config import get_settings

# No result backend: task progress is tracked in documents.status, not in Celery results.
celery_app = Celery(
    "askdocs",
    broker=get_settings().celery_broker_url,
    include=["askdocs.tasks"],
)
