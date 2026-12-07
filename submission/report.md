# Báo cáo Day 21 — nhóm g01

## Phạm vi và nguồn

Nhóm dùng gói `day21-g01`: 3 video tổng hợp 16 giây ở 30 fps, tổng 1.440 frame; 12 ảnh landmark với 600 ID yêu cầu, trong đó 3 ảnh LaPa. Quyền và mapping ghi trong `manifest/`. Chỉ chia sẻ ZIP annotations-only; ảnh/video giữ cục bộ. Metadata owner/assignee và ID triển khai CVAT được bỏ trên bản sao, không sửa nhãn hoặc tọa độ. `qc/provenance.json` ghi nguồn và hash của từng ZIP.

Bản c1 không có `(1)` là before, cặp có `(1)` là after theo thứ tự xuất và quyết định sử dụng của người dùng. c2 after là snapshot 17:58:22 ngày 07/12/2026, đã sửa frame 79. c3 giữ phân loại before/after trong gói Hùng bàn giao. Overlap của Cường gồm c1 và 3 ảnh tổng hợp; không có LaPa trong phần giao.

## Kết quả trước và sau

| Phần việc | Before | After |
|---|---:|---:|
| c1 của Duy | 21 flag | 3 review |
| c2 của Nhật Anh | 8 flag | 4 review |
| c3 của Hùng | 4 flag | 0 flag |
| Tổng | 33: 23 error, 10 review | 7 review, 0 error |

Không có blocker hoặc thiếu export ở bản gộp. Before có 587 điểm và 8 box mặt; after có đủ 600 điểm và 12 box. Group của c2/c3 đã được sửa, các lỗi event ngắn hoặc lệch với state trên c1 không còn ở checker nền. Bản c2 after có `phone_event=false` đủ 25 frame 55–79. Bảy flag còn lại là 6 `VISIBILITY_MIN` và một partial event cuối c1.

Checker không kiểm hết yêu cầu của guideline. Kiểm tra bổ sung xác định ba việc còn lại: (1) `driver_id=g01-c1` thay vì `drv-g01`, ảnh hưởng 480 frame c1; (2) frame 468–479 c1 thiếu `review_reason=partial_event` và `can_review=true`; (3) P30 ở `g01-c3_f00170.png` là occluded nhưng reason=none. Các bản xuất được giữ nguyên theo yêu cầu, không tạo bản after giả bằng sửa XML. Chi tiết ở `qc/manual_observations.csv`.

## Ca khó và review

Đoạn nhắm mắt cuối c1 chỉ có 12 frame nhưng chạm cuối clip. Theo ngoại lệ biên, giữ event=true và đánh pending, không tính positive; cần bổ sung thông tin partial thay vì đổi false chỉ vì dưới 16 frame. Hai complete eyes_closed ở 18–33 và 278–293 đều đủ 16 frame.

LaPa c1 quay nghiêng và đeo kính; hai cụm bên phải được review offline là che khuất hợp lý, không ép visible để đạt số điểm tối thiểu. Hai lông mày LaPa c2 giữ quyết định false_positive của Cường. Cả hai mắt c2 hiện occluded/sunglasses theo yêu cầu trước đó; vị trí ước lượng sau sửa vẫn chưa có nghiệm thu. Trạng thái ngoài ảnh không được dùng thay cho điểm ước lượng chỉ để tránh review; đồng thời không đoán vị trí khi không có căn cứ.

`qc/review_log.csv` có 14 dòng: 7 fixed bằng đối chiếu cấu trúc/thuộc tính, 4 false_positive, 1 confirmed và 2 unresolved. Review gốc của Cường được giữ riêng. Người kiểm lại bằng coding agent được ghi rõ, không coi đó là chữ ký của Cường. Nhiều flag cùng nguyên nhân không được đếm thành nhiều lỗi gốc.

## Đồng thuận và phân xử

Trên phần giao, hai người gán có 389/480 frame giống nhau ở toàn bộ 9 trường được so sánh; 91 frame khác ít nhất một trường. Tỉ lệ khác nhau là 18,958%, không phải error rate so với gold. Có 11 khoảng bất đồng theo trường, chủ yếu liên quan mắt, miệng và gaze; `qc/adjudication.csv` giữ unresolved để A–D đối chiếu video.

Event matching có TP=2, FP=0, FN=0, F1=1,0; mỗi phía có một pending bị loại khỏi positive metrics. Landmark overlap đủ 150 ID, không thiếu ID hoặc sai trạng thái, đều trong dung sai so với người gán còn lại. NME=0,004602, chuẩn hóa theo đường chéo box trong `metrics.py`. Đây là đồng thuận giữa hai bản gán, chưa phải accuracy hoặc reference đã phân xử.

## QC phân tầng

| Tầng kiểm tính nhất quán của export | Before | After |
|---|---:|---:|
| State visible | 484/1.432 | 480/1.432 |
| ID/group/visibility metadata của landmark | 408/600 | 1/600 |
| Interval event đã xuất | 6/8 | 0/4 |

Mỗi dòng là số đơn vị có ít nhất một lỗi trong phạm vi kiểm tra; không cộng mẫu số. Một `driver_id` sai làm 480 đơn vị frame bị ảnh hưởng, không có nghĩa 480 lỗi gốc khác nhau. Tầng landmark không chấm vị trí; 600 là số ID yêu cầu nên bao gồm ID thiếu ở before. Tầng event gồm pending để kiểm sổ dữ liệu, nhưng pending không tính positive. Không dùng các tỉ lệ trên làm accuracy ảnh/video hoặc recall event bị bỏ sót.

Phiếu có 54 dòng: 29 pass ở phạm vi cấu trúc/metadata, 4 fail và 21 n/a do chưa đủ kiểm chứng theo hình ảnh/reference. Quyết định trước và sau đều **Hold**: chưa có reference A–D được phân xử, review chưa hoàn tất và các mục còn lại đã được công khai. Không giữ tuyên bố Release/0 lỗi từ bản tài liệu cũ khi không có bằng chứng tương ứng.

## Bonus và giới hạn

Giữ hai checker do thành viên cung cấp, không tự sửa nhãn. Geometry chạy trên dữ liệu gộp có 0 flag trước/sau; Temporal có 9 → 6 flag, ba cờ lệch biên không còn. Sáu cờ sau là nhắc kiểm ngưỡng, chưa được coi tự động là lỗi hay false_positive.

16 test bonus cùng test nền đạt 100 passed, 1 skipped trong lượt kiểm tra tổng hợp. Đánh giá fixture công khai từ test: Geometry có 11 ca, Temporal 6 ca; mỗi module TP=6, FP=0, FN=0 ở đơn vị `(rule_id, field)` theo từng ca. Precision/Recall/F1=1,0 chỉ trên các toy fixtures này. Chưa có tập TP/FP/FN nghiệm thu đầy đủ cho dữ liệu nhóm nên các chỉ số đó trên nhóm là not_evaluated. Xem `bonus/EVALUATION.md`.

Giới hạn chính là dữ liệu tổng hợp ngắn, điểm bị che phải ước lượng và các nhãn có thể sai nhưng vẫn nhất quán trong CSV. Không dùng group gold, không tra nhãn gốc LaPa, không tuyên bố hệ thống đạt chuẩn an toàn hoặc hiệu năng ngoài phạm vi lab.
