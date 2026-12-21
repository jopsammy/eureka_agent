# 落盘步骤（Geass 执行手册）

> 目标：把 `V2_LANDING_PACKAGE/terminal/**` 10 文件落到 `public/schema/terminal/`，追加 pyi 与根 CHANGELOG。
> **前提**：`S0601_CHECKLIST.md` 全勾选 + 人类批准 + 授权引用 `-02`。
>
> ⚠ **授权范围（F-6，须人类显式裁定）**：`-02` payload 自述只承载 **E-9（1/7 schema + pyi 提案）**且称「旧 `-01` 保持不动，本 `-02` 为替换候选」；本手册的 **10 新 + 2 append** 范围来自 `-01`。⇒ 落盘前必须由人类显式裁定「`-02` **替换** `-01`」（或叠加），并明确 10+2 范围生效；**未裁定前不得落盘**。回滚数量以 `MANIFEST.json.rollback.delete`（**10 项**）为准，不是 `-01` 自述的 7 文件。

## 0. 预检（只读）

```powershell
# 0.1 目标目录必须不存在
Test-Path public\schema\terminal            # 期望 False
# 0.2 pyi 现状
Select-String -Path public\interface_stub\U0_kernel_adapter.pyi -Pattern '^# @version'
# 期望：# @version 2.0.0
# 0.3 根 CHANGELOG 无 terminal 条目
Select-String -Path public\schema\CHANGELOG.md -Pattern 'schema/terminal/' | Measure-Object
# 期望 Count = 0
# 0.4 包内文件与 MANIFEST 一致
python test_reports\f701a\tx\V2_LANDING_PACKAGE\verify_package.py
```

## 1. pre_snapshot + **字节备份**（必须；F-4）

```powershell
python test_reports\f701a\tx\V2_LANDING_PACKAGE\snapshot.py --out test_reports\f701a\tx\V2_LANDING_PACKAGE\pre_snapshot.json

# 字节备份（snapshot.py 只记 sha256/size/lines，不存字节 —— 不能单独承担回滚）
New-Item -ItemType Directory -Force -Path test_reports\f701a\tx\geass_ready_20261116\pre_landing_bytes | Out-Null
Copy-Item public\interface_stub\U0_kernel_adapter.pyi test_reports\f701a\tx\geass_ready_20261116\pre_landing_bytes\U0_kernel_adapter.2.0.0.pyi
Copy-Item public\schema\CHANGELOG.md             test_reports\f701a\tx\geass_ready_20261116\pre_landing_bytes\CHANGELOG.root.md
Get-FileHash -Algorithm SHA256 public\interface_stub\U0_kernel_adapter.pyi
Get-FileHash -Algorithm SHA256 public\schema\CHANGELOG.md
```

记录：`public/interface_stub/U0_kernel_adapter.pyi` 与 `public/schema/CHANGELOG.md` 的 sha256/size/行数；`public/schema/terminal` 不存在；**字节备份两文件已就位**（`pre_landing_bytes/`）。

> **F-4**：`snapshot.py:25-37` 只存 `sha256/size/lines`——**哈希不是字节**，无法据以还原内容。回滚只认本步的 `Copy-Item` 字节备份；`pre_snapshot.json` 与 `pre_landing_bytes/` **同批保存**。

## 2. 落盘 10 文件（新目录）

```powershell
New-Item -ItemType Directory -Path public\schema\terminal | Out-Null
Copy-Item test_reports\f701a\tx\V2_LANDING_PACKAGE\terminal\* public\schema\terminal\ -Force
```

> 注意：包内文件名 = 目标文件名（含 `terminal_error_codes.json` 已由 `error_codes.json` 改名）。

## 3. 追加 pyi（**只追加 + 头部一行**）

1. `# @version 2.0.0` → `# @version 2.1.0`（**仅此一次**），并追加 `append/PYI_APPENDIX.md §三` 的变更注释块；
2. 在文件末尾按**组装表**追加（**`§五` 覆盖 `§一/§二`**；缺 `§五` 独有类型会致引用未定义）：

| 顺序 | 内容 | 来源 |
|---|---|---|
| 3.1 | `TerminationScope` / `TerminationCascade` / `TerminationRequest` / `TerminalRef` / `TerminationResult` / `SessionStateView` / `SessionTerminalEvent` / `TerminationError` | `contract/pyi_diff_proposal.md` **§一** |
| 3.2 | `ScopeTarget` / `ScopeSummary` / `CascadeSummary` / `TerminalView`（**§五 独有定义**，§一/§二 未定义） | **§五** |
| 3.3 | `request_termination` / `fetch_session_state` / `replay_session_events` | **§二** |
| 3.4 | `fetch_terminal` 返回类型 = `Optional[TerminalView]`（**覆盖 §二 的 `Optional[dict]`**） | **§五** |
| 3.5 | `TerminationCascade.on_missing: Literal["fail_closed"]`（**无** `best_effort`） | **§五**（覆盖 §一） |
| 3.6 | `SessionTerminalEvent.causation_id` / `correlation_id: Required[Optional[str]]`（E-9） | **§一 + E-9** |
| 3.7 | **`interrupt_session` docstring 补一句「仅受理回执语义，不等价于终止」**（签名不变；原手册漏列） | **`PYI_APPENDIX.md §三`** |

3. **禁止**改写/删除既有符号（除 `interrupt_session` docstring 一句 + 头部 `@version` 行）。

> **F-11 更正（2026-11-16 修订轮）**：原 §3 只写「§一 + §二，以 §五 为准」，**漏列** `interrupt_session` docstring 补句、`fetch_terminal` 返回类型覆盖、以及 4 个 §五 独有类型。以本组装表为准；落盘报告按 3.1–3.7 逐项勾。
> **F-9/F-10**：落盘后 pyi 断言见 `VALIDATION_COMMANDS.md §5`（`^async def ...\(` 锚定计数 = 4；`^# @version` 计数 = 1）。

## 4. 追加根 CHANGELOG

把 `root_changelog_entry.md` 的 ```markdown 代码块内容插到 `public/schema/CHANGELOG.md` **文件头部区块之后、首个 `## ` 条目之前**（倒序惯例）。

> **F-5 更正（2026-11-16 修订轮）**：原写「插到**顶部**」——会插到文件标题（第 1 行）之上，**破坏文档头**。目标文件结构：第 1 行标题、第 3 行说明块、首个 `## ` 条目在第 5 行 ⇒ 正确落点 = **首个 `## ` 之前**（标题与说明块之后）。

## 5. post_snapshot + 验证

```powershell
python test_reports\f701a\tx\V2_LANDING_PACKAGE\snapshot.py --out test_reports\f701a\tx\V2_LANDING_PACKAGE\post_snapshot.json
python test_reports\f701a\tx\V2_LANDING_PACKAGE\verify_package.py --landed
# 期望：{"mode":"landed","total":12,"failed":0,"verdict":"PASS"}（10 文件 + pyi 版本 + 根 CHANGELOG = 12；不是 13）
```

然后按 `VALIDATION_COMMANDS.md` 跑 §1–§5。

## 6. 回滚（任一验证失败）

```powershell
# 6.1 删除 10 个新增文件（只删该目录，不删他人文件）
Remove-Item -LiteralPath public\schema\terminal\termination_request.schema.json,`
  public\schema\terminal\terminal_transaction.schema.json,`
  public\schema\terminal\terminal_event.schema.json,`
  public\schema\terminal\terminal_view.schema.json,`
  public\schema\terminal\session_state_view.schema.json,`
  public\schema\terminal\terminal_error.schema.json,`
  public\schema\terminal\terminal_error_codes.schema.json,`
  public\schema\terminal\terminal_error_codes.json,`
  public\schema\terminal\validate_contract.py,`
  public\schema\terminal\CHANGELOG.md -Force
Remove-Item -LiteralPath public\schema\terminal -Force   # 仅当目录已空

# 6.2 还原 pyi（**必须按 §1 的字节备份**；哈希不能还原内容）
Copy-Item test_reports\f701a\tx\geass_ready_20261116\pre_landing_bytes\U0_kernel_adapter.2.0.0.pyi public\interface_stub\U0_kernel_adapter.pyi -Force
(Get-FileHash -Algorithm SHA256 public\interface_stub\U0_kernel_adapter.pyi).Hash.ToLower()   # 须 == pre_snapshot.pyi.sha256

# 6.3 还原根 CHANGELOG（**按字节备份**）
Copy-Item test_reports\f701a\tx\geass_ready_20261116\pre_landing_bytes\CHANGELOG.root.md public\schema\CHANGELOG.md -Force
(Get-FileHash -Algorithm SHA256 public\schema\CHANGELOG.md).Hash.ToLower()                    # 须 == pre_snapshot.root_changelog.sha256

# 6.4 回滚后断言
Test-Path public\schema\terminal                                  # False
Select-String public\interface_stub\U0_kernel_adapter.pyi -Pattern '^# @version'   # 2.0.0
Select-String public\schema\CHANGELOG.md -Pattern '2026-11-16' | Measure-Object    # 0
```

> **F-4 更正（2026-11-16 修订轮）**：原 6.2/6.3 写「按 pre_snapshot 还原 / 按快照还原」——`snapshot.py` **只存哈希不存字节**，该路径**不可执行**。已改为按 §1 的 `Copy-Item` 字节备份还原。若字节备份缺失：只能走**降级路径**（删除末尾追加块 + 还原 `# @version` 行 + 撤销 CHANGELOG 条目），并逐行 diff 证明与 2.0.0 一致，且在报告中标注为降级。

## 7. 已知留痕（必须写进落盘报告）

| 项 | 说明 |
|---|---|
| `validate_contract.py` 哈希变化 | 由 G-5/R-4 修复引起：`95db8a9c…` → **`bc074033…`**；`-02` payload 未哈希引用该文件，故不改 payload；以 `MANIFEST.json` 为准 |
| pyi / 根 CHANGELOG 无整文件哈希 | 用"仅新增、无删除"diff 断言 + **§1 字节备份**还原（`snapshot.py` 的哈希不能还原内容） |
| 本地 payload 草稿 ≠ 提交字节 | 授权只认治理 `content_hash`；本地草稿仅说明材料 |
