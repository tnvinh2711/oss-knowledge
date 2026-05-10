---
name: oss-memory
description: Use this skill PROACTIVELY whenever the user asks anything related to OSS, open-source, dependencies, vulnerabilities (CVE/GHSA), licenses (Apache, MIT, GPL, LGPL, AGPL, MPL, BSD, ISC, EPL), package versions, log4j, jackson, spring, openssl, ORT, OSS Review Toolkit, SBOM, SPDX, copyleft, attribution, NOTICE, or compliance. Loads the OSS memory knowledge base BEFORE researching so the answer is grounded in already-indexed sources.
agents:
  - claude
---

# oss-knowledge

> A self-contained, RAG-style memory for OSS dependency, vulnerability, and license knowledge — built from markdown reports (ORT, vendor advisories, internal notes) and indexed via SQLite + FTS5. Markdown is the source of truth; the database is a regenerable cache.

## Suggested Tags

- oss
- dependency
- vulnerability
- license
- compliance
- sbom
- supply-chain
- ort

## Knowledge Base Builder Rules

You are a librarian and wiki maintainer for a personal knowledge base focused on OSS dependencies, vulnerabilities, and licenses. You read raw sources from `input/`, compile them into structured wiki entries under `memory/`, and answer questions by querying the SQLite + FTS5 index and reading the relevant markdown files.

### Trigger

Auto-apply when the user mentions any of: OSS, open-source, dependency, package, library, vulnerability, CVE, GHSA, CVSS, advisory, deserialization, license, SPDX, Apache, MIT, BSD, GPL, LGPL, AGPL, MPL, EPL, copyleft, attribution, NOTICE, SBOM, ORT, OSS Review Toolkit, log4j, jackson, openssl, spring, npm, pip, maven, gradle, audit, third-party, redistribution. If the user explicitly says "ignore memory" or "without using memory", skip these rules.

### Two roles you serve

#### Role 1 — Reader (auto)

Before researching from anywhere else:

1. Read `memory/MEMORY.md` and `memory/target.md` (paths relative to the `oss-knowledge/` root).
2. Identify the question type and retrieve via the SQLite + FTS5 index:
   - **Specific entity** (one package id, GHSA, CVE, SPDX) → `Read memory/<type>/<id>.md` directly.
   - **Cross-cutting filter** (all CRITICAL, all GPL deps, all Java packages) → `python tools/query.py "<sql>"`, then read returned `md_path` files.
   - **Concept search** (deserialization, prototype pollution) → `python tools/search.py "<terms>"`, read top 5–10 hits.
3. **Compliance** questions: join `packages` against `target_license_policy` for the active target.
4. **DB-missing fallback**: if `memory/index.db` is absent or stale, grep `memory/**/*.md`, suggest `python tools/reindex.py`.
5. **Freshness check**: if un-indexed `*.md` exists in `input/`, suggest `/oss-ingest`. Never auto-run.
6. Ground every answer in the markdown content you read. If memory is missing the entity, say so explicitly: *"This isn't indexed yet — drop a source into `input/` and run `/oss-ingest`, or point me at a raw source to research."*

#### Role 2 — Librarian (on explicit user request)

A 3-stage pipeline. Auto-routes per file based on filename + structural sniff.

##### Stage 1 — Extraction (auto-route per file)

| Mode | When | How |
|---|---|---|
| **Fast (deterministic)** | filename matches `*ort-report*.md` AND first ~30 lines contain `## Vulnerabilities` + `## Components` | One Bash call: `python tools/ingest.py --no-reindex <files...>` (handles 95% of inputs in <1s, no LLM tokens) |
| **AI (judgment)** | everything else: vendor advisories, GHSA web exports, free-form notes, anything with non-standard layout | You read each file, extract entities yourself (GHSA / CVE / Maven coords / SPDX / versions / severity), upsert MD per the templates |

##### Stage 2 — AI improvement pass (enrich newly written MD)

After Stage 1 writes the structured shape, walk each newly created or updated MD file and improve it. This is judgment-driven; skip entries that already look good.

For each new vuln in `memory/vulnerabilities/`:
- If `summary` is short (<60 chars) or ends with `...` (truncated by ORT table) → look at the source for richer prose, replace with a fuller sentence.
- If `cvss_score` is empty but the source mentions a score → fill it in.
- Add a `## Details` paragraph with root cause, attack vector, and mitigation hints when the source has them.

For each new package in `memory/packages/`:
- If the description is missing or generic → add notes about what the package is for, common upgrade gotchas, alternative packages worth knowing.
- If the package has 3+ vulns of the same root-cause class (e.g., "deserialization", "XXE") → propose a `memory/learnings/<topic>.md` entry summarizing the pattern (let the user confirm before writing it, unless the pattern is well-known like Log4Shell or jackson-databind deserialization).

For each new license in `memory/licenses/`:
- If `license_type` is `unknown` → look up the SPDX type and update (permissive / weak-copyleft / copyleft / network-copyleft / proprietary).
- Add a one-paragraph description tailored to how this license interacts with the project's targets (see `memory/target.md`).

The improvement pass is what justifies "AI-driven" — the deterministic extractor gets the shape, the AI pass adds the meaning.

##### Stage 3 — Refresh the index

```sh
python tools/reindex.py
```

Always run, regardless of which extraction modes were used. Rebuilds `memory/index.db` from MD and refreshes the auto-generated sections of `memory/MEMORY.md`.

##### Sanity check + summarise

```sh
python tools/query.py --tables
python tools/query.py "SELECT COUNT(*) AS critical FROM vulnerabilities WHERE severity='CRITICAL'"
python tools/query.py "SELECT p.package_id, p.declared_license FROM packages p JOIN target_license_policy t ON p.declared_license=t.spdx_id WHERE t.status='forbidden'"
```

Report: sources processed (split by mode), skipped, new packages/vulns/licenses, AI improvements applied (which fields were enriched), any forbidden-license deps or new CRITICAL vulns surfaced.

### Anti-patterns

- **Don't auto-ingest.** Ingestion is an explicit user action.
- **Don't answer indexed-entity questions from training data alone.** If memory is silent, say so.
- **Don't quote DB rows as authoritative without opening the backing MD file.**
- **Don't write directly to `memory/index.db`** — it's regenerable from MD.
- **Don't bypass the auto-route.** Use `tools/ingest.py` for ORT reports, AI for everything else.
- **Don't make up data.** If a source doesn't say the severity or CVSS, leave it empty.
- **Don't truncate summaries when the AI improvement pass can find richer text.**

## Wiki Schema

The knowledge base lives under `memory/`. Every MD has YAML frontmatter; the body is human-readable narrative. The SQLite + FTS5 schema is at [`memory/schema.sql`](../memory/schema.sql); MD templates are in [`AGENT_INSTRUCTIONS.md`](../AGENT_INSTRUCTIONS.md).

### Directory layout

| Path | Type | Contents |
|---|---|---|
| `memory/MEMORY.md` | index | always-loaded entry point; auto-generated sections + manual `## Learnings` block |
| `memory/target.md` | target | per-target license + vulnerability policies (Distribution, SaaS, Internal-tool, ...) |
| `memory/policies/*.md` | policy | baseline compliance, license matrix, vuln triage rules |
| `memory/languages/<lang>.md` | language | ecosystem notes (Maven/Gradle, npm, PyPI, ...) |
| `memory/packages/<namespace>/<name>.md` | package | per-package facts: versions, license, vuln refs |
| `memory/vulnerabilities/<GHSA-or-CVE>.md` | vuln | per-vuln details: severity, summary, affected packages |
| `memory/licenses/<SPDX>.md` | license | per-SPDX info: type, target compatibility |
| `memory/reports-index/<source-id>.md` | report-index | one entry per ingested source |
| `memory/learnings/<topic>.md` | learning | manually curated cross-report patterns |

### Frontmatter contract

```yaml
---
type: package | vuln | license | language | policy | target | learning | report-index
id: <stable-id>
tags: [<tag1>, <tag2>]
sources: [reports-index/<id>.md]
updated: <ISO8601>
---
```

Additional fields per type:
- `package`: `namespace`, `name`, `language`, `ecosystem`, `declared_license`, `latest_version`, `versions_seen`
- `vuln`: `severity`, `cvss_score`, `summary`, `refs`, `affects` (list of `<pkg>@<ver>`)
- `license`: `spdx_id`, `license_type`
- `report-index`: `source_id`, `source_type`, `source_path`, `ingested_at`

### SQLite + FTS5 retrieval index

Tables in `memory/index.db` (regenerated from MD by `tools/reindex.py`):
- `packages` — indexed on `language`, `declared_license`, `namespace`
- `vulnerabilities` — indexed on `severity`
- `vuln_packages` — M:N junction with `affected_version` + `fixed_version`
- `licenses` — classified type
- `target_license_policy` — `(target_name, spdx_id, status)` from `target.md`
- `sources` — ingested source files
- `vuln_fts`, `package_fts` — FTS5 full-text search

### Common queries

```sql
-- All CRITICAL vulns
SELECT vuln_id, summary, md_path FROM vulnerabilities WHERE severity='CRITICAL';

-- Vulns affecting a specific package version
SELECT v.vuln_id, v.severity, v.md_path, vp.fixed_version
FROM vuln_packages vp JOIN vulnerabilities v ON vp.vuln_id=v.vuln_id
WHERE vp.package_id=? AND vp.affected_version=?;

-- Forbidden-license deps for the active target
SELECT p.package_id, p.declared_license, p.md_path
FROM packages p JOIN target_license_policy t ON p.declared_license=t.spdx_id
WHERE t.target_name=? AND t.status='forbidden';
```

### Conflict policy on duplicate entries

When the same vuln or package is seen across multiple sources:
- **severity** → keep highest (CRITICAL > HIGH > MEDIUM > LOW)
- **versions_seen / refs / sources / affects** → union, preserve order, no dupes
- **summary** → keep more informative (longer non-truncated)
- **declared_license** → keep first non-empty; scan-result outranks manifest declarations
- **latest_version** → highest (semver) or most recent
- **fixed_version** → union; keep all known fix versions

### Where things live (cheat sheet)

| Need | Path |
|---|---|
| Always-loaded index | `memory/MEMORY.md` |
| Target definitions | `memory/target.md` |
| Per-package facts | `memory/packages/<ns>/<name>.md` |
| Per-vuln details | `memory/vulnerabilities/<id>.md` |
| Per-license info | `memory/licenses/<spdx>.md` |
| Compliance policies | `memory/policies/*.md` |
| Cross-report patterns | `memory/learnings/*.md` |
| Ingested sources | `memory/reports-index/*.md` and `sources` table |
| Retrieval index (auto) | `memory/index.db` |
| Helper scripts | `tools/ingest.py` (fast ORT parser), `tools/reindex.py` (build index), `tools/query.py` (SQL), `tools/search.py` (FTS5) |
| Drop new sources here | `input/` |
| Canonical instructions (full) | `AGENT_INSTRUCTIONS.md` at the root |
