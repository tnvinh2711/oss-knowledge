# oss-knowledge

> 🌐 [English](README.md) · **Tiếng Việt**

Knowledge base kiểu RAG cho dependency OSS, vulnerability và license. Source of truth là markdown — index để query nhanh thì agent tự build.

## Để làm gì

Một folder portable, drop vào project nào cũng dùng được. AI agent (Claude Code, Cursor, Cline...) đọc folder này để trả lời các câu kiểu:

- Dependency open-source — đang dùng version nào, license gì, ecosystem nào
- Vulnerability — GHSA / CVE, severity, package nào dính, fix ở version nào
- License — SPDX, copyleft hay permissive, có hợp với target không
- Compliance — license / vuln nào đang block target (Distribution, SaaS, Internal-tool...)

Knowledge build từ các file markdown thả vào [input/](input/) — chủ yếu là [ORT](https://github.com/oss-review-toolkit/ort) report, nhưng vendor advisory hay note tay đều ăn được.

Tất cả thao tác qua agent, không cần đụng CLI.

## Quick start

1. Thả file report vào `oss-knowledge/input/`.
2. Cài rule cho agent (xem mục bên dưới, làm 1 lần).
3. Bảo agent ingest:
   - Claude Code: `/oss-ingest`
   - Tool khác: "ingest mấy report mới trong `input/`"
4. Hỏi gì thì hỏi:
   - "jackson-databind 2.9.10.1 dính vuln CRITICAL nào?"
   - "GPL-3.0 có dùng được cho Distribution không?"
   - "Liệt kê hết vuln liên quan deserialization."

Agent đọc memory rồi trả lời từ data đã indexed.

## Layout

```
oss-knowledge/
├── README.md / README.vi.md
├── AGENT_INSTRUCTIONS.md     # rule chuẩn cho mọi agent
│
├── agent_configs/            # config riêng cho từng tool
│
├── input/                    # thả file markdown vào đây để ingest
│
├── memory/                   # knowledge thật nằm ở đây (MD = source of truth)
│   ├── MEMORY.md             # index, agent luôn load
│   ├── target.md             # định nghĩa target của bạn
│   ├── policies/             # baseline compliance, license matrix, vuln triage
│   ├── languages/            # note theo ecosystem (Java/Maven, Python/PyPI, JS/npm...)
│   ├── packages/<ns>/<n>.md  # info từng package
│   ├── vulnerabilities/      # chi tiết GHSA / CVE
│   ├── licenses/             # info SPDX
│   ├── reports-index/        # mỗi nguồn ingest = 1 entry
│   └── learnings/            # pattern xuyên report, viết tay
│
└── docs/
    ├── usage.md / usage.vi.md
    ├── memory-schema.md / memory-schema.vi.md
    └── installing-in-other-repos.md / installing-in-other-repos.vi.md
```

(Folder `tools/` chứa script Python chạy bên dưới — agent gọi tự động, không cần care.)

## How it works

1. Drop file vào `input/`.
2. Bảo agent ingest qua slash command hoặc nói tự nhiên.
3. Agent chạy 3 bước:
   - **Extract** — ORT report đi đường nhanh, file khác AI tự parse.
   - **Improve** — vá MD vừa ghi: thay summary cụt, fill CVSS, classify license, đề xuất learning.
   - **Reindex** — rebuild index để query lần sau.
4. Lần sau hỏi câu OSS, rule auto-trigger lên đọc memory rồi trả lời.

MD đọc được, diff được, là source of truth. Index chỉ là cache, mất là build lại.

## Cài cho từng tool

Mỗi tool đọc rule ở chỗ khác nhau. Source duy nhất là [`agent_configs/`](agent_configs/). Copy hoặc symlink file tương ứng vào path tool cần.

| Tool | File nguồn | Cài vào | Cách trigger ingest |
|---|---|---|---|
| **AI Pro** | `agent_configs/aipro.md` | `.aipro/rules/AGENTS.md` | Nói tự nhiên |
| **Claude Code** (skill) | `agent_configs/claude.md` | `.claude/skills/oss-memory/SKILL.md` | Auto-trigger khi hỏi OSS |
| **Claude Code** (slash) | `agent_configs/claude-ingest.md` | `.claude/commands/oss-ingest.md` | `/oss-ingest` |
| **Cursor** | `agent_configs/cursor.md` | `.cursor/rules/oss-memory.mdc` | Trigger qua description, hỏi trong chat |
| **Cline** | `agent_configs/cline.md` | `.clinerules/oss-memory.md` | Nói trong chat |
| **Roo Code** | `agent_configs/roo.md` | `.roo/rules/oss-memory.md` | Nói trong chat (Roo cũng support slash, xem doc Roo) |
| **Continue** | `agent_configs/continue.md` | `.continue/rules/oss-memory.md` | Nói trong chat, hoặc wire thành Continue slash |
| **Auggie / Augment** | `agent_configs/augment.md` | `.augment/rules/oss-memory.md` | Nói trong chat |
| **OpenAI Codex CLI** | `agent_configs/codex.md` | `AGENTS.md` (root) | Nói trong chat |

### Install one-liner

> **Chạy ở đâu:** lệnh tạo dot-folder ở **CWD hiện tại**. Chạy đúng chỗ launch agent — thường là project root, không phải `oss-knowledge/`.
>
> - Agent chạy ở root (vd `ort-web/`), `oss-knowledge/` là subfolder → chạy ở root.
> - `cd oss-knowledge/` rồi launch agent → chạy trong `oss-knowledge/`.

**Bash / WSL / macOS / Linux** (symlink — sửa source là sync luôn):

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

**PowerShell (Windows)** — copy (symlink trên Win cần admin):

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

Chỉ cài tool đang dùng. Update config thì chạy lại lệnh copy (symlink khỏi cần).

## Verify install

Sau ingest đầu tiên, hỏi agent: *"OSS memory có vuln CRITICAL nào không?"*

- ✅ Agent đọc memory rồi trả lời từ data đã indexed → OK.
- ❌ Agent trả lời chung chung, không đọc gì → rule không trigger. Check lại config đã cài đúng chưa, tool đã reload chưa.

## Định nghĩa target

Sửa [memory/target.md](memory/target.md) cho khớp với delivery model của project. Seed file có sẵn 3 block: `Distribution`, `SaaS`, `Internal-tool`. Tweak list allowed / conditional / forbidden, severity threshold, SLA cho hợp policy team. Sửa xong bảo agent reindex.

## Portability

Folder này self-contained, copy sang repo nào cũng chạy. `agent_configs/` là single source of truth; mấy dot-folder (`.claude/`, `.cursor/`...) chỉ là install target.

Dùng từ repo khác → xem [docs/installing-in-other-repos.vi.md](docs/installing-in-other-repos.vi.md).

## Requirements

- Một AI agent (Claude Code, Cursor, Cline, Continue...) đã cài rule.
- Python ≥3.7 trên máy (agent gọi tự động).

## Anti-pattern

- **Không tự ingest ngầm.** `/oss-ingest` phải là user chủ động.
- **Không trả lời từ training data nếu câu hỏi nhắm vào entity đã có trong memory.** Memory thiếu thì agent nói thẳng.

## Docs

- [docs/usage.vi.md](docs/usage.vi.md) — hỏi, ingest, mở rộng memory
- [docs/memory-schema.vi.md](docs/memory-schema.vi.md) — frontmatter, file naming
- [docs/installing-in-other-repos.vi.md](docs/installing-in-other-repos.vi.md) — dùng từ repo khác
- [AGENT_INSTRUCTIONS.md](AGENT_INSTRUCTIONS.md) — rule chuẩn cho agent
- [agent_configs/](agent_configs/) — config theo từng tool
