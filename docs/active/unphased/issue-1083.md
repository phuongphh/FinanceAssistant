# Issue #1083

V5: daily money-keeping loop (allowance, end-of-day close, keeper streak, silent-reminder ladder) behind KEEPER_LOOP_ENABLED

Story for requirement 1 of the V5 product request (13/12/2026). Fleet copies the full requirement text into the goal from the owner's document.

Guardrails from the document: Telegram only (Zalo unchanged), everything behind `KEEPER_LOOP_ENABLED` default off, copy in `content/*.yaml`, money in `Decimal` with `currency_utils.format_money_short`, new counter separate from `user_streaks`, no copy ever suggests sending/loading/transferring money to Bé Tiền.

Direction docs (`docs/current/strategy.md`, tone guide "Giọng V5") are already on main via PR 1081.

---
Owner document, copied by Fleet without change (v5-yeu-cau-san-pham-2026-12-13.md, sections "Yêu cầu 1 — Vòng lặp giữ tiền hằng ngày", sha256 0beb42c812bd). Where it differs from the text above, the document decides.

## Yêu cầu 1 — Vòng lặp giữ tiền hằng ngày

**Mục tiêu:** user có lý do nhắn Bé Tiền mỗi ngày. Mỗi sáng có một con số được tiêu, mỗi tối chốt ngày, giữ được thì chuỗi tăng, bỏ thì Bé Tiền nhắc theo thang 5 bậc.

Cờ: `KEEPER_LOOP_ENABLED` (mặc định tắt).

### 1. Thiết lập hạn mức (một lần, trong chat)

- Khi cờ bật và user chưa có hạn mức, Bé Tiền hỏi lần lượt, mỗi lần một câu: (a) thu nhập mỗi tháng — bỏ qua nếu `users.monthly_income` đã có; (b) mỗi tháng muốn để dành bao nhiêu; (c) các khoản cố định mỗi tháng (nhà, điện nước, trả góp) tổng khoảng bao nhiêu — cho phép trả lời "không có".
- User trả lời bằng chữ tự nhiên ("15 triệu", "2tr", "khoảng 4 củ"). Không hiểu thì hỏi lại đúng câu đó một lần.
- User đổi được bất cứ lúc nào bằng câu tự nhiên ("đổi mức để dành thành 3 triệu").

### 2. Hạn mức hôm nay

- Công thức: `(thu nhập − để dành − chi cố định − tổng đã tiêu từ đầu tháng đến hết hôm qua) ÷ số ngày còn lại của tháng, tính cả hôm nay`. Làm tròn xuống nghìn đồng. Nhỏ hơn 0 thì là 0.
- "Đã tiêu" là các khoản chi user đã ghi, không tính khoản thuộc nhóm chi cố định đã khai ở bước 1 nếu phân biệt được; nếu không phân biệt được thì tính tất cả.
- Mỗi sáng 07:30 theo múi giờ của user, Bé Tiền gửi **một** tin: hạn mức hôm nay và chuỗi hiện tại. Ví dụ: "Hôm nay được tiêu 180k. Chuỗi giữ tiền: 5 ngày."
- User hỏi "hôm nay còn bao nhiêu" bất cứ lúc nào thì trả lời số còn lại của hôm nay.

### 3. Ghi một khoản chi (khi cờ bật)

- Sau khi ghi, Bé Tiền trả lời ngắn: khoản vừa ghi và số còn lại của hôm nay. Ví dụ: "Phở 45k, ghi rồi. Còn 135k."
- Khoản vừa ghi làm vượt hạn mức hôm nay: nói thẳng số vượt. Ví dụ: "Lố 120k rồi đó."
- Khoản thuộc nhóm nhạy cảm (y tế, thuốc, viện phí, tang lễ, học phí, gửi bố mẹ): **không gắt**, dùng giọng ấm, và khoản đó **không** làm gãy chuỗi.

### 4. Chốt ngày

- 21:00 theo giờ của user, nếu hôm đó user đã ghi ít nhất một khoản hoặc đã bấm "Hôm nay không tiêu gì": Bé Tiền gửi tin chốt ngày.
  - Tổng chi ≤ hạn mức: **ngày giữ được**. Chuỗi +1. Tin có số tiền giữ được hôm nay và chuỗi mới.
  - Tổng chi > hạn mức: **ngày lố**. Chuỗi về 0. Tin nói số lố và hạn mức ngày mai, kết bằng một câu dựng lại.
- Tin nhắc buổi tối có nút "Hôm nay không tiêu gì" để chốt ngày không chi.
- Chuỗi giữ tiền là một bộ đếm **mới**, tách khỏi streak ghi chép hiện có (`user_streaks`); không đổi hành vi streak cũ.
- Mốc chuỗi 3, 7, 14, 30 ngày: tin khen riêng, to hơn bình thường.

### 5. Tiền giữ được

- "Tiền giữ được tháng này" = tổng `(hạn mức − tổng chi)` của các ngày giữ được trong tháng. Ngày lố không trừ.
- User hỏi "tháng này giữ được bao nhiêu" thì trả lời con số này và chuỗi hiện tại.
- Sáng ngày 1 mỗi tháng: một tin tổng kết tháng trước (tiền giữ được, số ngày giữ được, chuỗi dài nhất).

### 6. Thang nhắc khi user im lặng

Tính theo số ngày liên tiếp user không ghi gì và không bấm "không tiêu gì":

| Bậc | Thời điểm | Nội dung |
|---|---|---|
| 1. Nhắc | 20:00 ngày đầu chưa ghi gì | Hỏi hôm nay tiêu gì, có nút "Hôm nay không tiêu gì" |
| 2. Mè nheo | 21:30 cùng ngày, vẫn im | Nhắc chuỗi sắp gãy |
| 3. Gắt | 20:00 ngày thứ 2 | Nói thẳng chuỗi đã gãy, bảo ghi một dòng |
| 4. Dỗi | 20:00 ngày thứ 4 | Giọng dỗi, tự giễu |
| 5. Buông | 20:00 ngày thứ 7 | Một tin cuối, báo sẽ không nhắc nữa |

- Sau bậc 5: **không gửi tin chủ động nào của vòng lặp** (kể cả tin sáng) cho đến khi user nhắn lại. User nhắn lại thì vòng lặp chạy lại từ đầu, chuỗi bắt đầu từ 0.
- Ngày không gửi được bậc nào thì không gửi bù. Mỗi ngày tối đa 2 tin nhắc.
- Không gửi gì trong giờ nghỉ đêm (dùng cơ chế quiet hours hiện có).
- User có `tone_preference = gentle`: dùng biến thể dịu cho mọi bậc, bỏ bậc 4.
- User nhắn "đừng nhắc nữa" / "tắt nhắc": dừng toàn bộ tin nhắc, xác nhận một câu. "Nhắc lại đi" thì bật lại.

### Tiêu chí nghiệm thu

1. Cờ tắt: không tin nào ở trên được gửi; câu trả lời khi ghi chi tiêu giữ nguyên như hiện tại.
2. Test công thức hạn mức: đầu tháng, giữa tháng, ngày cuối tháng, đã tiêu vượt (ra 0), tháng 28/30/31 ngày.
3. Test chốt ngày: giữ được → chuỗi +1; lố → chuỗi 0; khoản nhạy cảm vượt hạn mức → chuỗi không gãy; bấm "không tiêu gì" → ngày giữ được.
4. Test thang nhắc với đồng hồ giả: đúng bậc đúng ngày; sau bậc 5 im hẳn; user nhắn lại thì chạy lại; `gentle` không có bậc 4; quiet hours không gửi; tối đa 2 tin nhắc mỗi ngày.
5. Test múi giờ: user ở `Asia/Ho_Chi_Minh` nhận tin sáng 07:30 và chốt 21:00 theo giờ địa phương.
6. Test câu chữ: mọi biến thể ≤ 2 câu, không có từ trong danh sách cấm của tone guide, không có "Decision Engine/CFO/GPS tài chính".
7. Mỗi user chỉ thấy dữ liệu của mình (mọi bảng mới có `user_id`).
8. Ghi sự kiện để đo: ngày giữ được, ngày lố, bậc nhắc đã gửi, user tắt nhắc.

### Không làm trong yêu cầu này

Đóng băng chuỗi · thử thách tuần · hỏi trước khi mua · soi kèo · mascot · Zalo · Mini App · thay đổi menu · thay đổi onboarding · câu trả lời do AI tự viết.

---


<!-- fleet-work:3ed239620c5497bcc619 -->
