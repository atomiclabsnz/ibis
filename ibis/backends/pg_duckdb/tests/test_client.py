from __future__ import annotations

import pytest

import ibis
from ibis.util import gen_name

pytest.importorskip("psycopg")


def test_backend_name(con):
    assert con.name == "pg_duckdb"


def test_force_execution_enabled_by_default(con):
    # The whole point of the pg_duckdb backend is to route queries through
    # DuckDB, which requires ``duckdb.force_execution`` to be enabled.
    (value,) = con.raw_sql("SHOW duckdb.force_execution").fetchone()
    assert value == "on"


def test_queries_are_pushed_to_duckdb(con):
    t = con.table("functional_alltypes")
    expr = t.group_by("string_col").agg(n=t.count())
    sql = con.compile(expr)
    with con._safe_raw_sql(f"EXPLAIN {sql}") as cur:
        plan = "\n".join(row[0] for row in cur.fetchall())
    assert "DuckDB" in plan


def test_compiles_with_postgres_grammar(con):
    # pg_duckdb parses/plans with PostgreSQL before handing off to DuckDB, so
    # the emitted SQL must remain valid PostgreSQL grammar. Reuse the parent
    # PostgreSQL dialect for compilation.
    t = con.table("functional_alltypes")
    sql = con.compile(t.limit(1))
    assert isinstance(sql, str)
    assert sql


def test_create_and_read_temp_table(con):
    name = gen_name("pg_duckdb_temp")
    t = ibis.memtable({"a": [1, 2, 3], "b": ["x", "y", "z"]})
    created = con.create_table(name, t, temp=True)
    try:
        result = created.order_by("a").to_pandas()
        assert list(result["a"]) == [1, 2, 3]
        assert list(result["b"]) == ["x", "y", "z"]
    finally:
        con.drop_table(name, force=True)


def test_force_execution_can_be_disabled(con):
    other = ibis.pg_duckdb.connect(
        host=con.con.info.host,
        port=con.con.info.port,
        user=con.con.info.user,
        password=con.con.info.password,
        database=con.con.info.dbname,
        force_execution=False,
    )
    try:
        (value,) = other.raw_sql("SHOW duckdb.force_execution").fetchone()
        assert value == "off"
    finally:
        other.disconnect()
