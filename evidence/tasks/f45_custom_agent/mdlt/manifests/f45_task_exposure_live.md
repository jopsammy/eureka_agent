# manifest · f45_task_exposure_live v1.0.0（DRAFT · 结构已登记，判据待执行）

> 状态：P14 基座草案。结构可解析；未执行 ⇒ `UNDECIDABLE`（未跑 ≠ PASS/FAIL）。

```yaml
manifest:
  recipe_id: "f45_task_exposure_live"
  version: "1.0.0"
  applies_to: "验证 task 暴露 live：mode:subagent 自定义 agent 进入 task 工具动态清单并可作 subagent_type；child 使用自身 prompt/model/variant/工具限制；四治理族（Geass/Homura/GN-004/eureka）兼容回归"
  phases:
    P0:
      steps:
        - "目标身份 / 端口对账 / agent API / 资源门"
        - "准备：一个 mode:subagent 自定义 agent（含唯一 prompt marker + 锁模型 + 工具限制）"
        - "记录四治理族可达性与基线行为"
      evidence: ["preflight.json", "task_exposure.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.verdict == \"PASS\""
        - "自定义 subagent agent 定义可解析（mode:subagent）"
        - "resource：free_mb >= 6144 且 probe_rss_mb < 1024"
    P1:
      steps:
        - "读取运行时 task 工具 schema 的 subagent_type enum；确认含自定义 id"
        - "由父会话 task 调用该自定义 subagent；采集 child session id 与 parent_id"
        - "采集 child system marker、child model/variant、child 工具面"
        - "以未暴露 agent 作 subagent_type 调用（预期被拒）"
        - "逐一调用 Geass/Homura/GN-004/eureka（回归）"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl"]
      pass_criteria:
        - "每步后立即读回核侧 part/session 记录，不采信自述"
        - "child 自配置以其会话记录为准"
    P2:
      steps:
        - "器械自检：核 DB 可检索 child 会话与工具面（>=1 类）"
        - "逐环判定：enum 含 id / parent_id 正确 / child prompt marker / child model+variant / child 工具限制 / 未暴露被拒 / 四族回归"
        - "红先证两跑：RED 期望 AssertionError + GREEN 通过"
      evidence: ["result.json", "selfcheck.json", "red_first.json", "task_exposure.json"]
      pass_criteria:
        - "selfcheck.json.ok == true 且动作发生性 >= 1 类为 true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "enum 含自定义 id；child.parent_id==父；child marker/model/variant/tools==其定义"
        - "未暴露 agent 调用被拒；四治理族仍可调用（回归不破坏）"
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
    preflight.json: {phase: "P0", purpose: "前置门与 subagent 定义"}
    task_exposure.json: {phase: "P1/P2", purpose: "enum/child 自配置/回归证据"}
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
