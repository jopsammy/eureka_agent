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
