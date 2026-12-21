# R17-A checklist — 证据面（闭合判据 → 独立证据映射 / 双通道 / 硬闸门 / 停手条件）

> 四锚之一（证据面）。用于闭合前逐条核对；缺证据不得 `PASS`。
> 四值：`PASS / FAIL / BLOCKED / UNDECIDABLE`；器械自检不成立 → 只能 `UNDECIDABLE`。

---

## 1. 闭合判据 → 证据映射

| # | 判据 | 证据（必须可独立复核） | 判定 |
|---|---|---|---|
| **K1** | 四锚齐备且互不冲突 | `.trae/specs/r17-dtotal-under-300/{spec,topology,tasks,checklist,note}.md` | PASS/FAIL |
| **K2** | C2 产品接线默认 ON | 三文件 diff + `readC2()` 默认 true + OFF override 实测 | PASS/FAIL |
| **K3** | C2 无回归 | typecheck（web）；相关单测 PASS；新增类型错误 0 | PASS/FAIL |
| **K4** | C2 root 订阅收窄生效 | per-node 订阅计数 / 无关节点不 bump | PASS/FAIL/UNDECIDABLE |
| **K5** | 真实代表树 valid ≥1 | `node_count≥10`、`label_count>1`、`t_ui` 有值、器械自检 PASS；双侧实证 | PASS/FAIL/BLOCKED |
| **K6** | C0 基线可信 | 同栈、observer OFF、代表树、`n≥21 valid`；invalid 分层；恒等式 ≤2ms | PASS/BLOCKED/UNDECIDABLE |
| **K7** | C2 paired 增益 | 同栈交错 paired、`n≥21 valid`；目标段与 `D_total` 改善；`order_index` | PASS/FAIL/UNDECIDABLE |
| **K8** | 不变量 | terminal=1 / DOM flip=1 / 无重复节点 / exactly-once / `layout/label/node` 可比 / `runId,terminalId` | PASS/FAIL |
| **K9** | 产品 KPI | `D_total` p50 `< 300ms`（clean，代表树） | PASS/FAIL/UNDECIDABLE |
| **K10** | 每轮增益 | 每轮 `D_total` 与目标段前后值 + 保留/回滚 + 理由 | PASS/FAIL |
| **K11** | 物理剩余 | `A_main` / 核终态段下限估计 + 剩余差距分解 | PASS/UNDECIDABLE |
| **K12** | 红先证 | 每个新增/修改判据 RED=`AssertionError` + GREEN 通过 | PASS/FAIL |
| **K13** | 器械自检 | MO/attrs 命中>0、commit seq 有值或 `null+reason`、terminal ingress>0、PID/端口 owner 一致 | PASS/FAIL |
| **K14** | 时间墙 / 清理 | 单案≤120s、单批≤300s、stall≤30s；finally 按 PID 树清理；`orphans=[]` | PASS/FAIL |
| **K15** | F40 九件套 | `result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans` | PASS/FAIL |
| **K16** | 写面未越界 | GATE `write_surface_check` | PASS/FAIL |
| **K17** | 报告/GATE 如实 | 首屏 `D_total`；失败原样；无把 D_DOM 当产品 PASS | PASS/FAIL |

---

## 2. 双通道（缺一不得进人类活测）

| 通道 | 内容 | R17 归属 |
|---|---|---|
| **A（机械化测试）** | 单测/契约/静态断言/不变量用例/红先证 | W1（C2）+ W3（恒等式/不变量）+ W6 |
| **B（机械活测 MDLT）** | 提示词注入驱动真实树 → 点击停止 → 逐环机判 | W2（树）+ W3/W8（测量） |

**新事物扩展纪律**：C2 产品化、真实多级代表树、KPI 算子化、root 终态 marker 均为新设计 → 两通道都须有对应设计；评估结论记入 `note.md`。

---

## 3. 硬闸门（任一不过 → 不得进下一步）

| # | 闸门 | 条件 | 不过的处置 |
|---|---|---|---|
| **HG-1** | 器械就绪 | CDP 可连、provider 200、kernel/bridge ready、端口 owner 一致 | `BLOCKED`，清理重起 |
| **HG-2** | 代表树 | `node≥10 ∧ label>1` ∧ 器械自检 PASS | `BLOCKED`；不得用 micro/fixture 替代 |
| **HG-3** | 不变量 | I-1..I-6 全过 | 回滚对应改动 |
| **HG-4** | 时间墙 | 无超墙、无 stall 未停 | **第一等工程事故**：停手 + 保现场 + 上报 |
| **HG-5** | 写面 | 未越界 | 停手 + 闸门包 |
| **HG-6** | 干净分母 | invalid 不计；无 retry 同号；clean/storm 不混 | 重算或 `UNDECIDABLE` |

---

## 4. 盲审 / 独立复核

- W5/W9（GN-004）**独立读取原文**：四锚、`test_reports/r17/**` 原始证据、产品 diff；不得只接收摘要。
- 重点核查：①`D_total` 链路闭合 ②红先证可复算 ③器械自检成立 ④窗口常量有标定依据 ⑤是否把 `D_DOM`/aux child-stop 当产品 KPI。
- GN-004 反馈是**输入**，不是闭合凭据；硬阻断 / SOFT_BLOCK 须原样送达人类。

---

## 5. 停手条件（立即停，不硬推）

1. 单案 >120s / 单批 >300s / stall >30s → 停手 + 保留 partial 证据 + 上报（P0 纪律）。
2. `avail < 6144MB` 或本进程 RSS >1GB → 停手，不叠加负载。
3. 代表树连续 2 次无法成立 → `BLOCKED`，不得改装。
4. C2 不变量失败且无法在区段内修复 → 回滚 + 报 `FAIL(semantic)`。
5. 需要改主进程/核/桥/public 源码 → 停手 + 闸门包（不先斩后奏）。
6. 共享核/桥 owner 漂移 → `BLOCKED`。

---

## 6. 闭合声明边界

- 可宣称：**R17-A 组级交付**（含 `D_total` 值、`<300ms` 判定、残差）。
- 不可宣称：全局闭合、产品闭合、S5 闭合；`G2` 未过不得全局闭合。

---

## 7. R17-A2 追加判据

| # | 判据 | 证据 | 判定 |
|---|---|---|---|
| **K18** | root-stop-all 有产品可见终态标记 | root `data-state ∈ {cancelled, failed}` + 可见文案；修复前红先证 | PASS/FAIL |
| **K19** | root marker 不污染子节点 | 子节点状态与修复前同输入一致；DOM flip 计数 | PASS/FAIL |
| **K20** | `A_main/B_render` 可测 | `atMs`/`confirmedAt` 实测有值；`|D_total−(A_main+B_render)|≤2ms` | PASS/UNDECIDABLE |
| **K21** | 窗口 env 生效 | 隔离 kernel 启动 env 注入 + **行为** readback（非仅 config 回显） | PASS/FAIL |
| **K22** | n≥21 valid | 真实新 root 树；invalid 分层；paired 同栈交错 | PASS/BLOCKED |
| **K23** | 迭代增益记录 | 每轮前后值 + 保留/回滚 + 理由 | PASS/FAIL |
| **K24** | 不伪造 | 不得 fixture/aux 冒充；不得把 BLOCKED/UNDECIDABLE 写 PASS | PASS/FAIL |
| **K25** | `t_ui` 双报 | `t_ui_root` 与 `t_ui_first_nonroot` 均记录并声明采用值 | PASS/FAIL |

---

## 8. R17-A3 追加判据

| # | 判据 | 证据 | 判定 |
|---|---|---|---|
| **K26** | G-LEASE-WIRE 默认不变 | 未设 env 的实例 `expires_at_ms − acquired_at_ms ≈ 30000`；原回归 PASS | PASS/FAIL |
| **K27** | G-LEASE-WIRE 测试实例生效 | `EUREKA_LEASE_TTL_MS=180000` → `aep_lease` 实测 TTL；root 不再 ~30s `lease_expired` | PASS/FAIL |
| **K28** | fencing 语义未变 | 既有 lease/reclaim 测试 PASS；token 单调、他人持有拒绝 | PASS/FAIL |
| **K29** | commit mark 只读 | `commit_at/commit_seq` 有值或 `null+reason`；无业务副作用 | PASS/FAIL |
| **K30** | n≥21 valid | 真实新 root；paired 同栈交错；invalid 分层 | PASS/BLOCKED |
| **K31** | 迭代增益 | 每轮前后值 + 保留/回滚 + 理由 | PASS/FAIL |
| **K32** | 不伪造 | 不以 child-stop 冒充 KPI；BLOCKED/UNDECIDABLE 不写 PASS | PASS/FAIL |
