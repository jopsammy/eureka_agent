# f34 W1 —— T2 带 guard / T3 严格路径 执行摘要（2026-11-03）

> 执行者：GL-S5-W1-INFRA / f34 叶。
> 性质：live 复验尝试；**未能进入 T2/T3 执行**——共享核 4096 在窗口内中断且 guard 未启动。
> 结论口径：三值只用 `已闭合` / `未闭合` / `当前不可判定`；本文件**不宣称任何产品通过/失败**。
> 写面：仅 `test_reports/f34/**`、`.trae/documents/20261103_模块0_f34_T2Guard与T3严格复验.md`、`test_reports/instances/OFFSET_REGISTRY.md`（append）、f34 三锚（append-only）。**未改产品代码、未动 public/、.eureka/、AGENTS.md，未 git 写。**

---

## 0. 结论（三值）

| 项 | 三值 | 依据 |
|---|---|---|
| T2 三环（heartbeat / stream / arbitration） | **当前不可判定** | guard 未启动（无测试会话可挂：内核在预置阶段中断） |
| T2 全链（frameId 同值 / 父 user delta=0 / human 终止） | **当前不可判定** | 同上；本轮无新终止样本 |
| T3 严格路径（guard 驱动 + 后代终态） | **当前不可判定** | 同上；**非产品红**（未执行，无产品证据） |
| M2 运行期样本 | **当前不可判定** | 无本窗口终止样本（内核中断于执行前） |
| M3 运行期样本 | **当前不可判定** | 无 task-result continuation 样本 |
| 共享核 / 桥前置 | **异常：核中断后由 guardian 恢复（owner 变更）** | 见 §2 |
| 器械（判据/红先证） | **已闭合（离线）** | `--selftest-judge` ok=true（28 + common 17） |

---

## 1. 前置快照（`00_slot_guard/pre_snapshot.json`）

| 项 | 值 |
|---|---|
| 时间 | 2026-11-03T00:45:28+08:00 |
| avail | **9179 MB**（≥6144 ✓） |
| 4096 LISTEN | `127.0.0.1` owner **34132** |
| 8770 LISTEN | `127.0.0.1` owner **39560** |
| 5196 / 23356 | bind OK |
| **9356** | **EACCES 13（不可绑）**——`0.0.0.0:9356 Bound`，owner **5872 = gsupservice.exe**（非本工程系统服务） |
| 5197 / 9357 / 23357 | 被 f27 offset 24 实例占用（不得使用） |

### 1.1 offset 变更（任务书 offset 23 → 实际 offset 26）

- 任务书指定 offset 23（vite 5196 / cdp 9356 / api 23356）；实测 **cdp 9356 被 `gsupservice.exe` 占用**，按 `AGENTS.md §4.15` 真阻塞②（目标实例端口被占）改领 **offset 26**（vite 5199 / cdp 9359 / api 23359，领用前三口 bind 实测 OK）。
- `OFFSET_REGISTRY.md` 已 append：23 = **未启用（转 26）**、26 = **在用 → 已释放**（见 §6）。
- 未占用 offset 24（f27 在用）。

---

## 2. 事故：共享核 4096 中断（非本叶操作）

> 本叶对 4096 **只读**（未调用任何启停/替换；未启动 guard）。以下时间线来自 `test_reports/kernel_standalone_events.log`、lease、dev-26 启动日志与本叶快照。

| 时间（+08） | 事件 |
|---|---|
| 00:45:28 | 前置快照：4096 owner 34132 / 8770 owner 39560 / avail 9179MB |
| 00:46:43 | offset 26 dev 启动（自有，无窗） |
| 00:47:16 | dev 就绪：vite 5199 / cdp 9359 / api 23359；main-action sidecar 归属本实例（pid 29756） |
| ~00:49:49 | dev 主进程 `kernel mirror reconcile done {listed: 3722, registered: 3420, skipped: 302}`（共享核会话面） |
| **00:50:02** | **lease `state=degraded`（pid 34132 不再存活）**；guardian 首次 `probe_miss` |
| 00:50:19~00:50:40 | guardian 5 次 respawn 全部 **`spawn_gate_denied`**：avail **3684 / 4643 / 4514 / 4240 MB < 6144** |
| 00:51:52 | 本叶尝试 UI 开启 Eureka（Madoka）→ `kernel.ensureReady` 失败（lease degraded / 核不可用） |
| 00:54:47 | 前清理快照：4096 无监听；8770 owner **39560 不变**；avail 6396MB |
| 00:55:15 | **本叶按纪律停自有 dev**（精确 PID，非树杀/非按名）；三口 5199/9359/23359 FREE；avail 9142MB |
| 00:56:16 | **guardian 自行恢复核**：新 pid **32628**，lease generation **3** |
| 00:56:31 | lease `state=ready` / `/api/health` 200 / `/global/health` 200（version `0.0.0-dev-202610240406`） |

**事实定性**：
1. 核中断**不是本叶重启/停止**造成（本叶对 4096 仅 GET；guard 未启动）。
2. 中断直接叠加 **资源门拒绝恢复**（avail < 6144），与 `AGENTS §4.16` 的资源崩溃模式一致；本叶停自有 dev 后 avail 回升，guardian 恢复成功。
3. **共享面 owner 已变更**：4096 `34132` → `32628`；lease `configHash` 亦由 `cd708158…` 变为 `2618d301…`（非本叶写入）。按任务书「变化即停手报告」，本轮**停止推进 T2/T3**。
4. 8770 owner **39560 前后不变**（未触碰）。

---

## 3. guard 状态

- **未启动**（`guard/guard_help.txt` 仅参数自检；无 pidfile / heartbeat / events）。
- 参数可用性已确认（`f34_eureka_guard.py --help`，UTF-16 落盘）：`--window-ms / --tick-ms / --grace-ms / --confirm-ms / --deadline-s / --max-iterations / --root-session-id / --no-parent-fallback / --no-repacing / --no-main-action` 均在。
- **未触碰任何共享核既有会话**；未 kill 任何非自有进程（含上一轮遗留 C1/C2）。

---

## 4. 器械自检 + 红先证

| 项 | 结果 | 证据 |
|---|---|---|
| 判据红先证（v4 `--selftest-judge`，离线） | **ok=true**；28 条本探针证明 + common 17 条，`failed=[]` | `02_selfcheck_guard/selftest_v4.json` |
| guard 参数契约（只读 `--help`） | 全部关键参数存在 | `guard/guard_help.txt` |
| 每案器械自检（live） | **不适用 / 未成立** | 无 live 案：内核中断于执行前；按 §4.13，未发生观测动作 ⇒ 不得报产品红/绿 |

> 因「观测动作从未发生」，本轮 T2/T3 一律 `当前不可判定`，**不是**产品红，也**不是**产品绿。

---

## 5. 三段交接

### (1) 工程过程
前置快照 → offset 23 端口受阻改 26 → 起 dev-26（无窗）→ 主进程 sidecar 归属核验 → UI 开启 Eureka 失败（核已于 00:50:02 degraded）→ 事故取证 → 停自有 dev → guardian 自行恢复核（新 owner 32628）→ 停手。

### (2) 交接状态
- T2 / T3：**当前不可判定（未执行）**。
- guard：**未启动**（无残留 pidfile/进程）。
- dev-26：**已释放**（5199/9359/23359 FREE）。
- 共享面：核 **已恢复但 owner 变更**（34132→32628，generation 3）；桥 **39560 不变**。

### (3) 最终结果
- 无产品结论；无新终止样本；M2/M3 无样本。
- 产出：`00_slot_guard/{pre_snapshot,pre_cleanup_snapshot,post_snapshot,guardian_status_post}.json`、`guard/guard_help.txt`、`02_selfcheck_guard/selftest_v4.json`、`page_state.json`、`dom_state.json`、`engage_state.json`、本摘要。

---

## 6. 清理

| 项 | 状态 |
|---|---|
| 自有 guard | 未启动（无 pidfile） |
| 自有 dev-26 | 已按精确 PID 停止：renderers 38576/17040、electron 41492/41096/13380/**29756**、esbuild 21048、vite node 39084、launcher 31404；无残留 |
| 5199 / 9359 / 23359 | **FREE** |
| 4096 | guardian 恢复中/已恢复（owner **32628**，非本叶拉起） |
| 8770 | owner **39560 不变** |
| OFFSET_REGISTRY | append 领用（26）+ 释放（26）；23 标注未启用 |
| 非自有进程/会话 | **未触碰**（未 kill 任何非自有 PID；未 kill 共享核会话，含上一轮 C1/C2） |

---

## 7. 闸门自评

| 闸门 | 结果 |
|---|---|
| 是否触碰共享面（重启/停止/替换） | **否**（本叶对 4096/8770 仅 GET/只读；核中断与恢复由 guardian 完成） |
| 是否超时（单案 ≤5min） | 未执行任何用例；预置+事故取证均在窗口内 |
| 是否命中未列名写面 | **否**（写面仅 f34 证据域 / 变更档 / registry append / f34 三锚 append） |
| 是否以「guard 没起」当红 | **否**——判 `当前不可判定` |
| 是否放宽判据凑绿 | **否** |

---

## 8. 接续建议（给上级/人类）

1. 共享核已由 guardian 恢复（pid 32628 / generation 3 / version 相同）。**若需继续 T2/T3**，应以**新基线 owner 32628** 重新登记窗口，并先确认 avail ≥6144 稳定（不要与其他重实例并发起）。
2. 本轮中断与内存压力强相关（guardian 5 次 spawn gate 拒绝）：建议在起测试前先停止非必要实例，并避免 dev 首次启动的 3722 会话镜像对账与测试注入同窗。
3. `gsupservice.exe` 长期占用 TCP 9356，offset 23 的 CDP 不可用；后续领用请避开 9355–9357（9355/9357 亦被他路实例/保留占用）。
4. 共享核 `configHash` 已变化（非本叶写入），建议共享面 owner 侧确认是否有他线配置变更。
