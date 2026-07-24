"""add hnsw index on chunk embeddings

Revision ID: 4abd29bba52d
Revises: 8f4e0706a818
Create Date: 2026-07-24 21:47:11.632740

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "4abd29bba52d"
down_revision: str | Sequence[str] | None = "8f4e0706a818"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # HNSW index for approximate nearest-neighbour search on the cosine operator (<=>).
    # The opclass must match the operator the queries use: vector_cosine_ops ↔ <=>.
    op.execute(
        "CREATE INDEX ix_chunks_embedding_hnsw ON chunks USING hnsw (embedding vector_cosine_ops)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX ix_chunks_embedding_hnsw")
