# f34 T2 带 guard / T3 严格路径 —— 重试执行摘要（2026-11-03）

> 执行者：GL-S5-W1-INFRA / f34 叶（重试）。
> 性质：live 复验；**T2 七环取得完整有效样本**；**T3 严格路径未闭合**（见 §5）。
> 三值口径：`已闭合` / `未闭合` / `当前不可判定`；不放宽判据、不宣称 f34 闭合。
> 写面：仅 `test_reports/f34/**`、`.trae/documents/20261103_模块0_f34_T2T3重试.md`、`test_reports/instances/OFFSET_REGISTRY.md`（append）、f34 三锚（append-only）。**未改产品代码 / public / .eureka / AGENTS.md / git。**

---

## 1. 结论（三值）

| 项 | 三值 | 依据 |
|---|---|---|
| T2 三环（heartbeat / stream / arbitration） | **已闭合** | guard_t2b：activity_events=2379；frames=4880 / kernelSource=lease；arbitration/terminated confirmed=true |
| T2 全链（frameId 同值 / 父 user delta=0 / human 终止） | **已闭合** | probe verdict=observed（6/6 criteria + 8/8 self-check）；event frameId == kernel part record frameId |
| T3 严格路径（guard 驱动 + 后代终态） | **未闭合** | T3-5 窗口内 C 仍 running（红候选）；post 窗口收敛 succeeded；T3-1/T3-2 缺环；T3-0 严格口径（descendant>=2）未达 |
| M2 运行期样本 | **生效（human 路径）** | T2/T3 目标 `(actor,state,cause)=(human,cancelled,human_terminated)`，闭集合法 |
| M3 运行期样本 | **当前不可判定** | 父 task part 携带 `cancelReason.terminal.frameId`，但 `taskResult=true` 样本 0 条 |
| 共享核 / 桥 | **核本轮中断一次（guardian 自愈，owner 变更）** | 4096 `32628 → 40016`（01:25:21–01:25:44，generation 4）；8770 `39560` 全程不变 |

---

## 2. 资源门记录（AGENTS §4.16）

| 时点 | FreePhysicalMemory (MB) | 判定 |
|---|---|---|
| spawn 前（01:06） | **11399** | ≥6144 ✓ |
| dev 就绪后（01:07） | 9724 | ✓ |
| 执行中采样 | 7511 / 6789 / 7504 / 8265 / 7865 / 7321 / **6730（最低）** / 7490 / 6854 / 12026 / 9437 / 10032 / 9072 / 10187 / 10895 / 11352 | 全部 ≥6144 ✓ |
| 是否 <6144 连续 2 次 | **否**（最低 6730，未触发停止） | — |

> 采样间隔 ≤60s（每个执行步骤前后各一次），未出现资源门触发。

---

## 3. 共享面 owner 前后

| 时点 | 4096 | 8770 |
|---|---|---|
| 前置快照（01:06） | owner **32628** | owner **39560** |
| **中途事故（01:25:21–01:25:44）** | **32628 失活 → guardian respawn → 40016（generation 4 / leaseId 9c215d0f）** | **39560 不变** |
| 后置快照（清理后） | owner **40016**（`/api/health` 200） | owner **39560** |

- 本叶对 4096/8770 **全程只读**（GET/SSE 观测），**未重启 / 未停止 / 未替换**共享面。
- 核中断由 kernel guardian 自行恢复（`test_reports/kernel_standalone_events.log`：01:25:21/28/36 三次 probe_miss → 01:25:39 respawn → 01:25:44 respawn_ok pid 40016）。

---

## 4. T2（逐环）

> 执行器：`v4_probe.py --case f34_t2`（长时子代理 `ping -n 150`），guard：`f34_eureka_guard.py`（window 8000 / tick 3000 / grace 500 / confirm 2000 / deadline 120 / max-iterations 40 / root-mode never / no-repacing / `--event-path /event`）。

### 4.1 器械自检 / 红先证

| 项 | 结果 | 证据 |
|---|---|---|
| `--selftest-judge`（离线红先证） | 沿用上一轮 **ok=true**（28 + common 17；本目录未改动器械） | `../02_selfcheck_guard/selftest_v4.json` |
| probe 每案器械自检 | **8/8 True，failed=[]** | `T2/v4_f34_t2_20261103_013028.json` |
| 注入类自检 | `kernel_nonce=true`（核侧可检索） | 同上 |
| guard 参数契约 | `config.windowMs=8000` / `deadline_s=120` / `max_iterations=40` | `guard_t2*/heartbeat.json` |

### 4.2 逐环

| 环 | 判据 | 实测 | 三值 |
|---|---|---|---|
| T2-1 heartbeat | `stats.activity_events > 0` | **2379**（guard_t2b） | ✅ 已闭合 |
| T2-2 stream 主源 | stream 块有效 + frames>0 + kernelSource≠null | connected=true / **frames=4880** / kernelSource=**lease**（注：heartbeat schema 无 `stream.mode` 键，以 stream 块 + frames 判定） | ✅ 已闭合（口径注记） |
| T2-3 仲裁 | `kind=="arbitration" && status=="terminated"` 且 `result.confirmed==true` | session `ses_e62af1132…`，silenceMs=12648，confirmed=true，state=idle | ✅ 已闭合 |
| T2-4 帧同值 | record.frameId == event terminal.frameId（字符串全等） | event `trm_a10f8c7e-ac18-46d4-85c0-867a82013886` == 核 part `cancelReason.terminal.frameId` 同值 | ✅ 已闭合（主进程 record 未单独留痕，以内核侧同源 record 为对端） |
| T2-5 渲染层 | 目标节点 entered terminated | `target_terminal_cancelled ok`（state=cancelled / terminated=true / bucket=terminated） | ✅ 已闭合 |
| T2-6 零父 user | 父/根 user 增量 = 0 | parent_delta=**0** / root_delta=**0**（readable） | ✅ 已闭合 |
| T2-7 器械自检 | 8 项全 True | ok=true / failed=[] | ✅ 已闭合 |

**T2 总三值 = 已闭合（本轮 live 样本，基线 = 4096 owner 40016）**

关键样本：
- `T2/v4_f34_t2_20261103_013028.json`（verdict=observed，ok）
- `T2/v4_f34_t2_20261103_012420.json` / `_012549.json` / `_012247.json`（过程样本：mapping/时序假红，见 §7）
- `guard_t2b/events.jsonl`（arbitration）、`guard_t2b/heartbeat.json`
- `db_record.py` 复算核 part record（frameId 同值）

---

## 5. T3（逐环，严格路径）

> 执行器：`v4_probe.py --case f34_t3`（`nested3`，未改判据）；guard_t3（同参数，root=`ses_e62abcf3…`，`--event-path /event`）。

| 环 | 判据 | 实测 | 三值 |
|---|---|---|---|
| T3-0 前置 | depth≥2 且 descendant_count≥2 | depth=**2** ✓，descendant_count=**1**（严格口径 <2） | **当前不可判定**（严格口径未达；probe 自身 precondition 通过） |
| T3-1 逐层解链 | arbitration/terminated 计数 ≥ 层数 | guard_t3 窗口内 **0** 条 arbitration | **当前不可判定（缺环）** |
| T3-2 父只收 terminal 投影 | fallback==0 且 skipped≥1 且 /prompt==0 | 无 guard 事件可判（fallback 0 / skipped 0） | **当前不可判定（缺环）** |
| T3-3 零父 user | 父 user delta=0 | parent_delta=**0** / root_delta=**0** | ✅ 已闭合 |
| T3-4 H1=A 原因对 | human 驱动 → (human,cancelled,human_terminated) | event actor=human / state=cancelled；核 part cause=human_terminated | ✅ 已闭合 |
| T3-5 后代同终态 | 后代全部 terminal（窗口内） | 窗口内 depth3 `session_…95d0w5234` **running**；**窗口后（约 +2–3min）收敛为 succeeded** | **未闭合（窗口内）/ 产品红候选，窗口后收敛** |
| T3-6 器械自检 | 8 项全 True | ok=true / failed=[] | ✅ 已闭合 |

**T3 总三值 = 未闭合**（T3-5 窗口内未达成 + T3-1/T3-2 缺环 + T3-0 严格口径未达）。

- 关键证据：`T3/v4_f34_t3_20261103_013544.json`（verdict=observed_partial，criteria_failed=[descendants_also_terminal]）
- `T3/post_descendants_dom.json`：depth0 succeeded / depth1 succeeded / depth2 cancelled / **depth3 succeeded（窗口后收敛）**
- `T3/v4_f34_t3_*.json` 内 `descendants_also_terminal.actual.missing=[ses_e62ab4532…]`

---

## 6. M2 / M3 样本

| 项 | 样本 | 三值 |
|---|---|---|
| M2（T2） | 核 part `cancelReason.terminal = {frameId: trm_a10f8c7e…, state: cancelled, cause: human_terminated, actor: human}`；闭集合法 | 生效（human 路径） |
| M2（T3） | 核 part `cancelReason.terminal = {frameId: trm_fd4f7720…, state: cancelled, cause: human_terminated, actor: human}` | 生效（human 路径） |
| M3 | 父 task part `cancelReason.terminal.frameId` 同值，但 `taskResult=true` **0 条** | **当前不可判定**（无 taskResult 样本） |

---

## 7. 器械/时序假红登记（不判产品红）

1. **R9_CHERRY_DB 未设置**：offset-26 的 agents.db 在 `test_reports/instances/dev-26/userData/Data/agents.db`；未设置时 probe 读默认用户库 → `root_kernel=null` / 子节点无法 kernel 映射 → 假红。**修正**：显式 `R9_CHERRY_DB`。登记为器械配置事实。
2. **UI 根 phase 滞后**：根 kernel 已 idle，但 `data-r9-root-phase` 仍 `working`（窗口后需一轮正常完成才回 idle）→ `composer_ready` 假红。修正：先注入 neutral 轮次使 phase 回落 idle 再跑案。
3. **子代理复用/排队**：根会话忙时注入会排队；`task` 工具可能复用既有子会话，DOM 不重绘 → probe 观测窗内无新 running 子节点。修正：使用新会话 + `新的子代理` 提示词。
4. **UI 观测窗 vs 投影收敛**：T3-5 在窗口内 C=running、窗口后（+2–3min）收敛 succeeded → 判据时间窗问题（登记，不改判据）。

---

## 8. guard 参数与运行结果

| guard | pid | 参数 | 结果 | 边界 |
|---|---|---|---|---|
| guard_t2（首窗） | 29708 | window 8000 / tick 3000 / grace 500 / confirm 2000 / deadline 120 / max-iter 40 / `/api/event` | stopReason=`deadline_s=120.0`；stream 间断 closed → 多次 blind | 正常有界退出（未越界） |
| guard_t2b（三环） | 44292 | 同参数 + `--event-path /event` + `--root-mode never` + `--no-repacing` | arbitration/terminated confirmed=true；activity 2379；frames 4880；**人工精确 PID 停止**（早于 deadline） | 未越界 |
| guard_t3 | 29716 | 同 guard_t2b | no eligible candidate（T3 后代已 idle/U I running 不一致）；activity 588；frames 1250；**人工精确 PID 停止** | 未越界 |

- 全部 guard 为**无窗** spawn（`creationflags=0x08000000`），无可见窗口。
- `--root-mode never`：仅为避免根会话被 guard 终止（安全项），不影响 T2/T3 判据；T2-3 仲裁目标是 depth1 子节点。

---

## 9. 清理

| 项 | 状态 |
|---|---|
| 自有 guard | guard_t2 自然退出；guard_t2b / guard_t3 精确 PID（44292 / 29716）停止；无残留 |
| 自有 dev-26 | 精确 PID 逐个停止：electron 43948/43436/34560/10144/8424/**30496**、esbuild 5424、vite node 34224、launcher **41476**、conhost 34716/42388；**未 /T 树杀、未按名** |
| 5199 / 9359 / 23359 | **FREE**（post_snapshot bind ✓） |
| 4096 | owner **40016**（guardian 恢复，非本叶拉起） |
| 8770 | owner **39560 不变** |
| OFFSET_REGISTRY | append 领用（26）+ 释放（26） |
| 非自有进程/会话 | **未触碰**（仅读共享核；未 kill 他线会话） |

---

## 10. 共享核中断时间线（事故登记）

| 时间（+08） | 事件 |
|---|---|
| 01:06 | 前置快照：4096 owner **32628** / 8770 owner 39560 / free 11399MB |
| 01:25:21 | guardian `probe_miss` 1 |
| 01:25:28 | `probe_miss` 2 |
| 01:25:36 | `probe_miss` 3（threshold 3） |
| 01:25:39 | `respawn` attempt 1（delay 0） |
| **01:25:44** | **`respawn_ok` pid 40016 / leaseId 9c215d0f / generation 4** |
| 01:30:28 | T2 清洁样本（新核 40016 基线） |
| 01:35:44 | T3 样本（新核 40016 基线） |
| 清理后 | 4096 owner **40016**（health 200）/ 8770 owner **39560** |

- 本叶**未重启/未停止**共享核；中断与恢复均由 guardian 完成。
- 归因：**未定**（可能性：本叶 dev + 2 guard + `/event` 高流量订阅 + 多会话并发压力；同窗 01:11/01:18 亦各有单次 probe_miss 未触发重启）。**登记 N12，待共享面 owner/人类定性。**
- 按任务书「核再次 degraded ⇒ 停手 + 事故登记」：本叶在采集完成后**停手**，未再发起新的 live 用例。

---

## 11. 证据索引

- `pre_snapshot.json` / `post_snapshot.json`
- `dev26_launcher_stdout.log`、`dev26_launcher_pid.txt`
- `T2/v4_f34_t2_20261103_013028.json`（**主证据**）、`T2/v4_f34_t2_20261103_012420.json` 等过程样本
- `T3/v4_f34_t3_20261103_013544.json`（主证据）、`T3/post_descendants_dom.json`
- `guard_t2/`、`guard_t2b/`、`guard_t3/`：`heartbeat.json` / `events.jsonl` / `guard.pid` / 启动器 PID
- `db_record.py` / `db_m3.py` / `db_frameid.py` / `db_check*.py`：核库只读复算脚本
- 根因/口径：本文件 §7；f34 `LIVE_PREREQ.md` §5/§6；`T3-5_ROOT_CAUSE.md`

---

## 12. 未闭合项（append，不删旧项）

| # | 项 | 状态 |
|---|---|---|
| N9 | T2 三环 + 全链 | **已闭合（本轮）** — 基线 owner 40016 |
| N10 | T3 严格路径 | **未闭合** — T3-5 窗口内 C running（窗口后收敛）+ T3-1/T3-2 缺环 + T3-0 严格口径未达 |
| N11 | 共享核中断（上一轮 00:50 / 本轮 01:25） | **已由 guardian 恢复**；根因未定 |
| N12 | 本轮核中断（01:25:21–44，32628→40016，generation 4） | **事故登记，根因未定**；本叶停手 |
| N13 | T3-5 判据时间窗 vs 投影收敛（窗口内 running / 窗口后 succeeded） | **待人类裁决**（与 N6 同域） |
| N14 | M3 `taskResult=true` 无样本 | **当前不可判定** |
| N15 | `R9_CHERRY_DB` / UI phase / 子代理复用：器械时序事实 | **已登记**（§7），不改判据 |
