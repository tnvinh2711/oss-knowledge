#!/usr/bin/env python3
"""ingest.py — fast deterministic parser for ORT markdown reports.

Scope: ORT's `*ort-report*.md` format only — the deterministic 95% case that
ort-web emits. Non-ORT markdown (vendor advisories, GHSA web exports, free-
form notes) is handled by the `/oss-ingest` slash command using AI parsing,
which routes those inputs around this script.

Why a focused script: parsing 50 vulns from a known table format takes <1s
and zero LLM tokens here, vs ~90s and 30k+ tokens via AI. The slash command
is the dispatcher; this script is the fast path.

Usage:
    python tools/ingest.py                       # scan input/ for *ort-report*.md
    python tools/ingest.py path/to/report.md     # parse a specific ORT report
    python tools/ingest.py path/to/dir/          # scan a directory recursively
    python tools/ingest.py --force               # re-ingest already-seen sources
    python tools/ingest.py --reindex             # skip parsing; only rebuild index.db
    python tools/ingest.py --no-reindex          # parse but skip the index rebuild
                                                  # (used by the /oss-ingest dispatcher
                                                  #  when an AI batch will follow)

Refuses to parse non-ORT markdown — those go through AI. Files whose name
doesn't contain `ort-report` are skipped with a notice.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


# ---------- paths ----------

ROOT = Path(__file__).resolve().parent.parent
INPUT_DIR = ROOT / "input"
MEMORY_DIR = ROOT / "memory"
PACKAGES_DIR = MEMORY_DIR / "packages"
VULNS_DIR = MEMORY_DIR / "vulnerabilities"
LICENSES_DIR = MEMORY_DIR / "licenses"
LANGUAGES_DIR = MEMORY_DIR / "languages"
REPORTS_DIR = MEMORY_DIR / "reports-index"


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------- frontmatter (read existing MD for merge) ----------

def parse_existing_frontmatter(path: Path) -> tuple[dict, str]:
    if not path.exists():
        return {}, ""
    text = path.read_text(encoding="utf-8")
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
    body = rest[end_idx + len("\n---"):].lstrip("\n")
    fm: dict = {}
    for raw in fm_text.splitlines():
        line = raw.strip()
        if not line or ":" not in line or line.startswith("#"):
            continue
        k, _, v = line.partition(":")
        v = v.strip()
        if v.startswith("[") and v.endswith("]"):
            inner = v[1:-1].strip()
            fm[k.strip()] = (
                [x.strip().strip('"').strip("'") for x in inner.split(",") if x.strip()]
                if inner else []
            )
        else:
            fm[k.strip()] = v.strip('"').strip("'")
    return fm, body


def write_md(path: Path, fm: dict, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fm = {k: v for k, v in fm.items() if v not in (None, "", [])}
    out = ["---"]
    for k, v in fm.items():
        if isinstance(v, list):
            out.append(f"{k}: [{', '.join(str(x) for x in v)}]")
        else:
            out.append(f"{k}: {v}")
    out.append("---")
    out.append("")
    out.append(body.rstrip() + "\n")
    path.write_text("\n".join(out), encoding="utf-8")


def merge_list(a, b) -> list:
    out: list = []
    for x in (a or []):
        if x not in out:
            out.append(x)
    for x in (b or []):
        if x not in out:
            out.append(x)
    return out


SEVERITY_ORDER = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1, "": 0}


def max_severity(a: str, b: str) -> str:
    if SEVERITY_ORDER.get((a or "").upper(), 0) >= SEVERITY_ORDER.get((b or "").upper(), 0):
        return a or b
    return b or a


PERMISSIVE = {"Apache-2.0", "MIT", "BSD-2-Clause", "BSD-3-Clause", "ISC", "Zlib", "0BSD", "Unlicense"}
WEAK_COPYLEFT = {"LGPL-2.1", "LGPL-3.0", "MPL-2.0", "EPL-2.0", "CDDL-1.0"}
COPYLEFT = {"GPL-2.0", "GPL-3.0"}
NETWORK_COPYLEFT = {"AGPL-3.0"}
NON_OSI = {"SSPL", "SSPL-1.0", "BUSL-1.1", "Commons-Clause"}


def classify_license(spdx: str) -> str:
    if spdx in PERMISSIVE:
        return "permissive"
    if spdx in WEAK_COPYLEFT:
        return "weak-copyleft"
    if spdx in COPYLEFT:
        return "copyleft"
    if spdx in NETWORK_COPYLEFT:
        return "network-copyleft"
    if spdx in NON_OSI:
        return "proprietary"
    return "unknown"


# ---------- entity upserts ----------

def upsert_package(
    package_id: str, *, namespace: str = "", name: str = "", language: str = "",
    ecosystem: str = "", declared_license: str = "", version: str = "",
    description: str = "", source_id: str = "",
    vuln_rows: list[dict] | None = None,
) -> Path:
    ns = namespace or (package_id.split(":", 1)[0] if ":" in package_id else "_misc")
    nm = name or (package_id.split(":", 1)[1] if ":" in package_id else package_id)
    safe_ns = ns.replace("/", "_")
    path = PACKAGES_DIR / safe_ns / f"{nm}.md"
    fm_old, _ = parse_existing_frontmatter(path)
    versions_seen = merge_list(fm_old.get("versions_seen") or [], [version] if version else [])
    sources = merge_list(
        fm_old.get("sources") or [],
        [f"reports-index/{source_id}.md"] if source_id else [],
    )
    fm = {
        "type": "package",
        "id": package_id,
        "namespace": ns,
        "name": nm,
        "language": language or fm_old.get("language", ""),
        "ecosystem": ecosystem or fm_old.get("ecosystem", ""),
        "declared_license": declared_license or fm_old.get("declared_license", ""),
        "latest_version": version or fm_old.get("latest_version", ""),
        "versions_seen": versions_seen,
        "sources": sources,
        "tags": merge_list(fm_old.get("tags") or [], [language, ecosystem]),
        "updated": now_iso(),
    }
    body_lines = [
        f"# {package_id}",
        "",
        description or "_(no description ingested)_",
        "",
        "## Versions seen",
    ]
    for v in versions_seen:
        body_lines.append(f"- {v}")
    body_lines += [
        "", "## Vulnerabilities", "",
        "| Vuln ID | Affected version | Fixed in | Severity |",
        "|---|---|---|---|",
    ]
    for r in (vuln_rows or []):
        body_lines.append(
            f"| {r.get('vuln_id', '')} | {r.get('affected_version', '')} | "
            f"{r.get('fixed_version', '')} | {r.get('severity', '')} |"
        )
    body_lines += ["", "## Notes", "", "_(add manual notes here — searchable via FTS5)_"]
    write_md(path, fm, "\n".join(body_lines))
    return path


def upsert_vuln(
    vuln_id: str, *, severity: str = "", summary: str = "",
    cvss_score: str = "", refs: list[str] | None = None,
    affects: list[str] | None = None, source_id: str = "",
) -> Path:
    safe_id = vuln_id.replace("/", "_")
    path = VULNS_DIR / f"{safe_id}.md"
    fm_old, _ = parse_existing_frontmatter(path)
    fm = {
        "type": "vuln",
        "id": vuln_id,
        "severity": max_severity(fm_old.get("severity", ""), severity),
        "cvss_score": cvss_score or fm_old.get("cvss_score", ""),
        "summary": summary or fm_old.get("summary", ""),
        "refs": merge_list(fm_old.get("refs") or [], refs or []),
        "affects": merge_list(fm_old.get("affects") or [], affects or []),
        "sources": merge_list(
            fm_old.get("sources") or [],
            [f"reports-index/{source_id}.md"] if source_id else [],
        ),
        "tags": fm_old.get("tags") or [],
        "updated": now_iso(),
    }
    body_lines = [
        f"# {vuln_id} — {fm['summary']}",
        "",
        f"**Severity:** {fm['severity'] or 'unknown'}",
        "",
        "## Affected packages",
    ]
    for a in fm["affects"]:
        body_lines.append(f"- {a}")
    body_lines += ["", "## Details", "", fm["summary"] or "_(no details ingested)_"]
    write_md(path, fm, "\n".join(body_lines))
    return path


def upsert_license(spdx: str) -> Path:
    safe = spdx.replace("/", "_")
    path = LICENSES_DIR / f"{safe}.md"
    fm_old, body_old = parse_existing_frontmatter(path)
    fm = {
        "type": "license",
        "id": spdx,
        "spdx_id": spdx,
        "license_type": fm_old.get("license_type") or classify_license(spdx),
        "updated": now_iso(),
    }
    body = body_old or (
        f"# {spdx}\n\n_(stub — fill in details about this license: type, "
        f"target compatibility, attribution requirements)_\n"
    )
    write_md(path, fm, body)
    return path


def upsert_language(lang: str) -> Path | None:
    if not lang:
        return None
    path = LANGUAGES_DIR / f"{lang}.md"
    if path.exists():
        return path
    fm = {"type": "language", "id": lang, "tags": [lang], "updated": now_iso()}
    body = f"# {lang.title()}\n\n_(stub — describe the {lang} ecosystem here.)_\n"
    write_md(path, fm, body)
    return path


def upsert_source(source_id: str, *, source_type: str, source_path: str, summary_md: str = "") -> Path:
    safe = source_id.replace("/", "_")
    path = REPORTS_DIR / f"{safe}.md"
    fm = {
        "type": "report-index",
        "id": source_id,
        "source_id": source_id,
        "source_type": source_type,
        "source_path": source_path,
        "ingested_at": now_iso(),
        "updated": now_iso(),
    }
    body = f"# Source: {source_id}\n\n{summary_md}\n"
    write_md(path, fm, body)
    return path


# ---------- ORT report parser ----------

ECOSYSTEM_TO_LANG = {
    "Maven": "java", "Gradle": "java", "SBT": "scala",
    "NPM": "javascript", "PNPM": "javascript", "Yarn": "javascript",
    "PIP": "python", "Poetry": "python",
    "GoMod": "go", "Cargo": "rust", "NuGet": "csharp",
    "Conan": "cpp", "GemSpec": "ruby", "Bundler": "ruby",
    "Composer": "php", "SwiftPM": "swift",
}


def is_ort_report(path: Path) -> bool:
    """Filename + structural sniff. Avoid mis-parsing files with a similar name."""
    name = path.name.lower()
    if not name.endswith(".md") or "ort-report" not in name:
        return False
    try:
        with path.open("r", encoding="utf-8") as f:
            head = f.read(8192)
    except OSError:
        return False
    return "## Vulnerabilities" in head and "## Components" in head


def parse_ort_report(text: str) -> dict:
    out: dict = {"vulnerabilities": [], "components": [], "metadata": {}}
    m = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    if m:
        out["metadata"]["title"] = m.group(1).strip()
    m = re.search(r"-\s*Generated:\s*([^\n]+)", text)
    if m:
        out["metadata"]["generated"] = m.group(1).strip()
    m = re.search(r"-\s*Components:\s*(\d+)", text)
    if m:
        out["metadata"]["components_count"] = int(m.group(1))
    m = re.search(r"-\s*Vulnerabilities:\s*(\d+)", text)
    if m:
        out["metadata"]["vulnerabilities_count"] = int(m.group(1))

    vuln_section = _section(text, "## Vulnerabilities")
    for row in _table_rows(vuln_section, ("Package", "Version", "ID", "Severity", "Summary")):
        out["vulnerabilities"].append({
            "package": row[0], "version": row[1],
            "vuln_id": row[2], "severity": row[3].upper(), "summary": row[4],
        })

    comp_section = _section(text, "## Components")
    for row in _table_rows(comp_section, ("Component", "Version", "Type", "License", "Home Page", "Description")):
        out["components"].append({
            "package_id": row[0], "version": row[1], "ecosystem": row[2],
            "license": row[3], "homepage": row[4], "description": row[5],
        })
    return out


def _section(text: str, heading: str) -> str:
    pat = re.compile(rf"^{re.escape(heading)}\s*$(.*?)(?=^##\s|\Z)", re.MULTILINE | re.DOTALL)
    m = pat.search(text)
    return m.group(1) if m else ""


def _table_rows(text: str, expected_header: tuple[str, ...]) -> list[list[str]]:
    rows: list[list[str]] = []
    seen_header = False
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            seen_header = False
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if not seen_header:
            if all(eh.lower() in (c.lower() for c in cells) for eh in expected_header[:2]):
                seen_header = True
            continue
        if all(set(c) <= {"-", ":", " "} for c in cells):
            continue
        if len(cells) < len(expected_header):
            cells = cells + [""] * (len(expected_header) - len(cells))
        rows.append(cells[: len(expected_header)])
    return rows


def ingest_ort_report(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    parsed = parse_ort_report(text)
    source_id = path.parent.name if path.parent != INPUT_DIR else path.stem
    if not source_id or source_id == "input":
        source_id = path.stem

    vulns_by_pkg: dict[tuple[str, str], list[dict]] = {}
    for v in parsed["vulnerabilities"]:
        key = (v["package"], v["version"])
        vulns_by_pkg.setdefault(key, []).append(v)
        upsert_vuln(
            v["vuln_id"], severity=v["severity"], summary=v["summary"],
            affects=[f"{v['package']}@{v['version']}"], source_id=source_id,
        )

    licenses_seen: set[str] = set()
    for c in parsed["components"]:
        ecosystem = c["ecosystem"]
        lang = ECOSYSTEM_TO_LANG.get(ecosystem, ecosystem.lower() if ecosystem else "")
        m = re.match(r"\s*([A-Za-z0-9.\-+]+)", c["license"] or "")
        spdx = m.group(1) if m else ""
        if spdx and spdx != "-":
            licenses_seen.add(spdx)
        upsert_package(
            c["package_id"], ecosystem=ecosystem, language=lang,
            declared_license=spdx, version=c["version"],
            description=c["description"], source_id=source_id,
            vuln_rows=[
                {"vuln_id": x["vuln_id"], "affected_version": x["version"],
                 "fixed_version": "", "severity": x["severity"]}
                for x in vulns_by_pkg.get((c["package_id"], c["version"]), [])
            ],
        )
        if lang:
            upsert_language(lang)

    for spdx in licenses_seen:
        upsert_license(spdx)

    md = parsed["metadata"]
    summary_md = "\n".join([
        f"- Title: {md.get('title', '')}",
        f"- Generated: {md.get('generated', '')}",
        f"- Components: {md.get('components_count', len(parsed['components']))}",
        f"- Vulnerabilities: {md.get('vulnerabilities_count', len(parsed['vulnerabilities']))}",
        f"- Original: `{path.relative_to(ROOT).as_posix()}`",
    ])
    upsert_source(
        source_id, source_type="ort-report-md",
        source_path=path.relative_to(ROOT).as_posix(), summary_md=summary_md,
    )
    return {
        "source_id": source_id,
        "components": len(parsed["components"]),
        "vulnerabilities": len(parsed["vulnerabilities"]),
        "licenses": len(licenses_seen),
    }


# ---------- already-ingested filter ----------

def already_ingested_paths() -> set[str]:
    if not REPORTS_DIR.exists():
        return set()
    seen: set[str] = set()
    for f in REPORTS_DIR.glob("*.md"):
        fm, _ = parse_existing_frontmatter(f)
        sp = fm.get("source_path")
        if sp:
            seen.add(sp)
    return seen


# ---------- main ----------

def collect_inputs(args: list[str]) -> tuple[list[Path], dict]:
    flags = {"force": False, "reindex_only": False, "no_reindex": False}
    explicit: list[Path] = []
    for a in args:
        if a == "--all":
            continue
        if a in ("--force", "-f"):
            flags["force"] = True
        elif a == "--reindex":
            flags["reindex_only"] = True
        elif a == "--no-reindex":
            flags["no_reindex"] = True
        elif a.startswith("--"):
            sys.stderr.write(f"warning: unknown flag {a}\n")
        else:
            explicit.append(Path(a).resolve())

    if flags["reindex_only"]:
        return [], flags

    candidates: list[Path] = []
    if explicit:
        for p in explicit:
            if p.is_dir():
                candidates.extend(sorted(p.rglob("*.md")))
            elif p.is_file():
                candidates.append(p)
    elif INPUT_DIR.exists():
        candidates = [f for f in sorted(INPUT_DIR.rglob("*.md"))]

    files = [f for f in candidates if is_ort_report(f)]
    skipped_non_ort = [f for f in candidates if f not in files]
    if skipped_non_ort:
        sys.stderr.write(
            f"info: skipping {len(skipped_non_ort)} non-ORT markdown file(s) - "
            f"route them through /oss-ingest (AI parser) instead:\n"
        )
        for f in skipped_non_ort:
            sys.stderr.write(f"  - {f.relative_to(ROOT) if f.is_relative_to(ROOT) else f}\n")
    return files, flags


def main(argv: list[str]) -> int:
    files, flags = collect_inputs(argv[1:])

    summary = {"sources_processed": 0, "components": 0, "vulnerabilities": 0,
               "licenses": 0, "skipped_already_ingested": 0}

    if not flags["reindex_only"]:
        seen = set() if flags["force"] else already_ingested_paths()
        for path in files:
            rel = path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)
            if rel in seen:
                summary["skipped_already_ingested"] += 1
                continue
            stats = ingest_ort_report(path)
            summary["sources_processed"] += 1
            summary["components"] += stats["components"]
            summary["vulnerabilities"] += stats["vulnerabilities"]
            summary["licenses"] += stats["licenses"]
            print(f"  ingested {rel} -> {stats}")

    if not flags["no_reindex"]:
        print("refreshing memory/index.db ...")
        res = subprocess.run([sys.executable, str(ROOT / "tools" / "reindex.py"), "--quiet"])
        if res.returncode != 0:
            return res.returncode

    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
