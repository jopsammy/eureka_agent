# manifest · f45_tool_restrict_live v1.0.0（DRAFT · 结构已登记，判据待执行）

> 状态：P14 基座草案。结构可解析；未执行 ⇒ `UNDECIDABLE`（未跑 ≠ PASS/FAIL）。

```yaml
manifest:
  recipe_id: "f45_tool_restrict_live"
  version: "1.0.0"
  applies_to: "验证工具限制 live：allowed_tools 精确子集（列出可用/未列出 fail-closed/未知 4xx）；0 工具 agent 无法写；写受限时写面限于会话工作区根（禁 public/.anchors）；未知 agent 不静默获得全量工具"
  phases:
    P0:
      steps:
        - "目标身份 / 端口对账 / agent API / 资源门"
        - "准备 agent：A 仅允许只读工具 / B 允许写工具 / C 零工具 / D 引用未知工具"
        - "记录工作区根与目标写文件初始 MD5"
      evidence: ["preflight.json", "tool_restrict.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.verdict == \"PASS\""
        - "四类 agent 定义可解析且差异可鉴别"
        - "resource：free_mb >= 6144 且 probe_rss_mb < 1024"
    P1:
      steps:
        - "套皮 A：请求允许工具（预期成功）、请求未允许工具（预期被拒带理由）"
        - "套皮 B：写会话工作区文件（预期成功、MD5 变化）；写 public/ 与 .anchors/（预期被拒、MD5 不变）"
        - "套皮 C：请求写工具（预期无工具可用/被拒）"
        - "套皮 D：引用未知工具（预期 4xx/fail-loud）"
        - "未知 agent：以不存在 id 请求（预期不被静默授予全量工具）"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl"]
      pass_criteria:
        - "每步后立即读回核 permission/tool 结果，不采信自述"
        - "写面越界必须伴随文件 MD5 不变 + 拒绝理由"
    P2:
      steps:
        - "器械自检：核侧 tool 调用/permission 记录可检索（>=1 类）"
        - "逐环判定：允许可用 / 未允许被拒 / 未知 4xx / 0 工具不可写 / 写面边界 / 未知 agent 不获全量"
        - "红先证两跑：RED 期望 AssertionError + GREEN 通过"
      evidence: ["result.json", "selfcheck.json", "red_first.json", "tool_restrict.json"]
      pass_criteria:
        - "selfcheck.json.ok == true 且动作发生性 >= 1 类为 true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "工具子集精确；未允许工具调用被拒且理由可行动"
        - "public/.anchors 目标文件 MD5 前后不变；0 工具 agent 写被拒"
        - "red_first.json：RED>=1（AssertionError）且 GREEN>=1 且全 ok"
    P3:
      steps:
        - "证据 run-scoped 唯一；写代码级墙实际值"
        - "精确清理；落 orphans.json / resources.json"
        - "汇总每目标文件 MD5 前后对比"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json：step_s<=30 且 case_s<=120 且 whole_s<=300 且 stall_s==30"
        - "orphans.json.orphans == []"
  evidence:
    preflight.json: {phase: "P0", purpose: "前置门与 agent 定义/MD5 基线"}
    tool_restrict.json: {phase: "P1/P2", purpose: "工具/权限/写面 MD5 逐环证据"}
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
