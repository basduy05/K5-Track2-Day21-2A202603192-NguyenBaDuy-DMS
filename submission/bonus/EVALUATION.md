# Đánh giá hai bonus được thành viên cung cấp

Hai module là checker chỉ đọc theo `dms_lab/student_extensions/protocol.py`. Bản này giữ thuật toán và test do Hùng/Duy cung cấp; chỉ bổ sung harness đánh giá các toy fixtures công khai, không sinh media hoặc group gold.

| Phạm vi | Geometry | Temporal |
|---|---:|---:|
| Unit tests được cung cấp | 9 | 7 |
| Số ca trong harness seeded | 11 | 6 |
| TP / FP / FN ở `(rule_id, field)` theo ca | 6 / 0 / 0 | 6 / 0 / 0 |
| Precision / Recall / F1 trên toy fixtures | 1 / 1 / 1 | 1 / 1 / 1 |
| Ca âm không phát cờ | 6 | 2 |
| Flag dữ liệu nhóm before → after | 0 → 0 | 9 → 6 |

Chạy `python -m submission.bonus.evaluate_seeded` để tạo `eval/seeded_metrics.json`, trong đó có expected/predicted từng ca. Harness dùng các helper và ca lỗi từ test thành viên đã cung cấp. Đây không phải precision/recall trên nhãn nhóm. Không có gold hoặc tập TP/FP/FN đã phân xử đầy đủ cho nhóm: các chỉ số thực địa là **not_evaluated**. Đặc biệt 0 flag Geometry không được viết thành 0 false positive, và 6 flag Temporal không tự động là 6 lỗi.

Tài liệu kỹ thuật trực tiếp đã đối chiếu: `STUDENT_LAB.md` mục 4.2, 4.3, 8; `dms_lab/student_extensions/protocol.py`; `dms_lab/timeutil.py`; hai tệp test và mã nguồn checker được cung cấp. Ngưỡng 16/30 frame là hợp đồng của lab, không được diễn giải thành chẩn đoán lâm sàng.

Giới hạn: các toy cases do người viết chọn nên chưa đo được độ bao phủ lỗi thực tế; Geometry chỉ nhìn điểm có tọa độ, còn Temporal chỉ nhìn nhãn CSV. Nhãn sai nhưng nhất quán với nhau có thể không phát cờ. Reviewer vẫn cần ảnh/video và biên bản phân xử. Chi tiết từng module ở `EVALUATION_GEOMETRY.md` và `EVALUATION_TEMPORAL.md`.
