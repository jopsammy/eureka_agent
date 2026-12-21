# E15 · HARDENING_W92 — 共享路径回合起点 + verified/counted 消费契约 + S6 结构化字段 + STALE_MAX 标定

> **角色**：W92 中层（`modules/模块0_核适配层` + `modules/模块14_崔判官系统` 写面；共享核/桥只读 attach、不重启）。
> **元纪律逐节点召回**：`G0-zero-mask-meta-discipline-ritual`（已显式调用，中层 ref）＋ `M4-ringofamphoreus`（本支线授权写模块0/14；共享核/桥只读、不重启）＋ `cross-branch-coordination`（TSL：共享面只读）。
> **性质 / claim 上限**：`model-conditional`；真实代码 + 真实共享核/桥活测 + 受控自检 / 回归。**不宣称产品闭合**。
> **三值口径**：**已确认 / 未闭合 / 当前不可判定**（逐项标注，不压扁）。
> **证据根**：`test_reports/f38/f38b_w92_hardening/20261202T062744Z/`。
> **唯一入口纪律**：本文 pytest / 红队直跑为**回归与自检**，非正式 adapter 取证；`rc ≠ 结论`。

---

## §0 交接摘要（三段）

- **(1) 工程过程**：读 `TURN_START_W87 / GAP_CLOSURE_W84 / GN004_FIX_W85 / CLOSEOUT_W90` → 共享核 23336 / 桥 8770 只读 attach 起 1 个真实会话并核对 `message.user→turn_start` → 枚举 `checkpoints.jsonl`/`PublishResult` 消费方并修 bench 的 null 陷阱 → 用真实 prokaryon `dispatch_tool` deny 形状测 S6 结构化覆盖并改 detector（error_code + call-state 目标回填）→ 扫 `heartbeat_timeout × max_restarts` 与 `STALE_MAX` 曲线并落文档 / 常量 → 回归。
- **(2) 交接状态**：`未闭合`（四项机器可验部分全绿；正式 adapter 复取证 / 真实共享面 *deny* 样本 / 人类闭环未做）。
- **(3) 最终结果**：共享路径 turn_start **PASS**；消费契约结论 + bench null 陷阱**修**；S6 结构化覆盖 public 2/2（旧 0/2）；STALE_MAX 推荐值 **60s（max(60, h·(r+2))）**；回归 26 + 27 passed、红队 26/26 PASS。

---

## §1 共享路径上的回合起点（补 W87 的 BLOCKED）

### 1.1 现象
W87 已在 dev-harness（进程内真实 `ExecutionService` + fake OpenAI）证明 `message.user→turn_start`，但**共享桥/核的 SSE 端到端 = BLOCKED**（无隔离栈、共享面只读）。

### 1.2 结论（**PASS**）
在**共享核 23336 / 桥 8770（只读 attach，未重启）**上跑 1 个真实会话并观察共享桥 `GET /api/event?session_id&after_seq`（生产端同款 replay 面）：

```
session_id  ses_tezljd4yy32uy6tdustaowjz   (POST /api/session agent=eureka, 200)
prompt      "请只回复一个字：好。不要调用任何工具。"  (200)
raw_types   session.created=1 message.user=1 session.status=1
            session.next.step.ended=1 part.text=1 session.idle=1
turn_start  ∃1：decision_rule=turn_start  pre_exec=True  durable_seq=1
            message_id=msg_5lj7a733g4uidu3ai5holnkl  role=user
S0 边界     session.idle=1（S0 idle/terminal 边界仍在，history 含 skipped 窗口）
fixed_points_superset_s0 = true   elapsed=8.4s（≤5min）
```

- **`decision_rule=turn_start` 在共享路径上产生**、`pre_exec=true`（prompt 受理 `execution.py:1229` 先于 `_start_worker:1259`）。
- **固定点集合 ⊇ S0**：同一真实流里 `turn_start` 与 S0 `session.idle` 边界**并存**（turn_start 只追加、不替换）。
- 另一真实共享会话 `ses_pslhzozyyf7rip7brtdrsclp`（`message.user` seq=1）经同路径重放亦得同一 turn_start（见 `ses_pslh_raw.jsonl`）。

### 1.3 共享桥是否转发 `message.user`（**是，无需改共享面**）
- `modules/模块0_核适配层/u0_kernel_adapter.py:2913,3540`：`message.user` 显式**原样透传**（不加分支）。
- `modules/模块0_核适配层/u0_http_bridge.py:9518-9534`：全局 `_enqueue(event)` 透传（W87 diagnosis 锚点）。
- 生产端 `cui/producer.py:433` 已识别 `message.user`。**无缺失，不给补丁。**

### 1.4 证据
`task1_live.json`、`raw_frames.jsonl`、`ses_pslh_raw.jsonl`、`probe_t1_live.py`。

---

## §2 `verified/counted` 消费契约

### 2.1 现象 / 契约
- checkpoint 行 `verified/counted = null`（发布时未知；verify 是发布后回读）。
- 权威值：内存 `PublishResult.verified/counted`（bool）＋ 发布后写 `attestations.jsonl`（旁路，join 键 `trigger_id/root/seq`）。

### 2.2 结论
| 问题 | 结论 |
|---|---|
| 盘上 `null` 被误当"未验证"？ | **生产消费方全部不解释 verified/counted**（只读 seq/root/coverage）⇒ 生产侧**没有** null 误读；唯一潜在陷阱在 bench（见下）。 |
| attestation 是否被读？ | **生产侧 0 读**（仅测试读）。权威值经进程内 `PublishResult` / `producer.snapshot()["published"]` 向下游流动；磁盘旁路目前是**write-only**（未来磁盘消费者须走 `attestation_for`）。 |

消费方清单（全文 `task2_consumers.json`）：`cui/api.py:420`、`cui/adapters/fs/storage.py:266`、`cui/cli.py:206`、`oracles/executable.py:1197,1260`（皆只读 seq/root）、`模块0 u0_gb2_endpoints.build_checkpoint_view:714`（`publisher.dag()`，不含 verified）、u0 governance/anchor/injection（checkpoint_ref ≠ cui 行）、cherry `useMessageOperations.ts`（`{seq,root}` rollback，无 verified/attestation）。

### 2.3 修（本支线写面）
- `bench/f38b/consistency.py:605 _fp_proxy`：`not r.get("verified")`（把 `None` 当"未验证"）→ `r.get("verified") is False`（`None` = unknown，不计数）。**红先证**：`None` 记 0.0、`False` 记 1.0。
- UI/Cherry：**无消费方，无需补丁**。

### 2.4 证据
`task2_consumers.json`；`tests/test_f38b_w92_hardening.py::TestW92NullTrap`。

---

## §3 S6 结构化字段（`decision/resource/target` 覆盖）

### 3.1 现象（真实样本）
- 真实共享会话 10 个 tool 帧：`decision/resource/target` **0/10 存在**；真实 prokaryon deny 形状 3 个：`decision/resource/target` **0/3（0%）**、`error_code` **3/3（100%）**。
- 原因：prokaryon 不产 `decision/resource/target`（用 `error_code` + `content.detail`，`session/builtin_tools.py:886`）；且 `tool.result` **不携带** input 路径（`arguments` 只在 `tool.call`），故旧 detector 对真实拒绝只能走**文案回退**。

### 3.2 修（structured 优先，文案回退；加 detector 标签）
`modules/模块14_崔判官系统/cui/producer.py`：
1. `normalize_event` 新增 `error_code`（prokaryon `tool.result` / `tool.call` / opencode `part.state`）。
2. 新增 `deny_facts()`（structured-first：① `decision`+public target；② real 形状 `error_code∈deny` + public target；③ public target + 权限 token；④ 文案回退），返回 `decision/resource/target/target_path/public_target/error_code/detector/detector_basis`。
3. `_v2_observe_tool` 从**前序 `tool.call` 的 call-state** 回填 `target_path`（修 prokaryon result 无 input 的缺口）；S6 信号 detail 增 `detector/detector_basis/decision/resource/target/target_path/error_code`。
4. `classify_public_deny` 保留原 `(bool,detector)` 签名（向后兼容）+ 可选 `fallback_target`。

### 3.3 覆盖（真实 prokaryon deny 形状，`task3_s6_coverage.json`）
```
public deny 的形状：2 例（eureka / GN-004 写 public/）
OLD structured 检出：0/2      NEW structured 检出：2/2（basis=error_code，target 回填 public/…）
error_code 存在：3/3          非 public path_not_allowed 误报 S6：0
```

### 3.4 证据
`task3_s6_coverage.json`、`probe_t3_s6.py`、`probe_t3_capture.py`；测试 `test_prokaryon_error_code_public_deny_is_structured`（含 RED 反事实 `test_red_result_frame_only_is_not_structured`：仅结果帧 → `text`，必红）。

---

## §4 `STALE_MAX` 标定

### 4.1 模型
暂态崩溃每 `heartbeat_timeout h` 复检、可在第 `k∈[1,r]` 次重启于 `k·h` 恢复。若 `STALE_MAX s < k·h`（对会恢复的那次），则在恢复完成前触发 `f1_stale_q` 假降级。故
`false_downgrade_rate(s) = #{k∈1..r: k·h > s}/r`；陈旧容忍 = `s`（永久死亡后仍服务冻结 q 的秒数）。
推导默认 = `max(60, h·(r+2))`。

### 4.2 曲线（默认 h=10, r=3）
```
s=2,5s→1.000   s=10,15s→0.667   s=20,25s→0.333
s≥30s→0.000   （r·h=30s 即零假降级临界；默认 60s 含 +2 抖动余量）
```
派生网格（节选）：`h=10,r=3→60`、`h=20,r=3→100`、`h=30,r=5→210`、`h=60,r=5→420`。

### 4.3 推荐
**保留 `max(60, h·(r+2))`**。依据：`s ≥ r·h` 才零假降级；`+2` 给 ≥2 个心跳周期的抖动/末次存活检测余量；`60s` 底限使默认配置（h=10,r=3）的永久死亡约一分钟内暴露。
**告警**：若运维把 `h` 调很大（如 h=60,r=5→420s=7min 冻结 q），需权衡——可用 `EUREKA_B4_STALE_MAX_S` 下调换更短陈旧容忍（代价：假降级率上升，见曲线）。不建议无条件硬 cap（会重新引入假降级）。

### 4.4 配置 / 文档更新
- `cui/f1/concurrency/b4/process_learner.py`：标定注释 + `STALE_MAX_DERIVED_MARGIN=2` 常量 + `_resolve_stale_max_s` docstring。
- `cui/f1/concurrency/b4/__init__.py`：导出 `STALE_MAX_DERIVED_MARGIN`。
- 证据：`task4_stale_calibration.json`、`probe_t4_calib.py`；测试 `TestW92StaleCalibration`（含 RED：过小 STALE_MAX 必现假降级）。

---

## §5 回归（本机直跑，非正式 adapter）

| 套件 | 结果 |
|---|---|
| `test_f38b_w92_hardening.py` + `w84_gap_closure` + `w85_gn004_fix` | **26 passed** |
| `test_cui_producer` + `w87_turn_start` + `w87_real_turns` + `w76_default_on` + `wiring_s0_regression` + `cui_anti_disaster` | **27 passed, 7 subtests passed** |
| 红队 dev `rtv2_run_all`（24+2） | **26 PASS / 0 FAIL / 0 BLOCKED / 0 UNDECIDABLE** |

**语义不变量**：S0 路径未改（`wiring_s0_regression` 绿）；`classify_public_deny` 旧签名兼容（w84 S6 用例绿）；B4 陈旧/隔离语义未回退（w85 绿）。

---

## §6 三值边界 / 残余（不压扁）

- **已确认（model-conditional）**：① 共享路径 `turn_start`（decision_rule=turn_start / pre_exec=true / ⊇ S0）PASS；② 生产消费方不误读盘上 null、attestation 生产侧零读（bench null 陷阱已修）；③ S6 真实 deny 形状 structured 检出 0/2→2/2、非 public 误报 0；④ STALE_MAX 曲线与推荐值。
- **未闭合**：真实共享栈上的 *permission deny* 活样本（本轮未对共享面触发写拒绝；用真实 prokaryon `dispatch_tool` deny 形状取证）；正式 MDLT adapter 复取证；人类闭环。
- **当前不可判定**：生产侧是否有未来磁盘消费者需要 verified（当前无需求，`attestation_for` 契约已备）。
- **诚实边界**：本轮对共享核/桥**只读 attach、未重启**；仅新建 1 个真实会话（已 terminal）。未杀任何非自身 PID；未改 `public/**` / `.eureka/**`；未起 electron/offset 实例。

---

## §7 文件清单 / task_id 台账

**修改**：
- `modules/模块14_崔判官系统/cui/producer.py`（`error_code` 归一 / `deny_facts` / `_v2_observe_tool` call-state 目标回填 / S6 detail 扩展）
- `modules/模块14_崔判官系统/cui/f1/concurrency/b4/process_learner.py`（STALE_MAX 标定 + 常量）
- `modules/模块14_崔判官系统/cui/f1/concurrency/b4/__init__.py`（导出）
- `modules/模块14_崔判官系统/bench/f38b/consistency.py`（`_fp_proxy` null 陷阱）

**新增**：
- `modules/模块14_崔判官系统/tests/test_f38b_w92_hardening.py`
- 本文件 + 证据 `test_reports/f38/f38b_w92_hardening/20261202T062744Z/`
- `.trae/documents/20261202_模块14_W92共享路径与硬化.md`

| 角色 | subagent_type | actual_agent_id（逐字） | 交付物 | 状态 |
|---|---|---|---|---|
| 本会话（W92 中层） | —（内联执行；四项共享 `producer.py` / `process_learner.py` 单一写面，拆分会写冲突） | **当前不可判定**——本会话为被拉起方，未见自身 `task` 工具返回的 `ses_…`；由拉起方（主线程）捕获回填 | 本文件 + 四项修 + 测试 + 证据 | 不宣称闭合 |
| 下级 subagent | — | 未拉起（共享写面 + 资源门；被测共享核/桥属只读共享面，非委派） | — | N/A |
