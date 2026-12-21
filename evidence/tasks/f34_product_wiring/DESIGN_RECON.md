# F34 产品接线设计勘察（DESIGN_RECON）

- 时间：2026-12-02（断面）
- 角色：中层语义层（F34 产品接线规划组）
- 方法：主线程冻结组级基线（前序审计 + 关键路径活体只读核对）+ 4 只读叶并行勘察（K 核面 / S 启动面 / G 治理面 / T 测试面）+ 中层交叉校验
- 召回：G0-zero-mask-meta-discipline-ritual（Zero/lelouch）中层与四叶均逐节点显式召回
- 约束：全程只读；未改产品代码/契约/锚点；未启停任何进程；未触碰 23336/8770/8779/23333
- 性质：**设计草案 + 证据索引 + 待裁决清单**；不是实现，不宣称闭合

> 事实标注：`[已核]` = 中层本轮直接复核（file:line / 活体文件）；`[叶证]` = 叶提供且未二次复核；`[不可判定]` = 已查范围不足以定为事实。

---

## 0. 规划组一句话结论

F34 会话级挂起仲裁引擎**真实存在且有实机证据**，但它是 **session-abort 而非进程 kill**，且**与当前 prokaryon 生产核存在 4 处硬契约不兼容**（inventory 形状 / children / permission-question / terminate 载荷 + SSE 活动类型）；因此「全面产品接线」不是"把 f34 进程塞进 start_dev"，而是 **B 适配层 + A ensure-only 生命周期 + C 进程树 + D 审批式破墙 + E 活动语义对齐 + F 端到端装置** 六件套；其中 D 涉契约变更（s0601+[V]）、C 涉进程模型、E 涉产品口径，必须人类裁决。

---

## 1. 现状事实图

### 1.1 引擎机制现状（f34 本体）

| # | 事实 | 证据 | 状态 |
|---|---|---|---|
| 1 | 判定 = busy 且非 awaiting_human 且整棵子树零活动 ≥ 窗口；默认 15min / tick 5s / grace 30s / confirm 5s | `f34_hang_guard.py:85-92,1630-1662` | [叶证] |
| 2 | 动作 = 只 abort/terminate（禁 delete）+ 结构化取消原因；核不可达 fail-closed | `f34_hang_guard.py:674-682` | [已核] |
| 3 | f34_d 默认 lease = `modules/模块0_核适配层/data/logs/kernel_instance.json`；canonical 端口 = **4096**（仅当 lease 无效时单次探测） | `f34_hang_guard.py:74,84,509-560` | [已核] |
| 4 | f34_d 有独立 detached launcher（status/stop/watch，watch 有界默认 5 次重启） | `f34_hang_guard_standalone.py:1-18,169-236,300-340` | [叶证] |
| 5 | f34_e = f34_d 子类扩展，只监控 `agent=="eureka"` 根及子树；**无独立 launcher** | `f34_eureka_guard.py:1-60,134-175` | [叶证] |
| 6 | f34 单实例仅靠 pidfile（read→pid_alive→原子覆盖），**无跨进程锁**（TOCTOU 窗口） | `f34_hang_guard.py:2287-2313` | [叶证] |
| 7 | f34 本体无 sidecar/healthz/内建自重启 | `f34_hang_guard.py:2227-2283` | [叶证] |
| 8 | 真实实机证据存在：600s 静默命令被掐断（8s 窗口）、red-strict 红队根恢复 | `test_reports/f34/w1/clean_20261103/CASE0/result_clean.json`、`test_reports/f34/w1/redteam_20261104/phaseB/result.json` | [叶证] |
| 9 | 上述样本边界：窗口缩短(8s/9s)、`deliveredToParent=false`、T6 delta=false、进程树未证、未走适配器 | `F34_ANTI_STALL_AUDIT.md:62-63,69-71` | [叶证] |

### 1.2 启动 / 生命周期现状

| # | 事实 | 证据 | 状态 |
|---|---|---|---|
| 10 | 默认核后端 = prokaryon，端口 `EUREKA_PROKARYON_PORT` > 23336；旧核仅 `--legacy-kernel` | `start_dev.py:5,14-17,100-106` | [叶证] |
| 11 | `ensure_prokaryon_kernel`：口已 LISTEN + `/healthz` + 身份校验才复用，否则 hidden 自起；侧车原子写 | `start_dev.py:2550-2650` | [叶证] |
| 12 | `ensure_kernel_guardian` 是 **ensure-only**：敢有活 guard 但不重复拉起、**不登记 RUNTIME、不随栈清理** | `start_dev.py:1753-1809` | [叶证] |
| 13 | `_cleanup_runtime` **永不清理核**；`cmd_stop` 在 shared 模式永不杀核/共享桥 | `start_dev.py:3065-3145,4246-4259` | [叶证] |
| 14 | 核生命期归 `kernel_guardian`（3 连失 respawn、退避、42 次预算、quiesce），桥归 `u0_bridge_standalone` | `kernel_guardian.py:115-119,271-295`；`guardian_config.py:48-60` | [叶证] |
| 15 | `start_dev.py` 全文件 **0 处引用 f34 / hang_guard / eureka_guard** | 叶 grep 零命中 | [叶证] |
| 16 | 当前运行态（只读）：kernel guardian pid=13928（backend=prokaryon, actualPort=23336）存活；bridge guard pid=26460、bridge pid=26840、port=8770、kernelBaseUrl=23336 | `test_reports/kernel_standalone_guard.json`、`.../bridge_standalone_guard.json`、`.../bridge_instance.json` | [叶证] |
| 17 | 当前 lease 实测：`kind=kernel_lease, state=ready, actualPort=23336, canonicalPort=23336, pid=25248, guardPid=13928`；TTL 旁路 `ttlMs=30000` | `modules/模块0_核适配层/data/logs/kernel_instance.json`、`...ttl.json` | **[已核]** |
| 18 | `instance_guard_env` **不含 f34 路径键**（full 隔离下 f34 路径无法按实例派生） | `guardian_config.py:263-300` | [叶证] |

### 1.3 f34 ↔ prokaryon 兼容缺口（核心）

| # | 缺口 | f34 期望 | prokaryon 实际 | 证据 | 状态 |
|---|---|---|---|---|---|
| 19 | **inventory 形状** | `GET /session` 返回数组或 `{data:[...]}`，字段 `id` | `{sessions:[...], next_cursor}`，字段 `session_id` | `f34_hang_guard.py:638-644`；`execution.py:2945,508-525` | **[已核]** |
| 20 | **children** | `GET /session/{id}/children` → array | **无该路由**（404） | `f34_hang_guard.py:646-652`；`http_api.py` 路由表 | [已核] |
| 21 | **messages** | `GET /session/{id}/message` → array，part `type=="tool"` 取 hangWindow | 返回对象、不含 tool part（形状不同） | `f34_hang_guard.py:654-660`；`execution.py:2987-3001` | [叶证] |
| 22 | **permission/question** | `GET /permission`、`GET /question` → array | **无 GET，仅 reply 且 501 `EUREKA_CAPABILITY_MISSING`** | `f34_hang_guard.py:662-672`；`http_api.py:652-659,913-923` | **[已核]** |
| 23 | **SSE 活动分类** | 白名单 `message.part.delta` / `session.next.tool.progress`，会话 id 取 `properties.sessionID` | 原生帧 `part.text.delta` / `part.reasoning.delta` / `tool.call` / `tool.result` / `session.status`，会话 id 在顶层 `aggregate_id`；心跳为注释帧 `: hb` | `f34_hang_guard.py:103-108,750-751`；`http_api.py:1134-1162` | [叶证] |
| 24 | **terminate 载荷** | `{mode:"subtree", reason:"hung", silenceMs}` | 需 V2 `{schema_version, request_id, scope, cascade, reason∈{user_cancel,system}}`，缺失 415；202 仅受理，须轮询 `/session/status` 至 idle | `f34_hang_guard.py:674-682`；`router.py:886-936,1073-1094` | **[已核]** |
| 25 | **可复用面** | `GET /session/status` → `{<sid>:{type:busy\|idle}}`（f34 ingest 兼容） | 同形 | `f34_hang_guard.py:632-636,1324-1334`；`http_api.py:193-217` | [叶证] |
| 26 | **root/树识别** | 期望 children 端点 | 可用 `list_row.parentID`（null=根）本地建树 | `execution.py:468-525,953-1028` | [叶证] |
| 27 | **活动语义可复用** | — | 桥已定义 `DELTA_EVENT_TYPES={...part.text.delta, ...part.reasoning.delta}` + `session.status` busy/idle | `u0_http_bridge.py:2911-2918,1593` | [叶证] |

> **结论**：lease 发现链对 23336 **本身就是通的**（#17/#3），前序审计"D2 看不到 23336"只在 **standalone 直跑且 lease 缺失** 时成立；真正阻断是 **client 契约 4 处不兼容**（#19/#20/#22/#24 + #23 活动）。

### 1.4 治理 / 审批现状

| # | 事实 | 证据 | 状态 |
|---|---|---|---|
| 28 | `governance_submit` 类型全集 = `contract / anchor / GN-004 / advisory`；GN-004 恒免裁决；contract 常规/指挥档必经人类；狂奔档预授权自动批准 | `builtin_tools.py:194-196`；`madoka_orchestrator.py:315-320`；`u0_governance_consumer.py:1924-1932` | [叶证] |
| 29 | `permission` ask/reply 存在于 **opencode 核路径**（`permission.v2.asked` 事件 → U3 evaluate → U6 question_card → reply once/always/reject） | `u0_governance_consumer.py:1502-1600`；`u0_http_bridge.py:7167-7212` | [叶证] |
| 30 | **产品 builtin bash 无 approval gate**（无命令白名单/审批门/沙箱，仅取消+超时）；prokaryon `/permission` reply 501 | `builtin_tools.py:126-128,949-954`；`http_api.py:652-659` | **[已核]** |
| 31 | 档位真值：贤者=常规(ask) / 指挥(allow,ec7 on) / 疯狂=狂奔(preauthorized, human_approval=False) | `governance_mode_preset.presets.json:5-37`；`u7_mode_configurator.py:52-65` | [叶证] |
| 32 | 现有"豁免"= hangWindow 自填 + N7 审计（落 `test_reports/f34/f34d/events.jsonl`，**非 U1**）；env 覆写；核 shell timeout 模型自填 | `f34_hang_guard.py:1430-1525`；`builtin_tools.py:448-456`；`opencode/.../shell.ts:615-618` | [叶证] |
| 33 | **无任何审批式破墙**（全仓无 exemption/timeout 豁免类型） | 叶 grep | [叶证] |
| 34 | 可复用组件：submission 状态机 + EC-7 卡 + reply 落账 + U1 + 幂等账本 + A3 资源声明 | `submission_store.py:32-63`；`u3_control_plane_gate.py:612-690`；`u0_capability_ledger.py:1-33`；`a3_declaration.py:68-74` | [叶证] |

### 1.5 测试现状

| # | 事实 | 证据 | 状态 |
|---|---|---|---|
| 35 | 适配器唯一入口契约：case 120s / whole 300s / step 30s；RSS 1024MB；avail≥6144MB；四值 PASS/FAIL/BLOCKED/UNDECIDABLE；证据目录须 run-scoped 唯一 | `test_entry_adapter.py:1830-1843,1017-1046,232-285` | [叶证] |
| 36 | 清理只对自己 spawn 的 PID 做 `taskkill /PID /T /F`，记 `orphans.json`；快照仅 spawn/kill 时抓 | `test_entry_adapter.py:1092-1118,1529-1554` | [叶证] |
| 37 | **无 f34 recipe / manifest**（recipes.yaml 0 命中，manifests 无 f34） | `recipes.yaml`、`references/manifests/` | **[已核]** |
| 38 | 通道 A：f34 logic(25)+integration(8)=33 passed；eureka_guard 38 案 | `test_reports/f34/f34d/REPORT.md`；`test_f34_eureka_guard.py` | [叶证] |
| 39 | 通道 B：T2/T3 部分 live，C-f34-3/C-f34-4 未达成；T1/T8 为 2026-10-21 旧代码历史证据 | `test_reports/f34/closeout_package.md` | [叶证] |
| 40 | 10min 样本 CASE0 存在但 window=8s、`deliveredToParent=false`、进程树未证、未过适配器 | `CASE0/result_clean.json`；`audit:62-63` | [叶证] |
| 41 | 红队 root-strict 存在（受控 provider），但无 Cherry UI / 无进程树 / 无语义卡死臂 | `redteam_20261104/phaseB/SUMMARY.md` | [叶证] |
| 42 | 守卫 kill→重启仅 fake watch 集成测试，**无 live 样本** | `test_f34_hang_guard_integration.py` | [叶证] |
| 43 | 隔离：`EUREKA_SPECTRUM_OFFSET=N`；full = 23336+N / 8770+N / 8779+N；full≈3.7GB/台、shared 第二台≈2.6GB；串行启动 | `runbook.md:113-155`；`start_dev.py:2785-2900` | [叶证] |
| 44 | `test_reports/startup_prokaryon_default/` **确实存在**（大量 DUT launcher / 探测脚本 / 红绿证据），可复用为端到端装置 | 目录实测 | **[已核，纠正 T 叶 #20 的否定结论]** |

### 1.6 交叉校验结论

1. **[已核] lease 发现链对 23336 通**：`kernel_instance.json` `actualPort=23336`；f34 `lease_base_url` 优先取 `actualPort`。前序审计"看不到 23336"只适用于"standalone 直跑且 lease 被绕过"。
2. **[已核] 真正阻断是 client 契约**：`list_sessions/children/permission/question/terminate/pending_permissions` 六处形状不兼容（#19–#24）；`classify_event` 活动白名单不认 prokaryon 事件类型（#23）。
3. **[已核] terminate 非同步**：202 受理 ≠ 终止完成，必须轮询 `/session/status` 至 idle；f34 现有 `_confirm_idle` 可复用。
4. **[已核] 产品 runtime 无 permission ask 源**：prokaryon `/permission` reply 501，builtin bash 无审批门 → D 破墙**不能靠复用 permission 通道**，须新建治理路径。
5. **[纠正 T 叶]** `startup_prokaryon_default` 存在；T 叶"不存在"结论错误，已在 #44 更正。
6. **[不可判定] 语义卡死是否该判**：代码层"持续输出即刷新 progress"，V1(900s) 抓不到；是否新增判定属产品口径（→ 待裁决 #4）。

---

## 2. 目标架构

### 2.1 组件图

```
                        人类 Cherry (23333) —— 只读/不纳入自动 scope（红线）
                                   │
start_dev.py (orchestrator, detached=false)
   ├─ ensure_prokaryon_kernel ──► prokaryon 核 (23336 或 23336+offset)  [现状]
   ├─ ensure_kernel_guardian ──► kernel_guardian (detached)  [现状，写 lease]
   ├─ ensure_bridge_standalone ─► bridge_standalone (detached, 8770)  [现状]
   └─ ensure_hang_guard (NEW) ──► f34_e guard (detached)  [WP-A]
                                     ├─ 读 kernel lease (actualPort=23336)  [WP-A/B]
                                     ├─ 读 bridge sidecar (bridgePort=8770) [WP-A]
                                     ├─ 读 prokaryon /session,/status,/api/event  [WP-B]
                                     ├─ 挂起时发 V2 /session/{id}/terminate + 轮询 idle  [WP-B]
                                     └─ 破墙前查 grant ledger (WP-D)
prokaryon builtin bash ──► 进程树 JobObject (WP-C)
governance_submit(exemption) ──► U3/submission → 人类裁决 → grant ledger (WP-D)
```

### 2.2 启动链 / 健康 / 重启 / 退出（目标）

| 环节 | 共享模式（shared） | 隔离模式（full, offset=N） |
|---|---|---|
| 谁启动 | `start_dev.ensure_hang_guard`（ensure-only） | 同，但参数按实例派生 |
| 单实例 | 全局 1 个 f34_e + 跨进程锁（新增 `f34_shared.lock`） | 每实例 1 个，路径 `instance_guard_env` 派生 |
| pidfile / heartbeat / events / log | `test_reports/f34/f34e/`（现状） | `test_reports/f34/f34e_dev-<N>/`（新增键） |
| lease 来源 | `data/logs/kernel_instance.json` → `actualPort` | 实例 lease（global 默认需覆盖） |
| 桥来源 | `data/logs/bridge_instance.json` → `bridgePort` | 实例 bridge sidecar |
| 健康 | heartbeat freshness + pidfile 活性（`classify_freshness`） | 同 |
| 崩溃重启 | detached launcher `--watch`（有界预算），**由 launcher 自身持有**，不随 start_dev 退出 | 同 |
| 随栈退出 | **不随 start_dev 退出**（对齐核/桥三权分立；`_cleanup_runtime` 不清） | `start_dev --stop` 经精确 pidfile 停本实例 guard |
| 发现 23336/8770 | lease/sidecar，不猜端口 | 同，但显式覆盖 |

**关键原则**：f34 必须像 kernel_guardian / bridge_standalone 一样**独立生存**；若做成 start_dev 的普通子进程，shared 模式下 start_dev 退出会留下"核还在、守卫没了"的反向孤儿，且每实例都会试图拉起、破坏单例。

### 2.3 隔离模型

- **shared（默认）**：1 核 23336 + 1 桥 8770 + 1 f34_e 全局单例。
- **full（`EUREKA_ISOLATION=full`）**：核 23336+N / 桥 8770+N / HSG 8779+N + **每实例一套 f34 路径**（新增 `instance_guard_env` 的 f34 键）。
- **红线**：23333（人类 Cherry）与 baseline 9333 永不纳入自动 scope；多实例只连本实例 runtime_ports。

---

## 3. 工作分解 WP-A..F

> 并行组图例：`P1` 可立即并行（无上游）；`P2` 依赖 P1 最小件；`P3` 依赖 A/B/C/D 全部。
> 每个 WP 的"写面"= 候选改动文件，**均须 s0401 写前闸门 + 改前快照（§6）**。

### WP-A 守卫宿主与生命周期（P2；依赖 WP-B 最小可用）

- **写面**：`start_dev.py`（新增 `ensure_hang_guard`，桥 ready 后调用）、`modules/模块0_核适配层/f34_hang_guard_standalone.py`（扩 `--eureka` 模式或转发参数）、新增 `modules/模块0_核适配层/f34_eureka_guard_standalone.py`（f34_e launcher，现缺）、`guardian_config.py`（新增 f34 路径键 + shared lock 路径）
- **验收判据**：① 单实例（跨进程锁，双启仅一活）；② shared：start_dev 退出后 guard 存活、heartbeat 新鲜；③ full：每实例一套路径、`--stop` 只停本实例；④ 崩溃后 `--watch` 在预算内重启、不产生 blind 假绿；⑤ `--status` 反映 pid/heartbeat/freshness；⑥ 不碰 23333。
- **测试方式**：单测（ensure 参数/单例/stop，仿 `tests/test_start_dev_guardian_ensure.py`）+ live（起栈→guard 存活→精确 kill→watch 重启→心跳恢复；full offset 起两套互不串台）。
- **回退点**：start_dev 保持 0 引用（现状）；显式 `--with-f34` 诊断路径。

### WP-B prokaryon 适配层（P1；无上游）

- **写面**：`modules/模块0_核适配层/f34_hang_guard.py`（KernelClient：`list_sessions` 兼容 `{sessions}`+`session_id→id`、`children` 改本地 `parentID` 建树、`messages` 适配、`pending_permissions/questions` 显式"capability absent→空集"、`terminate` 改 V2 载荷 + 轮询 idle、`classify_event` 映射 prokaryon 类型 + `aggregate_id`）、`f34_eureka_guard.py`（若覆盖方法）、可选新增 `f34_prokaryon_adapter.py`（隔离适配逻辑）
- **依赖**：无（对 prokaryon 只读）
- **验收判据**：① prokaryon-shaped fake 下 inventory/tree/status 解析正确；② terminate 发 V2、处理 202、轮询至 idle、409 幂等；③ `/permission`/`/question`/`/children` 缺失→空集而非 `SourceUnavailable`/undecidable；④ 活动分类：`part.text.delta`/`part.reasoning.delta`/`tool.call`/`tool.result` 记活动，`session.status`/`: hb` 不记假活动；⑤ 会话 id 从 `aggregate_id` 取。
- **测试方式**：红先证（当前 f34 对 prokaryon-shaped fake **必须 RED**（SourceUnavailable/误判），改后 GREEN）+ fake SSE（仅心跳→stall；真实 delta→不 stall）。
- **回退点**：保留 opencode-compat client 分支，prokaryon 走开关；失败即回 opencode 路径。

### WP-C 命令进程树收割（P1；无上游）

- **写面**：`modules/模块i_EurekaProkaryon/session/builtin_tools.py`（`_run_bash` 的 Popen 建 JobObject 并 assign；`_kill_process` 超时 kill 整棵作业树；返回 typed error 增 `tree_kill`/`orphan_count` 证据）
- **依赖**：无
- **验收判据**：① 超时/取消时孙进程、孤儿全部被杀（PID 消失 + 无 orphan）；② typed error 仍为 `bash_timeout`/`bash_cancelled`，附树杀证据，不破坏既有消费方契约；③ 非 Windows 降级（`taskkill /T` 或 process group）有明示；④ 正常命令不受影响。
- **测试方式**：单测（fake Popen/JobObject）+ live（`Popen` 起孙进程 `sleep(600)` → 超时 → 断言 PID 消失、端口/句柄释放）+ 适配器 `orphans.json`。
- **回退点**：现行 `proc.kill()`（仅杀直接句柄）。

### WP-D Madoka 审批式时间墙（P1 设计 / P3 落地；依赖人类 [V] + s0601）

- **写面**：`public/config_template/governance_submission.schema.json`（新增 `exemption` 类型，走 s0601）、`modules/模块3_控制面闸门/madoka_orchestrator.py`、`submission_store.py`、`modules/模块0_核适配层/u0_governance_consumer.py`、新增/复用 grant 账本（仿 `u0_capability_ledger`）、`f34_hang_guard.py`（执行前查 grant）、`builtin_tools.py`（bash 墙前查 grant）
- **依赖**：人类 [V]（机制选择）+ s0601（契约）；可在 P1 先做设计/单测，落地前不得改 public
- **验收判据**：① 模型 `governance_submit(exemption, target=墙类型, what/why=命令摘要+理由)`→ 人类 approve → grant 持久化（键=session+墙+命令指纹+request_id+TTL）；② 无 grant → clamp 默认值；③ `skip_human_review` 对 exemption 硬拒（防自填）；④ env 只作默认值、grant 检查在其上；⑤ 审计落 `submission_events.jsonl` + U1（不落 N7-only）；⑥ 狂奔档行为显式定义；⑦ 重启后已批 grant 仍生效（持久化）。
- **测试方式**：单测（状态机/grant 键/clamp/防伪造）+ live（approve→破墙执行；deny→clamp）+ 红队（模型自填 hangWindow/env 绕过尝试必须被拦）。
- **回退点**：hangWindow 自填 + N7 审计（现状）。

### WP-E 活动语义对齐 + 语义卡死口径（P2；依赖 WP-B + 人类口径）

- **写面**：`f34_hang_guard.py`（`classify_event` 映射，见 WP-B 重叠部分）、可选语义卡死启发式（重复/空闲判定）、`u0_http_bridge.py`（帧停流判定，仅当需改）
- **依赖**：WP-B；语义卡死"判/不判"须人类裁决
- **验收判据**：① prokaryon delta/tool 事件计入活动（消除假 stall）；② 纯心跳注释不刷新活动；③ 语义卡死结论有据（E1 不判：仅 7200s 兜底并书面声明；E2 判：独立可判信号 + 样本）。
- **测试方式**：fake SSE 两臂（仅心跳 vs 真实 delta）；若判语义卡死，加"持续 delta 但无进展"红队样本。
- **回退点**：E1 现状（不判，7200s 兜底）。

### WP-F 端到端验收装置（P3；依赖 A/B/C/D）

- **写面**：`.opencode/skills/mdlt-machinery/references/recipes.yaml`（新增 recipe）、`references/manifests/f34_*.md`（P0–P3 三件套）、`test_reports/f34_product_wiring/` 下适配器包装脚本与 probe
- **依赖**：A/B/C/D 落地
- **验收判据**：见 §5 全矩阵。
- **测试方式**：§5。
- **回退点**：`BLOCKED`/`UNDECIDABLE`，绝不假 PASS。

---

## 4. 关键设计选项（A–E）

### A. 守卫宿主与生命周期

| 选项 | 描述 | 风险 | 评价 |
|---|---|---|---|
| A1 start_dev 子进程 | Popen f34，登记 RUNTIME 并随栈清理 | shared 破坏单例；退出留反向孤儿；f34_e 无 launcher 还得另造 | 不推荐 |
| A2 扩 kernel_guardian | 内核嵌 f34 或托管 f34 子进程 | guardian 稳定性 blast radius 大、职责混合、重启连带 | 不推荐（除非做统一治理面） |
| **A3 独立 launcher + start_dev ensure-only** | 仿 `ensure_kernel_guardian`；f34_e standalone detached + `--watch`；shared 全局单例 + 跨进程锁；full 每实例 | 需补 f34_e launcher、跨进程锁、路径键 | **推荐** |
| A4 新统一 guardian | 新建总守护统管核/桥/f34 | 架构级重写、回归面最大 | 暂缓（非最小接线） |

**推荐 A3 + 补强**：① 新增 f34_e standalone（转发 `--bridge-sidecar/--canonical-port/--agents-db/--scope`）；② 加 `f34_shared.lock` 跨进程锁消除 TOCTOU；③ `guardian_config` 增 f34 路径键；④ shared 永不随 start_dev 停、full `--stop` 精确停。

### B. prokaryon 适配

| 选项 | 描述 | 风险 | 评价 |
|---|---|---|---|
| **B1 f34 内嵌 adapter shim** | 在 KernelClient 加 prokaryon 兼容，不动核 | 适配逻辑集中，回归面可控 | **推荐** |
| B2 独立 compat 服务 | 新建服务把 opencode 形状投影出来 | s0601、新进程、新故障面 | 备选（若人类要"核零改"更强隔离） |
| B3 改造 prokaryon 加旧端点 | 给核加 `/children`、`GET /permission/question`、旧 terminate | 污染核契约、双轨、危害生产 | **禁止** |
| B4 桥侧投影 | f34 读桥不读核 | 耦合桥、桥故障即盲 | 不推荐 |

**推荐 B1**：唯一改动 f34 侧；核只读；用 `parentID` 建树、`/session/status` 复用、`aggregate_id` 取会话、V2 terminate + 轮询 idle。

### C. 命令进程树

| 选项 | 描述 | 风险 | 评价 |
|---|---|---|---|
| **C1 Windows JobObject** | spawn 时 assign job，超时 terminate job 杀整树 | 需 Win32 API、跨平台分支 | **推荐主选** |
| C2 `taskkill /T` | 超时 `taskkill /PID <pid> /T /F` | 需准确根 PID、竞态、可能漏双 fork | 推荐 fallback |
| C3 新进程组 + 信号 | `CREATE_NEW_PROCESS_GROUP` + 信号 | Windows 对孙进程弱 | 不推荐主选 |

**推荐 C1 主 + C2 兜底**：typed error 保持 `bash_timeout`/`bash_cancelled`，附 `tree_kill`/`orphan_count` 证据。与 `kernel_guardian` 的 `taskkill /T`（仅核 spawn 单 PID）不冲突，是 bash 工具自身职责。

### D. Madoka 时间墙审批

| 选项 | 描述 | 风险 | 评价 |
|---|---|---|---|
| **D1 governance_submit `exemption` + grant ledger** | 复用状态机/卡/reply/账本，新增 grant 持久化 | s0601、多点改动、狂奔档语义 | **推荐主选** |
| D2 复用 permission ask/reply | 合成 `permission.v2.asked` + `always` | 产品 runtime 无 permission 源、语义错位（动作 vs 时长） | 否决（仅残差） |
| D3 advisory.bind_agent=Homura 写 grant 锚点 | 借用 advisory 绑定 | advisory 不定义 grant/执行消费、锚点域语义 | 备选 |
| D4 仅 hangWindow clamp | 无 grant 时 clamp 默认，需外部 approval 源 | 单独不成立，需 D1/D3 供源 | 作 D1 执行侧补强 |

**推荐 D1 + D4**：申请值与裁决值分离，执行器只认 grant；`skip_human_review` 对 exemption 硬拒；审计落 `submission_events.jsonl` + U1；grant 持久化防重启失效。**属契约/架构分叉，须 [V] + s0601。**

### E. "仍在输出但语义卡死"

| 选项 | 描述 | 风险 | 评价 |
|---|---|---|---|
| E1 不判（现状） | 只靠 7200s 绝对墙 | 2h 才兜底 | 保底 |
| **E2 f34 opt-in 语义启发式** | 独立可判信号（重复/无进展），默认关 | 误杀风险、需样本 | **推荐（先修映射，再 opt-in）** |
| E3 桥侧判 | 桥加语义停流 | 耦合桥、桥是备源 | 不推荐 |
| E4 prokaryon V1 扩展 | 核内加"无意义输出"判定 | 改核、难定义 | 不推荐 |

**推荐 E2**：**先**做 E 的活动映射（WP-B/E：prokaryon delta/tool 计活动、心跳不计），消除"假 stall/假活"；**再**把"语义卡死"作为默认关的 opt-in 独立信号，判/不判由人类定（→ 待裁决 #4）。结论：桥 SSE 心跳豁免**无需改**（心跳本就是注释帧，不会误刷新；真正缺的是事件类型映射）；prokaryon 900s V1 **不足以**覆盖语义卡死（持续输出即刷新 progress）。

---

## 5. 测试计划（F 端到端验收）

### 5.0 共同前置
- 领用独立 offset（避开 1–10 与近期槽，`full` 档），登记 `test_reports/instances/OFFSET_REGISTRY.md`；`avail≥6144MB`、串行起栈；只连本实例 `runtime_ports_dev-N.json`；**不碰 23333 / baseline 9333 / 共享 23336/8770**。
- 一切正式执行经 `test_entry_adapter.py`；`--mdlt-gate hard` + 新 manifest；证据 run-scoped 唯一；时间墙代码级（单案≤120s、整轮≤300s）。

### 5.1 通道 A（过饱和机测）
- 装置：复用 `test_f34_hang_guard_logic/integration`、`test_f34_eureka_guard`、`test_f34_session_mapping`、`test_f34_subagent_limits_timeouts` + 新增 prokaryon-shaped fake 用例（WP-B）+ JobObject 单测（WP-C）。
- 判据：全绿 + 每新增/改判据红先证（RED=AssertionError，GREEN=通过，两跑成立）。

### 5.2 通道 B（MDLT）
- 新增 recipe `f34_hang_guard_live` v1.0.0 + manifest（P0–P3）：
  - P0：实例归属 / 端口三源对账 / agent API / eureka 状态 / provider-model(`deepseek-flash`) 绑定 / 资源门。
  - P1：桥注入 600s 静默命令 + hangWindow 短窗（或真实 UI 注入）。
  - P2：核 sqlite bash part `interrupted` / terminal `cause=arbitrated` / `cancelReason.source=arbiter` / 父与根 delta=0 / DOM 终态 / heartbeat 新鲜。
  - P3：证据落盘 / 精确清理 / 残差。
- 判据：脚本自写四值；禁止 `needle>0` 或 rc 当结论。

### 5.3 红队（三臂）
| 臂 | 装置 | 判据 |
|---|---|---|
| 永久挂起 | 复跑 `redteam_20261104/phaseB`（改造过适配器） | terminate + 根恢复 |
| 持续输出但语义卡死 | 新增：受控 provider 持续发 delta 永不完成 | 按 E 口径判（不判=UNDECIDABLE/FAIL 需先裁；判=必须终止） |
| 审批通过/否决 | 走 D 通道 approve / deny | approve 后正常继续、deny 后按预期终态；awaiting 期间零 terminate |

### 5.4 10min 命令 + 进程树
- 装置：修复/内联 CASE0 的 `p2_common` 依赖；新增 probe 注入前写 `pids.json`（root/child/grandchild），结束后核对 PID 消失 + `orphans.json` + `kill_method`。
- 判据：会话 abort 仅是**必要**条件；**进程树清零需独立证据**（PID 消失 + 无 orphan + 句柄/端口释放），否则只能 `UNDECIDABLE`（现 D-U3）。
- 窗口：默认 15min 的验收须单独一次人类授权（超 120s/300s 须 `--human-approved`）；短窗仅证机制。

### 5.5 审批（WP-D）
- approve 臂 / deny 臂见 §5.3；另测：无 grant clamp、env 旁路被拦、重启后 grant 仍生效、狂奔档行为。

### 5.6 守卫崩溃重启
- 装置：起 f34 standalone `--watch --watch-max-restarts N` → 精确 kill guard PID → 观察重启事件 + heartbeat 恢复；适配器包裹。
- 判据：重启后 heartbeat 新鲜、不 blind 假绿；预算耗尽 `watch_exhausted` 且 exit 1；核/桥不受影响。

---

## 6. 风险与回退（含 V=0 无 git 快照策略）

| # | 风险 | 缓解 / 回退 |
|---|---|---|
| R1 | D7 若用"直接塞 f34"而行，产生假活/大量 undecidable | 先做 WP-B 适配并红先证，再接线；D7 走 A3 方案 |
| R2 | f34 做成 start_dev 子进程 → shared 反向孤儿/多实例破坏单例 | A3 ensure-only + 跨进程锁；shared 永不随栈停 |
| R3 | full 隔离路径串台（监控到别实例） | 补 `instance_guard_env` f34 键 + 显式 `--agents-db/--scope` |
| R4 | 破墙自填绕过（hangWindow/env/timeout） | D1 grant 分离 + env 只作默认 + 红队自填样本 |
| R5 | 狂奔档自动批准含 contract，破墙或被预授权 | 显式定义破墙是否豁免于预授权 |
| R6 | 进程树只是 session abort（假闭合） | WP-C JobObject + 独立 PID 证据；无证据判 UNDECIDABLE |
| R7 | 语义卡死误杀 | E2 默认关 + 独立信号 + 人类口径 |
| R8 | 适配器证据目录复用被 BLOCKED | run-scoped 唯一；调试 `--allow-existing-evidence-dir` 不当正式证据 |
| R9 | 红队改全局 provider/credential | 改前快照 + SHA256 前后一致 + 恢复 |
| R10 | 触碰人类 Cherry 23333 | scope 红线：23333/baseline 9333 永不纳入；只连本实例 |

**V=0 无 git 快照策略**：工作区可能无 git → 每个 WP 动代码前，把目标文件 + 相关契约复制到 `test_reports/f34_product_wiring/snapshots/<YYYYMMDD_HHMMSS>/`，生成 `SHA256SUMS` 与 `FILES.txt`；改后复算比对；回退=按快照覆盖（脚本化，避免手抄）。契约类（public/）额外走 s0601 与人类授权。

---

## 7. 待人类裁决清单（选择题，5 条）

> 能自主定的（进程树用 JobObject、适配层放 f34 侧、测试入口/隔离方式）不在此列，已写入 WP 设计。

1. **守卫宿主接线路径**：`A3 独立 launcher + ensure-only（推荐）` / `A1 start_dev 子进程` / `A2 扩 kernel_guardian` / `A4 新统一 guardian` —— 选哪个？
2. **破墙授权机制**：`D1 governance_submit exemption + grant ledger（推荐，需 s0601）` / `D3 advisory→Homura grant 锚点` / `D4 仅 hangWindow clamp（不做审批）` / `暂不做` —— 选哪个？
3. **授权粒度与生效面**：粒度 `单次` / `会话` / `命令摘要指纹`（可多选）；生效面 `产品 builtin bash 300s` / `核 shell timeout` / `两者` —— 怎么定？
4. **语义卡死口径**：`E1 不判（仅 7200s 兜底）` / `E2 默认关的 opt-in 语义信号` / `E3 桥侧判` —— 判不判、怎么判？
5. **共享单例与红线**：确认 shared 模式 f34 为全局单例且不随 start_dev 退出；确认 23333（人类 Cherry）与 baseline 9333 永不纳入自动监控 scope —— 确认 / 修正？

---

## 8. 证据索引 + 四叶 task_id 台账

### 8.1 四叶台账（rules-7-a）

| 叶 | 负责 | task_id | 状态 |
|---|---|---|---|
| K 核面 | prokaryon API/SSE/lease/terminate/bash-timeout | `ses_dc952e512ffe84axKFkFbDdv4g` | 已完成 |
| S 启动面 | start_dev/guardian/launcher/pidfile/health/restart | `ses_dc952c1d0ffeD3Ax3vYerhRMLB` | 已完成 |
| G 治理面 | governance_submit/permission/档位/破墙候选 | `ses_dc952a205ffePaL9gcSoI4mpun` | 已完成 |
| T 测试面 | adapter/mdlt-machinery/f34 证据/隔离/进程树 | `ses_dc9527d10ffepvfjeDQ4Sud8Rv` | 已完成 |
| 中层 | 冻结基线/交叉校验/收口 | —（本会话） | 进行中→本文件即收口件 |

### 8.2 关键证据文件索引

| 类别 | 路径 |
|---|---|
| 前序审计 | `test_reports/f34_audit_20261202/F34_ANTI_STALL_AUDIT.md` |
| 引擎机制表 | `test_reports/f34/mechanism_table.md`、`test_reports/f34/closeout_package.md` |
| 600s 样本 | `test_reports/f34/w1/clean_20261103/CASE0/result_clean.json`（`launch_dev26.py`/`run_live.py`/`SUMMARY.md`） |
| 红队样本 | `test_reports/f34/w1/redteam_20261104/phaseB/{SUMMARY.md,ATTACK_DESIGN.md,result.json}` |
| f34e live | `test_reports/f34/f34e/{REPORT.md,live/REPORT.md,b6_live/REPORT.md}` |
| 适配器 PASS 样本 | `test_reports/f34/s_b6_live/t1_run3/f40/summary.json` |
| 终止投影 FAIL 历史 | `test_reports/f34/r14_5/` |
| 核守护 live kill→recover | `test_reports/f24/close_gap/cg_c3/*` |
| 启动/隔离前序 | `test_reports/dev_chain_audit/{G1_report,leaf1_start_dev,leaf2_bridge,leaf3_lease_guardian}.md` |
| 默认核启动装置 | `test_reports/startup_prokaryon_default/**`（**存在**，见 §1.5 #44） |
| 适配器 / MDLT | `test_reports/_harness/test_entry_adapter.py`；`.opencode/skills/mdlt-machinery/{references/runbook.md,references/recipes.yaml,scripts/mdlt_runner.py}` |
| 隔离登记 | `test_reports/instances/OFFSET_REGISTRY.md` |

### 8.3 待补证据（P3 前必须产出）
- f34 recipe + manifest（现 0 份）
- prokaryon-shaped fake RED/GREEN 记录（WP-B 红先证）
- JobObject 进程树 PID 证据（WP-C live）
- exemption grant approve/deny live（WP-D）
- 语义卡死口径样本（若 E2）
- guard kill→watch restart live（WP-A）
- 默认 15min 窗口人类授权复跑（如采纳）

---

## 附. 残差与当前不可判定项

1. **[不可判定]** prokaryon 侧 `session.status`/`part.reasoning.*` 与 `public/schema/prokaryon/event_envelope.schema.json` enum 漂移（schema 未列但实际落账）——是否需 s0601 或确认 enum 非强制。
2. **[不可判定]** `start_dev` 自起（非 adopt）时 lease 缺 `kind/state` 的风险窗口（#12/#17 的时序）。
3. **[不可判定]** f34e 是否曾在 prokaryon 23336 跑过：现存 heartbeat `kernelBaseUrl=4096`、pid 已死（2026-11-09），倾向否定。
4. **[不可判定]** 共享模式下 f34 `scope_directory=WORKSPACE_ROOT` 对多实例共用 23336 的归属是否足够。
5. **[不可判定]** `always` saved rules 项目级持久 + 同会话级联放行的越权半径（D2 已否决，仅记录）。
6. **[不可判定]** f34_e agents.db auto-discovery 在多实例下可能映射歧义，需显式 `--agents-db`。
7. **[已纠正]** T 叶 #20「startup_prokaryon_default 不存在」错误，实际存在。

---

*本文件为只读设计勘察草案，不含产品代码改动；所有待裁决项须主线程呈人类 [V]。规划组不宣称闭合。*
