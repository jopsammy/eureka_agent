# Topology: EVALUATION Guide Behavior Calibration

## Work Graph

```text
Main thread: inspect current guide, external feedback, prior evidence and source map
  ├─ General leaf: independently inspect how the guide can induce source-led investigation without steering the verdict
  └─ Main thread: integrate the review into EVALUATION.md and verify the resulting evidence map
       └─ GN-004: independent observation of the final guide and its claim/evidence boundaries
Main thread: update change record and current-note G2
```

The leaf is read-only and returns recommendations plus textual evidence. The main thread owns the root-document integration. GN-004 is a later independent observer, not an approval gate.

## Conflict / Dependency

| Work | Depends on | Write surface | Relationship |
|---|---|---|---|
| Guide diagnosis | Current guide, prior reviews, user-provided feedback | None | Read-only leaf; independent of main-thread integration |
| Source/evidence audit | Current guide, deep research evidence, current project status | None | Main-thread verification; used to keep examples factual |
| Integration | Diagnosis and source audit | Root `EVALUATION.md` | Serial, main-thread owner |
| Independent observation | Final `EVALUATION.md` | None | After integration; findings are input, not closure authority |
| Closeout | Final checks | Change record, task anchors, `current-note.md` | Serial, main-thread role |

No runtime, shared schema, or product write surface is involved. No tests or services are to be run for this documentation-only task.

## Review Focus

- Lead the reader from a claim to the evidence source that can establish it, rather than substituting an already-composed conclusion.
- Separate maturity dimensions and preserve the project's declared object and scope as the comparison baseline.
- Avoid fixed reading lists and verdict cues; do not suppress relevant negative evidence.

## Closeout

- **Engineering process**: The read-only general leaf completed diagnosis; the main thread integrated it, audited the AGENTS/default-launcher conflict and WCEA analysis, then received a GN-004 observation.
- **Handoff state**: `已闭合`. The serial integration/verification path remained appropriate; no topology change was needed.
- **Final result**: Source-grounded guide revision and evidence records are complete. No runtime, product code, or contract changed; `current-note.md` records G2=N/A.
