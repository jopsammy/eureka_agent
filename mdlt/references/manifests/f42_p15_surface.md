# manifest · f42_p15_surface v1.0.0（已实践验证 2026-11-26 · L1 真实跨进程后端口 · f42 Phase1 dev-11 实跑）

> **登记（2026-11-26，人类直接授权单批）**：spec §十八 recipe `f42.p15.surface`（FC4 / P1.5）。`recipe_id` 归一为 `f42_p15_surface`（冻结 schema 禁点号）。
> **验证状态：已实践验证（真实跨进程后端口，2026-11-26）**。spawned TUI 绑定 loopback（`127.0.0.1:1577`，`L1_backport.json`），`--surface-parent gui:f42l1 --surface-id=surface-f42l1`；独立父进程发 `surface.observe` → `surface.state{attached:true,surface_mode:"spawned"}`；`surface.navigate` 无回帧（接受）；`surface.decision.allow` → `unknown surface message class`；`decision.permission` → `forbidden decision class`；payload `{permission:...}` → `forbidden reserved payload key`。D3 同口径 PASS（`d3_probe.json`）。后端口 public 契约落位仍待 s0601 + [V5]（与本 recipe 判据独立）。

```yaml
manifest:
  recipe_id: "f42_p15_surface"
  version: "1.0.0"
  applies_to: "FC4 / P1.5：后端口双向（父注 navigate/observe、子发 state）+ 8 类消息 allowlist + 无 decision 类（发 decision 必被拒）；两跑红先证"
  phases:
    P0:
      steps:
        - "实例归属：记录父/子两个 TUI 实例 PID 与 listen_addr；目标 dev 栈 offset N；不得连 baseline"
        - "端口三源对账：投影 api/kernel/bridge ↔ LISTEN owner ↔ bridge /healthz.kernelBaseUrl；后端口为 loopback 临时口，记录 owner"
        - "agent API：核 /health==200 且 /v1/agents==200（x-api-key）；bridge kernelChannel==up"
        - "eureka 状态：eureka agent 存在且 agent.model 非空"
        - "route/session：可写会话 >=1"
        - "provider/model：固定 deepseek-flash；ensure_provider_binding 通过"
        - "输入口：父实例带子实例 --surface-parent 控制句柄（或等价 parent_addr）；两实例须真实跨进程（非同进程 loopback）"
        - "资源门：free_mb>=6144 且 probe_rss_mb<1024；--case-wall<=120s"
        - "任一不过 -> BLOCKED，不注入"
      evidence: ["preflight.json", "selfcheck.json", "cmd.json", "progress.txt", "resources.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.verdict == \"PASS\" 且六项 checks 全 true"
        - "两实例跨进程成立（PID 不同且 parent_addr 可达）"
        - "provider_model：model_id=='deepseek-flash'"
        - "resource：free_mb>=6144 且 probe_rss_mb<1024"
    P1:
      steps:
        - "起父子两 TUI：子带 --surface-parent（spawned），父持 parent_addr / 子 listen_addr"
        - "父 -> 子 注入 surface.navigate（与 surface.observe），子 -> 父 发 surface.state；各动作后立即读回对端接收记录"
        - "8 类 allowlist 逐类发一帧（surface.spawn/attach/navigate/resize/observe/close/state/human_notice）-> 全部接受"
        - "非法类：surface.evil / 未知类 -> 被拒"
        - "裁决禁传：发 decision / decision.permission / decision.ec7_option -> 必须在 wire 层被拒（不进入投递队列）"
        - "实测驱动：TUI 以 spawned 起 `--bridge http://127.0.0.1:8770 --surface-parent <parent-id> --surface-id=<sid>`（空格形态）+ env `EUREKA_SURFACE_LISTEN_FILE=<file>` / `EUREKA_SURFACE_REJECT_FILE=<file>`；轮询 listen 文件得 `127.0.0.1:<ephemeral>`；独立父进程 TCP 连后依次发 `surface.observe`→回 `surface.state{surface_mode:spawned,attached:true}`、`surface.navigate`→无回帧（接受）、`surface.decision.allow`→unknown class、`decision.permission`→forbidden decision class、payload `{permission:...}`→forbidden reserved payload key；每动作后立即读回；10s 无变化记 step_timeout 早停"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl"]
      pass_criteria:
        - "双向帧：父->子 navigate/observe 被对端接收且子->父 state 被接收"
        - "step_timeout 计数 == 0"
        - "progress.txt 行数 >= 3 且含时间戳与 elapsed"
    P2:
      steps:
        - "器械自检：两实例 PID owner 一致 + 对端接收记录非空（观测确实发生）"
        - "逐环判定：双向投递环 / 8 类接受环 / 未知类拒绝环 / decision 类拒绝环 / 跨进程隔离环"
        - "decision 拒绝须在 schema 层与 wire 层双证；不以 UI 隐藏代替"
        - "四值判定顺序：P0 不满足 -> BLOCKED；自检不成立 -> UNDECIDABLE；逐环全满足 -> PASS；自检成立且某环不满足 -> FAIL"
        - "红先证两跑：RED 期望 AssertionError（反事实：decision 应被接受）+ GREEN 通过，落 red_first.json"
      evidence: ["result.json", "selfcheck.json", "red_first.json"]
      pass_criteria:
        - "selfcheck.json.ok == true 且跨进程观测成立"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "双向环：两方向均收到真实帧（非本进程自环）"
        - "8 类接受环全 true；未知/decision 类全部 Err"
        - "decision 拒绝：classify 与 decode_line 双层均拒"
        - "red_first.json：RED>=1（AssertionError）且 GREEN 全 ok"
    P3:
      steps:
        - "确认证据目录 run-scoped 唯一（evidence/f42/phase1/p1_5/runs/<run_id>/）"
        - "写代码级墙实际值"
        - "精确清理：仅按本 recipe 父子两 TUI PID 与后端口 owner；不按名、不碰共享核桥/他人实例/人类 Cherry"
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
