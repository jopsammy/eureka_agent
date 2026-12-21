# R15.5g · 写面追认 + A 通知去重 + B nplus 默认 ON + C 订阅收窄（RUN6 完成；R16 未启动）

> 角色：**R15.5g 中层（group lead）**。**不自闭合**；最终验收归上级 / 人类。
> 纪律：G0（Zero/lelouch）→ `popper-sword` → `popper-sword-coding`；**先布探针后判定**；红归因锚三件套；探测候选不写成结论。
> 组级契约：`test_reports/r15_5g/CONTRACT.md`；变更档：`.trae/documents/20261119_模块12_R155g_nplus与通知去重.md`。
> 证据根：`test_reports/r15_5g/**`；F40 唯一入口；offset 67；**R16 未启动（门槛未过）**；不写 `current-note.md`；不碰 E4b / IS / 共享面。

---

## 0. 结论先行

1. **写面追认**：`ClusterTreeCanvas.tsx`（R15.5f 默认 OFF）**追认并纳入 R15 写面**；`cherry-write-surface` 补行 S（A/B/C 逐文件）。
2. **A / B / C 代码全部红→绿**：A 52/52；B 4/4；C 15/15（renderer-browser）；module12 N++ 回归 + typecheck PASS。
3. **RUN6 完成**：
   - **A_clean（A+B+C，n=7 valid）**：`D_DOM p50 131.2`、`D_commit 127.8`、`A_main 121.5`、`B_render 259.5`、`D_total p50 424.7`。
   - **B_storm（A+B+C，n=5 valid，仪器 ON）**：`D_DOM p50 140.8`、`D_commit 140.8`、`A_main 152.5`、`B_render 269.4`、`D_total p50 419.9`、**`post_idle p95 70.4`（≤100 PASS）**。
4. **C 有效但不足**：A+B→A+B+C，clean `D_DOM p50 147.25→131.2`（**−16.05 / −10.9%**）；B 默认 ON 相对强制 OFF：`160.6→147.25`（**−13.35 / −8.3%**）。**均未达 `D_DOM ≤60`**。
5. **`D_total p50 < 352.1` 未达成**（clean 424.7 / storm 419.9）。clean 有 2 例达标（325.2 / 339.3），但 p50 被 `A_main` 离群拉高（c08 `A_main 367.6`；storm `A_main 150–163`）。
6. **R16 未启动**：A+B+C 未达 `D_total p50 <352.1`，按人类「达标后启动」门槛停手；**无 R16 样本**。
7. **无 `public/` / 主进程 / 产品默认值（除 nplus，已获人类授权）/ 共享面改动**；cleanup 均 PASS。

---

## 1. 写面追认

| 项 | 落实 |
|---|---|
| `ClusterTreeCanvas.tsx` 默认 OFF 越界写 | **追认并纳入 R15 写面**：`topology.md §4.1/§4.1a` |
| 单行回滚 | 删除 `isCameraBailoutEnabled()` + `applyCamera` 等值 bail；B 后 N++ 分支覆盖同一语义 |
| `cherry-write-surface` | **行 S（R15.5g）**：`subagentState.ts` / 测试 / `ClusterTreeTrigger.tsx`（缺省一行）/ `useRunningDelegatedSessions.ts` / `useSubagentRunning.r7.test.tsx`（C 断言） |
| module12 B 写面 | `ClusterTreeCanvas.tsx`、`LabelLayer.tsx`；Panel/Iso 经 import 生效 |

---

## 2. A / B / C 代码与红先证（通道 A）

| 项 | 改动 | 红 | 绿 |
|---|---|---|---|
| **A 通知去重** | `apply` 仅在投影键（`isRunning|isTerminal|isBlocked|failureKind`）变化时 notify；`reconcileTerminalFromEvidence` 统一委托 `driveTo` | `redfirst/A/` FAIL 2/52（received 含 running/settling） | `green/A2/` PASS 52/52 |
| **B nplus 默认 ON** | `ClusterTreeCanvas` / `LabelLayer` / `ClusterTreeTrigger` 的 `isR13NPlusEnabled()` 缺省 `false→true`；显式 false 可回滚 | `redfirst/B/` FAIL 2/4（`expected false to be true`） | `green/B/` PASS 4/4 |
| **C 订阅收窄** | `useRunningDelegatedSessions` 订阅回填选择器化：仅运行集合签名变化才 `setVersion`；无关会话通知不触发页面级重渲染 | `redfirst/C/` FAIL（renders 1→2） | `green/C/` PASS 15/15 |
| 回归 / 类型 | module12 N++ 子集 + `tsc --noEmit` | — | `green/m12_b1`、`m12_b2`、`m12_typecheck` PASS |

- A 成功路径 fan-out **4→2**；失败/取消短路径次数不变。
- C 红归因：无关 `driveTo(unrelated,'succeeded')` 在同一 hook 上造成 1 次额外 render；改后 0 次。
- 旧 `subscription` 用例按新语义更正（「可观测投影变更才通知」），属 A 的必然后果，已留痕。

---

## 3. RUN6 A/B 数据（A+B+C；同 harness / 同输入 / offset 67）

### 3.1 主表（p50，ms）

> 口径：clean provision = **sessions 0**（每案 1–2 root；随 case 累积）；storm provision = **sessions 199**（harness 既有标准，非人类示例的 ~20；如需 ~20 需另配源数据）。clean `EUREKA_F02R9B_INSTRUMENT=0`（`post_idle` null）；storm `=1`。

| 分量 | R13.5 参考 | A_clean（n=7） | B_storm（n=5） | 目标 | 判定 |
|---|---:|---:|---:|---|---|
| `D_total` | **352.1** | **424.7** | **419.9** | < 352.1 | **未达成** |
| `A_main` | 118.9 | 121.5 | 152.5 | 不劣化 | clean 持平；storm 偏高 |
| `B_render` | 190.6 | 259.5 | 269.4 | 不劣化 | 仍高 |
| `D_commit` | 132.2 | 127.8 | 140.8 | ≤ ~132 | clean 达标；storm 略高 |
| `D_DOM` | **36.0** | **131.2** | **140.8** | 先 ≤100，最好 ≤60 | **未达成** |
| `post_idle` | n/a | null（F02R9B=0） | **p50 65.0 / p95 70.4** | p95 ≤100 | **PASS（storm）** |

### 3.2 A/B/C 逐级对照（clean，同臂/同 harness）

| 配置 | n | `D_DOM p50` | `D_commit p50` | `A_main p50` | `B_render p50` | `D_total p50` |
|---|---:|---:|---:|---:|---:|---:|
| A+B，N++ 强制 OFF（clean_refoff） | 5 | 160.6 | 137.7 | 117.0 | 316.0 | 438.0 |
| A+B，N++ 默认 ON（clean_ab） | 6 | 147.25 | 129.3 | 110.8 | 282.3 | 401.05 |
| **A+B+C，N++ 默认 ON（clean）** | **7** | **131.2** | **127.8** | **121.5** | **259.5** | **424.7** |

- **B 的效果**（OFF→ON，cross_batch）：`D_DOM −13.35`、`D_commit −8.4`、`B_render −33.7`、`D_total −36.95`。
- **C 的效果**（A+B→A+B+C）：`D_DOM −16.05`、`B_render −22.8`、`D_commit −1.5`；`D_total p50 +23.65`（不同样本 / A_main 离群；**不作因果**）。
- `D_total` 与分量**不可加**（p50 非同分布）；只作方向。

### 3.3 逐样本（valid）

| 臂 / case | `D_DOM` | `D_commit` | `A_main` | `B_render` | `D_total` | `post_idle` |
|---|---:|---:|---:|---:|---:|---:|
| clean c01 | 116.6 | 114.6 | 121.5 | 237.3 | 358.8 | null |
| clean c02 | 128.7 | 127.8 | 65.7 | 259.5 | 325.2 | null |
| clean c03 | 131.2 | 107.5 | 98.5 | 240.8 | 339.3 | null |
| clean c05 | 165.1 | 142.2 | 114.6 | 310.1 | 424.7 | null |
| clean c07 | 140.7 | 135.9 | 173.7 | 281.2 | 454.9 | null |
| clean c08 | 118.2 | 124.8 | **367.6** | 246.1 | **613.7** | null |
| clean c09 | 178.1 | 149.9 | 135.2 | 332.3 | 467.5 | null |
| storm c01 | 122.0 | 140.8 | 75.5 | 269.4 | **344.9** | 12.0 |
| storm c02 | 140.8 | 114.2 | 162.6 | 257.3 | 419.9 | 58.0 |
| storm c03 | 130.3 | 113.4 | 157.6 | 245.1 | 402.7 | 65.0 |
| storm c06 | 167.7 | 160.6 | 152.5 | 331.0 | 483.5 | 71.0 |
| storm c09 | 247.3 | 151.8 | 99.5 | 406.8 | 506.3 | 68.0 |

- invalid 未计入：clean c04/c06（UNDECIDABLE）；storm c04/c05/c07/c08（UNDECIDABLE）。**未 retry 同号**。
- clean 只有 2/7 的 `D_total` <352.1（325.2 / 339.3）；p50 由 `A_main` 离群主导。

---

## 4. R16 状态

**未启动。** 依据人类门槛「A+B(+C) 达标后启动」：

- `D_total p50` clean **424.7** / storm **419.9**，未 <352.1；
- `D_DOM p50` clean **131.2** / storm **140.8**，未 ≤60；
- 因此 **n=0 R16 样本**；未跑 21 valid、未分臂混算、无 R16 HTML 数据表。

> `post_idle p95 70.4`（storm）已满足 ≤100，但不足以单独启动 R16。

---

## 5. 残余（显式）

| # | 项 | 性质 |
|---|---|---|
| R15.5g-1 | `D_DOM 131.2 / 140.8 > 60` | **未达成** |
| R15.5g-2 | `D_total p50 424.7 / 419.9 > 352.1` | **未达成**；clean 2 例达标 |
| R15.5g-3 | `A_main` 离群（clean 367.6；storm 150–163） | **主导 p50**；疑似共享核/实例负载，非本轮 renderer 改动 |
| R15.5g-4 | C 收益 −16.05（−10.9%） | 有界有效，不充分 |
| R15.5g-5 | A 的独立效果未做消融 | A 主要作用于成功路径；失败/取消短路径次数不变 |
| R15.5g-6 | R16 | **未启动**（门槛未过） |
| R15.5g-7 | `post_idle` clean 为 null（F02R9B=0） | 仅 storm 有值（p95 70.4） |
| R15.5g-8 | GN-004 独立观察未拉起 | 资源/时序；证据可供后续复核 |
| R15.5g-9 | 旧 `subscription` 测试语义变更 | A 的必然后果；已论证非放宽 |

---

## 6. 下一步（呈人类裁决）

| 选项 | 内容 | 预期 |
|---|---|---|
| **A（推荐）先查 `A_main` 离群** | 同一 clean 配置，隔离共享核 / 实例负载；采 6 例看 `A_main p50` 是否回落 | 若 `A_main` 回到 ~119，`D_total` 可接近 352.1 |
| **B 接受当前产品态** | `D_DOM` 131/141 已较 R15.5e 165.65 改善，但未达 60 | 需人类价值裁决；R16 门槛重定 |
| **C 继续压 `D_DOM`** | 在 A+B+C 上做 renderer 通知点逐点探针（R15.5f N-2），再决定下一杠杆 | 可能再降，但不保证 ≤60 |
| **D 直接跑 R16（人类覆盖门槛）** | n≥21 分臂；即使 p50 未过也取分布 | 违反当前「达标后启动」门槛，需显式授权 |

> 不得伪造 R16 数据；不得把 `BLOCKED` / 未达标写成 PASS。若继续，建议先做 A（`A_main` 归因），再决定是否 R16。

---

## 7. 台账

| 节点 | 角色 | subagent_type | task_id | 状态 |
|---|---|---|---|---|
| R15.5g 中层（写面/A/B/C/RUN6） | 中层 | 主线程（非 subagent） | — | **RUN6 完成；R16 未启动（门槛）** |
| R16 | — | — | — | 未启动 |

> 本轮无下级委派 ⇒ 无 `task_id`；不伪造。

---

## 8. 证据索引

| 内容 | 路径 |
|---|---|
| 组级契约 | `test_reports/r15_5g/CONTRACT.md` |
| A 红 / 绿 | `redfirst/A/r155g-A-red/` · `green/A2/r155g-A-green2/` |
| B 红 / 绿 | `redfirst/B/r155g-B-red/` · `green/B/r155g-B-green/` |
| C 红 / 绿 | `redfirst/C/r155g-C-red/` · `green/C/r155g-C-green/` |
| module12 回归 / 类型 | `green/m12_b1/` · `m12_b2/` · `m12_typecheck/` |
| clean_refoff（A+B 强制 OFF） | `arms/clean_refoff/aggregate.json` |
| clean_ab（A+B 默认 ON） | `arms/clean_ab/aggregate.json` |
| clean（A+B+C 默认 ON） | `arms/clean/aggregate.json` |
| storm（A+B+C 默认 ON） | `arms/storm/aggregate.json` |
| cleanup | `arms/clean/cleanup_final.json` · `arms/storm/cleanup_final.json` |
| 变更档 | `.trae/documents/20261119_模块12_R155g_nplus与通知去重.md` |
| 写面登记 | `topology.md §4.1/§4.1a`；`cherry-write-surface.md` 行 S |
| HTML | `test_reports/r15_5g/R15_5G_REPORT.html` |
