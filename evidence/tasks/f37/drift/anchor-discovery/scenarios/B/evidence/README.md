# 场景 B · 证据目录（占位，未执行）

本目录为场景发散 B（长尾 / 运营）的**计划证据落点**，当前**没有任何执行证据**。

执行后的目录约定（每个 case 独立）：

```text
evidence/<case-id>/
  result.json
  time_wall.json
  preflight.json
  cmd.json
  stdout.log
  stderr.log
  progress.txt
  resources.json
  orphans.json
  <case-specific artifacts>.json / .txt
```

- 证据只追加、不删除。
- 缺九件套不得 PASS。
- `BLOCKED` / `UNDECIDABLE` 不得写成产品红/绿。
- 所有正式执行必须经 `test_reports/_harness/test_entry_adapter.py`；本目录不接受直跑产物作为闭合证据。
- 1e6 / >30s 重活必须先取 `test_reports/_harness/heavy_case_lock.py`。

> 当前状态：`PLANNED / NOT_EXECUTED`。
