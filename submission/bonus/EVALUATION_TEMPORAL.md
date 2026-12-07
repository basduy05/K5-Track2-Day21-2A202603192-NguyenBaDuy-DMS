# Bonus B — Temporal Auto-QC (`ext_temporal.py`): Thiết Kế & Báo Cáo Thực Nghiệm

> **Người phụ trách:** Nguyễn Bá Duy (Thành viên A — Nhóm `g01`)  
> **Module:** `submission/bonus/ext_temporal.py` (chỉ đọc, triển khai `dms_lab.student_extensions.Extension`, tiền tố `X_TEMP_*`)  
> **Bộ test tự động:** `submission/bonus/test_bonus_temporal.py`

---

## 1. Động Lực & Cơ Sở Tài Liệu Kỹ Thuật

Khi gán nhãn chuỗi video DMS ở 30 fps (480 frame/clip), người gán rất dễ gặp các lỗi thời gian tinh vi mà mắt thường khó phát hiện: nhảy nhãn 1–2 frame do trượt keyframe, quên quy tắc đặt `event=false` tại `end + 1`, nhầm ranh giới ngưỡng 15 vs 16 frame, hoặc đứt sự kiện 1–3 frame.

Thiết kế 4 luật `X_TEMP_*` dựa trực tiếp trên các tài liệu bình duyệt sau:
1. **Caffier, P. P., Erdmann, U., & Ullsperger, P. (2003).** *Experimental evaluation of eye-blink parameters as a drowsiness measure.* European Journal of Applied Physiology, 89(3–4), 319–325. DOI: `10.1007/s00421-003-0807-5`. *(Chứng minh chớp mắt tự nhiên kéo dài 100–400 ms ≈ 3–12 frame @ 30 fps; nhắm mắt > 500 ms ≈ ≥ 16 frame là dấu hiệu buồn ngủ → cơ sở để `X_TEMP_FLICKER` chỉ bắt nhiễu 1 frame cho `eye`, tránh báo nhầm chớp mắt tự nhiên.)*
2. **Dinges, D. F., & Grace, R. C. (1998).** *PERCLOS: A Valid Psychophysiological Measure of Alertness As Assessed by Psychomotor Vigilance.* FHWA-MCRT-98-006. *(Cơ sở ngưỡng che mí ≥ 80%.)*
3. **Northcutt, C. G., Jiang, L., & Chuang, I. L. (2021).** *Confident Learning: Estimating Uncertainty in Dataset Labels.* JAIR, 70, 1373–1411. *(Nguyên lý kiểm toán nhãn chỉ đọc — phát cờ có bằng chứng cho Reviewer, tuyệt đối không tự sửa nhãn.)*
4. **Euro NCAP (2023–2026).** *Assessment Protocol — Safe Driving: Driver State Monitoring (DSM), SD-201 & SD-202.* *(Phân biệt hành vi nhất thời vs kéo dài và kiểm soát sai số biên thời gian.)*

---

## 2. Tóm Tắt 4 Luật `X_TEMP_*` (Chỉ Đọc, Độ Phức Tạp $O(N \cdot F)$)

| Mã luật | Mức độ | Mục tiêu phát hiện | Chống False Positive |
|---|---|---|---|
| `X_TEMP_FLICKER` | `review` | Nén RLE bắt mẫu `A → B → A` (ngữ cảnh 2 bên ≥ 3f) | `head/gaze/mouth` bắt 1–2f; riêng `eye` **chỉ bắt 1f** để không báo nhầm chớp mắt |
| `X_TEMP_NEAR_THRESHOLD` | `review` | Chuỗi bằng chứng nằm sát ngưỡng `[thresh - 1, thresh]` (15–16f cho `eyes_closed`; 29–30f cho `yawn`/`phone`) tính bằng số học hữu tỉ `min_frames()` | Loại trừ chuỗi chạm frame `0` hoặc `last_frame` (`partial_event` hợp lệ) |
| `X_TEMP_EVENT_SPLIT` | `review` | 2 chuỗi `event=true` cùng loại cách nhau 1–3f | Chỉ bắt khoảng hở vi mô $\le 3$ frame |
| `X_TEMP_STATE_EVENT_DRIFT` | `review` | Lệch biên `d_start` / `d_end` trong phạm vi ±3f giữa chuỗi `event=true` và chuỗi bằng chứng state | Bắt trực diện lỗi quên quy tắc `end + 1` (`d_end = -1`) |

---

## 3. Lệnh Chạy Lại (Reproducibility)

```powershell
# 1. Chạy bộ unit test (valid + seeded invalid)
python -m pytest submission/bonus/test_bonus_temporal.py -q

# 2. Chạy extension trên dữ liệu before & after của nhóm g01
python -m dms_lab.student_extensions.run --module submission.bonus.ext_temporal --input work/before --out submission/bonus/eval/temporal_before
python -m dms_lab.student_extensions.run --module submission.bonus.ext_temporal --input work/after --out submission/bonus/eval/temporal_after
```

---

## 4. Kết Quả Thực Nghiệm & Đối Chứng

### 4.1 Bộ Test Tổng Hợp (Valid & Seeded-Error — `test_bonus_temporal.py`)
Chạy `pytest`: **7/7 PASS (0.10 s)**.

| Kịch bản kiểm thử | Loại ca | Kỳ vọng | Kết quả | Phân loại |
|---|---|---|---|---|
| Chớp mắt tự nhiên 4f + `eyes_closed` chuẩn 20f | Valid (Anti-FP) | 0 flag | 0 flag | **TN** |
| `partial_event` 15f chạm frame 0 | Valid (Anti-FP) | 0 `NEAR_THRESHOLD` | 0 flag | **TN** |
| Nhảy `head` 1f + `mouth=yawn` 2f | Seeded Error | 2 `X_TEMP_FLICKER` | 2 flags | **TP (2/2)** |
| `eye=closed` dài 15f và 16f | Seeded Boundary | 2 `X_TEMP_NEAR_THRESHOLD` | 2 flags | **TP (2/2)** |
| 2 sự kiện `eyes_closed` cách nhau 2f | Seeded Error | 1 `X_TEMP_EVENT_SPLIT` | 1 flag | **TP (1/1)** |
| Quên `end+1` (`d_end = -1`) | Seeded Error | 1 `X_TEMP_STATE_EVENT_DRIFT` | 1 flag | **TP (1/1)** |

- **Tổng hợp tập tổng hợp:** TP = 6, FP = 0, FN = 0 → **Precision = 100%, Recall = 100%, F1 = 100%**.

### 4.2 Thực Nghiệm Trên Dữ Liệu Thật Nhóm `g01` (`g01-c1`: `before` → `after`)

| Flag `X_TEMP_*` (bản `before`) | Khoảng frame | Quan sát ở `before` | Đánh giá Reviewer | Trạng thái ở `after` |
|---|---|---|---|---|
| `X_TEMP_STATE_EVENT_DRIFT` | `16..35` | `event=[16..35]` vs `evidence=[18..33]` (`d_start=-2, d_end=+2`) | **TP** (lệch biên thật) | **Đã sửa (biến mất)** |
| `X_TEMP_STATE_EVENT_DRIFT` | `190..198` | `event=[190..198]` vs `evidence=[193..198]` (`d_start=-3, d_end=+0`) | **TP** (lệch biên thật) | **Đã sửa (biến mất)** |
| `X_TEMP_STATE_EVENT_DRIFT` | `277..296` | `event=[277..296]` vs `evidence=[278..293]` (`d_start=-1, d_end=+3`) | **TP** (lệch biên thật) | **Đã sửa (biến mất)** |
| `X_TEMP_NEAR_THRESHOLD` | `331..359` | `mouth=yawn` 29f nhưng `yawn_event=['true']` | **TP** (thiếu 1f, frame 360 miệng đóng) | Đã đổi `yawn_event=['false']` |
| `X_TEMP_NEAR_THRESHOLD` | `18..33` | `eye=closed` đúng 16f (`eyes_closed_event=['true']`) | **Review notice / FP** (nhãn đúng ngưỡng) | Giữ đúng (`review` biên) |
| `X_TEMP_NEAR_THRESHOLD` | `278..293` | `eye=closed` đúng 16f (`eyes_closed_event=['true']`) | **Review notice / FP** (nhãn đúng ngưỡng) | Giữ đúng (`review` biên) |

- **Tổng kết trên toàn bộ dữ liệu gộp nhóm `g01` (3 clip, 1.440 frames):**
  - `work/before`: **9 flags** (6 trên `c1` + 1 trên `c2` `phone` 29f + 2 trên `c3` `yawn` 30f và `eyes_closed` 15f).
  - `work/after`: **6 flags** — toàn bộ **3/3 lỗi lệch biên `X_TEMP_STATE_EVENT_DRIFT`** trên `c1` đã biến mất (`3 → 0`), lỗi `yawn` 29f trên `c1` đã sửa từ `true → false`; 6 flag còn lại đều là cờ nhắc kiểm biên sát ngưỡng (15f/16f/29f/30f) mà nhãn đã khớp thực tế.
  - Tổng lỗi nền của cả nhóm giảm từ **33 flags (`23 error`)** xuống **7 flags (`0 error`, `7 review` hợp lệ)**.

---

## 5. Phân Tích False Positive / False Negative & Giới Hạn

- **Phân tích False Positive (FP):** 2 cờ `X_TEMP_NEAR_THRESHOLD` ở `18..33` và `278..293` phát sinh vì luật cố tình gắn cờ cả các chuỗi đạt đúng ngưỡng `thresh` (16f) nhằm nhắc Reviewer kiểm tra kỹ biên `end+1`. Trong thực tế vận hành, nếu muốn tăng Precision cho riêng chế độ báo lỗi, có thể tách cấu hình chỉ cảnh báo khi `length == thresh - 1` mà `event == "true"`, hoặc `length == thresh` mà `event == "false"`.
- **Phân tích False Negative (FN):**
  - Nếu một lỗi lệch biên lớn hơn `MAX_DRIFT_FRAMES = 3` (ví dụ lệch 5 frame), `X_TEMP_STATE_EVENT_DRIFT` sẽ không báo (nhưng luật nền `EVENT_STATE_CONFLICT` đã bắt).
  - Nếu một nhãn bị gán sai nhưng **nhất quán về mặt thời gian** (ví dụ cả `eye=open` lẫn `eyes_closed_event=false` đều sai so với hình ảnh thật), công cụ chỉ đọc CSV sẽ không phát hiện được — cần kết hợp Reviewer và đo đồng thuận độc lập `-r2`.
- **Giới hạn FPS:** Tham số `MAX_SPLIT_GAP = 3` và `FLICKER_MAX_LEN` đang tối ưu cho CFR 30 fps; khi triển khai ở 15 fps hoặc 60 fps cần quy đổi sang đơn vị mili-giây.
