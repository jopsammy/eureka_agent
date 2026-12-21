# R15.5d 证据更正（不改原件，只登记更正）

> 来源：GN-004 独立复核 `review/gn004.md` 发现 #4 / #5 / #7。原件（`green/summary.*`、`red/summary.*`）**不重写**，以免破坏「证据只追加」纪律；本文件为更正登记，复算以本文件 + 原件原始字段为准。

## 1. green summary 静态度量行数更正

| 文件 | 原件声明 | 实测（GN-004 复算） |
|---|---|---|
| `terminalFacts.ts` | +25 / −0 | **+28 / −1** |
| `subagentTerminal.ts` | +95 / −45 | **+104 / −54** |
| `useClusterTerminalFacts.ts` | +27 / −16 | **+30 / −17** |

**影响**：原件用「0 removed ⇒ 单调守卫未动」作为推论路径 —— 该路径**不成立**（删掉的是 `notify` 签名行）。**结论不变**：终止事实单调守卫未动，依据改为**直接读码**（`terminalFacts.ts` 中 `rememberTerminalFact` 的 `existingEnded <= endedMs` 分支逐字未改）。

## 2. 「3 文件红先证」表述更正

- 实为 **2 份红先证**：`terminalFacts`（批 notify：未批 2 次 → 断言 1 次失败）、`subagentTerminal`（旧实现下「模块未 resolve 时块已 dispatch」= 0 次 → 断言失败）。
- `useClusterTerminalFacts.r15.test.tsx` 的 5 个用例是**回归钉**（改前也成立），**不是**红先证。原报告 §7 的表述已在本文件更正。

## 3. 契约表述更正（已直接改 `CONTRACT.md`）

- 红判据 `n_min: 3` → 实际执行 **n≥6**（3 为下限；n=3 的 p50 落在双峰之间、harness 自判 `UNDECIDABLE(n_lt_5)`，故补样至 6）。
- §4 写面表补列 `R/services/subagent/terminalFacts.ts`。
- 串行回退路径的「逐字保留」更正为**行为等价**：`matched` 扫描前移、`import()` 先发起后 `await`；`EUREKA_TERMINAL_FRAME_SERIAL=on` 下的 persist 顺序 / settle / clear 位置不变。

## 4. 未更正项（保持原样，理由）

- `red/summary.*`、`green/summary.*` 的数值字段（D_DOM / D_commit / 百分位）经 GN-004 独立复算**一致**，无需更正。
- `review/gn004.md` 为独立观察原件，不修改。
