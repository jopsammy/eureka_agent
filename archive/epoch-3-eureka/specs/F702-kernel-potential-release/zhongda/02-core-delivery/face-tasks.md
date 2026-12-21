# 面-B · 核心执行与事件链面 · face-tasks（执行面，派生）

> **派生**：派生自 F702 v2.2 tasks §一/§三/[P] 合法性/§四/§六/§9.5。
> **排程铁律**：`session/execution.py` 全段（A2/B1/B3/B9/E2/B8）与 cherry-main EAS（D5→D1→D2→D3→D4→C5）为**单写者串行车道（非 [P]）**，禁止同批并发；[P] 组仅收「文件互异 + 无组内严格依赖」的跨车道点。

## 一、面内批次

| 批 | 成员 | 性质 | 装置 | 门关系 |
|---|---|---|---|---|
| B-W1 | E1 | 单 | STATIC | 门后首 |
| B-W2 | A1→A2→C4b→A3→A5→A6 | 单车道（http/event/router 串行） | ISO-KB | 门后 |
| B-W3 | B1→B3→B9→E2→B8（接 A2 后） | **execution 串行车道（非 [P]）** | ISO-KB | 门后 |
| B-W4 | D5→D1→D2→D3→D4→C5 | **cherry-main 串行车道（非 [P]）** | STATIC/SI | 门后 |
| B-W5 | {A4(bridge), C2(router)} | **[P]** | ISO-KB | W2/W3 后 |
| B-W6 | {C3(bridge), C1(adapter+router)} | **[P]** | ISO-KB | W5 后 |

> 说明：execution.py 与 EAS 是文件级单写者，故其点**不放进任何 [P] 组**；[P] 仅 W5/W6 两组（文件互异、无组内严格依赖）。

## 二、[P] 组与合法性（本面点）

| 组 | 本面成员 | 写面不相交依据 | 组内依赖自检 |
|---|---|---|---|
| B-W5 | A4（bridge）, C2（router+readmodel） | bridge ≠ router/readmodel | A4←E2（W3，已前）、C2←A1（W2，已前）；无组内依赖 |
| B-W6 | C3（bridge）, C1（adapter+router） | bridge ≠ adapter/router | C3←A2（W2）、C1←C2（W5）；无组内依赖 |

> 执行/EAS 串行车道不计入 [P]；实际并发 ≤3（R=3 资源门 + 同文件单写者）。

## 三、三值状态（点级）

| 点 | 点级三值 | 动作态 |
|---|---|---|
| E1 / A1–A6 / C1–C5 / D1–D5 / E2 / B1 / B3 / B8 / B9 | **`已闭合`（人类签收 2026-11-26）** | `已完成`（22 点机制级 + live/live 等效覆盖；残差全收口；见 §八 v24） |

## 四、逐次委派台账（actual agent id 由拉起方回填，禁填状态）

> **2026-11-26 口径**：本表为**逐叶动作态历史**（首轮落地期）。面-B 已于 **2026-11-26 人类签收闭合**（见 §八 v25）；**点级三值以 §三 为准**（现 = `已闭合`），本表「未闭合/待复核」字样属当时记录，不构成现行状态。

| 阶段标签 | 批次 | subagent_type | 任务包 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| E1 | B-W1 | general | G07 契约解钉 + s0601（模块侧 S1/S2/S3/S10/S14/S15） | `test_reports/f702/e/e1/**` | 契约回滚 | `ses_dec91012cffeReMBYOkg4d6KtS` | `已完成（模块面 6/6；公共面 Geass 已落 1.1.0；E1 整体 → E2）` |
| A1 | B-W2 | general | G01 投递 | `test_reports/f702/a/a1/**` | 50ms 轮询 | `ses_dec90c7fdffeRShd18eCx6QSud` | `已完成（机制级 4/4 PASS；live 腿 BLOCKED(kernel_window)；点级仍未闭合）` |
| A2 | B-W2 | general | G03 终态 | `test_reports/f702/a/a2/**` | 旧读路 compat | `ses_dec771189ffeBrOpZctbtC9Xyt` | `已完成（前置步0 5/5；五判据机制级 PASS；产品码零改动；live BLOCKED(kernel_window)）` |
| C4b | B-W2 | general | G05 入口护栏 | `test_reports/f702/c/c4b/**` | 移除护栏 | `ses_dec6355a6ffeASelgVWxicX2Sr` | `已完成（6/6 机制 + **live m1–m4 PASS**：503+`Retry-After: 1`、释放后再连 200、A1 0.0/s+21/21）` |
| A3 | B-W2 | general | G20 桥映射 | `test_reports/f702/a/a3/**` | 旧 mapper | `ses_dec637a00ffeP89iugJx9A2P2D` | `已完成（映射 5/5 + 幂等/双形；additive 162 行；live BLOCKED）` |
| A5 | B-W2 | general | G04 去扇出 | `test_reports/f702/a/a5/**` | fan-out | `ses_dec6355a6ffeASelgVWxicX2Sr` / A5-FIX `ses_de98b4eaaffeeB34kO1Z2PJCKx` | `已修复（live 暴露冷启动自死锁→抽 _locked 体；live S=10/20/50/100 **N/N**、驱动恒 1；A1 21/21 回归）` |
| A6 | B-W2 | general | G15 错误帧 | `test_reports/f702/a/a6/**` | 旧错误码 | `ses_de9e34b19fferplsgvSyYxKU7M` / 契约 `ses_de8fb89d6ffeUlbWLExdiSLpLQ` / 测试 `ses_de8f76a19ffej7QjBHDHoIgPRr` | `已完成（EOF 前 error 帧 + 码纠正；live 子证 PASS；**schema 1.0.0 已落盘 + 契约测试 27 passed（含 enum↔ERROR_CODES 防漂移）**）` |
| B1 | B-W3 | general | G02 上限/安全阀 | `test_reports/f702/b/b1/**` | 恢复上限 | `ses_dec6327bcffeCsBvqrMz3dZQqj` | `已完成（5/5 步；V1–V4 机制 + **live 四阀 PASS**（TX_STOP_TIMEOUT/TX_UNAVAILABLE/interrupted）；无轮次上限 live 6×tool）` |
| B3 | B-W3 | general | G09 lease | `test_reports/f702/b/b3/**` | 仅 E12 | `ses_dec44a0feffedDiBhSP2PZZqVp` | `已完成（人类裁决 A；58/58 + run2 复活；**live：release +2ms 晚于末条事实、FENCING_STALE、run2 token 2→4**）` |
| B9 | B-W3 | general | G10 淘汰 | `test_reports/f702/b/b9/**` | 不淘汰 | `ses_debfb0733ffeP5atXJ7GNjkYfY` | `已完成（机制 m1–m5 + **live m1–m4 PASS**：24 会话/上限 8/峰值 8/busy 未淘汰/重建一致）` |
| E2 | B-W3 | general | G06 增量投影 | `test_reports/f702/e/e2/**` | delta_sink=None | `ses_de9f442c9fferqRrVsljj33Xpl` / E2-LIVE `ses_de9d10f35ffeBK6cbn7q0yXanP` | `已完成（机制 553→200ms；**live C′p50 288.1ms ≤424.5**；短回复 0；写放大 +7.58%/+4.13%；fencing=0）` |
| B8 | B-W3 | general | G19 tool_intent（V5=A） | `test_reports/f702/b/b8/**` | 维持硬门（异常） | `ses_de9e38a12ffeNYQs5mwyWv3NM3` | `已完成（默认给工具；5/5 + tools_none=0；179 回归；live PASS）` |
| D5 | B-W4 | general | G20 主进程 | `test_reports/f702/d/d5/**` | 旧 mapper | `ses_de9f3f89bffeExYPaUpG8eSrBw` | `已完成（零改动；帧级 5/5 + **LIVE PASS**：真核+真模型→真 EAS→store MAIN_TEXT）` |
| D1 | B-W4 | general | W4-07 去 4096 | `test_reports/f702/d/d1/**` | 旧 resolve | `ses_dec4478b5ffeImRjXDpe9zyN9B` / D1-FIX `ses_de98b3276ffeT2ODXfPabdiSBs` | `已修复（live 暴露 legacy limit 3000>核上限 200→400；clamp+一次重试；live d FAIL→PASS；冻结区未变）` |
| D2 | B-W4 | general | W4-01 热扫 | `test_reports/f702/d/d2/**` | 低频兜底 | `ses_dec15c9e2ffe1GGugwPLG2qe0X` | `已完成（1Hz→事件驱动+增量+5s 兜底；RED 5F→GREEN 6P；live BLOCKED）` |
| D3 | B-W4 | general | W4-02 看门狗 | `test_reports/f702/d/d3/**` | 失败关闭 | `ses_debfac51affeOfU8G1QQJB98LP` | `已完成（证据源 /message→/state canonical；m1–m3 机制 PASS；live BLOCKED）` |
| D4 | B-W4 | general | W4-04 语义 | `test_reports/f702/d/d4/**` | 仅文档 | `ses_debfac51affeOfU8G1QQJB98LP` | `已完成（doc-only；1200 常量 diff=0；1820ms 推导可复算）` |
| C5 | B-W4 | general | W4-05 fresh | `test_reports/f702/c/c5/**` | 保留 500ms | `ses_de9d12db5ffeyAVHhdjsC702o8` | `已完成（级联停止腿显式 fresh；m1–m6 机制 PASS；live 61ms；500ms 缓存保留）` |
| A4 | B-W5 | general | G16 delta 分类 | `test_reports/f702/a/a4/**` | 旧分类 | `ses_de9e36993ffe0jTWVixLRXnb89` | `已完成（覆盖率 100%；started/ended 永不丢；丢帧计数；live PASS）` |
| C2 | B-W5 | general | G14 catch_up | `test_reports/f702/c/c2/**` | 账本读路径 | `ses_dec445728ffe0SEfO6hsT6QjzW` | `已完成（批事务 p50 27ms / 热读 0.024ms / 回压 0 / router 接入；live BLOCKED）` |
| C3 | B-W6 | general | G12 run_start_seq | `test_reports/f702/c/c3/**` | additive s0601 | `ses_debfae774ffe3TS2Y1dIhKd7vF` / C3-FIX `ses_de9f41da6ffev0nbil5g3ew2j5` | `已解（C3-FIX：adapter 白名单+桥核值优先；m1–m7 含 live PASS；待独立复核）` |
| C1 | B-W6 | general | G13 核 busy | `test_reports/f702/c/c1/**` | 全表 | `ses_dec15eb95ffePL73SZ0yfrlpVw` | `已完成（query_count=1 / 395B / p50≤1.072ms；live BLOCKED）` |

## 五、微断面台账（迭代点：A1/A2/A5/B1/C1/C2/E2；P5 五阶段）

> 每点：预注册冻结（做法+阈值+测量+预算）→实施→独立反馈证据→判定→未达再实施。**禁一次串行假完成**。预注册 15 字段（tasks §9.5）；两门分离 `prereg.mtime<P1 采样 start`；阈值后派生。**P2 fail→回 P0 新轮，禁改判据凑绿**。红先证两跑。

| 点 | Gf | 预算 | 记录模板 |
|---|---|---|---|
| A1/G01 | 端口≈0；10048=0；21/21；ledger_but_not_live=0 | 不设硬上限、>5 轮汇报（V11） | (prereg_v, 实施, 独立证据, 判定) |
| A2/G03 | 200+p95≤5ms+14/14+503=0+exactly-once | n=4/4→21 | 同上 |
| A5/G04 | S=50 O(1)；连接斜率≤0.1；无泄漏 | S 档 10/20/50/100，unlock 10→20→50 | 同上 |
| B1/G02 | 5 步 5/5；四类安全阀注入通过；无固定轮次上限 | 定性+注入，>5 轮汇报 | 同上 |
| C1/G13 | 1.739ms/374B；query_count=1 | N 档 10..103，每档 n=21 | 同上 |
| C2/G14 | catch_up p50≤350ms；热读≤1ms；回压=0 | n=5→21 | 同上 |
| E2/G06 | p50≤424.5ms；写放大≤+10% | P1 5 次有 delta 且 fencing=0→n=21 | 同上 |

## 六、三段交接（强制）

- **(1) 工程过程**：派生自 tasks §一/三/四/六/9.5。
- **(2) 交接状态**：**`已闭合`（人类签收 2026-11-26）**；门 OPEN（2026-11-25）→ 22 点首轮落地 → live 回填 → 残差全收口 → GN-004 三审 CAUTION。
- **(3) 最终结果**：批次（W1/W2 单车道 + W3/W4 串行车道 + W5/W6 [P]）+ 台账 + 7 点微断面 + live 回填 l1–l5 + 残差收尾 laneA–laneG 在案；随签残差见 §八 v24。

## 七、变更区（append-only）

> v0（2026-11-24）：派生首版。
> v1（2026-11-24）：5 面重构——并入 B1/B3/B8/B9。
> v2（2026-11-24）：GN-004 HARD-3 修——execution.py 全段与 EAS 改为单写者串行车道（非 [P]）；[P] 仅 W5{A4,C2}/W6{C3,C1}（文件互异、无组内严格依赖）。

## 八、执行留痕（门后 · append-only）

> **v3（2026-11-25，面-B 门后首两叶返回）**
> 1. **E1 模块侧**（`ses_dec91012cffeReMBYOkg4d6KtS`）：S1/S2/S3/S10/S14/S15 = `已闭合（模块契约面）`；证据 `test_reports/f702/e/e1/run-20261125T160134Z/`（RED-first VALID，JSON_OK/DRIFT_HITS=0）。**E1 整体仍 `未闭合`**（S4–S9 属 E2）。**leader 裁定**：接受同批同步 `contracts/architecture_contract@1.md`（narrative 镜像；`contracts/**` 在面白名单内；before/ 快照在证据目录）——理由 = 字面漂移断言要求全仓一致，`.md` 无消费者。
> 2. **A1**（`ses_dec90c7fdffeRShd18eCx6QSud`）：G01 根因 = **(c) 写帧丢失为主 + (a) 游标失效放大**（(b) 订阅时序竞态不成立，8.2ms 即投递）；机制级 4/4 `PASS`（0.0/s、unhandled=0、21/21、ledger_but_not_live=0），live 腿 `BLOCKED(kernel_window)`；prereg 门成立（prereg 16:11:59Z < P1 16:16:52Z）；红先证经适配器 + 消融 `EUREKA_SSE_A1_FIX=0` 复现失败（load_bearing=true）。**点级三值 `未闭合`**（待独立复核 + live）。回退开关 `EUREKA_SSE_A1_FIX=0` 保留。
> 3. **新发现冲突（跨叶）**：`session/test_r15_run_contract.py:129` 硬钉 `truth_hot_contract@0 == "0.2.0"`；E1-S10 升 0.3.0 后 `1 failed / 4 passed`。处置 = 交 T-exec 车道下一叶（A2）作**前置步 0** 修断言（改「按最新 changelog / ≥0.3.0」），**不得回退契约版本**。登记为「E1 下游测试漂移」，非回退项。
> 4. **写面冲突发现（已排程修正）**：`/state` 出口位于 `session/http_api.py`（`_RE_STATE`）与 `session/router.py`（`_state` 取 shard），故 **A2 与 C4b/A5 不可同批**；按 W2 顺序 A2 先行，`C4b→A5` 顺延至 A2 释放 T-http/T-router 后。
> 5. **本波次拓扑**：A2（写：event_port/execution/adapter/bridge/http_api/router）∥ D-pre（**只读**取证：D5→D1→D2→D3→D4→C5 就绪包）。并发 2，文件面不相交。

> **v4（2026-11-25，A2 与 D-pre 返回 + leader 拓扑裁定）**
> 1. **A2**（`ses_dec771189ffeBrOpZctbtC9Xyt`）：前置步 0 = `test_r15_run_contract.py` 版本硬钉修复（RED `1 failed` → GREEN `5 passed`，未回退契约）；A2 本体五判据**机制级全 PASS**（200 + p95 **1.726ms** n=21 / 14/14 / 503=0 / exactly-once / 单 durable writer 静态），**产品 `.py` 零改动**（R15 已具备）；live 腿 `BLOCKED(kernel_window)`；A1 回归 PASS（0.0/s、21/21、0）。**点级三值 `未闭合`**。
> 2. **A2 口径待裁（登记，不阻断）**：`router._recover`（死分片恢复 reason=failed）是否计入 V1=A「第二条终态写路」。实现者主张「单 durable writer + 2 触发」。**leader 初裁**：按「单 durable writer + 2 触发（主路 / 死分片恢复）」登记，不视为第二条写路；若 GN-004/人类持异议再改。回看入口 = `test_reports/f702/a/a2/run-20261125T164110Z/p4/verdict.md`。
> 3. **D-pre**（`ses_dec76de31ffetoLcy1o86lrFSV`，只读）：`test_reports/f702/d/pre/run-20261125T163050Z/READY_PACK.md`。结论——**D5 映射层已具备**（`TYPE_MAPPERS:785-788` 三态齐）、**D1 存在差距且唯一活暗路 = `EurekaAgentService.ts:9697` `?? 'http://127.0.0.1:4096'`**（其余 5 处为注释/常量；OCM 无暗路）、**D2 仍 `setInterval 1000ms`（9527/9559）**、**D3 仍重放 `/api/session/:id/message`（1879）**、**D4 已具备（1200ms 为 mirror 有效期，非等待）**、**C5 主进程已具备 / 桥侧待 A4**。
> 4. **leader 拓扑裁定（D 车道重排，面内自决，留痕）**：采纳 D-pre 建议——`D1 → D2 → D4(doc) → D3 → D5(verify-only) → C5`。理由 = 真实关键路径是 **A2→A3**（已分别机制级就位 / 待落地），D5 代码已具备、强改反而触碰 relay 双发抑制；D1（fail-closed 去暗路）独立且最高风险，D2/D4 独立。**原令牌顺序的解耦理由（「D1–D4 不得挡 D5」）由「D5 verify-only 前置核验」满足**（先静态确认 D5 零改动，再动 D1）。**行号提醒**：mirror 实际区段 `4243-4540`、stop-fresh `4573-4765`/`6500+`、120ms TTL `4942-4946`（任务书旧行号已漂移，写者按 `grep -n` 重定位）。
> 5. **下一波次（并发 3，文件两两不相交）**：`A3`（T-bridge，G20 关键路径）∥ `C4b→A5`（T-http/T-router）∥ `B1`（T-exec，含面-C B2 前置的安全阀基线）。

> **v5（2026-11-26，三叶返回 + 人类裁决 A + 面-C 三锁成立）**
> 1. **A3**（`ses_dec637a00ffeP89iugJx9A2P2D`）：桥新增 `_DurableTextMapper`（2914-3072）+ `_stream_events` 接线（8334/8469-8472），additive 162 行；三态/幂等/双形互斥/ended 携文本/契约 1.1.0 五条机制 PASS；live `BLOCKED(kernel_window)`。残余：D5 `mapTextEnd` 不带 text（D5 侧协同）、A4 分类。
> 2. **C4b→A5**（`ses_dec6355a6ffeASelgVWxicX2Sr`）：C4b 6/6（`Retry-After: 1`=max(1,min(30,ceil(idle)))）+ A1 回归 PASS；A5 **O(1) 机制级**（S=10/20/50/100 上游驱动恒 1，斜率 −0.0042）。回退开关 `EUREKA_SSE_ENTRY_GUARD=0` / `EUREKA_ROUTER_GLOBAL_COALESCE=0`。
> 3. **B1**（`ses_dec6327bcffeCsBvqrMz3dZQqj`）：5 步 5/5；V1 无进展 / V2 墙钟 / V3 资源 / V4 interrupt 四阀全 PASS；用目录内 `TX_STOP_TIMEOUT`/`TX_UNAVAILABLE`，未触 public；58 回归绿。基线 `test_reports/f702/b/b1/SAFETY_VALVE_BASELINE.md`（V1–V4 PASS）。
> 4. **人类裁决（2026-11-26）= B3-G09-GATE-1 选项 A（fencing-first）**：接受终态即释放 lease、迟到写入返回 `EUREKA_FENCING_STALE`；不走 s0601。**B3 已落定**（`ses_dec44a0feffedDiBhSP2PZZqVp`）：`test_run_revival.py:142` 期望码更新（未放宽双码）+ run2 复活实测 status=204 / run2 terminal seq=7 @ `run_start_seq=3`；58 套件 58 passed；变更档 `.trae/documents/20261126_模块i_F702_B3终态租约释放与fencing-first口径.md`；**VERDICT = `已闭合`（机制级；待独立复核）**，新 run `run-20261125T181410Z`。
> 5. **C1**（`ses_dec15eb95ffePL73SZ0yfrlpVw`）：adapter `fetch_session_busy` 定向化（`GET /session/{id}/state`），N=10..103 全档 `query_count=1 / 395B / p50≤1.072ms`；`c13ShortCircuit P-1` 归因 = 既有、属 T-cherry-main 腿调度，**移交 D 车道**。
> 6. **D2**（`ses_dec15c9e2ffe1GGugwPLG2qe0X`）：移除 1Hz `setInterval` → `session.created` 事件驱动 + 增量游标 + 5s 低频安全扫兜底；冻结区（4243-4540 / 4573-4765 / 4942-4946）逐字未变；D1 回归 18/18 + 广压 202/202 + 热扫 41/41。**登记口径变化**：≤2s SLA → 「事件驱动（通常更快）+ 5s 兜底」，淤塞窗口最坏 5s（待独立复核接受或调 `EUREKA_DELEGATION_HOT_SAFETY_MS`）。
> 7. **面-C 三锁（本波收口检视）**：① B1 基线 PASS ✓；② B3 VERDICT=`已闭合` ✓；③ 面-C 写面四文件 mtime 未变 ✓ → **三锁全成立，已向人类显式提醒「可以启动面-C」，未代启动**。
> 8. **下一波次（并发 3）**：`B9`（T-exec）∥ `C3`（T-bridge）∥ `D4→D3`（T-cherry-main）。

> **v6（2026-11-26，B9 / C3 / D4→D3 返回；本轮收尾）**
> 1. **B9**（`ses_debfb0733ffeP5atXJ7GNjkYfY`）：容量 + LRU 淘汰（默认 `EUREKA_MAX_SESSIONS=2048`，`0`=关闭；仅插入点触发、超限批量降到低水位）；m1 有界（limit=8 → resident 4/8/8/8）、m2 活跃 run 不淘汰、m3 淘汰后读面回落账本一致、m4 计数可见、m5 回归（58 + 21 + 31 = **110 passed**）→ 机制 PASS；m6 `BLOCKED(kernel_window)`。红先证两条（无界增长 24/24、消融误淘汰 busy）。**残余**：`aep/pool.py` 的 `shard.sessions` 仍保留已绑定终态条目（池侧无删除接口）= 第二条增长路径，登记待 aep 协调；重建丢弃非 durable 字段（已显式留证）。**三值 `未闭合`（机制级；待独立复核）**。
> 2. **C3**（`ses_debfae774ffe3TS2Y1dIhKd7vF`）：总判 **`BLOCKED`（非产品红）**。已证「采信等价」：`_bp3_run_scope` 直读 BP-4、observe 期 `/state` 预读 **0**、12/12 非 null、`None` 不封口不伪造 0、A3/E12/R15 回归 PASS（13/13、6/6）。**新发现 latent 缺陷（重要）**：`u0_kernel_adapter._tx_validate_state_view` 严格键核对，`run_start_seq` 不在白名单 → 真实核 `/state` 若携带该字段即 **503 `TX_UNAVAILABLE: 未知键`**；桥内「prefer kernel」因此是死代码。**契约判定**：`run_start_seq` 不在 `event_envelope` 1.1.0，但已在公共读模型 `terminal_view`/`session_state_view` 1.1.0（2026-11-17 s0601 MINOR）→ **无需 additive、未写 public**。**登记待办 `C3-FIX`（T-adapter 白名单 + T-bridge prefer-kernel 同批）**。
> 3. **D4**（`ses_debfac51affeOfU8G1QQJB98LP`，doc-only）：`STOP_BUSY_MIRROR_MAX_AGE_MS` 1200→1200（**diff=0**）；语义 = mirror 有效期（staleness）非等待窗；**1820ms = 1200 mirror + 120 主进程 coalesce TTL + 500 桥微缓存**（可复算）。承载注释的 mirror 区段属 R15 冻结，未改代码注释，文档落证据目录。
> 4. **D3**（同叶续做）：watchdog 证据源由重放 `GET /api/session/:id/message` 改为 `/state` canonical（EAS 1856-1899），失败关闭四分支原样保留；m1 零事件 `messageFetches=0`、m2 证据源不可达 fail-closed、m3 canonical 只读消费 → 机制 PASS；live `BLOCKED(kernel_window)`。冻结区四段逐字 UNCHANGED（−36 行漂移已感知）。**`c13ShortCircuit P-1` 归属**：既有、非 D3 引入（`stopGovernanceChild` 入口先消费 busy 路由 call#1 造成测试观测点错配），登记为 T-cherry-main 既有残差。
> 5. **本轮面内三值汇总**：`已闭合` = E1 公共契约面 + 模块契约面（S1/S2/S3/S10/S14/S15）、B3（人类裁决 A；机制级，待独立复核）；`未闭合` = A1/A2/A3/A4/A5/A6/B1/B8/B9/C1/C2/C3/C4b/C5/D1/D2/D3/D4/D5/E2（多数为机制级达标 + 待独立复核 + live 待窗）；`当前不可判定` = **0**。**live 腿统一 `BLOCKED(kernel_window)`，不计产品红**。
> 6. **下一波次**：`E2`（T-exec，含 E1 下游 S4–S9）∥ `C3-FIX`（T-adapter+T-bridge）∥ `D5(verify-only)→C5`（T-cherry-main）；`A6`/`A4` 随 E2 后入。
> 7. **live 窗口裁定（leader，可被人类否决）**：既有「他路实例在场 ⇒ 不起隔离栈」属**过保守**——按 AGENTS §4.15，他路在场不构成阻塞。下一波起，live 腿**允许**起隔离核 + 专用桥（独立 offset、避开 1–10 保留段、登记 `OFFSET_REGISTRY.md`、`avail≥6144MB`、RSS≤1GB、finally 按自身 PID 树精确清理），把 `BLOCKED(kernel_window)` 转成真实 live 证据；**仍不得重启共享核/桥、不得按名清场**。

> **v7（2026-11-26，E2 / C3-FIX / D5 返回；人类批准 live 窗口）**
> 1. **人类批准 live 窗口**（2026-11-26）→ 本轮起 live 腿实际开跑；`AGENTS.md` 与 `current-note.md` 的 `REMINDER-C-START` 两块已按删除条件同步删除，`current-note.md`「口径更正登记」留删除行（C 已启动，2026-11-26）。
> 2. **E2**（`ses_de9f442c9fferqRrVsljj33Xpl`）：`model_runner.on_delta` + `execution` delta_sink（自适应窗口合并 180ms/48 字，短回复不提交生命周期）+ projector `started/ended` + `test_a1_model` 双形分支与 4 新用例。机制：**首可见 553→200ms**、短回复 delta=0、**写放大 +9.09%**、fencing=0；S4–S9 机制全闭；全模块 436 passed；A3 probe PASS。**live `BLOCKED(provider_key_absent)`**（该叶环境无 key；D5 叶证明 key 可由只读注入 → **登记 `E2-LIVE` 待补**）。回退 `EUREKA_DELTA_SINK` 未设 = 旧行为。
> 3. **C3-FIX**（`ses_de9f41da6ffev0nbil5g3ew2j5`）：adapter 新增 `_TERMINAL_*_VIEW_OPTIONAL_KEYS`（`run_start_seq` int>=0|null）+ bridge 核值优先 / BP-4 回退 / 皆无则不封口。m1–m6 PASS，**m7 live PASS**（隔离核 23460：真实 `/state` 200 + `run_start_seq=0` 透出；offset 127 已领用/释放，23460 与 shard 口全 closed）。**口径校正**：真实 compat `/state` 改前不 503 而是被 `_tx_state_from_compat` **丢值**；503 仅 native 注入路径。回归 R15/BP-4/C1/A3/E12 全 PASS。
> 4. **D5**（`ses_de9f3f89bffeExYPaUpG8eSrBw`，verify-only，**产品零改动**）：TYPE_MAPPERS 三态齐、GetHistory 读核真相；帧级 5/5；**LIVE PASS**——隔离栈（专用核 23446 + 专用桥 8786，offset 13）+ 真模型 `deepseek:deepseek-flash` 回复标记 → 真 A3 帧 → 真 EAS → 真 store `MAIN_TEXT` 含标记；清理后 23446/8786 FREE，共享 23336/8770/8779/4096 +  Cherry 23333 **全未触碰**。**G20 端到端文本可达（FC1 主判据）取得 live 证据**。残余：`mapTextEnd` 不带 text（单条形可见依赖 A3 delta，已满足）；H1/H2 时序数值需 Electron 渲染期（面-D/面-E 接续）。
> 5. **未闭合剩余（本面）**：`A4`（bridge delta 分类）、`A6`（错误码/流内错误帧）、`B8`（默认给工具）、`C5`（fresh 消费者）、`E2-LIVE`（live p50）。其余点转「机制级达标 + 待独立复核」。
> 6. **下一波次**：`B8`（T-exec）∥ `A4`（T-bridge）∥ `A6`（T-http/T-event，若需 public → 出闸门包）。

> **v8（2026-11-26，B8 / A4 / A6 返回；三点含 live）**
> 1. **B8**（`ses_de9e38a12ffeNYQs5mwyWv3NM3`，V5=A）：硬门改默认给工具；「明显不需要」收窄为**空/纯空白文本**（`is_obviously_no_tool`），`has_tool_intent` 降为观测；回退 `EUREKA_TOOL_POLICY=legacy`。m1 5/5 + `tools_none=0`、m2 词表未命中仍可见工具并推进、m3 legacy 对照、m4 观测保留、m5 **179 passed**、**m6 live PASS**（隔离核 23480 + 录制代理 18480，真模型 `deepseek-flash`；MISS 2/2 真实请求带 tools、STEP 5/5；端口与共享面全清）。残余：token 成本上升（V5=A 已接受，未量化）；子会话同样默认带工具。
> 2. **A4**（`ses_de9e36993ffe0jTWVixLRXnb89`）：`DELTA_EVENT_TYPES` 补 `part.text.delta`（新核逐 token 名）；`_DroppingQueue` 增丢帧回调 + `sseDeltaDrops` 计数（add-only）；`started/ended` 永不丢。m1 覆盖 100%（missing=[]）、m2 cap=1 下 started/ended 存活、m3 长回复 ended 全文 + dropped 有界、m4 旧核不回归、m5 A3/D5 不破、**m6 live PASS**（核 23448 + 桥 8788，`sseDeltaDrops=10`，ended 786 字含首尾标记）。未触发 s0601。
> 3. **A6**（`ses_de9e34b19fferplsgvSyYxKU7M`）：`event_port._get` 传输错由误标 `SHARD_DOWN` 改 `NOT_READY`（503/retryable），网关显式 SHARD_DOWN 保留；`http_api` 新增 `_emit_sse_error_frame`——**200 头已发后的异常在 EOF 前显式下发 `event: error` 并正常关闭**（修复改前「向已提交 200 body 写第二个状态行 + 无 error 帧」）。m1–m5 PASS（6 故障流均有帧、second_status_line=0、码正确、正常流无帧）；m6 子证 PASS（真 `WriteGateway` 进程 kill → 真 error 帧），全栈 live `BLOCKED`（A6 对象为 exec 自身 SSE，断分片在 inline gateway 下不可单触发）。复用既有错误码 **未触 public、无 s0601**。p3 中途 FAIL 诚实保留、P2 修正后 p3b 复跑通过（未改判据）。
> 4. **面-B 剩余**：仅 `C5`（fresh 消费者）与 `E2-LIVE`（live 首可见 p50）。
> 5. **下一波次**：`C5`（T-bridge+T-cherry-main）∥ `E2-LIVE`（live p50 补测）。

> **v9（2026-11-26，C5 / E2-LIVE 返回；面-B 全部 22 点首轮落地完成）**
> 1. **C5**（`ses_de9d12db5ffeyAVHhdjsC702o8`）：主停止腿 R15 起已显式 fresh；本轮补**级联停止腿**（`pollKernelSessionIdle` 默认经 `readKernelBusyFreshBounded` 显式 fresh；`runSessionCascade` 停止面 + 四个级联确认点 `{fresh:true}`）；`500ms 桥缓存 / 120ms TTL` 对非 fresh 读者原样保留。m1–m6 机制 PASS；**live**：busy→interrupt 200→fresh 首拍 idle **61ms**（同刻非 fresh 仍 busy，陈旧窗实证），端口清理 FREE。红先证 RED 130ms→GREEN 1ms（单元）/61ms（live）。冻结区逐字 SAME；桥零改动（sha = A4 after）。
> 2. **E2-LIVE**（`ses_de9d10f35ffeBK6cbn7q0yXanP`，产品零改动）：专用核 23451 + 专用桥 8791（offset 41 领用/释放），真模型 `deepseek-flash`，两臂 n=21。**主判锚 C′（TTFT→客户端首文本）：delta p50 288.1 / p95 582.3 vs legacy 519.5 / 760.4（Δp50 −231.4ms）**；delta 臂 ≤424.5 阈值、legacy 臂超阈（非恒真）。短回复 delta=0；写放大行 **+7.58%** / 字节 **+4.13%**（≤+10%）；`EUREKA_FENCING_STALE` = 0。清理后 23451/8791 FREE，共享 23336/8770/8779/4096 + Cherry 23333 全程未触。**PASS（待独立复核；建议盲复算 C′ 与写放大工作负载）**。
> 3. **器械澄清（不计入缺陷，禁止误修）**：E2-LIVE 报「`/api/event?session_id=` 原始 durable 透传存在跨会话帧」经 leader 复核 = **既有设计**（`u0_http_bridge._handle_sse` docstring 明示「核事件一律全局透传，不再按 session 过滤；主进程单条订阅 + 内存 Map 分发」，2026-08-25 方案C）。`session_id` 仅用于治理定向投递注册，**不作核事件过滤**。故**不立新点、不修**；测量侧按 `data.sessionID` 过滤即正确口径。
> 4. **面-B 22 点首轮落地完成**：E1/A1–A6/B1/B3/B8/B9/C1/C2/C3(+C3-FIX)/C4b/C5/D1–D5/E2(+E2-LIVE) 均已有**机制级证据**；**live 实测仅覆盖** A3+D5（G20 端到端，D5 为事件流等效）、A4、A6（子证）、B8、C3-FIX、C5、E2-LIVE（约 7–8 点组），其余 live 腿为 `BLOCKED(kernel_window)`。**不得表述为「多数 live」**（GN-004 观察项 A.3-① 已采纳修正）。A1/A2/A5/C1/C2/D1/D2/D3/B9 及 A6 全栈仍为机制级。
> 5. **剩余收口动作**：① 独立观察（GN-004）对 22 点证据与 7 列点复核；② 面级判据 `原子全闭合 AND 接口按版本交付` 的最终盘点；③ 人类签收。**不宣称面闭合**。

> **v10（2026-11-26，GN-004 独立观察返回 + 台账修正）**
> 1. **GN-004 观察**（`ses_de9bbcf20ffepmGhcln3GyIf1o`）：**CAUTION 放行；HARD 0 / 严格 SOFT_BLOCK 0**。盲复算全对：E2-LIVE C′ p50 288.1 / p95 582.3（delta）、519.5 / 760.4（legacy）、Δp50 −231.4、写放大 +7.58%/+4.13%（纯长 +94.44%/+39.32% 单列）、B3 58 passed、D5 帧↔store 自洽、R15 冻结区三处哈希 before==after==current。**面级判据盘点：原子全闭合 = `未闭合`；接口四项（canonical terminal / event_envelope 1.1.0 / readmodel 0.1.1 / 安全阀基线 sv-baseline-v1）= `已具备`；深度-异步（面-C 产出）= `当前不可判定`。**
> 2. **台账修正（采纳 GN-004 F-1）**：补回 D1（`ses_dec4478b5ffeImRjXDpe9zyN9B`）、C2（`ses_dec445728ffe0SEfO6hsT6QjzW`）两行 `actual agent id` 与状态，消除「台账未回填 vs 已落地」自相矛盾。
> 3. **措辞修正（采纳 F-2）**：v9-4 已改为「机制级全覆盖 + 部分 live（约 7–8 点组）」，不再写「多数 live」。
> 4. **器械口径统一（采纳 F-3）**：`/api/event?session_id=` 的跨会话 durable 帧 = **既有全局透传设计**（`_handle_sse` docstring，2026-08-25 方案C），非缺陷；E2-LIVE 叶 verdict 的「泄漏/立项」措辞由本行取代，证据不改（append-only），消费侧按 `data.sessionID` 过滤即正确口径。
> 5. **状态灯未更新（登记残余，不越界）**：`zhongda/F702-control-surface.md` 面-B 行仍为「⏳ 排队」；该文件 2026-11-26 12:39 被他面并发改写，**本面不抢写**，登记交伞层/人类按 rules-5 统一更新。
> 6. **随签收携带的残差/口径清单（GN-004 D/E 节）**：
>    - 残差：① `c13ShortCircuit P-1`（cherry-main 既有，delta≈160ms，归 T-cherry-main stop-precheck）；② B9 `aep/pool.sessions` 第二增长路径（池侧无删除接口）；③ E2 纯长回复写放大 +94.44%/- 行、+39.32% 字节（窗口合并封顶的固有放大，工作负载口径）；④ D2 委派热扫 ≤2s → 「事件驱动 + 5s 兜底」口径变更；⑤ A6 全栈 live `BLOCKED`（inline gateway 下不可单触发）；⑥ C3-FIX live 仅覆盖只读 `/state`；⑦ D5 为事件流等效非 Electron DOM；⑧ `readmodel` 对「parts 先于 message.assistant」建骨架（additive）。
>    - 待人类口径确认：**A6「event:error」易失帧是否算跨进程契约**（实现者判「不入 durable 契约、无需 s0601」并保留升级口）。
> 7. **面状态**：**首轮落地完成；面闭合 = `未闭合`**（原子全闭合未达、独立复核刚发生、live 覆盖偏窄、残差与口径待人类接受）。不宣称闭合。

> **v11（2026-11-26，人类选「先补 live 再签收」+ A6 裁 B；live 回填暴露并修复 2 个真实缺陷）**
> 1. **live 回填 L1**（A1+A2，`ses_de9a00ba7ffe3Cc6iFZMapc2FR`）：专用核 23471+桥 8793（offset 47），两轮 n=11/10。**A1 四项 live 全 PASS**（0.0/s、10048=0、21/21、ledger_but_not_live=0）；**A2 五项 live 全 PASS**（200 21/21、投影 p95 2.0062ms、14/14、503=0、exactly-once 21/21）。**披露**：e2e HTTP `/state` p95=2007.95ms（适配层 0.5s SSE 回放主导，非 prereg m2 口径，单列观察）。
> 2. **live 回填 L2**（A5/C1/C2，`ses_de99ff376ffelTyEf6DSTjndLP`）：C1 **PASS**（qc=1 / 373B / keep-alive p50 1.4928ms；drift 真实核不可自然产生 → `UNDECIDABLE` 未伪作）；C2 **PASS**（catch_up 31.94ms / 事务 21/21==1 / 热读 0.0169ms·0.4155ms / 回压 max 222ms / router 经 readmodel）。**A5 live = FAIL（真实缺陷）**：`router.py:253` 非重入 Lock + `:1421` 持锁调 `_refresh_global_round`（`:1520` 二次取锁）→ **冷启动同线程自死锁**，全局 SSE 0/N 投递（1.49s 类断流同源）。
> 3. **A5-FIX**（`ses_de98b4eaaffeeB34kO1Z2PJCKx`）：采用「抽 `_refresh_global_round_locked`（无锁体），冷启动在已持锁下调 locked、`_refresh_global_round` 保留为自持锁单飞入口」；**live 复跑 S=10/20/50/100 → N/N 投递、上游驱动恒 1、斜率 0.0389**；确定性冷启动装置 S=10 **10/10**；A1 回归 21/21；机制回归 A5/A1/C1/C2/E12/E9 全 PASS。
> 4. **live 回填 L3**（D1/D2/D3，`ses_de99fd9b1ffelxO6osiv0IW0Ur`）：**D2 live PASS**（空闲 0 请求、活跃 1 次热扫 + `start=` 增量、安全扫不叠加）；**D3 live PASS**（`/message` 全程 0、fail-closed、终态判定正确）；**D1 a/b/c PASS、d FAIL（真实缺陷）**：legacy 兜底默认 `limit=3000` > prokaryon 上限 200 → 400。
> 5. **D1-FIX**（`ses_de98b3276ffeT2ODXfPabdiSBs`）：新增单常量 `KERNEL_MIRROR_LEGACY_SERVER_MAX_LIMIT=200` + `clampLegacyListLimit()`，首请求 clamp、对「400 + limit 1..N」解析上限后**重发一次**，其余失败仍 throw（fail-closed 保留）；**live d FAIL→PASS**（limit 200→200）；D2/D3/D5/单测 11/11/广压 201-202（`KB-2b` 既有失败 PRE/POST 同）全过；R15 冻结区四段 UNCHANGED。残余：legacy 单发不跟 next_cursor（全量上限 200）；prokaryon `/session` 忽略 `start=`（跨面观察）。
> 6. **A6 契约（人类裁 B）**：`governance_submit` contract 已受理（`f702-b-a6-sse-error-frame-contract-20261126-r2`，`0.0.0 -> 1.0.0`，target `public/schema/prokaryon/sse_error_frame.schema.json`），状态 `awaiting_human`——**待人类在治理通道裁决后由 Geass 落盘**；本面不代写 public。
> 7. **live 覆盖更新**：A1/A2/A3/A4/A5/A6(子证)/B8/C1/C2/C3-FIX/C5/D1/D2/D3/D5/E2 均已有 live 或 live 等效证据；仍缺 live：**B9**（有界淘汰）、**C4b**（入口护栏并发 503）、**B1**（安全阀注入为机制级）、**B3**（58 回归为机制级）。
> 8. **下一波次**：`B9 + C4b live`（verify-only）→ 收口盘点。

> **v12（2026-11-26，live 回填 L4：B9 / C4b）**
> 1. **装置**（`ses_de975cbe8ffeBdNzf3vBYr0dJd`，offset 49）：专用核 23458（真实 `session/server.py`）+ **单分片 fixed**；`EUREKA_MAX_SESSIONS=8`、`EUREKA_SSE_ENTRY_MAX=2`；真 provider `deepseek-flash`；**无桥直连核**（偏差已披露：桥自身订阅会占 SSE 槽位，污染预算判据）；有/无桥列入覆盖表建议。
> 2. **B9 live 全 PASS**：24 真实会话全 terminal；resident 峰值 **8**（=上限）、22 采样锯齿无增长；busy 前缀 10/10 未淘汰；淘汰后重建一致（`evicted_and_rebuilt=true`）；计数 `resident=8/evicted=16/rejected=0/rebuilt=5`。观察：上限为**每分片**（多分片总量 = 分片数×上限）。
> 3. **C4b live 全 PASS**：statuses `[503,200,200,503]`，503 均 `Retry-After: 1`；未饱和 200 且各收 24 terminal；释放后重连 200；idle 新建连接 0.0/s、投递抽样 21/21、seq 回归 0。
> 4. 附带佐证：本 run 全局 SSE 24/24 投递、`refresh_round_start/end = 201/201` 全配对 → **A5 自死锁修复在 live 下收敛**。
> 5. **live 覆盖现状**：已有 live/live 等效 = A1/A2/A3/A4/A5/A6(子证)/B8/B9/C1/C2/C3-FIX/C4b/C5/D1/D2/D3/D5/E2；**仅 B1（安全阀注入）与 B3（lease 释放）仍为机制级**。下一波次补此两点 live。

> **v13（2026-11-26，live 回填 L5：B1 / B3 → **22 点 live 覆盖完成**）**
> 1. **装置**（`ses_de95274eeffeqBZPW8JWqV8fDU`，offset 50）：B1 每阀一实例（核 23494）、B3 核 23495 + 专用桥 8806；单分片 fixed、autoscale off；真模型 `deepseek-flash`；V1/V2 用 **provider 侧 stall 注入**（回 SSE 头后冻结 body，核/执行/阀/账本/lease 全真实）。
> 2. **B1 live 四阀全 PASS**：V1 无进展(2s) → `failed/TX_STOP_TIMEOUT`（dt 2.257s）；V2 墙钟(3s) → 同（3.167s）；V3 资源(RSS=1MB) → `failed/TX_UNAVAILABLE`（0.853s）；V4 interrupt → `interrupted`（强化：interrupt 前已有 `part.text.started+delta`）。
> 3. **B3 live 四项全 PASS**：lease `active→released`（token2）；**release 晚于末条 durable 事实 +2ms**（terminal seq5 → release）；迟到写入 = `EUREKA_FENCING_STALE`（`lease_state=released`，非 SESSION_TERMINAL，符合裁决 A）；**run2 复活** `prompt→202`、新 run `completed`、`run_start_seq=5`、token `2→4`、run1 terminal 不变、terminal_count=2。
> 4. **「无固定轮次上限」live 证据**：真实 6×tool.call + 6×tool.result + 7×assistant → `completed`，**无任何 ROUND_LIMIT 拒绝**。
> 5. **清理**：按自身 PID 树 `taskkill /T` + 桥 `--stop` rc=0；23494/23495/8806 FREE；共享 23336/8770/8779/4096、Cherry 23333、他路 shard_worker **未触未重启**。
> 6. **缺陷**：未发现真实缺陷。附注：b3 首次装置 fixture 用了非法 `event_id`（`EUREKA_BAD_REQUEST`）→ 作废保留于 `b3_attempt1_harness_event_id_bug/`，修正 fixture 后全新复跑（未改判据/阈值）。
> 7. **live 覆盖结论**：**22 点全部具备 live 或 live 等效证据**（A6 为 live 子证 + 全栈因 inline gateway 不可单触发而 BLOCKED；D5 为事件流等效非 Electron DOM）。**仍不宣称面闭合**：待 A6 契约落盘（governance awaiting_human）、最终独立复核、人类签收。

> **v14（2026-11-26，GN-004 第二审增量 + 治理查询）**
> 1. **GN-004 第二审**（`ses_de940556bffeeCSAPzng9C1RIo`）：**CAUTION 放行；HARD 0 / SOFT_BLOCK 0**。
>    - **A5-FIX 判定「可接受」**：冷启动分支持锁后调无锁体 `_refresh_global_round_locked`（`router.py:1420-1428`）、`_refresh_global_round` 保留为自持锁单飞（`:1521-1528`）；单会话/readmodel 未动；live S=100 **100/100**、冷启动确定性装置 10/10、l4 旁证 24/24 + refresh 201/201。
>    - **D1-FIX 判定「可接受」**：单常量 `KERNEL_MIRROR_LEGACY_SERVER_MAX_LIMIT=200` + 单函数 clamp + **仅**对 400+limit 重发一次、其余 throw（fail-closed 未破）；无 4096 默认；**GN-004 自行重算 R15 四冻结区段哈希 = UNCHANGED**。
>    - **live 抽验 5 个 run 全部通过**：真核/桥/端口/PID/truth DB 齐；A5=FAIL、D1.d=FAIL、C1 `drift`=UNDECIDABLE、A6 全栈 BLOCKED 均**未被伪写成 PASS**；清理后端口 FREE、共享面未触。
>    - **A6 契约逐字段一致**：6 键与 `_sse_error_payload` 逐字对齐；`code` 经 `ERROR_CODES` 闭集双保险，无新增码、无字段漂移。
>    - 面闭合合成：**`未闭合`**（原子未接受 + A6 契约未落盘 + 人类签收未发生）；接口四项 `已具备`，A6 = 第 5 项 · 待落盘；深度-异步 = `当前不可判定`（面-C 产出）。
> 2. **治理查询**：`f702-b-a6-sse-error-frame-contract-20261126-r2` 仍 `awaiting_human`（version 2，content_hash `d61c961f…`）；`public/schema/prokaryon/sse_error_frame.schema.json` **尚未落盘**（符合「待裁决」）。**下一步阻塞点 = 人类在治理通道裁决**，裁决后由 Geass 落盘 + 本面补契约测试。
> 3. **须随签收接受的残差（GN-004 第二审）**：① B9 上限为**每分片**（总量 = 分片数×上限，spec 宜注明 per-shard bound）；② D1 legacy 单发不跟 `next_cursor`（全量镜像上限 200，有 warn；>200 会话旧条不回填）；③ prokaryon `/session` **忽略 `start=`**（EAS 已发增量、核侧不生效，跨面观察）；④ A2 `/state` e2e p95 2007.95ms（适配层 0.5s SSE 回放主导，非 prereg m2 口径，单列披露）；⑤ A5 冷启动观测装置需适配 locked 体；⑥ A6 契约待落盘。
> 4. **GN-004 未独立验证项（诚实边界）**：l2 cleanup 仅据 verdict 转述；l3 为 main-process harness 非 Electron 全栈；v10 前置各点原始 run 未重开逐文件复算；A6 schema 正文尚未存在（无法核验结构定义，仅核验描述↔实现一致）。
> 5. **可交人类签收审阅，但不得表述为「面闭合 / 技术全绿」**。

> **v15（2026-11-26，A6 契约落盘 + 面-C 协同回应）**
> 1. **人类裁 B + 直接授权 Geass** → A6 契约落盘（`ses_de8fb89d6ffeUlbWLExdiSLpLQ`）：
>    - 新增 `public/schema/prokaryon/sse_error_frame.schema.json` **1.0.0**（sha256 `366c558f…5d5b1c`，5902B）；族内 + 根 CHANGELOG 各登记四要素；`event_envelope.schema.json` **逐字节未变**（`e8e99b88…c0f9ee2`）。
>    - 红先证：RED 5 拒（缺 code / type≠error / 未知字段 / retryable 非 bool / code 非闭集），GREEN 3 收（真实 `_sse_error_payload` 产出）；6 字段 ↔ 实现逐字一致，`code` = `ERROR_CODES` 13 项 enum（不新增码）。
>    - 证据 `test_reports/f702/a/a6contract/run-20261126T084221Z/`（pre/post 全量 sha 快照 + diff + validate 全量）。
> 2. **面-C 协同通知**（`.trae/documents/20261126_模块0_F702面C面B_sessionkind与spawn去重协同.md` v0）：面-B 已在 §九 追加回应——
>    - **R-1 条件接受**：add-only 无 s0601（已核 `session_created_data.additionalProperties:true`）；落点 `info` 顶层 + `data` 顶层，**不塞 metadata 白名单**；**kind 由创建方显式提供、面-B 不推断**；**prokaryon 无 fork/branch/compact 创建端点 → 三类当前不可达**，首期只落 `spawn`，其余登记 `no_producer`；缺省不写。
>    - **R-2 修正**：`u0_governance_consumer.py` **不在面-B 写面白名单** → 建议 owner = 治理面；面-B 只提供 `child_session_id` 证据与联调；若须面-B 承接请显式扩面。方案倾向 A（governance_consumer 按 child_session_id 去重，复用既有 `_SPAWN_TOKEN_BY_CHILD`/`_SEEN_EVENT_IDS`）。
>    - **状态**：`进行中`——待面-C §十 回四个问题（取值来源 a/b、可达性、缺省不写、R-2 owner）；**未收束前不落 R-1 代码**（I-12）。

> **v16（2026-11-26，A6 契约测试同步）**
> 1. 新增 `modules/模块i_EurekaProkaryon/session/test_sse_error_frame_contract.py`（`ses_de8f76a19ffej7QjBHDHoIgPRr`）：**27 用例** = GREEN 5（真实 `_sse_error_payload` 5 例）+ RED 5（缺 code / type≠error / 未知字段 / retryable 非 bool / code 非闭集全被拒）+ **防漂移 14**（`set(schema.code.enum) == set(ERROR_CODES)` 且长度相等 + 13 码逐个反向接受）+ 语义 3（required 精确、null 允许、additionalProperties:false）。
> 2. 结果：`27 passed in 0.27s`；RED 分组 5 passed；`test_a1_model.py` **37 passed** 无回归。
> 3. 判据说明：schema 保留 `ERROR_CODES` **定义顺序**（非字典序），故防漂移用「集合相等 + 长度」而非字面 `sorted` 列表比较（GN-004 口径一致要求）。
> 4. 证据：`test_reports/f702/a/a6contract/test/run-20261126T084751Z/`。
> 5. **A6 闭环**：实现（m1–m5 + live 子证）→ 人类裁 B → Geass 落盘 schema 1.0.0 → 契约测试 27 绿。**未改 `public/**` 之外任何契约、未改实现**。

> **v17（2026-11-26，残差分级 + 面-D/E 可并行性核验）**
> ### A. 建议修（4 项，低成本、收益明确）
> | # | 残差 | 影响 | 修法 | 成本 | owner |
> |---|---|---|---|---|---|
> | R-3 | prokaryon `/session` 忽略 `start=`（D2 已发增量、核侧不生效） | 热扫带宽收益打折（每次仍 200 行），不影响正确性 | readmodel/query 支持 `start`/`time_updated` 下界 | 低-中 | 面-B（readmodel） |
> | R-7 | `c13ShortCircuit P-1` 既有 flaky（`stopGovernanceChild` 入口先消费 busy call#1，观测点错配，≈160ms） | 测试噪声，非产品 bug | 观测点移到 governance status 预检后 / 注入 seed 隔离 | 低 | 面-B（EAS 测试） |
> | R-8 | readmodel「parts 先于 message.assistant」建 stub message（E2 delta_sink 副作用） | 下游若假设「message 必先于 part」会被破坏 | 加契约测试钉死 stub→合并语义 + 通知面-D | 低 | 面-B |
> | R-5 | A5 冷启动观测装置需适配 locked 体（只 patch `_refresh_global_round` 会漏计） | 仅测试装置，未来复跑误判 | 更新探测脚本 | 极低 | 面-B（测试工具） |
> ### B. 建议接受（8 项，口径/界/环境）
> | # | 残差 | 性质 | 建议口径 |
> |---|---|---|---|
> | R-1 | B9 上限 = **每分片**（总量 = 分片数×上限） | 界 | spec 注明 `per-shard bound`；可选全局 env |
> | R-2 | D1 legacy 单发不跟 cursor（全量镜像上限 200，>200 旧条不回填，有 warn） | 界 | 接受：镜像最新 200 满足热扫/树首屏；全量需 v2/cursor 分页 |
> | R-4 | A2 `/state` e2e p95 2007.95ms（适配层 0.5s SSE 回放主导，稳态 0.51s） | 性能观察 | 单列披露，非 prereg 口径 |
> | R-9 | E2 纯长回复写放大 +94.44%/+39.32%（窗口合并封顶） | 工作负载口径 | 以 prereg 工作负载（10 短+1 长，+7.58%/+4.13%）为准 |
> | R-10 | D2 委派热扫 ≤2s → 事件驱动 + 5s 兜底 | 口径变更 | 接受；env `EUREKA_DELEGATION_HOT_SAFETY_MS` 可调 |
> | R-12 | C1 `drift` 真实核不可自然产生 → `UNDECIDABLE` | 环境 | 保留不可判定（未伪作）；故障注入可后补 |
> | R-13 | A6 全栈 live `BLOCKED`（inline gateway 不可单触发） | 环境 | 已有真 gateway 进程 kill 子证 + 契约测试 27 绿 |
> | R-14 | D5 事件流等效（非 Electron DOM）/ l3 main-process harness | live 形态 | 面-E 的 F1 补 UI 侧 |
> ### C. 面-D / 面-E 可并行性核验
> - **面-D 依赖已清**：canonical terminal（A2 14/14 live + A3 映射 live）、busy（C1 定向 live）、D5（G20 live）→ D6/D8 可立即起；D7 若改子树契约走 s0601（Geass）；D6 生产接线若越 R15 Q-1 列名 → 闸门包。
> - **面-E 可起测量腿**：F1（A3+D5）、F2（A1+A2）、F4（P0+C4a+C4b+D5）、F5（R15 冻结）依赖均已满足；**4-01/02/03 需 C/D/B 全收口**，当前面-C（b2/b4/b5/b6/b7 有证据目录、**尚无 verdict**）未闭合 → 不可起 4-01。
> - **冲突与预算**：① renderer-browser 共享 ≤2（面-D 渲染 vs 面-E 3-03 RB 须错峰）；② DEV-SI 单栈只给面-E（F1→F2→F4 串行）；③ 资源 `avail 11.7GB`、25 个 node/python 在跑 → 新增并发建议 ≤3、逐台串行启动、spawn 前 `avail≥6144MB`。
> - **写面**：面-D（`subagentState.ts`/`turnConvergenceSentinel.ts`/`useChildSessions.ts`/`api/agent.ts`/`routes/agents/index.ts`）、面-E（module12 + `test_reports/**`）、面-C（`builtin_tools.py` + module0 子代理）、面-B（`session/**`/bridge/adapter/EAS/OCM）→ **两两不相交**，可并行。
> - **结论**：**可以同时拉起面-D 与面-E**；建议面-D 先起 3 点、面-E 起测量腿，4-01/02/03 待全核心收口。

> **v18（2026-11-26，残差收尾三车道 + 两个跨面阻断项）**
> ### 1. Lane A（EAS）`ses_de8eb5c7dffeiOMFqoiX5zL0hd`
> - **R-2 已修**：`listKernelSessionsLegacy(limit, sinceMs, {paginate})` 跟随 `next_cursor`（prokaryon 原生支持），单页 ≤200、页数上限 50 + deadline 双界 + 去重；**仅全量镜像降级启用**，热扫仍单发。260 会话 → **2 请求 / 260 行**；页上限=1 → 有界 200 + warn；中页 503 → fail-closed。
> - **R-10 已修**：固定 5s → **事件静默触发**（`EUREKA_DELEGATION_HOT_SILENCE_MS` 默认 2000）+ 5s 低频兜底；1.5s 内 0 扫、2s 静默 1 扫、间隔内不叠加；idle 0 请求。
> - **R-7 已修（纯测试侧）**：`busy(call,url)` 只记非 `?fresh=1`（排除 `stopGovernanceChild` 入口 seed）；**5 连跑 13/13，delta=0ms**；串行实现仍 red（非恒真）。产品零改动。
> - 回归：targeted 78 passed；广压 201/202（既有 `KB-2b` PRE/POST 同）；`typecheck:node` rc=0；R15 冻结区四段 `FROZEN_ALL_UNCHANGED=True`。
> - 残余（诚实）：R-10「活跃但无事件」稳态 ≤0.5 req/s（<1Hz）；**部分投递**（仅 updated 到、created 丢）由 5s 兜底覆盖（≤5s，非 ≤2s）。
> ### 2. Lane B（readmodel）`ses_de8eb3997ffeJ0i5i3LVFz4T2p`
> - **R-3 读模型层已实现**（`query.list_sessions(start=)` = `updated_at_ms` 含下界；230 会话无重叠/无空洞；不带 start 逐字不变）；**诚实边界**：live `GET /session` 实走 `http_api → execution/router`，**不经 readmodel**，故端到端未生效 → **`R-3-wiring` 待办**（proposal 已给）。
> - **R-8 已修**：stub→merge 契约测试（RED 去合并失败 / GREEN 合并同行、usage 保留、deltas 无丢）+ 下游假设清单（面-D/面-E 不依赖 message 顺序）。
> - **R-1 已定稿**：per-shard 为正确设计（每分片自界内存）；`face-spec §二` 增 **INV-B-6**、`face-checklist` 增 **CP-B-B9**、`session/test_b9_per_shard_bound.py` 3 passed。
> ### 3. Lane C（adapter/execution）`ses_de8eb133bffeAv4hNeyPAVVEEh`
> - **R-4 已修**：根因 = `_tx_replay_raw_events` 只在 0.5s idle 超时退出，terminal 到达后仍空等 → `_tx_find_terminal_event` 传 `stop_on_type`，命中 `session.terminal` 即 break；`replay_session_events` **不传**（R15 语义逐字不变）。A/B（真核+桥，n=12）：steady p50 **525.1→29.7ms**、p95 **543.0→32.9ms（−93.9%）**；冷首调 2507.9→1915.8ms（残差 `R-4-b` 预热订阅）。
> - **R-9 部分达成**：字节预算 flush（≥256B 或 ≥120ms）+ 单 turn 行预算 8；两臂 n=21 → **p50 195.8ms（≤424.5）**、短回复 delta=0、prereg 写放大 **+7.58%/+4.72%**、fencing=0；**纯长仍 +71.43%/+31.02%**（较原 +94.44%/+39.32% 改善）。**帕累托下限论证**：早可见 + A3 `mapTextEnd` 不带 text + A4 ended 全文兜底 ⇒ 至少 `started+≥2 delta+ended`，净增 ≥3 行/回合（≈+50% 行）；ended 全文为正确性载荷 ⇒ 字节 >+10%。**裁定建议**：写放大判据按 prereg 工作负载，纯长单列（属已证下限，非未修）。
> - **R-1-b 已交付**：`metadata.session_kind` 独立识别（不走 `_public_metadata`）→ `data.session_kind` + `data.info.session_kind`（add-only）；缺省/未知不写；`_PUBLIC_METADATA_KEYS` 不变；4 用例 PASS；未触 public。**面-C 协同 §11.1 ack 已收束**（C1–C5 全一致）。
> ### 4. 归因更正
> - Lane C 报「EAS 被他面编辑」**不成立**：EAS `4AFEE5C1…`（mtime 17:08:53）= **Lane A 自身 R-2/R-10/R-7 落点**（Lane A 报告同 sha）；非面-D、非越写。
> ### 5. 跨面阻断项（需 owner/人类路由，面-B 不越写）
> - **BLOCK-1（阻断级）：`modules/模块3_控制面闸门/data/submission_events.jsonl` 出现重复 sequence**：`gn004-f702-faceE-20261126-02` 有 **两条 `sequence=6`**（:4123 `recovery_required` 17:25:47 / :4125 `execution_succeeded` 17:27:00）。`submission_store.py:292-293` 载入时 `event.sequence != version+1` 即抛 `SubmissionStoreError("事件序列不连续")` ⇒ **任何加载该账本的组件（bridge/治理消费）启动失败**。owner = 模块3/治理面；**建议修复**：保留首条 seq6、把后到 `execution_succeeded` 重编号为 seq7（expected_version 6）并留修复审计行，或按治理面规范补正；**面-B 不写**。
> - **BLOCK-2（待 owner 复核）**：`test_u0_bridge_terminal_routes` 两例与 `GET /session?limit=200` 枚举口径不一致（既有，非本轮）。
> ### 6. 剩余待办（本轮后）
> `R-3-wiring`（execution/router/http_api 接入 readmodel `start=`）→ `R-5`（A5 探测脚本）→ `R-12`（drift 故障注入）→ `R-13`（A6 全栈 live，**受 BLOCK-1 阻**）→ `R-14`（Electron DOM live）。

> **v19（2026-11-26，Lane D + R-12 授权收口）**
> 1. **R-3-wiring 已交付**（`ses_de8c6b8a7ffeIBNtJ7n45npEau`）：`http_api GET /session` 解析 `start` → `RouterService.list_sessions_start`（源开关 `EUREKA_SESSION_LIST_SOURCE` 默认 `readmodel`，`core`=旧路径）→ `ExecutionService.list_sessions_start`。**不带 start 逐字不变**（签名未改、HTTP 响应==历史）；limit≤200/排序不变；读模型不可用 → 内存定向收窄（**绝不返回 `<start` 行**）。230 会话 `start=updated[150]` → **200→80 行**（两臂），无重叠/无空洞。
> 2. **R-5 已交付**：观测脚本改 `install()` 同时统计 `_refresh_global_round` 与 `_locked`；K=7 poller + M=3 冷启动 → 旧计 **7（漏 3）** / 新计 **10**，cold=3、entry=7（不漏计）。
> 3. **R-12 已收口（并修复一个真实 fail-open）**：drift 注入发现 `fetch_session_busy`（adapter `:2046-2059`）对**缺 state / int / list / null** 静默 `False`（当 idle）= **fail-open**；授权后补丁：仅保留「确含 `session_id` 键」的旧 status 表兼容，其余畸形抛 `KernelShapeError`。RED 改前 4 静默 False → GREEN 改后 **6/6 fail-closed**；**C1 `drift`：`UNDECIDABLE → 可判定(DECIDABLE/PASS)`**；回归 a1 41 / exec 20 / e12 8 / r3 19 / compat 19 / readmodel 21 / adapter 19 / C1 5/5。
> 4. **未触碰**：`execution.py`/`router.py`/`http_api.py`/EAS/bridge/builtin_tools/`public/**` 前后 sha 全等（仅 adapter + 新测试）。
> 5. **残差现状**：R-1/R-2/R-3(+wiring)/R-4(主窗)/R-5/R-7/R-8/R-10/R-12 已收口；**R-9 纯长** = 已证下限（pareto：早可见 + ended 全文兜底 ⇒ ≥+50% 行，p50 195.8ms 达标）→ 建议按 prereg 工作负载计判据、纯长单列；**R-4-b** = 冷首调 ~1.9s（连接/首订阅开销，非按次固定窗；按次 p95 32.9ms 为判据路径）；**R-13** 受 **BLOCK-1** 阻；**R-14** 由面-E F1（UI 可达）覆盖，避免重复占 Electron 窗。
> 6. **BLOCK-1 仍开**：`submission_events.jsonl` 重复 `sequence=6`（`gn004-f702-faceE-20261126-02`，:4123/:4125），`submission_store.py:292-293` 载入即抛 ⇒ bridge/治理消费启动失败；owner=模块3/治理面，**面-B 不越写**。

> **v20（2026-11-26，残差收尾终表）**
> | 残差 | 状态 | 证据 / 说明 |
> |---|---|---|
> | R-1 B9 per-shard | **已收口** | INV-B-6 + CP-B-B9 + `test_b9_per_shard_bound.py` 3 passed |
> | R-2 D1 全量镜像 | **已收口** | legacy 分页 260/2 请求；热扫单发不变；页上限/503 fail-closed |
> | R-3 `start=` | **已收口** | 读模型 + 接线（`EUREKA_SESSION_LIST_SOURCE`）；230 会话 200→80、无重叠/空洞 |
> | R-4 `/state` 时延 | **已收口** | `stop_on_type`：steady p95 543→**32.9ms**（−93.9%） |
> | R-4-b 冷首调 | **已收口** | 预热补 terminal_replay profile + 有界就绪闸门；冷首调 **427.9→4.7ms**（−98.9%）；回退 `EUREKA_PREWARM_WAIT_MS=0` |
> | R-5 A5 观测脚本 | **已收口** | 新脚本 10（7+3）vs 旧 7（漏 3） |
> | R-7 c13ShortCircuit | **已收口** | 测试侧观测点修正；5 连跑 13/13、delta=0ms |
> | R-8 stub→merge | **已收口** | 契约测试 RED/GREEN + 下游假设清单 |
> | R-9 纯长写放大 | **收口（按工作负载判据）** | 字节预算后 p50 **195.8ms**、prereg **+7.58%/+4.72%**；纯长 **+71.43%/+31.02%**（原 +94/+39），pareto 证 ≥+50% 行为早可见+ended 全文兜底的下限 |
> | R-10 D2 安全扫 | **已收口** | 静默触发 ≤2s + 5s 兜底；空闲 0 请求；残余：部分投递形态 ≤5s |
> | R-12 drift | **已收口** | 注入 6/6 fail-closed；C1 drift `UNDECIDABLE→可判定`；修复 adapter fail-open（缺 state/int/list/null） |
> | BLOCK-2 测试口径 | **已收口** | 判定「产品正确、测试陈旧」→ 测试侧修正；31/31 三连跑 |
> | **R-15 TX-7 schema 漂移**（新发现） | **待修** | `test_u0_terminal_consumer_contract::schema_projection_consistent`：`schema_only=['run_start_seq']`（public schema 有、`_TERMINAL_VIEW_KEYS` 无；C3-FIX 加在 optional 集，未进 view 键集/测试未并 optional）→ 测试红；**非产品行为缺陷** |
> | R-13 A6 全栈 live | **BLOCKED(BLOCK-1)** | bridge 载入治理账本即抛 → 无法起桥 |
> | R-14 Electron DOM | **移交面-E F1** | UI 可达由 F1 覆盖，避免重复占 Electron 窗 |
> - **资源门告警**：laneF 窗口 `avail 3964–5790MB`（< §4.16 硬门 6144）；已停新 spawn，记录 `proceed_documented_deviation` 待复核。
> - **BLOCK-1 仍未修**（owner=模块3/治理面）。

> **v21（2026-11-26，R-15 修复 + BLOCK-1 已由 owner 修复）**
> 1. **R-15 已收口**：`test_u0_terminal_consumer_contract.py` 一致性比对改为「已知键面 = required ∪ optional」——新增 `view_adapter_known` / `state_adapter_known` 对 `view_props`/`state_props`，`*_adapter`（required）仍用于 payload 形状断言。根因 = C3-FIX 把 `run_start_seq` 放在 `_TERMINAL_*_VIEW_OPTIONAL_KEYS` 而旧比对只取 required 集。**`pytest test_u0_terminal_consumer_contract.py` → 1 passed**。
> 2. **BLOCK-1 已修复（owner 侧）**：`submission_events.jsonl` 中 `gn004-f702-faceE-20261126-02` 现为 **sequence 1..7 唯一**（重复 seq6 已移除）；`SubmissionStore()` **载入通过**（`LEDGER_LOAD_OK`）。桥/治理消费可启动 → R-13 解锁。
> 3. **资源**：`avail ≈ 14.8GB`（≥6144 硬门）；Electron 两进程仍在（面-D/面-E 自有实例，未触）。
> 4. **R-13（A6 全栈 live）已派发**；R-9 按工作负载判据收口、R-14 移交面-E F1。

> **v22（2026-11-26，R-13 全栈 live PASS — 残差全部收口）**
> 1. **R-15 已修**：`test_u0_terminal_consumer_contract.py` 改「required ∪ optional」比对 → **1 passed**（此前 1 failed）。
> 2. **BLOCK-1 已由 owner 修复**：ledger preflight `load_ok=true / count=900`；桥可启动。
> 3. **R-13 全栈 live PASS**（`ses_de841c246ffeJ1dhE7YP78cRbg`，`test_reports/f702/a/a6full/run-20261126T121058Z/`）：
>    - 装置：隔离核 23516（3 真实 shard_worker）+ 外部真实 `WriteGateway` + 真实 `u0_bridge_standalone` 8816 + 真 HTTP SSE 客户端；offset 60；适配器正式执行 **case PASS / wall 26.8s / orphans 0**。
>    - 故障 A（断连）：kill 外部网关进程（shard/kernel/桥存活）→ EOF 前 **`event: error`**，`{"type":"error","code":"EUREKA_NOT_READY","message":"写通道不可达（不得静默降级）…","session_id":"…","details":{"path":"/internal/event/query"},"retryable":true}`；
>    - 故障 B（真分片下线）：kill shard-2 → prompt **409 `EUREKA_SHARD_DOWN`**（码正确，断连≠SHARD_DOWN）；
>    - 协议污染：200 body 内 `HTTP/1.1` 计数 **0**、error 帧 1；正常流 error 帧 **0**；**schema 1.0.0 校验 valid=true**。
>    - 清理：kernel/gateway taskkill + bridge `--stop` rc=0；23516/8816 FREE；共享面与 Cherry 未触；`avail_after 12903MB`。
>    - 诚实边界：error 帧时延受上游读超时约束（装置压到 ~4.6s；默认 10s 更慢但帧必达）；prokaryon 下 `SHARD_DOWN` 经执行/控制面 409 暴露（exec 事件读面走 gateway/DB，不经 shard）。
> 4. **残差终态**：R-1/R-2/R-3(+wiring)/R-4/R-4-b/R-5/R-7/R-8/R-10/R-12/R-13/R-15/BLOCK-2 全部收口；**R-9** = 按 prereg 工作负载判据收口（纯长单列 + pareto 下限论证）；**R-14** = 移交面-E F1（避免重复占 Electron 窗）。
> 5. **面-B 状态**：22 点「机制级 + live/live 等效」全覆盖、A6 契约 1.0.0 + 27 用例、两轮 GN-004 CAUTION（HARD 0/SOFT_BLOCK 0）、残差全收口 → **面级 `原子全闭合` 结构性齐备，待人类签收**（不自行宣称闭合）。

> **v23（2026-11-26，GN-004 第三审（终审））**
> 1. **结论：CAUTION 放行；HARD 0 / 严格 SOFT_BLOCK 0**（`ses_de7f2dde4ffeQuAy2e5f7y0275`）。
> 2. **五项必查独立复现**：① R-15 测试本人实跑 `1 passed`；② `SubmissionStore()` 载入 ok（`count=900`，该 submission seq 1..7 唯一，BLOCK-1 修复有审计留痕 `.trae/documents/20261126_模块3_上报账本隔离重复行.md`）；③ 盲复算 R-4 p95 542.976→32.897（Δ0）、R-4-b 427.862→4.725（Δ0）、R-9 p50 195.8 / 写放大 +7.58%/+4.72% / 纯长 +71.43%/+31.02%（Δ0）；④ R-13 真实性经日志（真 PID/3 shard/外部 gateway/真桥）+ 字节级 `raw_body` `HTTP/1.1`=0 核实；⑤ 接口 5 项全 `已具备`。
> 3. **伪闭合扫描**：10 项声明全成立，未发现 `BLOCKED/UNDECIDABLE` 写成 PASS（A6 BLOCKED→PASS 系真全栈补齐、C1 drift UNDECIDABLE→DECIDABLE 系故障注入补齐）。
> 4. **写面裁定**：六叶全部合规；`before == 前叶 after` 串行链成立（execution `D77C→42F8→9CD2`、adapter `C784→6E97→C379→0A8B`、EAS 仅 Lane A `4AFE`）；无跨叶并发写。
> 5. **GN-004 新指出的 8 项随签项（已逐项处置）**：
>    - ① **R-4-b 口径差**：−98.9% 为 fake-kernel 剖面；真核冷首调仍 ~1.9s（−23.6%），且 `/healthz` 桥侧接线未落 → **已派叶补接线 + 真核冷路径重测**（见 v24）。
>    - ② **资源门偏离**：laneF `avail 3964–5790 < 6144`，`proceed_documented_deviation`（轻量单进程探针）→ 属**需人类接受的口径**（已登记）。
>    - ③ **R-9 p95 尾部**：delta 长臂 C′ p95 **466.5ms > 424.5**（判据为 p50）→ 保留可见，知情接受。
>    - ④ R-14 移交面-E F1（D5 事件流等效 / l3-l4 harness）→ 非本面闭合项。
>    - ⑤ C1 drift = DECIDABLE 为**机制级注入**（真实核不可自然产生）→ 口径已标。
>    - ⑥ A6 断连帧时延受读超时约束（装置压 ~4.6s，默认 10s）→ 语义为「帧必达」，时延属性。
>    - ⑦ laneD 文档自述不一致（称未写 adapter 但 R-12 写了）→ **已补 `meta/DOC_CORRECTION.md`**（append-only，写面合规不变）。
>    - ⑧ EAS 归属（laneC 误归面-D）→ 已确认为 Lane A，v18 更正有效。
> 6. **面级判据合成**：原子全闭合 = **`未闭合`**（证据齐备但「闭合」为人类签收动作）；接口 5 项 = **全 `已具备`**；**可交人类签收审阅，不得表述为面闭合/技术全绿**。

> **v24（2026-11-26，GN-004 终审项 ① 收尾：桥侧就绪接线 + 真核冷路径重测）**
> 1. **桥侧接线已落**（`ses_de7e27af6ffeMqlzjK07FQFGuQ`，`u0_http_bridge.py` `A42C0A89…→677517D6…`）：`/healthz` 返回前读 `prewarm_state()`，`warming` 时 `wait_prewarm_ready(min(EUREKA_PREWARM_WAIT_MS, 5000))`；**有界**（默认 1800ms、上限 5000ms 夹逼）、超时仍 200 + `prewarm_incomplete=true`、try/except 不 5xx；add-only 附 `prewarm`。实测：idle 2.6ms / warming+400ms 417ms / complete 1.7ms / disabled 1.3ms / WAIT=0 1.2ms。
> 2. **真核冷路径重测**（隔离核 23525 + 桥 8825/8826，真模型，offset 65）：
>    - 冷首调 `/state`：**1915.8 → 641.2 / 637.2ms（−66.5%）**；steady p50/p95 **13.0 / 14.5ms**（原 29.7/32.9）。
>    - 分解：桥#1（客户端冷+核冷）637.2 vs 桥#2（客户端冷+核热）35.1 ⇒ **桥侧残差仅 5.8ms**（客户端构造已移出路径）；**残余 ≈602ms = 核侧首次 `/api/event` replay 冷**。
> 3. **回归**：`test_u0_blackbox` 17 passed、`test_healthz_counters` 2 passed、bridge 合批 132 passed + 34 subtests（唯一失败 `KeepsSseAlive` 经「移除本改动重建同跑同失败」证 pre-existing）。
> 4. **清理/写面**：23525/8825/8826 FREE；共享核/桥未触；`public/**`/EAS/execution/router/http_api/adapter sha 全等。
> 5. **新登记残差 `R-4-c`**：真核冷首调残余 ≈602ms（核侧首次 replay 冷）。建议（未做）：桥启动做一次 throwaway `/api/event` 暖核 replay——**触核 replay 路径，需人类裁决**；仅影响冷首调、不影响 steady。
> 6. **诚实披露**：真实桥**首个** `/healthz` ~3.5s（预存在 ~1.8s 启动排队 + 本闸门 ≤1.8s 有界），steady 即时；首 200 常伴 `prewarm_incomplete`，需轮询至 complete。
> 7. **面-B 状态**：GN-004 终审 8 项已处置 7 项（①已收尾；⑦⑧已更正；②③④⑤⑥为随签口径）；**剩 `R-4-c` 为冷首调优化（需人裁）**。面级：证据链齐备、接口 5/5、GN-004 三审 CAUTION → **待人类签收**（不自行宣称闭合）。

> **v25（2026-11-26，人类签收 → 面-B 收口）**
> 1. **人类签收**（原话：「签收。面B收口。对齐现状，更新锚点」）→ **面-B = `已闭合`**。
> 2. **三值落定**：§三 点级三值 → `已闭合`；CP-B-CP1 / CP-B-core / CP-B-B9 → `已闭合`；状态灯（INDEX_f / face-checklist 落地校验）→ ✅。
> 3. **随签残差（人类已接受口径）**：R-9 纯长写放大（按 prereg 工作负载计判据、纯长单列 +71.43%/+31.02%、C′ p95 466.5ms 可见）；R-4-c 真核冷首调 ≈602ms（未做暖核 replay，默认不做）；R-14 移交面-E F1；资源门偏离（laneF 轻量探针 `avail<6144` 已披露）；C1 drift = 机制级注入；A6 断连帧时延属性。
> 4. **接口交付（5/5）**：`event_envelope` 1.1.0、`sse_error_frame` 1.0.0、canonical terminal 14 字段、readmodel 0.1.1、安全阀基线 `sv-baseline-v1`。
> 5. **质量**：三轮 GN-004 全 CAUTION（HARD 0 / SOFT_BLOCK 0）；live 回填发现并修复 3 个真实缺陷；六叶写面串行链 `before == 前叶 after` 成立。
> 6. **G2 输入**：本面已闭合，`current-note` 七字段更新由主线程执行（子代理只读）；差异清单见本 v25 + INDEX_f §五。

> **v23（2026-11-26，残差收尾叶 B：R-3 / R-8 / R-1）〔口径更正：此块原误标 v18（与上文 v18 重号、且按追加序在 v22 之后，应为 v23）；旧标签 v18 保留于此登记，正文不改〕**
> 1. **R-3（`/session` 增量 `start=`）— 读模型层已闭合；HTTP 接线待他叶**：`readmodel/query.py` `list_sessions(start=)` 新增 `updated_at_ms` **含**下界（与 EAS 已发 `time_updated` 增量参数同义），不改排序契约 / 不改 `limit ≤ 200` / 不做无界查询；不带 `start` 行为逐字不变。契约测试 `test_list_sessions_start_lower_bound_no_overlap_no_gap`（230 会话：无重叠/无空洞/边界含不含/start+cursor AND/limit 上限不变）PASS。**诚实边界**：live `GET /session` 由 `session/http_api.py`→`app.service.list_sessions`（execution/router）承载，**不经 readmodel**，且该三文件在**他叶写面**（本叶纪律禁写）→ 端到端 `?start=` 生效仍待接线叶调用 `ReadModelQuery.list_sessions(start=...)`；本叶已把接口与语义钉死在读模型层。证据 `test_reports/f702/residual/laneB/run-20261126T090426Z/`。
> 2. **R-8（stub→merge 契约钉死）**：新增 `test_r8_stub_then_assistant_merges_green`（GREEN：parts 先到建 stub，`message.assistant` 晚到并入同一行——恰一行 assistant、content=全文、data 终态元数据、text part `deltas` 无丢）+ `test_r8_stub_merge_contract_red_when_merge_removed`（RED：把合并改成 `DO NOTHING` → 同一不变量断言失败 = 判据非恒真）2 PASS。下游消费者假设清单见证据目录 `R8_downstream_assumptions.md`（EAS GetHistory / `execution._project_history_nodes` / readmodel `list_messages` 稳定序 / `builtin_tools` 会话读取；面-D 渲染与面-E 测量不依赖 message 顺序）。
> 3. **R-1（B9 per-shard 语义定稿）— 不改淘汰实现**：face-spec §二 新增 **INV-B-6**（`EUREKA_MAX_SESSIONS` = 单分片 `_sessions` 上限；全局总量 = 分片数×上限；不引入跨分片全局锁；`0`=关闭淘汰）；face-checklist §二 新增 `CP-B-B9（per-shard bound）`。新增 `session/test_b9_per_shard_bound.py`（单分片 24 建 → 逐次 resident≤8 且确有淘汰；两独立分片合计 2×8>单分片上限且 ≤16；`0`=关闭淘汰）3 PASS。
> 4. **回归**：readmodel 全量 / `session/test_tx5_replay.py` / C2 catch_up / D2 增量（EAS 侧 D2 单测）全绿（详见证据 `regression.txt`）。
> 5. **未触碰**：`public/**`、`session/execution.py`、`session/http_api.py`、`session/router.py`、EAS(`EurekaAgentService.ts`)、bridge(`u0_http_bridge.py`) —— 前后 sha256 全等（证据 `untouched_sha256.txt`）。
> 6. **点级三值**：R-3 = `未闭合`（读模型层机制级达标；HTTP 端到端待接线 + 待独立复核）；R-8 = `未闭合`（契约测试红/绿在案；待独立复核）；R-1 = `未闭合`（文档+测试在案；待独立复核 + 人类接受 per-shard 口径）。**不宣称面闭合。**

> v26（2026-11-27）：**收口后补丁 B5/G20（面-D 越面修，人类授权）**——① D5 `EurekaAgentService.ts isTurnComplete` 认 durable `session.terminal` / 无 `legacy` 的 compat terminal-bearing `session.idle`（排除 native-pump 合成投影）；② A3 `u0_http_bridge.py _resolve_run_start_seq` 改 kernel/BP-4 **monotonic max**（防陈旧 `/state` 把新 run 文本判旧 run post-terminal）。红先证（H1 RED→GREEN 5 passed / H2 RED→GREEN 13 passed）+ 回归 30 tests 全绿；**F1（S2 H1/H2）通道 B 全量 21/21 PASS**（`test_reports/f702/f/f1fix/run-20261126T171856Z/full21/`：attempted 21 / visible 21 / settled 21 / skipped 0；first p50 1544.7 / p95 3064.0ms）。**面-B 闭合结论不变**（人类签收 2026-11-26），本补丁为收口后修复。
