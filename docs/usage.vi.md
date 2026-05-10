# Cách dùng

> 🌐 [English](usage.md) · **Tiếng Việt**

Mọi thứ đều qua AI agent. Bạn nói tiếng người — agent lo phần kỹ thuật bên dưới.

## Hỏi agent về OSS

Skill / rule `oss-memory` tự lên khi gặp keyword OSS. Mấy câu kiểu này là dính:

- "jackson-databind 2.9.10.1 đang dính vuln CRITICAL nào?"
- "GPL-3.0 có ổn cho target Distribution không?"
- "Trong project có dep nào dùng license copyleft không?"
- "Cho xem hết vuln liên quan deserialization đi."
- "log4j 2.14.1 nâng lên đâu thì hết vuln?"

Agent sẽ đọc memory, tìm entry khớp, rồi trả lời dựa trên data đã indexed. Không phải chém từ training data.

## Ingest data mới

Quăng file markdown vào `oss-knowledge/input/`:

- Báo cáo ORT (chuẩn nhất)
- Vendor advisory tự do
- GHSA web export
- Note tay nói về OSS

Rồi bảo agent:

- Claude Code: gõ **`/oss-ingest`**
- Tool khác: nói "Ingest mấy report mới trong `input/` đi"

Agent sẽ:
1. **Extract** — báo cáo ORT chạy đường nhanh (không tốn token), file khác AI parse có suy luận.
2. **Improve** — đi lại MD vừa ghi để vá: thay summary cụt, điền CVSS thiếu, phân loại license, đề xuất learning cho pattern lặp.
3. **Reindex** — build lại index để lần hỏi sau lookup nhanh.

Xong, bạn không cần làm gì thêm.

## Đổi target policy

Mở `memory/target.md`. Thêm hoặc sửa block `## Target: <Name>`; chỉnh `**allowed**`, `**conditional**`, `**forbidden**` cho khớp với policy team. Sửa xong nhắn agent "reindex memory đi" — agent tự lo phần còn lại.

## Sửa tay

Memory chỉ là markdown — sửa như note bình thường. Muốn ghi 1 learning xuyên report? Tạo file trong `memory/learnings/`. Muốn note thêm cho 1 package? Mở `memory/packages/<ns>/<name>.md` mà sửa. Sửa xong bảo agent reindex là index cũng lên theo.

Section `## Learnings` của `MEMORY.md` được **giữ nguyên qua mỗi lần reindex** — viết gì ngoài mấy block `<!-- ingest:* -->` thì không bị mất.

## Khi agent kêu memory rỗng

Một trong mấy nguyên nhân:
- Bạn chưa ingest gì cả → quăng report vào `input/` rồi bảo `/oss-ingest`.
- Index bị xóa → bảo agent reindex là có lại.
- MD thật sự không có entity đó → ingest thêm nguồn nào nhắc tới nó.

## Khi agent trả lời từ training data

Bảo nó dừng lại, đọc lại memory đi. Skill phải biết phát hiện gap và hoặc đề xuất ingest, hoặc nói thẳng "cái này chưa indexed". Nếu nó vẫn chém bừa thì rule chưa trigger — coi lại setup ở [installing-in-other-repos.vi.md](installing-in-other-repos.vi.md).
