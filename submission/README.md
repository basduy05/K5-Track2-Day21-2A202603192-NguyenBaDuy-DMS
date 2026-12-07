# Day 21 — DMS Annotation & Quality Lab, nhóm g01

Bài nộp được gom từ các bản xuất thực tế của bốn thành viên. Có đủ 6 ZIP before, 6 ZIP after và 2 ZIP overlap; đã chạy lại normalize/check, compare, QC phân tầng và hai bonus chỉ đọc. **Quyết định hiện tại: Hold**, do chưa có reference đã phân xử và vẫn còn các mục được ghi trong `qc/manual_observations.csv`. Người dùng chọn giữ nguyên bản c1 đã gửi, ghi rõ phần chưa sửa.

## Kết quả kiểm tra

| Mục | Before | After |
|---|---:|---:|
| State rows | 1.440 | 1.440 |
| Landmark quan sát được / số ID yêu cầu | 587 / 600 | 600 / 600 |
| Face boxes | 8 | 12 |
| Flag nền | 33: 23 error, 10 review | 7 review, 0 error |
| Blocker | 0 | 0 |
| Geometry bonus | 0 flag | 0 flag |
| Temporal bonus | 9 flag | 6 flag |

Zero error của checker nền không có nghĩa nhãn đúng hoàn toàn. Kiểm tra bổ sung phát hiện `driver_id` c1 chưa khớp gói đề, thiếu reason/review flag cho partial event c1 và P30 ở một ảnh c3 bị gán occluded nhưng không có reason. Hai mắt LaPa c2 còn cần nghiệm thu vị trí ước lượng. Không dùng gold và không báo accuracy.

## Phiên bản và dữ liệu

- Python 3.13.0; toolkit `dms_lab 1.1.0`; guideline `dms-lab-v1.1`; 50 ID và 7 skeleton theo schema của repo.
- CVAT Community 2.74.1 đã được kiểm kết nối trong phiên làm bài của B; lần tổng hợp này chạy offline từ ZIP, không xác nhận lại môi trường từng máy thành viên. FFmpeg/ffprobe 6.0 trên PATH khi chạy kiểm tra.
- Ba video tổng hợp CFR 30 fps, mỗi video 480 frame; 12 ảnh landmark, gồm 3 ảnh LaPa. `simulated_gray` của c2 không được gọi là NIR.
- Chỉ commit nhãn, manifest và báo cáo. Ảnh/video, `.env`, owner/assignee và ID triển khai CVAT không nằm trong bản hiện hành của thư mục này. Metadata tài khoản/task/job được bỏ trên bản sao; tọa độ, nhãn, thuộc tính và frame giữ nguyên. Xem `qc/provenance.json`.

## Chạy lại

Chạy từ gốc repo, có dependencies của repo và FFmpeg trên PATH. Các lệnh dưới ghi ra thư mục làm việc riêng, không sửa ZIP nguồn. Manifest được chỉ định rõ để không dùng task ID của một máy CVAT khác.

```powershell
$env:PYTHONUTF8 = '1'
python -m dms_lab preflight --cvat off
python -m pytest -q tests submission/bonus
python -m dms_lab demo rehearse --mode offline

python -m dms_lab normalize --input submission/exports/before --manifest submission/manifest --out work/reproduce/before
python -m dms_lab check --input work/reproduce/before --out work/reproduce/reports/before
python -m dms_lab normalize --input submission/exports/after --manifest submission/manifest --out work/reproduce/after
python -m dms_lab check --input work/reproduce/after --out work/reproduce/reports/after
python -m dms_lab normalize --input submission/exports/overlap --manifest submission/manifest --out work/reproduce/overlap
python -m dms_lab compare --ref work/reproduce/after --pred work/reproduce/overlap --intersect --out work/reproduce/agreement.json
python -m dms_lab qc --input submission/qc/qc_input_after.yaml --before submission/qc/qc_input_before.yaml --out work/reproduce/qc_summary.json

python -m dms_lab.student_extensions.run --module submission.bonus.ext_geometry --input work/reproduce/before --out work/reproduce/geom_before
python -m dms_lab.student_extensions.run --module submission.bonus.ext_geometry --input work/reproduce/after --out work/reproduce/geom_after
python -m dms_lab.student_extensions.run --module submission.bonus.ext_temporal --input work/reproduce/before --out work/reproduce/temporal_before
python -m dms_lab.student_extensions.run --module submission.bonus.ext_temporal --input work/reproduce/after --out work/reproduce/temporal_after
python -m submission.bonus.evaluate_seeded
```

Rehearsal offline chỉ kiểm pipeline fixture tổng hợp, không phải kết quả nghiệm thu dữ liệu nhóm. Các input QC được tính từ phạm vi kiểm tra ghi trong `qc/audit_scope.json`; từng đơn vị và lý do nằm ở `qc/audit_units.csv`. Các tỉ lệ này kiểm tính nhất quán của bản xuất, không đo độ đúng nhãn với hình ảnh.

## Bảng đóng góp

| Thành viên | Đóng góp có đầu ra đối chiếu được |
|---|---|
| A — Nguyễn Bá Duy | Gán và xuất c1 before/after; cung cấp Bonus Temporal và 7 test; chuẩn bị repo và tài liệu kỹ thuật. Hai mục c1 còn lại được giữ nguyên và công khai trong báo cáo. |
| B — Hoàng Nhật Anh | Gán và sửa c2; gom đầu ra, kiểm metadata, normalize/check/compare; hoàn thiện hồ sơ QC và tài liệu tổng hợp với hỗ trợ của coding agent. |
| C — Phạm Mạnh Hùng | Cung cấp c3 before/after, Bonus Geometry và 9 test; soạn bản nháp README/report và gói bàn giao. |
| D — Nguyễn Đức Cường | Cung cấp video c1-r2, 3 ảnh landmark tổng hợp độc lập và 6 dòng review c2. Chưa nhận biên bản phân xử state A–D hoặc nghiệm thu vị trí mắt c2 sau sửa. |

Các dòng kiểm lại do Codex thực hiện được ghi rõ trong cột reviewer. Không gán việc nghiệm thu sau sửa cho Cường khi chỉ có file review trước sửa. Xem `qc/review_received_cuong.csv`, `qc/review_log.csv`, `qc/adjudication.csv` và `bonus/EVALUATION.md`.
