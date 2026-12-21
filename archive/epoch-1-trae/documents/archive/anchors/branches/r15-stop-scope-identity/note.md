---
timestamp: "2026-11-18 10:30:00"
issue_id: "模块0-20261118-02"
status: "进行中"
related_files:
  - "d:/eureka_agent/.trae/specs/r15-stop-scope-identity/spec.md"
  - "d:/eureka_agent/.trae/documents/20261118_模块0_R15修复与R14增量化验证指导.md"
affected_modules: ["模块0", "模块8", "模块12"]
---

# R15 · note（跨断面交接；note 不是第五锚）

> 角色：R15 中层（group lead）。子代理只读 current-note；本中层同样**不写** current-note（G2 归主线程）。

## 一、五字段（强制）

| 字段 | 内容 |
|---|---|
| **做到哪了** | **R15.5c（新中层）已完成并停手**：同栈 A/B 两臂均跑完（A_clean n=6 / B_storm n=5，F40、器械自检、cleanup PASS）；**D_DOM 判 PRODUCT_PATH**（415.5 / 430.4，Δ+14.9）；机制定位到 **H4**（同长任务剩余段 + observer 投递；首 commit 已带终态属性）；**修复未实施**；**R16 未启动**。此前：W1-E12/E13/E14 已闭合采集；W2 已闭；W3 未启动；A-1 仍 `BLOCKED(shared_core_restart)` |
| **为什么** | 人类批 Q-L1/Q-L2：先用同栈 A/B 判「产品 vs 污染/仪器」。A_clean 0 会话仍 415.5 ⇒ 产品路径；风暴只 +14.9 ⇒ 污染候选被推翻。消融 X1/X2 flushSync 无收益 + 插桩 2/2 首 commit 已带属性 + `t_ui`=LT 结束 20/20 ⇒ 排除「二次 commit」，定位到同任务剩余同步工作（`ClusterTreeTrigger.tsx:1520`/`:1590-1596`；label 布局 ~105ms） |
| **未闭合项** | ① commit 后 280–333ms 逐组件占比；② X3 facts store n=1；③ `seq` 全 null；④ clean 累计 43 会话（c01/c02 已横跨两态）；⑤ ≥16 例/实例渲染层退化假绿；⑥ `cherry-write-surface.md` 无 R15 行；⑦ 修复 F2 未实施/未红绿；⑧ R16 未启动 |
| **接续入口** | 裁「F2 合并终态 fan-out 单次渲染」是否启动（含 cherry 逐文件登记）→ 先补逐组件只读归因 → F2 红先证 → 绿（`D_DOM p50 ≤100` 且他分量不劣化）→ 再评估 F1/F3 → R16（n≥21、干净/风暴分臂、≤6 例/实例、seq/attr 分落盘、HTML） |
| **四锚读取** | 已读原文：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（本目录，2026-11-18 20:1x 逐份读）；`current-note.md` 未读（子代理只读、且本轮不改全局现状） |

## 二、认知层分区

### 2.1 阅读记录（事实摘录，不做判断）

- 指导书：C-1..C-12 冻结；W0-W4 波次；F-1..F-8 禁止；A/B/C/D 矩阵；§6 人类审阅重点 6 项。
- `r14_5/forensics/ANSWER.md`：valid n=18；`D_total` p50 1192.4 / 8 例 ≥1400ms；`post_idle` p50 852.5，8 例落在 mirror-1200 过期簇（`branch=fallback, ageMs=1203-1240`）；核 `session.terminal` 落账 p50 21.5ms、busy 清除 p50 96.6ms；主因 H5（mirror 只认 `session.status`）> H3（桥投影/抑制/500ms 合并）> H4（renderer long task）> H1b（EOF 抖动）；campaign 末段 `BLOCKED` = 器械 `cdp_common` 缺失（D-T2）。
- R14 W21（`test_reports/f34/r14/README_W21.md`）：attempted 21 / observed 20 / case13 TIMEOUT；`no_retry_violated=true`；`campaign_spec_verdict=UNDECIDABLE(spec_violation_no_retry)`；不得据此宣称 R14 达标。
- R14 首跑（`REPORT.md`）：`BLOCKED(resource_avail_low)`（6067.3MB < 6144MB）+ CDP 未就绪；0 样本。
- R13.5（`report.md`）：修复前 `WIRING_FAIL`；后记 B-old n=21 `A_main` p50 131.9；B-new n=21（P13）`A_main` p50 183.0 / `A_main_kernel` p50 23.0；`D_commit` 构成 `UNDECIDABLE`；`commit→DOM` 慢簇原因未定。
- f27：`checklist.md:1236` E-09 ERRATA（`terminalFacts` = sessionId 键 + `runId`/`runStartedAt` 有效门，7 消费点；`usageInstances` origin=`childSessionId`、reuse=`reuse:<origin>:<child>`；终态不可逆**仅对该 run**）；`tasks.md:479` R9-3 = 进行中/未闭合（live 待 B7）。
- H5 代码：`EurekaAgentService.ts:4057-4078`（只认 `session.status`）；`:3978-3981`（max-age 1200）；`:4100-4132`（fast/fallback/fallback-unknown）；`:8850`（120ms 停止缓存邻域）；`ChildSessionCoordinator.ts:233-252`（只 `pollBusy`；`unknown` 不结算）。
- H3 代码：`u0_http_bridge.py:3875-4053`（`_Bp3TerminalTracker`，`_terminated` 以 **session_id** 为键）；`:3998-4031`（terminal → 追加 compat idle；同 session 后续事件 → `bridge.post_terminal_event` 抑制）；`:3509-3578`（TerminalView 无 `run_id`；有 `seq` / `transaction_id` / `terminal_id` / `scope`）；`:4056-4098`（BP-4 `run_start_seq`）；`u0_kernel_adapter.py:2386`（`_terminal_compat_terminated: dict[str, str]` 以 session_id 为键）；`:3400-3438`（`_tx_terminal_view_from_event` 无 run_id）。
- 容量参数：`u0_capacity_params.py:149` `BRIDGE_READ_COALESCE_TTL_MS=500`。
- 旧 dev-61：4 PID 存活（12740 renderer / 25016 electron-vite / 29536 electron main / 25500 start_dev.py），已按精确 PID tree kill；REMAIN none。

### 2.2 诊断草稿（判断，允许修改）

1. **作用域缺口是可判定的结构缺口，不需要新猜**：桥/适配以 `session_id` 为 `_terminated` 键 ⇒ 同 session 新 run 的事件被抑制（F-3 形态）；mirror 不消费 terminal ⇒ 只能等 1200ms 过期（F-1 形态的现状）。二者都在已有 file:line 上。
2. **run 身份无原生字段**：核 envelope 与 TerminalView 均无 `run_id`。BP-4 `run_start_seq` 是唯一已在生产环境的 run 级锚（同 seq 域）。故 `runId := rs<run_start_seq>`；`None` ⇒ 不可判定 ⇒ **不抑制**（fail-open 到仅去重）比「按 session 封口」安全（后者正是 C-10/F-3 要禁的）。
3. **W1 的正确验收面不是“更快”，而是“不依赖过期”**：A-2 要求 stop chain 的解锁不来自 `ageMs≥1200`；A-3 的 ≤100ms 是尾条件，必须列出 ≥100ms 样本并逐例归因（否则重犯 R14「只报 p50」）。
4. **W3 的干净面必须先修 H5**：R14.5 的 `D_commit` p50 99.4 已在 ~80 附近，但 `D_DOM`/`B_render` 反而更差且 `label_count=1`（W21）——若不做 paired + layout_hash，任何“增量化有效”的结论都会被工作量变小混淆（F-6）。
5. **器械风险**：`cdp_common` 缺失（R14.5 末段 BLOCKED）、`_has_child` 子串判定（G5 非 busy 断言）、`route_mismatch` —— W1 机测必须复用 F40 且先做器械自检，否则会出现 D-T1/D-T2。
6. **写面才是当前真正的阻塞**：模块0 可写；cherry mirror/stop 区段与模块12 不在 R15 现有逐文件授权内。若未获令牌就写，等于用“同类文件/同目录”外推（§4.2.1 禁止项 3/4）。

### 2.3 审查记录（只追加）

- 2026-11-18：W0 五锚由本中层自撰，**未经 GN-004**。按纪律，GN-004 反馈为输入、不作闭合前提；W1 收口前至少拉起一次独立观察（软意识：L0 以上建议 ≥3 次）。
- 2026-11-18：W1-E1 由叶 `ses_e13a54db9ffeOSWyD7Dl8PCjVC` 完成；本中层只读核对改动区段（桥 `_bp3_run_scope`/`_post_terminal_gate`、适配 `_terminal_compat_run_id`/`:2687-2692` 门）并用 **F40 独立复跑** `test_r15_run_scope_terminal.py` → 13/13 PASS（`test_reports/r15/w1/e1_verify/**`）。叶的「已闭合」按本中层契约 A-F 验收**成立**；但 `regress_consumer` 既有 FAIL（TX-7 漂移）**不得**计入 R15 绿（登记 Q-4）。
- 2026-11-18：W1-E2（`ses_e1392dd88ffeA9FcSXOMmI7MMN`）独立复跑 10/10（`e2_verify/**`），另续接修复 TS2349（typecheck 0 error）。W1-E3（`ses_e138a794fffeWIpRsTZy3zAgQm`）独立复跑 4/4 + 7/7 + 8/8。W1-E4（`ses_e137eda18ffeeXL0nAHMMn6O2d`）独立复跑 PASS；并发复用**查无强制点** → W2-S7。
- 2026-11-18：**W1-E5（`ses_e13769b2affeohHon4ZCUtWcOP`）A-1/A-2/A-3 FAIL**；本中层复核**推翻**其「核不发 terminal」的归因（truth DB 246 条 terminal；A-1 案 truth `terminal{seq=4}`）→ 归因改为「durable 有 / live 未送达」；W1-E5b（`ses_e133dd0f3ffe6kKtXGOglOje4P`）定位到适配层 **TX-MAP 静默降级**（`u0_kernel_adapter.py:2749-2762`），并发现采集器白名单盲区（`trace_sidecar.py:155-161`，D-T1）。**E5 的「0 terminal 帧」不得作为唯一证据**。
- 2026-11-18：W2-E1（`ses_e133db60cffeTZ6FpjYHWZfESi`）独立复跑 7 files / 80 tests PASS（`w2/e1_verify/f40b/**`）；首跑因只给适配器加 RSS 例外触发 runner 默认 1024 → 登记 D-T4（器械）并按叶口径重跑。
- 2026-11-18（第二轮）：**E7** `ses_e131e59fcffebtFo9A646kXByx` 独立复跑 4/4（核 run 复活；旧 409 → 新 run）；**E8** `ses_e131e47aefferlupLoKrl7VXEP` 5/5；**W2-E2** `ses_e131e3423ffeb46qY28qLK6l3k` 10/10（RED 4 failed）；**W2-E3** `ses_e131e1a01ffem7rVnjPwg15vo4` 11/11（RED 7 failed）。四叶均经 F40 独立复跑（`test_reports/r15/w1/e7_verify|w1/e8_verify|w2/e2_verify|w2/e3_verify/**`）。**W2 整合闭合**（E1/E2/E3）。
- 2026-11-18：**关键部署约束**：E7 已落码但共享核 23336 **未重启**（旧库索引/无新表）⇒ live A-1 仍 409；重启属跨支线共享面操作，须协调窗口。**A-2/A-3 复测仍被 U-2（terminal 送达）阻塞**。
- 2026-11-18（第三轮）：**E6** `ses_e130cbf0affeKtbsVsN6C0xfnr` 独立复跑 16/16 + 4/4（`w1/e6_verify/**`）；**E7b** `ses_e130caa5dffe3PZLDxqiJg54UL` 5/5（`w1/e7b_verify/**`）；**E5R** `ses_e12f9fb86ffejEJfrppVWbk19B` A-2 FAIL / A-3 UNDECIDABLE(n=8)（`w1/e5r/**`）。桥梁计数与 c01 时序由本中层只读核对（`bridge_health_final.json`、`aggregate.json`、`incidents.md`）与叶自述一致。
- 2026-11-18（第三轮）**P0 纪律事故**：E5R 批 c16–c18 实测 316.7s > 300s 且未获该轮授权（全 invalid）。按 §4.13 v46 记录为第一等时间墙违规；**该批不作证据**；后续复测须跑前授权。**本中层不再自动重跑 A-2/A-3**，等待裁决与授权窗口。
- 2026-11-18（第四轮）：**E9** `ses_e12bbfd5affeLeHqjYBtwz4nL9` 独立复跑 RED 10/10 + GREEN 15/15；**E10** `ses_e12bbe32fffepn3t2jXSc4Xv0d` 9/9 + 16/16（N=20→1 上游）；**E11** `ses_e12bbc85bffeHg5J0hxZxGKZwE` 6/6。均经 F40（`w1/e9_verify|e10_verify|e11_verify/**`）。器械：本中层 E9 首跑漏 `--out`（D-T2）、E10 cherry 首跑漏 `--pool=threads`（D-T4），已按正确口径复跑。
- 2026-11-18（第四轮）：**A-2/A-3 仍未复测**——R-A（共享核 lease 泄漏）与 R-D（n≥21 补跑窗口）未裁；按人类指令不重启共享核、不补跑。A-2/A-3 最新实测仍为 E5R（FAIL / UNDECIDABLE n=8）。
- 2026-11-18（第五轮）：**E12** `ses_e129aabd9ffeUR0r1EuF4RD07r` 独立复跑 8/8；**E13** `ses_e129a9b92ffeqyjrNhbYvpwS8Q` 3/3；**E14** `ses_e128b46c5ffeoO69v3dPi7RzAA` n=21（本中层复算 p50 65.0 / p95 196.0 / max 234，与 aggregate 一致）。E14 独立栈（23334/8772/dev-64）全程隔离，共享面 owner 前后一致，offset 64 已释放。**A-2/A-3 判 FAIL，且 A-2 存在口径冲突（fast 字面 vs bounded-fresh 意图）→ 已列闸门。**

### 2.4 终态处理

- 未进入终态。W0 完成后等待 Q-1/Q-2/Q-3 裁决与 W1-E1 结果。

### 2.5 R15.5 取证（新中层，2026-11-18；只读 + 复算，无新跑）

**（1）关键更正**：**「E14 未采全分量」不成立**。`probe_r15_e14.py:115` `R13_METRIC_FIELDS` 已列 7 字段，`run_e14.py:903-904` 已把 `A_main/B_render/D_commit/D_DOM/D_total/D_abort` 落 `case.json.metrics`；缺的只是 `aggregate():991-1058` 的汇总。→ 已零成本补齐（n=21）：

| 分量 | p50 | p95 | max |
|---|---:|---:|---:|
| `D_total` | 646.5 | 1173.0 | 1397.0 |
| `A_main` | 141.2 | 521.5 | 788.5 |
| `B_render` | 492.1 | 667.4 | 704.7 |
| `D_commit` | 129.6 | 189.5 | 199.2 |
| `D_DOM` | 359.5 | 489.2 | 561.6 |
| `D_abort` | 37.2 | 368.5 | 428.5 |
| `post_idle` | 65.0 | 196.0 | 234.0 |

**（2）结构性铁证**：每案 `frames.jsonl.frame_emit.atMs` **逐毫秒等于**第二拍 `confirm_poll.t`（21/21）⇒ `post_idle ≡ wake tick + poll2 duration`。此前「核 busy 清除 42–70ms 后再 67–165ms 发帧」的说法应替换为该恒等式口径。

**（3）四尾（5 类样本）**：

| 类 | case | post_idle | wake_d | poll2_d | 归因 | 级别 |
|---|---|---:|---:|---:|---|---|
| F | c01 | 63 | 55 | 8 | 设计内 | — |
| T1 | c03 | 100 | 65 | 36 | 首拍仅回显 mirror busy，无权取 fresh | **代码级** |
| T2 | c07 | 109 | 64 | 46 | 拍间隔 50 + fresh RTT 46；`session.idle` 不唤醒 | **代码级** |
| T3 | c16/c18 | 196/234 | 189/204 | 8/30 | 两 50ms 定时器被推迟 139–154ms | **UNDECIDABLE（待消融）** |
| C | c28 | 0 | — | — | 首拍即 false | 对照 |

- T1 代码：`EurekaAgentService.ts:4699-4708` + `:234-237`（`busyPolls==1` ⇒ `Promise.resolve(true)`，零 fresh）；c03 `kernel_clear=62.2` vs `poll1_end=64.2`（差 2ms）。
- T2 代码：`:164`（50ms）/`:4301-4329`（只认目标 sid 事件）/**:4500**（`event.type !== 'session.status'` 直接 return ⇒ `session.idle` 不唤醒）/`:4649-4669`（fresh 500ms 超时）。
- T2 结构性事实：SSE `session.status(idle)` 相对核真相滞后 **0.04–7.2s**（c16 7247ms）⇒ busy-clear 上「事件唤醒」结构性失效。
- T3 热点：`:4419-4443`（`recordKernelBusyMirrorDelta` 每事件 **两条**同步日志）；等待窗内镜像事件行数 24/27 vs 其余 19 案 **0**，相关系数 **0.995**（双峰）；窗内无目标 sid 事件 ⇒ 不是提前唤醒。三候选：(a) stdout 同步写阻塞 /(b) OS 调度剥夺 /(c) SSE 分块交付 ⇒ 需四臂消融（`probe_design.md §1`）。

**（4）附带发现（影响 R16 可信度）**：

- 实例状态污染：c16 时 dev 已累计 **29 会话**，内核持续广播全量 `session.status`（≈52 事件/s）⇒ 风暴。**干净臂 / 风暴臂 `post_idle` 不可混算**。
- 仪器放大：`EUREKA_F02R9B_INSTRUMENT=1` 全实例开 ⇒ 每事件两条日志（产品 `F20-MIRROR-DIAG evt` + 仪器 `F02R9B mirror_event`）⇒ T3 尾可能部分为**器械诱导**（D-T2）。
- 写面登记：`cherry-write-surface.md`（AGENTS §4.2.1「唯一授权清单」）**无 R15 行**；E11 实际落点 `:4630-4735`（`probeKernelBusyForStop`）超出 `tasks.md §零.1` 令牌 ②/③/④ 字面范围 ⇒ **留痕缺口**（决定已下，非阻塞）。
- 独立长尾：`A_main p95 521.5`（c11 521.5 / c26 788.5）/`D_DOM p95 489.2`（c02 561.6）与 `post_idle` **无关**，R16 必须带上并归因。

**（5）为什么停手**：T3 需 1 轮消融，但复现需 ~20 会话风暴 + 2 次实例起停；若首轮不复现即进入第 3 轮（触发人类裁决 5）。资源门期间曾 `BLOCKED`（avail 5647.6MB < 6144），10 分钟后恢复 13939.8MB ⇒ 外部负载波动大。**未做的取证不冒充完成**：四臂消融 / R16 / 独立盲复算。

**（6）未派下级**：本轮无委派（消融需 dev 实例，期间资源门 BLOCKED；代码取证与复算已做完，再派叶只会重复）⇒ 「下级委派载波普尔」条款本轮未适用。

### 2.5b R15.5b 全局杠杆定位（新中层，2026-11-18；只读复算，无新跑；**不宣称 R15 闭合**）

> 人类裁决（本轮）：**不要再打地鼠只修 4 个尾**；回答杠杆点/策略。报告 `test_reports/r15_5b/R15_5B_REPORT.md`；账本 `test_reports/r15_5b/{analyze_leverage.py,leverage_ledger.json}`。

- **分量杠杆 = D_DOM（commit→DOM，渲染器侧）**。E14 n=21：`D_total 646.5 = A_main 141.2 + B_render 492.1`；`B_render = D_commit 129.6 + D_DOM 359.5 + 3.4`。D_DOM 占 D_total p50 **55.6%**、B_render **76.1%**、post_idle 仅 **10.1%**。
- **回归增量 vs R13.5c**：A_main **+22.3**、D_commit **−2.6（持平）**、**D_DOM +323.5（≈全部回归）** ⇒ 修 post_idle 4 尾属 10% 子项优化，**本末倒置**。
- **可比性**：分量**同口径**（定义一致 + 逐样本 telescoping `D_total=A_main+B_render` 成立；D_DOM=真实时间戳差，非 p50 伪影）；但实例/栈/洁净度/UI 版本/样本臂**不可跨轮相减**（R15 E14 = 29 会话 + SSE 52/s + `EUREKA_F02R9B_INSTRUMENT=1`）。
- **A/B**：同栈回放 R13.5 旧 UI **不可行（禁忌回退产品）→ UNDECIDABLE**；方向性对照 R14.5（较干净近代栈）D_DOM **260** vs R15 E14 **359** ⇒ **≥大头是真实渲染器侧成本（非 E14 凭空造），污染/仪器再抬 ≈+99**；360 非硬常数（同实例 c03=36.3 / c20=71.2 可回落）。⇒ 答案 = **两者皆有，精确切分 UNDECIDABLE，需受控 A/B**。
- **六面量化**：测量/夹具≈0（非伪影）；污染/仪器≈+99（260→359）；UI/W2=UNDECIDABLE（R14.5 已 260，W2 非起源）；桥/事件风暴≤+22（仅 A_main）；核/适配仅 p95 尾；样本选择 UNKNOWN。D_DOM 与全样本 longtask 聚合**不线性相关**（r=0.38/0.07/−0.16）。
- **本轮停手、不先改**：最小 A/B（A_clean vs B_storm + 可选 `EUREKA_F02R9B_SEQ=on` 窗内对齐，红先证两跑制）待批；修复方向（commit 同批 flush vs 降渲染负载）须先消融区分。未做：live A/B、独立盲复算、精确 longtask 窗内对齐（timeOrigin 未持久化）。
- **未派下级**：只读复算单次完成，无 dev/无可并行独立闭合；后续若批 A/B 再按纪律带 G0+波普尔召回块委派。

### 2.6 终态处理（更新）

- 未进入终态。R15.5 已停手汇报；R15.5c 已停手汇报（机制定位完成、修复未实施）；R15.5d 已停手汇报（F2 已实施 + 回归通过，`D_DOM −41.1%` 但未 ≤100）；等待 F1/F3 裁决与 R16 门槛。

### 2.5c R15.5c D_DOM 同栈 A/B + 机制定位（新中层，2026-11-18；人类批 Q-L1/Q-L2）

> 报告 `test_reports/r15_5c/R15_5C_REPORT.md`；契约 `CONTRACT.md`；台账见 `tasks.md §十`。

- **A/B（同栈同 harness）**：A_clean（0 会话、`EUREKA_F02R9B_INSTRUMENT=0`）**D_DOM p50 415.5**（n=6）；B_storm（199 会话、仪器 ON）**430.4**（n=5）；**Δ +14.9ms（+3.6%）** ⇒ **PRODUCT_PATH**，风暴/仪器只解释很小一块（推翻「大头是 E14 污染/仪器」的候选）。
- **机制**：H4 成立——终态属性在**首次 commit 已落地**（`attr_seen_at_commit` 2/2 seen）；`D_DOM` = 终态事件所在**同一长任务**内 commit 之后的剩余同步工作 + MutationObserver 投递（`t_ui` = LT 结束 **20/20**，最坏 1.0ms；`LT_dur=(commit−LT_start)+D_DOM`）。H1/H2 证伪（X1/X2 flushSync 无收益）；H3 UNDECIDABLE(n=1)。
- **承重**：`ClusterTreeTrigger.tsx:1520`（nplus=off 换 vm）+ `:1590-1596`（layout 按 vm 记忆）→ 同任务 3–4 轮整树渲染+布局；commit 后仍有 **280–333ms**（逐组件未测）。
- **修复**：未实施（停手）。F2 合并终态 fan-out 单次渲染（推荐，跨文件行为）；F1 nplus 默认 ON（441→321，部分）；F3 label/canvas 降本（module12 需重建 dist）。
- **环境**：vite 5238→5239（第三方 gsupservice 占 0.0.0.0:5238）；桥 8773→8775（他支线占用）——均未触碰他路/第三方。
- **残余**：commit 后逐组件归因、X3 因果、`seq` 全 null、clean 累计 43 会话、≥16 例/实例渲染层退化（假绿）、`cherry-write-surface.md` 无 R15 行。
- **R16**：**未启动**（门槛见报告 §4：n≥21、分臂、≤6 例/实例、seq/attr 分落盘、HTML）。

### 2.5d R15.5d F2 终态扇出合并（修复中层，2026-11-18；人类批 Q-L2）

> 报告 `test_reports/r15_5d/R15_5D_REPORT.md`；契约 `test_reports/r15_5d/CONTRACT.md`；独立复核 `test_reports/r15_5d/review/gn004.md`；台账见 `tasks.md §十一`。

- **写面**：`cherry-write-surface.md` 新增 R 组（R15）行（逐文件，s0401 = `ALLOWED`）；`ClusterTreeTrigger.tsx` 未改（设计判定不需要）。
- **红**：A_clean **n=7**，`D_DOM p50 339.2`（p95 502.89，双峰 29.3–518.7）⇒ `RED_CONFIRMED`；`D_commit p50 132.8`。n=3 首轮 p50=285.4 落在双峰之间、harness 判 `n_lt_5` ⇒ 补样到 n=7，**未挑样/未剔除/无 retry 同号**。
- **F2**（3 文件）：`runFactsBatch` 单次 notify（add-only）；`subagentTerminal` 批量路径改**单次同步收敛段**（bridge→dispatch→settle→clear，import 先发起后 await）；`useClusterTerminalFacts` localStorage 移出 updater + `factsRef` 镜像 + 值等提前 return。串行 / shared / flushSync 三路行为未改。
- **绿**：n=6，`D_DOM p50 199.7`（−139.5 / −41.1%），`D_commit p50 189.9`（+57.1）。**`NOT_GREEN`**（未 ≤100）。
- **独立复核（GN-004）**：`CAUTION`、无 HARD_BLOCK；`D_commit 劣化` 判 **`CONFOUNDED`**（green 期间 avail 6147–6385、6/12 例 `BLOCKED(resource_avail_low)`、未改段 `A_main` +39%、localStorage 窗口位移）⇒ 改记 `UNDECIDABLE`，不作产品结论。
- **语义**：6 条红线全通过（completed/unknown 未合并、`endedAt` 单调守卫未动、`noteRunIdEvidence` 仍在前、bridge detail 无 runId、保护集守卫仍在 dispatch 前、三路兼容）。
- **回归**：126 tests PASS（75 + 29 + 22）；`typecheck:web` 仅被 module12 `ClusterTreeNode.tsx:41 TS6133` 阻断（mtime 早于本轮、写面不含 modules ⇒ 非本轮引入）。
- **停手**：F2 有界有效但不充分；再降需 F1（nplus 默认值）或 F3（module12 dist）。**R16 不启动。**

## 三、三段交接（摘要，与 tasks.md 一致）

- (1) 过程：读指导书/取证/代码 → 清理旧 dev-61 → W0 五锚 → 派 W1-E1。
- (2) 状态：W0 进行中（待闸门确认）；W1 首叶进行中；其余未开始。
- (3) 结果：五锚文件 + dev-61 清理证据（`test_reports/r15/w0/**`）。

## 四、闸门包（呈上级 / 人类裁决；本中层不自行裁决）

> 证据 + 选项 + 待决问题；未裁决前按「默认处置」保持不越界。

### Q-1 cherry 写面区段授权（阻塞 W1-E2/E3、W2-S7）

- **证据**：`cherry-write-surface.md` 列名 `EurekaAgentService.ts` 的区段为 I 组（f34 终止 record 归因）、K 组（f39 逐区段：`interruptKernelSession`/`ById`、`stopGovernanceChild`、`terminateClusterNode`、global stop、F20、`buildHumanTerminalRecord`/`buildRootTerminalRecord`）、N 组（`invoke()` 门控）、P 组（`handleSubagentStart` 登记）。R15 需改的 `applyKernelBusyMirrorEvent`（3960-4200）与停止确认 fallback / 120ms 缓存邻域（~8850）**未被逐区段列名**；`ChildSessionCoordinator.ts` 亦未在表中。
- **待决问题**：R15 是否获授 `EurekaAgentService.ts`（mirror 3970-4200 + stop 确认邻域）+ `ChildSessionCoordinator.ts`（poll 区段）的**单次区段写权**（含 `__tests__/EurekaAgentService.w2BusyPush.test.ts`）？
- **选项**：
  - **A. 授 R15 单次区段令牌**（推荐）：登记进 `cherry-write-surface.md` R15 行；单写、只该区段、须红先证 + 主进程回归。
  - **B. 认定现有 K 组「F20」已覆盖**：由人类明确该解释，并允许 R15 以 f39 区段名义写（需写者归属说明）。
  - **C. 暂不授**：W1 只做模块0 侧；mirror/stop 修复与 A-2/A-3 机测延后（G1 不能闭合，W3 不得开始）。
- **默认处置（未裁决）**：C（不写 cherry）。

### Q-2 模块12 写权（阻塞 W2）

- **证据**：`cherry-write-surface.md` 组 B（f27）与 `AGENTS §4.2.1` 附注：module12 `src/domain/state.ts`、`src/view/*` 归 §4.1/f27 owner 令牌；R15 需改 `modules/模块12_集群树可视化/src/**`（节点 id、usage 历史、状态三态、ghost）。
- **待决问题**：R15 是否取得模块12 的 f27 owner 令牌（或由 f27 owner 代写）？
- **选项**：
  - **A. 授 R15 写权（逐文件列名）**：R15 单写、f27 只读避让。
  - **B. f27 owner 代写**：R15 出补丁包 + 红先证，由 f27 owner 落地。
  - **C. 暂不推进 W2**：只做只读设计与负向用例（不改产品）。
- **默认处置（未裁决）**：C。

### Q-3 `runId` 语义（W1-E1 已按 spec 执行，可回退）

- **证据**：核 envelope / TerminalView 无 `run_id`（file:line 见 §2.1）；BP-4 `run_start_seq` 为唯一 run 级锚。
- **待决问题**：确认 `runId := "rs<run_start_seq>"`；`run_start_seq=None` ⇒ run 不可判定 ⇒ 不抑制（仅去重）？
- **选项**：A 确认（推荐）；B 改为其他 run 锚（需给出字段与来源）；C 暂用 session 级（**不建议**：违反 C-10/F-3）。
- **默认处置（未裁决）**：A（按 spec 冻结执行；若否决，E1 回退到 C0）。

### Q-4 TX-7 契约漂移（不阻塞 W1，需人类定归属）

- **证据**：`test_reports/r15/w1/e1/regress/consumer/assertions.json`（4/5，`G-schema_projection_consistent` FAIL）；`public` `view_props` 含 `run_start_seq`，adapter TX 投影字段集不含（`u0_kernel_adapter.py:3407-3434`）；桥 `/state` 出口 additive 写（`u0_http_bridge.py:5277-5282`，BP-4 W17）。
- **性质**：**既有**漂移，R15 E1 未引入；但它使「schema ↔ 投影」单一真相源（rules-3 §五/§六）出现不闭合点。
- **待决问题**：R15 是否就地补 adapter TX 字段集（会动 TX 投影契约，超出 W1 范围）？
- **选项**：A 不修，登记归 BP-4 / 契约支线，走 s0601 评估（**推荐**）；B 授权 R15 扩大 E1 写面补字段（需重做红先证与契约测试）；C 由 Geass 走 s0601 正式流程。
- **默认处置（未裁决）**：A。

### Q-A（R15.5）`session.idle` 作「唤醒信号」是否允许（阻塞 F2）

- **证据**：`EurekaAgentService.ts:4500` 只让 `session.status` 更新 mirror；`session.idle` 被完全忽略 ⇒ `waitForKernelBusyChange` 在 busy-clear 上永不提前唤醒。SSE `session.status(idle)` 相对核真相滞后 0.04–7.2s。
- **待决**：是否允许把 `session.idle` **只当唤醒**（唤醒 ≠ 证据；下一拍 `pollBusy` 仍取 fresh 核快照为唯一证据，不写 busy 集、不作 idle 证据）？spec §2.1 规则 2「`session.idle` 不得成为第二真相」是否因此被违反？
- **选项**：**A** 允许（推荐，不违反「不作证据」）／**B** 不允许（A-3 只能靠降拍间隔或降 fresh RTT）／**C** 先只做 F1+F3，F2 搁置。
- **默认处置（未裁决）**：C。

### Q-B（R15.5）A-3 目标可达性

- **证据**：结构性下限 = 拍间隔 50ms + fresh RTT 6–46ms（T2）。单靠 F1（首拍 fresh）+ F3（定时器到期校正），p95 预计落在 56–96ms + 饥饿余量。
- **待决**：`post_idle p95 ≤ 100ms` 是否接受「必须同时修 F2 或重标定拍间隔」？
- **选项**：**A** 接受，F1+F2+F3 全做／**B** 只做 F1+F3，届时按实测判（可能 FAIL）／**C** 重新审视 50ms 拍间隔标定（牵动 E11 的 `AFTER_BUSY_POLLS=2` / `MAX=3` 预算）。
- **默认处置（未裁决）**：B。

### Q-C（R15.5）R16 是否启动

- **选项**：**A** 先跑 `probe_design.md §1` 四臂消融（2 实例），定位 T3 后再修、再 R16（推荐）／**B** 跳过消融，直接修 F1+F3，R16 用「干净臂 + 风暴臂」两臂分报／**C** 只交当前全分量 + 根因，R16 由主线另排。
- **默认处置（未裁决）**：C。

### Q-D（R15.5）写面登记缺口

- **证据**：`cherry-write-surface.md` 无 R15 行；`tasks.md §零.1` 有 R15 单次令牌，但 E11 落点 `:4630-4735` 超出 ②/③/④ 字面范围。
- **选项**：**A** 把 R15 行（含实际落点）补进 `cherry-write-surface.md`／**B** 认定 `tasks.md §零.1` 足够（风险：与 AGENTS §4.2.1「唯一授权清单」冲突）／**C** 由 Geass 走 s0601。
- **默认处置（未裁决）**：A。

## 五、证据指针

| 事项 | 路径 |
|---|---|
| 旧 dev-61 清理前/后 | `test_reports/r15/w0/dev61_before.json` / `dev61_after.json` |
| 停止链取证 | `test_reports/f34/r14_5/forensics/ANSWER.md` §5-§7、§10 |
| R14 W21 判定 | `test_reports/f34/r14/README_W21.md`、`w21/verdicts.json` |
| R13.5 基线 | `test_reports/f34/r13_5/report.md`、`decision.md` |
| f27 现状 | `.trae/specs/f27-agent-cluster-tree/{checklist.md:1236,tasks.md:479}` |
| cherry 写面 | `.trae/specs/s5-finalization/cherry-write-surface.md` |

## 六、R15.5e F3（2026-11-18；修复中层，停手）

### 6.1 做到哪了

- **干净红测已完成**（A_clean，fresh provision，sessions=0，F02R9B=0）：n=6 valid / 10 attempted；`D_DOM p50 **165.65**`（p95 227.22，逐值 190.4/169.2/162.1/239.5/137.7/130.1）；`D_commit p50 134.0`；`D_total p50 422.65`；`post_idle` = null（`f02r9b_instrument_off`）。器械 6/6；cleanup PASS；共享面 owner 前后一致。
- **F3 未实施**：承重文件 `view/LabelLayer.tsx` / `view/ClusterTreeCanvas.tsx` **不在 Q-2 清单**；清单内逐条评估无等效降本。判定 = `GATE_REQUIRED`。
- **独立复核（GN-004）**：`CAUTION`，无 HARD_BLOCK；确认 gate 正确；三项送达人类（dist 事实更正、判据口径冲突、D-T4 实例差 45.9ms）。

### 6.2 为什么（关键判断）

- **写面**：R15 授权是**逐文件列名**（`topology.md §4.1`）；F3 的真实杠杆（`fitCamera` 每 layout effect 无条件执行、measure deps 含 camera 对象）都在清单外。清单内的 Panel/CardModel 只能省微秒级，不能触达重布局。
- **前提**：本轮 6/6 样本的 label 布局（88.4–168.3ms）**全部落在 `D_commit` 窗口**（`label_end→label_layout` 早于 `commit`）；`D_DOM` 是 commit 之后的同任务剩余段。**F3 未必能降 `D_DOM`**；R15.5c 的「2–4 次 commit」在本轮无证据（`seq_env=no_process_env`）。⇒ 在补 per-commit 探针前，F3 的收益是猜测而非结论。
- **dist**：dev alias 指向 `src/index.ts`（`electron.vite.config.ts:157`），但 `src/domain/clusterIsoLayout.ts:3` 反向 import `../../dist/index.js` ⇒ 重建 dist **不是**纯同步动作，须评估布局实现漂移。

### 6.3 未闭合项

| # | 项 | 状态 |
|---|---|---|
| N-1 | F3 写面令牌（LabelLayer / ClusterTreeCanvas / 新测试文件） | **待人类裁决** |
| N-2 | `D_DOM` 190–200ms 的 commit 后归属（per-commit / 分段探针） | **当前不可判定**（下一轮应先做） |
| N-3 | 判据口径：绿目标 ≤100 与 harness clean band 36–100 的冲突 | **待冻结解法 + 第二证据源** |
| N-4 | 宿主/实例差 45.9ms（D-T4） | 需同实例 A/B 或逐样本配对 |
| N-5 | pre-existing `ClusterTreeNode.tsx:41 TS6133` | 归属方清理 |

### 6.4 接续入口

- 若人类授 F3 写面：先做 **per-commit/分段探针**（P2）确认 `D_DOM` 归属，再决定是否改 `LabelLayer`/`Canvas`；不要直接投入 P1 补丁。
- 若人类不接受扩写面：建议重定策略（例如评估 F1 nplus 默认值的产品决策，或在 commit 后路径上找下一杠杆），或明确接受 `D_DOM > 100` 的当前产品态。
- 全程 **R16 不启动**；不写 `current-note.md`（主线程 G2 closeout）。


## 七、R15.5f（2026-11-19；新中层，停手上报）

### 7.1 做到哪了
- 已读四锚原文（`spec.md`/`topology.md`/`tasks.md`/`checklist.md`，2026-11-19）并冻结组级契约 `test_reports/r15_5f/CONTRACT.md`（含逐项基线表）。
- P2 opt-in 分段探针 + 末端锚定 CPU profiler 已落并自测（`selftest_r155f_seg.json` `all_ok`）；RUN1（6 valid）、RUN3（5 valid prof）、RUN4（OFF 3 / ON 4）、RUN5（nplus=on，instance3 4 valid）已跑；均 F40 + 器械自检 + 清场 PASS（共享 owner 不变）。
- **修复 1 项**：`ClusterTreeCanvas.applyCamera` 新增默认 OFF `__eureka_camera_bailout`；A/B 实测 `D_DOM` p50 186.5→140.9。
- **未达成** `D_total p50 < 352.1`；`D_DOM` 最好 p50 118.2（nplus=on，cross_batch），未 ≤100。

### 7.2 为什么（关键判断）
- `D_DOM` 已可解释：commit 后同一任务内 **第二次同步 render**（app 全局），`processRootScheduleInMicrotask → flushSyncWorkAcrossRoots_impl → … → beginWork`，RUN3 中占窗口 84.7–99.3%（末端锚定 5/5 `accounted≈window`）。
- 终态属性写发生在 commit **之前**（RUN1 6/6，−14.6~−31.3ms）⇒ `t_ui` 是任务末 MO 投递，不是属性写入时刻；`D_commit` 主体是 commit 前的浏览器布局（label measure 触发）。
- 已排除/否决：`flushSync` 类（R15.5c X1/X2 无收益）；「label/canvas 降本 = D_DOM 降本」（成本在 D_commit）；相机 bail 只能解释 −45.6ms。
- 剩余主体（二次 app 全局 render）的精确第一触发点在 renderer 通知/状态扇出，需改 cherry renderer（`subagentState`/`subagentCallbacks`/`useRunningDelegatedSessions`）或翻转 `nplus` 产品默认值——均超出本轮已登记写面。

### 7.3 未闭合项
| # | 项 | 状态 |
|---|---|---|
| N-1 | `D_DOM ≤100` / `D_total <352.1` | **未达成**（D_DOM 118.2 最好 p50；D_total 342.3/358.4 仅两无离群样本） |
| N-2 | 二次 render 的精确第一触发点 | **当前不可判定**（需 renderer 通知点逐点探针） |
| N-3 | RUN5 `A_main` 离群（390.5/428.9） | 当前不可判定（单样本；非 renderer） |
| N-4 | RUN5 instance3 前 2 次重启 | 已标 `instance_restarted=true`；跨实例未合并 |
| N-5 | 写面偏离 `ClusterTreeCanvas.tsx`（Q-2 清单外） | **待人类确认**（默认 OFF、可逆） |
| N-6 | R13.5 参考集口径（118.9+190.6≠352.1） | 未解释；仅用 D_total 作硬门 |

### 7.4 接续入口
- 若批准 renderer 写面：在 `subagentState.apply` 增加「同态不通知」守卫（或把 `useClusterTreeActions.driveTo` 与 `subagentCallbacks.reconcileTerminalFromEvidence` 的重复通知合并），先红后绿，目标 `D_DOM ≤100`。
- 若接受产品默认值翻转：`__eureka_r13_nplus=on`（RUN5 已实测 D_DOM 118.2 / D_commit 96.5 / 无离群 D_total 342.3–358.4），需补 n≥21 与全分量分臂再判。
- 任一修复后按 `CONTRACT §2` 重跑 A_clean（同输入、seg+prof），再判 R16。

### 7.5 GN-004 观察（SOFT_BLOCK，已吸收）
- ses_e1049833effeGNPQOghJkP9SD5 → 	est_reports/r15_5f/review/gn004.md：无 HARD_BLOCK；数值复算一致。
- 已更正：归因具名链降级为「窗口内一次 React render ≥75.8%；入口 c01=performWorkUntilDeadline 79.8%，其余 4 例 PRSIM 53.6–62.0%」；终态属性写早于 commit = **5/6**；ccounted≈window 为覆盖检查（不独立于映射假设）；current-note.md mtime 00:53 非本轮写入（内容无 R15.5x）。
- 写面偏离维持上报；GN-004 反馈为输入，不构成闭合。

## 八、R15.5g（2026-11-19；A 通知去重 / B nplus 默认 ON；R16 BLOCKED）

### 8.1 做到哪了
- 四锚已读（spec/topology/tasks/checklist 原文，2026-11-19）；冻结 `test_reports/r15_5g/CONTRACT.md`。
- 写面追认：`ClusterTreeCanvas.tsx` 纳入 R15 §4.1/§4.1a；`cherry-write-surface` 补行 S。
- A：`subagentState.apply` 投影同态不 notify；`reconcileTerminalFromEvidence` 合并进 `driveTo`。红→绿：`redfirst/A` → `green/A2`（52/52）。
- B：`isR13NPlusEnabled` 缺省 `false→true`（Canvas / LabelLayer / ClusterTreeTrigger）。红→绿：`redfirst/B` → `green/B`（4/4）；module12 N+ 回归 + typecheck PASS。
- C：`useRunningDelegatedSessions` 订阅回填选择器化。红→绿：`redfirst/C`（renders 1→2）→ `green/C`（15/15）。
- RUN6（A+B+C，offset 67）：clean n=7 `D_DOM p50 131.2` / `D_commit 127.8` / `A_main 121.5` / `B_render 259.5` / `D_total p50 424.7`；storm n=5 `D_DOM p50 140.8` / `D_commit 140.8` / `A_main 152.5` / `B_render 269.4` / `D_total p50 419.9` / `post_idle p95 70.4`。cleanup 均 PASS。

### 8.2 为什么（关键判断）
- A 只减少「订阅方投影不变」的 fan-out；成功路径 4→2，失败/取消短路径次数不变。**A 对终止主路径的收益不能由代码推断**。
- B 默认 ON 相对强制 OFF：clean `D_DOM 160.6→147.25`（−13.35）；C 再降到 `131.2`（−16.05）。**B/C 有界有效，但不充分**。
- `D_total p50` 未达 352.1 的主因是 `A_main` 离群（clean 367.6；storm 150–163），疑似共享核/实例负载，非本轮 renderer 改动。
- R16 按「A+B(+C) 达标后启动」门槛停手；`post_idle p95 70.4` 已 PASS，但不足以单独启动。

### 8.3 未闭合项
| # | 项 | 状态 |
|---|---|---|
| R15.5g-1 | `D_DOM 131.2 / 140.8 > 60` | **未达成** |
| R15.5g-2 | `D_total p50 424.7 / 419.9 > 352.1` | **未达成**（clean 2/7 达标） |
| R15.5g-3 | `A_main` 离群 | 主导 p50；待归因 |
| R15.5g-4 | C 收益 −16.05 | 有界有效，不充分 |
| R15.5g-5 | A 的独立效果未消融 | UNDECIDABLE |
| R15.5g-6 | R16 | **未启动（门槛）** |
| R15.5g-7 | GN-004 独立观察 | 未拉起 |

### 8.4 接续入口
- 先查 `A_main` 离群（隔离共享核/实例负载；同 clean 配置 6 例）；若回到 ~119，`D_total` 可接近 352.1。
- 或人类接受当前产品态并重定门槛；或显式授权覆盖门槛直接跑 R16（n≥21、分臂、≤6 例/实例、post_idle p95≤100）。
- `current-note.md` 仍由主线程 G2 closeout 写；本中层不写。