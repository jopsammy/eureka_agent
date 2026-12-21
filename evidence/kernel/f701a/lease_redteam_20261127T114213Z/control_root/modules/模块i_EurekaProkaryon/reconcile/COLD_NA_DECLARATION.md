# COLD_NA_DECLARATION · 真相冷面状态（`N/A` → `IMPLEMENTED`）

> **状态更新（2026-11-12，FULL-BUILD · 组 B）**：`cold_plane_status` 由 `N/A` 改为 `IMPLEMENTED`。
> 冷面实现 = `cold/**`（`store.py` / `consumer.py` / `replay.py`）+ `reconcile/reconcile.py` 三方对账。
> **历史声明原文完整保留在下方**（自下方「A0 真相冷面 N/A 声明」标题起，逐字节未删改；
> 原文 `sha256 = bf19678bf77272ea110339aa9f022f17ae4f2a79627aec90af5d36f674ae115e` / `14836 bytes`，
> 可由 `cold_na_check.py` 复算）。

```json
{
  "cold_plane_status": "IMPLEMENTED",
  "blocking_assertions": 0,
  "implementation": {
    "package": "cold",
    "consumer": "cold/consumer.py",
    "store": "cold/store.py",
    "replay": "cold/replay.py",
    "reconcile": "reconcile/reconcile.py"
  },
  "metrics_impact": {"M1": "none", "M2": "none", "M3": "none", "M4": "none"}
}
```

`cold_plane_status="IMPLEMENTED"`　`blocking_assertions=0`

> **性质不变**：冷面仍是异步旁路（只读副本、可并行、可重放、**阻塞断言 = 0**）；
> 关闭冷面时热面写路径行为不变（`cold/test_cold.py` 静态扫描 + 运行期对照）。
> `N/A` 时代的理由 / 风险 / 触发条件（T1–T6）作为历史保留；T1/T2 仍是「对账成为 M1/M2/M4
> 判据前置」的警戒线。

---

以下为 `N/A` 时代原文（2026-11-10；**append-only 保留，未删改**）：

# COLD_NA_DECLARATION · A0 真相冷面 `N/A` 声明

> **身份**：F701 · `A0-COLD` 工作包产物（G-T 真相面组）。**落点**：`modules/模块i_EurekaProkaryon/reconcile/`。
> **判据**：`checklist.md` **FC-11**（冷面可并行、可重放、**阻塞断言 = 0**；`N/A` 须理由 + **F0 复核**）。
> **依据**：`contracts/architecture_contract@0.md` §一（四平面表 `truth_cold` 行）· `spec.md` §7.1 · `topology.md` §三 `A{n}-COLD` 行 / §八 brief / §十二 假设 6 · `tasks.md` §3.3。
> **标注**：本声明为 `[推断]`（「冷面缺失不影响 M1–M4」），**须 F0 复核**（S-13）。本包**不含**任何 live 测试，不含任何实测位。

---

## 一、声明（范围与状态）

1. **A0 不实现真相冷面**：不实现任何**对账（reconcile）/ 闭合（closure）/ 锚点 / 审计（audit）**逻辑。本目录**只有声明与机判脚本，没有冷面实现**。
2. **保留的只是界面定义，不是实现**：冷面的职责边界（异步消费、**只读账本**、**可并行**、**可重放**、**不阻塞执行路径**）作为契约口径保留在 `architecture_contract@0 §一` 与 `spec.md §7.1`，**本包不落任何代码**。
3. **状态 = `N/A`**：这是三值（已闭合 / 未闭合 / 当前不可判定）**之外的显式声明**——既不写成「已完成」，也不写成「未闭合」或「当前不可判定」。`N/A` 的含义是：**本轮该面按契约不出实现，且该缺席经论证不影响本轮四指标**。
4. **本包闭合 ≠ 冷面完成**：本包交付的是「声明的产出」（本文件 + 机判脚本 + README）的闭合；**冷面本身的状态恒为 `N/A`**，直到触发 §四 的纳入条件。
5. **不做的事**：不实现对账；不实现闭合判定；不实现审计报表；不写 `event/**` 之外的任何面；不写 `public/**`、`.eureka/**`、`test_reports/**`。

---

## 二、理由：为什么不影响 M1–M4（逐指标论证）

> 判定口径：指标定义与判定式见 `spec.md §5.1` / `§5.5`；观测原则为**外部探针**，**不采信核内自述**（`spec.md §五` 导语）。逐项问同一问题：**该指标的读数链路上是否出现冷面？**

| 指标 | 读数链路（spec §5.1） | 冷面是否在链路上 | 结论 |
|---|---|---|---|
| **M1** `A_main_kernel` | `interrupt` 请求时刻 `t0` + 外部状态帧 + DB `event` 计数 + `appended_at_ms` | **否** | `none` |
| **M2** 100 会话吞吐 / 队列深度 | 注入器计数 + `/healthz` 计数 + DB 行增长 + 进程数 / 迁移日志 | **否** | `none` |
| **M3** 每会话内存 | OS 进程树 RSS 合计（本实例 PID 集合） | **否（无进程）** | `none` |
| **M4** 崩溃隔离 / 恢复 | 外部 kill + 消费者行为 + 真相面重建 + 读模型重建 | **否** | `none` |

**M1（只依赖热面 durable 事件 + 状态帧）**：共同端点 = 「`interrupt` → 外部可观测静止」，判据只用 ①`[t, t+W_ms]` 内无新增 durable 事件（读数 = DB `event` 行计数不变）②状态帧报 `idle` / 非 busy；处理臂附加断言只用 `terminal_count == 1` 与 `post_terminal_events == 0`（`spec.md §5.5` M1 判定式）。三者全部落在**执行面**（interrupt 回执 `accepted_at_ms`、状态帧）+ **热面**（`event` 表、`seq`、`appended_at_ms`）。冷面是对账/闭合/审计的**异步旁路消费者**，既不产出这三类读数，也不参与判定式 ⇒ 缺席不改变 M1 的外部可观测性与判定结果。

**M2（只依赖热面写入吞吐与队列）**：读数 = 稳态 events/s + 队列深度峰值/稳态 + 有界性 + 背压可见 + AEP 扩缩/迁移记录，来源为注入器计数、`/healthz`（`events_appended_total` / `queue_depth` / `pool.*`）、DB 行增长、`app_scale_event`（`architecture_contract@0 §六` M2 行）。冷面首轮**零实现** ⇒ 不进入写入路径、不引入额外写放大、不占用 worker/队列、不产生背压耦合；其缺席使 M2 链路更短而非更长 ⇒ `none`。（注：这正是「不阻塞」在 M2 上的可机判含义——冷面若实现，**必须**是异步旁路；N/A 是该性质的最强形式。）

**M3（只依赖进程树 RSS）**：口径 = `(Σ 进程树 RSS/Private @ N − @ N=0) / N`，按**本实例进程树 PID 集合**取 OS 读数（`spec.md §5.1` M3 行）。冷面**没有进程、没有线程、没有常驻内存** ⇒ 不出现在 PID 集合中 ⇒ 分子分母均不受影响 ⇒ `none`。

**M4（只依赖热面重建与 fail-closed）**：三分量 = 受影响 session 比例 / fail-closed（409·503 + 机器可读错误码）/ 有界恢复（`recovery_bounded`）。恢复的**重建源**是**热面账本 + 读模型投影**（`architecture_contract@0 §六` M4 行：「状态可由账本重建」；`readmodel_contract@0` 只读可重建）；冷面是对账/审计层，**不参与重建路径**，也不在 `M4_pass` 判定式（`spec.md §5.5`）中出现 ⇒ `none`。

**共同前提（F0 应复核的推断本体）**：上述四项均以「冷面 = 纯异步旁路消费者、零执行路径依赖」为前提。该前提的**结构性证据**见 §三（依赖边单向 + 静态扫描 0 命中）；**实证证据本轮不存在**（无 live 测试），故本声明整体为 `[推断]`。

---

## 三、不阻塞证明（执行路径零依赖冷面）

### 3.1 结构性证据（依赖方向单向）

| 证据 | 内容 | 位置 |
|---|---|---|
| E-1 | 唯一权威边表中冷面只有**入边** `A{n}-HOT → A{n}-COLD`（「无热面则冷面无输入」）；**不存在** `COLD → EXEC/HOT/READ/METER/PREREG` 任何出边 | `topology.md §四 D7`；§四 边表 |
| E-2 | 四平面职责表：冷面「**不阻塞执行路径**」；热面「不重对账/闭合/审计」；执行面「不写裁决、不写终态、不做闭合」 | `spec.md §7.1` |
| E-3 | A0 架构契约：冷面「**A0 内 = 否（N/A 声明）**」，指标关联栏为「—」 | `architecture_contract@0 §一` |
| E-4 | 不变量 J1：冷面**异步、可并行、可重放、不阻塞**（工程推论） | `spec.md §六 J1` |
| E-5 | 最大独立集 MIS 中 `COLD` 与 `READ` 同属 `MIS-C-2`，仅依赖 `HOT`；`A_max` 含 `COLD` 但**与执行面无交叉** | `topology.md §五` |

### 3.2 静态扫描（可机判、可复算）

**扫描范围**：`modules/模块i_EurekaProkaryon/{session,aep,event,readmodel}` 下全部 `.py`。
**命中定义**：`import reconcile` / `from …reconcile import` / `import_module(…reconcile…)` / `__import__(…reconcile…)` / `reconcile.<attr>` 调用。纯注释行不计（不可执行）。

**复算命令**：

```powershell
python "D:\eureka_agent\modules\模块i_EurekaProkaryon\reconcile\cold_na_check.py"
```

**实测结果（2026-11-10 本包自检，真实输出见 §六.3）**：`imports_found = 0`，`blocking_assertions = 0`，`status = "PASS"`，退出码 `0`。
**扫描覆盖**：`session/`、`aep/`、`event/` 均已扫（文件数与字节数见输出 `scanned`）；`readmodel/` 本轮**尚未建立**，记入 `missing_dirs`——目录不存在即零文件即零依赖，不构成盲区豁免（若 `A0-READ` 落盘后引入 `reconcile` 依赖，重跑本脚本即 FAIL）。

### 3.3 FC-11「可并行 / 可重放 / 阻塞断言 = 0」在 `N/A` 下如何成立

| FC-11 要件 | `N/A` 下的满足方式 |
|---|---|
| **可并行** | 冷面无实现 ⇒ 不与任何工作包竞争共享写面/装置窗口；`MIS-C-2 = {COLD, READ}` 并行合法（`topology.md §五`） |
| **可重放** | 可重放能力由**热面**承载（append-only + `seq` + `event_id` 去重 + replay，`event/store.py`）；冷面无状态、无产物，重放语义为空集 ⇒ 不引入重放风险 |
| **阻塞断言 = 0** | 静态扫描 0 命中（§3.2）+ 依赖边单向（§3.1 E-1）⇒ 执行路径上不存在以冷面为前置的断言 |

---

## 四、风险与触发条件（何时必须提前纳入）

> 原则：`N/A` **不是永久豁免**。任一触发条件成立，该轮**不得**以 `N/A` 放行，须按右列动作处置；**由 F0 或该轮 owner 判定触发**，不由本包作者自行裁定。

| # | 触发信号（可观测） | 后果 | 动作 |
|---|---|---|---|
| **T1** | 某轮的 `recovery_bounded` / M4 恢复判据被改写为**需要冷面出具对账报告**（如「跨源一致性通过才算恢复」） | 冷面成为 M4 判据前置 | **该轮 `BLOCKED`**（不得以 `N/A` 放行）；纳入最小冷面后再判 |
| **T2** | M1 / M2 判定式引入**账本-投影一致性 / 去重对账 / 终态唯一性复核**类断言（当前判定式不含，见 `spec.md §5.5`） | 冷面成为 M1/M2 判据前置 | **该轮 `BLOCKED`**；或将该断言移出 M1/M2 判定式（须 F0 记录） |
| **T3** | **F0 复核**判定「冷面缺席影响某指标的外部可观测性」 | `N/A` 论证不成立 | **A1 提前纳入**：`A1-COLD` 从 `N/A` 转为最小实现，**阻塞断言仍须 = 0** |
| **T4** | 出现**跨源分叉争议**（如「后台跑了但界面没有」类三方对账需求）且需要审计面给出裁决证据 | 审计能力成为证据链必需 | 提前纳入最小审计消费者（只读、异步、不阻塞） |
| **T5** | FC-11 的「可并行/可重放」被要求以**实证**（而非结构 + 静态扫描）证明 | 当前证据等级不足 | 降级为 `当前不可判定`，上报人类裁决（不自行放行） |
| **T6** | 任何面（`session/`/`aep/`/`event/`/`readmodel/`）出现对 `reconcile` 的 import 或调用 | 依赖方向被破（违反 I-5 真相单写与「冷面不阻塞」） | **立即 FAIL**（本脚本即判）；回退该改动 |

---

## 五、F0 复核义务（S-13）

**F0 必须逐条复核本声明，不得以「作者已自述」替代复核**。复核清单（6 项）：

- [ ] **R1**：确认 A0 内冷面确为 `N/A`（`architecture_contract@0 §一` 与 `spec.md §7.1` 一致），且本包**无**冷面实现代码。
- [ ] **R2**：逐条复核 §二 四指标论证——特别确认 **M4 恢复判据**（`spec.md §5.5`）中**不含**冷面对账输入。
- [ ] **R3**：复算 §3.2 静态扫描（命令见该节），确认 `imports_found = 0` 且 `readmodel/` 缺失状态已如实记录。
- [ ] **R4**：确认 §四 T1–T6 触发条件已落到本轮/后续轮的检查点（不得只写在声明里而不进 checklist）。
- [ ] **R5**：判定本声明的证据等级——结构证据（E-1..E-5）+ 静态扫描成立，但**无实证**；确认是否接受 `[推断]` 级别放行。
- [ ] **R6**：给出结论：**成立**（`N/A` 维持，A1 仍 `N/A`）或 **不成立**（→ A1 提前纳入最小冷面）。

**复核落点**：`test_reports/f701_eureka_prokaryon/feedback/**`（F0 反馈包内），并在 `note.md` 登记结论；`checklist.md` 的 `A0-COLD` 行状态以该结论为准。
**不成立的处置**：`A1-COLD` **提前纳入**——从 `N/A` 转为最小实现（异步只读消费 + 可并行 + 可重放 + **阻塞断言 = 0**），并重跑本脚本（此时 `cold_plane_status` 不再是 `N/A`，本脚本对该轮的判定随之失效，须改用实现态判据）。

---

## 六、可机判字段

### 6.1 机器可读块

```json
{
  "cold_plane_status": "N/A",
  "blocking_assertions": 0,
  "metrics_impact": {
    "M1": "none",
    "M2": "none",
    "M3": "none",
    "M4": "none"
  }
}
```

### 6.2 人读等价行

`cold_plane_status="N/A"`　`blocking_assertions=0`　`metrics_impact={"M1":"none","M2":"none","M3":"none","M4":"none"}`

### 6.3 本包自检实测（2026-11-10，真跑，未伪造）

```
$ python "D:\eureka_agent\modules\模块i_EurekaProkaryon\reconcile\cold_na_check.py"
{
  "blocking_assertions": 0,
  "imports_found": [],
  "status": "PASS",
  "checks": {"no_reconcile_dependency": true,
             "declaration_machine_fields_valid": true,
             "declaration_exists": true},
  "scanned": {"dirs": ["session","aep","event","readmodel"],
              "file_count": 19,
              "missing_dirs": ["readmodel"],
              "bytes_scanned": 210106},
  "elapsed_ms": 27,
  "timed_out": false,
  "deadline_s": 60.0
}
EXITCODE = 0    （进程级 wall ≈ 127ms，含 python 启动）
```

### 6.4 红先证（两跑制：判据必须能红，防器械假绿）

| 跑 | 构造 | 期望 | 实测 |
|---|---|---|---|
| **RED-A** | 临时根下 `session/bad_import.py` 含 `from …reconcile import cold_na_check` | `FAIL` / `imports_found ≥ 1` / exit 1 | `status=FAIL`、命中 `session/bad_import.py:1`（`kind=from-import`）、exit `1` ✅ |
| **RED-B** | 临时声明 `cold_plane_status="已完成"` + `blocking_assertions=3` + `M1="some"` | `FAIL` / 字段错误 ≥ 3 / exit 1 | `status=FAIL`、`field_errors` 5 条（状态非 N/A / 断言非 0 / M1 非 none / 两处人读行缺失）、exit `1` ✅ |
| **反假阳** | 临时根下文件仅以**注释 / docstring / 字符串字面量**提及 `reconcile` | `PASS` / 0 命中 | `status=PASS`、`imports_found=[]`、exit `0` ✅ |
| **前置缺失** | 声明文件不存在 | `FAIL` / `exists=false` / exit 1 | `status=FAIL`、`blocking_assertions=2`、exit `1` ✅ |

> 结论：三条判据（依赖命中 / 声明字段 / 文件存在）均**能红且能绿**，非恒真。临时探针目录位于 `%TEMP%\opencode\cold_red*`（仓外），已清理；本包写面未越界。

---

## 七、边界（本包不写什么）

- **不写** `session/**`、`aep/**`、`event/**`、`readmodel/**`、`compat/**`、`contracts/**`、`test_reports/**`、`public/**`、`opencode/**`、`.eureka/**`。
- **不实现**任何对账/闭合/审计逻辑（含最小 stub）——本包**只声明**。
- **不启实例**、不发网络请求、不跑 live 测试。
- **不把 `N/A` 写成完成态**：`N/A` 是面级状态，本包闭合是包级状态，两者不得互代。

---

## 八、交接（三段，强制）

**(1) 工程过程**：读 `architecture_contract@0 §一`（`truth_cold` 行）→ `spec.md §7.1` / `§5.1` / `§5.5` → `topology.md §三 A{n}-COLD` / `§四 D7` / `§五 MIS` / `§八 brief` → `checklist.md FC-11` → `tasks.md §3.3`；产出本声明 + `cold_na_check.py` + `README.md`；真跑机判脚本取证。

**(2) 交接状态**：`A0-COLD` = **`N/A` 声明已产出**（`已闭合`指本包声明闭合）；**F0 复核 = 未开始**（S-13 义务未履行前，`N/A` 仅为 `[推断]`）。冷面面级状态 = `N/A`。

**(3) 最终结果**：本包产出 3 个文件（声明 / 机判脚本 / README）；机判脚本实测 `imports_found = 0`、`blocking_assertions = 0`、`status = PASS`、退出码 `0`（60s 代码级时间墙内）。**未闭合项**：F0 复核（S-13）；`readmodel/` 尚未建立（其落盘后须重跑扫描）。
