# N 相关 browser 测试文件枚举（只读；覆盖分母）

> 生成器：`enumerate_n_browser_tests.py` → `enumeration.json`（可复算）。
> 项目：`cherry-studio-v1.9/vitest.config.ts` → `project: renderer-browser`（`name: 'renderer-browser'`；`include` 条目数 = **135**）。
> N 符号面（`useChildSessions.ts` N 修正）：`DEFAULT_SUBTREE_COLLECT_LIMIT` / `MAX_SUBTREE_NODES` / `resolveSubtreeCollectLimit` / `collectChildSessionsBfs` / `useChildSessions`。

## 1. 分母口径

- **`n_surface_all` = 12**：renderer 下 `.test.ts(x)` 中引用上述 N 符号的文件。
- **`n_surface_browser` = 10**：其中属于 `renderer-browser` project `include` 的文件 —— **本批覆盖分母**。
- **`n_surface_not_in_browser_project` = 2**：引用 N 符号但不在 browser include（属 jsdom `renderer` project 的 glob 面，`vitest.config.ts:97`）——**不计入 browser 分母**。

## 2. 覆盖分母（10 个 browser 文件）

| # | 文件（相对 cherry 根） | N 命中行 | 备注 |
|---|---|---|---|
| 1 | `src/renderer/src/services/subagent/__tests__/R3TruncationOrphan.r3.test.ts` | 48 处 | **主 N 用例**：含 `R3-3 / N 口径`（:363-431）与 `N 修正 B/C`（:433-522）新用例 |
| 2 | `src/renderer/src/hooks/agents/__tests__/useChildSessions.test.tsx` | 16 处 | 直接测 N 修正 hook（BFS/collect） |
| 3 | `src/renderer/src/hooks/agents/__tests__/useDelegatedSessions.test.tsx` | 13 处 | mock `useChildSessions` 接线 |
| 4 | `src/renderer/src/pages/agents/components/__tests__/Sessions.test.tsx` | 2 处 | mock `useChildSessions` 消费 |
| 5 | `src/renderer/src/pages/agents/components/__tests__/Sessions.f18a2.test.tsx` | 2 处 | 同上 |
| 6 | `src/renderer/src/pages/agents/components/__tests__/Sessions.f18a3.test.tsx` | 4 处 | 同上 |
| 7 | `src/renderer/src/pages/agents/components/__tests__/Sessions.f18a5.test.tsx` | 2 处 | 同上 |
| 8 | `src/renderer/src/pages/agents/components/__tests__/Sessions.f21w6.test.tsx` | 2 处 | 同上 |
| 9 | `src/renderer/src/pages/agents/components/__tests__/Sessions.f20b3delegationArea.test.tsx` | 1 处 | 同上 |
| 10 | `src/renderer/src/pages/agents/components/__tests__/Sessions.r14e.test.tsx` | 1 处 | 同上 |

## 3. 明确排除（不在 renderer-browser project）

| 文件 | N 命中行 | 原因 |
|---|---|---|
| `src/renderer/src/hooks/agents/__tests__/useChildSessions.e19.test.tsx` | 6 处 | 不在 browser `include`（jsdom `renderer` project glob 面） |
| `src/renderer/src/pages/agents/components/__tests__/Sessions.e19.test.tsx` | 2 处 | 同上 |

> 同套件但**不引用 N 符号**的相邻文件（`R3TurnOrigin.r3.test.ts` / `R3GovernanceGroup.r3.test.ts`）虽在 browser include，但**不构成本批 N 覆盖分母**（无 N 符号命中）；本批未将其纳入逐文件分片。
>
> **等价 runner 说明**：本批不另造 runner；直接以 cherry 原生 `vitest run <file> --project renderer-browser`（`run_browser_shard.py`）执行，不注入 alias/include、不改 `vitest.config.ts`。
