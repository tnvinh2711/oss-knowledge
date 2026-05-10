# Cài oss-knowledge vào repo khác

> 🌐 [English](installing-in-other-repos.md) · **Tiếng Việt**

Folder `oss-knowledge/` self-contained — `memory/` (data), `agent_configs/` (rule per tool). Để dùng từ repo khác cần (a) memory reachable từ CWD lúc launch agent, và (b) `agent_configs/<tool>.md` cài đúng nơi tool tìm rule.

## Option 1 — vendor cả folder

Copy `oss-knowledge/` vào target repo (vd `<target>/oss-knowledge/`), cài config per-tool vào dot-folder của repo đó.

```sh
# từ <target>:
cp -r /path/to/oss-knowledge ./oss-knowledge

mkdir -p .claude/skills/oss-memory .claude/commands
cp oss-knowledge/agent_configs/claude.md         .claude/skills/oss-memory/SKILL.md
cp oss-knowledge/agent_configs/claude-ingest.md  .claude/commands/oss-ingest.md
# ... tương tự cho cursor, cline... — xem bảng install ở README
```

Config tham chiếu path kiểu `memory/MEMORY.md`. Path resolve theo CWD lúc chạy agent. **Launch agent với CWD = `<target>/oss-knowledge`** (hoặc folder đó là ancestor), hoặc sửa path thành `oss-knowledge/memory/MEMORY.md`.

## Option 2 — symlink về 1 chỗ chung

Giữ `oss-knowledge/` ở 1 chỗ duy nhất (home, shared drive). Từ target repo, symlink data + cài config.

```sh
# từ <target>:
ln -s /abs/path/to/oss-knowledge/memory  memory
ln -s /abs/path/to/oss-knowledge/input   input

mkdir -p .claude/skills/oss-memory .claude/commands
ln -s /abs/path/to/oss-knowledge/agent_configs/claude.md         .claude/skills/oss-memory/SKILL.md
ln -s /abs/path/to/oss-knowledge/agent_configs/claude-ingest.md  .claude/commands/oss-ingest.md
```

1 source of truth, nhiều repo dùng chung.

Windows: `mklink /D` (admin) hoặc bật Developer Mode.

## Option 3 — point tới absolute path

Một số agent cho nhúng file reference bất kỳ trong rule:

```markdown
# OSS Memory (auto-trigger)

When the user asks about OSS, follow the instructions at:
/abs/path/to/oss-knowledge/AGENT_INSTRUCTIONS.md
```

Trade-off: máy khác = path khác = toang.

## Khuyến nghị

- **Solo / 1 máy:** Option 2 (symlink) — memory ở 1 chỗ, không sửa path qua từng repo.
- **Team / share qua git:** Option 1 (vendor as subfolder) — committable, ai clone cũng có cùng data.

## Install path per tool

Same as bảng ở README:

| Tool | Source (`agent_configs/`) | Install path (relative repo root) |
|---|---|---|
| AI Pro | `aipro.md` | `.aipro/rules/AGENTS.md` |
| Claude Code skill | `claude.md` | `.claude/skills/oss-memory/SKILL.md` |
| Claude Code slash | `claude-ingest.md` | `.claude/commands/oss-ingest.md` |
| Cursor | `cursor.md` | `.cursor/rules/oss-memory.mdc` |
| Cline | `cline.md` | `.clinerules/oss-memory.md` |
| Roo Code | `roo.md` | `.roo/rules/oss-memory.md` |
| Continue | `continue.md` | `.continue/rules/oss-memory.md` |
| Auggie / Augment | `augment.md` | `.augment/rules/oss-memory.md` |
| OpenAI Codex CLI | `codex.md` | `AGENTS.md` (root) |

## Verify install

Ở target repo, hỏi agent: *"OSS memory có vuln CRITICAL nào không?"*

- ✅ Agent đọc `memory/MEMORY.md` (hoặc symlink) → OK.
- ❌ Agent chém từ training data → rule không trigger. Common causes:
  - Dot-folder không nằm chỗ tool đọc (xem bảng install).
  - File trong đó rỗng / thiếu. Chạy lại lệnh copy.
  - Tool chưa reload sau khi cài. Restart hoặc reload config.

## Thêm tool mới

Nếu dùng agent tool chưa có trong list:

1. Tìm rule / system instruction location của tool.
2. Copy 1 file `agent_configs/<tool>.md` (lấy `aipro.md` làm reference đầy đủ nhất).
3. Sửa frontmatter (`agents:`, plus field đặc thù như `globs` / `alwaysApply` của Cursor).
4. Thêm row vào bảng install.

Mọi file per-tool cùng body structure — chỉ frontmatter đổi. Source of truth vẫn là `AGENT_INSTRUCTIONS.md` ở root.
