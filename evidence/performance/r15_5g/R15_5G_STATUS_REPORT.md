# R15 / R15.5 现状报告（R16 未启动）

> 生成：2026-11-19  
> 性质：现状与证据报告，不是闭合报告，不替代 R15 四锚。  
> 结论先行：**R15 未闭合；R16 未启动；A+B+C 有下降但仍未追上 R13.5。**

---

## 1. 一句话结论

**R15.5g 的 A+B+C 把 D_DOM 从 165.65 压到 131.2ms（clean）/ 140.8ms（storm），但仍未达到 R13.5 的 36ms；D_total 424.7 / 419.9，仍高于 R13.5 的 352.1。R16 未启动，不伪造 R16 数据。**

---

## 2. 逐项基线（p50，ms）

| 分量 | R13.5 参考 | R15.5e（A_clean n=6） | R15.5g A_clean（A+B+C n=7） | R15.5g B_storm（n=5） |
|---|---:|---:|---:|---:|
| `D_total` | **352.1** | 422.65 | **424.7** | **419.9** |
| `A_main` | 118.9 | 125.2 | 121.5 | 152.5 |
| `B_render` | 190.6 | 294.2 | 259.5 | 269.4 |
| `D_commit` | 132.2 | 134.0 | 127.8 | 140.8 |
| `D_DOM` | **36.0** | 165.65 | **131.2** | **140.8** |
| `post_idle` | n/a | null | null | 65 / p95 70.4 |

关键差值（clean）：

- `D_total`：424.7 − 352.1 = **+72.6**
- `D_DOM`：131.2 − 36.0 = **+95.2**
- `A_main`：121.5 − 118.9 = **+2.6**（已接近）
- `D_commit`：127.8 − 132.2 = **−4.4**（略好）
- `B_render`：259.5 − 190.6 = **+68.9**

⇒ 当前主要缺口仍是 **D_DOM 131**，其次 A_main 离群（clean c08 `A_main 367.6`）拉高 p50；2/7 的 D_total 已到 **325.2 / 339.3**，说明目标可达但未稳定。

---

## 3. 本轮到底修了什么

| 轮次 | 动作 | 结果 |
|---|---|---|
| R15.5c | A_clean vs B_storm 定位 D_DOM | A 415.5 / B 430.4；污染仅 **+3.6%** ⇒ **产品路径** |
| F2 | terminal fan-out 合并为单批 setFacts/单次 notify/一次 render | D_DOM 339.2 → **199.7**（−41%） |
| R15.5e | F3 干净红测 | D_DOM **165.65**；发现 label 布局落在 `D_commit`，不能解释 D_DOM；F3 未实施 |
| R15.5f | P2 逐 commit + nplus/camera | D_DOM 最好 **118.2**；仅两个干净 D_total 342.3/358.4；p50 483.4（A_main 离群） |
| R15.5g | A 通知去重 + B nplus 默认 ON + C 订阅收窄 | D_DOM **131.2** clean / **140.8** storm；D_total **424.7/419.9**；仍不达标 |

A+B+C 代码层：

- A 通知去重：红→绿 **52/52**
- B nplus 默认 ON：红→绿 **4/4**
- C 订阅收窄：红→绿 **15/15**
- module12 N++ 回归 + typecheck PASS

---

## 4. 为什么 R16 没跑

R16 门槛（自行设定，未达）：

1. `D_total p50 < 352.1`：当前 **424.7**（clean），未达。
2. `D_DOM` 目标 ≤60：当前 **131.2**，未达。
3. A_main 离群未隔离：clean c08 `A_main 367.6`，p50 被拉高。
4. 需要 n≥21 valid、分臂、每实例≤6 例、post_idle p95≤100；当前 clean n=7 / storm n=5。

因此 **R16 n=0，无 R16 数据**。不把 RUN6 冒充 R16。

---

## 5. 目前确认的机制

- D_DOM 不是夹具污染/仪器伪影：A_clean 仍 415.5ms；B_storm 仅 +3.6%。
- F2 有界有效但不充分：339.2 → 199.7。
- F3 label/canvas 主要落在 `D_commit` 窗口，不能解释 D_DOM；未实施。
- P2 已切到 commit 后一次 React 全局 render（`runWithFiberInDEV→beginWork` 占 75–99%），入口为 `PRSIM` / `performWorkUntilDeadline`。
- A+B+C 只把 D_DOM 从 165.65 压到 131.2，仍差 **95ms** 到 R13。
- `post_idle` 已基本解决：storm p95 **70.4ms**，不是当前主项。

---

## 6. 残余 / 未闭合

| # | 项 | 状态 |
|---|---|---|
| 1 | `D_DOM` 131 vs R13 36 | 未闭合，主缺口 |
| 2 | `D_total` 424.7 vs R13 352.1 | 未闭合 |
| 3 | A_main clean c08 367.6 离群 | 未隔离 |
| 4 | C 收益 −16.05，仍不充分 | 已实施，未达标 |
| 5 | R16 | 未启动 |
| 6 | A-1 / A-2 / A-3 / W1 | 未闭合 |
| 7 | W3 paired A/B | 未启动 |
| 8 | 共享面/生产部署 | 未完成 |

---

## 7. 下一步建议

1. **低背景复采 A_clean 6 例**，隔离 c08 A_main 367.6 离群；若 A_main 回到 ~119，D_total 有希望接近 339–352。
2. **D_DOM 131 的逐 commit 段**继续切；目标 ≤60，再 ≤36。
3. 达到 `D_total p50 <352.1` 后再跑 **R16**（n≥21、全分量、clean/storm 分臂）。
4. 如 2 轮仍不能压到目标，停手汇报，不空转。

---

## 8. 证据路径

- `test_reports/r15_5g/R15_5G_REPORT.md`
- `test_reports/r15_5g/R15_5G_REPORT.html`
- `test_reports/r15_5g/arms/clean/**`
- `test_reports/r15_5f/R15_5F_REPORT.md`
- `test_reports/r15_5e/R15_5E_REPORT.md`
- `test_reports/r15_5c/R15_5C_REPORT.md`
- `test_reports/r15_5d/R15_5D_REPORT.md`
