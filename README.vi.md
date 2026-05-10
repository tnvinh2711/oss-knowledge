# oss-knowledge

> 🌐 [English](README.md) · **Tiếng Việt**

Knowledge base kiểu RAG cho mấy thứ liên quan dependency OSS, lỗ hổng, và license. Cốt lõi là mấy file markdown (đây mới là nguồn thật), còn index để AI agent query nhanh thì sinh tự động.

## Để làm gì

Một folder bê đi đâu cũng chạy, để AI agent (Claude Code, Cursor, Cline, v.v.) lấy làm chỗ tra cứu khi bạn hỏi mấy thứ kiểu:

- Dependency open-source — đang dùng version nào, license gì, thuộc ecosystem nào
- Lỗ hổng — GHSA / CVE, mức độ, package nào dính, fix ở version nào
- License — SPDX, kiểu copyleft hay permissive, có hợp với target không
- Compliance — license / vuln nào đang chặn target của bạn (Distribution, SaaS, Internal-tool, v.v.)

Knowledge build lên từ mấy file markdown bạn quăng vào [input/](input/) — chủ yếu là báo cáo [ORT](https://github.com/oss-review-toolkit/ort), nhưng vendor advisory hay note tay cũng ăn được hết.

Mọi tương tác đều qua agent — không cần đụng tay vào CLI hay script gì hết.

## Chạy thử cho nhanh

1. **Quăng file report** vào `oss-knowledge/input/` — kéo thả, copy, gì cũng được.
2. **Cài rule cho agent** (làm 1 lần, xem mục bên dưới).
3. **Bảo agent ingest:**
   - Claude Code: gõ `/oss-ingest`
   - Tool khác: nói thẳng "Ingest mấy report mới trong `input/` đi"

   Agent tự xử hết — đọc file, extract entity, build index. Bạn không cần biết bên dưới chạy gì.
4. **Hỏi gì thì hỏi:**
   - "jackson-databind 2.9.10.1 đang dính vuln CRITICAL nào?"
   - "GPL-3.0 có dùng được cho target Distribution không?"
   - "Liệt kê hết vuln liên quan deserialization."

   Agent tự đọc memory, tự trả lời dựa trên data đã indexed.

## Cây thư mục

```
oss-knowledge/
├── README.md / README.vi.md  # cái này
├── AGENT_INSTRUCTIONS.md     # hướng dẫn chuẩn, agent nào cũng phải đọc
│
├── agent_configs/            # rule cho từng tool (Claude, Cursor, Cline, v.v.)
│
├── input/                    # quăng file markdown report vào đây để ingest
│
├── memory/                   # knowledge thực sự nằm ở đây (MD = nguồn thật)
│   ├── MEMORY.md             # INDEX, agent luôn load
│   ├── target.md             # định nghĩa target của bạn (sửa file này)
│   ├── policies/             # baseline compliance, license matrix, vuln triage
│   ├── languages/            # note theo ecosystem (Java/Maven, Python/PyPI, JS/npm...)
│   ├── packages/<ns>/<n>.md  # info từng package
│   ├── vulnerabilities/      # chi tiết từng vuln (GHSA / CVE)
│   ├── licenses/             # info từng SPDX
│   ├── reports-index/        # mỗi nguồn đã ingest = 1 entry
│   └── learnings/            # pattern xuyên report, viết tay
│
└── docs/                     # tài liệu
    ├── usage.md / usage.vi.md
    ├── memory-schema.md / memory-schema.vi.md
    └── installing-in-other-repos.md / installing-in-other-repos.vi.md
```

(Folder `tools/` có script Python chạy bên dưới — agent gọi giùm bạn, khỏi quan tâm.)

## Cơ chế (sơ qua thôi)

1. **Bạn quăng file vào `input/`** — báo cáo ORT hoặc bất kỳ markdown nào nói về OSS.
2. **Bạn bảo agent ingest** (qua slash command hoặc nói thẳng).
3. **Agent xử lý 3 bước:**
   - Extract entity từ file (báo cáo ORT đi đường nhanh, file khác AI parse).
   - Vá lại MD vừa ghi: thay summary cụt, điền CVSS, phân loại license, đề xuất learning nếu thấy pattern lặp.
   - Build lại index.
4. **Lần sau bạn hỏi gì OSS,** agent tự lên đọc memory, tự trả lời từ đó.

MD đọc được, diff được, là nguồn thật. Index chỉ là cache, mất cũng không sao — agent build lại được.

## Cài cho từng tool

Mỗi tool đọc rule ở chỗ khác nhau. Nội dung gốc nằm hết trong [`agent_configs/`](agent_configs/) theo cùng một template AI Pro. Muốn dùng tool nào thì copy hoặc symlink file đó vào đúng chỗ tool cần.

| Tool | File nguồn | Cài vào | Gọi ingest sao |
|---|---|---|---|
| **AI Pro** | `agent_configs/aipro.md` | `.aipro/rules/AGENTS.md` | Bảo agent ingest (không có slash, nói thẳng) |
| **Claude Code** (skill) | `agent_configs/claude.md` | `.claude/skills/oss-memory/SKILL.md` | Tự lên khi hỏi OSS |
| **Claude Code** (slash) | `agent_configs/claude-ingest.md` | `.claude/commands/oss-ingest.md` | Gõ `/oss-ingest` |
| **Cursor** | `agent_configs/cursor.md` | `.cursor/rules/oss-memory.mdc` | Tự lên qua description; không slash, hỏi trong chat |
| **Cline** | `agent_configs/cline.md` | `.clinerules/oss-memory.md` | Bảo trong chat |
| **Roo Code** | `agent_configs/roo.md` | `.roo/rules/oss-memory.md` | Bảo trong chat (Roo cũng có slash, xem doc Roo) |
| **Continue** | `agent_configs/continue.md` | `.continue/rules/oss-memory.md` | Bảo trong chat, hoặc wire thành slash của Continue |
| **Auggie / Augment** | `agent_configs/augment.md` | `.augment/rules/oss-memory.md` | Bảo trong chat |
| **OpenAI Codex CLI** | `agent_configs/codex.md` | `AGENTS.md` (root project) | Bảo trong chat |

### Lệnh cài cho lẹ

> **Chạy ở đâu:** mấy lệnh dưới tạo dot-folder ở **CWD hiện tại**. Phải chạy đúng chỗ mà bạn launch agent — thường là root project, không phải `oss-knowledge/`.
>
> - Agent chạy ở root (vd `ort-web/`) còn `oss-knowledge/` là subfolder → chạy ở root.
> - `cd oss-knowledge/` rồi mới launch agent → chạy trong `oss-knowledge/`.
>
> Cách nào cũng được, miễn là nhất quán.

**Bash / WSL / macOS / Linux** (symlink — sửa file gốc là tự đồng bộ):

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

**PowerShell (Windows)** — copy thẳng (symlink trên Win đòi admin / Developer Mode):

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

Chỉ cần cài tool nào bạn dùng. Sửa config rồi thì chạy lại lệnh copy để sync (symlink thì khỏi).

## Check xem cài đúng chưa

Sau lần ingest đầu tiên, hỏi agent một câu kiểu *"Trong OSS memory có vuln CRITICAL nào không?"*

- ✅ Agent đọc memory rồi trả lời từ data đã indexed → ngon, đúng rule.
- ❌ Agent trả lời chung chung, không đọc gì → rule chưa lên. Check lại đã cài đúng config chưa, tool đã reload chưa.

## Khai báo target

Mở [memory/target.md](memory/target.md) và sửa cho khớp với hình thức delivery của bạn cùng policy license + vuln tương ứng. File seed có sẵn 3 block: `Distribution`, `SaaS`, `Internal-tool`. Sửa list allowed / conditional / forbidden, ngưỡng severity, SLA cho hợp với team. Sửa xong nhắn agent reindex (nó sẽ tự lo phần kỹ thuật bên dưới).

## Tính di động

Folder này tự đủ — bưng đi đâu cũng chạy. `agent_configs/` là single source of truth; mấy dot-folder (`.claude/`, `.cursor/`...) chỉ là nơi cài, sinh ra từ nó.

Muốn dùng từ repo khác thì xem [docs/installing-in-other-repos.vi.md](docs/installing-in-other-repos.vi.md).

## Yêu cầu

- Một AI agent (Claude Code, Cursor, Cline, Continue, v.v.) đã cài rule.
- Python ≥3.7 trên máy (agent gọi giùm, bạn khỏi đụng).

## Mấy thứ agent SẼ KHÔNG làm

- **Không tự ingest ngầm.** `/oss-ingest` (hoặc bảo ingest) phải là user chủ động.
- **Không trả lời từ training data nếu câu hỏi nhắm vào entity đã có trong memory.** Memory thiếu thì agent nói thẳng là thiếu, không bịa.

## Tài liệu

- [docs/usage.vi.md](docs/usage.vi.md) — hỏi, ingest, mở rộng memory
- [docs/memory-schema.vi.md](docs/memory-schema.vi.md) — frontmatter, đặt tên file
- [docs/installing-in-other-repos.vi.md](docs/installing-in-other-repos.vi.md) — dùng từ repo khác
- [AGENT_INSTRUCTIONS.md](AGENT_INSTRUCTIONS.md) — hướng dẫn chuẩn cho agent
- [agent_configs/](agent_configs/) — file config cho từng tool
