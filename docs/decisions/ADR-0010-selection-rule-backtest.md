# ADR-0010: Luật chọn R1 (ứng viên hòa trên validation → chọn cấu hình đơn giản hơn), kiểm trên cửa sổ thời gian mới

* Trạng thái: Accepted
* Ngày: 08/12/2026, **trước** mọi lần chạy dùng nó. Người dùng chọn cách "kiểm trên cửa sổ mới" ngày 08/12/2026.

## Bối cảnh
ADR-0008 (luật R0: điểm validation cao nhất) chọn ALS 32/40 cho bản trộn, dù hai ứng viên rank 16 cách nó dưới 0,0001.
ADR-0009 cho thấy trên test 32/40 kém 16/10 ở cả 3 seed và hòa với 16/40. Luật R1 dưới đây được nghĩ ra **sau** khi đã
thấy kết quả đó, và trên cửa sổ chính thức nó gần như chắc chắn chọn rank 16. Vì vậy mọi số trên cửa sổ chính thức
(validation 08–14/11, test 15–30/11) **không** được dùng làm bằng chứng cho R1 (bất biến 10).

## Luật
* **Ứng viên** (cả hai luật, cả hai cửa sổ): bản trộn history 7 ngày + ALS {16, 32, 64} × α {10, 40}, reg 0,05, 8 vòng,
  seed 42. ALS 128/10 bỏ khỏi cả hai luật (một lần fit ~4 giờ; xếp cuối ở notebook 12). Mốc so sánh: history, popularity.
* **R0** (ADR-0008): NDCG@10 validation cao nhất (làm tròn 5 chữ số; hòa → rank nhỏ hơn). `recsys.select_max_mean`.
* **R1**: gọi *best* là lựa chọn của R0. Ứng viên c **hòa** với best khi CI 95% bootstrap ghép cặp (2.000 lần, seed 42,
  cùng 50.000 user validation) của (c − best) có cận trên ≥ 0. Chọn ứng viên hòa có rank nhỏ nhất, rồi α nhỏ nhất, rồi
  điểm cao hơn. `recsys.select_simplest_tie`; test tham chiếu brute force trong `tests/test_selection_rules.py`.

## Quy trình
1. **Hai kernel validation song song** (notebook 15):
   * `15o` cửa sổ chính thức (fit < 08/11, validation 08–14/11). **Cổng tái tạo**: history 0,12371 và điểm bản trộn của
     cả 6 ứng viên khớp `results/12_blend_component_validation.json` (sai khác ≤ 1e-4). Không qua → không kết luận.
   * `15b` cửa sổ kiểm lùi (chỉ dữ liệu < 08/11; fit < 25/10, validation 25–31/10). Cửa sổ này chưa từng dùng để đánh giá.
2. **Kiểm lùi trên test 01–07/11** (notebook 11, `BDM_DATA_END` 2019-11-08, `BDM_CUTOFF` 2019-11-01, tiền tố
   `15_backtest_test`, 3 seed 42/7/2024; ALS chính = lựa chọn R1 của `15b`, ALS so sánh = lựa chọn R0 của `15b`; key
   kernel thêm bằng PR riêng sau khi có `15b`, tham số kiểm bằng test như #90).
   * Nếu `15b` cho R0 và R1 **cùng một lựa chọn**: không có bằng chứng phân biệt hai luật → không chạy test, mô hình chính
     giữ 32/40, R1 chỉ được ghi cho các thí nghiệm sau.
3. **Quyết định** [DECISION], gộp bằng `combine_seed_runs.py --prefix 15_backtest_test`, cặp `history_als` (R1) vs
   `history_als_cmp` (R0):
   * R0 "tốt hơn" R1 (CI dưới 0 cho R1 − R0 ở cả 3 seed) → giữ R0, mô hình chính 32/40.
   * Hòa hoặc R1 "tốt hơn" → dùng R1 (ưu tiên cấu hình đơn giản hơn khi không kém): **mô hình chính = lựa chọn R1 của
     `15o`**. Nếu lựa chọn đó là 32/40 thì mô hình không đổi.
4. **Số test chính thức** của mô hình mới (nếu đổi): lấy từ `results/14_blend16_test.json` khi lựa chọn là 16/10 hoặc
   16/40, ghi rõ "đo trước khi đặt luật, lạc quan"; bằng chứng cho luật là kết quả kiểm lùi. Lựa chọn ngoài ba cấu hình
   đã đo → cần ADR mới để đo, không tự chạy.

## Hệ quả
* Cửa sổ kiểm lùi ngắn hơn (test 7 ngày, train ít hơn) và chỉ có một; kết luận về luật, không về hiệu năng tuyệt đối.
* Ngày 01–07/11 nằm trong train của các run trước nhưng chưa từng là validation/test, nên không có thông tin kết quả
  nào từ đó ảnh hưởng tới luật.
* Notebook 11 nhận thêm `BDM_DATA_END` (mặc định tắt); notebook 15 mới; kết quả cũ không đổi.
