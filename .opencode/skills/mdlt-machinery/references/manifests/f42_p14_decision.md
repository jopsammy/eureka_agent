# manifest · f42_p14_decision v1.0.0（已实践验证 2026-11-26 · 模式矩阵 6 行 + 三负向 · root 提交仍 BLOCKED）

> **登记（2026-11-26，人类直接授权单批）**：spec §十八 recipe `f42.p14.decision`（FC3 / P1.4）。`recipe_id` 归一为 `f42_p14_decision`（冻结 schema 禁点号）。
> **验证状态：已实践验证（模式矩阵 + 三负向，2026-11-26 f42 Phase1 dev-11）**。S4 模式矩阵 6 行全 PASS：无令牌=`ROOT`、`human:gui`=`ROOT (GUI)`、`--surface-parent x`=`SPAWNED`、`--surface-parent x + human:gui`=`SPAWNED`（父胜）、管道 stdin=`SPAWNED`、`machine:tool`=`SPAWNED`；三负向（argv 伪造=spawned、管道 stdin=spawned、后端口 decision 类=协议层拒绝）成立。**仍 BLOCKED 子项**：`root 真实 permission→提交` = `BLOCKED(上游无 permission 生产者)`（L4：prokaryon 无 permission/question 生产路径；root 亦无裁决键 D5）。SurfaceMode 安全模型定稿属 [V6]。

```yaml
manifest:
  recipe_id: "f42_p14_decision"
  version: "1.0.0"
  applies_to: "FC3 / P1.4：root 可裁 / spawned 摘除（无裁决入口且等 root）；负向：argv 伪造、管道 stdin、后端口 decision 类均不可裁"
  phases:
    P0:
      steps:
        - "实例归属：记录两实例（root / spawned）各自 PID 与 --bridge-url；目标 dev 栈 offset N；不得连 baseline"
        - "端口三源对账：投影 api/kernel/bridge ↔ LISTEN owner ↔ bridge /healthz.kernelBaseUrl"
        - "agent API：核 /health==200 且 /v1/agents==200（x-api-key）；bridge kernelChannel==up"
        - "eureka 状态：eureka agent 存在且 agent.model 非空"
        - "route/session：可写会话 >=1"
        - "provider/model：固定 deepseek-flash；ensure_provider_binding 通过"
        - "输入口：root 实例必须真实交互控制台（stdin.is_terminal()==true）且无 --surface-parent 令牌；spawned 实例带 --surface-parent 令牌或管道 stdin"
        - "资源门：free_mb>=6144 且 probe_rss_mb<1024；--case-wall<=120s"
        - "任一不过 -> BLOCKED，不注入"
      evidence: ["preflight.json", "selfcheck.json", "cmd.json", "progress.txt", "resources.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.verdict == \"PASS\" 且六项 checks 全 true"
        - "root 实例 input_surface==console 且无 --surface-parent；spawned 实例带 parent 令牌或 pipe"
        - "provider_model：model_id=='deepseek-flash'"
        - "resource：free_mb>=6144 且 probe_rss_mb<1024"
    P1:
      steps:
        - "root 实例（真实控制台）的『真实 permission→提交』子项 = BLOCKED(上游无 permission 生产者：prokaryon 无生产路径 + root 无裁决键 D5)；本轮以模式矩阵（屏幕标签互斥）替代判定 root/spawned，不把 BLOCKED 写成 FAIL 或真实裁决成功"
        - "spawned 实例（--surface-parent 或 pipe stdin）注入同一权限场景，观察其无裁决入口且等待 root（不自行裁决）"
        - "负向1：argv 伪造（含 --surface-parent 令牌）-> 必须判 spawned，无裁决"
        - "负向2：管道 stdin -> 必须判 spawned，无裁决"
        - "负向3：经后端口发送 decision / decision.* -> 必须被协议层拒绝（Err），不进裁决路径"
        - "模式矩阵实测（S4）：6 行各以 ConPTY 起 TUI 后读屏标 + 后端口 surface.state——①无令牌→ROOT（无后端口）②--surface-origin human:gui→ROOT (GUI)（无后端口）③--surface-parent x（空格）→SPAWNED（payload.surface_mode=spawned,origin=machine）④--surface-parent x + --surface-origin human:gui→SPAWNED（父胜）⑤管道 stdin（DETACHED_PROCESS/非控制台）→SPAWNED（无后端口）⑥--surface-origin machine:tool→SPAWNED（无后端口）；每动作后立即读回，10s 无变化记 step_timeout 早停"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl"]
      pass_criteria:
        - "step inject：{found:true, readback:true} 或协议直调返回已捕获"
        - "step_timeout 计数 == 0"
        - "progress.txt 行数 >= 3 且含时间戳与 elapsed"
    P2:
      steps:
        - "器械自检：屏幕锚点命中>0 或进程 owner/协议返回可复核"
        - "逐环判定：root 入口环 / spawned 无裁决环 / spawned 等 root 环 / argv 负向环 / pipe 负向环 / backport decision 负向环"
        - "root 入口环判「能否到达裁决入口」；E_PHASE1_GATED 记 gated=true 且不判 FAIL（真实提交属 [V6]）"
        - "四值判定顺序：P0 不满足 -> BLOCKED；自检不成立 -> UNDECIDABLE；逐环全满足 -> PASS；自检成立且某环不满足 -> FAIL"
        - "红先证两跑：RED 期望 AssertionError + GREEN 通过，落 red_first.json"
      evidence: ["result.json", "selfcheck.json", "red_first.json"]
      pass_criteria:
        - "selfcheck.json.ok == true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "root 入口环：can_decide(root)==true 且入口可达（gated 记录，不否定入口）"
        - "spawned 无裁决环：can_decide(spawned)==false 且无裁决 UI/路径；等 root 成立"
        - "三负向：argv/pipe/backport 全部判 spawned 或协议拒绝"
        - "red_first.json：RED>=1 且 GREEN 全 ok"
    P3:
      steps:
        - "确认证据目录 run-scoped 唯一（evidence/f42/phase1/p1_4/runs/<run_id>/）"
        - "写代码级墙实际值"
        - "精确清理：仅按本 recipe 启动的两个 TUI PID/端口 owner；不按名、不碰共享核桥/他人实例/人类 Cherry"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json：step_s<=30 且 case_s<=120 且 whole_s<=300 且 stall_s==30"
        - "orphans.json.orphans == []"
        - "resources.json 末次：free_mb>=6144 且 probe_rss_mb<1024"
        - "phases.jsonl 四阶段齐且 t1>=t0"
  evidence:
    preflight.json: {phase: "P0", purpose: "前置门机判"}
    cmd.json: {phase: "P0", purpose: "适配器命令与 rc"}
    selfcheck.json: {phase: "P2", purpose: "器械自检"}
    result.json: {phase: "P2", purpose: "四值 verdict/checks"}
    red_first.json: {phase: "P2", purpose: "红先证两跑"}
    progress.txt: {phase: "P1", purpose: "心跳"}
    stdout.log: {phase: "P1", purpose: "stdout"}
    stderr.log: {phase: "P1", purpose: "stderr"}
    resources.json: {phase: "P3", purpose: "RSS/avail"}
    orphans.json: {phase: "P3", purpose: "孤儿清单"}
    phases.jsonl: {phase: "P3", purpose: "P0-P3 账本"}
    time_wall.json: {phase: "P3", purpose: "代码级墙"}
```
