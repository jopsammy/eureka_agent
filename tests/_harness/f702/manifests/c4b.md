# manifest · f702_c4b v0.0.0（SKELETON · 骨架，未登记 recipe，禁作正式证据）

> 骨架（authoring only）。`recipe_id` 尚未登记 `references/recipes.yaml`，当前仅可 `--mdlt-gate off`；run 期由 G-B lead 登记 v1.0.0 后 `--mdlt-gate hard` 方可放行结构闸门（属 run 期前置，非产品红）。

```yaml
manifest:
  recipe_id: "f702_c4b"
  version: "0.0.0"
  applies_to: "http_api SSE 入口护栏 503 + Retry-After，保留 A1 复用/游标（G05 入口）；验证面 = live（C4b）"
  phases:
    P0:
      steps:
        - "preflight：实例归属 / 端口三源对账 / agent API / route / provider-model / 输入口 / 资源门"
        - "逐项 check 落 preflight.json；任一不过 → BLOCKED 且不注入"
      evidence: ["preflight.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.verdict == \"PASS\""
        - "resource：free_mb >= 6144 且 probe_rss_mb < 1024"
    P1:
      steps:
        - "注入提示词 / 驱动行为链（须走提示词注入范式，不得 UI 点选代替）"
        - "每动作后立即读回 DOM/store/网络/DB；无预期变化即早停"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl"]
      pass_criteria:
        - "step inject: {found:true, readback:true}"
        - "核 DB needle 命中的 user part 数 >= 1"
    P2:
      steps:
        - "器械自检：观测动作发生性 ≥1 类成立（注入回读 / DOM 锚点>0 / 核可检索 / 端口 owner 一致）"
        - "逐环判定：P0 达预算前置 → 多会话并发注入 → http_api 入口 503+Retry-After → A1 复用/游标不回归"
        - "红先证两跑：RED 期望 AssertionError + GREEN 通过，落 red_first.json"
      evidence: ["result.json", "selfcheck.json", "red_first.json"]
      pass_criteria:
        - "selfcheck.json.ok == true 且观测动作发生性 ≥1 类为 true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "red_first.json：RED 条数 >= 1（error_type==AssertionError）且 GREEN 条数 >= 1 且全 ok"
        - "达预算时返回 503+Retry-After"
        - "A1 复用/游标无回归"
    P3:
      steps:
        - "证据目录 run-scoped 唯一（<evidence_root>/<stamp>_<pid>__<point>/），无跨 run 覆盖"
        - "写代码级墙实际值 step/case/whole/stall/actual_elapsed/overrun/approved_exception"
        - "精确清理：按本实例 PID / 端口 owner；不按名、不树杀他路、不碰共享核/桥"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json：step_s<=30 且 case_s<=120 且 whole_s<=300 且 stall_s==30"
        - "orphans.json.orphans == []"
  evidence:
    preflight.json: {phase: "P0", purpose: "前置门机判"}
    selfcheck.json: {phase: "P2", purpose: "器械自检"}
    result.json: {phase: "P2", purpose: "四值 verdict/checks"}
    phases.jsonl: {phase: "P3", purpose: "P0–P3 账本"}
    time_wall.json: {phase: "P3", purpose: "代码级墙"}
    red_first.json: {phase: "P2", purpose: "红先证两跑"}
    progress.txt: {phase: "P1", purpose: "心跳"}
    stdout.log: {phase: "P1", purpose: "stdout"}
    stderr.log: {phase: "P1", purpose: "stderr"}
    orphans.json: {phase: "P3", purpose: "孤儿清单"}
    resources.json: {phase: "P3", purpose: "RSS/avail"}
```

> fixtures: prompt_sets/C4b.prompts.jsonl · assertion_templates/C4b.assertions.json
