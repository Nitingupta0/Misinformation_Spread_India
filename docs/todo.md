# TODOs — NetSentry Merge

Tracking file synchronized with verified repo state on 2026-08-13.
Legend: [x] complete, [~] in progress, [ ] pending.

---

## Completed in This Verification Cycle
- [x] P8.1 — Full capstone test suite run (`100 passed, 0 failed`)
- [x] P8.2 — Seeded server startup verified
- [x] P8.3 — Health endpoint verified
- [x] P8.4 — Stories endpoint verified
- [x] P8.5 — Dashboard startup/render path verified
- [x] P8.6 — Detection payload fields verified (`tgnn_score`, `virality_score`, `cib_detected`)
- [x] P8.7 — Baseline training entrypoint fixed and verified
- [x] P8.8a–P8.8e — Archive and cleanup steps verified
- [x] P8.9 — Documentation synchronized to validated evidence

## Remaining
- [~] P8.10 — Final signoff/tagging strategy
	- Scoped commits created:
		- Outer repo: `2449cb6`
		- Nested repo (`capstone`): `fc00316`
	- Pending decision: apply `post-merge` tag in outer repo only, or both repos.

## Optional Post-Plan Follow-up
- [ ] Reconcile any additional unstaged/unrelated workspace changes into separate commits.
- [ ] Push commits/tags to remotes once final tagging scope is approved.
