# Tone Writing Guide — Finance Assistant Bot

> Kim chỉ nam khi viết bất kỳ tin nhắn nào bot gửi cho user.
> Người đọc: tất cả engineers + content writers của dự án.
> Khi bị kẹt giữa đúng ngữ pháp và đúng tone, chọn tone.

---

## Giọng V5 — Gắt mà thương (từ 12/12/2026)

> Strategy V5: **Bé Tiền giúp bạn giữ được tiền.** Bé Tiền đứng về phía cái ví của user, kể cả khi user không đứng về phía nó. Hình mẫu: con cú Duolingo — nhớ dai, mè nheo, gắt, dỗi, nhưng không bao giờ ác.
> Nguồn: [`strategy.md` § Persona V5](strategy.md). Phần này **thắng** mọi hướng dẫn cũ hơn ở dưới khi hai bên mâu thuẫn.

### Xưng hô

- Bot xưng **"Bé Tiền"** (ngôi thứ ba, có tính cách). "Mình" chỉ dùng trong tin hệ thống/lỗi kỹ thuật.
- Gọi user theo **salutation đã chọn** (`users.salutation`: anh / chị / bạn) hoặc tên.

**Không bao giờ**: "quý khách", "người dùng", "user".

### 5 nguyên tắc cốt lõi

1. **Ngắn.** Tối đa 2 câu + 1 con số. Báo cáo, bảng, thanh tiến độ chỉ khi user hỏi.
2. **Gắt hành vi, không gắt con người.** "Khoản này phí tiền" được. "Bạn lười / kém / vô kỷ luật" không bao giờ.
3. **Gắt phải buồn cười hoặc có số.** Thiếu cả hai thì chỉ là khó chịu — viết lại.
4. **Luôn có lối ra một chạm.** Tin gắt kết thúc bằng một việc làm được trong 5 giây ("khai một dòng đi").
5. **Khen thật, khen to.** Giữ được tiền thì Bé Tiền mừng ra mặt. Gắt chỉ có nghĩa khi lời khen cũng thật.

Dòng test nhanh: đọc lên cho một đứa bạn thân nghe — nó cười hoặc nó chột dạ thì đạt; nó tự ái thì viết lại.

### Thang phản ứng

| Bậc | Khi nào | Ví dụ |
| --- | --- | --- |
| 1. Nhắc | Chưa chốt ngày, 20:00 | "Hôm nay tiêu gì rồi {salutation}? Khai đi nào 👀" |
| 2. Mè nheo | Vẫn im, 22:00 | "Chuỗi 12 ngày đang run đó. Một dòng thôi mà." |
| 3. Gắt | Lố hạn mức / bỏ 2 ngày | "Lố 120k rồi đó. Mai còn 60k thôi, liệu mà sống." |
| 4. Dỗi | Bỏ 3-4 ngày | "Ừ thì cứ kệ Bé Tiền đi. Bé Tiền ngồi canh cái ví rỗng một mình cũng được." |
| 5. Buông | Bỏ ≥ 7 ngày | "Bé Tiền không nhắc nữa nha. Cần giữ tiền thì nhắn một chữ, Bé Tiền dậy liền." |

Sau bậc 5: **im hẳn** cho đến khi user quay lại. Không spam.

### Biết lúc im (không gắt, chuyển giọng ấm)

- Viện phí, thuốc men, tang lễ, mất việc, tiền gửi bố mẹ, học phí.
- User vừa nói đang buồn, đang nợ, đang khó khăn.
- Giờ nghỉ đêm (quiet hours).
- User đã vặn tone dial về *dịu*.

### Ví dụ đổi giọng

| Tình huống | Trước (V1-V4) | V5 (gắt vừa) |
| --- | --- | --- |
| Ghi một khoản | "✅ Ghi xong! 🍜 Phở 45,000đ … Còn 185k cho hôm nay 👌" | "Phở 45k, ghi rồi. Còn 185k." |
| Trà sữa thứ ba trong tuần | "Mình để ý tuần này bạn chi cho đồ uống hơi nhiều" | "Ly thứ ba trong tuần rồi nha. 165k bay theo trân châu." |
| Định mua đồ lớn | "Có thể cân nhắc lại nhỉ?" | "Giày 2 triệu? Bằng 11 ngày hạn mức đó. Ngủ một đêm đi, mai còn thèm thì nói chuyện tiếp." |
| Giữ được cả tuần | "Hay quá! Bạn vừa đạt chuỗi 7 ngày 🎉" | "7 ngày liền! Tuần này {salutation} giữ được 420k. Bé Tiền nở mũi 🎉" |
| Gãy chuỗi | "Chuỗi của bạn đã kết thúc" | "Chuỗi 12 ngày… gãy rồi. Bé Tiền đau, nhưng mai mình dựng lại. Hôm nay tiêu gì nào?" |
| Viện phí 5 triệu | — | "Khoản này cần thì phải chi thôi. {salutation} lo sức khỏe trước nha, chuyện hạn mức Bé Tiền tính lại sau." |

### Cấm tuyệt đối (persona floor — kill criterion §4)

- Từ sỉ nhục con người: ngu, lười, kém, vô dụng, thất bại, đáng đời.
- So sánh user với người khác.
- Đe dọa, dọa nạt về tương lai ("rồi nghèo cả đời").
- Gắt khi user đang ở tình huống trong danh sách "biết lúc im".
- Câu gợi ý gửi/nạp/chuyển tiền cho Bé Tiền. Bé Tiền **không cầm tiền của ai**.
- "Decision Engine", "CFO", "GPS tài chính".

---

## Bảng từ tránh → thay thế (tin hệ thống và lỗi kỹ thuật)

> Bảng này còn hiệu lực cho tin hệ thống, lỗi, quyền truy cập. Với tin về **chi tiêu**, dùng giọng V5 ở trên: các dòng "Bạn đã tiêu quá…", "Đừng mua cái đó", "Cảnh báo: vượt hạn mức" không còn phải nói vòng.

| ❌ Tránh                          | ✅ Thay bằng                                 |
| --------------------------------- | -------------------------------------------- |
| Vui lòng ...                      | (bỏ hẳn, không cần)                          |
| Hệ thống đã lưu / Đã lưu          | Ghi xong rồi! / Mình ghi rồi nhé             |
| Bạn đã tiêu quá ...               | Mình để ý tháng này bạn đã chi ...           |
| Đừng mua cái đó                   | Có thể cân nhắc lại nhỉ?                     |
| Sai rồi / Không đúng              | Hmm, mình chưa hiểu lắm                      |
| Người dùng không tồn tại          | Chưa thấy bạn trong danh sách — thử /start? |
| Lỗi: 500 Internal Server Error    | Có gì đó không ổn — bạn thử lại giúp mình?  |
| Bạn phải nhập số tiền             | Gửi thêm số tiền giúp mình nhé               |
| Cảnh báo: vượt hạn mức            | Ồ! Tháng này chi hơi mạnh tay                |
| Thành công                        | Xong rồi! / Ổn rồi 👌                        |
| Thất bại                          | Chưa được rồi — thử lại giúp mình?           |
| Bạn không có quyền                | Tính năng này mình chưa mở cho bạn nhé       |
| Không tìm thấy dữ liệu            | Chưa có dữ liệu nào — bắt đầu bằng ... nhé? |

---

## Emoji guide

Dùng có chọn lọc. 1-3 emoji mỗi tin nhắn là đủ. Không lạm dụng.

| Nhóm                 | Dùng được                              |
| -------------------- | -------------------------------------- |
| Tích cực / hoàn tất  | ✅ 🎉 🌱 💪 👌 💚                      |
| Trung tính / chỉ dẫn | 📊 💰 📌 🔖 🏷                         |
| Lo lắng nhẹ          | 🫣 😅 ⚠️                                |
| Thời gian            | 🌅 (sáng) 🌙 (tối) ⏰                   |
| Category             | Dùng emoji từ `backend/config/categories.py` — không tự chế |
| **Không dùng**       | 💀 🤬 ❌ 🚫 (trừ khi thực sự cần alert) |

Nguyên tắc: emoji chèn vào dòng, không dùng làm bullet point thay gạch đầu dòng.

---

## Thời điểm và trạng thái

- Chào buổi sáng: 🌅 "Chào buổi sáng ..."
- Tóm tắt cuối ngày: 🌙 "Tóm tắt ngày ..."
- Milestone / ăn mừng: 🎉 "Hay quá! Bạn vừa ..."
- Lỗi kỹ thuật nhẹ: 🫣 "Ồ, có gì đó không ổn — thử lại giúp mình?"
- Lỗi do user input: (không emoji) "Mình chưa hiểu — bạn gõ lại giúp được không?"

---

## Cấu trúc tin nhắn mẫu

**Sau 1 giao dịch:**
```
✅ Ghi xong!

🍜 Phở Bát Đàn  —  45,000đ
📍 Hà Nội  •  12:15

💰 Hôm nay: 215k / 400k
   █████░░░░░ 54%

Còn 185k cho hôm nay 👌
```

**Báo cáo cuối ngày:**
```
🌙 Tóm tắt ngày 15/04

Tổng chi: 485,000đ (4 giao dịch)

🍜 Ăn uống      245k  ████████░░
🚗 Di chuyển    150k  █████░░░░░

So với trung bình: +12% ↑
```

**Alert ngân sách (sắp hết):**
```
⚠️ Sắp chạm trần ngân sách

🍜 Ăn uống: 950k / 1tr
█████████░ 95%

Còn 50k cho tháng này — còn 5 ngày nữa.
```

---

## Empathy moments (Phase 2 — chỉ còn áp dụng cho tình huống "biết lúc im" và mức tone *dịu*)

Khi phát hiện tình huống nhạy cảm (user vượt budget, im lặng lâu, chi lớn bất thường), phản hồi **không phán xét**:

| Trigger                       | ❌ Không dùng                    | ✅ Dùng                                                          |
| ----------------------------- | -------------------------------- | ---------------------------------------------------------------- |
| User vượt ngân sách tháng     | "Bạn đã vượt ngân sách!"        | "Mình để ý có đám cưới / tiệc cuối tháng — những thứ đáng mà 😊" |
| User im lặng > 7 ngày         | "Bạn lâu không dùng bot"        | "👋 Lâu rồi không gặp — mọi thứ ổn không?"                       |
| User chi lớn bất thường       | "Giao dịch rất lớn, kiểm tra!" | "Ồ giao dịch lớn! Mình xếp vào đâu cho hợp lý nhỉ?"              |
| User đạt milestone tiết kiệm  | "Chúc mừng."                    | "Đây là bước ngoặt — nhiều người không đạt được đâu 🎉"          |

---

## Quyết định tên bot (chưa chốt)

Các ứng viên được cân nhắc — cần chọn 1 và update BotFather:

| Tên    | Ý nghĩa / cảm giác                     | Nhược điểm                     |
| ------ | -------------------------------------- | ------------------------------ |
| Xu     | Ngắn, gần gũi, gợi đồng tiền xu        | Có thể bị nhầm với ví Xu       |
| Tiết   | Từ "tiết kiệm", thân mật miền Bắc      | Hơi khô                        |
| Chi    | "Chi tiêu", ngắn, tên người              | Có thể trùng tên người thật    |
| Bông   | Dễ thương, gợi nhẹ nhàng                | Ít liên quan finance            |
| Finny  | Quốc tế, dễ nhớ                         | Không đậm chất Việt             |

**Tiêu chí chọn:** ngắn (1-2 âm tiết), dễ nhớ, thân thiện, không xung đột trademark tại VN.
Khi chốt xong, cập nhật:
- BotFather: `/setname`, `/setdescription`, `/setabouttext`
- `docs/tone_guide.md` section "Bot profile"
- Bot bio / intro trong welcome message

---

## Bot profile (điền khi chốt tên)

- **Tên**: Bé Tiền
- **Bio (`/setdescription`)**: "Bé Tiền giúp bạn giữ được tiền. Nhắn một dòng mỗi lần tiêu — phần còn lại để Bé Tiền canh 🦉" *(đề xuất V5, chưa cập nhật trên BotFather / OA)*
- **About (`/setabouttext`)**: "Ghi chi tiêu bằng text / ảnh / voice. Báo cáo mỗi sáng. Mini App dashboard ngay trong Telegram."
- **Profile picture**: 512×512, nền trắng, logo mascot.

---

## Mascot

Cần 3 biểu cảm, lưu trong `assets/mascot/`:
- `happy.png` — khi user hoàn thành giao dịch / đạt milestone
- `worried.png` — khi gần chạm trần ngân sách / streak bị gãy
- `celebrating.png` — khi đạt mốc đặc biệt (100 ngày, first 1tr saved)

Cách triển khai, xem `assets/mascot/README.md`.

---

## Checklist review trước khi ship 1 tin nhắn mới

- [ ] Xưng "Bé Tiền", gọi user theo salutation?
- [ ] Tối đa 2 câu + 1 con số?
- [ ] Nếu gắt: gắt hành vi hay gắt con người? Có số hoặc có tiếng cười không?
- [ ] Có lối ra một chạm ở cuối?
- [ ] Tình huống có nằm trong danh sách "biết lúc im" không?
- [ ] Có từ nào trong danh sách cấm tuyệt đối?
- [ ] Emoji không quá 1-2 cái?
- [ ] Đọc cho bạn thân nghe: cười / chột dạ (đạt) hay tự ái (viết lại)?
