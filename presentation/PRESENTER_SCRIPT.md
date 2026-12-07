# Script Thuyết Trình Chi Tiết (12 Slides) — Day 21: Kiến Trúc, Bối Cảnh & Lợi Ích Auto-QC (Nhóm g01)

> **Tổng thời lượng dự kiến:** 9–10 phút thuyết trình + 3 phút Q&A.  
> **File slide đi kèm:** [`presentation/day21_dms_autoqc_slides.html`](./day21_dms_autoqc_slides.html) (nền sáng, font Manrope tiếng Việt, mở bằng Chrome/Edge, bấm `F11` toàn màn hình, dùng `←` / `→` để chuyển slide).

---

### Slide 1 — Trang Tiêu Đề (0:00 – 0:40 | 40 giây)
**Lời thoại:**
> "Kính chào thầy/cô và các bạn. Mình là **Nguyễn Bá Duy**, đại diện cho **Nhóm g01** gồm 4 thành viên: mình (phụ trách clip `c1`, phát triển Bonus B Temporal Auto-QC và Release), **Hoàng Nhật Anh** (clip `c2` và Data Engineer/QC), **Phạm Mạnh Hùng** (clip `c3`, phát triển Bonus A Geometry và báo cáo), và **Nguyễn Đức Cường** (gán độc lập overlap `c1-r2` và Reviewer/Adjudicator).
>
> Hôm nay mình xin trình bày chi tiết về **bối cảnh vấn đề, kiến trúc công nghệ, cơ sở khoa học và lợi ích thực tiễn** của hệ thống Auto-QC chuỗi thời gian cho bài lab giám sát tài xế DMS."

*(Cue: Nhấn `→` sang Slide 2)*

---

### Slide 2 — Bối Cảnh Chi Tiết Của Vấn Đề (0:40 – 1:50 | 70 giây)
**Lời thoại:**
> "Để hiểu vì sao nhóm phải xây dựng công cụ kiểm toán tự động, chúng ta nhìn vào bối cảnh thực tế ở cả cấp độ công nghiệp lẫn bài lab hôm nay:
>
> - Thứ nhất, ở tầm công nghiệp, bộ chuẩn **Euro NCAP 2023–2026** yêu cầu hệ thống giám sát tài xế trực tiếp (Direct DMS) phát hiện kịp thời xao nhãng trên 1 giây, sử dụng điện thoại và buồn ngủ/microsleep — nơi sai lệch vài phần giây đồng nghĩa với rủi ro tính mạng.
> - Thứ hai, ngay trong phạm vi bài lab Day 21, một nhóm 4 người phải gán **1.440 frame video** ở 30 fps với hơn 10 thuộc tính thay đổi liên tục theo keyframe, 3 sự kiện thời gian và **600 điểm mốc khuôn mặt** (gồm 3 ảnh người thật từ bộ LaPa).
> - Khi gán tay trên CVAT ở cường độ cao, 4 'điểm mù' kinh điển gần như chắc chắn xảy ra: trượt keyframe tạo nhiễu 1–2 frame, quên quy tắc `end + 1`, nhầm lẫn giữa chớp mắt tự nhiên và `eyes_closed`, và đứt sự kiện 1–3 frame.
> - Nghiên cứu nổi tiếng của **Sambasivan và cộng sự tại ACM CHI 2021** cho thấy **92%** dự án AI rủi ro cao vướng vào 'thác lỗi dữ liệu' (*Data Cascades*) chính từ những sai sót nhỏ như vậy."

*(Cue: Nhấn `→` sang Slide 3)*

---

### Slide 3 — Minh Họa Động (Interactive Simulator — 30 FPS) (1:50 – 3:05 | 75 giây)
**Lời thoại & Thao tác trực tiếp trên slide:**
> "Mình xin minh họa trực tiếp trên timeline 30 fps đang quét động ở đây — thầy/cô có thể thấy con trỏ xanh đang mô phỏng quá trình duyệt từng frame của `ext_temporal.py`:
>
> 1. *(Đang ở nút 1 — Chớp mắt tự nhiên 4f):* Khi tài xế chớp mắt 4 frame (~133 ms), `eye=closed` nhưng `event=false`. Dựa trên sinh lý học chớp mắt của Caffier 2003, công cụ nhận diện đây là chớp mắt tự nhiên và **không phát bất kỳ cảnh báo giả nào**.
> 2. *(Click nút 2 — Lỗi Flicker 1f):* Giả sử người gán vô tình chạm phím đổi `head=left` đúng 1 frame (ô đỏ nhấp nháy). Thuật toán Run-Length Encoding lập tức tóm gọn mẫu `A → B → A` và báo `X_TEMP_FLICKER`.
> 3. *(Click nút 3 — Quên `end+1`):* Đây là lỗi phổ biến nhất trên CVAT: mắt nhắm từ frame 3 đến 19, nhưng người gán đặt `event=false` ngay tại frame 19 thay vì frame 20. Tool phát hiện ngay độ lệch `d_end = -1` (`X_TEMP_STATE_EVENT_DRIFT`).
> 4. *(Click nút 4 — Đứt sự kiện):* Khi thiếu keyframe tạo ra khoảng hở 2 frame ở giữa sự kiện, `X_TEMP_EVENT_SPLIT` lập tức khoanh vùng đúng frame 11–12."

*(Cue: Nhấn `→` sang Slide 4)*

---

### Slide 4 — Thác Lỗi Dữ Liệu vs Kiểm Toán Human-in-the-Loop (3:05 – 4:00 | 55 giây)
**Lời thoại:**
> "Sơ đồ động này đối chiếu 2 kịch bản:
> - Ở nhánh màu đỏ phía trên, nếu không có Auto-QC, 1 lỗi nhỏ trên CVAT lọt thẳng vào dataset, làm mô hình học sai ranh giới giữa chớp mắt và buồn ngủ, dẫn đến báo động giả hoặc bỏ sót microsleep ngoài thực tế.
> - Ở nhánh màu xanh phía dưới, kế thừa nguyên lý *Confident Learning* của **Northcutt, Jiang & Chuang (JAIR 2021)**, hệ thống của chúng ta vận hành theo triết lý **Zero Auto-Mutate** — chỉ đọc file export gốc, phát cờ có mã băm SHA-1 và bằng chứng, để Reviewer kiểm chứng và sửa trực tiếp trên CVAT trước khi bước qua cổng Release."

*(Cue: Nhấn `→` sang Slide 5)*

---

### Slide 5 — Kiến Trúc Tổng Thể 4 Tầng (4:00 – 4:55 | 55 giây)
**Lời thoại:**
> "Về kiến trúc phần mềm, hệ thống được tổ chức thành 4 tầng tách biệt rõ trách nhiệm:
> - **Tầng 1 (CVAT Adapter):** kết nối CVAT local qua REST API, hỗ trợ cả PAT lẫn đăng nhập `CVAT_USER/PASSWORD`, xuất ZIP *annotations-only*.
> - **Tầng 2 (Fail-Closed Normalizer):** dùng `defusedxml` và số học hữu tỉ `Fraction`. Nếu thiếu ánh xạ frame hay quyền dữ liệu, pipeline dừng an toàn (fail-closed) thay vì đoán bừa.
> - **Tầng 3 (Read-Only QC & Plugin Protocol):** 24 luật nền kết hợp giao diện `@runtime_checkable Protocol` cho phép nạp động Bonus A và Bonus B với tiền tố `X_*` mà không đụng vào mã lõi.
> - **Tầng 4 (QC Gate):** sinh báo cáo HTML chống XSS, đo đồng thuận độc lập `-r2` và ra quyết định Release/Hold/Rework."

*(Cue: Nhấn `→` sang Slide 6)*

---

### Slide 6 — Technology Stack & Bảo Đảm An Toàn (4:55 – 5:40 | 45 giây)
**Lời thoại:**
> "Mỗi công nghệ trong stack đều giải quyết một rủi ro kỹ thuật cụ thể: `defusedxml` chống tấn công XXE khi gom XML từ nhiều máy; `fractions.Fraction` loại bỏ hoàn toàn sai số dấu phẩy động IEEE-754 tại ranh giới 15 vs 16 frame; `hashlib.sha1` tạo ID lỗi tất định để theo dõi vòng đời `before → after`; `html.escape` chống XSS trên báo cáo; và `pytest` đảm bảo không hồi quy."

*(Cue: Nhấn `→` sang Slide 7)*

---

### Slide 7 — Cơ Sở Khoa Học Từ Các Bài Báo Uy Tín (5:40 – 6:35 | 55 giây)
**Lời thoại:**
> "Toàn bộ tham số trong công cụ đều dựa trên chứng cứ khoa học đã bình duyệt:
> - **Dinges & Grace (FHWA 1998)** đặt nền móng cho ngưỡng che mí ≥ 80% (PERCLOS P80).
> - **Caffier, Erdmann & Ullsperger (EJAP 2003)** chứng minh chớp mắt tự nhiên nằm trong 100–400 ms (3–12f), tách bạch với nhắm mắt buồn ngủ > 500 ms (≥ 16f).
> - **Soukupová & Čech (CVWW 2016)** chuẩn hóa EAR 6 điểm trên cửa sổ thời gian; **Euro NCAP (2023–2026)** phân định rạch ròi sự kiện nhất thời vs kéo dài.
> - **Wu & Ji (IJCV 2019)** củng cố việc chuẩn hóa landmark theo khoảng cách 2 khóe mắt ngoài (IOD) cho Bonus A; còn **Cohen (1960)** và **Krippendorff (2011)** là cơ sở thống kê cho bước đo đồng thuận độc lập A–D."

*(Cue: Nhấn `→` sang Slide 8)*

---

### Slide 8 — Deep Dive 4 Luật Bonus B (`ext_temporal.py`) (6:35 – 7:25 | 50 giây)
**Lời thoại:**
> "Tóm tắt 4 luật mình viết trong `ext_temporal.py` với độ phức tạp tuyến tính $O(N \cdot F)$: `X_TEMP_FLICKER` bắt nhiễu 1–2 frame (riêng mắt chỉ bắt 1 frame để chống FP chớp mắt), `X_TEMP_NEAR_THRESHOLD` rà vùng biên 15–16f và 29–30f (bỏ qua `partial_event` chạm biên), `X_TEMP_EVENT_SPLIT` bắt khoảng hở 1–3f do thiếu keyframe, và `X_TEMP_STATE_EVENT_DRIFT` bắt trực diện lỗi quên `end + 1`."

*(Cue: Nhấn `→` sang Slide 9)*

---

### Slide 9 — Biểu Đồ Phân Vùng Thời Lượng (30 FPS) (7:25 – 7:55 | 30 giây)
**Lời thoại:**
> "Biểu đồ Chart.js này tóm gọn 3 vùng thời lượng: đỏ là vùng nhiễu 1–2f bị chặn, xanh lá là vùng chớp mắt tự nhiên 3–6f được cho qua với 0 cảnh báo giả, và vàng/xanh dương là các ngưỡng sự kiện 15/16f và 30f được kiểm toán sát sao."

*(Cue: Nhấn `→` sang Slide 10)*

---

### Slide 10 — Lợi Ích Khi Sử Dụng Bộ Auto-QC Tools (7:55 – 8:45 | 50 giây)
**Lời thoại:**
> "Vậy nhóm nhận được **4 lợi ích trực tiếp** nào khi dùng bộ Auto-QC thay vì chỉ kiểm tra bằng mắt?
> 1. **Giảm mạnh tải nhận thức cho Reviewer:** nhảy thẳng tới đúng `clip + frame` nghi vấn thay vì tua mù 1.440 frame.
> 2. **Khách quan tuyệt đối:** chấm dứt tranh cãi cảm tính ở biên 15 vs 16 frame và lỗi `end+1`.
> 3. **Chặn đứng Data Cascade:** tạo lưới lọc đa tầng (schema + hình học + thời gian) trước khi chốt tập dữ liệu.
> 4. **Minh bạch và tái lập 100%:** có số liệu `before → after` rõ ràng để bảo vệ quyết định Release trước giảng viên."

*(Cue: Nhấn `→` sang Slide 11)*

---

### Slide 11 — Kiểm Chứng Thực Nghiệm & Giới Hạn (8:45 – 9:25 | 40 giây)
**Lời thoại:**
> "Hiện tại toàn bộ **78/78 test nền**, **7/7 unit test Bonus B** (0 False Positive trên chớp mắt 4f và `partial_event`), **preflight CVAT local 0 FAIL** và **offline rehearsal** đều đã PASS. Nhóm cũng thẳng thắn ghi nhận 2 giới hạn: tool không tự đo accuracy so với pixel gốc (cần Reviewer), và ngưỡng khoảng hở theo frame cần quy đổi sang mili-giây nếu mở rộng sang camera 60 fps."

*(Cue: Nhấn `→` sang Slide 12)*

---

### Slide 12 — Tài Liệu Tham Khảo & Q&A (9:25 – 9:45 | 20 giây)
**Lời thoại:**
> "Trên đây là 9 tài liệu khoa học và chuẩn quốc tế đã được nhóm trích dẫn chính xác. Cảm ơn thầy/cô và các bạn đã lắng nghe, nhóm g01 xin sẵn sàng trả lời câu hỏi ạ!"
