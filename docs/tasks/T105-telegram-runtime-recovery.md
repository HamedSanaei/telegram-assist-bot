# T105 — Recover the operational runtime after a prolonged Telegram outage

## Status
Completed locally. Production rollout and live Docker checks are separate.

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
- Only recognized Telegram transport, timeout and rate-limit failures or an
  unexpected clean disconnect recycle the lifecycle. Terminal and unknown
  failures keep their existing exit contracts.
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
