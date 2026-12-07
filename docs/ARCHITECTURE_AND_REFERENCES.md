# Kiến Trúc Hệ Thống, Công Nghệ & Cơ Sở Khoa Học — Day 21 DMS Auto-QC Toolkit

> **Nhóm thực hiện (g01):** Nguyễn Bá Duy (A — Nhóm trưởng & Dev Bonus B), Hoàng Nhật Anh (B — Data Engineer/QC), Phạm Mạnh Hùng (C — Dev Bonus A & Writer), Nguyễn Đức Cường (D — Reviewer/Adjudicator).  
> **Phạm vi tài liệu:** Phân tích chi tiết kiến trúc và công nghệ của bộ công cụ `dms_lab` kết hợp module mở rộng **Bonus B (`submission/bonus/ext_temporal.py`)** và đối chiếu cơ sở khoa học từ các công trình bình duyệt uy tín.

---

## 1. Động Lực Khoa Học: Tại Sao Cần Auto-QC Trong DMS?

Trong các hệ thống an toàn cao như **Driver Monitoring System (DMS)**, lỗi nhãn ở tập dữ liệu huấn luyện gây ra hiệu ứng lan truyền nghiêm trọng xuống toàn bộ vòng đời mô hình:

- **Data Cascades (Sambasivan et al., CHI 2021):** Nghiên cứu thực địa của Google Research trên 53 chuyên gia AI trong các lĩnh vực rủi ro cao cho thấy **92%** dự án gặp ít nhất một "thác lỗi dữ liệu" (*data cascade*) — những sai sót nhỏ ở khâu gán nhãn hoặc quy ước dữ liệu tích tụ thành nợ kỹ thuật và sụp đổ khi triển khai thực tế [1].
- **Kiểm toán nhãn có hệ thống (Northcutt et al., JAIR 2021):** Khung lý thuyết *Confident Learning* chứng minh rằng phát hiện và xếp hạng lỗi nhãn (label auditing) phải được tách biệt khỏi quá trình tự ý sửa nhãn, đặt con người vào vòng kiểm duyệt (*human-in-the-loop*) để bảo toàn tính khách quan của ground truth [2].
- **Chuẩn đánh giá công nghiệp (Euro NCAP DSM 2023–2026):** Bộ giao thức đánh giá Driver State Monitoring (SD-201, SD-202) phân tách chặt chẽ giữa **trạng thái nhất thời** (*transient states*: xao nhãng ngắn/dài, dùng điện thoại) và **trạng thái kéo dài** (*non-transient states*: buồn ngủ, microsleep, ngủ gật, mất phản ứng), đồng thời kiểm định sai số thời gian tính đến từng phần giây giữa thời điểm phát sinh hành vi ($T_{\text{gaze}}$) và thời điểm cảnh báo ($T_{\text{FSS}}$) [3].

---

## 2. Kiến Trúc Tổng Thể Hệ Thống (4-Layer Fail-Closed Pipeline)

Hệ thống `dms_lab` + `TemporalAutoQCExtension` được thiết kế theo **kiến trúc đường ống 4 tầng chỉ đọc và đóng kín khi gặp lỗi (Fail-Closed Read-Only Pipeline)**:

```mermaid
flowchart TB
    subgraph L1["Tầng 1: Thu thập & Tương tác CVAT (Adapter Layer)"]
        CVAT["CVAT Community 2.75.x<br/>REST API (PAT hoặc Basic Auth)"]
        EXP["Annotations-Only ZIP<br/>(CVAT for Video/Images 1.1 XML)"]
        CVAT -->|dms_lab export| EXP
    end

    subgraph L2["Tầng 2: Chuẩn hóa Fail-Closed (Normalization Layer)"]
        XML["defusedxml Parser<br/>(Chống XXE / Entity Bomb)"]
        RATIONAL["Exact Rational Arithmetic<br/>(fractions.Fraction, CFR 30/1)"]
        CSV["Normalized Tables<br/>states.csv | events.csv | landmarks.csv | faces.csv | unknown.csv"]
        EXP --> XML --> RATIONAL --> CSV
    end

    subgraph L3["Tầng 3: Kiểm toán Tự động Chỉ Đọc (Read-Only QC Layer)"]
        BASE["Base QC Checker<br/>24 luật nền (blocker / error / review)"]
        PROTO["Extension Protocol<br/>(@runtime_checkable Protocol, prefix X_*)"]
        B_TEMP["Bonus B: TemporalAutoQCExtension<br/>4 luật X_TEMP_* (O(N*F))"]
        B_GEOM["Bonus A: GeometryAutoQCExtension<br/>3 luật X_GEOM_* (IOD-normalized)"]
        CSV --> BASE
        CSV --> PROTO --> B_TEMP & B_GEOM
    end

    subgraph L4["Tầng 4: Quản trị Chất lượng & Quyết định (Governance Layer)"]
        REP["Deterministic Reports<br/>issues.csv (SHA-1 ID) | summary.json | report.html (XSS-escaped)"]
        IRR["Inter-Rater Reliability<br/>compare --intersect (A vs D overlap -r2)"]
        GATE["Stratified QC Gate<br/>Mẫu số tách 3 tầng -> Release / Hold / Rework"]
        BASE & B_TEMP & B_GEOM --> REP --> GATE
        CSV --> IRR --> GATE
    end
```

### Nguyên tắc kiến trúc cốt lõi
1. **Bất biến dữ liệu gốc (Immutable Raw Exports):** Mọi bước `normalize`, `check`, `student_extensions.run` tuyệt đối không sửa file ZIP gốc và không tự động sửa nhãn — mọi cờ (`Issue`) chỉ là *đề nghị kiểm tra* cho Reviewer [2].
2. **Fail-Closed:** Nếu mất ánh xạ frame (`BAD_FRAME_MAP`), thiếu quyền dữ liệu (`NO_PERMISSION`), hoặc thiếu export (`EXPORT_COVERAGE`), pipeline lập tức phát `blocker` và dừng với exit code `2` thay vì nội suy đoán bừa.
3. **Plugin Architecture dựa trên Structural Subtyping (`typing.Protocol`):** `dms_lab/student_extensions/protocol.py` định nghĩa giao diện `@runtime_checkable class Extension(Protocol)` cho phép nạp động bất kỳ bộ kiểm tra nào qua `importlib.import_module` và kiểm soát nghiêm ngặt tiền tố `X_*` để không xung đột với 24 luật nền.

---

## 3. Chi Tiết Công Nghệ Sử Dụng (Technology Stack)

| Thành phần | Công nghệ / Thư viện | Lý do kỹ thuật & Bảo mật |
|---|---|---|
| **Ngôn ngữ & Runtime** | Python 3.10+ (kiểm thử trên 3.11 / 3.14) | Hỗ trợ `dataclass`, `typing.Protocol`, `fractions.Fraction`, hệ sinh thái CV/QC chuẩn |
| **Giao tiếp CVAT** | `requests.Session` + CVAT REST API v2.75.x | Hỗ trợ cả **Personal Access Token (`Bearer`)** lẫn **Local Username/Password (`CVAT_USER`/`CVAT_PASSWORD`)** qua `.env` (không cần PAT khi không được cấp quyền tạo key) |
| **Phân tích XML an toàn** | `defusedxml` | Ngăn chặn lỗ hổng XML External Entity (XXE) và Billion Laughs khi đọc `annotations.xml` từ bên ngoài |
| **Số học thời gian chính xác** | `fractions.Fraction` + so sánh số nguyên (`dms_lab/timeutil.py`) | Loại bỏ hoàn toàn sai số dấu phẩy động IEEE-754 khi kiểm tra ngưỡng `> 0.5 s` (`n * fps_den * 2 > fps_num` → 15 frame = 0.5 s là `False`, 16 frame là `True`) |
| **Định danh lỗi ổn định** | `hashlib.sha1` (`dms_lab/report.py`) | Tạo `issue_id` tất định từ `(rule_id, clip_id, face_uid, frame_start, frame_end, point_id, field)` giúp đối chiếu `before → after` và theo dõi `review_log.csv` |
| **Báo cáo an toàn** | `html.escape` + JSON/CSV chuẩn | Chống XSS khi hiển thị dữ liệu nhãn lên `report.html`; báo cáo không nhúng ảnh, không lộ token |
| **Kiểm thử tự động** | `pytest` (78 test nền + 7 test Bonus B) | Đảm bảo không hồi quy (*regression-free*) trên cả ca hợp lệ (anti-FP) và ca gieo lỗi (seeded TP) |

---

## 4. Kiến Trúc Thuật Toán Bonus B — `TemporalAutoQCExtension`

Module [`submission/bonus/ext_temporal.py`](../submission/bonus/ext_temporal.py) hoạt động trên chuỗi thời gian đã sắp xếp theo `task_frame` cho từng cặp `(clip_id, driver_id)` với độ phức tạp tuyến tính $O(N \cdot F)$ ($N$: số frame, $F$: số trường trạng thái).

### 4.1 Cơ sở sinh lý học mắt & ngưỡng thời gian
- **Định nghĩa mắt nhắm (`eye=closed` ≥ 80%):** Kế thừa chuẩn **PERCLOS (P80)** do **Dinges & Grace (1998)** [4] chứng thực bằng bài kiểm tra phản xạ tâm vận động (PVT) của FHWA/NHTSA.
- **Tách biệt chớp mắt tự nhiên vs buồn ngủ:** Nghiên cứu thực nghiệm trên 60 người trưởng thành của **Caffier, Erdmann & Ullsperger (2003)** [5] chỉ ra thời lượng chớp mắt tự phát bình thường nằm trong khoảng **100–400 ms** (~3–12 frame ở 30 fps), trong khi các pha nhắm mắt kéo dài (**> 500 ms**, tương ứng **≥ 16 frame ở 30 fps**) là dấu hiệu đặc trưng của buồn ngủ (*drowsiness/microsleep*).
- **Ánh xạ hình học 6 điểm mắt (EAR):** **Soukupová & Čech (2016)** [6] định nghĩa Eye Aspect Ratio (EAR) trên cửa sổ thời gian ngắn, củng cố nguyên lý rằng phân tích trạng thái mắt phải dựa trên **chuỗi liên tiếp theo thời gian** thay vì từng frame đơn lẻ.

### 4.2 Chi tiết 4 luật kiểm tra `X_TEMP_*`

| Mã luật | Mức độ | Cơ chế phát hiện | Thiết kế chống False Positive (FP) |
|---|---|---|---|
| **`X_TEMP_FLICKER`** | `review` | Nén chuỗi theo Run-Length Encoding (RLE) thành các đoạn `(val, start, end)`. Bắt mẫu `A → B → A` khi 2 đoạn `A` kề bên đủ dài ($\ge 3$ frame) còn đoạn nhiễu `B` quá ngắn. | Với `head`, `gaze`, `mouth`: bắt nhiễu 1–2 frame. Riêng với **`eye`**: **chỉ bắt nhiễu 1 frame**, không báo nhầm chớp mắt tự nhiên 2–6 frame (dựa trên Caffier et al. 2003 [5]). Bỏ qua `unknown`/`occluded`/`outside`. |
| **`X_TEMP_NEAR_THRESHOLD`** | `review` | Dùng `min_frames(rule, fps_num, fps_den)` bằng số học hữu tỉ chính xác để tìm mọi chuỗi bằng chứng có độ dài nằm trong vùng biên `[thresh - 1, thresh]` (15–16 frame cho `eyes_closed`; 29–30 frame cho `yawn`/`phone`). | Loại trừ các chuỗi chạm biên clip (`frame 0` hoặc `last_frame`) vì đó là `partial_event` hợp lệ theo guideline v1.1. |
| **`X_TEMP_EVENT_SPLIT`** | `review` | Tìm 2 chuỗi `*_event == "true"` cùng loại liên tiếp cách nhau chỉ **1–3 frame** (`false`, `unknown` hoặc `outside`) — dấu hiệu điển hình của lỗi đặt thiếu keyframe hoặc bị đứt nội suy trên CVAT. | Chỉ báo khoảng hở vi mô $\le 3$ frame; không báo khi 2 sự kiện độc lập cách xa nhau. |
| **`X_TEMP_STATE_EVENT_DRIFT`** | `review` | Đối chiếu từng chuỗi `event == "true"` `[es, ee]` với chuỗi bằng chứng state `[vs, ve]` chồng lấn duy nhất. Báo khi độ lệch biên `|es - vs|` hoặc `|ee - ve|` nằm trong `1..3` frame. | Bắt trực diện lỗi phổ biến nhất khi gán trên CVAT: đặt `false` ở `end` thay vì **`end + 1`** (`d_end = -1`), tách bạch với lỗi `EVENT_STATE_CONFLICT` diện rộng của checker nền. |

---

## 5. Đo Đồng Thuận & Quản Trị QC Phân Tầng

- **Đo đồng thuận độc lập (Inter-Rater Reliability):** Thành viên D gán độc lập bản `c1-r2` mà không xem bản của A, sau đó chạy `dms_lab compare --intersect`. Phương pháp dựa trên nền tảng thống kê đồng thuận có hiệu chỉnh ngẫu nhiên của **Cohen (1960)** [7] (Cohen's $\kappa$ cho nhãn định danh 2 người gán) và **Krippendorff (2011)** [8] (Krippendorff's $\alpha$ tổng quát cho dữ liệu thiếu/đa thang đo).
- **Chuẩn hóa kích thước mặt (liên kết Bonus A — Geometry):** Với 50 điểm landmark khuôn mặt, **Wu & Ji (2019)** [9] chỉ ra sai số vị trí và cấu trúc phải được chuẩn hóa theo **khoảng cách hai khóe mắt ngoài (Inter-Ocular Distance — IOD)** thay vì dùng ngưỡng pixel cố định, vì kích thước mặt thay đổi mạnh theo góc quay và ảnh thật (như bộ LaPa).
- **Mẫu số phân tầng riêng biệt:** Quyết định **Release / Hold / Rework** tính tỉ lệ lỗi xác nhận riêng cho từng tầng (`A_state_frames`, `A_landmark_points`, `B_events`) — tuyệt đối không cộng gộp mẫu số giữa các tầng khác bản chất.

---

## 6. Tài Liệu Tham Khảo (Trích Dẫn Đã Xác Thực)

1. **Sambasivan, N., Kapania, S., Highfill, H., Akrong, D., Paritosh, P. K., & Aroyo, L. M. (2021).** *"Everyone wants to do the model work, not the data work": Data Cascades in High-Stakes AI.* In Proceedings of the 2021 CHI Conference on Human Factors in Computing Systems (CHI '21), ACM.
2. **Northcutt, C. G., Jiang, L., & Chuang, I. L. (2021).** *Confident Learning: Estimating Uncertainty in Dataset Labels.* Journal of Artificial Intelligence Research (JAIR), 70, 1373–1411. (arXiv:1911.00068).
3. **Euro NCAP (2023–2026).** *Assessment Protocol — Safe Driving: Driver State Monitoring (DSM), Technical Guidelines SD-201 & SD-202.* European New Car Assessment Programme. https://www.euroncap.com/safe-driving/
4. **Dinges, D. F., & Grace, R. C. (1998).** *PERCLOS: A Valid Psychophysiological Measure of Alertness As Assessed by Psychomotor Vigilance.* Federal Highway Administration (FHWA), Office of Motor Carriers TechBrief, Publication No. FHWA-MCRT-98-006.
5. **Caffier, P. P., Erdmann, U., & Ullsperger, P. (2003).** *Experimental evaluation of eye-blink parameters as a drowsiness measure.* European Journal of Applied Physiology, 89(3–4), 319–325. DOI: `10.1007/s00421-003-0807-5`.
6. **Soukupová, T., & Čech, J. (2016).** *Real-Time Eye Blink Detection using Facial Landmarks.* 21st Computer Vision Winter Workshop (CVWW), Rimske Toplice, Slovenia, February 2016.
7. **Cohen, J. (1960).** *A Coefficient of Agreement for Nominal Scales.* Educational and Psychological Measurement, 20(1), 37–46.
8. **Krippendorff, K. (2011).** *Computing Krippendorff's Alpha-Reliability.* Annenberg School for Communication, University of Pennsylvania.
9. **Wu, Y., & Ji, Q. (2019).** *Facial Landmark Detection: A Literature Survey.* International Journal of Computer Vision (IJCV), 127(2), 115–142. DOI: `10.1007/s11263-018-1097-z` (arXiv:1805.05563).
