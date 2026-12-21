---
timestamp: "2026-11-18 11:55:00"
issue_id: "模块0-20261118-07"
status: "已完成"
related_files:
  - "d:/eureka_agent/test_reports/r15/_harness/e5/run_e5.py"
  - "d:/eureka_agent/test_reports/r15/_harness/e5/probe_r15_e5.py"
  - "d:/eureka_agent/test_reports/r15/_harness/e5/f02deep_common_r11.py"
  - "d:/eureka_agent/test_reports/r15/_harness/e5/trace_sidecar.py"
  - "d:/eureka_agent/test_reports/r15/_harness/e5/launch_dev62_e5.py"
  - "d:/eureka_agent/test_reports/r15/_harness/e5/redfirst_e5.py"
  - "d:/eureka_agent/test_reports/r15/_harness/e5/analyze_e5.py"
  - "d:/eureka_agent/test_reports/r15/w1/e5/README.md"
  - "d:/eureka_agent/test_reports/r15/w1/e5/aggregate.json"
  - "d:/eureka_agent/test_reports/r15/w1/e5/analysis/attribution.json"
  - "d:/eureka_agent/test_reports/r15/w1/e5/cases/a1/a1.json"
  - "d:/eureka_agent/test_reports/instances/OFFSET_REGISTRY.md"
affected_modules: ["模块0", "模块i", "模块12"]
---

# R15 W1-E5 · A-1..A-4 机测（MDLT）执行与证据

> 性质：**仅测试与证据**，零产品改动。任务四锚 = `.trae/specs/r15-stop-scope-identity/`；本档只记录 W1-E5 叶的执行、器械与结论。

## 第一章：问题分析

**目标**：以 `deepseek-flash` + dev-62（offset 62）真实驱动，判定 R15 W1 的四个行为验收项：
A-1 旧 run 不封新 run（同 child 两回合）；A-2 停止链不依赖 mirror 过期清 busy；A-3 `post_idle p95 ≤100ms`；A-4 无 `unknown→stopped` 假停止。

**可证伪假设（先行）**：

| # | 假设 | 观察点 |
|---|---|---|
| H1 | 结算仍落 mirror 1200ms 过期 → A-2 红 | 结算拍 `mirror_probe.branch/ageMs` |
| H2 | 尾样本来自桥 fresh RTT / renderer 长任务，而非 mirror 过期 | `bridge_delta.readCoalesceFresh*`、`B_render/D_DOM/longtask`、核直询 busy 清除 |
| H3 | 两回合复用被旧 terminal 吞 → A-1 红 | run2 prompt 受理状态、run2 nonce 落核、mirror busy(run2)、第二次 frame emit |
| H4 | `unknown` 被上层改写 → A-4 红 | `confirm_poll_end.result` 三值序列 |

**证据结论**：

- **A-1 FAIL**：核 `POST /session/<sid>/prompt_async` 返回 **409 `EUREKA_SESSION_TERMINAL`**（“终态后不可再 prompt”），run2 无法开始；mirror/stop chain 未被触达。run2 nonce 在 truth DB 不可检索（`needle_found=0`）。
- **A-2 FAIL**：21/21 valid 的独立 `/api/event` 订阅中 **0 个 `session.terminal` 帧 / 0 个 terminal-bearing `session.idle`**；mirror `terminal_clear=0`；结算 branch 全为 `fresh-confirm`(14) / `fallback-fresh`(7)，**无 `fast`**。
- **A-3 FAIL**：n=21 valid；`post_idle` p50 **1024.0** / p95 **1509.0** / max **1587.0**ms；19/21 ≥100ms（逐例归因见 README §2）。
- **A-4 PASS（契约层）/ live 未覆盖**：21 次结算的 confirm poll 三值仅 `true/false`，`unknown` 未出现，假停止 0 例；E4 负向用例为契约层证据。

**机制归因（三源交叉）**：
核 busy 集清除 p50 **94.1ms**（快）↔ 核 `session.status(idle)` 事件 p50 **3768.5ms**（迟）、`session.terminal` 帧 **0** → 桥 compat 投影无输入 → mirror 无终止清 busy；`probeKernelBusyNearRealTime(fresh)` 在 mirror busy 时**直接返回 true**（不取 fresh 核快照），故只能等 reseed（12/19）或 1200ms 过期（7/19）。E3 的 fresh 通道确被行使（每案 `readCoalesceFreshRequests +1`），但只在 mirror idle 时才真正 bypass。

## 第二章：修复方案

- **不改产品代码**；只建可复用测试资产与证据：
  1) 复制并参数化 R14.5 探针（`probe_r15_e5.py` / `f02deep_common_r11.py` / `trace_sidecar.py`）到 offset 62；**不改 f34 目录**。
  2) 新运行器 `run_e5.py`：前置门（三源端口/owner、agent API、资源）、dev 生命周期、F40 唯一入口、逐案解析（F02R9B + F20-MIRROR-DIAG 多行块 + frame emit）、A-1 两回合、A-4 三值、聚合、清理。
  3) `redfirst_e5.py`：A-1/A-2/A-3/A-4 判据的 RED/GREEN 两跑（5 RED + 4 GREEN）。
  4) `analyze_e5.py`：逐例归因 + 核 idle 帧延迟 + terminal 帧计数。
- **替代方案（否决）**：直接调小 mirror max-age（F-1 禁止）；放宽 avail floor 到 6144 以下（规章禁止）；使用 dev-58 作为 DUT（实例隔离/跨线授权未获，未采用）。
- **风险**：共享核/桥外部波动；已用只读 attach + 独立旁路（核直询 + 独立 SSE）分离。

## 第三章：实现步骤

- [x] 读四锚与 R14.5 取证；确认共享面拓扑（bridge 8770 / kernel 23336 / 4096 空闲 / dev-58 persist）。
- [x] 复制探针并参数化（5235/9395/23395）；`launch_dev62_e5.py` 领用 offset 62。
- [x] 写 `run_e5.py` / `redfirst_e5.py` / `analyze_e5.py`；前置门 + 就绪门（含真实 UI 切 Madoka）通过。
- [x] 校准案 c01（含 SSE trace）；修正器械缺陷（见 `incidents.md` I-1..I-4）。
- [x] A-3 campaign：分批（每批 ≤300s）至 **21 valid**；A-1 两回合；A-4 三值。
- [x] 聚合 + 归因 + 清理（PASS）+ offset 登记释放。
- 写面：`test_reports/r15/_harness/e5/**`、`test_reports/r15/w1/e5/**`、本档、`OFFSET_REGISTRY.md`（append）；未写 `public/**`、产品代码、`modules/**`、`.trae/specs/**`、current-note。

## 第四章：预期效果

- **验证方式**：`run_e5.py --aggregate`（可复算）；`analyze_e5.py`（逐例段）；`--redfirst`（判据能红）；F40 九件齐。
- **回滚方案**：停实例 `run_e5.py --stop`（已 PASS）；测试资产可整体保留（不影响产品）；如需移除，删除 `test_reports/r15/**` 与 `_harness/e5/**`。

## 第五章：实际结果

- 三值：A-1 **FAIL**（核 409）；A-2 **FAIL**；A-3 **FAIL**（p95 1509ms）；A-4 **PASS（契约层）/ live 未覆盖**。
- 样本：21 valid / 27 attempted；无效样本（TIMEOUT/UNDECIDABLE/BLOCKED/STALL）均在 `incidents.md` 登记，不计入 n。
- 资源/时间：每批 ≤244s；单案 ≤120s；探针 RSS ≤126.8MB（child）；avail 最低 6104.3MB（c10 → BLOCKED，排除）。
- 清理：`cleanup.json` verdict=PASS；三口 FREE；共享 owner 前后不变；无按名杀。
- 残余（不写 R15 绿）：A-1 需核侧 run 级复活语义；A-2 需核补发 terminal 事件（或 E3 在 fresh 下不短路 mirror busy）；A-3 待 A-2 修复后重跑。

## 经验教训

1. **核事件流无 `session.terminal`** 是 A-2/A-3 的根因面；下游 mirror/fresh 再怎么改都缺输入。验证时必须先钉“事件是否真的到达订阅方”（独立 SSE），否则会把 mirror 行为误判为唯一原因。
2. **fresh 的语义陷阱**：`fresh` 只在 mirror 说 idle 时才取核快照；mirror 说 busy 时直接 true。停止确认要真正“不依赖 mirror”，需在 fresh 下也取一次核快照（待人类裁决）。
3. **A-1 是核契约级阻塞**（409），不是前端/桥的 run 作用域问题；两回合复用必须先解决核的 session 级 tombstone。
4. 器械编辑：PowerShell 文本 round-trip 会破坏 UTF-8；统一用专用工具/Python UTF-8 写；多行对象日志必须块级解析。
