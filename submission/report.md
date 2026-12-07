# Báo cáo Day 21 — Gán nhãn DMS và Kiểm tra chất lượng (Nhóm `g01`)

> **Thành viên nhóm `g01`:** A — Nguyễn Bá Duy (Nhóm trưởng, `c1`, Bonus B, Release), B — Hoàng Nhật Anh (`c2`, Data Engineer/QC), C — Phạm Mạnh Hùng (`c3`, Bonus A, Writer), D — Nguyễn Đức Cường (Overlap độc lập `c1-r2`, Reviewer/Adjudicator).

---

## 1. Phạm vi dữ liệu & quyền sử dụng

- **Gói đề nhóm:** `day21-g01` (`driver_id=drv-g01`), gồm 3 clip tổng hợp 16 giây ở CFR 30 fps (`g01-c1`, `g01-c2`, `g01-c3`, tổng **1.440 frame state**) và 12 ảnh landmark (9 ảnh tổng hợp + 3 ảnh mặt người thật từ dataset công khai **LaPa**: `g01-c1r`, `g01-c2r`, `g01-c3r`, tổng **600 điểm mốc**).
- **Quyền & bảo mật:** Ảnh thật LaPa chỉ dùng cục bộ cho mục đích giảng dạy phi thương mại theo `data/ATTRIBUTION.md`. Ảnh, video, gói đề, `.env` không được commit. Toàn bộ 14 ZIP trong `submission/exports/` là bản `annotations-only` đã lọc sạch `<username>` và `<email>` trong `<owner>`/`<assignee>` bằng `scripts/sanitize_zips.py` trước khi chạy `normalize`/`check`/`compare`.

---

## 2. Kết quả kiểm tra tự động Trước / Sau (`before` → `after`)

| Phạm vi | Lần 1 (`before`) | Lần 2 (`after`) | Lỗi đã sửa & Flag còn lại |
|---|---:|---:|---|
| `g01-c1` (A — Duy) | 21 flags (`17 error`, `4 review`) | **3 flags (`0 error`, `3 review`)** | Sửa sạch `MISSING_DRIVER`, 2 `EYE_AGGREGATE_MISMATCH`, 7 `EVENT_STATE_CONFLICT`, 3 `EVENT_DURATION` (8f/9f/29f), `EVENT_UNKNOWN`, 2 `UNKNOWN_NO_REASON`, 4 `BAD_GROUP`, bổ sung đủ 200/200 điểm + 4/4 box `face`. Còn 1 `EVENT_DURATION` (`review`, chạm biên cuối `468..479`) và 2 `VISIBILITY_MIN` (`review`, ảnh LaPa quay nghiêng `c1r`). |
| `g01-c2` (B — Nhật Anh) | 8 flags (`2 error`, `6 review`) | **4 flags (`0 error`, `4 review`)** | Sửa sạch `BAD_GROUP`, `MISSING_POINT_ID` (`mattrai` ảnh `c2r`), `EVENT_UNKNOWN` và `UNKNOWN_NO_REASON` (frame 55–79). Còn 4 `VISIBILITY_MIN` (`review`) trên ảnh LaPa bị kính râm che (`c2r`). |
| `g01-c3` (C — Hùng) | 4 flags (`4 error`, `0 review`) | **0 flags (`0 error`, `0 review`)** | Sửa sạch 4 lỗi `BAD_GROUP` trên 4 ảnh landmark (`group 0` → gộp đủ box `face` + 7 cụm kể cả cụm `outside` vào cùng `group_id`); video 480 frame sạch 0 flag từ lần 1. |
| **Tổng hợp cả nhóm** | **33 flags (`0 blocker`, `23 error`, `10 review`)** | **7 flags (`0 blocker`, `0 error`, `7 review`)** | **Giảm 100% lỗi (`23 → 0 error`)**, đủ 1.440 frames, 600/600 điểm landmark, 12/12 box `face`, 0 thiếu export. |

---

## 3. Phân tích các ca khó (Hard Cases)

1. **Khẩu trang & kính râm trên ảnh tổng hợp (`g01-c3`):**
   - Frame đeo khẩu trang (`g01-c3_f00095.png`): sống mũi dưới (`p12`–`p13`) còn căn cứ ước lượng nên gán `occluded` (`visibility_reason=mask`), còn 2 cụm môi (`moingoai`, `moitrong`) mất căn cứ nên giữ đủ điểm ở `outside` + `visibility_reason=mask` và vẫn gộp chung `group_id` với box `face`.
   - Frame đeo kính râm đen (`g01-c3`): 2 cụm mắt (`mattrai`, `matphai`) giữ đủ 16 điểm ở `outside` + `visibility_reason=sunglasses` (không xóa điểm, không đặt `(0,0)`).
2. **Ảnh mặt người thật LaPa (`c1r`, `c2r`, `c3r`):**
   - `g01-c1r_lapa_3955689260_0.jpg` (quay nghiêng mạnh, tâm `(336, 348)`): `longmayphai` và `matphai` bị khuất hẳn do góc nghiêng nên 0 điểm `visible` → phát sinh 2 cờ `VISIBILITY_MIN` (`review`), đã đối chiếu ảnh gốc và xác nhận hợp lệ.
   - `g01-c2r_lapa_9241149237_0.jpg` (bị che bởi kính râm, tâm `(262, 302)`): 4 cụm mắt/lông mày có 0 điểm `visible` → 4 cờ `VISIBILITY_MIN` (`review`), đã xác nhận hợp lệ.
   - `g01-c3r_lapa_3499930831_0.jpg` (há miệng/biểu cảm mạnh, tâm `(343, 394)`): gán đúng thứ tự viền môi ngoài (`30–41`) và môi trong (`42–49`), sạch 0 flag.
3. **Biên sự kiện & chạm biên clip (`g01-c1`):**
   - Đoạn `mouth=yawn` ở `331..359` dài đúng 29 frame (`< 30` frame ngưỡng 1 giây); kiểm tra trực tiếp frame 360 thấy miệng đã đóng nên đổi `yawn_event=false` (không gán nhầm positive).
   - Đoạn `eye=closed` ở `468..479` (12 frame) chạm biên cuối clip (`partial_end=1`): giữ `eyes_closed_event=true` kèm `review_reason=partial_event` + `can_review=true` để normalizer ghi `pending` đúng §4.2.

---

## 4. Đo đồng thuận độc lập (`overlap`) & Phân xử bất đồng (`qc/agreement.json`)

Thành viên D (Đức Cường) gán độc lập `g01-c1-r2` (video + 3 ảnh tổng hợp) không xem bản của A (Bá Duy). Kết quả `compare --ref work/after --pred work/overlap --intersect`:

| Hạng mục (`c1` vs `c1-r2`) | Chỉ số đo được | Nhận xét & Phân xử bất đồng |
|---|---|---|
| **Sự kiện (`events`)** | **TP = 2, FP = 0, FN = 0, F1 = 1,000** (`tIoU = 1,0`, `start_err = 0`, `end_err = 0`) | Hai người gán khớp tuyệt đối từng frame cho cả 2 sự kiện `eyes_closed` (`18..33` và `278..293`) và cùng ghi nhận 1 `pending` (`468..479`). |
| **Landmark (150 điểm, 3 ảnh)** | **0/150 lỗi**, **NME = 0,0046** (0,46% IOD), `visible→visible: 150` | Độ đồng thuận hình học cực cao, 100% điểm nằm trong dung sai ±5 px. |
| **State (`head`, `gaze`, `*_event`)** | `head` **100%**, `gaze` **100%** (462 observable), `eyes_closed_event` **100% ($\kappa = 1,0$)** | Thống nhất tuyệt đối về hướng đầu, hướng nhìn và sự kiện. |
| **State (`eye_left`, `eye_right`, `eye`)** | `eye_right` **98,96% ($\kappa = 0,964$)**; `eye_left` **92,50% ($\kappa = 0,794$)**; `eye` **92,37% ($\kappa = 0,779$)** | Bất đồng tập trung ở **31 frame** ranh giới `half` vs `open` (độ che mí ~20%) và 5 frame `half` vs `closed` (~80%). Phân xử: giữ chuẩn 20%/80% trong bản `after` của A. |
| **State (`mouth`)** | **93,96% ($\kappa = 0,765$)** | Bất đồng duy nhất ở **29 frame (`331..359`)**: A gán `yawn` (`yawn_event=false` do 29f < 30f), D gán `other_open`. Cả 2 đồng thuận 100% ở `yawn_event=false`. |

---

## 5. Quyết định QC phân tầng Trước / Sau (`qc/qc_summary.json`)

Mẫu số được tách riêng cho từng tầng (không cộng gộp):

| Tầng QC | Mẫu số (`n`) | Lỗi xác nhận `before` | Tỉ lệ `before` | Lỗi xác nhận `after` | Tỉ lệ `after` |
|---|---:|---:|---:|---:|---:|
| `A_state_frames` | 1.440 | 181 | 12,57% | **0** | **0,00%** |
| `A_landmark_points` | 600 | 421 | 70,17% | **0** | **0,00%** |
| `B_events` | 8 → 4 | 3 (`crit=0`) | 37,50% | **0** (`crit=0`) | **0,00%** |

- **Quyết định `before`:** **Rework (batch)** — cả 3 tầng đều vượt ngưỡng 10%.
- **Quyết định `after`:** **Release** — mọi tầng ≤ 5% (0,00%), `permission_ok=true`, `reference_ok=true`, `review_complete=true`, đã hoàn tất `qc/review_log.csv` (33 dòng có bằng chứng) và `qc/qc_form.csv` (54 dòng). *(Lưu ý: quyết định chỉ áp dụng trên tập mẫu đã kiểm, không phải tuyên bố đạt chuẩn Euro NCAP.)*

---

## 6. Tóm tắt 2 Bonus Auto-QC Chỉ Đọc (`submission/bonus/`)

1. **Bonus A — Geometry Auto-QC (`ext_geometry.py`, C — Phạm Mạnh Hùng):**
   - 3 luật chỉ đọc `X_GEOM_CROSSING`, `X_GEOM_INNER_OUTSIDE_OUTER`, `X_GEOM_OPEN_CHAIN_ORDER`, chuẩn hóa theo IOD (`p14`–`p26`) / kích thước cụm, không dùng ngưỡng pixel cố định.
   - Unit test `test_bonus_geometry.py`: **9/9 PASS** (gồm T06 mắt nhắm/môi khép không báo nhầm, T07 đảo ID, T08 môi trong ra ngoài môi ngoài, scale 0.25×–3.0×, xoay 25°).
   - Chạy trên toàn bộ dữ liệu nhóm g01 (`work/before` & `work/after`, 12 ảnh / 600 điểm): **0 false positive**.
2. **Bonus B — Temporal Auto-QC (`ext_temporal.py`, A — Nguyễn Bá Duy):**
   - 4 luật chỉ đọc `X_TEMP_FLICKER`, `X_TEMP_NEAR_THRESHOLD`, `X_TEMP_EVENT_SPLIT`, `X_TEMP_STATE_EVENT_DRIFT` ($O(N \cdot F)$, dùng số học hữu tỉ `min_frames()`, dựa trên Caffier et al. 2003 & Dinges & Grace 1998).
   - Unit test `test_bonus_temporal.py`: **7/7 PASS** (Precision = 100%, Recall = 100% trên tập tổng hợp; 0 FP trên chớp mắt 4f và `partial_event`).
   - Chạy trên toàn bộ dữ liệu nhóm g01: `work/before` phát **9 flags** (bắt sạch **3/3 lỗi lệch biên `X_TEMP_STATE_EVENT_DRIFT`** + **1 lỗi `yawn` 29f** trên `c1`, kèm 5 cờ kiểm biên sát ngưỡng trên `c1`/`c2`/`c3`) → `work/after` giảm xuống **6 cờ kiểm biên hợp lệ** (0 drift). Chi tiết xem `submission/bonus/EVALUATION_TEMPORAL.md`.

---

## 7. Hạn chế & hướng cải thiện

1. **Dữ liệu tổng hợp chưa đại diện cho cabin thật:** Ánh sáng NIR, lóa kính, chuyển động mờ (motion blur) và góc camera lệch trên xe thật khó hơn nhiều so với 3 clip tổng hợp.
2. **Checker tự động chỉ kiểm tra cấu trúc/hình học/thời gian, không đo accuracy so với gold:** Một nhãn sạch 0 flag vẫn có thể lệch so với thực tế (ví dụ 31 frame bất đồng `half` vs `open` giữa A và D chỉ phát hiện được qua overlap độc lập).
3. **Giới hạn của 2 Bonus:** `ext_geometry.py` phải dùng kích thước cụm dự phòng khi cả 2 mắt bị kính râm che (`outside`); `ext_temporal.py` dùng `MAX_SPLIT_GAP = 3` tối ưu cho 30 fps (cần quy đổi sang mili-giây nếu áp dụng cho camera 15/60 fps).
