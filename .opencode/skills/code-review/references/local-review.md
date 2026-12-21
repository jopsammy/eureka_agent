# Local Review（本地审查流）

单代理审查本地变更：确定范围 → 审查 → 过滤 → 报告并选择修复 →（可选）清单演进。

## References

| File | Purpose |
|------|---------|
| `code-checklist.md` | 代码审查清单 |
| `doc-checklist.md` | 文档审查清单 |
| `judgment-matrix.md` | 风险判级 / 值得修准则 / 反模式 |
| `checklist-evolution.md` | 清单更新流程 |

---

## Step 1: 确定范围

按用户指定与工作树状态确定审查对象：

- **未指定目标 + 有未提交改动**：范围 = 未提交改动——`git diff HEAD`（含已暂存与未暂存跟踪文件）；同时用 `git status --porcelain` 找未跟踪文件（`??` 行）并读取其内容参与审查。
- **未指定目标 + 无未提交改动**：找基线分支——按顺序检查本地或远端 `main`、`master`（`git rev-parse --verify`），取第一个存在者；若无基线，改问用户指定提交范围。取分支差异：
  ```
  git merge-base <base> HEAD
  git diff <merge-base-sha>
  ```
  同时检查未跟踪文件。
- **提交（如 `abc123`）**：`git rev-parse --verify` 校验后 `git show`。
- **提交范围（如 `abc123..def456`）**：校验两端点后 `git diff A~1..B`（含两端点）。
- **文件 / 目录路径**：确认路径存在后读取文件内容。

若 diff 为空 → 展示用法示例并退出（未提交改动或当前分支 / 提交 / 范围 / 文件 / 目录）。

---

## Step 2: 审查

按文件类型应用清单：代码 → `code-checklist.md`；文档 → `doc-checklist.md`。React 组件变更同时查阅 `../../react-best-practices/SKILL.md`。改动行依赖上下文时，读取相关段或相邻定义。未跟踪文件没有 diff——按新代码审全文。

本审查为**静态审查**：审查流内不代跑 lint/test/format；本仓无远端 CI（如工程后续引入，由调用方另行验证）。如需运行工程检查命令，在报告里建议、由调用方决定。

每个问题：

- 给出代码引用（file:line + 片段，取自当前树）；
- 自校验：重读代码确认或撤回；
- 引用路径/行号失效时，先经 `git diff --name-only` 或文件检索定位正确位置再报告。

**输出规则**：只呈现最终确认的问题；不输出分析过程、排除理由与已考虑但排除的项。

---

## Step 3: 过滤

按 `judgment-matrix.md` 做风险判级与「值得修吗」过滤；不值得报告的问题丢弃。

过滤后无问题 → 报告「未发现问题」并退出。

---

## Step 4: 报告与修复

先给审查范围摘要，再列出全部确认问题。用 `question` 让用户多选要修的项（选项标签 = 问题摘要，如 `[risk] file:line — description`）；分组规则见 SKILL.md（≤4 项一次问；>4 项分组同轮呈现）。

用户勾选后应用修复；**高风险项仅报告，不自动应用**（见 `judgment-matrix.md` 的处理原则）。修复后重读受影响代码复核。审查流内不代跑 lint/test/format。

---

## Step 5: 清单演进

回看本次全部确认问题；若有当前清单未覆盖的重复模式，读 `checklist-evolution.md` 并按其步骤执行。
