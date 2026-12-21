# E1 · 1B — 理论→工程背压映射（`BACKPRESSURE_MAP`）

> **E1 子部分**：1B｜**性质**：把 1A 的理论量/命题映射成产品可观测信号/控制点/接线/采样精度/失败模式/工程约束（"背压"=理论对工程的具体约束）。
> **来源**：1A 命题表；`_OUTLINE §4/§7`；`RD_POLICY`（arms/预算/候选）；`RD_WIRING`（wiring 事实）。
> **纪律**：不可测处**显式标 `当前不可判定` + 解锁条件**；**无空映射**。**H1 未批准**。

---

## §1 六列映射总表

> 列：① 理论量/命题 → ② 产品可观测信号 → ③ 控制点 → ④ 所需接线 → ⑤ 采样与精度 → ⑥ 失败模式/工程约束。

| # | ① 理论量/命题 | ② 产品可观测信号 | ③ 控制点 | ④ 所需接线 | ⑤ 采样与精度 | ⑥ 失败模式 / 工程约束 |
|---|---|---|---|---|---|---|
| B1 | **`C_d=A_d×B_d`**（P1） | checkpoint 决策点（`checkpoint.emitted`）/ 回滚 verify 结果 | 打点决策 + verify 判据 | 决策点：已可观测（S0 wired）；verify：需真 rollback | A_d、B_d **分列**；Wilson CI（采样误差） | 不得只报 C_d 掩盖 A_d/B_d 失衡；假 complete（见 B2） |
| B2 | **`false_protection`**（ε_fp=0.01） | `complete` 声称 vs 物理持久/哈希核对 | verify 门 + 哈希核对 | 需真 checkpoint + verify（G2a/G2b 机制层已 PASS，artifact-only） | 整表 0/300 上界 0.009936；**逐类 n=50 上界 0.0582>ε_fp ⇒ 逐类 `当前不可判定`** | 假保护（声称 complete 但未持久）；**自报不作安全证据** |
| B3 | **density（D 派生，P3）** | 每窗口 checkpoint 数 / 额外点数 | **不设独立 density 旋钮**（由 D 派生） | producer 按 D 派生密度；**当前只派生不调度** | 额外点/窗口为主轴；per-k/per-B 须冻结 k/B 并同 trace 折算 | **不得把 density 当输入旋钮**（缩维）；实测密度受"治理写权限"下游影响 |
| B4 | **q（代理，P4/P5/P11）** | `estimate_q` 输出 / features | q 阈值 τ（仅 S4） | **`estimate_q` 无消费者/无 horizon/无标签** ⇒ 未接 | 须显式 horizon H + 成熟/删失/漂移；AUC/Brier/ECE | q≠p_true；无 H 则 S4 `UNDECIDABLE`（不进第一代）；features 禁 truth key |
| B5 | **D / RPO（策略变量）** | 治理选定 RPO（小时）/ 三档滑块 1h/4h/1d + 手动 | θ 滑块（只写 θ，不减强制五时点） | 治理读 D → 派生 density/保留 | 小时口径；`D=D_exp=gap/2`；D 四口径不混 | 9.9 是口径命名常数（非定律）；D 不得由拟合反推 |
| B6 | **五时点**（F 固定点语义） | `record_timepoint_called` / timepoint.name | 治理边界触发打点 | **producer 当前未接（T7）**：trace 全 `timepoint=none` | 治理事件边界（Geass始/末、Homura始/末、GN-004始） | 五时点=合约边界非捕获边界；S0 下 F=∅（由窗口发布替代） |
| B7 | **`B_max`（成本门，65536 bytes/window）** | logical bytes/window | 预算 clamp（≤ρ_max 额外点/窗口） | 成本采集（bytes）已可测（probe-scale） | bytes/**window**；Rc 为 bytes/**turn**，T1 未定 ⇒ **成本门 `当前不可裁定`** | 口径冲突（window vs turn）；probe-scale 写量（28B≪65536）退化 |
| B8 | **灾类（6 类 must-protect）** | 故障注入类别 / 恢复结果 | 按灾类配置打点/恢复 | 需配对 replay（真故障注入） | 逐类评（crash/write_interrupt/storage_window/silent_corruption/event_loss/total_loss） | **total_loss 单列 fail-closed**（不进覆盖分子，T8）；event_loss 诚实 partial |
| B9 | **共同失效（P8）** | 相邻 checkpoint/回合槽损坏下的 coverage | 抗共同失效的打点间距/保留 | 需 storage_window/silent_corruption 注入 | 逐类 coverage；d=2 storage C_d 0.8547（<聚合） | 不得假设相邻边界独立；主模型可能高估"点更密"的抗共同失效优势 |
| B10 | **对象对齐（P6/P10）** | 决策点键 `(session,window_index,step.seq)` / loss d_w / cost bytes/window | 统一窗口口径计量 | O3 窗口口径已可观测；人类回合键 T1 缺 | 三量同 O3 口径，误差=采样 CI | O2 turn↔O3 window 结构性失配；G1 未闭合 ⇒ coverage 只 model-conditional |

---

## §2 不可测项登记（显式，不空映射）

| 项 | 为何不可测 | 解锁条件 |
|---|---|---|
| live `coverage@loss` | live 无故障注入、无真回滚 verify；Rc 覆盖来自 O-sim | 配对 replay（阶段 3）+ 真故障注入 |
| `B_max` 成本门可裁定 | bytes/window vs bytes/turn；T1 未定 | 人类定单位（H2）+ T1 落地 |
| `tools_per_turn` 对齐 | live 分母=window / offline=turn；T1 前提不成立 | T1（独立人类回合键） |
| q 生产可用性 | `estimate_q` 无 H/无消费者/无标签 | 补 H + 成熟/删失/漂移 + 消费者 |
| 逐类 `false_protection≤ε_fp` | 单类 n=50 上界 0.0582>0.01 | 扩样 n≈299/类 |
| 五时点 emit | producer not_wired（T7） | 接五时点 producer |

---

## §3 背压强度与工程约束（哪些是硬约束）

| 约束 | 类型 | 说明 |
|---|---|---|
| 决策单位=可观测（tool/window） | **硬** | 禁"回合中点"（代码 0 命中）；post_exec≠pre-action |
| density=输出（非输入） | **硬** | 不暴露 density 旋钮；由 D 派生 |
| `counted ⟺ persisted ∧ verified` | **硬** | 未持久/未验证不计安全点（G2b artifact-only PASS） |
| total_loss fail-closed | **硬** | 不进覆盖分子（T8） |
| 五时点不可减（I-G7） | **硬** | 滑块只写 θ，不减强制五时点 |
| 成本门 bytes/window | **软/未裁** | `当前不可裁定`（口径冲突） |

---

## §4 1B 自检

- [x] 每个理论量/命题（C_d/false_protection/density/q/D/五时点/B_max/灾类/共同失效/对象）有映射行（B1–B10）。
- [x] 不可测项显式标 `当前不可判定` + 解锁条件（§2）。
- [x] 无空映射。
- **H1 未批准**：本文件是 E1 产出，非 H1 通过。

> 证据来源：`_OUTLINE §4/§7`、`RD_POLICY`（arms/预算/成本口径）、`RD_WIRING`（wiring 事实：producer idle-only、五时点未接、density 不调度、estimate_q 无消费者、S1–S5 not_wired）。
