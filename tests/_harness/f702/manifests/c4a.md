# manifest · f702_c4a v0.0.0（SKELETON · 骨架，未登记 recipe，禁作正式证据）

> 骨架（authoring only）。`recipe_id` 尚未登记 `references/recipes.yaml`，当前仅可 `--mdlt-gate off`；run 期由 G-B lead 登记 v1.0.0 后 `--mdlt-gate hard` 方可放行结构闸门（属 run 期前置，非产品红）。

```yaml
manifest:
  recipe_id: "f702_c4a"
  version: "0.0.0"
  applies_to: "u0_capacity_params.py 单点出站端口/SSE 预算 + 容量哲学（V9 门前提早）；验证面 = static（C4a）"
  phases:
    P0:
      steps:
        - "preflight（static）：目标文件 / public 契约存在性 + 静态解析 + 身份口径核对"
        - "逐项 check 落 preflight.json；任一不过 → BLOCKED（不进入被测路径）"
      evidence: ["preflight.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.verdict == \"PASS\"（static 点 checks 全 true）"
        - "无写入产品路径 / 无触网（static 约束）"
    P1:
      steps:
        - "只读核对动作（读目标文件 / 契约字段 / 常量 / 文档），行为链走提示词注入范式（如涉及）"
        - "每次核对后立即读回；无预期变化即早停"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl"]
      pass_criteria:
        - "静态核对命中（目标文件 / 契约字段存在且一致）"
        - "readback 成立（读回内容与期望一致）"
    P2:
      steps:
        - "器械自检：观测动作发生性 ≥1 类成立（注入回读 / DOM 锚点>0 / 核可检索 / 端口 owner 一致）"
        - "逐环判定：P0 u0_capacity_params.py 存在 → 出站端口/SSE 预算单点定义且无散落常量 → 容量哲学四原则（有效利用/不机械约束/优雅回收/优雅墙）可查 → 有界拒绝路径声明"
        - "红先证两跑：RED 期望 AssertionError + GREEN 通过，落 red_first.json"
      evidence: ["result.json", "selfcheck.json", "red_first.json"]
      pass_criteria:
        - "selfcheck.json.ok == true 且观测动作发生性 ≥1 类为 true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "red_first.json：RED 条数 >= 1（error_type==AssertionError）且 GREEN 条数 >= 1 且全 ok"
        - "端口/SSE 预算只在单点定义"
        - "无散落预算常量"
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

> fixtures: prompt_sets/C4a.prompts.jsonl · assertion_templates/C4a.assertions.json
