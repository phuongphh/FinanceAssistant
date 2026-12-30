# Issue #1084

V5: daily money-keeping loop (allowance, end-of-day close, keeper streak, silent-reminder ladder) behind KEEPER_LOOP_ENA (1/5): Keeper foundation: flag, tables, VN amount parser, allowance formula

Phần 1/5 của #1083, do coding agent đề xuất và chủ dự án đã đồng ý chia.

Add settings.keeper_loop_enabled (bool, default False, env KEEPER_LOOP_ENABLED) to backend/config/__init__.py. Add a new alembic migration (down_revision = current head, check alembic/versions) creating tables keeper_limits (user_id UUID PK/FK users.id indexed, monthly_savings NUMERIC(20,2), fixed_costs NUMERIC(20,2), monthly_income_override NUMERIC(20,2) null, setup_state VARCHAR, reminders_enabled BOOL default true, created/updated), keeper_streaks (user_id PK, current INT, longest INT, last_kept_date DATE, silent_since DATE null, ladder_step INT default 0, last_activity_date DATE, stopped BOOL default false), keeper_days (id, user_id indexed, day DATE, allowance NUMERIC(20,2), spent NUMERIC(20,2), status VARCHAR kept|broken, unique(user_id,day)), keeper_reminder_log (id, user_id indexed, day DATE, step INT, sent_at). Every table has user_id NOT NULL indexed. Add ORM models in new file backend/models/keeper.py and import them in backend/models/__init__.py. Add new files backend/services/keeper/amounts.py (parse_vn_amount(text)->Decimal|None understanding '15 triệu','2tr','khoảng 4 củ','không có'->0, '1tr5', '500k', '1.500.000'; build on backend/wealth/amount_parser.py if present) and backend/services/keeper/allowance.py (compute_allowance(income, savings, fixed, spent_through_yesterday, today:date)->Decimal: (income-savings-fixed-spent)/days_remaining_incl_today, floored to thousand, min 0, correct for 28/30/31-day months; async helper spent_before(db,user_id,today) summing Expense.amount with transaction_type expense, month_key, expense_date<today, scoped by user_id). Add tests under backend/tests/keeper/ covering AC2 (start/mid/last day/overspent/28-30-31) and the parser, plus a schema test asserting each new table has user_id. No runtime behaviour change.

## Tiêu chí nghiệm thu
- compute_allowance passes parameterised tests for month start, mid, last day, overspent (0), Feb 28/29, 30 and 31-day months, floored to 1000
- parse_vn_amount understands '15 triệu','2tr','khoảng 4 củ','không có' and returns None for gibberish
- every new table has a non-null user_id column
- flag defaults to False

<!-- fleet-work:209b037d6ac3e0799d5a -->
