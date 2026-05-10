#!/usr/bin/env python3
"""search.py — FTS5 full-text search across vuln summaries and package descriptions.

Usage:
    python tools/search.py "<query terms>"           # search both indexes
    python tools/search.py --vulns "<terms>"         # vuln summaries only
    python tools/search.py --packages "<terms>"      # package descriptions only
    python tools/search.py --limit 20 "<terms>"      # cap results

FTS5 query syntax cheat-sheet:
    deserialization                # any token "deserialization"
    "remote code"                  # exact phrase
    rce OR injection               # disjunction
    rce AND NOT log4j              # boolean
    deser*                         # prefix
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path


def find_root() -> Path:
    return Path(__file__).resolve().parent.parent


def open_db() -> sqlite3.Connection:
    db_path = find_root() / "memory" / "index.db"
    if not db_path.exists():
        sys.stderr.write(
            f"error: {db_path} not found.\n"
            "  Build it first: python tools/reindex.py\n"
        )
        sys.exit(2)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def search_vulns(conn: sqlite3.Connection, query: str, limit: int) -> list[dict]:
    rows = conn.execute(
        """
        SELECT f.vuln_id, v.severity, snippet(vuln_fts, 1, '[', ']', '...', 12) AS snippet,
               v.md_path, rank
        FROM vuln_fts f
        LEFT JOIN vulnerabilities v ON v.vuln_id = f.vuln_id
        WHERE vuln_fts MATCH ?
        ORDER BY rank
        LIMIT ?
        """,
        (query, limit),
    ).fetchall()
    return [dict(r) for r in rows]


def search_packages(conn: sqlite3.Connection, query: str, limit: int) -> list[dict]:
    rows = conn.execute(
        """
        SELECT f.package_id, snippet(package_fts, 1, '[', ']', '...', 12) AS snippet,
               p.declared_license, p.md_path, rank
        FROM package_fts f
        LEFT JOIN packages p ON p.package_id = f.package_id
        WHERE package_fts MATCH ?
        ORDER BY rank
        LIMIT ?
        """,
        (query, limit),
    ).fetchall()
    return [dict(r) for r in rows]


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        sys.stderr.write(__doc__)
        return 2

    args = argv[1:]
    mode = "both"
    limit = 20

    while args and args[0].startswith("--"):
        flag = args.pop(0)
        if flag == "--vulns":
            mode = "vulns"
        elif flag == "--packages":
            mode = "packages"
        elif flag == "--limit":
            if not args:
                sys.stderr.write("error: --limit needs a number\n")
                return 2
            try:
                limit = int(args.pop(0))
            except ValueError:
                sys.stderr.write("error: --limit must be an integer\n")
                return 2
        else:
            sys.stderr.write(f"error: unknown flag {flag}\n")
            return 2

    if not args:
        sys.stderr.write("error: missing query\n")
        return 2

    query = " ".join(args)
    conn = open_db()
    try:
        out: dict[str, list[dict]] = {}
        if mode in ("both", "vulns"):
            out["vulns"] = search_vulns(conn, query, limit)
        if mode in ("both", "packages"):
            out["packages"] = search_packages(conn, query, limit)
        print(json.dumps(out, indent=2, default=str))
    except sqlite3.DatabaseError as e:
        sys.stderr.write(f"fts error: {e}\n")
        return 1
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
