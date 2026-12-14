# Issue #1093

V5: daily money-keeping loop (allowance, end-of-day close, keeper streak, silent-reminder ladder) behind KEEPER_LOOP_ENA (5/5): Scheduler jobs and expense-reply wiring (turn the loop on)

Phần 5/5 của #1083, do coding agent đề xuất và chủ dự án đã đồng ý chia.
Bắt đầu sau khi PR của phần 4 đã merge.

Builds on parts 1-4. Add backend/jobs/keeper_loop_job.py with run_keeper_loop(now=None): every 15 minutes (registered in backend/scheduler.py with interval minutes=15, id keeper_loop) for each active user with keeper limits when settings.keeper_loop_enabled: send ONE 07:30 morning message (allowance + current streak) in the user's own timezone (users.timezone, default Asia/Ho_Chi_Minh), skipped if ladder stopped or quiet hours; 21:00 day close (kept/broken messages, milestones, 'Hôm nay không tiêu gì' button on the evening prompt); ladder steps via run_ladder_for_user; on the 1st of the month 07:30 a previous-month summary (kept money, kept days, longest streak); dedupe per user/day/message so the 15-min window never double-sends. Wire expense-logging replies: in backend/intent/handlers/action_quick_transaction.py (and the Tier-1 path in backend/bot/handlers/message.py if it sends its own confirmation) append/replace via a helper keeper.copy when flag is on: item + remaining today, plain overspend sentence 'Lố Xk', warm tone for sensitive categories; call ladder.on_user_activity on any user message. With the flag off the confirmation text must stay byte-identical (AC1). Tests: AC1 flag-off no new messages and legacy reply unchanged, AC5 timezone test with fake clock in a different UTC offset (07:30 and 21:00 local), job dedupe, monthly summary, AC9 events. Update docs mention only if needed.

## Tiêu chí nghiệm thu
- flag off: job sends nothing and expense replies identical to today
- Asia/Ho_Chi_Minh user gets morning at 07:30 and close at 21:00 local, verified with fake clock under another UTC offset
- expense reply shows item + remaining today; overspend states amount; sensitive category warm and streak kept
- monthly summary sent on the 1st; no double sends within a day

<!-- fleet-work:e384f0ee26f0f2985888 -->
