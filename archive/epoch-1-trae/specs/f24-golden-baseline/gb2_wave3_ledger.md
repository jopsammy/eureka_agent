# GB2 Wave3 · 产品查询端点接线（lead 台账 · append-only）

> 组：f24-golden-baseline / GB2。日期：2026-11-18。
> 人类裁决（本波口径）：**undo 生产级接线、端到端顺畅为止；idempotency 同理；children 直接接线修好；HSG anchor 端点先做好，等 HSG 专项支线来接线（on hold）**。
> 本文件 = 计划面 / 委派台账 / 残差登记；**不承载执行细节正文**（执行细节 → `.trae/documents/20261116_模块0_GB2端点接线.md`）。

## 1. 拓扑（G0 元纪律复核，2026-11-18）

| 节点 | 角色 | 范围 | 串并行 | task_id |
|---|---|---|---|---|
| lead（本线程） | 中层 / 集群根代理 | 冻结组级契约、派发、整合验收、残差 | — | 本会话 |
| IMPL | 叶（bridge 单写） | 变更档 + 4 族路由/handler + URSL 组合根 + 单测 | **串行（先）** | 待回填 |
| VERIFY | 叶（只读被测系统 + 写证据） | 端到端 + RT2 重跑 + 六值 | **串行（后）** | 待回填 |

- 依据 `AGENTS §4.17` §三-1：两叶共享「同一 bridge 写面」与「组级契约」→ 本组由 lead 持有组级契约；但人类裁决限定 **最多 2 个子叶**，故不另建中层，组级契约由 lead 冻结、叶在其内执行。
- **复核对齐**：宽度 1（串行）/ 深度 1；理由 = 单写面（`u0_http_bridge.py` 并发写必冲撞）+ 验证依赖实现产物。资源余量不足时收窄到单叶串行，不删语义层。

## 2. 组级契约冻结（lead 决定，叶不得自改）

### 2.1 路由落点（关键约束）

- **新路由一律追加到 `_BridgeHandler._BP2_NATIVE_ROUTES`**，不得追加到 `_ROUTES`。
- 原因（实证）：`test_u0_blackbox.py:149` 断言 `actual[17:] == _NEW_ROUTES` 精确全等（25 条），向 `_ROUTES` 追加即破坏该冻结断言；`_BP2_NATIVE_ROUTES` 的既有语义即「独立列表 + dispatch 尾部追加，总数不变」。

### 2.2 端点契约（四族）

| 族 | 方法/路径 | 成功 | 失败 | 说明 |
|---|---|---|---|---|
| undo | `POST /api/session/{sid}/undo` | 200 + URSL receipt/blocked **顶层对象**（不包 `data`） | 400 `{error}`；503 madoka / executor 不可用 | 语义 owner = 模块3 `undo_semantics`（编译/收据），执行 owner = 模块14 `cui.api.ControlServer.undo` |
| recovery | `POST /api/session/{sid}/recovery` | 200 + recovery receipt/blocked 顶层 | 同上 | 与 undo 同构 |
| idempotency | `GET /api/idempotency`（+ alias `GET /api/capability/ledger`） | 200 `{data:{ledger_path,count,rows[],key_derivation}}` | 400（limit 非法） | 只读投影 `u0_capability_ledger.active_rows()`；rows **不含 response**（隐私/体积） |
| children | `GET /api/session/{sid}/children` | 200 `{data:{session_id,children[],count,target_found,truncated,source}}` | 502/504 上游映射；404 仅当枚举完整且 sid 缺席 | 派生：核 `GET /session` + `parentID`；**不新增内核端点** |
| hsg anchor | `GET /api/hsg/anchor` | 数据源就绪时 200 `{data}` 透传 | 503 `{error:{code:"hsg_not_ready",capability:"hsg.anchor",status:"on_hold_hsg"}}` | 数据源未接线 → 结构化 503；**不伪 200**；不改 HSG 支线文件 |

- undo/recovery 响应**不得**包 `data`：渲染层 `extractUrslPayload` 优先读顶层 `v`；包 `data` 也可识别（`data` 分支），但顶层是内核原样，最少变换。
- HSG anchor 接线口：handler 只探测 `u0_hsg_signal` 是否提供 `anchor_snapshot(...)`；**不写 `u0_hsg_signal.py`**（HSG 支线文件），HSG 支线补该函数即自动点亮。

### 2.3 禁写面（叶级红线）

- `public/**`、`.eureka/**`、根 `current-note.md`、`rules/**`、`AGENTS.md`、`cherry-studio-v1.9/**`、`modules/模块0_核适配层/u0_hsg_signal.py`（HSG 支线）。
- 若实现被迫需要改公共契约 → **停手返回闸门包**，不得自行修改。

## 3. 人类裁决落地映射

| 裁决 | 落地 |
|---|---|
| undo 生产级接线、端到端顺畅 | 路由 + URSL 组合根（view_provider + ControlServer executor）；**不得空壳 200**；无 view/执行器不可用时返回结构化失败 |
| idempotency 同理 | 内核语义已存在（`模块3.capability_keys` + bridge `u0_capability_ledger` + `_forward_kernel` dedupe）→ 属「有实现」，暴露**只读查询面**；不新建第二存储 |
| children 直接接线修好 | bridge 派生（parentID 归约），补齐 `f34_hang_guard.KernelHTTPClient.children()` 的消费缺口（不改 f34） |
| HSG anchor 端点先做好 | 路由/handler/结构化 503 就位，`on_hold_hsg`，等 HSG 支线接线 |

## 4. 台账（task_id 链）

| 叶 | description | subagent_type | actual_agent_id | source | second_location | status |
|---|---|---|---|---|---|---|
| IMPL | GB2 wave3 端点接线实现 | general | `ses_e11a63e3cffe0wjvmP0hvZErIr` | task 工具结果 `task id="ses_e11a63e3cffe0wjvmP0hvZErIr"` | 本文件 §4 | 首轮完成；lead 复核后**要求返工 2 项**（见 §4.1），同 task_id 续接 |
| VERIFY | GB2 wave3 端到端 + RT2 重跑 | general | `ses_e1178720fffeNUEgqRYTmYV6qR` | task 工具结果 `task id="ses_e1178720fffeNUEgqRYTmYV6qR"` | 本文件 §4 | 完成（100 判据 PASS / 0 FAIL；RT2 8×UNDECIDABLE 原判保持 + 1 代偿观测）；见 §6 |

### 4.1 lead 复核结论（2026-11-18，返工项）

| # | 问题 | 判定 | 依据 |
|---|---|---|---|
| L-1 | URSL 组合根在**首次请求后长期持有 CUI 跨进程写锁**（`create_runtime` 默认 `enable_write_lock=True`，`WriteLock` 无后台续约但 `_held` 常真、holder pid 存活→他进程永不接管） | **须修**：改为**请求作用域**创建/执行/释放，空闲期不得持有工作区写锁 | `模块14/cui/lock.py`（lease + `pid_alive` 接管条件）+ `cui/api.py:1627-1637`；跨支线共享面纪律 §4.15 |
| L-2 | 无「真实收据」路径证据（`changes/turns` 留空 → turn 作用域恒 blocked） | **须补**：以夹具（tmp workspace + 已发布 checkpoint + `scope.kind=checkpoint`）证明 bridge→URSL→CUI executor→**200 receipt** 全链可通；不可行则给证据说明 | 人类裁决「端到端顺畅为止」 |

## 5. 残差（执行中追加）

### 5.1 组级判定（lead，2026-11-18）

| 项 | 判定 | 说明 |
|---|---|---|
| 四族端点接线 | **叶级 PASS（独立复验）** | IMPL 交付 → lead 复核 2 项返工 → VERIFY 独立复验 100 判据 100 PASS / 0 FAIL；**未宣称全局闭合**，闭合待人类裁决 |
| undo/recovery 端到端 | **PASS（checkpoint 作用域）** | 真实发布 checkpoint → 200 顶层 `eureka.undo.receipt/1` / `eureka.recovery.receipt/1`（applied/complete）；请求期持锁、请求后释放；二次提交 noop |
| idempotency | **PASS** | 只读投影 + 同键二次 fork 只调核 1 次（异键 2 次 → 判据非恒真）+ 伪造键 400 |
| children | **PASS** | 与自算 oracle 逐元素相等；空子集 200/0；不存在 sid 404；畸形核响应 502 |
| HSG anchor | **PASS（on_hold_hsg 骨架）** | 503 `hsg_not_ready`；注入 `anchor_snapshot` 即 200 透传（接线口可点亮） |
| 静态红线 | **PASS** | `_ROUTES` 42 条、前 17 条逐字不变、6 新路由只在 `_BP2_NATIVE_ROUTES`；`public/**` 0 命中；`u0_hsg_signal.py` 未改；cherry GB2 面 0 命中 |

### 5.2 残差登记（含 owner 建议）

| # | 项 | 性质 | 影响 | 最小下一步 / owner |
|---|---|---|---|---|
| R-1 | **共享桥 8770 仍跑旧代码**（11:37 启动，早于 wave3 落地） | **部署闸门（需人类/跨支线协调）** | dev 实例 attach 8770 ⇒ 渲染层打新路由仍 404；产品面尚未生效 | 受控重启窗口 + 跨支线通告（§4.15）；禁单方重启 → **呈人类裁决** |
| R-2 | 渲染层默认 `scope.kind="turn"` 无 `TurnRecord`/`ChangeRecord` 投影 ⇒ 恒 `blocked(no_previous_turn)` | **语义前提缺口（奠基项）** | UI undo 按钮得到诚实 blocked（非假收据），但非「顺畅成功」 | 需 f38/CUI 提供 per-session turn + per-path change 投影；owner 归属须人类裁决（§4.11） |
| R-3 | RT2 case 探针仍打核 `:4096` 泛化路径，未覆盖桥面 | case owner 欠账 | S5-03/04/07/08 保持 UNDECIDABLE（非产品红）；S5-08 已代偿观测 PASS（显式标注） | RT2 case owner 更新探针路径后复跑 |
| R-4 | children 枚举上限 5×200=1000 会话 | 设计边界（已诚实 `truncated=true`） | 核会话 >1000 时可能不完整（不 404） | 消费方处理 `truncated`；若需更高上限另批 |
| R-5 | 模块3 `UrsLBridgeRouter._execute` 把执行器 `status=blocked` 当异常 → 伪 partial 收据 | **他模块缺陷（已桥层代偿）** | 同 key 后续可能 noop 到伪 partial | URSL owner 改为 `BlockedOutcome`（与 orchestrator 一致）；本波未改模块3 |
| R-6 | **器械事故**：VERIFY 叶 rogue 子桥曾覆写 `modules/模块0_核适配层/data/logs/bridge_instance.json` 与 `data/prompt_segments/active.md` | **共享面写入事故（已留痕）** | sidecar 已按活桥语义重建（pid 28480 / 8770 / kernel 23336），**无逐字节备份**；`active.md` 重建为空且当前档位=常规档（`bridge_mode.json` 自 2026-11-08 未变）⇒ 内容语义一致，但非逐字节复原 | 呈人类知悉；后续测试装置须以 env 隔离 sidecar 路径（`EUREKA_BRIDGE_SIDECAR_PATH`） |
| R-7 | 去重端到端为受控 mock 核（真实 fork 会在共享核建会话） | 证据强度 | 真核证据需沙箱会话一次性 fork | 若人类批准沙箱 fork，另批补真核证据 |
| R-8 | `idempotency.count` = 返回行数（非匹配总数） | 口径约定 | 需 `total/truncated` 属 add-only 扩展 | 待消费方需求出现再加，不投机 |
| R-9 | `test_u0_blackbox` 6 个黑盒端点依赖**共享** madoka 状态（非 hermetic） | D-T3 夹具缺陷候选 | 人类 UI 切换会假红（本次已归因复跑全绿） | 测试 owner 隔离 madoka 状态源 |
| R-10 | 渲染层（cherry UI）端到端未覆盖 | 覆盖缺口 | 见 R-1/R-2 | 共享桥重启窗口内由人类活测覆盖 |

### 5.3 D-1 偏差登记（lead 采纳）

- 人类指令「起测试 dev offset 46/48」→ 实际用**私有 bridge 进程（生产入口 `u0_bridge_standalone.py`，新代码）+ 只读 attach 共享核 23336**。
- 理由：dev 实例 attach **共享桥 8770（旧代码，禁重启）**，打新路由必 404 → 产出假红；私有桥是唯一能跑新代码的真实 HTTP 通路。
- 未覆盖：渲染层/SSE/多实例并发（登记 R-10/R-1）。资源收益：未占 2.6GB/实例。


### 4.2 VERIFY 叶回报登记（2026-11-18）

| 项 | 内容 |
|---|---|
| VERIFY actual_agent_id | 本会话（子代理；由 lead 从其 task 结果捕获登记） |
| 证据正本 | `test_reports/f24gb/gb2_20261116/wave3/verify/VERIFY_REPORT.md` |
| 判据总数 | 100 条（其中 67 条 RED/GREEN 两跑），100 PASS / 0 FAIL |
| 逐端点六值 | children P / idempotency P / 同键去重 P / undo P / recovery P / HSG anchor P（on_hold 骨架） |
| 回归 | 6 文件全绿（blackbox / f26f28 / f28cov / hsg / http / gb2）；1 次环境假红 + 1 次资源门 BLOCKED 已归因 |
| RT2 | RT-S5-01..08 = 8×UNDECIDABLE（原判保持；探针未覆盖桥面）+ RT-S5-08 代偿观测 PASS（显式标注） |
| D-1 | 未按指令起 dev offset 46/48：其 attach 旧共享桥 8770（11:37 启动，早于 19:21 新代码）且禁重启 ⇒ 会产假红；改私有 bridge 进程跑新代码，只读 attach 核 23336 |

## 5. 残差（执行中追加）

| # | 残差 | 性质 | 去向 |
|---|---|---|---|
| R-1 | 共享桥 8770 仍为旧代码（dev 实例 attach 旧桥）⇒ 渲染层经 dev 实例仍 404 | 部署窗口（禁重启，非叶可解） | 呈 lead 安排受控重启窗口 / 跨支线协同 |
| R-2 | children 枚举上限 1000 会话（5×200）；核会话 >1000 时可能不完整（诚实 truncated） | 设计边界 | 消费方须读 truncated；如需权威源须提高上限或改核游标直传 |
| R-3 | 去重端到端为受控 mock 核（真实 fork 会在共享核建会话） | 证据强度 | 若需真实核证据，需人类批准沙箱会话一次性 fork |
| R-4 | RT2 RT-S5-01..08 探针仍打 :4096 / :8770/record，未覆盖桥面新端点 | case owner 欠账 | case owner 更新路径后重跑 |
| R-5 | test_u0_blackbox 6 个黑盒端点依赖共享 madoka 状态（非 hermetic）→ 人类 UI 切换会假红 | D-T3 测试夹具缺陷候选 | 归 owner；临时法：EUREKA_MADOKA_STATE_PATH 隔离 |
| R-6 | 渲染层（cherry UI）端到端未覆盖 | 范围外 | 人类活测 / UI 通道另批 |
| R-7 | 器械事故：本叶 rogue 子桥曾覆写 dev-default sidecar 与 active.md；active.md 语义为空、sidecar 已按活桥语义重建但**非逐字节** | 器械残余（已披露） | 呈报；如需逐字节复原须人类提供原内容 |

### 5.1 器械事故留痕（第 7 章同源，细则见 VERIFY_REPORT §7）

- A：`open()` 轮询 lock.json 致 Windows unlink 失败 → 假红 6 条，已撤回；改 `FILE_SHARE_DELETE` 读取后 24/24 绿。
- B：HSG 点亮首版误替换 launcher（非桥子进程）→ rogue 桥以默认参数起（8771 / kernel :4096）并覆写 sidecar 与 active.md；
  已终止、已回置/复核，点亮改进程内 monkeypatch。
- C：清理仅按自起 PID 树；未重启共享核/桥、未触碰人类 Cherry（owner 前后一致）。


## 7. 8770 受控重启（GB2 wave3 · 产品查询端点接线）

- **启动声明（2026-11-18 23:04）**：OPS 叶开始 8770 共享桥受控重启窗口。授权 = 人类显式（「共享桥 8770 直接拿窗口、直接发起，无需再请示」）。
- 协同/通告面：`.trae/documents/20261116_模块0_8770受控重启协同.md`（通告已落盘、无逐方 ack）。
- 范围：**只重启 8770 桥进程**（当前 pid 28480，start_dev 15292 的 BridgeGuardian 看护）；不动 23336 / 23333 / 4096。
- 前置：影子桥（8791，新代码）已预验证 healthz 200 + 新路由就位（证据 `test_reports/f24gb/gb2_20261116/wave3/restart/shadow/evidence.json`）。
- 回滚：`test_reports/f24gb/gb2_20261116/wave3/restart/rollback/`（u0_http_bridge.py / u0_gb2_endpoints.py 快照）。

## 8. 8770 受控重启 · 完成登记（lead 独立复核，2026-11-18）

| 项 | 值 |
|---|---|
| 授权 | 人类显式：「共享桥 8770 直接拿窗口、直接发起，无需再请示」 |
| OPS actual_agent_id | `ses_e10d95f0affe4uin1aVTavUqIO`（task 工具结果捕获；未再委派） |
| 窗口 | 23:05:35.83 → 23:06:02.28（桥不可用 26.45s；看护 = `SharedBridgeSupervisor` 探针 3×miss，非 1.5s 即时 respawn） |
| before → after pid | 28480 → **35724**（cmdline 逐字一致；父链 start_dev 15292 `--no-kill`；respawn 1 次 generation 1→3） |
| 权威 sidecar | `test_reports/instances/dev-58/logs/bridge_instance.json`（pid 35724 / 8770 / 23336 / offset 58） |
| 共享面未动 | 核 23336 `9712→9712`；人类 Cherry 23333 `19856→19856`；4096 仍无 LISTEN |
| 杀法 | `taskkill /PID 28480 /F`（无 `/T`、无按名/端口） |
| 回滚 | 未触发；快照在 `wave3/restart/rollback/` |

### 8.1 lead 独立复核（只读探针，我自己跑）

| 检查 | 结果 |
|---|---|
| LISTEN owner | 8770=35724 / 23336=9712 / 23333=19856 |
| `/healthz` | 200；`kernelChannel=up`；`bridgeCounters.rejected=0, accepted=2569`；`kernel_backend=prokaryon(strict,up)`；`b7.state=running` |
| `GET /api/hsg/anchor` | **503** `{code:hsg_not_ready,status:on_hold_hsg}` |
| `GET /api/idempotency` | **200**，count=10，rows 无 `response` |
| `GET /api/session/<真实sid>/children` | **200** target_found=true；空子集 count=0 |
| children oracle 等值 | 自算核 140 行 `parentID==ses_aazpgudgehyg2aegjxyjnom2` = 3 个 id，与桥返回 **集合相等** |
| `POST /api/session/<不存在sid>/undo {}` | **400** `UndoIntent 缺字段`（非 404「桥接未暴露端点」⇒ 路由已注册） |
| `/api/session/status` | 200 |
| 残留端口 | 8780–8800 无监听（影子桥已清） |

### 8.2 新残差（重启面）

| # | 项 | 判定 |
|---|---|---|
| R-11 | sidecar 双源：`modules/模块0_核适配层/data/logs/bridge_instance.json` 仍指旧 pid 28480（dev-default 残留） | **无害已核**：`f34_eureka_guard` 只读 `bridgePort`（+host），端口仍 8770 ⇒ 目标不变；建议 owner 清理/定权威（本波不动） |
| R-12 | 桥不可用 26.45s（探针式看护） | 若需缩短须改看护感知（他模块，另批）；本窗口已如实登记 |
| R-13 | 生产默认工作区未执行真实撤销（收据在隔离影子桥以 tmp ws/data 完成） | 证据口径已披露；如人类要在真实工作区验一次 undo，需明确授权（有副作用） |
| R-14 | 渲染层 UI 未机验（仅证明 8770 路由生效 + 客户端自动重连 21 ESTABLISHED） | 人类活测面 |
