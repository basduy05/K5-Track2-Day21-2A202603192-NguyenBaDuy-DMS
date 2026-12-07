# Kế Hoạch Triển Khai Nhóm 4 Người — Day 21: DMS Annotation & Quality Lab

> **Lưu ý:** File này là kế hoạch nội bộ cho 4 thành viên theo dõi & tick checklist. **Không commit file này vào thư mục `submission/`** khi nộp bài.
> **Mục tiêu:** 100/100 điểm chính + tối đa 20/20 điểm Bonus (**Bonus A: Geometry Auto-QC** + **Bonus B: Temporal Auto-QC**). Hạn nộp: **23:59 (UTC+7)**.

---

## 1. Bản Đồ Auto Tools Trong Lab

| Tầng | Công cụ | Vai trò | Lưu ý an toàn |
|---|---|---|---|
| **Tầng 1 — CLI `dms_lab` (có sẵn)** | `preflight`, `prepare`, `create-tasks`, `export`, `normalize`, `check` (24 luật nền), `compare`, `qc` | Pipeline chuẩn hóa, kiểm lỗi nền, đo đồng thuận overlap, sinh phiếu QC & quyết định Release/Hold/Rework | Dry-run mặc định; không sửa export gốc |
| **Tầng 2 — AI Pre-label local (có sẵn)** | `scripts/prelabel_mediapipe.py` | MediaPipe FaceMesh cục bộ (478 → 50 điểm) dành cho demo real-media; nhóm không phụ thuộc để tránh rủi ro cài đặt | Chạy local, không gửi ảnh ra ngoài |
| **Tầng 3 — Auto-QC Bonus (nhóm tự code)** | `dms_lab/student_extensions/protocol.py` + `run.py` | **Bonus A (Geometry `X_GEOM_*`)** + **Bonus B (Temporal `X_TEMP_*`)** kèm pytest valid/invalid & đo Precision/Recall | Chỉ đọc `work/*.csv`, tuyệt đối không tự sửa nhãn |

---

## 2. Phân Vai 4 Thành Viên (A, B, C, D)

| Mã | Thành viên | Pha 1 — Gán nhãn (0:20–1:20) | Pha 2 — QC, Bonus & Nộp bài (1:20–4:00) | Sản phẩm bàn giao |
|---|---|---|---|---|
| **A** | **Nguyễn Bá Duy** *(Nhóm trưởng)* | Annotator `c1` (video state + 4 ảnh landmark: 3 tổng hợp + 1 LaPa quay nghiêng) | **Dev Bonus B (Temporal)** + **Release Manager** (gom `submission/`, push, tag `day21-submission`, nộp LMS) | 2 ZIP `c1` (before/after), `ext_temporal.py` + tests + eval, tag GitHub |
| **B** | **Hoàng Nhật Anh** | Annotator `c2` (video state + 4 ảnh landmark: 3 tổng hợp + 1 LaPa bị che) | **Data Engineer / QC Ops**: sanitize PII trong ZIP, chạy `normalize`/`check`/`compare`/`qc`, điền `qc_input_*.yaml` & `qc_form.csv` | 2 ZIP `c2`, `normalized/`, `qc/before`, `qc/after`, `agreement.json`, `qc_summary.json`, `qc_form.csv` |
| **C** | **Phạm Mạnh Hùng** | Annotator `c3` (video state + 4 ảnh landmark: 3 tổng hợp + 1 LaPa biểu cảm mạnh) | **Dev Bonus A (Geometry)** + **Technical Writer** (`submission/report.md`, `submission/README.md`) | 2 ZIP `c3`, `ext_geometry.py` + tests + eval, `report.md`, `README.md` |
| **D** | **Nguyễn Đức Cường** | **Annotator độc lập (`-r2`)**: video `c1` + 3 ảnh tổng hợp `c1` (**không xem bài A — Duy**) | **Reviewer / Adjudicator**: duyệt `report.html`, lập `qc/review_log.csv` (≥ 5 flag), phân xử A–D trên `c1`, nghiệm thu FP/FN của Bonus A & B | 2 ZIP `c1-r2` (`exports/overlap/`), `qc/review_log.csv`, biên bản phân xử A–D |

---

## 3. Checklist Theo Từng Mốc Thời Gian

### Mốc 0 — Trước giờ G (Cả 4 máy)
- [ ] **A (Nguyễn Bá Duy)** fork repo thành `K5-<Lop>-Track2-DAY21-<TenNhom>-DMS` (public), thêm quyền push cho Hoàng Nhật Anh (B), Phạm Mạnh Hùng (C), Nguyễn Đức Cường (D).
- [ ] Cả 4 clone fork, set `git config user.name` & `git config user.email` (dùng email GitHub `noreply`).
- [ ] Cả 4 chạy CVAT Community v2.75.0 local (`http://localhost:8080`), tạo PAT có quyền ghi, điền `.env`.
- [ ] Cả 4 giải nén `day21-gXX-package.zip` tại gốc repo, kiểm tra `data/README_day21-gXX.md` (`driver_id` & tọa độ tâm mặt ảnh LaPa).
- [ ] Cả 4 chạy và xác nhận `0 FAIL`, `[PASS] CVAT auth`:
  ```powershell
  python -m dms_lab prepare --manifest data/manifests/clips.csv --out data/prepared --seed 21
  python -m dms_lab preflight --config config/lab.yaml --cvat on
  ```

### Mốc 1 (0:00 – 0:20) — Tạo Task & Luyện Tay E1–E4
- [ ] Chạy dry-run trước rồi mới `--apply`:
  - **A (Nguyễn Bá Duy)**: `python -m dms_lab create-tasks --clips c1 --apply`
  - **B (Hoàng Nhật Anh)**: `python -m dms_lab create-tasks --clips c2 --apply`
  - **C (Phạm Mạnh Hùng)**: `python -m dms_lab create-tasks --clips c3 --apply`
  - **D (Nguyễn Đức Cường)**: `python -m dms_lab create-tasks --clips c1 --replica 2 --apply`
- [ ] Thử nhanh E1–E4 (`STUDENT_LAB.md` §5.1): 1 cụm skeleton đúng ID, Group box + 7 cụm, đặt `outside`/`occluded` + `visibility_reason`, đặt event `true`/`false` ở `end+1`.

### Mốc 2 (0:20 – 1:20) — Gán Nhãn Lần 1 Song Song
- [ ] **Video (`face_state`):** 1 track duy nhất (`role=driver`, đúng `driver_id`); trái/phải **theo ảnh**; `closed` + `open/half` → `eye=unknown` + `review_reason=asymmetric` + bật `can_review`.
- [ ] **Event (30 fps):** `eyes_closed` ≥ 16 frame (15 frame = `false`), `yawn` ≥ 30 frame, `phone` ≥ 30 frame; đặt `false` ở `end + 1`; mặt ra khỏi khung → bật `Outside`.
- [ ] **Landmark (50 điểm, 7 cụm + box `face` chung 1 group):** không xóa điểm, không đặt `(0,0)`; khuất còn ước lượng → `occluded`, mất căn cứ/ngoài ảnh → `outside` + `visibility_reason`.
- [ ] **Ảnh thật LaPa:** Nguyễn Bá Duy (c1), Hoàng Nhật Anh (c2), Phạm Mạnh Hùng (c3) gán đúng mặt có tâm gần điểm chỉ định trong `data/README_day21-gXX.md`.

### Mốc 3 (1:20 – 1:45) — Export Lần 1 (`before`) & Gom Bài
- [ ] **A, B, C** xuất trên máy mình:
  ```powershell
  python -m dms_lab export --out exports/before
  python -m dms_lab normalize --input exports/before --out work/before
  python -m dms_lab check --input work/before --out reports/before
  ```
- [ ] **A, B, C** gửi 6 ZIP `before` cho **B** qua kênh riêng.
- [ ] **D** xuất bản độc lập: `python -m dms_lab export --replica 2 --out exports/overlap`.
- [ ] **B** xóa email/tên thật trong `<owner>`/`<assignee>` của `annotations.xml` trong 6 ZIP `before`, rồi chạy:
  ```powershell
  python -m dms_lab normalize --input exports/before --out work/before
  python -m dms_lab check --input work/before --out reports/before
  ```

### Mốc 4 (1:45 – 2:25) — Review, Sửa Lỗi & Export Lần 2 (`after`)
- [ ] **D** mở `reports/before/report.html`, tạo `qc/review_log.csv`:
  ```powershell
  New-Item -ItemType Directory -Force -Path 'qc' | Out-Null
  Copy-Item -LiteralPath 'reports/before/issues.csv' -Destination 'qc/review_log.csv'
  ```
- [ ] **D** ghi quyết định (`confirmed` / `false_positive` / `unresolved`), `decision`, `evidence_ref` cho ≥ 5 flag khác nhau và chuyển danh sách cần sửa cho A, B, C.
- [ ] **A, B, C** sửa trên CVAT → Save → `python -m dms_lab export --out exports/after` → gửi 6 ZIP mới cho **B**.
- [ ] **B** sanitize 6 ZIP `after`, chạy:
  ```powershell
  python -m dms_lab normalize --input exports/after --out work/after
  python -m dms_lab check --input work/after --out reports/after
  ```
- [ ] **D** cập nhật các dòng đã sửa thành `fixed` trong `qc/review_log.csv`.

### Mốc 5 (2:25 – 2:50) — Overlap, Phân Xử & Quyết Định QC
- [ ] **B** sanitize 2 ZIP `exports/overlap/` của D, chạy:
  ```powershell
  python -m dms_lab normalize --input exports/overlap --out work/overlap
  python -m dms_lab compare --ref work/after --pred work/overlap --intersect --out qc/agreement.json
  ```
- [ ] **D + A** phân xử bất đồng trên `c1`.
- [ ] **B** điền `qc/qc_input_before.yaml` và `qc/qc_input_after.yaml` (tách riêng 3 tầng: `A_state_frames`, `A_landmark_points`, `B_events`), chạy:
  ```powershell
  python -m dms_lab qc --input qc/qc_input_after.yaml --before qc/qc_input_before.yaml --out qc/qc_summary.json
  python -m dms_lab qc --form-template qc/qc_form.csv
  ```
- [ ] **D + B** hoàn thiện `qc/qc_form.csv`.

### Mốc 6 (2:50 – 3:35) — Bonus A (Geometry) & Bonus B (Temporal)
- [ ] **C (Phạm Mạnh Hùng)** triển khai `submission/bonus/ext_geometry.py` (`X_GEOM_CROSSING`, `X_GEOM_INNER_OUTSIDE_OUTER`, `X_GEOM_OPEN_CHAIN_ORDER`) — chuẩn hóa theo IOD/kích thước cụm, không báo nhầm mắt nhắm/môi khép.
- [ ] **A (Nguyễn Bá Duy)** triển khai `submission/bonus/ext_temporal.py` (`X_TEMP_FLICKER`, `X_TEMP_NEAR_THRESHOLD`, `X_TEMP_EVENT_SPLIT`, `X_TEMP_STATE_EVENT_DRIFT`) — không báo nhầm chớp mắt 3–6 frame.
- [ ] Viết `submission/bonus/test_bonus.py` (valid + invalid seeded cases), chạy `python -m pytest submission/bonus/test_bonus.py -q`.
- [ ] Chạy cả 2 extension trên `work/before` và `work/after`:
  ```powershell
  python -m dms_lab.student_extensions.run --module submission.bonus.ext_geometry --input work/after --out submission/bonus/eval/geom_after
  python -m dms_lab.student_extensions.run --module submission.bonus.ext_temporal --input work/after --out submission/bonus/eval/temp_after
  ```
- [ ] **D** kiểm tra thủ công flag `X_*` để ghi bảng **TP/FP/FN, Precision, Recall, F1** và phân tích FP/FN trong `submission/bonus/EVALUATION.md`.

### Mốc 7 (3:35 – 4:00) — Báo Cáo, Gom `submission/` & Nộp Tag
- [ ] **C (Phạm Mạnh Hùng)** viết `submission/README.md` (lệnh tái lập, phiên bản, bảng đóng góp 4 người: Nguyễn Bá Duy / Hoàng Nhật Anh / Phạm Mạnh Hùng / Nguyễn Đức Cường) và `submission/report.md` (1–2 trang).
- [ ] **A (Nguyễn Bá Duy)** gom bài theo `SUBMISSION.md`:
  ```powershell
  New-Item -ItemType Directory -Force -Path 'submission/manifest','submission/exports','submission/normalized','submission/qc' | Out-Null
  Copy-Item -LiteralPath 'data/manifests/clips.csv','data/manifests/frame_map.csv' -Destination 'submission/manifest'
  Copy-Item -LiteralPath 'exports/before','exports/after','exports/overlap' -Destination 'submission/exports' -Recurse -Force
  Copy-Item -Path 'work/after/*' -Destination 'submission/normalized' -Force
  Copy-Item -LiteralPath 'reports/before','reports/after' -Destination 'submission/qc' -Recurse -Force
  Copy-Item -LiteralPath 'qc/review_log.csv','qc/agreement.json','qc/qc_form.csv','qc/qc_summary.json' -Destination 'submission/qc'
  ```
- [ ] **A** chạy kiểm định trước khi commit:
  ```powershell
  python -m dms_lab preflight --cvat off
  python -m pytest -q
  python -m dms_lab demo rehearse --mode offline
  git add -- submission
  git diff --cached --name-only
  ```
- [ ] **A** commit, push, gắn tag và kiểm tra trên GitHub:
  ```powershell
  git commit -m "Day 21 submission"
  git push
  git tag day21-submission
  git push origin day21-submission
  ```
- [ ] Nộp link fork public lên LMS trước **23:59 (UTC+7)**.
