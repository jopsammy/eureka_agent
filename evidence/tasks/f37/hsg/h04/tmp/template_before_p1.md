# 锚点文档模板（anchor/v1 · 文档级唯一块）

> **归属**：f37/homura-s-gun W1 · H-04（模板 owner）
> **schema 依据**：`test_reports/f37/hsg/h01/draft/anchor.schema.json`（H-01 草案）。本模板**只引用**该路径，**不复制** schema 定义；字段合法性以 schema 为准。
> **scope 真相源**：`modules/模块13_Homura-s-gun锚点契约/core/scopes.yaml`（L-02 唯一真相源）。`scope` 必须能由该注册表解析（含 alias），不得自造。
> **责任边界**：**执行者（agent/subagent）不写锚点**。执行者可起草 claim 提案；**Homura 负责维护、修正、正式化**（I12/I13），GN-004 独立审查；写后必须调用 `anchor_validate`，block 级错误 → 回滚/隔离，不得进入活跃集。

## 一、使用规则

1. **一份文档最多一个 fenced `anchor` 块**；块内 `claims[]` 承载全部声明。不建 sidecar、不建逐锚点文件。
2. **块是机器接口，正文是证据**。结论、验证记录、引用材料写在正文；机器只读块。
3. **`scope` 必填且必须在注册表内**；未知 scope → 拒绝（`S-UNKNOWN-SCOPE`），只能进入隔离区。
4. **`id` 稳定、`generation` 单调**：修正必须新 `generation` + `supersedes` 指向被修正 claim；禁止覆盖写、禁止无声改历史。
5. **`authority` 决定闭合**：`asserted_by` 是「谁说的」，`authority` 是「谁认证的」；闭合类 `authority ∈ {human, gn004}`，`rule_engine` / `系统自动` 永不产生 `SUPPORTED`。
6. **`valid_until` 必填**（seq / 时间 / 依赖哈希三选一或组合）；闭合类不得永久有效。
7. **`evidence` 必须显式可回溯**（文件/事件/测试/裁决 + hash）；无证据只能 `unbacked`，不能 `supported`；禁止自指（不得把 B7 注记/自身注记当证据）。
8. **`provenance`**：`declared`（显式声明，可正式化）| `structured`（结构化适配器）| `heuristic`（正则/模式）| `llm`（LLM 提案）。后两者**只能提案**，不得直接闭合。
9. **`body_hash`**：本文件**剔除整个 `anchor` 块后**正文的 `sha256` 摘要。正文编辑不无故使 claim 过期；块内改写不改变 `body_hash`。

## 二、正文（正文 = 证据/过程，替换本节内容）

> 在此写：任务背景、验证过程、证据引用、审查结论、未闭合项。
> 模板占位符统一用 `<...>`；正式化前必须全部替换为真实值，**禁止保留占位文本**（L-07 占位/模板文本检查）。

- 任务 / checkpoint：
- 证据与复算命令：
- 未闭合项与风险：
- 接续入口：

## 三、声明块（全文唯一，置于文档末尾）

> **schema 依据（说明区引用，不进机器块）**：`test_reports/f37/hsg/h01/draft/anchor.schema.json`。
> 该 schema 顶层 `additionalProperties: false`，顶层仅允许 `schema / scope / claims` 三个字段；**任何额外顶层字段（如 `schema_path`）都会被 L-01 拒绝**（H-01 fixture `invalid_L01_top_extra_field.md` 已固化）。故 schema 路径只写在本节说明与文首，不写入 `anchor` 块。

```anchor
{
  "schema": "anchor/v1",
  "scope": "<registered-scope e.g. f37/homura-s-gun>",
  "claims": [
    {
      "id": "<stable-claim-id>",
      "subject": {
        "kind": "<checkpoint|task|document|artifact|other>",
        "id": "<subject-id>"
      },
      "claim_type": "<closure|evidence|coverage|counter|craft|custom>",
      "asserted_status": "<asserted-status-text>",
      "asserted_by": {
        "kind": "<agent|human|subagent|system>",
        "actor": "<actor-id>"
      },
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:<hex-of-body-excluding-this-anchor-block>",
      "evidence": [
        {
          "kind": "<report|event|test|decision|file|other>",
          "ref": "<repo-relative-path-or-event-id>",
          "hash": "sha256:<hex>"
        }
      ],
      "authority": {
        "kind": "<human|gn004|rule_engine|system_auto|none>",
        "actor": "<authority-actor>",
        "decided_at": "<ISO-8601-date-time>"
      },
      "valid_until": {
        "seq": 0
      },
      "provenance": "declared"
    }
  ]
}
```

### 字段说明（与上方块一一对应）

| 字段 | 说明 |
|---|---|
| `schema` | 固定 `anchor/v1`（discriminator）。schema 定义路径仅在说明区引用（`test_reports/f37/hsg/h01/draft/anchor.schema.json`），**不是**机器块字段。 |
| `scope` | 注册表内的 canonical scope（或可解析 alias）；决定 L-02 与 `cluster_key`。 |
| `claims[].id` | 稳定身份；与 `display_ref` 分离；跨世代不变。 |
| `claims[].subject` | 被断言对象（checkpoint / task / document / artifact / other + id）。 |
| `claims[].claim_type` | 有限枚举：`closure/evidence/coverage/counter/craft/custom`；新类型须注册适配器 + 谓词表项。 |
| `claims[].asserted_status` | 声明内容本身（如「已闭合」「未闭合」「当前不可判定」）。 |
| `claims[].asserted_by` | 断言者（agent/human/subagent/system）；不决定权威。 |
| `claims[].generation` | 修正代数；同 `(id, generation)` 不可变。 |
| `claims[].supersedes` | 被本 claim 取代的前一 claim id；跨 scope 覆盖必须显式填写且 generation 递增。 |
| `claims[].status` | claim 生命周期状态（`declared/active/closed/reopened/superseded/retracted/archived/quarantined/unverified`）。 |
| `claims[].body_hash` | 剔除 anchor 块后的正文哈希（见使用规则 9）。 |
| `claims[].evidence` | 显式证据引用 + hash；绑定 witness 的输入。 |
| `claims[].authority` | 认证者与裁决时间（`human/gn004/rule_engine/system_auto/none`）；闭合类必须 human/gn004。 |
| `claims[].valid_until` | 时效/范围（seq / time / dependency 至少一项）；闭合类不得永久。 |
| `claims[].provenance` | 声明来源等级；`heuristic/llm` 只提案。 |

## 四、正式化清单（Homura 执行）

- [ ] `scope` 在注册表内（L-02 通过），且不是 `deprecated`。
- [ ] 所有占位符已替换；无模板/占位文本（L-07）。
- [ ] `generation` / `supersedes` 合法且跨 scope 覆盖显式（L-06 + `S-CROSS-OVERRIDE`）。
- [ ] 闭合类 `authority ∈ {human, gn004}`（L-04）且有 `valid_until`（L-05）。
- [ ] `evidence` 存在且 hash 匹配（L-03）；无自指（L-08）。
- [ ] 写后调用 `anchor_validate`，block 级错误已隔离/回滚。
- [ ] 声明块对信号 API 可见；无隐藏状态。
