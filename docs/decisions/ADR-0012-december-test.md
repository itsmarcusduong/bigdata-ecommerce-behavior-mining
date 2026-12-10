# ADR-0012: Thêm tháng 12/2019 của REES46 để đo test không chệch cho mô hình chính

* Trạng thái: Accepted
* Ngày: 11/12/2026, **trước** khi tải hoặc xem dữ liệu tháng 12. Người dùng đồng ý ngày 11/12/2026.

## Bối cảnh
Mô hình chính v1.3.0 (bản trộn history 7 ngày + ALS 16/10) có NDCG@10 test chính thức 0,1133 (`14_blend16_test.json`), đo
**trước** khi đặt luật chọn R1 nên lạc quan (ADR-0011). Tuần 15–30/11 đã dùng nhiều lần; dữ liệu 10–11/2019 không còn tuần
chưa dùng. Cần một tuần test mới chưa từng được nhìn.

## Dữ liệu và giấy phép [DOCUMENT]
* Trang dataset Kaggle (metadata API lưu tại `results/licenses/mkechinov__.../dataset-metadata.json`, truy cập
  2026-11-21T17:22 UTC) ghi: dữ liệu gồm 7 tháng (10/2019–4/2020); do giới hạn 20 GB của Kaggle, các tháng 12/2019–4/2020
  được đặt tại `https://data.rees46.com/datasets/marketplace/<tháng>.csv.gz` (tháng 12: 2,74 GB nén); license
  `copyright-authors`, "dùng miễn phí, chỉ cần ghi nguồn: link trang này và link REES46 Marketing Platform".
* Phạm vi đổi: **chỉ thêm 2019-Dec**, chỉ để đánh giá (huấn luyện vẫn trên dữ liệu trước mốc cắt). Không thêm 1–4/2020.
* Mỗi kernel ghi lại URL, số byte, SHA-256, header HTTP và số dòng/user/khoảng ngày của tháng 12 (`extra_data`); 3 kernel phải
  cho cùng SHA-256 và cùng số dòng, nếu không thì không kết luận. Không commit dữ liệu.

## Thiết kế (đặt trước)
* Notebook 11, tiền tố `16_dec_test`, key `16s42/16s7/16s2024`, `BDM_EXTRA_MONTHS=2019-Dec`, `BDM_CUTOFF=2019-12-01`,
  `BDM_DATA_END=2019-12-15`: huấn luyện trên toàn bộ 01/10–30/11, **test 01–14/12**.
* Ứng viên (cùng giao thức bootstrap ghép cặp, 3 seed): bản trộn history 7 + ALS **16/10** (mô hình chính v1.3.0),
  bản trộn + ALS **32/40** (v1.2.x), bản trộn + ALS **64/10** (v1.0.0); kèm history, ALS 16/10 đứng riêng, popularity.
* **Mô hình chính không đổi theo kết quả này** [DECISION]: lựa chọn đã xong; đổi theo test sẽ lặp lại lỗi chọn trên test.
  Kết quả được ghi:
  * NDCG@10 của 16/10 trên 01–14/12 là **ước lượng không chệch** của mô hình chính (ghi kèm: tháng 12 có mùa mua sắm,
    con số không so trực tiếp với 15–30/11);
  * 16/10 "tốt hơn" cả 32/40 và 64/10 ở cả 3 seed → lựa chọn của R1 được xác nhận trên dữ liệu mới; hòa → tương đương;
    "kém hơn" bất kỳ → ghi là giới hạn (không đổi mô hình; cần ADR mới nếu muốn làm gì thêm).

## Hệ quả
* `io.download_extra_month`, `io.load_events(extra_paths=...)` (test `tests/test_extra_months.py`); notebook 11 nhận
  `BDM_EXTRA_MONTHS` / `BDM_EXTRA_URL`. Kết quả cũ không đổi.
* README và `docs/DATASETS.md` ghi nguồn tháng 12 (data.rees46.com) cùng PR.
* Rủi ro: URL không còn phục vụ → kernel dừng ở bước tải, báo người dùng, không tìm nguồn khác khi chưa có ADR.
