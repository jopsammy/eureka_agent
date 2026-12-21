# H-03b · LEDGER

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 组级包 / owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| H-03b 治理族工具能力恢复（Homura/Geass/GN-004） | — | `general` | 三族 config 审计/恢复 + validator 入口 + 档 A 直出卡 + 红先证 + 写事件/diff + **P1-3 非保护写/删修复 + W3 P1-①/②（Geass prompt/测试）** | `ses_e74d62161ffeZrd7YpRKu09p7x`（GL-0 于 2026-10-30 回填；source = task 工具返回；**本轮同 ID 续接，未新建叶**） | 本目录 `REPORT.md` + `check_capabilities.json` + `layer_alignment.json` + `.trae/documents/20261030_模块3_治理族工具能力恢复.md` | 无组级层（W3 单 WP，直派叶） | 恢复旧 config（`before/`）+ `before/Geass_prompt.md` + 测试回退 | 证据具备，待 G-HSG-1 复审（不宣称 W3/F37 闭合） |

## 依赖与回退

- 依赖：H-02 `anchor_validate.py`（只读调用）、H-01 schema（validator 内部复用）、H-04 `scopes.yaml`（validator 内部读取）、H-03a `Homura_prompt.md`（只读核对）。
- 回退：用 `before/*.json` 覆盖三 config；删除 `test_reports/f37/hsg/h03b/**`；无 public/.anchors 写入、无 git 提交。
- 交接：config + Geass prompt/测试变更 → G-HSG-1 复审 / 人类门；validator 独立工具通道 → H-07/H-09 或后续叶。

## 证据索引

| 文件 | 内容 |
|---|---|
| `audit_before.json` / `audit_after.json` | 三族 schema 字段、tools/permissions、能力矩阵、缺失项 |
| `diff_before_after.json` / `config_diff.patch` / `before/` / `after/` | 改前/改后结构化 diff + 原文副本 |
| `check_capabilities.json` / `check_capabilities_live.json` | 能力、角色隔离 26/26、validator、时间、GN-004 审查入口、直出卡、自检；含 Homura 非保护写/删 allow |
| `validator_entry.json` | 三族 validator 命令 + rc + violations + 非法 fixture 拒绝 |
| `direct_card.json` | 档 A 单 scope 直出卡（meaning/action；notary/fold=false） |
| `red_first.json` | GREEN + 3 RED（移除 exec / 校验入口 / 卡的 meaning） |
| `stale_tests.json` | 历史 79/3 旧白名单失败 → **当前 82/0，drift_cleared** |
| `test_results.json` | 目标 `test_geass_agent_config.py` 20/20；四文件聚合 82/82；rc=0 |
| `geass_prompt_diff.json` / `geass_prompt.diff.patch` / `before/Geass_prompt.md` / `after/Geass_prompt.md` | W3 P1-① prompt 改前/改后与删除/改写行 |
| `prompt_alignment.json` | config/permissions vs 三族 prompt 一致性（6 aligned / 0 mismatch） |
| `layer_alignment.json` | Homura write/delete 四层状态（config / a3 / 编译产物 / 内核 fallback）+ P2 残余 |
| `tmp/` | 合法/非法 fixture、validator 原始输出、RED 变异件 |

## 未闭合移交

1. G-HSG-1 / 人类门：config + Geass prompt/测试变更尚未经治理门复审，未接入产品运行时。
2. ~~Geass prompt 两处文本冲突~~ **已处置（W3 P1-①）**：见 `geass_prompt_diff.json`。
3. ~~3 个旧白名单测试~~ **已处置（W3 P1-②）**：见 `test_results.json`（20/20、82/82）。
4. rules-6 变更档 **已落**：`.trae/documents/20261030_模块3_治理族工具能力恢复.md`。
5. spec §6.3 独立 validator 工具通道未实现；本叶只做到 config/prompt 可表达 CLI 入口。
6. **P2 四层残余**：a3/编译产物对 Homura `modules/**` 写为透传（config deny）；内核 fallback 无 write/delete 键、非保护 edit=ask、bash 缺 `.anchors` deny；Geass catch-all 写/删保留。不自行改 a3/内核。
