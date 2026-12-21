# 检索 P0 漏报修复 + 完备说明 + 通讯增强（证据档）

> 主题：回应 `RETRIEVAL_BENCH_20261208.md` 的 P0（花括号假 ABSENT）、P2（FOUND/完备脱钩）、P5/P6（往返税）。
> 落点：证据域 `test_reports/**`（§4.15）；变更档 = `.trae/documents/20261208_模块i_文件发现WPD_WFTS.md`「报告追加」节。

## 1) 改动点

- **P0 pattern 预校验**（`builtin_tools.py`）：新增 `_glob_unsupported_reason`（花括号扩展 `{}` 在字符类 `[]` 之外不支持；`[{}]` 仍合法类）；`_glob_validate` 同时检出；`_run_glob` / `_run_grep(include)` 遇不支持 → `_unsupported_pattern_result`：`ok=false,state=INCOMPLETE,claim=no_match_not_proven,error_code=unsupported_pattern,next_action=narrow,coverage.path_complete=false,content_complete=false,scan_incomplete=true,stop_reason=unsupported_pattern,message`。**绝不 ABSENT / glob_bad_pattern**。
- **P2 不完备说明 + next_action**（`_apply_claim`）：`scan_incomplete=(not path_complete)|(not content_complete)|INCOMPLETE`；注入 `scan_incomplete` + `message`；`FOUND 部分` 绝不 `trust`（有 has_more/resume→continue，否则 narrow）；`ABSENT/FOUND 完整`→trust。
- **通讯增强**（`prompt_assembly.py`）：eureka-only 新增 `DISCOVERY_BATCHING_HINT`（≤200 字：独立发现调用放同一条 assistant 消息并发；先窄后宽）。
- **全仓 grep 预检**：**未实现**（见 §5），仅登记建议。

## 2) 红先证（改前 vs 改后，`red_first_probe.py` → `red_first.log`）

| 维度 | 改前（legacy 反事实） | 改后（真实实现） |
|---|---|---|
| **P0** `glob *{会议,纪要}*` | `ABSENT` / `no_match_in_complete_universe` / **`next_action=trust`** / ok=true ← 假 ABSENT | `INCOMPLETE` / `no_match_not_proven` / **`narrow`** / ok=false / `error_code=unsupported_pattern` / message |
| **P2** `grep needle`（a.txt 命中 + big.txt too_large，无 cursor） | `FOUND` / `next_action=trust` / 无 `scan_incomplete` | `FOUND` / **`next_action=narrow`** / **`scan_incomplete=true`** / message |

（legacy 为 monkeypatch 还原旧实现的对照，非生产代码。）

## 3) 新增测试（`test_search_unsupported_pattern.py`，13 用例）

- `*{会议,纪要}*` / `*{AGENTS,README}*` → INCOMPLETE / unsupported_pattern / narrow（改前 RED=ABSENT/trust）。
- `*[AR]*.md` / `*会议*` 仍 FOUND；`[{}]` 合法类；`[`/`\` 仍 `glob_bad_pattern`。
- `grep include=*{a,b}*` → INCOMPLETE / unsupported（非零命中 FOUND/ABSENT）。
- FOUND partial 无 cursor → `scan_incomplete=true` + narrow + message；零命中预算 → INCOMPLETE + message；完整 ABSENT → `scan_incomplete=false` + trust + message；完整 FOUND → trust。
- batching hint 常量 ≤200 且仅 eureka 注入。

## 4) 命令与结果

```
# 新测试
python -m pytest test_search_unsupported_pattern.py -q            → 13 passed
# 搜索全套 + claim + prewarm + routing + prompt-assembly
python -m pytest test_search_* test_file_discovery_routing.py \
                 test_prompt_assembly_*.py -q                     → 199 passed
# 全量 session
python -m pytest . -q                                             → 1197 passed, 1 skipped, 0 failed
```

## 5) P5 / P6 归因与通讯增强边界

- 真值库复核：报告 P5（5.32s 外层）、P6（~1.9s/调用往返）经复核为**模型下一 turn 的 TTFT（首 token 时延）**，工具结果落账为**毫秒级**；**不是** HTTP/SSE 传输或序列化开销。
- 因此通讯增强只能"减少往返次数 + 降低每 turn prefill"，**不能靠改 HTTP/SSE**。本轮落地 = batching hint（多条独立发现调用并入同一 assistant 消息 → 内核并发执行，减少串行往返）。
- **全仓 grep 预检（force=true）未实现**：理由——a) 会改变既有全仓 grep 语义（合法全扫被强制 INCOMPLETE）；b) manifest 候选估算与实际 walk 论域（排除/二进制/权限）可能不一致，误判风险；c) 影响面广（所有 `include=None + path=.` 调用）。按人类授权"可只登记建议"，**只登记**：后续可加 add-only `force` 参数 + env，仅在 manifest 可用且候选数 > `max_files` 时前置 `INCOMPLETE+narrow+顶层目录建议`，本批不改行为。

## 6) 残余

1. 其他静默不支持语法（`!` 否定、大小写、`**` 与非 `**` 语义差异）= 未测（当前不可判定），建议单列专项。
2. 花括号当前为"不支持→INCOMPLETE/narrow"；若未来要支持 `{a,b}` 扩展（展开为多次 OR），需扩展 `_glob_to_sql`/runner 匹配器 + 契约测试，属功能增强非本次范围。
3. 全仓 grep 结构性不可完整（P1）未改（20s 墙先触发）；属论域/预算边界，建议消费侧以 `coverage.path_complete/stop_reason` 判完备（P2 建议）。
