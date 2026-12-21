# `ui/snapshots/` · 真实语料快照（staging）

| 文件 | 语料 | `source` | `counts` | 生产者 |
|---|---|---|---|---|
| `h14_live_snapshot.json` | H-14 真实 task 锚点（44 篇） | `live` | active 44 / archived 0 / total 44 | `ui/producer/build_h14_snapshot.py` |
| （既有）`../../modules/模块13.../ui/snapshots/live_snapshot.json` | legacy 归档 86 | `archive` | active 0 / archived 86 / total 86 | H-13c `live_snapshot.py` |

## 怎么用

```text
# 复算（幂等；只读 44 篇文档，写本目录）
python test_reports/f37/hsg/ui/producer/build_h14_snapshot.py

# 结果
test_reports/f37/hsg/ui/verify/mirror_check.json   # 镜像契约 + 红先证
```

## 三个必须知道的边界

1. **这是 staging，不是产品真值源**。产品 `hsgHost` 仍消费归档快照；切换到本文件需要 host/生产者闸门（见 `../ASSESSMENT.md §四`）。
2. **`source=live` 表示「活跃锚点集」**，不是「从核实时拉取」。`counts.archived=0` 时 `archive` 缺省合法（`snapshot.ts:197-207`）。
3. **`provenance` 是附加字段**（不在 `HsgUiSnapshot` TS 类型内）：运行时校验忽略未知字段，但 TS 消费者看不到。若要产品依赖，须走 `hsg-ui-snapshot/v1` 契约化（另立 CH）。

## 与 legacy 86 的关系

- **不冒充**：本快照不含任何 `legacy.` id（由 `mirror_check.json.checks[no_legacy_ids]` 断言），节点全部来自 H-14 真实 task 锚点。
- 归档 86 仍由既有 `live_snapshot.py` 产出，两者并存、不合并。
