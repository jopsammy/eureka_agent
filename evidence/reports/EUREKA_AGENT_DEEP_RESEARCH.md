# Eureka Agent Deep Research Evidence

> Scope: read-only architectural and engineering research requested on 2026-12-03. This file records delegated task identities, their independently produced findings, and the main-thread verification boundary. It is not a product test result.

## Process

- Read the controlling project instructions, README, current-note, six-draft architecture plan, and engineering module topology.
- Enumerated current module directories and inspected the 2026-12-03 f43 startup-runtime and WCEA prompt-ablation records.
- Delegated two isolated read-only research units; neither was permitted to edit files, start services, or run tests.
- Main-thread verification and synthesis were followed by a GN-004 independent observation.
- Governance submission `eurekaagent-deep-research-gn004-20261203` was rejected by the current chatbox runtime (`madoka_inactive`); the equivalent `task(subagent_type="GN-004")` route was used.

## Task Ledger

| Work unit | Type | Actual task_id | Scope | Status |
|---|---|---|---|---|
| Architecture and governance | general | `ses_dc7e7f7baffeYl7lCFonpJ77W1` | Papers, six-draft, U1-U5' code/config/tests | Returned; main-thread source recheck completed |
| Runtime and product evidence | general | `ses_dc7e7e47bffejVvaMakgFh6H7k` | Prokaryon, Cherry integration, f43, WCEA, modules 8-16, reports | Returned; main-thread source recheck completed |
| Independent assessment | GN-004 | `ses_dc6ebc232ffeq0s9cG8H9qwH4V` | Blind critique of synthesis, scope and evidence boundaries | Returned; findings incorporated; no approval/closure semantics |

## Preliminary Findings From Research Leaves

### Architecture and governance

- The design separates ability execution from continuity, authority control, and independent observation; it treats governance as runtime constraints, not only prompt instructions.
- Source locations identified by the research leaf include:
  - `modules/模块3_控制面闸门/madoka_compiler.py` and `u3_control_plane_gate.py` for permission-rule compilation/evaluation.
  - `modules/模块1_治理事件日志/u1_governance_ledger.py` for append-only governance events.
  - `modules/模块2_状态投影引擎/u2_state_projection.py` for checkpoint projection/reconstruction.
  - `modules/模块4_契约与校验器/u4_contract_validator.py` for contract and handoff validation.
  - `modules/模块5_独立评测调度/u5_review_scheduler.py` for review-context assembly and feedback routing.
- Boundary cases reported for main-thread verification: U5' has a placeholder module directory while related behavior is distributed across U0/U3; U0 has direct-write fallback if Homura dispatch fails; GN-004 path protection evidence is explicit for protected paths, not a universal OS sandbox.

### Runtime and product engineering

- The leaf reports independent modules and thin Cherry integration for IDE, watcher, blackbox, cluster-tree, anchor-contract, and TUI surfaces; exact source and test/report references require main-thread validation before final claims.
- f43 P1 coordinator is opt-in with `EUREKA_LAZY_RUNTIME` disabled by default and unimplemented kernel/bridge providers; its unit/contract tests do not mean the new startup path is live by default.
- WCEA records a preregistered, paired `deepseek-flash` experiment, 316/320 completed runs, a task-level blocked count, and an independent recalculation of the main endpoint. Its stated scope is mini-harness + Windows PowerShell, not the full Eureka runtime.
- A reported WCEA discrepancy needs explicit treatment: the preregistration text describes 12 families with 13-14 variants, while the generated set uses 16 families x 10 instances. The total n remains 160/arm, but the family-level exploratory analysis must respect the deviation.
- f29/f44 program-level closure must remain distinct from full technical closure and product distribution; open residuals are task-specific evidence, not an overall score by themselves.

## Verification Boundary

- Task IDs above are copied verbatim from task-tool results.
- Neither research leaf ran tests or started a runtime.
- The main thread did not re-execute WCEA's independent verifier or the cited module test suites; GN-004 also did not run tests or services.
- The final evaluation distinguishes documented claims from source-confirmed behavior and executed evidence.

## Main-Thread Source Verification

### Runtime and architecture

- The current launcher selects `prokaryon` by default and requires an explicit legacy flag to use the old OpenCode kernel (`start_dev.py:5-19,99-110`). It starts the clean-room execution server from `modules/模块i_EurekaProkaryon/session/server.py`; this is source-visible production routing, not only a benchmark branch.
- Prokaryon is a multi-plane kernel, not just an HTTP wrapper. `session/server.py:104-167` constructs a truth-write gateway, process pool, router/controller, and autoscaler; `event/store.py:14-21,82-115` specifies a single-writer append-only event ledger with explicit errors; `event/lease.py:8-20,73-117,122-148` enforces monotonic fencing tokens and rejects stale owners.
- The new kernel assembles `.eureka/rules`, skills, prompt segments, agent profiles, and per-session workspace roots (`session/prompt_assembly.py:1-19,354-419`; `session/skills.py:1-10,90-135`). Prompt assembly uses a metadata-fingerprint cache; it invalidates when source files or skill inventory change. This is a concrete runtime capability, and supports the project's self-hosting direction.
- The F701 E2b report does not support a blanket superiority claim: E2's initial wrong 175.5x headline was retracted after GN-004 findings, W2 real-model stop latency initially regressed 4.19x, and the follow-up AR1 fix reports a 1.75x lower p50 than pristine OpenCode. The latter is based on only 5 recorded latency samples per arm; p95 is 279.9ms and the report deliberately does not claim statistical significance (`E2_REPORT_v2.md:5-19,35-44`; `E2B_REPORT.md:91-102,165`). N=50/100 capacity points are explicitly not scaling claims because baseline denominators collapse (`E2B_REPORT.md:235-256,404-409,459-487`).

### CUI / sparse checkpoint control

- CUI is a runtime governance sub-system, not merely a research folder. The current launcher defaults to F1-v2/B4 and has a product spawn function (`start_dev.py:2305-2309,2367-2399,6043-6056`). W81 separately probes that exact `start_dev._spawn_cui_producer` path and checks its default arm/architecture (`E15/w81_b4_e2e.py:10-18,544-565`). W83's live prompt-drive path, however, starts `u0_cui_producer` directly with `subprocess.Popen`; it verifies real shared-kernel/bridge producer behavior, not the same end-to-end product launch path (`E15/w83_mdlt.py:180-211`). Together these support default wiring plus live producer behavior, but should not be described as one full `start_dev`-launched E2E. W100 adds bounded watchdog/restart and operational status/error logs (`E15/CLOSEOUT_W100.md:6-28`; `E15/PRODUCER_WATCHDOG_W100.md:13-38,63-87`).
- Claim limits are explicit: the risk proxy is not the true disaster probability; actual O5 improvement remains model-conditional and statistically unsettled. The current closeout records real n=30 effect estimates with confidence intervals crossing zero and a human decision not to pursue an unidentifiable effect size (`E15/CLOSEOUT_W100.md:3-5,30-42`). The sub-system is operationally integrated; its claimed efficacy is not thereby proven.
- B4's headless real-path performance report measures p99 median ratio 1.0814 and pooled 1.1103 versus native, while disclosing two of five runs above 1.2x, maximum 1.3508, learner CPU ~97% of one core, and no full Electron UI validation (`E15/MDLT_PERF_B4_W83.md:18-19,93-121,154-170`).

### Experiment and engineering practice

- WCEA is evidence of disciplined model/tool research alongside dogfooding: it uses paired instances, hash-randomized arm order, blind-map labeling, real `deepseek-flash` calls, PowerShell tools, explicit BLOCKED handling, and a separate blind recalculation (`PREREG.md:99-125`). In 320 attempts, 316 completed; the call-level primary analysis uses 1043 calls from all 316 completed runs, while paired secondary tests use 156 complete pairs (`analysis/report.md:13-24`). The independent report records identical primary point estimates (120/514 vs 97/529; -5.01pp) and matching secondary outcomes, but the two reported bootstrap CIs differ slightly (`INDEPENDENT_VERIFY.md:3-5,25-63,67-87,179-212`). The independent verifier scripts were in `%TEMP%`, not retained in the repo; this main thread did not rerun them. The primary conclusion is therefore supported by the recorded independent report, not freshly reproduced here. The main report limits the causal result to the mini-harness and says it does not establish effects in Eureka's runtime (`analysis/report.md:166-177,223-228`).
- The frozen evidence-tree copy `test_reports/wcea_20261203/PREREG.md` still has “待填” fields for freeze metadata, run results and the execution task ledger, while the source design/experiment record and hashes contain the actual freeze and append-only result history (`PREREG.md:360-451`; `.trae/documents/20261203_模块0_Windows提示词消融实验.md:350-420`). This is a provenance/packaging gap in the frozen copy, not evidence that no preregistered design or experiment existed.
- The task-family allocation differs from the initial plan text (12 families x 13–14 variants vs actual 16 x 10); the design record and analysis record the deviation. It does not change total n=160/arm or pooled primary counts, but limits confirmatory interpretation of family-level exploratory results (`PREREG.md:131-152`; `tasks/README.md:29-48,92-113`; `20261203_模块0_Windows提示词消融实验.md:409-420`).
- Startup optimization is measured but its target is not met: latest warm p50/p95 = 64.1/73.4 s and cold = 40.8/44.5 s; the authorized targets are 20/25 s warm and 24/31 s cold. A large warm tail was traced to main-process replay/logging, while a ~3 s renderer probe was delayed in the observation path. The report preserves `UNDECIDABLE` where instrumentation was contaminated (`f43/speed/WARM_FIX.md:10-20,40-67,90-97`; `f43/speed/FINAL.md:8-13,25-51,82-91`).

### Additional product surfaces

- Beyond the core kernel, the project has distinct owned surfaces: module 8 IDE panel, module 9 watcher host, module 10 blackbox, module 12 cluster tree, module 13 anchor validator, module 14 CUI, module 15 generated soundscape assets, and module 16 Rust TUI. The topology explicitly separates these ownership/build boundaries; module 12's contract prohibits importing Cherry stores into its domain (`工程目录拓扑.md:48-85,115-120`; `模块12/R0_CONTRACT.md:6-16,45-66,68-98`). Product integration breadth is real, while individual sub-surface human acceptance remains different per module.
- Module 13's validator is deterministic and explicitly does not judge semantic truth or produce `SUPPORTED`; it mechanically validates anchor/evidence legality (`modules/模块13_Homura-s-gun锚点契约/validators/README.md:1-6,68-106`).
- Module 14's CUI is active runtime machinery; module 15 is a separate generated soundscape asset package whose human listening approval remains open (`modules/模块14_崔判官系统/README.md:3-20`; `modules/模块15_音景资产/README.md:1-6,128-156`).

### Provenance and evidence quality

- `current-note.md` records `V=0` (no Git commit baseline), with file-level snapshots as the recovery path (`current-note.md:51-52`). The present assessment can verify workspace files and retained hashes/run evidence, but cannot bind all findings to a committed source revision. This is an auditability/provenance limitation, not evidence that the implementation did not occur.

## Source-of-Truth Drift

- **Kernel route:** the six-draft and root `README.md:52-55` / `AGENTS.md §4.4` describe the original OpenCode-carrier architecture. F701 later deliberately selected a clean-room Prokaryon (`.trae/specs/eureka-prokaryon/STRATEGY.md:9-21`; `start_dev.py:5-19,99-110`). The implementation transition is evidenced, but top-level architecture sources have not been synchronized; this is evolution plus source-of-truth drift, not evidence that the original decision was accidental.
- **Module inventory:** `.trae/specs/工程目录拓扑.md:18` still states 16 module directories and does not enumerate `模块i_EurekaProkaryon`, `模块14_崔判官系统`, or `模块15_音景资产`; the actual `modules/` tree contains these products.
- **Prokaryon README:** `modules/模块i_EurekaProkaryon/README.md:14-25` says “no runnable implementation” and presents `server.py` as a planned entry, while the source file has a live `build_runtime()` / `serve_forever()` executable path (`session/server.py:104-167,231-292`), the launcher selects it by default, and the module README itself describes later A1 implementation in `A0_ARCH_PACKAGE.md:208-249`.
- **CUI history:** `VISION.md §7` includes a historical “not wired” statement, while later dated sections, module README, W100 closeout, and current launcher establish the current default-on integration. These sources must be read by date and authority, not flattened.
- **Governance enforcement boundary:** the six-draft explicitly leaves OS-level execution isolation outside MVP (`六稿.md:424-430`). GN-004 deny coverage is explicit for protected paths, while non-protected paths intentionally have no blanket `write * deny` (`test_gn004_permissions.py:128-154`). Homura has a distinct configured agent in the normal path, but U0 explicitly falls back to direct anchor write if Homura spawn/prompt fails (`u0_governance_consumer.py:918-931,1013-1030`). U5' also remains a `.gitkeep` placeholder in the topology (`工程目录拓扑.md:42-43`). These are material boundaries of runtime-enforced authority: protected-path enforcement and fail-operational recovery are not equivalent to universal OS sandboxing or an exception-free sole-writer invariant.

## GN-004 Independent Observation

- Governance route attempt: `governance_submit` returned `madoka_inactive` for submission `eurekaagent-deep-research-gn004-20261203`; no governance transaction was accepted.
- Equivalent independent route used: `task(subagent_type="GN-004")`, actual task id `ses_dc6ebc232ffeq0s9cG8H9qwH4V`.
- GN-004 observation category: **警示放行**. This is an observation classification, not a pass, closure, or approval.
- **Correction applied:** W83 does not exercise `start_dev._spawn_cui_producer`; W81 contains the separate product-spawn probe. The evaluation now treats wiring and live producer behavior as two different evidence claims.
- **Scope refinement:** distinguish necessary-condition theory from proof of sufficiency; describe the 102-hour result as historical AC V6/TRAE practice, not current Eureka runtime validation; state WCEA's analysis units, blocked imbalance and non-retained temp verifier scripts; disclose Homura's fallback, GN-004's path-specific denial and OS isolation being deferred.
- **Severity restraint:** source-of-truth drift is confirmed, but this observation did not establish that it has caused an incident or that it outranks other engineering risks. The report labels severity as a judgment rather than a demonstrated outcome.

## Final Evaluation

Eureka Agent is best evaluated as a **self-applied, engineering-owned long-horizon agent paradigm and an evolving governed runtime**, not as a conventional coding chatbot or as one packaged desktop product. Its distinctive contribution is to start from a structural account of long-horizon work: the next checkpoint can require information that does not yet exist, so stronger single-turn reasoning alone cannot guarantee continuity. It then turns that idea into an engineering system: AC supplies contracts, anchors, checkpoints and handoff; Eukaryon separates deterministic enforcement, state/contract authority, independent observation and human value decisions; Prokaryon supplies an execution core with explicit event truth, leases/fencing and rebuildable read models; CUI explores sparse checkpoint placement while preserving fixed governance anchors. Around those primitives, the project has separate IDE, watcher, blackbox, cluster-tree, anchor-validation, generated soundscape and TUI surfaces. These are connected parts of one project, not a collection of unrelated features.

The central evidence is not that every theoretical claim has been externally proven. It is that the paradigm is being used to construct and govern its own long-running engineering environment, with real failures, corrections, experiments and acceptance boundaries feeding back into the system. The AC technical report presents the 102-hour V6/TRAE case as a historical practice report: it records six days, 16+ judging iterations and independent mathematical review, and explicitly limits the case to mechanism demonstration rather than universal or current-Eureka proof (`AC技术报告/CN/sections/08_case_study.tex:4-6,27-38,107-115`). Eureka's Prokaryon, WCEA, E2/E2b and F38-B provide additional, differently scoped evidence. For the claim that the framework has moved into sustained engineering practice and is being applied to its own development, this is direct evidence, not merely a design promise. It is not, by itself, proof that every external project or model will obtain the same benefit.

My overall assessment is that Eureka Agent has **high architectural coherence and unusually deep engineering operationalization for its target problem**. The original complaint that it looked like a merely immature product prototype was a category error: it used packaging and target-machine completeness as a proxy for the value of a long-horizon governance system. A better assessment keeps several axes separate:

- **Paradigm and architecture:** strong. The project has an explicit theory of when long-horizon structure is needed and an architecture that separates execution, event truth, projections, authority, independent observation and human decisions. The theory explicitly presents necessary structural conditions, not a sufficient performance theorem, and limits applicability to tasks whose key inputs cannot be statically folded (`长程实践/CN/sections/07_conclusion.tex:45-53`).
- **Engineering practice:** substantial and real. The runtime is used by the project itself; Prokaryon is the current default core; AC governance organizes its development; tests and experiments include red-first checks, live paths, explicit BLOCKED/UNDECIDABLE, and correction of mistaken results. This is materially stronger evidence than a design-only proposal.
- **Capability evidence:** deep but scoped. Examples include Prokaryon default startup with a durable/fenced event plane, F29 engineering-root/rules hot-loading, F44 local-runtime paths, F38-B default F1-v2/B4 controller and watchdog, and a preregistered Windows prompt experiment. Their boundaries remain local to each test and claim.
- **Effectiveness and product acceptance:** not universally settled. CUI's real O5 value comparison remains statistically inconclusive; E2b's latency comparison is small-sample; N=50/100 does not prove a scaling curve; f43's startup target remains unmet; some UI/package/human-signoff work remains open. These delimit particular claims; they do not negate the paradigm or the demonstrated implementation work.

The project has intentionally used OpenCode and Cherry as carriers in the original architecture, then deliberately evolved toward the clean-room Prokaryon kernel. That is a substantive architectural transition with human-ratified planning, not an accidental inconsistency. The concrete issue is that the transition has not been synchronized across all top-level architecture documents, module topology and Prokaryon README. Governance cost should likewise not be inferred from document volume: this pass found no measurement showing that it is too heavy or costless under modern LLMs. The correct question is whether the extra constraints and context reduce long-horizon failure enough for their cost in the workflows they target.

F38-B's own boundary is especially important: the system can be operationally integrated while the strategy's claimed benefit remains unproven. The closeout says F1-v2/B4 is default-on and the operational surface is hardened, but real O5 effects are small/inconclusive and the human decision was not to chase an unidentifiable effect size (`CLOSEOUT_W100.md:3-5,30-42`). W83 confirms a headless real-path drive and B4 process behavior, while W81 is the separate product-spawn probe; neither should be overstated as a full Electron end-to-end acceptance (`w81_b4_e2e.py:10-18,544-565`; `w83_mdlt.py:180-211`).

The key unresolved engineering concern found here is not that governance is “heavy,” but whether all of its claimed authority boundaries are equally strong in every failure path. For example, OS sandboxing is explicitly outside MVP; GN-004 denies protected resources but is not a universal filesystem sandbox; and Homura spawn failure has a documented direct-write fallback. These look like intentional operability/boundary choices, but the system's claims should remain specific to the enforcement actually present. Separately, source-of-truth drift can mislead future contributors; this pass did not establish that it has already caused an incident or that it is the highest-severity risk.

**Final verdict:** Eureka Agent is a serious and unusually self-consistent long-horizon engineering project that has crossed from framework theory into a functioning, self-applied runtime with multiple real product capabilities. Its standout strength is the closed feedback loop between theory, governance architecture, implementation, hostile measurement and correction. Its evidence supports the existence and operation of those mechanisms far more strongly than it supports universal gains in task success or broad performance superiority. The right judgment is therefore neither “just a prototype” nor “the theory is proven”: it is an original, deeply practiced paradigm with substantial runtime realization and deliberately bounded empirical claims.

## Closeout

- GN-004 observations were read and incorporated as evidence-boundary corrections; they do not act as approval or closure.
- Main-thread corrections distinguish product spawn (W81) from producer live drive (W83), report recorded independent WCEA recalculation separately from analysis rerun in this pass, and retain unresolved runtime boundaries.
- Paired engineering handover: `.trae/documents/20261203_模块0_EurekaAgent深度调研.md`.

## Evidence Limits

- No unit/integration suite, WCEA verifier, or live runtime was executed in this research pass; report values below are source/report facts, not fresh measurements by the current main thread. The leaf-D verifier scripts are in `%TEMP%`, not in the repository evidence tree.
- Two general research leaves returned independent summaries; exact file/source claims above were then checked against the cited documents and code where noted.
- The two delegated task IDs are exact task-tool results and are recorded in the paired `.trae/documents` task record.
