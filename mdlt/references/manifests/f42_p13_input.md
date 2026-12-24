# manifest · f42_p13_input v1.0.0（已实践验证 2026-11-26 · /help · /retarget 响应性 · f42 Phase1 dev-11 实跑）

> **登记（2026-11-26，人类直接授权单批）**：spec §十八 recipe `f42.p13.input`（FC2 / P1.3）。`recipe_id` 归一为 `f42_p13_input`（冻结 schema 禁点号）。
> **验证状态：已实践验证（核心路径，2026-11-26）**。ConPTY 键入 `/help`+Enter → 帮助模态含 `/quit` `/retarget`；`/retarget http://127.0.0.1:9` 键序列 → 模态「已切换桥目标（旧桥任务保留）」；普通/CJK 输入成行。**响应性阈值已实测**：`/retarget`（28 键）到模态 ≤3s（3 次中位，`d2fix_retarget_{1,2,3}.json` 3/3 `assert_all_pass=true`；D2 修复前为 ~35s）。**未单独活测子项**：IME 组合输入、bracketed paste、档位/权限五态显示（crossterm 未启用 paste）。

```yaml
manifest:
  recipe_id: "f42_p13_input"
  version: "1.0.0"
  applies_to: "FC2 / P1.3：输入/命令面——composer 输入与粘贴、IME 逻辑提交、斜杠命令、档位显示、权限显示"
  phases:
    P0:
      steps:
        - "实例归属：记录 TUI PID/--bridge-url 与目标 dev 栈 offset N；不得连 baseline"
        - "端口三源对账：投影 api/kernel/bridge ↔ LISTEN owner ↔ bridge /healthz.kernelBaseUrl"
        - "agent API：核 /health==200 且 /v1/agents==200（x-api-key）；bridge kernelChannel==up"
        - "eureka 状态：eureka agent 存在且 agent.model 非空"
        - "route/session：GET /session 至少 1 个可写会话"
        - "provider/model：固定 deepseek-flash；ensure_provider_binding 通过"
        - "输入口：必须有真实交互控制台或 PTY 注入通道；纯管道 stdin 无法验证按键/IME，记 BLOCKED(input_not_console)"
        - "资源门：free_mb>=6144 且 probe_rss_mb<1024；--case-wall<=120s"
        - "任一不过 -> BLOCKED，不注入"
      evidence: ["preflight.json", "selfcheck.json", "cmd.json", "progress.txt", "resources.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.verdict == \"PASS\" 且六项 checks 全 true"
        - "input_surface：真实控制台或 PTY（否则 BLOCKED）"
        - "provider_model：model_id=='deepseek-flash'"
        - "resource：free_mb>=6144 且 probe_rss_mb<1024"
    P1:
      steps:
        - "启动 TUI（真实控制台/PTY）；注入普通文本 -> 回读 composer 缓冲一致"
        - "多行粘贴（含 \\r\\n/\\r）-> 回读换行已规整为 \\n"
        - "IME 逻辑 preedit -> commit（不调系统 IME API）；未提交 preedit 在 take 时先提交不丢字"
        - "斜杠命令：/help 开 modal、/clear 清 composer、/mode 切显示标签、/retarget <url> 调用 retarget、未知命令回 Error"
        - "Enter 提交：transcript 回显 + 核 DB 出现 user part（needle）"
        - "每动作后立即读回屏幕缓冲/核 DB；10s 无变化记 step_timeout 早停。键序列实测：`/help`+Enter → 模态含 `/quit` `/retarget`；`/retarget http://127.0.0.1:9`+Enter → 模态『已切换桥目标（旧桥任务保留）』；CJK/普通输入 + Enter → transcript 成行。响应性阈值：`/retarget`（28 键）到模态 ≤3s（3 次中位；`d2fix_retarget_{1,2,3}` 3/3 PASS，修复前 ~35s）。"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl"]
      pass_criteria:
        - "step inject：{found:true, readback:true}"
        - "step_timeout 计数 == 0"
        - "progress.txt 行数 >= 3 且含时间戳与 elapsed"
    P2:
      steps:
        - "器械自检：屏幕锚点命中>0 或核侧 needle 可检索"
        - "逐环判定：普通输入环 / 粘贴规整环 / IME 提交环 / 斜杠解析环 / 档位显示环 / 权限显示环 / 提交落账环"
        - "档位/权限环只判显示层正确（root≠spawned 文本、权限五态齐全）；是否影响真实 SurfaceMode 属 [V6]，本 recipe 不判"
        - "四值判定顺序：P0 不满足 -> BLOCKED；自检不成立 -> UNDECIDABLE；逐环全满足 -> PASS；自检成立且某环不满足 -> FAIL"
        - "红先证两跑：RED 期望 AssertionError + GREEN 通过，落 red_first.json"
      evidence: ["result.json", "selfcheck.json", "red_first.json"]
      pass_criteria:
        - "selfcheck.json.ok == true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "输入/粘贴环：回读与期望逐字一致（粘贴已规整）"
        - "IME 环：preedit->commit 后无丢字"
        - "斜杠环：已知命令命中、未知命令回 Error、缺参/非法档位拒绝"
        - "显示环：mode_text(root)!=mode_text(spawned) 且权限五态文本齐全互异"
        - "提交环：核 user part needle >=1"
        - "red_first.json：RED>=1 且 GREEN 全 ok"
    P3:
      steps:
        - "确认证据目录 run-scoped 唯一（evidence/f42/phase1/p1_3/runs/<run_id>/）"
        - "写代码级墙实际值"
        - "精确清理：仅按本次 TUI PID/端口 owner；不按名、不碰共享核桥/他人实例/人类 Cherry"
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
