# f36 · W7 收口 + GN-004 T3 交付前审查 · 材料包

> **执行叶**：R9 T0 / DOC 叶（`general`，只读 + 本文件单点写入）。
> **写入范围**：仅 `test_reports/f27/r9/doc/**`；未改 f36 四锚、产品代码、`public/**`、其它锚点；未启停 dev/核/桥；未构建。
> **取证方式**：只读阅读锚点原文 + `Test-Path` / `Get-ChildItem` 复核证据落点 + 读取关键 JSON 字段；未运行任何测试、未重跑证据。
> **本包性质**：**T3 输入材料与缺口清单**。**不闭合 f36；不替代 GN-004 T3；不替代人类批准 C-f36-1；不替代任何 A/B 证据。**
> **基准时点**：以仓内现存锚点原文为准（f36 四锚 v7 + `tasks.md` §十四 2026-10-24 append-only 段 + `checklist.md` §十/§十一）。

---

## 〇、结论摘要（先给三值）

| 对象 | 三值 | 一句依据 |
|---|---|---|
| f36 支线整体 | **未闭合** | `spec.md:7`「W6 集成 / W7 收口未完成，f36 未闭合」；`tasks.md:319`「f36 未闭合」 |
| W6 集成 | **未闭合** | `tasks.md:315` live 端到端 = **当前不可判定**；`test_reports/f36/w6_w7/G6_REPORT.md:40` 同口径 |
| W7 收口 | **未闭合** | `tasks.md:313` 仅「W7 材料」；`G6_REPORT.md:102`「W7 收口未做（未改 `.trae/specs` / `current-note` / `README`）」 |
| GN-004 T3（交付前审查） | **未开始** | `note.md:146`「审查 T3 … 未开始」；`tasks.md:47`「审查 T3 待做」；`checklist.md:110` |
| 人类最终批准（f36 闭合） | **未发生** | 仅见「批准 C-f36-1（设计方案）」（`tasks.md:228-233`），**不是**支线闭合批准 |
| W1-β 列车 | **未闭合** | `current-note.md:70`「f36 W6/W7 未闭合」；`current-note.md:156/158`「W1-β 未闭合」 |

> **一句话**：f36 的实现与大量双通道证据已在，但 **W6 live 端到端未验证、W7 锚点收口未做、T3 未审、B-04 缺产物、A-21 动态缺证、若干窗口记录缺失**——这些都不是「补一句说明」可关闭的。

---

## 一、现状三值：W1–W8 逐项

### 1.1 判定口径

- 「已闭合」= 该 WP 的承载判据有闭环证据 **且** 锚点已宣告闭合 **且** 未经 T3 否决。
- 「未闭合」= 有产出/有证据，但闭合链不完整（缺判据证据、缺锚点回写、缺审查）。
- 「当前不可判定」= 观测动作未发生或器械自检不成立，**不得**报红/绿（`checklist.md:133-137`）。
- **本叶不作闭合宣告**；下表是现状判读，不是裁定。

### 1.2 逐 WP 表

| WP | 三值 | 现有事实 | 关键证据 / 原文 | 阻断点 |
|---|---|---|---|---|
| **W1 设计与审查** | **未闭合** | B0 设计 v7 + 四锚 v7 已产出；T1/T2 两次阻断已修正；D15 并入复审（非 T3）= 警示放行 | `spec.md:8-9`；`tasks.md:25,44-46`；`note.md:137-146` | **T3 未做**（`note.md:146`）；且 T3 状态在锚点间**自相矛盾**（见 §1.3-A） |
| **W2 看护本体** | **未闭合** | guard + lease 唯一写方 + 出生证 + 锁 + 42 次 + 收养 + 二核检测已实现；单测/缺口补测 51 passed；真实双进程锁有证据 | `tasks.md:242`（W2 pytest 32 passed）；`tasks.md:260`（51 passed）；`test_reports/f36/c2_dual/c2_dual.json`；`test_reports/f36/w5a/REPORT.md` | 无单一 C-f36-2 证据包；`CP-f36-2` 仍写「未开始」（`checklist.md:111`）；A-03 真实双进程侧虽有 `c2_dual`，但 CP 未回写 |
| **W3 启动链改造** | **未闭合** | attach-only + config reload + start_dev 不注入 per-instance config 已实现；TS/Py 测试通过 | `tasks.md:244`；`test_reports/f36/w3/REPORT.md`；`test_reports/f36/w3/vitest_w3_target.log`；`test_reports/f36/w3/pytest_w3.log` | 承载 C-f36-3 的 **B-04 产物缺失**（`checklist.md:240` 明示「不得称 GREEN」） |
| **W4 运行时契约** | **未闭合** | `public/schema/kernel/kernel_sidecar.schema.json` 1.0.0 已由 Geass 落定（2759B / md5 `e691af0ae0ec6b5e83ed824e7f9be343`） | `tasks.md:245`；`public/schema/kernel/kernel_sidecar.schema.json`（`Test-Path` = True） | **CHANGELOG 登记未执行**（`tasks.md:247,276`：contract 执行器强制 JSON 校验，`.md` 登记待专用流程）→ 契约可追溯链未闭合 |
| **W5 双通道** | **未闭合** | 通道 A：22 项中 16 已覆盖 / 4 部分 / A-21 缺口 / A-12 特殊；通道 B：多数案有 GREEN，B-04 缺 | `test_reports/f36/w5a/gap_matrix.md:12-18`；`checklist.md:230-240`；`tasks.md:293-301` | **A-21 静态+动态均未执行**（`gap_matrix.md:16,52`）；**B-04 缺产物**；B 组逐案红先证不全（见 §2.2-④） |
| **W6 集成兼容** | **未闭合** | 消费面静态/单测复核通过；本批修 2 处缺口（预览口校验、投影 `source`）+ `STARTUP.md` 文档 | `tasks.md:311-315`；`G6_REPORT.md:25-40`；`test_reports/f36/w6_w7/static_scan_w6.txt`；`w6_w7/vitest_target.log`（7 files / 58 passed） | **live 端到端未验证**（`tasks.md:315`：未重启共享面、未 attach、未 lease 切换）= **当前不可判定** |
| **W7 收口** | **未闭合** | 变更档 + 改前快照 + 授权登记 + D15 消费方改动清单 + 回滚点已就绪 | `tasks.md:313`；`G6_REPORT.md:42-48`；`.trae/documents/20261024_模块0_f36_W6W7集成收口.md` | **锚点未回写**（`G6_REPORT.md:102`；`tasks.md:318`：GN-004 T3 收口 + 锚点回写（主线程）未完成）；C-f36-4 未满足 |
| **W8 D15 端口消费面** | **未闭合** | `start_dev` 单源 / `portSpectrum` lease 优先 / `port_spectrum.json` canonical-first / manager 动态 lease / 桥+U0 消费方均已落地；静态判据 0 命中；目标 vitest 28 passed | `tasks.md:243`；`test_reports/f36/w8/REPORT.md`；`w8/static_scan_start_dev.txt`（改前 1 / 改后 0）；`w6_w7/static_scan_w6.txt` | W8 自报「2 条 lease 缺失用例非 hermetic」（`G6_REPORT.md:64-70`）；W8 作为 WP 未宣告闭合，且其判据 C-f36-6~9 仍受 §二 缺口约束 |

### 1.3 锚点口径冲突（T3 必读，本叶不擅自调和）

> 下列冲突均为**原文可查**，直接影响 T3 的「过程是否自洽」判定；本叶只登记，不代裁。

**A. T3 是否已发生：同一文件内两说**

- `tasks.md:26`（§〇 批次总览 B1 行）：「**已完成（2026-10-20）**：GN-004 T3=警示放行 + O-1~O-14 已清；人类批准 C-f36-1」。
- `tasks.md:47`（§一 台账 B1 行）：「**未开始**（裁定已回执，审查 T3 待做）」。
- `note.md:146`：「审查 T3 … **未开始**」；`note.md:74`：「**GN-004 审查 T3 未做**」。
- `checklist.md:110`：CP-f36-1「**未开始**（审查 T3 未做）」。
- **判读**：四份锚点中三份（`tasks.md:47`/`note.md`/`checklist.md`）一致指向「T3 未做」；`tasks.md:26` 的「T3=警示放行」与 O-10 的轮次命名更正（`checklist.md:147`：**D15 并入复审（非 T3）**）直接冲突。**当前不可判定 T3 是否曾以其它轮次名义发生**——需主线程裁定后统一，不由本包定性。

**B. 实现进度：`note.md` §② 未随 W5b 后证据回写**

- `note.md:39`：「实现（B2）：`未开始`」；`note.md:40`：「双通道（B3）：`未开始`」。
- 与 `tasks.md:242-248`（W2/W8/W3/W4 已完成）、`tasks.md:253-301`（§十一/§十二 执行结果）**冲突**。
- **判读**：`note.md` 主体停留于 B0 批；其文末 §「W5b 收口」（`note.md:228-234`）已追记，但 §② 三段交接未回写 → **交接锚点自身不自洽**（rules-5 §二要求）。

**C. C-f36-1 状态：§十 与 §十一 两说**

- `checklist.md:202`（§十）：「GREEN 侧成立 / RED 未采 → 未闭合（B2-0 缺失）」。
- `checklist.md:234`（§十一）：「**C-f36-1 GREEN 双侧**」。
- **判读**：§十一 为后续批次（W5b，人类 C-1 裁决后重建旧路径 RED），应覆盖 §十；但 §十未标失效，T3 需显式核销「以 §十一 为准」。

**D. CP 表未回写**

- `checklist.md:119` 已自述：「本节为旧启动计划表，未按 §十一 证据逐行回写；§十一 的 `C-f36-* = GREEN` **不等于 CP 已闭合**」。
- CP-f36-2/2b/3/4/5/final 仍为「未开始」（`checklist.md:111-117`）。
- **判读**：CP 表与 §十一 证据表并存但未对账，T3 会按「锚点不一致」处理。

**E. 已确认裁定 vs 待批准**

- 已确认：D1/D4/D5/D8/D9/**D15** + cherry 三文件授权（`tasks.md:210-220`；`B0_design.md:926-933`）。
- 已批准：**C-f36-1 = f36 设计方案**（`tasks.md:228-233`；`note.md:195-200`）。
- 仍待：**T3** 与 **f36 闭合的人类最终批准**（`tasks.md:223`；`B0_design.md:933`）。
- **判读**：「C-f36-1 批准」**不等于**「C-f36-1 判据闭合」；后者是 spec 的闭合判据（`spec.md:28`），不可混同。

---

## 二、C-f36-1~10 证据矩阵

> 列口径：**现有证据**只列实际存在的路径（`Test-Path` 复核）；**缺口**只写可复核事实，不写推测；**所需证据类**按 `AGENTS §4.13` 通道 A（机械化）/ 通道 B（MDLT/真机）；**窗口**指是否触碰「停/杀/占用共享核 4096」（`spec.md:61`、`checklist.md:127`）。

### 2.1 矩阵总表

| 判据 | 现有证据（实证路径） | 缺口（可复核） | 尚需 | 共享核/桥窗口 |
|---|---|---|---|---|
| **C-f36-1** 停实例核/桥存活 | `test_reports/f36/pre/A-12_red.json`、`pre/B-02_red.json`、`pre/B-03_red.json`、`pre/instrumentation_selfcheck.json`、`pre/window.md`；`test_reports/f36/b01_b02_b03_instances.json`；`test_reports/f36/b03_green.json`；`tasks.md:232-234,293` | checklist §六 要求的 `A-12_red_green.txt` **不存在**（`Test-Path` False）；`checklist.md:202`（§十）仍写「RED 未采」未标失效；`pre/window.md:5` 明言本轮窗口「不触碰共享核 4096」，**核/桥 owner 不变**依赖该窗口的旁证，非本轮窗口内直接观测 | **A**（补/归并 GREEN artifact + 索引）＋ **B**（若复跑） | **是**（RED 语义 = 杀共享核；复跑必须重新取得窗口） |
| **C-f36-2** guard/lease/freshness/D5 | `w2/REPORT.md`、`w2/pytest_verbose.log`（32 passed）、`w2/red_first.json`；`w5a/REPORT.md`、`w5a/pytest_full.log`（48 passed）、`w5a/red_first.json`；`c2_dual/c2_dual.json`；`c3c/*`；`test_reports/kernel_standalone_guard.json`；`test_reports/kernel_standalone_events.log`；`modules/模块0_核适配层/test_u0_kernel_guardian.py`、`test_f36_w5a_gaps.py` | 无单一「C-f36-2 证据包」；**D5 42 次仅 fake clock**（`gap_matrix.md:51`），无真机长跑；`CP-f36-2` 仍「未开始」（`checklist.md:111`）；guard events 未做序列提取摘要 | **A**（多数已有；补事件序列摘要与 CP 对账） | **否**（fake clock）；**是**（若改真机 42 次） |
| **C-f36-3** 启动链/单源/F4 | `b05_kernel_respawn.json`（桥 `kernelChannel=up`）、`b07_config_reload.json`；`b01_b02_b03_instances.json`（B-01）；`w3/REPORT.md`、`w3/vitest_w3_target.log`（A-07/A-08）、`w3/test_w3_attach_only.py`；`w5a/static_scan_a10e.txt`、`w8/static_scan_start_dev.txt`、`w6_w7/static_scan_w6.txt`；`w5a/gap_matrix.md:36-41`（A-10a~f） | **B-04 产物缺失**（`Test-Path test_reports/f36/b04_attach_B.json` = False；`checklist.md:240` 明示不得称 GREEN）；live 端到端 W6 `当前不可判定`（`tasks.md:315`） | **B**（B-04 + live attach）＋ **A**（A-10b/c 归并） | **B-05 是**；B-04 不杀核，但需共享核在跑 |
| **C-f36-4** 锚点登记 + 入列 | 四锚 v7（`spec/topology/tasks/checklist/note`）；`.trae/documents/20261024_模块0_f36_W6W7集成收口.md`；`tasks.md:305-319`；`current-note.md:70` | **W7 锚点回写未做**（`G6_REPORT.md:102`、`tasks.md:318`）；C-f36-4 无「四锚 diff + current-note 登记行」的收口记录；§1.3 五处不自洽未清 | **锚点登记（非 A/B）** | **否** |
| **C-f36-5** 无回归/会话/资源/无窗 | `b05_kernel_respawn.json`（桥恢复）；`b07_config_reload.json`；`b08_2min_resource.json`（`no_probe_windows=true`、guard RSS 30.1MB、avail≥12.6GB、核/桥 owner 稳定、125s）；`b09_mdlt_session.json`（核会话 `ses_ea3fa51b1ffeqAxhJ1dZ0aVtgZ` + cherry 登记 + assistant 响应）；`w5a` A-14；`test_u0_kernel_guardian.py:844`（A-13 旗标） | **B-09 的 K2C 仅 `target-session`**（`b09_mdlt_session.json` 字段 `k2cScope:"target-session"`、`k2cNote:"全局 K2C 未在本案计算"`），**不等于 checklist 要求的全局 K2C=0**（`checklist.md:94`）；A-13 真实窗口枚举仅由 B-08 承载，无独立 A-13 artifact | **A**（A-13 归并）＋ **B**（B-09 全局 K2C 复算） | **B-05 是**；B-09 否 |
| **C-f36-6** canonical 优先 | `b10_b12_full/b10_b12_full.json`：`preconditions.lease.actualPort=4096`、`fallback.used=false`；`final.lease.actualPort=4096`、`owners4096` 唯一、`owners4097=[]`；`test_u0_kernel_guardian.py:360`（A-15）、`test_f36_w5a_gaps.py:525`（A-15） | 无 checklist §六 指定 artifact `a/A-15_canonical_priority.txt`（`Test-Path` False）；canonical 空闲分支仅由 `restore` 步承载（前序 `dummy` 占 4096）；`pre/window.md` **无** A-15 窗口记录 | **A**（artifact 归并）＋ **B**（已有，窗口记录需补） | **是**（起核占 4096；`checklist.md:127` 已列） |
| **C-f36-7** 非核占用升序回退 | `b10_b12_full.json`：`dummy`（python http.server pid 25980 占 4096）→ `fallback.lease.actualPort=4097`、`fallback.used=true`、`reason="canonical_occupied_by_non_kernel"`、`rangeOwners` 4096–4115 全枚举、`owners4098=[]`、`opencode` 仅 1 个；`test_u0_kernel_guardian.py:388,414,434`、`test_f36_w5a_gaps.py:548,571`（A-16） | 无 `a/A-16_fallback.txt`；**4098 回退分支未实测**（4097 空闲，按 O-6 应 4097，合法但未覆盖「4097 亦被占 → 4098」）；`pre/window.md` 无 A-16 窗口记录 | **A**（artifact）＋ **B**（4098 分支可选） | **是**（外部进程占 4096） |
| **C-f36-8** 陈旧租约回收/收养 | `c3c/REPORT.md`、`c3c/red_first.json`、`c3c/instrumentation_selfcheck.json`、`c3c/pytest.log`（阈值 3：1/2 fail_loud、第 3 reclaim、恢复清零）；`b10_b12_full.json`：`guard_killed`（guard 31848 死、lease 删、kernel 32720 活于 4097）→ `adopt`（新 `leaseId`、`adopted=true`、`actualPort=4097`、guard 2108、kernel pid 不变）；`test_u0_kernel_guardian.py:453,470`、`test_f36_w5a_gaps.py:599,621`（A-17/A-22） | **真机「ours_unhealthy」分支未复现**（`checklist.md:207`）；无 `a/A-17_stale_lease.txt`；`checklist.md:178` 的 D15 归位行为（回退后 4096 释放 → 下次启动归位）已在 `restore` 步出现（4096），但无独立判定记录 | **A**（artifact）＋ **B**（真机 unhealthy 分支） | **是**（杀 guard + 删 lease + 占 4096） |
| **C-f36-9** 篡改投影仍按 lease 连通 | `b11_strict/b11_strict.json`：偏移 41 自己的投影 4096→4097（`tamper`）→ 重启实例 → 回到 4096；`kernelUnchanged=true`、`bridgeUnchanged=true`、owner pid 24756/14816 前后不变；`b11_projection_tamper.json`：`start_dev.resolve_live_shared_kernel_port()` 返回 `(4096,"lease")` | 无 `a/A-18_projection_tamper.txt`；**`kernel=null` 分支未落证**（`checklist.md:96` 要求 4097/null 两态，现证仅 4097）；`b11_strict` 的「重启后回 4096」是**自愈**，与「仍按 lease 连回退口」语义不同（后者需核在 4097） | **A**（null 分支 + artifact） | **否**（未杀核/桥；仅重启实例） |
| **C-f36-10** 单核单 guard/二核检测 | `b10_b12_full.json`（`adopt` 后 `owners4098=[]`、`opencode` 计数 1、lease 不变、不 spawn）；`c2_dual/c2_dual.json`（持锁期第二进程 false、释放后 true）；`test_u0_kernel_guardian.py:268,314,495,508,524,612`（A-19 a/b/c/d）、`test_f36_w5a_gaps.py:353`（A-19d ≤2 周期）、`test_f36_w5a_gaps.py:877`（A-04） | **A-19d 真机延迟未测**（仅 fake 单周期，`gap_matrix.md:50`）；`undecidable` fail-closed 仅 fake；无 `a/A-19_single_guard.txt` | **B**（真机第二核 ≤120s 检出）＋ **A**（artifact） | **是**（在 4097 起第二核 / 占 4096） |

### 2.2 证据落点与 checklist §六 的系统性偏差（实证）

1. **通道 A/B 逐案 artifact 目录不存在**：`checklist.md:159-165` 要求 `test_reports/f36/a/*` 与 `test_reports/f36/b/*`。`Test-Path test_reports/f36/a` / `test_reports/f36/b` **均为 False**；实际证据散落在 `w2/`、`w3/`、`w8/`、`w5a/`、`c2_dual/`、`c3c/`、`b10_b12_full/`、`b11_strict/`、根级 `b0*.json`。**不是无证据，而是证据索引与判据表的映射未建立**——T3 无法按 checklist 逐行点名。
2. **B-04 产物缺失**：`checklist.md:240` 已明示「**B-04 产物缺失，不得称 GREEN**（补齐或改判后再闭合）」；`Test-Path test_reports/f36/b04_attach_B.json` = False。
3. **A-21 静态与动态均未执行**：`gap_matrix.md:16,52` 标「缺口」；`checklist.md:146` 明确「静态 = 弱证据，动态 = 承重证据；缺动态证据不得判绿」。
4. **B 组逐案红先证不全**：`checklist.md:131` 要求 B-01~B-12 每案 RED+GREEN 两跑落盘（例外仅 B-02/B-03 引用 B2-0）。仓库中可点到名的 B 组红先证仅有 `b06_blind_signal.json`；其余 B 案未见独立 red-first 文件（`b01_b02_b03_instances.json` 是 GREEN 侧证据）。**当前不可判定是否曾执行**，但**落盘缺失是事实**。
5. **协同窗口记录不完整**：`pre/window.md` 仅记录 **B2-0（2026-10-21T18:43:02+08:00）**，且明确「**不触碰共享核 4096 / 桥 8770 / guard**」（`pre/window.md:5`）。而 `b10_b12_full.json` 的时间线为 **18:55:45 起**，其中 `dummy` 步由 python http.server **占用 4096**、并杀 guard 2108/31848 后收养。**O-4 要求 A-15/A-16/A-22/B-10/B-12 纳入窗口并统一落 `pre/window.md`（`checklist.md:127`；W-8 命名），现存记录未覆盖该批**。是否另有他处通告：**当前不可判定**（本叶只读范围未见）。
6. **B-09 的 K2C 口径缩窄**：JSON 自述 `k2cScope:"target-session"`、`k2cNote:"…全局 K2C 未在本案计算（口径局限）"`；`checklist.md:94` 要求「cherry 登记簿 ↔ 核侧 **K2C=0**」，未限定 target-session。
7. **`test_u0_http_bridge.py` 超时**：单次 >290s 被停，无完整日志（`G6_REPORT.md:62,98`），按 R-04 判「**当前不可判定**」，不得判产品红。
8. **W8 两条用例非 hermetic**：`test_reports/f36/w8/test_w8_lease_ports.py` 的两条「lease 缺失」用例读默认落点，在本机活 lease 存在时产生**器械假红**（`G6_REPORT.md:64-70`）。已用 hermetic 补测 `w6_w7/test_w6_integration.py`（8 passed）复算同一语义，但**原用例未修**。

### 2.3 通道与窗口依赖汇总

| 维度 | 现状 | 结论 |
|---|---|---|
| 通道 A（受控机械化） | A-01~A-22 中 16 覆盖 / 4 部分 / A-21 缺口 / A-12 特殊（`gap_matrix.md:12-18`） | **不完整**；缺口集中在真机承重面（A-03 双进程已有 `c2_dual`、A-13 枚举、A-17 真机、A-18 端到端、A-21 动态） |
| 通道 B（MDLT/真机） | B-01/B-02/B-03/B-05/B-06/B-07/B-08/B-09/B-10/B-11/B-12 有证据；B-04 缺 | **不完整**；且 B 组逐案红先证落盘不足 |
| 共享核/桥窗口 | B2-0 有窗口记录；W5b 占用 4096/杀 guard 批**无对应窗口记录** | **记录缺口**；复跑一律需新窗口 + `cross-branch-coordination` 通告 + ack |

---

## 三、GN-004 T3 输入清单

> T3 = **本次交付前审查**（`checklist.md:110,147`；`note.md:146`）；不是 D15 并入复审（后者已 `警示放行`，`tasks.md:45`）。

### 3.1 四锚（完整独立读取，不得只给节选）

| # | 锚 | 路径 | 版本/批号 | 必读理由 |
|---|---|---|---|---|
| 1 | 定形面 | `.trae/specs/f36-kernel-independence/spec.md` | v7 | C-f36-1~10、W1-β 覆盖块、写面/排期、窗口判据 |
| 2 | 结构面 | `.trae/specs/f36-kernel-independence/topology.md` | v7 | W1~W8 定义、写面冲突 X-1~X-8、独立集/调度 |
| 3 | 执行面 | `.trae/specs/f36-kernel-independence/tasks.md` | v7 + §十~§十四 append-only | 批次/台账/task_id、W2~W8 执行结果、未闭合/偏差 |
| 4 | 证据面 | `.trae/specs/f36-kernel-independence/checklist.md` | v7 + §十/§十一 | 判据↔WP 双向映射、A/B 矩阵、红先证/器械自检、CP 表（含「未回写」自述） |
| 交接 | note | `.trae/specs/f36-kernel-independence/note.md` | v7 + 文末追加 | 三段交接/七字段/审查记录/裁定回执；**注意 §② 未回写（§1.3-B）** |

### 3.2 设计件与端口方案

| 项 | 路径 | 用途 |
|---|---|---|
| B0 设计 | `.trae/specs/f36-kernel-independence/ledger/B0_design.md`（934 行） | 现状事实/根因链/架构/生命周期/D1~D15/**§4.9 谓词操作化与三态矩阵**/**§9.4 OB-1/2/3**/§十 决策/§十一 映射/§十四 已判定与不可判定/§十五 裁定回执 |
| 端口方案（已确认） | `.trae/specs/f36-kernel-independence/ledger/D15_canonical_lease_ports.md` | D15 正本：canonical 4096 优先 + lease 唯一权威 + 4096→4115 升序首个空闲回退 + 消费方不扫描；§2.4 消费方顺序、§2.7 W8 最终接口 |
| 契约草案 | `.trae/specs/f36-kernel-independence/ledger/draft_kernel_sidecar.schema.json` | W4 公共契约草案（2759B） |
| 已落契约 | `public/schema/kernel/kernel_sidecar.schema.json` | 1.0.0（Geass `ses_ea6ea5cc6ffeKtIylJpEttfKFA`；`tasks.md:245`）；**CHANGELOG 未登记**（§1.2-W4） |

### 3.3 证据索引（T3 按此点名，勿凭目录名猜）

| 批次/主题 | 目录 | 必看文件 | 证明什么 |
|---|---|---|---|
| B0 只读勘察 | `test_reports/f36/b0/` | `readonly_survey.md`、`d15_merge_selfcheck.md`、`v7_selfcheck.md`、`live_state_20261020.txt` | E-01~E-51；v6/v7 自检（**非审查结论**）；旧口径运行时采样 |
| B2-0 RED | `test_reports/f36/pre/` | `A-12_red.json`、`B-02_red.json`、`B-03_red.json`、`instrumentation_selfcheck.json`、`window.md`、`run_b2_0_red.py` | 旧路径「停树 → 核死」（kernel parent=electron 26096；803ms 内死）；窗口记录（**仅 B2-0**） |
| W2 guard 本体 | `test_reports/f36/w2/` | `REPORT.md`、`pytest_verbose.log`（32 passed）、`red_first.json/log`、`instrumentation_selfcheck.json` | lease 唯一写方/收养/42 次/谓词；红先证 43 条 `AssertionError` |
| W8 端口单源 | `test_reports/f36/w8/` | `REPORT.md`、`static_scan_start_dev.txt`（改前 1 / 改后 0）、`red_first.json`、`vitest_w8_two_files.log`（28 passed）、`pytest_w8.log`（17 passed） | A-10e/A-10a~f；消费方不扫描 |
| W3 attach-only | `test_reports/f36/w3/` | `REPORT.md`、`vitest_w3_target.log`（31 passed）、`pytest_w3.log`（17 passed）、`pre_change_*`、`diff_*.patch`、`static_scan_w3.txt` | A-07/A-08/A-09；改前快照 |
| W5a 通道 A 补测 | `test_reports/f36/w5a/` | `REPORT.md`、`gap_matrix.md`、`pytest_full.log`（48 passed）、`red_first.json`、`static_scan_a10e.txt`、`probe_a17_unhealthy_ours.json` | A-01~A-22 覆盖矩阵与缺口；F-W5A-1 观察项 |
| W6/W7 批 | `test_reports/f36/w6_w7/` | `G6_REPORT.md`、`static_scan_w6.txt`、`vitest_target.log`（7/58）、`vitest_main_full.log`（191/2149）、`pytest_start_dev.log`（18）、`pytest_u0_bridge.log`（52）、`test_w6_integration.py`（8）、`snapshots/pre|post/SHA256_MANIFEST.json` | W6 消费面一致；W7 材料/快照/回滚点 |
| 真机 B-01~B-12 | `test_reports/f36/`（根级） | `b01_b02_b03_instances.json`、`b03_green.json`、`b05_kernel_respawn.json`、`b06_guard_kill.json`、`b06_blind_signal.json`、`b07_config_reload.json`、`b08_2min_resource.json`、`b09_mdlt_session.json`、`b11_projection_tamper.json` | 各案 GREEN（**B-04 缺**） |
| D15 全量真机 | `test_reports/f36/b10_b12_full/` | `b10_b12_full.json`、`run.log`、`run_b10_b12_full.py` | canonical 4096 / dummy 占 4096 → 4097 / 全区间 owner / 杀 guard + 删 lease → 收养 4097 / 归位 4096 / 核数=1 |
| B-11 严格 | `test_reports/f36/b11_strict/` | `b11_strict.json`、`run.log` | offset 41 自投影篡改 → 重启回 4096；核/桥 owner 不变 |
| C-f36-2 双进程 | `test_reports/f36/c2_dual/` | `c2_dual.json`、`holder_ready.json`、`guard.lock` | 持锁期第二进程 false；释放后 true |
| C-3-C 阈值 3 | `test_reports/f36/c3c/` | `REPORT.md`、`red_first.json/log`、`instrumentation_selfcheck.json`、`pytest.log` | 1/2 次 fail_loud、第 3 次 reclaim；恢复清零 |
| 内核 M13 部署 | `test_reports/f36/kernel_m13/` | `KERNEL_M13_REPORT.md`、`live_m2/REPORT.md`、`live_m2/evidence.json`、`dist_pre_m13/` | M13 内核部署 + M2 终止投影真机（**属 f34/f27 链，不是 f36 W6 live 端到端**） |
| 单元/缺口测试源 | `modules/模块0_核适配层/` | `test_u0_kernel_guardian.py`、`test_f36_w5a_gaps.py`、`test_u0.py` 等 | A 组 51 passed 的测试本体 |

> **索引纪律**：`checklist.md:159-165` 的 `a/*`、`b/*` 规范路径**不存在**；T3 应按上表映射，或在 T3 前由主线程统一重命名/建索引。**不得**把「目录不存在」直接判成「证据不存在」。

### 3.4 红先证 / 器械自检（判据非恒真）

| 来源 | 文件 | 覆盖 | 备注 |
|---|---|---|---|
| B2-0 | `pre/instrumentation_selfcheck.json` + `pre/window.md` + `pre/A-12_red.json` | RED 场景确实发生（kill 前后 pid 变化、核死） | 窗口记录只覆盖本批 |
| W2 | `w2/red_first.json` + `w2/red_first.log` | A-15/A-16/A-17/A-19/A-20/A-22 等 43 条 `AssertionError` 反事实 | `w2/REPORT.md:136` |
| W3 | `w3/red_first.json` + `w3/vitest_w3_redfirst.log` | attach-only / 不 spawn / reload 的改前命中 | 1 passed / 18 skipped（`w3/REPORT.md:54`） |
| W5a | `w5a/red_first.json` + `w5a/red_first.log` | 15 案 `allOk=true` | A-10e/A-10f/A-11/A-15/A-16/A-17/A-19d/A-20/A-22 |
| W8 | `w8/red_first.json` + `w8/vitest_w8_redfirst.log` + `w8/static_scan_start_dev.txt` | 静态「改前命中 1 / 改后 0」 | O-1 强制 |
| C-3-C | `c3c/red_first.json` + `c3c/red_first.log` | 阈值 3 的反事实 | `c3c/instrumentation_selfcheck.json` |
| W6 | `w6_w7/vitest_target.log` + `portSpectrum.r8c.test.ts:186-215` | 投影 4097 不得被回读（新增红先证用例） | `G6_REPORT.md:13,33` |

> **缺口**：**B 组逐案红先证**（B-01/B-04/B-05/B-07~B-12）未见独立落盘；B-02/B-03 属 N-2 例外（引用 B2-0），B-06 有 `b06_blind_signal.json`。T3 需就「例外范围」与「缺失是否可接受」出结论。

### 3.5 残余 / 当前不可判定（合并清单）

| # | 项 | 状态 | 出处 |
|---|---|---|---|
| 1 | W6 live 端到端（guard + 核 + 桥 + 实例 attach / lease 切换） | **当前不可判定**（未重启共享面、未 attach） | `tasks.md:315`；`G6_REPORT.md:40,97` |
| 2 | `runtime_ports.json` 的 `source` 字段与真实重生成 | **当前不可判定**（现文件 asOf=2026-10-21，未手工改） | `G6_REPORT.md:20,37` |
| 3 | B-04（启 offset B attach，核数仍 = 1） | **未执行/产物缺失** | `checklist.md:240` |
| 4 | A-21（D4 语义：MDLT 不依赖基线）静态 + 动态 | **未执行** | `gap_matrix.md:16,52` |
| 5 | A-19d 真机二核检出延迟（≤2 周期 ≈120s） | **未实测**（仅 fake） | `gap_matrix.md:50`；`B0_design.md:532` |
| 6 | A-17 真机「ours_unhealthy」分支 | **未复现**（fake/阈值 3 已证） | `checklist.md:207` |
| 7 | B-09 全局 K2C=0 | **未计算**（仅 target-session） | `b09_mdlt_session.json` |
| 8 | B-11 `kernel=null` 分支 | **未落证**（仅 4097） | `checklist.md:96` |
| 9 | W5b 窗口批（占 4096 / 杀 guard）的协同记录 | **当前不可判定**（`pre/window.md` 未覆盖） | `pre/window.md:5` vs `b10_b12_full.json` 时间线 |
| 10 | `test_u0_http_bridge.py` | **当前不可判定**（>290s 被停，未复跑） | `G6_REPORT.md:62,98` |
| 11 | CHANGELOG（`kernel_sidecar`） | **未执行**（contract 执行器强制 JSON） | `tasks.md:247,276` |
| 12 | `opencode serve` 文件重定向稳定性 / detached 躲 `/T` / 核长寿子进程 | **当前不可判定** | `B0_design.md:896-899`；`note.md:90-94` |
| 13 | 无 lease 且 canonical 被非核占用时消费方可诊断性 | **当前不可判定**（待实测） | `tasks.md:179`；`B0_design.md:907` |
| 14 | D15 canonical 归位行为的具体验证（B-10 后半段） | 已有 `restore` 步回 4096，但**无独立判定记录** | `tasks.md:178`；`b10_b12_full.json` |
| 15 | §1.3 五处锚点不自洽 | **当前不可判定**（需主线程裁定） | 本包 §1.3 |

### 3.6 回滚点（T3 需确认可用）

| 层 | 回滚物 | 路径 | 状态 |
|---|---|---|---|
| 代码（W6/W7 批） | 改前快照 10 文件 + 改后哈希 | `test_reports/f36/w6_w7/snapshots/pre/SHA256_MANIFEST.json`、`snapshots/post/SHA256_MANIFEST.json` | 存在（`Test-Path` True） |
| 代码（W3 批） | 改前副本 + diff | `test_reports/f36/w3/pre_change_OpenCodeKernelManager.ts`、`pre_change_start_dev.py`、`diff_*.patch` | 存在 |
| 代码（W8 批） | `start_dev` 改前摘录 | `test_reports/f36/w8/start_dev_presnap_excerpt.txt` | 存在 |
| 内核二进制 | 旧 exe | `test_reports/f36/opencode_prev.exe`、`test_reports/f36/opencode_prev_before_h1_20261022.exe`；M13 改前 dist + SHA256 | `test_reports/f36/kernel_m13/dist_pre_m13/SNAPSHOT_SHA256.txt` |
| 契约（D9=B） | s0601 CHANGELOG / 版本回退 | `public/schema/kernel/kernel_sidecar.schema.json` 1.0.0 | **CHANGELOG 未登记 → 回退路径不完整**（§3.5-11） |
| 运行 | 停 guard → 按 `STARTUP.md` 人工拉起核 | `note.md:128`；`STARTUP.md` | 设计已载；未在本批执行 |
| 设计 | B0 + 四锚 + D15 | `note.md:126-129` | 可用 |

### 3.7 人类裁决记录（T3 输入，不得代签）

| 项 | 裁定 | 出处 |
|---|---|---|
| D1 | A（显式独立启动） | `tasks.md:212`；`B0_design.md:929` |
| D4 | A（基线 attach-only；基线仅 offset=0 dev-default；MDLT 一律 offset） | `tasks.md:216`；`spec.md:55-59` |
| D5 | 5 快 + 37 慢 = **42 次有界**；quiesce + 持续告警；10min 重置；快序列严格 `[0,2,5,10,30]` | `tasks.md:217`；`B0_design.md:932` |
| D8 | A（共享 config + F4 reload） | `tasks.md:218`；`B0_design.md:929` |
| D9 | B（lease 契约化，`public/schema/kernel/kernel_sidecar.schema.json`，s0601） | `tasks.md:219`；`B0_design.md:930` |
| **D15** | canonical 4096 优先 + lease 唯一权威 + 4096→4115 升序首个空闲回退 + 消费方不扫描 | `tasks.md:215`；`spec.md:70`；`ledger/D15_canonical_lease_ports.md` |
| cherry 三文件 | 授权批准（`OpenCodeKernelManager.ts` / `portSpectrum.ts` / `port_spectrum.json`；W-2 追加两测试文件随批留痕） | `tasks.md:220`；`checklist.md:181`；`20261024_模块0_f36_W6W7集成收口.md:115-119` |
| 裁定出处 | 父会话 `ses_eaae0f021ffeYw72rAoR0ixxWJ`，2026-10-20 **02:50 / 03:10 / 03:40**（O-12） | `B0_design.md:928`；`note.md:184`；`tasks.md:201` |
| **C-f36-1 批准** | 人类批准 **f36 设计方案** + W1-β 独立推进（**不是**支线闭合批准） | `tasks.md:228-233`；`note.md:195-200` |
| **T3** | **未发生**（三份锚点口径；见 §1.3-A） | `note.md:146`；`tasks.md:47`；`checklist.md:110` |

### 3.8 T3 必核销项（不得只审「上次那几点」）

- **W-1~W-9**（D15 并入复审来源）：`tasks.md:45,79`；`note.md:29,143`。
- **O-1~O-14**（v7）：`tasks.md:17,79`；`note.md:31`；`checklist.md:14`。
- **T1/T2 两次阻断的修正项**：`note.md:137-140`；`tasks.md:191-195`。
- **本包 §1.3 五处锚点不自洽** + **§2.2 八项证据缺口**。

---

## 四、W6/W7 执行顺序与协同需求

### 4.1 顺序（锚点原文，不由本包改写）

```
B2-0（已完成，旧路径 RED）
  → W2（guard/lease 写方）→ W8（D15 消费面）→ W3（attach-only）→ W4（契约公共落位）
  → W5（通道 A/B，RED 已在 B2-0 / GREEN 与复验）
  → W6 集成（消费面 + live 端到端）
  → 核构建 / 部署（M13 已部署 0.0.0-dev-202610240406，pid 24264）
  → W7 收口（变更档 + 快照 + 回滚 + 锚点登记 + 加入 W1-β）
  → GN-004 T3 + 人类最终批准
```

依据：`tasks.md:3`（「W6 集成 → 核构建/部署 → W7 收口为串行 infra train」）；`tasks.md:160-162`（B2 内部顺序与 W1-β 内核列车）；`topology.md:84-89`（独立集/阶段）；`tasks.md:318`（M13 部署已发生）。

> **现状偏差**：M13 内核部署**已先于 W6 live 验证发生**（`tasks.md:318`）。顺序事实与文字顺序不完全一致，T3 需确认「先部署、后 live 验证」是否获授权；本包不判定。

### 4.2 必须错峰的对象

| 对象 | 冲突面 | 纪律 | 出处 |
|---|---|---|---|
| **f34 final（R2-4）** | 同触 `模块0` / 主进程 / 内核面；f34 final 需 F36 窗口 | 「f34 final 与 f36 W6/W7 并入**串行 infra train**，不与 MDLT/共享核窗口并发」；R2-4「需 F36 窗口」 | `20261023_模块0_V10.3冻结与W1β波次重排.md:60,90`；`topology.md:73`（X-3） |
| **f27 MDLT（R5）** | 真实多开会占用共享核/桥/端口段；MDLT 需稳定 4096/8770 | 共享核/桥窗口错峰；MDLT 使用 offset 实例（D4），不得以基线为前置门 | `20261023…md:60`；`spec.md:55-59`；`checklist.md:146` |
| **f31 F4 部署窗** | 同触 `OpenCodeKernelManager` | 内核列车 f31 → f36（已过；M13 部署） | `topology.md:72`（X-2）；`tasks.md:162` |
| 其它支线 dev 实例 | 停/杀/占用共享核 4096 / 桥 8770 | 默认并行；判据 = 是否停/杀/占用共享核 | `AGENTS.md §4.15`；`spec.md:61`；`topology.md:75`（X-5） |

### 4.3 共享核/桥：通告 + ack + 窗口，不得单方执行

- **判据**：是否**停 / 杀 / 占用共享核 4096**（`spec.md:61`）。
- **必纳窗口的用例**：A-12 / B-02 / B-03（RED 语义 = 杀共享核）；**A-15 / A-16 / A-22 / B-10 / B-12**（O-4）；B-05（单杀核）；A-17（若用真实核）。窗口证据统一落 `test_reports/f36/pre/window.md`（W-8）。
- **流程**：按 `.opencode/skills/cross-branch-coordination/`——落协同锚点 → 通告 → 取得他路 ack + 避让窗口 → 窗口内完成 → 复原并核对核/桥 owner + healthz → 释放窗口（`checklist.md:126`）。
- **桥面**：`u0_http_bridge.py` / `u0_bridge_standalone.py` / `u0_kernel_adapter.py` 属共享面，改动/重启必须协同（`topology.md:77` X-7）；`bridge_guardian.py` **只读复用、不得修改**（O-14）。
- **禁令**：不得单方重启/替换共享核或桥；不得按进程名清场；只按自身 PID 树或端口 owner 定位（`AGENTS §4.15` N-A）。

### 4.4 已存在的窗口记录缺口（必须先处置）

| 事实 | 证据 | 风险 |
|---|---|---|
| `pre/window.md` 只记录 B2-0（18:43:02），并声明「不触碰 4096/8770/guard」 | `pre/window.md:1-7` | W5b 批（18:55:45 起）占用 4096、杀 guard、收养 4097，**无对应窗口记录** |
| W5b 批实际占用 4096 | `b10_b12_full.json` `steps.dummy.owners4096[0].pid=25980`（python http.server） | O-4 要求 A-15/A-16/A-22/B-10/B-12 入窗口（`checklist.md:127`） |
| W5b 批实际杀 guard | `b10_b12_full.json` `steps.guard_killed`（guardPid 31848, guardAlive=false） | B-12/A-22 窗口语义成立，但记录不在 `pre/window.md` |
| 是否另有协同通告 | 本叶只读范围未见 | **当前不可判定**——不得写成「已协同」或「未协同」 |

> **建议（不代裁）**：T3 前由主线程补登 W5b 窗口批（时间、通告锚点、ack、起止、复原核对）到 `pre/window.md`，或明确判定该批属「隔离口 + 自有 guard」豁免并给判据。**不得**由本包补写。

---

## 五、风险 / 回退 / 最小可交付

### 5.1 风险（按对 T3 的杀伤力排序）

| # | 风险 | 证据 | 后果 |
|---|---|---|---|
| R1 | **锚点不自洽**（T3 状态两说、note §② 停留 B0、CP 表未回写、§十/§十一 两说） | 本包 §1.3 | T3 具备判「过程不自洽」的原文依据（`rules-5 §二` 要求过程/状态/结果自洽） |
| R2 | **证据索引与 checklist 不对应**（`a/*`、`b/*` 不存在） | §2.2-① | T3 无法按 checklist §六 逐行点名 → 证据链完整性无法按该表确认 |
| R3 | **B-04 缺产物** | `checklist.md:240` | C-f36-3 不能闭合 |
| R4 | **A-21 未执行** | `gap_matrix.md:16,52` | D4 语义无承重证据（静态亦缺） |
| R5 | **W5b 窗口记录缺口** | `pre/window.md` vs `b10_b12_full.json` | O-2/O-4 流程违规风险（结果可被拒采） |
| R6 | **B 组逐案红先证落盘缺失** | §2.2-④ | 违反 O-8（每案两跑） |
| R7 | **B-09 K2C 口径缩窄** | `b09_mdlt_session.json` | C-f36-5 不能完整判绿 |
| R8 | **W6 live 未验证 + CHANGELOG 未登记** | `tasks.md:315,276` | W6/W4 均不能闭合 |
| R9 | **W8 fixture 非 hermetic** | `G6_REPORT.md:64-70` | 假红风险；T3 需按器械自检纪律判「不可判定」而非产品红 |
| R10 | **M13 部署先于 W6 live** | `tasks.md:318` | 顺序偏差需解释 |

### 5.2 若 W7 证据不足：最小可交付包

> 最小包的目标是**让 T3 能开审**，不是让 f36 闭合。

**可交付（现有材料即可组装）**：

1. 本材料包（现状三值 + C-f36-1~10 矩阵 + 缺口清单 + 窗口/协同需求）。
2. 四锚 v7（只读引用，不代写）。
3. `ledger/B0_design.md` + `ledger/D15_canonical_lease_ports.md` + 已落契约 1.0.0。
4. `test_reports/f36/**` 证据索引（§3.3 表）+ 红先证/器械自检索引（§3.4 表）。
5. W7 已有材料：变更档 `20261024_模块0_f36_W6W7集成收口.md`、`snapshots/pre|post/SHA256_MANIFEST.json`、授权登记、D15 消费方改动清单、回滚点。
6. 人类裁决登记（§3.7）+ 残余/不可判定清单（§3.5）。

**最小包仍缺、且不能由本包装补的**：

- B-04 产物；A-21 静态+动态；B 组逐案红先证；W5b 窗口记录；B-09 全局 K2C；B-11 null 分支；A-19d 真机延迟；A-17 真机分支；CHANGELOG 登记；W6 live 端到端。
- 四锚回写（`spec.md` 状态 / `checklist.md` CP / `note.md` 终态 / `current-note` 登记）——**属主线程写面**（`G6_REPORT.md:48,102`）。

### 5.3 不能代签清单（本包明确拒绝）

| # | 不能代签的对象 | 原因 |
|---|---|---|
| 1 | **f36 闭合** | W6/W7 未闭合；T3 未做；无人类最终批准 |
| 2 | **GN-004 T3 结论** | T3 必须独立拉起；本包是输入材料 |
| 3 | **C-f36-1 判据闭合** | 人类批准的是「设计方案」（`tasks.md:228-233`），不是判据闭合 |
| 4 | C-f36-2~10 任一判据闭合 | 各条均有 §二 明列缺口 |
| 5 | W6 live 端到端「通过」 | 观测动作未发生（`tasks.md:315`） |
| 6 | B-04 / A-21 / A-19d 真机 / A-17 真机 / B-09 全局 K2C | 未执行或口径不足 |
| 7 | W5b 批「已协同」 | 窗口记录缺口；是否另有通告**当前不可判定** |
| 8 | `test_u0_http_bridge.py`「产品红」 | >290s 被停，按 R-04 只能判「当前不可判定」 |
| 9 | 四锚状态回写 / CP 表回写 / current-note 登记 | 主线程写面；本叶越界即违规 |
| 10 | W1-β 联合收口（f34/f27） | 跨支线；需协同与人类门 |

### 5.4 回退

| 场景 | 回退动作 | 依据 |
|---|---|---|
| W6 批单文件回退 | 用 `w6_w7/snapshots/pre/<flattened-name>` 覆盖 `portSpectrum.ts` / `portSpectrum.r8c.test.ts` / `STARTUP.md`；哈希对照 `SHA256_MANIFEST.json` | `G6_REPORT.md:106-108` |
| W3 批回退 | `pre_change_*` 覆盖 + `diff_*.patch` 反向应用 | `test_reports/f36/w3/` |
| W8 批回退 | `start_dev_presnap_excerpt.txt` + W8 REPORT 快照 | `test_reports/f36/w8/` |
| 内核回退 | 用 `opencode_prev.exe` / `opencode_prev_before_h1_20261022.exe` 覆盖；dist 用 `kernel_m13/dist_pre_m13` | `test_reports/f36/` |
| 契约回退 | s0601 CHANGELOG / 版本回退 | **未登记，当前不完整**（§3.5-11） |
| 运行回退 | 停 guard → 按 `STARTUP.md` 人工拉起核（恢复旧路径） | `note.md:128` |

---

## 六、声明

1. **本包不闭合 f36。** f36 仍为未闭合（W6/W7 未完成；T3 未做；人类最终批准未发生）。
2. **本包不替代 GN-004 T3。** 本包只是 T3 的输入清单与缺口登记；T3 必须由 GN-004 独立读取四锚 + B0 + D15 + `test_reports/f36/**` 后作出结论。
3. **本包不替代人类批准 C-f36-1。** 且须区分：人类已批准的是 **f36 设计方案 / W1-β 独立推进**（`tasks.md:228-233`），不是 **C-f36-1 判据闭合**，也不是 f36 支线闭合。
4. **本包不代签任何 A/B 证据。** 所有「当前不可判定」均因观测动作未发生或落盘缺失，不得回写成「通过」。
5. **本包未写 f36 四锚，未改产品代码/public/`STARTUP.md`/`current-note`，未启停 dev/核/桥，未构建。** 四锚回写与 W7 登记由主线程后续处理。

---

*文件：`test_reports/f27/r9/doc/f36_w7_closeout_package.md`｜R9 T0 DOC 叶｜只读取证 + 单点写入｜不闭合、不代审、不代签*
