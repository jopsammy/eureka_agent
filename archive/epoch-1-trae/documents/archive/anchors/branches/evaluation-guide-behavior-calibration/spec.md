# EVALUATION Guide Behavior Calibration

## Metadata

| Field | Value |
|---|---|
| Task | `evaluation-guide-behavior-calibration` |
| State | `已闭合` |
| Scope | Refine root `EVALUATION.md` so project evaluation leads to source-grounded investigation and a fair, multidimensional assessment |
| Owner | Main thread; final integration and G2 |
| Authorized by | User instruction in current conversation |

## Purpose

Calibrate the guide after an external model returned a project assessment that relied on summaries, did not establish a fresh source-investigation trail, and framed unfinished efficacy or delivery evidence as an overall maturity contrast. The guide should make substantive investigation the natural path while leaving the eventual assessment open.

## Invariants

1. Explain Eureka Agent as a long-horizon practice paradigm, governance architecture, operating runtime, and set of product surfaces; do not reduce it to a packaged coding app.
2. Require evidence to be traced to relevant primary sources for central claims; a summary or status note is an entry point, not a substitute for source evidence.
3. Keep theory, architecture, implemented mechanisms, observed operation, empirical effect, product acceptance, and operating cost as distinct dimensions.
4. Distinguish absence of evidence, not yet measured, inconclusive evidence, evidence of no effect, and bounded positive evidence.
5. Do not prescribe a verdict, a fixed reading order, or an exhaustive file list; do not state the guide's persuasive intent.
6. Do not discuss unrelated cleanup or finalization work.
7. Modify only the user-authorized root `EVALUATION.md` and task/closeout records; no product code, public contract, rules, or unrelated anchors.

## Acceptance

- The guide points from project claims to relevant evidence classes and primary-source trails without requiring every reader to inspect every file.
- The guide presents evaluation dimensions in parallel and disallows unsupported comparisons across unlike dimensions.
- A local or unmeasured efficacy result cannot be silently converted into a global negative conclusion; the reverse overclaim is also disallowed.
- The external feedback is addressable by the guide without copying its desired conclusion into the guide.
- References resolve, and the prose contains no explicit statement of a persuasive/anti-negative purpose.
- Closeout updates the change record and `current-note.md`; record `G2=N/A` because project-wide status is unchanged.

## Closeout

- **Engineering process**: Read the prior guide and evidence, obtained an independent diagnosis, added claim-led source paths and parallel evaluation axes, then incorporated GN-004 observations on source conflicts and evidence-state semantics.
- **Handoff state**: `已闭合`. W0–W4 complete; GN-004 result was `CAUTION-PASS`/警示放行, an observation only.
- **Final result**: `EVALUATION.md` now directs central claims to relevant primary sources and separates theory, implementation, operation, efficacy, product acceptance and cost. It preserves the bounded WCEA finding, the non-detection on task success, and the documented conflict between AGENTS and the current default launcher. `current-note.md` records `G2=N/A` because project status did not change.
