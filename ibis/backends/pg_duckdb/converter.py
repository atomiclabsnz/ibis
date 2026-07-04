"""Converter for the pg_duckdb backend.

pg_duckdb speaks the PostgreSQL wire protocol, so the PostgreSQL result
converters apply unchanged.
"""

from __future__ import annotations

# Re-export the PostgreSQL converters for pg_duckdb compatibility.
from ibis.backends.postgres.converter import *  # noqa: F403
