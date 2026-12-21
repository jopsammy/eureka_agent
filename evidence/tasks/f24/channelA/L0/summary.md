# f24 · 通道 A · L0 静态/契约层 · 执行记录（A-01 · 叶执行）

> **锚位**：f24 Route A · 工作包 **A-01**（[P] 组 {A-00..A-06} 之一）｜ **承载判据** = C-f24-2（通道 A 全绿 + 对照基线零劣化；本层分片证据）｜ topology §三 A-01 行（「运行 L0 套件（契约/标准名/depDag/静态断言），应全绿且红先证通过」）｜ **上游** = A-00 runbook §二/§三 L0（4 片）+ §七 自检/红先证要求 + checklist §2.2。
> **执行窗口**：2026-10-17 22:39（首轮）→ 22:43（`--silent` 校正复跑）→ 22:45 / 22:47（元数据修正复跑）== **终轮 `run_id = 20261017T224726+0800`**（前轮产物均被终轮覆写；四轮红集逐字一致 = 确定性证据）。
> **环境**：avail 13506→13534MB（全程 ≥ 硬门 6144MB，目标 8192MB 满足）｜ 0 abort / 0 timeout / 0 undecidable ｜ 无窗旗标 `creationflags=0x08000000` 全施 ｜ Python 3.13.5 / pytest 9.0.2 / node v24.18.0 / pnpm 10.27.0 ｜ **未启停共享核(4096)/桥(8770)/任何 dev 实例**（L0 不依赖实例）｜ 未调 `question` / GN-004。
> **写面合规**：只写 `test_reports/f24/channelA/L0/**`（本目录新建）；未改测试代码/测试配置、`public/**`、`.trae/**`、`AGENTS.md`、`modules/**`。node/pnpm 一律经 Python subprocess 调（f13_run_suite.py 包装）。

---

## 一、逐片结果总表（4/4 片执行完毕）

| 片 | 子命令 | 命令（要点） | rc | elapsed | 器械自检（要求行） | 关键计数 | 状态 | 对照基线 |
|---|---|---|---|---|---|---|---|---|
| **L0-a** | py_contract | `python -X utf8 -m pytest tests/contract` | **1** | 2.7s | `collected 114 items` ✔ | **105 passed + 9 failed（=114）** | 🔴 red（已归因） | B0 114P → 9F 历史债务 · §四-1 |
| **L0-b** | py_name_consistency | `python -X utf8 -m pytest tests/test_agent_name_consistency.py` | 0 | 1.9s | `collected 6 items` ✔ | 6 passed | 🟢 green | == f13_t9n_e27_green 6P（逐数一致） |
| **L0-c-1** | m9_depDag | f13 module `模块9_IDE监视宿主` run `src/shared/__tests__/depDag.assert.test.ts` | 0 | 2.3s | `Test Files 1 passed (1)` ✔ | 4 tests | 🟢 green | == B0 `10_baseline_m9.txt` 4T（逐数一致） |
| **L0-c-2** | m10_depDag | f13 module `模块10_黑盒真相感知` run 同构 | 0 | 3.1s | `Test Files 1 passed (1)` ✔ | 5 tests | 🟢 green | == f13_t9n6b_m10_suite 5T（逐数一致） |
| **L0-d-1** | py_guards | `python -X utf8 -m pytest` 6 守卫（bridge_guardian / bridge_supervisor / r93_strict_bind / r9b_sidecar / r95 / live_kernel_port） | 0 | 10.6s | `collected 42 items` ✔ | 42 passed | 🟢 green | 首值记录（无历史同组合运行）· §四-3 |
| **L0-d-2** | m9_asserts | f13 module run `entryLineCount.assert.test.ts` + `frameOutlet.assert.test.ts` | 0 | 2.5s | `Test Files 2 passed (2)` ✔ | 4 tests（2+2） | 🟢 green | == B0 `10_baseline_m9.txt` 2+2T（逐数一致） |
| **L0-d-3** | cherry_mock_guard | f13 vitest `--project main` run `transitiveElectronMockGuard.test.ts` | 0 | 4.5s | `Test Files 1 passed (1)` ✔ | 2 tests | 🟢 green | == f13_guard_verify 2T/1F（逐数一致） |

**片级汇总**：L0-a red（已归因）/ L0-b、L0-c、L0-d green；**totals = 4 片：3 green + 1 red-attributed + 0 undecidable**；7 子命令 rc 合计耗时 ≈ 27.6s（含 preflight/落盘全流程 < 1 min，远低于逐片 300s 硬限与 2100s 总 deadline）。
**原始输出**：`L0-a.txt` / `L0-b.txt` / `L0-c.txt`（聚合）+ `L0-c-1_m9_depDag.txt` / `L0-c-2_m10_depDag.txt` / `L0-d.txt`（聚合）+ `L0-d-1_py_guards.txt` / `L0-d-2_m9_asserts.txt` / `L0-d-3_cherry_mock_guard.txt`（先落盘再摘取，防管道吞输出）。

---

## 二、器械自检（观测动作发生性 · 7/7 成立）

> 判据（A-01 brief §5 + runbook §七）：pytest 必须出现 `collected N` 且 N>0；vitest 必须出现 `Test Files` 行且 N>0；否则判「器械异常/当前不可判定」，不得报绿。明细见 [selfcheck.md](selfcheck.md)。

| 子命令 | 要求行 | 观测 | 判定 |
|---|---|---|---|
| L0-a py_contract | `collected N items` | `collected 114 items` | ✔ |
| L0-b py_name_consistency | `collected N items` | `collected 6 items` | ✔ |
| L0-c m9_depDag | `Test Files … (N)` | `Test Files 1 passed (1)` | ✔ |
| L0-c m10_depDag | `Test Files … (N)` | `Test Files 1 passed (1)` | ✔ |
| L0-d py_guards | `collected N items` | `collected 42 items` | ✔ |
| L0-d m9_asserts | `Test Files … (N)` | `Test Files 2 passed (2)` | ✔ |
| L0-d cherry_mock_guard | `Test Files … (N)` | `Test Files 1 passed (1)` | ✔ |

**结论**：7/7 子命令观测动作确实发生（N>0 全成立）；**无一片落入 undecidable**；首轮 cherry 片的自检失败（`--silent` 吞参致 0 输出）已被器械层校正并复跑转绿（见 §四-4），非产品红。

---

## 三、红先证（两跑制 · 判据自证）

> 明细与逐条证据 → [redproof.md](redproof.md) / [redproof.json](redproof.json)；脚本 = `redproof.py`（读 `results.json` 的独立核对器）；两次独立调用的 shell 实测退出码日志 → `redproof_out_red.log` / `redproof_out_green.log`。

- **RED** = `python -X utf8 redproof.py red` → **EXIT=0**；**13/13 反事实断言如期 `AssertionError`**（计数 `expected+999` 形态 9 条 + 布尔「把通过断言改反」4 条）。
- **GREEN** = `python -X utf8 redproof.py green` → **EXIT=0**；**13/13 真实断言通过**（含 L0-a 已知债务签名钉死 105P+9F=114、7 片计数基线、无 undecidable、selfcheck 全 ok、片文件存在）。
- **判定 = 判据非恒真 ✔**（任一恒真会使对应反事实通过并使 RED 失败；RED/GREEN 双 0 同时成立）。

---

## 四、与 R-00 / 历史基线差异归因（0 未归因、0 退化信号）

> `numbers.json.vs_r00`：`degeneration = []`（无未归因劣化）；`attributed_known` = 2 条（L0-a 9F + L0-d py guards 首值）。数值对照见 §一表末列。

### 4-1 · L0-a 的 9F = blackbox 契约历史债务（**已归因，非产品劣化**）

- **现象**：`tests/contract` 收 114，现 105P + 9F（B0 2026-09-23 时 114P）。9 项全部位于 `tests/contract/blackbox/test_blackbox_contract.py`：probes version 钉 1.0.1 vs 实 **1.2.0**；Probe.id enum 少 `BRG-HIST-ERRSEM`/`BRG-ABORT-ERRSEM` 两项；registry 探针数 11≠9；snapshot schemaVersion 钉 vs 实 **1.8.0**（valid/degraded/sessionRing/activityHistogram 四处）；frames oneOf；IPC channel 多 `blackbox:renderReport`。
- **方向一致性**：9 项全部为「**测试侧钉旧值 vs 契约侧已演进**」——即测试资产未随 s0601 schema 演进同步（非 schema 违约、非产品行为回退）。
- **登记链（三重独立核对）**：
  1. `20261003_模块10_黑盒探针桥口参数化.md` **L127**：「python `tests/contract/blackbox/test_blackbox_contract.py` 过时（9 探针 / 1.0.1，**E35 起未更新**；不在本批白名单）——登记历史债务」；
  2. f14 SB8 证据：`U4b_batch1/regression.txt`「**9 failed 全部为** `test_blackbox_contract.py` **既有契约漂移**，与本次改动无关」+ 逐条失败名单与本次**同数同文件同内容**；`U4b_batch4/00_batch4_report.md` L141「10F = 9×blackbox + 1×gn004_chain」；`s0601_contract_change_schema.md`「可延后复核：已过时——登记为历史债务」；
  3. **平行 work package L2（A-03，同窗口）** `channelA/L2/summary.md` §4-4 独立复跑同判（105P+9F，同 9 项，ide_panel 侧 56/56 全绿）。
- **判定**：**改前既有失败（out-of-scope 契约漂移）**，不计入 f24 新增红、不计「未归因」；**建议动作**（归 A-07/A-08）：纳入 `channelA/known_diffs.md` 白名单（逐条归因，引用本文 + L2 §4-4），并留存「测试侧同步批」待办（建议归属：后续单独批同步，或由 m10 `registry.contract.test.ts` + 一致性脚本承接该 python 校验面——f14 已建议）。
- **附带正面证据**：同片 `tests/contract/ide_panel` 侧（host_protocol 冻结面）**56/56 全绿**——契约冻结面零漂移。

### 4-2 · 绿色片对照（逐数一致，无劣化）

- L0-b **6P** == f13_t9n_e27_green（T9 系列）；L0-c m9 **4T** == B0 `10_baseline_m9.txt`；m10 **5T** == f13_t9n6b_m10_suite（T9n6 系列）；L0-d m9 asserts **2+2T** == B0；cherry **2T/1F** == f13_guard_verify。全部**逐数一致**（无增长、无减少、无跳变）——五腿一致性 / depDag / 薄入口 / postMessage 出口 / mock 守卫五个静态面零漂移。

### 4-3 · L0-d py guards 42P = 首值记录（无历史同组合基线）

6 件守卫（bridge guardian/supervisor/R93 strict-bind/R9b sidecar/R9-5 无窗审计/live kernel port）此前无「6 件同组合一次跑」的历史运行口径（R-00 §2.1 仅文件级存在性 6 件在案；单件证据仅 `test_bridge_guardian` 5P @ f13_t9h_a_green）。**本次 42P/42c 记为后续复跑对照首值**。无劣化信号。

### 4-4 · 器械/命令层校正登记（防漂移；不涉及产品）

1. **vitest `--silent` 置尾校正**：runbook §三原位形态 `vitest run --project main --silent <file>` 实测被 vitest 3.2.4 的 cac 解析吞参（`TypeError: Unexpected value "--silent=src/..."`，rc=1，0.7s，**0 输出**）→ 校正为 `<file> --silent`（仅置尾，语义不变）→ rc=0（2T 全绿）。与 L2 work package §六-1 的实证校正一致（跨包互证）。首轮失败为**器械解析错误**，非产品红；已落 runner 注记。
2. **pytest 不带 `-q`（一处显式偏离 runbook）**：`-q` 会抑制 `collected N items` 行，与 A-01 brief §5「pytest 必须出现 `collected N`」的器械自检要求直接冲突 → 终轮命令采用默认 detail 级（命令其余逐字不变；语义等同，仅 verbosity 差异）。输出更富（逐用例 PASSED 名单），自检要求与 runbook 精神同时满足。
3. **四轮运行红集稳定性**：22:39/22:43/22:45/22:47 四轮全量（含两轮器械缺陷/元数据修正轮）L0-a 红集**逐字一致（同 9 项）**——确定性证据，非 flake。
4. **runner 元数据修正**（work package 内部）：`numbers.files` 由占位修复为实值（pytest 片 = 目标文件数；vitest 片 = Test Files passed/total）；`vs_r00` 由 runner 内建结账（期望前沿 vs 实测 + 已归因名单）。原始片 txt 头字段为终轮原样落盘。

---

## 五、不可判定项

- **无**（4/4 片、7/7 子命令观测动作发生性成立；0 abort / 0 timeout / 0 undecidable）。
- 附注（非阻塞）：pytest 输出含 4 条 `jsonschema.RefResolver` DeprecationWarning（警告非失败；B0 起即有，与本层判据无关）。

---

## 六、产物清单（全部位于 `test_reports/f24/channelA/L0/`）

| 产物 | 角色 |
|---|---|
| `run_l0.py` | 四片 runner（顺序执行；timeout=300/子命令、无窗、资源阈值 assert、deadline 2100s、迭代上限 7、期望前沿/vs_r00 结账内建） |
| `L0-a.txt` … `L0-d.txt`（+ `L0-c-1/-2`、`L0-d-1/-2/-3` 原始片） | 逐片原始输出（头字段：cmd/cwd/rc/elapsed/parsed/selfcheck） |
| `selfcheck.md` | 器械自检表（观测动作发生性，N>0 逐项） |
| `redproof.py` / `redproof.md` / `redproof.json` / `redproof_out_red.log` / `redproof_out_green.log` | 红先证两跑制（RED 13/13 AssertionError；GREEN 13/13 通过；shell 退出码双 0） |
| `numbers.json` | A-00 §4.3 数字链（run_id/env/shards/totals/vs_r00；4 片 + 7 子命令全数值） |
| `results.json` | 机器可读全量结果（含 preflight 16 项存在性核对、每子命令 rc/elapsed/parsed/selfcheck） |

**复算入口**：重跑本层 = `python -X utf8 test_reports/f24/channelA/L0/run_l0.py`（幂等，覆盖本目录产物）→ `python -X utf8 redproof.py red` → `... green`。

---

## 七、三段交接（rules-5 §二）

- **(1) 工程过程**：读 A-00 runbook §二/§三 L0 + §七 + spec §6.2/§七 + checklist §2.2 + `AGENTS.md §4.10/§4.13/§4.16` + R-00 基线 → 16 项目标路径 preflight 全核（含 tests/contract 两文件在子目录之实况）→ 写 `run_l0.py`（四片/7 子命令，照 runbook §三命令 + 内建护栏）→ 首轮全量（发现 cherry `--silent` 吞参 + 元数据键缺陷）→ 器械校正 + 复跑 → L0-a 9F 归因取证（登记链三重核对 + 平行 L2 包互证 + 四轮红集稳定性）→ `redproof.py` 两跑（RED/GREEN 双 0，shell 复验）→ `numbers.json`/`selfcheck.md` 结账 → 本记录定稿。
- **(2) 交接状态**：**本层执行已完成（未越级宣称闭合）**——4/4 片在案、器械自检 7/7、红先证双跑成立、0 未归因差异；L0-a 9F 为已登记历史债务（建议 A-07/A-08 白名单化，逐条归因）。**待 A-07（覆盖审计）与 A-08（全量复跑）消费本目录产物判定**。
- **(3) 最终结果**：**L0 = 3 green + 1 red-attributed + 0 undecidable**；核心数字：契约 114c=105P+9F（9F 历史债务）/ 三族标准名 6P / m9·m10 depDag 4T+5T / py 守卫 42P / m9 assert 4T / cherry mock guard 2T；两跑制 RED 13/13 + GREEN 13/13；vs R-00 零未归因劣化。

---

*文件：`test_reports/f24/channelA/L0/summary.md`｜产出：f24 A-01（2026-10-17）｜状态：已执行，待 A-07/A-08 收口*
