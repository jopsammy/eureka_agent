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
> v1.2（2026-11-15，TX lead）：§二 七项 brief 已由 §十一 补齐**显式 `time_wall`** 与 **AD-1 硬门四问**（按 MB `spec §3.6` 同模板）；补齐前未 dispatch 任何 TX 叶。主 FC/TX 点/P 组/波次/MIS/27 叶点未改。

---

## 十一、叶级派发门补齐（v1.2；`time_wall` + AD-1 四问；补齐前禁止 dispatch）

> **补门结论**：§二 已含七项（角色/边界、交付物、消费者、验收、失败回退、拓扑/依赖、成本/窗口）+ 禁止项；本表补齐两项**缺项**：① 显式 `time_wall`（case / 片 / step / stall / 资源阈值 / finally 清理 / 证据落点）；② AD-1 硬门（服务 FC + 用户可观测结果 + TX 意图对齐四问）。
> **派发纪律**：任一叶缺本表对应行、或 `time_wall` 任一字段为空 ⇒ **委派无效，不得 dispatch**（`rules-7-a §八` + 主 spec §15.1 IA-1 + §16.4 AD-1）。
> **四问口径**（主 spec §15.2 TX 行）：① 终止是否可被外部**确认一次且仅一次**？② `scope/cascade` 是否明确？③ 桥/UI 是否仍可能自定义终止？④ 是否把**受理**当终止？
> **`time_wall` 统一值（逐叶继承，特殊项就地标注）**：case ≤120s / 片(whole) ≤300s / step ≤30s / stall 30s / 本进程 RSS ≤1024MB / 系统 avail ≥6144MB / **finally 清理**（只按适配器记录的 PID 树 `taskkill /PID <pid> /T /F`；禁按名/端口杀；不触碰 dev/共享核桥/人类 Cherry）/ 证据落点 `test_reports/f701a/tx/<leaf 段>/**` + 第二落点本子支线 `checklist.md`。**>120s ≤300s** 需 `--approved-overrun --approval-ref`；**>300s** 需 `--human-approved`；**>5min** 需跑前人类授权。

| 叶 | ① 服务 FC | ② 用户可观测结果（禁止只报局部指标） | ③ AD-1 四问自答 | ④ `time_wall`（case/片/step/stall/资源/清理/证据） | ⑤ 写面（唯一） |
|---|---|---|---|---|---|
| `TX-1` | FC-TX-1（+1.1 五态/字段/错误码/示例；1.2 pyi/schema/s0601/V2） | 契约冻结后：`/state` 字段集确定、`TerminalEvent` 字段不漂移（下游 BP/IS 可据此投影且不丢字段）；schema+示例+非法用例可机判复算 | ① 是——`confirmed` 布尔 = `status=confirmed ∧ integrity=verified`，且 `(session_id, idempotency_key)` 唯一 ⇒ 可确认一次；② 是——§5.2/§5.3 边界表 + 非法组合表；③ 否——写权表钉死：TX 只消费/真相热面单写，桥/UI 零写权；④ 否——`accepted_at` 与 `confirmed_at` 字段级分离 + `state=stopping ⇒ terminal_confirmed=false` | 120s / 300s / 30s / 30s / RSS≤1024MB、avail≥6144MB / 纯离线无子进程残留（清理=确认工作目录无临时进程）/ `tx/contract/**` | `test_reports/f701a/tx/contract/**`；第二落点 `checklist.md`（`public/` 仅 V2+s0601 后由 Geass 写） |
| `TX-2` | FC-TX-2（+2.1/2.2/2.3） | 停止后**不再产生新输出/工具调用**（无 post-terminal）、同一会话只出现一个终态；崩溃重启后用户仍只看到一次终止 | ① 是——唯一约束 + 幂等键 + 恢复 adopt，`terminal_count=1`；② 是——scope 快照作为 commit 守卫输入；③ 否——执行面只发 `stop_ack`，terminal 仅真相热面写；④ 否——`accepted` 不写 terminal、不推进可见终态 | 120s / 300s / 30s / 30s / 同上 / 崩溃注入后按 PID 树清理子进程 / `tx/exactly_once/**`、`tx/post_terminal/**`、`tx/recovery/**` | 真相热面 terminal commit 写面（CP1 登记前不得开工） |
| `TX-3` | FC-TX-3（+3.1/3.2） | 用户停止后先看到「停止中」，确认后才显示「已终止」；`/state` 可外部读到 `accepted_at`/`confirmed_at`/`terminal_confirmed` | ① 是——`confirmed_at` 只在 commit+verify 后非空，`terminal_confirmed` 唯一判据；② 是——`TerminalView.scope/cascade` 摘要随视图暴露；③ 否——视图只读投影，source 区分 `kernel`/`bridge_compat`；④ 否——accepted 后强制 `terminal_confirmed=false` | 120s / 300s / 30s / 30s / 同上 / 延迟停止夹具按时序释放 / `tx/confirmed/**`、`tx/state/**` | `/state` 投影实现写面（CP1 登记） |
| `TX-4` | FC-TX-4（+4.1/4.2） | subtree 停止只停目标子树、**无关分支继续运行**；父级在子未确认前不显示已终止 | ① 是——每目标各自一条 terminal、计数按目标集核算；② 是——`scope_snapshot` + `digest` + `cascade_report` 逐目标归因；③ 否——scope/cascade 由 TX 解析，桥/UI 不得扩张范围；④ 否——`terminal_pending` 与 `stopping` 均非终止 | 120s / 300s / 30s / 30s / 同上 / 子目标失败后逐目标清理 / `tx/cascade/**` | scope 解析/cascade 编排写面（CP1 登记）；树注册表只读 |
| `TX-5` | FC-TX-5（+5.1/5.2） | 断流重连后**不重复、不丢**终止事实；重放看到的终态与在线一致 | ① 是——`(session_id, seq)` 唯一 + `after_seq` 排他 → 重放不产生第二条；② 是——重放只还原真相，不重算 scope；③ 否——读模型非权威，不得补写 terminal；④ 否——重放不制造 terminal | 120s / 300s / 30s / 30s / 同上 / 断连注入后释放 socket / `tx/replay/**`、`tx/rebuild/**` | replay/read model 写面（CP1 登记） |
| `TX-6` | FC-TX-6（+6.1/6.2） | 双击/并发停止**不出现两条终态**；executor 迁移/被杀后仍只有一个终止事实 | ① 是——fencing token + 唯一约束，旧 token 显式 `TX_FENCED`；② 是——并发只影响提交者，不改目标集；③ 否——桥/UI 无 token 写权；④ 否——lease 过期不产生终止，`unavailable` 表示不可判定 | 120s / 300s / 30s / 30s / 同上 / 迁移注入后清理旧 holder / `tx/fencing/**`、`tx/idempotency/**` | fence/lease 前置检查写面（CP1 登记） |
| `TX-7` | FC-TX-7（+7.1/7.2/7.3） | 旧消费者（旧 `abort` 回执/`busy`）**不破**；新终端只在核已确认后出现（UI 无乐观终止） | ① 是——消费者只消费 `confirmed` 布尔，不得自算；② 是——消费侧只透传 scope/cascade 摘要；③ 否——契约测试断言桥/UI 无生成/补齐 terminal 路径；④ 否——旧 `abort` 成功仅表示受理 | 120s / 300s / 30s / 30s / 同上 / live 旧消费者回归后清理实例 / `tx/interface/**`、`tx/consumers/**` | 契约测试/夹具写面（不改 BP/IS 产品码） |

> **AD-1 落点**：本表即 AD-1 记录（`topology §十七` AD-1 挂靠“每个工作包开工前”）；开工声明与检查点结果追加到 `checklist.md §二/§三`，不写 `note.md`（note 仅 PL 写）。
> **补齐记录**：2026-11-15，TX lead（本会话）补齐 TX-1..7 的 `time_wall` 与 AD-1 四问；补齐动作先于任何 TX 叶 dispatch ⇒ **未发生“缺 brief 先派发”违规**。W1 仅执行 TX-1；TX-2..7 保持 `未开始`。

---

## 十二、台账回填（append-only · 2026-11-15）

> 字段不可删减；`actual agent id` 逐字抄录；未见即写「当前不可判定」，禁填状态描述。

| 阶段标签 | [P]组 | subagent_type | 任务包 | 上下文 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id（逐字） | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| `TX-1` | `P-TX-1` | **主线程/中层内联（非 subagent）** | 契约草案 + 离线红先证 | 本文件 §二 TX-1 + §十一 + spec §四/§五/§六 | `test_reports/f701a/tx/contract/**` | `checklist.md §十四` | 保留草案；BP/IS 仅兼容 | **不适用（内联执行，无 task 工具 ID）** | `BLOCKED(V2)` |
| `TX-1-VERIFY-A` | `P-TX-1` | general | 盲复算 oracle + 独立复跑 | `contract/**` + TX spec §4.2/§4.5/§6.4 | `contract/review/A/**` | `checklist.md §14.4` | 复算不一致 → 回 TX-1 | `ses_e21e53be5ffeh9j3fFfY6JkP4k` | 完成（PASS，两轮续接） |
| `TX-1-AUDIT-B` | `P-TX-1` | general | 对抗审计（找洞）+ 修复复核 | `contract/**` + TX spec 全文 | `contract/review/B/**` | `checklist.md §14.4` | 发现 HARD → 回 TX-1 修 | `ses_e21e538adffeAdwvsDep5BXFBO` | 完成（终态 PASS，5 轮续接） |
| `TX-1-AUDIT-B-N1` | `P-TX-1` | general（B 叶拉起） | 独立盲复核（轮1） | 由 B 叶派发 | `contract/review/B/independent_recheck.md` | 同上 | — | `ses_e21dcf0abffewkvDKxHDp36my6`（B 叶报告，逐字转录） | 完成 |
| `TX-1-AUDIT-B-N2` | `P-TX-1` | general（B 叶拉起） | 独立盲复核（轮2） | 同上 | 同上 | 同上 | — | `ses_e21d1d98effeDIN0X8VChkHPph`（B 叶报告） | 完成 |
| `TX-1-AUDIT-B-N3` | `P-TX-1` | general（B 叶拉起） | 独立盲复核（轮3） | 同上 | 同上 | 同上 | — | `ses_e21c85676ffeMR2fIPGuMfrRYp`（B 叶报告） | 完成 |
| `TX-1-AUDIT-B-N4` | `P-TX-1` | general（B 叶拉起） | 独立盲复核（轮4） | 同上 | 同上 | 同上 | — | `ses_e21bb117cffeg6QkwS4czJ1ydH`（B 叶报告） | 完成 |
| `TX-1-AUDIT-B-N5` | `P-TX-1` | general（B 叶拉起） | 独立盲复核（轮5） | 同上 | 同上 | 同上 | — | `ses_e21b037dbffeUzCldrccJnzKZO`（B 叶报告） | 完成 |

**台账纪律执行说明**：

- TX-1 本体由 TX lead **内联**完成（契约设计与判据不可分割，委派会产生"契约作者 ≠ 判据作者"的二次漂移）；按规则注明「非 subagent」，未编造 ID。
- A/B 两叶的 `task_id` 均在拉起当次从 task 工具结果**逐字**捕获并立即落盘；B 叶自拉起的 N1–N5 由其自述报告转录（**来源标注为 B 叶报告**，非本线程直接观测）。
- 续接均使用原 `task_id`（A 续接 1 次、B 续接 4 次），未新建"同名新代理"。

### 12.1 停手/闸门状态

| 项 | 状态 | 说明 |
|---|---|---|
| `TX-CP1` 契约冻结 | **未过** | 需 V2 人类裁决 + s0601 + Geass 落 `public/` |
| E1 语义主权（终止由谁定义） | **已登记未裁** | 与 f39 终止记录的 C-1..C-4 张力 → 交 V3（见 `alignment_*` §三） |
| `public/` 写入 | **未发生**（正确） | 仅提案 diff/CHANGELOG 条目 |
| TX-2..7 | **未开工**（正确） | 等 TX-CP1 |

### 12.2 三值

`TX-1 = BLOCKED(V2)`；TX 子支线 = `未闭合`；`F701-a = 未闭合`；`R14 = 未跑`。

---

## 十三、W2 前置批（append-only · 2026-11-15）

> 写者：TX lead。范围：V2 裁决落账复核 + review/C 判读 + E-1 回归锁（方案 A）+ TX-2 草案实现 + 验证。
> **口径**：V2=`awaiting_human`（submission `f701a-v2-terminal-20261115-01`）；**public 零写入、契约未冻结**。

### 13.1 V2 裁决落账复核（25/25）

| 项 | 结果 | 证据 |
|---|---|---|
| D1/D2/D3/D4/D5/D6/D7 + C-1 + pyi 2.1.0 + CHANGELOG + s0601 + governance 记录 | **25/25 PASS** | `test_reports/f701a/tx/contract/V2_LANDING_CHECK.json`（`v2_landing_check.py` 可复算） |
| 契约套件复跑 | RED 14/14、GREEN 21/21、PASS | `tx/contract/evidence/TX1-V2-CONFORMANCE-04/**` |
| review/C 判读 | `PASS（契约层）`；D1 未误伤 subtree；拒点断言非恒真 | `tx/review/C/REREAD.md` |

### 13.2 E-1 回归锁（方案 A：新核单一写路径，opencode 零改动）

| 用例 | 结果 | 证据 |
|---|---|---|
| A-1 port 旧 token | 显式 `EUREKA_FENCING_STALE`，行数不变 | `event/test_event.py`；`tx/tx2/evidence/E1-REGRESSION-LOCK/a1_a4_green.log` |
| A-2 **过期 active 租约** | 显式拒绝（`lease_state=expired`）；**修复前为红**（`DID NOT RAISE`） | `a2_red.log` / `a1_a4_green.log` |
| A-3 HTTP 通道 post-terminal | 409 + `EUREKA_SESSION_TERMINAL` | 同上 |
| A-4 16 并发同 token | 成功 16 == 落账 16 | 同上 |
| 产品改动 | `store._assert_lease_active` 增过期判定（`store.py:788-808`） | `tx/fence/audit.md §九` |

### 13.3 TX-2 实现（草案基线，非冻结）

| 文件 | 内容 |
|---|---|
| `event/terminal_txn.py`（新） | 五态机 + 守卫 + 幂等 `(session_id,idempotency_key)` + 唯一 `terminal_id/event_id` + 先查 terminal 再 adopt + 恢复幂等 + 四时间校验 |
| `event/store.py` | 最小追加：`terminal(terminal_id=...)` 可选参数（既有语义不变）；过期租约判定 |
| `event/test_terminal_txn.py`（新） | 14 用例（含 O-1：terminal 已存在 + 租约过期 → adopt 不落 failed） |
| `test_reports/f701a/tx/tx2/run_tx2_two_run.py`（新） | 两跑制 + 7 场景 + 内嵌 pytest 功能回归 |

**验证**：`TX2-TWO-RUN-04` → adapter PASS，**RED 7/7 + GREEN 7/7 + pytest rc=0**，wall 3.66s，12 文件齐；全量 `pytest` = **318 passed / 50.0s**。

**修复的两处自建缺陷（先红后绿）**：
1. **O-1（复核叶 D 发现，HARD）**：terminal 已存在 + 租约过期时，原实现先撞 fence → 事务落 `failed` 而真相面已有 terminal（控制面/真相面分叉，且 failed 无出边）。修法 = `commit` **先查 terminal → adopt**；新增 `test_commit_adopts_even_when_lease_stale`。
2. **R-3（复核叶 D 发现）**：`executescript` 隐式 COMMIT 破坏显式事务 → 改逐条 `execute`。
3. **测试侧 flake（D-T4）**：`threading.Barrier(timeout=5)` 在负载下可能 broken → 超时改 30s 且捕获 `BaseException` 计入 errors（防止"少线程仍绿"）；登记为测试缺陷，非产品红。

### 13.4 台账回填（逐字）

| 阶段标签 | subagent_type | 任务包 | 第二落点 | actual agent id（逐字） | 状态 |
|---|---|---|---|---|---|
| `TX-1-V2-CONFORMANCE` | 主线程/中层内联（非 subagent） | V2 落账 + 契约复跑 | `checklist.md §十五` | 不适用（内联） | 完成（25/25；RED14/GREEN21） |
| `TX-REVIEW-C`（中断批） | general（前序） | V2/C-1 探针 | `tx/review/C/REREAD.md` | **当前不可判定**（批被中断，未捕获 task 工具返回值） | 产物已判读（30RED/52GREEN） |
| `TX-2` | 主线程/中层内联（非 subagent） | 五态事务实现 + 两跑 | `checklist.md §十五` | 不适用（内联） | `TX2-TWO-RUN-04` PASS |
| `TX-REVIEW-D` | general | 独立复核（对抗探针/写面合规） | `tx/review/D/VERDICT.md` | `ses_e215ab7cbffemLJAFrTIlmCZjM` | 完成（D1–D4 PASS；O-1/R-3 已修） |

### 13.5 三值

- `TX-1` = **`BLOCKED(V2/public)`**（契约草案已按 V2 落账；public 零写入 → 未冻结、1.2 未证明）。
- `TX-2` = **`未闭合`**：FC-TX-2.1 `已证明`（16 并发 1 条）、2.2 `已证明`（post-terminal 拒绝）、2.3 **部分**（模拟"terminal 已写/行未 confirmed"窗口 + adopt 幂等；**真实进程 kill 崩溃窗口未跑**）。
- TX 子支线 = `未闭合`；`TX-3` **未启动**；`F701-a` 未闭合；`R14` 未跑。

---

## 十四、FC-TX-2.3 真实崩溃/接管窗口（append-only · 2026-11-15 第二批）

> 脚本：`test_reports/f701a/tx/tx2/run_tx2_3_crash.py`（父 + `--child` 子进程）。
> **真实崩溃判据**：子进程在断点 `os._exit(code)`（跳过 finally/atexit）→ 父进程校验 `returncode` 精确码 + `graceful.marker` **不存在** + `marker.pid == child_pid`；另 1 例 `taskkill /PID <child> /T /F`（只杀自有 PID）。

### 14.1 四窗口结果（两跑一致）

| 窗 | 崩溃点 | 崩溃时快照（父侧独立读库） | 恢复后 | 结论 |
|---|---|---|---|---|
| `W-a` | terminal 已提交、txn 未 confirmed | `terminal_count=1`、`txn=terminal_pending`、rc=23、graceful=F | adopt=1、`terminal_count=1`、`confirmed` | **PROVEN** |
| `W-a2` | 同上 + **外部 taskkill /F** | 同上；kill rc=0（stdout 含目标 PID） | adopt=1、count=1、`confirmed` | **PROVEN** |
| `W-b` | pending、无 terminal | `terminal_count=0`、rc=24 | 无 token：`needs_token=1` 状态不变；有 token：committed=1、count=1 | **PROVEN** |
| `W-c` | accepted + `execution.stop_ack`（无 pending/terminal） | `event_count=1`、`terminal_count=0`、rc=25 | 有 token：committed=1、count=1、seq 连续 | **PROVEN** |

### 14.2 fencing 冲突（V-F2 / V-F4 等价）

| 案 | 注入 | 结果 |
|---|---|---|
| `F2` | 结构化过期（可注入时钟 +60s）→ 新 holder 接管 token=2；16 并发：8×旧 token / 8×新 token | 旧成功 **0**、新成功 **8**、旧错误码 `["EUREKA_FENCING_STALE"]`、`split_brain=0`、事件 8 条（token 全=2）、terminal 恰 1（8 并发 commit 全 confirmed） |
| `F4` | 过期→old 取 token=2 → 再过期→new 取 token=3；旧 token 写；旧 token 对已确认事务 commit | 单调 2→3；旧写 `EUREKA_FENCING_STALE`；新提交 `confirmed`；旧回放 **`TX_FENCED`**；`terminal_count=1` |

### 14.3 恢复幂等（N=3）

`adopts=[1,0,0]`、`terminal_counts=[1,1,1]`、`states=[confirmed×3]`、`seq` 连续；子进程 rc=23、graceful=F。

### 14.4 两跑一致 + 证据

| 项 | 值 |
|---|---|
| 两跑 | `TX23-RUN-07` / `TX23-RUN-08`，均 PASS，RED **7/7**、GREEN **7/7**，`facts_digest` **逐字相同** |
| 墙 | wall **2.60s** / 120s；adapter RSS ~27MB、child RSS 峰值 <120MB；avail ≥10GB；orphans=0 |
| 九件套 + TX 追加 | 12 文件齐（`assertions/red_green/fixture`） |
| 早期演化（保留） | `TX23-RUN-01..06`（含 digest 归一化前的两次不一致 → 已定位为"随机 id 参与摘要"，非产品漂移） |
| 复核叶 E | `tx/review/E/VERDICT.md`；E1 两跑与 TX 两跑 digest 全同；E2 四窗 PROVEN；E3 三消融全变红；E4 产品/public 零越界 |

### 14.5 复核发现的缺陷与修复（先红后绿）

| ID | 问题 | 修法 | 证据 |
|---|---|---|---|
| **R-E1** | 已 `confirmed` 事务的 commit 在 token 校验前早退 → 被 fence 淘汰的旧 holder 拿到"回放成功" ack（控制面 fail-open） | `commit` 在 confirmed 分支比对终端记录 token；不一致 → **`TX_FENCED`**（真相面不变） | `terminal_txn.py` confirmed 分支；`test_commit_replay_with_stale_token_is_fenced`；F4 断言收紧为 `== "TX_FENCED"` |

### 14.6 台账回填

| 阶段标签 | subagent_type | 任务包 | 第二落点 | actual agent id（逐字） | 状态 |
|---|---|---|---|---|---|
| `TX-2.3-CRASH` | 主线程/中层内联（非 subagent） | 崩溃窗口 + fencing + 幂等 | `checklist.md §十六` | 不适用（内联） | `TX23-RUN-07/08` PASS |
| `TX-REVIEW-E` | general | 独立复核（崩溃真实性/消融/合规） | `tx/review/E/VERDICT.md` | `ses_e2120a2e3ffeZ9p2fZtrKLj42M` | 完成（E1–E4 PASS；R-E1 已修） |

### 14.7 三值（本轮更新）

- `FC-TX-2.3` = **`已证明`**（限定：4 个定义窗口 + 单机 SQLite + 本实现提交边界；见 §十六 残余）。
- `TX-2` = **`已证明（限定）`**（2.1/2.2/2.3 均有独立证据；**契约未冻结**，仍不得称 TX-CP2 过）。
- TX 子支线 = `未闭合`；`TX-3` 未启动；F701-a 未闭合；R14 未跑。

---

## 十五、FC-TX-2.3 收紧批：DB 事务中途崩溃 + 建表迁移评估（append-only · 2026-11-15 第三批）

### 15.1 注入点（file:line，不改产品语义）

| 点 | 位置 | 说明 |
|---|---|---|
| 事务起点 | `event/store.py:394`（`conn.execute("BEGIN IMMEDIATE")`） | append 全流程在一个事务内 |
| p1 | `event/store.py:486`（`INSERT INTO event_sequence`） | **`event` 行已写、sequence/outbox 未写** |
| p2 | `event/store.py:503` → `event/outbox.py:190`（`INSERT INTO outbox`） | **event + sequence 已写、outbox 未写** |
| 注入方式 | 测试侧 `sqlite3.Connection.set_trace_callback` 命中即 `os._exit(31)` | 不 COMMIT、不 finally；**非**产品代码钩子 |

### 15.2 结果（两跑一致）

| 项 | 值 | 证据 |
|---|---|---|
| 崩溃真实性 | `in_transaction=true`、`delta_changes` **p1=1 / p2=2**、rc=31、`graceful` 缺失、`pid==marker.pid` | `tx/tx2/evidence/TX23B-RUN-07/**`、`RUN-08/**` |
| 未提交不持久 | 崩溃后**原生 sqlite 直读**：`event=0`、`event_sequence=0`、`outbox=0`、`seqs=[]`、`terminal_rows=0`；`terminal_txn=1`（pending 保留） | 同上（`after_crash_raw`） |
| 恢复 | 无 token：`needs_token=1`；有 token：`committed=1`、`count=1`；再恢复 `scanned=0` | 同上（`recover_1/2/3`） |
| 终态 | `confirmed`、`terminal_count=1`、`seq=[0]`（无空洞） | 同上（`final`） |
| 两跑 | `facts_digest` 逐字相同（`sha256:3c1615fe…`）；wall 1.05s / 120s；12 文件齐 | 同上 |
| 全量回归 | **320 passed / 40.0s**（基线 319 → +1 新回归） | `pytest -q`（workdir=模块i） |

### 15.3 反事实（RED 3/3 实跑）

- `R-p1`：断言「崩溃后应留半写 terminal 行」→ `AssertionError`（实际 0 行）
- `R-p2`：断言「崩溃后应留一条半写事件」→ `AssertionError`（实际 0 行）
- `R-migration`：断言「重复建表应报错」→ `AssertionError`（实际幂等）
- GREEN 3/3 通过 ⇒ `non_tautological=true`

### 15.4 建表与迁移（**未落地**）

| 项 | 值 |
|---|---|
| 现状 | `TerminalTxnStore._ensure_schema` 用 `IF NOT EXISTS` 幂等建表；**无版本号**（`PRAGMA user_version=0`）、无 `schema_migrations` |
| 幂等实测 | 同一 DB 顺序打开 3 次：无错误、结构稳定、数据保留（1/2/3 行） |
| 修复 | **R7**（复核叶 F 发现）：快路径原只判表存在 → 缺索引不自愈；已改为「表 + 两个索引都在」才跳过，并加回归 `test_schema_self_heals_missing_unique_index`（本次删两个索引 → 自愈） |
| 方案 | `test_reports/f701a/tx/tx2/terminal_txn_migration_plan.md`（A/B/C/D 对比；推荐 B：`user_version` 版本化 + 幂等 DDL + 回滚） |
| 状态 | **`未落地（待 PL/人类裁）`**；触及 `store.py` 初始化 = 架构边缘 |

### 15.5 台账回填（逐字）

| 阶段标签 | subagent_type | 任务包 | 第二落点 | actual agent id（逐字） | 状态 |
|---|---|---|---|---|---|
| `TX-2.3B-DBTXN` | 主线程/中层内联（非 subagent） | 事务中途崩溃 + 迁移评估 | `checklist.md §十七` | 不适用（内联） | `TX23B-RUN-07/08` PASS |
| `TX-REVIEW-F` | general | 独立复核（注入真实性/回滚/迁移如实/消融） | `tx/review/F/VERDICT.md` | `ses_e21148083ffe1xDdGA6F46mBAu` | 完成（终核 PASS（限定）；R7 已修） |
| `TX-REVIEW-F-N1` | general（F 叶拉起） | 外置盲复核 1 | 同上 | `ses_e211030a4ffettZGEiloqciace`（F 报告） | 完成 |
| `TX-REVIEW-F-N2` | general（F 叶拉起） | 外置盲复核 2（定点） | 同上 | `ses_e2106693effetXNoV4tm0rXA9D`（F 报告） | 完成 |
| `TX-REVIEW-F-N3` | general（F 叶拉起） | 外置盲复核 3（终核） | 同上 | `ses_e20ff84f2ffe43iL0gDDHBa4Fa`（F 报告） | 完成 |

### 15.6 三值（本批）

- `FC-TX-2.3` = **`已证明（限定）`**（见 §十七 残余：未覆盖 COMMIT/fsync 边界、掉电、并发读者、跨进程）
- `TX-2` = **`已证明（限定）`**；契约未冻结 → 不称 TX-CP2 过
- TX 子支线 = `未闭合`；TX-3/4/5 未启动；F701-a 未闭合；R14 未跑

---

## 十六、TX-4 纯函数部分（append-only · 2026-11-15 第四批）

> 范围：scope 解析 / 快照 / digest / cascade 报告 / 越界漏停判据。**不接线 `/state`**，不改 store/gateway 语义，不依赖 TX-3。
> 落点：`event/terminal_txn.py`（末尾纯函数段）+ `event/test_terminal_txn.py`（+17 用例）；证据 `tx/tx4/**`。

### 16.1 函数清单与覆盖规则

| 函数 | 覆盖 | 触发点 |
|---|---|---|
| `validate_scope_shape(session_id, scope)` | node 禁 root_id/ids；subtree 必 root_id、禁 ids；set 必非空 ids、≤256、禁 root_id | 结构非法 → `TX_INVALID_SCOPE` |
| `validate_cascade(kind, cascade)` | 四字段枚举 + 组合：node⇒policy=none；set⇒report_only；subtree+all_in_scope⇒children_first；subtree+report_only⇒policy=none；**best_effort 一律拒** | `TX_INVALID_SCOPE` |
| `resolve_scope(...)` | node=单目标；subtree=根+全后代（环检测）；set=显式 ids 去重排序；存在性/授权/跨树；**D1 仅约束 set** | `TX_NOT_FOUND` / `TX_PERMISSION_DENIED` / `TX_INVALID_SCOPE` |
| `build_cascade_report(resolution, outcomes, late_targets=...)` | `{targets_total, confirmed, failed, missing, late_targets}`；缺省 outcome 记 `missing`（fail-closed） | 未知 outcome → `TX_INVALID_SCOPE` |
| `children_first_blocked` / `assert_parent_confirmable` | `children_first` 父提交前置 = 子全 confirmed | 阻塞 → `TX_CASCADE_CHILD_FAILED`（details.blocked_children） |
| `check_scope_violations` / `assert_no_scope_violation` | 越界 = terminal ∉ `resolved ∪ late_targets`；漏停（仅 all_in_scope）= 未 confirmed 且未在 failed/missing 归因 | 越界 → `TX_INVALID_SCOPE`；漏停 → `TX_CASCADE_CHILD_FAILED` |

### 16.2 digest 方案

`digest = "sha256:" + sha256(canonical_json({"kind","root_id","ids","tree_version","resolved_targets"}))`
（`_canonical` = `sort_keys=True, separators=(',',':'), ensure_ascii=False`；目标集已排序去重）。
稳定性：树节点插入序置换 → 同 digest；`tree_version` 变 → 变；新增后代（version 不变）→ 因 `resolved_targets` 变化而变。

### 16.3 验证（两跑一致）

| 项 | 值 |
|---|---|
| 证据 | `tx/tx4/evidence/TX4-SCOPE-03/**`、`TX4-SCOPE-04/**`：adapter PASS、RED **5/5**、GREEN **5/5**、内嵌 pytest **33 passed**、`facts_digest` 相同 |
| 墙 | wall **2.61s / 120s**；12 文件齐；orphans=0 |
| 全量回归 | **337 passed / 45.7s**（上轮 320 → +17） |
| 矩阵事实 | node `[ses_root]`；subtree `[ses_a,ses_a1,ses_b,ses_root]`；set 去重排序 `[ses_a,ses_b]`；非法 10 项全部按预期错误码拒绝；set 256 过 / 257 拒；**subtree 300 子 → 301 targets 通过**（默认无上限）、`limit=10` 拒 |
| 越界/漏停 | 越界 `["ses_c"]` → `TX_INVALID_SCOPE`；漏停 `["ses_b"]` → `TX_CASCADE_CHILD_FAILED`；已归因不算漏停；`late_targets` 放行；policy=none 不判漏停 |
| children_first | 子 `failed` → blocked `["ses_b"]` 且父确认抛 `TX_CASCADE_CHILD_FAILED`；全 confirmed → 放行；independent → 不阻塞 |

### 16.4 复核发现的 HARD 与修复

| ID | 问题 | 修法 |
|---|---|---|
| **G-H1** | `resolve_scope` 把 `limit=256` 套到 **node/subtree** → 合法大 subtree 被拒（D1 是 **set-only**） | `limit: Optional[int]=None`；set 恒受 256；node/subtree 默认无上限、仅显式传 `limit=` 才限制；新增测试（300 子 → 301 通过） |

### 16.5 台账回填（逐字）

| 阶段标签 | subagent_type | 任务包 | 第二落点 | actual agent id（逐字） | 状态 |
|---|---|---|---|---|---|
| `TX-4-PURE` | 主线程/中层内联（非 subagent） | scope/cascade/violations 纯函数 | `checklist.md §十八` | 不适用（内联） | `TX4-SCOPE-03/04` PASS |
| `TX-REVIEW-G` | general | 独立复核（矩阵/digest/合规） | `tx/review/G/VERDICT.md` | `ses_e20f73622ffeOVKIZfv9A8kb6C` | 完成；G-H1 已修，HARD 关闭 |
| （G 无下级委派） | — | — | — | — | — |

### 16.6 三值（本批）

- `TX-4（纯函数部分）` = **`未闭合`**（纯函数已证明且 HARD 已关；但 `/state` 未接线、cascade 执行未落地、残余 4 项 SOFT 未裁）。
- `TX-2` = `已证明（限定）`；TX 子支线 = `未闭合`；TX-3/4 整体未启动/未闭合；F701-a 未闭合；R14 未跑。

---

## 十七、E-9 修正包（append-only · 2026-11-15 第五批）

> 范围：**只做 E-9 方案 A 草案修正**（`terminal_event` 两字段可空）。**public 零写入**；已提交 `-01` **未动、未重提**；不做 live。

### 17.1 改动清单（仅 1/7 schema；测试资产纯加法）

| # | 文件 / 区段 | 动作 |
|---|---|---|
| 1 | `contract/schema/terminal_event.schema.json` → `properties.causation_id` | `type` → `["string","null"]`；保留 `minLength:1`；`required` 不变；`$id`/1.0.0 不变 |
| 2 | 同文件 → `properties.correlation_id` | 同上 |
| 3 | `contract/pyi_diff_proposal.md`（提案侧） | 两字段 → `Required[Optional[str]]`（键必须存在、值可为 null）；**未写 public pyi** |
| 4 | `contract/examples/terminal_event_null_causation.json`（新） | 合法（两字段 null） |
| 5 | `contract/fixtures/invalid/event_empty_causation.json`（新） | 非法（空串，`minLength` 拒） |
| 6 | `contract/tests/tx1_contract_redgreen.py` | 纯加法：+映射 2；+`R15`/`R16`/`R17`/`G22`；**删除 0** |

其余 6 份 schema **逐字节未变**（复核叶 H 字节级还原证明）；D1/D3/D5/D6/D7/C-1 未动。

### 17.2 验证（两跑 + 落账未破）

| 项 | 值 | 证据 |
|---|---|---|
| 契约套件 | `TX1-E9-01` / `-02`：PASS，**RED 17/17 + GREEN 22/22** | `contract/evidence/TX1-E9-01/**`、`-02/**` |
| E-9 红先证 | R15 旧 schema 拒 null（"接受"→`AssertionError`）；R16 空串拒；R17 缺键拒；G22 新契约（null 过/空串拒/缺键拒/非 null 未误伤） | 同上 `assertions.json` |
| 非法 fixture | **33**（invalid 30 + v2 3）全拒 | 同上 G4 |
| V2 落账 | `v2_landing_check` **25/25 PASS**（D1 256 / D3 600000 / D5 required / D6 targets / D7 错误码 20 / C-1） | `contract/V2_LANDING_CHECK.json` |
| 独立复核（叶 H） | 最小性成立（字节级）、语义三态成立、消融变红、落账无放宽；`-01` 完整 content_hash 在治理层读面外 → 该项 `当前不可判定` | `tx/review/H/VERDICT.md` |

### 17.3 交付物与提交状态

| 项 | 值 |
|---|---|
| 修正包 | `contract/V2_CORRECTION_PACKAGE.md`（含变更/理由/影响面/semver/回滚/与 -01 关系/证据/复核记录） |
| payload 草案 | `contract/V2_SUBMIT_PAYLOAD_DRAFT_02.json`（`submission_id=f701a-v2-terminal-20261115-02`；`status=draft`、`submitted=false`） |
| semver | **保持 1.0.0**（public 未落盘 = 未发布；上线后再改按 MAJOR） |
| 与 `-01` | **未改动、未重提**；建议以 `-02` 提交，需人类显式裁决替换/叠加 |
| 提交状态 | **未提交、未批准**；`GOVERNANCE_SUBMIT_ATTEMPT.md` 仍 `BLOCKED`（指向 -01） |

### 17.4 台账回填（逐字）

| 阶段标签 | subagent_type | 任务包 | 第二落点 | actual agent id（逐字） | 状态 |
|---|---|---|---|---|---|
| `TX-E9-CORRECTION` | 主线程/中层内联（非 subagent） | E-9 草案修正 + 红先证 + 包文档 | `checklist.md §十九` | 不适用（内联） | `TX1-E9-01/02` PASS |
| `TX-REVIEW-H` | general | 独立复核（最小性/语义/落账/边界） | `tx/review/H/VERDICT.md` | `ses_e20d4abdeffe39t3zyMAhQ1GiG` | 完成（H1–H4 闭合；1 项不可判定） |
| `TX-REVIEW-H-N1` | general（H 叶拉起） | 盲复算 | 同上 | `ses_e20ccc60dffeOxCUaJXwPIBF5j`（H 报告） | 完成 |

### 17.5 三值

- `E-9 修正包` = **`就绪（待人类裁 / 待提交）`** —— 草案与证据齐备；**未提交、未批准**。
- `TX-1` = **`BLOCKED(V2)`**（`-01` awaiting_human；`-02` 未提交；public 零写入）。
- TX 子支线 = `未闭合`；TX-3 未启动；TX-4 未闭合；F701-a 未闭合；R14 未跑。

---

## 十八、V2 `-02` 落盘前 G-5 修复（append-only · 2026-11-16）

> 背景：`-02` 已提交（`f701a-v2-terminal-20261115-02`，`awaiting_human`，`content_hash 7546951777…06c26`）；落盘前校验判 **G-5 未过**（四项必改）。本轮**只修落盘包/脚本/文档**；public 零写入、未提交治理。

### 18.1 四项必改：before → after

| # | 问题（before） | 修复（after） | 证据 |
|---|---|---|---|
| R-4 阻断 | `validate_contract.py` 硬编码 `HERE/"schema"` → 与目标**扁平** `public/schema/terminal/*.json` 冲突 | 改为 `--schema-dir` > `EUREKA_TERMINAL_SCHEMA_DIR` > 同目录（扁平）> `./schema`；CLI 输出含 `schema_dir`；缺文件显式 `FileNotFoundError`（失败关闭） | `V2_LANDING_PACKAGE/G5_RECHECK.json`（flat/subdir/env/explicit 四项 + 消融） |
| S0601 陈旧 | `-01`、范围/计数/回滚不一致 | `S0601_PACKAGE.md` 重写：**`-02`**、**10+2** 清单、**E-9**、**17/22**、回滚 **10+2**、影响面补 U0/IS/f39、指针到包 | `contract/S0601_PACKAGE.md` |
| 缺族 CHANGELOG | S0601 item 10 无草案 | 新增 `V2_LANDING_PACKAGE/terminal/CHANGELOG.md`（1.0.0 + E-9 + 回滚） | 包内文件 10/10 |
| pyi 冲突 | §一 `on_missing` 仍含 `best_effort` | §一 仅 `Literal["fail_closed"]`（注释指向 §五 D2）；两因果字段 `Required[Optional[str]]` | `contract/pyi_diff_proposal.md` |

### 18.2 落盘包（10 + 2）

| 项 | 值 |
|---|---|
| 路径 | `test_reports/f701a/tx/V2_LANDING_PACKAGE/` |
| 内容 | `terminal/` 10 文件（7 schema + `terminal_error_codes.json` + `validate_contract.py` + `CHANGELOG.md`）+ `append/PYI_APPENDIX.md` + `root_changelog_entry.md` + `MANIFEST.json` + `S0601_CHECKLIST.md` + `LANDING_STEPS.md` + `VALIDATION_COMMANDS.md` |
| MANIFEST | `file_count_new=10`、`append_count=2`、逐文件 sha256/size；`validate_contract.py` = `bc074033…30a9`（**G-5 修复后**，原 `95db8a9c…` 已留痕） |
| 校验 | `verify_package.py` **14/14 PASS**（10 文件哈希 + 4 append 源 + 无旧名残留） |

### 18.3 验证（两跑 + G-5）

| 项 | 值 | 证据 |
|---|---|---|
| G-5 门 | **PASS 25/25**；contract_baseline **25/25** | `V2_LANDING_PACKAGE/G5_RECHECK.json` |
| 契约套件 | `TX1-E9-03` / `-04`：PASS，**RED 17/17 + GREEN 22/22**，SC-3 `examples=11 / invalid=33` | `contract/evidence/TX1-E9-03/**`、`-04/**` |
| 校验器三例 | 扁平 null ok / 空串拒（`'' should be non-empty`）/ env 与显式 `--schema-dir` 均 ok | 同上 + `VALIDATION_COMMANDS.md §3` |
| 消融（承重） | 删 schema → 显式失败（rc=1）；旧版 validator 在同一扁平目录拒绝 null → 新版通过（R-4 修复承重） | `review/I/probe_i.py`（叶 I） |
| 复核叶 I | I1/I2/I3/I5 闭合；I4 报 3 条文档残余（非阻断）→ **本轮已清**：`V2_PACKAGE.md` 32→33、`V2_LANDING_CHECK.json` 重新生成（UTF-8，25/25）、`v2_landing_check.py` 断言改 `-02` | `tx/review/I/VERDICT.md` |

### 18.4 `-02` 可用性结论（**不出 `-03`**）

- **`-02` 可用**：G-5 修复全部落在**落盘包 / 脚本 / 文档**，未改变 `-02` payload 的 `what/why/contract.semver/impact/changelog`；E-9 语义未动；`content_hash 7546951777…06c26` 不变、未重提。
- 留痕：`validate_contract.py` 内容哈希变化（`95db8a9c…` → `bc074033…`）已记入 `MANIFEST.json` 与 `V2_SUBMIT_PAYLOAD_DRAFT_02.json`（payload 未哈希引用该文件）。
- 详见 `contract/V2_CORRECTION_PACKAGE.md §十`。

### 18.5 台账回填（逐字）

| 阶段标签 | subagent_type | 任务包 | 第二落点 | actual agent id（逐字） | 状态 |
|---|---|---|---|---|---|
| `TX-G5-FIX` | 主线程/中层内联（非 subagent） | G-5 四项修复 + 落盘包 | `checklist.md §二十` | 不适用（内联） | 完成（G-5 PASS） |
| `TX-REVIEW-I` | general | 独立复核（布局/包/文档/边界/-02 可用性） | `tx/review/I/VERDICT.md` | `ses_e1e3a70bffferEisTXqmO643SB` | 完成（I1–I3/I5 闭合；I4 残余已清） |

### 18.6 三值

- `G-5`（离线可判部分）= **`已闭合`**；人类批准 / Geass 落盘 / `-01/-02` 关系裁决 = **仍待**。
- `V2` = **`awaiting_human`**（`-02` 未批准、未落盘）。
- TX 子支线 = `未闭合`；TX-3 未启动；TX-4 未闭合；F701-a 未闭合；R14 未跑。
