# Quyết định kiến trúc (ADR)

Mỗi thay đổi về phạm vi, dữ liệu, luật chọn mô hình hoặc kiến trúc có một ADR: `ADR-NNNN-<ten>.md` với các mục
Trạng thái · Bối cảnh · Quyết định · Hệ quả. Luật chọn phải ở trạng thái **Accepted** và đã merge vào `main`
**trước** lần chạy dùng nó (thời điểm commit là bằng chứng). Muốn đổi luật sau khi đã thấy kết quả: không sửa ADR cũ,
viết ADR mới cho lần chạy sau và ghi phân tích hiện tại là *thăm dò*.

ADR-0001 đến ADR-0004 được **viết lại sau** (21/11/2026) để ghi các quyết định đã áp dụng từ trước; mỗi ADR trỏ tới
commit/PR nơi quyết định thực sự có hiệu lực, để thời điểm vẫn kiểm chứng được qua git.

| ADR | Quyết định | Trạng thái | Có hiệu lực từ |
|---|---|---|---|
| [0001](ADR-0001-data-and-split.md) | Dữ liệu REES46 + Instacart, tách train/val/test theo ngày | Accepted (license REES46 đã kiểm; Instacart gốc NEEDS_REVIEW) | #32, #47 |
| [0002](ADR-0002-model-selection-rules.md) | Luật chọn mô hình đặt trước cho 04, 06, 07 | Accepted | #64, #67 (trước run 21/11 08:13 UTC) |
| [0003](ADR-0003-hadoop-local-mode.md) | Hadoop 3.3.6 local mode để đối chiếu độ đúng với Spark | Accepted | #67, #68 |
| [0004](ADR-0004-kaggle-via-actions.md) | Chạy Kaggle qua GitHub Actions, mỗi run một nhánh results/ + PR | Accepted | #39, #48 |
| [0005](ADR-0005-recsys-time-limit-fallback.md) | Phương án nếu notebook 06 vượt giới hạn 12 h của Kaggle | Accepted | PR này, trước khi có kết quả 06 mới |
| [0006](ADR-0006-recsys-grid-extension.md) | Mở rộng lưới history và ALS (notebook 10), cổng tái tạo trước | Accepted | PR này, trước run 10 |
| [0007](ADR-0007-recsys-test-per-seed.md) | Test của cấu hình mở rộng: 3 kernel song song, mỗi kernel một seed (notebook 11) | Accepted | PR này, trước run 11 |
| [0008](ADR-0008-blend-als-component.md) | Chọn thành phần ALS của bản trộn theo validation của chính bản trộn (notebook 12 + test theo seed) | Accepted | PR này, trước run 12 |
| [0009](ADR-0009-blend-rank16-test.md) | So bản trộn ALS 32/40 với hai ứng viên rank 16 trên test (kiểm độ vững, không đổi mô hình chính) | Accepted | #94, trước run 14 |
| [0010](ADR-0010-selection-rule-backtest.md) | Luật chọn R1 (hòa trên validation → cấu hình đơn giản hơn), kiểm trên cửa sổ thời gian mới 25/10–07/11 | Accepted | #98, trước run 15 |
| [0011](ADR-0011-second-backtest-window.md) | Cửa sổ kiểm lùi thứ hai cho R0/R1: validation 18–24/10, test 01–07/11 (chỉ tuần chưa dùng) | Accepted | #102, trước run 15c |
| [0012](ADR-0012-december-test.md) | Thêm tháng 12/2019 (data.rees46.com) để đo test không chệch 01–14/12 cho mô hình chính; mô hình không đổi theo kết quả | Accepted | #108, trước run 16 |
| [0013](ADR-0013-demo-recommendations.md) | Xuất gợi ý cho 40 user mẫu (chọn tất định) và hệ số ALS cho bộ mô phỏng trong dashboard demo; không đổi kết luận | Accepted | PR này, trước run 17 |
