# F21 R17 批 · lane V1 报告 — 核侧/主进程 live 验证（探针工具 / K1 回填 / S 发送入口 / B1 桥）

> **lane**：V1（核侧/主进程 live 验证，全部修复已随重启生效）｜**时间**：2026-10-12 01:33 ~ 01:44（本地）
> **环境**：dev start_dev 31120（01:23:08 就绪）· vite 5173（pid 36620）· CDP 9333（pid 23296）· api 23334 · **桥 8770（pid 33800，新 B1 代码；01:22:40 guardian bootstrap 拉起）** · **核 4096（pid 36412，01:23:54 起，含探针修复）**
> **纪律**：§4.16（无窗、单跑 ≤5min、deadline 内建、收尾零残留——**全程未 spawn/未杀任何进程**，未重启 dev/核/桥）；注入限自建会话（3 次：probe×1 + S×2，总 = 预算上限 3）；只读 DB（sqlite mode=ro）。
> **一句话结论**：四项 live 全绿——探针 4/4 completed + 红先证成立；K1 回填 626→0（63/63）；S 发送 6200ms→**805/696ms**；B1 桥 counters 28/28 + 冒烟 0 失败。观察项 3 条（见 §七）。

---

## 0. 摘要

| # | 项 | 判据 | 结果 | 证据 |
|---|----|------|------|------|
| 1 | 探针工具 live | 4 工具 part 出现且 completed、含 marker、无 `u.split`；红先证 | **PASS 4/4** | `out/probe_live.json`、`out/probe_module_load.json` |
| 2 | K1 回填 live | 63 例清单全部登记 + K2C 全库差分→0 | **63/63；K2C 626 → 0** | `out/k1_k2c.json` |
| 3 | S 发送入口 live | Enter→核 DB 落库 ≤1.5s（修前 6.2s） | **805ms / 696ms（2 样本）** | `out/s_send.json`、`out/s_bind_recheck.json` |
| 4 | B1 桥 live | counters add-only 在场；≤32 并发 0 失败 | **28/28 键；32×200 零失败；γ/β 实测成立** | `out/bridge_live.json` |
| 5 | 核基线抽样 | TTFT/turn 一档（n3 口径） | TTFT_n2 **5.00s** / turn_n2 **5.30s**（单样本） | `out/probe_live.json.baseline` |
| 6 | 器械自检+红先证 | 观测发生性≥4 项 + 判据能红 | **全过**（含 1 处器械缺陷登记，见 §六） | 各 JSON 内 `selfcheck`/`redfirst` |

---

## 1. 探针工具 live（共享核 4096，pid 36412）

**流程**：核原生 `POST /session`（title=R17V1 probe live）→ `POST /session/:id/prompt_async` 注四工具提示词 → 轮询核 DB 至回合完成 → 机判。**会话**：`ses_ed3f8577effeSA34nbPG5fSBpU`。

**机判（out/probe_live.json.judge_green）**：

| 工具 | calls | status | marker 命中 | u.split | pass |
|---|---|---|---|---|---|
| probe_log | 1 | completed | PROBE-LOG-GLOBAL-OK | 0 | ✅ |
| probe_log_proj | 1 | completed | PROBE-LOG-PROJ-OK | 0 | ✅ |
| proj_tool_probe | 1 | completed | PROJ_TOOL_PROBE-OK | 0 | ✅ |
| test_tool_probe | 1 | completed | TEST_TOOL_PROBE-OK | 0 | ✅ |

- **进程内执行证明**：4 份 output 均含 `"pid":36412`（= 共享核进程号）；dur 2~5ms/项。
- **模块加载自检（直接证据）**：`kernel_manual_20261011c.log` 载 `[PROBE-LOG-GLOBAL] tool module loaded pid=36412` + `[PROBE-LOG-PROJ] tool module loaded pid=36412`（`listening on http://127.0.0.1:4096` 同文件）。
- **红先证**：对不存在工具名 `__no_such_tool_r17v1__` 施同一判据 ⇒ calls=0、overall_pass=false、DB 直查 0 行（判据非恒真）——`redfirst.red_ok=true`。

**器械缺陷登记（诚实边界）**：首跑脚本 `v1_probe_live.py` 的 DB 轮询器缺 `row_factory` ⇒ 轮询全程异常被吞、`turn done=False` 系**器械假报**（非产品红）。修正后以 resume 模式（不重复注入）读同一会话复检 ⇒ PASS。符合 §4.13「自检不成立 → 不报产品红/绿」。

---

## 2. K1 回填 live（63 例 K2C→0）

**修前**（r16 n1，`missing.json` 63 例清单 + `scan1.json`：近 3 天 K2C=0 / 10-04 窗口 63）：

| 修前 reconciliation（7 次，10-11 全天） | 结果 |
|---|---|
| `kernel mirror reconcile done {"listed":100, registered:0, skipped:100}` × 7 | **回填只见核列表前 100 条**（旧 100 条上限）⇒ 63 例永久缺席 |

**修后本次（01:25:21，核就绪后自动回填）**：

- `kernel mirror reconcile done {"listed":2927, "registered":626, "skipped":2301, "failed":0}`——**listed=2927=全库**（分页生效；修前恒 100）。
- **63/63 已登记**：`created_at` 17:25:14.247Z ~ 17:25:15.575Z（= 本地 01:25:14~15，批量入册）；`configuration.kind=kernel-mirror|governance-child`（62 例 mirror 行 + 1 GN-004 子）。
- **K2C 全库差分**：修前 **626**（回填前实测——由首次修复版 reconcile `registered:626` 反推，含 r16 实测 63 例子集）→ **现在 0**（核 2927 / cherry 登记簿 3041 去重 id；0 残留）。
- 旁证：cherry sessions 行 2546（r16 时）→ 3177；17:25 窗口新增行 = 626（全部 mirror-like）。

---

## 3. S 发送入口 live（CDP 新建会话 → Enter → 核 DB）

**方法（D3 同口径）**：t0 = 页内 `Date.now()`（Enter 派发前一刻）；落库点 = 核 DB user message `time.created`。
**新建会话判定**：点击「添加会话」→ `activeSessionIdMap[agent]` 切换为新 cherry 会话（**注**：`messages.currentTopicId` 未随动——观察项 §七-1）。

| 样本 | marker | Enter→DB | 修前对照 | ta 清空 | 核会话 | cherry↔核绑定 |
|---|---|---|---|---|---|---|
| S1 | R17V1S1-1791740530 | **805ms** | 6200ms | ✅ | ses_ed3f12808… | ✅（+1min 复核） |
| S2 | R17V1S2-1791740533 | **696ms** | 6200ms | ✅ | ses_ed3f11a2a… | ✅（+1min 复核） |

- **提速 ≈7.7~8.9×**；两样本均 ≤1500ms 目标。
- **红先证**：不存在 marker（R17V1S-RED-NEVER-20261012）10s/5 轮询 0 命中。
- **消息流经桥隐证**：S 窗口桥 counters 增量（keepaliveRequests +48 / accepted +8 / readCoalesce* +10），rejected 0。
- **内容**：「{marker} 请只回复：ok」轻提示词（首条消息路径 = 修前 captureBaseline 阻塞段所处路径）。

---

## 4. B1 桥 live（共享桥 8770，pid 33800）

| 判据 | 结果 | 实测 |
|---|---|---|
| counters add-only 在场 | ✅ **28/28 键**（α sseClient*/sseHandoffs、β readCoalesce*、γ keepalive*/connections* + baseline） | `bridge_live.json.counters_present` |
| γ keepalive 复用 | ✅ 单连接 30 连发：keepaliveRequests +34、accepted +3（比 0.10 < 0.3）、0 失败 | `keepalive_reuse` |
| 32 并发冒烟（/healthz） | ✅ 32/32 200、**0 失败**、1.08s、连接全关、每请求 5~6s 超时 | `burst_healthz` |
| β 同键读风暴（16×/api/session/status） | ✅ 16/16 200；readCoalesce 增量 leaders=1 / joined=3 / cacheHits=12（16 请求→下游实算 1） | `burst_status` |
| 护栏 | ✅ rejected=0 不增；queueDepth 归 0；单调键不回落 | `guard` |

- **消息流经桥正常**：本节冒烟 + §3 增量 + §1 探针的镜像登记链均经共享桥活动（隐证）。
- **观察项**：`sseRejected` 累计 70（0 → 70 发生于 01:33:03~01:43:17 窗口，未逐条归因，见 §七-2）。

---

## 5. 核基线抽样（n3/n2 口径）

| 指标 | 本样本（probe 会话，单样本） | 对照 |
|---|---|---|
| TTFT_n2（user.tc → 首 text.start） | **5004ms** | n3 电池 4.3~8.6s（中位 4.26s）；n2 全库中位 1474ms |
| turn_n2（user.tc → completed） | **5298ms** | n3 电池 ~4.7~9.2s |
| TTFT_post（POST → 首 assistant part） | ~5342ms（±0.3s，t_post 为重建值¹） | n3 489~697ms |
| turn_db（POST → completed） | ~5636ms（±0.3s¹） | n3 6.1~9.2s |

> ¹ 首跑脚本崩溃致精确 t_post 丢失；以 `user_tc-338ms` 重建（D3 尾链 200~340ms 口径内），标注 ±。TTFT_n2/turn_n2 为 DB 精确值。样本含 4 工具调用回合，与 n3「工具轮」同族；单样本仅作一档对照，非分布结论。

---

## 6. 器械自检与红先证汇总（§4.13）

| 案 | 观测发生性（>0 命中） | 判据能红 |
|---|---|---|
| 探针 | 注入 user part ✅ / 4 tool part ✅ / 端口 owner=36412 ✅ / 模块加载日志 ✅ / marker pid=36412 ✅ | 假工具名 ⇒ 0 命中红 ✅ |
| K1 | 核 2927 行 / cherry 3177 行实读 ✅ / reconcile 日志 8 条 ✅ | 假 id 两库 0 行 ✅ |
| S | map 变化 ✅ / marker 落库 ✅ / ta 清空 ✅ / 绑定复核 ✅ | 假 marker 0 命中 ✅ |
| B1 | counters 28 键实读 ✅ / 32+16 请求实测 ✅ | （计数回退即可红；单调断言在本窗口未触红——由 0 失败约束覆盖） |

**器械缺陷 1 处（已登记）**：`v1_probe_live.py` DB 轮询缺 `row_factory` ⇒ 首跑假报超时；已修正 + resume 复检（见 §1）。**探针脚本修改 = 器械侧，非产品**。

---

## 7. 未闭合项 / 观察项（如实登记）

1. **UI 观察**：点击「添加会话」后 `activeSessionIdMap` 正确切换新会话、cherry 行即刻创建，但 `messages.currentTopicId` 保持旧值（R16 n4 时期为置 null）。**不影响发送归属**（双样本绑定核对证实消息进入新会话）。成因未查（UI 层观测，超本 lane 范围）。
2. **`sseRejected`=70**：0→70 发生于 01:33:03~01:43:17 窗口（本 lane 探针/S/多次会话切换期间）；无客户端可见失败（HTTP rejected=0、S1/S2 全成功、桥客户端 0 失败）；当前实例桥日志落点不可得 ⇒ **未逐条归因**。B1 α fast-fail（503+Retry-After）为设计行为。
3. **探针基线 t_post 精度**：±0.3s 重建（已标注）；TTFT_n2/turn_n2 精确。
4. 探针四工具的调用顺序与提示词要求一致（probe_log → probe_log_proj → proj_tool_probe → test_tool_probe）；无补轮（单注入即 4/4）。

---

## 8. 证据文件索引（复算入口）

- 脚本：`scripts/`（v1_k1_k2c / v1_k1_supp / v1_probe_live / v1_probe_check / v1_probe_modload / v1_s_send / v1_s_recon{,2,3} / v1_s_bind_supp / v1_bridge_live / v1_cherry_recent）
- 产出：`out/probe_live.json` `out/probe_module_load.json` `out/k1_k2c.json` `out/s_send.json` `out/s_bind_recheck.json` `out/bridge_live.json` `out/s_recon{,2,3}.json` + 同名 `*_log.txt`
- 外部引用：`kernel_manual_20261011c.log`（核启动+模块加载）· cherry `app.2026-10-12.log`（reconcile 链）· `test_reports/runtime_ports.json`（运行期端口权威）· r16 n1 `missing.json`/`scan1.json`（修前基线）
- 资源足迹：全程无 spawn 常驻进程（仅 `netstat`/sqlite 只读/HTTP 客户端）；单脚本 wall ≤41s；无可见窗。

**verdict：PASS（4/4 项 live 全绿；观察项 3 条如实登记）**
