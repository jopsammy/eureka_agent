# manifest · f45_gui_inputbar_agent v1.0.0（DRAFT · 结构已登记，判据待执行）

> 状态：P14 基座草案。结构可解析；未执行 ⇒ `UNDECIDABLE`（未跑 ≠ PASS/FAIL）。

```yaml
manifest:
  recipe_id: "f45_gui_inputbar_agent"
  version: "1.0.0"
  applies_to: "验证 GUI 输入栏「自定义代理」套皮链路：点按钮→选择弹层→左上标识块→发送 body 携带 agent→再次点击退出→切会话重置；回合进行中按钮冻结（V3）"
  phases:
    P0:
      steps:
        - "目标身份 / 端口对账 / CDP 注入（F45_CDP_PORT·F45_VITE_PORT 或 EUREKA_SPECTRUM_OFFSET）"
        - "GET /health 与 /v1/agents 200（带 x-api-key）；确认至少 1 个自定义 agent 与 eureka 存在"
        - "route 进入会话页；输入栏「自定义代理」按钮可见且 enabled"
        - "资源门：free_mb>=6144 且 probe_rss_mb<1024"
      evidence: ["preflight.json", "inputbar_agent.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.verdict == \"PASS\""
        - "自定义代理按钮 found==true 且 disabled==false"
        - "resource：free_mb >= 6144 且 probe_rss_mb < 1024"
    P1:
      steps:
        - "真实指针点击「自定义代理」按钮；读回弹层打开且列出可运行 agent（mode 允许）"
        - "选择目标 agent；读回左上角标识块文本 == agent id"
        - "输入提示词并发送；捕获发送 body（CDP Network 或核 part）agent 字段"
        - "再次点击按钮退出套皮；读回 badge 消失且 subsequent 发送 body agent 回 eureka"
        - "切会话/新建会话；读回重置为 eureka"
        - "回合进行中重复点击；读回按钮 disabled 且 bind 端 409（V3 冻结）"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl"]
      pass_criteria:
        - "每个状态机步骤后立即读回，无预期变化即早停"
        - "发送 body 证据来自网络/核侧，不采信 UI 自述"
        - "step_timeout 计数 == 0"
    P2:
      steps:
        - "器械自检：真实指针 trusted + 遮挡 self + badge/网络读回变化（>=1 类）"
        - "逐环判定：按钮→弹层→badge→发送 body.agent→退出→重置→回合中冻结"
        - "红先证两跑：RED 期望 AssertionError + GREEN 通过，落 red_first.json"
      evidence: ["result.json", "selfcheck.json", "red_first.json", "inputbar_agent.json"]
      pass_criteria:
        - "selfcheck.json.ok == true 且动作发生性 >= 1 类为 true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "发送 body.agent == 选中 id；退出后 body.agent == eureka"
        - "切会话后重置为 eureka；回合中按钮 disabled 且 bind 409"
        - "red_first.json：RED>=1（AssertionError）且 GREEN>=1 且全 ok"
    P3:
      steps:
        - "证据 run-scoped 唯一；写代码级墙实际值"
        - "精确清理：按本实例 PID/端口 owner；不按名/不树杀/不碰共享核桥"
        - "落 orphans.json / resources.json"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json：step_s<=30 且 case_s<=120 且 whole_s<=300 且 stall_s==30"
        - "orphans.json.orphans == []"
  evidence:
    preflight.json: {phase: "P0", purpose: "前置门"}
    inputbar_agent.json: {phase: "P1/P2", purpose: "状态机逐环读回与 body 证据"}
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
