# Mining Massive E-commerce Behaviour Data with Spark & Hadoop

Bài tập lớn môn **Khai phá dữ liệu lớn** (CS246 / Mining Massive Datasets): khai phá **109.950.743 sự kiện** hành vi mua sắm
(REES46, Kaggle) và **3,06 triệu giỏ hàng** (Instacart) bằng các kỹ thuật cốt lõi của môn học, chạy trên **Kaggle Notebooks** với **PySpark**,
đối chiếu với **Hadoop 3.3.6 MapReduce** trên cùng dữ liệu thật.

> *English summary:* an end-to-end big-data-mining pipeline over 110M e-commerce events - streaming sketches (Count-Min, Bloom, DGIM,
> HyperLogLog), frequent itemsets (A-Priori / PCY / FP-Growth), MinHash-LSH similar-item search, PageRank/HITS link analysis,
> six recommender families compared under a selection rule fixed before the run, RFM segmentation with three clustering
> algorithms, scalability benchmarks, and Hadoop Streaming jobs that agree with Spark on every key. Every algorithm is unit-tested
> against a reference implementation; every number in the report comes from `results/*.json` of a real Kaggle run.
> **No raw data is stored in this repo.**

## Trạng thái

| Hạng mục | Trạng thái |
|---|---|
| Thư viện `src/bdm` + test pytest (đối chiếu `networkx`, brute force, MapReduce vs Spark, khóa JSON của kết quả thật) | ✅ CI xanh |
| Notebook 01–09 trên **toàn bộ dữ liệu** (FRACTION = 1,0), kết quả trong `results/`, bảng tự sinh [docs/RESULTS.md](docs/RESULTS.md) | ✅ |
| Hadoop 3.3.6 trên CSV thật (notebook 09), trùng Spark từng khóa | ✅ |
| Báo cáo, slide, release [v1.0.0](https://github.com/itsmarcusduong/bigdata-ecommerce-behavior-mining/releases/tag/v1.0.0); [v1.1.0](https://github.com/itsmarcusduong/bigdata-ecommerce-behavior-mining/releases/tag/v1.1.0) thêm kiểm độ vững của hệ gợi ý (notebook 10–11); [v1.2.0](https://github.com/itsmarcusduong/bigdata-ecommerce-behavior-mining/releases/tag/v1.2.0) chọn ALS của bản trộn (notebook 12); [v1.2.1](https://github.com/itsmarcusduong/bigdata-ecommerce-behavior-mining/releases/tag/v1.2.1) kiểm lựa chọn đó với hai ứng viên rank 16 (ADR-0009); [v1.2.2](https://github.com/itsmarcusduong/bigdata-ecommerce-behavior-mining/releases/tag/v1.2.2) kiểm luật chọn R1 trên cửa sổ kiểm lùi (notebook 15, ADR-0010); [v1.3.0](https://github.com/itsmarcusduong/bigdata-ecommerce-behavior-mining/releases/tag/v1.3.0) luật R1 thắng trên cửa sổ kiểm lùi thứ hai, mô hình chính đổi sang ALS 16/10 (ADR-0011); [v1.3.1](https://github.com/itsmarcusduong/bigdata-ecommerce-behavior-mining/releases/tag/v1.3.1) test không chệch trên tháng 12/2019 xác nhận mô hình chính (ADR-0012); [v1.4.0](https://github.com/itsmarcusduong/bigdata-ecommerce-behavior-mining/releases/tag/v1.4.0) dashboard demo và gợi ý theo người dùng (ADR-0013) | ✅ |
| Notebook 10: mở rộng lưới gợi ý để kiểm kết luận của 06 ([ADR-0006](docs/decisions/ADR-0006-recsys-grid-extension.md)) | ✅ validation (cổng tái tạo qua, vẫn chọn history + ALS); test chạy ở notebook 11 |
| Notebook 11: test của cấu hình mở rộng, 3 kernel song song, mỗi kernel một seed ([ADR-0007](docs/decisions/ADR-0007-recsys-test-per-seed.md)) | ✅ 3 seed, kết luận của 06 giữ nguyên |
| Notebook 12 + test theo seed: chọn thành phần ALS của bản trộn theo validation của chính bản trộn ([ADR-0008](docs/decisions/ADR-0008-blend-als-component.md)) | ✅ chọn ALS rank 32, α 40; trên test tốt hơn bản trộn 64/10 của v1.0.0 ở cả 3 seed → mô hình chính mới |
| Test bổ sung: bản trộn ALS 32/40 so với hai ứng viên rank 16 (16/10, 16/40) trên test ([ADR-0009](docs/decisions/ADR-0009-blend-rank16-test.md)); kiểm độ vững, không đổi mô hình chính | ✅ 3 seed: 32/40 kém bản trộn ALS 16/10 (−0,0003 đến −0,0005), hòa với 16/40 → lựa chọn validation không được xác nhận trên test; mô hình chính giữ 32/40 theo ADR-0009 |
| Luật chọn R1 (hòa trên validation → cấu hình đơn giản hơn), kiểm trên cửa sổ mới chưa dùng để đánh giá ([ADR-0010](docs/decisions/ADR-0010-selection-rule-backtest.md)); mô hình chính chỉ đổi nếu R1 không kém R0 ở cửa sổ đó | ✅ cổng tái tạo qua; ở cửa sổ kiểm lùi R0 và R1 cùng chọn ALS 16/10 → không có bằng chứng phân biệt hai luật, không chạy test; mô hình chính giữ 32/40, R1 ghi cho lần sau (ADR-0010 bước 2) |
| Cửa sổ kiểm lùi thứ hai cho R0/R1: validation 18–24/10, test 01–07/11 ([ADR-0011](docs/decisions/ADR-0011-second-backtest-window.md)) | ✅ R0 chọn ALS 32/10, R1 chọn 16/10; trên test 01–07/11 lựa chọn của R1 tốt hơn ở cả 3 seed → mô hình chính đổi sang ALS 16/10 (ADR-0011 bước 4) |
| Test không chệch cho mô hình chính trên dữ liệu mới 01–14/12/2019 ([ADR-0012](docs/decisions/ADR-0012-december-test.md)); mô hình không đổi theo kết quả | ✅ NDCG@10 0,1263; bản trộn 16/10 tốt hơn 32/40 và 64/10 ở cả 3 seed → lựa chọn được xác nhận trên dữ liệu mới |
| Demo: gợi ý của mô hình chính cho 40 user mẫu chọn tất định và hệ số ALS cho bộ mô phỏng user mới ([ADR-0013](docs/decisions/ADR-0013-demo-recommendations.md)); chỉ để trình bày | ✅ cổng tái tạo qua (sai khác 0 với `16_dec_test_seed42.json`); fold-in khớp ALS của Spark trên 40/40 user mẫu (top-10 trùng 100%); xem [dashboard demo](docs/demo/index.html) |

## Ý tưởng một dòng cho mỗi kỹ thuật

| Notebook | Câu hỏi | Kỹ thuật |
|---|---|---|
| [01](notebooks/01_ingest_eda.ipynb) | Dữ liệu 14,7 GB trông như thế nào? | Spark, Parquet, EDA quy mô lớn |
| [02](notebooks/02_streaming_sketches.ipynb) | Đếm sản phẩm hot / người dùng phân biệt / cửa sổ trượt khi không giữ được mọi thứ trong RAM? | Count-Min (3 seed), Bloom, DGIM, HLL (10 salt) |
| [03](notebooks/03_frequent_itemsets.ipynb) | Sản phẩm nào hay được mua cùng nhau? | A-Priori, **PCY**, FP-Growth, luật kết hợp |
| [04](notebooks/04_lsh_similarity.ipynb) | Tìm sản phẩm tương tự không cần so sánh mọi cặp | MinHash, **LSH** vs MLlib, recall có khoảng Wilson, 3 seed |
| [05](notebooks/05_link_analysis.ipynb) | Sản phẩm nào "quan trọng" trong đồ thị duyệt web? | **PageRank**, topic-sensitive PR, HITS |
| [06](notebooks/06_recommender.ipynb) | Mô hình gợi ý nào tốt nhất? | 6 họ (popularity, recent popularity, history, item-kNN, ALS, history + ALS), luật chọn đặt trước, 3 seed, bootstrap ghép cặp |
| [07](notebooks/07_segmentation_funnel.ipynb) | Có những nhóm khách hàng nào? | RFM; K-Means, Bisecting K-Means, GMM × k × 3 seed; funnel |
| [08](notebooks/08_scalability_benchmark.ipynb) | Hệ thống mở rộng thế nào? | benchmark theo dữ liệu và số lõi |
| [09](notebooks/09_hadoop_real.ipynb) | MapReduce có cho cùng kết quả với Spark trên dữ liệu thật? | Hadoop 3.3.6 Streaming, so từng khóa |
| [10](notebooks/10_recsys_grid_extension.ipynb) | Kết luận của 06 có còn đúng khi ALS và history được chỉnh rộng hơn? | cổng tái tạo + lưới mở rộng (ADR-0006) |
| [11](notebooks/11_recsys_test_seed.ipynb) | Trên test, bản trộn còn thắng ALS rank 128 và history ở cả 3 seed? | test một seed mỗi kernel, gộp bằng `combine_seed_runs.py` (ADR-0007) |
| [12](notebooks/12_blend_component_validation.ipynb) | ALS nào cho bản trộn tốt nhất (chọn theo validation của chính bản trộn)? | cổng tái tạo + ALS rank 16–64 × α 10/40; test bằng notebook 11 với tiền tố `13_blend_test` (ADR-0008) |
| [15](notebooks/15_selection_rule_validation.ipynb) | Luật chọn R0 (điểm cao nhất) hay R1 (hòa → đơn giản hơn)? | validation trên cửa sổ chính thức (cổng tái tạo) và cửa sổ kiểm lùi 25–31/10; test kiểm lùi bằng notebook 11, tiền tố `15_backtest_test` (ADR-0010). Không có notebook 13, 14: đó là tiền tố kết quả của notebook 11 |
| [17](notebooks/17_demo_recommendations.ipynb) | Mô hình chính gợi ý gì cho một user cụ thể? | cấu hình `16s42` (cổng tái tạo), 40 user mẫu theo thứ tự hash, hệ số ALS + kiểm fold-in cho bộ mô phỏng trong dashboard (ADR-0013); không dùng cho kết luận |

## Kết quả chính (v1.3.1, toàn bộ dữ liệu)

Số lấy từ `results/*.json`; bảng đầy đủ kèm khóa nguồn ở [docs/RESULTS.md](docs/RESULTS.md).

- **Sketch:** Count-Min 5,4 MB không bao giờ underestimate ở 3 seed, top-k overlap 1,0; Bloom FPR 0,08% (mục tiêu 1%).
- **Tập phổ biến:** PCY giảm 99,6% cặp ứng viên so với A-Priori, cùng kết quả, nhưng chậm hơn trong bản RDD Python.
- **LSH:** 1.578 cặp tương tự trong 202 s (so mọi cặp ~81 giờ); ở Jaccard 0,2 recall 0,975 so với 0,870 của MinHashLSH MLlib (10 bảng, chỉ khuếch đại OR; lý thuyết 1 − 0,8^10 ≈ 0,89).
- **PageRank:** Spearman 0,79 với lượt xem, 0,60 với lượt mua.
- **Gợi ý:** history + ALS được chọn trên validation, tốt hơn mọi họ ở cả 3 seed. Mô hình chính hiện tại là bản trộn
  history 7 ngày + **ALS rank 16, α 10**, chọn bằng luật R1 (ứng viên hòa trên validation → cấu hình đơn giản hơn,
  ADR-0010/0011). Luật R1 được kiểm trên cửa sổ kiểm lùi chưa dùng để đánh giá: lựa chọn của R1 (16/10) tốt hơn lựa chọn
  của luật cũ R0 (32/10) ở cả 3 seed trên test 01–07/11 (0,1459 so với 0,1454; +0,0004 đến +0,0008).
  NDCG@10 test chính thức của 16/10: 0,1133 (đo ở ADR-0009, **trước** khi đặt luật R1, nên lạc quan); bản trộn 32/40
  (v1.2.x) 0,1129, ALS 64/10 (v1.0.0) 0,1122, history 0,1038, popularity 0,0591. ALS 64/10 đứng riêng: 0,0883.
  **Test không chệch trên dữ liệu mới 01–14/12/2019** (ADR-0012, 119.393 user chung, 3 seed): mô hình chính 0,1263;
  bản trộn 32/40 0,1259 và 64/10 0,1250 (mô hình chính tốt hơn cả hai ở cả 3 seed), history 0,1163, ALS 16/10 0,0855,
  popularity 0,0685. Tháng 12 là mùa mua sắm, không so con số tuyệt đối với 15–30/11.
- **Kiểm độ vững (notebook 10–11):** lưới mở rộng vẫn chọn history + ALS; history half-life 7 ngày là tối ưu bên trong lưới,
  ALS rank 128 chỉ nhỉnh hơn rank 64 (test NDCG@10 0,0894 so với 0,0883). Trên test với ALS rank 128, ở cả 3 seed: history + ALS
  tốt hơn history (+0,0067), ALS (+0,021) và popularity; history tốt hơn ALS (+0,014).
- **Phân khúc:** K-Means k = 4, hòa với k = 3; nhóm trung thành 10,8% người mua chiếm 50,8% chi tiêu.
- **Hadoop:** 356.254 khóa đếm và 355.861 cặp sản phẩm trùng Spark, 0 khóa lệch.
- **Mở rộng:** ~6,9 triệu sự kiện/s; 4 lõi nhanh 1,8–2,1× so với 1 lõi.

## Kiến trúc

```mermaid
flowchart LR
  A[Kaggle input<br/>REES46 CSV 14,7 GB<br/>Instacart] --> B[Spark local[*]<br/>schema tường minh]
  B --> C[(Parquet<br/>partition theo ngày)]
  C --> D1[Sketches<br/>CMS · Bloom · DGIM · HLL]
  C --> D2[Itemsets<br/>PCY · FP-Growth]
  C --> D3[LSH<br/>MinHash]
  C --> D4[Graph<br/>PageRank · HITS]
  C --> D5[Recsys<br/>6 họ · luật đặt trước]
  C --> D6[RFM · 3 thuật toán phân cụm · funnel]
  A --> H[Hadoop 3.3.6 Streaming<br/>trên CSV thật]
  D1 & D2 & D3 & D4 & D5 & D6 --> R[results/*.json + figures]
  H --> R
  R --> P[PR có review → main → release]
```

GitHub Actions điều khiển Kaggle qua API (workflow `kaggle-run`: run / output / status / meta); mỗi lần chạy ghi vào một nhánh
`results/...` và vào `main` qua pull request có comment review.

## Chạy nhanh

```bash
pip install -r requirements.txt          # cần Java 11/17/21
make test                                # pytest, Spark local
make smoke                               # chạy các notebook trên dữ liệu synthetic
python tools/build_dashboard.py          # dựng lại dashboard demo docs/demo/index.html từ results/*.json
```
**Dashboard demo**: [bản trực tuyến](https://itsmarcusduong.github.io/bigdata-ecommerce-behavior-mining/demo/) (GitHub Pages) hoặc mở [docs/demo/index.html](docs/demo/index.html) bằng trình duyệt (một file, chạy offline). Mọi số đọc từ
`results/*.json`, rê chuột để thấy file và khóa nguồn; có phần tương tác (đường cong S của LSH, kích thước Count-Min),
gợi ý thật cho user mẫu và bộ mô phỏng user mới (notebook 17, ADR-0013).

**Báo cáo, slide, hồ sơ bảo vệ** (PDF/Word để nộp và đọc offline): [reports/](reports/README.md).
Chạy dữ liệu thật trên Kaggle: [docs/INSTRUCTIONS.md](docs/INSTRUCTIONS.md) (API / Actions) hoặc [docs/KAGGLE_RUNBOOK.md](docs/KAGGLE_RUNBOOK.md) (làm tay).

## Cấu trúc repo

```
PROJECT.md              đặc tả đề tài, RQ, dữ liệu, rubric, rủi ro
PLAN.md                 mốc M1-M11 và tiêu chí xong (đặt trước khi xem kết quả)
CLAUDE.md               hướng dẫn cho trợ lý AI/cộng tác viên (lệnh, quy ước, bất biến)
reports/                báo cáo PDF/Word, slide PDF, hồ sơ bảo vệ (bản xuất để nộp, xem reports/README.md)
docs/demo/              dashboard demo (template.html → index.html, sinh bằng tools/build_dashboard.py)
docs/                   INSTRUCTIONS, DATASETS, GITHUB_WORKFLOW, HADOOP, RUBRIC_MAPPING, REPORT_OUTLINE, RESULTS
docs/decisions/         ADR: dữ liệu và split, luật chọn mô hình, Hadoop, Kaggle qua Actions, phương án dự phòng, mở rộng lưới, test theo seed, thành phần của bản trộn, so với ứng viên rank 16, luật chọn R1, tháng 12, demo
src/bdm/                thư viện: io, sessions, sketches, lsh, fpm, graph, recsys, segmentation, eda, results
notebooks/src/*.py      nguồn notebook (jupytext "# %%"); notebooks/*.ipynb sinh bằng tools/build_notebooks.py
hadoop/                 mapper/reducer Hadoop Streaming + script chạy
tests/                  unit/integration test (pytest, Spark local)
tools/                  kaggle_run.py, make_results_md.py, build_dashboard.py, build_manifest.py, build_notebooks.py, make_synthetic.py, compare_mapreduce.py, combine_seed_runs.py, create_tags.sh
results/                JSON + hình + log Hadoop + metadata license từ các lần chạy Kaggle; MANIFEST.json (SHA-256)
.claude/skills/         kaggle-spark-job, bdm-experiment-protocol, cs246-algorithms, github-milestone-workflow, report-writing, critical-review
.github/                CI, kaggle-run, hadoop-streaming, release-tags; issue/PR template
```

## Dữ liệu, giấy phép và ghi nguồn
- **REES46:** dữ liệu do [REES46 Marketing Platform](https://rees46.com) thu thập, công bố trên Kaggle tại
  [mkechinov/ecommerce-behavior-data-from-multi-category-store](https://www.kaggle.com/datasets/mkechinov/ecommerce-behavior-data-from-multi-category-store).
  License `copyright-authors`; được dùng miễn phí khi ghi nguồn hai link trên.
  Tháng 12/2019 (chỉ dùng để đánh giá, ADR-0012) tải từ link REES46 ghi trên trang dataset:
  `https://data.rees46.com/datasets/marketplace/2019-Dec.csv.gz`, cùng điều khoản; SHA-256 ghi trong `results/16_dec_test*.json`.
- **Instacart:** [psparks/instacart-market-basket-analysis](https://www.kaggle.com/datasets/psparks/instacart-market-basket-analysis)
  (The Instacart Online Grocery Shopping Dataset 2017); chỉ dùng cho học tập, phi thương mại.
- Bằng chứng license (metadata API Kaggle kèm ngày truy cập): `results/licenses/`. Repo không chứa dữ liệu thô. Chi tiết: [docs/DATASETS.md](docs/DATASETS.md).

## Quy trình làm việc
Milestone, issue một kết quả, PR có review đối lập, luật chọn mô hình ghi ADR trước khi chạy, tag và release:
[docs/GITHUB_WORKFLOW.md](docs/GITHUB_WORKFLOW.md), [CLAUDE.md](CLAUDE.md).
