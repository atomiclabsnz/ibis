"""Offline tests for the pg_duckdb type mapper.

These do not require a running pg_duckdb server.
"""

from __future__ import annotations

import pytest

import ibis.expr.datatypes as dt
from ibis.backends.sql.datatypes import PgDuckDBType, PostgresType


@pytest.mark.parametrize(
    ("typestr", "expected"),
    [
        # DuckDB-native 128-bit integers have no PostgreSQL equivalent and are
        # mapped to a wide decimal.
        ("hugeint", dt.Decimal(38, 0)),
        ("HUGEINT", dt.Decimal(38, 0)),
        ("uhugeint", dt.Decimal(38, 0)),
        ("hugeint[]", dt.Array(dt.Decimal(38, 0))),
        ("uhugeint[]", dt.Array(dt.Decimal(38, 0))),
    ],
)
def test_duckdb_specific_types(typestr, expected):
    assert PgDuckDBType.from_string(typestr) == expected


@pytest.mark.parametrize(
    ("typestr", "expected"),
    [
        ("integer", dt.Int32(nullable=True)),
        ("bigint", dt.Int64(nullable=True)),
        ("double precision", dt.Float64(nullable=True)),
        ("text", dt.String(nullable=True)),
        ("boolean", dt.Boolean(nullable=True)),
        ("numeric(10, 2)", dt.Decimal(10, 2, nullable=True)),
        ("timestamp", dt.Timestamp(scale=6, nullable=True)),
    ],
)
def test_standard_postgres_types_are_inherited(typestr, expected):
    # Everything that isn't DuckDB-specific should behave exactly like the
    # PostgreSQL type mapper.
    assert PgDuckDBType.from_string(typestr) == expected
    assert PgDuckDBType.from_string(typestr) == PostgresType.from_string(typestr)


def test_nullability_is_respected():
    assert PgDuckDBType.from_string("hugeint", nullable=False) == dt.Decimal(
        38, 0, nullable=False
    )
    assert PgDuckDBType.from_string("hugeint", nullable=True) == dt.Decimal(
        38, 0, nullable=True
    )
