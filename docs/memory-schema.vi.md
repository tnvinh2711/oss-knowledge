# Memory schema

> 🌐 [English](memory-schema.md) · **Tiếng Việt**

Doc này dành cho ai muốn hiểu data layout — để sửa MD bằng tay, hoặc đẩy lên hệ thống khác. Còn nếu chỉ muốn dùng bình thường thì agent lo hết, khỏi cần đọc.

Hai tầng:

1. **Tầng markdown (nguồn thật):** mấy file dưới `memory/`, mỗi file có frontmatter YAML.
2. **Tầng index (cache, build lại được):** cache để agent query nhanh; sinh tự động từ markdown khi reindex.

## Tầng markdown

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

Mỗi loại còn có thêm field riêng — coi mục **MD templates** trong [`AGENT_INSTRUCTIONS.md`](../AGENT_INSTRUCTIONS.md) để biết shape chuẩn agent sẽ ghi.

### Đặt file ở đâu (dưới `memory/`)

| Loại | Path | Chứa gì |
|---|---|---|
| `package` | `packages/<namespace>/<name>.md` | versions, license, vuln refs, ecosystem, note tự do |
| `vuln` | `vulnerabilities/<GHSA-or-CVE>.md` | severity, summary, package dính, refs, chi tiết |
| `license` | `licenses/<SPDX-id>.md` | type, hợp với target nào, có cần attribution không |
| `language` | `languages/<lang>.md` | note theo ecosystem (build system, mấy chỗ hay vướng) |
| `policy` | `policies/*.md` | baseline OSS compliance, license matrix, vuln triage |
| `target` | `target.md` | policy license + vuln cho từng target (1 file, nhiều block `## Target:`) |
| `report-index` | `reports-index/<source-id>.md` | mỗi nguồn ingest 1 entry: type, path, ingested-at |
| `learning` | `learnings/<topic>.md` | pattern xuyên report, người viết tay |

### Index `MEMORY.md`

Agent luôn load file này. Mấy section sinh tự động nằm giữa marker `<!-- ingest:<key>:start -->` / `<!-- ingest:<key>:end -->`; phần còn lại (đặc biệt là `## Learnings`) được giữ qua mỗi lần reindex.

## Round-trip

- **MD → index là lossy có chủ đích.** Index chỉ giữ phần search được + relational; nội dung narrative ở MD. Đừng kỳ vọng dựng lại MD từ index.
- **Sửa MD rồi reindex là an toàn.** Không mất data; index build lại từ đầu mỗi lần.
- **Đụng vào index trực tiếp thì thôi.** Lần reindex sau là ghi đè, công cốc.

## Thêm loại entity mới

Đây là việc cần edit code, không phải dùng thường ngày:

1. Định shape frontmatter, quyết populate vào table nào.
2. Thêm CREATE TABLE trong `memory/schema.sql`.
3. Thêm function `ingest_<type>` trong `tools/reindex.py`, dispatch từ `walk_and_ingest`.
4. (Tuỳ) thêm section trong `MEMORY.md` với marker `<!-- ingest:<key>:start/end -->` và renderer trong `regenerate_index_md`.
5. Cập nhật mục **MD templates** trong `AGENT_INSTRUCTIONS.md` (và mấy file per-tool trong `agent_configs/` nếu chỗ nào inline template) để AI biết shape.
6. Bảo agent reindex.
