# Báo cáo và tài liệu bảo vệ

Bản xuất để nộp và đọc offline. Bản gốc chỉnh sửa được nằm trên claude.ai (link bên dưới); mọi số trong các file này lấy từ
`results/*.json` (xem `docs/RESULTS.md`).

| File | Nội dung | Nguồn | Bản |
|---|---|---|---|
| `BaoCao_KhaiPhaHanhViTMDT.pdf`, `.docx` | Báo cáo đồ án (21 trang) | [Docs](https://claude.ai/artifact/EABZE4qYmyL8fbfANfiYaV) | rev 85, xuất 16/12/2026 (đến v1.4.0: có demo ở mục 8–10) |
| `Slides_KhaiPhaHanhViTMDT.pdf` | Slide trình bày (15 slide) | [Slides](https://claude.ai/artifact/LY8tyzWzN4srLQbkRTtWu6) | xuất 14/12/2026 — **cần xuất lại**: bản trên claude.ai đã sửa ghi chú slide 9 và thêm link demo ở slide cuối |
| `HoSoBaoVe_DoAn.pdf`, `.docx` | Hồ sơ bảo vệ: kịch bản demo, câu hỏi dự kiến, giải thích code, checklist | [Docs](https://claude.ai/artifact/21wLaM4jB5kTCmGqqFPBBw) | rev 13, xuất 15/12/2026 (có mục demo gợi ý theo user) |

Dashboard demo không chép vào đây: bản duy nhất là [`docs/demo/index.html`](../docs/demo/index.html), dựng lại từ
`results/*.json` bằng `python tools/build_dashboard.py` (CI kiểm tra đồng bộ).

Khi báo cáo, slide hay hồ sơ đổi: xuất lại từ claude.ai, ghi đè file cùng tên ở đây và sửa cột "Bản".
