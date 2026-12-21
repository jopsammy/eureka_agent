# manifest · f42_p16_retarget v1.0.0（已实践验证 2026-11-26 · B5 切桥 + 旧任务不终止 · f42 Phase1 dev-11 实跑）

> **登记（2026-11-26，人类直接授权单批）**：spec §十八 recipe `f42.p16.retarget`（FC5 / P1.6）。`recipe_id` 归一为 `f42_p16_retarget`（冻结 schema 禁点号）。
> **验证状态：已实践验证（切桥 + 旧任务不终止，2026-11-26）**。真实桥会话在跑，TUI 键入 `/retarget http://127.0.0.1:9`+Enter → 模态「已切换桥目标（旧桥任务保留）」；旧桥会话事后 `GET /api/session/<sid>/message` 200（`b5_retarget.json`）。**已知残差**（P1.6 VERDICT §6.3）：`BridgeClient` 私有 SSE stream 在 retarget 后未断，可能继续从旧桥读事件直至 EOF；本 recipe 须把该残差如实记为 observed，不得掩盖为 PASS 的一部分。完整「新桥重连后继续接收」需新 endpoint 服务后再补。

```yaml
manifest:
  recipe_id: "f42_p16_retarget"
  version: "1.0.0"
  applies_to: "FC5 / P1.6：运行期切桥 retarget——指向重置 + 旧桥任务不终止（旧桥仍在、未收到关闭）；残差（旧 SSE 流未断）如实记录"
  phases:
    P0:
      steps:
        - "实例归属：记录 TUI PID 与 --bridge-url（初始桥 A）；两座桥 A/B 各自 offset/端口；不得连 baseline"
        - "端口三源对账：桥 A 与桥 B 各自 /healthz.kernelBaseUrl ↔ LISTEN owner ↔ 投影端口"
        - "agent API：两桥 /healthz 200；核 /health==200 且 /v1/agents==200（x-api-key）"
        - "eureka 状态：eureka agent 存在且 agent.model 非空"
        - "route/session：桥 A 上至少 2 个活跃会话（供旧任务存续断言）"
        - "provider/model：固定 deepseek-flash；ensure_provider_binding 通过"
        - "输入口：真实控制台或 PTY（需注入 /retarget 命令）；管道 stdin -> 记 spawned 并允许（本 recipe 不要求 root）"
        - "资源门：free_mb>=6144 且 probe_rss_mb<1024；--case-wall<=120s"
        - "任一不过 -> BLOCKED，不注入"
      evidence: ["preflight.json", "selfcheck.json", "cmd.json", "progress.txt", "resources.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.verdict == \"PASS\" 且六项 checks 全 true"
        - "桥 A 活跃会话 >=2（owner 可复核）"
        - "provider_model：model_id=='deepseek-flash'"
        - "resource：free_mb>=6144 且 probe_rss_mb<1024"
    P1:
      steps:
        - "启动 TUI 连桥 A；确认桥 A 上 2 个活跃会话存在（GET /session）"
        - "记录 retarget 前的 base_url / connected / 旧会话 id 快照"
        - "注入 /retarget <bridge B url>；回读 client.base_url==B 且 connected==false"
        - "立即读回桥 A 会话列表与核侧：旧会话仍活跃（未被终止）"
        - "旧桥 tripwire：retarget 期间桥 A 未收到任何关闭/终止连接（0 入连关闭请求）"
        - "残差观测：旧 SSE 流是否仍在读旧桥事件（如实记录 stream_still_open，不掩盖）"
        - "实测驱动：建真实桥 A 会话并 prompt；ConPTY 键入 `/retarget http://127.0.0.1:9`+Enter；断言模态『已切换桥目标（旧桥任务保留）』出现；旧桥会话事后 `GET /api/session/<sid>/message` 200（仍可检索、未终止）；残差（旧 SSE 流未断）如实记 observed_residual；每动作后立即读回；10s 无变化记 step_timeout 早停"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl"]
      pass_criteria:
        - "step inject：{found:true, readback:true}"
        - "step_timeout 计数 == 0"
        - "progress.txt 行数 >= 3 且含时间戳与 elapsed"
    P2:
      steps:
        - "器械自检：屏幕/进程 owner 一致 + tripwire 观测记录非空"
        - "逐环判定：指向切换环 / 重连标记环 / 旧任务存续环 / 旧桥未收关闭环 / 新桥可达环 / 残差登记环"
        - "残差登记环：stream_still_open 如实记录；若旧流仍在读，记 observed_residual=true（不否定指向切换事实，也不当 PASS 掩盖）"
        - "四值判定顺序：P0 不满足 -> BLOCKED；自检不成立 -> UNDECIDABLE；逐环全满足 -> PASS；自检成立且某环不满足 -> FAIL"
        - "红先证两跑：RED 期望 AssertionError + GREEN 通过，落 red_first.json"
      evidence: ["result.json", "selfcheck.json", "red_first.json"]
      pass_criteria:
        - "selfcheck.json.ok == true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "指向切换环：base_url==B 且 connected==false"
        - "旧任务存续环：桥 A 旧会话 >=2 仍活跃（核/桥双证）"
        - "旧桥未收关闭环：tripwire 关闭入连==0 且旧端仍可 accept"
        - "新桥可达环：桥 B /healthz 200"
        - "残差登记环：observed_residual 字段存在（真/假均记录）"
        - "red_first.json：RED>=1 且 GREEN 全 ok"
    P3:
      steps:
        - "确认证据目录 run-scoped 唯一（evidence/f42/phase1/p1_6/runs/<run_id>/）"
        - "写代码级墙实际值"
        - "精确清理：仅按本 TUI PID 与两桥 owner（若本 recipe 自起桥则按自身 PID 清；共享桥不得重启/终止）；不按名、不碰共享核/人类 Cherry"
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
