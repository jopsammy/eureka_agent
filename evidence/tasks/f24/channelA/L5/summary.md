# f24 · 通道 A · L5 故障注入层 · 执行记录（A-06 · 叶执行）

> **锚位**：f24 Route A · 工作包 **A-06**（[P] 组 {A-00..A-06} 之一；叶执行者 = 本会话，`task_id` 由拉起方捕获登记）｜ **承载判据** = C-f24-2（通道 A 全绿 + 对照基线零劣化；本层分片证据）｜ **上游** = A-00 runbook §三 L5（3 片，L5-c 条件片）+ §七 L5 自检/红先证要求 + spec §6.2/§七 + checklist §2.2。
> **执行窗口**：预检 ×2（15:29:24 / 15:30:31）→ 全量批次 15:31:25 → 15:33:24（**wall 118.63s**，L5-a + L5-b + L5-c 登记）→ 诊断复跑 15:41–15:43 → 红先证两跑 + 归因整理 15:45–15:55。
> **环境**：avail 批次前 9299MB → 批次后 10225MB（全程 ≥ 硬门 6144MB，每片前断言；0 abort / 0 timeout / 0 stop-report）；无窗旗标全施；**未启停/未杀共享核 4096、共享桥 8770、任何 dev 实例**；孤儿清场 0 命中 0 杀；未调 question / GN-004。
> **写面合规**：只写 `test_reports/f24/channelA/L5/**`；未改测试、测试配置、`public/**`、`.trae/rules/**`、`AGENTS.md`、`modules/**`、`cherry-studio-v1.9/**`（诊断/红先证脚本对生产账本/落盘产物均只读）。

---

## 一、逐片结果总表（3/3 片已收口：2 执行 + 1 条件登记）

| 片 | 命令（要点） | collect（器械自检） | run rc | elapsed | 关键计数 | 状态 | 归因速览 |
|---|---|---|---|---|---|---|---|
| L5-a | `pytest tests/integration/test_fault_injection.py -v` | rc=0, **2 collected** | 1 | **11.53s** | **0 passed / 2 failed** | 🔴 red（已归因·二因分解） | ① kernel_kill 红＝reanchor 自愈×共享 4096 在场（§四-1）② bridge_restart 红＝keep-alive 同步族（§四-2） |
| L5-b | `pytest tests/integration/test_timing_injection.py -v` | rc=0, **6 collected** | 1 | **100.58s** | **4 passed / 2 failed** | 🔴 red（已归因·二案分解） | ① i06 稳定红＝reanchor 遮蔽失败关闭（§四-3）② i01 flaky 1F/1P（§四-4）；i02~i05 绿 |
| L5-c | **条件片：不执行**（共享面不可杀 + 无自起私有栈） | — | — | — | — | ⚪ **undecidable**（登记） | 共享核 4096 / 共享桥 8770 不许可杀（§4.15/§4.16）；登记件 = `L5-c.txt`（§四-5） |

**总计**：3/3 收口；**0 green / 2 red（全部逐条归因，0 未归因）/ 1 undecidable（条件片登记）**；批次 wall 118.63s；核日志实收私有随机口 = L5-a **1633** / L5-b **1374（初起+同口重启）、8137、9689**（`<片>.kernel_delta.txt` 逐字在案）。
**落盘原始输出** = `L5-a/b.txt` + 2 个 `*.collect.txt` + 2 个 `*.kernel_delta.txt` + `run_l5_results.json` + `numbers.json` + 两份诊断复跑 + `verbatim_evidence.txt`。

---

## 二、重点证据

### 2.1 私有性（红线声明 + 实证）

- **核**：conftest `_spawn_kernel_process` **自起私有核（随机端口）** —— 批次 L5-a **1633**、L5-b **1374/8137/9689**；诊断复跑 **1815 / 5180（×2）/ 5196**；runner 自检口 **6629**（`selfcheck_kernel.log` 逐字在案：`listening on http://127.0.0.1:<port>`）。全部 ∉ {4096, 4097}。
- **桥**：conftest/测试 **进程内** `create_bridge_server("127.0.0.1", 0)`（随机口，随 pytest 进程生灭）；**账本** = 每测试临时目录（`tempfile.TemporaryDirectory()`）；**锚点/产出** = 临时域（bridge_stack_factory 夹具内）。
- **共享面零启停零杀**：批次前/后监听 owner 完全一致——4096 **[10568]**（共享核）/ 8770 **[17344]**（共享桥）/ 5184 [23216] + 9344/23344 [22840] + 23333 [13556]（offset 11 实例族）pre == post（`run_l5_results.json.pre_run/post_run.listen_owners`）；**未按名清场**（孤儿清场仅按「自起 pytest 子进程 PID = PPID + 仓库核 cmdline」精确定位，0 命中）。
- **披露（不隐藏）：被测机制自身的跨面数据流**——L5-a test1 与 I-06 中，**被测代码的核口重锚自愈（reanchor）路径**对 4096 发起了 probe / 重试请求（含 **POST /session ×2**（批次 + 诊断各 1，落于共享核会话库）与观察器轮询读取 ~60+ 次）。该行为 = 本案**发现对象本身**（reanchor 越面自愈），非装置主动操作；登记于 §四-1/§四-3。除该路径外无任何跨面请求。

### 2.2 器械自检（观测动作发生性）

- **pytest `collected N`（N>0）全成立**：L5-a **2** / L5-b **6**（`*.collect.txt`）。
- **私有核健康 `GET /api/health` = 200**：runner 自起私有核（port **6629**、pid 29312、elapsed 1.6s）→ `selfcheck_kernel_health.txt`；各片运行期私有核 spawn 由 `<片>.kernel_delta.txt`（含同口重启第二 listen 行）证明。
- **skip 门全开**：核二进制存在 / 核配置存在 / GN-004 权限已编译（`run_l5_results.json.skip_gate.open=false`）——无环境跳门。
- **输出先落盘再摘取**：各片 `<片>.txt`（含失败 traceback 全文）；`errors=200` 为解析伪命中已登记（§五-4）。

### 2.3 L5-c 条件片（判定 = 当前不可判定，不执行、不报红/绿）

- **判定依据（三项叠加，登记件 `L5-c.txt`）**：① 探针硬编码共享面（`f13_b6a_lib.py`：`CORE=…:4096` L27 / `kill_core()` 杀 4096 L76-82 / `kill_bridge()` 杀 8770 L85-91；`f13_b6a_case50.py` L59/76；`f13_t9h_b1_run.py` L35 `HEALTHZ=…:8770`）且全仓无适配版；② 本窗口无「自起私有 dev 栈」（offset 11 为 attach 共享核/桥形态；8775 自管桥不在场），共享面禁单方杀（§4.15/§4.16）+ 指令禁为此起 SI 实例；③ runbook §三 L5-c + §六-20 处置口径。
- **替代覆盖路径（不静默）**：a) 私有面深度等价 = 本层 L5-a/L5-b 已执行（私有核 + 进程内私有桥，覆盖杀核/重连/超时/崩溃窗口/冷重建/失败关闭）；b) dev-stack 级历史实证引用 = f13 B6 案50-54 + T9H B1（证据路径见 `L5-c.txt`）；c) 条件满足时的执行路径（自起私有栈 + 探针端口适配副本）留待主线程/人类另定窗口。
- **复算命令**（登记复核，只读）：见 `L5-c.txt` 末段（`Select-String` 探针端口前提 + `netstat` 共享口在跑）。

---

## 三、红先证（两跑制 · 全案）

> 明细与原始输出 → [redproof.md](redproof.md) / [redproof.json](redproof.json)；脚本 = `redproof_l5.py`（只读）；输出原文 = `redproof_out_green.txt` / `redproof_out_red.txt`。

- **GREEN** = `python test_reports/f24/channelA/L5/redproof_l5.py green` → **EXIT=0**（J1 collected 2/6 等值 + J2 私有核 200 + J3 私核口 ∉ {4096,4097} + J4 用例结果行检出 + J5 真实账本恰链 170 条 + J6 reanchor 归因证据 1815→4096 / 5196→4096）。
- **RED** = `... red` → **EXIT=0**；**7/7 反事实断言如期 `AssertionError`**：①计数 +999 ②健康 500 ③合成 4096 私核口样本 ④真实 PASSED 喂 FAILED 判据 ⑤死口探针判可达 ⑥不存在账本链 ⑦无 reanchor 行样本。
- **判定 = 判据非恒真 ✔**（任一恒真会使对应反事实通过并使 `fired==7` 断言失败）。
- **口径修正注记**：J6 初版误按 GBK 编写并首跑失败；字节级核验证实诊断文件为合法 UTF-8（早前控制台「乱码」= GBK 显示层现象），已修正并重生成 `verbatim_evidence.txt`。

---

## 四、差异归因（vs f13 B6 / T18.1 / B0/B2；**0 未归因**）

### 4-1 · L5-a test1 `test_kernel_kill_and_restart_recovers` 红（**确定性 2/2**：批次 + 诊断单项复跑；新见形态）

- **现象**：`DID NOT RAISE KernelConnectionError` @ `test_fault_injection.py:77`——私核被杀后 `create_session()` **未报连接错误**。
- **根因链（原样证据 `diag_l5a_kill_rerun.txt` / 摘要 `verbatim_evidence.txt`）**：
  1. `GET 1815/api/health 200` → `POST 1815/session 200`（私核正常）；
  2. 杀核 → `create_session` 发 `ConnectError` → **`u0_kernel_adapter.reanchor_kernel_base`（F21 Wave3 F1，2026-10-07「核口重锚自愈」）** 介入；
  3. 候选口首位（`runtime_ports.json` → **kernel=4096** / 谱族 4096..）命中**活共享核 4096**：`GET 4096/api/health 200` → `WARNING u0_kernel_adapter.py:429` + `INFO :434 核口重锚：http://127.0.0.1:1815 -> http://127.0.0.1:4096（原因：核请求连接失败 POST /session: ConnectError；退役 client 2 个）`；
  4. 重试 `POST 4096/session 200` 成功 → 调用面**自愈到共享核** → 预期异常不成立 → 测试红。
- **为什么 T18.1 同案 PASSED**：T18.1 pre_run 环境快照（`s45_t18/20261013/pre_run_env.txt`）实测 **`4096 => free`**（其窗口无共享核在场）→ reanchor 扫描族无活核 → 原失败关闭语义生效 → 绿。⇒ **环境依赖差异**：该测试假设「杀自起私核 ⇒ 连接错误」，仅在「扫描族无其他活核」时成立；本窗口共享核 4096 在场（offset 11 实例 attach 中）即显红。
- **定性**：**测试隔离假设 × 产品自愈机制（reanchor）× 多实例窗口** 的相互作用——机制为 2026-10-07 落地（早于 T18.1），非本轮新引入；但「扫描族存在活核」条件下的显红为**首次实证**。处置方向（测试侧：私核口入候选排除/环境门控；产品侧：重锚域限定——如非 SI 进程是否应排除共享族）**待主线程/人类裁定**；叶不改测试/产品（写面纪律）。

### 4-2 · L5-a test2 `test_bridge_restart_rebuilds_projection_from_ledger` 红（跨窗口稳定：T18.1 2/2 + 本轮 1/1 = **3/3**；既有登记）

- **现象**：`DID NOT RAISE Exception` @ `test_fault_injection.py:150`（关桥后 `client.get` 未抛异常）。
- **归因（沿用 T18.1 §④既有链，本轮复现）**：R17-B1 [γ] keep-alive（2026-10-11）后，已建立的 keep-alive 连接在 `shutdown()+server_close()`（daemon 线程不 join）后仍被存活 handler 线程响应 → 测试「关桥后请求必被拒」原假设失效。＝测试资产同步族（与 f24 L3-b/E3 族同类）；处置（测试改新连接断言 vs 产品 shutdown 主动关连接）待人工裁定。
- **说明**：本轮未单独复跑 test2（1 次今日 + T18.1 2 次已构成 3/3 稳定证据；避免重复负载）。

### 4-3 · L5-b I-06 `test_i06_observer_fails_closed_after_kernel_kill` 红（**确定性 2/2**：批次 + 诊断复跑；新见形态）

- **现象**：杀私核后 30s 窗口内事务 **stuck `executing`**（未结算 `execution_failed`）→ 断言超时红。
- **根因链（原样证据 `diag_l5b_i01_i06_rerun.txt`）**：
  1. dispatch 真核执行成立（子会话 `ses_eb209bde…` 在 5196 可查）；
  2. 杀核（5196）→ 观察器 `fetch_session_messages(child)` 走到 `ReadError` → **reanchor 5196→4096**（`:434` 原样行 + `POST/GET …` 调用面随后均落 4096）；
  3. **4096 上对不存在子会话的 `GET /api/session/{child}/message` 返回 `200 OK`（空）不抛异常** → `u0_governance_consumer.py:2150 fail_streak = 0` 每次归零 → T-06 失败关闭上限（3 次）**永不触达** → 30s 窗口内不结算（观察器失败关闭语义被自愈遮蔽）。
- **为什么 T18.1 同案 PASSED**：同因 4-1——T18.1 窗口 4096 free，fetch 持续失败 3 次即失败关闭结算 → 绿。
- **定性**：同 4-1 的 reanchor × 共享核在场（环境依赖显红）；T-06 的失败关闭保障在「存在可重锚活核」时被遮蔽——该语义缺口（观察器「连续失败」判据不含「重锚后他核空响应」态）为本轮新见实证。处置同 4-1 待裁定。

### 4-4 · L5-b I-01 `test_i01_bridge_sse_reconnect_after_kernel_kill` **flaky（1F/1P）**

- **批次 FAILED 侧证据**：`45s 未等到第二个 server.connected`（已收 1 帧）；caplog 仅见 `SSE 桥接流断流（kernel_error），0.20 秒后第 1/60 次重连` 调度行——**无完成请求行、无 reanchor 行、无重连超时行** ⇒ 重连尝试 1 未在窗口内产出完成请求（重连尝试 vs 核同口重启完成的**竞态**；失败侧微态无法从既有日志进一步分辨，如实登记）。
- **复跑 PASSED 侧证据**：重连尝试 1 在核同口重启完成之后建连成功——`GET 5180/api/health 200`（重启就绪）→ `GET 5180/event 200`（重连成功）→ 第二 `server.connected` 到达 → 绿。
- **定性**：flaky（按 L1-g「单文件复跑 1 次区分 flake/真红」口径——复跑转绿）；非稳定红；非 reanchor 证据链（失败侧无 reanchor 行）。

### 4-5 · L5-c（条件片）＝当前不可判定（登记）

- 依据 `L5-c.txt`（§2.3）；**非劣化**、非产品信号；替代覆盖路径在案。

### 4-6 · 对照 f13 B6 与历史链（差异归因总表）

| 对照物 | 数字/结论 | 本轮差异 | 归因 |
|---|---|---|---|
| **f13 B6**（2026-09-24，dev-stack 级 K5：案50 杀核/案51 杀桥/案52 断连重连+重放/案53 超时/案54 fail-closed） | 全闭环（D-B6-*/OB-12 等） | **未执行**（L5-c 条件片）；其历史结论作**引用型替代覆盖** | 共享面不可杀 + 无自起私有栈 ⇒ 不可判定登记（不静默、不报红/绿）——与 B6 结论无冲突；B6 时代之后的两处机制演进（reanchor 10-07 / keep-alive 10-11）在 pytest 面显化为 §4-1/4-2 |
| **T18.1 round2a/2b**（2026-10-13，pytest 近基线） | L5-a **1P+1F**（kernel_kill PASSED 10.0s；bridge_restart FAILED 2/2）；L5-b **6P**；pre_run `4096 free` | L5-a −1P（test1 转红）；L5-b −2P（i06 转红 + i01 flake） | 环境依赖：共享核 4096 在场 ⇒ reanchor 有目标（§4-1/4-3）；i01 竞态 flake（§4-4）；bridge_restart 与 i02~i05 与历史一致 |
| **f13 B0/B2**（2026-09-23） | B0：integration 11P+1F（23334 口径）；B2：integration **15P**（+4 新案） | 不可逐案对照（层分片/用例演进） | B2 时代（09-23）keep-alive（10-11）与显化条件均未成立——bridge_restart 当时绿；属机制演进所致，历史链自洽 |

> **degeneration 判定 = 空（0 未归因）**：全部差异逐条归因（含原样证据）+ 处置去向（主线程/人类裁定）。**L1 禁止加码原则不涉本层**（L5 为「每类故障一注入」层，6 类故障谱：杀核/杀桥（私面）/断连/重连/重放/超时均有同族用例在场）。

---

## 五、产物清单（`test_reports/f24/channelA/L5/`）

| 产物 | 内容 |
|---|---|
| `run_l5.py` | 分片 runner（L5-a/L5-b 独立进程、timeout=300s、deadline/迭代上限/资源门（≥6144MB）/无窗、私有核健康自检、kernel_delta 快照、孤儿 PPID 清场、numbers.json 生成、`--renumbers` 归因重生成模式） |
| `launch_l5.py` | 无窗分离启动器（与工具调用超时解耦） |
| `run_l5_console.txt` | runner 控制台进度（逐片状态行） |
| `L5-a.txt` / `L5-b.txt` | 各片 pytest -v 完整输出（含失败 traceback；bridge_restart 的 `u0_kernel_adapter.py:429` 重锚告警在 L5-a.txt 批次亦在案） |
| `L5-*.collect.txt`（a/b） | 预收集器械自检（collected 2 / 6） |
| `L5-*.kernel_delta.txt`（a/b） | 各片核日志增量（私有口 `listening` 行证明：1633 / 1374×2,8137,9689） |
| `selfcheck_kernel.log` + `selfcheck_kernel_health.txt` | 私有核健康预检（spawn_ok / status_code=200 / port 6629 / pid 29312） |
| `L5-c.txt` | 条件片登记（项/判定/面/原因×3/替代覆盖路径 abc/复算命令） |
| `run_l5_results.json` / `run_l5_results.precheck.json` | 机器可读全量结果 / 预检结果 |
| `numbers.json` | **A-00 §4.3 格式数字链**（3 片 rc/elapsed/计数/status/artifacts/notes + vs_r00 归因 + disposition_pending；经 `--renumbers` 由结果文件重生成，实测值单源） |
| `diag_l5a_kill_rerun.txt` / `diag_l5b_i01_i06_rerun.txt` | 诊断单项/双项复跑原始输出（reanchor 原样证据） |
| `verbatim_evidence.txt` | 关键证据行摘录（UTF-8 保真：reanchor 行、私核口调用、复跑 PASSED/FAILED） |
| `redproof_l5.py` / `redproof.md` / `redproof.json` / `redproof_out_green.txt` / `redproof_out_red.txt` | 红先证两跑制（判据层；7 反事实 + 全绿断言） |
| `summary.md` | 本文件 |

**runner 工艺注记（本轮发现并已修，复跑受益）**：① 首版 `listen_owners()` 以 `text=True` 读中文 locale netstat（GBK 表头）触发 reader 线程 `UnicodeDecodeError`——已改字节捕获 + `errors=replace`（预检首试实测、当场修复）；② `errors` 计数正则误命中失败消息里 `status=200 error=None` 原文（产生 `errors:200` 假值；`run_l5_results.json` 保留原始假值并在此登记，真实 pytest 口径 = `2 failed, 4 passed in 99.31s`，`numbers.json` 仅取 passed/failed/skipped 不受影响）——正则已收紧为 `N errors? in <数字>`；③ 诊断产物确认 UTF-8（"乱码"为控制台显示层），verbatim 证据文件按 UTF-8 重生成。

---

## 六、三段交接（rules-5 §二）

- **(1) 工程过程**：读四锚 + runbook §三 L5/§七 + conftest + 测试文件头 + 探针资产（`f13_b6a_lib/case50/t9h`）核实端口前提 → 建 `L5/` → 写 `run_l5.py` + `launch_l5.py` → 预检 ×2（首试发现并修复 netstat 解码缺陷）→ 全量批次（15:31:25→15:33:24；L5-a/L5-b 执行 + L5-c 登记）→ 两片红 → 诊断单项复跑取证（reanchor 1815→4096 / 5196→4096 原样行；i01 复跑转绿）→ 红先证两跑（7/7 RED + GREEN）→ `--renumbers` 归因重生成 + 本 summary。
- **(2) 交接状态**：**本叶产出完成，待主线程复核**。**L5-a/L5-b = red（全部归因：reanchor×共享核在场 ×2 + keep-alive ×1 + 竞态 flake ×1）**；**L5-c = 当前不可判定（条件片登记）**。两处新见形态（4-1/4-3）的处置（测试侧 vs 产品侧）属主线程/人类裁定域——**叶不改测试/产品**；A-08 复跑入口就绪：`python test_reports/f24/channelA/L5/run_l5.py`（当前环境整层 ≈2min 墙钟）。
- **(3) 最终结果**：3/3 片收口；器械自检全成立（collected 2/6 且 N>0 + 私有核 200）；红先证两跑制成立（GREEN EXIT=0 / RED 7/7 EXIT=0）；私有性红线零违（共享面零启停零杀、孤儿 0 残留、pre/post owner 恒等——reanchor 跨面数据流为被测机制行为，已披露）；数字链 = `numbers.json`（A-00 §4.3）+ `run_l5_results.json`；差异归因 0 未归因（§四 四段分解 + 历史链对照表）。

---

*文件：`test_reports/f24/channelA/L5/summary.md`｜产出：f24 A-06（2026-10-18）*
