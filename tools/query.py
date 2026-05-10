#!/usr/bin/env python3
"""query.py — run arbitrary SQL against memory/index.db, print rows as JSON.

Usage:
    python tools/query.py "<sql>" [param1 param2 ...]
    python tools/query.py --schema      # print the schema
    python tools/query.py --tables      # list tables and row counts

Run from the oss-knowledge/ root or any subdirectory; the DB path is resolved
relative to this script's parent directory.
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path


def find_root() -> Path:
    return Path(__file__).resolve().parent.parent


def open_db() -> sqlite3.Connection:
    root = find_root()
    db_path = root / "memory" / "index.db"
    if not db_path.exists():
        sys.stderr.write(
            f"error: {db_path} not found.\n"
            "  Build it first: python tools/reindex.py\n"
        )
        sys.exit(2)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def cmd_schema(conn: sqlite3.Connection) -> None:
    rows = conn.execute(
        "SELECT type, name, sql FROM sqlite_master "
        "WHERE type IN ('table', 'index') AND name NOT LIKE 'sqlite_%' "
        "ORDER BY type DESC, name"
    ).fetchall()
    for r in rows:
        if r["sql"]:
            print(r["sql"] + ";")


def cmd_tables(conn: sqlite3.Connection) -> None:
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' "
        "AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()
    out = []
    for r in rows:
        try:
            count = conn.execute(f"SELECT COUNT(*) AS n FROM {r['name']}").fetchone()["n"]
        except sqlite3.DatabaseError:
            count = None
        out.append({"table": r["name"], "rows": count})
    print(json.dumps(out, indent=2))


def cmd_sql(conn: sqlite3.Connection, sql: str, params: list[str]) -> None:
    try:
        cur = conn.execute(sql, params)
    except sqlite3.DatabaseError as e:
        sys.stderr.write(f"sql error: {e}\n")
        sys.exit(1)
    if cur.description is None:
        conn.commit()
        print(json.dumps({"changes": conn.total_changes}))
        return
    cols = [d[0] for d in cur.description]
    rows = [dict(zip(cols, row)) for row in cur.fetchall()]
    print(json.dumps(rows, indent=2, default=str))


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        sys.stderr.write(__doc__)
        return 2
    conn = open_db()
    try:
        first = argv[1]
        if first == "--schema":
            cmd_schema(conn)
        elif first == "--tables":
            cmd_tables(conn)
        else:
            cmd_sql(conn, first, argv[2:])
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
