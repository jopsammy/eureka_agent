# C5（F702 面-B · W4-05）fresh 消费者显式化 · verdict

> **状态 = 待独立复核（判定 owner ≠ 实现者）**｜角色 = 叶｜写面 = `EurekaAgentService.ts`（T-cherry-main）；`u0_http_bridge.py`（T-bridge）**未改**
> run = `run-20261126T045616Z`｜证据根 = `test_reports/f702/c/c5/run-20261126T045616Z/`
> 本条为**实现者自填**，不自称闭合；闭合由 leader / 独立复核裁定。

## 一、P0 现状（量化，`p0/forensics.md`）

- 已在显式 fresh 的主停止腿：`stopGovernanceChild` 入口 seed（`readKernelBusyFreshBounded`）+ `probeKernelBusyForStop`（R15 E11/round3 F4）。
- **残余缺口（叶子本叶补齐）**：级联停止腿 `pollKernelSessionIdle`（空闲确认，`:5781` 非 fresh）与 `runSessionCascade` 停止面快照（`:8310` 非 fresh）——依赖 EAS 120ms TTL / 桥 500ms 微缓存偶然失效。
- 时延上界（机制）：非 fresh 一次「实际已 idle」的读可被旧 busy 覆盖约 120ms（EAS）+ 500ms（桥）。

## 二、改动（`p6_verdict/impl.md` + `p6_verdict/impl.diff`）

- `pollKernelSessionIdle` 默认显式 fresh（经 `readKernelBusyFreshBounded`，500ms 有界/单在途）；`runSessionCascade.busyIds` + 四个级联确认点显式 `{fresh:true}`。
- **保留** 120ms EAS TTL 与 500ms 桥缓存（缺省不变、缓存不删）；注释写明「fresh = 显式旁路」。
- diff 权威性：反向重建 before 镜像 sha = `67CBBC71…A669DA`（= 写前记录）⇒ `6 hunks / +45 −11` 可复算。
- 冻结区（mirror `4243-4540` / stop-fresh `4573-4765` / 120ms TTL `4942-4946` + 三个语义函数窗）逐字 **SAME**。桥 sha **未变**。

## 三、m1–m6 四值

| 判据 | 结论 | 证据 | 形式入口 |
|---|---|---|---|
| **m1** 停止链显式消费 `fresh=1`（用于判定） | **PASS**（行为） | 单元 G1：`urls[1]=…/api/session/status?fresh=1`，`idle=false` 由 fresh 判定；live：`readCoalesceFreshRequests` +3、`fresh_bypasses` +2 | `UNDECIDABLE(entry_not_applicable)`（vitest RSS>1GB，adapter 门；D1/D2/D5 同 precedent） |
| **m2** 500ms 缓存保留（非 fresh 命中） | **PASS** | 桥 adapter：`BRIDGE_READ_COALESCE_TTL_MS=500`、非 fresh 2 次 `realCalls=1`、`readCoalesceTtlMs=500`；真实 HTTP `test_r15_stop_fresh_read` 4/4 | **adapter PASS** |
| **m3** fresh 不可用 → 明确降级 | **PASS** | 单元 G3：连续 fresh 失败 ⇒ `result=unknown`（非 false/非 idle）；桥注入错误后 `realCalls=2`（不缓存为成功） | 单元（entry_not_applicable）/ 桥 adapter PASS |
| **m4** 停止确认时延对比（不加大超时） | **PASS** | 机制：RED 130ms（零 fresh）→ GREEN **1ms**（fresh）；live：interrupt→fresh 确认 idle **61ms**（同刻非 fresh 仍报 busy） | 单元 entry_not_applicable；live 独立 driver |
| **m5** A4/A3/D3/D5 回归不破 | **PASS** | 桥 sha 未动（A3/A4 结构零回归）+ `c5_bridge_probe`（A4 delta 集/`sseDeltaDrops`、A3 mapper）adapter PASS；D3 2/2、D5 5/5、R15 E3/E11、f39W2 全 PASS；`typecheck:node` rc=0 | 桥 adapter PASS；vitest runner（entry_not_applicable） |
| **m6** live 真实链路 | **PASS** | `p5_live/live_summary.json`：busy 观测、fresh 消费+旁路、interrupt 200、idle fresh 确认、**61ms**、TTL 500、端口清理 FREE | 独立 live driver（全栈含核，RSS 门不适用） |

## 四、红先证（`p1_red/red_first.md`）

- RED（改前形态，m1/m4 各一条）：R1 `freshCount=0`（m1 失败）；R2 确认滞后 **dt=130ms**（m4 失败）——缺陷可复现、非恒真。
- GREEN（改后）：`fresh=1` 被消费、确认 **1ms**、fresh 不可达 ⇒ `unknown`（3 passed）。
- 同一断言两输入（`C5_MODE=red|green`），轮询间隔同参，不以加大超时凑。

## 五、回归（`p4_regression/regression.md`）

- 桥 adapter：`c5_bridge_probe` PASS；`test_r15_stop_fresh_read` 4/4 PASS。
- 主进程：D3 2/2、D5 5/5、R15 E3 + E11(6/6)、f39W2 PASS（Test Files 4 passed/1 skipped；Tests 40 passed/5 skipped；D5 另跑 5/5）。
- `typecheck:node` rc=0（2.91s）。
- 未触碰：`execution.py`/`router.py`/`http_api.py`/`event_port.py` sha SAME；`public/**` 零写。

## 六、live（`p5_live/live.md`）

- 隔离核 `23452` + 桥 `8790`、`deepseek:deepseek-flash`；「发长回复→停止」真实链路：busy 观测 ⇒ 非 fresh 播种 ⇒ 显式 fresh 读到 busy ⇒ interrupt(200) ⇒ fresh 首拍 idle，确认 **61ms**；同刻非 fresh 仍报 busy（陈旧窗实证）；清理按自身 PID，端口 FREE。

## 七、残余 / 未闭合（显式，不沉默）

1. **形式入口缺口**：adapter 对 vitest main / tsgo 子进程因 boot RSS 1.13–1.30GB > 1GB 默认门判 `BLOCKED(resource_rss_high)`；按 AGENTS §4.16，2048MB 例外不覆盖本类运行器。已按 D1/D2/D5 precedent 用专用 runner 留原始输出，**不写 adapter PASS**。若需 adapter 形式闭合，需人类授权将 vitest-main/tsgo 纳入 2048MB 例外或调整测量口径。
2. **live 覆盖边界**：本腿证桥+核端 fresh 通道；**EAS 停止链接线**由单元+静态证，未在 Electron 全栈重跑（未起 dev/Cherry）。
3. `__pollKernelSessionIdleForTest` 为测试挂钩（生产不使用）。
4. 级联腿每拍 fresh 为真实核请求：单会话正常路径首拍即 idle（1 次请求）；持续 busy 至预算上限时请求数随拍数增长（受 `STOP_CONFIRM_ATTEMPTS=40` 约束）；fresh 单拍受 `STOP_FRESH_RECHECK_TIMEOUT_MS=500ms` 有界，桥挂起时最坏每拍 ~500ms（返回 `'unknown'`，不伪造 idle）。本叶未改该预算。

## 八、回退开关

- **代码级回退** = 反向应用 `p6_verdict/impl.diff`（6 hunks；before sha `67CBBC71…A669DA`）。桥侧无需回退（未改）。
- 无新增运行时配置开关；既有 `EUREKA_STOP_BUSY_COALESCE_MS` / `EUREKA_BRIDGE_READ_COALESCE_TTL_MS` / `EUREKA_STOP_FRESH_RECHECK_*` 语义不变。
- 若临时止血可把 `pollKernelSessionIdle` 调用点改回不传 `fresh`（默认仍 true → 需同时改默认），或把 `runSessionCascade.busyIds` 去掉 `{fresh:true}` —— 即回退本叶两点。

## 九、s0601

**否**：未改 `public/**`、未改事件名/契约；未改 `execution.py` / `router.py` / `http_api.py`。
