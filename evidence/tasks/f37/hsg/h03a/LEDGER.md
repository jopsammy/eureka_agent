# H-03a · LEDGER

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 组级包 / owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| H-03a Homura 规则文本（11 条） | — | `general` | `Homura_prompt.md` 追加 11 条硬规则节 + `test_reports/f37/hsg/h03a/**`（check_prompt / invalid_write / fillin_flow / red_first） | `ses_e74ed11a4ffeN2fa9wTQxboDNc`（GL-0 于 2026-10-30 回填；source = task 工具返回） | 本目录 `REPORT.md` + `red_first.json` | 无组级层（W3 单 WP，直派叶） | 回 H-02（validator 契约不变） | 已完成（叶级；不宣称 W3/F37 闭合） |

## 依赖与回退

- 依赖：H-01（`anchor.schema.json`）、H-02（`anchor_validate.py`、`scopes.yaml`）；均为只读复用，未改动。
- 回退：删除 `Homura_prompt.md` 追加节（L157 起）+ 本目录即可；无产品契约改动、无 git 提交。
- 交接：11 条规则文本 → H-03b（工具能力/入口/直出卡）；validator 行为回归 → H-02。

## 证据索引

| 文件 | 内容 |
|---|---|
| `check_prompt.json` | 11 条命中、章节义务短语、失败清单 |
| `invalid_write.json` | 6 fixture × rule+pointer 拒绝/PASS |
| `fillin_flow.json` | draft/formalized/control 三态 + 字段 diff |
| `red_first.json` | 3 GREEN + 3 RED + 器械自检计数 |
| `tmp/` | 生成的 fixture、validator 原始输出、RED 变异件 |
