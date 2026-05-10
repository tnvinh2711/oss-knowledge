# oss-knowledge

> 🌐 **English** · [Tiếng Việt](README.vi.md)

A self-contained, RAG-style memory system for OSS dependency, vulnerability, and license knowledge. Built around markdown files (source of truth) with an auto-generated SQLite + FTS5 retrieval index.

## What this is

A **portable folder** that any AI coding agent can use as a knowledge base when answering questions about:

- Open-source dependencies — versions seen, license, ecosystem
- Vulnerabilities — GHSA / CVE, severity, affected packages, fix versions
- OSS licenses — SPDX, type, per-target compatibility
- Compliance policies — what licenses or vulnerabilities are blocking for your **target** (Distribution, SaaS, Internal-tool, ...)

Knowledge is built from markdown OSS reports you drop into [input/](input/) — primarily [ORT](https://github.com/oss-review-toolkit/ort) reports, but also vendor advisories, GHSA pages, and free-form notes.

## Quick start

```sh
cd oss-knowledge

# 1. drop one or more markdown report files into ./input/
cp ../runtime/markdown-reports/*/ort-report.md input/

# 2. wire your agent (one-time, see "Install per agent tool" below)

# 3. ask the agent to ingest:
#      "/oss-ingest"  (Claude Code, or any tool with slash commands)
#      or just: "Ingest the new reports."
#    The agent auto-routes per file:
#      ORT reports     → tools/ingest.py (fast, deterministic, no LLM tokens)
#      Other markdown  → AI parses with judgment
#    Then runs an AI improvement pass + tools/reindex.py

# 4. ask any OSS question:
#      "Which CRITICAL vulns affect jackson-databind 2.9.10.1?"
#      "Is GPL-3.0 allowed in our Distribution target?"
#      "Find all vulns related to deserialization."
```

## Layout

```
oss-knowledge/
├── README.md                 # this file
├── AGENT_INSTRUCTIONS.md     # canonical instructions every agent reads
├── .gitignore                # excludes the regenerable index.db
│
├── agent_configs/            # per-tool agent rules (AI Pro template style)
│   ├── aipro.md
│   ├── claude.md             # Claude Code skill (auto-trigger memory)
│   ├── claude-ingest.md      # Claude Code /oss-ingest slash command
│   ├── codex.md
│   ├── cline.md
│   ├── continue.md
│   ├── cursor.md
│   ├── roo.md
│   └── augment.md
│
├── input/                    # default ingest source — drop markdown files here
│
├── memory/                   # the knowledge base (MD = source of truth)
│   ├── MEMORY.md             # always-loaded INDEX
│   ├── target.md             # YOUR target definitions
│   ├── schema.sql            # SQLite + FTS5 schema (committed)
│   ├── index.db              # auto-generated retrieval index (.gitignore'd)
│   ├── policies/             # baseline OSS-compliance / license-matrix / vuln-triage
│   ├── languages/            # ecosystem notes (Java/Maven, Python/PyPI, JS/npm, ...)
│   ├── packages/<ns>/<n>.md  # per-package facts
│   ├── vulnerabilities/      # per-vuln details (GHSA / CVE)
│   ├── licenses/             # per-SPDX info
│   ├── reports-index/        # one entry per ingested source
│   └── learnings/            # manually curated cross-report patterns
│
├── tools/                    # Python stdlib only — no pip install
│   ├── ingest.py             # fast deterministic parser for *ort-report*.md
│   ├── reindex.py            # rebuild memory/index.db from memory/**/*.md
│   ├── query.py              # run SQL against index.db, output JSON
│   └── search.py             # FTS5 full-text search wrapper
│
└── docs/
    ├── usage.md              # asking questions, ingesting, extending memory
    ├── memory-schema.md      # frontmatter conventions, file naming, DB schema
    └── installing-in-other-repos.md
```

## How it works

1. **Sources land in `input/`** — ORT markdown reports or any markdown text mentioning OSS entities.
2. **`/oss-ingest`** triggers a 3-stage pipeline:
   - **Stage 1 (extraction)** auto-routes per file: ORT reports go to `tools/ingest.py` (fast, deterministic); everything else is parsed by AI with judgment.
   - **Stage 2 (AI improvement)** walks newly-written MD and enriches: replaces truncated summaries, classifies licenses, proposes `learnings/` entries.
   - **Stage 3 (reindex)** runs `python tools/reindex.py` to rebuild `memory/index.db` and refresh `memory/MEMORY.md`.
3. **The agent's auto-trigger memory rule** activates on any OSS-related question. It queries the SQLite + FTS5 index for fast retrieval, reads the relevant MD files for full content, and grounds its answer in your indexed knowledge.

The MD files are human-readable, git-diff-able, and remain authoritative. The DB is a regenerable cache — delete it any time and run `python tools/reindex.py` to rebuild.

## Install per agent tool

Each tool reads its rules from a different location. The canonical content for every supported tool lives in [`agent_configs/`](agent_configs/) in a uniform AI Pro template style. To activate, copy or symlink the relevant file into the path your tool expects.

| Tool | Source file | Install path | How to invoke ingest |
|---|---|---|---|
| **AI Pro** | `agent_configs/aipro.md` | `.aipro/rules/AGENTS.md` | Ask the agent to ingest (no slash command — natural language) |
| **Claude Code** (skill) | `agent_configs/claude.md` | `.claude/skills/oss-memory/SKILL.md` | Auto-triggers on OSS questions |
| **Claude Code** (slash command) | `agent_configs/claude-ingest.md` | `.claude/commands/oss-ingest.md` | Type `/oss-ingest` in chat |
| **Cursor** | `agent_configs/cursor.md` | `.cursor/rules/oss-memory.mdc` | Triggers via the rule's description; no slash command — ask in chat |
| **Cline** | `agent_configs/cline.md` | `.clinerules/oss-memory.md` | Ask the agent to ingest in chat |
| **Roo Code** | `agent_configs/roo.md` | `.roo/rules/oss-memory.md` | Ask in chat (Roo also supports slash commands; see Roo docs) |
| **Continue** | `agent_configs/continue.md` | `.continue/rules/oss-memory.md` | Ask in chat, or wire as a Continue slash command |
| **Auggie / Augment Code** | `agent_configs/augment.md` | `.augment/rules/oss-memory.md` | Ask in chat |
| **OpenAI Codex CLI** | `agent_configs/codex.md` | `AGENTS.md` (project root) | Ask in chat |

### Install one-liners

> **Where to run from:** the install commands create dot-folders at the **current working directory**. Run them from the directory where you'll actually launch your AI agent — usually the project root, not `oss-knowledge/` itself.
>
> - If your agent runs at the project root (e.g. `ort-web/`) and `oss-knowledge/` is a subfolder → run from the project root. The agent's `.claude/commands/` (etc.) will be at the project root and pick up the rules.
> - If you `cd oss-knowledge/` before launching the agent → run from `oss-knowledge/`. The dot-folders nest inside.
>
> Either works; just be consistent.

Pick whichever fits your workflow:

**Bash / WSL / macOS / Linux** (symlink — single source, edits propagate):

```sh
mkdir -p .aipro/rules .claude/skills/oss-memory .claude/commands \
         .cursor/rules .clinerules .roo/rules .continue/rules .augment/rules

ln -sf ../../agent_configs/aipro.md          .aipro/rules/AGENTS.md
ln -sf ../../../agent_configs/claude.md      .claude/skills/oss-memory/SKILL.md
ln -sf ../../agent_configs/claude-ingest.md  .claude/commands/oss-ingest.md
ln -sf ../../agent_configs/cursor.md         .cursor/rules/oss-memory.mdc
ln -sf ../agent_configs/cline.md             .clinerules/oss-memory.md
ln -sf ../../agent_configs/roo.md            .roo/rules/oss-memory.md
ln -sf ../../agent_configs/continue.md       .continue/rules/oss-memory.md
ln -sf ../../agent_configs/augment.md        .augment/rules/oss-memory.md
ln -sf agent_configs/codex.md                AGENTS.md
```

**PowerShell (Windows)** — copy (symlinks need admin / Developer Mode):

```powershell
@(
  @{src='agent_configs/aipro.md';          dst='.aipro/rules/AGENTS.md'},
  @{src='agent_configs/claude.md';         dst='.claude/skills/oss-memory/SKILL.md'},
  @{src='agent_configs/claude-ingest.md';  dst='.claude/commands/oss-ingest.md'},
  @{src='agent_configs/cursor.md';         dst='.cursor/rules/oss-memory.mdc'},
  @{src='agent_configs/cline.md';          dst='.clinerules/oss-memory.md'},
  @{src='agent_configs/roo.md';            dst='.roo/rules/oss-memory.md'},
  @{src='agent_configs/continue.md';       dst='.continue/rules/oss-memory.md'},
  @{src='agent_configs/augment.md';        dst='.augment/rules/oss-memory.md'},
  @{src='agent_configs/codex.md';          dst='AGENTS.md'}
) | ForEach-Object {
  New-Item -ItemType Directory -Force -Path (Split-Path $_.dst) | Out-Null
  Copy-Item -Force $_.src $_.dst
}
```

You only need to install the tool(s) you actually use. To re-sync after editing a config, re-run the relevant copy (or skip — symlinks already point at the latest).

## Common commands

```sh
# Refresh the SQLite index from existing memory/**/*.md (no parsing)
python tools/reindex.py

# Inspect the index
python tools/query.py --tables                 # row counts per table
python tools/query.py --schema                 # CREATE statements
python tools/query.py "<sql>"                  # arbitrary SQL → JSON rows

# Concept search via FTS5
python tools/search.py "deserialization"
python tools/search.py --vulns "remote code execution"
python tools/search.py --packages --limit 5 "logging"

# Fast-path CLI for known ORT reports (skips non-ORT files with a notice)
python tools/ingest.py
python tools/ingest.py path/to/ort-report.md
python tools/ingest.py --force                 # ignore already-ingested filter
```

For full ingest (with the AI improvement pass), use the slash command from your agent. The CLI fast path is for CI / cron / batch automation.

## Example queries

```sh
# All CRITICAL vulns
python tools/query.py "SELECT vuln_id, summary, md_path FROM vulnerabilities WHERE severity='CRITICAL'"

# Vulns affecting a specific package version
python tools/query.py "SELECT v.vuln_id, v.severity, vp.fixed_version FROM vuln_packages vp JOIN vulnerabilities v ON v.vuln_id=vp.vuln_id WHERE vp.package_id='com.fasterxml.jackson.core:jackson-databind' AND vp.affected_version='2.9.10.1'"

# Forbidden-license deps for the Distribution target
python tools/query.py "SELECT p.package_id, p.declared_license FROM packages p JOIN target_license_policy t ON p.declared_license=t.spdx_id WHERE t.target_name='Distribution' AND t.status='forbidden'"
```

## Verifying the install

After your first ingest:

```sh
python tools/query.py --tables
# Expect non-zero counts for: packages, vulnerabilities, vuln_packages,
# licenses, sources, target_license_policy, vuln_fts, package_fts.
```

Then ask your agent: *"Which CRITICAL vulns are in the OSS memory?"*

- ✅ Agent reads `memory/MEMORY.md` and answers from your indexed data → wired correctly.
- ❌ Agent answers generically without reading anything → the rule isn't triggering. Check that you actually installed the relevant config (re-run the install one-liner) and your tool re-loaded it.

## Define your targets

Edit [memory/target.md](memory/target.md) so the agent knows your delivery forms and their license + vulnerability policies. The seed file ships with three blocks: `Distribution`, `SaaS`, `Internal-tool`. Adapt the allowed / conditional / forbidden lists, severity thresholds, and SLAs. Re-run `python tools/reindex.py` after edits to refresh the `target_license_policy` table.

## Portability

This folder is **self-contained**: move it anywhere and it keeps working. The `agent_configs/` files are the single source of truth; the dot-folders (`.claude/`, `.cursor/`, etc.) are install targets you create from them.

To use the knowledge from another repo, see [docs/installing-in-other-repos.md](docs/installing-in-other-repos.md).

## Requirements

- Python ≥3.7 with stdlib `sqlite3` (FTS5 enabled — default since 3.7). No `pip install` required.

## Anti-patterns the agent won't do

- **No silent ingest.** `/oss-ingest` (or asking to ingest) is always an explicit user action.
- **No answers from training data when the question is about indexed entities.** If memory is missing the entity, the agent says so explicitly.
- **No direct DB writes.** `memory/index.db` is regenerated from MD; edit MD and reindex.

## Documentation

- [docs/usage.md](docs/usage.md) — asking questions, ingesting, extending memory
- [docs/memory-schema.md](docs/memory-schema.md) — frontmatter conventions, file naming, DB schema
- [docs/installing-in-other-repos.md](docs/installing-in-other-repos.md) — using this from outside its folder
- [AGENT_INSTRUCTIONS.md](AGENT_INSTRUCTIONS.md) — canonical instructions every agent follows
- [agent_configs/](agent_configs/) — per-tool config files (AI Pro template style)
