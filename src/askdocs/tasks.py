from askdocs.celery_app import celery_app


@celery_app.task
def ping() -> str:
    """Trivial task to prove the Celery wiring end to end."""
    return "pong"


@celery_app.task
def add(a: int, b: int) -> int:
    return a + b
