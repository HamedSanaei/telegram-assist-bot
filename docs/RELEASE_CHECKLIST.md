# v1.1.7 Release Checklist

- [x] T105 implemented and PR #18 merged; Issue #17 closed as completed.
- [x] All four Quality jobs passed on b80797c (2,274 non-live tests per Python version).
- [x] Simulated prolonged outage, session cleanup, FloodWait and publication regressions verified.
- [x] Version metadata, lockfile, distribution and text checks passed locally; eight release-contract tests passed.
- [ ] All four Quality jobs succeed on the exact release commit.
- [ ] Tag v1.1.7, multi-platform image and GitHub Release assets verified.

Production deployment and live Telegram recovery are separate operations and are
not verified by this release checklist. Preserve existing sessions, configuration,
MongoDB/media volumes, pending jobs and ambiguous publication outcomes.

Historical v1.1.6 release and rollout evidence remains in T104 and OPERATIONS.md.
