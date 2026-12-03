# ADR-0009: So bản trộn ALS 32/40 với hai ứng viên rank 16 trên test (kiểm độ vững của lựa chọn validation)

* Trạng thái: Accepted
* Ngày: 03/12/2026, **trước** khi chạy. Người dùng yêu cầu chạy ngày 03/12/2026.

## Bối cảnh
ADR-0008 chọn ALS 32/40 cho bản trộn theo NDCG@10 validation (0,13466), nhưng hai ứng viên rank 16 cách nó dưới 0,0001
(16/10 0,13461; 16/40 0,13460; `results/12_blend_component_validation.json`). Test của ADR-0008 chỉ so 32/40 với 64/10
(`results/13_blend_test.json`), nên chưa biết lựa chọn trên validation có còn đứng trên test so với hai ứng viên gần nhất.

## Câu hỏi
Trên test, bản trộn history 7 + ALS 32/40 có tốt hơn, hòa hay kém bản trộn history 7 + ALS 16/10 và 16/40?

## Quyết định
1. **Một lần, 3 kernel song song** (seed 42, 7, 2024) bằng notebook 11, tiền tố `14_blend16_test`: ALS chính 32/40,
   bản trộn so sánh thứ nhất ALS 16/10 (`history_als_cmp`), thứ hai ALS 16/40 (`history_als_cmp2`). Cùng dữ liệu, mốc
   ngày, metric, tập user và bootstrap ghép cặp (2.000 lần) như ADR-0007/0008.
2. **Cổng tái tạo** trước khi đọc kết quả: 172.676 user chung; popularity 0,05913 và history 0,10375; bản trộn 32/40 ở
   từng seed khớp `13_blend_test.json` (0,112906 / 0,112883 / 0,112780), sai khác ≤ 1e-4. Không qua → không kết luận.
3. Gộp bằng `tools/combine_seed_runs.py --prefix 14_blend16_test`. Với mỗi cặp *bản trộn 32/40 − bản trộn rank 16*:
   "tốt hơn" khi CI 95% nằm hẳn trên 0 ở **cả 3 seed**, "kém hơn" khi nằm hẳn dưới 0 ở cả 3 seed, còn lại "hòa" (ADR-0002).
4. **Mô hình chính không đổi theo kết quả này** [DECISION]: chọn mô hình trên test là đưa test vào việc chọn, nên lựa chọn
   vẫn là của validation (ADR-0008). Kết quả chỉ được ghi vào báo cáo như sau:
   * cả hai cặp "tốt hơn" → lựa chọn validation được xác nhận trên test;
   * có cặp "hòa" → 32/40 và ứng viên đó tương đương trên test;
   * có cặp "kém hơn" → ghi là giới hạn: lựa chọn validation không được xác nhận trên test; đề xuất (không chạy ở đây)
     một luật chọn khác cho lần sau bằng ADR mới.

## Hệ quả
* Đây là lần dùng thứ ba của cùng tuần test cho bản trộn (sau ADR-0007, 0008); ba ứng viên đã được chọn trên validation
  trước khi xem test, nhưng kết luận vẫn là kiểm độ vững, không phải ước lượng mới về hiệu năng.
* Notebook 11 nhận thêm `BDM_ALS3_RANK/ALPHA` (mặc định 0 = tắt); kết quả 11 và 13 không bị ghi đè (tiền tố khác).
* Hai cặp được đọc riêng, không hiệu chỉnh đa so sánh; ba seed dùng cùng tập user test nên không phải ba mẫu độc lập.
* Ước tính mỗi kernel ~1,5–2 h (ba lần fit ALS, rank ≤ 32).
