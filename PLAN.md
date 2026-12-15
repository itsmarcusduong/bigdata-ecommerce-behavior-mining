# PLAN - mốc và tiêu chí xong

Tiêu chí xong là điều kiện kiểm được (file, khóa JSON, test, PR). **Không sửa tiêu chí sau khi đã thấy kết quả**;
muốn đổi thì thêm dòng "Đổi tiêu chí" có ngày và lý do ở cuối file.

Ghi chú trung thực: file này lập ngày 21/11/2026. Tiêu chí của M1-M8 được chép lại từ `docs/GITHUB_WORKFLOW.md`,
`docs/INSTRUCTIONS.md` (mục F) và các issue đã có từ trước; tiêu chí của M9-M10 đặt mới ở đây, **trước** khi làm báo
cáo, slide và release.

| Mốc | Nội dung | Tiêu chí xong | Trạng thái |
|---|---|---|---|
| M1 | Repo, đặc tả, CI, skill | `PROJECT.md`, CLAUDE.md, CI (ruff + pytest + notebook đồng bộ) xanh; tag v0.1.0 | xong |
| M2 | CSV→Parquet, EDA (01) | `results/01_ingest_eda.json` ở FRACTION 1.0, `n_events` = số dòng CSV − header | xong (109.950.743) |
| M3 | Sketch (02) | CMS không bao giờ underestimate ở ≥ 3 seed; HLL nhiều salt, sai số so với rsd | xong (#69) |
| M4 | Itemsets (03) | A-Priori = PCY = FP-Growth cùng tập cặp; số ứng viên PCY < A-Priori | xong |
| M5 | LSH (04) | Recall có khoảng Wilson trên tập có ≥ 50 cặp thật, 2 ngưỡng, 3 seed; so MLlib cùng tập | xong (#71) |
| M6 | Link analysis (05) | PageRank tổng ≈ 1, khớp networkx trong test; topic PR và HITS | xong |
| M7 | Recommender (06) | Giao thức ADR-0002 trên dữ liệu thật: lưới validation, ≥ 3 seed, bootstrap ghép cặp, verdict | xong (#76; không cần ADR-0005) |
| M8 | Phân khúc + Hadoop (07, 09) | 07: 3 thuật toán × k × 3 seed, 0 fit suy biến; 09: Hadoop thật = Spark, 0 khóa lệch | xong (#72, #73) |
| M9 | Thí nghiệm + benchmark (08) | Benchmark theo kích thước và số lõi; issue #22 đóng khi 02/04/06/07 có kết quả nhiều seed | xong (#22 đóng ở #76) |
| M10 | Báo cáo, slide, release | (1) báo cáo có tóm tắt tiếng Anh, tên phân khúc, mục 6.1-6.6, 7, 8, 9 cập nhật; (2) **mọi số** trong báo cáo và slide khớp một khóa JSON (kiểm bằng review độc lập); (3) slide; (4) `results/MANIFEST.json` (SHA-256 mọi JSON) ở commit release; (5) tag v1.0.0 + Release; đóng #22-#25 | xong (v1.0.0 tại 3b75ab3) |
| M11 (sau v1.0.0) | Mở rộng lưới gợi ý (10, ADR-0006) | cổng tái tạo qua; lưới history {7,14,30} × ALS {64,128}×{3,10} trên validation; test 3 seed; verdict cho history_als vs ALS, history_als vs history, history vs ALS; báo cáo/slide/release notes sửa nếu kết luận đổi (v1.1.0) | xong: validation (#82), test 3 seed qua notebook 11 (ADR-0007, PR kết quả 11); kết luận 06 giữ nguyên |
| M12 (sau v1.1.0) | Thành phần ALS của bản trộn (12 + test, ADR-0008) | cổng tái tạo qua; chọn theo NDCG@10 validation của bản trộn trong ALS {16,32,64}×{10,40} và 128/10 (mang sang); test 3 seed có verdict cho bản trộn chính vs đối chứng; mô hình chính chỉ đổi nếu "tốt hơn" ở cả 3 seed; README, báo cáo, slide, release v1.2.0 | xong: validation (#89) chọn ALS 32/40; test 3 seed: bản trộn 32/40 tốt hơn 64/10 ở cả 3 seed → mô hình chính đổi; báo cáo, slide, v1.2.0 xong |
| M13 (sau v1.2.0) | Bản trộn 32/40 so với hai ứng viên rank 16 trên test (ADR-0009) | cổng tái tạo qua (user chung, popularity, history, bản trộn 32/40 khớp `13_blend_test.json` ≤ 1e-4); verdict 3 seed cho 32/40 vs 16/10 và vs 16/40; mô hình chính không đổi; kết quả ghi vào báo cáo 6.5 theo ADR-0009 bước 4; README cùng PR | xong: cổng tái tạo qua; 32/40 kém 16/10 ở cả 3 seed, hòa với 16/40 → ghi là giới hạn; mô hình chính giữ 32/40 |
| M14 (sau v1.2.1) | Luật chọn R1 kiểm trên cửa sổ mới (ADR-0010) | cổng tái tạo `15o` qua (history + 6 bản trộn khớp notebook 12 ≤ 1e-4); `15b` cho lựa chọn R0 và R1; nếu khác nhau: test 3 seed trên 01–07/11; quyết định theo ADR-0010 bước 3–4; README cùng PR | xong: cổng qua; `15b` R0 = R1 = 16/10 → bước 2: không test, giữ 32/40; R1 ghi cho lần sau |
| M15 (sau v1.2.2) | Cửa sổ kiểm lùi thứ hai cho R0/R1 (ADR-0011) | `15c` cho lựa chọn R0 và R1 trên validation 18–24/10; nếu khác: test 3 seed trên 01–07/11; quyết định theo ADR-0011 bước 3–4; README cùng PR | xong: R0 32/10, R1 16/10; R1 tốt hơn ở cả 3 seed trên 01–07/11 → mô hình chính 16/10; báo cáo, slide, v1.3.0 xong |
| M16 (sau v1.3.0) | Test không chệch trên 01–14/12/2019 (ADR-0012) | 3 kernel cùng SHA-256 và số dòng tháng 12; test 3 seed cho bản trộn 16/10, 32/40, 64/10 + mốc; mô hình chính không đổi; ghi kết quả theo ADR-0012; README cùng PR | xong: cùng SHA-256 và 67.542.878 dòng ở 3 seed; 16/10 0,1263 tốt hơn 32/40 (0,1259) và 64/10 (0,1250) ở cả 3 seed → xác nhận; báo cáo, slide, v1.3.1 xong |
| M17 (sau v1.3.1) | Demo: gợi ý cho user mẫu và bộ mô phỏng (ADR-0013) | cổng tái tạo khớp `16_dec_test_seed42.json` (≤ 1e-4); 40 user mẫu theo thứ tự hash, không chọn tay; đo độ khớp fold-in với Spark; dashboard ghi nguồn mọi số; README cùng PR; không đổi kết luận | xong: gate qua (sai khác 0), fold-in khớp Spark 40/40 user, dashboard dựng lại (`results/17_demo_recommendations.json`) |
