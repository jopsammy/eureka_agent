# compat · F701 / A0-COMPAT（改名映射 + 契约变更提案 + s0601 材料）

> **状态：全部 `proposal`，未批准，未生效。** 本目录不持有 `public/` 写权，也未提交 `governance_submit`。
> 唯一合法落盘路径 = `governance_submit(submission_type=contract)` → Geass → 人类 V2 批准。

## 文件

| 文件 | 内容 |
|---|---|
| `rename_map.json` | 10 面全覆盖改名映射（39 条）。每条含 `surface / current / proposed / external / breaking / migration / rollback / regression_case / status`（不可逆面 7/8/9/10 另含 `dual_write` / `compat_window`） |
| `schemas/legacy_event_envelope.schema.json` | 旧名侧（`id`）兼容投影，仅用于离线套件 |
| `schemas/prokaryon_event_envelope.schema.json` | 新名侧（`event_id`）兼容投影，字段口径对齐 `contracts/truth_hot_contract@0.md §二` |
| `scan_product_terms.py` | 产品面 `opencode` 名词扫描器（排除注释 / 文档 / 只读参考仓 `opencode/`） |
| `test_compat.py` + `conftest.py` | 离线兼容套件（双通过 / 双拒绝 / 签名匹配 / 覆盖 / 时间墙） |
| `s0601_materials.md` | s0601 变更单材料（动机 / 10 面影响 / 窗口 / 双写回滚 / `public/` 目标路径 / V2 闸门） |

## 如何跑

```powershell
# 兼容套件（纯静态，不启实例，无网络）
python -m pytest "D:\eureka_agent\modules\模块i_EurekaProkaryon\compat" -q

# 产品面扫描（JSON 输出：hits / count / scanned_paths）
python "D:\eureka_agent\modules\模块i_EurekaProkaryon\compat\scan_product_terms.py"

# FC-09 闸门用法（count>0 → 退出码 1）
python "D:\eureka_agent\modules\模块i_EurekaProkaryon\compat\scan_product_terms.py" --fail-on-hit
```

时间墙：每用例 ≤ 30s（autouse fixture + watchdog）、整轮 ≤ 120s（`conftest.py`，超墙置退出码 1）；扫描器整轮 ≤ 120s、单文件 ≤ 2MB。

## 如何读映射

1. 先看 `meta`：`approved=false`、`irreversible_surfaces=[7,8,9,10]`、`downstream_discipline`。
2. `surfaces[]` 是 10 面的声明（外部性 / 不可逆性 / 一句话摘要）。
3. `items[]` 是**唯一权威明细**。按 `surface_id` 分组读；`id`（如 `S2-01`）是稳定引用键。
4. `breaking`（bool）与 `change_class`（`none|PATCH|MINOR|MAJOR`）必须一致；`reversible` 表示该条在窗口期内能否回退。
5. 面 1 的 `contract_endpoint_id` 指向 `contracts/execution_contract@0.json` 的 `E1..E8`；`required_request` 即必填字段，由套件逐条比对。
6. 面 7/8/9/10 必看 `dual_write` / `compat_window` / `rollback` 三件套——缺一即提案退回。

## 未批准前的下游纪律（强制）

- **不得按 `proposed` 名编码**：实现侧继续使用 `current`（旧名）；旧名是窗口期内唯一可运行口径。
- **不得把本目录 schema 当契约**：`schemas/*.json` 是兼容套件的本地投影，不是 `public/` 契约。
- **不得直写 `public/`**：即使人类在对话中口头同意，也必须走 `governance_submit(contract)` → Geass。
- **不得引用 `status=proposal` 的条目作为「已生效」依据**：对外文档、README、验收报告均不得这样写。
- **面 10 无客户端清单 = `BLOCKED`**：不得凭猜测改名。
- 任何未列名的「顺手改一行」= 违规（`AGENTS.md §4.2` 写面纪律）。

## 当前基线（诚实记录）

- 套件：全绿（离线 27 项左右，随参数化用例数浮动）。
- 产品面扫描：**`count=8`**（4 个文件）——这是**替换前**的真实基线；FC-09 的「0 命中」是替换后的目标值，需由面 7 的 owner 在批准后执行替换。
- 未写 `public/`；未提交 `governance_submit`（`submission_id` = N/A）。
