# CHANNEL_A_REAL_W77 — F1-v2 真实产品路径通道 A（L0–L5）经 adapter 唯一入口

> **性质 / claim 上限**：`model-conditional`，真实产品路径实测。**不宣称**产品可用 / 九成 / causal / 已闭合。三值口径：已确认 / 未闭合 / 当前不可判定。
>
> **召回（逐字）**：`G0-zero-mask-meta-discipline-ritual`（显式调用，中层 ref）＋ `M4-ringofamphoreus`（本支线写模块0/14；涉共享核/桥只读、不重启）＋ `cross-branch-coordination`（TSL：共享面只读）。
>
> **权威证据**：`test_reports/f38/f38b_w77_ca_real/20261201T104037Z/`（`summary.json` + 每层 `L0..L5/{preflight,time_wall,result,case_result,detail,resources,orphans,progress}.json|log` + `L0/L1/L2/L4/redfirst.json` + `L3/{l3_raw_sse.jsonl,l3_report.json}`）。
>
> **代码**：`modules/模块14_崔判官系统/tests/w77_real_path.py`（real-path oracle）· `w77_run_case.py`（adapter 入口 runner）。

---

## §0 输入文档缺失（如实登记）

任务指定的两份输入在本仓**当前不存在**：

- `E14\DEFAULT_ON_W76.md` — **缺失**（`E14/` 仅有 `LIVE_E2E_W75.md` / `SCALE_LAW_W72A.md` / `THREAD_ARCH_W72E.md`）。
- `E12\CHANNEL_A_REDTEAM_W68.md` — **缺失**（根目录**无 `E12/` 目录**）。

替代输入（同支线既有权威件）：`test_reports/f38/f38b_w76_default/20261201T095147Z/SUMMARY.md`（W76 default-on 真实栈 PASS(model-conditional)，但其证据**未经 adapter 资源门**，preflight avail=4429<6144）；`test_reports/f38/f38b_w68_ca|f38b_w68_rt/*` + `tests/w68_oracle.py|w68_run_case.py`（W68 通道A/红队，**进程内 mock**，L0–L5 + R1–R8 全 PASS）。W77 的差异动机 = W68 是进程内 mock、W76 未经 adapter 门 ⇒ W77 在**真实产品路径**上经 adapter 走 L0–L5。

---

## §1 前置门（adapter 实测，非叙事）

| 门 | 结果 | 判定 |
|---|---|---|
| `avail ≥ 6144`（adapter `read_avail_mb_stable` 中位） | preflight **10171.4MB** | `PASS` |
| 共享桥 `GET :8770/healthz` | 200（`EurekaU0Bridge/1.0`，pid 39292） | `PASS` |
| 共享核 `GET :23336/healthz` | 运行期 **flapping**（见 §6-3；最终证据轮 L3 期间已恢复 200） | `PASS`（带残差） |
| provider / model | `Cherry-deepseek / deepseek-v4-flash`（密钥只读注入，未打印） | `PASS` |
| 自有 offset 实例 | **未起**（scope：CUI/producer 链路无需渲染层 UI；全 electron start_dev ≈2.6GB/80s 超出单案 120s 且逼近资源门） | 见 §6-4 |

---

## §2 真实路径设计（W77 与 W68 的本质差异）

| 层 | W68（参照） | **W77（本件，真实路径）** |
|---|---|---|
| L0/L1 | 进程内模块 | **真实 `cui` 模块**（真实 import，无 mock） |
| L2 | 进程内 `CheckpointProducer` fixture | **真实 `模块0_核适配层.u0_cui_producer` 子进程** ↔ 私有真实 HTTP SSE，真实磁盘，父进程读 `checkpoints.jsonl` |
| L3 | 强 replay 仿真 | **共享桥/核只读 attach + 真实 `eureka` 会话**（经 `POST /api/session` + `/prompt`，真实模型回合） |
| L4 | tmp fixture | **真实文件与磁盘**（真实 workspace，真实 add/rollback） |
| L5 | 进程内注入 | **真实 producer 子进程故障注入**（坏/缺快照、env 关、**崩溃重启**、并发两会话） |

**f1 触发确定性装置（诚实标注）**：非 L3 层以 `--f1-snapshot` 注入**稠密 v2 快照**（`global_counts=[1e5,0]` ⇒ 任意桶 p≈0.99999），使「一次完成的可逆写 ⇒ 一次 step 决策」确定可判；这是测试用快照、非出厂快照。L3 用同一稠密快照 + `--baseline-prefix sandbox/undo_turn_e2e/f38_w77_ca`（见 §6-1）。

---

## §3 矩阵（adapter `summary.json`：`counts={PASS:6, FAIL:0, BLOCKED:0, UNDECIDABLE:0, STALL:0, TIMEOUT:0}`，exit=0，wall=29.184s）

| 层 | 用例 | 四值 | 关键证据 |
|---|---|---|---|
| **L0** 契约/静态 | L0.1–L0.5 | **5/5 PASS** | 默认臂=F1-v2（config+producer parser）；`F1PolicyV2` 冻结接口 + 出厂 `cold_start_v2.json` 载入；`PublishResult` 字段；p() 零 IO/确定性；scalar/leakage/v2-S3 守卫 |
| **L1** 单元 | L1.1–L1.6 | **6/6 PASS** | v2 hit↑/miss↓；冷启动 p0=0.0638 + 收缩权重；Hawkes 校准 p∈[0,1] + snapshot；brier/ece；v2 快照往返；v2-via-v1 fail-closed |
| **L2** 跨进程 | L2.1–L2.2 | **2/2 PASS** | 真实子进程写 **3 条 step 行**：`arm_id=F1-v2`/`decision_rule=f1_probability`/`seed`/`propensity`(str)/`verified`/`counted`；`f1_arm_state.version=f1-policy-v2/2.0.0`；S0 记录 arm-free |
| **L3** 集成（真实栈） | L3.1 | **1/1 PASS** | 真实会话 `ses_vfyfyfj2voi3ioittbpd2qd3`：`decisions=1 arm=F1-v2`、published `step:ses_vfyfyfj2voi3ioittbpd2qd3:1` `coverage=complete`；`counters.malformed=0` |
| **L4** 黄金路径 | L4.1 | **1/1 PASS** | 真实磁盘 write→point→persist(root/digest)→read→verify→undo（新文件 pre-image absent 恢复） |
| **L5** 故障注入 | L5.1–L5.5 | **5/5 PASS** | 坏快照→S0；缺快照→S0；`EUREKA_F1_DISABLE=1`→S0(disabled)；**producer 崩溃→重启恢复**（无假 complete）；**并发两会话**隔离 + checkpoint seq 严格递增 |

> **真实子进程计数（L3 `l3_report.json`）**：`counters.frames=69 / events=17 / data_lines=41 / fed=25 / duplicate_skipped=16 / malformed=0 / drain_errors=0`；`exit_reason=stop_file`；`baseline_prefixes=["sandbox/undo_turn_e2e/f38_w77_ca"]`。

---

## §4 真实会话证据（L3，端到端）

- 会话：`ses_vfyfyfj2voi3ioittbpd2qd3`（新建，`agent=eureka`，`model={id:deepseek-v4-flash, providerID:Cherry-deepseek}`）。
- 真实帧（`L3/l3_raw_sse.jsonl`，25 帧）：`session.created` / `message.user` / `session.status` / `part.reasoning.*` / `message.assistant`×2 / **`tool.call`×1 + `tool.result`×1** / `part.text.*` / `session.terminal`。
- 真实写：`tool.result = {name:"write", ok:true, content:{bytes:1, path:"sandbox/undo_turn_e2e/f38_w77_ca/w77_a.txt"}, error_code:null}`。
- F1-v2 反应：`history=[f1_loaded, f1_decision(sampled=True,arm=F1-v2), published(step:…:1, complete), skipped(window)]` ⇒ **一次真实完成写触发一次 F1-v2 step 打点并落盘**。

---

## §5 红先证（两跑制，判据非恒真）

`L0/L1/L2/L4/redfirst.json` 全部 `green_ok=True ∧ red_detected=True`：

- L0.default_arm、L0.p_io、L0.schema、L1.update_dir、L2.fields、L4.undo —— 每条判据均「正向通过 + 反事实断言被检出」。L3/L5 的判据为真实观测（真实会话/真实 crash），其反事实由判据结构内建（坏快照/缺快照/禁用/崩溃均要求落到 S0 或恢复，构成先红后绿）。

---

## §6 残差 / 未闭合（三值，不压扁）

1. **`--baseline-prefix` 缺口（真实产品路径关键残差，需升级）**：prokaryon `tool.call/tool.result` 在工具**执行后**追加（`normalize_event` → `pre_exec=False`），producer 对「新建文件的 prokaryon 写」before-image 只能来自「上一窗口 after / 启动基线前缀」。`start_dev._spawn_cui_producer` **未传 `--baseline-prefix`** ⇒ `_baseline_covered=False` ⇒ `pre_image_unavailable:write` ⇒ **F1-v2 不产生 step 决策/打点**（已用真实捕获帧在进程内确定性复现）。本件 L3 显式加 `--baseline-prefix sandbox/undo_turn_e2e/f38_w77_ca`（producer 支持的选项）后 step 打点成立。**这是 stock product spawn 的真实路径缺口，建议交产品侧评估**（本件不擅自改 start_dev 生产代码）。
2. **session-scoped attach 的瞬时 HTTP 500**：早前诊断轮（同 harness，未加 baseline-prefix）曾见桥对 `GET /api/event?session_id=…` 返回 `HTTP/1.1 500 Internal Server Error`，producer 记为 `malformed_frame`（`counters.malformed=1`）。最终证据轮复跑 `malformed=0` ⇒ 属共享面瞬时故障，不是稳定必现；如实登记。
3. **共享核 23336 flapping**：执行期观察到核 23336 由 down→自愈 up（桥 `/healthz` 报 `kernelChannel:down` 后恢复）。**本支线未 start/stop/restart 任何共享核/桥**（仅 `GET /healthz` + `POST /api/session|/prompt` 常规客户端调用 + 自身 producer PID 精确停止）。这是共享核自身伸缩/self-heal，非本次操作。
4. **全 electron offset 实例 = 范围未启用（非被测路径 BLOCKED）**：CUI producer + F1-v2 链路不需要渲染层 UI，且全栈 ≈2.6GB/80s 会逼近 `avail` 门且超单案 120s；故按 W75/W76 同口径走「真实 producer 产品路径 + 共享核/桥只读 attach 真实会话」。
5. **稠密快照为测试装置**：L0–L5 的确定性依赖注入的稠密 v2 快照；出厂 sparse 快照（p≈0.064）下的真实打点密度/性能不在本件（属 W74/W76 口径）。
6. **未宣称闭合**：本件为 `model-conditional` 真实产品路径通道 A 实测；不宣称产品可用/九成/causal；人类闭环与产品侧 baseline-prefix 修复未做。

---

## §7 清理与共享面

- 每案运行时进程由 adapter 记录 PID 树精确管理；`orphans.json` **6/6 为空**（`kill_method=nil`，producer 均经 `--stop-file`/EOF 自退）。核对：无残留 `u0_cui_producer` 进程。
- **未重启/停止共享核或桥**；未领用/改 spectrum offset 登记表（未起 dev 实例）。
- 产生测试件：`sandbox/undo_turn_e2e/f38_w77_ca/w77_a.txt`（1B，治理允许前缀内）；证据全落 `test_reports/f38/f38b_w77_ca_real/20261201T104037Z/`。
- 副作用（如实）：L3 及先期诊断在**共享核**上新建了若干 `ses_…` 会话（最终证据会话 `ses_vfyfyfj2voi3ioittbpd2qd3`；先期诊断会话见各自临时目录 `l3_report.json`）。未删除（删除亦属共享面变更）。

---

## task_id 台账（rules-7-a §四）

| 角色 | subagent_type | actual_agent_id（逐字） | 交付物 | 状态 |
|---|---|---|---|---|
| 本会话（W77 中层） | —（直接会话执行） | `当前不可判定`（未见 `task` 工具返回的 `ses_…`；若由拉起方分发请回填） | 本文件 + `w77_real_path.py` / `w77_run_case.py` + 证据目录 | 不宣称闭合 |
