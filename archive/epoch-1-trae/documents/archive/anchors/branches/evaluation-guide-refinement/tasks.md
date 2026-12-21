# Tasks: Evaluation Guide Refinement

## Sequence

| Wave | Work | State | Closure signal |
|---|---|---|---|
| W0 | Read current guide, governing scope, prior research evidence; freeze review questions | `已完成` | Current guide and evidence report read; task boundary recorded |
| W1 [P] | Group lead runs two isolated read-only review leaves | `已完成` | Both reports returned with exact task IDs and source references |
| W2 | Main thread compares findings and updates root `EVALUATION.md` | `已完成` | Both leaves integrated; guide reorganized around conceptual relations and evidence |
| W3 | Main thread reviews claims, references, redundancy and user constraint | `已完成` | Final GN-004 observation incorporated; document-only validation complete |
| W4 | Main-thread closeout and G2 | `已完成` | Change record complete; `current-note.md` records G2=N/A reason |

## Delegation Ledger

| Node | Type | Description | Purpose / boundary | Output | Second location | Fallback | Actual task ID | State |
|---|---|---|---|---|---|---|---|---|
| Review group lead | `general` | Coordinate two independent evaluations | No product edits; delegates Leaf A and Leaf B with separate prompts and seven-item contracts | Combined findings and child task IDs | This `tasks.md` + change record | Return missing/contradictory evidence as undecidable | `ses_dc0cde780ffegkDqnm160TUTAG` | `已完成` |
| Leaf A | `general` | Identify missing project essence | Fresh architecture/practice survey; no access to Leaf B response | Missing dimensions, evidence/source pointers, counterexamples | This `tasks.md` + change record | Mark unresolved areas `当前不可判定` | `ses_dc0cb09adffelRJfuuAogT7rfC` | `已完成` |
| Leaf B | `general` | Critique guide rhetoric and agency | Inspect existing guide only as authored text, then verify factual wording as needed; no access to Leaf A response | Exact over-direction/leading/repetition risks and what should remain open | This `tasks.md` + change record | Mark subjective style claims with textual evidence | `ses_dc0cadc84ffe9ThqT0bZkDYS1u` | `已完成` |

## Test / Validation Plan

- No product behavior changes; no unit tests or MDLT are applicable.
- Document validation: source-link existence, architecture terms against primary sources, evidence-class distinctions, no user-prohibited cleanup/finalization topic, no forced verdict or literal instruction that the next evaluator must reach a particular result.
- Independent leaf reports are review inputs, not closure authority.

## Closeout

- **Engineering process**: Main thread integrated both independent reviews, applied GN-004's final diagram observation, and checked architecture wording, reader agency, references, and the requested omission.
- **Handoff state**: `已闭合`; W0–W4 complete. The final GN-004 classification remains `警示放行`, which is review input rather than closure authority.
- **Final result**: The guide and change record are complete. `current-note.md` records `G2=N/A` because this documentation-only task did not change global project state.
- **Snapshot**: `test_reports/EVALUATION_20261204_PRE_REFINEMENT.md` was preserved before the root file changed and its hash matches the recorded pre-edit value.
- **G2**: `N/A`; the main thread recorded the reason in `current-note.md`; the seven global status fields remain unchanged.

## Independent Findings Integrated

| Leaf | Task ID | Finding adopted | Treatment |
|---|---|---|---|
| A: missing essence | `ses_dc0cb09adffelRJfuuAogT7rfC` | Four causes of unavailable key information; transport/necessary/compensation hierarchy; Cortex vs presentation; factual event records vs governance closure; mechanical vs semantic validation | Compress into structural relations and evidence links, not a module inventory |
| B: rhetoric / agency | `ses_dc0cadc84ffe9ThqT0bZkDYS1u` | Categorical “misunderstanding” labels, fixed reading sequence, mandatory questions, and one-sided negative-judgment restriction steer the reader | Replace with concept/evidence map and symmetric claim boundaries |

**Group lead task ID**: `ses_dc0cde780ffegkDqnm160TUTAG`.

| Final review node | Type | Actual task ID | Scope | Result |
|---|---|---|---|---|
| GN-004 final blind observation | `GN-004` | `ses_dc09e1008ffeBAB5Z9tl5aNHXz` | Check theory/architecture terminology, source boundaries, omission and leading language | `警示放行`; observations incorporated; no closure semantics |

> Task tool envelope is the authoritative task_id source. GN-004 report body self-reported another ID; do not substitute it in the ledger.

**Topology recheck**: both leaves completed read-only work on separate review dimensions; no topology change was needed. Integration remains serial under the main thread. No product code, runtime, or shared write surface changed.
