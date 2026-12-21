# E1 · 对象/映射推荐（O1/O2/O3 候选 → 推荐 H）

> **E1 产出**：供 **H1（阶段 1 四子部分验收 + 对象/映射批准）** 裁决的对象/映射推荐。**H1 未批准**；本文件只给**推荐**，不宣称已批准。
> **来源**：`PLAN §3`、`_OUTLINE §3`、`leaves/L1_theory_enhancement.md §5`、`RC_REPORT`、`RD_POLICY §2.2`。

---

## §1 候选评估对象（O1/O2/O3，仅候选）

| 对象 | 定义 | 现状证据 | 单位/形态 |
|---|---|---|---|
| **O1 原始理论对象** | 五时点 + 治理边界 + RPO(D) + density + `C_d` | 00/01；`_contract §4` | 治理事件边界；D=小时 |
| **O2 Rc 模型对象** | A0 ≈ 6.000 点/**回合**（turn=checkpoint 窗口） | `RC_REPORT §2.3`（A0 6.000 点/回合，cost 12476 B/回合） | per-turn；model-conditional |
| **O3 产品现状对象** | S0 = idle-only（`session.idle/terminal`）；窗口发布即打点 | `RD_POLICY §2.2`（run1 0/29w、run2 12/12w） | per-window；wired |

**已知错位**：五时点(O1)≠回合中点(O2)≠idle-only(O3)；density(O1 派生)≠Rc 每回合点数(O2)≠产品"校验不调度"(O3)；`C_d`(per-turn)≠live coverage(未测)；成本口径 `B_max`=bytes/**window** vs Rc=bytes/**turn**，T1(turn↔window) 当前不可判定。

---

## §2 映射关系与误差界（逐对）

| 映射 | 可证性（现状） | 误差界 / 状态 |
|---|---|---|
| O1 五时点 → O3 决策事件（r=n_5tp/n_window） | **不可测**（producer 无 timepoint 分支 T7） | r 无信息 → **当前不可判定** |
| O1 D(小时) → loss 窗口 d | 需 `turn_length`；NOT_ALIGNABLE | 小时↔窗口不可换算 → **当前不可判定** |
| O2 turn ↔ O3 window（T1） | **不可证**（request_id 为派生 token，非人类回合键） | 若≡：密度 6 vs ~1、bytes 1321 vs 28（结构性失配）→ **当前不可判定** |
| O2 `C_d`(per-turn) → O3 live coverage | **不可外推**（G1 NOT_ALIGNABLE；重加权 ESS=40.8<200） | 外推误差无界 → **当前不可判定** |
| O3 决策事件密度/成本 | **可测**（run1/run2 live） | 采样误差（Wilson CI）；局限=probe-scale（28B≪65536） |
| 成本门 `cost≤B_max` | 需 T1 | `B_max`=bytes/window 天然匹配；用 Rc bytes/turn 才需 T1 → **当前不可裁定** |

---

## §3 G1 拆两半（诚实）

| G1 分项 | 今日 | 说明 |
|---|---|---|
| **G1-strategy（策略搜索对象）** | **通过（可证）** | 决策事件(tool/window)+loss(窗口数 d_w)+cost(bytes/window) 三者同用 O3 窗口口径，均可测；误差=采样 CI → 阶段 2–5 搜索可在该对象开工 |
| **G1-product（"九成"产品对象）** | **未闭合 / 当前不可判定** | 需 T1(独立人类回合键)+H(人感映射，NOT_RUN)；缺 ⇒ 真实九成不可声明，claim 封顶 `model-conditional` |

---

## §4 推荐（基于 1B/1D；供 H1 裁决，**非 H1 批准**）

**推荐规范对象 = H（混合可观测对象）**：

```
H = ( F ⊆ O1 五时点语义,  P on O3 可观测决策事件,  B 三轴预算 )
  F：五时点语义锚（治理边界正确；producer 当前 not_wired，S0 下 F=∅）
  P：定义在 {tool event, window close} 上的打点规则（禁回合中点）
  B：额外点/窗口 ≤ ρ_max（主）+ per-k te + per-B bytes（派生，须冻结 k/B 折算）
```

**推荐理由**（承 1B/1D）：
1. **决策单位必须可观测**（T2+T1）⇒ P 层只能锚 O3（唯一当前 wired 可观测的决策事件源）。
2. **稀疏投机发生在 P 层**，F（五时点=固定安全网，I-G7 不可减）是 O1 语义；投机价值在 P 层。⇒ 用 O1 作固定点语义 + O3 作打点决策事件。
3. **成本门天然匹配**：`B_max`=bytes/window=O3 单位（若用 O2 bytes/turn 才需 T1）。
4. **O2 不能作规范对象**：turn 不可观测（T1）+ O2↔O3 结构性失配 ⇒ O2 只作 model-conditional 覆盖对照，不外推为产品对象。

**误差界诚实**：H 的 **G1-strategy 可证可测**（窗口口径三量）；**G1-product 未闭合**（需 T1+H）。故 H 作为搜索对象**可进阶段 2 搜索**，但"真实九成"claim **封顶 model-conditional**。

---

## §5 候选备选（若 H1 不采纳 H）

- **备选 A**：坚持先关 T1+H 再进阶段 2（G1-product 全闭合；代价=推迟搜索）。
- **备选 B**：以 O3 单对象（不并 O1 五时点语义）——更窄，但丢失"固定安全网"语义。
- **备选 C**：指定其它映射 + 误差带（人类指定）。

---

## §6 自检

- [x] O1/O2/O3 仅作候选；推荐 H 基于 1B/1D。
- [x] 映射与误差界逐对给出；不可证处标 `当前不可判定`。
- [x] **H1 未批准**：本文件是推荐，H1 是 E1 产出后的验收门。

> 证据来源：`PLAN §3`、`_OUTLINE §3`、`L1 §5`、`RC_REPORT §2.3/§2.6`、`RD_POLICY §2.2`、`RD_THEORY T1/T7`。
