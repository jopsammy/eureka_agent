# Tasks: EVALUATION Guide Behavior Calibration

## Sequence

| Wave | Work | State | Closure signal |
|---|---|---|---|
| W0 | Read current guide, prior review outputs, external feedback and project status | `已完成` | Current 92-line guide and cited research/status records inspected |
| W1 | Independent guide diagnosis by a read-only general leaf | `已完成` | Recommendations cite guide passages and avoid prescribing a verdict |
| W2 | Main-thread source audit and integration into `EVALUATION.md` | `已完成` | Source-grounded investigation and parallel evaluation dimensions are explicit |
| W3 | Final wording/reference check and GN-004 observation | `已完成` | Acceptance checklist complete; observations incorporated |
| W4 | Main-thread closeout and G2 | `已完成` | Change record and `current-note.md` updated with G2=N/A reason |

## Delegation Ledger

| Node | Type | Description | Purpose / boundary | Output | Second location | Fallback | Actual task ID | State |
|---|---|---|---|---|---|---|---|---|
| Guide diagnosis | `general` | Identify how EVALUATION.md can make source-led project research natural while preserving verdict independence | Read-only; do not propose a desired project verdict, fixed file order, or edits to protected/product paths | Evidence-based diagnosis and minimal text/structure recommendations | This `tasks.md` + change record | If sources do not support a claim, mark it `当前不可判定` | `ses_dc017fb8bffeGHaSDeemBIslsJ` | `已完成` |
| Final independent observer | `GN-004` | Review final source-led evidence map and verdict neutrality | Read-only; no approval/closure authority | Observations and source-boundary findings | This `tasks.md` + change record | Record unresolved source conflicts without choosing an authority by inference | `ses_dc00aadb7ffeKEaneGSrZ4ATlW` (reported by leaf; nested call) | `已完成` |

## Validation Plan

- Documentation-only; product tests and MDLT are not applicable.
- Verify that central claims have stable source pointers and that summaries are not presented as the final evidence layer.
- Verify parallel assessment axes, same-dimension comparison, and distinct statuses for unknown/inconclusive/no-effect/bounded evidence.
- Search for fixed reading-order mandates, desired-verdict cues, and explicit persuasive-purpose statements; none may remain.
- Recheck links and the pre-edit snapshot; GN-004 feedback remains non-authoritative.

## Closeout

- **Engineering process**: Main thread integrated the independent diagnosis, audited the AGENTS/default-launcher conflict and WCEA endpoint denominators, then incorporated GN-004's non-blocking observations.
- **Handoff state**: `已闭合`; W0–W4 complete. GN-004 reported `CAUTION-PASS`/警示放行 with no HARD; this is observation input, not approval.
- **Final result**: `EVALUATION.md` includes claim-led evidence routes, parallel dimensions, distinct evidence states and bounded WCEA results. All new references resolve. `current-note.md` records G2=N/A; global status fields are unchanged.
- **Snapshot**: `test_reports/EVALUATION_20261204_PRE_BEHAVIOR_CALIBRATION.md` matches the pre-edit `EVALUATION.md` SHA256.
- **G2**: `N/A`; this documentation-only task did not change global project status.
