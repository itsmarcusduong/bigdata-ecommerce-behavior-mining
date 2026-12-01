# ADR-0008: Chọn thành phần ALS của bản trộn theo validation của chính bản trộn (notebook 12 + test theo seed)

* Trạng thái: Accepted
* Ngày: 02/12/2026, **trước** khi chạy. Người dùng đồng ý chạy ngày 02/12/2026.

## Bối cảnh
ADR-0002 và ADR-0006 dựng bản trộn history_als bằng ALS **tốt nhất khi đứng riêng**. Kết quả cho thấy cách này không
tối ưu cho bản trộn: với ALS rank 128 (tốt hơn khi đứng riêng), bản trộn có validation 0,13183 và test 0,1105, thấp hơn
bản trộn với ALS rank 64 (validation 0,13365 ở run 06, test 0,1122). Đây là phát hiện thăm dò; muốn kết luận phải đặt
luật trước và chạy lại.

## Câu hỏi
Thành phần ALS nào cho bản trộn (history 7 ngày trước, ALS lấp phần còn lại) tốt nhất, và bản trộn đó có tốt hơn bản trộn
của v1.0.0 (ALS 64/10) không?

## Quyết định
1. **Notebook 12 (validation)**, cùng dữ liệu, mốc ngày, metric, fallback như notebook 06/10.
   * Cổng tái tạo: history 7 ngày = 0,12371, ALS 64/10 đứng riêng = 0,09902, bản trộn 7 + 64/10 = 0,13365 (run 06);
     sai khác ≤ 1e-4 (history), ≤ 2e-3 (ALS và bản trộn). Không qua → dừng, không kết luận.
   * Ứng viên: bản trộn history 7 + ALS rank {16, 32, 64} × α {10, 40} (seed 42), chấm NDCG@10 validation của **bản trộn**.
     Ứng viên 7 + ALS 128/10 lấy điểm validation 0,13183 từ notebook 10 (cùng tuần validation, đã qua cổng tái tạo;
     `results/10_validation_grid_from_log.json`), không fit lại vì một lần fit rank 128 mất khoảng 3 giờ.
   * **Chọn**: ứng viên có NDCG@10 validation của bản trộn cao nhất; bằng nhau ở 5 chữ số thập phân → rank nhỏ hơn.
   * **Đối chứng** cho test: bản trộn 7 + ALS 64/10 (mô hình chính của v1.0.0); nếu chính 64/10 được chọn thì đối chứng
     là ứng viên đứng thứ hai trong các ứng viên fit ở notebook 12.
2. **Test, một lần, 3 kernel song song** (seed 42, 7, 2024) bằng notebook 11 với tham số: ALS chính = cấu hình được chọn,
   ALS đối chứng = cấu hình đối chứng, tiền tố kết quả `13_blend_test`. Mỗi kernel đo popularity, history, ALS chính,
   bản trộn chính, bản trộn đối chứng trên cùng tập user; bootstrap ghép cặp (2.000 lần) các cặp của ADR-0007 và thêm
   **bản trộn chính − bản trộn đối chứng**. Cấu hình test chỉ được ghi vào `tools/kaggle_run.py` sau khi notebook 12 xong,
   đúng theo luật ở bước 1, trong một PR riêng có trích kết quả validation.
3. Gộp bằng `tools/combine_seed_runs.py --prefix 13_blend_test`: "tốt hơn" chỉ khi CI 95% không chứa 0 ở **cả 3 seed**,
   ngược lại hòa (ADR-0002).
4. Mô hình chính của báo cáo chỉ đổi nếu bản trộn chính **tốt hơn** bản trộn đối chứng ở cả 3 seed; hòa → giữ mô hình
   của v1.0.0 và ghi kết quả là kiểm độ vững.

## Hệ quả
* Không chọn lại history (half-life 7 ngày là tối ưu bên trong lưới ở notebook 10).
* Kết quả 11 (`results/11_recsys_test*.json`) không bị ghi đè: notebook 11 nhận tiền tố tên kết quả qua `BDM_RESULT_PREFIX`.
