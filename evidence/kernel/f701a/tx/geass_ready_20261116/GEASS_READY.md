# GEASS 落盘就绪包（V2 / `-02`）

- 角色：**V2 Geass 落盘就绪包叶**（只读 + 证据域文档；向 **F701-a-PL** 汇报）
- 日期：2026-11-16（生成时刻 `2026-11-16T09:01:51+08:00`）
- 技能：`G0-zero-mask-meta-discipline-ritual`（leaf ref，每节点显式召回）+ `popper-sword-coding`（每节点显式召回；只读断言与哈希对账按「器械自检 / 红先证」口径）
- 写面：仅 `test_reports/f701a/tx/geass_ready_20261116/**`
- **本包不写 `public/**`、不调用 `governance_submit`、不拉起 Geass、不改草案/payload/`.anchors`/current-note/主锚、不起 dev。**
- 三值：**Geass 就绪包 = 就绪（待人类 / Geass）**；**V2 = `awaiting_human`**（未批准、未落盘）
- **修订轮 V2-R（2026-11-16，本文件内）**：按上一轮 `CONSISTENCY_RECHECK` 的 F-1…F-12 逐条处置——修文档/期望值（`GEASS_READY.md` / `VALIDATION_COMMANDS.md` / `LANDING_STEPS.md` / `append/PYI_APPENDIX.md`），**未改 public / 未改 payload / 未改草案 schema 与 payload 语义**。逐条处置表见 `FIX_REPORT_20261116.md` §一；复跑实测见 `verification_rerun_20261116/`。

> **读者**：本文件给 **Geass 执行者**与 **PL**。`§5` 是执行序列（**未执行**）；`§6` 是落盘后验证（可直接复制）；`§7` 是回滚。所有哈希均取自 `V2_LANDING_PACKAGE/MANIFEST.json` 并由本叶**独立重算**比对（mismatch=0）。

---

## ① 治理状态（只读查询，未提交）

| 字段 | 值 |
|---|---|
| `submission_id` | `f701a-v2-terminal-20261115-02` |
| `submission_type` | `contract` |
| `status` | **`awaiting_human`**（`governance_query` 两次读取一致，2026-11-16 09:0x +08:00） |
| `version` | `2` |
| `updated_at`（治理侧） | `2026-11-16T00:04:39.217938+08:00` |
| `content_hash` | `7546951777ca0a18d5c2992a5ced869f1673bdff34917a3897a563330e406c26` |
| `MANIFEST.json.content_hash` | `7546951777ca0a18d5c2992a5ced869f1673bdff34917a3897a563330e406c26` → **一致** |
| 同族前件 `-01` | `f701a-v2-terminal-20261115-01`，**亦 `awaiting_human`**，`content_hash=8692cd9738903cda61fd2530d19d3ae1663863b460c5f086c4bca21e6fde2dbd`，`updated_at=2026-11-15T17:51:21.443417+08:00` |

> **`-02` payload 的自述范围**（治理记录原文要点）：E-9 修正 **1/7 schema**（`terminal_event.causation_id` / `correlation_id` 放宽为 `["string","null"]`，保留 `minLength=1` 与 `required`；pyi 提案 `Required[Optional[str]]`），且 **「旧 -01 保持不动，本 -02 为替换候选」**。
> **⇒ 关键**：`-02` 自身只枚举 1 个 schema + pyi 提案；**10 新 + 2 append 的整体范围来自 `-01`**。落盘授权必须是「人类显式裁定 `-02` 替换 `-01`」+「`-02` 的 E-9 修正生效」。未获该裁决前不得落盘。

---

## ② 落盘目标逐文件（10 新 + 2 append）

根：`D:\eureka_agent`（相对路径均以此为基准）。**全部目标在 `public/**` —— 只能由 Geass 写。**

### 2.1 新增 10 文件（整文件落盘，目标目录当前不存在）

| # | 包内源（`V2_LANDING_PACKAGE/`） | 目标（相对） | 目标（绝对） | 版本 | bytes |
|---|---|---|---|---|---|
| 1 | `terminal/termination_request.schema.json` | `public/schema/terminal/termination_request.schema.json` | `D:\eureka_agent\public\schema\terminal\termination_request.schema.json` | 1.0.0 | 9439 |
| 2 | `terminal/terminal_transaction.schema.json` | `public/schema/terminal/terminal_transaction.schema.json` | `D:\eureka_agent\public\schema\terminal\terminal_transaction.schema.json` | 1.0.0 | 16773 |
| 3 | `terminal/terminal_event.schema.json` | `public/schema/terminal/terminal_event.schema.json` | `D:\eureka_agent\public\schema\terminal\terminal_event.schema.json` | 1.0.0 | 7008 |
| 4 | `terminal/terminal_view.schema.json` | `public/schema/terminal/terminal_view.schema.json` | `D:\eureka_agent\public\schema\terminal\terminal_view.schema.json` | 1.0.0 | 17341 |
| 5 | `terminal/session_state_view.schema.json` | `public/schema/terminal/session_state_view.schema.json` | `D:\eureka_agent\public\schema\terminal\session_state_view.schema.json` | 1.0.0 | 8874 |
| 6 | `terminal/terminal_error.schema.json` | `public/schema/terminal/terminal_error.schema.json` | `D:\eureka_agent\public\schema\terminal\terminal_error.schema.json` | 1.0.0 | 6469 |
| 7 | `terminal/terminal_error_codes.schema.json` | `public/schema/terminal/terminal_error_codes.schema.json` | `D:\eureka_agent\public\schema\terminal\terminal_error_codes.schema.json` | 1.0.0 | 1869 |
| 8 | `terminal/terminal_error_codes.json` | `public/schema/terminal/terminal_error_codes.json` | `D:\eureka_agent\public\schema\terminal\terminal_error_codes.json` | 1.0.0 | 4535 |
| 9 | `terminal/validate_contract.py` | `public/schema/terminal/validate_contract.py` | `D:\eureka_agent\public\schema\terminal\validate_contract.py` | 1.0.0 | 11163 |
| 10 | `terminal/CHANGELOG.md` | `public/schema/terminal/CHANGELOG.md` | `D:\eureka_agent\public\schema\terminal\CHANGELOG.md` | 1.0.0 | 3232 |

> 第 8 项源文件在草案侧名为 `contract/error_codes.json`，**落盘时改名为 `terminal_error_codes.json`**（MANIFEST 已按目标名登记；包内无旧名残留）。

### 2.2 追加 2 处（**不是整文件替换**）

| # | 目标 | 动作 | 版本 |
|---|---|---|---|
| A1 | `public/interface_stub/U0_kernel_adapter.pyi`（绝对：`D:\eureka_agent\public\interface_stub\U0_kernel_adapter.pyi`） | 头部 `# @version 2.0.0` → `2.1.0` + 头部变更注释块；**文件末尾追加**新类型与 4 个函数；`interrupt_session` **仅 docstring 补一句**（签名不变） | 2.0.0 → **2.1.0（MINOR）** |
| A2 | `public/schema/CHANGELOG.md`（绝对：`D:\eureka_agent\public\schema\CHANGELOG.md`） | 在**文件头部区块之后、首个 `## ` 条目之前**插入 `root_changelog_entry.md` 的 markdown 代码块内容（倒序惯例） | — |

> A1/A2 **无整文件哈希可比**（组装件 / 追加文本）；改为「字节快照 + 仅新增无删除 diff」断言，见 §4、§7。

---

## ③ 每文件 sha256（MANIFEST 登记值 + 本叶独立重算）

重算方式：`selfcheck_hash.py` 直接读取包内字节重算，两跑一致（`selfcheck_summary.json`：`two_run_identical=true`，`mismatch_run1=0`，`mismatch_run2=0`）。

| 目标文件 | sha256（MANIFEST ≡ 重算） | bytes |
|---|---|---|
| `termination_request.schema.json` | `7be21955ba66992a4f39c948af2f9722fb58c36cdd00b79a118d10c3e63a5cc5` | 9439 |
| `terminal_transaction.schema.json` | `e2f726d6bbe838d04503f33e765042acee7362a131c1e3e91f421e433b45a263` | 16773 |
| `terminal_event.schema.json` | `7e7ba99a3779b40d84f9ad591ce93937203e1b6b4dadcbea48dcd1809b71429a` | 7008 |
| `terminal_view.schema.json` | `973ff000ad7d190c10f815add82712e20de5358f7c5e7ecddd66ab597c1d6311` | 17341 |
| `session_state_view.schema.json` | `95c124165253a6557bf3bb777a4800a92c562d4fb3df79964321e3e40f0037c6` | 8874 |
| `terminal_error.schema.json` | `fbe5d15989b0266e809e639ef4603096b89add6c075ab756a3c4741b9328c3ce` | 6469 |
| `terminal_error_codes.schema.json` | `6027334616c034c95c10af8e7f7a1a524467d187598002bb2cbbfc815cbe27d5` | 1869 |
| `terminal_error_codes.json` | `07fc639b9c2751900c9dac6c2ff19e6c613b6b2340f205b31f03e0bc883f8f81` | 4535 |
| `validate_contract.py` | `bc074033a320a065bd6795a22331a938fc93e5d98d1c143c5310728141ae30a9` | 11163 |
| `CHANGELOG.md`（族内） | `6bd732872f72752803db7406f2dfda1fbf27b283768c752c2ac6b1caf33f757f` | 3232 |

**结论：mismatch = 0（10/10 逐项 sha256 + size 一致）；包内文件与各自 `source_draft` 亦逐字节一致（drift = 0）。**

> **必须留痕的哈希变化**：`validate_contract.py` 由 G-5/R-4 修复而变：`95db8a9c5726ea793e328c4da3dbafdadff317a08b70cba8c067b30a34ebf331`（9072 B，旧）→ **`bc074033a320a065bd6795a22331a938fc93e5d98d1c143c5310728141ae30a9`**（11163 B，现）。`-02` payload 未哈希引用该文件，故**不改 payload**；以 `MANIFEST.json` 为准。

---

## ④ 执行前置（全满足才可落盘；任一不满足 = `BLOCKED`，不得注入）

| # | 前置 | 现状（2026-11-16 09:0x） | 谁解 |
|---|---|---|---|
| P1 | **人类显式裁定 `-01 → -02` 关系**（替换 or 叠加） | ❌ 两者均 `awaiting_human`；`-02` payload 仅写「替换候选」 | **人类 / 主线程** |
| P2 | **人类批准 `-02`**（治理状态转批准） | ❌ `awaiting_human` | **人类** |
| P3 | 授权引用可核 | ✅ `submission_id` + `content_hash 75469517…06c26`；与 MANIFEST 一致 | — |
| P4 | 治理可达（contract 提交 / Geass 派发链路） | ✅ 本轮只读查询成功（未提交）；⚠ 历史先例：2026-11-13 治理不可达时曾由人类显式授权**直拉 Geass**（单批，不泛化）。若本轮不可达，**必须复请示**，禁止静默改造通道 | 主线程 |
| P5 | **public 落盘前快照（哈希 + 字节备份）** | ⚠ **未做**。`snapshot.py` 只记 sha256/size/lines，**不保存字节**；回滚需要字节备份 | **Geass**（§5 步骤 0） |
| P6 | 目标目录不存在 / 无他人文件 | ✅ `public/schema/terminal` 不存在（read 探针 `File not found`） | Geass 复验 |
| P7 | pyi 现状 = 2.0.0 / 311 行 / 无新符号撞名 | ✅ `# @version 2.0.0`（第 2 行）、311 行、无 `request_termination`/`TerminationError` 等 | Geass 复验 |
| P8 | 根 CHANGELOG 无 `2026-11-16` / 无 `schema/terminal/` 条目 | ✅ 首条为 `## 2026-11-13`；扫描 37 处 `terminal` 命中但**无**目标两条 | Geass 复验 |
| P9 | 包自检 | ✅ `verify_package.py`（默认）两跑 `total=14, failed=0, PASS`；`G-5` 复跑 `total=25, failed=0, PASS` | Geass 复验 |

> **P1/P2 是本包唯一硬阻塞**：治理侧 `awaiting_human` 未转批准，**任何落盘都是越权**。

---

## ⑤ 执行步骤（Geass 命令 / 操作序列 —— **本叶未执行**）

> 工作目录 = `D:\eureka_agent`。所有写操作只碰 `public/**`（Geass 独占写权）；证据/备份落 `test_reports/f701a/tx/geass_ready_20261116/**`。

### 步骤 0：落盘前快照 + **字节备份**（必须）

```powershell
python test_reports\f701a\tx\V2_LANDING_PACKAGE\snapshot.py --out test_reports\f701a\tx\geass_ready_20261116\pre_snapshot.json

New-Item -ItemType Directory -Force -Path test_reports\f701a\tx\geass_ready_20261116\pre_landing_bytes | Out-Null
Copy-Item public\interface_stub\U0_kernel_adapter.pyi test_reports\f701a\tx\geass_ready_20261116\pre_landing_bytes\U0_kernel_adapter.2.0.0.pyi
Copy-Item public\schema\CHANGELOG.md             test_reports\f701a\tx\geass_ready_20261116\pre_landing_bytes\CHANGELOG.root.md
Get-FileHash -Algorithm SHA256 public\interface_stub\U0_kernel_adapter.pyi
Get-FileHash -Algorithm SHA256 public\schema\CHANGELOG.md
```

记录：两文件的 sha256 / size / 行数写进落盘报告；`pre_snapshot.json` 与字节备份**同批保存**（`snapshot.py` 不含字节，不得单独承担回滚）。

### 步骤 1：预检（只读）

```powershell
Test-Path public\schema\terminal                                   # 期望 False
Select-String -Path public\interface_stub\U0_kernel_adapter.pyi -Pattern '^# @version'   # 期望 2.0.0（1 行）
(Get-Content public\interface_stub\U0_kernel_adapter.pyi).Count    # 期望 311
Select-String -Path public\schema\CHANGELOG.md -Pattern '2026-11-16|schema/terminal/' | Measure-Object   # 期望 Count=0
python test_reports\f701a\tx\V2_LANDING_PACKAGE\verify_package.py   # 期望 total=14 failed=0 PASS
```

### 步骤 2：落 10 个新文件

```powershell
New-Item -ItemType Directory -Path public\schema\terminal | Out-Null
Copy-Item test_reports\f701a\tx\V2_LANDING_PACKAGE\terminal\* public\schema\terminal\ -Force
# 逐文件哈希断言（落盘后立刻）
$pairs = @(
  @("public\schema\terminal\termination_request.schema.json",  "7be21955ba66992a4f39c948af2f9722fb58c36cdd00b79a118d10c3e63a5cc5"),
  @("public\schema\terminal\terminal_transaction.schema.json", "e2f726d6bbe838d04503f33e765042acee7362a131c1e3e91f421e433b45a263"),
  @("public\schema\terminal\terminal_event.schema.json",       "7e7ba99a3779b40d84f9ad591ce93937203e1b6b4dadcbea48dcd1809b71429a"),
  @("public\schema\terminal\terminal_view.schema.json",        "973ff000ad7d190c10f815add82712e20de5358f7c5e7ecddd66ab597c1d6311"),
  @("public\schema\terminal\session_state_view.schema.json",   "95c124165253a6557bf3bb777a4800a92c562d4fb3df79964321e3e40f0037c6"),
  @("public\schema\terminal\terminal_error.schema.json",       "fbe5d15989b0266e809e639ef4603096b89add6c075ab756a3c4741b9328c3ce"),
  @("public\schema\terminal\terminal_error_codes.schema.json", "6027334616c034c95c10af8e7f7a1a524467d187598002bb2cbbfc815cbe27d5"),
  @("public\schema\terminal\terminal_error_codes.json",        "07fc639b9c2751900c9dac6c2ff19e6c613b6b2340f205b31f03e0bc883f8f81"),
  @("public\schema\terminal\validate_contract.py",             "bc074033a320a065bd6795a22331a938fc93e5d98d1c143c5310728141ae30a9"),
  @("public\schema\terminal\CHANGELOG.md",                     "6bd732872f72752803db7406f2dfda1fbf27b283768c752c2ac6b1caf33f757f")
)
foreach ($p in $pairs) {
  $h = (Get-FileHash -Algorithm SHA256 -LiteralPath $p[0]).Hash.ToLower()
  if ($h -eq $p[1]) { "MATCH $($p[0])" } else { "MISMATCH $($p[0]) $h" }
}
```

### 步骤 3：追加 pyi（**组装顺序见下表；禁止改写既有符号**）

1. 第 2 行 `# @version 2.0.0` → `# @version 2.1.0`（**仅此一次**）。
2. 头部注释末尾追加 `append/PYI_APPENDIX.md §三` 的 3 行变更注释块。
3. 文件末尾按下列**组装表**追加（**`§五` 覆盖 `§一/§二`**）：

| 顺序 | 内容 | 来源 |
|---|---|---|
| 3.1 | `TerminationScope` / `TerminationCascade` / `TerminationRequest` / `TerminalRef` / `TerminationResult` / `SessionStateView` / `SessionTerminalEvent` / `TerminationError` | `contract/pyi_diff_proposal.md` **§一** |
| 3.2 | `ScopeTarget` / `ScopeSummary` / `CascadeSummary` / `TerminalView` | **§五**（§一/§二 未定义；缺此四类会致引用未定义） |
| 3.3 | `request_termination` / `fetch_session_state` / `replay_session_events`（函数体 + docstring） | **§二** |
| 3.4 | `fetch_terminal` 签名 = `async def fetch_terminal(session_id: str) -> Optional[TerminalView]` | **§五**（**覆盖 §二 的 `Optional[dict]`**） |
| 3.5 | `TerminationCascade.on_missing: Literal["fail_closed"]`（无 `best_effort`） | **§五**（覆盖 §一） |
| 3.6 | `SessionTerminalEvent.causation_id` / `correlation_id: Required[Optional[str]]` | **§一 + E-9** |
| 3.7 | `interrupt_session` docstring 补一句「仅受理回执语义，不等价于终止」 | **§三**（签名不变；`LANDING_STEPS §3` 原漏列，**V2-R 已补入 3.7**） |

> ⚠ `PYI_APPENDIX.md §一` 原称「差异仅两处」，与 `§五` 实测差三处（另含 `fetch_terminal` 返回类型 + 四个 §五 独有类型）。**V2-R 已把 §一 更正为「三处 + 四类型」**；`LANDING_STEPS §3` 亦已补入组装表。**以本表为准**；差异登记为 `CONSISTENCY_RECHECK.md` 的 `F-11`。

### 步骤 4：追加根 CHANGELOG

将 `root_changelog_entry.md` 的 ```` ```markdown ```` 代码块内容插入 `public/schema/CHANGELOG.md` **头部区块之后、首个 `## ` 条目之前**（**不得插到文件标题之上**；否则破坏文档头）。

### 步骤 5：后快照 + 落盘校验

```powershell
python test_reports\f701a\tx\V2_LANDING_PACKAGE\snapshot.py --out test_reports\f701a\tx\geass_ready_20261116\post_snapshot.json
python test_reports\f701a\tx\V2_LANDING_PACKAGE\verify_package.py --landed --out test_reports\f701a\tx\geass_ready_20261116\landed_verify.json
# 期望：{"mode":"landed","total":12,"failed":0,"verdict":"PASS"}   ← VALIDATION_COMMANDS §2 原写 13 为笔误，V2-R 已改为 12（F-1）
```

### 步骤 6：跑 §6 验证序列（见下），全绿后写落盘报告

落盘报告须含：`pre_snapshot` / `post_snapshot`、10 文件哈希、pyi diff（仅新增 + 头部一行 + `interrupt_session` docstring 行）、根 CHANGELOG 新增条目、`validate_contract.py` 哈希变化留痕、回滚备份路径。

---

## ⑥ 落盘后验证命令（可直接复制；期望输出）

### V1 契约套件（通道 A，F40 唯一入口；离线）

```powershell
python test_reports\_harness\test_entry_adapter.py `
  --script test_reports\f701a\tx\contract\tests\tx1_contract_redgreen.py `
  --script-arg --out --script-arg test_reports\f701a\tx\contract\evidence\TX1-E9-FINAL\TX1-E9-FINAL `
  --case-id TX1-E9-FINAL --evidence-dir test_reports\f701a\tx\contract\evidence\TX1-E9-FINAL `
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
```

期望（**本叶已用同参数、仅改输出目录实测通过**，evidence = `runs/TX1-E9-FINAL/`；V2-R 复跑 = `runs/TX1-E9-FINAL-R2/`，`run_id=20261116T012502Z_23432`）：
`status=PASS`；`red_green.json` = `red 17/17` + `green 22/22`；`assertions.json.instrument_self_check` SC-1/2/3 全 `true`，SC-3 detail `{"schemas":7,"examples":11,"invalid":33,"c1":3,"v2":4,"oracle_pairs":25}`。

### V2 落盘哈希一致性

```powershell
python test_reports\f701a\tx\V2_LANDING_PACKAGE\verify_package.py --landed `
  --out test_reports\f701a\tx\geass_ready_20261116\landed_verify.json
```

期望：`{"mode":"landed","total":12,"failed":0,"verdict":"PASS"}`（10 文件哈希 + pyi 版本 + 根 CHANGELOG = 12 行；**不是 13**）。

### V3 规范性校验器（落盘后，扁平布局）

```powershell
# 3.1 null 合法
python public\schema\terminal\validate_contract.py --kind event `
  --file test_reports\f701a\tx\contract\examples\terminal_event_null_causation.json
# 期望：{"ok": true, "errors": [], "schema_dir": "...\\public\\schema\\terminal"}; exit 0

# 3.2 空串必须拒
python public\schema\terminal\validate_contract.py --kind event `
  --file test_reports\f701a\tx\contract\fixtures\invalid\event_empty_causation.json
# 期望：ok=false；errors = ["causation_id: '' should be non-empty"]; exit 1
#   ⚠ 文档 §3.2 原写「errors 含 causation_id 的 minLength」——实际消息文本不含 "minLength"（F-2）；以本行为准。

# 3.3 显式 --schema-dir
python public\schema\terminal\validate_contract.py --kind event `
  --file test_reports\f701a\tx\contract\examples\parent_terminal_event.json --schema-dir public\schema\terminal
# 期望：ok=true; exit 0

# 3.4 环境变量
$env:EUREKA_TERMINAL_SCHEMA_DIR = "public\schema\terminal"
python public\schema\terminal\validate_contract.py --kind event `
  --file test_reports\f701a\tx\contract\examples\parent_terminal_event.json
# 期望：ok=true; exit 0（注意：该 env 会留在当前 PowerShell 会话；末尾请 Remove-Item Env:\EUREKA_TERMINAL_SCHEMA_DIR）
```

### V4 schema meta 7/7

```powershell
python -c "import glob,json,jsonschema;[jsonschema.Draft7Validator.check_schema(json.load(open(p,encoding='utf-8'))) for p in glob.glob(r'public/schema/terminal/*.schema.json')];print('meta ok: 7/7')"
# 期望：meta ok: 7/7
```

### V5 pyi 追加断言

```powershell
Select-String -Path public\interface_stub\U0_kernel_adapter.pyi -Pattern '^# @version'
# 期望：# @version 2.1.0（仅一行）
Select-String -Path public\interface_stub\U0_kernel_adapter.pyi -Pattern '^async def (request_termination|fetch_session_state|fetch_terminal|replay_session_events)\(' | Measure-Object
# 期望：Count = 4（用 ^async def 锚定；文档原用裸 'def (...)'，若 docstring 提及函数名可能多计，F-9）
Select-String -Path public\interface_stub\U0_kernel_adapter.pyi -Pattern 'class (ScopeTarget|ScopeSummary|CascadeSummary|TerminalView)\b' | Measure-Object
# 期望：Count = 4（§五 独有类型，F-11 专项）
python -c "import difflib,pathlib;a=pathlib.Path(r'test_reports/f701a/tx/geass_ready_20261116/pre_landing_bytes/U0_kernel_adapter.2.0.0.pyi').read_text(encoding='utf-8').splitlines();b=pathlib.Path(r'public/interface_stub/U0_kernel_adapter.pyi').read_text(encoding='utf-8').splitlines();d=[l for l in difflib.unified_diff(a,b,lineterm='') if l.startswith('-') and not l.startswith('---')];print('removed_lines',len(d));print('\n'.join(d[:20]))"
# 期望：removed_lines = 2 且逐行为：
#   '# @version 2.0.0'
#   interrupt_session 的旧 docstring 行（§三 补句 = 替换该行）
# 若 Geass 以「新增一行」而非替换方式补 docstring，则 removed_lines = 1（仅 @version 行）；
# 两种都合法，但必须在落盘报告中列出被删行原文（禁止整段重写）。
```

### V6 G-5 门（本包自有检查器）

```powershell
python test_reports\f701a\tx\V2_LANDING_PACKAGE\v2_landing_check.py
# 期望：{"verdict":"PASS","total":25,"failed":0,"contract_baseline":{"total":25,"failed":0,"verdict":"PASS"}}
```

> 建议顺序：V6 → V1 → V2 → V3 → V4 → V5 → 写落盘报告。

---

## ⑦ 回滚（任一验证失败；只碰本批文件）

```powershell
# 7.1 删除 10 个新增文件（逐文件列名；禁止整目录树杀 / 禁止删他人文件）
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
if (-not (Get-ChildItem -LiteralPath public\schema\terminal -Force)) { Remove-Item -LiteralPath public\schema\terminal -Force }

# 7.2 还原 pyi（**按步骤 0 的字节备份**，不是只按 sha256）
Copy-Item test_reports\f701a\tx\geass_ready_20261116\pre_landing_bytes\U0_kernel_adapter.2.0.0.pyi public\interface_stub\U0_kernel_adapter.pyi -Force
(Get-FileHash -Algorithm SHA256 public\interface_stub\U0_kernel_adapter.pyi).Hash.ToLower()  # 须 == pre_snapshot.pyi.sha256

# 7.3 还原根 CHANGELOG（按字节备份）
Copy-Item test_reports\f701a\tx\geass_ready_20261116\pre_landing_bytes\CHANGELOG.root.md public\schema\CHANGELOG.md -Force
(Get-FileHash -Algorithm SHA256 public\schema\CHANGELOG.md).Hash.ToLower()                  # 须 == pre_snapshot.root_changelog.sha256

# 7.4 回滚后断言
Test-Path public\schema\terminal                                                          # False
(Select-String -Path public\interface_stub\U0_kernel_adapter.pyi -Pattern '^# @version').Line  # # @version 2.0.0
(Select-String -Path public\schema\CHANGELOG.md -Pattern '2026-11-16|schema/terminal/' | Measure-Object).Count  # 0
```

> **未完成 7.1–7.3 前不得宣称「已回滚」**。若字节备份缺失，只能按「删除末尾追加块 + 还原 `# @version` 行 + 撤销 CHANGELOG 条目」逆向操作，并逐行 diff 证明与 2.0.0 一致——**该路径为降级路径，须在报告中标注**。

---

## ⑧ 禁止项（违反任一即事故）

1. **禁止 TX 侧直写 `public/**`**——`public/` 唯一写者是 Geass；本包只读。
2. **禁止在人类未裁定/未批准前落盘**（`-02` 仍 `awaiting_human`）。
3. **禁止把本地 `V2_SUBMIT_PAYLOAD_DRAFT_02.json` 当提交字节**——授权只认治理 `content_hash`。
4. **禁止修改 `-01` payload / 哈希**，也禁止「不裁关系就双落盘」。
5. **禁止假称已执行**：未落盘不得写「已冻结 / 已落盘 / 已修正生效」；Geass 未拉起不得引用 Geass 产物。
6. **禁止整目录 / 按名批量删除**；回滚只删 §7.1 列名文件。
7. **禁止改写 pyi 既有符号**（除 `interrupt_session` docstring 一句 + 头部 `@version` 行）。
8. **禁止用 `snapshot.py` 的哈希代替字节备份**做回滚。
9. **禁止把 `verify_package.py --landed` 的 `total` 期望写成 13**（实际 12）。
10. 本叶**未**调用 `governance_submit`、**未**拉起 Geass、**未**起 dev。

---

## 附：本包证据清单（同目录）

| 文件 | 内容 |
|---|---|
| `GEASS_READY.md` | 本文件（①–⑧） |
| `PUBLIC_SNAPSHOT.md` | public 现状快照清单 + 观测受限说明 + Geass 侧快照命令 |
| `CONSISTENCY_RECHECK.md` | MANIFEST↔包内文件 / 草案↔包 / S0601↔`-02` payload / VALIDATION_COMMANDS 逐条 + 发现 F-1…F-12 |
| `GOVERNANCE_STATUS.json` | 治理只读查询记录（`-02` ×2、`-01` ×1），**无提交** |
| `selfcheck_hash.py` | 哈希独立重算器械（两跑） |
| `hash_recheck_run1.json` / `hash_recheck_run2.json` | 两跑逐文件结果（**逐字节同值**） |
| `selfcheck_summary.json` | 器械自检汇总（`two_run_identical=true`, mismatch 0） |
| `runs/TX1-E9-FINAL/**` | V1 实测证据（适配器 9 件套 + `red_green.json` / `assertions.json`） |
| `FIX_REPORT_20261116.md` | **V2-R 修订轮**：F-1…F-12 逐条处置（已修 / 不适用 / 观测受限）+ 证据指针 |
| `verification_rerun_20261116/regex_selftest.py` + `.out.txt` | F-9 判据器械自检 + 红先证（GREEN=4 / RED: 新 3 vs 旧 4；真实 pyi 落盘前 0） |
| `verification_rerun_20261116/rerun_commands.out.txt` | V1–V6 复跑实测原文（含 `--landed total=12`、§3.2 实际消息、7/7 meta、25/25、哈希两跑） |
| `runs/TX1-E9-FINAL-R2/**` | V2-R 复跑 V1（同参数、独立证据目录；`status=PASS`） |
