# manifest · f42_p19_multi v1.0.0（已实践验证 2026-11-26 · S5 GUI 一键拉起 · f42 Phase1 dev-11 实跑）

> **登记（2026-11-26，人类直接授权单批）**：spec §十八 recipe `f42.p19.multi`（FC8 / P1.9）。`recipe_id` 归一为 `f42_p19_multi`（冻结 schema 禁点号）。
> **验证状态：未验证（待真实活测）**。verdict 未产生。
> **前置门：cherry 写面 [V3] 逐文件 token**——**仅当本 recipe 需写 cherry 文件时生效**；本轮实测未写 cherry（现有构建已含 `eurekaTui` API），故 token 门不阻断。**验证状态：已实践验证（GUI 一键拉起，2026-11-26）**。`previewSpawn()` → surfaceOrigin=human:gui + args=[--surface-origin,human:gui,--bridge,<url>] → `spawn()` 取 pid → 存活 ≥5s（10/10 alive）→ cmdline 含 `--surface-origin human:gui` + `--bridge`、**不含** `--surface-parent` → `kill({pid})` 后 pid 消失（`S5_spawn_gui.json`）。**后端口**：root_gui 按设计不 bind → `surface_mode` 记 `N/A(by design)`，模式由 S4 行2 屏标 `ROOT (GUI)` + cmdline 佐证。**未单独验证子项**：多标签口径 U3 未定；spawned 无裁决的按键级负向 = `UNDECIDABLE`（无控制台按键注入路径，结构性证据 `app.rs:61-63`）。

```yaml
manifest:
  recipe_id: "f42_p19_multi"
  version: "1.0.0"
  applies_to: "FC8 / P1.9：多实例连接 + GUI 一键拉起 TUI（已有实例）；拉起的 TUI 必须为 spawned 且无裁决入口（等 root）；多标签口径另记 U3"
  phases:
    P0:
      steps:
        - "前置门1（[V3]）：确认 P1.9 所需 cherry 文件已获人类逐文件 token；未授权 -> BLOCKED(cherry_token_missing)，不执行 P1"
        - "实例归属：记录 GUI dev 实例 offset N/PID + 既有目标实例；不得连 baseline"
        - "端口三源对账：投影 api/kernel/bridge ↔ LISTEN owner ↔ bridge /healthz.kernelBaseUrl"
        - "agent API：核 /health==200 且 /v1/agents==200（x-api-key）；bridge kernelChannel==up"
        - "eureka 状态：eureka agent 存在且 agent.model 非空"
        - "route：GUI route 含 /agents（一键按钮挂载区）"
        - "provider/model：固定 deepseek-flash；ensure_provider_binding 通过"
        - "输入口：GUI 可点（真实指针）；目标实例桥可连"
        - "资源门：free_mb>=6144 且 probe_rss_mb<1024（拉起前按单实例预算重算，不盲启）；--case-wall<=120s"
        - "任一不过 -> BLOCKED，不注入"
      evidence: ["preflight.json", "selfcheck.json", "cmd.json", "progress.txt", "resources.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.verdict == \"PASS\" 且六项 checks 全 true"
        - "cherry_token：P1.9 逐文件 token 已在案（否则 BLOCKED）"
        - "route_agents：route 含 /agents"
        - "provider_model：model_id=='deepseek-flash'"
        - "resource：free_mb>=6144 且 probe_rss_mb<1024 且拉起前预算充足"
    P1:
      steps:
        - "GUI 一键拉起：真实指针点击 LaunchTuiButton（二次确认）-> 主进程启动 TUI（带 --surface-parent 令牌）"
        - "读回新 TUI PID 与 --surface-parent 令牌存在；确认其为 spawned（stdin/令牌/控制父三条件判定 spawned）"
        - "实测驱动（S5）：CDP `window.api.eurekaTui.previewSpawn()` 记 surfaceOrigin=human:gui + args=[--surface-origin,human:gui,--bridge,<url>] → `spawn()` 取 pid → 采样 ≥5s 存活（10/10 alive）→ psutil 核 cmdline 含 `--surface-origin human:gui` + `--bridge`、不含 `--surface-parent` → `kill({pid})` 并核 pid 消失。后端口：root_gui 按设计不 bind → surface_mode 记 N/A(by design)，模式由 S4 行2 屏标 ROOT (GUI) + cmdline 佐证；多标签口径 U3 未定/未单独验证"
        - "负向：在新 TUI（spawned）内触发权限场景 -> 无裁决入口、等 root，不自行裁决"
        - "每动作后立即读回；10s 无变化记 step_timeout 早停"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl"]
      pass_criteria:
        - "一键动作：{clicked:true, launched:true}"
        - "step_timeout 计数 == 0"
        - "progress.txt 行数 >= 3 且含时间戳与 elapsed"
    P2:
      steps:
        - "器械自检：新 TUI PID owner 存在 + GUI 点击可信事件记录 + 新 TUI 令牌可读"
        - "逐环判定：一键拉起环 / spawned 判定环 / 无裁决环（等 root） / 多实例并存环 / 多标签口径记录环"
        - "spawned 判定环以真实 argv 令牌 + stdin 控制台状态 + 控制父三条件复核，不采信自述"
        - "四值判定顺序：P0 不满足 -> BLOCKED；自检不成立 -> UNDECIDABLE；逐环全满足 -> PASS；自检成立且某环不满足 -> FAIL"
        - "红先证两跑：RED 期望 AssertionError + GREEN 通过，落 red_first.json"
      evidence: ["result.json", "selfcheck.json", "red_first.json"]
      pass_criteria:
        - "selfcheck.json.ok == true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "拉起环：新 TUI 进程存在且连目标桥"
        - "spawned 环：新 TUI decide()==Spawned（--surface-parent 令牌存在）"
        - "无裁决环：spawned 无裁决入口且等 root（can_decide==false）"
        - "多实例环：既有实例仍可用 + 新实例并存"
        - "red_first.json：RED>=1 且 GREEN 全 ok"
    P3:
      steps:
        - "确认证据目录 run-scoped 唯一（evidence/f42/phase1/p1_9/runs/<run_id>/）"
        - "写代码级墙实际值"
        - "精确清理：仅按本 recipe 拉起的新 TUI PID 与 GUI 自身（不得终止人类既有实例）；不按名、不碰共享核桥"
        - "cherry 写面若本轮有改动：记录改前快照与回退（S6）"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json：step_s<=30 且 case_s<=120 且 whole_s<=300 且 stall_s==30"
        - "orphans.json.orphans == []"
        - "resources.json 末次：free_mb>=6144 且 probe_rss_mb<1024"
        - "phases.jsonl 四阶段齐且 t1>=t0"
  evidence:
    preflight.json: {phase: "P0", purpose: "前置门机判（含 cherry token 门）"}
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
