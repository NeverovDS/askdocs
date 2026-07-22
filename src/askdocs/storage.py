import uuid
from pathlib import Path

from askdocs.config import get_settings


def _base() -> Path:
    base = Path(get_settings().storage_dir)
    base.mkdir(parents=True, exist_ok=True)
    return base


def document_path(document_id: uuid.UUID) -> Path:
    return _base() / str(document_id)


def save_document(document_id: uuid.UUID, data: bytes) -> None:
    document_path(document_id).write_bytes(data)


def delete_document(document_id: uuid.UUID) -> None:
    document_path(document_id).unlink(missing_ok=True)
