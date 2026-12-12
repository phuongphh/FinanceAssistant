# Migration Notes — Strategy V4 → V5 ("Giữ Tiền")

**Ngày chốt hướng:** 12/12/2026 (founder decision). Strategy hiện hành: [`docs/current/strategy.md`](../current/strategy.md). V4: [`strategy-v4.md`](strategy-v4.md).

## Vì sao có V5

V4 tự đặt luật §1′: nếu retention của cohort mới lại không đạt, lựa chọn chỉ còn *expense-first hoặc dừng sản phẩm*, không pivot lần ba cùng công thức. Đến 12/2026:

- Founder nhận định end-user không còn quan tâm; kết quả gate G1/G2 không được ghi lại trong repo.
- Chi tiêu qua e-bank/mobile/ví không tự cập nhật vào Bé Tiền; quản lý tài chính cần niềm tin mà một bot mới chưa có.
- Chuyển kênh sang Zalo (5.0-5.2) không sửa được hai điều trên.

V5 là nhánh expense-first của §1′, với công thức khác V1: một nhân vật gắt + vòng lặp giữ tiền hằng ngày.

## Đổi gì

| Trục | V4 | V5 |
|---|---|---|
| Lời hứa | Giúp ra quyết định tiền bạc đúng lúc | Giúp bạn giữ được tiền |
| Tần suất giá trị | Vài lần mỗi năm (mốc đời, cú sốc) | Mỗi ngày (hạn mức, chốt ngày, chuỗi) |
| Dữ liệu cần | Danh mục tài sản, thu nhập, mục tiêu | Một dòng chat mỗi lần tiêu |
| Persona | Ấm, không phán xét; tone dial dịu ↔ nghiêm | Gắt mà thương, mặc định gắt-vui; dịu là lựa chọn |
| Giao tiếp | Menu, wizard, template | Chat-first, câu trả lời do AI viết, ≤ 2 câu |
| Twin / Decision Engine | Differentiator | Hậu trường: cấp "hậu quả" cho câu gắt |
| North star | Decision interactions / user / tuần | Số ngày giữ tiền / user / tuần |
| Target | 22-35, Level 0→1, có khoản để đầu tư | 18-35, hay hết tiền trước cuối tháng |

## Giữ gì

Founding Members promise · neutrality (không hoa hồng) · persona floor (không sỉ nhục) + kill §4 · red line soi-kèo (không verdict) + §8 · Decimal cho tiền, layer contract · "gates trước tiền".

## Việc docs/code phải theo sau (chưa làm trong PR đổi vision)

- `docs/current/phase-status.yaml`: thêm phase V5-1…V5-5, đánh dấu 5.2/5.3/5.7/6.0 tạm dừng — chờ founder ký thứ tự.
- `content/tone_variants.yaml` + `backend/bot/formatters/tone.py`: mức tone thứ ba, mặc định mới.
- `docs/conventions/coding.md` + CLAUDE.md: quy ước cho câu trả lời sinh bởi LLM (hiện yêu cầu mọi chuỗi nằm trong `content/*.yaml`).
- Welcome/onboarding copy, bot bio, chart watermark: câu định vị mới.
- Test persona: blocklist "gắt hành vi, không gắt con người".
