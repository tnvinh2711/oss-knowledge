---
description: Two-mode ingest dispatcher with AI improvement pass. Fast path (tools/ingest.py) for ORT markdown reports; AI path for vendor advisories and free-form notes. Auto-switches per file. Followed by an AI enrichment pass and a SQLite reindex.
argument-hint: "[path] | --reindex | --force"
agents:
  - claude
---

# /oss-ingest — auto-routing dispatcher with AI improvement

A 3-stage pipeline. Stage 1 auto-routes per file. Stage 2 enriches the just-written entries. Stage 3 rebuilds the index.

| Stage | What | Why |
|---|---|---|
| **1. Extraction** | ORT reports → `tools/ingest.py` (fast). Other markdown → AI parses with judgment. | Get the structured shape into MD |
| **2. AI improvement** | Walk newly-written MD; enrich truncated summaries, classify licenses, propose `learnings/` entries | The deterministic extractor only gets shape; AI adds meaning |
| **3. Reindex** | `python tools/reindex.py` | Rebuild `memory/index.db` from MD; refresh `MEMORY.md` |

Don't paraphrase — actually execute the steps below.

## 0. Locate root

This command lives at `oss-knowledge/.claude/commands/`. Root is `oss-knowledge/`. All paths relative to it.

## 1. Resolve inputs

Inspect `$ARGUMENTS`:

- `--reindex` → skip stages 1 + 2 entirely; jump to **stage 3**.
- `--force` → ignore the already-ingested filter.
- A path (file or directory) → ingest just that target. If outside `input/`, you may copy it in via `Bash cp` first.
- Empty / `--all` → `Glob input/**/*.md`.

Pick up any `@filename` the user mentioned in the surrounding turn as an explicit path.

## 2. Filter already-ingested

Read every `memory/reports-index/*.md` and collect `source_path:` values. Skip inputs whose relative-to-root path is in that set — unless `--force`.

(`tools/ingest.py` does this filtering itself; duplicate skipping in stage 1a is harmless. Do it explicitly for the AI batch.)

## Stage 1 — Extraction (auto-route per file)

For each remaining input, sniff first ~30 lines:

```
filename matches *ort-report*.md
  AND first lines contain "## Vulnerabilities"
  AND first lines contain "## Components"
   ↓
ORT batch (fast path)
```

Everything else → AI batch. A `*ort-report*` filename without the structure → AI batch (don't trust filename alone).

### Stage 1a — ORT batch (fast)

If non-empty, one Bash call:

```sh
python tools/ingest.py --no-reindex <file1> <file2> ...
```

Pass all ORT files in one invocation. The script parses the Vulnerabilities + Components tables, upserts MD under `memory/`, skips already-ingested sources unless you forward `--force`. Does **not** rebuild the index — stage 3 handles that.

If the batch is empty, skip this step.

### Stage 1b — AI batch (judgment)

For each file:

1. **Read the file.** Whole file is fine — context matters.
2. **Extract entities.** Patterns:
   - GHSA: `GHSA-[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4}` (case-insensitive)
   - CVE: `CVE-\d{4}-\d{4,7}`
   - Maven: `<group>:<artifact>` (group has dots)
   - npm: `@<scope>/<name>` or bare names with `package.json` context
   - PyPI bare names with pip context, Go modules `github.com/...`
   - SPDX: `Apache-2.0`, `MIT`, `BSD-2-Clause`, `BSD-3-Clause`, `ISC`, `MPL-2.0`, `LGPL-2.1`, `LGPL-3.0`, `GPL-2.0`, `GPL-3.0`, `AGPL-3.0`, `EPL-2.0`, `Zlib`, `0BSD`, `Unlicense`, `SSPL`, `BUSL-1.1`
   - Versions, severity, CVSS scores, fix versions — pull from prose
   Don't be fooled by passing mentions; only count an entity when the file is clearly *about* it.
3. **Upsert markdown** per the templates in [`AGENT_INSTRUCTIONS.md`](../AGENT_INSTRUCTIONS.md). Read existing MD first and merge per the conflict policy — never overwrite richer with weaker.
4. **Write `memory/reports-index/<source-id>.md`** for the source.

If a file yields zero entities, still write its `reports-index/` entry and flag for user review.

## Stage 2 — AI improvement pass

Walk MD files you just created or updated. Enrich them. Skip entries already good.

### Vulns in `memory/vulnerabilities/`

- **Truncated summary** (ends with `...` or <60 chars) → look at the source for richer prose, replace with a fuller sentence.
- **Missing CVSS** when source mentions a score → fill it in.
- **Empty `## Details`** → add a paragraph: root cause, attack vector, mitigation hint.

### Packages in `memory/packages/`

- **Stub or generic description** → replace with what the package is for, common upgrade gotchas, alternatives.
- **3+ vulns of the same root cause** → propose a `memory/learnings/<topic>.md` entry. Write directly only for well-known patterns (Log4Shell, jackson-databind deserialization, prototype pollution); otherwise ask the user.

### Licenses in `memory/licenses/`

- **`license_type: unknown`** → classify (permissive / weak-copyleft / copyleft / network-copyleft / proprietary).
- **Empty body** → one-paragraph description tied to `memory/target.md` targets.

### Discipline

- Don't invent facts. If the source doesn't say it, don't fill it.
- Use `Edit` (not `Write`) when changing one field — preserves rest of file.
- Touch only entries from this run; don't drift into the whole memory.

## Stage 3 — Refresh the index

Always run:

```sh
python tools/reindex.py
```

Rebuilds `memory/index.db` from `memory/**/*.md`, repopulates `target_license_policy` from `target.md`, refreshes the `<!-- ingest:* -->` blocks in `memory/MEMORY.md`.

## Sanity check + summarise

```sh
python tools/query.py --tables
python tools/query.py "SELECT COUNT(*) AS critical FROM vulnerabilities WHERE severity='CRITICAL'"
python tools/query.py "SELECT p.package_id, p.declared_license FROM packages p JOIN target_license_policy t ON p.declared_license=t.spdx_id WHERE t.status='forbidden'"
```

Tell the user, terse:

- **Sources processed**: N (M fast / K AI)
- **Skipped already-ingested**: count
- **Skipped non-extractable**: list
- **New packages / vulns / licenses**: counts
- **AI improvements**: truncated summaries fixed, CVSS scores filled, license types classified, learnings proposed
- **Red flags**: forbidden-license deps, new CRITICAL vulns

## Anti-patterns (do NOT)

- Don't bypass auto-switch. Non-ORT files into `tools/ingest.py` get skipped, not parsed — route via this dispatcher.
- Don't make up data. Source-silent → leave empty.
- Don't overwrite richer existing data with weaker new data.
- Don't write directly to `memory/index.db`.
- Don't skip stage 3.
- Don't auto-trigger. Only when user explicitly types `/oss-ingest`.
- Don't drift in stage 2. Touch only entries from this run.

For full MD templates and conflict policy, see [`AGENT_INSTRUCTIONS.md`](../AGENT_INSTRUCTIONS.md) at the root and [`agent_configs/aipro.md`](aipro.md) (canonical librarian rules).
