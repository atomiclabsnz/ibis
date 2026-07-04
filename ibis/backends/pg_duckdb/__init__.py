"""pg_duckdb backend.

pg_duckdb (https://github.com/duckdb/pg_duckdb) is a PostgreSQL extension that
embeds DuckDB into PostgreSQL. It speaks the PostgreSQL wire protocol and
queries are parsed and planned by PostgreSQL before being handed to DuckDB for
execution, so this backend is a thin subclass of the PostgreSQL backend.

The key differences from vanilla PostgreSQL are:

* ``duckdb.force_execution`` is enabled on connect so that queries actually run
  in DuckDB rather than the PostgreSQL executor (see ``force_execution``).
* The compiler uses :class:`PgDuckDBType`, which additionally understands
  DuckDB-native type names that can surface during schema introspection.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ibis.backends.postgres import Backend as PostgresBackend
from ibis.backends.sql.compilers.pg_duckdb import PgDuckDBCompiler

if TYPE_CHECKING:
    import psycopg

__all__ = ("Backend",)


class Backend(PostgresBackend):
    """pg_duckdb backend for Ibis.

    pg_duckdb embeds DuckDB inside PostgreSQL, giving DuckDB's analytical
    execution engine while retaining the PostgreSQL wire protocol and catalog.
    Because pg_duckdb parses and plans queries with PostgreSQL before handing
    them to DuckDB, Ibis' existing PostgreSQL SQL generation works as-is; this
    backend enables DuckDB execution and teaches Ibis about the extra
    DuckDB-native types.

    To learn more about pg_duckdb see: https://github.com/duckdb/pg_duckdb
    """

    name = "pg_duckdb"
    compiler = PgDuckDBCompiler()
    # PostgreSQL Python UDFs are registered as plpython3u functions, which the
    # PostgreSQL executor runs. When queries are routed to DuckDB (the point of
    # this backend), those functions cannot be invoked, so Python UDFs are not
    # supported here.
    supports_python_udfs = False

    def do_connect(
        self,
        host: str | None = None,
        user: str | None = None,
        password: str | None = None,
        port: int = 5432,
        database: str | None = None,
        schema: str | None = None,
        autocommit: bool = True,
        force_execution: bool = True,
        **kwargs: Any,
    ) -> None:
        """Create an Ibis client connected to a pg_duckdb-enabled PostgreSQL database.

        Parameters
        ----------
        host
            Hostname
        user
            Username
        password
            Password
        port
            Port number
        database
            Database to connect to
        schema
            PostgreSQL schema to use. If `None`, use the default `search_path`.
        autocommit
            Whether or not to autocommit
        force_execution
            Whether to enable ``duckdb.force_execution`` on the session, which
            makes pg_duckdb route queries through DuckDB rather than the
            PostgreSQL executor. Defaults to `True`, which is the reason to use
            this backend over the plain `postgres` backend. Set to `False` to
            leave the session default in place (DuckDB is then only used for
            queries that touch DuckDB/Parquet/Iceberg tables).
        kwargs
            Additional keyword arguments to pass to the backend client connection.

        Examples
        --------
        >>> import os
        >>> import ibis
        >>> host = os.environ.get("IBIS_TEST_PG_DUCKDB_HOST", "localhost")
        >>> user = os.environ.get("IBIS_TEST_PG_DUCKDB_USER", "postgres")
        >>> password = os.environ.get("IBIS_TEST_PG_DUCKDB_PASSWORD", "postgres")
        >>> database = os.environ.get("IBIS_TEST_PG_DUCKDB_DATABASE", "ibis_testing")
        >>> con = ibis.pg_duckdb.connect(
        ...     database=database, host=host, user=user, password=password
        ... )  # doctest: +SKIP
        >>> con.list_tables()  # doctest: +SKIP
        [...]
        """
        self._force_execution = force_execution
        super().do_connect(
            host=host,
            user=user,
            password=password,
            port=port,
            database=database,
            schema=schema,
            autocommit=autocommit,
            **kwargs,
        )

    def _post_connect(self) -> None:
        super()._post_connect()
        # Enable DuckDB execution for the session. This is what makes queries
        # run in DuckDB instead of the PostgreSQL executor.
        if getattr(self, "_force_execution", True):
            with (con := self.con).cursor() as cursor, con.transaction():
                cursor.execute("SET duckdb.force_execution = true")

    @classmethod
    def from_connection(
        cls, con: psycopg.Connection, /, *, force_execution: bool = True
    ) -> Backend:
        """Create an Ibis client from an existing pg_duckdb connection.

        Parameters
        ----------
        con
            An existing connection to a pg_duckdb-enabled PostgreSQL database.
        force_execution
            Whether to enable ``duckdb.force_execution`` on the session.
        """
        new_backend = cls()
        new_backend._can_reconnect = False
        new_backend._force_execution = force_execution
        new_backend.con = con
        new_backend._post_connect()
        return new_backend
