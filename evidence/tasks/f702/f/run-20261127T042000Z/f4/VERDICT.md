# 面-E · F4 Baseline v1 — VERDICT (wave-3 补全)

> run-scoped: `test_reports/f702/f/run-20261127T042000Z/f4/`
> prereg: `f4/prereg.json` — **F4-r0 已冻结原样复用（不重冻、不改判据）**；frozen_at 2026-11-27T04:18:49Z，byte 副本 mtime 04:19:38Z **先于**首次采样 04:55:51Z。
> 实例：**dev-24 / offset 24 / EUREKA_ISOLATION=full**（own kernel 23360 / own bridge 8794 / HSG 8803 / own truth DB）；`EUREKA_LEGACY_BRIDGE_GUARD=1` 启动回退（如实登记，见残差）。
> 判据口径：n=31、BC1–BC6 按 `bc_distribution` 6/6/6/6/4/3、无污染、prereg 先于采样。**发布显著性 = 人类 [V]，本叶不判绿。**

## 一、逐格覆盖（真实采样，run-scoped samples.jsonl）

| 格 | 目标 n | 有效/总 | 四值 | 主指标（描述统计，仅记录） |
|---|---|---|---|---|
| BC1 建会话 | 6 | **6/6** | PASS | create_latency_ms p50 990.1 / p95 1260.9 / max 1311.9 |
| BC2 首文本 | 6 | **6/6** | PASS | first_visible_ms p50 1787.5 / p95 2104.9；done_ms p50 3421.9 / p95 4227.8 |
| BC3 经桥 | 6 | **6/6** | PASS | bridge_traversed 6/6 + kernel needle 6/6；done_ms p50 3406.4 / p95 4321.7 |
| BC4 停止 | 6 | **6/6** | PASS | D_total_ms p50 287.8 / p95 293.8 / max 294.9；kernel terminal cause=user_interrupt 6/6 |
| BC5 长任务 | 4 | **4/4** | PASS | rounds_ok 5/5 ×4，round_pass true ×4；total_ms 18852.0 / 19779.4 / 18715.6 / 19808.8（active_sum≈17.0–18.3s） |
| BC6 嵌套 | 3 | **3/3** | PASS | child_count 1/1/1；child_terminal true×3（cause=run_completed）；nested_ok true×3 |

- **n_valid = 31 = 目标 31**；**cells_met = 6/6**；sample_id 无重复。
- 数据层判定：**PASS（baseline data layer）** — 见 `coverage.json.data_layer_verdict`。

## 二、wave-3 三个观测缺口如何被修复（不改判据）

- **BC4（原 2/15 flaky）**：settle-aware 等待 pause affordance（`svg.lucide-circle-pause`，canAbort）+ 每样本新建会话消除陈旧 pause + 点击重试；停止后以 **DOM flip（loading false）+ 内核 truth `session.terminal` cause=`user_interrupt`** 双证 corroborate。6/6 有效，D_total ≈288ms。**停止口径 = 会话回合 abort（inputbar pause），非 cluster root-stop**；root-stop 未混入。
- **BC5（原 0/4 超墙）**：实现 **≤95s/次子跑 + 外部 state file 续跑**的 5 轮 settle-aware 串行（每次 adapter 子跑 ≤120s，禁止把超墙当通过）；本轮模型恢复，4 个样本均在单子跑内 5/5（split_runs=1，拼接能力已具备但未被迫使用，如实记录 active_sum vs total span）。
- **BC6（原 0/3 未触发）**：改用面板验证过的显式 `task` 工具委派提示词；**child 由 agents.db（parent_session_id==root）定位 + 内核 truth `session.terminal` 确认真实终态**；3/3 真实子会话，child_count=1、terminal=run_completed。另：首轮 BC2 曾因 **内核 guardian 重启窗口**丢弃首 prompt（needle 未达内核），加 warm-up + dropped-prompt 重试后 6/6（见残差 R-W3-1，非产品红）。

## 三、污染检查（`coverage.json.contamination`）

- full 隔离单栈：own kernel 23360 / bridge 8794 / HSG 8803 / own truth DB；`bridge.kernelChannel=up`、`kernelBaseUrl=http://127.0.0.1:23360`。
- 三源一致：runtime_ports（kernel 23360, bridge 8794, vite 5197, api 23357）/ 实际监听 owner / bridge 指向 → **一致**。
- 资源：全程 `avail_mb_min=6440.5 ≥ 6144`；probe tree RSS max 43.48MB、adapter RSS max 35.61MB（<1024）；`wall_violations=[]`；`orphans=[]`。
- 共享面全程未触：5173=28160 / 5184=26584（offset11） / 9333=32644 / 9344=8784 / 23333=32644 / 23336=4556 / 23344=8784 / 8770=28544 / 8779=27472 前后不变。
- **未见污染**（按 prereg contamination_policy 五项全部满足）。

## 四、仍未成立 / 残差（如实登记，不掩盖）

1. **R-W3-1（内核 guardian 抖动，环境稳定性）**：dedicated prokaryon 23360 因 `event_append_lag_ms_exceeded` → half_dead 触发 guardian 重启两次（12:55:47→pid38184；13:01:33→pid30672）。**重启窗口不落在任何正式样本窗口内**：12:55:47 窗口只与 BC1（仅建会话、不依赖核）和首次 BC2 尝试重叠（该次 prompt 丢弃已重试）；13:01:33 在全部样本（末样本 BC6 13:00:50）之后。truth DB 连续、最终 31 样本 needle/terminal 均命中。**这不是共享面污染，也不是产品红**，属实例环境残差，供后续轮关注。
2. **发布显著性未判**：优化 vs 基线的统计显著性 = 后续轮 + 人类 [V 本叶不判绿。
3. BC4 语义边界：本轮停止为**会话回合 abort（inputbar pause）**，D_total 为 click→DOM flip（288ms 级）；如后续要求「cluster child-stop 真指针」口径，需另立判据轮，不在本点改判据。

## 五、三段交接

- **(1) 工程过程**：复用冻结 prereg → 起 dev-24 full（offset23 桥口 OS 屏蔽→改 offset24；legacy bridge guard）→ P0 PASS → 标定 lab（BC4 pause / BC6 委派均验证）→ wave-3 sampler（BC4 settle-aware+retry / BC5 split-state / BC6 task 委派+truth）→ adapter hard 正式跑 BC1/2/3/4/5/6 → coverage/red_first/selfcheck → 清理释放。
- **(2) 交接状态**：F4 Baseline v1 **数据层成立（n=31、6/6、无污染）**；**发布显著性未判（人类 [V]）**；本叶不写 current-note（子代理只读），待面-E leader G2 / 独立复核。
- **(3) 最终结果**：`samples.jsonl`（31 条，无重复）/ `coverage.json` / `red_first.json`（RED 3×AssertionError + GREEN ok）/ `selfcheck.json`（ok=true）/ `P0_preflight.json` / adapter runA–runF 证据 / `bc5_state.json`（4 样本 5/5，split_runs=1）/ `VERDICT.md`（本文件）。

## 六、offset 领用 / 释放（OFFSET_REGISTRY.md）

- **23 IN USE → RELEASED-SUPERSEDED**：bridge 8793 OS 屏蔽（EACCES/10013，非监听但不可绑），已按自身 PID 精确清理（kernel 23359/hsg 8802）→ 放弃。
- **24 IN USE（本轮）→ 释放**：见清理证据。
