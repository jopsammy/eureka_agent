# manifest · f38b_b4_f1v2_mdlt v1.0.0

> B4 (independent-process learning) + F1-v2 product default arm, headless producer
> real-stack machine-driven live test (channel B). Drive = real bridge prompt
> injection -> real u0_cui_producer --f1-arch b4 consumes real SSE frames ->
> per-ring judgement of step: points / learner activity. No Cherry UI (headless).

```yaml
manifest:
  recipe_id: "f38b_b4_f1v2_mdlt"
  version: "1.0.0"
  applies_to: "B4 independent-process learning + F1-v2 product default arm, headless producer end-to-end live test on the real shared kernel/bridge"
  phases:
    P0:
      steps:
        - "target identity: kernel healthz 200 (role=executor, ready=true) and pid == 23336 LISTEN owner; bridge healthz 200 and kernelBaseUrl port == kernel port"
        - "port reconcile: kernel LISTEN owner / bridge LISTEN owner / bridge.kernelBaseUrl agree; record owner pids"
        - "agent API: kernel healthz 200; bridge healthz 200 or data-path session create 200 (headless: no /v1/agents)"
        - "provider/model: bridge kernel_backend.health true + hsg.leaf_provider wired; inject model deepseek-v4-flash (= task deepseek-flash, Cherry-deepseek); proven by real session create"
        - "input port (headless variant): bridge POST /api/session + POST /api/session/{id}/prompt; route_agents recorded headless_producer (not masquerading as UI PASS)"
        - "resource: free_mb >= 6144 and adapter/child rss < 1024"
        - "write preflight.json; any essential check false -> BLOCKED and no injection"
      evidence: ["preflight.json", "selfcheck.json", "cmd.json", "progress.txt", "resources.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.verdict == PASS and essential checks (kernel_healthz_ok / create_session_200 / resource) true"
        - "target identity: kernel_healthz_ok true and kernel_pid_matches_listen_owner true"
        - "provider_model_create_ok true (a real session was created with the model)"
        - "resource: avail_mb >= 6144 and rss_mb < 1024"
    P1:
      steps:
        - "after P0 pass: create real session via bridge POST /api/session {agent:eureka, model:deepseek-v4-flash}"
        - "launch real u0_cui_producer --f1-arch b4 --arm F1-v2 (dense v2 snapshot only improves step observability; arm/arch stay product default b4)"
        - "bridge POST /api/session/{id}/prompt injects a real prompt (writes + non-zero bash + read); poll readback after each action"
        - "window waits: prompt 200 / tool.result count rises / boundary; 30s no progress => STALL"
        - "write PROGRESS heartbeat per action (timestamp + elapsed)"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl", "raw_f1v2.jsonl"]
      pass_criteria:
        - "prompt_status == 200 and tool_results_seen >= 1"
        - "raw capture row count grows with probing (observation actually happened)"
    P2:
      steps:
        - "self-check: at least one of injection-readback / kernel-searchable / process-owner holds"
        - "inject ring: prompt 200 + real tool.result appears"
        - "learning ring: report f1_arm_state.arm == F1-v2 and f1_arch == b4; f1_learner form=B4-process / published=true / errors==0"
        - "point ring: decisions>0 and all decision arm_id == F1-v2; published step: points>0"
        - "consistency ring: snapshot_version>=2; trigger_id no duplicates; learner dropped==0"
        - "fixed-point ring: same-frame S0 replay turn points subset-of sparse-B4 replay turn points"
        - "red-first: RED counterfactual must raise AssertionError + GREEN passes, write red_first.json"
        - "windowing: not terminal / no observation => UNDECIDABLE, do not write product red/green"
      evidence: ["mdlt_result.json", "summary.json", "selfcheck.json", "red_first.json"]
      pass_criteria:
        - "selfcheck.ok == true and observation_happened true"
        - "verdict in {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "arm_f1v2 and arch_b4 and decisions_gt0 and step_points_gt0"
        - "learner_published and learner_errors_zero and snapshot_version_incremented and ring_dropped_zero"
        - "fixed_points_preserved true"
        - "red_first all_ok true (RED raises AssertionError, GREEN passes)"
    P3:
      steps:
        - "four-value merge (PASS/FAIL/BLOCKED/UNDECIDABLE), not flattened"
        - "evidence dir run-scoped unique; write code-level wall actuals (step/case/whole/stall/actual_elapsed)"
        - "precise cleanup: terminate only own producer/learner pid; no name/tree kill, do not touch shared kernel/bridge"
        - "write orphans.json / resources.json closeout"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json: step_s<=30 and case_s<=120 and whole_s<=300 and stall_s==30"
        - "orphans.json.orphans == []"
        - "resources.json last: free_mb>=6144 and child_rss_mb<1024"
        - "shared kernel/bridge owner pids unchanged (no restart / no kill)"
  evidence:
    mdlt_result.json: {phase: "P2", purpose: "script four-value verdict / rings / reason"}
    summary.json: {phase: "P2", purpose: "live summary"}
    time_wall.json: {phase: "P3", purpose: "code-level wall actuals"}
    preflight.json: {phase: "P0", purpose: "preflight gate checks and verdict"}
    selfcheck.json: {phase: "P2", purpose: "instrument self-check"}
    red_first.json: {phase: "P2", purpose: "red-first RED / GREEN two runs"}
    resources.json: {phase: "P3", purpose: "rss / avail readings"}
    orphans.json: {phase: "P3", purpose: "orphan list after cleanup"}
    phases.jsonl: {phase: "P3", purpose: "P0-P3 phase ledger"}
    cmd.json: {phase: "P0", purpose: "adapter actual command and rc (not a verdict)"}
    stdout.log: {phase: "P1", purpose: "script stdout"}
    stderr.log: {phase: "P1", purpose: "script stderr"}
    progress.txt: {phase: "P1", purpose: "heartbeat and per-action progress"}
    raw_f1v2.jsonl: {phase: "P1", purpose: "raw captured SSE frames"}
    result.json: {phase: "P3", purpose: "adapter aggregate case result"}
```
