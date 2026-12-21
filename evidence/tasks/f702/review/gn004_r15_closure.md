# GN-004 独立观察记录 · F702 面-A · R15 收口复核（round8 A0 + round9/R16 clean 臂）

- 观察者：GN-004 独立观察者（无知之幕；唯一相位 = 咨询，**不授权 / 不闭合 / 不发放"通过"**）
- 时间：2026-11-25 断面
- 工程根：`D:\eureka_agent`
- 性质：**纯只读**复算 + 独立重算；除本文件外未写任何被观察产物、未改代码、未起实例、未重启共享核/桥、未做无界循环。
- 落盘：本文件为唯一写（`test_reports/f702/review/gn004_r15_closure.md`）。
- 元纪律：本轮第一动作已加载 `G0-zero-mask-meta-discipline-ritual`；结论对象为他人自建产物/指标 → 走独立复算，不采信二手摘要，不给结论之外的授权语义。

---

## 1. 审查对象

F702 面-A「0-01 R15 收口」的两批证据是否足以支撑 R15 收口：重点查 **假闭合 / 计数自洽 / 实例独立性 / 三值滥用**。
对象 = `test_reports/f702/r15/round8/**`（A0，单隔离实例）与 `test_reports/f702/r15/round9/r16/**`（clean 臂 4 实例），以及 `CLOSURE_DRAFT.md` 的自述口径、清理白名单、代码改动面。

## 2. 读取实体（独立读取原文，非摘要）

| # | 对象 | 已独立读取/复算的证据源 |
|---|---|---|
| ① | round8 汇总 | `round8/RESULT.json`、`round8/STATUS_REPORT.md`、`round8/mine.py`、`round8/finalize.py`、`round8/ps_before.json`、`round8/ps_after.json`、`round8/pids_whitelist.json`、`round8/pids_whitelist_final.json` |
| ② | round8 逐案原始 | **`harness/round8_run/cases/c*/{case.json,truth.json,frames.jsonl}`**（mine.py 的真实数据源；round8 目录本身不含 cases）——29 个 case 目录 |
| ③ | round9/R16 汇总 | `round9/r16/{prereg.json,RESULT.json,REPORT.html}`、`round9/r16/mine_r16.py`、`round9/STATUS_REPORT.md` |
| ④ | round9/R16 逐案原始 | `round9/r16/inst{1..4}/cases/c*/case.json`（含未入选项）、各 `inst*/kernel-data/{truth_eureka.db,kernel_pid.json}`、`inst*/gate/ownership.json`、`inst*/cleanup.json`、`inst1/INSTANCE.json`、`inst*/preflight.json` |
| ⑤ | 清理/外来进程 | `round9/ps_before_round9.json`、`round9/ps_after_round9.json`；各 inst cleanup；round8 ps/whitelist |
| ⑥ | 收口草稿 | `CLOSURE_DRAFT.md` |
| ⑦ | 代码改动面 | `_snapshot_pre/MANIFEST.json` + `EurekaAgentService.ts.pre` + `EurekaAgentService.w2BusyPush.test.ts.pre`；现文件 sha256；`git diff --no-index`；cherry `src/main` mtime 扫描 |
| ⑧ | 判据原文 | `.trae/specs/r15-stop-scope-identity/{spec.md,checklist.md}`（A-1/A-2/A-3、R16 门槛、`STOP_BUSY_MIRROR_MAX_AGE_MS=1200`） |

> 复算脚本（临时、只读）：`%TEMP%\gn004_recompute.py` / `gn004_a1.py` / `gn004_metrics{8}.py` / `gn004_dbs.py` / `gn004_sess.py`。

---

## 3. A. 逐项复算与一致性判定

### 3.1 round8（A0，单隔离实例）— 数字可复现，诚实标注

从 `harness/round8_run/cases/c*/case.json` 逐案重算（不采信 `--aggregate`）：

| 指标 | 声称（RESULT.json） | 独立复算 | 判定 |
|---|---|---|---|
| n_attempted / n_valid | 28 / 22 | case.json 目录 29（c01–c28 + c30）/ valid **22** | 一致（c30 为 A1 instrument-OFF 对照，mine.py 于 15:47 跑时 c30 尚未生成 15:50；不引入有效样本） |
| post_idle p50/p95/max/min | 29.0 / 55.8 / 62.0 / 11.0 | **29.0 / 55.8 / 62.0 / 11.0** | **逐字节一致** |
| branch | fresh-confirm 22 | fresh-confirm 22 | 一致 |
| age min/max / n≥1200 | 21 / 85 / 0 | 21 / 85 / 0 | 一致 |
| A1 needle/frame/canon/dom | 22/22 各 | 22/22 各 | 一致 |
| durable_but_no_live | [] | [] | 一致 |

结论：round8 汇总数字与逐案原始**自洽**，且 STATUS/CLOSURE 明确写 "R16 NOT met（单实例、无分臂、>6/instance、无 HTML）"——**未冒充 R16**，诚实。

### 3.2 round9/R16 clean 臂 — 汇总 24 可复现，但 **"4×≤6" 与实际证据矛盾（关键）**

按 `mine_r16.py` 的入选集合（inst1 c20–c25 + inst2/3/4 c01–c06）逐案重算：

| 指标 | 声称 | 独立复算 | 判定 |
|---|---|---|---|
| n_valid / n_attempted | 24 / 24 | 入选集合 24 / 24 | 数字本身可复现 |
| post_idle p50/p95/max/min | 34.5 / 67.1 / 70.0 / 8.0 | **34.5 / 67.1 / 70.0 / 8.0** | 一致 |
| branch / age max | fresh-confirm 24 / 84 | 24 / 84 | 一致 |
| A1 needle/frame/canon/dom | 24/24 各 | 24/24 各 | 一致 |

**但"每实例 ≤6 例"不成立（独立证据，非仅 case 目录数）**：

- `inst1/cases` 实际含 **16 个 case 目录**：`c01–c08`（instrument-OFF，poll_results=[]、mirror_probes_n=0 → valid=False）+ `c20–c27`（instrument-ON）。
- 其中 **c26、c27 为 valid=True**（post_idle 16.0 / 7.0），被排除在 RESULT 之外；`inst1/INSTANCE.json` 自述 "valid c20-c25(6 official)+c26,c27(**overflow**)"。
- **内核真值交叉验证**（独立于 case 目录）：`inst1/kernel-data/truth_eureka.db` = total_events **246**、distinct aggregate **32**、`session.terminal` **32**、`message.user` **32**；而 inst2/3/4 各 = 91/94/93 events、12 aggregate、12 terminal、12 user。
  ⇒ inst1 实际处理 **16 例 × 2 会话 = 32**，inst2/3/4 各 **6 例 × 2 = 12**。**inst1 远超「≤6 例/实例」**（即便只算 instrument-ON 阶段也是 **8 valid > 6**）。
- 故：`RESULT.json` 的 `n_attempted=24` 与 `per_instance.inst1.n_cases=6` 是**入选择后计数**，不是实际执行计数（实际 case 目录 34、inst1 真实 16）；`REPORT.html` 亦只呈现入选 24，未披露 overflow。
- 全部 case（含 c26/c27、排除 8 个 instrument-OFF 无效）重算：**n=26 valid，p95 66.5 / max 70**（仍 <100）。即**入选对 A-3 结论无方向性影响（甚至入选更保守：被排除值更低）**，但**对"≤6/实例"这一 R16 子门是实的违反**。

> 判定：**A-3/A-1/A-2 的方向不被推翻**；但 **R16「≤6 例/实例」子门未达**，且 RESULT/REPORT 的计数与 CLOSURE 附录"4 实例 × ≤6 = n=24 / ≤6 例具备 PASS 证据"**与原始证据矛盾** → 见 §5 SOFT_BLOCK。

### 3.3 p95 的位置与极值敏感度（问题 b 的数字底）

- round8 n=22 排序：`[11,12,13,14,16,25,27,27,28,28,28,30,31,34,36,36,38,42,50,52,56,62]`；线性 p95：k=(22−1)·0.95=**19.95** → v[19]=52,v[20]=56 → **55.8**；nearest-rank(ceil(.95·22)−1=20)=**56**；max=**62**。
- round9 n=24 排序：`[8,21,22,23,27,27,28,29,29,31,34,34,35,36,36,38,43,47,49,57,60,62,68,70]`；k=23·0.95=**21.85** → v[21]=62,v[22]=68 → **67.1**；nearest-rank=**68**；max=**70**。
- 结论：n≈22–24 时"p95"实为**第 2 大左右的次序统计量**（两项驱动），但**极值不离散**（round8 top = 62/56/52/50/42；round9 top = 70/68/62/60/57），且 **max 62 / 70 均 <100**。⇒ "p95≤100"**不是被单一离群值撑出来的**；更稳的表述是"**全样本 max 62（round8）/ 70（round9），全 <100**"。

### 3.4 A-1 用更强证据独立复核（问题 d 的底）

producer 的 A1 用 **needle_found（= `message.user` 含 nonce 的行数）** 充当"durable"，这其实是**注入提示已落核 "user message"**，**不是 terminal 事件**（`run_e14_r5.py:791-798`）。逐案 `truth.json` 另含 `truth.terminal`（`session.terminal`）——独立复核：

- round8：22/22 valid 案例 `truth.terminal` **存在**；frame=True 22/22；canon>0 22/22；dom>0 22/22。
- round9：24/24 入选（及 26/26 全部 valid）`truth.terminal` **存在**；四路同 100%。

⇒ 若用"**kernel session.terminal 存在** + live frame emitted + canonical 发出 + dom>0"，A-1 的单停**送达链**证据**比 producer 自己引用的更强**（他们用 needle 而非 terminal，属**指标错标/偏弱**，非伪造）。但仍**不等于** A-1 全契约（见 §6.d）。

### 3.5 A-2 的语义与"年龄"循环性（问题 c 的底）

- 代码事实（`EurekaAgentService.ts:4577-4623`）：`age = Date.now() − kernelBusyMirror.seededAt` = **mirror 种子年龄**，非 run/会话年龄；`fresh-confirm` 当且仅当 `fresh===true && mirrorAuthoritative`，而 `mirrorAuthoritative = STOP_BUSY_PUSH_ENABLED && ready && age <= STOP_BUSY_MIRROR_MAX_AGE_MS(1200)`（`spec.md:129` 亦记 1200）。
- 因此 **`branch=fresh-confirm ⇒ age<1200` 近乎定义蕴含**：据"age<1200"证明"解锁不来自 age≥1200"是**循环/同义**，不构成独立证据。
- **承载证据应是 branch 本身**：settlement probe = `fresh-confirm`（走 `?fresh=1` coalesced **真实核**快照并返回），且逐案 `poll_results` 末项 = `false`（确认拍判非 busy）→ **确由 fresh 核确认清 busy，而非过期 fallback 清 busy**。数据中 fallback / fallback-fresh / fresh-unknown = 0，支持 A-2 的机制面。

⇒ A-2 **机制成立**，但**证据写法（age<1200）应改写为"branch=fresh-confirm + 末拍 false + 零 fallback/fresh-unknown"**，否则有循环论证之嫌。

### 3.6 post_idle 是窄口径指标（需向读者点明）

同一批 case 的其它时延（独立复算，valid 样本）：

| 指标 | round8 n=22 p50/p95/max | round9 n=24 p50/p95/max |
|---|---|---|
| **post_idle（A-3 口径）** | 29.0 / 55.8 / 62.0 | 34.5 / 67.1 / 70.0 |
| A_main | 65.7 / **111.8** / 114.8 | 77.8 / **116.8** / 123.3 |
| B_render | 108.7 / 153.4 / 164.4 | 115.8 / 139.9 / 170.8 |
| D_DOM | 26.4 / 34.1 / 41.4 | 27.6 / 35.4 / 40.0 |
| **D_total** | 179.2 / **241.2** / 248.7 | 186.6 / **249.0** / 261.9 |

`post_idle = t_frame_emit − first_confirm_poll_end`，且 `t_frame_emit` 是**主进程**时间戳（`run_e14_r5.py:951-955` 注释明示 renderer long task 不在该窗口）。⇒ **A-3 "p95≤100" 成立，但它是主进程窄口径**；用户可见的 D_total p95 ≈ 241–249ms、A_main p95 ≈ 112–117ms 仍 >100。这是**口径边界**（spec A-3 确实只定义 post_idle），不是伪造；但"R15 收口"的读者不可把 55–70ms 读成"端到端解锁 ≤100ms"。

### 3.7 实例独立性（问题 a 的事实底）

- **kernel 层干净**：4 个不同 kernel PID（15852 / 29052 / 33192 / 34536）、4 个不同 `truth_eureka.db`、4 个不同 `startedAt`（15:58 / 16:34 / 16:46 / 16:55）、event 计数与"从 0 起 + 每例 ~15 事件"吻合 ⇒ **4 次独立 boot、kernel DB fresh**。
- **renderer/userData 层不独立**：`prereg.json` 自述 "dev-64 userData 共享"；实查 `dev-64/userData/Data/agents.db` 的 `sessions` **457 行**（跨轮累积）。⇒ renderer 的 localStorage/IndexedDB/agents.db 在 4 实例间**共享且已暖**，只有 kernel 会话面是"冷"的。

### 3.8 清理与"零触碰外来进程"

- round8：`8772/6184`、`23333/10524` ps_before=ps_after **未变**；whitelist 为自 spawn PID 精确 kill，无正则/按名；`23334` 上轮 26900 由其清理，收尾出现 23334=5808 "external guardian respawn" 已**停手留残并上报**。诚实。
- round9：`8772/6184`、`23333/10524` ps_before=ps_after **未变**（零触碰核心成立）。但 `inst2/cleanup.json` `verdict=FAIL`：`kernel_stop` 记录 `port_free=false`、`live_owners.23334=[33692]` 残留、`residue` 列出**外来** bridge 13052(8772)/27944(24815) 未杀并记录——**如实标注 FAIL**，非静默。`23334` 起始 owner 5808（上一轮标注"external guardian respawn"）在 round9 收尾为 null，归属（自有 guardian vs 外来）**证据不足以定论**，标为观察项。

### 3.9 代码改动面（问题 e 的旁支）

- `cherry-studio-v1.9/src/main` 中 **mtime≥2026-11-25 的文件恰 2 个**：`…/services/EurekaAgentService.ts`（482140B，13:57:51）与 `…/services/__tests__/EurekaAgentService.w2BusyPush.test.ts`（19203B，13:57:28）。
- 与 `_snapshot_pre` 比对（git diff --no-index）：EurekaAgentService.ts **+51/−5**；test **+107/−1**。diff 内容为 R15 逻辑（`session.idle` 仅唤醒、`forceFreshFirstOnBusy`、stop 前 F4 fresh seed），与 spec 一致，未见越界改动。
- `ChildSessionCoordinator.ts` sha256 = `7CAA9BC8…` **与 pre 相等（未改）**。
- **限制（诚实）**：cherry 目录在 git 中为 **untracked（`?? cherry-studio-v1.9/`）**，`_snapshot_pre` 仅快照 4 个文件；故"只有这两处被改"由 **mtime 全量扫描（仅 2 个命中）+ 两文件 diff + 第三个快照文件 hash 相等**共同支持，属**强旁证**，但**无法对全部 cherry 文件做逐字节基线比对**（无全量基线）。另：`.trae/specs/s5-finalization/cherry-write-surface.md` 相对其 pre 已变（`AF61…→73BF…`，文档非代码）。

---

## 4. 三值判定（逐门，非"通过/不通过"授权）

| 门 | 三值 | 依据 |
|---|---|---|
| A-3（post_idle p95≤100，单臂 n≥21） | **已闭合（本批口径）** | round8 55.8 / round9 67.1；全样本 max 62/70<100；逐案复现 |
| A-2（停解锁不来自过期 fallback） | **已闭合（机制面）** | branch=fresh-confirm 24/24 + 末拍 false + 零 fallback；但证据写法需改（见 c） |
| A-1 送达面（单停） | **已闭合（单停、case 窗口级）** | truth.terminal 24/24 + live frame + canonical + dom；两回合/run 级复用**未测** |
| A-1 全契约（run 级复用/旧 run 不封新 run） | **未闭合** | 本批单停用例，CLOSURE 自认未单测 |
| R16 n≥21 / HTML | **已具证据** | 24 valid（或全量 26）；REPORT.html 存在 |
| R16 分臂（clean vs storm） | **未闭合** | storm arm = PENDING（无 storm/） |
| R16 ≤6 例/实例 | **未闭合（证据反对）** | inst1 = 16 例（8 valid + 8 OFF），truth DB 32 terminal；RESULT 以入选择 6 呈现 |
| R16 seq/attr 分落盘 | **未闭合** | 未做（CLOSURE 自认） |
| R16 独立复核 | **本文件即复核**（结论不闭合） | — |
| 整体 R15 | **未闭合（候选）** | CLOSURE 自称候选、未闭合；与观察一致 |

---

## 5. B. HARD BLOCK / SOFT_BLOCK

### HARD BLOCK：无

- 未见"宣称 R15 已闭合"的假闭合：`CLOSURE_DRAFT.md` 首行即"闭合**候选**，非闭合"，正文与汇总三值均写 **R15 整体=未闭合 / R16 未达**。
- 关键产物存在且**数字可独立复现**（round8 四数逐字节一致；round9 入选 24 一致）。

### SOFT_BLOCK（1 项，须送达人类裁定）— **SB-B（声称与实体证据矛盾，限子门）**

- **对象**：`CLOSURE_DRAFT.md` 附录第 48 行 "4 实例 × **≤6 例** = n=24 valid" 与第 51 行 "clean-arm 分（n≥21/**≤6例**/HTML）= **具备 PASS 证据**"；`RESULT.json` `n_attempted=24` / `per_instance.inst1.n_cases=6`；`REPORT.html` 仅呈现入选 24。
- **矛盾证据**：
  1. `inst1/cases` 实含 **16** 个 case（c01–c08 OFF + c20–c27 ON），其中 **c26/c27 为 valid 但被排除**；`INSTANCE.json` 自承 "overflow"。
  2. `inst1` 内核真值 `truth_eureka.db`：`session.terminal=32`、distinct aggregate **32**（=16 例×2 会话），而 inst2/3/4 各 **12**（=6×2）。⇒ inst1 实际 **16 例**，**远超 ≤6**。
  3. `prereg.json` 自身 `go_no_go.go = ">=21 valid across **<=6/instance** ..."`——即按**自定 GO 条件**，≤6 未满足。
- **影响范围（诚实的边界）**：**不推翻 A-3/A-1/A-2 方向**（含被排除值后 n=26、p95 66.5、max 70，仍<100）；**仅推翻"≤6 例/实例"子门与 `n_attempted` 计数口径**，且 CLOSURE 正文(R16 未闭合) 与附录(≤6 具备PASS证据)**自相矛盾**。
- **建议（交人类）**：(i) 附录"≤6 例 PASS 证据"改为"**≤6 未达：inst1 16 例 / 8 valid**"，或 (ii) 另跑一轮每实例严格 ≤6 且记录 attempt 数（含 OFF/OFF 试跑与 overflow）后重述；`RESULT` 增加 `attempted_dirs / excluded_valid` 字段暴露 overflow。

### 观察项（非 SOFT_BLOCK，送达即可）

1. **A1 指标错标**：producer 用 `needle_found`(message.user) 冒充"durable"，应改用已有 `truth.terminal`（本复核已证 22/22、24/24 存在，结论反而更强）。
2. **A-2 循环表述**：以"age<1200"证明"非 age 解锁"是定义蕴含，应改以 branch=fresh-confirm + 末拍 false 为承载证据。
3. **A-3 窄口径**：post_idle 为主进程时间窗；D_total p95 ≈ 241–249ms、A_main p95 ≈ 112–117ms，勿误读为端到端 ≤100ms。
4. **prereg 未全程遵守**：prereg 声明 instrument ON 起跑，但 inst1 前 8 例（c01–c08）为 instrument-OFF（confirm_poll 缺失→invalid），有效 clean 臂实际 16:12 之后才开始；虽已丢弃无效样本，仍属执行偏离，应留痕。
5. **证据路径不精确**：CLOSURE 正文引 "round8/…/cases/cNN"，实际在 `harness/round8_run/cases/`；CLOSURE 第 48–49 行有 "ound9/" 文本截断。
6. **A1 键名歧义**：`RESULT.json` 同时有 `A1`（送达计数 22/22）与 `A1_run=PENDING`（instrument-OFF 对照），易被误读为自相矛盾，建议重命名（如 `A1_delivery` vs `A1_off_control`）。
7. **实例独立性受限**：renderer 共享 dev-64 userData（agents.db 457 会话）；"clean" 仅 kernel 会话面成立，renderer 是**暖且共享**的。
8. **清理**：inst2 cleanup verdict=FAIL（23334 残留 owner、外来 8772/24815 bridge 未杀）已如实记录；`23334` 起始 5808 的归属证据不足。

---

## 6. C. 对 a–e 的逐条回答

**a. 实例独立性够不够支撑 R16「≤6 例/实例」？会不会 renderer/localStorage 跨实例污染？**
- **kernel 层：够**（4 次独立 boot、独立 truth DB、独立 PID/startedAt、event 计数吻合）。
- **renderer 层：不够"冷"**（dev-64 userData 共享，agents.db 已有 457 会话）。这**不会**直接篡改 post_idle（该值取自主进程日志），但会**消除冷启动尾部**并让 B_render/D_DOM 处于暖态；对本 R16 意图（限制每实例会话累积以防 mirror/list 爆炸），kernel DB fresh 是相关轴，故机制上可接受——**但"≤6 例/实例"在 inst1 上被 16 例事实破坏**（与独立性是两个独立问题）。判定：**独立性部分成立（kernel 侧），≤6 子门不成立**。

**b. p95 是否被极值驱动？给排序后分位点。**
- 未由单一离群值驱动。round8：p95=**55.8**（v19=52→v20=56，k=19.95），max=62；round9：p95=**67.1**（v21=62→v22=68，k=21.85），max=70。top5 见 §3.3。因 **max 62/70 全 <100**，"p95≤100"对分位算法不敏感；诚实表述应为"**全样本 max<100**"。n≈22–24 的 p95 本质是"第 2 大"的量级，样本量偏小、尾部不可外推。

**c. A-2 判据是否真证明"停解锁不来自 ageMs≥1200"？有无循环论证？**
- **机制上成立，但当前"age<1200"写法循环**：age 是 **mirror 种子年龄**，而 fresh-confirm 的定义就要求 mirrorAuthoritative（age≤1200），故"fresh-confirm ⇒ age<1200"是定义蕴含。**独立判别力来自 branch=fresh-confirm（走 fresh=true 的真实核快照）+ 末拍 poll=false + 零 fallback/fresh-unknown**，这些才证明"由 fresh 核确认清 busy，而非过期 fallback"。**建议改写证据链**。

**d. A-1 四项(needle/live frame/canonical/dom)>0 是否等于"核发 terminal↔live 送达"端到端？缺什么？**
- 四项本身**各自不是** terminal 证明：`needle_found` 只是 user message 落核；`dom_hits` 是 needle 文本命中。
- 但补上 `truth.terminal`(session.terminal) 后，**单停链路（kernel 发 terminal → live frame emitted → canonical 发出 → DOM 渲染）在 case 窗口级成立**（22/22、24/24）。
- **仍缺**：(i) 帧/终端的 **id/seq 级对齐**（现为"同一 case 窗口内都发生"，未断言 emitted frame 的 terminal id == kernel terminal seq）；(ii) **两回合/run 级复用**、"旧 run 不封新 run"（本批单停，未测）；(iii) DOM 命中是 needle 而非 terminal 状态，属**推断**非直测。

**e. R16 门槛：storm 臂、seq/attr 分落盘、HTML 是否齐？缺项是否诚实标注？**
- **HTML：齐**（`round9/r16/REPORT.html`），但基于入选 24，未披露 overflow。
- **storm 臂：缺**（PENDING，无 storm/ 目录）——**诚实标注**（STATUS D、CLOSURE）。
- **seq/attr 分落盘：缺**——**诚实标注**（CLOSURE "未做"）。
- **≤6 例/实例：缺（证据反对）**——**未诚实标注**（RESULT/REPORT 以 6 呈现，CLOSURE 附录称"具备 PASS 证据"）→ **这是 e 的核心缺口**。
- **n≥21、fresh kernel DB/实例：齐**。

---

## 7. D. "R15 可收口"还缺什么（供主张者/人类，不构成授权）

1. **R16 ≤6 子门要么如实降格、要么重跑**：一轮"每实例严格 ≤6、记录全部 attempt（含 OFF/试跑/overflow）、RESULT 增 `attempted_dirs/excluded_valid`"；并消除 CLOSURE 正文与附录矛盾。
2. **storm 臂**：同实例预置 ≥100 会话后 ≤6 例，单独 `storm/`，与 clean 分臂不混算（CLOSURE 已认 PENDING）。
3. **seq/attr 分落盘**：按 R16 要求落盘。
4. **A-1 全契约**：补"两回合复用 / 旧 run 不封新 run / `(sessionId,runId)` 键"的逐帧 trace 实测（本批仅单停送达）。
5. **A-1/A-2 证据改口径**：A1 改用 `truth.terminal`；A2 改用 branch + 末拍，弃"age<1200"。
6. **独立 reviewer 之外的"实例冷启动"口径澄清**：若要声称 clean 冷启动，需处理 dev-64 userData 共享（agents.db 457）或明确"clean 仅指 kernel 会话面"。
7. 上述达成后，**R15 是否收口仍由主张者 + 人类裁决**；本观察**不发放通过**。

---

## 8. E. 元纪律自查

- □ 已显式加载 `G0-zero-mask-meta-discipline-ritual`，角色 = GN-004 独立观察（咨询相位），未自称主线程/未授权。
- □ 独立读取原文（非摘要）：round8 逐案 case.json/truth.json、round9 四实例逐案 + truth DB、prereg/RESULT/REPORT/CLOSURE、ps/whitelist/cleanup、代码 diff/快照、spec/checklist。
- □ 独立复算而非采信：p50/p95/max、branch/age、A1 四路 + `truth.terminal`、metrics 分布、实例 event/terminal 计数、文件 sha256/diff。
- □ 发现即证：**inst1 = 16 例**由 case 目录 + kernel truth DB（terminal 32 vs 12）双证；非仅一处推断。
- □ 未把"未能独立验证"伪装成结论：cherry 全量基线缺失、23334/5808 归属、D_DOM 暖态影响均已显式标注为限制/观察项。
- □ 只读边界：未改被观察产物、未起实例、未重启共享面、未无界循环；写仅限本文件。
- □ 三值：全文用 已闭合/未闭合/当前不可判定 与"具备证据（候选）"，未出现"通过"授权；整体 R15 = **未闭合（候选）**。
- □ 结论可被后续审查复现：复算脚本与命令均在 §2 列出，数字可重算。
