# manifest · f45_model_lock_live v1.0.0（DRAFT · 结构已登记，判据待执行）

> 状态：P14 基座草案。结构可解析；未执行 ⇒ `UNDECIDABLE`（未跑 ≠ PASS/FAIL）。
> provider 固定 `deepseek-flash`（AGENTS §4.13）；密钥只读注入、不打印、不落盘。

```yaml
manifest:
  recipe_id: "f45_model_lock_live"
  version: "1.0.0"
  applies_to: "验证模型锁定 live：agent 锁模型 M1 时套皮会话实际使用 M1 而非继承 M2；variant 映射生效；缺件 typed 错误可见不回落；按会话保持、切会话重置"
  phases:
    P0:
      steps:
        - "目标身份 / 端口对账 / agent API / 资源门"
        - "provider 绑定检查：eureka agent.model 非空；自定义 agent 定义含 lock model(M1)+variant"
        - "对照组准备：一个不锁模型的基线 M2"
        - "密钥只读注入（不打印、不落盘）"
      evidence: ["preflight.json", "model_lock.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.verdict == \"PASS\""
        - "provider/model 三级绑定成立（B-103），model_id 非空"
        - "M1 != M2 可鉴别"
        - "resource：free_mb >= 6144 且 probe_rss_mb < 1024"
    P1:
      steps:
        - "套皮进入锁 M1 的 agent；发送探针；采集核/桥请求 provider+model+variant"
        - "对照：基线会话（未锁）发送探针；采集 provider+model（预期 M2）"
        - "variant 映射：选择非空 variant 再发送，采集 options/variant"
        - "缺件：临时令 provider/model 不可用，发送，采集 typed 错误；确认无回落"
        - "切会话/新建会话；采集是否重置为 eureka 默认模型"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl"]
      pass_criteria:
        - "每步后立即读回核/桥记录，不采信 UI 自述"
        - "缺件场景不得静默回落（须 typed 错误）"
    P2:
      steps:
        - "器械自检：核/桥请求记录可检索（>=1 类）"
        - "逐环判定：锁 M1 == 实际 / 对照 M2 / variant 映射 / 缺件 typed / 切会话重置"
        - "红先证两跑：RED 期望 AssertionError + GREEN 通过"
      evidence: ["result.json", "selfcheck.json", "red_first.json", "model_lock.json"]
      pass_criteria:
        - "selfcheck.json.ok == true 且动作发生性 >= 1 类为 true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "锁 M1 实际使用 == M1；对照 == M2；variant 空=provider 默认；未知 variant fail-loud"
        - "缺件返回 typed 错误且无回落；切会话重置为 eureka"
        - "red_first.json：RED>=1（AssertionError）且 GREEN>=1 且全 ok"
    P3:
      steps:
        - "证据 run-scoped 唯一；写代码级墙实际值"
        - "确认无密钥落盘（扫描证据目录 + 临时文件）"
        - "精确清理；落 orphans.json / resources.json"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json：step_s<=30 且 case_s<=120 且 whole_s<=300 且 stall_s==30"
        - "orphans.json.orphans == [] 且证据内无密钥字面量"
  evidence:
    preflight.json: {phase: "P0", purpose: "前置门与 provider 绑定"}
    model_lock.json: {phase: "P1/P2", purpose: "锁/对照/variant/缺件/重置 采集"}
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
