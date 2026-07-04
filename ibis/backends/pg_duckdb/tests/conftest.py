from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any

import pytest

import ibis
from ibis.backends.tests.base import ServiceBackendTest

if TYPE_CHECKING:
    from collections.abc import Iterable
    from pathlib import Path

    import ibis.expr.types as ir

PG_USER = os.environ.get(
    "IBIS_TEST_PG_DUCKDB_USER",
    os.environ.get("IBIS_TEST_POSTGRES_USER", os.environ.get("PGUSER", "postgres")),
)
PG_PASS = os.environ.get(
    "IBIS_TEST_PG_DUCKDB_PASSWORD",
    os.environ.get(
        "IBIS_TEST_POSTGRES_PASSWORD", os.environ.get("PGPASSWORD", "postgres")
    ),
)
PG_HOST = os.environ.get(
    "IBIS_TEST_PG_DUCKDB_HOST",
    os.environ.get("IBIS_TEST_POSTGRES_HOST", os.environ.get("PGHOST", "localhost")),
)
PG_PORT = os.environ.get(
    "IBIS_TEST_PG_DUCKDB_PORT",
    os.environ.get("IBIS_TEST_POSTGRES_PORT", os.environ.get("PGPORT", "5432")),
)
IBIS_TEST_PG_DUCKDB_DB = os.environ.get(
    "IBIS_TEST_PG_DUCKDB_DATABASE",
    os.environ.get(
        "IBIS_TEST_POSTGRES_DATABASE", os.environ.get("PGDATABASE", "ibis_testing")
    ),
)


class TestConf(ServiceBackendTest):
    """Test configuration for the pg_duckdb backend.

    pg_duckdb is PostgreSQL-compatible (it embeds DuckDB into PostgreSQL), so
    the test configuration mirrors the PostgreSQL backend. The connection
    enables ``duckdb.force_execution`` so that the shared backend test suite
    exercises the DuckDB execution path rather than the PostgreSQL executor.
    """

    # pg_duckdb rounds half to even for double precision, matching PostgreSQL
    returned_timestamp_unit = "s"
    supports_structs = False
    supports_map = True
    rounding_method = "half_to_even"
    service_name = "pg_duckdb"
    deps = ("psycopg",)

    driver_supports_multiple_statements = True

    @property
    def map(self) -> ir.Table | None:
        return self.connection.table("map").cast({"kv": "map<string, int>"})

    @property
    def test_files(self) -> Iterable[Path]:
        return self.data_dir.joinpath("csv").glob("*.csv")

    def preload(self) -> None:
        # Data is streamed to the server client-side in ``_load_data`` via
        # ``COPY FROM STDIN``, so there is no need to copy files into a
        # container's data volume first.
        pass

    def _load_data(self, **_: Any) -> None:
        """Load test data into pg_duckdb.

        The DDL creates the tables (and populates the small, inline ones); the
        CSV-backed tables are then loaded with client-side ``COPY FROM STDIN``.
        Streaming the data avoids depending on a server-side ``/data`` volume,
        so the same path works both in CI and against a remote server.
        """
        with self.connection._safe_raw_sql(";".join(self.ddl_script)):
            pass

        con = self.connection.con
        existing_tables = set(self.connection.list_tables())
        for csv_file in self.test_files:
            table_name = csv_file.stem
            if table_name not in existing_tables:
                continue
            schema = self.connection.get_schema(table_name)
            col_list = ", ".join(f'"{c}"' for c in schema.keys())
            copy_sql = (
                f'COPY "{table_name}" ({col_list}) '
                "FROM STDIN WITH (FORMAT CSV, HEADER true)"
            )
            with con.cursor() as cur, open(csv_file) as f, cur.copy(copy_sql) as copy:
                while data := f.read(8192):
                    copy.write(data)
            con.commit()

    @staticmethod
    def connect(*, tmpdir, worker_id, **kw):  # noqa: ARG004
        return ibis.pg_duckdb.connect(
            host=PG_HOST,
            port=PG_PORT,
            user=PG_USER,
            password=PG_PASS,
            database=IBIS_TEST_PG_DUCKDB_DB,
            **kw,
        )


@pytest.fixture(scope="session")
def con(tmp_path_factory, data_dir, worker_id):
    with TestConf.load_data(data_dir, tmp_path_factory, worker_id) as be:
        yield be.connection


@pytest.fixture(scope="module")
def alltypes(con):
    return con.table("functional_alltypes")


@pytest.fixture(scope="module")
def df(alltypes):
    return alltypes.execute()


@pytest.fixture(scope="module")
def intervals(con):
    return con.table("intervals")
