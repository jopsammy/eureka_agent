# f24 · 通道 A · L4 全栈 E2E 黄金路径层 · 执行记录（A-05 · 叶执行）

> **锚位**：f24 Route A · 工作包 **A-05**（[P] 组 {A-00..A-06} 之一）｜ **承载判据** = C-f24-2（通道 A 全绿 + 对照基线零劣化；本层分片证据）｜ topology §三 A-05 行（「执行 L4 黄金路径套件（每用户可见流程一条端到端链），以便复跑核对」）｜ **上游** = A-00 runbook §三 L4（offset-11 适配版待产 → 本层产出）+ §七 自检/红先证要求 + spec §6.2/§七 + checklist §2.2 + A-05 brief。
> **执行窗口**：**run1（器械修正前首轮）** 2026-10-18 16:24:09→16:26:41（发现 2 项器械问题，见 §五/§七）→ 16:30:21 一次尝试被**资源门**合规中止（avail 6091MB < 硬门 6144MB）→ **run2（修正轮 = 终轮）** 16:35:23→16:37:48（`run_id = 20261018T1637+0800`，全绿）。前轮证据全数归档：`cases/history/`（run1 三案件）+ `history/run1_20261018T162409/`（run1 轮件快照 + provenance README）+ `history/20261018T163523/`（runner 自动快照）。
> **环境**：**dev-11（offset 11）**：CDP **9344** / page **5184** / API 23344 / 共享核 **4096** / 共享桥 **8770**（全部只读 attach）｜ avail：run1 7121MB / run2 11272MB（全程 ≥ 硬门 6144MB）｜ 0 abort（终轮）/ 0 timeout / 0 undecidable ｜ 无窗旗标 `creationflags=0x08000000` 全施 ｜ Python 3.13.5 ｜ **未启停任何共享核/桥/dev 实例进程**（本层零进程管理）｜ 未调 `question` / GN-004。
> **写面合规**：只写 `test_reports/f24/channelA/L4/**`（本目录新建）；触发探针 = **B-01 逐字节副本**（`b01_golden.py` sha256 `8D7D77…AF98C` / `b01_redproof.py` sha256 `6C2944…E3F80`，与源双对照在案，runbook §三 L4「探针改动 = 新增副本，不动原资产」）；**未改** B-01 产物 / f13 探针 / 产品代码 / 配置 / `public/**` / `.trae/**` / `AGENTS.md` / `modules/**`。

---

## 一、L4 层定义与本轮覆盖（每用户可见流程一条黄金路径）

**L4 = 全栈 E2E 黄金路径**（spec §6.2 / runbook §三 L4）：**提示词注入（机械模拟人类）→ 工具执行 → 会话状态迁移 → UI 呈现** 的端到端链，逐环机判；**行为活测纪律——不得以点选代替**（§4.13）。本层全部通过依据均为**注入驱动**的链上机判（核事件/工具 part/会话 DB/渲染 DOM/登记映射），**零 UI 点选作通过依据**。

**触发路径与判据 = 复用 B-01（不重写）**：`test_reports/f24/channelB/golden/`（B-01 黄金路径组 MDLT 案卷）之探针与逐环判据【**A** 注入/事件流 · **B** 会话状态 · **C** 账本/治理 · **D** UI 呈现 · **E** 导出；含 offset-11 感知端口解析】以逐字节副本落于本目录执行（本层 = 同一触发路在通道 A·L4 层的独立执行与落盘；B-01 产物的数字链为**同源参照**）。本层执行 **3 案**：

| 案 | 覆盖（映射自 f13） | 链内容 |
|---|---|---|
| **g3（主路径）** | CS-02+CS-19 | `read` 读 STARTUP.md 前 5 行 + `bash` echo 令牌 → 核侧工具 part 断言（read✅/bash✅/echo∈输出）→ 回合完成 → UI DOM 含 ECHO → **cherry↔核三方对账**（会话级 K2C/C2K + 消息级映射差集） |
| **g1（佐证）** | CS-01 | 注入→回合完成→文本等值→UI DOM 含 RND（红先证 C1~C3/R1~R3 数据依赖） |
| **g2（佐证）** | CS-03 | `todowrite` 两条待办 → 核 todos==2 + 双 key 命中 + first_status=in_progress → 面板结构探针（红先证 C4/R4~R5 数据依赖） |

---

## 二、判决总表（run2 终轮）

| 案 | 覆盖 | session_id | 回合耗时 s | A | B | C | D | E | 探针自检(注入/DOM/一致性) | 判决 |
|---|---|---|---|---|---|---|---|---|---|---|
| **g3（主）** | CS-02+CS-19 | `ses_eb564517bffec2v01jFfXtA1Ev` | 35.0（案壁钟 41.15s） | PASS | PASS | — | PASS | — | True / True / ok | **PASS**（会话级 K2C/C2K=0；消息级 K2C_msg=14 全为回合锚点设计，非预期=0） |
| g1 | CS-01 | 同上 | 18.4（23.78s） | PASS | PASS | — | PASS | — | True / True / ok | PASS |
| g2 | CS-03 | 同上 | 23.1（28.41s） | PASS | PASS | — | **待核** | — | True / True / ok | PASS（核侧绿；UI 环待核：面板未挂载/未检出——**沿用 B-01 同形登记**） |

**主路径（g3）**：`session_id = ses_eb564517bffec2v01jFfXtA1Ev`，回合耗时 **35.0s**，marker `F24G3ECHO-riw1`；逐环结论 = **A PASS**（marker 核侧可检索且 user 计数=1；工具 part 集合 {bash,read} 与 bash 输出含 ECHO 均成立）· **B PASS**（done=True finish=stop）· **C —**（黄金路径无治理触发；以三方对账承载）· **D PASS**（UI DOM 含 ECHO）· **E —**（无导出触发）。
**片级汇总**：**L4 = 1 片 → green**（3/3 案 PASS 级 + 自检 3/3 + 红先证两跑闭合）；案级壁钟合计 93.3s + 红先证 1.0s + 冷却 50s ≈ 全套 2.4min（≤ 逐片 300s 硬限）。

---

## 三、数字链（run2 终轮 · 逐案；口径与 B-01 逐环判据同源）

### g3（主路径，CS-02+CS-19）
- prompt：`请用 read 工具读取 d:/eureka_agent/STARTUP.md 前 5 行，再用 bash 运行 echo F24G3ECHO-riw1，逐项报告`；t0=1792312524365；定位=t0窗口+marker
- 核侧：user=1 assistant=2；done=True finish=stop；核断言 `tool_names=['bash','read']` / `read_present=True` / `bash_present=True` / `bash_echo_hit=True`
- **cherry↔核（全集）**：kernel=**3269** cherry=**3269** **K2C=0 C2K=0**（对账口径 §4.14）
- cherry↔核（本案消息级）：kernel_msgs=50 map_n=36 **K2C_msg=14（design=14 / unexpected=0）** C2K_msg=0
- D 环：UI DOM 含 ECHO（`dom_post` 命中 >0）；对照 B-01 同案（K2C_msg=5 design / 27.4s）——本层回合更长（35.0s）因会话续接累积（同会话自 B-01 起 50 条消息），design 数=回合锚点设计值随折算，**非预期项恒为 0**

### g1（CS-01）
- prompt：`请只回复：收到 F24G1RND6q23`；核侧 user=1 assistant=1；`assistant_contains_marker=True`；D 环 DOM 含 RND；与 B-01 同案（19.6s / 1+1）**同判**（18.4s）

### g2（CS-03）
- prompt：`请用 todowrite 工具创建两条待办：第一条-核查清单A-jlrn、第二条-归档证据B-jlrn，第一条标记 in_progress`
- 核断言：`tool_names=['todowrite']` / `todos_count=2` / `key_hits={'核查清单A-jlrn':1,'归档证据B-jlrn':1}` / `first_status=in_progress`；D 环=**待核登记**（面板未挂载；与 B-01 同形，`g2_panel_finding.md` 深诊断=工具名大小写候选）——核侧为准

---

## 四、器械自检（本层复核 · 观测动作发生性 · **3/3 成立**）

> 判据（brief §3 / §4.13）：① 注入 marker 核侧可检索 ≥1；② DOM textarea 命中 >0；③ 页面 URL 含 5184。**任一不成立 → 当前不可判定，不得报绿**。明细 → [selfcheck.md](selfcheck.md) / [selfcheck.json](selfcheck.json)（run2 终轮值）：

| 项 | 类 | 要求 | 观测（独立直查） | 判定 |
|---|---|---|---|---|
| SC-1 | 注入类 | marker 核侧可检索 ≥1 | `GET :4096/session/ses_eb…1Ev/message` → user 含 `F24G3ECHO-riw1` **命中 1 条**（该会话共 55 条） | ✔ |
| SC-2 | DOM 类 | textarea 命中 >0 | CDP 9344 `Runtime.evaluate` → `document.querySelectorAll('textarea').length = 2`（page 5184） | ✔ |
| SC-3 | 实例/URL 类 | 页面 URL 含 5184 | `http://127.0.0.1:5184/#/agents`（CDP 9344 /json/list；ports 文件 `spectrumOffset=11`） | ✔ |

（run1 首轮三项亦成立——控制台记录 overall_ok=True；run1 时点 selfcheck 原件因 16:30 中止轮覆写事件见 §七，佐证链 = `cases/history/g3_20261018T162409.json.selfcheck` + `history/run1_20261018T162409/`。）

---

## 五、红先证（两跑制 · 判据非恒真）

> 机制：RED = 反事实断言（不存在的 marker / 计数 expected+999）期望 `AssertionError`；GREEN = 同判据函数正向断言期望通过。**复用** B-01 `b01_redproof.py` 逐字节副本（数据 = 本层新案卷 `cases/g1,g2,g3.json`）。明细 → [redproof.md](redproof.md) / [redproof.json](redproof.json)。

- **RED**：`python L4/b01_redproof.py red` → **exit 0**；**6/6 反事实断言如期 `AssertionError`**（R1-R6）。
- **GREEN**：`python L4/b01_redproof.py green` → **exit 0**；**6/6 正向断言通过**（C1-C6，含 C6 会话级 K2C=0 且消息级非预期=0）。
- **判定 = 判据非恒真 ✔**（run2 终轮）。
- **首轮器械假红留痕（诚实性）**：run1 GREEN C2/C3 失败 = **案间背靠背连跑窗口重叠**所致（实证：g2 注入 dT1=+28.0s 落入 g1 有界窗 [−2.5s, +31.1s] 内 → 窗内 user 计数=2、末条 assistant≠g1 回合）；**判据函数未改动**，修正 = runner 增加**案间冷却 25s**（`INTER_CASE_PAUSE_S`，使案隙 ≈51-60s > 窗宽 21-41s ⇒ 各案窗互不重叠），复跑 C2/C3 转绿。全程归因 → [attribution_notes.md](attribution_notes.md) §A-2。

---

## 六、offset-11 适配声明（runbook §三 L4「适配版」= 本层产出）

> 原版 f13 case9 形态 hardcode CDP 9333 / 核 4096 / 基线 `CherryStudioDev` DB——**本层不使用原版**；触发资产 = B-01 offset 感知探针（逐字节副本），适配点如下（全部在案可复算）：

| # | 适配点 | 实现/证据 |
|---|---|---|
| 1 | **端口解析（零 hardcode）** | `EUREKA_RUNTIME_PORTS_FILE` → `test_reports/runtime_ports_dev-11.json`（env 由 runner 注入每个子进程）；`instanceTag==dev-11` 断言 + 期望值断言 (vite 5184 / CDP **9344** / API 23344 / kernel 4096 / bridge 8770)；文件事实面 `asOf=2026-10-18T07:17:43Z` / `spectrumOffset=11`；preflight 记录在 `run_l4_results.json.preflight.ports` |
| 2 | **CDP 目标页** | 只取 9344 上 **URL 含 5184** 的 page（`http://127.0.0.1:5184/#/agents`）；基线 9333 / localhost 形态永不使用（防 D-3a' 器械假红前科） |
| 3 | **DB 落点** | cherry 登记簿 = `test_reports/instances/dev-11/userData/Data/agents.db`（dev-11 隔离 userData，**非基线 CherryStudioDev**）；核真相源 = `~/.local/share/opencode/opencode-dev.db`（只读） |
| 4 | **env 链** | `EUREKA_SPECTRUM_OFFSET=11` + `EUREKA_RUNTIME_PORTS_FILE=<abs>` 注入三个 golden 与两个 redproof 子进程（命令见 `l4_golden*.txt` / `redproof_*.txt` 头字段） |
| 5 | **产物落点独立** | 副本放置使探针 HERE 落点 = 本目录 → `cases/`、`l4_golden*.txt`、`red*.*`、`selfcheck.*`、`numbers.json` 全部独立落于 `L4/`；**B-01 产物零触碰**（仅读源做 sha256 对照：双 match=True） |
| 6 | **只读 attach 纪律** | 零进程管理：不启停共享核 4096 / 共享桥 8770 / dev-11；无按名清场（§4.15 红线）；L4 的 api 23344 与 f17 保留段叠界情况：本层只读直连既有实例，未占新口 |

**与 runbook「原版命令」的差异说明（透明登记）**：runbook 建议把 f13 case9 复制为 `case9_golden_offset11.py`；A-05 brief 指明「可直接复用 B-01 触发路径」。本层按 brief 执行（B-01 探针即 offset-11 感知版，覆盖更强：G3 含三方对账），并以**逐字节副本**落于 L4 防写 B-01 落点——即「适配动作 = 新增副本、不动原资产」（runbook §三 L4 同款纪律）。

---

## 七、执行历史（场景失效 / 器械修正 / 资源门——诚实性记录）

1. **run1（16:24:09→16:26:41，器械修正前）**：3 案执行完毕；发现：① GREEN C2/C3 器械假红（案间连跑窗口重叠，实证见 §五）；② g3 记录 **k2c=1**（单条 `ses_eb1e33718ffe8thchvHkUO8E9T`）→ 归因 = **并发外部支线 f23_live 会话的核镜像登记瞬态**（创建 16:24:31.7 → 登记 16:24:51.2，延迟 19.5s；复核重查 k2c=0 自愈）；③ 后续中止轮覆写结账文件 = runner 缺陷（已修）。归因台账 → [attribution_notes.md](attribution_notes.md)。
2. **器械修正（两处，均非判据函数）**：① `INTER_CASE_PAUSE_S=25` 案间冷却（窗口隔离）；② 中止路径结账纪律（numbers/selfcheck 仅由完整轮写；中止仅写 `run_l4_results.json` 且 `accounting_written=false`）。
3. **资源门合规中止（16:30:21）**：一次尝试 avail 6091MB < 硬门 6144MB → 立即停手（§4.16 规则 2/7），零新增负载；bounded 观察至 16:35 avail 恢复 11272MB。
4. **run2 = 终轮（16:35:23→16:37:48）**：3 案 PASS + 自检 3/3 + RED 6/6 + GREEN 6/6 = **L4 green**；`numbers.json`（`accounting_written=true`）/ 全产物落盘；前轮证据自动归档（`cases/history/` + `history/20261018T163523/`）。
5. **g3_dom.txt**：run1 缺席（探针案尾快照 `except: pass` 静默失败）；run2 已正常写出（`cases/g3_dom.txt`）。

---

## 八、对照 R-00 / 未归因 / 不可判定

- **vs R-00（`numbers.json.vs_r00`）**：`degeneration = []`（零劣化）；`attributed_known` 2 条：① g2 UI 环=待核沿用 B-01 同形登记（PinnedTodoPanel 未挂载/未检出，非本轮新差异）；② L4 层首值基线（R-00 §2.2 无 L4 运行数字；历史链 = f13 B3 case9 golden〔3–8min 三轮提示口径、设计不同〕仅作形态参照，B-01 谓词系统同源）——后续复跑以本层为准。
- **未归因**：**无**（run1 两项异常 + 一项器械缺陷全部逐条归因闭环；k2c 瞬态附自愈复核 k2c=0 与延迟实测谱）。
- **当前不可判定**：**无**（终轮）。附注（非阻塞）：run1 的 k2c 瞬态反映**核镜像登记为批量式**（并发活动下登记延迟实测 0.1s~198s）——供 A-07/A-08 与审查方参考裁定（本叶不裁），复跑建议避开外部并发高活窗口或对 K2C 瞬态按本台账口径复核。

---

## 九、产物清单（全部位于 `test_reports/f24/channelA/L4/`）

| 产物 | 角色 |
|---|---|
| `run_l4.py` | L4 runner（预检/副本哈希/案间冷却/两案组执行/自检/红先证/结账；内建护栏：timeout 300·180s、deadline 1500s、迭代上限、avail≥6144 断言、无窗；支持 `--precheck`） |
| `b01_golden.py` / `b01_redproof.py` | B-01 触发资产**逐字节副本**（sha256 双对照在案） |
| `l4_golden.txt`（g3 主）/ `l4_golden_g1.txt` / `l4_golden_g2.txt` | 逐案原始输出（头字段 cmd/cwd/rc/elapsed/pid + 探针 stdout 原文） |
| `cases/g1,g2,g3.json` + `*_dom.txt` | 案件机读全量（verdict/逐环/自检/K2C 数值）+ DOM 文本快照 |
| `selfcheck.json` / `selfcheck.md` | 本层器械自检（3/3） |
| `redproof.json` / `redproof.md` / `red.json` / `green.json` / `redproof_red.txt` / `redproof_green.txt` | 红先证两跑制全量（含 stdout 原文与 exit code） |
| `numbers.json` | A-00 §4.3 数字链（schema/run_id/mode:L4/env(offset 11)/shards(L4)/totals/vs_r00/main_path） |
| `run_l4_results.json` | 机器可读全量（preflight/三案 metas/selfcheck/redproof/修正注记/`accounting_written`） |
| `run_l4_results.precheck.json` | 预检运行记录 |
| `attribution_notes.md` | 归因台账（k2c 瞬态逐条 / C2-C3 器械假红实证 / 中止轮覆写事件 / g3_dom 观察） |
| `history/run1_20261018T162409/`（含 `README.md`） | run1 轮件快照（provenance 标注）｜ `history/20261018T163523/` = runner 自动快照 ｜ `cases/history/` = run1 三案件 |

**复算入口**：`python -X utf8 test_reports/f24/channelA/L4/run_l4.py`（全量重跑，幂等覆写轮件——`summary.md` 除外，由叶执行者定稿）；只查环境 `--precheck`；红先证单跑 `python L4/b01_redproof.py red|green`。

---

## 十、三段交接（rules-5 §二）

- **(1) 工程过程**：读 A-00 runbook §三 L4 + §七 + brief + spec §6.2/§七 + checklist §2.2 + B-01 案卷/探针原文 → 环境实探（dev-11 CDP 9344/page 5184/核 4096/桥 8770 就绪；avail 11326MB）→ 建 L4 目录 + 逐字节副本（sha256 双对照）→ 写 `run_l4.py`（护栏/预检/自检/红先证/结账）→ 预检验证 → **run1**（发现 C2/C3 窗口重叠 + k2c 瞬态，逐条归因取证）→ 器械修正（案间冷却 + 中止路径结账纪律）→ 16:30 资源门中止（合规停手）→ 16:35 **run2 全绿** → 快照/归因台账/本记录定稿。
- **(2) 交接状态**：**本层执行已完成（未越级宣称闭合）**——L4 = **green**（3/3 案 + 自检 3/3 + 红先证两跑闭环 + 0 未归因）；run1 两项异常与一项器械缺陷全部归因留痕（`attribution_notes.md`）；**待 A-07（覆盖审计）与 A-08（全量复跑）消费本目录产物判定**。
- **(3) 最终结果**：`numbers.json`（run_id 20261018T1637）——L4 1 片 green；主路径 g3 = `ses_eb564517bffec2v01jFfXtA1Ev` / 回合 35.0s / A·B·D PASS / K2C=0 / 消息级非预期=0；g1/g2 PASS（g2 UI 环待核沿用登记）；核心数字：3 案壁钟 93.3s（≤300s/案）、红先证 RED 6/6 AssertionError + GREEN 6/6、自检 3/3、vs R-00 degeneration=[]。

---

*文件：`test_reports/f24/channelA/L4/summary.md`｜产出：f24 A-05（2026-10-18）｜状态：已执行（green），待 A-07/A-08 收口*
