# BP-2 门清单（G-A..G-E）· 状态与判据（2026-11-15 实测）

> **用途**：BP-2 产品实现的**开工闸门**。任一门未过 ⇒ `BLOCKED(gate)`；只允许离线 harness / 审计 / 计划。
> **状态口径**：`过` / `部分` / `未过`；**不允许**"大概过了"。每项给**可复算命令**。
> **本轮结论**：**G-A/G-B/G-C/G-E 未过，G-D 部分** ⇒ **BP-2 不得启动**（本轮只交付离线 harness）。

| 门 | 判据（通过条件） | 检查命令（PowerShell） | 当前状态 | 谁解 |
|---|---|---|---|---|
| **G-A** public 契约落盘 | `public/schema/terminal/` 存在 7 个 schema + 族 CHANGELOG；`validate_contract.py` 对落盘件通过；s0601 记录在案 | `Test-Path public/schema/terminal` | **未过**（`False`；目录不存在） | Geass（s0601）+ 人类 V2 裁决（当前 `awaiting_human`） |
| **G-B** pyi 2.1.0 落盘 | `public/interface_stub/U0_kernel_adapter.pyi` 含 4 个新符号（`fetch_session_state` / `fetch_active_sessions` / `subscribe_events(after_seq)` / `fetch_session_messages(after_seq,limit)`）且版本号 2.1.0；**既有符号零改** | `findstr /c:"fetch_session_state" /c:"fetch_active_sessions" /c:"after_seq" /c:"__version__" public\interface_stub\U0_kernel_adapter.pyi` | **未过**（0 命中） | TX-1 提案（已备）+ s0601 + Geass |
| **G-C** CP1 写面二次登记 | `.eureka/specs/F701-a/note.md §14.5` 的 BP 行由「未生效」改为**逐文件生效清单**（adapter / bridge / `u0_bp_projection.py` / 测试 / 证据域） | `findstr /n "BP（BP-2" .eureka\specs\F701-a\note.md` | **未过**（现写「**未生效**；待 V2 public 落盘 + 契约冻结后逐文件二次登记」） | PL（V3/V2 后登记） |
| **G-D** TX-2 可用于 U0 消费 | ① 契约冻结（依赖 G-A）；② TX-3 `/state` 可读（`confirmed_at`/`terminal` 可用）；③ U0 有只读消费点 | `dir test_reports\f701a\tx`（看 `tx2/**`；**无 `tx3/`**）；`findstr /n "TX-3" .eureka\specs\F701-a\subs\F701-a-TX\tasks.md` | **部分**：TX-2 有草案实现与证据（`tx/tx2/evidence/TX2-TWO-RUN-04`、`FC-TX-2.1/2.2 已证明`、`2.3 已证明（限定）`），但**契约未冻结**且 **TX-3 未开始** ⇒ U0 仍不能消费 `/state` | TX（TX-3）+ V2 + s0601 |
| **G-E** 开关单点存在 | `EUREKA_BRIDGE_SEMANTICS` 在 `modules/模块0_核适配层/*.py` 有**且仅有 1 处**读取点；默认 `compat` | `(findstr /s /c:"EUREKA_BRIDGE_SEMANTICS" "modules\模块0_核适配层\*.py" \| Measure-Object -Line).Lines` | **未过**（`0`） | BP-2（按 `write_surface_proposal_v2.md` P-2/B11 单点新增）+ PL 登记 |

## 一、门未过时允许 / 禁止

| 允许（本轮已做） | 禁止 |
|---|---|
| 映射表 / golden / 断言清单（`bp/mapping/**`） | 改 `u0_kernel_adapter.py` / `u0_http_bridge.py` |
| 离线 harness：`check_native_state.py` / `check_compat_parity.py` / `check_sse_replay.py` | 新增 `/state`、`/active` 路由 |
| AD-3 静态审计：`audit_second_truth.py` | 新增开关读取点 |
| 消费者计划 / 写面提案 / GATES | 写 `public/**`、跑 dev/核/桥做"验收" |

## 二、门通过后的建议开工顺序（与写面令牌一致）

1. G-A/G-B 过后 → 重新生成映射表（对落盘 schema 复验）+ 重跑 `BP1-GOLDEN`；
2. G-C 登记 → G-E 开关单点 → **BP-3（T-A）** → BP-2（T-D）→ BP-4（T-B）→ BP-5（T-C）→ BP-6（T-E）；
3. 每叶闭合前跑本目录对应 harness（见 `test_plan.md`）+ 红先证（见 `redfirst_plan.md`）。

## 三、与 BP 锚点的关系

- 本文件是 `bp2_plan/README.md §开工前置` 的**可执行版**（判据 + 命令 + 状态）。
- 三值：**G-A/G-B/G-C/G-E = `未过`；G-D = `部分`；BP-2 = `未开始（harness 就绪）`**。
- **不写**"门已过"；G-A/G-B/G-C/G-E 任一改动须重跑本表命令并更新状态与日期。

## 四、审计扫描范围（AD-3 适用边界）

`audit_second_truth.py` 默认**只扫** `u0_kernel_adapter.py` + `u0_http_bridge.py`（BP 写面边界内两文件）。
- 本轮实测：hard = **0**，soft = **75**（S1 3 / S2 4 / S3 6 / S4 31 / S5 3 / S6 28），unclassified = **0**。
- **不等于全库无第二真相**：同一套规则扫其他模块会命中（例如 `f34_hang_guard.py` 的 `"confirmed": True` 字面），不在 BP 写面，归各自 owner。
- 扩面：`--file <path>`（可多次）。

## 五、独立复核（外置）

- 复核叶：`general`（只读；`task_id = ses_e20f6f48fffeWZgn75kY422upB`）。
- 结论：**H1–H10 全 SUPPORTED → 可采信**；报告 `test_reports/f701a/bp/verify_harness/independent_review.md`。
- 采纳的两条修正：① SSE 内置 RED 由「空洞」改为**重复回退(41,41) + 真空洞(41,43)** 两条（R2 证据：`evidence/BP2-HARNESS-SSE-R2/**`）；② 本文件 §四 明写扫描范围。
