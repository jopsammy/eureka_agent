# Topology: Evaluation Guide Refinement

## Work Graph

```text
Main thread (global owner; does not pre-frame leaf conclusions)
  └─ Review group lead (general subagent; shared output owner)
       ├─ Leaf A: fresh architectural/practice survey; identify missing essential dimensions
       └─ Leaf B: rhetoric/reader-agency critique of current EVALUATION.md
  └─ Main thread: compare findings → revise EVALUATION.md → factual/citation check → G2
```

The two leaves share one output consumer and current document baseline, so they sit under a subagent group lead. Their prompts must be independent: Leaf A must not receive Leaf B's findings, and Leaf B must not receive Leaf A's findings.

## Conflict / Dependency

| Work | Depends on | Write surface | Relationship |
|---|---|---|---|
| Leaf A survey | Current `EVALUATION.md`, project sources | None; read-only | Parallel with Leaf B |
| Leaf B critique | Current `EVALUATION.md` | None; read-only | Parallel with Leaf A |
| Main integration | Both reports | `EVALUATION.md`, change record, current-note | Serial after both leaves |
| Prior-version preservation | Existing `EVALUATION.md` | `test_reports/EVALUATION_20261204_PRE_REFINEMENT.md` | Exact copy created before root replacement |

No shared runtime, schema, or product write surface. Resource preflight passed at plan time; leaves must not launch services or tests.

## Review Focus

- Leaf A tests whether the guide omits core system relationships, theory-to-engineering links, historical evolution, domain-specific contribution, or important counterexamples.
- Leaf B tests whether the guide is leading, overlong, defensive, repetitive, overly checklist-driven, or gives the next evaluator conclusions instead of interpretive tools.
- Neither leaf edits the guide. The main thread retains source-of-truth integration and final wording.

## Reconsideration Trigger

If either leaf finds a source conflict that changes an architectural claim, stop integration at that claim, inspect the cited primary sources, and reflect the conflict as a bounded interpretation rather than silently choosing a side.

## Closeout

- **Engineering process**: The two independent leaves completed their separate review scopes; the main thread integrated both and handled the final GN-004 diagram observation serially.
- **Handoff state**: `已闭合`. No topology change was needed; the same integration owner and serial write path remained appropriate.
- **Final result**: Final guide and evidence updates are recorded in `EVALUATION.md`, `tasks.md`, `checklist.md`, `note.md`, and the change record. `current-note.md` carries the G2 result.
