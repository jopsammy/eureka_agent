# F701-a-TX · 执行面（tasks.md）

> **共用** `spec.md` / `checklist.md` / `../../topology.md`；本文件只列 TX 工作包、叶级七项 brief、并行组、台账、依赖、双通道测试与交接。
> **不改**主四锚、其他子支线、F701-a 波次（W0–W5）、MIS、27 叶点总数；TX 在 F701-a W1–W3 内执行，**不新增波次**。
> **当前三值**：`未闭合（增强草案；CP0 入口门未过、契约未冻结、实现未开始、证据未取得）`。
> **计量**：工程点。

## 〇、执行前门（无上下文 subagent 必做）

1. 读 `spec.md` / `checklist.md` / 本文件全文；读共享 `../../topology.md` §三/§八/§九、`../../note.md`（只读）、`../../spec.md` §二/§三/§六/§七。
2. 读 F701 核 `spec.md` §7.1/§7.2/§九、I-5、J3、J12；读 `public/interface_stub/U0_kernel_adapter.pyi` 与 `public/schema/CHANGELOG.md`（只读）。
3. 读桥/U0 审计（terminal→idle、`/state` 未暴露、SSE 无 replay）与 F40 `test_reports/_harness/README.md`。
4. 过门：P0 已过；V2 状态明确；CP1 写面白名单已登记；F40 可用；资源门通过；共享核/桥可用或已协同。
   - 不过 → `BLOCKED(<reason>)`；**不得**先写产品码/`public/`/其他子支线。
5. **第一个实质动作 = TX-1 契约草案**；TX-1 未冻结前，TX-2..7 不得进入产品实现（可做只读设计/夹具）。

## 一、工作包（TX-1..TX-7；编号与主 FC 不变）

| 点 | 内容 | 主判据 | 子判据 | 证据主落点 |
|---|---|---|---|---|
| `TX-1` | 终止事务 schema/状态机契约；pyi/schema/s0601/V2 | FC-TX-1 | 1.1 / 1.2 | `test_reports/f701a/tx/contract/**` |
| `TX-2` | durable terminal exactly-once + 无 post-terminal + 崩溃恢复 | FC-TX-2 | 2.1 / 2.2 / 2.3 | `tx/exactly_once/**`、`tx/post_terminal/**`、`tx/recovery/**` |
| `TX-3` | accepted_at/confirmed_at 分离 + `/state` 可读 | FC-TX-3 | 3.1 / 3.2 | `tx/confirmed/**`、`tx/state/**` |
| `TX-4` | scope/cascade（node/subtree/set）+ 部分报告 | FC-TX-4 | 4.1 / 4.2 | `tx/cascade/**` |
| `TX-5` | replay / read model 重建 + gap | FC-TX-5 | 5.1 / 5.2 | `tx/replay/**`、`tx/rebuild/**` |
| `TX-6` | fencing/lease/idempotency 冲突显式失败 | FC-TX-6 | 6.1 / 6.2 | `tx/fencing/**`、`tx/idempotency/**` |
| `TX-7` | `TerminalEvent` / `TerminalView` 接口与 BP/IS 消费一致 | FC-TX-7 | 7.1 / 7.2 / 7.3 | `tx/interface/**`、`tx/consumers/**` |

### 1.1 逐点步骤（可勾选；勾选≠闭合）

- [ ] **`TX-1`**：起草 `TerminationRequest` / `TerminalTransaction` / `TerminalEvent` / `TerminalView` / `SessionStateView` schema；写五态状态机、合法/非法转移、错误码；写示例；提交 V2；V2 过后走 s0601 落 `public/`；补 pyi 签名与 CHANGELOG。
- [ ] **`TX-2`**：实现/接线真相热面 terminal commit；唯一约束（每 session 一条 terminal、`event_id`、`(session_id,seq)`）；terminal 后写门；幂等提交；恢复 adopt；late append 拒绝；两跑 + 并发 + 崩溃注入。
- [ ] **`TX-3`**：实现 accepted/terminal_pending/confirmed 时间戳；确认屏障（commit+verify）；`/state` 投影；延迟停止夹具；读回断言；不可读时 `unavailable`。
- [ ] **`TX-4`**：实现 scope 解析（node/subtree/set）+ 快照/digest；cascade policy/ordering/on_missing/on_late_child；child 失败父 `failed`；partial report；目标集矩阵 + live。
- [ ] **`TX-5`**：实现 `after_seq` / `Last-Event-ID` 重放；gap 检测；read model 重建；三方 hash 对账；断流重连。
- [ ] **`TX-6`**：实现 terminal commit 的 lease/fencing 前置；旧 token/过期 lease 显式失败；接管单调；幂等键冲突；并发/抢占/迁移注入。
- [ ] **`TX-7`**：定稿 pyi/schema 与消费者契约；BP/IS 只消费允许字段；兼容矩阵；错误码映射；旧 abort/busy 回归；禁止自定义终止审计。

## 二、叶级 brief（七项，逐叶必填）

> 七项 = 角色/边界、交付物、消费者、验收、失败回退、拓扑/依赖、成本/窗口；另列禁止项。派发时逐字带入 subagent prompt；缺一项 = 委派无效。
> **AD-1 硬门**：每个叶 brief 还必须写“服务 FC + 用户可观测结果 + TX 意图对齐四问答（主 spec §15.2 TX 行）”；空缺不得开工。用户可观测结果只认：终止被确认一次 / 无 post-terminal / `/state` 可读 / 旧消费者不破；不得只报 stop 时延或单点指标。

### `TX-1` 契约冻结

| 项 | 内容 |
|---|---|
| 角色 / 边界 | 契约所有者。负责 schema/状态机/错误码/版本/示例与 pyi 提案；不负责实现、不写桥/UI、不改主 FC。规划态只写本目录；`public/` 仅 V2 + s0601 后写。 |
| 交付物 | `tx/contract/schema/**`（5 对象）；建议 public 落点 = `public/schema/terminal/{termination_request,terminal_transaction,terminal_event,terminal_view,session_state,terminal_error_codes}.schema.json`（最终名以 V2 为准）；`state_machine.md`、`error_codes.json`、`examples/**`、`consumer_matrix.md`、pyi diff 提案、CHANGELOG 条目、V2/s0601 记录。 |
| 消费者 | TX-2..7、BP、IS、INT、GN-004、人类。 |
| 验收 | FC-TX-1 + 1.1/1.2；schema 校验通过；非法转移/错误码单测；pyi 与 schema 投影一致；版本/semver/CHANGELOG 一致。 |
| 失败回退 | 保留草案；BP/IS 仅兼容模式；TX-2..7 不进入原生实现。 |
| 拓扑 / 依赖 | 依赖 P0、F701 四平面/权威层级、V2、s0601、CP1 写面；是 TX-2..7 的严格前置。 |
| 成本 / 窗口 | 契约聚焦；不跑长测；V2 评审窗口；无产品码。 |
| 禁止项 | 私改主 FC；无 V2 写 `public/`；桥/UI 定义终止语义；为兼容预删字段；用私有 schema 替代公共契约。 |

### `TX-2` exactly-once + 无 post-terminal + 恢复

| 项 | 内容 |
|---|---|
| 角色 / 边界 | 真相热面 terminal 写入者。负责 commit 守卫、唯一约束、幂等、恢复；不改 executor 业务、不写桥/UI、不自造 `/state`。 |
| 交付物 | terminal commit API/守卫；DB 唯一约束/写门；幂等提交；恢复 adopt；late append 拒绝；`tx/exactly_once/**`、`tx/post_terminal/**`、`tx/recovery/**`。 |
| 消费者 | TX-3/5/6、BP/IS（经 `/state`）、INT 对账。 |
| 验收 | FC-TX-2 + 2.1/2.2/2.3；16 并发 1 条；terminal 后 0 条执行事件；commit 前/后崩溃恢复不二次写；红先证齐。 |
| 失败回退 | 关闭 native 路径；保留旧兼容；session 标 `unavailable` 而非假成功。 |
| 拓扑 / 依赖 | 依赖 TX-1 契约；真相热面/DB；TX-6 提供 fence 检查；与 TX-3 可并行（P-TX-2）。 |
| 成本 / 窗口 | 并发 + 崩溃注入；F40 case/whole 墙；证据九件套。 |
| 禁止项 | 二次写；只在内存守卫；允许 post-terminal“清理”；executor 自写 terminal；失败后静默重试无上限。 |

### `TX-3` acceptedAt / confirmedAt + `/state`

| 项 | 内容 |
|---|---|
| 角色 / 边界 | 状态投影者。负责四时间戳、确认屏障、`/state` 投影；不写 terminal、不改旧字段、不替代 BP 兼容视图。 |
| 交付物 | `/state` 实现；`accepted_at/terminal_at/committed_at/confirmed_at`；`terminal_confirmed`/`integrity`/`stale`；延迟停止夹具；`tx/confirmed/**`、`tx/state/**`。 |
| 消费者 | BP（原生/兼容）、IS（最小终态）、INT（对账）。 |
| 验收 | FC-TX-3 + 3.1/3.2；accepted 后 confirmed=false；四时间顺序；延迟夹具证明 accepted≠confirmed；不可读 → `unavailable`；红先证齐。 |
| 失败回退 | 返回 pending/unavailable；不猜测 confirmed；不把 accepted 写成功。 |
| 拓扑 / 依赖 | 依赖 TX-2 的 durable terminal；与 TX-2 可并行（P-TX-2）；BP/IS 消费在 TX-7 验证。 |
| 成本 / 窗口 | live 注入 + HTTP 断言；延迟夹具；F40 墙。 |
| 禁止项 | accepted=confirmed；由 idle/SSE 静默/客户端计时推导；confirmed_at 由消费方补写；只给 timestamp 不给 `confirmed` 布尔。 |

### `TX-4` scope / cascade

| 项 | 内容 |
|---|---|
| 角色 / 边界 | scope/cascade 编排者。负责目标集解析/快照/digest、cascade 计划、缺席/迟到、partial report；不写 terminal、不改树注册表、不扩到无关分支。 |
| 交付物 | 解析器（node/subtree/set）；`scope_snapshot`；cascade 执行；`cascade_report`；父失败语义；`tx/cascade/**`。 |
| 消费者 | TX-2/3（提交/视图）、BP/IS（范围/终态摘要）、INT（对账）。 |
| 验收 | FC-TX-4 + 4.1/4.2；目标集精确；越界=0、漏停=0；非法组合显式；子失败父 `failed`；partial report 完整；红先证齐。 |
| 失败回退 | node-only 安全模式；关闭 subtree/set；失败目标显式报告，不伪造 terminal。 |
| 拓扑 / 依赖 | 依赖 TX-2/3；session 树注册表只读；与 TX-5/6 可并行（P-TX-3）。 |
| 成本 / 窗口 | 目标集矩阵 + live subtree；F40 墙；资源门。 |
| 禁止项 | 隐式扩树/全停；缩小 scope 过测；`best_effort` 未获 V；为 missing 伪造 terminal；父 `completed` 掩盖子失败。 |

### `TX-5` replay / read model

| 项 | 内容 |
|---|---|
| 角色 / 边界 | replay/读模型者。负责 `after_seq`/`Last-Event-ID`、gap、重建、对账；不写真相、不改 terminal、不把读模型当权威。 |
| 交付物 | replay API；gap 检测；read model 重建；`reconcile.json`；`tx/replay/**`、`tx/rebuild/**`。 |
| 消费者 | BP（断流重连）、INT（三方对账）、IS（读模型）。 |
| 验收 | FC-TX-5 + 5.1/5.2；0/after_seq 等价；断流无重复/空洞；重建 hash 一致；gap 显式；红先证齐。 |
| 失败回退 | 只读快照；不宣称 replay 可用；从 0/快照重建。 |
| 拓扑 / 依赖 | 依赖 TX-2/3 的 durable 事件/状态；与 TX-4/6 可并行（P-TX-3）。 |
| 成本 / 窗口 | 重放/重建/hash；断流注入；F40 墙。 |
| 禁止项 | 重放造 terminal；读模型当真相；gap 静默跳过；用缓存补洞。 |

### `TX-6` fencing / lease / idempotency

| 项 | 内容 |
|---|---|
| 角色 / 边界 | 并发安全者。负责 terminal commit 的 lease/fencing 前置、冲突码、接管/迁移测试；不改 AEP 控制器、不把并行当终止解法。 |
| 交付物 | fence/lease 检查；旧 token/过期 lease 显式失败；接管恢复；幂等冲突；`tx/fencing/**`、`tx/idempotency/**`。 |
| 消费者 | TX-2（提交守卫）、BP（状态中的 token/lease）、INT（split-brain 对账）。 |
| 验收 | FC-TX-6 + 6.1/6.2；旧 token 拒绝；接管单调；split-brain=0；同 key 幂等/不同 key 冲突；红先证齐。 |
| 失败回退 | fixed 单写者安全模式；关闭 adaptive 迁移；fail-closed。 |
| 拓扑 / 依赖 | 依赖 TX-2；F701 lease/fencing；与 TX-4/5 可并行（P-TX-3）。 |
| 成本 / 窗口 | 并发/抢占/迁移注入；F40 墙；资源门。 |
| 禁止项 | 静默 claim/覆盖；AEP 并行当解法；旧 token 重试；split-brain 放行；无界重试。 |

### `TX-7` 接口与消费者

| 项 | 内容 |
|---|---|
| 角色 / 边界 | 接口一致性者。负责 pyi/schema 定稿、BP/IS 契约测试、兼容矩阵、错误码映射；不改 BP/IS 产品代码（只加测试/夹具），不定义核语义。 |
| 交付物 | 最终 pyi/schema；消费者契约测试；兼容矩阵；错误码映射；旧 abort/busy 回归；`tx/interface/**`、`tx/consumers/**`。 |
| 消费者 | BP、IS、INT、GN-004、人类。 |
| 验收 | FC-TX-7 + 7.1/7.2/7.3；BP/IS 只消费允许字段；confirmed 不伪造；旧语义不破；失败关闭；红先证齐。 |
| 失败回退 | 回退兼容模式；native 关闭；TX-1 契约草案保留。 |
| 拓扑 / 依赖 | 依赖 TX-1..6；BP/IS 接口在 topology §九；最后执行（P-TX-4）。 |
| 成本 / 窗口 | 契约测试 + live 旧消费者回归；F40 墙。 |
| 禁止项 | 消费者定义核字段；双写/双库；丢字段；桥/UI 自定义终止；让 BP/IS 改主 FC。 |

## 三、[P] 组（保持原编号与语义，不新增）

| 组 | 成员 | 并行依据 | 前置 |
|---|---|---|---|
| `P-TX-1` | `TX-1` | 契约冻结前单点 | P0 / V2 / CP1 写面 |
| `P-TX-2` | `TX-2` + `TX-3` | exactly-once 与 confirmedAt 文件级隔离；均依赖 TX-1 契约 | TX-1 |
| `P-TX-3` | `TX-4` + `TX-5` + `TX-6` | scope/replay/fencing 文件隔离；共享 TX-2/3 契约；装置错峰 | TX-2/3 |
| `P-TX-4` | `TX-7` | 接口依赖 TX-1/2/3/4/5/6 | 前六点 |

> 并行宽度由资源门/装置窗口决定；资源紧张时缩宽/串行，**不得删除语义层**，不得改 MIS/波次。

## 四、逐次委派台账（逐次一行；禁止编造 ID）

> `actual agent id` 未启动时保持“待回填（启动后由拉起方从 task 工具结果逐字填入 `task_id`）”；禁止填“已完成/成功/第 N 次”等状态描述；主线程内联写“主线程（非 subagent）”。嵌套委派时沿拉起链登记每级 `task_id`。

| 阶段标签 | [P]组 | subagent_type | 任务包 | 上下文 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| `TX-1` | `P-TX-1` | general | 契约/状态机 | 本文件 §二 TX-1 + spec §四/§五 | `tx/contract/**` | `checklist.md` | TX 前草案 | 待回填 | 未开始 |
| `TX-2` | `P-TX-2` | general | exactly-once/post-terminal/recovery | 本文件 §二 TX-2 + spec §四/§5.4 | `tx/exactly_once/**` | `checklist.md` | native 关闭 | 待回填 | 未开始 |
| `TX-3` | `P-TX-2` | general | confirmedAt/state | 本文件 §二 TX-3 + spec §4.3/§5.4 | `tx/confirmed/**` | `checklist.md` | pending/unavailable | 待回填 | 未开始 |
| `TX-4` | `P-TX-3` | general | scope/cascade | 本文件 §二 TX-4 + spec §5.2/§5.3 | `tx/cascade/**` | `checklist.md` | node-only | 待回填 | 未开始 |
| `TX-5` | `P-TX-3` | general | replay/rebuild | 本文件 §二 TX-5 + spec §5.1 | `tx/replay/**` | `checklist.md` | 只读快照 | 待回填 | 未开始 |
| `TX-6` | `P-TX-3` | general | fencing/lease/idempotency | 本文件 §二 TX-6 + spec §5.5 | `tx/fencing/**` | `checklist.md` | fixed 单写者 | 待回填 | 未开始 |
| `TX-7` | `P-TX-4` | general | interface/consumers | 本文件 §二 TX-7 + spec §六 | `tx/interface/**` | `checklist.md` | compat-only | 待回填 | 未开始 |

**台账纪律**：

- 每次拉起/续接都写一行；续接同一子代理必须使用原 `task_id`，不得新建“同名新代理”。
- 看到 `task_id` 立即逐字落盘；未看到写“当前不可判定”，不得猜。
- 第二落点 = 本子支线 `checklist.md`；共享 `note.md` 仅 PL/主线程写。
- 嵌套：TX-1..7 若再拉起子代理，由拉起方捕获 `task_id` 并沿链登记；父不得替子编造 ID。

## 五、依赖与顺序

- **严格链**：`TX-1 → TX-2/3 → TX-4/5/6 → TX-7`。
- **外部依赖**：F701 四平面/durable terminal/`/state`/fencing；`public/` s0601 + V2；CP1 写面；F40；桥/U0 审计；session 树注册表只读。
- **非依赖**：F34 R14（后置尾巴，**不进入 TX 依赖链**）；MB 基线（非阻断输入）。
- **波次关系**：TX 落在 F701-a W1（契约）/ W2（实现）/ W3（接口与对账），不新增波次；W4/W5 由 INT/TAIL 承接。
- **失败回退**：见 §二各叶；任何回退不得丢失已确认 terminal，不得产生第二真相。

## 六、双通道测试计划（缺通道 B = 计划不完整）

| 点 | 通道 A（过饱和机械化） | 通道 B（提示词注入 → 端到端 → 逐环机判） | 证据 |
|---|---|---|---|
| TX-1 | schema 校验；状态机单测；非法转移；版本/签名断言；红先证 | 终止注入 → accepted→pending→confirmed 逐环机判 | `tx/contract/**` |
| TX-2 | 两跑；并发 16；DB/事件计数；post-terminal 反例；崩溃恢复 | 长任务中 stop → terminal 恰一次；terminal 后无 part/tool | `tx/exactly_once/**`、`tx/post_terminal/**`、`tx/recovery/**` |
| TX-3 | 四时间顺序；延迟夹具；`/state` 断言；verify 失败注入 | stop → `/state` 读回 accepted/confirmed；pending 不误报终止 | `tx/confirmed/**`、`tx/state/**` |
| TX-4 | 目标集矩阵；digest；非法组合；子失败注入 | node/subtree/set 提示词注入 stop；无关分支仍运行 | `tx/cascade/**` |
| TX-5 | 0/after_seq 等价；gap；重建 hash；断流注入 | stop 后断流重连；`Last-Event-ID` 续读一致 | `tx/replay/**`、`tx/rebuild/**` |
| TX-6 | 旧 token/过期 lease；并发接管；幂等冲突；迁移注入 | kill executor/迁移中 stop → 无 split-brain、1 条 terminal | `tx/fencing/**`、`tx/idempotency/**` |
| TX-7 | 消费者契约；兼容矩阵；错误码映射；旧回归 | 旧 abort/busy + 新 terminal 同场景；旧消费者不破 | `tx/interface/**`、`tx/consumers/**` |

**红线**：所有正式执行/复跑/取证经 `test_entry_adapter.py`；每案红先证两跑制；器械自检先于红/绿；行为系统必须走提示词注入；无装置窗口如实 `当前不可判定`；F40 九件套 + TX 四追加文件齐。

## 七、执行顺序与停手

1. `TX-CP0` 入口门（spec/checklist/tasks 已读、P0/V2/CP1/F40/资源）。
2. `TX-1` → `TX-CP1`（V2/s0601）。
3. `P-TX-2`（TX-2/3）→ `TX-CP2`。
4. `P-TX-3`（TX-4/5/6）→ `TX-CP3`。
5. `P-TX-4`（TX-7）→ `TX-CP4`（TX 内部候选；GN-004）。
6. 向 F701-a PL/人类汇报；**不宣称闭合**；提醒 R14 尾巴。

**停手**：契约未冻结、exactly-once 与级联/性能冲突、scope 无法精确、confirmedAt 不可读、lease/fencing 异常、共享核/桥不可用、F40 拒绝、资源门失败、想改断言让测试过 → `BLOCKED`/`当前不可判定` + 证据 + 2–4 选项 + `parent_task_id`；不得私了。

## 八、汇报清单（TX 完成时；不得宣称闭合）

- [ ] TX-1..7 状态表（四值/未证明）+ 证据路径
- [ ] 契约变更（文件/版本/semver/s0601/V2）
- [ ] 测试摘要（单测/契约/并发/故障/live；红先证；F40）
- [ ] FC-TX-1..7 + 子判据逐条状态
- [ ] 已证明 vs `未证明`/`当前不可判定`/`BLOCKED`/`FAIL`
- [ ] 残余风险（崩溃窗口/时钟/lease/cascade/兼容/性能）
- [ ] 跨文件建议（BP/IS/MB/INT/F34；只建议不改）
- [ ] R14 提醒（TX 不跑 R14；F701-a 全局闭合仍需 R14）
- [ ] 主 spec §十七 R1–R6 结构齐；Q1–Q10 逐条回答；证据按 §十八 PR-1..PR-5 分类
- [ ] AD-1..AD-5 记录齐（开工声明 / 非目标检查 / 单一真相 / 优化可观测性 / 硬触发）
- [ ] 结论写“TX 未闭合”或“TX 内部候选完成，F701-a 未闭合”

## 九、交接（三段，强制）

- **(1) 工程过程**：已把 TX 三件增强为无上下文可执行规格；已补五态模型、字段、scope/cascade、四时间、fencing/lease、消费者边界、错误码、叶级七项 brief、验证矩阵、红先证/F40、反局部最优、汇报模板。未改主四锚/其他子支线/产品代码/public。
- **(2) 交接状态**：TX `未闭合（增强草案）`；TX-CP0 入口门未过；V2/s0601 未过；实现未开始；证据未取得；台账 actual agent id 待回填。
- **(3) 最终结果**：TX 执行骨架成立；未闭合项 = V2/s0601、CP1 写面、TX-1..7 实现与双通道证据、BP/IS 接口测试、GN-004、R14 提醒。**不得**据此宣称 TX 或 F701-a 闭合。

## 十、变更区（append-only）

> v1（2026-11-15）：TX 初版；TX-1..7 工作包、P-TX-1..4、双通道计划、台账占位。
> v1.1（2026-11-15）：无上下文可执行增强。补执行前门、逐点步骤、TX-1..7 七项叶级 brief、台账纪律（禁止编造 ID/嵌套登记）、依赖/波次关系（TX 落在 W1–W3，不新增波次）、双通道用例映射、停手与汇报清单。主 FC-TX-1..7、TX-1..7、P-TX-1..4、MIS/波次/27 叶点均未改；R14 仍外置。
