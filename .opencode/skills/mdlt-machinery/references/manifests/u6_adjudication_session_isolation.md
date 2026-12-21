# manifest — u6_adjudication_session_isolation v1.0.0（2026-11-28 Stage0 裁决中心按会话隔离修复）

> 注册（2026-11-28）依据：Stage0 止血「裁决中心疯狂堆积」修复。`--mdlt-gate hard` 下由
> `mdlt_runner.py` 按 `--recipe u6_adjudication_session_isolation` 解析本文件。
> 判据只针对 **store→filter→DOM 的会话隔离不变量**（真实 dev renderer，真实 Redux store + 真实组件 DOM）；
> 主路径 `channel_session_id` 打戳由主进程单测覆盖，本 case 不宣称模型行为验证。
> 证据 run-scoped 唯一目录；未执行不伪造 PASS。

```yaml
manifest:
  recipe_id: "u6_adjudication_session_isolation"
  version: "1.0.0"
  applies_to: "channel B live（renderer store→filter→DOM 会话隔离不变量，真实 dev offset 实例）"
  phases:
    P0:
      steps:
        - "读 runtime_ports_dev-<offset>.json，核对 cdp/vite 口与实例 tag"
        - "CDP 连接 → window.store 在场 → 进入 #/agents → 侧栏会话数 >= 2"
        - "资源门 free_mb >= 6144"
      evidence: ["preflight.json", "phases.jsonl"]
      pass_criteria:
        - "preflight 无 blocked 字段；session_a / session_b 非空"
    P1:
      steps:
        - "经真实 action `u6Signal/signalReceived` 注入：stamp A、stamp B、无戳 orphan 三条 question_card"
        - "真实指针点击侧栏会话项切换到 A / B，展开裁决中心到 panel"
        - "每步后读回 DOM 与 store"
      evidence: ["phases.jsonl", "store_view.json"]
      pass_criteria:
        - "三条条目入 store（pending）；stamp 与注入一致"
    P2:
      steps:
        - "器械自检：cdp_connected / store_present / injection_retrievable / dom_anchor_hit"
        - "逐环判定：A 队列仅 A、B 队列仅 B、orphan 桶在两会话均可见且各 1 条"
        - "红先证：legacy fail-open 过滤计数 > 修复后 DOM 计数"
      evidence: ["result.json", "selfcheck.json", "red_first.json"]
      pass_criteria:
        - "selfcheck 全 true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "red_first.red_holds == true"
    P3:
      steps:
        - "写入 time_wall.json；证据目录 run-scoped 唯一"
        - "精确清理本实例（start_dev --stop offset），不触碰共享核/桥/他路"
      evidence: ["time_wall.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "case <=120s / whole <=300s"
  evidence:
    preflight.json: {phase: "P0", purpose: "前置门与实例身份"}
    selfcheck.json: {phase: "P2", purpose: "器械自检"}
    result.json: {phase: "P2", purpose: "四值 verdict + 逐环 checks"}
    red_first.json: {phase: "P2", purpose: "旧过滤 fail-open 红先证"}
    store_view.json: {phase: "P1", purpose: "store 条目与戳"}
    phases.jsonl: {phase: "P3", purpose: "P0–P3 台账"}
    time_wall.json: {phase: "P3", purpose: "时间墙与资源"}
```
