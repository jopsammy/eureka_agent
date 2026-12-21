# test3 Mock 回归清单 — f8-O-4 机械欠账（2026-09-14）

## 适用性判定

- 本轮改动 = **仅新增 1 条测试用例**（`Blocks/__tests__/DelegationNxMAdversarial.test.tsx`），
  **未触碰任何产品代码 / Mock 交互路径 / 契约 / `public/pre_generated_mock`**。
- 本工程无 Streamlit UI（UI 载体 = cherry renderer + 模块8 IDE 面板，沿用 T14/T15/G7a 口径）。
- ⇒ 闸门 3（Mock 回归）**不适用 / 未跑**（无 Mock 路径变更）。**如实登记，不伪装已跑**。

## 检查项（人工核对）

| # | 项 | 结论 |
|---|---|---|
| 1 | 是否改动 `public/pre_generated_mock/` | 否 |
| 2 | 是否改动 `public/global_mock/` | 否 |
| 3 | 是否改动 Mock 导入切换路径（Mock→真实实现） | 否 |
| 4 | 是否改动 UI Mock 模式开关 | 否 |
| 5 | 本轮是否新增/修改产品代码 | 否（`DelegationGroup.tsx` 仅**消融→逐字还原**，SHA256 与改前一致 `FD49E83A…106DA29`） |

## 结论

闸门 3 = **未闭合（不适用）**：本轮无 Mock 交互路径变更，无需回归；未跑，不伪装。
