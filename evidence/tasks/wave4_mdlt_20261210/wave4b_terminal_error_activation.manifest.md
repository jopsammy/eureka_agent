# manifest · wave4b_terminal_error_activation v0.1.0（**DRAFT / 未注册** · 仅候选，不作正式证据）

> 状态：**DRAFT / 未注册（not registered）**。本 recipe 尚未登记
> `.opencode/skills/mdlt-machinery/references/recipes.yaml`，因此 `--mdlt-gate hard`
> 会在结构闸门处 `BLOCKED(recipe_unknown)`——这是预期行为，**不得**据此宣称 PASS。
> 仅在人类授权登记 recipe_id 并重启加载新码后，方可进入 live P1–P3。
>
> 适配场景：R1 终态错误语义 + R2 错误码跨层透传 + R6 激活/版本握手 的 end-to-end 活测。
> 现有 registry 无对应 recipe（最接近 f702_q17 仅静态 schema 对比，非 live 透传/握手）。

```yaml
manifest:
  recipe_id: "wave4b_terminal_error_activation"
  version: "0.1.0"
  applies_to: "真实 dev 栈上，核终态 failed 携带合法 error_code（TX_*/model_*）、桥/Cherry 透传原码不谎称 API Key、且 /healthz 暴露 contract_version/build（R6 激活握手已加载）——端到端活测（R1+R2+R6）"
  phases:
    P0:
      steps:
        - "实例归属：核端口 23336 + 桥端口 8770 的 LISTEN owner 与 runtime_ports 对账（不按进程名匹配；不 kill）"
        - "激活握手门：GET 核 :23336/healthz 与桥 :8770/healthz 必须含 contract_version + build（R6 新码已加载）"
        - "agent API / provider-model（deepseek-flash）/ 资源门 avail>=6144MB 逐项 check 落 preflight.json"
        - "任一不过 → BLOCKED（reason=实例版本/契约版本/资源/provider；不进入被测路径）"
      evidence: ["preflight.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json：核/桥 /healthz 均含 contract_version 且 build.stale 为 bool"
        - "runtime_ports 与 LISTEN owner 对账一致；avail>=6144MB；agent API 200"
    P1:
      steps:
        - "受控注入：以真实 UI/桥 prompt 触发一次模型侧失败（如无效 provider 码）→ 观察核终态"
        - "每动作后立即读回：核 DB session.terminal.data.error_code / 桥投影 / 渲染层文案"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl"]
      pass_criteria:
        - "readback 成立（核 terminal 事件可在核 sqlite 检索到）"
    P2:
      steps:
        - "器械自检：观测动作确发生（核 sqlite 可检索 + /healthz 字段可读）"
        - "逐环判定：failed 必有非空 error_code；形态命中 ^(TX_[A-Z_]+|model_[a-z0-9_]+)$"
        - "跨层文案：describe 含原码且不含『API Key』（有码失败不得谎称凭据）"
        - "红先证两跑：RED 期望 AssertionError + GREEN 通过"
      evidence: ["result.json", "selfcheck.json", "red_first.json"]
      pass_criteria:
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "failed.terminal.error_code 非空且形态合规；文案含原码、不含『API Key』"
        - "selfcheck 成立；red_first RED>=1 且 GREEN>=1"
    P3:
      steps:
        - "证据目录 run-scoped 唯一；写 time_wall 实际值（step<=30 / case<=120 / whole<=300 / stall=30）"
        - "精确清理自身 PID/端口/浏览器（不碰共享核/桥/他人实例）"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall 合规；orphans.json.orphans == []"
  evidence:
    preflight.json: {phase: "P0", purpose: "前置门机判（含 activation 握手门）"}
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
