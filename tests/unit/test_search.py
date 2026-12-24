"""The SQL shape of the `?q=` full-text filter — without a database.

`make_listing` is the one place a hot query is assembled, and the full-text branch has
invariants that a database-free test can still pin down: the filter is expressed as
`search_vector @@ websearch_to_tsquery('simple', <input>)`, it is absent unless `q` has
something in it, and the text-search config in the query equals the one baked into the
STORED generated column (a different config would bypass the GIN index).
"""

from __future__ import annotations

from typing import cast

import pytest
from sqlalchemy.dialects import registry
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project
from app.models.task import Task
from app.repositories.project import ProjectRepository
from app.repositories.task import TaskRepository

pytestmark = pytest.mark.unit

#: Resolved through the public registry (`load` returns the dialect class).
_DIALECT = registry.load("postgresql.psycopg")()


def _task_sql(*, q: str | None = None, search: str | None = None) -> str:
    repo = TaskRepository(cast("AsyncSession", None))
    return str(repo.make_listing(q=q, search=search).compile(dialect=_DIALECT))


def _project_sql(*, q: str | None = None, search: str | None = None) -> str:
    repo = ProjectRepository(cast("AsyncSession", None))
    return str(repo.make_listing(q=q, search=search).compile(dialect=_DIALECT))


class TestTaskFullText:
    def test_q_compiles_to_a_websearch_match_against_the_indexed_vector(self) -> None:
        sql = _task_sql(q="release plan")
        assert "tasks.search_vector @@" in sql
        assert "websearch_to_tsquery('simple', " in sql

    def test_q_value_is_bound_not_interpolated(self) -> None:
        assert "release plan" not in _task_sql(q="release plan")

    def test_no_q_means_no_tsquery_clause(self) -> None:
        assert "websearch_to_tsquery" not in _task_sql(search="x")

    @pytest.mark.parametrize("blank", ["", "   ", "\t\n"])
    def test_blank_q_is_ignored(self, blank: str) -> None:
        assert "websearch_to_tsquery" not in _task_sql(q=blank)

    def test_q_and_substring_search_are_independent_filters(self) -> None:
        sql = _task_sql(q="release", search="plan")
        assert "websearch_to_tsquery" in sql
        assert "ILIKE" in sql


class TestProjectFullText:
    def test_q_compiles_to_a_websearch_match_against_the_indexed_vector(self) -> None:
        sql = _project_sql(q="quarterly reports")
        assert "projects.search_vector @@" in sql
        assert "websearch_to_tsquery('simple', " in sql

    def test_no_q_means_no_tsquery_clause(self) -> None:
        assert "websearch_to_tsquery" not in _project_sql(search="x")

    def test_blank_q_is_ignored(self) -> None:
        assert "websearch_to_tsquery" not in _project_sql(q="  ")


class TestConfigMatchesGeneratedColumns:
    """The query config and the STORED column's config must be the same literal."""

    @pytest.mark.parametrize(
        ("table", "expected"),
        [
            (Task.__table__, "to_tsvector('simple', coalesce(title, ''"),
            (Project.__table__, "to_tsvector('simple', coalesce(name, ''"),
        ],
    )
    def test_generated_column_uses_the_simple_config(self, table: object, expected: str) -> None:
        from sqlalchemy import Table

        assert isinstance(table, Table)
        computed = table.c.search_vector.computed
        assert computed is not None
        assert expected in str(computed.sqltext)
