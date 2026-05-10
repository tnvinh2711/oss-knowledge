# Agent Instructions — OSS Memory

Canonical instructions for any AI coding agent (Claude Code, Cursor, Cline, Roo, Continue, Codex CLI, Auggie, AI Pro). Per-tool config files in [`agent_configs/`](agent_configs/) inherit from these.

The agent serves **two roles**:

- **Reader** (auto, on OSS-related questions) — instructions in **§ Reader role** below.
- **Librarian** (on explicit `/oss-ingest` or "ingest the new reports" request) — instructions in **§ Librarian role** below.

## Reader role

### When to apply (auto-trigger)

Apply these instructions whenever the user's message touches any of:

- OSS / open-source / dependency / package / library
- Vulnerability terms: vuln, CVE, GHSA, CVSS, advisory, RCE, deserialization
- License terms: license, SPDX, Apache-2.0, MIT, BSD, GPL, LGPL, AGPL, MPL, EPL, copyleft, attribution, NOTICE
- Specific high-profile packages: log4j, jackson, openssl, spring, struts, lodash, axios, requests
- Distribution / compliance terms: SBOM, ORT, OSS Review Toolkit, audit, redistribution, third-party
- Ecosystem terms: Maven, Gradle, npm, pnpm, yarn, pip, poetry, cargo, go.mod, gem, nuget

If the user explicitly says "ignore memory" or "without using memory", skip this and answer directly.

### Steps to follow (BEFORE researching from raw sources)

1. **Locate this folder's root.** Paths below are relative to the `oss-knowledge/` directory (the folder containing this file).

2. **Load the index.** `Read memory/MEMORY.md` and `memory/target.md`. These give the snapshot of what's known and the user's current target policies.

3. **Identify entities and query type** in the question:
   - Specific entity (one package / one GHSA / one license)
   - Cross-cutting filter (all CRITICAL, all GPL deps, all Java packages)
   - Concept search (deserialization, prototype pollution, path traversal)

4. **Retrieve from `memory/index.db` (SQLite + FTS5)** — use it first; it's faster than scanning markdown:

   - Specific entity → read the MD file directly: `Read memory/<type>/<id>.md`
   - Cross-cutting → run SQL via the helper:
     ```sh
     python tools/query.py "SELECT vuln_id, severity, md_path FROM vulnerabilities WHERE severity='CRITICAL'"
     ```
     Then `Read` the returned `md_path` files for full content.
   - Concept search → run FTS5 wrapper:
     ```sh
     python tools/search.py "deserialization gadget"
     ```
     Read the top 5–10 hits for content.

5. **DB-missing fallback.** If `memory/index.db` doesn't exist, or its mtime is older than the newest file in `memory/`, the index is stale. Use `Grep` over `memory/**/*.md` instead, and tell the user to run `/oss-ingest --reindex` (or `python tools/reindex.py`).

6. **Policy-aware answers.** For compliance questions, join packages against the active target's license policy:
   ```sh
   python tools/query.py "SELECT p.package_id, p.declared_license FROM packages p
     JOIN target_license_policy t ON p.declared_license = t.spdx_id
     WHERE t.target_name = '<active-target>' AND t.status = 'forbidden'"
   ```

7. **Freshness check.** Look for un-ingested files in `input/`:
   ```sh
   python tools/query.py "SELECT source_path FROM sources"
   ```
   Compare against `Glob input/**/*.md`. If any markdown file in `input/` isn't listed in `sources`, **suggest** (do NOT auto-run): "There are N un-indexed files in `input/`: [list]. Run `/oss-ingest` to index them."

8. **Answer.** Ground the answer in the MD content you read. Note the snapshot date from `memory/MEMORY.md` so the user knows how fresh the data is.

### Reader anti-patterns

- **Do not ingest.** Reading and answering is your job; ingestion is a separate explicit slash command (`/oss-ingest`). Suggest it; don't run it silently.
- **Do not answer from training data alone** when the question is about indexed packages or vulns. If memory is missing the entity, say so explicitly: *"This isn't in the OSS memory yet. I can either (a) wait for you to run `/oss-ingest`, or (b) research from a raw source if you point me to one."*
- **Do not quote DB rows as authoritative.** Always open the MD file to verify — the DB can be stale relative to MD.
- **Do not modify `memory/index.db` directly.** It's a regenerable cache. To change data, edit MD files and re-run `python tools/reindex.py`.
- **Do not write to `memory/` outside the `oss-ingest` flow** unless the user explicitly asks for a manual edit (e.g., updating `target.md` or adding a note to `learnings/`).

---

## Librarian role

When the user explicitly asks to ingest, refresh, or extend the knowledge base (typically via `/oss-ingest`), run a **3-stage pipeline**: deterministic extraction for ORT reports, AI parsing for everything else, an AI improvement pass to enrich the just-written entries, then a SQLite reindex.

### Stage 1 — Extraction (auto-route per file)

Sniff the first ~30 lines of each input:

| Mode | When | How |
|---|---|---|
| **Fast (deterministic)** | filename matches `*ort-report*.md` AND first lines contain `## Vulnerabilities` + `## Components` | One Bash call: `python tools/ingest.py --no-reindex <files...>` (handles 95% of inputs in <1s, no LLM tokens) |
| **AI (judgment)** | everything else: vendor advisories, GHSA web exports, free-form notes, anything with non-standard layout | Read each file, extract entities yourself, upsert MD per the templates in **§ MD templates** below |

A `*ort-report*` filename without the structure → AI batch (don't trust filename alone).

### Stage 2 — AI improvement pass

After Stage 1 writes the structured shape, walk newly-created or newly-updated MD files and enrich them. **Skip entries that already look good** — touch only what genuinely needs improvement.

**Vulns in `memory/vulnerabilities/`:**
- Truncated summary (<60 chars or ends with `...`) → look at the source for richer prose, replace with a fuller sentence.
- Missing `cvss_score` when source mentions one → fill it in.
- Empty `## Details` body → add a paragraph: root cause, attack vector, mitigation hint.

**Packages in `memory/packages/`:**
- Stub or generic description → replace with what the package is for, common upgrade gotchas, alternatives.
- 3+ vulns of the same root-cause class → propose a `memory/learnings/<topic>.md` entry. Write directly only for well-known patterns (Log4Shell, jackson-databind unsafe deserialization, prototype pollution); otherwise ask the user.

**Licenses in `memory/licenses/`:**
- `license_type: unknown` → classify (permissive / weak-copyleft / copyleft / network-copyleft / proprietary).
- Empty body → one-paragraph description tied to `memory/target.md` targets.

**Discipline:**
- Don't invent facts. Source-silent → leave empty.
- Use `Edit` (not `Write`) when changing one field — preserves rest of file.
- Touch only entries from this run; don't drift into the whole memory.

### Stage 3 — Refresh the index

Always run, regardless of which stages ran:

```sh
python tools/reindex.py
```

Rebuilds `memory/index.db` from `memory/**/*.md`, repopulates `target_license_policy` from `target.md`, refreshes the `<!-- ingest:* -->` blocks in `memory/MEMORY.md`.

### Sanity check + summarise

```sh
python tools/query.py --tables
python tools/query.py "SELECT COUNT(*) AS critical FROM vulnerabilities WHERE severity='CRITICAL'"
python tools/query.py "SELECT p.package_id, p.declared_license FROM packages p JOIN target_license_policy t ON p.declared_license=t.spdx_id WHERE t.status='forbidden'"
```

Tell the user, terse:
- Sources processed (split by mode), skipped, non-extractable
- New packages / vulns / licenses
- AI improvements applied (which fields enriched)
- Red flags: forbidden-license deps, new CRITICAL vulns

### Librarian anti-patterns

- Don't bypass auto-switch. Non-ORT files into `tools/ingest.py` get skipped, not parsed — route via the dispatcher.
- Don't make up data. If a source doesn't say it, leave it empty.
- Don't overwrite richer existing data with weaker new data.
- Don't write directly to `memory/index.db`.
- Don't skip Stage 3.
- Don't auto-trigger. Only when user explicitly asks.

### MD templates

#### Package — `memory/packages/<namespace>/<name>.md`

```markdown
---
type: package
id: <namespace>:<name>
namespace: <namespace>
name: <name>
language: <java | python | javascript | go | rust | csharp | cpp | ruby | php | swift>
ecosystem: <Maven | NPM | PIP | GoMod | Cargo | NuGet | Conan | Bundler | Composer | SwiftPM>
declared_license: <SPDX-id>
latest_version: <version>
versions_seen: [<v1>, <v2>]
sources: [reports-index/<source-id>.md]
tags: [<lang>, <ecosystem>, ...]
updated: <ISO8601>
---

# <namespace>:<name>

<one-paragraph description>

## Versions seen
- <v1>

## Vulnerabilities

| Vuln ID | Affected version | Fixed in | Severity |
|---|---|---|---|
| <GHSA-or-CVE> | <ver> | <ver-or-empty> | <CRITICAL\|HIGH\|MEDIUM\|LOW> |

## Notes
<free-form, FTS5-searchable>
```

#### Vuln — `memory/vulnerabilities/<id>.md`

```markdown
---
type: vuln
id: <GHSA-... or CVE-...>
severity: <CRITICAL | HIGH | MEDIUM | LOW>
cvss_score: <number-or-empty>
summary: <one-line summary>
refs: [<url1>, <url2>]
affects: [<pkg1>@<ver>, <pkg2>@<ver>]
sources: [reports-index/<source-id>.md]
tags: [...]
updated: <ISO8601>
---

# <vuln-id> — <summary>

**Severity:** <SEVERITY>
**Aliases:** <other ids if known>

## Affected packages
- <pkg> @ <affected-ver> → fixed in <ver-or-unknown>

## Details
<free-form, FTS5-searchable>
```

#### License — `memory/licenses/<SPDX>.md`

```markdown
---
type: license
id: <SPDX>
spdx_id: <SPDX>
license_type: <permissive | weak-copyleft | copyleft | network-copyleft | proprietary | unknown>
updated: <ISO8601>
---

# <SPDX>

<short description: nature, attribution, target compatibility>
```

#### Reports-index — `memory/reports-index/<source-id>.md`

```markdown
---
type: report-index
id: <source-id>
source_id: <source-id>
source_type: <ort-report-md | user-md>
source_path: <relative-path-from-oss-knowledge-root>
ingested_at: <ISO8601>
updated: <ISO8601>
---

# Source: <source-id>

- Title: <title-if-known>
- Components: <count>
- Vulnerabilities: <count>
- Source type: <type>
- Original: `<relative-path>`
```

### Conflict policy on merge

When the existing MD already has data for the entity:

| Field | Rule |
|---|---|
| `severity` | Highest of old / new (CRITICAL > HIGH > MEDIUM > LOW). Never downgrade. |
| `versions_seen`, `versions`, `refs`, `sources`, `affects` | Union, preserve order, no dupes |
| `summary` | Keep the more informative (usually longer non-truncated) |
| `declared_license` | Keep first non-empty; scan-result-derived outranks manifest-declared |
| `latest_version` | Highest version (semver if comparable, else most recent) |
| `fixed_version` | Union; keep all known fix versions |
| `cvss_score` | Higher non-empty value |

## Useful queries (cheat sheet)

```sql
-- All CRITICAL vulns across the corpus
SELECT vuln_id, summary, md_path FROM vulnerabilities WHERE severity='CRITICAL';

-- Vulns for a specific package version
SELECT v.vuln_id, v.severity, v.md_path, vp.fixed_version
FROM vuln_packages vp JOIN vulnerabilities v ON vp.vuln_id = v.vuln_id
WHERE vp.package_id = 'com.fasterxml.jackson.core:jackson-databind'
  AND vp.affected_version = '2.9.10.1';

-- Forbidden-license packages for the Distribution target
SELECT p.package_id, p.declared_license, p.md_path
FROM packages p JOIN target_license_policy t ON p.declared_license = t.spdx_id
WHERE t.target_name = 'Distribution' AND t.status = 'forbidden';

-- All packages in a language
SELECT package_id, declared_license, md_path FROM packages WHERE language = 'java';

-- FTS5 concept search across vuln summaries
SELECT vuln_id, rank FROM vuln_fts WHERE vuln_fts MATCH 'deserialization' ORDER BY rank;
```

## Where things live

| What | Path (relative to `oss-knowledge/`) |
|---|---|
| Always-loaded index | `memory/MEMORY.md` |
| Target definitions | `memory/target.md` |
| Per-package facts | `memory/packages/<namespace>/<name>.md` |
| Per-vuln details | `memory/vulnerabilities/<GHSA-or-CVE>.md` |
| Per-license info | `memory/licenses/<SPDX-id>.md` |
| Compliance policies | `memory/policies/*.md` |
| Cross-report patterns | `memory/learnings/*.md` |
| What's been ingested | `memory/reports-index/*.md` and `sources` table |
| Retrieval index (auto) | `memory/index.db` |
| Helper scripts | `tools/ingest.py` (fast ORT parser), `tools/reindex.py` (build index), `tools/query.py` (SQL), `tools/search.py` (FTS5) |
| Per-tool agent configs | `agent_configs/<tool>.md` |
| Drop new sources here | `input/` |
