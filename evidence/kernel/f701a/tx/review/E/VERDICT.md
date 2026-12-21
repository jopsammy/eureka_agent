# F701-a TX · 独立复核叶 E —— FC-TX-2.3（真实崩溃窗口 + fencing 冲突）

- 复核对象：`test_reports/f701a/tx/tx2/run_tx2_3_crash.py` 及其两跑证据 `tx2/evidence/TX23-RUN-05|06/**`
- 复核角色：独立复核叶 E（只读产品/草案；唯一写面 `test_reports/f701a/tx/review/E/**`；未调用 question）
- 复核时点：2026-11-15 19:0x（本地；UTC 11:0x）
- 完成口径：E1 复跑 / E2 四窗真实性 / E3 非恒真对抗 / E4 写面合规
- **明确未宣称**：契约冻结、TX 闭合、F701-a 闭合（本文件不构成任何闭合声明）

## 证据地图（本叶产出）

| 项 | 路径 |
|---|---|
| E1 复跑 #1 / #2（F40 适配器证据） | `review/E/evidence/e1_run01/**`、`e1_run02/**`（各含 `result.json`/`time_wall.json`/`preflight.json`/`cmd.json`/`stdout.log`/`stderr.log`/`progress.txt`/`resources.json`/`orphans.json` + 脚本自产 `case_out/assertions.json`） |
| E3+E5 自建探针两跑 | `review/E/evidence/e_final_r1/**`、`e_final_r2/**`（脚本事实：`out/probe_e_facts.json`） |
| E2 证据矩阵（只读聚合，6 源） | `review/E/evidence/e2_window_matrix.json` + `e2_matrix/**`（适配器证据） |
| E4 写面核对 | `review/E/evidence/e4_write_surface.json`、`e4_write_surface.txt` |
| 探针源码 | `review/E/probe_e.py`（P1–P5）、`review/E/probe_e4_write_surface.py`、`review/E/probe_e2_matrix.py` |
| 早期试跑（已被下文两跑取代，保留不删） | `review/E/evidence/e3_adapter/**`、`e3_adapter_r2/**`、`e3/**`、`e3_final_r1/**`、`e3_final_r2/**` |

> 试跑说明：`e3_adapter*` / `e3*` 为探针自身迭代（P1–P4 阶段、脚本事实文件被复用覆盖），未用于任何结论；P5 加入后的两跑 `e_final_r1/r2` 才是权威证据。全部记录保留以便追溯。

---

## 一、E1 复跑（经 F40 唯一入口）

命令形态：`python test_reports/_harness/test_entry_adapter.py --script .../run_tx2_3_crash.py --script-arg --out ... --case-id <CASE> --case-timeout-s 120 --whole-timeout-s 120`

| run | adapter status | exit | wall | RED | GREEN | `facts_digest` |
|---|---|---|---|---|---|---|
| `TX23-REVIEW-E-01` | **PASS** | 0 | 2.595s | **7/7** | **7/7** | `sha256:8cd88819c1eba8c835dd79ee6422d988b3cd262c71a606af2077357e190a98ba` |
| `TX23-REVIEW-E-02` | **PASS** | 0 | 2.602s | **7/7** | **7/7** | 同上（逐字符相同） |
| （被复核侧 TX23-RUN-05） | PASS | 0 | — | 7/7 | 7/7 | 同上 |
| （被复核侧 TX23-RUN-06） | PASS | 0 | — | 7/7 | 7/7 | 同上 |

**结论**：四次运行（TX 2 + 复核 2）的 RED/GREEN 与 `facts_digest` 完全一致；`_stable()` 去掉 pid/时间戳/随机 id/stderr/kill 文本后的事实投影逐字节相同 ⇒ 该脚本的事实面**可复现且稳定**。适配器全程 `PASS`、无 `BLOCKED/STALL/TIMEOUT/UNDECIDABLE`。

---

## 二、E2 四窗证明 + E3 非恒真对抗

### 2.1 判据说明（我对「真实非优雅退出」的判据链）

单看 `graceful_marker_present=false` **不足以单独证明**「finally 未执行」——进程在进入 try 之前死亡也会留下「无标记」。因此本复核采用**三源合取**：

1. **精确退出码**：`w_a/w_b/w_c` 的 `returncode == 23/24/25`（`CRASH_CODES`，脚本 L58）；Python 任何其它退出路径（未捕获异常 / `sys.exit(1)`）只会给 `1`，故精确码唯一指向 `os._exit(code)`（脚本 L106）。
2. **断点标记**：`marker.pid == child_pid` 且 marker 内含崩溃时刻的 DB 快照 ⇒ 子进程**确实到达指定断点**（不是过早死亡）。
3. **器械对照（我自建的 P4）**：同一 `--child` 入口，优雅路径（unknown mode → SystemExit → finally 执行）得 `graceful_present=true, rc=1`；崩溃路径（w_b）得 `graceful_present=false, rc=24, marker=true`。**传感器有区分力，非恒真。**

三者合取 ⇒ `graceful=false` + 断点已到达 + 精确码 ⇒ **finally 未执行、且死亡发生在断点之后**。`w_a2` 用 `taskkill /F`（TerminateProcess，不跑 finally），其 rc 是通用 `1`，故不依赖精确码，改由 kill 输出 + marker pid + 无 0/90 三项承担（见下）。

### 2.2 四窗逐条结论（**六源一致**：TX RUN-05/06 + 我的 E1 两跑 + 我的 P5 复刻两跑）

`E2` 矩阵取自原始证据文件（`e2_window_matrix.json`），其中 P5 为我**自建夹具**驱动同一 `--child` 入口、由**父侧独立打开 DB 读事件类型/seq/事务态**并独立恢复——不使用 TX 脚本的断言。

| 窗口 | 窗口定义（要求） | 实测（六源一致） | 结论 |
|---|---|---|---|
| `w_a` | `rc==23`、`terminal_count==1`、`txn_state==terminal_pending` | rc=23；terminal=1（`events=[{session.terminal, seq=0}]`）；txn=`terminal_pending`；pid 匹配；graceful=false | **PROVEN** |
| `w_a2` | 外部 kill 真实发生；`terminal_count==1`、`terminal_pending` | kill `rc=0`，stdout 含目标 PID；rc=1；terminal=1（`session.terminal@0`）；`terminal_pending`；pid 匹配；graceful=false | **PROVEN** |
| `w_b` | `rc==24`、`terminal_count==0`、`terminal_pending` | rc=24；事件数 **0**；terminal=0；`terminal_pending`；graceful=false | **PROVEN** |
| `w_c` | `rc==25`、`event_count==1`（**stop_ack**）、terminal=0、`accepted` | rc=25；`events=[{execution.stop_ack, seq=0}]`（**事件类型由我独立读库确认**）；terminal=0；`accepted` | **PROVEN** |

`kill` 原文（我的两跑，逐字）：

```
成功: 已终止 PID 26408 (属于 PID 22984 子进程)的进程。          # E1 #1，child_pid=26408
成功: 已终止 PID 14244 (属于 PID 28348 子进程)的进程。          # E1 #2，child_pid=14244
成功: 已终止 PID 7496 (属于 PID 32244 子进程)的进程。\n成功: 已终止 PID 32244 (属于 PID 7848 子进程)的进程。   # P5 r1，child_pid=32244
成功: 已终止 PID 24228 (属于 PID 4352 子进程)的进程。\n成功: 已终止 PID 4352 (属于 PID 12496 子进程)的进程。  # P5 r2，child_pid=4352
```

> `kill_result.rc==0` 且 stdout 含 `child_pid`（断言在 P5 GREEN 内，`str(child_pid) in stdout`）。我的 P5 两跑都在 `taskkill /T` 下多终止了一个后代 PID（疑为无窗控制台宿主 conhost），不影响目标 PID 终止与窗口证据；TX 脚本自身两跑的 stdout 只列一个 PID（环境相关差异，已记录）。

**恢复后**（六源一致；P5 补齐了 TX 脚本未采集的恢复后 seq）：

| 窗口 | adopt/committed | 终态 | terminal_count | 恢复后 seq |
|---|---|---|---|---|
| `w_a` | adopted=1, committed=0 | confirmed | 1 | `[0]` 连续（P5 实测；TX facts 未含该字段） |
| `w_a2` | adopted=1, committed=0 | confirmed | 1 | `[0]` 连续（同上） |
| `w_b` | 无 token：needs_token=1、不写 terminal；有 token：committed=1 | confirmed | 1 | `[0]` 连续 |
| `w_c` | committed=1 | confirmed | 1 | `[0,1]` 连续 |

**窗口可达性（代码级）**：`commit()` 先写真相热面 `store.terminal()`（`terminal_txn.py:486`）再单独事务把控制行置 `confirmed`（`:540`），两者之间就是 `w_a/w_a2` 窗口；`mark_pending`（`:383-387`）到 `store.terminal` 之间是 `w_b` 窗口；`accepted` 下先落 `stop_ack` 事实（脚本 L127-143）而尚未提交终态即 `w_c`。故四窗都是**生产路径上真实可能的交错点**，不是为测试虚构的状态。

### 2.3 E3 三个消融（**全部变红** —— 5/5 RED + 5/5 GREEN，两跑稳定投影相等）

自建 `review/E/probe_e.py`，每案独立 tempdir 真建 SQLite 库，计数一律经**独立 sqlite3 连接**复读。

| 消融 | 做法 | RED（故意断言错结论） | GREEN（正向） | 结果 |
|---|---|---|---|---|
| **P1 双写注入** | monkeypatch `TerminalTxnStore.commit`：原提交后再直调 `store.terminal()` 第二次 | 断言「DB 应有 2 条 terminal」→ **AssertionError**（实际 1） | 第二次写被拒 `EUREKA_SESSION_TERMINAL`；`store` 计数=1、独立 SQL 计数=1；裸 SQL 直插第二条被 `event_session_terminal_once` 索引拒 `IntegrityError`；**对照库去掉该索引后行数=2**（证明计数器真读行数、能看见 2） | **红** |
| **P2 fence 消融** | 内存把 `EventStore._assert_lease_active` 换成不校验 token 的旧逻辑 | 断言「消融后旧 token 仍被拒」→ **AssertionError**（实际写入成功） | 消融前旧 token=`EUREKA_FENCING_STALE`；消融后旧 token 写入成功、事件数 0→1；**还原后旧 token 再次被拒**、计数仍 1 | **红** |
| **P3 恢复幂等消融** | monkeypatch `_adopt`，每次 adopt 后把行重置回 `terminal_pending` | 断言「消融后三次恢复都应 adopt（[1,1,1]）」→ **AssertionError**（实际 [1,1,1]… 见下） | 基线 `adopts=[1,0,0]`、states 全 `confirmed`、`counts=[1,1,1]`、seq 连续；**消融后 `adopts=[1,1,1]`**（状态被重置）、真相面 `terminal_count` 仍恒 1（独立 SQL 确认）；还原后新库再跑恢复 `[1,0,0]` | **红** |

> 注：P3 的 RED 句为「断言消融后 adopts == [1,0,0]」→ 实际 `[1,1,1]` ⇒ AssertionError（表内「实际」列为消融后的真值，避免歧义）。P1/P2/P3 三案的消融**都使判据翻转**，证明被复核 GREEN 的 `==1` / `[1,0,0]` / `EUREKA_FENCING_STALE` **不是恒真**。

> 被复核侧的红偏弱：TX 的 7 个 RED 全是「对已采集事实的反事实字段断言」（例如断言 `terminal_count==2`），只能证明字段非常量，**不能证明判据对实现变化敏感**。我的 P1–P3 是**改实现 → 行为变 → 判据翻转**的强红，补上了这一层。

---

## 三、E4 写面合规 + 结论

### 3.1 写面核对（`e4_write_surface.json`）

- `git status --porcelain`：**50** 条，**全部 `??`**（无 `M/A/D`）；`git rev-parse --verify HEAD` 报 `Needed a single revision` ⇒ 本仓无 commit，无法用 diff 做基线，故改用 mtime（cut = 2026-11-15 18:05 本地）+ 路径归类。
- 落在 **PL 写面内**：
  - `modules/模块i_EurekaProkaryon/event/**` = **3**（`test_terminal_txn.py` 18:07、`__pycache__/terminal_txn.pyc`、`__pycache__/test_terminal_txn...pyc`）
  - `test_reports/f701a/tx/**` = **115**（TX-2.2/2.3 脚本与证据）+ 本叶 `review/E/**` = **107**（单列）
- 落在 PL 写面**外**的 13 条，逐条归因：
  - `modules/模块i_EurekaProkaryon/.pytest_cache/v/cache/nodeids` —— pytest 缓存（构建产物，非源码；同属模块目录）。
  - `.eureka/specs/F701-a/subs/F701-a-TX/{tasks,checklist}.md`（18:09）—— **TX 支线自身的产品侧四锚**（锚点写，非产品/契约写；在我取证时点尚未回写 TX-2.3 结论）。
  - `.eureka/specs/F701-a/subs/{IS,MB,BP}/**`、`.trae/specs/f37-anchor-discovery/**`、`.trae/documents/20261113_模块14_WP09_Delta100优化.md` —— **并发兄弟支线（IS/MB/BP、f37）的实时写入**，不可归因于 TX 产品实现（同期 `test_reports/instances/dev-53`、`test_reports/f37/**` 亦有活动）。
- **判定**：产品代码与证据**无越界**；`public/` 零改动。观察项两条：(a) 锚点文档写在声明的 PL 代码写面之外（属正常锚点职责，但「写面定义」与「锚点写权」宜由上游澄清）；(b) `.pytest_cache` 属可清理产物。

### 3.2 public/ 只读复核（用 read/grep，未用任何写命令）

- `public/schema/terminal`：**不存在**（`Test-Path` = False）。`public/schema/` 顶层仅 `CHANGELOG.md` + 4 个既有 schema，无 TX 终态契约。
- `public/interface_stub/U0_kernel_adapter.pyi`：`# @version 2.0.0`，mtime `2026-10-15 12:43:03`（本轮未动）。
- TX 契约草案全部落在 `test_reports/f701a/tx/contract/`（证据域），未进 `public/`。

### 3.3 三值结论

| 项 | 三值 | 依据 |
|---|---|---|
| E1 复跑可复现 | **PASS** | 2 跑 PASS、7/7+7/7、digest 与 TX 两跑逐字符相同 |
| E2 四窗真实性 | **PASS** | 四窗六源一致 PROVEN；窗口与生产代码交错点对应；器械对照证明标记传感器非恒真 |
| E3 三消融非恒真 | **PASS** | 三案均翻转变红（5/5 RED + 5/5 GREEN，两跑稳定投影相等） |
| E4 写面合规 | **PASS**（带观察项） | 产品/契约零越界；`public/schema/terminal` 不存在、U0 stub 仍 2.0.0 |

### 3.4 残余与未覆盖（不隐藏）

1. **真实生产多进程竞态未覆盖**：`store.py:18-21` 明确「不声称支持多进程并发写」；F2 的 16 并发是**同进程多连接**（每线程独立 `EventStore`，各自 sqlite 连接 + `BEGIN IMMEDIATE`）。**跨 OS 进程同时写**的 fencing/seq 竞态未测。
2. **SQLite 单机假设**：WAL 单文件 + 本机磁盘；未覆盖网络文件系统/共享卷，也未覆盖 WAL 检查点与冷备份并发。
3. **时钟源不一致**：`LeaseStore` 用可注入时钟（`clock_ms`），但 **fence 门 `EventStore._assert_lease_active` 直接取 `time.time()`**（`store.py:793`）。所以 F4 的「可控时钟」只推动租约判定，fence 侧仍看真实时钟——f4 之所以成立，是因为夹具把**真实**过期时间设成过去（`expires_in_ms=-1000`）。真实环境 NTP 跳变/进程间时钟偏差下的行为未覆盖。
4. **`w_a2` 退出码不具唯一性**：rc=1 与「Python 未捕获异常退出」同形，其非优雅性依赖 kill 输出 + marker pid + 无 0/90 三项（结论仍成立，但证据强度弱于 23/24/25）。
5. **被复核事实字段的误导性**：`w_a2` 记录 `os_exit_expected=23` 却永不被断言比较（GREEN 只查 `rc not in (0,90)`）；若有人直接读 facts，会误以为不符。
6. **`w_a/w_a2` 恢复后 seq 未由 TX 脚本采集**（facts 无 `seqs` 字段）；本叶用 P5 补齐为 `[0]` 连续，但该缺口属被复核侧判据的覆盖缺口。

### 3.5 最高风险一条（需上游裁决，非本叶可改）

**旧 holder 的 `txn.commit()` 在其事务已 `confirmed` 后不会报错，而是静默「幂等回放」成功**（`terminal_txn.py:421-424` 在任何 token 校验之前按 `state=="confirmed"` 早退）。因此 `f4` 的 `stale_terminal_commit_code` 实测为 `null`（被 fence 掉的旧 holder 提交得到「成功」答复），而 TX 判据显式允许 `None`（脚本 L595），把这一语义写成了「可接受」。
- 真相面没有被破坏（`terminal_count` 恒 1，不二次写），但**控制面对「我是合法 holder 还是已被 fence 淘汰的旧 holder」不可区分**——这是控制面 ack 的 fail-open 形态，可能掩盖双 holder 误判。
- 建议：由契约 owner 决定「confirmed 后旧 token 提交」应返回 `TX_FENCED`/显式 stale 还是维持幂等回放，并要求判据不再容许 `None`。本叶不改代码、不改草案。

---

## 交接段（rules-5 三段）

- **(1) 工程过程**：加载 G0（Zero）+ popper-sword + popper-sword-coding → 读被复核脚本与四窗证据（RUN-05/06）与 `store.py`/`terminal_txn.py`/`lease.py`/`ddl.sql` → E1 经 F40 适配器复跑两次 → E4 git/mtime/public 只读核对 → 自建 P1–P5 探针（含四窗自建复刻与器械对照）经适配器两跑 → E2 六源证据矩阵 → 汇总本文件。
- **(2) 交接状态**：**已完成**（E1–E4 全部产出；无未闭合检查点）。未宣称任何契约冻结/TX 闭合/F701-a 闭合。
- **(3) 最终结果**：E1 2 跑 PASS（7/7、7/7、digest 一致）；E2 四窗 PROVEN（六源一致）；E3 三消融全变红；E4 产品/契约零越界、`public/schema/terminal` 不存在、U0 stub 仍 2.0.0。三值 **PASS**（E4 带两条观察项）；最高风险见 §3.5。
