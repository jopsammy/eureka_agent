# manifest · f45_prompt_assembly_e2e v1.0.0（DRAFT · 结构已登记，判据待执行）

> 状态：P14 基座草案。结构可解析；未执行 ⇒ `UNDECIDABLE`（未跑 ≠ PASS/FAIL）。

```yaml
manifest:
  recipe_id: "f45_prompt_assembly_e2e"
  version: "1.0.0"
  applies_to: "验证端到端 prompt 装配：套皮模式 system 末尾追加自定义 agent prompt（marker==1、位于末尾、幂等）；退出后不追加；治理三族前缀语义不变（回归）"
  phases:
    P0:
      steps:
        - "目标身份 / 端口对账 / agent API / provider model / 资源门"
        - "准备一个含唯一 marker 的自定义 agent prompt 与 eureka 基线会话"
        - "确认可读取 system（若核持久化）或可注入行为 marker 探针（二选一通路）"
      evidence: ["preflight.json", "prompt_assembly.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.verdict == \"PASS\""
        - "marker 唯一且不与基线冲突（可复算）"
        - "resource：free_mb >= 6144 且 probe_rss_mb < 1024"
    P1:
      steps:
        - "基线态：发送探针，采集 system/行为中的 marker 计数（预期 0）"
        - "进入套皮：发送探针，采集 marker 计数与位置（预期 ==1 且在末尾）"
        - "重复进入同一 agent：验证精确去重（仍 ==1）"
        - "退出套皮：发送探针，采集 marker 计数（预期 0）"
        - "治理三族各发一条，采集前缀语义不变"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl"]
      pass_criteria:
        - "每态动作后立即读回，无预期变化即早停"
        - "system 不可读时退化为行为 marker 探针并记录退化原因"
    P2:
      steps:
        - "器械自检：观测动作发生性 >= 1 类（system 读取成功 / 行为 marker 命中）"
        - "逐环判定：基线 0 → 套皮 1 末尾 → 去重 1 → 退出 0；三族前缀回归"
        - "红先证两跑：RED 期望 AssertionError + GREEN 通过"
      evidence: ["result.json", "selfcheck.json", "red_first.json", "prompt_assembly.json"]
      pass_criteria:
        - "selfcheck.json.ok == true 且动作发生性 >= 1 类为 true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "marker 计数：基线0 / 套皮1 / 去重1 / 退出0；末尾位置成立"
        - "治理三族前缀语义不变（回归不破坏）"
        - "red_first.json：RED>=1（AssertionError）且 GREEN>=1 且全 ok"
    P3:
      steps:
        - "证据 run-scoped 唯一；写代码级墙实际值"
        - "精确清理：按本实例 PID/端口 owner；不碰共享核桥"
        - "落 orphans.json / resources.json"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json：step_s<=30 且 case_s<=120 且 whole_s<=300 且 stall_s==30"
        - "orphans.json.orphans == []"
  evidence:
    preflight.json: {phase: "P0", purpose: "前置门与 marker 唯一性"}
    prompt_assembly.json: {phase: "P1/P2", purpose: "各态 marker 计数/位置/前缀回归"}
    result.json: {phase: "P2", purpose: "四值 verdict/checks"}
    selfcheck.json: {phase: "P2", purpose: "器械自检"}
    red_first.json: {phase: "P2", purpose: "红先证两跑"}
    phases.jsonl: {phase: "P3", purpose: "P0–P3 账本"}
    progress.txt: {phase: "P1", purpose: "心跳"}
    stdout.log: {phase: "P1", purpose: "stdout"}
    stderr.log: {phase: "P1", purpose: "stderr"}
    time_wall.json: {phase: "P3", purpose: "代码级墙"}
    orphans.json: {phase: "P3", purpose: "孤儿清单"}
    resources.json: {phase: "P3", purpose: "RSS/avail"}
```
