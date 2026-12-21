# R1 同族残余修复：fresh manifest + pagination 的「FOUND 却 trust」+ R2 grep 提示（证据档）

> 主线程独立复现已证实：`_apply_claim(path_complete=True, has_more=True, has_witness=True)` 旧实现
> 返回 `scan_incomplete=False` / `next_action=trust` / `message="找到匹配（扫描完整）。"` —— 把
> 「分页未取完」误当「完整」并劝消费者 trust。根因：`scan_incomplete` 未并入 `has_more`/`truncated`。
> 这是分支不一致（fresh manifest 分页走 trust；`*[AR]*.md` 走 walk path_complete=false 看似正常）。

## 改动

- `builtin_tools._apply_claim`：
  `scan_incomplete = (not path_complete) or (not content_complete) or bool(has_more) or bool(truncated) or state==INCOMPLETE`
  - `FOUND && scan_incomplete`：`has_more or resume` → `continue`；否则 `narrow`；**只要 has_more/truncated 绝不 trust**。
  - `ABSENT complete` → trust；`INCOMPLETE` → continue(有 resume)否则 narrow。
- `builtin_tools._claim_message`：新增 `truncated` 参数，区分——
  - `has_more/truncated` → 「找到部分匹配，但结果被分页/截断（还有 next_cursor / 未取完），不是完整结果；续取或 narrow」；
  - path/content 不完整 → 「扫描不完整…」；
  - `ABSENT complete` → 「完整搜索：无匹配」。
- 调用点核对（调用前 has_more/truncated 已就位）：`_run_grep`（:5578 设 → :5606 调）、`_run_glob`（:5965 设 → :5994 调）、`_list_claim_result`（content 自带 has_more/truncated）。
- **R2** `grep` 工具描述（`_BASE_TOOL_SPECS`）新增一行：
  `NOTE (regex, not glob): grep uses a Python regex; `{...}` is a quantifier/literal, NOT glob brace expansion - for alternatives use `(a|b)`.`
  **不改行为**：`grep {会议,纪要}` 仍为 Python regex 语义（`{}` 字面/量词 → 0 命中 → ABSENT）。

## 红先证（`red_first_probe.py` → `red_first.log`）

| 场景 | 改前（legacy 反事实） | 改后（真实） |
|---|---|---|
| 直接 `_apply_claim(path_complete=True, has_more=True, truncated=True)` | `scan_incomplete=false` / **`trust`** / 「扫描完整」 | `scan_incomplete=true` / **`continue`** / 「分页/截断」 |
| `_run_glob` fresh manifest + page_size=1 | `scan_incomplete=false` / **`trust`** | `scan_incomplete=true` / **`continue`** |

## 新增测试（`test_search_claim_completeness.py`，9 用例）

- 直接 `_apply_claim` paged → scan_incomplete=true/continue/非「扫描完整」。
- truncated=true 且 has_more=false → scan_incomplete=true/narrow。
- FOUND partial 无 more/resume → narrow（不 trust）。
- ABSENT complete → scan_incomplete=false/trust/「无匹配」。
- INCOMPLETE zero → message。
- `_run_glob` fresh manifest + page_size=1 → not trust；`*[AR]*.md` page_size=1 → not trust。
- R2：grep 描述含 `regex`/`(a|b)`/`NOT glob brace`；`grep {会议,纪要}` 仍 ABSENT（语义不变）。

## 命令与结果

```
python -m pytest test_search_claim_completeness.py -q            → 9 passed
python -m pytest <search 全套 + claim + completeness + unsupported \
                 + prewarm + routing> -q                         → 162 passed
python -m pytest . -q                                            → 见 change log（全量）
```

## 残余

1. `next_action`/`message`/`scan_incomplete` 为 add-only 字段；消费者（模块8 回执 / agent）需对齐读取（P2 建议）。
2. 其他「分支不一致」类隐患：list/summary 等 add-only 路径已随 `_apply_claim` 统一；如后续新增查询快路，须保证调用 `_apply_claim` 前 `has_more/truncated` 已就位。
3. R2 仅描述提示，不改 regex 语义；若要支持「同一 pattern 多选」需用户改用 `(a|b)`。
