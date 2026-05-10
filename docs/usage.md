# Usage

> 🌐 **English** · [Tiếng Việt](usage.vi.md)

## Ask any agent an OSS question

The `oss-memory` skill / rule auto-triggers on OSS-related keywords. Examples:

- "Which CRITICAL vulns affect jackson-databind 2.9.10.1?"
- "Is GPL-3.0 allowed for our Distribution target?"
- "Any deps in the project using copyleft licenses?"
- "Show me all vulns related to deserialization."
- "What's the fix path for log4j 2.14.1?"

The agent will:
1. Read `memory/MEMORY.md` + `memory/target.md` for context.
2. Query `memory/index.db` (SQLite + FTS5) for matching entries.
3. Read the relevant `memory/**/*.md` files for full content.
4. Answer, grounded in the markdown.

## Add new data (ingest)

Drop markdown sources into `input/`:

```sh
# ORT markdown reports
cp /path/to/ort-report.md oss-knowledge/input/

# Free-form vendor advisory you want indexed
cp /path/to/vendor-bulletin-2026.md oss-knowledge/input/
```

Then in your agent type the slash command **`/oss-ingest`** (or just ask: *"Ingest the new reports"*). It runs a 3-stage pipeline:

1. **Stage 1 — Extraction (auto-route per file).**
   - **ORT markdown reports** (`*ort-report*.md` with the standard table structure) → `tools/ingest.py` — fast, deterministic, no LLM tokens.
   - **Anything else** (vendor advisories, GHSA web exports, free-form notes) → the agent parses with judgment.
2. **Stage 2 — AI improvement.** The agent walks newly-written MD and enriches: replaces truncated summaries, fills in missing CVSS scores, classifies licenses, proposes `learnings/` entries for repeated root-cause patterns.
3. **Stage 3 — Reindex.** `python tools/reindex.py` rebuilds `memory/index.db` and refreshes `memory/MEMORY.md`.

You can also invoke the fast path directly from CLI for known ORT reports — useful for CI / cron:

```sh
cd oss-knowledge
python tools/ingest.py                  # scan input/ for *ort-report*.md
python tools/ingest.py path/to/report.md
python tools/ingest.py --force          # re-ingest already-seen sources
```

If you only want to refresh the index after editing MD by hand, skip ingestion:

```sh
cd oss-knowledge
python tools/reindex.py
```

## Update target policy

Edit `memory/target.md`. Add or modify `## Target: <Name>` blocks; tweak `**allowed**`, `**conditional**`, `**forbidden**` lists. Then refresh the index:

```sh
python tools/reindex.py
```

The DB's `target_license_policy` table will reflect your edits.

## Force a full rebuild

```sh
rm memory/index.db memory/index.db-shm memory/index.db-wal
python tools/reindex.py
```

The DB is regenerable; deleting it loses nothing.

## Ad-hoc queries

```sh
# All CRITICAL vulns
python tools/query.py "SELECT vuln_id, summary FROM vulnerabilities WHERE severity='CRITICAL'"

# Forbidden-license deps for SaaS
python tools/query.py "SELECT p.package_id, p.declared_license FROM packages p JOIN target_license_policy t ON p.declared_license=t.spdx_id WHERE t.target_name='SaaS' AND t.status='forbidden'"

# Concept search
python tools/search.py "deserialization"
python tools/search.py --vulns "remote code execution"
python tools/search.py --packages --limit 5 "logging"

# What's in the DB right now?
python tools/query.py --tables
python tools/query.py --schema
```

## Curate manually

Memory is markdown — edit it like any other notes. Want to add a learning across reports? Drop a file in `memory/learnings/`. Want to refine a package's notes? Open `memory/packages/<ns>/<name>.md` and edit. Re-run `python tools/reindex.py` to pick up changes in the DB and `MEMORY.md`.

The `## Learnings` section of `MEMORY.md` is **preserved across reindexes** — anything you write there outside the `<!-- ingest:* -->` blocks survives.

## When the agent says memory is empty

Either:
- You haven't ingested anything yet → drop a report into `input/` and run `/oss-ingest`.
- The DB was deleted (it's `.gitignore`'d for a reason) → run `python tools/reindex.py` to rebuild from MD.
- The MD is genuinely missing the entity → ingest a source that mentions it.

## When the agent answers from training data

Tell it to stop and re-check memory. The skill should detect the gap and either suggest ingesting or explicitly note "this isn't indexed". If it doesn't, the rule isn't triggering — see [installing-in-other-repos.md](installing-in-other-repos.md) for setup checks.
