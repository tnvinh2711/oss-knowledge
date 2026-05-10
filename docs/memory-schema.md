# Memory Schema

> 🌐 **English** · [Tiếng Việt](memory-schema.vi.md)

Two layers of structure:

1. **Markdown layer (source of truth):** files under `memory/` with YAML-style frontmatter.
2. **SQLite + FTS5 layer (regenerable index):** `memory/index.db`, built from the markdown by `tools/reindex.py`.

## Markdown layer

### Frontmatter

```yaml
---
type: package | vuln | license | language | policy | target | learning | report-index
id: <stable-id>
tags: [<tag1>, <tag2>]
sources: [reports-index/<source-id>.md]
updated: <ISO8601>
---
```

Additional fields per type — see the **MD templates** section of [`AGENT_INSTRUCTIONS.md`](../AGENT_INSTRUCTIONS.md) for the canonical shapes the agent (and `tools/ingest.py`) writes.

### File layout (under `memory/`)

| Type | Path | Contains |
|---|---|---|
| `package` | `packages/<namespace>/<name>.md` | versions, license, vuln refs, ecosystem, free-form notes |
| `vuln` | `vulnerabilities/<GHSA-or-CVE>.md` | severity, summary, affected packages, references, details |
| `license` | `licenses/<SPDX-id>.md` | type, target compatibility, attribution requirements |
| `language` | `languages/<lang>.md` | ecosystem-level notes (build systems, common gotchas) |
| `policy` | `policies/*.md` | OSS compliance baseline, license matrix, vuln triage rules |
| `target` | `target.md` | per-target license + vuln policies (single file, multiple `## Target:` blocks) |
| `report-index` | `reports-index/<source-id>.md` | one entry per ingested source: type, path, ingested-at |
| `learning` | `learnings/<topic>.md` | manually curated cross-report patterns |

### `MEMORY.md` index

Always-loaded by agents. Auto-generated sections live between `<!-- ingest:<key>:start -->` / `<!-- ingest:<key>:end -->` markers; everything else (especially `## Learnings`) is preserved across reindexes.

## SQLite + FTS5 layer

Defined in [`memory/schema.sql`](../memory/schema.sql). Quick map:

| Table | Rows | Source |
|---|---|---|
| `packages` | 1 per package_id | `packages/*.md` frontmatter |
| `vulnerabilities` | 1 per vuln_id | `vulnerabilities/*.md` frontmatter |
| `vuln_packages` | M:N junction | `packages/*.md` body table + `vulnerabilities/*.md` `affects:` field |
| `licenses` | 1 per SPDX | `licenses/*.md` frontmatter |
| `target_license_policy` | M per target | `target.md` `## Target:` blocks (allowed / conditional / forbidden) |
| `sources` | 1 per ingested file | `reports-index/*.md` frontmatter |
| `vuln_fts` | FTS5 | vuln summaries + bodies |
| `package_fts` | FTS5 | package descriptions + notes |

### How the index is built

`tools/reindex.py`:
1. Loads `memory/schema.sql` (CREATE-IF-NOT-EXISTS, safe to re-run).
2. Wipes the data tables (FTS5 included).
3. Walks `memory/**/*.md`, parses frontmatter, and dispatches by `type` field.
4. Populates `target_license_policy` by parsing `target.md` blocks.
5. Refreshes the auto-generated sections of `MEMORY.md`.

### How to query

```sh
python tools/query.py "<sql>"        # arbitrary SQL, JSON output
python tools/query.py --schema       # print all CREATE statements
python tools/query.py --tables       # list tables + row counts
python tools/search.py "<terms>"     # FTS5 search across vulns + packages
```

## Round-trip guarantees

- **MD → DB is lossy by design.** The DB stores searchable + relational facts; the MD stores narrative content. Don't expect to reconstruct MD from the DB.
- **Editing MD then reindexing is safe.** No data loss; the DB is rebuilt from scratch each run.
- **Editing the DB directly is not supported.** Changes will be wiped on the next reindex.

## Adding a new entity type

If you want to add (say) `dependency-tree` as a new type:

1. Define a frontmatter shape and decide what tables it populates.
2. Add a CREATE TABLE in `memory/schema.sql`.
3. Add an `ingest_<type>` function in `tools/reindex.py`, dispatch from `walk_and_ingest`.
4. Optionally add a section in `MEMORY.md` with new `<!-- ingest:<key>:start/end -->` markers and a renderer in `regenerate_index_md`.
5. Update the **MD templates** section of `AGENT_INSTRUCTIONS.md` (and the per-tool files in `agent_configs/` if they inline templates) so the AI knows how to shape new entries.
6. Re-run `python tools/reindex.py`.
