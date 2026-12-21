# 第五部 Skill 形态

## 5.1 Skill Canvas（四格）

| 画布字段 | 答案 |
|---|---|
| **Trigger / 触发器** | ① 检测到跨支线依赖/越权/交叠（四判据任一）；② 收到协同通知（同纪律信号）；③ 需停手/解冻他支线或请求跨支线动作时。构造期与运行期共用。 |
| **Context / 上下文约束** | 支线树（权威结构）、上级链（路由）、协同锚点（唯一落纸）、停手-共识-解冻、人类端点；不替代单向派活、分支内管理、垂直上报；不动能力。 |
| **Action / 动作执行流** | 检测 → 备锚（先停己方）→ 请示 → 路由（含直接回复出口；贯通至共同上级；上级阻塞走阻塞穿透）→ 停手 → 协商 → 显式共识/裁定 → 各自调整锚点 → 双条件解冻续推。全链同纪律（六张行为卡）。 |
| **Guardrail / 防幻觉护栏** | 无法查证在飞支线 ⇒ 向上查询（不默认无事）；无回应 ⇒ 追请→升级（禁止静默悬挂）；死局/价值/授权缺口 ⇒ 人类（选择题）；锚点先行、证据锚点、原文保真、不代写他方锚点；漏触 ⇒ 登记；**全程不依赖任何机械层**。 |

## 5.2 触发设计（description 定稿候选）

> 当 agent 察觉需要**跨支线协同**——工作依赖他支线机制/结论、变更面越出自身权限、涉共享资源或契约、检测到并行支线在飞且与本支线交叠——**或收到一份协同通知（同纪律信号，指向协同锚点）**时使用。行为纪律：发起方先写协同锚点（MD）再逐级请示；上级判「直接回复或协同」；需协同则路由贯通至共同上级，停住涉事支线在飞工作（执行停手、咨询可用），经锚点异步协商达成**显式逐条共识**（或升级人类裁决）；共识后各支线**各自**调整锚点与计划、**双条件解冻**续推；上级阻塞走**阻塞穿透**。链上所有角色（发起/上级/协调/对方/受影响）均按本技能角色行为卡执行；不静默、不私了、不绕过。**本技能为纯行为纪律，不需要任何机制建设。** 不用于单向任务下达、分支内管理或普通垂直上报。Use when coordinating across parallel workstreams/agent branches: cross-branch dependency, shared-surface contention, in-flight overlap, freeze-consult-consensus convergence, coordination-notice handling, blocked-superior in the chain.

（实现时按 `references/description-four-factor-guide.md`（F1 场景具体性 / F2 用户语言 / F3 边界 / F4 阻塞提醒）终校。）

## 5.3 文件结构（实现时）

```
.trae/skills/cross-branch-coordination/          # 源
  SKILL.md                                        # 协议主体（≈500 行：角色/产物/通知/九步/不变量/六卡/边界/护栏）
  skill-canvas.md                                 # 四格（§5.1 落盘）
  references/
    01_protocol.md                                # 完整协议（第二部全文）
    02_cluster-playbook.md                        # 集群复杂协同预判（第三部）
    03_anchor-template.md                         # 协同锚点模板与纪律（第四部）
    04_stress-test.md                             # 波普尔之剑级压力测试方案（第六部）
    05_case-replay-F20F19.md                      # 金标准案例素材（附录与协同锚点实例摘编）
.opencode/skills/cross-branch-coordination/       # 迁移副本（trae-to-opencode-migration）
```

## 5.4 命名候选

| 候选 | 说明 |
|---|---|
| **`cross-branch-coordination`**（主推） | 直白、与仓内 kebab-case 惯例一致、英文可检索 |
| `branch-coordination-protocol` | 强调"协议" |
| `inter-branch-collaboration` | 强调"协同" |

## 5.5 行为级运行说明（非依赖声明）

- 本技能为**行为级纪律**：执行与判定完全由链上角色 + 人类端点完成；**不需要、也不启用任何机械判读层（含 Madoka 或任何治理引擎）**。
- 两个使用效果**同构**：同一份技能文本（构造期/运行期）；差异只在"手"（通知怎么送、谁能实际停住谁、怎么唤醒）——能力缺失时以行为替代（§1.5）。
- （非依赖备注）系统已有的会话/通知/停手类能力可作为执行手段，**不构成前提**；本技能亦不要求为其新增任何机制。

---

