# C3 / G12 `run_start_seq` 桥采信 — VERDICT（判定 owner ≠ 实现者：**待独立复核**）

> 叶：F702 面-B「核心执行与事件链面」②事件链支线 **C3**。写面 `T-bridge`；契约令牌只出提案。
> run：`test_reports/f702/c/c3/run-20261125T190013Z/`
> 唯一入口：全部正式执行经 `test_reports/_harness/test_entry_adapter.py`。
> **结论（总）：`BLOCKED`** —— 采信-等价（BP-4 路径）已工作并取证；**字面「采信核返回的 run_start_seq」被 adapter 白名单阻断（跨写面 T-adapter）**；live 腿 `BLOCKED(kernel_window)`。契约为「公共契约已含、无需 additive、未写 public」。

## 1) P0 结论（现状）
- **桥已含 BP-4**：`_bp4_run_start_seq_record/_get/_reset/_bp4_state_seq_value/_bp4_install_run_scope_provider`（`u0_http_bridge.py:5802-5863`）。
- **终态判定已「采信等价」**：`_bp3_run_scope`（`:4929-4949`）直接读 BP-4，**不预读 `/state`**；终态 observe 期间 `/state` 调用 **0 次**（green m1）。
- **12/12 非 null**：12 会话各 prompt 一次 → `/state` 顶层与 terminal 子字典 run_start_seq 全非 null（100..111）（green m2）。
- **`None` 不封口**：BP-4 空 + 核无值 → `/state.run_start_seq=null`（非 0），tracker 不按 session 封口（green m3）。
- **字面采信被阻断**：adapter `_tx_validate_state_view` 严格键核对，`run_start_seq` 不在 `_TERMINAL_STATE_VIEW_KEYS/_TERMINAL_VIEW_KEYS` → 核 `/state` 带该字段即 `TX_UNAVAILABLE`(503)，核值到不了桥（`p0/adapter_reject_runstart.json`；red 复现 503）。
- **prompt 期仍有一次 `/state` 捕获**（`6350-6364`，取 `last_event_seq` 填 BP-4）——这是 run 起点捕获（非终态判定），经 A2 后 `/state` 已达 200+≤5ms（A2 机制级 1.726ms），非旧 566–628ms。

## 2) 改动行号 + diff 摘要
- **产品改动 0 行**（有意止于跨写面边界，见 `p2/impl.md`）。
- `u0_http_bridge.py` sha256 = `33FFFFECC6509D87…BF1D3A9`，与本叶开工前**逐字节一致**。
- `u0_kernel_adapter.py` sha256 = `1D173353A1EFD1C6…A16FEF`，未变。
- 为什么 0 改：`/state` 采信核值需 adapter 先白名单 `run_start_seq`（T-adapter，A2/C1 写面）；桥内写「prefer kernel」当前是死代码（核值被 adapter 拦掉），属投机扩展。采信-等价路径（BP-4）已工作。

## 3) m1–m6 四值 + 证据
| 指标 | 判据 | 四值 | 证据 |
|---|---|---|---|
| **m1** 采信（终态读 BP-4、`/state` 预读=0） | 终态 observe 期 `/state` 调用=0；runId 用 BP-4 | **PASS** | `p1/f40_green`：`m1_state_calls_during_observe=0 / m1_bp4_read_ok=true / m1_terminal_forwarded=true`；`p1/f40_p0`：`terminal_scope_reads_bp4=true` |
| **m2** 12/12 非 null | 12 会话逐断言 | **PASS（BP-4 路径）** ／字面核值采信=**BLOCKED** | `p1/f40_green`：`m2_non_null=12/12 / m2_terminal_non_null=12 / m2_all_match_expected=true` |
| **m3** `None` 不封口（不伪造 0） | BP-4 空 + 核无值 → null；同 run 不按 session 封口 | **PASS** | `p1/f40_green`：`m3_run_start_seq=null / m3_is_null_not_zero=true / m3_no_session_seal=true` |
| **m4** 白付 ≈610ms 消失（终态可见时间对比改前） | 时序对比 | **BLOCKED(kernel_window)**（机制级支撑：终态路径 0 `/state`；A2 后 `/state` 200+1.726ms）| `p1/f40_green`(m1 0 pre-read) + A2 verdict `p1/green/green.json` |
| **m5** A3 映射 / E12 / R15 run 作用域回归 | 全绿 | **PASS** | 见 §6 |
| **m6** live 腿无窗口 | — | **BLOCKED(kernel_window)** | 无真实核窗口 |

## 4) 红先证（两跑制）
- **RED（缺陷复现）**：kernel `/state` 带 `run_start_seq=5` → 桥 `/state` 返回 **503**（`TX_UNAVAILABLE: 未知键 ['run_start_seq']`）→ 「采信到 5」断言 AssertionError，`red_non_tautological=true`。证据 `p1/f40_red/red/case_result.json`。
- **GREEN（等价路径正向）**：BP-4 路径 12/12 非 null + m1 无预读 + m3 不封口。证据 `p1/f40_green/green/case_result.json`。
- 说明：字面 GREEN（桥采信核值）**当前不可达**（需 T-adapter）；RED 即为该阻断的复现。见 `p1/red_first.json`。

## 5) 契约判定（已在 1.1.0 / 需 additive 提案？）
- **`run_start_seq` 不在 `event_envelope.schema.json` 1.1.0**（durable 信封；本就不应承载读模型派生字段）。
- **但已在公共读模型契约 1.1.0**：`public/schema/terminal/session_state_view.schema.json:40`、`terminal_view.schema.json:134`（2026-11-17 s0601 MINOR，**人类 W17 I-1=1C 批准**，Geass 落盘；`CHANGELOG.md:31-43`）。
- **判定：无需 additive，未写 `public/**`**。任务书「检查 event_envelope→若不在出提案」的前提被 F701-a 取代（承载者是 terminal_view/session_state_view 而非 event_envelope）。若人类仍坚持固化进 event_envelope，`session_terminal_data.additionalProperties:true` 已可携带，**无需 schema 变更**；提案 FORM 仅备查见 `p0/contract_finding.md`（不推荐）。
- 附排雷：真实核 `/state`（module-i frame 含 `run_start_seq`）直连当前 adapter 会 **503**（白名单缺口）——须与 T-adapter 修复同批验证；本叶 live 腿 BLOCKED 无法验证。

## 6) A3 / E12 / R15 回归（全部 PASS）
| 套件 | 结果 | 证据 |
|---|---|---|
| R15 run 作用域 `test_r15_run_scope_terminal.py` | **13/13 PASS** | `p0/f40_r15scope_b/summary.json` |
| BP-4 `test_u0_bridge_run_start_seq.py` | **6/6 PASS** | `p0/f40_runseq_b/summary.json` |
| E12 run 复活 `test_run_revival.py` | **PASS** | `p0/f40_e12/summary.json` |
| A3 桥映射 `test_u0_http_bridge.py` | **PASS**（29.1s） | `p0/f40_a3map/summary.json` |

## 7) 残余 / 未闭合
- 字面核值采信：**BLOCKED** —— 需 T-adapter 白名单 `run_start_seq`（`_TERMINAL_STATE_VIEW_KEYS`+`_TERMINAL_VIEW_KEYS`+校验），之后 C3 再把 `/state` 输出改「核值优先、BP-4 回退」。
- 真实核 `/state` 含 `run_start_seq` 时 adapter 503 的 latent 风险：**BLOCKED(kernel_window)** 无法活测，须 T-adapter 修复同批验证。
- m4 时序（终态可见时间对比改前）：**BLOCKED(kernel_window)**；机制级支撑 = 终态 0 `/state` + A2 后 `/state` ≤5ms。
- prompt 期 1 次 `/state` 捕获仍存在（run 起点捕获，非终态判定）；若要求 0 `/state` 全链路需另裁（涉及 kernel 推送 run_start_seq，跨 T-exec/T-event）。

## 8) 未触碰文件证据
- `u0_http_bridge.py`：sha256 与本叶开工前逐字节一致（未改）。
- `u0_kernel_adapter.py`：sha256 未变（未改，亦未动 provider 接线）。
- `public/schema/prokaryon/event_envelope.schema.json`、`public/schema/terminal/session_state_view.schema.json`、`public/schema/terminal/terminal_view.schema.json`：mtime 均未变（未写 public）。
- `session/execution.py` mtime 19:03:29 变化 = **并行支线 B9（T-exec）** 编辑，非本叶（本叶测试用 fake 核，不依赖真实 execution.py）。
- 本叶产出仅位于 `test_reports/f702/c/c3/run-20261125T190013Z/**`。

---
**状态：`BLOCKED`（采信-等价 PASS；字面核值采信需 T-adapter；live BLOCKED）。待独立复核。**
