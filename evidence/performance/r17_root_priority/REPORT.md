# R17-ROOT-PRIORITY 报告（新中层，独立）· 2026-11-20

> 角色：R17-ROOT-PRIORITY 新中层（独立；人类直接派单）。上游基线 = R17-NOTIFY（`test_reports/r17_notify/`，全树 commit 归因 + 终态事件合帧）。
> 纪律：G0（middle-layer，显式加载）→ popper-sword → popper-sword-coding；F40 唯一入口；四值；offset-77 配方；共享不重启；offset-59 不碰；按 PID 清场；资源门 6144 不降。
> 四锚已读原文（2026-11-20）：`.trae/specs/r17-dtotal-under-300/{spec.md,topology.md,tasks.md,checklist.md}` + `note.md`（读要点，不复制全文）；`r16_6` / `r17_notify` REPORT+ANALYSIS 作为基线证据。

## 0. 一句话结论

**root record 的 618ms（S1）100% 是渲染器主线程忙，主进程 build/send 仅 ~2ms（本轮新加只读锚实测钉死）。** sibling 整树 commit 的真正触发源不是「终态窗口事件」（R17-NOTIFY 的前提需修正），而是**帧处理里的 block/registry 同步写**——`f02m.evt(sibling)` 落在该 sibling commit **之后**（132139298 > commit 132139183）。因此「终态事件合帧/让渡窗口」无法移除 sibling commit。本轮据此实测一臂（非 root 终态 150ms 让渡窗口）：`notify_gap 631.0`（对基线 p50 748.9 / R17-NOTIFY nf-007 638.1，n=1，无显著增益）⇒ **按「无增益+引入 150ms sibling 翻转延迟」回滚**。`<100` = **FAIL（cluster 域地板 ≈255ms，见 §4）**；`<300` = **FAIL**（D_total 1016.8）；`n≥21` = **BLOCKED(resource_avail_low)**。本轮净产出 = 归因修正 + 主进程 `send_at` 永久只读锚（`sessionStreamIpc`）。

## 1. 证据源与口径

- 唯一入口：`test_reports/_harness/test_entry_adapter.py`；活测样本：`test_reports/r17_root_priority/measure/cases/{rp-001,rp-002,rp-003}*/`（rp-001/rp-002 BLOCKED，rp-003 PASS）。
- `notify_gap = render_start(root) − t_main`；`t_main = root terminal record.confirmedAt`（主进程）。四段：S1 主 send→renderer 触达 / S2 触达→store_post / S3 store_post→render_start / S4 render_start→t_ui(=render_ms)。
- **新只读锚**：`sessionStreamIpc.ts` record push 前 `logger.info('R17P root record send', {frameId, scope, confirmedAt, atMs: Date.now()})`（仅日志，不改投递语义）。据此把 S1 精确拆成「主进程 build/send」vs「投递+渲染器忙」。

## 2. 归因修正（popper：探针先于判定；红归因锚三件套）

### 2.1 主进程 build/send ≈ 2ms（实测，非推断）
rp-003-c2 主日志：
- record1：`confirmedAt=...10:55:38.687Z(=132138687)`，`R17P ... atMs=132138689` ⇒ **build/send = 2ms**。
- record2：`confirmedAt=...10:55:39.019Z(=132139019)`，`atMs=132139020` ⇒ **1ms**。
- 归因论证：`buildRootTerminalRecord`(:7936) 内 `resolveGovernanceChildId`(:7214) 为本地 libsql 点查（`SessionService.getKernelSessionMapping`），`emitTerminalRecord`(:7736) 同步遍历 listener，`sessionStreamIpc.ts:150` 同步 `webContents.send`。三件套（log:line 两行 send + 记录 confirmedAt + f02m 渲染锚）共同排除「主进程构建延迟」解释。

### 2.2 618ms 全在渲染器：连续忙（pre + sibling commit + gap）
rp-003-c2（`timing_decomp.json` f02m，ms，相对 t_main=132138687）：
| 段 | 区间 | 时长 | 判读 |
|---|---|---:|---|
| 主 send | 132138689 | — | build/send≈2ms（主） |
| pre | t_main→sibling `route_chunk` 132138923.6 | **236.6** | 渲染器忙；f02m 在 132138928 前无任何 `render_start` ⇒ **非集群树**工作 |
| sibling 整树 commit | `render_start` 132138928.3 → `iso_layout` 132139183.1 | **254.8** | 集群树 commit（label_end→label_layout 段占 195.7 = DOM commit/布局） |
| gap（sibling iso→root recvAt） | 132139183.1→132139299.7 | **116.6** | 当前不可判定（缺 renderer long-task/paint 锚；疑 commit 余波） |
| root recvAt→render_start | 132139299.7→132139318.0 | **18.3** | root 处理本身很快（与 nf-007 的 19.7 一致） |
| = notify_gap | 132138687→132139318.0 | **631.0** | |

### 2.3 sibling commit 的真实触发源 = block/registry 同步写（修正 R17-NOTIFY 前提）
同一 rp-003：`f02m.evt`（`clusterTerminalFactsStore.onTerminalEvent` 入口）三 id 全部落在 **132139298–132139299.4**，而 sibling commit 发生在 **132138928.3–132139183.1**（evt 之前）。⇒ 该 commit 由帧处理内 `handleSubagentTerminal` 的 `updateOneBlock`(/`subagentStateRegistry.settleFromEvidence`) 触发的 store 变更驱动，**不是** `eureka:cluster-terminal` 窗口事件。故 `terminalEventQueue` 的合帧/让渡对「移除 sibling commit」无效（本轮 A 臂实测印证）。

**红先证（两跑）**：RED = 预期「移除 sibling commit 则 root 更早」的断言在 hold 臂**未成立**（notify_gap 仍 631，sibling commit 仍在 evt 之前）；GREEN = 合帧 FIFO/root 同步 flush 单测仍 4/4 PASS。结论：候选「合帧可消 sibling commit」被**证伪**，登记为「当前机制不足以达成目标」，不写成已修复。

## 3. 本轮尝试（已回滚）与不变量

| 臂 | 改动 | 样本 | notify_gap | D_total | 结论 |
|---|---|---|---:|---:|---|
| 基线（clean2 p50 n=9） | — | 9 | 748.9 | 1002.5 | 参考 |
| R17-NOTIFY（nf-007） | 合帧 + root 同步 flush + root 首派 | 1 | 638.1 | 1016.9 | 保留（上轮） |
| **本轮 A（让渡窗口）** | 非 root 终态事件 `setTimeout(150ms)` 让渡（root 仍同步 flush） | rp-003-c2 | **631.0** | 1016.8 | **无增益 + 150ms sibling 翻转延迟 ⇒ 回滚** |

rp-003-c2 不变量（PASS）：`terminal_count=1`；root DOM flip=true（flip_count=3）；ids 唯一；commit_seq 存在（`__r17commit` seq=1，D_commit=231.6）；identity `abs_err=0`（red_first pair_ok）；`fs_entered=true`（node=10/label=2）。回滚后 renderer 产物 = R17-NOTIFY 原样（`terminalEventQueue.ts` 及其测试逐字复原）。

## 4. 物理剩余与 `<100 / <300` 判定

- 物理恒等（rp-003）：`A_main 145.2 + notify_gap 631.0 + render_ms 240.6 = 1016.8`。
- notify_gap 拆解（§2.2）：pre 236.6（**非集群树**）+ sibling commit 254.8（block/registry 驱动）+ gap 116.6 + root 处理 18.3。
- **cluster 域地板估算**：即使移除 sibling commit 与 gap（=371.4），root 最早在 pre 结束(~132138924)后处理 ⇒ notify_gap ≈ 236.6 + 18.3 ≈ **255ms**。⇒ **`notify_gap<100` 无法仅靠集群树改动达成**：必须先压缩「stop-click 后渲染器非集群树忙 236.6ms」，那超出「不重写 / 最小 renderer 改动」本轮边界。
- `render_ms 240.6` 中 `render_start→commit 212.2`（含 label_end→label_layout 135.1 = DOM commit/布局）；`<300` 需同时压 notify 与 render，本轮未达。**`<100`=FAIL；`<300`=FAIL。**

## 5. 下一刀（登记给后续轮，不冒充本轮成果）

1. **压 pre 236.6ms（最大、但非本域）**：定位 stop-click 后渲染器主线程 132138689–132138923 的占用者（疑 AgentChat/消息列表整树重渲染 + 面板刷新），需 renderer long-task profiler 锚。
2. **移 sibling commit（254.8ms）**：真正杠杆在 block/registry→集群树 vm 的重渲染路径（`updateOneBlock`/`settleFromEvidence`），非终态窗口事件。方向：让非 root 终态在 root 到达前不触发整树 commit（需评估 subagent block 同步写时序/既有测试），或使该 commit 廉价（label 全量 re-solve/reflow 收敛）。
3. **压 render_ms（240.6ms）**：label_end→label_layout 135ms 为 DOM commit/布局，需 profile。

## 6. 资源 / 合规 / 清场

- F40 唯一入口；单案 59.0s ≤112s；时间墙保持。资源门 6144 未降：rp-001/rp-002 **BLOCKED(resource_avail_low)**（avail_min 6132.6 / 5975，外部 opencode ~10 会话 ~8.8GB；总物理 28GB，波动），rp-003 起始 6697.6、min 6341.9（≥6144）PASS。
- 共享核/桥未重启；offset-59（5232/9392/23392）未碰；写面仅：`sessionStreamIpc.ts`（1 行只读日志锚）+ `test_reports/r17_root_priority/**`；`terminalEventQueue.ts`/其测试已逐字回滚。未写 `public/**`、核/桥、`current-note.md`。
- 清场：按自起 PID 树 `run_r17.py --stop`（见 `evidence/stop.log`），复核五口 FREE。

## 7. 闭合口径（四值，不压扁）

- PASS：归因修正（主 send 2ms 实测 + renderer-busy 逐段量化 + sibling commit 触发源修正）；不变量 rp-003 PASS；单测 4/4；清场本实例 PASS。
- FAIL：`notify_gap<100`（631.0）；`D_total<300`（1016.8）。
- BLOCKED：`n≥21 valid` / C0/C2 paired（resource_avail_low，门未降）。
- 已回滚：让渡窗口臂（无增益 + sibling 延迟）。
- 不可宣称：R17 全局闭合；G2（主线程 closeout）。task_id 见 GATE.ledger。
