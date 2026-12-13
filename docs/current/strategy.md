# Bé Tiền — Product Strategy V5 ("Giữ Tiền")

> **Phiên bản thứ 5 của strategy, founder chốt hướng ngày 12/12/2026.**
> V5 là nhánh **expense-first** mà kill criterion §1′ của V4 đã định sẵn: sau hai lần retention không đạt, không có thêm một lần pivot "cùng công thức". V5 đổi công thức — từ *giúp ra quyết định* (hiếm, cần nhiều dữ liệu, cần nhiều niềm tin) sang *giúp giữ tiền mỗi ngày* (thường xuyên, cần một dòng chat, niềm tin xây dần).
> Rationale: [MIGRATION_NOTES_V4_TO_V5.md](../archive/MIGRATION_NOTES_V4_TO_V5.md). V4 archived tại [strategy-v4.md](../archive/strategy-v4.md).
>
> **Trạng thái:** hướng đi đã chốt (vision, gamification, giọng "gắt", cách giao tiếp mới). Các mục đánh dấu 🔓 là đề xuất chờ founder ký. Toàn bộ V5 **chưa được kiểm chứng trên user thật** — xem Gates.

---

> ⚠️ **Customer-facing language rule (NON-NEGOTIABLE).**
> - Với user, Bé Tiền là **người giữ tiền giùm bạn** — "Bé Tiền giúp bạn giữ được tiền".
> - "Giữ tiền" nghĩa là giúp user **giữ tiền của chính họ, trong tài khoản của chính họ**. Bé Tiền **không cầm, không nhận, không chuyển** tiền của ai. Cấm mọi câu chữ gợi ý gửi tiền cho Bé Tiền ("gửi Bé Tiền giữ", "nạp tiền", "ví Bé Tiền") — đó là ranh giới pháp lý và cũng là dấu hiệu lừa đảo mà chính Bé Tiền dạy user tránh.
> - "Decision Engine", "CFO", "GPS tài chính" vẫn **không** xuất hiện trong user-facing text (carry từ V4). "Người đồng hành quản lý tài sản" không còn là câu định vị chính.

---

## 📊 Vì sao đổi — sự thật phải nhìn thẳng

| V4 đặt cược | Thực tế đến 12/2026 |
|---|---|
| Decision moments là hook | Quyết định lớn (mua nhà, cưới, cú sốc) xảy ra vài lần mỗi năm — không có lý do mở Bé Tiền mỗi ngày |
| User sẽ nhập dữ liệu để "làm nét" Twin | Chi tiêu qua e-bank, mobile banking, ví không tự chảy vào Bé Tiền. Bên nắm đường thanh toán (MoMo, ngân hàng) nắm dữ liệu; Open API chưa mở cho startup nhỏ |
| Niềm tin đến từ độ chính xác của dự báo | Bé Tiền xin niềm tin lớn nhất (khai hết tài sản) từ vị thế niềm tin thấp nhất (một bot chưa có tên tuổi) |
| Zalo mở thêm bề mặt sử dụng | Kênh không sửa được ba điều trên. Founder nhận định 12/12/2026: end-user không còn quan tâm |
| Gate G1 (giữa 09/2026), G2 (cuối 10/2026) | Không có kết quả được ghi lại trong repo |

**Kết luận:** vấn đề không nằm ở kênh, mà ở thứ tự của lời hứa. V5 đảo lại: **cho giá trị ngay từ một dòng chat, mỗi ngày, rồi niềm tin và dữ liệu tự dày lên.**

---

## 🎯 Vision Statement (V5)

**Bé Tiền giúp bạn giữ được tiền.**

Tiền của người trẻ không mất vì một quyết định lớn sai. Nó mất vì ba thứ nhỏ, lặp lại:

| Tiền mất vì | Bé Tiền làm gì | Tên nội bộ |
|---|---|---|
| **Tiêu bốc đồng** — trà sữa, săn sale, "tự thưởng" | Chặn trước khi tiêu, nhắc sau khi tiêu, giữ hạn mức mỗi ngày | Giữ khỏi **rơi** |
| **Không để dành trước** — cuối tháng còn gì mới để | Ép để dành trước, canh cho khỏi rút | Giữ cho **mục tiêu** |
| **Lừa đảo, kèo ảo** | Soi dấu hiệu cảnh báo trước khi chuyển tiền | Giữ khỏi **mất** |

Bé Tiền không phải sổ ghi chép (Money Lover, MISA, MoMo đã làm miễn phí). Bé Tiền là **người canh ví có cá tính**: nhớ dai, nói thẳng, mè nheo đến khi bạn giữ được tiền — như con cú Duolingo canh chuỗi học của bạn.

**Thước đo duy nhất user nhìn thấy: "tiền giữ được"** — số tiền (VND) mà tháng này user không tiêu so với hạn mức, cộng số đã để dành. Một con số, lớn dần, là của user.

---

## 👥 Target User V5

**Người trẻ 18-35 tuổi hay hết tiền trước cuối tháng** — sinh viên, người mới đi làm, người có lương nhưng "không hiểu tiền đi đâu". Không phân theo mức tài sản nữa: ai muốn giữ tiền đều dùng được từ ngày đầu, không cần có tài sản để khai.

- Kế thừa từ V4: segment trẻ, Level 0 → 1. Bỏ: yêu cầu user có danh mục để mô phỏng.
- Wealth ladder (Khởi Đầu → Đỉnh Cao) giữ làm hệ đo nội bộ, không phải điều kiện dùng sản phẩm.
- Founding Members: mọi cam kết giữ nguyên ([founding-promise.md](founding-promise.md)).

---

## 🔑 The Differentiator V5 — Vòng lặp Giữ Tiền

> Khác biệt không nằm ở tính năng (hạn mức, nhắc nhở ai cũng có). Nó nằm ở **nhân vật** và **vòng lặp hằng ngày** — thứ app ngân hàng và app ghi chép không dám làm: gắt.

### Vòng lặp hằng ngày (≤ 10 giây)

```
Sáng   → Bé Tiền báo một con số: "Hôm nay được tiêu 180k."
Trong ngày → User nhắn một dòng khi tiêu: "cà phê 45" · hoặc gửi ảnh chụp màn hình
Tối    → Bé Tiền chốt ngày: giữ được / lố. Chuỗi +1 hoặc gãy.
Bỏ quên → Bé Tiền nhắc, mè nheo, gắt, rồi dỗi (thang ở dưới).
```

### Cơ chế game

| Cơ chế | Mô tả | Đã có gì |
|---|---|---|
| **Chuỗi giữ tiền** (streak) | Số ngày liên tiếp tiêu trong hạn mức *và* có chốt ngày. Gãy chuỗi là sự kiện, Bé Tiền phản ứng | `streak_service.py` |
| **Tiền giữ được** | Con số tích lũy theo tháng. Là điểm số của game | Tính từ expense + hạn mức |
| **Hạn mức hôm nay** | Một con số duy nhất mỗi sáng, tự chia từ thu nhập − để dành − chi cố định | `cashflow_forecaster`, `recurring_detector` |
| **Đóng băng chuỗi** | 1-2 ngày nghỉ phép mỗi tháng (ốm, cưới hỏi) để chuỗi không gãy oan | Mới |
| **Thử thách tuần** | "3 ngày không trà sữa", "tuần này không Shopee" — user tự nhận | Mới (Badges 5.4 kéo lên) |
| **Tâm trạng Bé Tiền** | Vui → lo → gắt → dỗi theo hành vi user; thể hiện qua giọng và mascot | Mascot 3 biểu cảm, cần thêm |
| **Hỏi trước khi mua** | User nhắn "định mua giày 2tr" → Bé Tiền gắt: hỏi lại, bắt chờ 24h, nói thẳng hậu quả ("mất 11 ngày hạn mức") | Decision Engine, drift (4.7 E1 đang flag OFF) |
| **Soi kèo** | Chuyển tiếp tin đáng ngờ → dấu hiệu cảnh báo + cách tự kiểm chứng. **Không bao giờ verdict** (red line V4 §8 giữ nguyên) | Thiết kế 4.7 E2, chưa build |

Twin + Monte Carlo không chết — lùi về **hậu trường**: nó cấp "hậu quả" cho những câu gắt ("giữ nhịp này thì mốc mua xe lùi 5 tháng"). User không cần biết Twin là gì.

### Nguyên tắc game (để không thành trò vui vô nghĩa)

- Điểm số là **tiền thật của user**, không phải xu ảo. Không có vật phẩm, không có mua bán trong game.
- Không leaderboard so tiền với người khác (privacy + gây áp lực sai). So với chính mình tuần trước.
- Không thưởng cho việc tiêu tiền, không gắn với giao dịch của đối tác. Cảnh báo của IOSCO/FCA về gamification là dành cho app khuyến khích giao dịch — Bé Tiền gamify việc **không** tiêu.

---

## 🦉 Persona V5 — Gắt mà thương

> V1-V4: "không phán xét, cho user lựa chọn, không ra lệnh". V5: **Bé Tiền đứng về phía cái ví của bạn, kể cả khi bạn không đứng về phía nó.** Mặc định là gắt-vui; dịu dàng là thứ user tự chọn hạ xuống.

### Thang phản ứng (escalation ladder)

| Bậc | Khi nào | Giọng | Ví dụ |
|---|---|---|---|
| 1. Nhắc | Chưa chốt ngày, 20:00 | Gọn, vui | "Hôm nay tiêu gì rồi? Khai đi nào 👀" |
| 2. Mè nheo | Vẫn im, 22:00 | Dai, hài | "Chuỗi 12 ngày đang run. Một dòng thôi mà." |
| 3. Gắt | Lố hạn mức / bỏ 2 ngày | Thẳng, có số | "Lố 120k rồi đó. Mai còn 60k thôi, liệu mà sống." |
| 4. Dỗi | Bỏ 3-4 ngày | Kịch tính, tự giễu | "Ừ thì cứ kệ Bé Tiền đi. Bé Tiền ngồi canh cái ví rỗng một mình cũng được." |
| 5. Buông | Bỏ ≥ 7 ngày | Một tin cuối, rồi im | "Bé Tiền không nhắc nữa nha. Khi nào cần giữ tiền, nhắn một chữ là Bé Tiền dậy liền." |

### Giới hạn của "gắt" (persona floor — kill criterion §4 vẫn hiệu lực)

1. **Gắt hành vi, không gắt con người.** "Khoản này phí tiền" được. "Bạn kém / lười / vô kỷ luật" không bao giờ.
2. **Gắt phải buồn cười hoặc có số.** Không có một trong hai thì chỉ là khó chịu.
3. **Luôn có lối ra một chạm.** Mỗi tin gắt kết thúc bằng một việc làm được trong 5 giây.
4. **Biết lúc im.** Viện phí, tang, mất việc, khoản cho bố mẹ: tắt gắt, chuyển giọng ấm (empathy engine giữ quyền phủ quyết). Giờ nghỉ đêm không nhắn.
5. **Biết dừng.** Sau bậc 5 không nhắn chủ động nữa cho đến khi user quay lại. Không spam.
6. **User cầm núm vặn.** Tone dial mở rộng thành 3 mức: *dịu* / *gắt vừa* (mặc định) / *gắt hết cỡ*. 🔓
7. **Khen thật khi giữ được.** Gắt chỉ có nghĩa khi lời khen cũng thật và cũng to.

Chi tiết câu chữ: [tone_guide.md](tone_guide.md).

---

## 💬 Cách giao tiếp V5 — Đơn giản hơn, thân hơn, AI hơn

| Trước (V1-V4) | V5 |
|---|---|
| Menu 3 tầng, lệnh `/`, wizard nhiều bước | **Chat là giao diện chính.** Nhắn gì cũng hiểu. Menu chỉ còn là lối tắt |
| Tin dài, nhiều block, thanh tiến độ, bảng | **Tối đa 2 câu ngắn + 1 con số.** Báo cáo chỉ khi user hỏi |
| Template cố định trong `content/*.yaml` | **Câu trả lời do AI viết** trong khung persona + guardrail; template chỉ còn cho số liệu, pháp lý, và lối dự phòng |
| Mỗi tin là một giao dịch độc lập | **Nhớ.** Nhắc lại chuyện user kể hôm qua, thói quen, mục tiêu, thử thách đang chạy |
| Hỏi nhiều thứ một lúc trong onboarding | **Một câu hỏi mỗi lần.** Onboarding: tên gọi → thu nhập tháng → xong, có hạn mức ngay |
| "Mình" trung tính | Xưng **"Bé Tiền"**, gọi user theo salutation đã chọn. Có tính cách nhất quán |

Hệ quả kỹ thuật cần lên kế hoạch (không làm trong tài liệu này):

- Convention "mọi chuỗi user-facing nằm trong `content/*.yaml`" phải được viết lại cho câu trả lời sinh bởi LLM: prompt persona, ví dụ mẫu và blocklist nằm trong `content/`, câu chữ cuối do model viết, có test persona tự động (`prompt-tester`).
- Chi phí LLM mỗi user sẽ tăng so với mức $0.0005–$0.0062/tháng của V4. Kill criterion §2 (cost) cần ngưỡng mới. 🔓
- Số liệu tiền **không bao giờ** do LLM tự tính — luôn lấy từ service, LLM chỉ diễn đạt.

---

## 📣 Kênh — Telegram trước, Zalo sau

"Gắt như cú Duolingo" cần **chủ động nhắn** user đã im lặng. Hiện trạng kênh:

| Kênh | Nhắn chủ động được không | Ghi chú |
|---|---|---|
| Zalo OA | Chỉ trong 48h sau tin cuối của user, trần 8 tin | User chốt ngày đều thì cửa sổ luôn mở — bậc 1-3 chạy được. **Bậc 4-5 (bỏ > 48h) không gửi được** — đúng lúc cần gắt nhất |
| Zalo ZNS | Được, trả phí, template duyệt trước | Founder đã loại 02/08/2026. V5 là lý do duy nhất đáng mở lại |
| Telegram | Được, miễn phí, không giới hạn cửa sổ | Bị chặn ở VN 05/2025, truy cập lại được từ 09/07/2025; hiện không bị chặn (founder xác nhận 13/12/2026). Cohort hiện tại ở đây; độ phủ đại chúng thấp hơn Zalo |
| App riêng (mobile/PWA) | Được, push miễn phí | Tốn công nhất; trên Android còn mở đường đọc thông báo biến động số dư |

**Chốt 13/12/2026 (founder):** giai đoạn thử chạy trên **Telegram** — kênh duy nhất chạy đủ 5 bậc của thang phản ứng mà không tốn phí — để đo xem vòng lặp có giữ được user không. Zalo chỉ giữ ở mức "còn sống" (smoke test). Chỉ quyết định mở rộng sang Zalo (chấp nhận giới hạn 48h hay mở lại ZNS) hoặc app riêng **sau khi** có số liệu streak — không xây bề mặt mới trước khi vòng lặp được chứng minh.

---

## 💰 Business Model V5 🔓

Chưa chốt — V5 chưa có dữ liệu WTP. Nguyên tắc tạm giữ:

- **Giữ tiền cơ bản miễn phí vĩnh viễn** (hạn mức, chốt ngày, chuỗi, nhắc). Thu phí của người đang cố tiết kiệm từng chục nghìn là ngược lời hứa.
- **Neutrality giữ nguyên:** không hoa hồng, không bán sản phẩm tài chính. Người canh ví không được ăn tiền của bên muốn mở ví.
- Hướng thu tiền sẽ thử sau gate: gói Pro (thử thách nâng cao, hỏi-trước-khi-mua không giới hạn, soi kèo), hoặc tài trợ B2B không gắn sản phẩm. Phase 5.7 Monetization **tạm dừng** đến khi qua gate V5-G1.
- Founding Members: 50% lifetime discount khi có gói trả phí — giữ nguyên.

---

## 📋 Roadmap V5 (đề xuất — chưa đưa vào `phase-status.yaml`) 🔓

> Nguyên tắc: đổi giọng và vòng lặp **trước**, trên code sẵn có; không mở thêm bề mặt mới cho đến khi vòng lặp giữ được user.

| Thứ tự | Việc | Dựa trên | Ước lượng |
|---|---|---|---|
| V5-1 | **Conversation reset** — chat-first, trả lời ngắn do AI viết, giọng gắt-vui, onboarding 2 câu | intent classifier, `llm_service`, `tone_variants.yaml` | ~2 tuần |
| V5-2 | **Vòng lặp giữ tiền** — hạn mức hôm nay, chốt ngày, chuỗi, tiền giữ được, thang phản ứng 5 bậc | `streak_service`, `empathy_engine`, `cashflow_forecaster` | ~2-3 tuần |
| V5-3 | **Hỏi trước khi mua** + bật drift warning (4.7 E1) | Decision Engine, `drift_service` (flag OFF) | ~1-2 tuần |
| V5-4 | **Soi kèo** (4.7 E2) — sau khi rà pháp lý câu chữ | Thiết kế 4.7, kill switch đã có | ~2 tuần |
| V5-5 | Thử thách tuần + tâm trạng mascot | Badges 5.4 | ~2 tuần |

**Tạm dừng:** 5.2 Zalo Mini App · 5.3 Encryption (vẫn bắt buộc trước khi chi tiền growth) · 5.7 Monetization · 6.0 Tết Launch (chỉ mở lại nếu V5-G1 qua trước Tết).
**Giữ ở mức tối thiểu:** 5.1 Zalo parity — chỉ cần OA nhận/trả tin ổn định cho V5-1 và V5-2; không cần đóng đủ nhật ký soak.
**Giữ nguyên, không đầu tư thêm:** Twin view, Decision queries, Mini App Telegram, Admin dashboard.

---

## 🎯 Success Metrics V5 + Gates 🔓

**North star: số ngày giữ tiền mỗi user mỗi tuần** (ngày có chốt + trong hạn mức). Metric phụ: tỷ lệ user đạt chuỗi 7 ngày; D28 cohort mới; tiền giữ được trung bình.

| Gate | Khi nào | Điều kiện qua (đề xuất) | Nếu không qua |
|---|---|---|---|
| **V5-G1 — Vòng lặp** | 4 tuần sau khi V5-2 lên, cohort mới n ≥ 20 | ≥ 40% đạt chuỗi 3 ngày; ≥ 25% đạt chuỗi 7 ngày | Vòng lặp không phải hook → dừng build, phỏng vấn 5 người bỏ |
| **V5-G2 — Retention** | Khi cohort đủ tuổi D28 | D28 ≥ 20% | Bé Tiền về chế độ bảo trì. Không có V6 cùng công thức |
| **V5-G3 — Gắt có hiệu quả** | Cùng lúc G1 | User ở mức gắt giữ chuỗi dài hơn mức dịu; tỷ lệ chặn/tắt nhắc < 15% | Hạ mặc định về gắt vừa/dịu; persona gắt không phải khác biệt |

### Kill Criteria V5

Giữ từ V4: §2 cost (ngưỡng tính lại), §3 bug rate, **§4 persona violation** (giờ quan trọng hơn: một câu gắt sỉ nhục user lọt ra = vi phạm), §8 soi-kèo one-strike (1 verdict sai gây thiệt hại → tắt trong 24h).

Mới: **§9 — Gắt gây hại.** Một báo cáo user bị tổn thương thật vì câu gắt (nợ nần, bệnh tật, hoàn cảnh khó) → rà toàn bộ thang phản ứng trong 48h, bổ sung tình huống vào danh sách "biết lúc im".

---

## 🎨 Guiding Principles V5

1. **Giữ tiền trước, mọi thứ khác sau** — feature nào không giúp user giữ thêm được tiền thì không build.
2. **Giá trị trong một dòng chat** — nếu user phải mở menu hay điền form mới thấy giá trị, thiết kế sai.
3. **Gắt mà thương** — thẳng về hành vi, không bao giờ về con người; có số hoặc có tiếng cười.
4. **Tiền của user là điểm số** — không xu ảo, không vật phẩm, không leaderboard.
5. **Bé Tiền không cầm tiền của ai** — và nói rõ điều đó.
6. **Neutrality là moat** *(giữ V4)*.
7. **Đo trên cohort mới, số tuyệt đối cạnh %** *(giữ V4)* — không đọc % trên n < 20.
8. **Gates trước tiền, gates trước bề mặt mới** — không ZNS, không app riêng, không marketing trước V5-G1.
9. **Số do service tính, lời do AI viết** — LLM không bao giờ tự tính tiền.

---

## 📝 Strategic Decisions Log (V5 — 12/12/2026)

Founder chốt:

1. **Vision mới:** "Bé Tiền giúp bạn giữ được tiền." Thay "Decision Engine / người đồng hành quản lý tài sản".
2. **Gamify** việc giữ tiền.
3. **Bé Tiền phải gắt** trong chuyện giữ tiền — hình mẫu: cú Duolingo.
4. **Đổi cách giao tiếp:** đơn giản hơn, thân thiện hơn, AI hơn.

Chờ founder ký (🔓):

5. Tone dial 3 mức, mặc định *gắt vừa*.
6. Kênh khi mở rộng sang Zalo, cho tin nhắc ngoài cửa sổ 48h: ZNS, app riêng, hay chấp nhận im. *(Kênh thử nghiệm đã chốt 13/12/2026: Telegram trước, Zalo là bước mở rộng sau.)*
7. Thứ tự roadmap V5-1 → V5-5 và danh sách phase tạm dừng; cập nhật `phase-status.yaml`.
8. Ngưỡng gate V5-G1/G2/G3 và ngưỡng cost mới.
9. Business model sau gate.
10. Soi kèo: ai rà pháp lý câu chữ.

---

## 📝 Changelog

**V5 (current):** Giữ Tiền (12/2026) — expense-first theo §1′ của V4; vòng lặp hằng ngày + streak; persona gắt mà thương; chat-first do AI viết. Rationale: [MIGRATION_NOTES_V4_TO_V5.md](../archive/MIGRATION_NOTES_V4_TO_V5.md).

**V4:** [archived](../archive/strategy-v4.md) — Decision Engine cho segment 22-35; 4 decision moments, độ nét, paywall decisions. Superseded vì decision moments quá thưa, không có dữ liệu tự động, và niềm tin không đủ để user khai tài sản.

**V3:** [archived](../archive/strategy-v3.md) — Financial Twin differentiator, pricing 68/168.

**V2:** [archived](../archive/strategy-v2.md) — Personal CFO positioning (wealth-first).

**V1:** [archived](../archive/strategy-v1.md) — "Finance Assistant" (expense tracking focus).

> **Note for future-Phuong:** V5 quay về expense-first như V1, nhưng với một nhân vật và một vòng lặp mà V1 không có. Nếu V5-G2 không qua, đừng viết V6 — xem §V5-G2.

---

**Từ đây, mỗi quyết định optimize cho một thứ: cuối tháng, user còn giữ được nhiều tiền hơn tháng trước — và Bé Tiền là lý do. 🦉💚**
