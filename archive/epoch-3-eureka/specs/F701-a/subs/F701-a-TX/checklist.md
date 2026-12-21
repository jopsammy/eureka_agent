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

---

## 十四、TX-1 W1 执行记录（append-only · 2026-11-15）

> **写者**：TX lead（中层，本会话）。**第二落点**：本节 + `tasks.md §十二`；`note.md` 未写（仅 PL）。
> **结论先行**：`TX-1 = BLOCKED(V2)`（契约草案与离线证据齐备；**未冻结、未落 `public/`、未开工 TX-2..7**）。

### 14.1 FC-TX-1 子判据 → 证据索引

| 子判据 | 内容 | 证据（主落点） | 状态 |
|---|---|---|---|
| `FC-TX-1.1` | 五态状态机/合法·非法转移/错误码/字段表/示例齐备；schema 校验通过 | `test_reports/f701a/tx/contract/schema/**`（7）、`state_machine.{md,json}`、`oracle/transitions_expected.json`、`error_codes.json`、`examples/**`（10） | **已证明（离线）** |
| `FC-TX-1.2` | pyi 签名与 `public/schema/**` 投影一致；s0601/V2 记录在案；版本与 CHANGELOG 一致 | **未落 public**；提案 = `pyi_diff_proposal.md`（2.0.0→2.1.0 MINOR）、`CHANGELOG_entry_proposal.md`；V2 包 = `V2_PACKAGE.md` | **未证明（待 V2/s0601）** |

### 14.2 检查点

| 检查点 | 判据 | 状态 |
|---|---|---|
| `TX-CP0` 入口门 | 三件已读；P0/V2 状态明确；CP1 写面；F40 可用；资源门 | `已过（V2=待裁；写面=证据域 only）` |
| `TX-CP1` 契约冻结 | TX-1 全过 + 1.1/1.2 + V2 + s0601 + public 落位 | **`未过`**（1.1 过；1.2 待 V2） |

### 14.3 红先证与器械自检（两跑制）

| 项 | 结果 | 证据 |
|---|---|---|
| RED（反事实必须 `AssertionError`） | **11/11 命中** | `contract/evidence/TX1-CONTRACT-OFFLINE-13/**/red_green.json` |
| GREEN（正向必须通过） | **19/19 通过** | 同上 |
| 非恒真判定 | `non_tautological=true` | 同上 |
| 器械自检 | SC-1 validator 非空转 / SC-2 meta-schema 拒破 schema / SC-3 加载计数（7 schema + 29 非法 fixture + 25 oracle 对）**全 passed** | 同上 `assertions.json.instrument_self_check` |
| F40 九件套 + TX 追加 | 9/9 + `assertions.json`/`red_green.json`/`fixture.json`（`reconcile.json` = N/A：离线契约 case 无 DB/事件/`/state` 三方源） | 同上 |
| 时间墙实测 | case wall **0.53s** / 限 120s；adapter RSS 27.7MB、child 9.1MB；avail 8.6GB；orphans=0 | 同上 `time_wall.json` / `resources.json` / `orphans.json` |
| 审批门生效证据 | `OFFLINE-01`（`whole=300s` 未带审批 → `BLOCKED`，未 spawn） | `contract/evidence/TX1-CONTRACT-OFFLINE-01/**` |

### 14.4 外置独立复核（不采信实现者自证）

| 叶 | 范围 | 结论 | 证据 |
|---|---|---|---|
| A（盲复算 + 复跑） | 独立转写 25 对转移矩阵 + 20 错误码 → 与草案 `MATCH`（差异 0）；复跑 11/19 PASS；独立器械自检 2/2（坏 out 路径报错、改坏 schema 必红） | `PASS`（仅契约离线范围） | `contract/review/A/VERDICT.md`、`diff.json`、`evidence/TX1-REVIEW-A-02/**` |
| B（对抗审计 · 5 轮） | 轮1 报 5 HARD；轮2 报 3 新 HARD；轮3 报 4 新 HARD；轮4 报 3 新 HARD；轮5 **终态 PASS**：15 根因 HARD 全关、合法示例 10/10 无误伤 | `PASS`（附 4 项 SOFT 残余 + 1 处分歧登记） | `contract/review/B/VERDICT.md`、`schema_holes.md`、`recheck{,3,4,5}/**` |

**修复方式（结构性，非逐条打补丁）**：① 内嵌 `TerminalView` 改 `$ref` 单一源（`urn:eureka:terminal:terminal-view:1.0.0`）；② 新增 `scope.targets[]`（逐目标状态，required）使「completed ⇒ 全 confirmed」可由 schema 强制；③ 算术/集合不变量落**规范性校验器** `validate_contract.py`（下游必调）；④ `$id` 全部改 URN → 裸 validator 无 registry 时 **0.02s fail-stop，无远程抓取**。

### 14.5 残余（显式，不沉默）

| # | 残余 | 级别 | 处置 |
|---|---|---|---|
| R-1 | `targets[]` 计数一致性等算术不变量仅在 `validate_contract.py` 执行；只跑 schema 的下游会漏（同 id 不同 status 亦仅 validator 拦） | SOFT | 消费纪律 0 强制调用；V2 需确认该执行点可被 BP/IS/INT 接受 |
| R-2 | `targets[].id` 未钉 id 空间（`ses_*`），未与 `resolved_targets` 跨对象对账 | SOFT | 建议 V3/INT 落对账表（C-4′ 已含 `R_run` 缺口） |
| R-3 | 下游自建「同 URN 宽松 registry」可静默 fail-open | SOFT（配置性） | 契约声明必须用 `validate_contract` 的 registry；代码评审项 |
| R-4 | 独立盲复核将 `R3-A`（注解未执行）判 HARD；B 判 SOFT（载荷已明示 failed，非未确认当确认） | **分歧** | 已把该条改为**可执行**校验（`confirmed ∧ policy=all_in_scope ⇒ 无 failed/missing`），注解与实现同步；分歧保留登记 |
| R-5 | `R_run`（accept 时仍在运行的意图子集）字段缺失 ⇒ 漏停维度 `UNDECIDABLE` | 设计缺口 | 列为 V2 D8 候选（`scope_snapshot.running_at_accept[]`） |

### 14.6 三值

- `TX-1` = **`BLOCKED(V2)`**（离线契约证据成立 = 1.1 `已证明`；1.2 `未证明`）。
- TX 子支线 = **`未闭合`**；`TX-2..7` = `未开始`。
- 对外三值：FC-TX-1.1 = 已证明；FC-TX-1.2 = 未证明（待 V2/s0601）；其余 FC-TX-2..7 = 未证明。
- **未宣称 TX 冻结、未宣称 TX 闭合、未宣称 F701-a 闭合；R14 未跑。**

---

## 十五、W2 前置批证据（append-only · 2026-11-15）

> 第二落点：本节 + `tasks.md §十三`。**契约未冻结**（V2=`awaiting_human`；public 零写入）。

### 15.1 FC-TX-1 / V2 落账

| 项 | 判据 | 证据 | 状态 |
|---|---|---|---|
| V2 裁决落账 | D1–D7 + C-1 + pyi + CHANGELOG + s0601 + governance 记录 | `test_reports/f701a/tx/contract/V2_LANDING_CHECK.json`（25/25 PASS） | `已证明（契约层）` |
| 契约两跑 | RED 14 / GREEN 21 + 器械自检 | `tx/contract/evidence/TX1-V2-CONFORMANCE-04/**` | `已证明（离线）` |
| review/C 判读 | 六裁决 accept/reject 双向 + 拒点断言 + D1 不误伤 subtree | `tx/review/C/REREAD.md` | `已证明（契约层）` |
| `FC-TX-1.2`（public 落位 + s0601/V2 记录） | — | `S0601_PACKAGE.md` / `GOVERNANCE_SUBMIT_ATTEMPT.md` | **`未证明`（BLOCKED(governance_unreachable) / awaiting_human）** |

### 15.2 FC-TX-2（exactly-once / post-terminal / 恢复）

| 子判据 | 判据 | 证据 | 状态 |
|---|---|---|---|
| `FC-TX-2.1` 任意并发/重试/恢复下 `terminal_count==1` | 16 并发 commit 全 confirmed、`terminal_count=1`；幂等回放 1 事务 | `tx/tx2/evidence/TX2-TWO-RUN-04/**`（RED/GREEN 7/7）；`review/D/probe_d.py` 八案 | **`已证明（本地单进程、临时 sqlite）`** |
| `FC-TX-2.2` `seq > terminal.seq` 执行事件数 == 0 | post-terminal append → `EUREKA_SESSION_TERMINAL`（store）+ HTTP 409（gateway）；行数不变 | `event/test_event.py::test_a3/…`、`test_post_terminal_append_is_rejected`；`E1-REGRESSION-LOCK/**` | **`已证明（本地）`** |
| `FC-TX-2.3` 崩溃窗口恢复不产生第二 terminal | 模拟"terminal 已写、事务行未 confirmed"→ `recover()` 两次 adopt 1/0、count=1；O-1（terminal+过期租约）→ adopt | `test_terminal_txn.py::test_recovery_adopts_and_is_idempotent`、`test_commit_adopts_even_when_lease_stale`；`TX2-TWO-RUN-04` `recovery_idempotent` / `adopt_under_stale_lease` | **`部分`**：未跑真实进程 kill / ack 前后窗口；**不得**标 `已证明` |

### 15.3 E-1（fence 回归锁）与写面合规

| 项 | 结果 | 证据 |
|---|---|---|
| A-1..A-4 非恒真 | 消融全部变红（fence no-op / 去过期判定 / 去 terminal 守卫 / 静默丢写） | `tx/review/D/VERDICT.md`（D3） |
| A-2 真缺陷 | 过期 active 租约原可写 → 现显式拒（`lease_state=expired`） | `E1-REGRESSION-LOCK/a2_red.log` → `a1_a4_green.log` |
| 写面合规 | 仅 `event/{store.py,terminal_txn.py,test_event.py,test_terminal_txn.py}` + `test_reports/f701a/tx/**` | `review/D/VERDICT.md`（D4）；git 无 commit ⇒ 细粒度归属 `当前不可判定`，以 mtime 补证 |
| `public/` / `opencode/` / `.anchors` | **零改动** | 同上 |

### 15.4 残余（显式）

| # | 残余 | 级别 | 去向 |
|---|---|---|---|
| 1 | 契约未冻结（V2 awaiting_human / public 零写入） | 阻断 TX-3 | PL/治理恢复后 Geass 落位 |
| 2 | `FC-TX-2.3` 真实崩溃（进程 kill / ack 前后）未跑 | 未证明 | TX-2 补测或 TX-3 前置 |
| 3 | scope 解析器 / cascade 执行 / replay / `/state` 投影 **未实现** | 未开始 | TX-4 / TX-5 / TX-3 |
| 4 | 测试侧 flake（Barrier 5s 超时）曾致一次假红 | 已修（D-T4） | 超时 30s + 捕获 BaseException 计入 errors |
| 5 | opencode 基线 F-1/F-2/F-3 未修（legacy） | 已知 | 若切写路径须重开 E-1（方案 B，需扩权） |
| 6 | `terminal_txn` 表非 schema 迁移（随模块 `IF NOT EXISTS` 建） | 设计债 | 待 TX-3/迁移批统一 |

### 15.5 三值

- `TX-1` = `BLOCKED(V2/public)`；`TX-2` = `未闭合`（2.1/2.2 已证明；2.3 部分）；TX 子支线 = `未闭合`。
- **public 零写入；契约未冻结；TX-3 未启动；F701-a 未闭合；R14 未跑。**

---

## 十六、FC-TX-2.3 崩溃窗口证据（append-only · 2026-11-15 第二批）

> 第二落点；台账 `tasks.md §十四`。**契约仍未冻结**。

### 16.1 判据 → 证据

| 判据 | 观测 | 证据 | 状态 |
|---|---|---|---|
| 崩溃为**真实非优雅退出** | rc=23/24/25（`os._exit`）；`graceful.marker` 不存在（finally 未执行）；`marker.pid == child_pid`；w_a2 另经 `taskkill /F`（kill rc=0） | `tx/tx2/evidence/TX23-RUN-07/**`、`RUN-08/**` | **已证明** |
| W-a/`W-a2`（terminal 已写、行未 confirmed） | 崩溃快照 `terminal_count=1`/`terminal_pending` → 恢复 **adopt=1**、count=1、confirmed | 同上（`facts.w_a` / `facts.w_a2`） | **已证明** |
| W-b（pending 无 terminal） | `terminal_count=0` → 无 token `needs_token=1` 不变；有 token committed=1、count=1 | 同上（`facts.w_b`） | **已证明** |
| W-c（accepted + stop_ack） | `event_count=1`、terminal=0 → 有 token committed=1、count=1、seq 连续 | 同上（`facts.w_c`） | **已证明** |
| `FC-TX-2.3` 总体 | 四窗 recovered 均 **不产生第二条 terminal**；N=3 恢复 `adopts=[1,0,0]`、count 恒 1、状态单调、seq 连续 | 同上（`facts.idem`） | **`已证明（限定）`** |
| fencing 冲突 | F2：旧 0/新 8、`split_brain=0`、terminal 恰 1；F4：token 2→3 单调、旧写 `EUREKA_FENCING_STALE`、旧回放 `TX_FENCED` | 同上（`facts.f2` / `facts.f4`） | **已证明（本地）** |
| 非恒真 | RED 7/7（反事实断言全部 `AssertionError`）+ GREEN 7/7；两跑 `facts_digest` 逐字相同 | `red_green.json`（RUN-07/08） | **已证明** |
| 独立复核 | 叶 E：E1 两跑与 TX 两跑 digest 全同；E2 四窗 PROVEN；E3 三消融全红；E4 产品/public 零越界 | `tx/review/E/VERDICT.md` | 完成 |

### 16.2 本轮修复（先红后绿）

- **R-E1**（叶 E 发现）：confirmed 事务的 commit 早退 → 旧 holder 拿"成功" ack。修法 = 比对终端记录 token，不一致 → `TX_FENCED`。回归：`test_commit_replay_with_stale_token_is_fenced`；F4 判据收紧。
- 全量回归：`modules/模块i_EurekaProkaryon` **319 passed / 44.4s**。

### 16.3 残余（限定的边界，不得略去）

| # | 残余 | 影响 |
|---|---|---|
| 1 | **崩溃注入点是本实现的提交边界**（terminal 写后 / pending 前 / accepted+stop_ack），**未在 `store.append` 的 DB 事务中途**注入（依赖 SQLite 原子性，未实证） | `2.3` 只在"窗口"意义上已证明，不是"任意指令级崩溃"已证明 |
| 2 | 单机 SQLite + 同进程单写者假设；**跨 OS 进程并发写**未覆盖 | 多机/多进程部署不适用本结论 |
| 3 | fence 判定用真实时钟（`store.py`），租约过期测试用**可注入时钟**；两者时钟域差异未压 | 极端时钟回拨场景未覆盖 |
| 4 | `w_a2` 的 returncode=1 来自 taskkill，非唯一退出码；以 `graceful` 缺失 + marker pid 补强 | 退出码单证不足 |
| 5 | `terminal_txn` 表随模块 `IF NOT EXISTS` 建，未纳入 schema 迁移 | 生产迁移需统一 |
| 6 | scope 解析器 / cascade / replay / `/state` 投影未实现 | 属 TX-4 / TX-5 / TX-3，不在本轮 |

### 16.4 三值

- `FC-TX-2.3` = **`已证明（限定）`**（4 窗口 + N=3 幂等；边界见 16.3）。
- `TX-2` = **`已证明（限定）`**（2.1/2.2/2.3 有证据；**契约未冻结** → 不满足 TX-CP1，故不得称 TX-CP2 过）。
- TX 子支线 = `未闭合`；**public 零写入；契约未冻结；TX-3 未启动；F701-a 未闭合；R14 未跑。**

---

## 十七、FC-TX-2.3 收紧：DB 事务中途崩溃（append-only · 2026-11-15 第三批）

> 第二落点；台账 `tasks.md §十五`。**契约未冻结**；本轮只收紧 2.3 的"DB 事务中途"限定 + 建表迁移评估。

### 17.1 判据 → 证据

| 判据 | 观测 | 证据 | 状态 |
|---|---|---|---|
| 崩溃发生在**未 COMMIT 的事务内** | `in_transaction=true`；`delta_changes` p1=**1**（仅 event）、p2=**2**（event+sequence）；rc=31；`graceful` 缺失 | `tx/tx2/evidence/TX23B-RUN-07/**`、`RUN-08/**` | **已证明** |
| **未提交不持久**（无半写行） | 崩溃后**原生 sqlite 直读**：`event=0`、`event_sequence=0`、`outbox=0`、`seqs=[]`、`terminal_rows=0`；控制记录 1 条 pending | 同上（`after_crash_raw`） | **已证明** |
| 恢复正确 | 无 token `needs_token=1`；有 token `committed=1`；再恢复 `scanned=0`；终态 `confirmed`、`count=1`、`seq=[0]` | 同上（`recover_*` / `final`） | **已证明** |
| 重复恢复幂等 | `recover_1/2/3`：`needs_token→committed→scanned=0`，count 恒 1 | 同上 | **已证明（N=3）** |
| 非恒真 | RED 3/3（半写行 / 半写事件 / 重复建表报错 三个反事实全部 `AssertionError`）+ GREEN 3/3 | 同上 `red_green.json` | **已证明** |
| 两跑一致 | `facts_digest` 逐字相同（`sha256:3c1615fe…`）；wall 1.05s/120s；12 文件齐 | 同上 | **已证明** |

### 17.2 建表 / 迁移

| 项 | 结论 |
|---|---|
| 迁移机制 | **无版本化迁移**（`user_version=0`、无 `schema_migrations`）；`terminal_txn` 由模块 `IF NOT EXISTS` 建 |
| 幂等 | 3 次顺序打开：无错误、结构稳定、数据保留（1/2/3 行） |
| 本轮代码改动 | `_ensure_schema` 快路径：**表 + 两个索引**都在才跳过（原只判表 → R7 缺索引不自愈，已修）；新增回归 `test_schema_self_heals_missing_unique_index` |
| 迁移方案 | `tx/tx2/terminal_txn_migration_plan.md`（推荐 B：`user_version` + 幂等 DDL + 回滚；R6 `executescript` 非原子已登记） |
| **状态** | **`未落地（待 PL/人类裁）`** —— 不得写成"迁移已落地/可回滚" |

### 17.3 残余（限定的边界，不得略去）

| # | 残余 | 影响 |
|---|---|---|
| 1 | 注入点是**语句边界**（`event_sequence` / `outbox` 之前），**未覆盖** COMMIT 后立即死亡、`fsync` 边界、掉电（断电 ≠ 进程死亡） | 2.3 只证"未提交不持久"，不证"提交后必持久" |
| 2 | 单机 SQLite + 同进程单写者；**并发读者/跨进程**未覆盖 | 多进程部署不适用 |
| 3 | 该 case 直接调 `store.terminal`（真相面原子性）；**控制面多事务窗口**由 `test_terminal_txn.py` 覆盖，两者需合并读 | 单看本 case 不能代表全链路 |
| 4 | 快路径按**索引名**判存在，不校验列/唯一性；同名非 UNIQUE 索引会误判（app 层唯一约束仍兜底） | 低危 |
| 5 | TOCTOU（读检查与 `BEGIN IMMEDIATE` 非原子）理论安全（`IF NOT EXISTS`），**未压测** | 低危/未测 |
| 6 | 迁移仍未落地（R1 未来加列静默失败为**推断**，未实测） | 待裁 |

### 17.4 三值

- `FC-TX-2.3` = **`已证明（限定）`**（未提交不持久 + 恢复/幂等；边界见 17.3）
- `TX-2` = **`已证明（限定）`**（**契约未冻结** → 不称 TX-CP2 过）
- TX 子支线 = `未闭合`；**public 零写入；契约未冻结；TX-3/4/5 未启动；F701-a 未闭合；R14 未跑。**

---

## 十八、TX-4 纯函数部分证据（append-only · 2026-11-15 第四批）

> 第二落点；台账 `tasks.md §十六`。**不接线 `/state`**；**TX-4 未闭合**。

### 18.1 判据 → 证据

| 判据 | 观测 | 证据 | 状态 |
|---|---|---|---|
| node/subtree/set 解析正确 | node=`[ses_root]`；subtree=`[ses_a,ses_a1,ses_b,ses_root]`（排序去重、多层）；set 去重排序 | `tx/tx4/evidence/TX4-SCOPE-03/**`、`-04/**` | **已证明（纯函数）** |
| 非法输入 fail-closed | 结构 4 类 + 组合 5 类 + 未知/越权/跨树 + 环：全部按预期错误码拒绝（`TX_INVALID_SCOPE`/`TX_NOT_FOUND`/`TX_PERMISSION_DENIED`） | 同上（`facts.errors`） | **已证明** |
| **D1=set-only** | set 256 过 / 257 拒；**subtree 300 子 → 301 targets 通过**；`limit=10` 显式传入才拒 | 同上（`facts.limit`） | **已证明**（HARD G-H1 已修） |
| digest 稳定 | 树序置换同 digest；`tree_version` 变则变；重复调用同值；`sha256:` 前缀 | 同上（`facts.digest`） | **已证明** |
| cascade 报告 | `{targets_total:4, confirmed:[a,a1], failed:[b], missing:[root], late_targets:[late]}`；缺省 outcome→missing | 同上（`facts.report`） | **已证明** |
| children_first 前置 | 子 failed → `blocked=[b]` 且父确认抛 `TX_CASCADE_CHILD_FAILED`；全 confirmed 放行；independent 不阻塞 | 同上（`facts.children_first`） | **已证明** |
| 越界/漏停 | 越界 `[ses_c]`→`TX_INVALID_SCOPE`；漏停 `[ses_b]`→`TX_CASCADE_CHILD_FAILED`；已归因不判漏停；late 放行；policy=none 不判漏停 | 同上（`facts.violations`） | **已证明** |
| 非恒真 | RED **5/5**（越界放行/漏停放行/257 放行/父误放行/digest 版本不变）+ GREEN **5/5**；器械自检 4/4 | 同上 `red_green.json` | **已证明** |
| 两跑一致 | `facts_digest` 逐字相同；wall 2.61s/120s；12 文件齐；内嵌 pytest 33 passed | 同上 | **已证明** |

### 18.2 残余（显式）

| # | 残余 | 级别 | 去向 |
|---|---|---|---|
| 1 | `subtree`/`node` **默认无上限**（D1=set-only）：调用方忘传 `limit=` 时大树得到无界目标集 | SOFT（资源/可用性） | 调用约定须写明"需要边界时显式 `limit=`"；V2/V3 可再裁 |
| 2 | `set + children_first` 无父子屏障（`set` 无根） | SOFT | 由 `validate_cascade` 允许，语义上属 no-op；如需禁止须 V 裁 |
| 3 | `digest` 是**目标集摘要**，树身份由 `tree_version` 承担；`tree_version` 保真度不在本函数内校验 | SOFT | 依赖树注册表保证 version 单调；INT 对账项 |
| 4 | **`/state` 未接线**、cascade 执行/迟到子继承未落地 | 未开始 | TX-3 / TX-4 剩余部分 |
| 5 | `node` 无上限（单目标，无实际风险） | INFO | — |

### 18.3 三值

- `TX-4（纯函数部分）` = **`未闭合`**（纯函数与判据已证明、HARD 已关；接线与执行未做、残余 4 项未裁）
- `TX-2` = `已证明（限定）`；TX 子支线 = `未闭合`
- **public 零写入；契约未冻结；TX-3 未启动；TX-4 未闭合；F701-a 未闭合；R14 未跑。**

---

## 十九、E-9 修正包证据（append-only · 2026-11-15 第五批）

> 第二落点；台账 `tasks.md §十七`。**未提交、未批准**；`public/` 零写入；`-01` 未动。

### 19.1 判据 → 证据

| 判据 | 观测 | 证据 | 状态 |
|---|---|---|---|
| 仅改 1/7 schema（两字段） | 6/6 非 event schema 逐字节未变；event schema 仅两字段块变（字节级还原命中 pre-E9 sha） | `tx/review/H/VERDICT.md`（H1） | **已证明** |
| null 合法 | `terminal_event_null_causation.json` 通过 | `contract/evidence/TX1-E9-01/**`、`-02/**`（G3/G22） | **已证明** |
| 空串仍拒 | `""` 拒于 `minLength`（两字段对称） | 同上（G4/G22） | **已证明** |
| 缺键仍拒 | `required` 保留（两键） | 同上（R17/G22） | **已证明** |
| 放宽"承重" | 旧语义副本（`type:"string"`）对 null 必拒；消融改回 string → 判据变红 | 同上（R15/H2 消融） | **已证明（非恒真）** |
| 未误伤 | 既有非 null 样例（child/parent）仍合法；33 个非法 fixture 全拒 | 同上（G3/G4） | **已证明** |
| 落账未破 | `v2_landing_check` 25/25 PASS（D1/D3/D4/D5/D6/D7/C-1 独立重算） | `contract/V2_LANDING_CHECK.json` | **已证明** |
| 两跑一致 | `TX1-E9-01/02`：RED 17/17 + GREEN 22/22，内容 sha 相同 | 同上 | **已证明** |

### 19.2 交付物 / 提交状态

| 项 | 值 |
|---|---|
| 修正包 | `contract/V2_CORRECTION_PACKAGE.md`（§八 已含叶 H 复核记录；§一 已补测试文件行） |
| payload 草案 | `contract/V2_SUBMIT_PAYLOAD_DRAFT_02.json`（`status=draft`、`submitted=false`、`relation.action=NONE`） |
| semver | 保持 1.0.0（未发布草案内修正；上线后同类改按 MAJOR） |
| `-01` | **未改动、未重提**；完整 `content_hash` 权威在治理层（读面外）⇒ 该项 `当前不可判定` |
| 提交 | **未提交、未批准**（未调用 `governance_submit`） |

### 19.3 残余

| # | 残余 | 级别 |
|---|---|---|
| 1 | 修正包未提交/未批准（需人类裁：是否以 `-02` 替换/叠加 `-01`） | 阻断冻结 |
| 2 | `-01` 完整 content_hash 不可在仓内复核（读面外） | 当前不可判定 |
| 3 | `pyi` 仅提案侧同步；`public/interface_stub/U0_kernel_adapter.pyi` 仍 2.0.0 | 待落位 |
| 4 | TX-3/4 未启动/未闭合；R14 未跑 | 未开始 |

### 19.4 三值

- `E-9 修正包` = **`就绪（待人类裁 / 待提交）`**
- `TX-1` = **`BLOCKED(V2)`**；TX 子支线 = `未闭合`
- **public 零写入；01 未动、未重提；契约未冻结；F701-a 未闭合；R14 未跑。**

---

## 二十、G-5 修复证据（append-only · 2026-11-16）

> 第二落点；台账 `tasks.md §十八`。**public 零写入**；**未提交治理**；`-02` 仍 `awaiting_human`。

### 20.1 G-5 四项 → 证据

| 项 | 判据 | 证据 | 状态 |
|---|---|---|---|
| R-4 扁平布局 | 同一 validator 在**扁平**（包内 `terminal/` 同目录）与**子目录**（`contract/` + `contract/schema/`）对同一 payload 结论一致；`--schema-dir` / env 生效；缺 schema **显式失败** | `V2_LANDING_PACKAGE/G5_RECHECK.json`；`review/I/probe_i.py` | **已闭合** |
| S0601 全量 | `-02`、10+2、E-9、17/22、回滚 10+2、U0/IS/f39 | `contract/S0601_PACKAGE.md`；G5 check | **已闭合** |
| 族 CHANGELOG | 草案存在、含 E-9、回滚说明 | `V2_LANDING_PACKAGE/terminal/CHANGELOG.md` | **已闭合** |
| pyi 统一 | §一 无 `best_effort`；两因果 `Required[Optional[str]]`；附录示"§五覆盖§一、仅追加" | `contract/pyi_diff_proposal.md`；`append/PYI_APPENDIX.md` | **已闭合** |

### 20.2 包与验证

| 项 | 值 |
|---|---|
| 包路径 | `test_reports/f701a/tx/V2_LANDING_PACKAGE/` |
| MANIFEST | 10 new + 2 append；`validate_contract.py = bc074033…30a9`（G-5 修复后；原 `95db8a9c…` 已留痕） |
| `verify_package.py` | **14/14 PASS** |
| `v2_landing_check.py` | **G-5 PASS 25/25** + contract_baseline 25/25（`G5_RECHECK.json`） |
| 契约套件 | `TX1-E9-03/-04`：**RED 17/17 + GREEN 22/22**；`examples=11 / invalid=33` |
| 校验器三例 | 扁平 null ok / 空串拒（minLength）/ env 与显式 `--schema-dir` ok |

### 20.3 `-02` 可用性

- **`-02` 可用、不出 `-03`**：G-5 修复未改 payload 字段（`what/why/contract/impact/changelog`），只改落盘包/脚本/文档；`content_hash` 不变、未重提。
- 边界：若人类要求 payload 显式声明 10+2 全量或 pyi 版本字段 → 才需 `-03`（当前不建议）。

### 20.4 残余 / 待办

| # | 项 | 状态 |
|---|---|---|
| 1 | 人类批准 `-02` + 裁决 `-01`/`-02` 关系（替换/叠加） | **待人类** |
| 2 | Geass 落盘 + pre/post 快照 + 落盘后验证（§2/§3/§4/§5） | **待 Geass** |
| 3 | 落盘后 `FC-TX-1.2` 才可 `已证明`（当前 `未证明`） | 未开始 |
| 4 | TX-3 未启动；TX-4 未闭合；R14 未跑 | 未开始 |

### 20.5 三值

- `G-5（离线可判）` = **`已闭合`**；`V2` = **`awaiting_human`**
- `TX-1` = `BLOCKED(V2)`；TX 子支线 = `未闭合`
- **public 零写入；未提交治理 / 未调 Geass；F701-a 未闭合；R14 未跑。**
