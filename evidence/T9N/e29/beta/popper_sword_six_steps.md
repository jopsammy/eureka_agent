# T9-N6a / E29-β · 波普尔之剑六步留痕（popper-sword-coding）

> 第一动作 = 显式调用 Skill `popper-sword-coding`。
> 本批最大假闭合风险 = **「自己造观测面 → 用自己的观测面自证能定根因」**（自证循环）。
> 硬约束应答：**新观测面的真值必须与被观测对象的独立第三方证据交叉**（核 `opencode.log` / `submission_events.jsonl` / `agents.db` / 核 4096 `/event` 原始流 / bridge.log / CDP DOM），**不得只用新导出包自证**。

## 对端两问（入口判别）

1. 对端是**同一输入必得同一输出**的确定性机制（blackbox 导出链：CDP invoke → orchestrator 组装 → 脱敏 → 落盘）？ 是。
2. 其**决策点内部不可直接读出**（导出包/事件流是黑盒；「观测面是否携带真值」不能靠读导出代码断言，须用独立源观测）？ 是。
→ 属 popper-sword-coding 域（确定性机制对端）。

## ① 定标尺 → 三选一不变量（coding 断言句式）

- **(a) 自愈**：「在 1 次真实回合后 N=200s 窗口内，`turnTrace.turns` 应收敛到非空且末回合 `promptAdmittedAtMs` 非空」。
- **(b) 失败关闭**：「若上游事件流不含该事件类型，`turnTrace` 必须显式为空**且**独立源（核原始流）同样无该事件——显式空可接受，静默伪绿不可」。
- **(c) 对账收口**：「`turnTrace` 读数与独立源（核 4096 `/event` 原始类型直方图）一致」。

窗口常量标定：N=200s = 核首启 ~25s + 模型响应窗（承 T9-N3/E25 实测 30–150s）× 安全余量。

**反模式（判 FAIL）**：观测面在真实回合后恒空，而单元测试因**合成注入**该事件类型而全绿 = **假闭合**。

## ② 布探针 → 观测面与参照通道

| 观测面 | 采什么 | 本次用途 |
|---|---|---|
| 新导出包 `turnTrace` | 回合环 turns/admitted/prompted | 被测（新观测面） |
| CDP `getSnapshot` | 活 snapshot.turnTrace | 交叉（同源活读） |
| **核 4096 `/event` 原始流** | raw socket 事件类型直方图 | **独立反查源（判对端）** |
| bridge `/api/event` | raw socket（tap 上游） | 独立反查（中继面） |
| agents.db sessions 表 | parent_session_id 子行 | 独立反查（#6） |

参照通道 = 期望终态（回合后 turnTrace 非空）**+** 独立反查源（核原始流）。

## ③ 证据勘察 → 假设先行 + file:line

假设（拿到证据前禁止写修复）：
- H1（设计预期）turnTrace 正常产出 → **证伪**（实测 turns=[]）。
- H2 导出链丢了 prompt 事件 → **证伪**（`eventTail` 亦无任何 prompt 事件，非导出裁剪）。
- H3 上游不含该事件类型 → **证实**（核 4096 `/event` 原始流一次真实回合仅发 V1 模型：`message.updated/message.part.updated/session.status/session.idle`，**无 `session.next.prompt.admitted` / `session.next.prompted`**）。
- H4 提示未真正产生回合 → **证伪**（`eventTail` 实测 `session.next.step.ended tokens=183/5`，回合真实发生）。
- H5 事件名带 `.1` 后缀不匹配 → **部分**（原始流 `.1` 与非 `.1` 皆无）。

file:line 定位：
- `modules/模块10_黑盒真相感知/src/shared/eventPolicy.ts:98,102`（milestone 分支：prompt.admitted/prompted）；
- `modules/模块10_黑盒真相感知/src/collector/orchestrator.ts:354,358`（`trackTurn` 以这两个类型为键开/接回合）；
- `modules/模块0_核适配层/u0_kernel_adapter.py:1183`（`_map_v1_event`：V1→旧模型映射，`session.status/session.idle/message.part.*` 有映射，**无 prompt 事件合成**）；
- `cherry-studio-v1.9/src/main/services/blackbox/index.ts:255`（`globalEventStream.tap` 消费 U0 归一后的旧模型流）。

## ④ 注入设计 → 手法库选型

- **手法 2（await 窗口内事件注入）近构**：在真实回合时窗内以独立 raw socket 订阅核 `/event`，观察上游是否投递该事件（探头=类型直方图；结构性触发=真实回合）。
- **手法 7（变因对照/消融）**：复核前 subagent 的消融还原——`eventPolicy.ts`/`orchestrator.ts`/`handlers.ts`/`export.ts`/`watcherHostClient.ts` SHA256 与声称修复态逐一吻合（D47DBB19…/C850605B…/2F0C4194…/F249A385…/A36B87CB…），无 ABLATION 残留。

## ⑤ 先红 + 归因锚（三件套）

```yaml
red_attribution_anchor:
  defect_stack:    # ① 断言失败（活测级）
    - "live: turnTrace.turns=[] 而回合真实发生（step.ended tokens=183/5）"
  log_line:        # ② 系统侧可观测
    - "kernel_turn_probe.json: 核 /event 原始类型直方图={server.connected, message.updated×6, message.part.updated×5, session.updated×3, session.status×4, session.diff×2, message.part.delta×3, session.idle×1}——无任何 prompt 类型"
  state_snapshot:  # ③ 注入前后对照
    - "注入前 turnTrace.count=0；注入（真实提示词）后仍 0；同一回合 eventTail 已含 step.ended/session.status（证回合真发生）"
  attribution_argument:
    - "本红的触发路径 = u0_kernel_adapter.py:1183 的 _map_v1_event 未对 V1 事件合成 prompt-admitted/prompted，致 orchestrator.ts:354/358 的 trackTurn 键永不命中；三件套共同排除『测试/注入自身缺陷』与『导出链裁剪』两种解释"
```

归因二次验证（共识制）：换视角复核——「这确实来自上游事件模型缺失吗？」→ 核原始流（不经任何产品代码）直证无该事件类型，排除导出链嫌疑。

## ⑥ 收口验证 → 永久回归资产

- **修复不在本批白名单**（U0=模块0，非本批触点）→ 按 fallback 登记为**未闭合/能力边界**，**不得静默转绿**。
- `e29beta.test.ts` 保持绿，但**仅证明单元级合成路径**——已在变更档显式标注「live 未达」（防二次假闭合）。
- **新回归资产候选**：live MDLT「真实回合后 turnTrace 非空」；登记为 E24（T9-N7）前置门。

## ⑦ 出口：新域候选

- 新判据句式：**「自造观测面的真值必须以独立源交叉；观测面恒空而单元测试绿 = 假闭合」**——建议回链骨架，供「观测面自身可信性」类审计复用。

## 前次（E29-α）与本批（E29-β）判据差异（任务硬要求）

| | E29-α | E29-β（本批） |
|---|---|---|
| 新增观测面 | P0 三面（rendererProbe / M8 / pendingList·delegation） | P1+P2（turnTrace / 丢弃语义 / roots 对照 / 环形落盘 / app.log 尾 / apiPort·apiHost） |
| 独立源交叉 | `pendingList` ↔ 账本尾部（`ledger/44 §C` 已做）；rendererProbe/M8 未与 DOM 独立交叉 | **本批对 turnTrace 做了独立源交叉（核原始流），暴露出 P0-B/P1-A 从未交叉** |
| 判据性质 | 「面在场 + 值非空」即判绿（自证式） | **「值在场」+「独立源也应有」双条件**——正是该强化暴露了 turnTrace 恒空 |
| 结论差异 | α 三面判「能定根因」 | β 的 turnTrace 判「**不能定根因**」（结构空）——α 的判据方法本身即含自证循环风险，本批判据已纠正 |

**核心教训（自证循环的实证）**：E29-α/β 的单元测试都以**合成注入** `session.next.prompt.admitted` 为输入，故永远绿；但真实数据流（核 V1 模型）从不含该类型。**若不引入独立源交叉，本缺陷必被声明为「已闭合」**——这正是本批要防的假闭合，且已实证发生。
