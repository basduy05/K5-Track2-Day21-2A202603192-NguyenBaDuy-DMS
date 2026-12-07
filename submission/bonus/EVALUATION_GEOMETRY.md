# Bonus Geometry — Phạm Mạnh Hùng

Module `ext_geometry.py` phát ba rule: proper crossing trong cụm kín, môi trong ngoài môi ngoài và đảo thứ tự chuỗi mở. Ngưỡng dùng IOD hoặc kích thước cụm; việc chạm đầu mút hay các đoạn trùng khi mắt/môi khép được bỏ qua. Không ghi thay đổi vào annotation.

9 test được cung cấp kiểm protocol, mặt hợp lệ, mắt/môi khép, đảo ID, môi trong ra ngoài, đảo chuỗi mở, tỉ lệ 0,25×/3×, xoay 25° và outside. Harness `evaluate_seeded.py` tách thành 11 ca quan sát được từ các test này, gồm 6 ca âm và 5 ca lỗi. Kết quả thực chạy: 6 TP, 0 FP, 0 FN ở đơn vị rule/field; một ca đảo chuỗi tạo hai rule/field dương. P/R/F1 đều 1,0 trong phạm vi toy fixtures.

Chạy trên 12 ảnh nhóm có 0 flag cả before và after. Điều này không chứng minh vị trí 600 điểm đúng, không chứng minh recall trên nhóm và không thay thế kiểm tra visibility. Before có lỗi group nhưng module không được thiết kế để bắt lỗi group. Một điểm P30 occluded thiếu reason ở c3 after cũng là lỗi metadata, nằm ngoài các rule hình học này.

Các trường hợp chưa có nghiệm thu: các điểm ước lượng sau kính râm, mặt nghiêng mạnh và nhãn sai vị trí nhưng không tạo crossing/đảo thứ tự. TP/FP/FN trên nhóm chưa được gán đầy đủ nên để not_evaluated. Tài liệu đối chiếu: protocol Extension và mapping 50 điểm trong `STUDENT_LAB.md` 4.3.
