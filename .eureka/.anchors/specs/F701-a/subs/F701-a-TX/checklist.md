# F701-a-TX · 证据面（checklist.md）

> **共用** `../../note.md` / `../../topology.md`；本文件是 TX 的**判据 → 独立证据**映射、检查点、验证矩阵与停手条件。
> **纪律**：判据无独立证据 = 未定义；勾选至多表示动作完成，闭合须证据；`BLOCKED` / `当前不可判定` 不得写成产品红/绿。
> **当前三值**：`未闭合（增强草案；契约未冻结、实现未开始、证据未取得）`。
> **第二落点**：本文件（TX 子支线）；台账 `tasks.md §四`；共享 `note.md` 仅 PL/主线程写，TX 不写。

## 一、主 FC → 子判据 → 工作包 → 独立证据（双向覆盖）

| 主 FC（原文保留） | 子判据 | 工作包 | 独立证据（可复算） | 复算方式 |
|---|---|---|---|---|
| FC-TX-1 契约冻结 | FC-TX-1.1 五态/字段/错误码/示例；FC-TX-1.2 pyi/schema/s0601/V2 | TX-1 | `tx/contract/schema/**`、`tx/contract/state_machine.md`、`tx/contract/error_codes.json`、`tx/contract/examples/**`、s0601/V2 记录 | schema 校验 + 状态机单测 + 签名断言 |
| FC-TX-2 exactly-once + 无 post-terminal | FC-TX-2.1 并发/重试/恢复唯一；FC-TX-2.2 无 post-terminal；FC-TX-2.3 崩溃窗口 | TX-2 | `tx/exactly_once/**`、`tx/post_terminal/**`、`tx/recovery/**` | 两跑 + DB/事件计数 + late append 反例 |
| FC-TX-3 accepted/confirmed 分离 | FC-TX-3.1 四时间顺序；FC-TX-3.2 `/state` 可读/不可读不猜测 | TX-3 | `tx/confirmed/**`、`tx/state/**` | live 注入 + HTTP 断言 + 延迟停止夹具 |
| FC-TX-4 scope/cascade | FC-TX-4.1 三态目标集；FC-TX-4.2 cascade/partial report | TX-4 | `tx/cascade/**` | 目标集矩阵 + 越界/漏停断言 |
| FC-TX-5 replay/read model | FC-TX-5.1 重放一致；FC-TX-5.2 重建一致 | TX-5 | `tx/replay/**`、`tx/rebuild/**` | 断流重连 + hash/三方对账 |
| FC-TX-6 fencing/lease/idempotency | FC-TX-6.1 栅栏/接管；FC-TX-6.2 幂等/冲突 | TX-6 | `tx/fencing/**`、`tx/idempotency/**` | 并发/抢占 + 旧 token 反例 |
| FC-TX-7 接口一致 | FC-TX-7.1 BP；FC-TX-7.2 IS；FC-TX-7.3 兼容/fail-closed | TX-7 | `tx/interface/**`、`tx/consumers/**` | 消费者契约测试 + 旧消费者回归 |

**双向覆盖核对**：

- 主 FC → 工作包：1→TX-1；2→TX-2；3→TX-3；4→TX-4；5→TX-5；6→TX-6；7→TX-7；无漏。
- 工作包 → 主 FC：TX-1→1；TX-2→2；TX-3→3；TX-4→4；TX-5→5；TX-6→6；TX-7→7；无余。
- 子判据只加细，不改主 FC 编号/含义。

## 二、逐点闭合信号（TX-1..TX-7）

| 点 | 闭合信号（必须可机判/可复算） | 三值 | 证据 |
|---|---|---|---|
| `TX-1` | 五态状态机、合法/非法转移、错误码、字段表、示例齐；schema/pyi/s0601/V2 在案 | `未闭合` | `test_reports/f701a/tx/contract/**` |
| `TX-2` | 任意并发/重试/崩溃恢复：`terminal_count=1`；`post_terminal_count=0`；late append 被拒 | `未闭合` | `tx/exactly_once/**`、`tx/post_terminal/**`、`tx/recovery/**` |
| `TX-3` | accepted 后 `terminal_confirmed=false`；confirmed 仅 commit+verify 后；四时间顺序成立；`/state` 可读 | `未闭合` | `tx/confirmed/**`、`tx/state/**` |
| `TX-4` | node/subtree/set 目标集精确；越界=0、漏停=0；cascade 失败显式；partial report 完整 | `未闭合` | `tx/cascade/**` |
| `TX-5` | 0/after_seq 重放一致；断流无重复/空洞；read model 重建一致 | `未闭合` | `tx/replay/**`、`tx/rebuild/**` |
| `TX-6` | 旧 token/过期 lease 显式失败；接管单调；split-brain=0；幂等冲突显式 | `未闭合` | `tx/fencing/**`、`tx/idempotency/**` |
| `TX-7` | BP/IS 只消费允许字段；confirmed 不伪造；旧 abort/busy 不破；失败关闭 | `未闭合` | `tx/interface/**`、`tx/consumers/**` |

> 任一点证据缺失或器械自检不成立 → `当前不可判定`，不得降级为“默认完成”。
> 同一检查点连续 2 次仍不可判定 → 升级 PL/人类（L3）。

## 三、检查点（三值）

| 检查点 | 判据 | 状态 |
|---|---|---|
| `TX-CP0` 入口门 | 本 spec/checklist/tasks 已读；P0 已过；V2 状态明确；CP1 写面白名单已登记；F40 可用；资源门通过 | `未闭合` |
| `TX-CP1` 契约冻结 | TX-1 全过 + 子判据 1.1/1.2；V2 + s0601 记录；`U0_kernel_adapter.pyi` 与 `public/schema/**` 一致 | `未闭合` |
| `TX-CP2` 终止核心 | TX-2/3 全过；exactly-once/无 post-terminal/confirmedAt 有独立证据 | `未闭合` |
| `TX-CP3` 范围与恢复 | TX-4/5/6 全过；scope/cascade/replay/fencing 有独立证据 | `未闭合` |
| `TX-CP4` 接口与候选 | TX-7 全过；BP/IS 契约测试通过；旧消费者回归；GN-004 无 HARD | `未闭合` |

> `TX-CP4` 只表示“TX 内部候选”，**不表示** F701-a 全局闭合；R14 尾巴外置。

## 四、验证矩阵与用例清单

### 4.1 属性 × 层（与 spec §9.2 一致）

| 属性 | 单测 | 契约 | 并发 | 故障注入 | live 提示词注入 |
|---|---|---|---|---|---|
| exactly-once | `U-EO-1` | `C-EO-1` | `K-EO-1` | `F-EO-1` | `L-EO-1` |
| 无 post-terminal | `U-PT-1` | `C-PT-1` | `K-PT-1` | `F-PT-1` | `L-PT-1` |
| confirmedAt | `U-CF-1` | `C-CF-1` | `K-CF-1` | `F-CF-1` | `L-CF-1` |
| scope/cascade | `U-SC-1` | `C-SC-1` | `K-SC-1` | `F-SC-1` | `L-SC-1` |
| replay | `U-RP-1` | `C-RP-1` | `K-RP-1` | `F-RP-1` | `L-RP-1` |
| fencing | `U-FN-1` | `C-FN-1` | `K-FN-1` | `F-FN-1` | `L-FN-1` |
| 幂等/冲突 | `U-ID-1` | `C-ID-1` | `K-ID-1` | `F-ID-1` | `L-ID-1` |
| 兼容/消费 | `U-CP-1` | `C-CP-1` | — | `F-CP-1` | `L-CP-1` |

### 4.2 用例定义（最低验收）

| 用例 | 前置 | 注入/步骤 | 机判判据 | 证据 |
|---|---|---|---|---|
| `U-EO-1` | 临时库 + 已 accepted 事务 | 连续两次提交同内容 terminal | 第二次返回 idempotent/conflict；表内 1 条 | `exactly_once/unit/**` |
| `K-EO-1` | 同一 session | 16 并发 stop（不同 request_id） | `terminal_count=1`；一个 confirmed，其余 conflict/idempotent；无 500 | `exactly_once/concurrency/**` |
| `F-EO-1` | 可注入崩溃点 | commit 后、ack 前 kill；重启恢复 | 恢复后仍 1 条；事务 confirmed/adopt；无二次写 | `exactly_once/recovery/**` |
| `L-EO-1` | dev 实例 + 核 | 注入长任务提示词 → stop | 事件流 `session.terminal` 1 条；DB 1 条；`/state` 1 条 | `exactly_once/live/**` |
| `U-PT-1` | 已有 terminal | 直接 append 执行事件 | 拒绝 `TX_POST_TERMINAL_REJECTED`；计数不变 | `post_terminal/unit/**` |
| `F-PT-1` | pending/terminal 窗口 | 注入晚到 tool.result/part.text | terminal 后 0 条执行事件；late_append_rejected>0 | `post_terminal/fault/**` |
| `L-PT-1` | dev + 流式/工具循环 | 注入 stop | terminal 后无 part.text/tool.result；seq 连续 | `post_terminal/live/**` |
| `U-CF-1` | 延迟停止夹具 | accepted → 等待 → pending → confirmed | `accepted_at <= terminal_at <= committed_at <= confirmed_at`；accepted 后 confirmed=false | `confirmed/unit/**` |
| `F-CF-1` | verify 失败注入 | commit 后读回失败 | `state=unavailable`；`confirmed=false`；不报成功 | `confirmed/fault/**` |
| `L-CF-1` | dev + `/state` | stop 后 HTTP 读回 | `confirmed_at` 非空；`terminal_confirmed=true`；与事件一致 | `confirmed/live/**` |
| `U-SC-1` | 构造树 | node/subtree/set 解析 | 目标集/digest 精确；非法组合报 `TX_INVALID_SCOPE` | `cascade/unit/**` |
| `K-SC-1` | 父子同时 stop | 并发 node/subtree 请求 | terminal 各自 1 条；父不越界；子不漏停 | `cascade/concurrency/**` |
| `F-SC-1` | 子目标不可用 | 子 stop 超时/崩溃 | 父 `failed(cascade_child_failed)`；partial report 列出失败 | `cascade/fault/**` |
| `L-SC-1` | dev + 树 | subtree 提示词注入 stop | `stopped_ids == expected_scope_ids`；无关分支仍运行 | `cascade/live/**` |
| `U-RP-1` | 已知事件序列 | 从 0 / after_seq 重放 | terminal 等价；`seq` 无洞；after_seq 排他 | `replay/unit/**` |
| `F-RP-1` | 断流 | 中途断 SSE/连接 | 重连无重复；gap → `TX_REPLAY_GAP` | `replay/fault/**` |
| `L-RP-1` | dev + 桥 | stop 后断流重连 | `Last-Event-ID`/after_seq 续读；terminal 一致 | `replay/live/**` |
| `U-FN-1` | 两 token | 旧 token 提交 terminal | `TX_FENCED`；无写入 | `fencing/unit/**` |
| `K-FN-1` | 并发接管 | 两个 holder 同时提交 | 仅新 token 成功；split-brain=0 | `fencing/concurrency/**` |
| `F-FN-1` | pending 中 lease 过期 | 过期后提交/接管 | 旧 holder 失败；新 holder 恢复；仍 1 条 | `fencing/fault/**` |
| `L-FN-1` | dev + AEP/迁移 | kill executor/迁移中 stop | 无 split-brain；恢复后 terminal 1 条 | `fencing/live/**` |
| `U-ID-1` | 同 key | 重复请求 | 返回同一事务；无新事件 | `idempotency/unit/**` |
| `K-ID-1` | 同 session | 双击/重复 stop | 1 条 terminal；冲突码正确 | `idempotency/concurrency/**` |
| `F-ID-1` | ack 丢失 | 重试同 key | 幂等回放；不二次写 | `idempotency/fault/**` |
| `L-ID-1` | dev | 连续两次 stop | 第二次不新增 terminal；错误码显式 | `idempotency/live/**` |
| `U-CP-1` | 映射表 | BP/IS 字段消费 | 只消费允许字段；缺失 null+reason | `interface/unit/**` |
| `F-CP-1` | 旧核/缺字段 | 兼容模式 | `source=bridge_compat`；`confirmed=false`；不伪造 | `consumers/compat/**` |
| `L-CP-1` | dev + 旧消费者 | 旧 abort/列表/门控 | 旧语义不破；旧 busy 不在 accepted 后提前 idle | `consumers/live/**` |

## 五、红先证与器械自检记录

### 5.1 两跑制记录（每案必填）

| 属性 | RED 断言（期望 `AssertionError`） | GREEN 断言（期望通过） | 记录 |
|---|---|---|---|
| exactly-once | `assert terminal_count == 2` | `assert terminal_count == 1` | `red_green.json` |
| 无 post-terminal | `assert post_terminal_count >= 1` | `assert post_terminal_count == 0` | 同上 |
| confirmedAt | `assert state_after_accept["terminal_confirmed"] is True` | `assert ... is False` + `confirmed_at is None` + `confirmed_at >= accepted_at` | 同上 |
| scope | `assert stopped_ids == all_tree_ids` | `assert stopped_ids == expected_scope_ids` | 同上 |
| cascade | `assert parent_terminal.reason == "completed"`（子失败场景） | `assert parent_terminal.reason == "failed"` + `error_code=cascade_child_failed` | 同上 |
| replay | `assert len(replayed) == len(events) + 1` | `assert replayed == events` | 同上 |
| fencing | `assert stale_write_ok is True` | `assert stale_write_code == "TX_FENCED"` | 同上 |
| 幂等 | `assert request_count == 2`（同 key 期望两次事件） | `assert request_count == 1` + 回放码 | 同上 |
| 兼容 | `assert old_busy_is_false_after_accept is True` | `assert old_busy_is_false_after_accept is False` | 同上 |

**必填文件**：`red.log`（含期望的 `AssertionError` 文本）、`green.log`、`assertions.json`（`expected/actual/oracle_hash`）、`red_green.json`（两跑结论）。

### 5.2 器械自检（报红/绿前必须提交）

| 观测类型 | 自检项 | 不成立处置 |
|---|---|---|
| reload 类 | `timeOrigin` 已变 + `nav_type=reload` | `UNDECIDABLE` |
| DOM 类 | 目标锚点 `querySelector` 命中 >0 | `UNDECIDABLE`（不得报渲染缺陷） |
| 注入类 | 注入内容在核侧可检索（事件/DB/日志） | `UNDECIDABLE` |
| 进程类 | 目标 PID/端口 owner 与预期一致（IPv4/IPv6 双栈去重；禁用 `Select -First 1`） | `BLOCKED`/`UNDECIDABLE` |
| 适配器类 | `progress.txt` 有 heartbeat、`time_wall.json` 有实际墙值 | `BLOCKED`（不得 PASS） |
| 三方对账 | 事件/DB/`/state` 计数与 hash 一致 | `UNDECIDABLE` |

## 六、F40 证据契约（九件套 + TX 追加）

每个 case 目录至少：

```text
result.json           # 四值 + 判据摘要
time_wall.json        # case/whole/step/stall + 实际值
preflight.json        # 实例/端口/agent/资源/路由/provider 前置
cmd.json              # 实际命令与参数（含审批 ref）
stdout.log
stderr.log
progress.txt          # PROGRESS <json> heartbeat
resources.json        # RSS/avail
orphans.json          # 清理结果
assertions.json       # TX 追加：断言/实际/oracle hash
red_green.json        # TX 追加：RED/GREEN 两跑
fixture.json          # TX 追加：夹具/注入点/种子
reconcile.json        # TX 追加：事件/DB//state 三方对账
```

- 缺任一 mandatory 文件 → 不得 PASS。
- 审批门：默认 `case=120s` / `whole=300s` / `step=30s` / `stall=30s`；`>120s ≤300s` 需 `--approved-overrun --approval-ref`；`>300s` 需 `--human-approved --approval-ref`；`>5min` 仍需跑前人类授权。
- 清理：只按适配器记录 PID 树 `taskkill /PID <pid> /T /F`；禁止按进程名/端口模糊杀；不得触碰 dev 实例/共享核桥/人类 Cherry。

## 七、三方对账与 live 注入链

### 7.1 三方对账（每次 stop 后）

| 面 | 读什么 | 期望 |
|---|---|---|
| 核事件/DB | `session.terminal` 计数、`seq` 最大、`post_terminal` 计数 | 1 / terminal.seq / 0 |
| 控制记录 | `terminal_txn` 状态、`accepted_at`、`confirmed_at`、`cascade_report` | accepted ≤ pending ≤ confirmed；报告完整 |
| `/state` | `state`、`terminal.status`、`terminal_confirmed`、`confirmed_at`、`last_event_seq` | `terminal` / `confirmed` / true / 与事件一致 / 一致 |
| 读模型/UI | 最小终态视图 | 只在 confirmed 显示终止；pending 显示停止中 |

失败判定：任一面不一致且无法归因 → `FAIL`；任一面不可读 → `UNDECIDABLE`；前置不满足 → `BLOCKED`。

### 7.2 live 提示词注入链（通道 B）

1. 前置（spec §0.1 + F40 preflight）：实例归属、端口三源、agent API、eureka 状态、路由、provider/model/key、输入口、资源。
2. 注入长任务提示词（真实 textarea setter + input + Enter；不得直改 store/localStorage）。
3. 等到任务真实开始（事件/工具/消息可检索，不得只凭 UI）。
4. 注入 stop（真实 UI/API；不得私有写 terminal）。
5. 逐环机判：事件流行 → terminal 恰一次 → 无 post-terminal → `accepted_at` → `confirmed_at` → `/state` → 读模型/UI → 旧消费者。
6. 器械自检（§5.2）+ 红先证（§5.1）齐备后，才允许报绿。

## 八、反局部最优审计清单

- [ ] 未为降时延跳过 terminal commit / 把 accepted 当 terminal。
- [ ] 未用 AEP 并行/分片并行作为单次终止解法。
- [ ] 未因兼容丢字段/改义/压 idle。
- [ ] 未扩大 scope 全停，也未缩小 scope 漏停。
- [ ] 未在超时后假定已停。
- [ ] 未用内存/SSE idle/busy=false 推导 terminal。
- [ ] executor 未自写 terminal；桥/UI 未自定义终止。
- [ ] 未改断言/放宽阈值使测试变绿；测试变更已留痕并重跑红先证。
- [ ] 契约变更均有 V2/s0601；未私改 schema/错误码。
- [ ] 资源不足时如实 `BLOCKED`/`当前不可判定`。
- [ ] 每叶有 AD-1 声明（服务 FC + 用户可观测结果 + TX 意图四问）；检查点有 AD-2（N1–N8）记录。
- [ ] 交付前 AD-3 单一真相对账无反例；每次优化有 AD-4 可观测性对照；硬触发按 AD-5 停手。
- [ ] IA-1..IA-8 无违反（尤其 IA-2 语义主权、IA-3 上游冻结、IA-5 单一真相、IA-7 非目标）。

> 任一项不成立 → 该点不得报 PASS；按 §九 停手/升级。

## 九、重开条件与停手条件

| 触发 | 动作 |
|---|---|
| V2 契约被人类修改 | 重开 TX-1；下游暂停 |
| exactly-once 与级联/性能冲突 | 停手；评事务边界；保语义；呈 PL/人类 |
| confirmedAt 不可读/不可判定 | 回退 durable terminal 读回；视图 `unavailable`；不报成功 |
| scope 无法精确/树不可读 | node-only 安全模式；停止 subtree/set |
| lease/fencing 异常 | fixed 单写者安全模式；升级 |
| BP/IS 接口不成立 | 回退 TX-7；BP/IS 保持兼容 |
| 共享核/桥不可用/需重启 | 跨支线协同；不得单方重启 |
| 资源门失败/F40 拒绝 | `BLOCKED`；不叠加负载 |
| 想改断言让测试过 | 停手；测试变更留痕 + 重新红先证 |

**停手上报格式**：`BLOCKED(<reason>)` + 已做动作 + 证据路径 + 2–4 个选项 + 待决问题 + `parent_task_id`。不得私了。

## 十、交付前校验清单（TX 内部候选）

- [ ] FC-TX-1..7 + 子判据均有独立证据
- [ ] TX-1..7 逐点状态为四值之一，未证明项显式标注
- [ ] 契约 schema/pyi/版本/CHANGELOG/s0601/V2 记录在案
- [ ] exactly-once / 无 post-terminal / confirmedAt / scope / cascade / replay / fencing 红先证齐
- [ ] F40 九件套 + TX 四追加文件齐；无 PASS 缺证据
- [ ] 三方对账（事件/DB/`/state`）一致或已归因
- [ ] 旧消费者回归通过；兼容视图不伪造 confirmed
- [ ] 反局部最优审计清单全过
- [ ] 未改主 FC/主四锚/其他子支线/产品代码/public
- [ ] `note.md` 未由 TX 直接写（由 PL 汇总）
- [ ] R14 尾巴提醒已写入汇报；未把 R14 当 TX 闭合条件
- [ ] 汇报结论明确写“TX 未闭合”或“TX 内部候选完成，F701-a 未闭合”

## 十一、人类汇报核对（与 spec §十一 对齐）

- [ ] TX-1..7 状态表 + 证据路径
- [ ] 契约变更摘要（文件/版本/semver/s0601/V2）
- [ ] 测试摘要（单测/契约/并发/故障/live；红先证；F40）
- [ ] 主/子判据逐条状态（不只写 FC2）
- [ ] 已证明 vs 未证明（`未证明`/`当前不可判定`/`BLOCKED`/`FAIL`）
- [ ] 残余风险（崩溃窗口/时钟/lease/cascade/兼容/性能）
- [ ] 跨文件建议（BP/IS/MB/INT/F34；只建议不改）
- [ ] R14 提醒（TX 不跑 R14；全局闭合仍需 R14）
- [ ] 主 spec §十七 R1–R6 结构齐；Q1–Q10 逐条回答；证据按 §十八 PR-1..PR-5 分类
- [ ] 对外三值（已证明/未证明/当前不可判定）与内部四值映射一致；未证明项不隐藏
- [ ] 结论：未宣称闭合

## 十二、双通道与证据落点

- **通道 A**：schema/单测/两跑/DB 对账/并发/故障注入/重建。
- **通道 B**：长任务提示词注入 → stop → durable terminal → confirmedAt → `/state` → UI/旧消费者；逐环机判。
- **证据主落点**：`test_reports/f701a/tx/{contract,exactly_once,post_terminal,confirmed,state,cascade,replay,rebuild,fencing,idempotency,recovery,interface,consumers}/**`。
- **第二落点**：本 `checklist.md`；台账 `tasks.md §四`。
- **共享 note**：`../../note.md` 仅 PL/主线程写；TX 不直接写。

## 十三、交接（三段，强制）

- **(1) 工程过程**：已把 TX 从提纲增强为可执行规格；已补五态模型、字段、scope/cascade、四时间、fencing/lease、消费者边界、错误码、叶级 brief、验证矩阵、红先证/F40、反局部最优、人类汇报。
- **(2) 交接状态**：TX `未闭合（增强草案）`；TX-CP0 入口门未过；契约未冻结；实现未开始；证据未取得。
- **(3) 最终结果**：本文件提供证据骨架与停手条件；未闭合项 = V2/s0601、CP1 写面、TX-1..7 实现与双通道证据、BP/IS 接口测试、GN-004、R14 提醒。**不得**据此宣称 TX 或 F701-a 闭合。
