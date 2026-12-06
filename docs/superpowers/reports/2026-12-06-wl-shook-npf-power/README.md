# NP-F power — implementation record (2026-12-06)

What each implementer and reviewer reported while building the NP-F power, hot-swap holdover
and swap marker (spec: `docs/superpowers/specs/2026-12-06-wl-shook-npf-power-design.md`; plan:
`docs/superpowers/plans/2026-12-06-wl-shook-npf-power.md`). Committed 2026-12-06 at the owner's
request so the `task-N-report.md` mentions in the code and docs resolve for anyone who clones the
repository.

| File | What it is |
|---|---|
| `progress.md` | The ledger: every task's dispatch, review verdict, fix round, **Ruling** (what was decided on the owner's behalf, why, and what it costs if wrong) and deferred minor, in order. |
| `task-N-brief.md` | Task N's requirements, extracted verbatim from the plan. |
| `task-N-report.md` | Task N's implementer report, with fix rounds appended: what changed, the evidence (commands and output), and concerns. |
| `final-fix-findings.md`, `final-fix-report.md` | The final whole-branch review's findings and the fix wave that answered them. |

Nothing in these files was measured: every figure is derived, datasheet-cited or labelled
simulated, as in the rest of the repository. Paths that pointed into a session's temporary
scratch area have been marked as not kept. Bare `task-N-report.md` mentions for N ≥ 9 elsewhere
in the code refer to the earlier Phase 3 plan's reports, which are not in this folder.
