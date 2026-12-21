# 独立验收 · 修复组最终产物（2026-12-08 · 独立验证者）

> 只信自跑证据；未改产品代码；未 kill 用户实例（20440/10552/23324/21556/22848 仍在跑旧构建）。证据落盘本目录（log_*.txt / r2_oserror_control.py / 本文件）。

## 1) 部署闸门 C1（字节级，非显示串）
| 产物 | mtime | 字节级 marker | 判定 |
|---|---|---|---|
| cherry out/main/index.js | 2026-12-08 13:42:37 | `liveness-gated`=True；`if (hsg !== null)`=**False** | PASS |
| cherry out/renderer/assets/HsgEntry-Rq6Xzjsk.js | 13:42:58 | `hsg-selfheal-v2`=True；`127.0.0.1:8779`=True；`source=prokaryon`=**False** | PASS |
| module13 ui/dist/index.js | 13:42:26 | `hsg-selfheal-v2`=True | PASS |
| 源 mtime | EurekaAuxServices 13:15:55 / HsgEntry 13:41:10 / u0_cui_producer 13:21:46 / start_dev 13:41:49 | 均早于对应 out | FRESH |
结论：源码修复**已进入实际运行产物**（非仅源码）。**但运行中的 Electron(12:48:56) 判定仍为旧构建，需用户重启才生效。**

## 2) 独立复跑测试（我的进程，不经修复组）
| 套件 | 命令要点 | 实际 | 修复组声称 | 差异 |
|---|---|---|---|---|
| R2 pytest | python -m pytest test_u0_cui_producer_ssetimeout.py | **1 passed (2.05s)** | 1 | 0 |
| R3 vitest main | vitest run EurekaAuxServices.test.ts RuntimeEngageProviders.test.ts --project main | **19 passed (2 files)**：EurekaAuxServices 11 + RuntimeEngage 8 | 11（指 EurekaAuxServices） | 0（11 吻合；另 8 为同批回归） |
| GN1 module13 | vitest run（全套） | **42 passed (6 files)**：selfheal 2、dom.ui 24、pure.logic 12、dist.smoke 1、selfcheck 2、redfirst 1 | selfheal 红先证 2 | 0 |

## 3) 红先证独立核验
- **R2**：自写 stdlib 对照（r2_oserror_control.py）复现旧毒化：read#1=`TimeoutError('timed out')`（旧 except 捕获）；**read#2/#3=`OSError('cannot read from timed out object')`**（旧 except 不捕获→transport_error→rc0）。→ pytest GREEN 有判别力（旧实现必红）。PASS。
- **GN1**：无 git HEAD（repo 无提交）无法对旧构建复跑；机制核验：`summaryRetryMs` 驱动指数退避重探，ready/unmount 清 `clearRetryTimer`；旧实现无重探→waitFor ready 超时必红。判别力=**推断**（未对旧产物实跑）。

## 4) 逐项验收（PASS/FAIL/BLOCKED/UNDECIDABLE，不压扁）
| 项 | 判定 | 证据 |
|---|---|---|
| C1 | **PASS** | 上表字节级 marker + mtime；源码≤out |
| A1 | **PASS** | 8779 LISTEN(pid 22848)；`/api/summary` 200 claims=135 |
| A2 | **PASS** | constellation.html 200(31729B)；real_snapshot.json 200(160319B)；built iframe 含 8779、**无** source=prokaryon |
| A3 | **BLOCKED(live)/PASS(机制)** | 机制：out/main 含 liveness ensureHsg；EurekaAuxServices 单测证 summary 不健康→spawn、健康→attach。live engage 是否真 spawn 需重启实例，**不可在不动实例下验** |
| A4 | **PASS(单测)/BLOCKED(live 时序)** | selfheal 2 测试 by：首探失败→不重挂自动 ready→ready 后停重探→卸载清定时器 |
| A5 | **FAIL(不在本次修复范围)** | `/api/hsg/snapshot` 仍 anchors=[]、d2.rows=0、index.enabled=false（D2 无冷种子未动） |
| B1 | **BLOCKED** | 当前无 u0_cui_producer/standalone 进程；运行实例为旧构建，需重启后 live |
| B2 | **PASS(源/单测)/BLOCKED(live)** | R2 pytest + 红对照证明空闲不再退出；live 常驻需重启后验 |
| B3 | **PASS(源/对照)** | 红对照复现 OSError poison；修复置 stream socket 阻塞+读线程，毒化路径消失 |
| B4 | **BLOCKED** | 需受控 kill producer 验守护重启（不动用户实例下不可做） |
| B5 | **BLOCKED+残余风险** | 守护 `_kernel_dead` 仍自退（u0_aux_guardian:823-851 未改）；恢复仍依赖再次 engage |
| B6 | **BLOCKED** | B4 learner `PermissionError:[WinError5]` 未改，需重启后看新 ward 日志 |

## 5) 反例/回归扫描
- GN1 定时器：`setTimeout`（非 setInterval）+ 指数退避上限 5s；ready 时 `retryStepRef=0`+`clearRetryTimer`；卸载 `clearRetryTimer`。单测「unmount 后不再探测」PASS。无无界轮询。 **PASS**
- R2 关停/丢帧：reader_stop→socket.shutdown→close→join(3s)→flush data_buffer；eof/error FIFO 先于终止，正常路径不丢帧；仅显式 deadline/stop_file 时队列内未取条目丢弃（有界、可接受）。 **PASS(轻微)**
- R3 重复 spawn：守护 `CrossProcessLock`+guard record→`already_running`(return 3)(u0_aux_guardian:627,1069-1077,1186,1235)。ensureCui 每次 ensure 调 launcher（无健康门），靠守护秒退；engage 频率低→仅进程churn，非风暴。 **PASS(轻微)**
- staleness roots：start_dev:6731-6732 已并入 `ui/react/src`+`ui/dist`；针对性 mtime FRESH；测试产物由 `_is_renderer_test_artifact` 排除。 **PASS**
- 构建一致性：out/renderer 的 HsgEntry 含 selfheal v2（来自新 ui/dist）；out/main 含 liveness、无旧 latch。 **PASS**

## 6) 发现的新缺陷/回归/残余（严重度）
- N1【中·残余】live D2 `/api/hsg/snapshot` 仍空（A5）——默认页读静态 135 不受影响，`?source=prokaryon` 仍“确认空”。非本次修复目标。
- N2【中·残余】engage 触发仍只挂 `probeFirstPrompt().accepted`（index.ts:702）+ prewarm 门(669)；index.ts 未改。kernel 未就绪时 engage→不拉 aux；无 activation/finalize 兜底 ensure、无周期 ensure。
- N3【中·残余】守护 kernel_dead 自退未改；会话中核重启后 aux 不自回，需再次 engage。B5 不满足“自动恢复”。
- N4【低】ensureCui 无 CUI 健康门，每次 ensure spawn 一个 launcher（守护秒退）；仅 churn。
- N5【信息】修复已进产物但运行实例仍旧构建（12:48/12:54）；必须用户重启。
- N6【低】R2 finally 仅 flush data_buffer；deadline/stop_file 时队列内未处理行丢弃（有界）。

## 7) 一句结论
**现有产物能解决用户“重新双击 bat 后核心症状”的主体**：engage→liveness ensure 拉起 HSG 守护；8779 晚起由 HsgEntry 自愈（无需重挂）；CUI producer 空闲不再因 OSError 退出（红对照已证旧毒、pytest 已证修复）——但**必须用户重启**（运行实例仍旧构建）。**仍差**：N2 engage 早于 kernel 就绪不拉 aux（需再 engage）、N3 会话中核重启后不自回、N1 live D2 仍空（默认页不受影响）、B6 WinError5 未复验。**只能 relaunch 后 live 确认**：A3（engage 真 spawn guardian）、A4（晚起自愈真实时序）、B1-B6（producer 常驻/受控杀重启/核重启复起/无 WinError5）。
