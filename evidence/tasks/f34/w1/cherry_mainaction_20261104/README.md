# f34 · C-f34-3 Cherry 主行动 / TerminalRecord 样本（2026-11-04）

> 真实 Cherry dev + F34E main-action server + 受控 provider 挂起；eureka-root 与 guard 作用域根两条路径。
> **结论**：eureka root + main-action TerminalRecord = **结构阻断**；guard 作用域根（Cherry task child）= **四路同帧真实 record 样本成立**；C-f34-3 **未闭合**。

## 1. 结论（三值 / 四值）

| 项 | 值 | 依据 |
|---|---|---|
| **样本 B（guard 作用域根）** | **成立** | `canonical/result.json`；`terminatedBy=cherry_main_action`、`record=guard/failed/arbitrated`、`mismatch=false`、四路同帧 `trm_d0a95a5f-b4bf-4b22-b655-3c0d2bffdf4e` |
| **root-auto 严格级终止（eureka root）** | **PASS（判定）+ BLOCKED(主行动 record)** | strict 达成（treeSilence 10070ms ≥ 9000、无 in-flight、busy）+ 起搏 + 根恢复；主行动 **403（§5.5 无祖先）** → kernel-direct；无 record（R-M13-21） |
| **root-auto 四值** | **FAIL（就“main-action record”目标而言）** / 就“strict+起搏+恢复”为 PASS | 同上；FAIL 是结构阻断，不是执行噪声 |
| **C-f34-3** | **未闭合** | eureka root + main-action TerminalRecord 结构不可达；样本 B 为 guard 作用域根，不冒充 eureka 根 |
| **CP-f34-2 / CP-f34-final** | **未闭合** | 同上 |
| 红先证 | **PASS** | 23 组 RED `AssertionError` + GREEN 通过（`canonical/red_first_cm.json`） |
| 器械自检 | **PASS** | 18/18（`canonical/analysis_cm.json` selfcheck） |
| 资源/清理 | **PASS** | 见 §6；config SHA 精确还原；共享面 owner 不变 |

## 2. 实例与路径

| 项 | 值 |
|---|---|
| dev 实例 | `EUREKA_SPECTRUM_OFFSET=40`（`python start_dev.py --no-kill`） |
| 端口 | vite **5213** / cdp **9373** / api **23373** |
| main 进程 | **34808**（`runtime_ports_dev-40.json`）；main-action `127.0.0.1:8803` |
| 私有 sidecar | `sidecar_dev33.json`（pid 34808；隔离共享单文件面） |
| 共享核 4096 | owner **25096**（未重启/未停） |
| 共享桥 8770 | owner **23416**（未重启/未停） |
| 人类 Cherry 23333 | owner **26436**（未触碰） |
| 邻实例 dev-34 | 5207/9367/23367（f28 支线，**未触碰**；其写共享 sidecar，本叶改用私有副本） |
| Cherry 登记簿 | `test_reports/instances/dev-40/userData/Data/agents.db`（只读映射） |
| 受控 provider | `127.0.0.1:1234`（攻击回合不响应；continuation 回合返回 SSE） |

## 3. 两路径

### 3.1 样本 A：eureka root（结构阻断）

- guard：`--root-mode strict --root-strict-windows 3 --window-ms 3000 --tick-ms 5000`，`--root-session-id=<eureka root>`。
- 攻击：legacy `POST /session/:sid/message`（`agent:"eureka"`，`model=lmstudio/qwen/qwen3-coder-30b`），provider 永不响应。
- 观测：busy、无 tool in-flight、treeSilence 10070ms。
- 主行动：`main_action_attempt` → `main_action_fallback` **403 forbidden**（"actor 非 target 的祖先（§5.5 fail-loud）"）→ kernel-direct `terminatedBy=f34d_hang_guard`。
- record：`result` 无 `record` / `terminal` / `terminalAttribution`（`EurekaAgentService.ts:5782-5784` 无 parent 不生成）。
- 起搏：`root_repacing_result.delivered=true`；根恢复 `F34-CM-RECOVERED`。

### 3.2 样本 B：guard 作用域根（成立）

- eureka root 通过 `task` 派生 Cherry 子会话：`subagent_type=f34cm`（临时 agent model=受控 provider），子会话**模型挂起且无 tool part**。
- guard：`--root-session-id=<child>`（作用域根 depth=0）。
- 主行动：200；`terminalAttribution.record = {actor:guard,state:failed,cause:arbitrated}`、`mismatch=false`、`terminatedBy=cherry_main_action`、`terminationPath=main_action`。
- **四路同帧**（`canonical/terminalAttribution_records.json`）：
  1. `result.terminalAttribution.record.frameId`
  2. `result.terminal.frameId`
  3. `cancelReason.terminal.frameId`
  4. 核 DB **父会话 task tool part** `metadata.cancelReason.terminal.frameId`
- 起搏：delivered；子会话恢复 `F34-CM-RECOVERED`；零裸 prompt；guard 窗口父/根新增 user=0。
- DOM 复观测：child 节点 `state=failed/terminated=true`（depth 1），root `succeeded`。

## 4. 边界（不得外推）

- 样本 B 的「根」= guard `--root-session-id` 作用域根（Cherry 子会话），**不是 eureka 根**；不得据此宣称 root-auto（eureka root）全绿。
- eureka root 的「无祖先 403」与「无 parent 不产 record」是**产品结构约束**（§5.5 + R-M13-21），不是守卫可绕过的目标。
- 唯一受控替换 = provider 上游 + 临时 provider/agent 配置 + dummy credential；核/桥/dev/guard/main-action 皆真实。

## 5. 红先证 / 器械自检

- `canonical/red_first_cm.json`：23 组两跑（RED 全部 `AssertionError`；GREEN 全部通过），覆盖四路同帧、闭集、mismatch、terminatedBy、strict、无 in-flight、恢复、零裸 prompt、guard 窗口 delta、403/无 record。
- `canonical/analysis_cm.json` selfcheck 18/18：artifact/guard 事件与心跳 pid、映射、record frame 在核 DB 与 guard 账本、注入 readback、DOM、sidecar owner、hung/continuation 上游、config 还原、credential 删除。

## 6. 资源与清理

见 `cleanup_dev40.json` / `snapshot_post_cleanup.json`（清理后写入）。

## 7. 复算

```powershell
$D = "D:\eureka_agent\test_reports\f34\w1\cherry_mainaction_20261104"
# 1) 分析 + 红先证 + 自检（canonical，使用首跑 DOM 证据）
python "$D\analyze_cm.py" --base "$D\canonical" --dom-file "$D\canonical\dom_reobserve.json"
# 2) 记录/四路/核 part 提取（只读）
python "$D\build_evidence.py"
# 3) 现场复跑（需 dev-40 在场、avail ≥6144、1234 FREE）
python "$D\conductor_cm.py" --case all
```

## 8. 文件清单

| 文件/目录 | 作用 |
|---|---|
| `canonical/` | **权威**首跑证据（result/CASE_*/DOM/analysis/red-first/record/kernel part） |
| `resource_blocked_1800/` | 二次复跑 `BLOCKED(resource)` 原样留存（非产品红） |
| `superseded_runs/` | 17:52/17:55 过程中的中间产物（含 canonical 源） |
| `conductor_cm.py` | 现场驱动器（root+child 两案；受控注入与精确还原） |
| `cm_common.py` | 端口/HTTP/sqlite/映射/sidecar/guard 辅助 |
| `analyze_cm.py` | 分析 + 红先证两跑 + 器械自检（`--base`） |
| `build_canonical.py` / `build_evidence.py` | canonical 组包 / 记录与核 part 提取 |
| `launch_dev33.py` / `cleanup_dev40.py` / `snapshot_env.py` | dev-40 拉起/精确清理/环境快照 |
| `probe_provider.py` / `probe_ui.py` / `recon_agents.py` | 注入可见性 / UI / 路由探针 |
