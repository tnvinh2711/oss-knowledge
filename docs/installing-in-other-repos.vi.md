# Cài oss-knowledge vào repo khác

> 🌐 [English](installing-in-other-repos.md) · **Tiếng Việt**

Folder `oss-knowledge/` tự đủ — `memory/` (data) và `agent_configs/` (rule cho từng tool). Để xài từ repo khác thì cần (a) memory với tới được từ CWD lúc launch agent, và (b) `agent_configs/<tool>.md` đúng tool đó cài đúng nơi tool đó tìm rule.

## Cách 1 — bê nguyên folder vào

Copy `oss-knowledge/` qua repo đích (vd `<target>/oss-knowledge/`), rồi cài config per-tool vào dot-folder của repo đó.

```sh
# từ <target>:
cp -r /path/to/oss-knowledge ./oss-knowledge

# cài config cần dùng (trỏ vào oss-knowledge/agent_configs/<tool>.md)
mkdir -p .claude/skills/oss-memory .claude/commands
cp oss-knowledge/agent_configs/claude.md         .claude/skills/oss-memory/SKILL.md
cp oss-knowledge/agent_configs/claude-ingest.md  .claude/commands/oss-ingest.md
# ... và tương tự cho cursor, cline, ... — xem bảng install ở README
```

Mấy config tham chiếu path kiểu `memory/MEMORY.md`. Mấy path đó resolve theo CWD lúc chạy agent. **Launch agent với CWD là `<target>/oss-knowledge`** (hoặc với folder đó là ancestor), hoặc sửa path thành `oss-knowledge/memory/MEMORY.md` v.v.

## Cách 2 — symlink về 1 chỗ chung

Để `oss-knowledge/` ở 1 chỗ duy nhất (home, shared drive). Từ repo đích, symlink data + cài config.

```sh
# từ <target>:
ln -s /abs/path/to/oss-knowledge/memory  memory
ln -s /abs/path/to/oss-knowledge/input   input

# cài config (hoặc symlink luôn)
mkdir -p .claude/skills/oss-memory .claude/commands
ln -s /abs/path/to/oss-knowledge/agent_configs/claude.md         .claude/skills/oss-memory/SKILL.md
ln -s /abs/path/to/oss-knowledge/agent_configs/claude-ingest.md  .claude/commands/oss-ingest.md
```

1 nguồn duy nhất, nhiều repo xài chung.

Windows: `mklink /D` (cần admin) hoặc bật Developer Mode.

## Cách 3 — trỏ thẳng đường dẫn tuyệt đối

Một số agent cho nhúng file reference bất kỳ trong rule. Embed luôn path tuyệt đối:

```markdown
# OSS Memory (auto-trigger)

When the user asks about OSS, follow the instructions at:
/abs/path/to/oss-knowledge/AGENT_INSTRUCTIONS.md
```

Đánh đổi: máy khác, path khác là toang.

## Khuyến nghị

- **Solo / 1 máy:** cách 2 (symlink) — memory ở 1 chỗ, không phải sửa path qua từng repo.
- **Team / share qua git:** cách 1 (vendor làm subfolder) — commit được, ai clone cũng có cùng data.

## Path cài cho từng tool

Y chang bảng install ở README:

| Tool | File nguồn (trong `agent_configs/`) | Cài vào (relative repo root) |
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

## Check cài đúng chưa

Ở repo đích, hỏi agent: *"Trong OSS memory mình có vuln CRITICAL nào không?"*

- ✅ Agent đọc `memory/MEMORY.md` (hoặc symlink tương đương) → cài đúng rồi.
- ❌ Agent chém từ training data, không đọc gì → rule chưa trigger. Mấy nguyên nhân hay gặp:
  - Dot-folder không nằm chỗ tool đọc (xem lại bảng install ở trên).
  - File trong đó rỗng hoặc thiếu. Chạy lại lệnh copy.
  - Tool chưa reload sau khi cài. Restart hoặc reload config đi.

## Thêm tool mới

Nếu xài tool agent chưa có trong list:

1. Tìm xem tool đó lưu rule / system instruction ở đâu.
2. Copy 1 file `agent_configs/<tool>.md` có sẵn (lấy `aipro.md` làm chuẩn vì đầy đủ nhất).
3. Sửa frontmatter (`agents:`, cùng mấy field đặc thù như `globs` / `alwaysApply` của Cursor).
4. Thêm row vào bảng install.

Mọi file per-tool đều cùng cấu trúc body — chỉ frontmatter đổi. Nội dung gốc vẫn ở `AGENT_INSTRUCTIONS.md` ở root.
