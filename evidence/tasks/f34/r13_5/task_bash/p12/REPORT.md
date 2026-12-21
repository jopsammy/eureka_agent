# R13.5 · P12 REPORT：child 登记验证 + B-new / B-new-nplus / A1 / A2

> 任务：P11 已修 router/status + synthesizer，但 cherry `agents.db` child 行未验证（dev-51 未起，
> `BLOCKED(instance)`）。P12 = 起栈 → 验证 child 落库 → 正式臂 n≥21 → 分析 → 清理。
> 边界：只写 `test_reports/f34/r13_5/**`；未改产品 / `public/**` / cherry 源 / U0 / `r12_equiv3` /
> F701 freeze / N++ 默认。key 只读注入子进程 env，未打印、未落盘、未进 argv。

## 0. 结论（一句话）

**child 登记 = `REGISTERED_LIVE`（truth + cherry `agents.db` 双面实测，父链可解析）；四个正式臂
= `BLOCKED(resource_avail_low)`，n=0。** 不据 null 数据做 renderer 判断；不改 N++ 默认。

## 1. child 登记验证（实测）

### 1.1 取证路径

- 起栈（独立实例）：prokaryon `23336` → bridge `8771`（strict，`kernel_backend=prokaryon` 读回全真）
  → dev-51（`5224/9384/23384`，CDP 9384 可连：`GET /json/version` 200）。
- 通过 F40 唯一入口跑 1 条 F34 single 风格 prompt（含 nonce）；案例在 **t=46s 被资源地板拦下**
  （`BLOCKED`，非产品判定）。其**持久化副作用**（truth DB / `agents.db`）在案例结束后只读取证。

### 1.2 实测值

| 环 | 实测 | 判定 |
|---|---|---|
| truth child | `ses_ld6esh6ndkys26gyyqf6jcp6`，parent `ses_hg4v4ecqsfoxzwk6joro7ib3` | — |
| child title | `F02S-F02SI1794551073_0 (@general subagent)`（`(@X subagent)` 签名成立） | PASS |
| `session.created.parentID` / `info.parentID` / `info.id` | 三者一致（parentID 指向父、info.id=child） | PASS |
| nonce 命中 | `nonce_sessions = [parent, child]`，child 文本含 `OK-S-<nonce>` 模板 | PASS |
| child terminal | `session.terminal reason=failed` @ +120.8s（栈拆除/中断后结算） | 记录 |
| **cherry `agents.db`** | child 行 `session_1794551076083_qzx06t1ki`；`agent_session_id=ses_ld6e…`；`parent_session_id=session_1794551059633_8iddmgbgn` | **PASS** |
| 父链可解析 | 父行 `agent_session_id=ses_hg4v4…`（= parent kernel） | **PASS** |
| synthesizer | `agents.db` 行只能由 cherry `handleSubagentStart` 写入 ⇒ `subagent-start` 帧已投递并被消费 | 隐含 PASS |

- 证据：`task_bash/p12/evidence_child_registration.json`、`f40/p12_smoke_b_new_p12_0/**`。
- **注意**：上述 agents.db 行来自**资源 BLOCKED 案例**的副作用；F40 case 本身 = `BLOCKED`，
  不等于「登记门通过」的 F40 PASS。`bridge /session/status`（G5）与 kernel `GET /session/{child}`（G6）
  在本轮**未复查**（栈已拆）——两项以 P11 live 证据为准（P11：桥 status 含 child、kernel 投影
  title+parentID、合成器 start/finish 全绿）。

### 1.3 门器械自检（离线，红先证两跑制）

`f40/p12_gate_selftest`（经 F40，0.54s，`PASS`）：8/8 检查全绿——

- `truth_session_exists` / `truth_nonce_in_child_text` / `cherry_row_parent_resolves`：**RED 侧**
  用伪 child id / 伪 nonce ⇒ 期望 `AssertionError` 成立；**GREEN 侧** ⇒ 真值通过（非恒真）。
- `find_child_resolves_pair`（parent/child 配对）、`terminal_present`、`fabricated_nonce_no_child`、
  `cherry_fabricated_child_none` 全真。
- `G8_synth_declared_live_only`：G8 仍只由 live 回放覆盖（P11 23 单测 + 绿回放），本离线测试不重复证明。

## 2. 正式臂

| arm | 实例/栈 | 状态 | n | 证据 |
|---|---|---|---:|---|
| B-new（N++ off） | dev-51 → 8771 → 23336 | **BLOCKED(resource_avail_low)** | 0 | `f40/p12_smoke_*` |
| B-new-nplus | 未起栈 | **SKIPPED(condition)**（B-new A_main p50 = null） | 0 | `analysis/p12_summary.json` |
| A1-frame-only | 未起栈 | **NOT_RUN(BLOCKED_RESOURCE)** | 0 | 同上 |
| A2-quiescent | 未起栈 | **NOT_RUN(BLOCKED_RESOURCE)** | 0 | 同上 |
| A0-static | P9 headless n=100 复用 | PASS（不重跑） | 100 | `harness/p9_final_summary.json` |

### 2.1 资源实测（为什么 BLOCKED）

- 空闲基线：7.84–8.21GB（28.36GB 机器，另有 6 个 opencode 会话 ~15GB commit + Trae ~5GB）。
- dev 栈稳态：**6.33–6.86GB**；F40 地板 = **6144MB**。
- 案例内实测下探：`6069.4` / `6102.4` / `6133.6` / `6140.6` MB（墙 = 6144）——**差 3.4–75MB**。
- 一次尝试已推进到 `sample_start`（prompt 已注入、child 已出生并被登记），但在地板处被拦下，
  无法完成 terminate/measure → **无 OK 样本**。
- 5 次起栈中另有一次在 boot 后 300s 内未回到 6144+512（平台 ~6338）→ 直接 `BLOCKED`。
- 处置：按 AGENTS §4.15/§4.16 停手，不叠加负载、不改地板、不改产品。retry 只做「等待同一地板恢复」，
  **未放宽任何阈值**。

## 3. F34 指标 / 段 / 未归属

| 项 | 值 |
|---|---|
| F34 `A_main`（B-new） | **null**（n=0；不是 0） |
| `A_main_kernel`（分列） | 引用 P6 n=21：p50 6.7 / p95 8.3ms（未在 P12 重跑，不与 F34 A_main 混） |
| 七段 `frame_to_stream / stream_to_store / store_to_commit / commit_to_ui / …` | 全 null（无 OK 样本） |
| 逐样本恒等式 | 不可评估（null，非 0） |
| 未归属 max | **null**（不可评估）；`>30ms ⇒ UNDECIDABLE` 未触发 |
| 慢阈值 | 预注册不变：A0 p99 65.73 + 30 = **95.73ms** |

## 4. H1–H10（P12 增量）

| H | P12 判定 | 证据 |
|---|---|---|
| H7（接线 / A_main 转移） | **登记阻断解除**（child→cherry 落库实测）；**A_main 跨核转移仍 UNDECIDABLE**（无样本） | §1.2；`analysis/p12_summary.json` |
| H1（frame→store/IPC/SSE） | 对旧 170ms **FALSIFIED**（P6）；B-new **UNDECIDABLE** | 无 OK 样本 |
| H8（旧核队列/帧突发） | direct **FALSIFIED**（P6 恒等式 0.0ms）；indirect **UNDECIDABLE** | 同上 |
| H2（React commit/DOM） | 位置成立（P6/P9）；成分 **UNDECIDABLE** | feature-off 未跑 |
| H10（labels/rails/camera） | **UNDECIDABLE** | feature-off 未跑 |
| H3（post-commit/二次 commit） | 作为唯一原因 **FALSIFIED**（P9 n=3）；n≥21 **UNDECIDABLE** | P9 |
| H9（rAF/GC/paint） | **UNDECIDABLE（已收窄）** | 无 trace/periodogram |
| H4（器械） | 门器械 **PASS**（离线 8/8 两跑）；跨臂 **UNDECIDABLE**（无样本） | `f40/p12_gate_selftest` |
| H5（N++ 副作用） | **SKIPPED(condition)** | B-new A_main null |
| H6（dev vs production） | **NOT_RUN**（不在范围） | — |

## 5. R14 决策（不优化 renderer）

1. **H7 的登记阻断已消除**：P11 修复在真实链路生效（truth + `agents.db` 双证），R14 无需再补登记。
2. **当前唯一阻断是运行窗口（资源）**：dev 栈稳态 6.33–6.86GB vs 地板 6144MB，案例内下探 6069–6140MB。
3. 恢复可测需要的动作：跨支线协同释放 ≥0.5–1.0GB（TSL / §4.15），或由人类对一个 R13.5 轮次给出
   **书面资源口径**；随后复跑 B-new n≥21，再按条件决定 B-new-nplus 与 A1/A2。
4. **不得**据当前 null 数据做 renderer 优化；**不得**改 N++ 默认 ON。

## 6. 墙 / 清理 / 边界

- 每 case 经 F40：case 120s / whole 120s / step 30s / stall 30s；外层 135s；campaign 总墙 6000s。
- 清理（5 次运行）全部 `cleanup=PASS`：23336 / 8771 / 5224 / 9384 / 23384 **FREE**；
  4096 / 8770 / 23333 owner **不变**（未重启共享面）。
- 写面：仅 `test_reports/f34/r13_5/**`。产品源码 / `public/**` / cherry 源零改动
  （`modules/**` 下仅有共享栈自身运行时 data/log 写入，非本次代码改动）。
- GN-004 未发起；**不因本报告自批闭合**。

## 7. 产物索引

| 文件 | 内容 |
|---|---|
| `task_bash/p12/p12_child_check.py` | child 登记门（G1–G8，红先证两跑制） |
| `task_bash/p12/p12_gate_selftest.py` | 门器械离线自检（8/8） |
| `task_bash/p12/run_p12.py` | 起栈 + smoke 门 + 正式臂驱动（F40 唯一入口） |
| `task_bash/p12/inspect_after_block.py` | BLOCKED 案例的只读副作用取证 |
| `task_bash/p12/evidence_child_registration.json` | 登记实测快照 |
| `task_bash/p12/p12_finalize.py` | 分析/账本/决策/台账聚合（幂等） |
| `analysis/p12_summary.json`、`analysis/arms.json["p12"]` | 结构化结论 |
| `f40/p12_gate_selftest/**`、`f40/p12_smoke_*` | 原始证据 |
