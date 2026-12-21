# Handoff Note: EVALUATION Guide Behavior Calibration

## Engineering Process

The user corrected the previous response: the issue is an actual behavior failure, not an invitation to defend the model's wording. The task is to make `EVALUATION.md` support substantive project investigation and fair evaluation without telling readers what verdict to reach or stating a persuasive purpose.

## Handoff State

State: `已闭合`. W0–W4 are complete. The previous `evaluation-guide-refinement` task is closed; this follow-up is separately closed as a response to the new behavior-calibration requirement.

## Current Result / Next Entry

The existing guide, current-note and prior deep research report were re-read. A read-only general leaf (`ses_dc017fb8bffeGHaSDeemBIslsJ`) found that claims had links but lacked a compact claim-to-evidence map, and that self-practice claims had fewer direct evidence paths than neighboring implementation claims. Main-thread source audit confirmed a current conflict between AGENTS §4.4 and the default Prokaryon launcher, and verified WCEA main/secondary endpoint sample sizes.

## Diagnostics

The motivating behavior is treated as real as directed by the user. The investigation targets the guide's source-navigation affordances and evaluation structure, not whether the external model's wording was defensible. The leaf found textual navigation gaps but could not establish causal effects from the guide alone. Integration improves evidence reach without encoding a desired verdict.

Final GN-004 observation was obtained through the read-only leaf's nested Task route after its governance route was unavailable. The observer reported task ID `ses_dc00aadb7ffeKEaneGSrZ4ATlW`; the root-visible general leaf task ID is `ses_dc017fb8bffeGHaSDeemBIslsJ`. GN-004 found no HARD and categorized the observation `CAUTION-PASS`/警示放行. Findings were: identify the AGENTS §4.4 vs `start_dev.py` default-core conflict; distinguish `BLOCKED`, `UNMEASURED` and `UNDECIDABLE`; clarify WCEA's call-level primary endpoint versus its paired secondary endpoint. These were source-checked and incorporated. The review did not rerun measurements or resolve the policy/source-of-truth conflict.

## Closeout

- **Engineering process**: The revised guide presents primary-source paths by claim, parallel evaluation dimensions, precise evidence states and scoped empirical examples; final independent observations and path checks were incorporated.
- **Handoff state**: `已闭合`. No product code, contract, configuration, runtime, or global status changed.
- **Final result**: GN-004 observation remains non-authoritative; task/checklist records carry its reported ID and findings. `current-note.md` records G2=N/A with reason.
