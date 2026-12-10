# ADR-0011: Cửa sổ kiểm lùi thứ hai cho luật chọn R0 / R1

* Trạng thái: Accepted
* Ngày: 10/12/2026, **trước** khi chạy. Người dùng chọn "thêm một cửa sổ kiểm lùi" ngày 10/12/2026.

## Bối cảnh
ADR-0010 kiểm R1 (hòa trên validation → cấu hình đơn giản hơn) so với R0 (điểm validation cao nhất) trên cửa sổ kiểm lùi
validation 25–31/10; ở đó hai luật cùng chọn ALS 16/10 (`results/15_rule_backtest.json`), nên chưa phân biệt được.

**Đính chính đề xuất trước** [DECISION]: cửa sổ "validation 18–24/10, test 25–31/10" đã đề xuất trong trả lời ngày 08/12
**không** dùng được: tuần 25–31/10 đã là validation của `15b` với cùng mốc huấn luyện (< 25/10), nên kết quả test ở đó đã
được nhìn thấy. Các tuần đã dùng để đánh giá: 25–31/10, 08–14/11, 15–30/11. Tuần chưa dùng: 01–24/10 và 01–07/11.

## Quyết định
1. **Cửa sổ** (chỉ dùng tuần chưa đánh giá): validation 18–24/10 (fit < 18/10, 17 ngày), **test 01–07/11** (huấn luyện lại
   trên dữ liệu < 01/11, chỉ dữ liệu < 08/11). Giữa validation và test có một tuần (25–31/10) chỉ dùng làm dữ liệu huấn luyện
   cho test; không có nhãn test nào lọt vào việc chọn.
2. **Validation**: notebook 15, key `15c` (`BDM_RESULT_NAME` `15_rule_backtest2`, `BDM_CUTOFF` 2019-10-25, `BDM_DATA_END`
   2019-10-25). Cùng 6 ứng viên, cùng R0/R1 (`recsys.select_max_mean`, `recsys.select_simplest_tie`), seed 42.
3. Nếu `15c` cho R0 và R1 **cùng lựa chọn** → không có bằng chứng; mô hình chính giữ 32/40; **dừng** (không còn tuần chưa
   dùng đủ dài: 01–17/10 cho fit dưới 10 ngày).
4. Nếu khác → **test** bằng notebook 11, key `15s42/15s7/15s2024` thêm bằng PR riêng sau `15c` (tiền tố `15_backtest_test`,
   `BDM_CUTOFF` 2019-11-01, `BDM_DATA_END` 2019-11-08, ALS = lựa chọn R1 của `15c`, ALS2 = lựa chọn R0 của `15c`), 3 seed.
   Quyết định như ADR-0010 bước 3–4: R0 "tốt hơn" R1 ở cả 3 seed → giữ 32/40; hòa hoặc R1 "tốt hơn" → mô hình chính =
   lựa chọn R1 của `15o` (ALS 16/10), số test chính thức lấy từ `results/14_blend16_test.json` và ghi là lạc quan.

## Hệ quả
* Một tuần cách giữa validation và test (khác hai cửa sổ trước); ghi trong báo cáo.
* Không đổi code thuật toán; chỉ thêm key kernel và test kiểm tham số.
