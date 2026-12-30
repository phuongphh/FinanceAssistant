# CLAUDE.md — Bé Tiền (Giữ Tiền)

Source of truth for Claude Code working on this codebase.
Read this before any code changes. For implementation details, open the corresponding phase doc linked below.

Delivery rules: [GitHub workflow](docs/conventions/github-workflow.md) and [delivery contract](docs/conventions/delivery-contract.md). FinanceAssistant Dev is Mac Mini; Production is VPS. Issue Done means implementation completed, not released; do not recursively close Epic children.

**Document version:** 3.0 (compacted from v2.0 to reduce token overhead, 07/05/2026)

---

**Phase status** (auto-synced from
[`docs/current/phase-status.yaml`](docs/current/phase-status.yaml)):

<!-- BEGIN: phase-status:current-line -->
🧪 **Zalo Core Product Parity** (testing) — [detail](docs/active/phase-5.1/phase-5.1-detailed.md)
<!-- END: phase-status:current-line -->

For full roadmap, see [`docs/current/phase-status.yaml`](docs/current/phase-status.yaml).

---

## Tech Stack

| Layer | Technology |
|---|---|
| Agent runtime | OpenClaw (Node.js) → Telegram Bot |
| Backend | FastAPI (Python 3.11+, async) |
| Database | PostgreSQL 16 (Docker local) |
| Cache | Redis |
| Primary LLM | DeepSeek API (text, classify, extract) |
| Vision LLM | Claude API (OCR only) |
| Speech | OpenAI Whisper API |
| Market data | SSI/VNDIRECT (VN stocks), CoinGecko (crypto), SJC/PNJ (gold), bank-rate scrapers, RSS news |
| Dashboard | Notion (one-way read sync from PostgreSQL) |
| Package manager | pip + `backend/requirements.txt` (see note below) |

> **Package manager — reality vs. aspiration (as of 2026-05-24):**
> Production và CI hiện đang dùng **pip** với `backend/requirements.txt`. Prod server có **2 venv tách biệt**:
> - `venv/` — services (backend + scheduler chạy từ launchd plist, xem `launchd/*.plist.template`)
> - `.venv/` — tooling (alembic migration, scripts)
>
> Mỗi lần `requirements.txt` đổi phải `pip install` vào **cả hai** venv (xem `scripts/rebuild-finance-prod.sh`).
> Repo **không có** `pyproject.toml` hay `uv.lock`.
>
> **Khả năng migrate sang `uv` — nên cân nhắc khi có thời gian:**
> - ✅ *Lợi*: install nhanh hơn 10-100×, lock file đảm bảo reproducibility, gộp 2 venv thành 1 `.venv/`, bỏ rủi ro quên install vào 1 venv, modern tooling (workspace, dep groups).
> - ❌ *Chi phí*: convert `requirements.txt` → `pyproject.toml` + sinh `uv.lock`, sửa launchd plist templates trỏ `.venv/`, cập nhật `scripts/install-launchd.sh` + `scripts/rebuild-finance-prod.sh` + `.github/workflows/*.yml`, cài `uv` trên prod server, smoke test toàn bộ flow deploy.
> - 🎯 *Khi nào nên làm*: lúc cần thêm dep groups (dev/test/prod tách biệt) hoặc khi deploy time/dep drift trở thành pain point. Trước đó: giữ pip + dual venv vì đang work.

**Deprecated (V1 → V2):** Gmail API, SMS forwarding — replaced by AI Storytelling (threshold-based capture).

---

## Critical Conventions — NON-NEGOTIABLE

### Money handling
- **Always use `Decimal`**, never `float` for money
- DB columns: `NUMERIC(20,2)` for money, `NUMERIC(15,2)` for smaller amounts
- Format via `currency_utils.format_money_short/full` (e.g., "45k", "1.5tr", "1.2 tỷ")

### Multi-tenancy from day 1
- **Every table has `user_id` (UUID, NOT NULL, indexed)** — even with single user
- Business logic lives in **FastAPI backend**, NOT in OpenClaw Skills
- OpenClaw Skills are **thin wrappers** calling backend API

### Async everywhere
- All I/O (DB, API, file) uses `async/await`
- Type hints mandatory
- Pydantic for data validation
- Use Python `logging`, never `print()`

### Vietnamese localization
- All user-facing strings in `content/*.yaml` (NOT hardcoded in code)
  (enforced by `tests/test_ci/test_no_new_hardcoded_copy.py`: no file may gain Vietnamese
  string literals; a parser keyword that must stay in code ends its line with `# copy-ok`)
- Test by reading aloud — if cringy or robotic, rewrite
- "Bé Tiền" persona (Strategy V5, 12/12/2026): **gắt mà thương** — đứng về phía cái ví
  của user, thẳng và mè nheo về *hành vi* tiêu tiền (hình mẫu: cú Duolingo), NEVER
  insulting the *person* (no ngu/lười/kém/thất bại, no shaming, no threats). Ấm ngay
  lập tức với viện phí, tang, mất việc, khoản cho bố mẹ. Rules + examples:
  `docs/current/tone_guide.md` § Giọng V5.
- **Customer-facing positioning (V5):** "Bé Tiền giúp bạn giữ được tiền." Bé Tiền
  **never holds, receives or moves anyone's money** — no copy may suggest
  sending/depositing money to Bé Tiền. "Decision Engine", "GPS tài chính" and "CFO"
  may still NEVER appear in user-facing text (welcome bubbles, chart watermarks,
  briefings, share images, announcement copy). Target user per V5: 18-35 tuổi,
  hay hết tiền trước cuối tháng. See `docs/current/strategy.md`.
- **Migration note:** existing copy in `content/*.yaml` still carries the V1-V4
  voice ("không phán xét", "người đồng hành quản lý tài sản"). Do NOT bulk-rewrite
  it opportunistically — it migrates through the V5 phases. New user-facing copy
  follows V5.

### Soft delete pattern
- Never hard-delete user data
- Use `deleted_at` timestamp or `is_active` boolean

---

## Layer Contract — VIOLATING THIS BREAKS PRODUCTION

```
webhook → claim update_id → asyncio.create_task → worker → handler → service → adapter
  (≤100ms)    (Postgres dedup)                      (commit)  (logic)  (flush)  (transport)
```

| Layer | DO | DON'T |
|---|---|---|
| `routers/` | Parse HTTP, dedup `update_id`, enqueue, return 200 | Business logic, LLM call, Telegram send |
| `workers/` | Open session, dispatch, commit **once** at boundary | Business logic |
| `bot/handlers/` | Route intent, extract Telegram data, call service, format response | `db.commit()`, raw DB queries (except view-only) |
| `services/` | Business logic, **flush only**, return domain objects | `db.commit()`, direct Telegram/LLM, read env |
| `adapters/` | Transport: Telegram, Notion, DeepSeek, Claude, Whisper | Business logic |
| `ports/` | Protocol interfaces for `Notifier`, `LLM` (DI/test) | Implementation |

**Consequences:**
- LLM call in webhook path → must be background task (not block webhook response)
- Service NEVER calls `db.commit()` — caller (router/worker) owns transaction boundary
- Service NEVER imports `telegram_service` directly — use `Notifier` port via `get_notifier()`
- LLM cache key includes `user_id` by default; use `shared_cache=True` only for prompts without user data
- All Telegram updates must dedup via `telegram_updates.update_id` before processing

---

## Forbidden Actions

- ❌ Hardcode credentials, commit `.env`, expose secrets
- ❌ Use `float` for money values
- ❌ `db.commit()` in service layer
- ❌ Hardcoded Vietnamese strings in code (use `content/*.yaml`)
- ❌ Read these directories: `tests/fixtures/`, `docs/archive/`, `node_modules/`, `.venv/`
- ❌ Modify migrations already committed and applied
- ❌ Direct `git push origin main` for substantive changes (see [GitHub workflow doc](docs/conventions/github-workflow.md))
- ❌ Direct `git push origin prod` for releases — **always go through a PR** from the release/working branch (e.g. `claude/merge-prod-release-N-XXXX`) into `prod`, even when the user says "merge main into prod". Operator reviews & merges via GitHub UI. No fast-forward push to `prod` from CLI.

---

## Test & Build Commands

```bash
# Local setup (one-time) — create venv and install backend deps
python -m venv .venv
.venv/bin/pip install -r backend/requirements.txt

# Daily commands (assume .venv activated, or prefix with `.venv/bin/`)
pytest                                      # Run all tests
pytest tests/services/wealth/               # Run specific suite
pytest tests/prompts/                       # Run LLM prompt tests
ruff check .                                # Lint
ruff format .                               # Format
alembic upgrade head                        # Apply migrations
alembic revision --autogenerate -m "msg"    # Create migration
docker-compose up -d                        # Start PostgreSQL + Redis
```

> Prod deploy script (`scripts/rebuild-finance-prod.sh`) installs into both `venv/` (service) and `.venv/` (tooling). See _Package manager_ note in Tech Stack section.

---

## Documentation References

This file is a **table of contents**, not an encyclopedia. When you need detail, read:

- **Strategy & vision:** [`docs/current/strategy.md`](docs/current/strategy.md) — Strategy V5 "Giữ Tiền": vision, vòng lặp giữ tiền, persona gắt, cách giao tiếp, gates
- **Recently completed phase:** [`docs/closed/phase-5.0/phase-5.0-detailed.md`](docs/closed/phase-5.0/phase-5.0-detailed.md) — Zalo Channel Launch (done 06/09/2026, go-live prod); trước đó 4.6 Onboarding Reset (done 13/07/2026)
- **Pended phase:** [`docs/active/phase-4.7/phase-4.7-detailed.md`](docs/active/phase-4.7/phase-4.7-detailed.md) — Guardian Layer (E1 drift warning + E3 guardrail/kill-switch infra merged FLAG OFF/build dark; E2 scam-check legal-blocked). Pended 01/08/2026, nối lại sau gate G1
- **Current phase:** [`docs/active/phase-5.1/phase-5.1-detailed.md`](docs/active/phase-5.1/phase-5.1-detailed.md) — Zalo Core Product Parity (testing); sau đó [5.2 Mini App](docs/active/phase-5.2/phase-5.2-detailed.md) → 5.3 Encryption
- **Database schema:** Read latest migrations in `alembic/versions/` for current state
- **Architecture decisions:** [`docs/architecture/`](docs/architecture/) — layer contract rationale, scaling decisions
- **GitHub workflow:** [`docs/conventions/github-workflow.md`](docs/conventions/github-workflow.md) — PR conventions, sub-issue hierarchy, branch naming
- **Coding conventions:** [`docs/conventions/coding.md`](docs/conventions/coding.md) — full Python/API/security details
- **Scale roadmap:** [`docs/strategy/scale-roadmap.md`](docs/strategy/scale-roadmap.md) — Phase 1-4 scale plans
- **V1→V2 migration:** [`docs/archive/MIGRATION_NOTES.md`](docs/archive/MIGRATION_NOTES.md) — historical context only

---

## Available Subagents

Subagents in `.claude/agents/` run in isolated context windows and return concise summaries. Trust their `description` fields — Claude will spawn them when appropriate.

Quick reference:
- `code-explorer` (Haiku) — read/search/summarize files; use BEFORE making changes
- `intent-mapper` (Haiku) — map intent flow through services/templates
- `test-runner` (Haiku) — parse verbose pytest failures into compact reports
- `prompt-tester` (Sonnet) — test LLM prompts (storytelling, classification, advisory) for quality and persona
- `vi-localization-checker` (Haiku) — verify Vietnamese strings, content YAML completeness, Bé Tiền persona consistency
- `layer-contract-checker` (Haiku) — verify code adheres to layer contract above

**Note:** GitHub PR reviews are handled by Claude + ChatGPT bots — no in-session code-reviewer agent needed. Architectural decisions are made directly by main session.

---

## Phase 4.4 — Status: DONE ✅

**Status:** ✅ Implementation complete (30/05/2026). Phase 4.4 làm 5 phút đầu tiên của user mới thành trải nghiệm WOW. 3 Epics còn hiệu lực / ~12 issues.

### Shipped in Phase 4.4

- **Salutation foundation** — `users.salutation` (anh/chị/bạn), hỏi trong onboarding, thread vào mọi surface có giọng nói; user cũ fallback "bạn".
- **Screenshot onboarding** — chụp màn hình app ngân hàng → OCR → số dư → net worth ~30s, luôn có fallback gõ tay.
- **Proactive companion** — trigger empathy mới "im lặng sau onboarding", chạy qua job hourly với cooldown + quiet hours.
- **The Reading GỠ BỎ (29/05/2026)** — Reading v0+v1 phản tác dụng; đã xoá code + flag, onboarding đi thẳng goal → asset → Twin.

### Current phase

Phase 5.1 — Zalo Core Product Parity (**testing** từ 06/09/2026): code đã merge 04/08/2026 (PR #1014 media URL, #1015 renderer + button mapper + dispatcher dùng chung, #1017 hardening). Toàn bộ product chạy trên Zalo qua `ZaloContentRenderer` + `ZaloNotifier` + `content/zalo.yaml` — KHÔNG branch theo channel trong `backend/services/`. Zalo là kênh reactive-first: chỉ gửi trong cửa sổ 48h, không ZNS, proactive (briefing/empathy) ngoài cửa sổ → bỏ kênh Zalo + log. Cần `MEDIA_URL_ENABLED`, `MEDIA_PUBLIC_BASE_URL`, `TELEGRAM_BOT_URL` trên prod (đã set); đang soak parity trên user thật trước khi đóng phase. Tiếp theo: 5.2 Mini App → 5.3 Encryption End-to-End.

Phase 5.0 Zalo Channel Launch **done 06/09/2026** (go-live prod, `ZALO_CHANNEL_ENABLED=true`, `ZALO_SIGNATURE_ENFORCE=true`). Còn tồn: menu OA cấu hình tay trong OA Manager.

Phase 4.7 Guardian Layer **pended 01/08/2026** (founder decision): E1 drift warning + E3 guardrail flag/kill-switch infra đã merged nhưng FLAG OFF (build dark); E2 scam-check legal-blocked, chưa build. Nối lại khi gate G1 pass. Trước đó đã done: 4.5 Decision Engine Foundation (10/07/2026), 4.6 Onboarding Reset (13/07/2026).

Detail: [`docs/active/phase-5.1/phase-5.1-detailed.md`](docs/active/phase-5.1/phase-5.1-detailed.md) · [`docs/closed/phase-5.0/phase-5.0-detailed.md`](docs/closed/phase-5.0/phase-5.0-detailed.md) · [`docs/active/phase-5.2/phase-5.2-detailed.md`](docs/active/phase-5.2/phase-5.2-detailed.md) · [`docs/active/phase-4.7/phase-4.7-detailed.md`](docs/active/phase-4.7/phase-4.7-detailed.md)

## Active Breaking Changes

(None currently — Phase 4.7 Guardian Layer builds dark, flags OFF; Zalo 5.0/5.1 là channel mới, additive, sau flag `ZALO_CHANNEL_ENABLED` + `MEDIA_URL_ENABLED`)

When breaking changes are active, list them here with migration path. Move to `docs/archive/` once complete.

---

## When You Discover Design Issues

If implementing reveals a design flaw in this CLAUDE.md or referenced docs:

1. Note the issue inline in your response: `<!-- DESIGN ISSUE: ... -->`
2. Don't silently work around it — surface it to the user
3. Suggest fix or escalate

This file evolves. If a rule fires twice for the same problem, add a note. If the rule never fires, consider removing it.

---

*Document version: 3.0 — compacted to reduce token overhead*  
*Last major update: 07/05/2026 — refactored from 1,340 lines to ~190 lines*  
*Update only when architecture rules change*
