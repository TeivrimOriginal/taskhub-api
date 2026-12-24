"""add full-text search vectors

Adds a STORED generated `tsvector` column and a GIN index to `projects` and `tasks`.
This backs `?q=` (PostgreSQL `websearch_to_tsquery`) next to the existing trigram
`?search=` (ILIKE) — trigram finds substrings, full-text search ranks whole words and
honours the websearch operators (`-exclude`, `"phrase"`, `OR`).

`simple` is the language-neutral text-search config: the API stores text in any
language and a shipping dictionary would silently stem the wrong one. To switch to a
language config later, change the expression in both the model and this migration.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-23
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# The expression is written out per table so the model and the migration carry the
# exact same SQL text.
_EXPRESSIONS: dict[str, str] = {
    "projects": "to_tsvector('simple', coalesce(name, '') || ' ' || coalesce(description, ''))",
    "tasks": "to_tsvector('simple', coalesce(title, '') || ' ' || coalesce(description, ''))",
}


def upgrade() -> None:
    """Add the generated tsvector columns and their GIN indexes."""
    for table, expression in _EXPRESSIONS.items():
        op.add_column(
            table,
            sa.Column(
                "search_vector",
                postgresql.TSVECTOR(),
                sa.Computed(expression, persisted=True),
                nullable=True,
            ),
        )
        op.create_index(
            f"ix_{table}_search_vector",
            table,
            ["search_vector"],
            postgresql_using="gin",
        )


def downgrade() -> None:
    """Drop the search indexes and the generated columns."""
    for table in reversed(list(_EXPRESSIONS)):
        op.drop_index(f"ix_{table}_search_vector", table_name=table)
        op.drop_column(table, "search_vector")
