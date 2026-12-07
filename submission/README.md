# Day 21 — DMS Annotation & Quality Lab · Bài Nộp Nhóm `g01`

## Phiên bản môi trường & công cụ
- **CVAT:** Community `2.74.1` (local Docker)
- **Toolkit:** `dms_lab 1.1.0`
- **Guideline & Schema:** `dms-lab-v1.1` (`bai3-v1+lab-v1.1`, 50 landmark IDs / 7 skeletons)
- **Python:** `3.14.4` (`.venv`), `pytest 9.2.0`

## Lệnh chạy lại toàn bộ kết quả (Reproducibility)

Chạy từ thư mục gốc repo (sau khi kích hoạt `.venv`):

```powershell
# 1. Kiểm tra môi trường & test nền
python -m dms_lab preflight --cvat off
python -m pytest -q
python -m dms_lab demo rehearse --mode offline

# 2. Chuẩn hóa & kiểm tra trước/sau sửa trên 14 ZIP đã làm sạch PII
python -m dms_lab normalize --input submission/exports/before --out work/before
python -m dms_lab check --input work/before --out reports/before

python -m dms_lab normalize --input submission/exports/after --out work/after
python -m dms_lab check --input work/after --out reports/after

# 3. Đo đồng thuận độc lập trên phần giao (c1 vs c1-r2)
python -m dms_lab normalize --input submission/exports/overlap --out work/overlap
python -m dms_lab compare --ref work/after --pred work/overlap --intersect --out qc/agreement.json

# 4. Quyết định QC phân tầng trước/sau
python -m dms_lab qc --input qc/qc_input_after.yaml --before qc/qc_input_before.yaml --out qc/qc_summary.json

# 5. Chạy Bonus A (Geometry) & Bonus B (Temporal) + unit tests (16/16 PASS)
python -m pytest submission/bonus/ -q
python -m dms_lab.student_extensions.run --module submission.bonus.ext_geometry --input work/before --out submission/bonus/eval/geom_before
python -m dms_lab.student_extensions.run --module submission.bonus.ext_geometry --input work/after --out submission/bonus/eval/geom_after
python -m dms_lab.student_extensions.run --module submission.bonus.ext_temporal --input work/before --out submission/bonus/eval/temporal_before
python -m dms_lab.student_extensions.run --module submission.bonus.ext_temporal --input work/after --out submission/bonus/eval/temporal_after
```

## Bảng đóng góp thành viên (Nhóm `g01`)

| Thành viên | Vai trò | Đóng góp |
|---|---|---|
| **A — Nguyễn Bá Duy** | Nhóm trưởng, Annotator `c1`, Dev Bonus B, Release | Thiết lập CVAT/môi trường, gán và sửa sạch `g01-c1` (video + 4 ảnh gồm LaPa, giảm từ 17 → 0 error), phát triển & thực nghiệm Bonus B (`ext_temporal.py`, 7/7 pytest), viết script lọc PII ZIP, gom `submission/`, kiểm định và gắn tag `day21-submission`. |
| **B — Hoàng Nhật Anh** | Annotator `c2`, Data Engineer / QC Ops | Gán và sửa sạch `g01-c2` (video + 4 ảnh gồm LaPa, giảm từ 2 → 0 error), kiểm tra và chuẩn hóa luồng export trước/sau, hỗ trợ tính mẫu số QC 3 tầng. |
| **C — Phạm Mạnh Hùng** | Annotator `c3`, Dev Bonus A, Technical Writer | Gán và sửa sạch `g01-c3` (video + 4 ảnh gồm LaPa, giảm từ 4 → 0 error), phát triển & thực nghiệm Bonus A (`ext_geometry.py`, 9/9 pytest), tổng hợp nội dung ca khó & hạn chế trong `submission/report.md`. |
| **D — Nguyễn Đức Cường** | Annotator độc lập `c1-r2`, Reviewer / Adjudicator | Gán độc lập overlap `g01-c1-r2` (video + 3 ảnh tổng hợp, đạt Event F1 = 1,0 và Landmark NME = 0,0046), duyệt toàn bộ 33 flag trong `qc/review_log.csv`, phân xử bất đồng A–D trên `c1` và hoàn thiện `qc/qc_form.csv`. |
