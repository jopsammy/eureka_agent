# f26-Q1 · s0601 契约变更包：指挥=人类批准 / 疯狂=预授权（四表面语义分离）

> **性质**：s0601 变更**材料包**（不落 `public/`）。由 W2-C 静态产出，交 **Geass / 人类** 走 s0601 MINOR 或 `governance_submit(contract)`。**本文件不写 `public/**`、不写 `current-note`、不跑 live。**
> **人类裁决依据**：`DECISION_ALIGNMENT.md` §2.3 f26-Q1（D）；`volume_03_alignment.md §二 f26-Q1`；`S5_REPLAN_v2.md` 首屏 #9 / W0-11 / W2-C；`AGENTS.md` §3.2 / §4.5 / §4.12。
> **一句话**：治理在岗 ≠ 人类批准；疯狂档=人类**预授权**（语义上**不等于**人类批准）。本包把「治理在岗（review_court_active）」与「决策来源（decision_source）」拆成两个正交表达，并在 U7 / U1 / U3 / prompt 四处落地。
> **状态**：**包已备 / 未提交 / 未审批 / 未落盘**。public 字节零改动。

---

## 〇、现状基线（2026-11-08 只读核对）

| 表面 | 文件 / 位置 | 现状 | 缺口 |
|---|---|---|---|
| **U7 schema** | `public/config_template/governance_mode_preset.schema.json` 1.1.0（4190B，SHA `779E60B9…C82A`） | `mode_preset` 7 字段：`mode_name / ec7_enabled / permission_default / auto_continue / review_court_active / description / self_compaction_exposed` | **无**「决策来源」字段；`review_court_active` 只表达治理在岗 |
| **U7 pyi** | `public/interface_stub/U7_mode_configurator.pyi` 1.1.0（2783B，SHA `AF8D156F…11D9`） | `RulesetPreset` 7 字段；`U3Strategy` 5 字段；`load_preset` / `self_compaction_gate` / `compile_to_u3_strategy` | **无** `decision_source` / `human_approval_required` |
| **U7 presets** | `public/config_template/governance_mode_preset.presets.json` 1.0.0（1576B，SHA `08BA1AB7…616F`） | 三档实例；三档 `review_court_active=true` | 三档**未**区分「人类批准 vs 预授权」 |
| **U7 实现** | `modules/模块7_档位配置器/u7_mode_configurator.py` | 7 字段 dataclass；`DISPLAY_TO_PRESET` / `TIER_TO_PRESET` 单点 | 同上 |
| **U1 事件** | `public/schema/governance_event_log/governance_event_log.schema.json` 1.1.0 | `source` enum = `人类裁决 / 规则引擎 / GN-004 / 系统自动`；`rationale` 自由文本 | 疯狂预授权现用 `source=规则引擎` + `rationale` 前缀 `【疯狂档预授权】`（**未冒充人类裁决**，但非结构化字段） |
| **U1 落账** | `modules/模块0_核适配层/u0_governance_consumer.py` L1735-1766 | 疯狂档 `actor=madness_preauthorized` → `_decision_source_for_actor()` 映射 `规则引擎`；rationale 前缀 `【疯狂档预授权】` | 语义可区分，但依赖字符串前缀 |
| **U3 策略** | `modules/模块3_控制面闸门/u7_mode_runtime.py` | `U3StrategyView` 5 字段 + `mode_name`；`is_auto_continue_enabled` / `is_review_court_active` | **无** `is_human_approval_required`；`madoka_orchestrator.is_human_review_required` 仍**硬编码** `MADNESS_MODE_NAME` |
| **U3 编排** | `modules/模块3_控制面闸门/madoka_orchestrator.py` L44-46 / L272-300 | `mode_name == "狂奔档" → is_human_review_required=False` | 硬编码档位名，未消费策略字段；与「档位可扩展」违约 |
| **prompt 段** | `modules/模块0_核适配层/prompt_segments/command_discipline.py` | 指挥段：设计分叉请示人类；疯狂段：自主裁决 / 不 question / 预授权（§8 有「视作人类预授权」） | **缺**显式句「预授权 ≠ 人类批准」「不得把预授权表述为人类批准」 |

> **结论**：四处当前**行为上大体可分**（疯狂不投人类卡、U1 用规则引擎 + 前缀、prompt 有预授权表述），但**契约层无正交字段、U3 编排硬编码档位名、prompt 无禁止误表述句**——不满足「可被机械校验地分离」。本包补齐。

---

## 一、变更设计（两字段正交）

### 1.1 语义模型（冻结）

| 维度 | 字段 | 取值 | 含义 |
|---|---|---|---|
| **治理是否在岗** | `review_court_active` | 恒 `true`（三档） | GN-004 审查庭在岗做收敛性检查；**与本包无关，不改** |
| **决策来源** | `decision_source` | `human_approved` / `preauthorized` | human_approved = 受治理裁决由**人类批准路径**产生；preauthorized = 人类**预授权**（疯狂档），**语义上不等于人类批准** |
| **是否需人类批准** | `human_approval_required` | `bool` | 该档受治理裁决点是否必须经人类批准；疯狂 `false`，常规/指挥 `true` |

**正交关系**：`review_court_active=true`（治理在岗）**可以**与 `human_approval_required=false`（预授权）并存——这正是疯狂档的语义。**不得**把 `preauthorized` 渲染成 `human_approved`。

### 1.2 三档取值（冻结）

| 档 | `review_court_active` | `decision_source` | `human_approval_required` |
|---|---|---|---|
| 常规档（贤者） | true | `human_approved` | true |
| 指挥档 | true | `human_approved` | true |
| 狂奔档（疯狂） | true | `preauthorized` | false |

---

## 二、四表面变更（patch 级，未应用）

### 2.1 表面① U7 schema（`governance_mode_preset.schema.json` 1.1.0→1.2.0，MINOR）

在 `definitions.mode_preset.properties` **新增两个可选字段**（给 `default`，保持向后兼容）：

```jsonc
"decision_source": {
  "type": "string",
  "enum": ["human_approved", "preauthorized"],
  "default": "human_approved",
  "description": "该档位治理裁决的决策来源：human_approved=人类批准路径；preauthorized=人类预授权（疯狂档），语义上不等于人类批准。与 review_court_active 正交——后者表示治理在岗。"
},
"human_approval_required": {
  "type": "boolean",
  "default": true,
  "description": "该档位受治理裁决点是否必须经人类批准：常规档/指挥档 true；狂奔档 false（人类预授权）。缺失按 true 归一（保守）。"
}
```

- `required` **不**新增（可选 + 默认，避免 MAJOR）；但 presets 实例全部显式写值。
- `@version` 1.1.0→1.2.0；`$comment` 追加语义分离说明。

### 2.2 表面① U7 pyi（`U7_mode_configurator.pyi` 1.1.0→1.2.0，MINOR）

```python
class RulesetPreset:
    # ...现有 7 字段...
    self_compaction_exposed: bool
    decision_source: Literal["human_approved", "preauthorized"]   # 新增（缺失归一 human_approved）
    human_approval_required: bool                                 # 新增（缺失归一 True）

class U3Strategy:
    # ...现有 5 字段...
    review_court_active: bool
    decision_source: Literal["human_approved", "preauthorized"]   # 新增
    human_approval_required: bool                                 # 新增

def is_human_approval_required(mode_name: str) -> bool:
    """该档是否必须经人类批准（与 RulesetPreset.human_approval_required 同源；疯狂档 False）。
    Raises: PresetNotFoundError: 未定义档或未装载。
    """
    ...
```

> `load_preset` 归一义务：缺失 `decision_source` → `human_approved`；缺失 `human_approval_required` → `True`。

### 2.3 表面① U7 presets（`governance_mode_preset.presets.json` 1.0.0→1.1.0）

三档各追加两字段：

```jsonc
"常规档": { ..., "review_court_active": true, "decision_source": "human_approved", "human_approval_required": true },
"指挥档": { ..., "review_court_active": true, "decision_source": "human_approved", "human_approval_required": true },
"狂奔档": { ..., "review_court_active": true, "decision_source": "preauthorized", "human_approval_required": false }
```

### 2.4 表面② U1 事件（`governance_event_log.schema.json` 1.1.0→1.2.0，MINOR；**二选一**）

- **方案 A（推荐，最小）**：**不改 U1 schema**。沿用现行 `source=规则引擎` + `rationale` 前缀 `【疯狂档预授权】`（已由 `u0_governance_consumer` 落账、e22/u0 测试钉定）。仅新增**代码常量**与**测试断言**：`MADNESS_PREAUTH_RATIONALE_PREFIX = "【疯狂档预授权】"`；断言「疯狂自动批准事件 source≠人类裁决」。
- **方案 B（结构化，可选）**：在事件 schema 追加**可选**字段：
  ```jsonc
  "decision_source": { "type": "string", "enum": ["human_approved", "preauthorized"],
    "description": "仅治理裁决类事件：human_approved=人类批准产生；preauthorized=人类预授权产生（≠人类批准）。缺失=非该二类。" }
  ```
  疯狂事件写 `preauthorized`；指挥/常规人类批准写 `human_approved`。此为 s0601 MINOR，`additionalProperties` 需允许。

> **建议 A**：Q1 的人类原话只要求「语义可分离、不把预授权渲染成人类批准」；现行前缀已满足，结构化字段可作为后续增强，避免本轮扩大 public 面。

### 2.5 表面③ U3 策略（`u7_mode_runtime.py`，代码；消费 pyi 新字段）

```python
@dataclass(frozen=True)
class U3StrategyView:
    default_reply: str
    ec7_enabled: bool
    auto_continue: bool
    review_court_active: bool
    decision_source: str = "human_approved"      # 新增
    human_approval_required: bool = True         # 新增
    mode_name: Optional[str] = None

def is_human_approval_required() -> bool:
    """当前策略是否必须经人类批准（未应用时 True=保守）。"""
    return True if _STRATEGY is None else _STRATEGY.human_approval_required
```

`coerce_strategy` 读取两字段（缺失默认 `human_approved` / `True`）；`apply_strategy` 透传。**U3 编排改为消费策略**：

```python
# madoka_orchestrator.is_human_review_required(payload, mode_name=None, strategy=None)
# 优先 strategy.human_approval_required；无 strategy 时回落 mode_name == MADNESS_MODE_NAME（向后兼容）
```

> 这样疯狂档的 `False` 来自**契约字段**而非硬编码档名；新增档位只需给值，无需改编排代码。

### 2.6 表面④ prompt（`command_discipline.py`，代码）

- **指挥段**加一句：`本档决策来源 = 人类批准：受治理裁决点（设计分叉）须经人类批准；不得把「自主执行」表述为「已获人类预授权」。`
- **疯狂段**加一句：`本档决策来源 = 人类预授权（≠人类批准）：治理在岗（review_court_active=true），但人类裁决环节关闭；任何汇报/日志/事件不得把预授权写成「人类批准」，统一以「预授权」表述。`
- 段文本为**代码资产**（非 public），随 WP9 段栈测试钉定。

---

## 三、契约元数据（交 Geass / 人类）

| 项 | 内容 |
|---|---|
| **变更类型** | s0601 **MINOR**（新增可选字段 + 实例补值；无删除/无类型变更/无必填反转） |
| **semver** | schema 1.1.0→**1.2.0**；pyi 1.1.0→**1.2.0**；presets 1.0.0→**1.1.0**；CHANGELOG 追加 1.2.0 节 |
| **影响面** | f26 WP1/WP2/WP9；f28 WP1 读 `U3Strategy`；U3 编排 `madoka_orchestrator`；U1 落账 rationale 前缀（方案 A 不改码）；无外部消费者 |
| **迁移** | 配置实例未写新字段时归一 `human_approved` / `true`（= 现行常规/指挥语义）；疯狂档实例须显式 `preauthorized/false` |
| **风险** | 低：U7 仅 f26 消费；U3 `coerce_strategy` 默认值保持旧行为；U1 方案 A 字节不变 |
| **回退** | public 未改前零风险；改后回退 = 恢复 1.1.0 三文件 + CHANGELOG 标注 |
| **排除的替代** | ① 用 `permission_default=allow` 冒充「人类批准」（语义错误，否决）；② 用 `review_court_active=false` 表达预授权（会关治理，否决）；③ 仅 prompt 表述无契约字段（不可机械校验，否决）；④ 新增档位名硬编码到编排（违约，否决） |

---

## 四、四表面验收判据（可机判 / 可红先证）

| # | 表面 | 判据 | 红先证（反事实 → 期望失败） |
|---|---|---|---|
| **A1** | U7 | `load_preset("指挥档").decision_source == "human_approved"` 且 `human_approval_required is True` | 断言指挥档 `preauthorized` → 应失败 |
| **A2** | U7 | `load_preset("狂奔档").decision_source == "preauthorized"` 且 `human_approval_required is False` 且 `review_court_active is True` | 断言狂奔档 `human_approved` → 应失败 |
| **A3** | U7 | schema 校验 presets 三档通过；缺失字段归一正确（构造缺字段样本） | 断言缺字段归一 `false` → 应失败 |
| **B1** | U1 | 疯狂自动批准事件 `source != 人类裁决` 且 `rationale` 含 `【疯狂档预授权】` | 断言 source=人类裁决 → 应失败 |
| **B2** | U1 | 指挥/常规人类批准事件 `source == 人类裁决` | 断言 `规则引擎` → 应失败 |
| **C1** | U3 | `compile_mode("狂奔档").human_approval_required is False`；`is_human_approval_required() is False` | 断言 `True` → 应失败 |
| **C2** | U3 | `madoka_orchestrator.is_human_review_required(contract_payload, strategy=madness_view) is False`；command_view → `True` | 断言 command `False` → 应失败 |
| **D1** | prompt | command 段含「决策来源 = 人类批准」；madness 段含「预授权（≠人类批准）」 | 断言 madness 段含「人类批准」正向句 → 应失败 |
| **E1** | 全局 | 全仓检索无「预授权 … 人类批准」等同渲染（排除「≠人类批准」否定式） | 断言存在正向等同 → 应失败 |

> 以上均为**通道 A**（单测/契约/静态断言）；执行须经 F40 唯一入口适配器（`test_reports/_harness/test_entry_adapter.py`）。**本波不执行。**

---

## 五、待办与边界

- **需人类/Geass**：批准 s0601 MINOR；由 Geass 落盘四文件（schema/pyi/presets/CHANGELOG）+ 更新 `public/schema/CHANGELOG.md`。**W2-C 不写 public。**
- **需 token**：无（U7 改动全在 public，需 Geass 单通道；prompt/U3 代码改动属 f26 区段，W4 实现时按 TK-2 令牌）。
- **未决**：U1 方案 A/B 之二选一（建议 A）；`human_approval_required` 是否也用于 GN-004 派发判据（当前仅编排豁免判据）。
- **不宣称**：本包不宣称 Q1 闭合、V3 闭合、f26 闭合；包未提交即未执行。
