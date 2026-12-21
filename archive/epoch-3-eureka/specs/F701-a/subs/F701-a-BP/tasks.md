# F701-a-BP · 执行面（tasks.md）

> **共用** `checklist.md` / `../../topology.md`；本文件只列 BP 工作包。
> **用途**：无上下文 subagent 可直接按本文件开工；先过前置门，再按 BP-1→BP-8 执行；不得改主文件或其他子支线。
> **计量**：工程点；不用人类天数。

## 一、前置门（未过不得开工）

| # | 门 | 判据 | 未过动作 |
|---|---|---|---|
| G-1 | 四锚已读 | 主 `spec/topology/tasks/checklist` + 本子支线三件原文已读；note 记录 | `BLOCKED(read)` |
| G-2 | TX 契约 | `TerminalEvent`/`TerminalView`/`confirmedAt` 契约已冻结；草案边界只允许设计/测试桩，产品码须冻结 | `BLOCKED(tx_contract)` |
| G-3 | V3 | D1–D5 记录在案；默认方案确认（list/children 直连核；AEP 不暴露；permission/question 旧面 + 501；原生 additive；compat 默认） | `BLOCKED(v3)` |
| G-4 | CP1 写面 | U0/桥实现文件、测试文件、证据目录逐文件登记；public 仅 s0601 | `BLOCKED(cp1)` |
| G-5 | 开关 | `EUREKA_BRIDGE_SEMANTICS=compat|native` 存在；默认 compat；回退可用 | `BLOCKED(flag)` |
| G-6 | 唯一测试入口 | `test_reports/_harness/test_entry_adapter.py` 可用；九件套证据目录就绪 | `BLOCKED(f40)` |
| G-7 | AD-1 | 每个 BP 点已写“服务 FC-BP-* + 用户可观测结果 + 意图对齐问题答”；见 spec §6.9 | `BLOCKED(ad1)` |
| G-8 | 接口表 | BP 侧列已对齐 `terminal_event_id/seq/confirmed_at/reason/scope` 与 nullable/reason | `BLOCKED(interface)` |

## 二、工作包（保留 BP-1..BP-8）

| 点 | 内容 | 子任务 | 判据 | 证据 |
|---|---|---|---|---|
| `BP-1` | 兼容/原生映射表 + 字段不丢规则 + **V3 事件契约/侧门/AEP 裁决出口** | 1. 列全核字段；2. 逐字段处置；3. 事件类型契约；4. 空值/版本/错误语义；5. V3 记录；6. golden samples | FC-BP-1 | `test_reports/f701a/bp/mapping/**`、`bp/v3/**` |
| `BP-2` | `/api/session/{id}/state` 透传 | 1. 路由；2. 字段规范化；3. 错误/超时；4. 读一致性；5. 契约测试 | FC-BP-2 | `test_reports/f701a/bp/state/**` |
| `BP-3` | terminal 字段（reason/event_id/seq/confirmed_at）不丢 | 1. 原生 envelope；2. 兼容 `session.idle`+terminal additive；3. U0 `session.idle` 映射修复；4. accepted≠confirmed；5. 无 post-terminal | FC-BP-3 | `test_reports/f701a/bp/terminal/**` |
| `BP-4` | SSE replay（id/Last-Event-ID/after_seq） | 1. `id:`/`event:`/`data:` 帧；2. 单会话 replay；3. 断流重连；4. 全局流边界；5. 幂等/超时 | FC-BP-4 | `test_reports/f701a/bp/sse/**` |
| `BP-5` | message `after_seq&limit` | 1. 原生对象；2. 严格大于；3. limit/cursor；4. 兼容数组保留 seq/role；5. 空/超时区分 | FC-BP-5 | `test_reports/f701a/bp/message/**` |
| `BP-6` | active set / 单会话 state 替代全量 status | 1. active 路由；2. 核 list/active 派生；3. observed_at/stale；4. 旧 status 同源；5. 三态测试 | FC-BP-6 | `test_reports/f701a/bp/active_set/**` |
| `BP-7` | 兼容回归 | 1. 旧事件序列；2. 文本不重复；3. tool 帧齐；4. 旧消息数组；5. 旧门控 | FC-BP-7 | `test_reports/f701a/bp/compat/**` |
| `BP-8` | 无双真相对账 + 侧门/AEP `[V]` | 1. 三方对账；2. 无双写扫描；3. 缓存审计；4. 冲突升级；5. AEP/侧门结论 | FC-BP-8 | `test_reports/f701a/bp/truth_audit/**` |

> 勾选至多表示动作完成；闭合须 `checklist.md` 证据。

## 三、[P] 组（保留原组名，可复算）

| 组 | 成员 | 并行依据 |
|---|---|---|
| `P-BP-1` | `BP-1` | 映射表；TX 契约后、V3 前/内 |
| `P-BP-2` | `BP-2` + `BP-3` | state/terminal 文件隔离；共享映射表只读 |
| `P-BP-3` | `BP-4` + `BP-5` + `BP-6` | SSE/message/active set 文件隔离；可并行 |
| `P-BP-4` | `BP-7` + `BP-8` | 兼容/对账；依赖前三点 |

**调度约束**：`BP-1` 必须先于 `BP-2..8`；`BP-3` 的 U0 映射修改与 `BP-2` 若同文件，必须串行令牌；`BP-4/5/6` 不共写同一文件；`BP-7/8` 只读实现/写证据。

## 四、BP-1..BP-8 七项 brief（可直接派发）

### BP-1 映射表 + V3

```yaml
角色: 叶（映射 owner）
边界: 只写映射模块/文档/测试；不改 TX/IS/核；不改 public
交付物: 机器可读映射表；事件类型契约；V3 记录；golden samples
消费者: BP-2..8、IS、INT、GN-004
验收: FC-BP-1 全子判据；UNCLASSIFIED=0；V3 记录在案
失败回退: V3 未过 → 冻结草案；冲突 → PL/V3
拓扑依赖: TX 契约后；先于 BP-2/3；与 IS 文件隔离
成本窗口: 1 工程点；1–2 上下文窗；测试经 F40 ≤5min
```

### BP-2 `/state`

```yaml
角色: 叶
边界: 只写 U0/桥 state 路由 + 测试；不写核
交付物: /api/session/{id}/state；字段规范化；错误/超时；契约测试
消费者: IS、INT、原生观测面
验收: FC-BP-2 全子判据；state 五值 + terminal.status 五态；404/503/502/504；读一致性
失败回退: 关闭 native state；compat 不变
拓扑依赖: BP-1；可与 BP-3 并行；同文件需令牌
成本窗口: 1 工程点；≤1 上下文窗；F40
```

### BP-3 terminal

```yaml
角色: 叶
边界: 只写 terminal 投影/兼容 additive + U0 映射修复 + 测试；不改 TX 终止语义
交付物: 原生 envelope；兼容 session.idle + terminal 对象；confirmed_at 派生；U0 映射修复
消费者: 旧消费者、IS、INT
验收: FC-BP-3 全子判据；字段逐项；无 post-terminal；accepted≠confirmed
失败回退: 回退 compat（不暴露原生 terminal）；旧语义不变
拓扑依赖: BP-1；可与 BP-2 并行；U0 修改需 CP1 令牌
成本窗口: 1 工程点；≤1 上下文窗；F40
```

### BP-4 SSE replay

```yaml
角色: 叶
边界: 只写 SSE 路由/帧/重连 + 测试；不写核
交付物: id/event/data 帧；单会话 Last-Event-ID/after_seq；断流重连；全局流降级
消费者: 旧消费者（id 行可忽略）、新消费者、INT
验收: FC-BP-4 全子判据；无漏/无重；全局流显式
失败回退: 仅实时流（标 degraded=no_replay）
拓扑依赖: BP-1；可与 BP-5/6 并行
成本窗口: 1 工程点；≤1 上下文窗；F40
```

### BP-5 message after_seq

```yaml
角色: 叶
边界: 只写 message 路由/投影 + 测试
交付物: 原生 {session_id,messages,next_cursor}；after_seq&limit；兼容数组；空/超时区分
消费者: 旧消费者、新消费者、INT
验收: FC-BP-5 全子判据；严格大于；无重复；空=confirmed-empty
失败回退: 回退全量读取；标 degraded=no_after_seq
拓扑依赖: BP-1；可与 BP-4/6 并行
成本窗口: 1 工程点；≤1 上下文窗；F40
```

### BP-6 active set

```yaml
角色: 叶
边界: 只写 active set 路由/派生 + 测试；不建第二集合
交付物: /api/session/active 或等价；source=kernel/observed_at/stale；旧 status 同源
消费者: UI 门控、IS、INT
验收: FC-BP-6 全子判据；三态；terminal 消失；无第二表
失败回退: 回退旧 /api/session/status；标 degraded
拓扑依赖: BP-1；可与 BP-4/5 并行
成本窗口: 1 工程点；≤1 上下文窗；F40
```

### BP-7 兼容回归

```yaml
角色: 叶
边界: 只写兼容测试/证据；不改旧消费者
交付物: 旧事件序列/文本/tool/消息/门控回归
消费者: INT、人类
验收: FC-BP-7 全子判据；旧路径全过
失败回退: 回退 compat；native 关闭
拓扑依赖: BP-2..6 后；可与 BP-8 并行
成本窗口: 1 工程点；≤1 上下文窗；F40
```

### BP-8 无双真相对账

```yaml
角色: 叶
边界: 只写对账/审计/证据 + 桥侧冲突升级（additive `_bp8_*` / tracker conflict 分支；不改核；`_ROUTES`/`_BP2_NATIVE_ROUTES` 冻结表不动；CP1 级写面）
交付物: 三方对账表；无双写扫描；缓存审计；冲突升级；AEP/侧门结论
消费者: PL、INT、GN-004、人类
验收: FC-BP-8 全子判据；K2C=0；无第二表；冲突有升级
失败回退: 冻结 native；保留 compat；PL/V3
拓扑依赖: BP-7 后；INT 前
成本窗口: 1 工程点；≤1 上下文窗；F40
```

## 五、执行顺序与门

```text
G-1..G-6
  → BP-1（映射表冻结 + V3）
  → BP-2 ∥ BP-3
  → BP-4 ∥ BP-5 ∥ BP-6
  → BP-7 ∥ BP-8
  → 汇报（不宣称闭合）
```

- **先 V3 再实现**：V3 未过只做 BP-1 草案/测试桩。
- **兼容模式回退**：任何 native 组件失败 → `EUREKA_BRIDGE_SEMANTICS=compat`；旧语义不变。
- **AD 门**：开工前 AD-1；每个检查点 AD-2（N1–N8）；每次交付前 AD-3（单一真相对账）；每次优化后 AD-4（用户可观测结果）；硬触发 AD-5 停手。
- **不越级**：BP 完成只报 BP 状态；F701-a 全局闭合由 INT + R14 决定；BP 不写 `final/**` 最终报告。

## 六、写面 / CP1 白名单（实现前登记）

> 本表是**登记模板**，不是授权本身；CP1 由 PL/主线程逐文件确认后生效。未列名 = 不可写。

| 类别 | 候选路径（逐文件确认） | 允许 | 备注 |
|---|---|---|---|
| U0 适配 | `modules/模块0_核适配层/u0_kernel_adapter.py` | 条件 | 仅 state/terminal/replay/message/active set 相关函数；需 CP1 |
| 桥路由 | `modules/模块0_核适配层/u0_http_bridge.py` | 条件 | 仅新增/修改 BP 路由与投影；需 CP1 |
| 桥投影 | 新建 BP 投影模块（若 CP1 批准） | 条件 | 纯函数；不持久化 |
| 测试 | `modules/模块0_核适配层/test_u0_*.py` / `test_reports/f701a/bp/**` | 是 | 测试代码也是代码；需时间墙 |
| public | `public/interface_stub/U0_kernel_adapter.pyi`、`public/schema/**` | 仅 s0601+V3 | 不得直写；BP-1 只提案 |
| 禁止 | `.eureka/.anchors/**`、rules、`AGENTS.md`、`current-note.md`、其他子支线、核/readmodel | 否 | 越界即停 |

## 七、验证矩阵（执行清单）

| # | 场景 | 输入/装置 | 机判 | 证据 |
|---|---|---|---|---|
| V-1 | 旧/新核 A/B | 旧 opencode + F701；同 prompt/terminal | 事件类型序列；terminal 字段；无重复 | `bp/ab/**` |
| V-2 | 断流重连 | 单会话 SSE 断在 seq N；Last-Event-ID 重连 | 无漏/无重；seq 单调 | `bp/sse/**` |
| V-3 | 全局 replay 边界 | 无 session_id + Last-Event-ID | 显式 `global_unsupported`；不假绿 | `bp/sse/global/**` |
| V-4 | 字段不丢 | golden event/state/message | 处置全覆盖；UNCLASSIFIED=0 | `bp/mapping/**` |
| V-5 | terminal 字段 | 终止 + state + event | reason/event_id/seq/confirmed_at 全；accepted≠confirmed | `bp/terminal/**` |
| V-6 | active set | idle/busy/terminal 三会话 | active={busy}；terminal 消失；stale | `bp/active_set/**` |
| V-7 | 增量读 | after_seq -1/0/N；limit 1/50/200 | 严格大于；无重复；空=confirmed-empty | `bp/message/**` |
| V-8 | 无双真相 | 核/桥/旧消费者对账 | K2C=0；无第二表；冲突升级 | `bp/truth_audit/**` |
| V-9 | 旧消费者回归 | cherry 旧事件链/消息/门控 | 文本不重复；tool 齐；旧形状 | `bp/compat/**` |
| V-10 | 红先证/F40 | 每个新判据 | RED AssertionError / GREEN pass；九件套 | `bp/redgreen/**` |

**通道 B（MDLT）**：提示词注入 → 终止/断流 → 旧 UI + 原生 state/terminal 逐环机判；不得只点 UI。  
**F40**：唯一入口适配器；单步/单案/整轮/stall/资源墙；证据九件套；缺一不得 PASS。

## 八、失败回退与降级

| 触发 | 回退 |
|---|---|
| V3/CP1 未过 | `BLOCKED(gate)`；只留 BP-1 草案 |
| TX 契约变更 | 重开 BP-1/2/3；BP-4..8 暂停受影响面 |
| 兼容回归失败 | 回退 compat；native 关闭；旧路径不变 |
| SSE replay 不可用 | 仅实时流；`degraded=no_replay`；不得假等价 |
| active set 无核端点 | 派生自 list；`degraded=active_set_derived`；不建第二集合 |
| 新核 permission/question 501 | 保持 fail-closed；V3 记录；不伪造 |
| 发现双写/第二真相 | 立即停手；保留现场；PL/V3 |
| 资源/超墙 | 停手清理；`当前不可判定`；不报红绿 |

## 九、委派台账（占位，字段不可删减）

> `actual agent id` 未启动时保持“待回填（启动后填入真实拉起 ID）”；禁止填状态描述。主线程内联注明“主线程（非 subagent）”。

| 阶段标签 | [P]组 | subagent_type | 任务包 | 上下文 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| BP-1 | P-BP-1 | general | 映射+V3 | §四 BP-1 | mapping/v3 | `checklist.md` | 冻结草案 | 待回填 | 未开始 |
| BP-2 | P-BP-2 | general | state | §四 BP-2 | state | `checklist.md` | compat | 待回填 | 未开始 |
| BP-3 | P-BP-2 | general | terminal | §四 BP-3 | terminal | `checklist.md` | compat | 待回填 | 未开始 |
| BP-4 | P-BP-3 | general | SSE | §四 BP-4 | sse | `checklist.md` | 实时流 | 待回填 | 未开始 |
| BP-5 | P-BP-3 | general | message | §四 BP-5 | message | `checklist.md` | 全量读 | 待回填 | 未开始 |
| BP-6 | P-BP-3 | general | active set | §四 BP-6 | active_set | `checklist.md` | 旧 status | 待回填 | 未开始 |
| BP-7 | P-BP-4 | general | 兼容 | §四 BP-7 | compat | `checklist.md` | compat | 待回填 | 未开始 |
| BP-8 | P-BP-4 | general | 对账 | §四 BP-8 | truth_audit | `checklist.md` | 冻结 native | 待回填 | 未开始 |

## 十、人类汇报（BP 完成后）

- 汇报 FC-BP-1..8 三值 + 证据路径 + 复算命令；映射表处置分布；A/B、重连、字段、active set、对账、旧消费者结果。
- 明确未证明 / 当前不可判定 / BLOCKED；不得省略；按主 `checklist §十五` 字段登记，交 VERIFY 汇总。
- 按主 `spec.md §17` R1–R6 提供切片；至少回答 Q3/Q4/Q5/Q9/Q10；不自行生成 `test_reports/f701a/final/**`。
- 必写：**BP 完成 ≠ F701-a 全局闭合；下一步 INT + F34 R14**。
- 不写“已闭合”；不代替 PL 更新 `current-note`。

## 十一、交接（三段，强制）

- **(1) 工程过程**：已建立前置门、BP-1..8 子任务、[P] 组、七项 brief、验证矩阵、回退与台账。
- **(2) 交接状态**：BP 执行面 v2 · 三值 = `未闭合`；V3/CP1 未过；BP-1 未启动；`../../note.md` 为共享交接。
- **(3) 最终结果**：任务编排成立；未闭合项 = V3、CP1、BP-1..8 实现与证据、INT、R14；不得宣称闭合。

---

## 十二、叶级派发门补齐（BP prep 叶产出；`time_wall` + AD-1 四问；补齐前 dispatch=0）

> **补门结论**：§四 已含七项（角色/边界、交付物、消费者、验收、失败回退、拓扑/依赖、成本/窗口）+ 禁止项；本表补齐两项**缺项**：① 显式 `time_wall`（case / 片 / step / stall / 资源阈值 / finally 清理 / 证据落点）；② AD-1 硬门（服务 FC + 用户可观测结果 + BP 意图对齐四问）。
> **派发纪律**：任一叶缺本表对应行、或 `time_wall` 任一字段为空 ⇒ **委派无效，不得 dispatch**（`rules-7-a §八` + 主 spec §15.1 IA-1 + §16.4 AD-1）。
> **四问口径**（主 spec §15.2 BP 行）：① 兼容视图与原生视图是否来自**同一核真相**？② 是否存在**第二写路径**？③ 字段是否**静默丢失**？④ 旧消费者是否**真的不破**？
> **`time_wall` 统一值（逐叶继承，特殊项就地标注）**：case ≤120s / 片(whole) ≤300s / step ≤30s / stall 30s / 本进程 RSS ≤1024MB / 系统 avail ≥6144MB / **finally 清理**（只按适配器记录的 PID 树 `taskkill /PID <pid> /T /F`；禁按名/端口杀；不触碰 dev/共享核桥/人类 Cherry）/ 证据落点 `test_reports/f701a/bp/<leaf 段>/**` + 第二落点本子支线 `checklist.md`。**>120s ≤300s** 需 `--approved-overrun --approval-ref`；**>300s** 需 `--human-approved`；**>5min** 需跑前人类授权。
> **补齐时点声明**：本次补齐由 BP prep 叶（只读 prep/审计）完成，**先于任何 BP-1..8 dispatch**；补齐前 BP 叶 dispatch 数 = **0**（无"缺 brief 先派发"违规）。

| 叶 | ① 服务 FC | ② 用户可观测结果（禁止只报局部指标） | ③ AD-1 四问自答 | ④ `time_wall`（case/片/step/stall/资源/清理/证据） | ⑤ 写面（唯一；CP1 登记前不得写产品码） |
|---|---|---|---|---|---|
| `BP-1` 映射表 + V3 | FC-BP-1（+1a 映射表冻结 / 1b 无 UNCLASSIFIED / 1c 处置·空值·版本·错误语义齐 / 1d V3 记录） | 映射表可审计：每个核字段有唯一处置、`UNCLASSIFIED=0`、drop 项均有 `null+reason`；不再"看起来映射了但字段丢了"（由 golden samples 双通过体现） | ① 是——单一映射表 + 单 `NormalizedEvent` 喂两个纯函数，核事件只读一次；② 否——BP-1 只出表/样例/记录，无持久化、无写核；③ 否（设计上）——每字段唯一处置 + drop 必带 reason；④ **未证明**——旧链回归在 BP-7，本叶只标兼容列（不把"表齐"当"不破"） | 120s / 300s / 30s / 30s / RSS≤1024MB、avail≥6144MB / 纯离线无子进程残留 / `bp/mapping/**`、`bp/v3/**` | `test_reports/f701a/bp/mapping/**`、`bp/v3/**`；第二落点 `checklist.md`；`public/` 仅 s0601+V2/V3 |
| `BP-2` `/state` | FC-BP-2（+2a 字段齐 / 2b 五值 / 2c `terminal`+`terminal_confirmed` / 2d 404·503·502·504 / 2e 读一致性） | 一次读 `/api/session/{id}/state` 即得五值 + `TerminalView` + `terminal_confirmed`；错误码语义可区分（404/503/502/504 不混） | ① 是——state 直读核 `/state`，桥只归一不重算；② 否——只读路由，无写路径；③ 否（按 §3.4.1 逐字段处置；缺失 `null+reason`）；④ 是（additive 新路由；旧 `/api/session/status` 不动） | 120s / 300s / 30s / 30s / 同上 / 只读请求带超时且必关连接 / `bp/state/**` | U0 桥 state 路由 + 投影；`bp/state/**`；CP1 逐文件登记 |
| `BP-3` terminal 字段不丢 | FC-BP-3（+3a 字段全 / 3b 不再压 idle 布尔 / 3c accepted≠confirmed / 3d 无 post-terminal / 3e U0 `session.idle` 保留 additive / 3f TerminalView 仅 TX 投影） | 终止后 `reason/event_id/seq/confirmed_at/interrupt/final/failed` 在兼容与原生两面都在；用户看到"已终止（原因）"而非仅"完成" | ① 是——compat additive 与 native envelope 同源同一 `session.terminal`；② 否——只投影，桥不自造 TerminalView；③ 否（逐项字段表；缺失 `null+reason`）；④ 是（旧 `session.idle` 仍只发一次，不双收口） | 120s / 300s / 30s / 30s / 同上 / 终止注入后清理实例/子进程 / `bp/terminal/**` | terminal 投影 + U0 `_map_v1_event` 映射修复；`bp/terminal/**`；CP1 |
| `BP-4` SSE replay | FC-BP-4（+4a `id:`/`event:`/`data:` 帧 / 4b 单会话 Last-Event-ID·after_seq / 4c 断流无漏无重 / 4d 全局流边界显式） | 断流重连后不丢帧、不重复，重连可解释（`global_unsupported` 显式而非假装等价） | ① 是——replay 以核 `seq/event_id` 为准，桥不重编号；② 否——不建 replay 账本；③ 否（缺 `id:` 时显式 degraded，不静默）；④ 是——旧端只读 `data:` 行，新增 `id:`/`event:` 行须由旧端忽略（**须实测**） | 120s / 300s / 30s / 30s / 同上 / 断流注入后释放 socket / `bp/sse/**` | SSE 路由/帧/重连；`bp/sse/**`；CP1 |
| `BP-5` message after_seq | FC-BP-5（+5a 严格大于 / 5b 无重复漏 / 5c 空=confirmed-empty / 5d 超时≠空 / 5e 兼容数组保留 seq·role） | 增量历史读取正确（`-1/0/N` 边界）、不重复不漏；超时明确报错而非空数组 | ① 是——`seq` 来自核读模型；② 否——桥侧 TTL 缓存必须带 `source=kernel`/TTL 或旁路，不作真相；③ 否（严格大于 + limit 边界）；④ 是——旧数组形状保留（`seq/role` additive） | 120s / 300s / 30s / 30s / 同上 / 无子进程 / `bp/message/**` | message 路由/投影；`bp/message/**`；CP1 |
| `BP-6` active set | FC-BP-6（+6a active={busy} / 6b terminal 立即消失 / 6c `observed_at_ms`·`stale` / 6d 无第二集合） | busy 集合准确；终止会话立即消失；快照可判新旧（`observed_at_ms`/`stale`） | ① 是——派生自核 state/list；② 否——禁 `busy_sessions` 自增真值；③ 否（快照必带观测时刻）；④ 是——旧 `/api/session/status` 同源并存 | 120s / 300s / 30s / 30s / 同上 / 多会话注入后清理实例 / `bp/active_set/**` | active set 路由/派生；`bp/active_set/**`；CP1 |
| `BP-7` 兼容回归 | FC-BP-7（+7a 旧事件序列 / 7b 文本不重复 / 7c tool 帧齐 / 7d 旧消息形状 / 7e 旧门控） | 旧聊天/工具/门控路径不破：文本不重复、tool 帧齐、消息数组形状不变、`session.idle` 仍收口 | ① 是——旧路径仍消费同一核事件；② 否——只读实现、只写证据；③ 否（兼容 drop 有 reason）；④ **本叶即证明门**——清单 100% 通过才可答"不破"，否则 `未证明` | 120s / 300s / 30s / 30s / 同上 / live 回归后清理实例 / `bp/compat/**` | 兼容测试/证据；`bp/compat/**`；不改旧消费者 |
| `BP-8` 无双真相对账 | FC-BP-8（+8a K2C=0 / 8b 无第二表双写 / 8c 缓存可失效 / 8d 冲突升级 / 8e AEP 未越界） | 核/桥/UI 同一终止事实（同一 `terminal_event_id`）；无双写；冲突显式升级 | ① 是——三方对账（核原始面）；② 否——静态扫描 + 无持久表；③ 否（冲突/缺失显式登记，不静默）；④ 是——回归 + 对账双源 | 120s / 300s / 30s / 30s / 同上 / 只读扫描无子进程 / `bp/truth_audit/**` | 对账/审计/证据 + 桥侧冲突升级（additive `_bp8_*` / tracker conflict 分支）；`bp/truth_audit/**`；不改核；`_ROUTES`/`_BP2_NATIVE_ROUTES` 冻结表不动（W11 裁定） |

> **AD-1 落点**：本表即 AD-1 记录（`topology §十七` AD-1 挂靠"每个工作包开工前"）；开工声明与检查点结果追加到 `checklist.md`，不写 `note.md`（note 仅 PL 写）。
> **不可混淆句**：本表只证"brief 齐、判据可机判"；**不证字段不丢、不证兼容不破**——那须 BP-1..8 实现 + 双通道证据。

## 十三、BP prep 叶台账（append-only · 2026-11-15）

> `actual agent id` 逐字；未见即写「当前不可判定」，禁填状态描述。

| 阶段标签 | [P]组 | subagent_type | 任务包 | 上下文 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id（逐字） | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| `BP-prep` | `F701a-P-BP-IS` | general | 只读 prep/审计：8 叶 brief 补齐 + 映射现状 + 字段处置草案 + V3 材料 + 旧消费者清单 + 写面提案 | `subs/F701-a-BP/spec.md §3/§5/§6` + 主四锚 + TX V2 包 | `test_reports/f701a/bp/prep/**` | 本文件 §十二 + `checklist.md` | 保留 prep 证据；不改产品码 | 当前不可判定（本会话未见自身 task_id；由 PL 捕获登记） | 已完成（prep 交付；见 `checklist.md §十四`） |
| `BP-prep-RECHECK` | `F701a-P-BP-IS` | general | 独立盲复核：逐条核 prep 证据中的 file:line 声明（不给结论） | 仅给声明清单 + 文件路径 | `prep/recheck/independent_recheck.md`（结论转录于 `mapping_inventory.md §十一`） | `checklist.md` | 复核不一致 → prep 降 `未闭合` | `ses_e219c3044ffe3umMFSuM67CbZk` | 已完成（C1–C22 21/22 SUPPORTED + N1/N2 2/2 SUPPORTED；1 条措辞修正已落；0 UNDETERMINED） |

**prep 边界句（必须保留）**：本 prep 叶只交付只读审计（5 件产物，见 `checklist.md §十四`）。**BP 未实现、未闭合；F701-a 未闭合；R14 未跑。** 补齐 brief 不等于实现；映射草案不等于兼容不破；字段清单齐不等于字段不丢已证明。下一入口 = 主线程 V3 `[V]` + TX V2 裁决 → PL 登记 CP1 写面 → BP-1。

---

## 十四、BP-1 执行记录（V3 落账后；append-only · 2026-11-15）

> **前置状态**：V3 = A（人类批准 2026-11-15，`test_reports/f701a/bp/v3/decision_record.md`）；V2 = A（7 schema + pyi 2.1.0）。**`public/schema/terminal/**` 未落盘 ⇒ 契约未冻结**（B-1）。

### 14.1 产物

| # | 产物 | 路径 | 状态 |
|---|---|---|---|
| 1 | V3 裁决落账 | `test_reports/f701a/bp/v3/decision_record.md` | 已落盘（D1/D2/D3/D4/D4.1/V2 逐条） |
| 2 | 映射表（机器） | `test_reports/f701a/bp/mapping/mapping_table.json` | **draft-v1**（141 行；consumer 103 / internal 38） |
| 3 | 映射表（人读） | `test_reports/f701a/bp/mapping/mapping_table.md` | 由生成器产出（勿手改） |
| 4 | 生成器 | `test_reports/f701a/bp/mapping/build_mapping_table.py` | 单一真源 |
| 5 | golden samples | `test_reports/f701a/bp/mapping/golden/{native×6,compat×5}` | 已生成 |
| 6 | golden 校验 | `test_reports/f701a/bp/mapping/validate_golden.py` + `golden_validation.json` | **PASS 20/20**（经 F40） |
| 7 | 红先证 | `test_reports/f701a/bp/redfirst/bp1_redgreen.py` + `redgreen_result.json` | **PASS 13/13**（经 F40） |
| 8 | 消费者更新计划 | `test_reports/f701a/bp/consumers/update_plan.md` | 已落盘（必须改 0 / 保持 16 / 加法 1 / 待定 3） |
| 9 | 写面提案 v2 | `test_reports/f701a/bp/write_surface_proposal_v2.md` | 已落盘（**未生效**） |

### 14.2 映射表统计（consumer 面，来自 `mapping_table.json`）

preserve 65 / alias 7 / derive 13 / rename 2 / additive 2 / drop-with-null+reason 1 / unsupported 13 / reject 0；**UNCLASSIFIED 0**。
内部面（TerminationRequest 12 + TerminalTransaction 26）= 38 行 `drop-with-null+reason`（**不投影**，非丢字段）。

### 14.3 门与三值

| 项 | 状态 |
|---|---|
| V3 | `已落账`（A×6） |
| V2 | `人类已批`；**public 未落盘 ⇒ 契约未冻结** |
| CP1 写面 | `未登记`（提案 v2 已备） |
| `EUREKA_BRIDGE_SEMANTICS` | **不存在**（B-7） |
| BP-1 映射表冻结（1a） | `未闭合`（draft-v1） |
| BP-1 其余子判据（1b/1c/1d） | `已满足`（UNCLASSIFIED=0 / 处置·空值·版本·错误齐 / V3 已落账） |
| 实现（BP-2..8） | `BLOCKED(gate)` |

### 14.4 台账（append-only）

| 阶段标签 | [P]组 | subagent_type | 任务包 | 上下文 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id（逐字） | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| `BP-1` | `F701a-P-BP-IS` | 主线程/中层内联（非 subagent） | 映射表 v1 + 字段处置 + golden + 消费者计划 + 写面提案 + 红先证 | `spec §3/§5/§6` + V3 record + TX V2 | `bp/mapping/**`、`bp/redfirst/**`、`bp/consumers/**`、`bp/v3/**` | `checklist.md §十五` | 回 draft；不改产品码 | **不适用（内联执行，无 task 工具 ID）** | 映射表 draft-v1 完成；实现未开始 |
| `BP-1-VERIFY` | `F701a-P-BP-IS` | general | 独立复核：映射表计数 / golden / 红先证 / 消费者分类（不采信结论） | 仅给产物路径 + 声明清单 | 复核报告 | `checklist.md §十五` | 复核不一致 → BP-1 降 `未闭合` | 待回填（启动后填真实 task_id） | 未开始 |

**边界句**：**BP 未实现、未闭合；public 零写入；F701-a 未闭合；R14 未跑。**

---

## 十五、BP-1 收口 + BP-2 prep（append-only · 2026-11-15 第二批）

> **前置更新**：V2 = **`awaiting_human`**（public 零写入）；V3 = A（八项）；**契约未冻结**。
> **本轮性质**：**只读/文档/计划**；不写产品码；不跑运行期断言。

### 15.1 本轮产物

| # | 产物 | 路径 | 状态 |
|---|---|---|---|
| 1 | V3 落账（v2 口径） | `test_reports/f701a/bp/v3_record.md` | 已落盘（八项 + V2；含 I-1..I-5 差异） |
| 2 | 字段断言清单 | `test_reports/f701a/bp/mapping/assertions.md` | 已落盘（A-1..A-9 + 复算命令） |
| 3 | 消费者计划 v2 | `test_reports/f701a/bp/consumers/update_plan.md §五` | 已追加（必须改 0 / 保持 17 / 待定 3） |
| 4 | BP-2 计划 | `test_reports/f701a/bp/bp2_plan/{README,patch_plan,test_plan,redfirst_plan,rollback}.md` | 已落盘（**未生效**） |
| 5 | 风险重判 | `test_reports/f701a/bp/prep/field_disposition_draft.md §十` | 已追加（消除 2 / 缓解 1 / 仍在 6 / 新增 1） |

### 15.2 三值

| 对象 | 值 | 依据 |
|---|---|---|
| **BP-1** | **`未证明`** | 独立复核**未回**（PL 另派，本会话不可见其 `task_id`）；`public` 未落盘 ⇒ 1a 未冻结；I-1..I-5 待 PATCH |
| BP-1 表级断言 | `已证明（静态）` | `assertions.md` + 复算命令实测 |
| **BP-2** | `未开始（计划就绪）` | `BLOCKED(gate)`：G-A..G-E |
| BP 子支线 | `未闭合` | — |
| F701-a | `未闭合` | — |

### 15.3 task_id 链（逐字；未见即写不可判定）

| 节点 | actual agent id（逐字） | 来源 | 说明 |
|---|---|---|---|
| BP lead（本会话） | 当前不可判定 | — | 本会话未见自身 `task_id`；由 PL 捕获 |
| `BP-1`（内联） | 不适用 | — | 中层内联，无 task 工具 ID |
| `BP-1-VERIFY` | **当前不可判定** | PL 另派 | PL 明示"另派独立叶、你不跑"；该叶 `task_id` 不在本会话可见范围 → 不猜、不代填 |
| 上一批 prep 复核 | `ses_e219c3044ffe3umMFSuM67CbZk` | 本会话直接拉起 | C1–C22 21/22 + N1/N2 2/2 SUPPORTED |

> **台账纪律**：`BP-1-VERIFY` 行保持"当前不可判定"，由 PL 回填；不得编造。

### 15.4 与既有台账的差异（不静默改）

- `§十四.4` 的 `BP-1-VERIFY` 行仍写"待回填 / 未开始"；本批**不覆盖**该行（除 PL 提供真实 ID 外），只在 15.3 登记"当前不可判定（PL 另派）"。
- `mapping_table.json.status` 仍写 "V2 人类已批准" → 见 `v3_record.md §三 I-1`；**不静默改**。

**边界句**：**BP 未实现、未闭合；public 零写入；F701-a 未闭合；R14 未跑。**

---

## 十六、BP-1 PATCH（PL 裁决后；append-only · 2026-11-15 第三批）

> **授权**：PL 本轮裁决——I-8 纳 `additive` 为第 8 值（D-4）；授权 PATCH `test_reports/f701a/bp/**` 的 I-1/I-2/I-4/I-6/I-7 + K4；I-9 不再由 BP 跑。
> **方法**：只改生成器（`build_mapping_table.py` / `make_golden.py`）并重生成；不手改生成物；不改产品码/public。

### 16.1 PATCH 落地（7 项全落地）

| 项 | 结果 |
|---|---|
| I-1 status | `V2 人类已批准` → **`V2=awaiting_human`** |
| I-2 blockers | 4 → **7**（补 B-5/B-6/B-7） |
| I-4 开关 | 新增 `native_opt_in_flag_present=false` + 说明（预期项） |
| I-6 类型占位 | internal 行加占位说明 + `type_placeholders={count:38}` |
| I-7 可空性 | `executor_shard_id`→true；`causation_id`/`correlation_id`→false（标 `conflict=E-9 待 V2 裁`）；`nullable` 49→**48** |
| K4 WARN | compat 三态补 TerminalView **22 键**；null 键带 reason（confirmed 1 / pending 10 / failed 7） |
| I-8 / D-4 | 词表 **8 值**（`additive`=「TX 新增、legacy 无对应字段」）；D-4 登记于 `checklist.md §9.5.5` |

**未 PATCH**：I-3（非缺陷，保持交叉引用）、I-5（早副本保留历史）、I-9（由 PL 复核 2 处理）。

### 16.2 重跑（F40；120/120/30/30，未越审批门）

| case | 六值 | wall | 内部 | 证据 |
|---|---|---|---|---|
| `BP1-GOLDEN-R3` | **PASS**（其余 5 值 0） | 0.551s | 20/20 | `mapping/evidence/BP1-GOLDEN-R3/**`（九件套） |
| `BP1-REDFIRST-R3` | **PASS** | 0.551s | 13/13（GREEN 6+RED 7） | `redfirst/evidence/BP1-REDFIRST-R3/**`（九件套） |

- 资源：adapter RSS ≤27.5MB、child ≤9.8MB、avail ≥14.3GB、`orphans` 空。
- **R2 证据保留**；因 R2 后又改 golden，**R3 为现行有效**（取代，非改判）。
- PATCH 明细：`test_reports/f701a/bp/mapping/PATCH_20261115.md`。

### 16.3 三值（PATCH 后）

| 对象 | 值 | 说明 |
|---|---|---|
| I-1/I-2/I-4/I-6/I-7 | `已闭合（PATCH）` | 生成物与复算均验证 |
| I-8 | `已闭合（D-4）` | 词表 8 值 + 登记 |
| I-3/I-5 | `保持（不修）` | 非缺陷 / 历史保留 |
| I-9 | `未闭合` | 独立复核 2 未回 PASS |
| **BP-1** | **`未证明`** | 独立复核未回 PASS；public 未落盘 ⇒ 1a 未冻结 |
| BP-2 | `未开始（计划就绪）` | `BLOCKED(gate)` |

### 16.4 task_id 链（逐字；未见写不可判定）

| 节点 | actual agent id（逐字） | 来源 | 说明 |
|---|---|---|---|
| BP lead（本会话） | **当前不可判定** | — | 未见自身 `task_id`；由 PL 捕获 |
| `BP-1-PATCH` | 不适用 | — | 中层内联（生成器 + F40 重跑），无 task 工具 ID |
| `BP-1-VERIFY`（复核 2） | **当前不可判定** | PL 另派 | 本会话不可见；不猜、不代填 |
| 上一批 prep 复核 | `ses_e219c3044ffe3umMFSuM67CbZk` | 本会话直接拉起 | 21/22 + N1/N2 2/2 SUPPORTED |

**边界句**：**BP 未实现、未闭合；public 零写入；F701-a 未闭合；R14 未跑。**

---

## 十七、BP-2 离线 harness + 门清单（append-only · 2026-11-15 第四批）

> **性质**：**离线**（不启动 dev/核/桥，不改产品）。目的 = 为 BP-2 落地准备**可执行闸门**。
> **门**：G-A/G-B/G-C/G-E `未过`，G-D `部分` ⇒ **BP-2 产品实现不得启动**。

### 17.1 产物

| # | 产物 | 作用 |
|---|---|---|
| 1 | `bp2_harness/check_native_state.py` | `/state`（TX schema + 桥面不变量）、`/active`、`/event`、`/message` 形状闸 |
| 2 | `bp2_harness/check_compat_parity.py` | compat/native 同源逐字段（event_id/seq/confirmed_at/terminal_id/reason）+ fencing=null 必带 reason |
| 3 | `bp2_harness/check_sse_replay.py` | `id:`/`event:`/`data:`、seq 严格递增无空洞、Last-Event-ID 不重复 |
| 4 | `bp2_harness/audit_second_truth.py` | AD-3 静态审计（写核表/第二库/自建 terminal 表/硬编码 confirmed/busy_sessions）+ `--red` 自检 |
| 5 | `bp2_harness/_common.py` / `samples/**` / `README.md` | 公共件 + 离线样本 + 使用说明（含扫描范围与"绿≠兼容不破"） |
| 6 | `bp2_harness/GATES.md` | G-A..G-E 判据/命令/状态/谁解 + 扫描范围 + 独立复核 |

### 17.2 F40 结果（120/120/30/30；未越审批门）

| case | 六值 | wall | 关键内部判据 | 九件套 |
|---|---|---|---|---|
| `BP2-HARNESS-NATIVE` | **PASS** | 0.530s | GREEN 4 类 0 错；RED 6 条（`E_STATE_MISSING_TERMINAL`/`E_ACTIVE_SOURCE`/`E_EVENT_NOT_DURABLE`/`E_MSG_SEQ_MISSING` 等） | `bp2_harness/evidence/BP2-HARNESS-NATIVE/**` |
| `BP2-HARNESS-PARITY` | **PASS** | 0.526s | GREEN 2（confirmed / fencing-null+reason）0 错；RED 2（`E_PARITY_SEQ`、`E_FENCING_NULL_NO_REASON`） | `.../BP2-HARNESS-PARITY/**` |
| `BP2-HARNESS-SSE` | **PASS** | 0.536s | GREEN 0 错；RED 2（缺 id、重复回退 41,41） | `.../BP2-HARNESS-SSE/**`（**R2 取代**，见下） |
| `BP2-HARNESS-SSE-R2` | **PASS** | 0.551s | RED **3**（缺 id、重复回退 41,41、**真空洞 41→43**） | `.../BP2-HARNESS-SSE-R2/**` |
| `BP2-AUDIT-RED` | **PASS** | 0.531s | 合成注入触发 H1/H3/H6/H7，`missing=[]` | `.../BP2-AUDIT-RED/**` |
| `BP2-AUDIT-SCAN` | **PASS** | 0.539s | hard=**0** / soft=**75** / unclassified=**0** | `.../BP2-AUDIT-SCAN/**` |

- 每案 11 文件（九件套 + `adapter.log` + `summary.json`）；RSS ≤27.5MB、child ≤9.8MB、avail ≥14.3GB、`orphans` 空。
- **SSE R1 被 R2 取代**：复核指出内置 RED 原为重复回退而非真空洞；已补真空洞并在 R2 取证（R1 保留不删）。

### 17.3 静态审计（当前代码）

| 项 | 值 |
|---|---|
| 扫描文件 | `u0_kernel_adapter.py`（2402 行）、`u0_http_bridge.py`（6060 行） |
| **hard 命中（疑似第二真相）** | **0** |
| soft 命中（白名单） | **75**（S1 message_cache 3 / S2 read_coalescer 4 / S3 stream_dedupe 6 / S4 governance_delivery 31 / S5 b7_outbox 3 / S6 st1_trace 28） |
| unclassified | **0** |
| 结论 | 在 **BP 写面两文件**内**未发现**第二写路径；**不等于全库**（扩面见 `GATES.md §四`） |

### 17.4 门（G-A..G-E）

| 门 | 状态 | 谁解 |
|---|---|---|
| G-A public 契约落盘 | **未过** | Geass + s0601 + 人类 V2（awaiting_human） |
| G-B pyi 2.1.0 落盘 | **未过** | s0601 + Geass |
| G-C CP1 写面二次登记 | **未过**（note §14.5 BP 行仍「未生效」） | PL |
| G-D TX-2 可用于 U0 消费 | **部分**（TX-2 草案实现/证据有；契约未冻 + TX-3 未开始） | TX-3 + V2 |
| G-E 开关单点存在 | **未过**（0 命中） | BP-2 + PL |

### 17.5 外置独立复核（本轮）

| 项 | 值 |
|---|---|
| 复核叶 | `general`（只读） |
| `task_id`（逐字） | **`ses_e20f6f48fffeWZgn75kY422upB`** |
| 结论 | **H1–H10 全 SUPPORTED → 可采信**；报告 `bp/verify_harness/independent_review.md` |
| 采纳修正 | ① SSE 内置 RED 补「真空洞」并重跑 R2；② `GATES.md §四` 明写审计扫描范围（默认两文件，非全库） |

### 17.6 task_id 链（逐字）

| 节点 | actual agent id | 说明 |
|---|---|---|
| BP lead（本会话） | **当前不可判定** | 未见自身 `task_id`；由 PL 捕获 |
| `BP-2-HARNESS`（内联） | 不适用 | 中层内联（写脚本 + F40） |
| `BP-2-HARNESS-VERIFY` | `ses_e20f6f48fffeWZgn75kY422upB` | 本会话直接拉起（只读复核叶） |
| `BP-1-VERIFY`（复核 2） | 当前不可判定 | PL 另派；不猜不代填 |

### 17.7 三值

| 对象 | 值 |
|---|---|
| harness 三脚本 + 审计脚本 | `已证明（给定样本/静态扫描范围内）` |
| BP-2 门 | G-A/B/C/E `未过`、G-D `部分` |
| **BP-2** | **`未开始（harness 就绪）`** |
| 运行期结论（真无 replay / 真不丢字段） | **`当前不可判定`**（离线未实测） |

**边界句**：**BP 未实现、未闭合；public 零写入；F701-a 未闭合；R14 未跑。** harness 绿 ≠ 兼容不破。
