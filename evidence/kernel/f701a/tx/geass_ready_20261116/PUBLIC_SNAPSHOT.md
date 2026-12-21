# public 落盘前快照清单（只读观测）

- 角色：V2 Geass 落盘就绪包叶（只读）；日期 2026-11-16（约 `09:00 +08:00`）
- 写面：仅 `test_reports/f701a/tx/geass_ready_20261116/**`；**public 零写入**

## 一、观测方法与受限声明

| 通道 | 结果 | 说明 |
|---|---|---|
| `bash` 访问 `public/**` | **DENY**（策略强制） | 规则命中 `bash public/**` / `**/public/**` / `D:/eureka_agent/public/**` → 本叶**不能用 shell 计算 public 文件 sha256/size** |
| `read` 工具读取 public 文件 | **允许（只读）** | 已读 `U0_kernel_adapter.pyi`（首尾 + 全文行数）、`public/schema/CHANGELOG.md`（首 30 行） |
| `grep` 工具扫描 public | **允许（只读）** | 用于「有/无」判定；`CHANGELOG.md` 扫描命中 37 行 `terminal`（**证明扫描确实发生**），其中无 `schema/terminal/`、无 `2026-11-16` |
| `Test-Path` / `Get-FileHash` on public | **DENY**（bash） | 同第一行 |

> **结论**：`public` 的**结构与文本状态可观测**；**字节级 sha256/size 观测受限**（`D-T2` 器械限制，不是产品缺陷）。落盘前**必须由 Geass** 采集哈希 + 字节备份（命令见 §三）。

## 二、当前状态（本次只读观测）

| 目标 | 状态 | 证据 |
|---|---|---|
| `public/schema/terminal/` | **不存在** | `read` 探针 → `File not found: D:\eureka_agent\public\schema\terminal` |
| `public/interface_stub/U0_kernel_adapter.pyi` | 存在；`# @version 2.0.0`（第 2 行）；**311 行**；末尾符号 = `spawn_subagent`（300–311）；**无** `request_termination` / `fetch_session_state` / `fetch_terminal` / `replay_session_events` / `TerminationError` / `TerminationCascade` / `SessionTerminalEvent` | `read` 首 15 行（含第 2 行 `@version`）+ 末 72 行（240–311，末符号 `spawn_subagent`）；`grep` 跨 `public/interface_stub/*.pyi` 全文件扫描新符号 = **0 命中**（同次扫描命中 7 个 pyi 的 `# @version` 行 → 扫描有效）；行数由 `read` 头部标注 `of 311` 确认 |
| `public/schema/CHANGELOG.md` | 存在（340 行）；首条 = `## 2026-11-13 —— f37 WP-01 anchor 族…`；**无** `schema/terminal/` 条目；**无** `2026-11-16` 条目 | `read` 首 30 行；`grep` 全文件扫描（37 命中含 `terminal` 字样均属既有族，如 `root_terminal_record` / `undo_intent` / `ide_panel.frames`） |
| `public/schema/terminal` 的父目录 `public/schema/` | 存在 | `read`/`grep` 可访问 |

### 2.1 字节级（**观测受限**）

| 文件 | sha256 | size | 备注 |
|---|---|---|---|
| `public/interface_stub/U0_kernel_adapter.pyi` | **观测受限** | 观测受限 | `snapshot.py` 声明「311 行」与本次观测一致；字节须 Geass 采 |
| `public/schema/CHANGELOG.md` | **观测受限** | 观测受限 | 行数 340（`read` 全文末行号）；字节须 Geass 采 |

> 历史旁证（**非本轮独立重算**，仅供对照）：`v2_landing_precheck_20261116/REPORT.md §二` 记录「pyi `@version 2.0.0`；311 行；sha256 观测受限」。本轮独立复核了 `@version` / 行数 / 无新符号三项，与之一致。

## 三、Geass 侧快照命令（落盘前必跑；写证据域，不写 public）

```powershell
# 3.1 结构化快照（哈希 / size / 行数 / terminal 目录存在性）
python test_reports\f701a\tx\V2_LANDING_PACKAGE\snapshot.py `
  --out test_reports\f701a\tx\geass_ready_20261116\pre_snapshot.json

# 3.2 字节备份（回滚必需；snapshot.py 不保存字节）
New-Item -ItemType Directory -Force -Path test_reports\f701a\tx\geass_ready_20261116\pre_landing_bytes | Out-Null
Copy-Item public\interface_stub\U0_kernel_adapter.pyi test_reports\f701a\tx\geass_ready_20261116\pre_landing_bytes\U0_kernel_adapter.2.0.0.pyi
Copy-Item public\schema\CHANGELOG.md             test_reports\f701a\tx\geass_ready_20261116\pre_landing_bytes\CHANGELOG.root.md

# 3.3 独立哈希（与 3.1 交叉核对）
Get-FileHash -Algorithm SHA256 public\interface_stub\U0_kernel_adapter.pyi
Get-FileHash -Algorithm SHA256 public\schema\CHANGELOG.md
```

期望（`pre_snapshot.json`）：
```json
{
  "public_schema_terminal_exists": false,
  "public_schema_terminal_files": [],
  "pyi": {"exists": true, "sha256": "<64hex>", "size": <int>, "lines": 311},
  "root_changelog": {"exists": true, "sha256": "<64hex>", "size": <int>, "lines": 340},
  "root_changelog_has_2026_11_16": false
}
```
（`lines` 为 `snapshot.py` 口径：`\n` 计数 + 末行无换行补偿；`340` 应成立。）

## 四、落盘后对照点（供 Geass 报告）

| 项 | 落盘前 | 落盘后期望 |
|---|---|---|
| `public/schema/terminal` | 不存在 | 存在，恰 10 文件 |
| pyi `@version` | `2.0.0` | `2.1.0`（仅一行） |
| pyi 行数 | 311 | > 311（追加后；具体值以落盘报告为准） |
| pyi 新增函数 | 无 | 4（`^async def` 锚定计数） |
| 根 CHANGELOG | 首条 2026-11-13；无 2026-11-16 | 首条 `## 2026-11-16`（新条目在最前） |

> 本文件不构成批准或落盘记录；不改变 `-02` 的 `awaiting_human` 状态。
