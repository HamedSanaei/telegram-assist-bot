# T105 — Recover the operational runtime after a prolonged Telegram outage

## Status
Implementation verified by Quality CI. Live Telegram recovery and production deployment remain unverified.

## Goal
Resolve [issue #17](https://github.com/HamedSanaei/telegram-assist-bot/issues/17)
by rebuilding the runtime after known temporary Telegram failures.

## Requirements and dependencies
REQUIREMENTS.md sections 5.1–5.3, 13–16 and 18. T070, T071 and T104 are complete.

## Scope
Runtime CLI lifecycle, typed session failures, supervised shutdown, heartbeat
readiness and recovery events. Reuse existing persisted state and bounded
Telethon, operation and Docker retries.

## Out of scope
Production deployment, broader history catch-up, business workflow changes,
new dependencies, MongoDB migrations and Compose policy changes.

## Expected files and implementation notes
Update bootstrap, the User API session adapter, focused tests and operations
documentation. Back off between complete lifecycles only after successful
cleanup. Retain existing terminal exit codes and cancellation behavior.

## Acceptance criteria
- More than 20 failed startup cycles can precede automatic operational recovery.
- Indefinite runtime recovery is limited to positively identified transient
  Telegram failures, including unexpected clean disconnects classified as
  transient. Ambiguous `AuthKeyNotFound` errors and unknown failures keep
  bounded Docker recovery and may exhaust its restart budget. Confirmed
  terminal failures keep their existing exit contract.
- The existing history recovery window is unchanged. Older posts can fall
  outside automatic catch-up after a longer outage.
- Each lifecycle drains its tasks and releases the session before another starts.
  Stabilization resets backoff only after five minutes of operational readiness.
- The existing heartbeat indicates operational readiness and becomes inactive on
  shutdown. A process reuses its heartbeat record across recoveries.

## Required unit and integration verification
Fake-session lifecycle, disconnect, cleanup, cancellation, backoff and exit-code
tests. Run the non-live suite with local MongoDB, covering native scheduling,
uncertain publication, ingestion checkpoints, heartbeat and deployment contracts.

## Verification commands
- uv run --python 3.12 pytest -m "not live"
- uv run --python 3.12 ruff check .
- uv run --python 3.12 ruff format --check .
- uv run --python 3.12 mypy src tests scripts
- uv lock --check
- uv run --python 3.12 python scripts/check_text_integrity.py --all
- git diff --check
- uv build --no-build-isolation and python scripts/check_distribution.py

## Documentation and definition of done
Update OPERATIONS, ARCHITECTURE, CODE_MAP, ROADMAP and STATUS. Record local
verification and any unavailable deployment checks. Push a draft PR for review.

## Verification results
- Windows Python 3.12 with local MongoDB and Git Bash: 2,241 passed, two Linux-only
  boot cases skipped, three live cases deselected. On the first run, the Windows
  Bash shim could not run the menu fixtures and one media-history poll timed out.
  Both passed on the final rerun, including the full media and menu suites.
- Linux (WSL) Python 3.12: 35 focused deployment and recovery tests passed,
  including the two boot cases, with three live cases deselected. A supplemental
  full Linux run from an archive encountered missing Git metadata in the
  repository-policy tests and a timeout in the existing media-history test.
- Effective three-file Compose configuration checked with a synthetic release
  pin. Runtime keeps one replica and `on-failure:20`; the other service
  configurations match the base file.
- Ruff lint and format, mypy, lock, text integrity, staged secret scan and diff
  checks passed. The outage simulation covered 28 failed startup lifecycles,
  recovery of normal publication and idempotent history, and later disconnects.
- Wheel and source distribution checks passed after adding the runtime recovery
  module to the existing required wheel-member list.
- Live Docker tests require an isolated Docker engine/image. CI results and
  production readiness are outside local verification.

## PR #18 review follow-up
- The noninteractive session adapter distinguishes confirmed invalid authorization
  from an ambiguous `AuthKeyNotFound`. Ambiguous or unclassified failures retain
  bounded exit 3 and preserve the session. A generic transient wrapper requires a
  recognized cause.
- Both bounded startup retries and lifecycle recovery respect Telegram's
  FloodWait minimum. The startup retry override is scoped to the operational
  runtime and retains the existing maximum attempt count.
- Shutdown attempts to mark the current heartbeat stopped even if worker drain
  or AI cleanup fails. A failed stop write leaves the heartbeat to expire through
  the existing staleness window and preserves the original cleanup failure.

The review regression selection reproduced 12 failures on the previous PR head.
The updated Linux Python 3.12 suite with MongoDB 7.0.32 passed 2,274 tests
(three live tests deselected), with 90.38% total coverage and branch measurement
enabled. Ruff, mypy, lockfile, text and whitespace checks passed. The full
locked Linux secret hook passed after refreshing line numbers and metadata.
Finding identities and detector settings are unchanged. Wheel and sdist
validation and a clean wheel import passed.

## Hosted verification

All four jobs in [Quality CI on implementation commit `7819e04`](https://github.com/HamedSanaei/telegram-assist-bot/actions/runs/50988619504)
passed. Python 3.12, 3.13 and 3.14 each passed 2,274 tests with three live tests
deselected. The Docker and installer acceptance job also passed.

These automated checks exercised simulated Telegram failures and deployment
tooling. Recovery against live Telegram and production deployment remain
unverified.
