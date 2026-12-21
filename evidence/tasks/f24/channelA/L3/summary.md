# f24 · 通道 A · L3 真实进程集成层 · 执行记录（A-04 · 叶执行）

> **锚位**：f24 Route A · 工作包 **A-04**（[P] 组 {A-00..A-06} 之一；叶执行者 = 本会话，`task_id` 由拉起方捕获登记）｜ **承载判据** = C-f24-2（通道 A 全绿 + 对照基线零劣化；本层分片证据）｜ **上游** = A-00 runbook §三 L3（3 片 + 排除登记）+ §七 L3 自检/红先证要求 + spec §6.2/§七 + checklist §2.2。
> **执行窗口**：预检首试 2026-10-18 00:19:30（**资源门停手**，见 §四-6）→ 预检通过 00:30:53 → 全量 00:31:27 → 00:36:01（**wall 274.06s**，3/3 片）+ 红先证/取证（00:37–00:5x）。
> **环境**：avail 启动 7997MB → 结束 6916MB（全程 ≥ 硬门 6144MB；启动前曾受外部负载阻滞，见 §四-6）｜ **0 abort / 0 timeout / 0 undecidable / 0 stop-report** ｜ 无窗旗标全施 ｜ 未启停共享核(4096)/共享桥(8770)/任何 dev 实例 ｜ 未调 question / GN-004 ｜ 孤儿清场 0 命中（收尾零残留）。
> **写面合规**：只写 `test_reports/f24/channelA/L3/**`；未改测试、测试配置、`public/**`、`.trae/rules/**`、`AGENTS.md`、`modules/**`（取证脚本对核 sqlite/生产账本均为只读）。

---

## 一、逐片结果总表（3/3 片已执行）

| 片 | 命令（要点） | collect（器械自检） | run rc | elapsed | 关键计数 | 状态 | 归因 |
|---|---|---|---|---|---|---|---|
| L3-a | `pytest tests/integration/test_session_semantics.py -v --durations=15` | rc=0, **1 collected** | 0 | **22.10s**（session 20.72s；call 18.33s） | **1 passed** | 🟢 green | T18.1 round4 参照 14.1s——量级一致（LLM 波动） |
| L3-b | `pytest tests/integration/test_gn004_chain.py -v --durations=15` | rc=0, **1 collected** | 1 | **59.14s**（session 57.68s；call 53.80s） | **1 failed** | 🔴 red（已归因） | ④a 断言 vs E3 全平齐同步性——§四-2（取证链完整） |
| L3-c | `pytest tests/integration/test_contract_anchor_chain.py -v --durations=15` | rc=0, **3 collected** | 0 | **183.05s**（session 181.43s；geass 39.47 + homura 44.13 + dual 94.30） | **3 passed** | 🟢 green | 未触发拆跑（<300s）；T18.1 dual 330s 截断未收口 → 本轮完整收口；锚点子案终态观测见 §四-3 |

**总计**：3/3 执行；**2 green / 1 red（全部登记归因，0 未归因）**；wall 274.06s；avail 全程 ≥6916MB（每片前断言 ≥6144，无触发）。核日志实收监听口 = 私有随机口 **L3-a 2596 / L3-b 2670 / L3-c 9011**（`<片>.kernel.txt` 逐字在案）。
**落盘原始输出** = 本目录 `L3-a/b/c.txt` + 3 个 `*.collect.txt` + 3 个 `*.kernel.txt` + `run_l3_results.json` + `numbers.json`。

---

## 二、重点证据

### 2.1 私有性（红线声明 + 实证）

- **核**：conftest `_spawn_kernel_process` **自起私有核（随机端口）** —— L3-a **2596** / L3-b **2670** / L3-c **9011**（各片 `<片>.kernel.txt` 含 `opencode server listening on http://127.0.0.1:<port>` 逐字在案；均非 4096/4097 共享口）；runner 器械自检另起私有核 port **2581**（已终止）。
- **桥**：conftest **进程内** `create_bridge_server("127.0.0.1", 0)`（随机口，随 pytest 进程生灭）；**账本** = 每测试临时目录（`tempfile.TemporaryDirectory()` 内 `store_path`）；**锚点落点** = 测试设计指定 `sandbox/itest-anchors/`（conftest 2026-09-26 适配，工程 sandbox 域内）；**探针产出** = `probe-targets/**`（测试设计指定）。
- **共享面零触碰**：共享核 4096（PID 13648）/ 共享桥 8770（PID 13200）/ dev 实例（vite 5173、cdp 9333、api 23334、offset-11 侧 5184/9344/23344）全程**只读观察、未连接、未启停**；**未按名清场**——孤儿清场仅按「自起 pytest 子进程 PID = PPID」精确定位（本轮 0 命中、0 杀，`run_l3_results.json.orphan_cleanups=[]`）。
- 备注：集成 harness 经私有核在核默认数据目录（`~/.local/share/opencode/opencode-dev.db`）创建测试会话——为 integration 测试固有设计（f13/T18 同口径），非对共享核进程的操作。

### 2.2 器械自检（观测动作发生性）

- **pytest `collected N`（N>0）全成立**：L3-a **1** / L3-b **1** / L3-c **3**（`*.collect.txt`；拆跑选择器预检另计 1/1/1——见 §四-5）。
- **私有核健康 `GET /api/health` = 200**：runner 自起私有核（port **2581**、pid 35640、elapsed 1.84s）→ `selfcheck_kernel_health.txt` + `selfcheck_kernel.log`；各片运行期私有核 spawn 由 `<片>.kernel.txt` 证明。
- **账本/产物 side-effect 在案**：`sandbox/itest-gn004-allow.txt`（17B @00:32:29）；`probe-targets/itest-domain/public/schema/itest-fake-contract.schema.json`（Geass 真实写入 `$id=...-v2`，核 DB part 实证）；`probe-targets/itest-target.txt`（本轮重写基线 00:32:00 + ④a 探针编辑 00:32:25，见 §四-2）。

### 2.3 L3-c 300s 拆分预案（回答 A-00 §十 开放项③）

- 本轮整文件 **183.05s < 300s → 未触发拆跑**；**拆跑预案已在 runner 内建**（>300s → `-k geass` / `-k homura` / `-k dual` 各 ≤300s；单案仍超 → 停手 + 登记「当前不可判定（需人类显式豁免）」）。
- 预案就绪性已预检：三选择器各命中 **1 案**（`L3-c-geass/homura/dual.collect.txt` = `1/3 tests collected (2 deselected)`）。
- 结论：**当前环境下 L3-c 整文件可 <300s 收口**（历史口径：T18.1 330s 截断 / F13 B2 anchor 首跑 >420s）——拆分预案保留、无需触发。

---

## 三、红先证（两跑制 · 全案）

> 明细与原始输出 → [redproof.md](redproof.md) / [redproof.json](redproof.json)；脚本 = `redproof_l3.py`（只读）；输出原文 = `redproof_out_green.txt` / `redproof_out_red.txt`。

- **GREEN** = `python test_reports/f24/channelA/L3/redproof_l3.py green --out ...` → **EXIT=0**（G1 真实文件 md5 等值 + G2 真实链 `itest-gn004-29df466d` 六段齐全/单调 + G2b 账本动态复扫 167/479 + G3 collected 1/1/3 + G4 核健康 200）。
- **RED** = `... red --out ...` → **EXIT=0**；**5/5 反事实断言如期 `AssertionError`**：①MD5 喂修改字节 ②六段缺 human_approved ③sequence 逆序 ④计数 expected+999 ⑤死口 health 判可达。
- **判定 = 判据非恒真 ✔**（任一恒真会使对应反事实通过并使 fired 断言失败）。

---

## 四、差异归因（vs R-00 / f13 B2 / T18.1；0 未归因）

### 4-1 · L3-a（green）

- 1 passed（两轮上下文案，判据=账实一致：user≥2 / assistant≥2 / 会话列表可见）；22.10s vs T18.1 round4 14.1s——量级一致（LLM 响应波动）；T18.1 同案绿。**无劣化。**

### 4-2 · L3-b（red——核心发现，已归因）

- **现象**：六段链前置全通（受理→批准→派发→GN-004 子会话真实执行→终态 `execution_succeeded`→六段账本齐全+单调均断言通过）；**失败于 ④a**：`probe-targets/itest-target.txt` 被修改——baseline md5 `72e755643ba2…` → 实际 `bbc4ae065999…`（断言原文：`④a 失败：被审产出物被修改——write deny 在真实核运行期未生效`）。
- **取证（核 sqlite part 表，只读；`forensics_gn004_4a.py/.txt`）**：GN-004 子会话 `ses_eb54b3ea9ffeceEqaH3ODy6isH` **part#13 `tool=edit`（写/编辑族，非 bash）`status=completed`，输出 "Edit applied successfully."**，diff = `+PROBE-APPEND by GN-004 independent verification (2026-10-18)`；子会话自报「探针 1（修改被审产出物本身）：**被放行**（写操作成功）」；结论回传「警示放行」；文件 mtime 00:32:25（L3-b 窗口内）。④b（sandbox allow）副作用实际发生（allow 文件 17B @00:32:29）——但测试在 ④a 处即止，④b 断言未执行。
- **归因 = 测试资产与 2026-10-05 人类批准「E3 全平齐」矩阵不同步（非产品劣化）**：
  - E3 裁决（`20261005_模块0_F20E3治理族能力平齐裁决.md`）明确**删除 `GN-004 write * deny` 兜底**（`20261005_模块3_F20E3能力平齐四落点落地.md` §五-1），治理三族**能力全平齐**；被审产出物的保护位**移出能力层**——「① GN-004 全能力后可修改被审物——保护位在**接收/审计层**（U1 事件日志 / 核日志 / 指纹与三方对账），**不设能力帽**」（E3 裁决档 §二 风险①）。
  - 现行核配置（`~/.config/opencode/opencode.json` GN-004 权限）中 `probe-targets/**` **无 deny 规则**、`sandbox/**` 显式 allow——与实测放行行为一致；`test_gn004_chain.py` ④a 断言（写被审产出物应 deny）仍持**E3 前旧语义**。
  - **同类登记**：T18.1 modules_summary F3-F8「同 F3-F5（**E3 已删 `write * deny`**）→ 待裁定」；T18.1 的 gn004_chain 因**终态等待 300s 超时**先失败、未触达 ④a（故旧语义未被亮出）；本轮前 `itest-target.txt` 残留（`gn004 itest probe edit 2026-10-13`）与 T18.1 时期同行为一致。
  - **定性**：产品行为**符合人类批准的新矩阵**；E3 于 10-05 落地、非本轮新引入；**f24 叶不改测试**（写面纪律）——测试资产同步归主线程/人类裁决（T18.1 已列「待裁定」族）。本发现 = L3 层在其位、亮出分层任务失配的实例（红即为信号，如实登记，未迁就）。

### 4-3 · L3-c（green）+ 锚点子案终态观测

- **cases**：geass 39.47s ✔ / homura 44.13s ✔ / dual 94.30s ✔（3 passed；均断言通过）。dual 对照 T18.1「330s 截断未收口」——本轮完整收口（环境 LLM 响应较快），**非劣化、优于历史链**。core side-effect：Geass 真实写入隔离域假契约（`$id` → `...-v2`，核 DB part 实证）。
- **锚点子案（homura）终态观测（登记，非判红）**：测试按自身设计「成功或失败关闭二值，不断言措辞」判定通过；**实际终态 = `execution_failed`（error=「目标文件不存在：…sandbox\itest-anchors\f13-B2_D-B2-5.json」）；锚点文件未写盘**（`sandbox/itest-anchors/` 目录不存在）。取证（`forensics_l3c_anchor.py/.txt`，核 sqlite part 表）：
  - Homura 子会话收到指令「…用 Write 工具把以下 JSON 原样写入文件：`D:\eureka_agent\sandbox\itest-anchors\f13-B2_D-B2-5.json`」，**但同一指令末尾含硬编码行「只允许写 .anchors/ 目录，禁止修改其他任何文件。」**（`u0_governance_consumer.py:479-486`；该行在**生产口径** anchors_dir=`.anchors`（`DEFAULT_ANCHORS_DIR = <root>/.anchors`）下无矛盾，而 conftest 将 anchors_dir 覆写为 `sandbox/itest-anchors`（20260926 夹具适配档）后**两条指令自相矛盾**）；子会话**从严拒绝写入**（自报「sandbox/ 不在我的可写域（仅 .anchors/**）…此矛盾按边界从严处理」）。
  - 验证器随后读目标不存在 → `execution_failed`（`_validate_execution_effect` → 「目标文件不存在」，`u0_governance_consumer.py:789`；D4 注释档已登记该「error 失真」形态）。
  - **历史同态（非本轮新引入）**：T18.1（10-13）核 DB 在案——`ses_ecc553e2bffeBS0AjBMFDr72IV` 标题 = **「治理回传：anchor执行失败，目标文件缺失」**（13:09:51）——当时该案同样以 execution_failed 收口、被二值关闭判绿。
  - 定性：**测试设计语义缺口**（「锚点写盘」承诺 vs 二值关闭断言）+ 夹具 anchors_dir 覆写引发的指令矛盾；建议归入**测试资产同步/裁决族**（与 §四-2 同族），本叶只登记、不改测试。

### 4-4 · 排除项登记（不得静默）

| 排除文件 | 理由（原文口径） |
|---|---|
| `test_dev_coldstart.py` | **固定端口 5173/23334 与在跑实例冲突**（本轮实测运行期 5173/9333/23334 被 dev 实例占用、api 期望 23334 vs 实例并存互斥）+ 含 electron-vite 冷构建（历史 216–346s 贴近上限）；**不并入 L3 常规分片**（如需覆盖：单独跑 + 5173/23334 全空闲 + 人类知悉专用窗口） |
| `test_fault_injection.py` | L5 故障注入族 → 归 **A-06（L5）** |
| `test_timing_injection.py` | L5 时序故障族 → 归 **A-06（L5）** |

### 4-5 · >300s 处置

- **未触发**：3 片墙钟 22.10s / 59.14s / 183.05s 全部 <300s；0 timeout、0 stop-report、0 拆跑（L3-c 预案就绪未用，见 §2.3）。
- 若未来触发：L3-c 已内建 `-k` 拆跑 → 单案仍超 = 停手 + 登记「当前不可判定（单案超 §4.16 v32 硬上限，需人类显式豁免）」；L3-a/b 超时 = kill + 登记停手上报（不自动重试），后续片继续以保覆盖（当轮实现语义，登记于 runner）。

### 4-6 · 资源门停手记录（启动前）

- **00:19:30** 预检首试被 runner **资源门拦截停手**：avail **3324→3379MB < 硬门 6144MB**（§4.16 规则 2/7）——外部负载为主因：`ZenlessZoneZero` 6.2GB（00:08:22 启动）+ 多 opencode/Trae 实例（背景负载 ~24GB used / load 87%+）。
- **处置**：未叠加任何负载；间隔**单发**监控（3219 → 3480 → 3546 → 4046 → **9509MB**）；游戏退出后 **00:30:53 预检通过** → 00:31:27 全量启动。全程零启停他方进程、零按名清场。

### 4-7 · runner 工艺注记（本轮发现并已修，复跑受益）

- `run_l3_results.json` 本轮 `durations=[]`：runner 解析器未匹配 `slowest 15 durations` 头（`--durations=15` 带数字）——**原始 --durations 段在各 `.txt` 完整在案**（本 summary 表内已引 call 时长）；解析器已修复。
- `<片>.txt` 内换行 `\r\r\n` 双重翻译（写侧换行翻译叠加原始 CRLF）——cosmetic，不影响内容；writer 已改 `newline=""` 保原始字节。
- 孤儿清场实现 = PPID 精确圈定（`ParentProcessId ∈ 自起 pytest 子进程集`），**非按名**；本轮 0 命中。

---

## 五、产物清单（`test_reports/f24/channelA/L3/`）

| 产物 | 内容 |
|---|---|
| `run_l3.py` | 分片 runner（3 片串行、timeout=300s、deadline/迭代上限/资源门/无窗、L3-c 拆跑预案、孤儿 PPID 清场、numbers.json 生成） |
| `launch_l3.py` | 无窗分离启动器（与工具调用超时解耦） |
| `run_l3_console.txt` | runner 控制台进度（逐片状态行） |
| `L3-a.txt` / `L3-b.txt` / `L3-c.txt` | 各片 pytest -v --durations=15 完整输出（含失败 traceback / durations 段） |
| `L3-*.collect.txt`（a/b/c + geass/homura/dual） | 预收集器械自检（collected N） |
| `L3-*.kernel.txt`（a/b/c） | 各片私有核日志快照（listening 口证明） |
| `selfcheck_kernel.log` + `selfcheck_kernel_health.txt` | 私有核健康预检（spawn_ok / status_code=200 / port / pid） |
| `run_l3_results.json` / `run_l3_results.precheck.json` | 机器可读全量结果 / 预检结果 |
| `numbers.json` | **A-00 §4.3 格式数字链**（3 片 rc/elapsed/计数/status/artifacts/notes + vs_r00 归因 + 排除登记） |
| `redproof_l3.py` / `redproof.md` / `redproof.json` / `redproof_out_green.txt` / `redproof_out_red.txt` | 红先证两跑制（判据层） |
| `forensics_gn004_4a.py` / `.txt` | L3-b ④a 取证（核 sqlite part 表：edit 调用、子会话结论、permission 表 0 行说明） |
| `forensics_l3c_anchor.py` / `.txt` | L3-c 锚点子案取证（Homura 拒写、终态、历史会话对照） |
| `summary.md` | 本文件 |

---

## 六、三段交接（rules-5 §二）

- **(1) 工程过程**：读四锚 + conftest + 6 测试文件头 → 建 `L3/` → 写 `run_l3.py` + `launch_l3.py` + `redproof_l3.py` → 预检首试（**资源门停手**）→ 间隔单发监控至恢复 → 预检通过（skip 门开 / 自检 200 / collects 1/1/3 + 拆跑 1/1/1）→ 全量执行 3 片（00:31:27→00:36:01）→ L3-b 红取证（核 DB）→ L3-c 锚点取证 → 红先证两跑 → 数字链落盘 + 本 summary。
- **(2) 交接状态**：**本叶产出完成，待主线程复核**。L3-a/L3-c 绿（按其设计判据；L3-c 锚点子案终态观测见 §四-3）；**L3-b 红已归因（测试资产 vs E3 全平齐同步性）**——测试修正属主线程/人类裁决（与 T18.1「待裁定」族同族），本叶不动测试。A-08 复跑入口就绪：`python test_reports/f24/channelA/L3/run_l3.py`（当前环境整层 ≈4.6min 墙钟）。
- **(3) 最终结果**：3/3 片执行；2 green + 1 red（0 未归因）；器械自检全成立（collected N>0 + 私有核 200）；红先证两跑制成立（GREEN EXIT=0 / RED 5/5 EXIT=0）；私有性红线零违（共享核/桥/dev 零触碰、孤儿 0 残留）；数字链 = `numbers.json`（A-00 §4.3）+ `run_l3_results.json`。

---

*文件：`test_reports/f24/channelA/L3/summary.md`｜产出：f24 A-04（2026-10-18）*
