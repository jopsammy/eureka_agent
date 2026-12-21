# 面-E · F4 Baseline v1 — VERDICT（wave-2）

> run-scoped: `test_reports/f702/f/run-20261127T041849Z/f4/`
> prereg: `f4/prereg.json`（FROZEN，mtime 2026-11-27T04:19:38Z，**先于**首次采样）
> 判据：n=31、BC1–BC6、prereg 先于基线、污染检查；发布显著性=人类 [V]（本点不判绿）。
> **四值：`UNDECIDABLE`**（覆盖不足：cells_met=3/6、n_valid=20<31；观测动作对 BC4/BC5/BC6 未可靠成立；不写 PASS）。污染：未检出。

## 一、逐格覆盖（真实采样，run-scoped samples.jsonl）

| 格 | 目标 n | 有效/总 | 结果 | 主指标（描述统计，仅记录） |
|---|---|---|---|---|
| BC1 建会话 | 6 | **6/6 ✅** | clean | create_latency_ms p50 1151.7 / p95 1251.5 / max 1278.7 |
| BC2 首文本 | 6 | **6/6 ✅** | clean | first_visible_ms p50 2384.0 / p95 3070.4；done_ms p50 4820.4 / p95 5340.2 |
| BC3 经桥 | 6 | **6/6 ✅** | clean（bridge_traversed + kernel needle） | done_ms p50 4569.1 / p95 12559.7（含 1 个慢样本） |
| BC4 停止 | 6 | **2/15 ❌** | flaky | D_total_ms p50 375.4 / p95 387.8（仅 2 有效） |
| BC5 长任务 | 4 | **0/0 ❌** | 超墙 | 5 轮单案在**当前模型延迟**下 >120s（watchdog 110s 触发），未完成 |
| BC6 嵌套 | 3 | **0/1 ❌** | 未观测 | truth DB 仅 `message.user`，无 assistant/task call/child session → 未触发委派 |

- **n_valid = 20 < 31**；**cells_met = 3/6**。
- BC1/BC2/BC3 为干净真实基线数据（full 隔离 dev-17，bridge kernelChannel=up→23353，kernel truth DB needle 命中）。

## 二、为什么 UNDECIDABLE（不写 PASS/FAIL）

- **BC4 flaky**：停止依赖 InputbarCore `svg.lucide-circle-pause`（`canAbort = isTopicRunning(loading) && streamingAskIds.length>0`，`AgentSessionInputbar.tsx:379/643`）。该 affordance 在多次采样中出现不稳定（2/15），属**观测可靠性问题**，不足以判定停止链路产品红/绿。
- **BC5 超墙**：本次会话后段**模型延迟显著上升**（BC5 单样本 5 轮由早前 17.9s 恶化至 >110s），在 单案≤120s 墙下无法完成 5 轮 → 观测未完成（非产品 FAIL）。
- **BC6 未观测**：委派提示词发出后，truth DB 该 aggregate 仅有 `message.user`，无 assistant / tool.call(task) / child session → 模型**未触发委派**（deepseek-flash + 该提示词）。nested 动作未发生 → UNDECIDABLE。
- 归并：前置通过且进入被测路径（非 BLOCKED）；部分格观测成立（BC1/2/3 PASS），其余格观测未成立 → 整点 **UNDECIDABLE(insufficient_cells)**。不把 BLOCKED/UNDECIDABLE 写成 PASS；不凑数。

## 三、污染检查
- full 隔离单栈 dev-17：own kernel 23353 / bridge 8787 / hsg 8796 / truth DB；bridge.kernelChannel=up 且 kernelBaseUrl=23353（三源一致）。
- `prereg.mtime`（04:19:38Z）< 首次采样（≈04:30Z）→ G1 门满足。
- root-stop 未混入（BC4 为 inputbar pause abort，非 cluster root stop）。
- 未见污染；n 不足与格缺失系器械/延迟/模型行为，**非污染**。

## 四、解锁路径（供后续轮 / leader）
1. **BC4**：改走 R18 child-stop 真指针路径（cluster tree `[data-cluster-action=terminate]` → confirm）或稳定 pause affordance 触发（先确保 `streamingAskIds>0`），并固定可观测口径。
2. **BC5**：降低单样本成本（5 轮拆多案 / 单轮延展）；或膨胀时间墙时显式人类授权（>120s 单案）。
3. **BC6**：换可靠委派触发（显式 `task` 工具 prompt + 集群树面板打开后读 `[data-cluster-node]`），或由面-B 提供嵌套触发夹具。
4. 覆盖达标后再由人类 [V] 判发布显著性（相对基线）。

## 五、三段交接
- **(1) 过程**：冻结 F4 prereg → 起 dev-17 full → P0 healthy → 写 f4_probe（复用 f1 CDP 驱动）→ smoke 验证 5 格驱动 → adapter hard 正式采 BC1/2/3（18 干净）→ BC4（2/15 flaky）→ BC5（超墙）→ BC6（未观测）→ 覆盖汇总 coverage.json。
- **(2) 交接状态**：F4 = **UNDECIDABLE(insufficient_cells)**；prereg 已冻结；n_valid=20；三格干净。
- **(3) 结果**：`prereg.json` / `samples.jsonl` / `coverage.json` / 各 adapter run 证据均在案；发布判据未判。
