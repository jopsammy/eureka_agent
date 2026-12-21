# R13.5a 契约（预注册 / 只读归因）

> 性质：**归因分析**（不是性能验收、不是 R14 优化、不改 N++ 默认、不写 public、不改 `r12_equiv3/**`）。
> 方法：波普尔之剑六步（定标尺 → 布探针 → 证据勘察 → 结构性注入 → 先红/归因锚 → 收口）+ G0 元纪律（中层语义层，角色为 group lead；本回合收缩为叶，见 §9 留痕）。
> 生成时间：2026-11-13（R13.5a）。

## 1. 唯一问题

**新核 `A_main_kernel`（p50 23ms）与 F34 `A_main`（p50 183ms）的 152ms 差，落在哪一段？是测量还是产品？**

必须回答（原文五问）：
1. 152ms 落在 `t_decide→t_kernel`、`t_kernel→t_frame_emit`、`t_frame_emit→...` 哪一段？逐样本，禁止 p50 相减当结论。
2. 矛盾是测量（t_decide/frame pairing/clock/observer）还是产品（main process、bridge、SSE/IPC、帧构建、task/bash child wait、模型执行）？
3. 新核与旧核同语义对照：A_main / A_main_kernel 分列；不得混算。
4. 是否 H4（测量）优先于 H7/H8；若是，先修器械再判产品。
5. 仍 >30ms 未归属 → `UNDECIDABLE`，不得进 R14。（**已作废**：见 §5「原判据不可用」——8 段和是恒等式，该门结构性不可触发；因果残差口径以 §5 为准）

## 2. 度量定义（预注册，不得事后改）

```text
A_main        = t_frame_emit - t_decide                 (F34；t_frame_emit 来自 main 进程 F20 日志 atMs)
A_main_kernel = t_idle_confirmed - t_interrupt_request  (U0 bridge; perf_counter; 见 u0_kernel_adapter.py:1391-1419)
  t_decide          renderer terminate-confirm click epoch (probe_round13.py:985 CONFIRM)
  t_interrupt_request  bridge 收到 /session/:id/abort 前置时刻
  t_idle_confirmed     bridge busy 确认 idle 时刻
  t_kernel          prokaryon truth DB session.terminal appended_at_ms（旧核 = assistant message.completed）
  t_frame_emit      main 进程 `F20 terminal frame emitted { atMs }`（EurekaAgentService.ts:5541）
```

主链（main 进程，`EurekaAgentService.stopGovernanceChild`，均 Date.now）：

```text
t_decide --ipc--> enter --resolve--> resolved --preflight--> preflight
        --p2s--> stop_start --preD--> t_interrupt_request
        --A_main_kernel--> t_idle_confirmed --postIdle--> stop_end --emit--> emitted --log--> t_frame_emit
A_main = ipc + resolve + preflight + p2s + pre_dispatch + A_main_kernel + post_idle_confirm + frame_build_emit
```

**A_main_kernel 是 A_main 的严格子区间**（本契约的核心度量判据）；因此 `A_main − A_main_kernel` 不是「核之后的主/桥帧路径」。

## 3. 假设（H1–H10，R13.5a 关注 H1/H4/H7/H8）

| ID | 假设 | R13.5a 主判据 |
|---|---|---|
| H1 | frame→store / IPC / SSE / 队列 | 152ms 是否落在 frame→store / 帧构建 |
| H2 | React commit / DOM / layout | 不在本卡范围（沿用 R13.5） |
| H3 | post-commit 流式/二次 commit/observer | 不在本卡范围（沿用 R13.5） |
| H4 | 测量/帧配对/时钟/切臂/**度量定义** | A_main_kernel 是否与 A_main 同事件、可相减；帧配对/时钟是否正确 |
| H7 | 新核接线 | A_main_kernel 读数是否在路径上（已 PASS） |
| H8 | 旧核队列/轮询/帧突发耦合 | 152ms 是否由核排队/帧突发导致 |
| H9 | renderer event loop / rAF / GC | 不在本卡范围 |

每个假设必须能红（见 `redfirst/redfirst.json`）。

## 4. 臂与样本（预注册）

| 臂 | 栈 | n | 来源 |
|---|---|---|---|
| B-old | 旧核 4096 / bridge 8770，N++ OFF | 21 | `r13_5/raw/b_old`（P13 同日实机） |
| B-new | prokaryon 23336 / bridge 8771，N++ OFF | 21 | `r13_5/raw/b_new_p13` + `r13_5/f40/<case>/kernel_sidechannel.json` |

- **独立实例、禁止同实例切臂**：B-old 与 B-new 分属两次独立栈生命周期（P13 run A / run B）。
- **顺序偏差登记**：P13 为顺序块（非随机顺序）；B-new 本身跨两次独立栈（case 1–7 / 8–21），段分解为样本内量，顺序不改变结论。
- **n≥21**：两臂各 21 OK；b_new 每 case 恰 1 OK（21 case × 1）。
- B-new-nplus：条件 = `A_main p50 < 131.9`；实测 183.0 → **SKIPPED(condition)**。

## 5. 阈值与停手条件（预注册）

- 「152ms 已归属（时间戳级）」判据：逐样本 8 段相消后与 `A_main` 的差 ≤2ms（该等式实质校验 `F02R9 emitted == F20 atMs`）；且有红先证。
- **⚠ 「>30ms 未归属 → `UNDECIDABLE`」的原判据不可用**：8 段和恒等于 `emitted − t_decide`，故 `recon_abs_err` 恒等于 `|emitted − t_frame_emit|`，30ms 门**结构性不可触发**。更正后的判据：时间戳划分完整（帧 join ≤1ms）≠ 因果闭合；**因果残差**（preflight 子腿 ~59ms 不可观测窗口、post_idle_confirm 机制）若未拆，标 `UNDECIDABLE`，不得写成「0ms 未归属」。
- 慢阈值沿用 R13.5 预注册：`A0-static d_dom p99 65.73 + 30 = 95.73ms`（本卡不改）。
- 停止：接线/读数配对失败、clock skew 超阈（已测：b_new max abs 19.3ms）、样本不足、资源门失败、需改产品 → 停手上报。
- **GN-004 复核**：结论不自批；独立复核 `CAUTION-PASS`（`summary/gn004.json`），必改项 MF1–MF10 已修正。

## 6. 资源与安全（墙）

- 单案 ≤120s / 整轮 ≤120s / 单步 ≤30s / stall 30s（F40 适配器执行）。
- 资源门：avail ≥6144MB、本配置 RSS <1GB；finally 清理只按自身 PID 树。
- **共享 4096/8770/23333 只读不重启、不碰**；本卡不启动任何栈。
- provider key 不复制、不落盘、不进 argv；对 `e2e_result.json` 等既有证据做脱敏核查；根 `deepseekapi.md` 只作可用 key 的**路径注释**。

## 7. 交付物

`test_reports/f34/r13_5a/{contract.md, hypotheses.json, arms.json, metrics_schema.json, instrumentation.md, summary/summary.json, redfirst/redfirst.json, decision.md, report.md, report/report.html, f40/**, raw/p13_reanalysis/**}` + **R13.5 + R13.5a 合并报告**（`report/R13_5_R13_5a_MERGED.md|html`）；R13.5 原报告保留不动。

## 8. 禁止项（硬）

- 不做 R14 优化、不改 N++ 默认、不写 public、不改 `r12_equiv3/**`。
- 不把 `A_main − A_main_kernel` 当「帧路径」或「核之后的时间」。
- 不用 p50 相减当逐样本分解；缺失不得记 0；ESTIMATE 不得写成 MEASURED。
- 不自批结论；结论交 GN-004 独立复核。
- 不按进程名/端口模糊杀；不触碰他支线实例。

## 9. 角色留痕（G0）

- 指定角色：R13.5a group lead（新中层，不复用 R13.5 旧中层）。
- 本回合实际：**中层 → 叶收缩**。理由：任务为单一只读归因闭包（同一份 raw + 同一条证据链），无跨叶共享产物/共享装置窗口；再拆只会增加协调成本、不增净收益。保留：全部组级契约（度量定义/阈值/红先证/边界）；对集群影响：无（无并行叶）；预期收敛：一次收口。
- 未向下委派任何节点，故无 task_id 链（见 `task_ledger.md`）。
