# Issue #1091

V5: daily money-keeping loop (allowance, end-of-day close, keeper streak, silent-reminder ladder) behind KEEPER_LOOP_ENA (4/5): Allowance setup conversation and natural-sentence queries

Phần 4/5 của #1083, do coding agent đề xuất và chủ dự án đã đồng ý chia.
Bắt đầu sau khi PR của phần 3 đã merge.

Builds on parts 1-3. Add backend/services/keeper/chat.py: handle_keeper_text(db,user,text)->str|None (returns None when settings.keeper_loop_enabled is False or text not keeper-related) implementing: setup flow stored in keeper_limits.setup_state, one question at a time (income skipped if users.monthly_income is set; savings; fixed costs, 'không có' allowed), re-ask the same question exactly once if parse_vn_amount fails then abandon politely; change limits with natural sentences ('đổi mức để dành thành 3 triệu', fixed costs, income); 'hôm nay còn bao nhiêu' -> remaining today; 'tháng này giữ được bao nhiêu' -> kept amount + current streak; 'đừng nhắc nữa'/'tắt nhắc' and 'Nhắc lại đi'; 'Hôm nay không tiêu gì' text/callback -> mark kept via streak helpers. Add a small hook in backend/bot/handlers/free_form_text.py classify_and_dispatch calling handle_keeper_text BEFORE the orchestrator (no-op when flag off, so existing tests stay green) and a callback for the no-spend button in backend/bot/handlers/callbacks.py (callback_data 'keeper:no_spend'). Tests: AC10 conversation tests, AC1 flag-off no behaviour change in free_form_text, AC8.

## Tiêu chí nghiệm thu
- setup asks one question at a time, skips income when users.monthly_income exists, accepts '15 triệu','2tr','khoảng 4 củ'
- unparseable answer is re-asked once
- limits can be changed with a natural sentence
- queries return remaining-today and kept-this-month+streak; reminders off/on work
- flag off: handler returns None and free_form_text behaviour unchanged

<!-- fleet-work:29069b3e65d5e4108b25 -->
