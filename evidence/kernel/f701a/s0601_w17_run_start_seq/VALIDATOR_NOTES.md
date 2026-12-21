# Validator notes

- `validate_run_start_seq.py` 只读 `--schema-dir`，不写 public。
- `pre` 期望：带 `run_start_seq` 的合法载荷被 `additionalProperties:false` 拒绝（字段不存在）；缺失字段仍合法。
- `post` 期望：`run_start_seq` 0/5/null 合法；缺失合法；-1 / "3" / 3.5 拒绝；两份 schema `$id` 与 `session_state_view.$ref` 均为 1.1.0。
- 输出 JSON 含逐案 expected/actual/errors/failures；退出码非 0 = 包校验失败，Geass 应回滚。
- 若 `jsonschema` 对 URN `$ref` 解析异常，优先把 `terminal_view.schema.json` 注入 `store`（脚本已做）；不要改 public schema 的 `$id` 规避。
