# f34 · Subagent 无响应仲裁 · 证据面（checklist.md）

> **V10.3 冻结覆盖（2026-10-23）**：旧“父会话 user 消息命中”证据不得再作为通过；终态证据必须满足 `user_messages_added=0` + 结构化 tool_result + 终态可证。**H1=A / H2=E（原子终止帧 = 单条 `TerminalRecord`，父级 terminal 投影）/ H4=A（仅 root 自身 continuation 例外）已裁。** f34 final 仍待真机窗口/人类门。**R0-M13 修订包已交付（G0-r2）；GN-004 阻断 P0/P1 修复批已落、待复审；R0-M13 已闭合（警示放行级）；R1~R5 未启动**。见 [W1-β 波次重排](file:///d:/eureka_agent/.trae/documents/20261023_模块0_V10.3冻结与W1β波次重排.md)。

> **M13 覆盖（2026-10-23 已裁；G0-r2 修订批同步）**：终止语义 = 单条 **`TerminalRecord`**（`frameId / idempotencyKey / targetSessionId / parentSessionId / scope / affected / actor / state / cause / requestedAt / confirmedAt / evidence / note? / tags? / reasonCode?`），载体 = **`ClusterTerminateResult.record`**；M2（task error/tool_result）/ M3（后台 task-result continuation）/ M4（terminate IPC）/ M9/M10（事件/状态）均为**同一 record 的投影**；C2/C3 **不再分 frame/receipt 两套**；`parentProjection` 常量（`userMessagesAdded=0` 等）**下沉为测试断言，不作 schema 字段**；**UI 单步 terminate（一次携带 `note/tags/reasonCode`），不再第二步 `sendParentMessage`**；`subagent_state` **不加** `cause`，`subagent_signal` **不加** terminal。（本文旧称「原子终止帧」= 单条 `TerminalRecord` 的同义表述，不另有独立 frame/receipt 语义。）

> **H4=A（措辞修正）**：仅 root 自身 continuation 可以走 user message；**禁止 child→parent 的裸 user prompt；允许结构化 terminal projection / tool_result / frame**。M3 后台注入必须是 kernel 生成的 task-result continuation（`synthetic:true` + `taskResult:true` + `frameId`），不是 child→parent 裸 prompt。

> **锚位**：f34 四锚之「证据面」；判据↔证据**双向覆盖**（无漏无余）。
> **依据**：`spec.md`（C-f34-*）+ `ledger/B0_design.md` v7 + `ledger/v3/tests.md`（superseded，见 `tests_v6_delta.md`）。

---

## 一、闭合判据 ↔ 证据

| 判据 | 内容 | 证据形态 | 承载 WP |
|---|---|---|---|
| C-f34-1 | 设计定稿（B0 v7）经 GN-004 十三审警示放行 + 人类批准 | 审查记录 + 人类裁定 | W1 |
| C-f34-2 | 改核 **K-1~K-11** 落地（逐项 [V] 留痕）+ 契约变更（s0601） | 变更档 + 契约测试 | W2/W3 |
| C-f34-3 | 双通道全绿（含 case A/B/C + 多级嵌套 + 父等待不误伤 + 自扰不计 + 根策略） | `test_reports/f34/**` | W6 |
| C-f34-4 | 复刻解脱（主线程/根可被解脱，不再无限级联） | 复验证据 | W6 |
| C-f34-5 | 锚点登记（本支线四锚 + current-note） | 锚点 diff | W1 |
| C-f34-E-1~4 | eureka 侧设计/实现/双通道/复刻 | `ledger/**` + `test_reports/f34/` | W4/W6 |
| C-f34-D-1~4 | 本工程侧设计/实现/双通道/复刻 | 同上 | W5/W6 |
| C-f34-耦合 | F34↔F27 接口冻结（M2）+ f27 B6 接入 | 契约 + f27 ack | W7 |

> **H4 正面允许（M13 口径）**：结构化 terminal projection / tool_result / frame 不算违规；仅裸 child→parent user prompt 违规。

## 二、检查点

| CP | 内容 | 状态 |
|---|---|---|
| CP-f34-0 | B0 设计十三审警示放行 + 人类批准 | **已闭合（2026-10-20 人类批准）** |
| CP-f34-1 | 改核 + 契约落地 | **已闭合（2026-10-22 核重建 0.0.0-dev-202610211805）** |
| CP-f34-2 | 双通道全绿（E/D 分线） | **未闭合**：T1/T8 真机通过；T2/T3 的父 fallback prompt = [V10.3 失效] 违规证据，**H2=E 原子终止帧父投影待 R2-4**；root auto 真实（H4=A 窄例外）仍当前不可判定 |
| CP-f34-3 | 接口冻结（M2）+ f27 B6 | **已闭合（B6 真机）** |
| CP-f34-final | W1-β 联合收口 | **未闭合** |

## 三、测试计划（双通道 · 详见 `ledger/v3/tests.md`）

- **通道 A**（受控注入）：A-01 冻结触发 / A-02 父等待活跃子不触发 / A-03 活跃长任务 / **A-03b 静默长工具（⑰）** / A-04 词表对齐 / A-05 多级嵌套 / **A-07b awaiting_human 自身+祖先不仲裁** / A-06 idle / A-07 awaiting_human / A-08 检测器自死→新鲜度红 / A-09 abort 无效 / **A-10 subtree 作用域（deepest eligible）** / A-11 结构化原因 / A-12 被阻塞父上报 / A-13 长期活跃子树告警不杀 / A-14 窗口边界 / A-15 桥不可达独立性 / A-16 DB 兜底盲区 / **A-N6 retry 计无活动** / **A-N7 特批自填+审计留痕**。
- **通道 B**：case A（bash 管道持有）/ case B（并行 task + 子 21min 不误杀）/ case C（单 task error）/ 多级嵌套。
- **红先证双向** + **器械自检** + **根：普通级不终止根 / 严格级（连续 3×window 无活动且无 in-flight part）→ 提示 + 自动终止 + 自动起搏** + **短窗 30~60s/层 ≤5min**。

> **注**：A-03b/A-07b/N6/N7 等判据以 **`ledger/v3/tests_v6_delta.md`** 为对照源（`tests.md` 已标 superseded），实施期据其机判化。

---

*文件：`checklist.md`｜2026-10-19 v1*


---

## 四、2026-10-21 C-5 / F34-E 执行更新

| 项 | 状态 | 证据 |
|---|---|---|
| C-5 统一模型（卡死→终止→父信号→逐层上判；与 f27 同构） | **已对齐并落档** | .trae/documents/20261021_模块0_W1β裁决回执与C5统一模型.md §二 |
| F34-E fake 核/SSE 实现 | **GREEN（10 passed）**：子终止+父 task part、逐层上判、一静默一完成、根续跑 prompt、非 eureka 排除、awaiting/长任务不终止、旧父 fallback 成功/失败/耗尽单测（历史路径；H2=E 后生产改原子终止帧） | modules/模块0_核适配层/f34_eureka_guard.py + test_f34_eureka_guard.py + test_reports/f34/f34e/REPORT.md |
| F34-E 真实 MDLT（子链） | **通过（T1/T2）**：真实 eureka + task 子代理 + bash sleep 300；guard 15s 窗口判 hung，子终止 idle，父 task part 收到 cancelReason；父模型自动 retry（另案清理） | `test_reports/f34/f34e/live/REPORT.md` + `verify.json`（ok=true） |
| 主进程优先动作（C-2-B） | **通道 A 已实现**：主进程 loopback action server + guard 优先/降级；8 TS passed + 17 Python passed；真实主进程优先链待跑 | `20261021_模块0_F34E主进程动作桥.md` + `test_reports/f34/f34e/main_action/**` |
| 根起搏真实路径 / 完美重投 / f27 仲裁消费 | **未闭合** | root repacing 本轮 `--no-repacing`；完美重投仅内注；f27 B6 未接 |


- **2026-10-21 凭据根因更正**：`Cherry-deepseek.apiKey` 带前导空格（36→35）导致核 401；trim + F4 reload 后真实 eureka 返回 `EUREKA-4096`。

---

## 五、2026-10-22 W1-β 真机动作链补充

| 项 | 状态 | 证据 |
|---|---|---|
| F34-E 真实 child 仲裁 + 主进程终止 | **通过**：window 8000ms；arbitrating/terminated；main_action_ok；terminatedBy=cherry_main_action；UI B6 terminated | test_reports/f34/f34e/b6_live/REPORT.md §1 |
| F34-E 父自动 retry（T8） | **通过**：终止后 UI 出现新 running 子；父 task 收到 cancelReason | 同上 §1 |
| F34-D 真实 direct-kernel | **通过**：terminatedBy=f34d_hang_guard；confirmed；deliveredToParent | 同上 §3 |
| F4 真实留言 | **[V10.3 失效] 违规证据，非通过**：父 kernel user 消息命中与 V10.3 零 user message 冲突 | 同上 §2（历史） |
| F34 root auto-repacing 真实 | **仅 fake provider 故障注入，不是真实模型路径**；**H4=A：仅 root 自身 continuation 例外，synthetic + 继承 originInputId**；真实样本仍缺 | `root_auto/**` |
| T2/T3 真实多级 | **旧口径通过；V10.3 未通过（父 fallback 违规，待 R2-4；T2 证据缺口）** | `t2_essay/**`、`t3_nested/**` |

- C-f34-3 旧口径机器闭环覆盖 T1/T2/T3/T8；**T2/T3 父 fallback 违规待 R2-4，root auto 仅 fake provider 不能判真实通过**；f34 仍不闭合因人类 final 与真实 root auto 证据缺口。

## 六、2026-10-22 H1/H2/root-scope 回修

| 项 | 状态 | 证据 |
|---|---|---|
| H1 `task.ts` interrupted 文案 | **修复并通过真机**：新核 `0.0.0-dev-202610211805` 父 task error=「was cancelled (reason=interrupted...)」；`task.test.ts` 30 pass | `b6_live/REPORT.md` §5 |
| H2 stream zero-frame / reconnect seed | **修复**：`readyAtMs`+`framesSinceConnect` 前沿；`test_stream_connect_without_frame_cannot_terminate` + 28 logic / 36 D regression / 17 E 全绿 | `f34_hang_guard.py` |
| F34-D d3 root scope | **通过**：显式 root 只终止本树；d2 跨 root 误杀已修 + 单测 | `d3_live/events.jsonl`；`test_root_session_id_filters_out_other_roots` |
| Root auto-repacing | **仅 fake provider 故障注入**：root kernel user 消息含 continuation；**不是真实模型路径，不能判通过**；**H4=A：仅 root 自身 continuation 例外，synthetic + 继承 originInputId** | `root_auto/summary.json` / `root_auto/events.jsonl` |
| T2/T3 真实多级 | **历史失败轮**：T2 直接 bash harness 中 B 的输出未形成 stream 活动，被 tie-break 选中；该轮不作绿。有效证据见 §八/§九 `t2_essay`/`t3_nested` | `b6_live/REPORT.md` §8/§9 |
| **T2 真实双叶（2026-10-22 02:27 重跑）** | **旧口径通过；父 fallback prompt = [V10.3 失效] 违规证据**：A/B 行为本身有证据；**H2=E 要求父级只收原子终止帧的 terminal 投影，不能走 `parent_notification_fallback`**；R2-4 重跑 | `b6_live/REPORT.md` §8 + `t2_essay/{events.jsonl,heartbeat.json}` |
| **T2 证据缺口** | 决策 tick 无「stream 已连接」过渡事件（前两 tick 为 blind fail-closed）；健康度靠 `frames=256` 推断 → 改进项 = guard 落连接/断开事件。不改变本轮红绿（A 静默 45.396s / B 持续产出均有独立证据） | 同上 §8 器械自检 |
| **T3 真实多级（2026-10-22 02:31）** | **旧口径通过；父 fallback prompt = [V10.3 失效] 违规证据**：depth2 终止/恢复行为有证据；**H2=E 要求父级只收原子终止帧的 terminal 投影，不能走父 fallback**；R2-4 重跑 | `b6_live/REPORT.md` §9 + `t3_nested/{events.jsonl,heartbeat.json}` |
| **T3 证据缺口** | 父 task part 结构化原因仍为 `interrupted/0`（H1 遗留）→ 父收 fallback 文本而非 F34 结构化信号；H1=A/H2=E 后由 R2-4 改为原子终止帧 terminal 投影 | 同上 §9 / §5 |

- **C-f34-3 的真实子链已覆盖 T1/T2/T3/T8/root auto**（root 用 fake provider 故障注入）；T2 决策 tick 有 stream 推断缺口，需登记但不掩盖 A 静默 45s/B essay 活跃。**f34 支线仍未人类闭合/final。****（2026-10-22 02:31：T2/T3 旧口径证据已补但父 fallback 违规、待 R2-4；root auto-repacing 真实仍缺。）**

---

## 七、2026-11-01 W1-INFRA 前置核查与 root-auto 口径（append-only）

> 本叶：GL-S5-W1-INFRA / f34 叶；**全离线**（未启 dev、未连 CDP、未跑 live、未启停核或桥、未改产品代码）。
> 变更档 = `.trae/documents/20261101_模块0_f34_W1Live前置核查.md`；可执行前置清单 = `test_reports/f34/w1/LIVE_PREREQ.md`。

### 7.1 root-auto 口径（人类批#2 裁决 #5，原文）

> 「f34 root-auto | **正式登记「fake 不代 → 当前不可判定」**；W1 同窗只做 T2/T3，root-auto 留 S5 残余」
> —— `.trae/documents/20261101_模块0_S5W1启动与批2裁决.md` §二 第 5 行。

- **登记结论**：root-auto 真实路径 = **当前不可判定**；`test_reports/f34/f34e/b6_live/root_auto/summary.json`（`syntheticContinuationMarked=false`）属 **fake E-d**，**不得**计入任何绿判定，**不得**据此宣称 H4=A 真机成立。
- **W1 同窗范围** = **仅 T2 / T3**；root-auto 及「root 自动起搏真实样本」移出本窗，留 S5 残余。

### 7.2 W1 同窗三值

| 项 | 三值 | 依据 |
|---|---|---|
| R2-4 离线段 | **已闭合（离线段）** | `w0/R2-4_OFFLINE.md` §一/§二（静态复算 RC=0 / guard 37 passed / eureka 23 passed / main action 20 passed） |
| T2 真机 | **当前不可判定** | 本轮未执行；且共享核 4096 当前无监听（`Get-NetTCPConnection` 空；lease `pid=16972` 不存在、`state=degraded`） |
| T3 真机 | **当前不可判定** | 同上；另历史两轮 T3 因 `precondition_nested_parent` 未满足判 undecidable |
| root-auto 真实路径 | **当前不可判定（fake 不代）** | 裁决 #5 + §7.1 |
| C-f34-3（双通道全绿） | **未达成** | T2/T3 真机 + root-auto 缺位 |
| CP-f34-2 | **未闭合** | 同上 |

### 7.3 缺口（本轮只读核查新增/确认）

| # | 缺口 | 性质 | 处置入口 |
|---|---|---|---|
| G1 | 运行期部署态未确认（M2/M3 仅源码在位） | 阻塞进窗口 | `LIVE_PREREQ.md` §3（先判 4096 监听 → lease → `GET /` version → record 样本） |
| G2 | 共享核当前未运行 | 阻塞进窗口 | 需人类窗口 + `cross-branch-coordination`（禁自行起核） |
| G3 | T3 判据口径易混用 | 判据缺陷风险 | `cancel-reason.ts:66-71` 闭集：`human→cancelled+human_terminated` / `guard→failed+arbitrated` / `subagent→cancelled+arbitrated`；**先声明驱动方式再套判据**（`LIVE_PREREQ.md` §6 T3-4） |
| G4 | T2 决策 tick 无「stream 已连接」过渡事件（历史缺口） | 证据可读性 | guard 增记连接/断开过渡事件（本轮不改代码，登记为后续项） |
| G5 | 无 f34 专用 live 执行器 | 资产缺口 | 事实执行器 = `test_reports/f27/r9/t3t5/probes/v4_probe.py`（`--case f34_t2\|f34_t3`，只读引用） |

### 7.4 进窗口判定条件（全部满足才可进 live）

1. §1 窗口协同：与 f27 R9 / f36 W6 错峰 + 对方显式 ack + 不启停共享核/桥；
2. §2 offset 实例：三口实测 FREE + 登记领用 + CDP ≠ 9333（禁 baseline 作前置门）；
3. §3 部署态：4096 有监听 **且** 版本可读 **且** 一次真实 terminate 的 `record.frameId` == 事件 `terminal.frameId`；
4. §4 短窗口实测：`heartbeat.config.windowMs == 8000`（非 900000）+ guard 在 `deadline_s`/`max_iterations` 有界退出 + 无残留 PID；
5. §8 红先证 + 四类器械自检齐备（未齐 → 只能「当前不可判定」）。

> **本登记不宣称 f34 闭合、不宣称 T2/T3/root-auto 通过。**

---

## 八、2026-11-02 W1-INFRA · 窗口申请单登记（append-only）

> 本叶 = GL-S5-W1-INFRA / f34「窗口申请单」叶；**全离线**（未启 dev、未连 CDP、未连 4096/8770、未启停核/桥/guard、未跑 live、未 git 写）。变更档 = `.trae/documents/20261102_模块0_f34f36_W6窗口申请.md`。

### 8.1 产出路径

| 件 | 路径 | 性质 |
|---|---|---|
| 窗口申请单 | `test_reports/f34/w1/WINDOW_REQUEST.md` | **未执行**；一页；待授权 |
| 运行中核 M2/M3 只读确认方法 | `test_reports/f34/w1/KERNEL_M2M3_READONLY_METHOD.md` | 方法（含命令模板与诚实边界） |
| 前置补记 | `test_reports/f34/w1/LIVE_PREREQ.md §12` | 更正 §0「核未运行」旧口径 |

### 8.2 申请范围（本单只申请，不执行）

- **共享核 4096：只读 attach 消费**；**共享桥 8770：只读观测**；1 个 offset dev 实例（建议 **24**，三口实测 FREE）。
- **不申请**：核重启/替换、桥重启/替换、lease 切换、baseline 9333/5173/23333。
- 窗口内动作边界 = 起/停**自有** offset 实例与**自有** guard、发提示词、只读库/日志；越界重新请示。

### 8.3 运行期复核（2026-11-02 只读，仅更正事实）

| 项 | 实测 |
|---|---|
| 4096 | 在运行：owner **34132**，parent 8348（kernel_guardian），cmdline 指向 dist `opencode.exe serve --port 4096` |
| 运行中核构建 | **`0.0.0-dev-202610240406`**（dist `package.json` + exe 176,447,488 B / 2026-10-24 12:07:24） |
| lease | `state=ready` / `actualPort=4096` / `pid=34132` / `guardPid=8348` / `adopted=false` / `generation=2` / `asOf=2026-11-02T20:13:34+08:00` |
| 8770 | 在运行：owner **12320** |
| 核库落点 | **`opencode.db`**（运行期库）；`opencode-dev.db` 自 2026-10-29 起无新数据 |
| M2/M3 运行期 | **当前不可判定**（抽样：21 个最近会话 4316 parts + 21 个 terminate/cancel 主题会话 ≤800 parts/个，0 条结构化记录；非全库扫描，边界见方法档 §1.6） |
| 资源 | `avail ≈ 10497MB` ≥ 6144 |

### 8.4 授权与执行责任

- **待 D5 第二段授权**（人类裁决）；未获授权不得开窗。
- 执行责任人 = **GL-S5-W1-INFRA 派出的执行叶**（本叶不自执行、不自报台账 ID）。
- 授权后执行口径 = `WINDOW_REQUEST.md §3`（命令）→ `§4`（机判）→ `§5`（回滚）；M2/M3 门 = `KERNEL_M2M3_READONLY_METHOD.md §2/§3/§4`。

### 8.5 三值（不变）

| 项 | 三值 | 说明 |
|---|---|---|
| T2 真机 | **当前不可判定** | 未执行；仅环境前置由「核未运行」更正为「核在运行」 |
| T3 真机 | **当前不可判定** | 同上 |
| root-auto 真实路径 | **当前不可判定（fake 不代）** | 仍留 S5 残余（§7.1） |
| M2/M3 运行期部署态 | **当前不可判定** | 版本号可确认，但无运行期样本；**不得据版本号判绿** |
| C-f34-3 / CP-f34-2 | **未达成 / 未闭合** | 不变 |

> 本登记**不宣称 f34 闭合**、不宣称 T2/T3/root-auto/M2/M3 通过；仅登记「申请单已成文、待授权」。


## 九、2026-11-02 W1 真机窗口执行结果（append-only）

> 执行叶：GL-S5-W1-INFRA / f34「共享面窗口执行」叶。窗口 2026-11-02 22:46–23:16，零停机：只读 attach 4096 + 观测 8770 + offset 24。证据根：`test_reports/f34/w1_live/**`；执行记录：`.trae/documents/20261102_模块0_f34_W1Live执行记录.md`。

### 9.1 共享面前后（逐字一致）

| 项 | 前置 | 后置 | 一致 |
|---|---|---|---|
| FreePhysicalMemory | 8,118 MB | 10,936 MB | — |
| 4096 owner | 34132 | 34132 | ✅ |
| 8770 owner | 12320 | 12320 | ✅ |
| lease | ready / 4096 / 34132 | ready / 4096 / 34132 | ✅ |
| offset 24 三口 | FREE | FREE（5197/9357/23357） | ✅ |

### 9.2 三值（本轮）

| 项 | 三值 | 说明 |
|---|---|---|
| T2 真机 | **当前不可判定（部分达成）** | T2-4/5/6/7 绿；T2-1/2/3 因未起 guard 缺项 |
| T3 真机 | **未闭合 / 红（T3-5）** | T3-0/3/4/6 绿；T3-5 后代 C1/C2 仍 running；T3-1/2 缺项 |
| M2 运行期 | **生效（human 路径，观察）** | 五字段 + `trm_` + 闭集合法；核库 record 与渲染层事件同帧 |
| M3 运行期 | **当前不可判定** | 近 3 天 `taskResult:true` 0 条 |
| root-auto | **当前不可判定（W1 同窗不做）** | fake 不代 |
| C-f34-3 / CP-f34-2 | **未达成 / 未闭合** | 不得宣称 f34 闭合 |

### 9.3 关键证据

- `test_reports/f34/w1_live/99_closeout/SUMMARY.md`、`machine_judge.json`
- `T2/v4_f34_t2_20261102_230807.json`（verdict=observed；8/8 自检；零父 user）
- `T3/v4_f34_t3_20261102_231222.json`（verdict=observed_partial；T3-5）
- `01_kernel/m2_projection.json`、`m3_scan.json`
- `02_selfcheck/selftest_v4.json`（28 proofs，red/green 全 pass）

### 9.4 未闭合项

1. T2 guard 三环（heartbeat/stream/arbitration）证据缺失——需起 `f34_eureka_guard.py` 后重跑。
2. T3-5 在途孙会话未被终止（C1/C2 仍 running）——产品红候选，需缺陷裁决。
3. M3 无样本——需真实 background task-result continuation。
4. 探针 id 空间缺陷（kernel `ses_*` 传入 DOM-keyed judge）——已登记器械假红，不改判据。
5. 申请单 api 端口笔误：实际 23357（非 23557）。

---

## 十、2026-11-02 T3-5 根因调查（只读；登记）

> 全文：`test_reports/f34/w1/T3-5_ROOT_CAUSE.md`。性质：只读 / 不改判据 / 不改闭合条件。
> 操作纪律：未改产品、未启停进程、未连核 4096 / 桥 8770、未杀会话、未 git 写。

### 10.1 结论

| 项 | 结论 |
|---|---|
| 主因 | **(c) 判据-驱动不匹配 / 判据过严**：T3 用 UI 默认 `scope=node` 驱动（产品契约 = 「仅终止该节点」：`NodeActionPanel.tsx:57-58` / `TerminationModal.tsx:64-74`），T3-5 却判 subtree 级「后代全部终态」；且 T3-1/T3-2 依赖 guard 事件，本轮 guard 未起。 |
| 次因 | **(a) 投影缺口**（归属 f27/cherry 协调器/模块12，非 f34 guard）：核已级联 abort 后代，但 node scope 不发后代终态帧 → renderer `subagentStateRegistry` 仍 running。 |
| 排除 | **(b) 核能力缺口**：核 `abort` 本就递归取消后代（`session.ts:946-992` / `run-state.ts:97-121`），已实证发生。 |

### 10.2 关键证据（复算）

- DB：C1/C2 assistant `MessageAbortedError`，`completed=1793632341799 / 1793632341805`（2026-11-02T15:12:21.799Z / .805Z）；目标 terminal `confirmedAt=15:12:21.751Z`。
- 日志行 1592277-1592280：`cancel C1` / `cancel C2` / `error=Aborted` ×2。
- B 的两条 `task` part `status=error` + `cancelReason.terminal.frameId=trm_81a452ce-6ff9-409f-9593-aa08d8e70767`。
- 「parts 3/3」= 无 tool part 的 abort 形态，不是「仍在跑」。
- `terminal_events` 仅 3 条 human/node，无 C1/C2；DOM `data-state=running`。

### 10.3 T3-5 判据结论

- **T3-5 应改判**（当前形态在 node 驱动下不可成立），但属**判据/驱动修正**，需人类裁决；本叶**未改**判据、**未改** spec 闭合条件。
- 对 f34 闭合判据的影响：**T3-5 不应直接判产品红/阻断 C-f34-3**，应记「判据待裁决」；若人类认定「node 终止必须让后代进 UI 终态」，则转产品需求（f27/cherry 变更档），不由 f34 自身闭合。

### 10.4 待人类裁决选项（不改，仅列）

| 选项 | 改动面 | 授权 |
|---|---|---|
| 1a 起 guard 驱动 T3（与 T3-1/T3-2 自洽） | 测试/驱动面（`LIVE_PREREQ.md §6` / `v4_probe.py`） | 人类裁决（改判据） |
| 1b 保留 UI node 驱动，后代改判核执行终止 | 同上 | 人类裁决（改判据） |
| 2 node 终止后为核已 abort 的后代补终态投影（可复用 `stopSessionCascade`） | f27/cherry（`EurekaAgentService` / 模块12） | 人类 + f27 授权 |
| 3 E-1 非递归 abort 透传（`CancelOptions.recurse` 已存在，路由未透传） | 核（`handlers/session.ts` 等） | **V2 核授权** |

### 10.5 三值（不变）

- T3 真机：仍 **未闭合（T3-5 判据待裁决）**；本条为归因澄清，不把「当前不可判定/待裁决」偷换为「已闭合」，也不据此闭 f34。
- T2 / M3 / root-auto / C-f34-3 / CP-f34-2：维持 §9.2 原判。

### 10.6 未闭合项（新增，不删旧项）

| # | 项 | 状态 |
|---|---|---|
| N6 | T3-5 判据改判（1a/1b） | **待人类裁决** |
| N7 | node 终止是否补后代终态投影（选项 2） | **待人类裁决** |
| N8 | T3-1/T3-2 需 guard 驱动补跑 | **缺项未补** |

---

## 十一、2026-11-03 T2 带 guard / T3 严格复验（执行尝试；未进入用例）

> 全文：`test_reports/f34/w1_live/SUMMARY_GUARD.md`。性质：live 尝试 + 共享面事故取证；**未执行 T2/T3、未启动 guard**。

### 11.1 结果（三值）

| 项 | 三值 | 依据 |
|---|---|---|
| T2 三环 / 全链 | **当前不可判定** | 共享核 4096 于执行前中断（00:50:02 degraded）；guard 未启动 |
| T3 严格路径 | **当前不可判定**（**非产品红**） | 同上；无 live 案，观测动作未发生（§4.13） |
| M2 / M3 样本 | **当前不可判定** | 本窗口无终止样本 |
| 器械离线红先证 | **已闭合** | `v4_probe.py --selftest-judge` = ok=true（28 + common 17） |

### 11.2 关键事实

- offset 23 的 **CDP 9356 被 `gsupservice.exe`(5872) 占用**（EACCES 13）→ 按 §4.15 真阻塞②改领 **offset 26**（5199/9359/23359），未占 offset 24。
- 共享核 **34132 失活 → guardian 5 次 respawn 被 spawn gate 拒（avail 3684–4643 < 6144）→ 本叶停自有 dev 后于 00:56:16 恢复（新 pid 32628 / generation 3）**；8770 owner **39560 前后不变**。
- 本叶对 4096/8770 **仅只读**；未重启/停止/替换共享面；未 kill 非自有进程/会话（含上一轮 C1/C2）。
- 共享核 `configHash` 由 `cd708158…` → `2618d301…`（**非本叶写入**，登记待共享面 owner 确认）。

### 11.3 未闭合项（append，不删旧项）

| # | 项 | 状态 |
|---|---|---|
| N9 | T2 三环 + 全链（guard 短窗口） | **未执行 → 当前不可判定**；需以新基线 owner 32628 重开窗口 |
| N10 | T3 严格路径（guard 驱动，后代终态） | **未执行 → 当前不可判定**；不放宽判据 |
| N11 | 共享核中途崩溃 + spawn gate 拒绝恢复 | **已由 guardian 恢复**；根因未定（资源压力相关） |


---

## 十二、2026-11-03 T2 带 guard / T3 严格路径（重试 · 本轮结果）

> 全文：`test_reports/f34/w1_live/retry_20261103/SUMMARY.md`；变更档：`.trae/documents/20261103_模块0_f34_T2T3重试.md`。

### 12.1 结果（三值）

| 项 | 三值 | 依据 |
|---|---|---|
| T2 三环（heartbeat / stream / arbitration） | **已闭合** | guard_t2b：activity_events=2379 / frames=4880 / kernelSource=lease；arbitration terminated confirmed=true |
| T2 全链（frameId 同值 / 父 user delta=0 / human 终止） | **已闭合** | probe 013028 observed；frameId trm_a10f8c7e… 同值；parent/root delta=0 |
| T3 严格路径 | **未闭合** | T3-5 窗口内后代 running（窗口后收敛）；T3-1/T3-2 缺环；T3-0 descendant_count=1<2 |
| M2 | **生效（human 路径）** | 两份采样 (human,cancelled,human_terminated) 合法 |
| M3 | **当前不可判定** | 无 taskResult=true 样本 |
| 共享核 | **中途 respawn（非本叶）** | 01:25:21–44，32628→40016 / generation 4；8770 39560 不变 |

### 12.2 关键事实

- offset 26（5199/9359/23359）领用→释放；单 dev + 单 guard（同时）；全部无窗。
- 资源门：spawn 前 11399MB，执行中最低 6730MB，**未触发 <6144**。
- 器械修正：`R9_CHERRY_DB` 指向 dev-26 agents.db；guard `--event-path /event`；先 neutral 轮使 UI phase 回 idle。
- 清理：guard 精确 PID 停止；dev-26 精确 PID 逐个停止；三口 FREE；未触碰他线进程/会话。

### 12.3 未闭合项（append，不删旧项）

| # | 项 | 状态 |
|---|---|---|
| N12 | 本轮核中断（01:25:21–44，32628→40016，generation 4） | **事故登记，根因未定**；本叶停手 |
| N13 | T3-5 判据时间窗 vs 投影收敛（窗口内 running / 窗口后 succeeded） | **待人类裁决**（与 N6 同域） |
| N14 | M3 `taskResult=true` 无样本 | **当前不可判定** |
| N15 | `R9_CHERRY_DB` / UI phase / 子代理复用：器械时序事实 | **已登记**（不改判据） |

---

## 十三、2026-11-03 GN-004 复审否决 T2「已闭合」（append-only 口径更正）

> **审查** = GN-004 `ses_e62a5bb8cffeEAA3cVceI1HU5p`（只读独立复审 `test_reports/f34/w1_live/retry_20261103/**`）。
> **结论 = 阻断（BLOCKED）**：**不接受 T2「已闭合」**；T3「未闭合」诚实成立。

### 一、口径更正（**本节覆盖 §十二 的 T2 结论，原文保留**）

| 项 | §十二 原登记 | 复审后现行口径 |
|---|---|---|
| **T2** | 已闭合（7 环绿） | **未闭合 / 当前不可判定** |
| T3 | 未闭合 | 未闭合（不变） |
| M2 | 生效 | 生效（human 路径；不变） |
| M3 | 当前不可判定 | 当前不可判定（不变） |

### 二、阻断理由（逐条，证据在 `retry_20261103/**` + `opencode-dev.db` 只读复算）

1. **七环跨运行拼接**：T2-1/2/3 来自 `guard_t2b`（target `ses_e62af1132…`，01:31:46），T2-4/5/6/7 来自 probe（target `ses_e62b0292…`，01:30:23）——**不同目标、不同驱动、相差 83s**，不构成同一 case 的七环。
2. **T2-6 直接反证**：守卫 `parent_notification_fallback`（01:31:48.785）向根会话 `ses_e62b5ce91…` 注入裸 user message `msg_19d513a77001FKL7adL3DP`（`synthetic=None`），根 user 行 **5→6（+1）**；probe 的 `4→4` 测于 01:30:12，早于守卫仲裁，不能覆盖。
3. **T2-4 不可求值**：守卫 arbitration `result` **无 `terminal` 字段**（`recordAbsent=true`）；真实 record `trm_67f1cbc4…` 未进事件；叶引用的 `trm_a10f8c7e…` 是人类 UI 路径的 renderer↔kernel 同值，非「record↔event」。
4. **守卫目标缺渲染层终态与守卫侧自检**（T2-5/T2-7 均只覆盖人类目标）。
5. **T2-2 字面判据字段不存在**（`heartbeat.stream.mode` / `stream.kernelSource` 在 schema 中无；`kernelSource` 在顶层，`mode` 无）。

### 三、产品红候选（P1，须登记并交人类）

- **H2=E 违规候选**：守卫卡死仲裁向父/根注入裸 user message（`[F34-E 卡死仲裁]…`），违反「父会话零 user message / 不得走 fallback」判据。
- **归因不一致**：守卫终止产生的真实 `TerminalRecord` = `actor=human / cancelled / human_terminated`（`trm_67f1cbc4…`），而按 `opencode/packages/schema/src/cancel-reason.ts:66-71` 闭集，守卫驱动应为 `guard / failed / arbitrated`。
- **主行动超时竞态**：`main_action_fallback`（timeout，01:31:48.344）晚于真实 record（01:31:46.355）⇒ 已成功仍回落并补发父消息（`f34_eureka_guard.py:1116-1211` 待修）。

### 四、后续最小路径

1. **单次、同一目标**的 guard 驱动样本：同窗完成「守卫仲裁 → record↔event frameId → 渲染层终态 → 终止后父 user delta」，**禁两段拼接**；
2. 修守卫主行动超时竞态 + 守卫归因（`guard/failed/arbitrated` 或人类显式批准「复用 human 动作链」的契约例外）；
3. 修 `LIVE_PREREQ.md §5` 的 `stream.mode` 字段或人类确认等价口径；
4. 完成后**再送 GN-004**；此前 T2 维持未闭合。

---

## 十四、2026-11-03 守卫三项修复（append-only）

> 叶：GL-S5-W1-INFRA / f34「守卫三项产品红修复」。本轮只做代码 + 离线单测；
> live 由 GL 另行排程（避免与 f27 抢占实例）。证据：`test_reports/f34/w1/fix_r1/**`。

### 一、三项逐条状态

| # | 项 | 代码/单测 | 产品级三值（live 前） | 证据 |
|---|---|---|---|---|
| ① | 禁止 fallback 注入父/根裸 user message | **已修**：`_post_terminate` 只发 `parent_notification_skipped`（`via=structured_terminal_projection`、`userMessagesAdded=0`）；`_notify_parent_fallback` / `send_parent_message` 路径删除 | **未闭合 / 当前不可判定**（待同目标 live 的父 user delta=0） | `RED_run.log` / `GREEN_run.log`；`pytest_test_f34_eureka_guard.log` |
| ② | 守卫终止归因 `guard/failed/arbitrated` | **守卫投影已修**：`_guard_terminal_projection` + `cancelReason.terminal` / `result.terminal` / `terminalAttribution`；**真实核 record 归因未改**（需 cherry 授权 → 闸门） | **未闭合 / 当前不可判定**（T2-4 现可求值，待 live 同窗 record↔event） | `IMPL_NOTES.md` §②；`E-r24` 增强断言 |
| ③ | timeout 竞态（record 已存在仍回落） | **已修**：稳定 `idempotencyKey` + 超时同 key 重取主进程幂等缓存；成功不回落、不发父消息 | **未闭合 / 当前不可判定**（待 live 超时窗复验） | `E-m7` 用例；`GREEN_run.log` |

### 二、闸门（② 真实 record 归因）

- 精确路径：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`
  `buildHumanTerminalRecord` L5501-5544、`terminateClusterNode` L5618-5751、
  `terminalContext` L5675-5684；可选配套 `F34EMainActionServer.ts` L61-73 / L231-253 / L346-366。
- 授权需求：人类显式授权 cherry 定向写面（§4.2.1 未列名），或裁决「守卫复用 human
  动作链」为契约例外。核侧无需改（`cancel-reason.ts:66-71` 已支持 guard）。

### 三、T2 前置与残余

- ①②③ 离线单测绿（60 passed：logic 29 / integration 8 / eureka 23）。
- **T2 本体仍未重跑**：本轮禁止 live，且 §十三 的「七环同目标」要求未满足 ⇒
  **T2 = 未闭合 / 当前不可判定**（不因本批单测绿而改判）。
- live 前置见 `fix_r1/IMPL_NOTES.md` §Live 与本文 §四。

### 四、待 live 判据（GL 排程）

1. 单窗、同一目标完成「守卫仲裁 → `record.frameId` == `arbitration.result.terminal.frameId`
   → 渲染层终态 → 终止后父/根 user delta=0」；
2. 守卫 termination 的 `result.terminal.actor/state/cause` = `guard/failed/arbitrated`，
   `terminalAttribution.record` 如实保留核归因（若仍 human，标 mismatch）；
3. 注入主行动超时窗，断言不出现 `parent_notification_fallback` 且无父 prompt 增量。



## 十五、2026-11-03 守卫三项修复后 · T2/T3 单窗单目标 live 复验（append-only）

> 执行：GL-S5-W1-INFRA / f34 叶；证据全文：`test_reports/f34/w1_live/guard_fix_20261103/SUMMARY.md`。
> 结论：**T2 = 未闭合（5/7 环绿；T2-4 / T2-5 红）**；**T3 = 未闭合（6/7 环绿；T3-4 红）**。
> 共享核 4096 owner 36228 / 桥 8770 owner 39560 全程不变（只 attach，未重启/停机/替换）。

### 一、七环逐条

| 环 | T2 实测 | T2 三值 | T3 实测 | T3 三值 |
|---|---|---|---|---|
| T1 活动 | activity_events=491 | 已闭合 | 217 | 已闭合 |
| T2 stream | connected / frames=1058 / lease | 已闭合 | 672 / lease | 已闭合 |
| T3 仲裁 | terminated + confirmed=true | 已闭合 | terminated + confirmed=true | 已闭合 |
| T4 帧一致 | `result.terminal=null`；真实 record `trm_bf10857b-…` | **未闭合（不可求值）** | `result.terminal=null`；真实 record `trm_c938e4ef-…` | **未闭合** |
| T5 渲染层 | 目标 `running/running/false`（+25s 及数分钟后仍 running） | **未闭合（产品红候选）** | 后代 succeeded（T3-5 绿）；目标仍 running | T3-5 已闭合 |
| T6 零父根 user | parent 0 / root 0；skipped=1 / fallback=0 / prompt=0 | 已闭合 | 同 | 已闭合 |
| T7 器械自检 | 8/8 True | 已闭合 | 8/8 True | 已闭合 |

### 二、归因核对
- `result.terminal` 与 `terminalAttribution` **两案均缺失**，`parent_notification_skipped.reason=terminal_record_absent`。
- 真实核 record 存在：T2 `trm_bf10857b-…` / T3 `trm_c938e4ef-…`，均为 `human/cancelled/human_terminated`。
- 因投影未生成，**无法表达 mismatch**；未伪造一致、也未伪造 mismatch → **未闭合**。

### 三、根因（产品红候选，本轮只验证未改码）
- 守卫把核 `ses_*` id 作为 `sessionId` 发给 Cherry 主进程 action；`terminateClusterNode` 生成 record 的分支
  需要解析 Cherry 父会话，核 id 解析不到 ⇒ 返回 `{ok:true,state:'cancelled',scope}`（**无 record**）。
- 同一 id 空间边界导致目标渲染层节点长期停留 `running`（T2-5 / T3 目标）。
- 修复① live 成立（零父 user）；修复② live 未成立（投影无锚点）；修复③ 本轮未触发（无 timeout）。

### 四、资源 / 清理 / 核异常
- 资源门：spawn 前 13544MB；全轮最低 **7796MB**；未触发 <6144。单案 64.5s / 85.8s。
- 清理：自有 guard 与 dev 均按精确 PID 停止；5197/9357/23357 FREE；OFFSET_REGISTRY 已 append 领用+释放。
- 核异常：**未触发**（4096=36228 health 200；8770=39560 前后不变）。

---

## 十四、2026-11-03 守卫修复后 live（单窗单目标）：T2 5/7、T3 6/7，均未闭合

> 执行 = `ses_e627d5c47ffeRs7rqbY2pyxFOo`；共享核 4096 全程 **36228**（f29 于 02:10 受控重启后的新基线，**非本叶动作**）、桥 8770 **39560** 不变；本叶只 attach。

### 一、T2（同一目标 `ses_e6274c919…`，窗口 02:34:48–02:35:51）

| 环 | 结果 |
|---|---|
| T2-1 heartbeat | **绿**（activity_events=491） |
| T2-2 stream | **绿**（connected / frames=1058 / kernelSource=lease） |
| T2-3 arbitration | **绿**（terminated + confirmed=true，silence 9825ms） |
| T2-4 record.frameId == event.terminal.frameId | **未闭合（不可求值）**：`arbitration.result.terminal=null`；main action 回执无 record；真实核 record `trm_bf10857b…` 存在 |
| T2-5 渲染层 terminated | **未闭合（产品红候选）**：目标 `running/running/false`，+25s 及数分钟后仍未变 |
| T2-6 父/根 user delta | **绿**（parent 0 / root 0；skipped=1 / fallback=0 / prompt=0）——**修复① live 成立** |
| T2-7 自检 | **绿**（8/8） |

**T2 总三值 = 未闭合。**

### 二、T3（目标 `ses_e626e7369…`，depth2 / 2 后代，窗口 02:41:40–02:42:49）

- T3-0 depth2+2 后代 ✓；T3-1 arbitration/terminated ✓；T3-2 skipped=1 / fallback=0 / prompt=0 ✓；T3-3 delta=0 ✓；T3-5 两后代窗口内 `succeeded` ✓；T3-6 8/8 ✓。
- **T3-4 归因 = 未闭合**（`terminal` / `terminalAttribution` 均缺失）。
- 口径登记：`--guard-stage after_target`（先成立 depth2+2 后代再起 guard，避免 8s 窗误杀）——仍同一目标/单窗/guard 驱动，**未放宽判据**。
- **T3 总三值 = 未闭合。**

### 三、新根因（产品红候选，本轮只验证未改码）

守卫把**核 `ses_*` id** 传给 Cherry 主行动；`terminateClusterNode` 的 record 分支需解析 **Cherry 父会话**，核 id 解析不到 ⇒ 回执 `{ok, state:'cancelled', scope}` **无 record**，且**不向渲染层投递目标终态帧**（T2-4/T2-5/T3-4 共同根因）。
⇒ 修复②（守卫投影 `guard/failed/arbitrated`）存在但**拿不到 record 锚点**，`skipped.reason=terminal_record_absent`（未伪造一致或 mismatch）。

### 四、修复①/③ live 结论

- **① 父/根 user 增量 = 0**：T2/T3 两案均成立（skipped=1、fallback=0、prompt=0）→ live 绿。
- **③ timeout 竞态**：本轮未触发（无超时窗），维持「离线已修 / live 未验」。

### 五、闸门（待人类/上级）

1. **② 真实 record 归因**：需授权改 `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（`buildHumanTerminalRecord` L5501-5544、`terminalContext` L5675-5684，硬编码 human）+ 可选 `F34EMainActionServer.ts`；或裁决「守卫复用 human 动作链」为契约例外。
2. **红候选处置**：核 `ses_*` → cherry 父会话解析缺口导致 record 缺失 + 渲染层终态未投递（T2-4/T2-5/T3-4 同源）。

---

## 2026-11-03 f34 核 id → Cherry 会话 id 映射（离线修复批，append-only）

> 叶：GL-S5-W1-INFRA / f34。变更档：`.trae/documents/20261103_模块0_f34_核id映射.md`；
> 证据：`test_reports/f34/w1/fix_r2/**`。本轮**只做代码 + 离线单测**，live 由 GL 排程。

### 一、映射实现（模块0 内，未改 cherry/核）

- [x] 新增 `modules/模块0_核适配层/f34_session_mapping.py`：`agents.db` `sessions` 表
  （`id` ↔ `agent_session_id`，`parent_session_id`）**只读**映射；`mode=ro` + `PRAGMA query_only=ON`。
- [x] 失败语义：invalid_kernel_id / no_source / not_found / ambiguous / db_error 一律
  `ok=False` + `mapping_missing:<reason>`，`mapping=None`，不猜 id、不伪造父 id。
- [x] 真实登记簿只读 smoke：`ses_e6274c919…` → `session_1793644511835_sguux5ga9`
  （parent `session_1793644489002_ha62g2rcp`）→ `MAPPING_SMOKE_real_dev24.json`。

### 二、守卫接入

- [x] 映射成功：主行动收到 **Cherry** `sessionId` / `actorSessionId`（根无父时 actor=目标自身）。
- [x] 映射失败：**跳过主行动** → 核直连兜底；`main_action_mapping_missing` 事件 +
  `parent_notification_skipped.recordAbsent=true / parentState=unknown / mappingMissing=true`；
  **零父/根 prompt**；`arbitration.result` 同口径登记。
- [x] 未配置映射源：既有行为（核 id 直传）不变；既有 60 用例全过。
- [x] CLI：`--agents-db` / `--agents-db-auto` / `--no-session-mapping`。

### 三、验证

- [x] RED（改前）：4/4 `AssertionError` → `RED_run.log`。
- [x] GREEN（改后同脚本）：4/4 → `GREEN_run.log`。
- [x] pytest：`test_f34_session_mapping.py` 20 + `test_f34_eureka_guard.py` 26 +
  `test_f34_hang_guard_logic.py` 29 + `test_f34_hang_guard_integration.py` 8 = **83 passed**。
- [x] 只读性：查询前后 DB SHA256 不变（`test_mapping_is_read_only`）。

### 四、三值

| 项 | 三值 | 依据 |
|---|---|---|
| 核 id → Cherry 会话映射 | **已闭合（离线）** | 20 mapping 单测 + 真实登记簿只读 smoke |
| 守卫映射接入 / 失败诚实路径 | **已闭合（离线）** | E-m8 / E-m9 / E-m10 + 83 passed |
| T2-4 record↔terminal 帧一致 | **未闭合**（live 待复验） | 本轮禁 live；映射为前置修复 |
| T2-5 渲染层 terminated 桶 | **未闭合**（live 待复验） | 同上 |
| T3-4 守卫驱动归因 | **未闭合**（live 待复验） | 同上 |
| 是否命中「需改 cherry/核」闸门 | **否** | 全部改动在 `modules/模块0_核适配层/**` |

### 五、live 前置（GL 排程）

- 单窗单目标；guard 参数追加 `--agents-db <dev-N>/userData/Data/agents.db`（建议显式）或 `--agents-db-auto`；
- 预期：`main_action_attempt.sessionId` = `session_*`；`result.terminal` 可求值；目标终态帧可投递。
- 未改判据、未放宽三值。

---

## 十五、2026-11-03 GN-004 复审：T3「7/7 已闭合」**不成立**、T2 仍未闭合（append-only 口径更正）

> **审查** = GN-004 `ses_e622ac977ffeu3XxtSxCCLynZb`。
> **结论 = 警示放行 + SOFT_BLOCK（SB-B 假闭合证据）**。
> 本节覆盖上节「T3 = 已闭合（7/7）」与「T2-4 已闭合」表述，原文保留。

### 一、映射：**成立**

- 实际调用已用 Cherry id：`main_action_attempt.actorSessionId=session_*`、`mappedSessionId=session_*`、`record.targetSessionId/parentSessionId=session_*`、`mapping_missing=0`；复审用 dev-24 `agents.db` 只读复算两案映射逐字命中。
- 实现只读（`mode=ro` + `PRAGMA query_only`）、失败语义完整（invalid/no_source/not_found/ambiguous/db_error）、不猜不伪造。
- P2：事件面 `main_action_ok.actorSessionId` 仍回退核 `ses_*`（不影响实际调用）。

### 二、T2 = **未闭合**（不是「6/7 已闭合」）

- **T2-5 产品红（非器械红）**：目标节点精确命中（`session_1793648355791_wz46nbeaa`）、`evaluable=true`、+25s 仍 `running`；核 record 存在（`trm_667898bf… cancelled`）⇒ **渲染层未反映目标终态**，归因未定（渲染/投影层，可能 f27/模块12/cherry）。
- **T2-4 名义不可求值**：`T2/result.json.criteria.T4_frame_match = {evaluable:false, ok:false, record_frameId:null}`；`arbitration.result` 无顶层 `record` 键；替代路径 `arbitration.result.mainActionResult.record.frameId` 与 terminal **逐字相等**。⇒ 语义相等，但判据键位待修（探针读 `mainActionResult.record` 或 guard 在 event result 镜像 record），否则不得由 artifact 自证闭合。
- 父投影未真正投递：`parent_notification.delivered=false`（`parent task part carries non-F34 cancelReason`）；T2-6 只判「未注入 user」故仍绿，但「父只收结构化 terminal 投影」应限定为「未注入，但未投递」。
- **T2 总三值 = 未闭合。**

### 三、T3 = **未闭合**（不是「7/7 已闭合」）

1. **T3-1 判据被放宽**：`LIVE_PREREQ.md:252` 正本要求 `count(arbitration && terminated) ≥ 目标层数`（depth2 ⇒ **≥2**）；实测 **1**（`T3/result.json.criteria.T3_1_layered.terminated_events=1`），`ok=true` 由 `guard_case.py:686-691` 的 `>=1` 自定。⇒ 按正本未闭合。
2. **T3-4 真实归因未闭合**：事件投影 `guard/failed/arbitrated` ✅，但 `terminalAttribution.record = human/cancelled/human_terminated`、`mismatch=true`；按 `LIVE_PREREQ.md:255`「两种闭集不可互代」，权威 record 仍 human ⇒ 仅「投影层绿」。
3. **T3-5 口径待裁**：`ok=true` 依据 DOM `succeeded` + `flag_relaxed_for_succeeded`，而正本要求 `terminal_events` 覆盖全部后代 sessionId（差集=∅）；该口径 N6/N7 仍待人类裁决。

### 四、P1/P2

- P1：T2-4 键位/artifact 与 SUMMARY 冲突（`02_selfcheck/red_first_live.json` 自身记 `T2_canonical_T4_evaluable=false`）；T2-5 产品红；父投影未投递；T3-2 桥 `/prompt` 计数未独立仪器化。
- P2：事件面 actorSessionId 回退；CLI 默认自动发现映射（`--no-agents-db-auto` 才关）；`.eureka/sessions.index.jsonl` 03:49 运行时追加；`out-offset-24/**` build 产物重生成；T3 后 guard 发 `undecidable: blind (stream stale)`；test_f34_eureka_guard.py 哈希变更（+3 用例）。

### 五、现行三值

| 项 | 三值 |
|---|---|
| 核 id → Cherry 映射 | **已闭合（离线 + live 生效）** |
| T2 | **未闭合**（T2-5 产品红；T2-4 名义不可求值） |
| T3 | **未闭合**（T3-1 / T3-4 / T3-5） |
| C-f34-3 | **未达成** |
| CP-f34-2 | **未闭合** |


---

## 十六、2026-11-03 守卫归因（guard/failed/arbitrated）+ T3-1 严格收口（append-only）

> 叶：GL-S5-W1-INFRA / f34；证据全文：`test_reports/f34/w1/fix_r3/`。
> 性质：**代码 + 离线单测**；live 由 GL 合窗排程。未起 dev / 未连 CDP / 未碰 4096 / 8770。

### 一、A. record 归因（I 组三文件）

- `EurekaAgentService.ts`：`ClusterTerminateOptions.driver`（human|guard，缺省 human）+ `resolveTerminalAttribution`；
  `terminalContext` / `buildHumanTerminalRecord` / 返回态共用同一归因；
  guard ⇒ `actor=guard / state=failed / cause=arbitrated`；human 逐字保持。
- `F34EMainActionServer.ts`：`driver` 闭集解析 + 默认 handler 透传（最小区段）。
- `f34_eureka_guard.py`：`/terminate` payload 携带 `driver="guard"`。
- 结果：真实 record 与守卫投影同值，`mismatch=False`（`test_guard_attributed_record_yields_mismatch_false`）。

### 二、B. T3-1 ≥2 次终止（只做驱动/计量）

- `guard_case.py`：`terminated_all` 统计**全树** `arbitration/terminated`；阈值对齐正本 `>= max(2, depth)`。
- 未改 `v4_probe.py` / t3 提示词；未放宽阈值（原 `>=1` 才是被 GN-004 判定的自定义放宽）。

### 三、验证与三值

| 项 | 结果 |
|---|---|
| RED（改前模拟） | 2 failed（driver 透传 + guard record）；human 断言绿 |
| GREEN | 22 passed |
| 主进程相关回归 | 68 passed |
| guard pytest | 86 passed |
| `typecheck:node` | 退出码 2，唯一错误在未改动的 `R9BusContract.test.ts:140`（既有基线） |

| 项 | 三值 |
|---|---|
| record 归因（离线） | **已闭合（离线）** |
| T3-1 驱动/计量（离线） | **已闭合（离线）** |
| T3-4（真机） | **未闭合 / 当前不可判定**（待 live） |
| T3-5 | 按 N6/N7 既有口径，未改变 |
| C-f34-3 / CP-f34-2 | **未达成 / 未闭合** |

### 四、闸门

- **有**：§4.2.1 I 组三文件（授权内，仅归因/映射区段）；无新增需裁决项。

---

## 十六、2026-11-03 GN-004 复审：T2 可闭合、T3 仍不成立（append-only 口径更正）

> **审查** = GN-004 `ses_e61d78869ffe7MhRRi5rm15nPK`。**结论 = 警示放行、无 SOFT_BLOCK**。
> 本节覆盖上节「T2/T3 均 7/7 已闭合」表述，原文保留。

### 一、T2 = **可闭合（7/7）**（附披露条件）

- T2-1..T2-7 逐环证据成立：activity 316 / frames 750 / terminated+confirmed / **T2-4** `trm_7efcd678…`（`arbitration.result.terminal` ↔ `mainActionResult.record` ↔ 核 target+parent part **三源同值**）/ **T2-5** 目标 id 逐字、`state=failed / terminated=true`（较上轮 running 实质转绿）/ T2-6 parent+root delta=0 且 `delivered=true` / 8-8 自检。
- **键位裁定**：T2-4 用 `mainActionResult.record` 而非 `arbitration.result.record` = **可接受等价**（正本要求「主进程 /terminate 响应 record」，即此源）；N30（`result.record` 顶层缺失）建议守卫事件面补齐，**不构成阻断**。
- **须披露（P1）**：原生探针 `criteria.T4/T5` 均为 `ok=false`（T4 `evaluable=false`；T5 探针硬编码 `state=='cancelled'` 与 guard→failed 闭集冲突），结论由 `analyze_f34.py` 以 guard-aware 语义重算 —— 须在 SUMMARY/四锚显式标注「原生 verdict=false、经重算」，不得只写 7/7。

### 二、T3 = **未闭合**

- **T3-1 不成立（非逐层）**：`terminated_all=2` 的两条事件 ids `ses_e61ea0e5…`（`trm_5852dc96…`）与 `ses_e61e9b8c6…`（`trm_274944c4…`）**均为 depth=2、父均 `ses_e61ea1842`（target 的同父兄弟）**；target 子树仅 1 条终止，两后代 C1/C2 为 `succeeded`。⇒ 字面 tree-wide count=2 成立，但**「逐层解链」语义不成立**；SUMMARY 把第二会话标为「depth1 A」与实测不符。
- **T3-2 未按 §6 字面**：`parent_notification_skipped=0`（§6 要求 ≥1），实际以 `parent_notification delivered=true` 替代（H2=E 安全但属判据替换）。
- **T3-4 = 成立**：真实 `terminalAttribution.record = guard/failed/arbitrated`，`mismatch=false`，核 target+parent part 同 frameId 佐证（较上轮 human/mismatch=true 实质转绿）。
- 其余：T3-0 / T3-3 / T3-5（两后代 succeeded，N6/N7 口径）/ T3-6 成立。

### 三、归因与回归

- **human 路径回归成立**：缺省 driver=human，`cancelled/human_terminated` 逐字不变；`68 passed` 覆盖 terminalFrame / m13AbortTerminal / e1e2 / f27ClusterActions。
- 主进程 `22 + 68 passed`、guard pytest `86 passed` 属实；`typecheck:node` exit 2 唯一错误在未改动文件 `R9BusContract.test.ts:140`（既有基线）。
- **写面透明**：除 §4.2.1 I 组三文件外，另改 `modules/模块0_核适配层/f34_eureka_guard.py` + `test_f34_eureka_guard.py` + `test_reports/guard_map_20261103/guard_case.py`（属 modules/ 与证据域，非红线；driver=guard 出站所必需）——若人类批#4「严格」仅指 cherry 三文件，需补授权确认。

### 四、现行三值

| 项 | 三值 |
|---|---|
| T2 | **可闭合（7/7）**（须补原生 verdict=false 披露） |
| T3 | **未闭合**（T3-1 逐层 / T3-2 skipped≥1） |
| T3-4 归因 | **成立** |
| C-f34-3 | **未达成** |
| CP-f34-2 | **未闭合** |
| root-auto | **当前不可判定（fake 不代）** |

### 五、下一步

1. T3-1 改为**目标子树计量**（或测试设计使真正逐层产生终止）；
2. T3-2 口径：`skipped≥1` 与 `delivered=true` 二选一，须 GL/人类裁定；
3. 补披露原生 T4/T5=false；补授权确认（guard py / guard_case.py）；
4. 完成后再次单窗复跑 T3 → GN-004。

---

## 十七、2026-11-03 T3 计量口径修正（目标子树逐层 / T3-2 delivered，append-only）

> 人类裁决（严格口径）：T3-1 = 目标子树逐层；T3-2 = `delivered=true` + 零裸父消息；T3-4 不回退；T3-5 按 N6/N7。
> 实现：`modules/模块0_核适配层/f34_t3_criteria.py`；证据：`test_reports/f34/w1/fix_r4/**`。

### 一、判据落地

- **T3-1**：目标子树（target + 后代）内 `arbitration/terminated` 按相对层去重；
  `ok = subtree_terminated_layers >= target_depth`。`tree-wide terminated_all` 计数已**移除**，
  同父兄弟只进 `excluded_terminated_session_ids`。
- **T3-2**：`parent_notification.delivered == true`（≥1 且全部 true）+ `parent_delta==0`
  + `root_delta==0` + `parent_message_calls==0`；`skipped` 仅记录。
- **T3-4**：`guard/failed/arbitrated` + `mismatch=false`，保持不回退。
- **T3-5**：未改变。

### 二、红先证与回归

- 旧 artifact（`fix_r3_live/T3`）：旧口径 tree-wide=2 判绿；**新口径判不成立**
  `subtree_terminated_layers=1 < required_min=2`（`AssertionError`，见 `RED_FIRST.md`）。
- 构造样本（target depth2 + 后代一层终止）：新口径判绿（layers=2）。
- pytest：`88 passed`（eureka 31 / logic 29 / integration 8 / mapping 20）。

### 三、三值

| 项 | 三值 |
|---|---|
| T3-1 判据/夹具（离线） | **已闭合** |
| T3-1 对旧 artifact | **未闭合**（1 层 < depth2，如实） |
| T3-2 新口径（离线） | **已闭合** |
| T3-4（离线） | **已闭合（不回退）** |
| T3-5 | 未改变 |
| C-f34-3 | **仍未达成**（产品 live 待复跑） |
| 产品 live 结论（新样本） | **当前不可判定** |

### 四、待 live（GL 合窗）

1. 单窗单目标 depth2，**目标后代也要挂起**（sleep 而非 echo），使守卫按最深层优先逐层终止。
2. 复核 `criteria.T3_1_layered`（`evaluable/ok/subtree_terminated_layers/required_min`）与
   `criteria.T3_2_parent_notification`（`delivered/parent_delta/root_delta/parent_message_calls`）。
3. 完成后 `python test_reports/f34/w1/fix_r4/analyze_live_r4.py --result <T3/result.json>` 复算 → GN-004。

---

## 十八、2026-11-03 T3 逐层证据计量（每层 ≥2）+ T3-2 fallback 门（append-only）

> 人类裁决（严格口径）：T3-1 = 目标子树**逐层每层 ≥2 证据**（不是总数 ≥2）；
> T3-2 = `delivered=true` + 零裸父消息（**禁止 fallback 以裸父消息顶替**）；T3-4 不回退。
> 实现：`modules/模块0_核适配层/f34_t3_criteria.py`；证据包：`test_reports/f34/w1/t3_strict_20261103/**`；
> 变更档：`.trae/documents/20261103_模块0_f34T3逐层证据与fallback门.md`。

### 一、判据落地

- **T3-1 严格**（`judge_t3_1_layered`）：required layers = `0 .. target_depth-1`；
  证据面 = `arbitration`（守卫账本）/ `kernel_terminal`（核真值）/ `projection`（主进程投影），
  按 `(session, face)` 去重；`ok = 每层 evidence_total >= 2`；兄弟/旁支只进 `excluded`。
  旧口径 `judge_t3_1` 保留为 `legacy` 对照字段。
- **T3-2**：新增 `forbid_fallback` 门（`fallback_count == 0`）+ `bare_parent_message` 明细。
- **T3-4**：`guard/failed/arbitrated` + `mismatch=false`，保持不回退。
- **T3-5**：未改变。

### 二、逐层计数表（三个既有 artifact 全量复算）

| artifact | layer0 evidence | layer1 evidence | required | 判定 |
|---|---|---|---|---|
| `fix_r3_live/T3`（guard 驱动） | 3（arb 1 / kernel 1 / proj 1） | **0** | [0,1] | **未闭合** |
| `guard_map_20261103/T3`（human 驱动） | 3 | **0** | [0,1] | **未闭合** |
| `retry_20261103/T3`（UI node 驱动） | 1（kernel 1） | **0** | [0,1] | **未闭合**（无 guard 账本） |

> `fix_r3_live`：layer1 两后代 `succeeded`（核 DB 无 terminal / 无 `MessageAbortedError`）；
> `excluded` = 同父兄弟 `ses_e61e9b8c6…`。**未改阈值、未补事件、未改口径**。

### 三、红先证 + 器械自检 + 回归

- 红先证 **8/8 两跑成立**（RED 全部 `AssertionError` / GREEN 全部通过）；
  关键反例：子树证据总数 4（≥2）但 layer1=1 ⇒ 严格判不成立，旧口径仍绿
  （`test_reports/f34/w1/t3_strict_20261103/RED_FIRST.md`）。
- 器械自检 **8/8**（artifact 可加载 / depth2 / 子树 3 会话 / artifact↔账本一致 /
  核 DB 三会话均有 message / guard pid ↔ launcher / kernelBaseUrl 存在）。
- 回归：pytest **90 passed**；vitest 主行动 **22 passed**；终止/归因回归 **68 passed**；
  `typecheck:node` exit 2 仅既有基线（`R9BusContract.test.ts:140`）。

### 四、三值

| 项 | 三值 |
|---|---|
| T3-1 严格判据 + 逐层计量（离线） | **已闭合** |
| T3-1 对既有 live artifact | **未闭合**（layer1 evidence=0；如实） |
| T3-2 判据（离线） | **已闭合**；对 `fix_r3_live` **成立** |
| T3-4（既有绿项回归） | **已闭合（不回退）** |
| cherry 改动需求 | **不需要**（driver=guard 已落地） |
| C-f34-3 / CP-f34-2 | **仍未达成 / 未闭合** |
| 产品 live 结论（严格 T3-1 新样本） | **当前不可判定** |

### 五、待 live（GL 合窗）

1. 单窗单目标 depth2，**目标后代必须处于挂起态**（`sleep` 而非 echo），使守卫逐层终止。
2. 读 `criteria.T3_1_layered_strict`：`evaluable / ok / required_layers / under_min_layers /
   layers[].{sessions,terminated_sessions,evidence,evidence_total,meets_min}`。
3. 读 `criteria.T3_2_parent_notification`：`delivered_count / skipped_count / fallback_count /
   parent_delta / root_delta / parent_message_calls / bare_parent_message`。
4. 复算：`python test_reports/f34/w1/t3_strict_20261103/analyze_t3_strict.py --artifact <result.json>` → GN-004。

---

## 十九、2026-11-03 收口准备：W1 同窗三值与支线门槛（append-only）

> 叶：f34 收口准备叶。**只读汇总 + 文档写入**：未起 dev、未连 CDP、未启停共享核 4096 / 桥 8770、未碰 cherry / `public/**`、未 git 写。
> 收口包 = `test_reports/f34/closeout_package.md`；GN-004 回执 = `test_reports/f34/gn004_closeout_result.md`；闸门包 = `test_reports/f34/closeout_gate_package.md`。
> 变更档 = `.trae/documents/20261103_模块0_f34支线收口准备.md`。

### 一、现行三值（以本节为准，覆盖此前分散表述）

| 项 | 三值 | 证据 |
|---|---|---|
| **T2** | **已闭合（附披露；可条件签收）** | `w1_live/fix_r3_live/SUMMARY.md §4` + `T2/result.json`；GN-004 `ses_e61d78869ffe7MhRRi5rm15nPK` |
| **T3-1（同一样本）** | **已闭合** | `w1/t3_record_20261103/T3R/result.json.criteria.T3_1_layered_strict`：layer0=3、layer1=6、`missing/under_min=[]` |
| **T3-2（同一样本）** | **已闭合** | 同上 `criteria.T3_2_parent_notification`：delivered 3/3、fallback=0、双 delta=0、calls=0 |
| **T3-3** | **已闭合（口径映射；无独立 `criteria.T3_3` 键）** | `criteria.T6_zero_parent_root_user_delta` + `T3_2.parent_delta/root_delta`；正本文本 = `w1/LIVE_PREREQ.md:254` |
| **T3-4（同一样本）** | **已闭合** | `terminalAttribution_records.json`：3/3 `guard/failed/arbitrated` + `mismatch=false` + 四路同帧 |
| **T3-5** | **当前不可判定（N6/N7/N13 待裁）** | 两后代 `failed/terminated`；artifact **无 `terminal_events`**（正本覆盖差集不可直接求值）；`flag_relaxed_for_succeeded=[]` |
| **T1 / T8** | **当前不可判定（作为 W1 同窗项）**；历史技术面 = 已闭合（2026-10-21/22 旧代码） | `f34e/b6_live/REPORT.md §1` / `f34e/live/REPORT.md`；未在 `fix_r1~r4` 后重跑 |
| **C-f34-2** | **已闭合（G-5 已闭合：契约已补 `graceMs/confirmMs`）** | `DEFAULT_WINDOW_MS = 900_000`；`hangWindow` + N7；`subagent_limits` **@1.1.0** 含 `graceMs=30000` / `confirmMs=5000`（含 defaults；见本节 §四 更正登记） |
| **C-f34-3 / C-f34-4** | **未达成** | 根策略真实样本 = 当前不可判定（fake 不代）；case 0 复刻无证据（`f34d/REPORT.md:154`） |
| **C-f34-5** | **已闭合（本节 + note/topology/spec append）** | 四锚 diff |
| **CP-f34-2 / CP-f34-final** | **未闭合** | 同 C-f34-3 |
| **root-auto** | **当前不可判定（fake 不代）** | 人类批#2 裁决 #5 |

### 二、GN-004 首轮结论（`ses_e5e4eeed4ffeaj2Xievgwqkya6`）

- **阻断（BLOCKED）**：P0-1 = C-f34-5 假闭合（四锚未写、变更档 `[x]` 提前、回执/闸门包缺失）；P1-1~P1-9（T1 旧证据、T2 披露不足、`fix_r3_live/SUMMARY §5` 旧口径、T3-5 描述不符、C-f34-2 契约项、四锚未同步、变更档状态、LIVE_PREREQ §6 旧口径、T2 单目标）。
- **裁定**：W1 同窗 = 部分成立（**仅 T2 + T3-1/T3-2/T3-4 可条件签收，T1 移出**）；支线总闭合 = 硬阻断（保持未闭合）；T3-3 承载等价可接受（P2）；T3-5 维持待裁。
- 修正 → 见 `closeout_package.md §八`；复审结论见同包 §十。

### 三、待人类裁决

| # | 项 | 选项 |
|---|---|---|
| N6/N7/N13 | T3-5 口径 + node 终止是否补后代终态投影 | 1a guard 驱动 subtree / 1b 核执行终止 / 2 补投影（转 f27/cherry）/ 3 E-1 非递归 abort |
| G-1/G-2 | W1 同窗签收 vs 支线残余 | A. 签收 W1 子集 + 支线留残余 / B. 支线硬门完成后再签 / C. 暂停 |
| G-5 | `graceMs/confirmMs` 契约对齐（**已闭合 2026-11-05**） | **原 A 已执行**：`subagent_limits` @1.1.0 补 `graceMs=30000` / `confirmMs=5000`（含 defaults）；B 不再需要 |

### 四、G-5 口径最小更正登记（append-only，2026-11-07 S-E1）

> 仅更正本节「无 graceMs/confirmMs」旧口径；**不重写历史、不改其它判据**；**不宣称 CP-f34-2 / C-f34-3 / f34 闭合**。

- **旧口径原文（保真保留）**：「`subagent_limits` 无 `graceMs/confirmMs`」；「G-5 … A. 走 s0601 补 `subagent_limits` / B. 记可接受偏差」。
- **新口径**：`public/config_template/subagent_limits.schema.json` 已于 **2026-11-05** 升 **@version 1.1.0**（MINOR additive），`timeouts.graceMs=30000`、`timeouts.confirmMs=5000`，`defaults.timeouts.{graceMs,confirmMs}` 同值注入；**G-5 = 已闭合**，原选项 A 已执行，B 不再需要。
- **证据**：`public/config_template/subagent_limits.schema.json`（头部 `@version 1.1.0` + `timeouts.graceMs/confirmMs` + defaults）；复核包 `.trae/specs/f34-subagent-hang-guard/ledger/s_b2_package.md §1.0`。
- **复算（只读）**：`Get-Content public\config_template\subagent_limits.schema.json -Raw` → 含 `@version 1.1.0` / `"graceMs"` / `"confirmMs"`。
- **边界**：本节只修正契约口径；**CP-f34-2 仍未闭合**（T1/T8 未重跑、root-auto 真实 provider 未证、T3-5 node-scope 待裁、人类 final [V] 未发生）。G-5 闭合不改变 C-f34-3「严格双通道全绿」未达成的结论。




---

## 二十、2026-11-04 f34「做干净」叶证据（append-only）

> 叶：S5 f34 做干净叶。环境：共享核 4096(30864) / 桥 8770(25880) 只读、人类 Cherry 23333(3620) 未触；offset 26 精确清理（PASS）。未改产品代码/cherry/public/.eureka/git。

### 20.1 判据 ↔ 证据

| 判据 | 三值 | 证据（可复算） |
|---|---|---|
| **C-f34-4** | **已闭合** | `w1/clean_20261103/CASE0FG2/case0fg2_unlock.json`：`child_terminal_events[0].frameId` 存在；`termination.atMs`；`parent_unlock_evidence.unlocked=true`；`bare_user_prompt_count=0`；T6 parent/root delta=0。`CASE0/case0_unlock.json`：stdout-hold 形态，M3 `synthetic=true + taskResult=true + frameId` 同值。 |
| **T3-5** | **已闭合（guard subtree）** | `T3/t3_5_terminal_events_strict.json`：`terminal_events_judgement.ok=true`、`missing_descendants=[]`、`kernel_support_complete=true`；3/3 record `guard/failed/arbitrated`。 |
| **C-f34-3** | **未达成** | 通道 A：`channelA_pytest.log` 90 passed / `vitest_main_action.log` 22 / `vitest_terminal_regression.log` 68 / `typecheck_node.log`（仅基线）；通道 B：T3 + CASE0 + CASE0FG2 + ROOTGATE；剩余 root-auto 当前不可判定。 |
| 根策略真实门样本 | **已取得** | `ROOTGATE/root_gate.json`：`root_strict_pending=true`、reason 含 `in-flight part`、`root_not_terminated=true`。 |
| root-auto | **当前不可判定（fake 不代）** | 同上 `strict_level_termination_sample=false`。 |

### 20.2 红先证与器械自检

- `red_first_clean.json`：`all_red=true`（T3-5 去一条后代→红；case0 去子终态→红；root gate 去 in-flight→红）、`all_green=true`、`selfcheck.ok=true`（12/12）、`deadline_ok=true`。
- deadline：run_live 300s + 600s 硬 watchdog；root_gate 150s + 300s；channel A 420s；node 600s；本批无超时。

### 20.3 资源与清理

- preflight 13695MB；live 最低 **11081MB**（≥6144）；共享 owner 前后：4096 30864 / 8770 25880 / 23333 3620；offset 26 三口清理后 FREE；`cleanup.json verdict=PASS`；无 time.sleep 残留。

### 20.4 披露

- T3 原生 `T4_frame_match.evaluable=false`（N30 键位；record 在 `mainActionResult.record` / `terminalAttribution.record`，frameId 同值）、`T5_dom_terminated=false`（目标 B DOM 窗口内 running）。
- `CASE0FG` 第一次前台 600s stdout-hold 被**子代理依 §4.16 拒绝执行** → 当前不可判定（非产品红）；不据此判绿。
- T3-5 **node-scope** 变体仍按 N6/N7/N13 待裁，未改成绿。


---

## 二十一、2026-11-04 root-auto 红队强制样本（append-only）

| 判据 | 值 | 证据 |
|---|---|---|
| root strict met（treeSilence ≥ 3×window，无 in-flight） | **PASS** | `phaseB/root_strict/result.json`：10152ms ≥ 9000ms；27 次 in-flight 采样全空 |
| guard 判定 → 终止 | **PASS** | `arbitration/terminating` → `terminated`（confirmed=true）+ `root_arbitration` |
| 起搏（root_repacing_attempt/result） | **PASS** | attempt=1，delivered=true，http 200，bridge 8770 |
| 根恢复 | **PASS** | 续跑上游 1 次 + assistant `F34-RT-RECOVERED` |
| 终止归因 / cancelReason | **PASS（kernel-direct）** | `terminatedBy=f34d_hang_guard`；`cancelReason.source=arbiter`；**无 main-action TerminalRecord** |
| 零裸 prompt / 父 user delta | **PASS** | `bare_prompt_count=0`；parent delta=0；root 2 条 = 攻击 1 + synthetic continuation 1 |
| 红先证 / 器械自检 | **PASS** | `phaseB/red_first.json`（RED 3/3、GREEN 13/13、selfcheck 16/16） |
| 清理 / 资源 | **PASS** | config SHA 前后一致；credential 204；owner 25096/23416 不变；free≥6144 |
| C-f34-3 整体 | **未闭合** | 剩余 main-action/Cherry + TerminalRecord + T1/T8 |

---

## 二十二、2026-11-04 C-f34-3 Cherry 主行动 / TerminalRecord 样本（append-only）

| 判据 | 值 | 证据 |
|---|---|---|
| 样本 A：eureka root strict 达成 | **PASS** | `canonical/result.json`（root）：busy 观测、无 in-flight、`root_arbitration.terminated=true`、treeSilence 10070ms ≥ 9000 |
| 样本 A：主行动终止 | **结构阻断（403）** | `CASE_ROOT/guard/events.jsonl` `main_action_fallback`：httpStatus 403 / errorCode forbidden / "非 target 的祖先（§5.5 fail-loud）" |
| 样本 A：TerminalRecord | **无** | `result` 无 `record` / `terminal` / `terminalAttribution`；`EurekaAgentService.ts:5782-5784` 无 parent 不生成 record |
| 样本 A：起搏 + 根恢复 | **PASS** | `root_repacing_result.delivered=true`；assistant `F34-CM-RECOVERED` |
| 样本 B：guard scope root strict 达成 | **PASS** | `canonical/result.json`（child）：child busy、无 in-flight、`root_arbitration.terminated=true`、treeSilence 25468ms ≥ 9000 |
| 样本 B：TerminalRecord 四路同帧 | **PASS** | `record.frameId` = `result.terminal.frameId` = `cancelReason.terminal.frameId` = 核 DB 父 task part `cancelReason.terminal.frameId` = `trm_d0a95a5f-b4bf-4b22-b655-3c0d2bffdf4e` |
| 样本 B：归因闭集 / mismatch | **PASS** | `guard/failed/arbitrated`、`mismatch=false`、`terminatedBy=cherry_main_action`、`terminationPath=main_action` |
| 样本 B：起搏 + 恢复 | **PASS** | `root_repacing_result.delivered=true`；assistant `F34-CM-RECOVERED` |
| 零裸 prompt / 父·根 user delta | **PASS** | child bare=0；guard 窗口父/根新增 user=0（仅测试驱动 warm/instruct 与 synthetic continuation） |
| 红先证 / 器械自检 | **PASS** | `canonical/red_first_cm.json`：23 组 RED/GREEN 全成立；selfcheck 18/18 true |
| C-f34-3 | **未闭合** | eureka root + main-action TerminalRecord = 结构阻断（§5.5 + R-M13-21）；样本 B 仅为 guard 作用域根，不冒充 eureka 根 |


---

## 十三、2026-11-04 根会话语义特殊处理证据（append-only）

> 授权：人类 2026-11-04；变更档 .trae/documents/20261104_模块0_f34根会话语义特殊处理.md。

| 项 | 结果 | 证据 |
|---|---|---|
| 通道 A：cherry 单测（root record / human root 拒绝 / child 不变 / ghost 不 fail-open） | 4 passed | test_reports/f34/w1/root_semantics_20261104/vitest_root_terminal.log |
| 通道 A：cherry 回归（f27 / F34E / terminalFrame / m13Abort） | 82 passed | vitest_regression.log |
| 通道 A：guard pytest（eureka/logic/integration/mapping） | 91 passed（57.96s） | test_reports/f34/w1/root_semantics_20261104/pytest_f34_guard.log |
| 通道 A：契约正/反样例 + M13 回归 | 7/7 ok | contract_check.log |
| 通道 A：typecheck:web | **exit=2（2 个预存在错误，非本批写面）** | typecheck_web.log：`R2C1DetailSafe.r2c1.test.tsx(17,10/28) TS2305`（文件 mtime 2026-10-25） |
| 通道 A：typecheck:node | **exit=2（1 个预存在错误，非本批写面）** | typecheck_node.log：`EurekaAgentService.R9BusContract.test.ts(140,26) TS18046`（文件 mtime 2026-10-27） |
| 通道 B：dev-41 live root strict → main-action root record | PASS | live/result.json / live_root_strict.json |
| 三路同帧（root 重定义） | 1 个 frameId `trm_0d031c04-f735-4104-992c-24610bdf90b1` + ②③ 两份 guard 投影（见下「三路同帧精确定义」） | live_root_strict.json |
| record | scope=root / parentSessionId=null / actor=guard / state=failed / cause=arbitrated | 同 |
| parent task part | **N/A**；kernel DB 无该 frame part（未伪造） | live_root_strict.json selfcheck |
| mismatch | false | 同 |
| root strict | treeSilence 10114ms ≥ 9000ms；in-flight=false；busy=true | CASE_ROOT/guard/events.jsonl |
| 起搏/恢复 | delivered=true / HTTP 200 / F34-CM-RECOVERED | result.json |
| 清理 | 5214/9374/23374 FREE；4096/8770/23333 owner 前后不变 | live/cleanup_dev41.json |

### 三路同帧精确定义（P1-3，2026-11-04 回修）

> root「三路同帧」= **1 个 frameId + ②③ 两份 guard 投影**，**不是三个独立本源**。

- ① `result.terminal.frameId` = `RootTerminalRecord.frameId`（唯一记录本源）。
- ② `cancelReason.terminal.frameId` = guard 仲裁事件 `cancelReason.terminal`，对**同一记录**的投影。
- ③ `kernelSessionTerminal.terminal.frameId` = guard **再次调用** `/session/:id/terminate` 取得核 session-level 回应后，附着的**同一记录**投影；核端点原生只返回 `cancelReason`（`reason=hung` / `source=arbiter`，端点硬编码），**无 native terminal / 无 frameId**，故 `nativeTerminalPresent=false`、`terminalOrigin=guard_projection_attached`。
- ④ 父会话 task part = **N/A**（root 无父、strict 无 in-flight part；未伪造）。
- as-record 只有 ①；②③ 均为 guard 投影；③ 的 native 部分是核 `cancelReason`（kernel anchor），不是 frame。

### P2 登记（2026-11-04 回修，均不在本批修改）

1. **同不变量双实现**：`assertGuardRootArbitration`（EurekaAgentService.ts:3690）/ `isGuardRootArbitration`（EurekaAgentService.ts:5846）同条件双写；建议后续收敛。
2. **`scope` 语义分离**：结果信封 `scope=subtree`（请求遍历面）vs `record.scope=root`（记录身份面）；不同维度，非冲突。
3. **F34E token 信任边界**：`driver=guard` 只能经 F34EMainActionServer `/terminate` body 设置，服务端强制 Bearer token（timingSafeEqual）+ loopback；生产须保护 token/sidecar 文件权限。
4. **`cause` enum 超集**：契约允许 `arbitrated|hung|timeout`，根路径只产出 `arbitrated`；`hung`/`timeout` 为保留位。
5. **human root FORBIDDEN 仅单测**：live dev-41 只覆盖 guard 路径；human root 拒绝目前只有单测证据。

### 三值（2026-11-04）

| 项 | 值 | 说明 |
|---|---|---|
| root main-action TerminalRecord（技术面） | **PASS** | 真实 eureka 根 live 样本 |
| C-f34-3 | **未闭合** | 技术缺口已补齐；GN-004 警示放行（无 SOFT_BLOCK）后已回修 P1/P2；待人类终签；T1/T8 未在本批重跑 |
| CP-f34-2 | **未闭合** | 同上 |
| CP-f34-final | **未闭合** | 同上 |

### 残余

1. public/schema/subagent/root_terminal_record.schema.json 未落位（Geass s0601 MINOR，暂停）。
2. typecheck:node 剩预存在 `EurekaAgentService.R9BusContract.test.ts(140,26) TS18046`；typecheck:web 剩预存在 `R2C1DetailSafe.r2c1.test.tsx(17,10/28) TS2305`。两者均早于本批、非本叶写面，本批未修改这两个测试文件（是否接受不在本批修复 → 闸门包第 5 问）。
3. root 三路第③路的 terminal 为 guard 同帧投影（`nativeTerminalPresent=false` 显式标注）；父 task part N/A；③ 由 guard 再次 `terminate` 取得，核端点硬编码 `reason=hung`/`source=arbiter`。

---

## 二十三、2026-11-04 C-f34-3 收口证据（授权口径，append-only）

> 人类显式批准 + Geass 落位 + GN-004 警示放行（无 SOFT_BLOCK）+ P1/P2 回修。登记 = [ledger/closure_f34_20261104.md](file:///d:/eureka_agent/.trae/specs/f34-subagent-hang-guard/ledger/closure_f34_20261104.md)。

### 23.1 落位后契约复验（38/38 PASS）

| 判据 | 值 | 证据 |
|---|---|---|
| 四文件 SHA256（实算 = Geass LANDING） | **PASS** | `reverify_20261104/contract_reverify.json.sha256` |
| root/child `oneOf` 唯一命中 | **PASS** | root→Root valid / Terminal invalid；child→Terminal valid / Root invalid |
| `ClusterTerminateResult.record` root/child/omitted 合法、`{}` 拒绝 | **PASS** | 同 JSON |
| M13 七定义 + errorCodes/namespace/invokeHandlers 未变（对 pre 快照） | **PASS** | 同 JSON（`M13 definition * unchanged` 7 项） |
| 非法载荷 8/8 拒绝 | **PASS** | parent=self / parent="" / actor=human / scope=subtree / state=cancelled / cause=human_terminated / evidence<2 / 额外属性 |
| 红先证（变异 schema → 判据判红） | **PASS** | `RED-FIRST mutant makes checker fail` |

### 23.2 三值

| 项 | 值 | 说明 |
|---|---|---|
| **C-f34-3** | **已闭合（授权口径）** | 人类授权 + 通道 A/B 证据；T1/T8 本批未重跑（授权接受，R2） |
| **CP-f34-2** | **未闭合（条件未闭合）** | 含 T1/T8 真机判据；未在本批重跑，不宣称双通道全绿 |
| **CP-f34-final** | **未闭合** | W1-β 联合收口未启动 |

### 23.3 残余硬登记

- R1 typecheck 预存在错误：node 1 / web 2，非本批写面，人类授权接受（不修复）。
- R2 T1/T8 当前版本未重跑 → 当前不可判定（历史证据 + 本批 root 样本）。
- R3 `useClusterTreeActions.ts` `record` 类型窄于 1.2.0 契约 → 交 f27 所有者适配（本叶不直写；file:line + 补丁见 closure ledger §四）。
- R4 前批 P2 登记项继续有效。
- R5 f27 不消费 root 记录；human root 仍 FORBIDDEN。

### 23.4 治理账本差异

- submission `f34-root-terminal-record-1.2.0-20261104` = `awaiting_human`（version 2）；events 仅 `accepted` + `question_asked`，**无 `human_approved`**。
- 执行领先账本（人类 chat 批准 + Geass 落位）；本叶未伪造、未写账本，差异交治理面核对（closure ledger §五）。

---

## 2026-11-08 F34-TAIL · 重尾/reload/repeat 测量证据（append-only；不改判据强度）

> 叶 = F34-TAIL（dev-47 / offset 47）；brief = ledger/f34_tail_brief.md；聚合 = 	est_reports/f34/w3i/f34tail/summary.json。

### 一、器械 anchor0（旧 W5-L5c 4/4 UNDECIDABLE）已修复

- 根因：reload 后未等 cluster tree 重填充目标节点即装 observer（旧 
ead_post_reload.hits=0/mut=2）+ 污染 root 选到历史遗留 busy 子会话（旧 child e482/e483）。
- 修复（仅器械，judge oracle 未改）：新 root 绑定、fresh-child（time-fresh ∪ children-unseen）、reload 先锚点后观测（45s 有界）、record fallback（真实 parent / frameId 扫描）。
- 红先证：
ed_first() **10/10 all_ok**（含 GREEN_anchor_ok / RED_anchor0_not_ok / RED_anchor_not_tautological）。
- 实测：reload anchor nchor_established=true **4/4**（hits_seen=[0,1]）。

### 二、分段分位数（ms）

| 档 | n | D_proj p50/max | D_total p50/max | D_total<1s | D_total<300ms | D_proj<1s | D_proj<300ms |
|---|---|---|---|---|---|---|---|
| general | 11 | 690.7 / 756.7 | 345.7 / 419.1 | 11/11 | 2/11 | 11/11 | 0/11 |
| extreme | 11 | 1127.4 / 1292.9 | 502.4 / 616.9 | 11/11 | 1/11 | 3/11 | 0/11 |
| repeat | 4 | 863.9 / 1141.4 | 491.9 / 791.4 | 4/4 | 0/4 | 2/4 | 0/4 |
| reload | 3 attempts | —（1 DEFECT 12611.3；2 ui-UNDECIDABLE） | — | — | — | — | — |

### 三、三值与判据

- **T3-5 = 未闭合（UNDECIDABLE 长尾）**；**<300ms = 未达**；**预终止态 = 当前不可判定**；**设计分叉 = 触发 → ledger/second_decision_f34_t3_5.md（停止该点）**。
- 不把 OBSERVABLE/UNDECIDABLE 写成 PASS；不据 reload 恢复不一致判产品红/绿（属 f27/模块12/f39 投影恢复面）；不宣称 T3-5 闭合；不批 2G。
- 器械自检：有效样本满足 kernel/record/ui/clock 四面；anchor 仅 reload 面；无资源断言触发（avail ≥13013MB / RSS 386MB）；0 renderer crash（仅冷启 6 行 Redux 超时）。

### 四、清理

- launcher 33284 /T /F 精确终止；实例 5220/9380/23380 FREE；共享 4096(29888)/8770(24132)/23333(16492) owner 前后一致；offset 47 释放。

---

## 二十五、2026-11-09 F02-DEEP3 证据（append-only）

> 四锚已读；不宣称 f34 完全闭合；未写 public/current-note/DECISION_SHEET；未重启共享核/桥；23333 未触。

| 判据 | 证据 | 三值 |
|---|---|---|
| 全链节点矩阵（12 节点 + O8/O9，技术栈/sync-async/queue/await/retry/timeout/必要性） | `ledger/F02_DEEP_DIVE_3.md §一` | 已闭合 |
| D_abort 四段分解（65 样本，pre-O1）：A_pre 72.3% / A_guard 1.6% / A_stop 26.4% / A_persist −0.3% | `test_reports/f34/w3i/f02deep2/abort_decomposition.json` + `f02deep3/deep3_analysis.json` | 已闭合（继承，已复算） |
| total>proj 52/52；恒等式最大误差 0 ms；净增 1130 ms | `deep3_analysis.json.identity` | 已闭合 |
| O1 微基准 30×2：770.4→55.7 ms（13.83×）/ 834.3→176.2 ms（4.73×）；集合等价；65 真实目标 p50 32.5ms / p95 89.3ms | `f02deep3/o1_benchmark.json` / `o1_benchmark_subtree8.json`；F40 `o1_f40*/**` | 已取得（PASS） |
| O1 实现（children BFS + 全表回退） | `EurekaAgentService.ts`；cherry typecheck:node RC0 | 已实现 |
| O1 live post-O1 D_abort | 建模 868.6–925.2 ms（ESTIMATE） | **UNDECIDABLE（未跑）** |
| O8 预终止 overlay（非终态/不写 terminalFacts/真实终态优先/幂等/TTL） | `preTerminationOverlay.ts` + `preTerminationOverlay.r1.test.ts` 6/6；模块12 tsc RC0 | 已实现；live UNDECIDABLE |
| O9 面板 open 持久化 | `ClusterTreeTrigger.tsx`；cherry typecheck:web RC0 | 已实现；live UNDECIDABLE |
| reload 恢复（9 terminal / 2 running） | `f02deep2/final_stats.json.reload_subphases` + `deep3_analysis.json.reload` | 继承；2/11 running 残留候选 |
| HTML 报告（8 图内嵌） | `test_reports/f34/f02_report/F02_TERMINATION_REPORT.html` | 已闭合 |

- **不得**把 O1 后 D_abort 的建模估计当实测绿；**不得**把 reload ~11.2 s 当投影链时延；**不得**据本批宣称 f34 完全闭合。


---

## F02-EXTREME 第四轮证据（2026-11-09，append-only）

| 判据 | 证据 | 三值 |
|---|---|---|
| post-O1 live：A_pre p50 24.7ms（pre-O1 1129.8）、D_abort p50 350.6ms（pre-O1 1583.3） | `f02deep4/f02deep4_pre_stats.json`；`abort_decomposition.json`（source=f02deep4:pre） | 已闭合（实测） |
| 瓶颈份额 post-O1：A_pre 9.5% / A_guard 1.3% / A_stop 89.2% | `f02deep4_pre_stats.json.shares` | 已闭合 |
| N5 live：parent A_cascade 139.5→102.0ms；目标链无显著变化 | `f02deep4_pre/post_stats.json`（by_scenario A_cascade） | 已闭合 |
| N2 撤回（大子树 O(后代) 回归风险） | `MATRIX_AUDIT.md` + `pre_edit_snapshot/` | 已闭合（未落码） |
| reload 10/10 terminal at anchor；~9.0s 恢复 | `f02deep4/post_r0*/timeline.json`；`before_after.json` | 已闭合 |
| typecheck:node EXIT 0 | `run_pnpm.py run typecheck:node` | 已闭合 |
| F40：preflight PASS ×2；pre/post 各 50 case PASS | `f02deep4/{preflight_f40,preflight_f40_postN,pre_*_f40,post_*_f40}/**` | 已闭合 |

- **不得**据本批宣称 f34 完全闭合；分叉未决见 `F02_DEEP_DIVE_4_FORKS.md`。


## 2026-11-09 F02-EXTREME5 第五轮证据（append；不改判据强度）

| 判据 | 证据 | 三值 |
|---|---|---|
| O2 后置：abort 先发 + 并发枚举 + activity 后置；target 仍在 affected | f27ClusterActions 43/43（初版 7 红→preRegistryStates 修正） | 已闭合 |
| O3 B+C：跳冗余 interrupt + 确证 idle 才发帧（F6） | dev45 stdout `F20-E1/O3 cascade child confirmed idle` ×32；kTargetCount=3 | 已闭合 |
| O5 250ms：abort 路径死等已消除（源码） | processor.ts settleDeadline；typecheck 0；processor-effect 16/16 | 源码已闭合；live UNDECIDABLE（binary 未重建） |
| live D_total_click −18~−25% | f02deep4/round5b_*/timeline.json（n=8） | 已取得（reload n=1 UNDECIDABLE） |
| F40 五场景全 PASS；0 renderer crash | f02deep5/*_f40/** | 已闭合 |

- 不得据本批宣称 f34 完全闭合；O5 不得写成 live 已取得。

---

## 2026-11-09 F02-ROUND6 第六轮证据（append；不改判据强度）

| 硬闸门 | 证据 | 命中 |
|---|---|---|
| O5 代码：abort 路径完全跳过 settle（非 abort 保留 250ms） | `processor.ts`；变更档 §三 | **命中** |
| 目标单测 20/20（原 16 + 新增 4） | 变更档「目标单测（全文件）」 | **命中** |
| typecheck EXIT 0 | 变更档「typecheck」 | **命中** |
| 红先证两跑：旧 279/337/261ms→AssertionError；新 11/9/11ms→pass | 变更档「红先证」 | **命中** |
| binary SHA 变更 + 回滚备份可用 | `build_restart_evidence.json`（pre/post + backup shaMatchesOriginal=true） | **命中** |
| kernel lease / health / 真实 exe SHA / configHash | 同上 `verification.{lease,kernelHealth,kernelRealExe}` 全 PASS | **命中** |
| 桥 kernelChannel=up 且未重启；23333 未触 | 同上 `verification.{bridge,cherry,portOwners}` PASS | **命中** |
| 五类 + 新增三类（tool-in-flight / multi-session / long-tail）证据 | `f02deep6/round6_*/timeline.json`；`f40/**` | **命中** |
| 每类 n≥20（22/22/22/21/25/22/24，合计 158） | `stats_round6.json.totals` | **命中** |
| 红先证（tier 级）七类 all_ok | `redfirst_round6.json` | **命中** |
| 恒等式逐样本 0.0ms（172 样本） | `make_round6_report.py` 自检输出 | **命中** |
| F40 唯一入口 + 每 run ≤300s | 16 次调用（12 PASS / 4 BLOCKED）；elapsed ≤286.5s | **命中** |
| cleanup PASS（实例口 FREE；共享 owner 前后一致） | `cleanup.json` | **命中** |
| HTML 自包含：外链 0 / data URI 5 / 锚点无缺 | `make_round6_report.py` 输出 | **命中** |
| 旧入口顶部取代横幅 | ROUND5 + 第四轮 HTML 第 62 / 87 行 | **命中** |
| ＜300ms 点击→UI | 508.6–635.1ms | **未命中** |
| ＜1s 点击→UI（p50 七类） | 最大 p50 635.1ms | **命中（p95 尾部未全绿）** |
| verdict = PASS | 七类全 OBSERVABLE | **未命中（不写成 PASS）** |
| D_proj 投影链路 | 未动（下一杠杆） | **未命中（本轮授权面外）** |
| f34 完全闭合 | — | **未宣称** |

- 诚实登记：4 次 `BLOCKED(resource_avail_low)` 已重跑且 headline 只用 PASS 批；被排除批在 `stats_round6.json.blocked_attempts`。桥 `/healthz.kernelCheckedAtMs` 为重启前缓存（未刷新），但真实代理 200 确认连通。
- **不得**据本节宣称 f34 完全闭合；不得把 OBSERVABLE 写成 PASS。

<!-- F02-ROUND7-ADDENDUM-20261109 -->


---

## C-f34 · F02-ROUND7 证据（append-only；不改判据强度）

| 项 | 三值 | 证据 |
|---|---|---|
| D_proj 宏观拆解（A_main+B_render，n=124） | 已闭合（只读复算） | `f02deep7/log_decompose.json`；恒等式 `A_main+B_render=D_proj` |
| 瓶颈重定位（渲染段 74%） | 已闭合（证据支持） | DEEP7 §二/§三 |
| 「record 推送晚 / swapHold / 树规模 / 主进程仍慢」假说 | 已证伪 | DEEP7 §四 |
| `B_render` 内部 IPC vs commit 比例 | UNDECIDABLE | 需 R7 live 插桩（DEEP7 §七） |
| ＜300ms 点击→UI | 未达 | R6 seven-tier p50 508.6–635.1 |
| 产品代码优化（P1-a/b/P2） | 未实现 | proposal（DEEP7 §六） |
| R7 live 新样本 ≥150 | 未跑 | — |
| f34 完全闭合 | **未宣称** | — |

> 停手条件：不得把只读拆解写成「已优化」；不得据本轮宣称 ＜300ms 或 f34 闭合；P3 fast-path 严禁只改测量属性。


<!-- F02-ROUND8-ADDENDUM-20261109 -->

---

## 十八、2026-11-09 F02-ROUND8 证据（append-only；不改判据）

| 项 | 四值/三值 | 证据 |
|---|---|---|
| D_proj 全链矩阵（9 节点） | 已闭合（代码审计） | `ledger/F02_DEEP_DIVE_8.md §二` |
| R7 反向对照段（A_main +29.0ms） | 已闭合 | `stats_round8.json.r7_reverse.control` |
| R7 分 tier 漂移 / H1–H6 | 已闭合（假设卡） | `stats_round8.json.r7_reverse.per_tier_drift/hypotheses` |
| 离线复算（R6 124 / R7 157） | PASS（只读） | `analyze_round8.py`、identity 0.0ms |
| R8 P1-b 默认 OFF（代码） | 已闭合（代码级） | `terminalFlushSync.ts` + gate 测试 |
| gate 测试（F40） | PASS | `r8_tests/flushsync_gate/**`（2.6s） |
| 红先证（反事实默认 ON） | PASS（红侧成立） | `r8_tests/flushsync_redfirst/**`（FAIL，AssertionError） |
| typecheck:web | PASS | RC0，0 TS 错误 |
| R8 live（≥150） | **BLOCKED** | `preflight_r8.json`：4096/8770 DOWN；未重启 |
| B_render 内部 / H6 / R8 净收益 | **UNDECIDABLE** | 插桩协议已备，未取数 |
| ＜300ms | **未达** | R7 最近可测 single 597.4 |
| f34 完全闭合 | **未宣称** | — |

> **不得**把 BLOCKED/UNDECIDABLE 写成产品红/绿或 PASS。


<!-- F02-ROUND9-ADDENDUM-20261109 -->
---

## F02-ROUND9 证据面（append-only）

| 判据 | 三值 | 依据 |
|---|---|---|
| A_main / B_render 双链插桩 | **已闭合** | `f02Probe.ts` + `F02R9 A stage`；typecheck web/node RC0 |
| B_render 内部分账（diag3 完整 + diag1 佐证） | **已闭合（定性）** | diag3 帧→renderer 60% / store→commit 35% / commit→DOM 4%（diag1 72/21/6） |
| R9 七类 ≥150 | **BLOCKED（host CPU）** | 游戏 333% CPU；多数样本 STALL/inject_failed；非产品红/绿 |
| 配对 A/B（facts flushSync / 轮询 / P1-a/P1-b/P2） | **UNDECIDABLE** | 无配对样本；门控与命令已备 |
| ＜300ms | **未达** | 最近可比 R8 single 485.0ms（+185.0ms）；R9 不可比 |
| f34 完全闭合 | **未宣称** | — |

> **不得**把 BLOCKED/UNDECIDABLE 写成产品红/绿或 PASS；不得把受主机负载污染的单点当作代码回退。


---

## F02-ROUND9 完成轮证据面（append-only）

| 判据 | 三值 | 依据 |
|---|---|---|
| H6 专用通道实现 | **已闭合** | delivery/IPC/preload/renderer 去重/回退；typecheck web/node RC0；ON=dedicated / OFF=chunk 路由机判 |
| H6 净收益 | **无统计显著收益** | n=9+9 交错 A/B；Δtotal≈−1.8ms；帧→renderer 均值 ON 更慢；默认 OFF |
| 七类矩阵 ≥20 | **6/7 达成** | single 31 / tool 21 / chain 20 / parent 21 / deep 22 / long-tail 22；multi BLOCKED（0） |
| 配对 A/B（P1-b / facts） | **已闭合（均无收益）** | P1-b +37.2ms；facts s2c +24.5ms / total +57.2ms；facts 默认翻 OFF |
| 总有效样本 | **161** | 原始 timeline + 主进程日志复算 |
| ＜300ms | **未达** | R9 single p50 753.4ms（+453.4）；R8 可比口径 485.0ms（+185.0） |
| f34 完全闭合 | **未宣称** | — |

> **不得**把 BLOCKED/UNDECIDABLE 写成产品红/绿或 PASS；不得把新环境单轮绝对值写成代码回退。


---

## F02-ROUND10 证据面（append-only；不改既有判据强度）

| 项 | 三值 | 依据 |
|---|---|---|
| P1 共享 facts store 实现 | 已闭合 | `clusterTerminalFactsStore.ts` + hook；7/7 单测 + 红先证；web typecheck EXIT 0 |
| P1 净收益 | 无显著收益（ROLLBACK） | n=21/21；D_total +121.4ms（t=5.02，wins 0/7）；commit→DOM +158.9 |
| P2 跳过终态重探实现 | 已闭合 | `subtreeProbeSkip.ts` + Trigger；11/11 单测 + 红先证；web typecheck EXIT 0 |
| P2 净收益 | 无显著收益（ROLLBACK） | 14 对；D_total −10.6ms（t=−0.80，wins 7/7） |
| P3 结构/状态分段实现 | 已闭合 | module12 domain/view；14/14 + clusterTree 35/35；module12 tsc EXIT 0 |
| P3 净收益 | 无总收益（ROLLBACK） | 7 对；D_total −0.2ms（t≈0） |
| P4 mirror 唤醒实现 | 已闭合 | coordinator/mirror/IPC；7/7 + 既有 40 tests；node/web typecheck EXIT 0 |
| P4 净收益 | 显著（KEEP ON） | n=21/20；D_total −64.7ms（t=−2.26）；帧→renderer −378.1ms（t=−7.34） |
| 七类矩阵 ≥20 | 已闭合（7/7，总 153） | single 21 / tool 21 / chain 21 / parent 24 / deep 24 / multi 20 / long-tail 22 |
| ＜300ms | 未达 | single p50 363.4ms；gap +63.4ms；p95 757.1ms |
| f34 完全闭合 | 未宣称 | — |
| Worker 卸载 | NOT_DONE | 可选杠杆未做，不冒充 |

> **纪律**：P1/P2/P3 的 ROLLBACK 是「无显著收益 ⇒ 回滚默认 OFF」，不是产品红/绿结论；multi-session 本轮 20 可观测，不等于 R9 的 BLOCKED 被改写。不得把本轮写成 ＜300ms 或 f34 闭合。


---

## F02-R11 第十一轮证据面（append-only；不改既有判据强度，2026-11-12）

> 四锚+note 已读；未写 `public/`/`current-note.md`；共享核 4096 / 桥 8770 只读 attach 未重启；人类 Cherry 23333 未触；offset 51 自起自清。

| 项 | 三值/四值 | 依据 |
|---|---|---|
| R11 P5 入口订阅窄化（`__eureka_entry_narrow`，默认 OFF） | **已闭合（代码级）** | `entryEvidence.ts` + `ClusterTreeTrigger.tsx`；typecheck:web **RC0**；单测 **7/7** |
| R11 渲染段插桩（`render_start`/`render_end`，只读默认 OFF） | **已闭合（代码级）** | `ClusterTreeTrigger.tsx`；探针 `r11_segments` |
| R11 装置（dev-51 / 7 段 / identity_check / F40） | **已闭合** | `test_reports/f34/r11/harness/**`；红先证 RED 2（缺 mark / 40ms drift ⇒ AssertionError）+ GREEN abs_err=0.0 |
| 器械自检（live：注入可检索 / DOM 锚点 / 端口 owner） | **UNDECIDABLE** | 未注入（BLOCKED） |
| single 诊断 / 配对 A/B / 七类矩阵 | **BLOCKED(resource)** | F40 preflight `avail_mb=5421.2 < avail_floor_mb=6144`；`summary.json.cases[0].status=BLOCKED`，reason=`resource_avail_low`；有效样本 **0** |
| ＜300ms | **UNDECIDABLE** | R10 最近可比 single p50 363.4（p95 757.1），gap +63.4 |
| B_render 四项分解（R11） | **UNDECIDABLE** | 字段就位、无样本；R10 实测（4.8 / 2.4 / 170.4 / 48.4）保留作基线 |
| f34 完全闭合 | **未宣称** | — |

- 报告：`test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND11.html`（自包含，外链 0）；汇总：`test_reports/f34/r11/R11_SUMMARY.json`；变更档：`.trae/documents/20261112_模块0_F02第十一轮B_render收口与入口窄化.md`。
- **停止条件**：不得以 BLOCKED 写成产品红/绿；不得降低 F40 `avail_floor_mb` 或改判据凑绿；继续须先满足 6144MB 门或取得人类显式授权。


- **GN-004（R11）**：governance_submit 返回 madoka_inactive（当前 chatbox 模式，eureka 特有面不可达）⇒ **GN-004 不可用，已人工 checklist 替代**；独立审查待 eureka 模式恢复后重试。**执行者不自批闭合**。


---

## F02-R11 live 证据面（append-only；覆盖上节 BLOCKED 登记，2026-11-12 晚）

| 项 | 四值 | 依据 |
|---|---|---|
| ＜300ms | **未达** | single p50 317.8 / p95 693.4（n=21）；gap +17.8 |
| 七类矩阵 | **已闭合（OBSERVABLE）** | single 21 / tool 20 / chain 20 / parent 20 / deep 23 / multi 20 / long-tail 22 |
| B_render 四段 | **已闭合** | 4.1 / 0.6 / 151.0 / 35.4；identity max_abs_err 0.0（可求值样本） |
| store→commit 内部 | **已闭合** | render_wait 10.4 / render_body 0.5 / 子组件 render+commit 136.5 |
| P5 净收益 | **无（ROLLBACK）** | 7 对：Δ +2.9ms，t=0.05，wins 4:3；默认 OFF |
| R1 修复 | **已闭合** | ISO-Z 1/1；VERDICT=PASS；未用 deepseek-v4-pro |
| identity 不可求值 | **登记** | 6/146（parent 5 / deep 1），显式 n_unevaluable，未填 0 |
| GN-004 | **未发起/不可用** | 见 note；不自批闭合 |


- **GN-004（R11 live）**：governance_submit 已派发（child ses_e30790a35ffeh2xOPSKDL097UD），但执行返回 execution_failed / 「未取得 GN-004 子会话结论文本」⇒ **当前不可判定**；已人工 checklist 替代并登记，**执行者不自批闭合**，待重试或人类裁决。


---

## F02-R12 小规模证据面（append-only；2026-11-12）

| 项 | 四值 | 依据 |
|---|---|---|
| 小规模档定义 | **已冻结** | R5 n=8；R10.1 “single n≈8”；R12 = single 3 对 = 9/臂 |
| ON p50 / p95 | **355.2 / 785.9** | `stats_small.json`（n=9） |
| OFF p50 / p95 | **451.3 / 734.4** | 同上 |
| 配对 Δ / t | **−63.2ms / −0.42** | 3 对（方差主导，不显著） |
| identity | **3/3 + 3/3 case ok，0 不可求值** | FRAME_LOG 修复 |
| store→commit（ON vs OFF p50） | **163.3 vs 148.5** | memo(Cube) 未降该段 ⇒ 证伪 |
| <300ms | **未达** | ON p50 355.2 |
| 大规模 / parent | **未执行 / 未验证** | 停止规则 |
| GN-004 | **待发起** | 不自批闭合 |

- **GN-004（R12）**：已派发（child ses_e302b050affe1YQ7Moeo9HuvzE）；governance 返回 execution_succeeded 但结论为 **当前不可判定**（仅读取开头，无实质判词）⇒ **不自批闭合**，交人类裁决/后续复审。
- **清理（R12）**：dev-51 精确 PID 清场，cleanup.json verdict=PASS；5224/9384/23384 FREE；4096(29028)/8770(17960) 不变；23333(32184) 未触；offset 51 已 RELEASED。


---

## F02-R13 证据面（append-only；2026-11-13）

| 项 | 四值 | 依据 |
|---|---|---|
| 七项 p50（ON） | **D_total 439.6 / D_proj 426.1 / D_abort 50.2 / A_main 117.9 / B_render 303.1 / D_commit 110.5 / D_DOM 22.5** | `r13/stats_r13.json`（n=21） |
| OFF 对照 p50 | D_total 263.8 / A_main 104.8 / D_commit 108.0 / D_DOM 28.9（n=22） | 同上 |
| 快/慢模式 | ON 快 268.9（12）/ 慢 523.3（9）；OFF 快 253.4（17）/ 慢 486.0（5） | 同上 `fast_slow` |
| 路径 | iso 21/21；fallback **UNDECIDABLE**（force 未 honored / STALL） | `samples[].path` |
| A_main | 117.9（F34，decide→frame emit）；F701 `A_main_kernel` 31.5/409.0 为不同语义，未混算 | 决策 §5 |
| 红先证 | 缺 frame_emit ⇒ AssertionError；40ms 加性 ⇒ AssertionError；全字段 ⇒ pass | `r13/harness/red_first/**` |
| 器械自检 | live：nonce 可检索 / DOM 锚点命中 / 端口 owner=dev-51 | 本批样本 |
| 器械缺陷 | 同实例 OFF→ON 切臂后 waiting_flip STALL（AB 模式） | 已披露，非产品红 |
| GN-004 | 待发起/不得自批 | — |

- **GN-004（R13）**：已派发（child ses_e2e6efdd1ffeOhr6qhbpwHSDe1），governance 返回 execution_succeeded 但结论 **当前不可判定**（无实质判词）⇒ **不自批闭合**。
- **清理（R13）**：dev-51 精确 PID 清场，`r13/cleanup.json` verdict=PASS；5224/9384/23384 FREE；4096(29028)/8770(17960) 不变；23333(32184) 未触；offset 51 已 RELEASED。


---

## F02-R13.5a finalize 证据面（append-only；2026-11-13）

| 项 | 四值 | 依据 |
|---|---|---|
| K1 关键结论一致性 | **PASS** | `finalization/verification.json`；raw 逐样本复算 + 独立叶 `ses_e2acd344effefjVdQpNo6G7Fpi` |
| A_main_kernel 子区间 | **21/21** | `pairing_audit.json`；req/idle ∈ [stop_start, stop_end] |
| 因果账本 p50 | **A_main 183.0 / amk 23.0 / 152 中位 151.6 / preflight 63.0 / post_idle 67.0（p95 1174）/ frame 1.0** | `summary/summary.json` + `raw/p13_reanalysis/final_ledger_b_new.csv` |
| p50 可加性 | **不可相加（和 164.0 ≠ 151.6）** | `decision.md §2`；`report.md §1` |
| H4 / H7 / H8 | **CONFIRMED（定义错配，器械健康）/ PASS / 对 152ms 证伪（限定）** | `hypotheses.json`；`decision.md §4` |
| 红先证 | **6/6**（含 F 越窗/错 session 拒绝） | `redfirst/redfirst.json` |
| F40 入口 | **PASS 1/1；但 P0 追溯缺口** | `f40/r13_5a_entry/summary.json`；R-1 |
| key 脱敏 | **0 命中**（45 文件；`deepseekapi.md` 仅路径注释） | `summary/key_scan.txt` + finalize 独立复扫 |
| 旧口径清理 | **已清**（`hypotheses.json` 0.0 → null；`contract.md:16` 已加注） | F1 / F2 |
| 机制残差 | **UNDECIDABLE** | preflight 子腿 ~59ms 窗口 / post_idle_confirm mirror vs SSE |
| GN-004 | **CAUTION-PASS**（`ses_e2aeb4cb2ffeIRqsVDcofUAYn4`；MF1–MF10 已核） | `summary/gn004.json` |
| R13.5a 闭合 | **不宣称闭合** | 最终验收归人类 |

- **残余**：R-1 F40 追溯缺口（下一轮首件事 = 经 `test_entry_adapter.py` 复跑单案）；R-2 redfirst `generated_at=null`；R-3 `final_ledger_b_new.json` 大小写重复键；R-4 机制 UNDECIDABLE；R-5 顺序非随机/臂不平衡。
- **清理（finalize）**：未起任何实例/进程，故无清场对象；未触共享 4096/8770/23333；未写 public。

### R-1 收口轮（append-only，2026-11-13）

| 项 | 四值 | 依据 |
|---|---|---|
| F40 单案 | **PASS 1/1** | `f40/r13_5a_entry_rerun_r1/summary.json`（run `20261113T141311Z_26524`） |
| 单案步骤 | **7/7** | `.../01_r13_5a_entry.py/progress.txt` + `entry_result.json.steps` |
| 产物在案 | **是** | `summary.json` / `key_scan.txt` / `entry_result.json` 均在 case 证据目录 |
| 时间戳 | **晚于脚本** | entry `14:13:11Z` > script mtime `14:12:40Z` |
| key | **0 命中** | 复跑扫描 82 文件 / `NO_SECRET_PATTERN_HIT` |
| 旧证据 | **保留** | `f40/r13_5a_entry/**`（21:23:29）+ blocked/draft 尝试 |
| R-1 | **已闭合** | 上列六项同时成立 |
| 其它残余 | **只登记** | R-2 / R-3 / R-4 / R-5 不伪装修复；R13.5a 不宣称闭合 |
---

## F02-R13.5b 证据面（append-only；2026-11-14）

| 项 | 四值 | 依据 |
|---|---|---|
| B-new live | **PASS 21/21（F40 执行）** | `r13_5b/raw/b_new_r135b/**`；F40 `r13_5b/f40/**` |
| probe judge | **UNDECIDABLE 21/21（guard_face_not_established）** | `out/p10_b_new_r135b_*/timeline.json` |
| A_main（clean, n=21） | **118.9 / 196.1** | `analysis/per_sample_r135b.csv` |
| preflight | **36.0 / 64.0**；truth 31 / gov 3 / kind 4 | 同上 |
| post_idle | **39.0 / 78.0**（first poll→frame） | 同上 |
| A_main_kernel | **29.1 / 47.7** | 同上 |
| store→commit | **132.2 / 233.6**；label layout ~101ms | `analysis/a0_ext.json`、R13 raw |
| D_DOM | **36.0 / 69.3**；max 95.2（无慢簇） | 同上 |
| R13.5 tail | 3/4 = 1177/1173/1236ms ≈ 1200ms mirror max-age | `analysis/summary.json.tail_cases` |
| 时间戳闭环 | **max err 1.04ms** | `analysis/redfirst_r135b.py` GREEN |
| 红先证 | **10/10（但 #3/#5 区分力不足，M6）** | `analysis/redfirst.json` |
| F701 | 31.5 vs 409.0，n=20，不可比 | `analysis/f701_matrix.md` |
| A0 dev/nplus/prod | 100/100/100；prod commit=0 → FAIL(red_first_failed) | `a0_static/REPORT.md` |
| key | **0 命中 / 1270 文件** | `analysis/key_scan.json` |
| 片墙 | **违规**：377/387/390/446s > 300s | 过程登记 |
| GN-004 | **CAUTION-PASS**（`ses_e29f76becffeNSJQ4SOorUYTkm`） | 不自批闭合 |


## F02-R13.5c ????append-only ? 2026-11-14?

| ? | ?? | ?? |
|---|---|---|
| B_render ?????? | **PASS????** | `r13_5c/analysis/segments_direct.csv`?frame?stream / stream?store / store?commit / commit?DOM ????? |
| A_main ?????? | **PASS????** | `summary_r135c.json`??? max err 1.04ms |
| 22.4ms ??? | **??? p50 ????** | `frame_emit?store_post` p50 3.8/mean 33.1/p95 199.1 |
| D_DOM ?? commit | **UNDECIDABLE** | `seq=null`?? trace/longtask?`closure/ddom_second_commit.md` |
| O2 ?? | **NOT_REPLAYED / UNDECIDABLE** | `closure/o2_replay.md`?A_main=pre-O2 |
| G5 ??? | **UNDECIDABLE(???)** | `closure/g5_bridge_kernel.md` |
| G8 synth | **CLOSED(mechanism) / FAIL(truth_only_missing_finish)** | `closure/g8_synth_replay.md` |
| guard | **CLOSED(definition) 21/21 native?D_proj ?? terminal_record** | `closure/guard_face.md` |
| post_idle case20 | **CLOSED(mechanism)** 579.5+185+2?case7/13/18 1200ms fallback | `closure/post_idle_tail.*` |
| commit?paint | **? CLOSED / ? UNDECIDABLE** max 308.5 = observer 53.6 + paint 254.9 | `closure/commit_to_paint.*` |
| ?? SET-A/B | **PASS?????** 21 vs 19????? | `stats_exclusion/**` |
| ?? | **R13.5c 0 ? live??????** | `incidents/R13_5B_INCIDENTS.md` |
| GN-004 | **PASS?closure ?????????** | `ses_e29ae0350ffe0MdbjIzCHgzRw5` |

---

## 2026-11-24 人类闭合（append-only）

> 人类 2026-11-24 指令：F34 闭合。本段只登记闭合状态与证据；不改旧文、不改判据强度、不伪填已修、不宣称整体通过。

| 项 | 三值 | 依据 |
|---|---|---|
| F34 支线 | **已闭合（program-level, human directive 2026-11-24）** | 人类指令 + 本批四锚 append |
| C-f34-1 | 已满足 | 设计定稿 + GN-004 警示放行 + 人类 2026-10-20 批准 |
| C-f34-2 | 实现已落地；T1/T8 未重跑 → accepted residual | `closure_f34_20261104.md` R2 |
| C-f34-3 | 已闭合（2026-11-04 授权口径） | `closure_f34_20261104.md` §二 |
| C-f34-4 | 已闭合（case0 复验） | `test_reports/f34/w1/clean_20261103/CASE0FG2/**` |
| C-f34-5 | 已闭合（四锚 append） | 本批五处 append |
| CP-f34-2 / CP-f34-final | **未闭合（不随本闭合外溢）** | 条件未闭合 / W1-β 未启动 |
| 证据对齐 | R18 最终报告仅现状对齐 | `test_reports/r18/R18_FINAL_REPORT.{md,html}` |

### Accepted residual（未修复，接受为残余）

- O2/O3 阶段日志缺失（编码事故恢复后）；O2 delta `NOT_REPLAYED / UNDECIDABLE`。
- G5 桥端点零观测；G8 synth replay 机制闭合但 `FAIL(truth_only_missing_finish)`、无入口/判据。
- D_DOM 二次 commit 触发 `UNDECIDABLE`；commit→paint 254.9ms 主线程占用 `UNDECIDABLE`；post_idle 3/4 无 idle 事件 `UNDECIDABLE`。
- 片墙过程违规：377/387/390/446s > 300s（每案仍 ≤120s）。
- T1/T8 当前版本未重跑；typecheck 预存在错误（人类已授权接受）；渲染层类型投影交 f27 所有者。
- 过程性：B-old/A2 复用旧栈、顺序非随机、A_main 绝对值需分列。

- **档**：`.trae/documents/20261124_模块0_F34_F701_F701a闭合.md`
