# GB2 Wave3 · 产品查询端点接线 · VERIFY 叶独立复验报告

> 角色：验证叶（VERIFY）。**不采信 IMPL 自述/证据**：本报告全部判据来自本叶自建探针、
> 自跑真实 HTTP、自算 oracle。
> 日期：2026-11-18。状态：**叶级证据 + 六值判定**；闭合由 lead / 人类裁决（不越级宣称）。
> 强制召回：`G0-zero-mask-meta-discipline-ritual`（本节点已加载；本叶未向下委派）。

---

## 0. 结论速览

| 端点 | 六值 | 关键实测 |
|---|---|---|
| `GET /api/session/{sid}/children` | **PASS** | 200；子会话 id 集合与自算 oracle（核 140 会话全量枚举）**逐元素相等**；空子集 → 200/count=0；不存在 sid → 404 `EUREKA_SESSION_NOT_FOUND` |
| `GET /api/idempotency`（+ alias `/api/capability/ledger`） | **PASS** | 200；rows 无 `response`；count==len(rows)；ledger_path 指向真实账本；键集合与独立文件读一致；别名 JSON 深等；limit 0/501/abc → 400 |
| 同键重复 fork（去重语义，受控 mock 核） | **PASS** | 同键二次提交：核 `/fork` 调用数 **1**、账本单活跃行、查询面回读 1 行；异键 → 调用数 2（判据非恒真）；伪造键 → 400 |
| `POST /api/session/{sid}/undo` | **PASS** | 真实发布 checkpoint(seq=1) → 200 顶层 `eureka.undo.receipt/1`，`target.seq/root` 逐字一致，status=applied/verdict=complete；请求期间 lock.json holder==桥 pid、请求后释放；二次提交 `noop` 且无二次执行；他进程持锁 → 200 `blocked/write_locked`；假 ref → `blocked/no_scope_dominance`；空工作区 → `blocked/no_previous_turn` |
| `POST /api/session/{sid}/recovery` | **PASS** | 200 顶层 `eureka.recovery.receipt/1`（status=applied） |
| `GET /api/hsg/anchor` | **PASS（on_hold_hsg 骨架）** | 生产入口 503 `{code:hsg_not_ready,status:on_hold_hsg}`（带 `?session_id` 仍 503）；注入 `anchor_snapshot` 后 200 且载荷透传（接线口可点亮） |
| 静态红线 | **PASS** | `_ROUTES` 42 条且前 17 条与变更前冻结清单逐条一致；6 条新路由只在 `_BP2_NATIVE_ROUTES`；gb2 不 import 桥、不写账本、无 open()；`public/**` 0 命中、`u0_hsg_signal.py` mtime 早于窗口、cherry 的 GB2 面零改动 |
| 回归（6 文件） | **PASS** | 6/6 文件全绿（详见 §5；1 次环境级假红已归因，1 次资源门 BLOCKED 后复跑 PASS） |
| RT2 `RT-S5-01..08` | **8×UNDECIDABLE**（原判保持）+ RT-S5-08 **代偿观测 PASS** | 探针仍打核 `:4096/*`（connect refused）与旧桥 `:8770/record`（404），**未覆盖新桥面**；按口径不得判 PASS/FAIL |

合计本叶自建判据 **100 条**（其中 **67 条**走 RED/GREEN 两跑），最终 **100 PASS / 0 FAIL**。

---

## 1. D-1 偏差说明：为何用「私有 bridge 进程」而非 dev offset 46/48

**指令**：起 dev offset 46/48 做端到端。

**本叶实测的拓扑事实（决定了不能用 dev 实例）**：

1. dev-46/58 的实例**attach 共享桥 8770**（`test_reports/instances/dev-58/logs/bridge_instance.json`：
   `bridgePort=8770, pid=28480, kernelBaseUrl=http://127.0.0.1:23336`）。
2. 共享桥 28480 的启动时刻 **11:37:06**，而 wave3 代码落地为 **19:21/19:49** ⇒ 共享桥跑的是**旧代码**。
3. 硬约束「不得重启共享桥 8770 / 共享核 23336」⇒ 无法让共享桥加载新代码。

⇒ 若按指令打 dev 实例：请求会命中 **旧 8770**，新路由一律 **404**。那会产出 **假红**（把"旧代码没有该路由"误判成"新代码坏"），而按纪律假红不可报。

**替代覆盖（私有桥 = 生产入口）**：以 `modules/模块0_核适配层/u0_bridge_standalone.py`（生产 bridge 入口）
监听自选空闲端口（每次 socket bind 实测），子进程 = `python -m 模块0_核适配层.u0_http_bridge`（**新代码**），
只读 attach 共享核 23336，`EUREKA_*` 全量隔离（清空后仅注入段文件/madoka/账本/URSL workspace/CUI data dir）。

- **覆盖到**：真实 HTTP 路由 + 真实 handler + 真实 URSL 语义（模块3）+ 真实 CUI 执行（模块14，真实发布 checkpoint、真实 journal、真实写锁）+ 真实核会话数据 + 真实账本读取路径 + 真实 madoka 门（隔离状态文件）。
- **未覆盖**：cherry 渲染层 UI（`extractUrslPayload` 消费、store 投影）、SSE 到渲染层、共享桥自身的 B7/看门狗接线、多实例并发、HSG 真实数据源（本就在 hold）。
- **dev 实例能多覆盖什么**：渲染层到桥的真实端到端（含 SSE/UI 状态机）。但它**不能**覆盖"新代码"——除非重启共享桥（被禁）。故本叶不采该路径，并把 UI 面登记为未闭合项。

---

## 2. 逐端点实测

### a. children（真实核数据，oracle 自算）

- **oracle**：本叶自行 `GET :23336/session?limit=200` 全量枚举（140 行 / **1 页**），自算 `parentID==父` 集合。
  父 = `ses_sguxcedxy4kbskq5c4fmdy2d`（核表中存在，3 个子）；零子样本 = `ses_25rexc6exfhgzzkbgfajtr53`。
- **实测**：`GET /api/session/<父>/children` → 200，`data.children` id 集合与 oracle **逐元素相等（3/3）**；
  `count==len(children)`；`source="kernel:/session"`；`truncated=false`；`session_id` 回显一致。
- 空子集 → 200 且 `count=0, children=[]`（**不是** 404；404 会与"不存在"同形）。
- 不存在 sid → 404 `EUREKA_SESSION_NOT_FOUND`；既有会话不会被 404。
- **分页/截断分支**（真实核仅 140 会话=单页，无法覆盖）：另以受控 mock 核确定性地压 ——
  3 页跨页归约集合正确、cursor 链 `[None,page:1,page:2]`、每页 limit=200、跨页重复行去重；
  8 页 > `CHILDREN_MAX_PAGES(5)` → `truncated=true` 且**不** 404、只取 5 页；
  核返回畸形（裸数组）→ **502 `BRIDGE_PROTOCOL_MISMATCH`**（不冒充空 children）。
- 器械自检：目标 sid 在核表中确实存在（否则 404 会是器械假红）；端口 LISTEN owner == sidecar pid。

> 残余（非缺陷，登记）：桥侧枚举上限 5×200=1000 会话。本机 prokaryon 核当前仅 140 会话故无影响；
> 若核会话数长期 >1000，则「截断 + 目标未枚举到」时返回 200/truncated（不 404，诚实），但 children 可能不完整 → 见 §8 未闭合项。

### b. idempotency / capability ledger

- 真实共享账本（只读，10 条活跃行：fork 5 / compact 1 / revert 1 / unrevert 1 / session.delete 2）：
  200；rows **无 `response`**；`count==len(rows)==10`；`ledger_path` = `modules/模块0_核适配层/data/capability_ledger.jsonl`；
  `key_derivation.source` = `模块3_控制面闸门.capability_keys.idempotency_key`；
  本叶独立读账本按契约排序（ts 降序+key 升序）截 50 后的键集合与 rows **一致**。
- alias：`GET /api/capability/ledger` 与 `/api/idempotency` **JSON 深等**。
- 过滤/边界：`?capability=fork` → 5 行且全为 fork；`?limit=1` → 1 行；`?limit=0 / 501 / abc` → **400**（`EUREKA_BAD_REQUEST`）。
- **端到端去重实证**（受控 mock 核 + tmp 账本，进程内**真实桥 HTTP server**）：
  同一 canonical 键（由生产 `build_request` 派生 → 非手拼）二次 `POST /fork`：
  核 `/fork` 调用数 **1**（回放），响应逐字等价，账本单活跃行，查询面回读 count=1 且无 `response`；
  异键 → 调用数 **2**（证明去重不是"一律缓存"）；伪造 `X-Eureka-Idempotency-Key` → **400**（同源校验）。
- **为何不对真实核发起 fork**：会在共享核真建子会话（共享面副作用），且 fork 需真实消息点；
  任务书允许"测试夹具账本 + 受控 mock"，故按此执行并显式标注（未伪造：桥侧 handler/路由/账本/幂等判定全为真实代码，仅核传输被替身）。

### c. undo / recovery（真实收据路径）

- 夹具：tmp workspace + tmp CUI data dir（fs），**真实发布** checkpoint：`seq=1, root=4f289fd87dfc...`。
- undo → **200**；顶层对象 `v="eureka.undo.receipt/1"`（不包 `data`，与渲染层 `extractUrslPayload` 顶层同构）；
  `target.seq/root` == 发布值；`status=applied`、`verdict=complete`、`applied` 为列表、`legs` 为对象；
  journal `undo_execution` 0→1（执行确实落到 CUI）。
- **锁作用域**：请求期间 lock.json 存在且 holder == 桥进程 pid（采样本叶逐 2ms 读取，16 次命中）；
  请求结束后 lock.json **不存在**（不残留写锁）。
- **幂等**：同 `request_id` + 同 scope 二次提交 → `status=noop`（仍是 200 + receipt/1），且 `undo_execution` 行数不变（==1）。
- **他者持锁**：本叶进程持有 CUI 写锁 → 桥返 **200 `eureka.undo.blocked/1` reason=write_locked**（不伪 applied、不进入执行）。
- **假 ref**：不存在的 checkpoint → `blocked / no_scope_dominance`；**空工作区**（独立私有桥）turn 撤销 → `blocked / no_previous_turn`（可行动理由，非 200 伪收据）。
- recovery → **200** 顶层 `v="eureka.recovery.receipt/1"`（status=applied）。

### d. HSG anchor（on_hold_hsg）

- 器械自检：`u0_hsg_signal` 内 **无** `anchor_snapshot`（`anchor*` 属性仅 `_anchor_d2_module`）⇒ 503 不是器械假红。
- 生产入口：`GET /api/hsg/anchor` → **503**，`error.code="hsg_not_ready"`，`error.status="on_hold_hsg"`；
  带 `?session_id=` 仍 503；**不** 200 空对象。
- 点亮证明（进程内 monkeypatch `anchor_snapshot`，同一 handler/门/路由）：→ **200**，`data` 透传快照（含 `session_id` 回显）。

---

## 3. 静态红线复核

**口径披露（重要）**：工作区 **无 git 提交基线**（`main` **无任何 commit**，全树 untracked）⇒ `git diff/log` 不可用。
本叶采用三口径，且**不声称等同 git diff**：

1. **既有冻结测试清单**（变更前产物）：`test_u0_blackbox._FROZEN_ROUTES` 逐条比对；
2. **mtime 窗口**（cutoff = 2026-11-18 19:00，早于实现落地 19:21/19:49）；
3. **sha256 留痕**（供后续复算，见 report JSON `hashes`）。

| 项 | 结果 |
|---|---|
| `_ROUTES` 条数 | **42**（= 既有 17 + 新增 25），与冻结断言一致 |
| 前 17 条内容 | 与 `_FROZEN_ROUTES` **逐条全等** |
| 6 条新路由位置 | 均在 `_BP2_NATIVE_ROUTES`（共 8 条），**不在** `_ROUTES` |
| 分派点 | `for ... in self._ROUTES + self._BP2_NATIVE_ROUTES`（新路由真被派发，非死表） |
| 循环导入 | `u0_gb2_endpoints.py` 无任何 `u0_http_bridge` import |
| 第二幂等存储 | gb2 无 `record/invalidate/derive_key` 写调用、源码内无 `open()`（只读 `active_rows/ledger_path`） |
| `public/**` | 486 个文件受检，窗口内 **0 命中** |
| `u0_hsg_signal.py` | mtime 2026-11-16 14:33:34（早于窗口），sha256 `25afff4db1ff803a…` |
| `cherry-studio-v1.9/**` | GB2 面（u0/bridge/idempotency/undo/children/hsg）相关文件 **0 命中**；窗口内另 19 处为**并行支线**（r15 terminalFacts / offset-65 构建产物），按 §4.15 记降级观察项 |
| `modules/模块0` 写面 | 窗口内被写源码 = 预期三件（`u0_gb2_endpoints.py` / `u0_http_bridge.py` / `test_u0_gb2_endpoints.py`）；`data/**` 产物另计（见 §7 事故 B） |

---

## 4. RT2 重跑（`RT-S5-01..08`）

全部经适配器重跑（`--offset 46`，探针 `test_reports/f24gb/redteam/live/rt_probe.py`）。
**adapter 状态 PASS = 探针成功跑完并给出判决**；产品判决在 `rt_result.json.round_verdict`。

| case | 产品判决 | 归因 |
|---|---|---|
| RT-S5-01 | UNDECIDABLE | f39 record/submission 查询面；探针打 `:4096/*`（connect refused）+ `:8770/record`(404)，**未覆盖桥面新端点** |
| RT-S5-02 | UNDECIDABLE | 多 run 集群树未构建（nodeCount=0）；同上未覆盖桥面 |
| RT-S5-03 | UNDECIDABLE | URSL undo/restore 探针路径仍在 `:4096/undo`；**桥面 `/api/session/{sid}/undo` 已通（本报告 §2c），但 case 未改路径** |
| RT-S5-04 | UNDECIDABLE | Recovery profile 同上（探针未覆盖桥面） |
| RT-S5-05 | UNDECIDABLE | cluster-tree store/UI 节点不存在；与桥面端点无关 |
| RT-S5-06 | UNDECIDABLE | 同上（hang guard 窗口不可用） |
| RT-S5-07 | UNDECIDABLE | HSG anchor 处于 on_hold_hsg（本叶实测 503）→ "notary-fold 绕过"**无法施压**，不得判 PASS |
| RT-S5-08 | UNDECIDABLE（原判保留） | 探针打 `:4096/idempotency` 等泛化路径；**另见下方代偿观测** |

**代偿观测（显式标注，不替代原判）**：`RT-S5-08` 的 oracle（"same-key duplicate submit effective once,
dup_effective==0；capability single-use"）在本叶 §2b 的受控 mock 去重实证中被**等价复算**且已两跑（异键=2 次调用为红侧）⇒
**代偿观测 PASS**；但**原 case 判决仍为 UNDECIDABLE**（case 探针未改路径），不得据此改 RT2 台账绿。

**不得**把上述 UNDECIDABLE 写成"产品 FAIL"（探针 404/拒连来自路径未接线），也**不得**把"桥面已通"写成 RT2 PASS（假绿）。

---

## 5. 回归（经唯一入口适配器，逐案六值）

| 片 | 命令要点 | 结果 | 墙 |
|---|---|---|---|
| `reg3` | 6 文件串行（madoka 状态经 env 隔离到 tmp） | blackbox P / f26f28 P / f28cov P / **hsg FAIL(器械)** / **http BLOCKED(resource)** / gb2 P | 47.5s 总 |
| `reg4` | 重跑 hsg + http（mem-cleaner 默认阈值） | **2×BLOCKED(resource_avail_low, avail_min 6118.8)** | 4.2s |
| `reg5` | 同上（`--mem-clean-threshold-mb 8000`，floor 仍 6144） | hsg **PASS**（12 项含集成）/ http **PASS** | 59.0s |
| `reg2` | blackbox 无隔离复跑 | **17 passed** | 10.5s |

- **HSG 首轮 FAIL 归因（器械/环境，非产品）**：`test_u0_hsg_signal.TestHsgBridgeIntegration` 以
  `import test_u0_http_bridge` 取模块，需模块目录在 `sys.path`；补 `PYTHONPATH=modules;modules/模块0_核适配层` 后 12/12 PASS。
- **HTTP 首轮 BLOCKED 归因（诚实资源门）**：系统可用内存跌破 6144MB（`avail_min=6118.8`），适配器按规定 BLOCKED，未 spawn；
  内存回落后（mem-cleaner 尝试 6631→6621MB，未放宽 floor）复跑 PASS。
- **blackbox `reg1` 假红（D-T3/D-T4 环境）**：首轮 10 项 503，疑为共享 madoka 状态被外部切换。证据：
  `modules/模块3_控制面闸门/data/logs/madoka_state.json` revision **58→60**、`updated_at 21:00:16`、`actor="ui"`；
  隔离复跑（reg3）与无隔离复跑（reg2，17 passed）均全绿；单类隔离跑（TestN4Pending）亦绿。
  ⇒ 6 个黑盒端点依赖**共享** madoka 状态文件（非 hermetic），属**测试夹具缺陷候选**（D-T3），非 GB2 回归；建议 owner 登记。

---

## 6. 器械自检 + 红先证

- 每条判据报出前均留**器械自检**：HTTP 状态码 + 原始 body 片段（落 `report_*.json` 的 `evidence`）、
  端点存在性（503≠404 对照）、目标 sid 在核表中存在、端口 LISTEN owner==sidecar pid、
  `u0_hsg_signal.anchor_snapshot` 不存在、lock.json holder==桥 pid。
- **红先证**：本叶 `Checker.rg(predicate, green, red)` 对每条判据跑两跑 ——
  **RED** 用反事实输入，断言必须为 False（若为 True 即判"判据恒真"并拒绝采信，本轮即抓到 3 次并修正）；
  **GREEN** 用真实输入，断言必须为 True。
  - 两跑判据数：children 11 / children-paginated 8 / idempotency 17 / undo 14 / hsg 5 / static 12 = **67 条**。
  - 抓到并修正的器械缺陷（均为**器械**，非产品）：
    1. `page.dedupe_repeated_row` 闭包错用外层变量 → 被判"判据恒真"（RED 也通过）→ 改 `lambda v:` 后转绿；
    2. `asset.hsg_signal_untouched` RED 输入仍满足 `<` → 判恒真 → 改 RED 为 `cutoff+60` 后转绿；
    3. `apparatus.active_segment_no_semantic_change` 对字符串做 `t[0]` → IndexError → 改直接比较后转绿。
- 任何自检不成立的情形：本叶选择 `UNDECIDABLE`（示例：若 lock 采样窗口未捕获，则"请求期间持锁"判 UNDECIDABLE 而非 PASS；
  本轮捕获 16 次，故 PASS；另有"锁未释放"曾疑似产品红，最终归因为**本叶读句柄阻止 unlink** 的 Windows 器械缺陷，见 §7-A）。

---

## 7. 器械事故与处置（诚实披露，含共享面触碰）

### A. lock.json 轮询导致"假锁泄漏"（器械，已修）

首轮 undo 探针以 `open()` 每 2ms 读 `lock.json`，Windows 下该读句柄阻止 `os.unlink`，
使被测方正常释放变成"锁残留"，进而二次请求 `blocked(write_locked)` —— 一度产出 6 条**假红**。
改用 `CreateFileW(..., FILE_SHARE_DELETE|READ|WRITE)` 读取（`verify_lib.read_text_share_delete`）后 **24/24 全绿**，
且 journal 行数/收据/回放语义均与"正常释放"一致。**该假红已撤回，不作为产品结论。**

### B. HSG「点亮变体」误替换 launcher ⇒ 触碰共享面（器械，已修并回置）

为在独立进程中注入 `anchor_snapshot`，首版用"包装脚本替换入口"。实际替换的是**看护 launcher**（消费 `--port/--env/--sidecar` 的那层）而非桥子进程，
导致子桥**忽略全部参数**：以默认口 8770 起（顺延至 **8771**）、默认 kernel `:4096`、默认 sidecar 路径、默认段文件路径。
由此产生两处共享面写入（均为**本叶器械**造成，非 IMPL）：

1. `modules/模块0_核适配层/data/logs/bridge_instance.json`（dev-default sidecar）被覆写为 `pid=<rogue>, port=8771, kernel=:4096`；
2. `modules/模块0_核适配层/data/prompt_segments/active.md` 被写为**空**（0 字节）。

**处置**：

- 该 rogue 进程已随适配器 STALL 终止（`::8771` 无监听；无残留进程；`test_reports/bridge_standalone_guard.json` 未被我方改写，仍为 11-13 旧记录）。
- sidecar：**无逐字节备份**（原文件 mtime 11/17 09:01:12、465 字节，本身已是陈旧件，其内容不可复原）。
  已按"默认路径 sidecar 应描述**当前活着的**共享桥"重建：`instanceTag=dev-default, pid=28480, bridgePort=8770,
  kernelBaseUrl=http://127.0.0.1:23336, runtimePortsFile="", spectrumOffset="0"`（字段取自 dev-58 同桥快照 + 默认路径语义），
  现 452 字节。**语义已正确指向活桥；与原文件非逐字节相同（已如实登记，未静默）。**
- `active.md`：内容为空 **== 常规档应有内容**（已实测 `write_active_segment("常规档") == ""`；当前持久档位=常规档、madoka=eureka），
  即该副作用**语义为空**；已用生产函数复核并留证（`apparatus.active_segment_no_semantic_change` PASS）。
- 修正后 HSG 点亮改用**进程内** monkeypatch（`create_bridge_server`，同一 handler/门/路由，不写 sidecar），11/11 PASS。
- **教训（工艺）**：`u0_bridge_standalone` 是**看护层**而非桥本体；任何"替换桥入口"的注入必须落在其 spawn 的
  `-m 模块0_核适配层.u0_http_bridge` 子进程上，否则会丢全部隔离 env 并触碰共享 sidecar。

### C. 进程/端口纪律

- 全程仅按**自起 PID 树**清理（`--stop --guard-path <tmp>` → 精确 PID；兜底 `taskkill /T` 仅对本叶 launcher）；
  **未按名/端口模糊杀**；**未重启**共享核 23336 / 共享桥 8770；**未触碰**人类 Cherry 23333。
- 宿主对照（前后一致）：`8770→28480`、`23333→19856`、`23336→9712`。

---

## 8. 未闭合项 / 闸门包（呈 lead / 人类）

| # | 项 | 性质 | 建议 |
|---|---|---|---|
| U-1 | **共享桥 8770 仍跑旧代码**：dev 实例 attach 8770 ⇒ 渲染层即便改好，走 dev 实例仍 404 | 部署/窗口问题（非本叶可解，禁重启） | 需 lead 安排受控重启窗口（跨支线协同），或确认 dev 实例改为 attach 新桥 |
| U-2 | children 枚举上限 1000（5×200）；核会话 >1000 时 children 可能不完整（诚实 `truncated=true`，但消费方需处理） | 设计边界 | 若要作为权威源：提高上限或改用核分页游标直传；至少消费方须读 `truncated` |
| U-3 | 去重端到端为**受控 mock 核**（真实 fork 会在共享核建会话） | 证据强度 | 若需真实核 fork 证据：需人类批准在沙箱会话（有消息点）上做一次性 fork 并删除 |
| U-4 | RT2 `RT-S5-01..08` 探针路径未改（仍 `:4096`/`:8770/record`） | case owner 欠账 | case owner 更新探针到 `/api/session/{sid}/undo|recovery`、`/api/idempotency`、`/api/session/{sid}/children`、`/api/hsg/anchor` 后重跑；本叶已给出等价观测（RT-S5-08 代偿 PASS） |
| U-5 | `test_u0_blackbox` 的 6 个黑盒端点依赖**共享** madoka 状态（非 hermetic），会随人类 UI 切换而假红 | 测试夹具缺陷（D-T3） | 归 owner：建议用 `EUREKA_MADOKA_STATE_PATH` 隔离（本叶 reg3 即此法） |
| U-6 | 渲染层端到端（cherry UI → 桥 → 收据渲染）未覆盖 | 范围外（D-1 说明） | 人类活测 / UI 通道另批 |
| U-7 | 共享 sidecar 未能逐字节恢复（仅语义恢复，见 §7-B） | 器械残余 | 呈报；如需精确复原须人类提供原内容 |

---

## 9. 资源

| 项 | 值 |
|---|---|
| avail_min（全部适配器 run） | **6118.8MB**（该 run 因此 `BLOCKED(resource_avail_low)`，未 spawn） |
| adapter RSS max | 29.3MB |
| child RSS max | 285.6MB |
| mem-cleaner | 启用 1 次（`reg5`/`rt2 s3/s4`：`attempted=True`，6631→6621 等；**未放宽 floor**） |
| orphans | **0**（所有 run `orphans.json`） |
| 共享面 owner 前后 | `8770→28480`、`23333→19856`、`23336→9712`（未重启/未触碰） |

---

## 10. 证据路径

- 判据报告（本叶自建，机器可读）：`test_reports/f24gb/gb2_20261116/wave3/verify/report_*.json`
- 探针脚本：`wave3/verify/{verify_lib,probe_children,probe_children_paginated,probe_idempotency,probe_undo,probe_hsg,probe_static}.py`
- 适配器 run（九件证据/案）：`wave3/verify/adapter_runs/{r1..r14,reg1..reg5,diag1,diag2}`
- RT2 重跑：`wave3/verify/rt2_rerun/{s1,s2,s3,s4}/<CASE>/rt_result.json`
- 探索/诊断（非闭合证据）：`wave3/verify/explore_*.py`、`explore_kernel.json`、`diag_blackbox_503.py`
