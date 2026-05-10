# Installing oss-knowledge in another repo

> 🌐 **English** · [Tiếng Việt](installing-in-other-repos.vi.md)

The `oss-knowledge/` folder is self-contained — `memory/` (the data), `agent_configs/` (the per-tool rules), and `tools/` (the helpers). To use it from another repo, you need (a) the data + helpers reachable from your CWD, and (b) the relevant `agent_configs/<tool>.md` installed where your tool reads its rules.

## Option 1 — vendor the whole folder

Copy `oss-knowledge/` into the target repo (e.g., as `<target>/oss-knowledge/`), then install the per-tool configs into the target repo's dot-folders.

```sh
# from <target>:
cp -r /path/to/oss-knowledge ./oss-knowledge

# install the configs you need (point at oss-knowledge/agent_configs/<tool>.md)
mkdir -p .claude/skills/oss-memory .claude/commands
cp oss-knowledge/agent_configs/claude.md         .claude/skills/oss-memory/SKILL.md
cp oss-knowledge/agent_configs/claude-ingest.md  .claude/commands/oss-ingest.md
# ... and so on for cursor, cline, etc. — see README's install table
```

The configs reference paths like `memory/MEMORY.md`, `tools/query.py`. Those resolve relative to your CWD when running an agent. **Run your agent with `<target>/oss-knowledge` as the CWD** (or with it as an ancestor), or adjust the paths to be `oss-knowledge/memory/MEMORY.md` etc.

Add `oss-knowledge/memory/index.db` to your repo's `.gitignore` — it's regenerable.

## Option 2 — symlink to a shared folder

Keep `oss-knowledge/` in one place (your home directory, a shared drive). From the target repo, symlink the data dirs and install configs.

```sh
# from <target>:
ln -s /abs/path/to/oss-knowledge/memory  memory
ln -s /abs/path/to/oss-knowledge/tools   tools
ln -s /abs/path/to/oss-knowledge/input   input

# install configs (or symlink them too)
mkdir -p .claude/skills/oss-memory .claude/commands
ln -s /abs/path/to/oss-knowledge/agent_configs/claude.md         .claude/skills/oss-memory/SKILL.md
ln -s /abs/path/to/oss-knowledge/agent_configs/claude-ingest.md  .claude/commands/oss-ingest.md
```

Single source of truth for memory; multiple repos share it.

Windows: `mklink /D` (admin) or use Developer Mode.

## Option 3 — point at an absolute path

Some agents accept arbitrary file references in their rule body. Embed an absolute path in your tool's rule:

```markdown
# OSS Memory (auto-trigger)

When the user asks about OSS, follow the instructions at:
/abs/path/to/oss-knowledge/AGENT_INSTRUCTIONS.md

Run `python /abs/path/to/oss-knowledge/tools/query.py "..."` for queries.
```

Trade-off: not portable across machines unless the absolute path is stable.

## Recommended setup

- **Solo / single-machine:** Option 2 (symlinks) — keeps memory in one place, no path edits across repos.
- **Team / shared via git:** Option 1 (vendor as subfolder) — committable, every clone gets the same data. Add `oss-knowledge/memory/index.db` to your repo's `.gitignore`.
- **Across many repos:** Option 1 + a CI step that runs `python oss-knowledge/tools/reindex.py` after ingest.

## Per-tool install paths

Same as the README install table:

| Tool | Source file (in `agent_configs/`) | Install path (relative to repo root) |
|---|---|---|
| AI Pro | `aipro.md` | `.aipro/rules/AGENTS.md` |
| Claude Code skill | `claude.md` | `.claude/skills/oss-memory/SKILL.md` |
| Claude Code slash command | `claude-ingest.md` | `.claude/commands/oss-ingest.md` |
| Cursor | `cursor.md` | `.cursor/rules/oss-memory.mdc` |
| Cline | `cline.md` | `.clinerules/oss-memory.md` |
| Roo Code | `roo.md` | `.roo/rules/oss-memory.md` |
| Continue | `continue.md` | `.continue/rules/oss-memory.md` |
| Auggie / Augment Code | `augment.md` | `.augment/rules/oss-memory.md` |
| OpenAI Codex CLI | `codex.md` | `AGENTS.md` (project root) |

## Verifying the install

In the target repo, ask an agent: *"Which CRITICAL vulns are in our OSS memory?"*

- ✅ Agent reads `memory/MEMORY.md` (or your symlinked equivalent) → wired correctly.
- ❌ Agent answers from training data without reading anything → the rule isn't triggering. Most common causes:
  - The dot-folder isn't where the tool looks (check the install path table above).
  - The file inside it is empty or missing. Re-run the install copy.
  - Your tool didn't reload after install. Restart or reload its config.

## Adding a new agent tool

If you adopt another agent tool not listed:

1. Find its rules / system-instruction location.
2. Create a copy of one of the existing `agent_configs/<tool>.md` files (use `aipro.md` as the most complete reference).
3. Adjust the frontmatter (`agents:`, plus tool-specific fields like Cursor's `globs` / `alwaysApply`).
4. Add an entry in the install table.

Every per-tool file follows the same body structure — only the frontmatter changes. The single source of truth for content is `AGENT_INSTRUCTIONS.md` at the root.
