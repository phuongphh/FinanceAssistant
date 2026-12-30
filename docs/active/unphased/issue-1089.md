# Issue #1089

V5: daily money-keeping loop (allowance, end-of-day close, keeper streak, silent-reminder ladder) behind KEEPER_LOOP_ENA (3/5): Silent-reminder ladder service

Phần 3/5 của #1083, do coding agent đề xuất và chủ dự án đã đồng ý chia.
Bắt đầu sau khi PR của phần 2 đã merge.

Builds on parts 1-2. Add backend/services/keeper/ladder.py with a pure, clock-injected function next_ladder_step(state, now_local) and async run_ladder_for_user(db,user,now) implementing: consecutive silent days from keeper_streaks.last_activity_date; step1 20:00 day1 (message with no-spend button), step2 21:30 same day if still silent, step3 20:00 day2 (states streak broke), step4 20:00 day4 (skipped when users.tone_preference=='gentle'; gentle variants for every step), step5 20:00 day7 (says it will stop reminding) then keeper_streaks.stopped=true and no loop message (including morning) until user messages again; never send a missed step late (only fires inside its slot window); max 2 reminder messages per day via keeper_reminder_log; respect existing quiet hours (check how the empathy job in backend/jobs/check_empathy_triggers.py implements quiet hours and reuse); honour keeper_limits.reminders_enabled; on_user_activity(db,user_id,day) resets silence, restarts loop with streak 0 after stopped; stop_reminders/resume_reminders helpers for 'đừng nhắc nữa'/'tắt nhắc'/'Nhắc lại đi' returning confirmation copy. Record events reminder_step_sent and reminders_disabled via analytics. Send through the Notifier (backend/services/notifier_resolver.py), not telegram_service directly. Tests with fake clock: right step on right day, silence after step 5, restart on message, gentle has no step 4, quiet hours, max 2/day, Asia/Ho_Chi_Minh local-time slots (AC4, AC5, AC9).

## Tiêu chí nghiệm thu
- each step fires only in its slot on the right silent day, never late
- after step 5 nothing is sent (incl. morning) until user messages; then streak restarts at 0
- gentle skips step 4; quiet hours suppress; at most 2 reminders/day
- reminder_step_sent and reminders_disabled events persisted

<!-- fleet-work:8f947eda4fe77f7815c0 -->
