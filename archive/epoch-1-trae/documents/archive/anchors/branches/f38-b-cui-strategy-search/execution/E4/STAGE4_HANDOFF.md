# f38-b 阶段 4 交接包（STAGE4_HANDOFF）

> 性质：阶段 3 → 阶段 4 的**交接件**（不执行阶段 4，只交接）。G3 = 已闭合（限定），逐字见 `checklist §2 G3 结项` / `note §五十六`。claim `model-conditional`；≠ 产品可用/真实九成/causal。

## 1 · 输入资产清单

| 资产 | 落点 / 标识 |
|---|---|
| J 冻结 | `execution/E2/J_FROZEN.md`；body_sha256 `4d78a70f3cd79650f33ee750df5792a13cfcae83f4cb6c25f2ca9f4dd27de571` |
| 组级契约 | `execution/GROUP_CONTRACT.md`：§4.1 覆盖规则、§4.2 字节口径、§4.4.1(3-bin/Cochran)、§4.4.2(CB-1)、CB-2(决策依赖臂)、§4.4.3(参照总体)、§4.4.4(CC-1 共同画布)、CB-4(嵌套阶梯 validity)、CB-5(SUPERSEDED)、CB-6(GOF p/n_power)、CB-7(弱认证 + fake 降级) |
| 划分 | `SPLIT_V9`（`execution/E3/SPLIT_V9_PREREG.md` body SHA `c6d18c52eaeab52b6ddcf860d4dc4cf7a316d037ab63f0937b64bb52bebdb448`；salt `SPLIT_V9_SALT_f38b_20261126`；自证 110/110 100%）；assignment `split_v9_assignment.jsonl` + 后续新窗按 V9 规则归属 |
| bench 组件 | `modules/模块14_崔判官系统/bench/f38b/`：`fixture.py`/`v3`…`v6_12`、`consistency.py`、`arms.py`、`inject.py`、`oracle_arms.py`、`smoke_outcome.py` |
| MDLT recipe | `.opencode/skills/mdlt-machinery/references/recipes.yaml`：`f38b_trace_acq` v0.2.0、`f38b_fault_inject` v0.1.0 |
| 真实 trace 语料 | 当前协议（W14+W18）79 窗 + W33/W35/W37/W38/W40/W41/W42/W43 新增；**S2 V9-holdout=47、S3 V9-holdout=28/30、S2k3 V9-holdout=33 窗/36 灾点**；`test_reports/f38/f38b_w*/` 各 run-scoped 证据 |
| 估计器 | `consistency.py`（原件未改；各波用 run-scoped 快照 sha `72878383…38467`） |

## 2 · 第一代臂集

| 臂 | 状态 |
|---|---|
| S0 / S2 / S3 | 可用（真实 trace 已采；V9-holdout 见上） |
| S1 | **BLOCKED(producer T7)**（未接线） |
| S2@k3 | 可用（v6.12 短窗 emit 修正，同画布 \|Δ\|=0） |
| **S4** | **条件外**（q：无 horizon H / 标签 / 成熟 / 删失 / 消费者） |
| S5 | 后置（第二代） |

## 3 · 阶段 4 要回答的问题

1. **q 是否可用？**（大概率否——无 H/标签/成熟/删失/消费者；S4 条件外/UNDECIDABLE）。
2. **第一代 Pareto 前沿**：coverage@loss（按 d∈{1,2,5,10} 分档）vs density/cost（每窗 checkpoint 数 / logical bytes）——S0/S2/S3(+S2k3) 的稀疏-覆盖权衡前沿。

## 4 · 已有产品级结论（阶段 4/5 输入；非 G3 判据）

- **密度-覆盖响应（"稀疏不是免费的"硬结论）**：达 **90% 稠密覆盖需 ~64% 密度**；**95% 需 ~85% 密度**；**21% 密度（k=1）仅 67% 覆盖**（`E3/DENSITY_AUDIT_W31.md §D`；note §四十四）。
- 公平的稀疏收益口径 = **同密度对照** 或 "达 X% 覆盖率所需密度"，**非** `oracle>random`（被 2.47× 密度差混淆）。

## 5 · 阶段 4 最小采集需求（若需）

- **q 标签**：注灾/长程 trace 采 `disaster ∈ (t,t+H]` + maturity + censoring；**H 冻结** + calibration split。
- 采集受 prokaryon 租约（长 turn ≤TTL 或 env `EUREKA_LEASE_TTL_MS=300000`）+ 写工具可靠性约束；批次按 注灾类型×H×seed 估算（~数批，视 S3 收口/接受 −2）。
- 具体 case 数/时长：待 H4 前置（H 冻结）确认后再定。

## 6 · 停止规则（只读引用）

J_FROZEN 的 **S-R1..S-R6**（`execution/E2/J_FROZEN.md`）。

## 7 · 人类裁决点（前置）

- **H4（阶段 5 Go/No-Go）前置条件**：q 可用性、Pareto 前沿成熟度、阶段 4 证据纪律满足。
- **H2 剩余占位项**：`RG-*`/`C_min`/`fp_max`/`B_max`/`R_min`/`F_min` 仍 R0 占位（`GROUP_CONTRACT §2`）。
- **下一步 = 阶段 4，需人类确认 H4 前置。**

> 本交接包纯交接，不含执行；未改任何判据/阈值/夹具/产品代码。
