# GitHub workflow

## Nguyên tắc
* `main` luôn xanh (CI: ruff + pytest + notebook đồng bộ). Không push trực tiếp vào `main` sau milestone M1.
* **Một issue = một kết quả có thể kiểm chứng** (một người chịu trách nhiệm). Issue nằm trong đúng **milestone**.
* **Một PR = một issue** (`Closes #n`), nhánh ngắn, được **người khác review** (hoặc tự review bằng checklist nếu làm một mình), squash-merge.
* Mỗi milestone kết thúc bằng **tag** `v0.N.0` + GitHub Release (ghi deliverable, link notebook Kaggle, số liệu chính).

## Nhánh và commit
| Loại | Mẫu | Ví dụ |
|---|---|---|
| Tính năng | `feat/<milestone>-<ngắn>` | `feat/m3-streaming-sketches` |
| Sửa lỗi | `fix/<ngắn>` | `fix/pcy-support-rounding` |
| Tài liệu | `docs/<ngắn>` | `docs/kaggle-instructions` |
| Kết quả thực nghiệm | `results/<nb>-<fraction>` | `results/02-full` |

Commit theo [Conventional Commits](https://www.conventionalcommits.org): `feat(sketches): add DGIM`, `test(graph): compare PageRank with networkx`,
`docs: ...`, `fix: ...`, `chore: ...`, `results: ...`. Thân commit giải thích *vì sao*.

## Vòng đời một công việc
1. Tạo issue từ template **Task** (mục tiêu đo được + Definition of Done), gắn milestone + label (`task`, `m3`, `streaming`, ...).
2. `git switch -c feat/m3-streaming-sketches` → code + test + notebook → `make test`, `make lint`, `make smoke`.
3. Mở PR từ template (liên kết `Closes #n`, ghi cách kiểm chứng). Dán kết quả/ảnh khi có.
4. Review: comment theo dòng (đúng/sai, độ phức tạp, rò rỉ dữ liệu, seed, baseline). Người viết trả lời và sửa; **không merge khi còn thread mở**.
5. Squash-merge, xóa nhánh, issue tự đóng.
6. Khi mọi issue *triển khai* của milestone đã merge (code-complete, CI xanh): `git tag -a v0.N.0 -m "..."`, `git push origin v0.N.0`, tạo Release (pre-release).
7. Milestone chỉ được **đóng** khi cả issue `kaggle-run` của nó đã đóng (đã chạy dữ liệu thật và commit `results/`).

## Milestones, issue và tag

| Milestone | Tuần | Nội dung | Tag |
|---|---|---|---|
| M1 Setup & proposal | 1-2 | repo, đặc tả, tài liệu, CI, skill | v0.1.0 |
| M2 Ingestion & EDA | 3-4 | CSV→Parquet, EDA (notebook 01) | v0.2.0 |
| M3 Streaming sketches | 5 | CMS, Bloom, DGIM, HLL (02) | v0.3.0 |
| M4 Frequent itemsets | 6 | A-Priori, PCY, FP-Growth (03) | v0.4.0 |
| M5 LSH similar items | 7 | MinHash/LSH vs naive (04) | v0.5.0 |
| M6 Link analysis | 8 | PageRank, topic PR, HITS (05) | v0.6.0 |
| M7 Recommender | 9-10 | ALS, kNN, metrics (06) | v0.7.0 |
| M8 Segmentation + Hadoop | 11 | RFM/K-Means, funnel, Hadoop Streaming (07) | v0.8.0 |
| M9 Experiments & benchmark | 12-13 | chạy đầy đủ trên Kaggle, ablation, benchmark (08) | v0.9.0 |
| M10 Report & demo | 14-15 | báo cáo, slide, demo | v1.0.0 |
| M11 Kiểm độ vững hệ gợi ý | sau v1.0.0 | mở rộng lưới (10) và test theo seed (11), ADR-0006/0007 | v1.1.0 |
| M12 Thành phần ALS của bản trộn | sau v1.1.0 | notebook 12 + test theo seed, ADR-0008 | v1.2.0 |
| M13 Bản trộn 32/40 vs ứng viên rank 16 | sau v1.2.0 | test 3 seed, ADR-0009 (kiểm độ vững) | v1.2.1 |
| M14 Luật chọn R1, cửa sổ kiểm lùi | sau v1.2.1 | notebook 15, ADR-0010 | v1.2.2 |
| M15 Cửa sổ kiểm lùi thứ hai, R0 vs R1 | sau v1.2.2 | notebook 15 + test notebook 11, ADR-0011 | v1.3.0 |
| M16 Test không chệch tháng 12/2019 | sau v1.3.0 | notebook 11 + dữ liệu tháng 12, ADR-0012 | v1.3.1 |
| M17 Dashboard demo + gợi ý theo người dùng | sau v1.3.1 | notebook 17, ADR-0013, `tools/build_dashboard.py` | v1.4.0 |

> Quy ước tag: `v0.N.0` đánh dấu *code-complete + kiểm thử* của milestone; kết quả Kaggle thật được ghi nhận qua các issue
> "Run on Kaggle" và PR `results/...`. `v1.0.0` chỉ gắn sau khi M9 hoàn tất và báo cáo xong.

## Tạo tag và release
Cách nhanh nhất: tab **Actions → release-tags → Run workflow** (dùng `GITHUB_TOKEN` của repo, chạy `tools/create_tags.sh`).
Tag `v0.N.0` trỏ vào commit squash-merge của PR milestone tương ứng. `tools/create_tags.sh` tạo toàn bộ tag đã có (v0.1.0 … v0.9.0 là pre-release; v1.x là release chính thức, `--latest`)
(nội dung trong `docs/release_notes/`) bằng thông tin đăng nhập của bạn; chạy lại an toàn (bỏ qua tag đã tồn tại). Khi hoàn tất milestone mới, thêm
một dòng `[vX.Y.Z]=<sha>` và file ghi chú rồi chạy lại.

## Label
`task`, `bug`, `experiment`, `docs`, `kaggle-run`, `blocked`, và nhãn kỹ thuật: `streaming`, `itemsets`, `lsh`, `graph`, `recsys`, `clustering`, `hadoop`, `infra`.

## Cam kết lịch sử trung thực
Lịch sử git phản ánh đúng thời điểm làm việc thật. Không backdate commit; ngày đến hạn của milestone là kế hoạch, có thể chỉnh trong
*Issues → Milestones*.
