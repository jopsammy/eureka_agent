# Wave 1 组级整合报告（group lead）

- 断面：2026-12-05（Wave 1a + 1b 完成）
- 角色：中层语义层 / group lead
- 性质：组级整合报告。**不宣称全局闭合，不是上线**；最终验收归主线程 / 独立 verifier / 人类。
- 三值口径：已闭合 / 未闭合 / 当前不可判定；判定值 PASS / FAIL / BLOCKED / UNDECIDABLE。

## 1. 一句话结论

Wave 1 完成（6 叶：L-S/L-B/L-P/L-FixP/L-A/L-F）；发现 **3 个可量化性能缺陷（D1/D2/D3）**，**已修 D2/D3 并经独立 RED→GREEN + 组级 pytest 41 passed 复算**；D1（全量 catch_up 物化）为设计级、**未修（残差，1M 事件实测 950MB/75s 未完成）**；L-B 的 1 项 FAIL 为**外部 `start_dev --replace` 替换共享桥**所致、非产品缺陷；L-A/L-F 未发现产品缺陷。无孤儿、共享栈 owner 前后一致。**Wave 2（前端/渲染层）待资源恢复后进行。**

## 2. 逐叶结果

| 叶 | task_id（逐字） | 状态 | 产物/证据 | 关键数字 |
|---|---|---|---|---|
| **L-S** 静态泄漏审计 | `ses_dbdb92414ffeoWXAUAKtf6ZLCv` | 已闭合（只读，0 改码） | `wave1/L-S/{STATIC_AUDIT.md,findings.json,commands.log}` | 38 finding（15 证据/20 可疑/3 受控参考）；高危 top: `execution.py:1643` sess.prompts 无 pop、`:1792/981` sess.messages 无淘汰、`u0_http_bridge.py:4522/4549` `_message_cache` TTL 只判不删、`b7_readmodel.py:794` full_replay、`aep/controller.py:159/245/257` 无裁剪、`blackbox/index.ts:434` setInterval 无 clear、`模块12/forest.ts:324/332` audit.push 无界 |
| **L-B** 后端 soak | `ses_dbdb197ccffe3r7a3sPjfb4J0n` | 已闭合（8/9 PASS；1 FAIL=外部） | `wave1/L-B/{RESULT.md,samples.jsonl(124),cleanup.json,ATTRIBUTION.md}` | 10 会话×120 回合=1230 回合 0 错误；闲置 300s；RSS 斜率 kernel +1.45MB/bridge −1.58MB/soak +0.15MB（flat）；线程 43→39、句柄 344→325（回落）；DB 111.5→123MB、WAL 5.25→6.02MB；status p95 1426→27ms、active 605→56ms（末窗≤首窗）；SSE connects=disconnects=34138、sink 结束 0 |
| **L-P** 投影/性能 | `ses_dbdb162b0ffeyQRmLPbyhWhtNL` | 已闭合（measured） | `wave1/L-P/{RESULT.md,bench.json,samples.jsonl(56),proposed_fixes.patch,cleanup.json}` | 11k/99k/1M：catch_up 411ms/5255ms/**1M abort @950MB/75s**；list p95 196/2420/**BLOCKED**；healthz p95 4.6/40.7/**204ms**；内存≈1.3KB/事件线性 |
| **L-FixP** 低风险修复 | `ses_dbd8a7743ffeLKpx9HiO39rGXb` | 已闭合（D2/D3 applied） | `wave1/L-FixP/{CHANGES.md,RED.log,GREEN.log,pytest.log,bench_before_after.json,orig,fixed}` + `.trae/documents/20261205_模块i_读模型签名门与healthz计数缓存.md` | D3 list warm p95 11k 176.6→13.9ms、99k 2099.9→17.4ms；D2 healthz cold 99k 36.6→2.4ms；pytest status_scale 17/healthz 2/router 5/readmodel 25/event 81 全绿 |
| **L-A** 辅助/守护/B7 | `ses_dbd7c887cffe1PtWUixiI3Hors` | 已闭合（7/7 PASS） | `wave1/L-A/{RESULT.md,samples.jsonl(358),injections.jsonl(6),cleanup.json}` | 30min：RSS 斜率 ward −0.016/b7 −0.005/guardian +0.12（锯齿有界）；日志轮转 1200 写/1200 unique 不丢行；restart_total=3（≈0.1/min 无放大，respawn 3.3–3.9s）；B7 tick_gen 5→1775=trips 严格 1:1；孤儿全 358 采样=0；锁争用 rc=4 单实例存活 |
| **L-F** 故障注入 | `ses_dbd47fa80ffeN5yF23FcPmJlSo` | 已闭合（6/7 PASS，1 UNDECIDABLE） | `wave1/L-F/{RESULT.md,samples.jsonl(35),injections.jsonl(7),cleanup.json}` | kill shard→503 fail-closed(23ms)→重建、无假 idle；slow provider 4s→healthz max 26.8ms（R-2 回归通过）；SSE 风暴→sink 回落 0、线程Δ+4 无逐轮增长；DB 锁→结构化回、释放恢复；桥重启→核侧 ESTABLISHED 3→0→4 **无双订阅**；aux guardian 杀→respawn 2.36s 无 crash-loop；磁盘慢=UNDECIDABLE（无安全隔离减速点） |

## 3. 缺陷清单与修复台账

| # | 模块 | file:line | 根因 | 修复 | 测试(RED→GREEN) | 证据 | 残差 | 回退开关 |
|---|---|---|---|---|---|---|---|---|
| **D2** | 核 event | `event/gateway.py:288`→`event/store.py:885` | healthz 每探针两次全表 `COUNT(*)`，随事件数线性变慢 | `EventStore` seed + `append()` 自增 + `count_events_cached()/count_terminals_cached()`；gateway 改用缓存 | RED: 10 healthz→count spy=20；GREEN=0 且缓存==真实 COUNT；pytest 全绿 | `wave1/L-FixP/RED.log,GREEN.log,bench_before_after.json` | warm 余额未归因（非 COUNT） | `count_events()` 权威兜底 |
| **D3** | 核 router | `session/router.py:1338/1501`（原 1457-1482） | `_readmodel_catch_up` 仅 50ms 节流、无账本签名门，越节流即全量 catch_up | 加 `_readmodel_ledger_sig()`（独立只读连接读 `MAX(rowid)`）+ 门控；db 切换强制失效、失败 fail-open、shutdown 清理 | RED: 账本不变 6 调用→catch_up spy=6；GREEN=1；新增/截断/切库各 +1 | `wave1/L-FixP/RED.log,GREEN.log` | 首次调用仍全量（暖机） | `EUREKA_ROUTER_READMODEL=0` |
| **D1（未修·残差）** | 核 readmodel | `readmodel/projector.py:534,542` | `catch_up` = `iter_events()` 全扫（含已投影）+ `validated=[...]` 全量物化 | 建议：只读未投影事件（`event LEFT JOIN rm_watermark ... LIMIT`）+ 分块 apply | L-P 有 RED（1M abort@950MB/75s）；无 GREEN | `wave1/L-P/RESULT.md,proposed_fixes.patch` | **严重**：1M 事件 cold 不可用；设计级需 s0601 契约流程 | — |

> D2/D3 已**落盘**（`router.py:1338/1501`、`store.py:885`、`gateway.py:288` 已核实），但**共享核 37500 仍跑旧码**——需主线程/人类受控重启后生效。组级独立 pytest 41 passed（status_scale+healthz+readmodel）。

## 4. 残差（未闭合 / 当前不可判定）

1. **D1 全量 catch_up 未修（严重）**：1M 事件 cold status 不可用、RSS 950MB 触发 1GB 门；增量投影为设计级改动，需 s0601 / 人类裁决，本战役不强改。
2. **L-S 静态高危待探针**（自由文本，非 O(N) 已证）：`execution.py` sess.prompts/messages 无淘汰、桥 `_message_cache` TTL 键不删、b7 `full_replay`、aep `_released_tokens`/`_migrations` 无裁剪、blackbox `setInterval` 无 clear、`forest.ts audit.push` 无界——**长会话/长跑下需定向 soak 证伪/证实**。
3. **L-B soak 仅 11.5min**（分段实跑，非满 15min）；风暴期 status p95 触客户端 4s 上限（过载饱和，非崩溃）；`event_append_lag_ms` 闲置单调增至 607s（疑“距上次 append”语义，建议核对该指标）→ 待确认。
4. **L-A guardian 宿主 RSS 小幅正漂**（+0.12MB/min，锯齿有界）：>1h 超长跑复测；真实 CUI producer 未拉起（避碰共享核）。
5. **L-F 磁盘慢=UNDECIDABLE**（无安全隔离级 IO 减速点）；`/healthz.ready` 取 `alive_shards()` 不主动 refresh → shard 死亡有界 stale-ready 窗口（设计级，未改）；隔离桥须同时设 `EUREKA_KERNEL_BACKEND=prokaryon`+`EUREKA_KERNEL_BASE_URL`（装置陷阱）。
6. **Wave 2（前端/渲染层 L-R）未做**：`EurekaAgentService.ts`(10510) 定时器/监听器/AbortController/mirror/backfill、DOM/集群树/黑盒/Monaco/xterm 长跑内存——需隔离全栈 offset + CDP。
7. **打包路径（H27）与安全审计（H30）** 未做。

## 5. 跨叶一致性 / 边界

- **写面**：本战役仅改 D2/D3 三个文件（核 event/store、router）；未改 `public/**`、未改 `readmodel/projector.py`（D1）、未改他叶目录。
- **共享运行期 DB 写入 = 0**：全部用副本。
- **隔离实例精确清理**：L-B(26080-26082)/L-P(26200)/L-FixP(26220-26239)/L-A(26300)/L-F(26340-26342) 均已 closed；26080–26379 无残留监听；孤儿=0。
- **共享栈**：23336=37500、8779=39180 全程不变；**8770 于 02:54:31 被外部 `start_dev --replace`(pid 3004) 由 38020 替换为 27576**（健康 200）——**外部跨线动作，非本战役**，按 §4.15 N-A 登记，未干预。
- **外部 dev 栈**（electron 23732 / start_dev 3004）全程 alive（L-FixP/L-F 器械自检）。

## 6. 资源

- 开战 avail≈13134MB；外部 dev 栈拉起 + 多 opencode 会话后降至 6734–7359MB；L-A/L-F run 期间 min ≈6437MB（>6144 硬门）。
- 全战役未触 1GB/进程门（仅 L-P 1M 档按自身 RSS 看门狗在 950MB 主动终止，符合预期）。
- 无可见弹窗（无窗旗标）。

## 7. Wave 2 建议与下一步（交主线程裁决）

1. **重启部署 D2/D3**：主线程/人类受控重启共享核（或让外部 dev 栈重启）后，复算 99k list/healthz p95（预期 list<100ms、healthz<3ms）。
2. **D1 增量投影**：作为独立支线（需 s0601 / 人类授权）——只读未投影事件 + 分块 apply，解决 1M 冷态不可用与长跑事件膨胀。
3. **L-S 高危定向 soak**：针对 `sess.messages/prompts`、桥 `_message_cache`、b7 `full_replay`、aep `_released_tokens`、blackbox `setInterval`、`forest.ts audit` 做超长会话/超长跑定向探针（最可能是真实长跑泄漏点）。
4. **Wave 2 L-R 前端**：avail 恢复到 ≥8192MB 后，隔离全栈 offset + CDP 做 ≥15min 渲染层长跑（H5/H12/H15/H28）。
5. **H27 打包静态审计 / H30 安全只读审计**：低资源，可随时并入。
6. **协同**：外部 `start_dev --replace` 替换共享桥一事，建议主线程向相关支线确认归属并留痕。

## 8. 边界声明

- 本报告为组级整合结论，**不是全局闭合、不是上线**。Wave 1 叶级闭合成立；D2/D3 修复待部署复算；D1 未修。
- 未写 `public/`、未写共享运行期 DB、未重启/停止共享核/桥/HSG/Cherry 或外部 dev 栈。
