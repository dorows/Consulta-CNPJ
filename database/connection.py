"""Singleton de conexão DuckDB com zipfs carregado."""

import duckdb

from config import DB_PATH

_conn: duckdb.DuckDBPyConnection | None = None


def get_connection() -> duckdb.DuckDBPyConnection:
    global _conn
    if _conn is None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        _conn = duckdb.connect(str(DB_PATH))
        _conn.execute("SET memory_limit = '8GB';")
        _conn.execute("SET temp_directory = 'data/tmp';")
        _conn.execute("INSTALL zipfs FROM community; LOAD zipfs;")
    return _conn
