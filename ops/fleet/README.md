# Finance Production application tasks

This product owns the `pro_tasks.py` adapter. The shared `fleet-engineering` platform owns signed requests, immutable receipts, durable task journaling and PM notifications. Ordinary coding workers cannot edit this maintenance path.

The VPS owner installs a verified bundle with one explicit host binding: the existing Finance checkout, Compose project/container identities, Postgres data volume, private backup destination and the immutable adapter hash. Task parameters cannot change a path, container, URL, command or SQL statement. The executor runs as the existing application operator; no SSH key moves to the Mac and no Docker socket is mounted into an LLM agent.

Supported operations:

Git reads use a private temporary metadata view with a fixed, secret-free config.
It references the current index/refs/objects and reads only the current HEAD
value, so a later release is observed without caching an old checkout. The
source `.git/config`, hooks, permissions and credentials are untouched. This
supports the VPS layout where the checkout belongs to the operator but
`.git/config` is root-owned mode 0600. No safe.directory wildcard, root Git
service, chmod/chown or credential migration is needed. The installer root checks
only the configured origin identity in memory; the operator never receives it.
Only rev-parse, status, ls-tree and cat-file are exposed to the fixed adapter.
Git data (HEAD/index/refs/objects) must already be readable by the operator, and
the owner-installed scratch directory must be private. Linked/symlink Git
directories and unsupported modes remain blocked.

- `inspect`: checkout/branch/dirty metadata, registered service identities, migration revision, loopback health and running-container Python source hashes compared with the checkout. Checkout SHA alone is not runtime evidence. No customer SQL is returned.
- `backup`: requires the exact observed checkout baseline, rechecks it after taking the same `/tmp/rebuild-finance-prod.lock` used by deployment, checks the registered Postgres volume and creates a bounded private `pg_dump --format=custom` archive. Nonzero/timeout/invalid/unreadable output is not a valid backup. No existing backup is removed or overwritten. Receipt includes only private reference, size, checksum and verification metadata. `pg_restore --list` is a format/readability check, not a full restore rehearsal.
- `verify`: requires the candidate checkout SHA, a clean tracked tree, healthy/running services and matching backend/scheduler Python source hashes. It does not claim the admin/bot user journey has been exercised or that a release approval exists.

No deploy, migration, restart, restore, downgrade, cleanup, arbitrary shell, arbitrary SQL or broadcast is exposed. Existing approved release PR → `prod` → GitHub Actions deploy remains the deployment path. PM uses preflight/backup receipts before executing an owner-approved merge and post-release verification afterward; a successful task receipt is not itself a release receipt or PO acceptance. Corporate Production stays with its existing external owner.

## Actual deploy-identity diagnostic

Pro `inspect` deliberately uses a secret-free Git view. A successful inspect or
backup does not prove the GitHub Actions SSH user can read/write the real Git
metadata, read `.env`, authenticate Git or execute the installed deployment script.
Before presenting a release merge, also inspect that exact pipeline identity.

The existing `deploy.yml` workflow now has a manual `diagnostics_only: true` mode.
It checks out reviewed **main**, transfers only the fixed reporter/hash through
the existing SSH action, and runs metadata/Git/Docker checks without fetching,
pulling, deploying, changing permissions or reading `.env` contents. It refuses a
different configured/default project path. A noninteractive sudo probe reports
only an existing root context; it does not add a sudo grant or make the current
deployer run as root. The root probe can check only the registered Finance HTTPS
prod ref, keeping an existing embedded credential in memory and disabling
credential-helper writes. Raw URLs/stderr/secrets are never reported.

Internal PM/DevOps command after this maintenance change is merged:

```sh
env -u GH_TOKEN -u GITHUB_TOKEN gh workflow run deploy.yml --repo phuongphh/FinanceAssistant --ref main -f diagnostics_only=true
```

Wait for the exact run/head and retain its JSON evidence. `diagnostic_complete`
is not release readiness or a deployment result. Root-probe success does not
repair the ordinary SSH user's access. Prepare a narrow reviewed repair from
the evidence; do not recursively chown the product or grant arbitrary root to an
agent. Pro app remains inspect/backup/verify only. Keep the original release
approval if candidate/scope are unchanged; do not call merge a deployed release.

Before exposing capabilities, run the separate host installer, verify the actual task service, return the public registration/fingerprint to the owner for PM trust pinning, and complete a signed `inspect` round-trip. Test backup first with the isolated synthetic Postgres integration test. A live backup smoke requires the owner-authorized Finance scope and a verified target; never run a rebuild script merely to obtain a backup.

## Pinned deployment through the existing pipeline

The SSH identity is the existing non-root operator, but the credential-bearing
Git config and backup directory belong to root. The reviewed workflow uses the
already available noninteractive sudo path. It does not change ownership, expose
that credential, add sudoers rules or give Pro arbitrary shell. Pro app still
inspects, backs up and verifies; GitHub Actions performs deployment.

The deployment job checks out **main**, transfers/hash-checks the reviewed rebuild
controller, and runs it with a fixed Finance target and sanitized environment.
It does not execute the older script in the VPS checkout. Controller maintenance
is separate from the approved application release; merging maintenance into main
does not deploy the application.

For a prod push, candidate/baseline are the event's exact after/before SHAs.
Manual dispatch requires reviewed main and explicit `approved_sha` and
`expected_checkout_sha` from the release record and fresh Production inspection.
The controller requires an unchanged baseline and exact origin/prod SHA, then
takes a new nonempty gzip-checked backup **before** advancing the checkout or
stopping services. It fast-forwards only the fetched immutable object; it never
pulls a moving branch. Backup bypass, forced updates, permission repair,
automatic stale-lock deletion and deployment without exact SHAs are blocked.
The shared exclusive lock serializes deployment with Pro backup. New logs/backups
are private; previous backup/log retention is a separate operation.

Reconcile an existing lock rather than blindly removing it. Database unavailability,
failed dumps, Git/auth errors and version drift block before service shutdown.
After shutdown, failure attempts code rollback; it does not claim a restored
runtime or revert DB migrations. Gzip validation is not a restore rehearsal.
PM obtains new signed Pro verification for the candidate and checks the real
bot/admin path before reporting Released or requesting PO acceptance.

Recovery of the already approved #1075 remains candidate
`342ba202f78cfa80315f67e8427fe5184981d519`. Do not merge main into prod merely to
install the controller. Inspect/backup afresh before dispatch. The original release
approval applies only while candidate/scope match.

## Dev on the Mac Mini: `deploy.py`

Dev is the native runtime on the Mac Mini: one Git checkout with `venv/` (services), `.venv/` (tooling) and `.env`, the launchd services `com.financeassistant.backend` and `com.financeassistant.scheduler`, Postgres and Redis in Docker (`finance-postgres`, `finance-redis`), and the quick-tunnel supervisor `com.financeassistant.tunnel-dev`, which keeps `MINIAPP_BASE_URL`, the test bot's webhook and its menu button on the current public URL.

Until 2026-12-13 Dev was moved by hand (a named branch such as `deploy/1068`, or a helper that pulled moving `main`), and the delivery ledger only knew what the operator reported. `deploy.py` pins the checkout to one exact commit, detached, and measures what the running process answers. The shared platform runs its read-only `plan` and `verify` itself from the commit being deployed (host binding `deployment.dev-macmini.deploy_tool`), so a Dev batch is claimed, recorded as deployed and kept alive on measurements, not on ticked boxes.

Every command prints one JSON object and exits non-zero when it did not reach its goal. No value from `.env` is ever printed, except the on/off feature flags declared in `backend/config/dev-flags.env`.

| Command | What it does |
| --- | --- |
| `plan <sha>` | Read-only. The commit the backend serves (`/miniapp/api/version`, matched against the checkout's HEAD), migrations still to apply (read from the commit's Git objects), whether `backend/requirements.txt` changed, feature flags to switch (`flags_to_set`), and blockers: edited tracked files, untracked files in the way of the commit, more than one migration head, a database newer than the commit, an unreadable database, a `.env` problem (names only), a bot that is not, or cannot be confirmed as, the registered Dev test bot. |
| `apply <sha>` | `plan`; a `pg_dump` backup when migrations will run; the commit fetched from `--source` (a local checkout, no network) and checked out detached; `pip install` into both virtualenvs when requirements changed; `alembic upgrade head` when migrations are pending; the commit's `backend/config/dev-flags.env` written into `.env` where it differs; `launchctl kickstart -k` of backend and scheduler; then `verify` until it passes or four minutes are over. A receipt goes to `H/deployments.jsonl`. On failure nothing is undone by itself; the receipt names the way back. |
| `verify <sha>` | Read-only. `artifact` (the process serves this commit, the checkout is at it, no tracked file edited), `local_health`, `services` (both services, the tunnel supervisor, both containers), `database` (every migration of the commit applied), `isolation` (Dev's token is the registered test bot, `.env` is not Production), `public_health` (the public URL serves this commit), `webhook` and `menu` (the test bot points at the public URL). |
| `rollback <sha>` | `apply` of an earlier commit, code only. The database keeps its newer schema; restoring it is a separate data decision. |
| `resume` | After a reboot: starts the services that are still down for the commit Dev last ran and measures again. Never moves the checkout. The shared platform runs it by itself. |

`--source` is a Git checkout that has the commit (the controller checkout; only read). `--home` is the private Dev home outside Git. It holds `dev.json`, `backups/`, `deployments.jsonl`, `requirements.json` (which requirements file each virtualenv last installed completely, so a failed install is retried) and `schema.json` (what the database held after each deployment, so a code-only rollback can still be verified). `dev.json` is written once by the operator:

```json
{"runtime": "/Users/<user>/FinanceAssistant", "bot_id": 1234567890}
```

`runtime` is the Dev checkout; `bot_id` is the numeric id of the Dev test bot, so Dev can never be deployed onto the Production bot. Optional keys with their defaults: `port` (8002), `services` (the two launchd labels), `tunnel_service`, `containers` (`{"postgres": "finance-postgres", "redis": "finance-redis"}`).

`backend/config/dev-flags.env` (in the product, not protected) says which `*_enabled` settings are on in Dev. It holds only `NAME_ENABLED=true|false` lines; anything else refuses the deploy. CI fails when a flag of `backend/config` has no line there. A commit without the file changes no flag. To switch a flag in Dev, change the file; an edit of `.env` by hand lasts until the next `apply`.

The tool runs on the Mac's system Python (3.9) with the standard library only, because the shared platform copies this single file out of Git objects and runs it isolated. It never pulls a moving branch, never resets the checkout, never touches Docker volumes and has no Production code path. Production stays: approved release PR → `prod` → GitHub Actions deploy.

Required evidence beyond `verify`: the changed feature exercised through the test bot in Telegram. A healthy process is not owner acceptance.
