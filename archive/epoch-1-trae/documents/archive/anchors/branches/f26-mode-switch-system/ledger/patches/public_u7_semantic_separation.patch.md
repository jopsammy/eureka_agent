# f26-Q1 · public U7 语义分离 Patch（交 Geass / 人类应用）

> **性质**：自包含 public 变更 **patch 文件**（本文件不落 `public/**`，仅描述精确变更）。
> **执行方**：Geass（唯一 `public/` 写者）或人类。应用前请核对改前 SHA/字节基线（见 §一）。
> **依据**：`.trae/specs/f26-mode-switch-system/ledger/s0601_q1_semantic_separation.md`（W2-C 材料包 §2.1~§2.3、§三）。
> **一句话**：把「治理在岗（`review_court_active`）」与「决策来源（`decision_source`）」拆成两个正交表达；指挥/常规 = `human_approved`+`true`，狂奔 = `preauthorized`+`false`；`review_court_active` 三档恒 `true` 不变。

---

## 〇、元数据

| 项 | 内容 |
|---|---|
| **变更类型** | s0601 **MINOR**（新增可选字段 + 实例补值 + 新增接口方法；无删除 / 无类型变更 / 无必填反转） |
| **semver** | schema `1.1.0 → 1.2.0`；pyi `1.1.0 → 1.2.0`；presets `1.0.0 → 1.1.0`；CHANGELOG 追加 1.2.0 节 |
| **影响面** | ① `public/config_template/governance_mode_preset.schema.json`；② `public/interface_stub/U7_mode_configurator.pyi`；③ `public/config_template/governance_mode_preset.presets.json`；④ `public/schema/CHANGELOG.md`。下游：f26 WP1/WP2/WP9、f28 WP1（读 `U3Strategy`）、U3 编排 `madoka_orchestrator`；U1 落账**不改**（方案 A，沿用 `source=规则引擎` + rationale 前缀）。无外部消费者。 |
| **回退** | public 未改前零风险；改后回退 = 恢复三份文件到改前版本（schema 1.1.0 / pyi 1.1.0 / presets 1.0.0）+ 撤销 CHANGELOG 本条（保留历史，不删）。改前基线：schema 4190B SHA `779E60B9…C82A`、pyi 2783B SHA `AF8D156F…11D9`、presets 1576B SHA `08BA1AB7…616F`（见依据文档 §〇）。 |
| **排除的替代** | ① 用 `permission_default=allow` 冒充「人类批准」（语义错误，否决）；② 用 `review_court_active=false` 表达预授权（会关治理，否决）；③ 仅 prompt 表述、无契约字段（不可机械校验，否决）；④ 新增档位名硬编码到编排（违约，否决）。 |
| **依据** | `ledger/s0601_q1_semantic_separation.md` §1.1 语义模型 / §1.2 三档取值 / §2.1~§2.3 四表面 / §三 契约元数据 |

**正交关系（冻结）**：`review_court_active=true`（治理在岗）**可以**与 `human_approval_required=false`（预授权）并存——这正是狂奔档语义。**不得**把 `preauthorized` 渲染成 `human_approved`。

---

## 一、`public/config_template/governance_mode_preset.schema.json`（1.1.0 → 1.2.0）

### 1.1 版本号（两处精确替换）

- 头部 `description` 末尾：`…防空转。@version 1.1.0。` → `…防空转。@version 1.2.0。`
- 建议同时在该 `description` 或 `definitions.mode_preset.description` 追加一句（可选，非必需）：
  `决策来源（decision_source）与治理在岗（review_court_active）正交：preauthorized（预授权）≠ human_approved（人类批准）。`

### 1.2 `definitions.mode_preset.properties` 新增两个可选字段

在 `"self_compaction_exposed": {...}` **之后**、`"description": {...}` **之前**插入（保持 `additionalProperties:false` 白名单显式含新字段）：

```json
"decision_source": {
  "type": "string",
  "enum": ["human_approved", "preauthorized"],
  "default": "human_approved",
  "description": "该档位治理裁决的决策来源：human_approved=人类批准路径；preauthorized=人类预授权（狂奔档），语义上不等于人类批准。与 review_court_active 正交——后者表示治理在岗。缺失按 human_approved 归一（保守）。"
},
"human_approval_required": {
  "type": "boolean",
  "default": true,
  "description": "该档位受治理裁决点是否必须经人类批准：常规档/指挥档 true；狂奔档 false（人类预授权）。缺失按 true 归一（保守）。"
},
```

**不变项（必须保持）**：
- `definitions.mode_preset.required` **不**新增（仍 6 字段：`mode_name / ec7_enabled / permission_default / auto_continue / review_court_active / description`）。
- `additionalProperties: false` 不变（新字段为显式白名单项，已在上方插入属性）。
- `review_court_active` 语义不变（三档恒 `true`）。
- `permission_default` 枚举、`modes` / `defaults` 结构不变。

---

## 二、`public/interface_stub/U7_mode_configurator.pyi`（1.1.0 → 1.2.0）

### 2.1 版本与历史注释

- 第 2 行：`# @version 1.1.0` → `# @version 1.2.0`
- 在 1.1.0 历史注释块之后追加：

```python
# 1.2.0（2026-11-08，f26-Q1 决策来源语义分离，s0601 MINOR）：
#   - RulesetPreset 增 decision_source / human_approval_required（与 schema mode_preset.properties 对齐）
#   - U3Strategy 增 decision_source / human_approval_required
#   - 新增 is_human_approval_required(mode_name: str) -> bool
#   - load_preset 归一义务：缺失 decision_source → "human_approved"；缺失 human_approval_required → True
```

### 2.2 `class RulesetPreset` 新增两字段

在 `self_compaction_exposed: bool` **之后**追加：

```python
    decision_source: Literal["human_approved", "preauthorized"]
    human_approval_required: bool
```

> 建议类 docstring 归一义务补一句：`配置缺失 decision_source 归一 "human_approved"；缺失 human_approval_required 归一 True。`

### 2.3 `class U3Strategy` 新增两字段

在 `review_court_active: bool` **之后**追加：

```python
    decision_source: Literal["human_approved", "preauthorized"]
    human_approval_required: bool
```

### 2.4 新增访问器函数

在 `self_compaction_gate(...)` 之后、`compile_to_u3_strategy(...)` 之前插入：

```python
def is_human_approval_required(mode_name: str) -> bool:
    """该档位受治理裁决点是否必须经人类批准（与 RulesetPreset.human_approval_required 同源）。

    三档真值：常规档 True / 指挥档 True / 狂奔档 False（人类预授权，语义上不等于人类批准）。
    与 review_court_active 正交——后者表示治理在岗（三档恒 True），本函数只表达是否需要人类批准。

    Raises:
        PresetNotFoundError: mode_name 不是已定义档位（常规档 / 指挥档 / 狂奔档）或未装载。
    """
    ...
```

### 2.5 `load_preset` docstring 归一义务补一句

在 `def load_preset(...)` docstring 的「配置缺失 self_compaction_exposed 键时…」之后追加：
`配置缺失 decision_source 键时归一并返回 "human_approved"；缺失 human_approval_required 键时归一并返回 True。`

**不变项**：`load_preset` / `self_compaction_gate` / `compile_to_u3_strategy` 签名不变；`PresetNotFoundError` / `PresetCompileError` 不变；`RulesetPreset` 原 7 字段、`U3Strategy` 原 5 字段不变。

---

## 三、`public/config_template/governance_mode_preset.presets.json`（1.0.0 → 1.1.0）

### 3.1 版本号

`"version": "1.0.0"` → `"version": "1.1.0"`
（`description` 中 `受同目录 governance_mode_preset.schema.json 1.1.0 校验` → `1.2.0 校验`，同步更新。）

### 3.2 三档显式补值（`review_court_active` 均保持 `true` 不变）

```jsonc
"常规档": {
  "mode_name": "常规档",
  "ec7_enabled": true,
  "permission_default": "ask",
  "auto_continue": false,
  "review_court_active": true,
  "description": "贤者——全量 EC-7 开启、默认 permission ask、不自主续跑、自压缩不暴露。",
  "self_compaction_exposed": false,
  "decision_source": "human_approved",
  "human_approval_required": true
},
"指挥档": {
  "mode_name": "指挥档",
  "ec7_enabled": true,
  "permission_default": "allow",
  "auto_continue": true,
  "review_court_active": true,
  "description": "指挥——EC-7 保持开启、permission 默认 allow、自主续跑、自压缩暴露。",
  "self_compaction_exposed": true,
  "decision_source": "human_approved",
  "human_approval_required": true
},
"狂奔档": {
  "mode_name": "狂奔档",
  "ec7_enabled": false,
  "permission_default": "allow",
  "auto_continue": true,
  "review_court_active": true,
  "description": "疯狂——EC-7 关闭、permission 全 allow、自主续跑、自压缩暴露；治理权委托而非治理关闭，审查庭仍在岗。",
  "self_compaction_exposed": true,
  "decision_source": "preauthorized",
  "human_approval_required": false
}
```

**不变项**：`defaults.active_mode` 仍 `"常规档"`；其余 7 字段值逐字不变。

---

## 四、`public/schema/CHANGELOG.md` 追加条目（草案文本，仅贴入，不改本 patch 外文件）

在 `## 2026-11-06 —— f39 …` 段**之前**（或按时间倒序顶部）插入：

```markdown
## 2026-11-08 —— f26-Q1 决策来源语义分离（U7 schema/pyi MINOR + presets MINOR，经 s0601，**人类批准**）

> 授权链：人类 2026-11-08 裁决 f26-Q1（D）「指挥=人类批准 / 疯狂=预授权」；材料包 = `.trae/specs/f26-mode-switch-system/ledger/s0601_q1_semantic_separation.md`；patch = `ledger/patches/public_u7_semantic_separation.patch.md`；执行 = Geass。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `config_template/governance_mode_preset.schema.json` | 1.1.0 → **1.2.0（MINOR）** | `definitions.mode_preset.properties` 新增可选 `decision_source`（enum human_approved/preauthorized，default human_approved）与 `human_approval_required`（boolean，default true）；`required` 不变（仍 6 字段）、`additionalProperties:false` 不变；`@version` 1.2.0。`review_court_active` 语义不变（三档恒 true） | 治理在岗（review_court_active）与决策来源（decision_source）正交化，使「预授权 ≠ 人类批准」可被机械校验 | f26 WP1/WP2/WP9、f28 WP1（读 U3Strategy）、U3 编排；缺失字段归一 human_approved/true（= 现行常规/指挥语义），向后兼容 |
| `interface_stub/U7_mode_configurator.pyi` | 1.1.0 → **1.2.0（MINOR）** | `RulesetPreset` / `U3Strategy` 各新增 `decision_source` / `human_approval_required`；新增 `is_human_approval_required(mode_name) -> bool`（含 docstring/异常）；`load_preset` 归一义务补注 | 契约层承载决策来源，供 WP1/WP2/WP9 与 f28 消费；替代硬编码档名 | MINOR（新增字段 + 新增方法）→ 通知依赖模块，不阻断；旧调用不受影响 |
| `config_template/governance_mode_preset.presets.json` | 1.0.0 → **1.1.0（MINOR）** | 三档显式补值：常规/指挥 `human_approved`+`true`，狂奔 `preauthorized`+`false`；`review_court_active` 均 true 不变 | 三档期望值成为独立可取的冻结真值源（可与实现同源比对，EC-3 独立性） | 无既有消费方破坏；`defaults.active_mode` 不变 |

**契约测试**：JSON parse + Draft-07 meta；`presets.json ⊂ schema 1.2.0` 三档校验通过；缺失 `decision_source`/`human_approval_required` 归一 `human_approved`/`true`；反例（非法 enum / 非 boolean）精确拒绝。证据 = `test_reports/f26/…`（由 Geass 落盘后补）。

**回滚**：恢复 schema 1.1.0 / pyi 1.1.0 / presets 1.0.0 并撤销本条（保留历史，不删）。
```

---

## 五、应用后必须满足的机判判据（供 Geass 自检 / GN-004 复核）

| # | 判据 | 反事实红先证 |
|---|---|---|
| A1 | `load_preset("指挥档").decision_source == "human_approved"` 且 `human_approval_required is True` | 断言指挥档 `preauthorized` → 应失败 |
| A2 | `load_preset("狂奔档").decision_source == "preauthorized"` 且 `human_approval_required is False` 且 `review_court_active is True` | 断言狂奔档 `human_approved` → 应失败 |
| A3 | `presets.json ⊂ schema 1.2.0` 三档校验通过；缺字段归一出 `human_approved`/`true` | 断言缺字段归一 `false` → 应失败 |
| C1 | `is_human_approval_required("狂奔档") is False`；`("指挥档") is True` | 断言狂奔 `True` → 应失败 |

> 以下为**通道 A**（单测/契约/静态断言）；执行须经 F40 唯一入口适配器（`test_reports/_harness/test_entry_adapter.py`）。
