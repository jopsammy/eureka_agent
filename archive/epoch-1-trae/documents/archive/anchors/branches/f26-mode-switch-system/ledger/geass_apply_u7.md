# f26-Q1 · Geass 落盘报告（U7 决策来源语义分离）

> **执行者**：Geass 契约执行叶（唯一 `public/**` 写者）。
> **授权**：人类 D-PL-1 明确批准「直接批准直接做」（EC-7 前置已满足）。
> **材料** = `.trae/specs/f26-mode-switch-system/ledger/s0601_q1_semantic_separation.md`；**精确 patch** = `ledger/patches/public_u7_semantic_separation.patch.md`。
> **范围**：仅 4 文件（schema / pyi / presets / CHANGELOG）。未改其他 `public/`、未改产品码、未改 `current-note`、未改 `DECISION_SHEET`。
> **状态语义分离**：`review_court_active`（治理在岗）与 `decision_source`（决策来源）正交；`preauthorized`（预授权）**≠** `human_approved`（人类批准）；三档 `review_court_active` 恒 `true`。
> **完成时刻**：2026-11-08 09:06 +08:00。

---

## 一、决策依据（改前登记）

- **为什么变更**：契约层缺「决策来源」正交字段，`review_court_active=true` 只表达治理在岗，无法机械校验「疯狂档=预授权而非人类批准」；U3 编排仍硬编码档位名。本包把决策来源提升为契约字段，使分离可机判（f26-Q1 人类裁决 D：指挥=人类批准 / 疯狂=预授权）。
- **排除的替代方案**（否决理由）：
  1. 用 `permission_default=allow` 冒充「人类批准」——语义错误，否决；
  2. 用 `review_court_active=false` 表达预授权——会关治理，否决；
  3. 仅 prompt 表述、无契约字段——不可机械校验，否决；
  4. 新增档位名硬编码到编排——违反「档位可扩展」，否决。
- **变更类型**：s0601 MINOR（新增可选字段 + 实例补值 + 新增接口方法；无删除 / 无类型变更 / 无必填反转）。

---

## 二、四文件版本 / SHA / 字节（改前 → 改后）

| # | 文件 | 版本 | 改前 SHA256 (bytes) | 改后 SHA256 (bytes) |
|---|------|------|--------------------|--------------------|
| 1 | `public/config_template/governance_mode_preset.schema.json` | 1.1.0 → **1.2.0** | `779E60B9077CF69E4A7C81457F2133C0C485F9238303FA6CEFE0DC011DA0C82A` (4190) | `0E63A4377D854568AAEECA00B259566DA73296AA425DCB5E49E2ED4AFB539687` (5084) |
| 2 | `public/interface_stub/U7_mode_configurator.pyi` | 1.1.0 → **1.2.0** | `AF8D156FE8967CA088D876010A9B6FB209E8B7163A7C94B608249FBBB95211D9` (2783) | `2082432B8DB064066D11B2F4183737B1DAD468613CD94609442D8F00A316F2F6` (4233) |
| 3 | `public/config_template/governance_mode_preset.presets.json` | 1.0.0 → **1.1.0** | `08BA1AB7B7F53518AD80AFCE735452DE632DF75EF844D431D0CC820CF0D7616F` (1576) | `B453C1F2E65845025DB11816D0B9432D442CA5CB45FD65C935BC2B8AD28DC48B` (1822) |
| 4 | `public/schema/CHANGELOG.md` | 追加 1.2.0 节 | `EF4B1F33C17508CBCC8100C182BB8A0B3C6A5718338570E5A9D5DF591A8506ED` (70677) | `C065E1C4B68C57ABB9FB38D4D94DB2DC1FC54746707E9DF12AF4255B83309B77` (73178) |

> 改前 SHA 与材料包 §〇 基线逐一致（schema `…C82A` / pyi `…11D9` / presets `…616F`）= 变更是对正确基线的增量。

---

## 三、机判结果（全部 PASS）

校验方式：Python 3.13 + jsonschema 4.25.1（`Draft7Validator`）；脚本 = `%TEMP%\opencode\validate_u7_q1.py`。

| 判据 | 结果 | 说明 |
|------|------|------|
| JSON parse（schema + presets） | PASS | 两文件 `json.load` 成功 |
| Draft-07 meta（`check_schema`） | PASS | schema 本身合法 |
| `presets.json ⊂ schema 1.2.0` | PASS | 三档整体校验 0 error |
| 缺字段归一 | PASS | 缺 `decision_source`→`human_approved`；缺 `human_approval_required`→`true` |
| **A1** | PASS | 指挥档 `decision_source=="human_approved"` 且 `human_approval_required is True` |
| **A2** | PASS | 狂奔档 `decision_source=="preauthorized"` 且 `human_approval_required is False` 且 `review_court_active is True` |
| **A3** | PASS | 三档校验通过 + 归一正确 + 非法 enum 精确拒绝（pointer=`modes/指挥档/decision_source`）+ 非 boolean 精确拒绝（pointer=`modes/狂奔档/human_approval_required`） |
| `review_court_active` 三档恒 true | PASS | 不变项已保持 |
| `required` 仍 6 字段 / `additionalProperties:false` | PASS | 未新增必填、白名单显式含新字段 |
| pyi AST 语法 | PASS | `.pyi` 可 `ast.parse` |

**红先证（反事实两跑制）**：A1 断言指挥档为 `preauthorized` → 判据判 FALSE（应失败）；A2 断言狂奔档为 `human_approved` → FALSE；A3 断言缺字段归一 `false` → FALSE。三者证明判据非恒真。

---

## 四、残余与后续（不在本包域）

1. **`RulesetPreset` 类 docstring 计数**：原文仍写「7 字段」，实际现有 9 字段。**patch 未列此项，为保持精确 patch 忠实度未擅改**——建议后续 PATCH 级描述修正（或由 GN-004 复核裁定）。
2. **U1 方案 A/B 未决**：本批按 scope 未动 U1 schema/落账；材料建议方案 A（不改 U1 schema，沿用 `source=规则引擎` + rationale 前缀 `【疯狂档预授权】`）。
3. **下游代码适配不在本域**（变更适配编排归下游）：U3 `u7_mode_runtime.py` / `madoka_orchestrator.py` 消费新字段、prompt 段（`command_discipline.py`）、f26 WP1/WP2/WP9、f28 WP1（读 `U3Strategy`）须同步。
4. **未宣称闭合**：本包不宣称 f26-Q1 / V3 / f26 闭合。
5. **回滚基线**：恢复 schema 1.1.0 / pyi 1.1.0 / presets 1.0.0 并撤销 CHANGELOG 本条（保留历史不删）；改前 SHA 见 §二。`public/` 当前为 git 未跟踪（`?? public/`），故以 SHA256 作为变更对账机制。

---

## 五、变更适配影响登记（以信封闭包为限，不扩展分析）

- **受影响资产类型**：契约面（U7 schema / pyi / presets）；下游契约消费者（f28 WP1 读 `U3Strategy`）；规则模板/实现分支（U3 编排 `madoka_orchestrator`、U7 实现、prompt 段）。
- **分级**：
  - **可延后复核**：U1 方案 A（本批未改）；
  - **必须同步更新**：f26 WP1/WP2/WP9 与 U3/U7 实现分支消费新字段（下一执行波次）；
  - **必须立即阻断**：无（MINOR，additive，旧配置归一后行为不变）。

---

## 六、Wall（时间墙）

- 本批为**即时落盘 + 受控校验**，**无长等待循环 / 无固定轮询**，符合 §4.16「禁无界循环」。
- 完成时刻 `2026-11-08 09:06:16 +08:00`；单会话内完成「读材料 → 落盘 → 机判 → 报告」。
- 未做毫秒级计时打点；无超时、无 BLOCKED/UNDECIDABLE 状态。
