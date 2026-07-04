"""pg_duckdb SQL compiler.

pg_duckdb (https://github.com/duckdb/pg_duckdb) is a PostgreSQL extension that
embeds DuckDB. Queries are parsed and planned by PostgreSQL and then handed to
DuckDB for execution, so the emitted SQL must remain valid PostgreSQL grammar.

Because of that, the compiler is a thin subclass of :class:`PostgresCompiler`:
the vast majority of Ibis operations already compile to PostgreSQL-grammar SQL
that pg_duckdb happily pushes down to DuckDB. The differences are handled in the
type mapper (see :class:`PgDuckDBType`) and in the backend connection layer,
which enables ``duckdb.force_execution`` so that queries actually run in DuckDB.
"""

from __future__ import annotations

from ibis.backends.sql.compilers.postgres import PostgresCompiler
from ibis.backends.sql.datatypes import PgDuckDBType


class PgDuckDBCompiler(PostgresCompiler):
    """pg_duckdb SQL compiler.

    Inherits PostgreSQL compilation wholesale and only swaps in a type mapper
    that additionally understands DuckDB-native type names.
    """

    __slots__ = ()

    type_mapper = PgDuckDBType


compiler = PgDuckDBCompiler()
