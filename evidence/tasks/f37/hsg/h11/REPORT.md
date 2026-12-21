# f37 · Homura-s-gun · H-11（通道 A/B：机械化验证 + 本地真实 DOM）

> **叶**：H-11（W5；唯一写面 = `test_reports/f37/hsg/h11/**`）。
> **不宣称**：W5 闭合、F37 闭合、C-HSG-11/16 签收；**未提交 git**；未改 `ui/`、`core/`、`signal_api/`、`views/`、`validators/`；未写 `public/` / `.anchors`；未用共享 4096/8770/共享 dev；未跑真实回合；无可见窗；未接产品运行时。
> **结论（三值）**：**通道 A = 已闭合（机器计数 67/67；另 2 项 declared-only 不计绿）**；**通道 B = 已闭合（机器计数 22/22；13/13 DOM 用例；另 2 项 declared-only 不计绿）**；**红先证器械 = 成立（42/42 RED 真抛出、42/42 GREEN 通过）**；**器械自检 = 成立**；**C-HSG-16 live = 未执行（本地 harness 不代签）**。
> **本轮变更（P1-3 修复）**：删除 `run_h11_a.py` 中两条硬编码 `True` 的 guard（原 A-GUARD-03/04），改为**真实可观测**检查（子进程无窗探针 + 网络调用计数/进程审计）；残余不可全量观测项显式标 `declared_only` 且**不计入机器绿**。同时适配 H-10 新错误态语义（`—/不可判定`，不再出现 `0`/`全部对象已展开`），B-10 复验 PASS。
> **状态**：本叶自测完成，**不等于 W5/F37 闭合**；GN-004 / 人类复核未发生。

---

## 〇、三段交接

### (1) 工程过程

1. 读 spec §4.13（双通道）、§7.1/§7.3、§8、§11（C-HSG-11/16）、tasks H-11、checklist A-C9-01 / B-C9-01 / C-HSG-11/16；读 H-10/H-09/H-08/H-07 报与实现。
2. 写 `h11/tools/h11_common.py`（只读 UI 静态服务 + 对抗快照变体 + 受保护树哈希）、`run_h11_a.py`、`ui_contract.mjs`、`run_h11_b.py`、`merge_evidence.py`。
3. **通道 A**：源一致性（H-08/H-09 重建 vs 磁盘 snapshot）+ UI 运行时逐字段透传（Node 真 ES modules）+ safe-entry 契约（A-UI-15/16，含 `—/不可判定` 语义）+ 结构校验 + AST 审计 + **H-08/H-09/H-10 在临时副本内短复跑** + 受保护树未改动审计 + **可观测环境 guard（无窗探针 / 网络计数）** + 红先证 + 性能/时限。
4. **通道 B**：Playwright headless Chromium（140.0.7339.16）加载 H-10 本地静态 harness（临时回环端口），13 个机判用例 + 20 张截图 + DOM 自检。
5. **P1-3 修复**：硬编码 guard 改为可观测检查；H-10 更新错误态后同会话续接重跑 A/B/merge，全部转绿（B-10 语义含 `—/不可判定`）。

### (2) 交接状态

- 通道 A：**已闭合**（机器计数 67/67；红先证 29/29；2 项 declared-only 不计绿）。
- 通道 B：**已闭合**（机器计数 22/22；13/13 用例；13/13 红先证；2 项 declared-only 不计绿）。
- 未执行：**C-HSG-16 live**（真实会话四边界）、B-C9-01 的 **SI 私面 dev UI**（本叶以本地 harness 执行并显式降级标注）。
- 下一接续：H-12 收口时仍需人类在 SI 私面 dev UI 做 C-HSG-16 live + B-C9-01 产品面判读（本叶不得代签）。

### (3) 最终结果（本叶）

| 层 | 结果 |
|---|---|
| 通道 A | **机器计数 67/67**（含可观测 guard）；**+2 declared-only（不计绿）**；红先证 29/29；19.5 s；内存 10.4→10.7 GB（≥6144 门） |
| 通道 B | **22/22 checks** + 2 declared-only（不计绿）；13/13 用例；13/13 红先证（RED 全真）；17.8 s |
| 合并红先证 | **42/42 RED 真抛出；42/42 GREEN 通过；instrument_ok=true** |
| 器械自检 | 全真（DOM 锚点命中、页面加载、snapshot 实际请求、headless、同源、受保护树零改动、子进程无窗探针） |
| 修复复验 | **B-10 PASS**；错误态 `—/不可判定` 语义成立；H11-F1 已修复（`resolved_findings`） |
| 未执行 | C-HSG-16 live；B-C9-01 产品 live 面 |

---

## 一、边界与写面

| 项 | 值 |
|---|---|
| 唯一写面 | `test_reports/f37/hsg/h11/**`（+ 系统临时副本用于 H-08/H-09/H-10 复跑） |
| 未改 | `modules/模块13.../{ui,core,signal_api,views,validators}`、`public/`、`.anchors/`（哈希前后零差异，见 §2.5） |
| 端口 | 通道 B 使用**临时回环端口**（本次 12659；每次运行重取）；**未触碰 4096/8770/8779** |
| 浏览器 | Playwright Chromium **140.0.7339.16**，`headless=True`（无可见窗） |
| 网络 | 仅 `127.0.0.1` 同源资源；无外网、无 LLM、无产品运行时 |
| git | 未提交 |

---

## 二、通道 A（机械化，本地）

### 2.1 源一致性：snapshot ⇄ H-08/H-09 重建（0 差异）

`h10/tools/export_snapshot.build_snapshot()`（只读调用，不写盘）重建后与 `ui/data/snapshot.json` 逐字段比对：

| 字段 | 结果 |
|---|---|
| `constellation.root` | 相等 = `sha256:9a26c959…6b2b994`（12 簇 / 6 关键 / 1 冲突） |
| `constellation.state` | 相等 `I=intact V=suspect(1) C=incomplete(1) S=conflict(1)` |
| `constellation.clusters` | 全等（12） |
| 五视图 `view/depth/root/omitted/note/node_count/edge_count/nodes/edges` | **全等**（constellation 13/7、task 21/15、evidence 15/14、time 15/14、responsibility 17/20；omitted 均 6） |
| `push`（boundary/status/ok/root/state/lines/line_count/items/remaining/note/meaning/action/budget/over_*） | **全等**；`status=attention`、`line_count=9`、`remaining=4`、`note=还有 4 个簇未展开` |
| 单一根 | 五视图 root + push root + 每个节点 `proof.root` 全部 == `constellation.root` |
| 确定性 | 连续两次重建字节一致 |

### 2.2 UI 不重算（运行时证据，Node 真 ES modules）

| 检查 | 证据 |
|---|---|
| 根透传 | 五视图 scene root == snapshot root |
| **哨兵根** | 把 snapshot/节点 proof root 改为 `sha256:SENTINEL-H11` → scene root / 详情 root / gem proof **全部显示哨兵**（若 UI 重算哈希则不可能出现） |
| 节点原样 | 5 视图 × 3 缩放，所有场景节点 id/label/kind 均能在 snapshot 找到；无发明节点 |
| 证明原样 | gem + 详情卡 `claim/evidence/root` 与 snapshot `proof` 全等 |
| omitted/note | `budget.omitted=6`、`text=还有 6 个对象未展开`、`over=true` |
| 冲突/回滚 | 冲突集合恰为 `cluster:f34::craft`；回滚节点 `epoch:1` + `anchor-ref:h10-0002@1`，回滚边 `highlight=true` |
| 关键簇 | 远景 6/6 关键簇可见（H-09 保留集） |
| 不铺平 | 远景 6/13（非全量 13） |
| 空态 / 未知视图 | 空投影 → `empty.is=true`、0 节点；`buildScene` 对未知视图仍抛 `unknown view 'nope'`（库级 fail-closed） |
| **safe entry（H-10 契约）** | `buildSceneSafe` 缺视图 → `kind=view_missing`、**0 节点**、`root=null`、`detail=null`、`budget.unknown=true`、`budgetLabel=预算 — · 已省略 — · 不可判定`、badge=`—`；`nodes` 非数组 → `view_broken` 同语义、不抛异常 |
| 下钻状态机 | 簇→mid，成员→near，返回→mid 且 selected 恢复簇 |

**AST 审计**：exporter 无 `hashlib/merkle/commitment/state_vector` 导入、无 `sha256/merkle_root/MerkleDAG/StateVectorFolder` 调用，实际调用 `build_view` + `push_api`；`ui/src/*.js` 无 `sha256/merkle/crypto./fold_constellation/from_leaves/deriveRoot/state_vector/core` 命中，且必含 `snapshot.views / snapshot.push / proof?.claim / proof?.evidence / proof?.root`。

### 2.3 结构校验（对抗输入的前置契约）

schema-lite：5 视图齐全、每图含 `view/depth/root/omitted/note/budget/nodes/edges/node_count/edge_count/legend`、每节点 `id/kind/label/labels/proof{claim,evidence,root}`、每条边 `kind/source/target`、push 含 `boundary/status/ok/meaning/action/items/note/remaining/root/lines/line_count`、每个 item `meaning/action` 非空 → **0 problems**。

### 2.4 H-08/H-09/H-10 短复跑（临时副本，源证据零改动）

副本 = `h11/tmp/reuse/**`（modules/模块13 + h08/h09/h10 全拷，忽略 `__pycache__`）；子进程 `CREATE_NO_WINDOW`。

| 复跑 | 结果 | 用时 |
|---|---|---|
| `run_h08.py` | **131/131**；fold replay 60/60；red-first 15 案全通过 | 12.48 s |
| `run_h09.py` | **119/119**；push 四边界 = 4；red-first 16 案全通过 | 4.47 s |
| `run_h10.py`（**错误态更新后**） | **56/56**；`node --test` **27/27**；red-first **27/27** | 1.94 s |

**源证据未被改写**：复跑前后对 `h08/h09/h10` 全树（排除 pycache）取 MD5 → `untouched = {h08:true,h09:true,h10:true}`。

### 2.5 受保护树未改动（本叶自身写面审计）

运行前后对 `ui/core/signal_api/views/validators/public/.anchors` 共 **7 棵树 170 个文件**取 MD5：**added 0 / removed 0 / changed 0**（`tmp/protected_tree_audit*.json`）。

### 2.6 环境 guard：从「硬编码 True」改为真实可观测（P1-3）

原 `A-GUARD-03 no visible window = True` / `A-GUARD-04 no network = True` 属**静默假绿**，已删除并以可观测检查替代：

| 检查 | 观测方式 | 实测 |
|---|---|---|
| **A-GUARD-03** 无可见窗 | ①AST 审计所有 `subprocess.run` 调用点必须携带 `creationflags=NO_WINDOW`；②真实子进程（`python -B -c`）用 `EnumWindows + IsWindowVisible + GetWindowThreadProcessId` 枚举**自己 PID** 的可见顶层窗口 | spawn 站点 3/3 带旗标；探针 PID 23460、枚举全系统窗口 260 个、**自身可见窗口 = 0** |
| **A-GUARD-04** 零外网 / 无产品进程 | ①进程内包装 `socket.connect/connect_ex/bind` 记录每次网络调用；②记录本进程全部子进程 argv 并审计产品关键词；③静态审计复跑 harness 的导入与 URL（允许且仅允许回环） | 网络调用 **0**（connect 0 / bind 0；外网 0、4096/4097/8770/8779 命中 0）；子进程 5 个（node ×1、复跑 python ×3、探针 ×1），产品进程 **0**；`h10/run_h10.py` 的 `http/urllib` 仅使用 `http://127.0.0.1:{port}` |

**declared-only（不计入机器绿计数）**：

| ID | 声明 | 可观测覆盖 | 残余缺口 | 计绿 |
|---|---|---|---|---|
| DECL-01 | 整个运行期历史性不可见窗（外部观察者视角） | spawn 旗标全量 + 无窗探针 | 无外部观察者的全运行期窗口枚举；两个已在运行的无关窗口不属本叶 | **否** |
| DECL-02 | 复跑子进程内部的全运行期零网络（逐连接） | 父进程 connect/bind 计数 + harness 静态审计 | 子进程 connect 系统调用未插桩（仅库级审计） | **否** |

**诚实口径**：`machine_total=67 / machine_passed=67`；`declared_only_total=2`、`declared_only_counted_as_green=false`。

### 2.7 通道 A 汇总

`channel_a.json`：`ok=true`、**67/67（机器计数）**、**29/29 红先证**、19.5 s、内存 10.4→10.7 GB、deadline 240 s 内、2 项 declared-only 不计绿。

---

## 三、通道 B（本地 UI harness / 真实 DOM）

**触发路径**：`UiStaticServer`（stdlib `ThreadingHTTPServer`，127.0.0.1 临时口，只读 `ui/`，仅覆盖 `/data/snapshot.json`）→ Playwright `chromium.launch(headless=True)` → 真实 DOM 机判。**不是产品 live**。

### 3.1 用例结果（13/13 通过）

| # | 用例 | 机判 | 结果 |
|---|---|---|---|
| B-01 | 默认星座 | `data-view=constellation` active；`.gem` 6；`[data-kind=cluster]` 6；`zoom=far`；状态行含「星座·远」 | ✅ |
| B-02 | 五标签切换 | 5 个 tab 均可切换且各视图节点 >0：星座 6 / 任务 14 / 证据 6 / 时间 7 / 责任 10 | ✅ |
| B-03 | 语义缩放 | far 6 → mid 13（+7 锚点、7 边）→ near 2（焦点+邻接、1 边）；aria-pressed 与状态行同步 | ✅ |
| B-04 | 点击下钻 | 簇 `f34::craft` → mid，成员列表 `h10-0004 / h10-0005`；点成员 → near，详情 `claim/evidence/root` 可见且 root == snapshot root | ✅ |
| B-05 | 关键簇 + 超预算 | `.gem.critical` 6 == 期望 6；徽章「关键簇 6」；预算条「还有 6 个对象未展开」；push「还有 4 个簇未展开」 | ✅ |
| B-06 | 冲突/回滚高亮 | 星座 `.gem.conflict` 1（f34::craft）；时间视图 mid：`.gem.rollback` 1 + `anchor_ref` 节点 + `.edge-highlight` ≥1 | ✅ |
| B-07 | 空 snapshot | 0 gem；`#empty-state` 显式「当前无簇」；无 pageerror | ✅ |
| B-08 | 坏 JSON | 0 gem；显式「无法读取 data/snapshot.json（…）」；状态行「snapshot 未加载」；无 pageerror | ✅ |
| B-09 | 缺 meta（删 constellation/push/ui/source） | 仍从 `views` 渲染 6 gem；push 区为空；无异常 | ✅ |
| **B-10** | **未知视图（删 `views.task`）** | 点「任务」→ `#view-error` 面板「视图不可用：task」；**旧画布清空（0 gem）**；tab 切至 task；**预算「预算 — · 已省略 — · 不可判定」**、徽章「关键簇 — 冲突 — 回滚 —」、详情「未选择节点 / root —」、task 计数「—」；**无 pageerror**；切回星座恢复 | ✅ |
| B-11 | 超大 omitted（999999，无 note） | 预算条「预算 6 · 已省略 999999」；无异常 | ✅ |
| B-12 | 缺 proof root | 页面正常；详情 root 显示占位「—」 | ✅ |
| B-13 | 有界加载/切换 | 加载 12.1 ms；页面内 4500 次 buildScene 51.6 ms（0.0115 ms/场景）；30 次视图切换完成、终态 10 gem | ✅ |

**B-10 / 错误态语义（H-10 更新后）**：

- 明确不出现「0」或「全部对象已展开」伪成功；未知量一律 `—` / `不可判定`；
- `tabCounts = {task: "—", 其余: 13/15/17/15}`；`detailTitle=未选择节点`、`detailRoot=—`；
- 恢复路径：切回星座 → 6 gem 正常。

### 3.2 器械自检（观测动作确实发生）

`selfcheck.json` 全真：

- 浏览器实际启动：**Chromium 140.0.7339.16**，`headless=True`；
- 页面实际加载：`readyState=complete`、`title=Homura-s-gun · 宝石星座`、`#app[data-app=hsg-ui]` 命中；
- DOM 锚点命中：`#app 1 / tabs 5 / zooms 3 / #stage 1 / .gem 6 / #detail-panel 1 / #legend 1`（全部 >0）；
- snapshot 实际请求：`/data/snapshot.json`（网络记录），资源清单含 `/src/{main,state,scene,dom,layout}.js`；
- 同源：全部请求路径以 `/` 开头，无外网；
- 端口：12659（本次；每次重取；**非** 4096/8770/8779）；
- 无可见窗（headless=True 观测）；产品 live 未接线（DECL-B1，declared-only 不计绿）。

### 3.3 截图（20 张，`tmp/shots/*.jpg`）

默认星座、五标签各一张、far/mid/near、下钻 mid/near、关键簇+预算、冲突、回滚、空态、坏 JSON、缺 meta、未知视图（含错误面板与 `—/不可判定`）、超大 omitted、缺 root。已校验关键帧互不相同（far≠mid≠near，drill mid≠near）。

---

## 四、红先证、自检、性能

### 4.1 红先证（两跑制；42 案）

| 通道 | 案数 | RED 真抛出 | GREEN 通过 | 器械结论 |
|---|---|---|---|---|
| A | 29 | **29/29** | 29/29 | 非恒真 |
| B | 13 | **13/13** | 13/13 | 非恒真 |
| 合计 | **42** | **42/42** | **42/42** | `instrument_ok=true`，`green_failures=[]` |

`red_first.json` 明确区分 `red_failures`（器械，本轮 0）与 `green_failures`（产品，本轮 0）。A-GUARD-03/04 现为可观测检查且各自有 RED 反证；上一轮 B-10 的 GREEN 失败已随 H-10 修复转绿（`verdict.json.resolved_findings`）。

### 4.2 性能（负载敏感，非硬产品预算）

| 项 | 实测 | 上界 |
|---|---|---|
| Node：900 场景（5 视图×3 缩放×60 轮） | **16.46 ms**（0.0183 ms/场景） | <5 s |
| 布局：2000 节点（无环依赖） | **1.94 ms**，放置 2000/2000 | <5 s，有界循环 |
| 浏览器内：4500 场景 | **51.6 ms**（0.0115 ms/场景） | <5 s |
| 页面加载（到首个 gem） | **12.1 ms** | <5 s |
| 30 次视图切换（含每次 120 ms 稳定等待） | 4.96 s（墙钟含等待，仅供参考） | 有界终止 |
| 单命令墙钟 | A 19.5 s / B 17.8 s | deadline 240 s；另 §4.16 5 min 门 |

护栏：所有循环有界（布局轮数 ≤ 节点数；perf 迭代固定）；所有子进程带 `CREATE_NO_WINDOW`（AST + 实跑双重验证）；无 `sleep` 长循环；内存 ≥6144 门。

### 4.3 受保护树 / 源证据

- 通道 A/B 运行前后 7 棵受保护树 **0 变更**；
- H-08/H-09/H-10 原证据树 **0 改写**（复跑在 `h11/tmp/reuse` 副本内）；
- 本叶写面之外无写入。

---

## 五、未执行项（如实登记）

| 项 | 状态 | 原因 | 归属 |
|---|---|---|---|
| **C-HSG-16 live**（真实会话 push 四边界：session_start/resume/pre_closure/pre_high_risk；零上下文模型据卡行动） | **未执行** | 本地静态 harness ≠ 产品 live；未接产品运行时、无真实会话、未用共享核/桥 | H-12 / 人类活测（SI 私面 dev UI） |
| **B-C9-01 的 SI 私面 dev UI 面** | **部分执行**（本地 harness 级已执行并机判） | 本叶按指令在 H-10 本地 harness 上跑 Playwright；SI 私面 dev UI 未启动 | H-12 / 人类活测 |

> 不因本地 harness 通过而代签 C-HSG-16 / B-C9-01 产品面。

---

## 六、未闭合项与风险

1. **declared-only 残余缺口（不计绿）**：A 侧 DECL-01（无外部观察者的全运行期无窗枚举）、DECL-02（复跑子进程 connect 系统调用未插桩）；B 侧 DECL-B1（产品 live 未接线）、DECL-B2（无外部观察者窗口枚举）。可观测部分见 §2.6 / §3.2。
2. **C-HSG-16 live 未执行**：四边界目前只有库级（H-09）+ 本地静态快照证据；真实会话边界触发与零上下文行动未验证。
3. **本地 harness ≠ 产品渲染环境**：Chromium 140 headless；Electron/Cherry 渲染层、真实窗口、HMR/主进程 bundle 未覆盖；`color-mix()`/`:has` 旧浏览器降级未验证。
4. **数据为确定性 fixture**：snapshot 来自 H-10 导出器（12 簇/14 叶），不是线上 86 legacy 会话投影；真实数据接入后需复跑同一通道 B 判据。
5. **观感/体感未判**：布局重叠、可读性、动画节流、near 默认焦点策略等属人类活测；本叶只做 DOM/文本/计数机判。
6. **错误态口径已锁定**：未知量显示 `—` / `不可判定`，禁止 `0` / `全部对象已展开` 伪成功；B-10 与 A-UI-15/16 双向钉住。
7. **未做**：GN-004 / 人类签收；W5 汇总；git 提交；spec/tasks/checklist 未改。

---

## 七、证据清单

| 文件 | 内容 |
|---|---|
| `channel_a.json` | 通道 A 全量 checks（67/67）、源一致性、结构、审计、UI 运行时（含 safe-entry）、复跑、红先证、受保护树、**observability（无窗探针 + 网络计数/进程审计）**、**declared_only / counts** |
| `channel_b.json` | 通道 B 全量 checks（22/22）、13 案观测（含错误态 `—/不可判定`）、截图索引、自检、性能、未执行 |
| `red_first.json` | A/B 合并红先证（42 案；`instrument_ok` 与 `green_failures` 分列） |
| `selfcheck.json` | 器械自检合并（A 重建/复跑/受保护树/可观测 guard；B DOM/加载/请求/headless） |
| `perf.json` | A/B 性能与边界（负载敏感） |
| `verdict.json` | 叶级判读：A/B 全绿；`counts`（67 机器 + 2 declared-only）；`resolved_findings`；live 未执行 |
| `tmp/snapshots/*.json` | 对抗快照变体（empty / missing_meta / unknown_view / missing_root / huge_omitted / bad_json） |
| `tmp/shots/*.jpg` | 20 张真实 DOM 截图 |
| `tmp/reuse/**` | H-08/H-09/H-10 复跑副本与产出（源证据未改） |
| `tmp/protected_tree_audit*.json` | 7 棵受保护树前后哈希 |
| `tools/run_h11_a.py` / `tools/ui_contract.mjs` / `tools/run_h11_b.py` / `tools/merge_evidence.py` / `tools/h11_common.py` | 可复跑 harness |

### 复跑（单命令，均 <5 min）

```powershell
python test_reports/f37/hsg/h11/tools/run_h11_a.py    # 67/67 机器 + 2 declared-only；29/29 红先证
python test_reports/f37/hsg/h11/tools/run_h11_b.py    # 22/22 机器 + 2 declared-only；13/13 红先证
python test_reports/f37/hsg/h11/tools/merge_evidence.py
```
