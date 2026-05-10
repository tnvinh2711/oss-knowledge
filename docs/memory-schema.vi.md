# Memory schema

> 🌐 [English](memory-schema.md) · **Tiếng Việt**

Doc này dành cho ai muốn hiểu data layout — để edit MD bằng tay hoặc port sang hệ thống khác. Dùng bình thường thì agent lo hết, skip cũng được.

Hai layer:

1. **Markdown layer (source of truth):** file dưới `memory/`, mỗi file có frontmatter YAML.
2. **Index layer (cache, build lại được):** sinh tự động từ markdown khi reindex.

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

Mỗi type có thêm field riêng — xem mục **MD templates** trong [`AGENT_INSTRUCTIONS.md`](../AGENT_INSTRUCTIONS.md).

### Layout (dưới `memory/`)

| Type | Path | Chứa |
|---|---|---|
| `package` | `packages/<namespace>/<name>.md` | versions, license, vuln refs, ecosystem, note tự do |
| `vuln` | `vulnerabilities/<GHSA-or-CVE>.md` | severity, summary, package dính, refs, detail |
| `license` | `licenses/<SPDX-id>.md` | type, target compatibility, attribution requirement |
| `language` | `languages/<lang>.md` | ecosystem note (build system, gotcha hay gặp) |
| `policy` | `policies/*.md` | baseline OSS compliance, license matrix, vuln triage |
| `target` | `target.md` | policy license + vuln per target (1 file, nhiều block `## Target:`) |
| `report-index` | `reports-index/<source-id>.md` | mỗi nguồn ingest = 1 entry |
| `learning` | `learnings/<topic>.md` | pattern xuyên report, viết tay |

### `MEMORY.md` index

Agent luôn load file này. Section auto-generate nằm giữa marker `<!-- ingest:<key>:start -->` / `<!-- ingest:<key>:end -->`; phần khác (đặc biệt `## Learnings`) được giữ qua mỗi lần reindex.

## Round-trip

- **MD → index lossy có chủ đích.** Index giữ phần searchable + relational; narrative content ở MD. Đừng kỳ vọng dựng lại MD từ index.
- **Edit MD rồi reindex an toàn.** Không mất data, index rebuild from scratch mỗi lần.
- **Edit index trực tiếp không support.** Lần reindex sau ghi đè.

## Thêm entity type mới

Cần edit code, không phải usage thường ngày:

1. Define frontmatter shape, quyết populate vào table nào.
2. Thêm CREATE TABLE trong `memory/schema.sql`.
3. Thêm function `ingest_<type>` trong `tools/reindex.py`, dispatch từ `walk_and_ingest`.
4. (Optional) thêm section trong `MEMORY.md` với marker `<!-- ingest:<key>:start/end -->` và renderer trong `regenerate_index_md`.
5. Update mục **MD templates** trong `AGENT_INSTRUCTIONS.md` (và per-tool file trong `agent_configs/` nếu có inline template).
6. Bảo agent reindex.
