# reconcile/ · A0-COLD 对账面（FULL-BUILD · 组 B）

> **状态**：冷面 `IMPLEMENTED`（原 `N/A` 声明逐字节保留于
> [`COLD_NA_DECLARATION.md`](COLD_NA_DECLARATION.md)）。
> **可写面**：本目录。**不写** `session/`、`aep/`、`event/`、`readmodel/`、`cold/`、
> `public/`、`_freeze/`、`.eureka/`、`current-note.md`。

## 一、文件

| 文件 | 内容 |
|---|---|
| `reconcile.py` | 三方对账（热面 / outbox / 冷面）+ 读模型逐字段对账；机判 JSON |
| `test_reconcile.py` | pytest：干净链路 / 读模型一致 / 六类缺口必须红 / 红先证两跑制 |
| `COLD_NA_DECLARATION.md` | 冷面状态：`N/A → IMPLEMENTED`（历史 N/A 原文 append-only 保留） |
| `cold_na_check.py` | 机判脚本：零 `reconcile` 依赖扫描 + 声明字段（双态）+ 历史原文 sha256 复算 |
| `README.md` | 本文件 |

## 二、对账输出（键集冻结）

```json
{"ok": true,
 "seq_gap": [],
 "missing_event_ids": [],
 "extra_event_ids": [],
 "terminal_mismatch": [],
 "readmodel_mismatch": [],
 "checked_counts": {
   "hot_events": 16, "outbox_rows": 16, "outbox_pending": 0, "outbox_published": 16,
   "outbox_failed": 0, "cold_events": 16, "aggregates": 2, "hot_terminals": 2,
   "outbox_terminals": 2, "cold_terminals": 2, "missing_in_outbox": 0,
   "missing_in_cold": 0, "extra_in_outbox": 0, "extra_in_cold": 0,
   "readmodel_tables_compared": 5, "readmodel_rows_compared": 16}}
```

判据（任一非空 → `ok = false`）：

1. **seq 连续无洞**：热面 / outbox / 冷面各自 per-aggregate `0..max` 无洞；三方
   `(aggregate_id, seq)` 集合互等（`seq_gap[].source` 标出 `hot`/`outbox`/`cold`/
   `hot_vs_outbox`/`hot_vs_cold`/…）。
2. **event_id 集合相等**：`missing_event_ids`（热面有、outbox 或冷面缺）、
   `extra_event_ids`（outbox 或冷面有、热面无）。
3. **terminal 一致**：每会话恰一次；`reason` / `terminal_seq` / `event_id` 三源匹配
   （`terminal_mismatch[].problems` 列具体问题）。
4. **读模型逐字段一致**：热面重建的 `rm_*` 与冷面重建的 `rm_*` 逐表逐主键逐字段相等。

只读：全部 DB 以 `file:...?mode=ro` + `PRAGMA query_only = ON` 打开；**不写任何库**。

## 三、用法

```python
from modules.模块i_EurekaProkaryon.reconcile.reconcile import reconcile

report = reconcile(
    "prokaryon.db",              # 热面
    cold="cold.db",              # 冷面（省略 = 缺席 → ok=False）
    hot_readmodel="rm_hot.db",   # 或 ReadModelProjector / snapshot dict
    cold_readmodel="rm_cold.db",
)
assert report["ok"] is True
```

## 四、机判脚本（FC-11 / 冷面状态）

```powershell
python "D:\eureka_agent\modules\模块i_EurekaProkaryon\reconcile\cold_na_check.py"
```

- 扫描 `session/` / `aep/` / `event/` / `readmodel/` 是否 import / 调用 `reconcile`（期望 0）。
- 校验声明：实现态要求 `cold_plane_status="IMPLEMENTED"`，且历史 `N/A` 原文
  `sha256 = bf19678b…115e` / `14836 bytes` 逐字节保留；`blocking_assertions=0`。
- 退出码 `0` PASS / `1` FAIL / `2` 前置错误或超墙（60s 代码级墙）。

## 五、测试

```powershell
python -m pytest "D:\eureka_agent\modules\模块i_EurekaProkaryon\reconcile" -q
```

代码级时间墙：单用例 ≤30s、整轮 ≤180s。正式执行经
`test_reports/_harness/test_entry_adapter.py`（F40 唯一入口）运行。
