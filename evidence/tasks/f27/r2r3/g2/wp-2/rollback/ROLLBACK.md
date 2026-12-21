# R2-2 回退快照与回退指令

> 叶：W1-β / G2 / R2-2「record/证据契约」 · 日期 2026-10-24
> 写面：仅两个既有测试文件（纯追加 + 一处 import 扩列）。**生产代码 0 改动**、`public/**` 0 改动。

## 0. 当前（改后）指纹

| 文件 | 行数 | md5 |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/agents/services/channels/__tests__/clusterActionsContract.test.ts` | 725 | `8ccdced7c1ee0aaf7e7a8a8bab9f9edf` |
| `cherry-studio-v1.9/src/main/services/agents/services/channels/__tests__/sessionStreamIpc.f27ClusterActions.test.ts` | 286 | `702f1fc9cfbbd0ee02434bbfa76bb87f` |

## 1. 回退点（精确行锚）

改动是**两块纯追加 + 一处 import 扩列**，无既有断言被改写：

1. `clusterActionsContract.test.ts:31-32` 新增两行 import 名（`TerminalEvidence`, `TerminalRecord`）。
   - 回退 = 删掉这两行（保留 26-30 行 + 33 行闭合）。
2. `clusterActionsContract.test.ts:219-725` = 整段 R2-2 新增（起于 `// ====...` 分隔行、止于文件末）。
   - 回退 = 从第 219 行删到文件末尾。
3. `sessionStreamIpc.f27ClusterActions.test.ts:150-286` = 整段 R2-2 新增（起于 `// ====...` 分隔行、止于文件末）。
   - 回退 = 从第 150 行删到文件末尾。

> 回退后两个文件的行数分别应回到 **215** / **148**（与改动前一致）。

## 2. 为什么不是 git revert

`D:\eureka_agent` 虽为 git 仓库，但当前分支 `main` **无任何提交**（`git log` → `fatal: your current branch 'main' does not have any commits yet`），故无法用 `git checkout --` 还原。回退按上表行锚手工执行即可（改动为纯追加，风险低）。

## 3. 复算命令（回退后应回到旧态）

```powershell
# 旧态：A=215 行 / B=148 行；两文件只含 1.0.0/1.1.0 旧案
(Get-Content -LiteralPath "...\clusterActionsContract.test.ts").Count
(Get-Content -LiteralPath "...\sessionStreamIpc.f27ClusterActions.test.ts").Count
```

回退后测试应回到「旧 12 案 + 旧 5 案」全绿（本叶新增判据全部消失）。
