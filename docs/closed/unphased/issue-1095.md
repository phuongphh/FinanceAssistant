# Issue #1095

Keeper loop: finish six gaps before enabling the flag (setup answer, no double-processing, expense reply everywhere, activity from all message types, morning line, copy from content file)

Yêu cầu của chủ nhân (15/12/2026): hoàn thiện vòng lặp giữ tiền trước khi bật cờ. Tiếp nối các phần #1083 (yêu cầu 1), #1084, #1086, #1089, #1091, #1093.

1. Khi Bé Tiền đang hỏi các bước cài đặt giữ tiền, câu trả lời dạng số tiền như "15 triệu" phải được hiểu là câu trả lời cài đặt, không bị ghi thành một giao dịch.
2. Tin nhắn đã được phần giữ tiền xử lý thì không được xử lý tiếp như một khoản chi.
3. Mọi cách ghi khoản chi đều có câu trả lời "khoản vừa ghi và số còn lại hôm nay", kể cả cách gõ nhanh như "-45k phở" và khi ghi nhiều khoản trong một tin.
4. Mọi kiểu tin người dùng gửi đến (kể cả tin thoại) đều được tính là người dùng đã lên tiếng, để thang nhắc không coi họ là im lặng.
5. Tin sáng phải có cả hạn mức hôm nay và chuỗi hiện tại.
6. Các câu Bé Tiền nói trong phần hỏi đáp giữ tiền phải lấy từ file nội dung, không viết thẳng trong code.

Cờ vẫn tắt mặc định. Có test cho từng điểm.

<!-- fleet-work:a4640bcea7d0724c360d -->
