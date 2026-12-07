# Bonus Temporal — Nguyễn Bá Duy

Giữ module `ext_temporal.py` do Duy cung cấp. Bốn rule là `X_TEMP_FLICKER`, `X_TEMP_NEAR_THRESHOLD`, `X_TEMP_EVENT_SPLIT`, `X_TEMP_STATE_EVENT_DRIFT`. Module đọc state CSV, không sửa nhãn hoặc suy truth từ renderer.

7 test được cung cấp kiểm protocol, chớp mắt 4 frame, partial event, nhảy trạng thái, 15/16 frame, event bị ngắt và lệch end+1. Harness seeded chạy 6 kịch bản dữ liệu công khai từ các test, có 2 ca âm và 4 ca dương. Kết quả thực chạy: 6 TP, 0 FP, 0 FN ở đơn vị rule/field theo từng ca; P/R/F1 đều 1,0 trên các fixtures đó. Expected và predicted được lưu tại `eval/seeded_metrics.json`.

Trên dữ liệu gộp, before có 9 flag: 3 drift và 6 nhắc ngưỡng; after còn 6 nhắc ngưỡng. Ba interval drift trước sửa nằm ở c1: 16–35, 190–198, 277–296. Không còn drift trong bản after. Sáu khoảng near-threshold sau sửa:

| Clip | Khoảng | Nội dung |
|---|---|---|
| c1 | 18–33, 278–293 | closed 16 frame, event=true |
| c1 | 331–359 | yawn 29 frame, event=false |
| c2 | 267–295 | phone 29 frame, event=false |
| c3 | 282–311 | yawn 30 frame, event=true |
| c3 | 15–29 | closed 15 frame, event=false |

Các cờ này phục vụ kiểm biên, không mặc nhiên là lỗi. Chưa nhận tập TP/FP/FN đầy đủ được reviewer phân xử trên dữ liệu nhóm; không dùng số cờ hoặc kết quả toy fixtures để tuyên bố Precision/Recall thực địa. 91 frame state còn khác nhau giữa A và D cũng chưa phải lỗi đã được phân xử.

Giới hạn: drift lớn hơn 3 frame nằm ngoài cửa sổ của rule; cờ sát ngưỡng có thể là nhãn đúng; quy ước `visible_track` của fixture (`true/false`) khác CSV chuẩn hóa (`1/0`) cần lưu ý khi diễn giải outside. Bản này không thay thuật toán được thành viên cung cấp. Các kết luận về threshold dựa trên hợp đồng 16/30 frame của lab và `dms_lab/timeutil.py`, không phải tuyên bố chuẩn an toàn hoặc đo buồn ngủ ngoài lab.
