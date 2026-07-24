from pathlib import Path

from pypdf import PdfReader


def extract_text(path: Path, filename: str) -> str:
    """Extract plain text from a stored document. CPU-bound: runs in a Celery worker."""
    if Path(filename).suffix.lower() == ".pdf":
        reader = PdfReader(path)
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    return path.read_text(encoding="utf-8", errors="replace")
