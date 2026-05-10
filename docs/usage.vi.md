# Usage

> 🌐 [English](usage.md) · **Tiếng Việt**

Tất cả qua agent. Bạn nói tự nhiên, agent lo phần technical bên dưới.

## Hỏi agent

Skill / rule `oss-memory` auto-trigger khi gặp keyword OSS:

- "jackson-databind 2.9.10.1 dính vuln CRITICAL nào?"
- "GPL-3.0 có ổn cho target Distribution không?"
- "Project có dep nào dùng license copyleft không?"
- "Cho xem hết vuln liên quan deserialization."
- "log4j 2.14.1 nâng lên đâu thì hết vuln?"

Agent đọc memory, tìm entry khớp, trả lời dựa trên data đã indexed. Không chém từ training data.

## Ingest data mới

Thả file markdown vào `oss-knowledge/input/`:

- ORT report (chuẩn nhất, đi đường nhanh)
- Vendor advisory
- GHSA web export
- Note tay nói về OSS

Trigger ingest:

- Claude Code: gõ **`/oss-ingest`**
- Tool khác: "ingest mấy report mới trong `input/`"

Agent chạy 3 bước:

1. **Extract** — ORT report đi fast-path (không tốn token), file khác AI parse.
2. **Improve** — vá MD vừa ghi: thay summary cụt, fill CVSS, classify license, đề xuất learning cho pattern lặp.
3. **Reindex** — rebuild index để query lần sau nhanh.

Xong. Không cần làm gì thêm.

## Update target policy

Mở `memory/target.md`. Thêm/sửa block `## Target: <Name>`; tweak `**allowed**`, `**conditional**`, `**forbidden**`. Xong bảo agent "reindex memory" — agent lo phần còn lại.

## Sửa tay

Memory là markdown — edit như note bình thường. Muốn ghi 1 learning xuyên report? Tạo file trong `memory/learnings/`. Muốn note thêm cho package? Mở `memory/packages/<ns>/<name>.md` và sửa. Xong bảo agent reindex.

Section `## Learnings` của `MEMORY.md` được **giữ qua mỗi lần reindex** — viết gì ngoài block `<!-- ingest:* -->` thì không bị mất.

## Khi agent báo memory rỗng

- Chưa ingest gì → thả report vào `input/` rồi `/oss-ingest`.
- Index bị xóa → bảo agent reindex.
- MD thật sự thiếu entity → ingest thêm nguồn nhắc tới nó.

## Khi agent trả lời từ training data

Bảo nó dừng, đọc lại memory. Skill phải detect gap và đề xuất ingest, hoặc nói rõ "cái này chưa indexed". Nếu nó vẫn chém bừa → rule không trigger, check setup ở [installing-in-other-repos.vi.md](installing-in-other-repos.vi.md).
