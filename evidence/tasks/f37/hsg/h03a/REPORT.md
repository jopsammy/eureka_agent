# H-03a · Homura 规则文本（11 条）— REPORT

> 叶：f37-homura-s-gun W3 / H-03a。**不宣称 W3 / F37 闭合；未提交 git；未跑 live；无可见窗。**
> 证据目录：`test_reports/f37/hsg/h03a/`。

## 1. 写面与交付

| 项 | 路径 |
|---|---|
| 唯一产品改动（追加，不删既有内容） | `modules/模块2_状态投影引擎/agent_config/Homura/Homura_prompt.md` |
| 规则检测 | `test_reports/f37/hsg/h03a/check_prompt.py` → `check_prompt.json` |
| 非法写入拒绝（真实 H-02 CLI） | `test_reports/f37/hsg/h03a/invalid_write_test.py` → `invalid_write.json` |
| 起草 → 修正/补写 → 校验 | `test_reports/f37/hsg/h03a/fillin_flow_test.py` → `fillin_flow.json` |
| 红先证（两跑） | `test_reports/f37/hsg/h03a/red_first.py` → `red_first.json` |
| 共享辅助（无产品逻辑） | `test_reports/f37/hsg/h03a/h03a_common.py` |

未触碰：`Homura_config.json`（H-03b）、`public/`、`.anchors/`、其他模块、H-01/H-02 写面。

## 2. 追加章节位置与 11 条命中

- 章节：`Homura_prompt.md` **L157** `## f37 锚点声明契约（11 条硬规则）`（追加于「行为准则」之后；原 L1–L155 内容原样保留）。
- 结构：责任（I12/I13）→ 写入字段（文档级 `scope` + 14 claim 字段，notary 派生不写）→ **11 条硬规则原文** → 与既有 `.anchors` 运行态职责并列关系（不覆盖既有流程）。
- `check_prompt.py` 结果：`rules_hit=11/11`，章节义务短语 `14/14`，`failures=0`，`passed=True`。
- 每条硬规则均按编号 1–11 逐条可检索，并逐条校验关键短语（字段清单、`provenance=declared`、`unbacked/supported`、`系统自动`、`状态_标注`、`generation+supersedes`、`valid_until`、同事务、legacy 只读、信号 API 可见、写后 `anchor_validate`）。

## 3. 非法写入拒绝（真实 H-02 validator，rule + pointer）

`invalid_write_test.py`：`fixtures=6`，`validator_invocations=6`（每条真子进程调用），全部按预期。

| fixture | 期望 | 实际（rule @ pointer，line） |
|---|---|---|
| 缺 `authority` | FAIL | `L-01` @ `/claims/0/authority` (10) |
| 缺 `evidence` | FAIL | `L-01` @ `/claims/0/evidence` (10) |
| 占位文本 `TODO` | FAIL | `L-07` @ `/claims/0/asserted_status` (17) |
| 自指（证据=文档自身 basename） | FAIL | `L-08` @ `/claims/0/evidence/0/ref` (29) |
| `系统自动` 声明闭合（附加，佐证硬规则 4） | FAIL | `L-04` @ `/claims/0/authority/kind` (34) |
| 合法 claim | PASS | `verdict=PASS`，0 violations |

含义：`block` 级拒绝成立 → 按提示词要求应回滚/隔离，不得进入活跃集。

## 4. 补写流程测试（I12）

`fillin_flow_test.py`：`draft=FAIL` → `formalized=PASS` → `control=FAIL`。

- 起草（未正式化）：缺 `body_hash/evidence/authority/valid_until/provenance` + 占位 `asserted_status="TBD"` → 被拒（`L-01 /claims/0/provenance`、`L-07 /claims/0/asserted_status` 等）。
- Homura 修正/正式化：`filled_fields=['body_hash','evidence','authority','valid_until','provenance']`；`changed_fields=['asserted_status']`（`TBD` → `已闭合`）；补写真实证据（spec.md sha256）与人审 authority → validator `PASS`，0 violations。
- 对照（缺字段未补）：仅移除 `valid_until` → 必须不通过，实际 `FAIL`（`L-05 /claims/0/valid_until`）。
- 记录：字段级 diff 已落 `fillin_flow.json`（`formalized.diff`）。

## 5. 红先证 / 器械自检

`red_first.py`：`passed=True`（3 GREEN + 3 RED）。

| 跑 | 结果 |
|---|---|
| GREEN `check_prompt(real)` | rc=0 |
| GREEN `invalid_write_test(real validator)` | rc=0 |
| GREEN `fillin_flow_test(real validator)` | rc=0 |
| RED 删除规则 7 | rc=1（`rule 7: missing`） |
| RED 改写规则 4（`永不确认闭合` → `可以确认闭合`） | rc=1（缺关键短语） |
| RED 非法 claim 被 pass-all 桩放行 | rc=1（5 条非法 fixture 未被拒，判据有区分力） |

器械自检（非零、非恒真）：

- `real_prompt_rules_hit = 11`（>0；且 RED 变体命中 <11 → 非恒真）。
- `real_validator_invocations = 6`；`fillin_validator_invocations = 3`（validator 实际被调用，非纸面）。
- `real_fixture_count = 6`（>0）。
- 全部子进程 `CREATE_NO_WINDOW` 启动，无可见窗。

## 6. 未闭合项 / 风险

- **H-03a 之外**：H-03b（config 工具能力恢复 + `anchor_validate` 工具入口 + 档 A 直出卡）未做；W3 / F37 未闭合。
- 规则文本已进提示词，但**运行期是否被模型遵守**不在本叶证据内（属通道 B / GN-004 T3 / 人类活测）。
- `authority` 真实认证链路（谁触发 homura 正式化、事件如何落账）由 H-03b/H-07 承接；本叶以 validator 合法性为准，不判语义足够性。
- legacy 归档 / 86 锚点迁移不在本叶；规则 9 仅文本承载。
- 未修改 H-01/H-02；若其后续变更，需回归本叶 fixture。
