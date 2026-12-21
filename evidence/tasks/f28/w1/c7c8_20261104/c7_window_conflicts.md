# C7 窗口冲突登记（public/ 自 2026-11-01 起 mtime 变动）

> 采集时间：2026-11-04（本叶静态采集，`compute_c7.py`）
> 口径：`public/**`，排除 `__pycache__`；`mtime >= 2026-11-01 00:00:00`。
> 重要：**mtime 变动 ≠ 内容在快照后变动**。下表全部 11 个文件的 `sha256` 与 2026-11-03 快照**逐字节一致**（`changed_vs_snapshot=false`），说明这些是 **11-03 快照之前**发生的窗口内改动，而非快照之后的新改动。

## 一、变动清单（11 文件）

| # | 路径 | mtime | 相对 11-03 快照是否变化 | 车道归属（按 mtime 簇 + clean2 README §五，非 owner ack） |
|---|---|---|---|---|
| 1 | `public/config_template/governance_mode_preset.presets.json` | 2026-11-01 17:38:30 | 否 | f26（mode preset / 档位配置） |
| 2 | `public/config_template/governance_mode_preset.schema.json` | 2026-11-01 17:37:50 | 否 | f26 |
| 3 | `public/interface_stub/U7_mode_configurator.pyi` | 2026-11-01 17:38:11 | 否 | f26（U7 档位配置器） |
| 4 | `public/schema/CHANGELOG.md` | 2026-11-03 10:38:20 | 否 | f25/f37（契约变更登记汇总） |
| 5 | `public/schema/anchor/anchor.schema.json` | 2026-11-03 07:56:49 | 否 | f25/f37（锚点 schema） |
| 6 | `public/schema/anchor/anchor_adapter.interface.json` | 2026-11-03 07:56:49 | 否 | f25/f37 |
| 7 | `public/schema/anchor/anchor_evidence.schema.json` | 2026-11-03 07:56:49 | 否 | f25/f37 |
| 8 | `public/schema/anchor/anchor_scope.schema.json` | 2026-11-03 07:56:49 | 否 | f25/f37 |
| 9 | `public/schema/anchor/inconsistency.schema.json` | 2026-11-03 07:56:49 | 否 | f25/f37 |
| 10 | `public/schema/anchor/signal.schema.json` | 2026-11-03 07:56:49 | 否 | f25/f37 |
| 11 | `public/schema/governance_event_log/governance_event_log.schema.json` | 2026-11-03 08:00:10 | 否 | f25/f37（事件日志 schema） |

## 二、归因强度声明

- 上述「车道归属」是**推断**（mtime 时间簇 + clean2 README §五 既有登记 + 文件语义），**没有取得他车道 owner 的显式 ack**。
- 本叶**不写 `public/`**，无法从 f28 侧证明这些改动由谁授权；只能证明：
  1. f28 写面从未包含 `public/`（AGENTS §4.2.1 H 组 + 本批边界）；
  2. 当前 `public/` 46 文件聚合与 11-03 快照完全一致；
  3. **不存在 pre-f28 基线**，因此**不能断言「窗口内零未授权改动」**。

## 三、与 C7 结论的关系

- 窗口冲突本身**不改变** C7 三值：仍是 **`当前不可判定（public 半项）`**。
- 该清单的作用是**如实登记风险面**：public 在 f28 窗口内确有他车道写入痕迹；在无 pre-f28 基线的前提下，无法把「当前快照 = f28 未改动」升格为「f28 未授权改动为零」。
