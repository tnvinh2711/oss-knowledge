#!/usr/bin/env python3
"""reindex.py — rebuild memory/index.db from memory/**/*.md.

The markdown files under memory/ are the source of truth. This script reads
them, populates the SQLite + FTS5 retrieval index, and refreshes the auto-
generated sections of memory/MEMORY.md.

Usage:
    python tools/reindex.py            # full rebuild
    python tools/reindex.py --quiet    # less stdout

This is intentionally tolerant: missing fields, partial frontmatter, and
free-form notes are all OK. Anything we can't parse is skipped with a warning.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


# ---------- root resolution & paths ----------

def find_root() -> Path:
    return Path(__file__).resolve().parent.parent


ROOT = find_root()
MEMORY_DIR = ROOT / "memory"
DB_PATH = MEMORY_DIR / "index.db"
SCHEMA_PATH = MEMORY_DIR / "schema.sql"
INDEX_MD = MEMORY_DIR / "MEMORY.md"


# ---------- frontmatter parser (stdlib only) ----------

FM_DELIM = re.compile(r"^---\s*$", re.MULTILINE)


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Parse a tiny subset of YAML frontmatter. Returns (fm, body)."""
    if not text.startswith("---"):
        return {}, text
    parts = text.split("\n", 1)
    if len(parts) < 2:
        return {}, text
    rest = parts[1]
    end_idx = rest.find("\n---")
    if end_idx == -1:
        return {}, text
    fm_text = rest[:end_idx]
    after = rest[end_idx + len("\n---"):]
    if after.startswith("\n"):
        after = after[1:]
    fm: dict[str, Any] = {}
    for raw in fm_text.splitlines():
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip()
        if value.startswith("[") and value.endswith("]"):
            inner = value[1:-1].strip()
            if not inner:
                fm[key] = []
            else:
                fm[key] = [x.strip().strip('"').strip("'") for x in inner.split(",") if x.strip()]
        elif value in ("", "null", "~"):
            fm[key] = None
        elif value in ("true", "True"):
            fm[key] = True
        elif value in ("false", "False"):
            fm[key] = False
        else:
            fm[key] = value.strip('"').strip("'")
    return fm, after


# ---------- DB setup ----------

def open_db(quiet: bool) -> sqlite3.Connection:
    if not SCHEMA_PATH.exists():
        sys.stderr.write(f"error: schema not found at {SCHEMA_PATH}\n")
        sys.exit(2)
    fresh = not DB_PATH.exists()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    conn.executescript(schema)
    if fresh and not quiet:
        print(f"created {DB_PATH.relative_to(ROOT)}")
    # Wipe data tables; FTS5 too. CREATE-IF-NOT-EXISTS keeps the schema.
    for table in (
        "vuln_packages",
        "vulnerabilities",
        "packages",
        "licenses",
        "target_license_policy",
        "sources",
        "vuln_fts",
        "package_fts",
    ):
        conn.execute(f"DELETE FROM {table}")
    conn.commit()
    return conn


# ---------- per-type ingesters ----------

def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ingest_package(conn: sqlite3.Connection, fm: dict, body: str, path: Path) -> None:
    pid = fm.get("id") or fm.get("package_id")
    if not pid:
        return
    versions_seen = fm.get("versions_seen") or []
    if isinstance(versions_seen, list):
        versions_json = json.dumps(versions_seen)
    else:
        versions_json = json.dumps([versions_seen])
    conn.execute(
        """INSERT OR REPLACE INTO packages
           (package_id, namespace, name, language, ecosystem, declared_license,
            latest_version, versions_seen, md_path, updated_at)
           VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (
            pid,
            fm.get("namespace"),
            fm.get("name"),
            fm.get("language"),
            fm.get("ecosystem"),
            fm.get("declared_license"),
            fm.get("latest_version"),
            versions_json,
            rel(path),
            fm.get("updated") or now_iso(),
        ),
    )
    description = extract_first_paragraph(body)
    notes = body
    conn.execute(
        "INSERT INTO package_fts (package_id, description, notes) VALUES (?,?,?)",
        (pid, description, notes),
    )
    # Inline vuln_packages rows from body table (if present)
    for vp in extract_vuln_table(body):
        vid = vp.get("vuln_id")
        affected = vp.get("affected_version") or fm.get("latest_version") or ""
        fixed = vp.get("fixed_version")
        if not vid:
            continue
        conn.execute(
            """INSERT OR REPLACE INTO vuln_packages
               (vuln_id, package_id, affected_version, fixed_version)
               VALUES (?,?,?,?)""",
            (vid, pid, affected, fixed),
        )


def ingest_vuln(conn: sqlite3.Connection, fm: dict, body: str, path: Path) -> None:
    vid = fm.get("id") or fm.get("vuln_id")
    if not vid:
        return
    refs = fm.get("refs") or []
    refs_json = json.dumps(refs if isinstance(refs, list) else [refs])
    cvss = fm.get("cvss_score")
    try:
        cvss_val = float(cvss) if cvss not in (None, "", "null") else None
    except (TypeError, ValueError):
        cvss_val = None
    conn.execute(
        """INSERT OR REPLACE INTO vulnerabilities
           (vuln_id, severity, cvss_score, summary, refs, md_path, updated_at)
           VALUES (?,?,?,?,?,?,?)""",
        (
            vid,
            fm.get("severity"),
            cvss_val,
            fm.get("summary"),
            refs_json,
            rel(path),
            fm.get("updated") or now_iso(),
        ),
    )
    summary = fm.get("summary") or extract_first_paragraph(body)
    conn.execute(
        "INSERT INTO vuln_fts (vuln_id, summary, details) VALUES (?,?,?)",
        (vid, summary or "", body),
    )
    # Optional: vulns may declare affected packages in frontmatter `affects: [pkg@ver, ...]`
    for entry in fm.get("affects") or []:
        if not isinstance(entry, str):
            continue
        if "@" not in entry:
            continue
        pkg, _, ver = entry.partition("@")
        conn.execute(
            """INSERT OR REPLACE INTO vuln_packages
               (vuln_id, package_id, affected_version, fixed_version)
               VALUES (?,?,?,?)""",
            (vid, pkg.strip(), ver.strip(), fm.get("fixed_version")),
        )


def ingest_license(conn: sqlite3.Connection, fm: dict, body: str, path: Path) -> None:
    spdx = fm.get("id") or fm.get("spdx_id")
    if not spdx:
        return
    conn.execute(
        "INSERT OR REPLACE INTO licenses (spdx_id, type, md_path) VALUES (?,?,?)",
        (spdx, fm.get("license_type") or fm.get("type_class"), rel(path)),
    )


def ingest_source(conn: sqlite3.Connection, fm: dict, body: str, path: Path) -> None:
    sid = fm.get("id") or fm.get("source_id") or path.stem
    conn.execute(
        """INSERT OR REPLACE INTO sources
           (source_id, source_type, source_path, ingested_at) VALUES (?,?,?,?)""",
        (
            sid,
            fm.get("source_type"),
            fm.get("source_path") or rel(path),
            fm.get("ingested_at") or fm.get("updated") or now_iso(),
        ),
    )


def ingest_target(conn: sqlite3.Connection, body: str, path: Path) -> None:
    """Parse `## Target: <name>` blocks, populate target_license_policy."""
    blocks = re.split(r"^##\s+Target:\s*", body, flags=re.MULTILINE)
    for block in blocks[1:]:
        first_nl = block.find("\n")
        if first_nl == -1:
            continue
        target_name = block[:first_nl].strip()
        chunk = block[first_nl:]
        # Find License Policy subsection and stop at next ### or ## or end
        m = re.search(r"###\s+License Policy\s*\n(.*?)(?=\n###\s|\n##\s|\Z)", chunk, re.DOTALL)
        if not m:
            continue
        policy = m.group(1)
        for status, pattern in (
            ("allowed", r"\*\*allowed\*\*\s*:\s*([^\n]+)"),
            ("forbidden", r"\*\*forbidden\*\*\s*:\s*([^\n]+)"),
        ):
            mm = re.search(pattern, policy, re.IGNORECASE)
            if mm:
                for spdx in [x.strip() for x in mm.group(1).split(",") if x.strip()]:
                    conn.execute(
                        """INSERT OR REPLACE INTO target_license_policy
                           (target_name, spdx_id, status, notes) VALUES (?,?,?,?)""",
                        (target_name, spdx, status, None),
                    )
        # conditional: lines under "**conditional**:"
        cm = re.search(r"\*\*conditional\*\*\s*:\s*\n((?:\s*-\s*[^\n]+\n?)+)", policy, re.IGNORECASE)
        if cm:
            for li in cm.group(1).splitlines():
                li = li.strip()
                if not li.startswith("-"):
                    continue
                li = li[1:].strip()
                # split "SPDX[, SPDX] — note" or "SPDX: note"
                head, sep, note = li.partition("—") if "—" in li else li.partition(":")
                spdxes = [x.strip() for x in head.split(",") if x.strip()]
                for spdx in spdxes:
                    if not spdx:
                        continue
                    conn.execute(
                        """INSERT OR REPLACE INTO target_license_policy
                           (target_name, spdx_id, status, notes) VALUES (?,?,?,?)""",
                        (target_name, spdx, "conditional", note.strip() or None),
                    )


# ---------- helpers ----------

def extract_first_paragraph(body: str) -> str:
    for chunk in body.split("\n\n"):
        chunk = chunk.strip()
        if not chunk or chunk.startswith("#") or chunk.startswith("|") or chunk.startswith("-"):
            continue
        return chunk[:500]
    return ""


def extract_vuln_table(body: str) -> list[dict]:
    """Read a ## Vulnerabilities markdown table out of a package body, if present.

    Expected header row contains "Vuln ID" (case-insensitive). The first data
    column is the GHSA/CVE id, optional "Affected version" and "Fixed in".
    """
    out: list[dict] = []
    lines = body.splitlines()
    in_table = False
    cols: list[str] = []
    for line in lines:
        if not in_table:
            if line.strip().startswith("|") and "vuln" in line.lower() and "id" in line.lower():
                cols = [c.strip().lower() for c in line.strip().strip("|").split("|")]
                in_table = True
            continue
        # in_table: skip alignment row
        if set(line.strip().replace("|", "").replace(" ", "").replace("-", "").replace(":", "")) == set():
            continue
        if not line.strip().startswith("|"):
            in_table = False
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != len(cols):
            continue
        row = dict(zip(cols, cells))
        out.append({
            "vuln_id": row.get("vuln id") or row.get("vuln_id") or row.get("id"),
            "affected_version": row.get("affected version") or row.get("affected"),
            "fixed_version": row.get("fixed in") or row.get("fixed_version") or row.get("fixed"),
        })
    return out


# ---------- walker ----------

def walk_and_ingest(conn: sqlite3.Connection, quiet: bool) -> dict[str, int]:
    counts = {"package": 0, "vuln": 0, "license": 0, "source": 0, "target": 0, "other": 0, "skip": 0}
    for path in sorted(MEMORY_DIR.rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        fm, body = parse_frontmatter(text)
        ftype = (fm.get("type") or "").strip().lower()
        try:
            if ftype == "package":
                ingest_package(conn, fm, body, path); counts["package"] += 1
            elif ftype == "vuln":
                ingest_vuln(conn, fm, body, path); counts["vuln"] += 1
            elif ftype == "license":
                ingest_license(conn, fm, body, path); counts["license"] += 1
            elif ftype in ("report-index", "source"):
                ingest_source(conn, fm, body, path); counts["source"] += 1
            elif ftype == "target":
                ingest_target(conn, body, path); counts["target"] += 1
            else:
                counts["other"] += 1
        except Exception as e:
            if not quiet:
                sys.stderr.write(f"warning: skipping {rel(path)}: {e}\n")
            counts["skip"] += 1
    conn.commit()
    return counts


# ---------- MEMORY.md regeneration ----------

INGEST_BLOCKS = ("packages", "vulns", "licenses", "sources")


def regenerate_index_md(conn: sqlite3.Connection) -> None:
    if not INDEX_MD.exists():
        return
    text = INDEX_MD.read_text(encoding="utf-8")

    # Snapshot date line
    text = re.sub(
        r"^>\s*\*\*Snapshot date:\*\*.*$",
        f"> **Snapshot date:** {now_iso()}",
        text,
        count=1,
        flags=re.MULTILINE,
    )

    sections = {
        "packages": render_packages_section(conn),
        "vulns": render_vulns_section(conn),
        "licenses": render_licenses_section(conn),
        "sources": render_sources_section(conn),
    }
    for key, content in sections.items():
        start = f"<!-- ingest:{key}:start -->"
        end = f"<!-- ingest:{key}:end -->"
        pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), re.DOTALL)
        replacement = start + "\n" + content + "\n" + end
        text = pattern.sub(replacement, text, count=1)
    INDEX_MD.write_text(text, encoding="utf-8")


def render_packages_section(conn: sqlite3.Connection) -> str:
    rows = conn.execute(
        """SELECT p.package_id, p.declared_license, p.md_path,
                  COALESCE(c.n, 0) AS vuln_count
           FROM packages p
           LEFT JOIN (
             SELECT package_id, COUNT(DISTINCT vuln_id) AS n
             FROM vuln_packages GROUP BY package_id
           ) c ON c.package_id = p.package_id
           ORDER BY vuln_count DESC, p.package_id ASC
           LIMIT 25"""
    ).fetchall()
    if not rows:
        return "_(empty — run `/oss-ingest` to populate)_"
    out = []
    for r in rows:
        out.append(
            f"- [{r['package_id']}]({Path(r['md_path']).relative_to('memory').as_posix()}) — "
            f"{r['vuln_count']} vulns, {r['declared_license'] or 'license unknown'}"
        )
    return "\n".join(out)


def render_vulns_section(conn: sqlite3.Connection) -> str:
    rows = conn.execute(
        """SELECT vuln_id, severity, summary, md_path
           FROM vulnerabilities
           WHERE severity IN ('CRITICAL', 'HIGH')
           ORDER BY CASE severity WHEN 'CRITICAL' THEN 0 ELSE 1 END, vuln_id
           LIMIT 25"""
    ).fetchall()
    if not rows:
        return "_(empty)_"
    out = []
    for r in rows:
        link = Path(r["md_path"]).relative_to("memory").as_posix()
        sm = (r["summary"] or "").strip().replace("\n", " ")
        if len(sm) > 80:
            sm = sm[:77] + "..."
        out.append(f"- [{r['vuln_id']}]({link}) — **{r['severity']}** {sm}")
    return "\n".join(out)


def render_licenses_section(conn: sqlite3.Connection) -> str:
    rows = conn.execute("SELECT spdx_id, type, md_path FROM licenses ORDER BY spdx_id").fetchall()
    if not rows:
        return "_(empty)_"
    out = []
    for r in rows:
        link = Path(r["md_path"]).relative_to("memory").as_posix()
        out.append(f"- [{r['spdx_id']}]({link}) — {r['type'] or 'type unknown'}")
    return "\n".join(out)


def render_sources_section(conn: sqlite3.Connection) -> str:
    rows = conn.execute(
        "SELECT source_id, source_type, source_path, ingested_at FROM sources ORDER BY ingested_at DESC"
    ).fetchall()
    if not rows:
        return "_(empty)_"
    out = []
    for r in rows:
        out.append(
            f"- `{r['source_id']}` ({r['source_type']}) — {r['source_path']} — {r['ingested_at']}"
        )
    return "\n".join(out)


# ---------- main ----------

def main(argv: list[str]) -> int:
    quiet = "--quiet" in argv
    if not MEMORY_DIR.exists():
        sys.stderr.write(f"error: {MEMORY_DIR} does not exist\n")
        return 2
    conn = open_db(quiet=quiet)
    try:
        counts = walk_and_ingest(conn, quiet=quiet)
        regenerate_index_md(conn)
    finally:
        conn.close()
    if not quiet:
        print(json.dumps({"indexed": counts, "db": rel(DB_PATH)}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
