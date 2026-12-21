# s0601 / Geass 落盘材料（TX 契约族 1.0.0 + pyi 2.1.0 · **-02 / E-9**）

> **submission_id**：`f701a-v2-terminal-20261115-02`（`awaiting_human`，`content_hash 7546951777ca0a18d5c2992a5ced869f1673bdff34917a3897a563330e406c26`）
> **前序**：`f701a-v2-terminal-20261115-01`（`awaiting_human`，`8692cd97…2dbd`）——**未改动、未重提**；本材料以 `-02` 为准。
> **性质**：Geass **落盘材料**（不是已提交/已冻结记录）。`public/` **零写入**；契约**未冻结**。
> **G-5 修复**：本版已修 R-4（`validate_contract` 扁平布局）、S0601 陈旧、族 CHANGELOG 缺失、pyi `best_effort` 冲突；见 `V2_LANDING_PACKAGE/`。

## 一、落盘文件清单（**10 + 2**）

### A. `public/schema/terminal/` 新增 10 个

| # | 目标路径 | 源（草案） | 版本 | 说明 |
|---|---|---|---|---|
| 1 | `terminal/termination_request.schema.json` | `contract/schema/termination_request.schema.json` | 1.0.0 | D1/D2/D3 落点 |
| 2 | `terminal/terminal_transaction.schema.json` | `contract/schema/terminal_transaction.schema.json` | 1.0.0 | 五态 + D5 |
| 3 | `terminal/terminal_event.schema.json` | `contract/schema/terminal_event.schema.json` | 1.0.0 | 真相；**E-9** 两字段可空 |
| 4 | `terminal/terminal_view.schema.json` | `contract/schema/terminal_view.schema.json` | 1.0.0 | D6 `targets[]` |
| 5 | `terminal/session_state_view.schema.json` | `contract/schema/session_state_view.schema.json` | 1.0.0 | `$ref` → terminal-view |
| 6 | `terminal/terminal_error.schema.json` | `contract/schema/terminal_error.schema.json` | 1.0.0 | D7（20 码） |
| 7 | `terminal/terminal_error_codes.schema.json` | `contract/schema/terminal_error_codes.schema.json` | 1.0.0 | 目录 schema |
| 8 | `terminal/terminal_error_codes.json` | `contract/error_codes.json`（**改名**） | 1.0.0 | 目录数据（20 条） |
| 9 | `terminal/validate_contract.py` | `contract/validate_contract.py`（**G-5 已修**） | 1.0.0 | 规范性校验器；扁平布局可用 |
| 10 | `terminal/CHANGELOG.md` | `V2_LANDING_PACKAGE/terminal/CHANGELOG.md` | 1.0.0 | 族内记录（G-5 补齐） |

### B. 追加 2 处

| # | 目标路径 | 动作 | 来源 / 版本 |
|---|---|---|---|
| 11 | `public/interface_stub/U0_kernel_adapter.pyi` | **追加**（既有符号零改） | `contract/pyi_diff_proposal.md` §一 + §二 + §五（**§五 覆盖 §一** 的 `on_missing`）；2.0.0 → **2.1.0 MINOR** |
| 12 | `public/schema/CHANGELOG.md` | **追加一条** | `V2_LANDING_PACKAGE/root_changelog_entry.md`（2026-11-16 条目） |

> **E-9 说明**：`terminal_event.causation_id` / `correlation_id` 类型 `["string","null"]`，**required 保留**，`minLength:1` 仅约束字符串（null 合法、空串仍拒）。已在 [3] 与 pyi（`Required[Optional[str]]`）同步。

## 二、零改动确认

- `public/schema/subagent/**`（f39 2.0.0）、`ide_panel/**`、`blackbox/**`、`anchor/**`、`undo/**`、`capability/**`、`config_template/**`：**逐字节不变**（复核叶 H / 落盘前校验均证）。
- 其余 `interface_stub/*.pyi` 不变；pyi 改动仅**追加**。

## 三、影响面（必须同步）

| 下游 | 需要做什么 | 门 |
|---|---|---|
| **U0 适配层** | 实现 4 函数 + `TerminationError`；`fetch_session_state` 为唯一确认源 | TX-CP1 |
| **BP（桥）** | 单一映射表；**必须调 `validate_contract.validate_payload`**；E-9：null 因果**透传**（不得转 `""`）；C-1：`idle_confirm` 不作 native confirmed | BP-CP1 / V3 |
| **IS（UI）** | 仅消费 BP 投影的最小 `TerminalView`；仅 `confirmed=true` 显示已终止 | BP-CP1 |
| **INT** | 三方对账；C-4′（`R_run` 缺失 ⇒ 漏停 `UNDECIDABLE`） | FC5 |
| **f39 终止记录** | native 路径 `confirmedAt := 核 confirmed_at`；`idle_confirm` 禁用 | V3 |

## 四、回滚（**精确 10 + 2**）

1. 删除 `public/schema/terminal/` **10** 个新增文件（7 schema + `terminal_error_codes.json` + `validate_contract.py` + `CHANGELOG.md`）；
2. 还原 `public/interface_stub/U0_kernel_adapter.pyi` 至 **2.0.0**（按 Geass `pre_snapshot.json` 的 sha256/bytes 逐字节还原；`# @version` 回 2.0.0）；
3. 撤销 `public/schema/CHANGELOG.md` 的 2026-11-16 条目（`pre_snapshot.json` 有原文件哈希）；
4. 既有契约**无需还原**（未改）。

> 回滚必须能机械执行：`V2_LANDING_PACKAGE/LANDING_STEPS.md §回滚` 给出逐命令；`MANIFEST.json` 给出逐文件 sha256。

## 五、验证（落盘后必须复跑）

| 项 | 命令 / 断言 | 期望 |
|---|---|---|
| 契约套件 | `VALIDATION_COMMANDS.md §1`（F40） | exit 0；**RED 17/17 + GREEN 22/22** |
| 哈希一致性 | `VALIDATION_COMMANDS.md §2` | 10 行 `MATCH`（与 `MANIFEST.json` 一致） |
| 校验器（扁平） | `VALIDATION_COMMANDS.md §3` | null 合法 / 空串拒 / `schema_dir` = `public/schema/terminal` |
| schema meta | `VALIDATION_COMMANDS.md §4` | `meta ok: 7/7` |
| pyi | `VALIDATION_COMMANDS.md §5` | 头 `# @version 2.1.0`；diff 仅新增 |
| 落账门 | `python test_reports/f701a/tx/V2_LANDING_PACKAGE/v2_landing_check.py` | **G-5 PASS（0 failed）** |

## 六、与 `-01` 的关系

- `-01` 未改动、未重提；`-02` 是 E-9 修正的提交。
- 落盘以 `-02` 的 `content_hash` 为授权标识；若治理层要求"替换/叠加"需人类显式裁决（`V2_CORRECTION_PACKAGE.md §十`）。
- **本地 payload 草稿不是提交内容字节副本**（落盘前校验 §一 已证 6 字段差异）；授权只认治理层 `content_hash`。

## 七、指针

- 落盘包（逐文件 + 清单 + 步骤）：`test_reports/f701a/tx/V2_LANDING_PACKAGE/`
- 草案与证据：`test_reports/f701a/tx/contract/**`
- 落盘前校验：`test_reports/f701a/tx/v2_landing_precheck_20261116/REPORT.md`
- 族 CHANGELOG 草案：`V2_LANDING_PACKAGE/terminal/CHANGELOG.md`
- 根 CHANGELOG 条目：`V2_LANDING_PACKAGE/root_changelog_entry.md`
