# ADR-0013: Xuất gợi ý cho một nhóm user mẫu và hệ số ALS để demo (notebook 17)

* Trạng thái: Accepted
* Ngày: 15/12/2026, **trước** lần chạy notebook 17. Người dùng yêu cầu ngày 15/12/2026 ("mô phỏng gợi ý trực tiếp cho một
  user cụ thể").

## Bối cảnh
Buổi bảo vệ cần cho thấy mô hình chính (bản trộn history 7 ngày + ALS 16/10, ADR-0011) gợi ý gì cho **một user cụ thể**.
Không có server giữ mô hình; dashboard demo là trang tĩnh. Đây là việc **trình bày**, không phải thí nghiệm chọn mô hình.

## Quyết định [DECISION]
1. Notebook 17 `17_demo_recommendations` dùng **đúng cấu hình của `16s42`** (ADR-0012): thêm tháng 12, huấn luyện
   01/10–30/11, test 01–14/12, ALS 16/10, seed 42.
2. **Cổng tái tạo**: NDCG@10 của history, ALS và bản trộn trên tập user chung phải khớp `results/16_dec_test_seed42.json`
   (sai khác ≤ 1e-4). Không khớp → vẫn lưu nhưng `gate.passed = false` và dashboard không dùng phần user mẫu.
3. **Chọn user mẫu tất định, không chọn tay**: 40 user đầu tiên trong tập user chung khi sắp theo `F.hash(user_id)` (cùng
   cách `recsys.evaluate` lấy tập con). Hiển thị cả user trúng lẫn trượt; ghi NDCG@10 trung bình của 40 user cạnh con số
   của toàn bộ tập để thấy mẫu không được chọn cho đẹp. Số trên 40 user chỉ là **mô tả**, không dùng cho kết luận.
4. Với mỗi user mẫu: tối đa 30 sự kiện train gần nhất, số sự kiện theo loại, top-10 của history, ALS, bản trộn và
   popularity (đã bỏ sản phẩm đã mua trong train, như `evaluate`), sản phẩm mua thật trong test, NDCG@10 từng mô hình.
5. **Mô phỏng user mới trong trình duyệt**: xuất hệ số ALS của 3.000 sản phẩm có nhiều user nhất, ma trận YᵀY 16×16 của
   **mọi** sản phẩm và tham số (α = 10, λ = 0,05). Vector user mới tính bằng fold-in một bước theo đúng phương trình chuẩn
   implicit của Spark: (YᵀY + Σ α·r·y yᵀ + λ·n·I) x = Σ (1 + α·r) y. Đây là **xấp xỉ** (Spark lặp xen kẽ; người dùng
   mới không có trong huấn luyện), nên notebook đo độ khớp: overlap top-10 giữa fold-in và ALS của Spark cho 40 user mẫu
   (trên toàn bộ sản phẩm và trên 3.000 sản phẩm của trang). Dashboard ghi con số này cạnh bộ mô phỏng.
6. Không đổi mô hình, luật hay kết luận nào. Không commit dữ liệu thô; chỉ commit JSON tổng hợp (id sản phẩm, ngành hàng,
   thương hiệu, giá trung bình; `user_id` là mã ẩn danh của bộ dữ liệu).

## Hệ quả
* `recsys.als_fold_in` + test so với lời giải brute force của hàm mục tiêu implicit (`tests/test_fold_in.py`).
* Key `kaggle_run` `17`; README, PLAN M17, `docs/decisions/README.md` cùng PR.
* Rủi ro: fold-in lệch nhiều so với Spark → dashboard ghi rõ và chỉ dùng phần user mẫu (gợi ý thật của Spark).
