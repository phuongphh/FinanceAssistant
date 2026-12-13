# Issue #1086

V5: daily money-keeping loop (allowance, end-of-day close, keeper streak, silent-reminder ladder) behind KEEPER_LOOP_ENA (2/5): Keeper copy (content YAML) and day-close/streak service

Phần 2/5 của #1083, do coding agent đề xuất và chủ dự án đã đồng ý chia.
Bắt đầu sau khi PR của phần 1 đã merge.

Builds on part 1 (tables, flag, allowance). Add content/keeper_loop.yaml with >=3 variants per message type (morning, close_kept, close_broken, milestone_3/7/14/30, expense_ok, expense_over, expense_sensitive_warm, remaining_today, kept_month, month_summary, ladder_1..ladder_5 each with default and gentle variants, setup questions income/savings/fixed, setup_reask, reminders_off, reminders_on, no_spend_button 'Hôm nay không tiêu gì'). Follow V5 voice in docs/current/tone_guide.md: self-name 'Bé Tiền', user via {salutation}, max 2 sentences + 1 number, no banned words, never 'Decision Engine','CFO','GPS tài chính'. Render via backend/bot/formatters/tone.py style loader (new backend/services/keeper/copy.py) using format_money_short. Add backend/services/keeper/streak.py: SENSITIVE_CATEGORIES (health/medicine/hospital/funeral/education tuition/transfer-to-parents) helper; async close_day(db,user_id,day)->CloseResult applying: only if user logged something or pressed no-spend; spent<=allowance => kept, streak+1, longest update, keeper_days row; over => broken, streak 0 (sensitive-category spend excluded from allowance comparison so it never breaks); no_spend press => kept; milestones 3/7/14/30; kept_this_month(db,user_id,month) = sum(allowance-spent) over kept days; record events via backend.analytics (keeper_day_kept, keeper_day_broken). Services flush only, never commit. Tests: AC3, AC7 (user_streaks untouched), AC8 two-user isolation, AC9 events, AC6 copy test iterating all variants (<=2 sentences, banned-word list from tone guide, forbidden phrases).

## Tiêu chí nghiệm thu
- kept day increments keeper streak; over day resets to 0; sensitive over-allowance does not break; no-spend press counts as kept
- existing user_streaks rows unchanged by keeper code
- all copy variants <=2 sentences with no banned or forbidden words, >=3 variants per type
- events keeper_day_kept/keeper_day_broken recorded
- two users never see each other's data

<!-- fleet-work:7060c82eb00ac34d5334 -->
