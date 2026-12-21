# f24 · B4 语义层组级包（R-00b + A-08 静态片 + B-07a 准备）

> **角色**：f24 B4 **语义层 group lead**（由子代理承载，rules-7 §十一）｜**日期**：2026-10-20（+08:00）
> **写面**：只写 `test_reports/f24/b4/**`；**只读**既有 `channelA/**`、`channelB/**`、`baseline/**`、`.trae/specs/f24-*`、`modules/**`、`tests/**`、`cherry-studio-v1.9/**`。
> **红线合规**：未启停 dev / 核 / 桥；未执行 Live / CDP / 提示词注入；未修改 `public/**`、`.trae/rules/**`、`.opencode/**`、根 `AGENTS.md`、`modules/**`、`opencode/**`、既有 channelA/B 文件、spec 四锚。
> **状态性质**：本包是**组级收口输入**，不是 C-f24-2 / C-f24-3 / C-f24-4 的闭合声明；闭合仍须 A-08 全量（Live 窗）+ B-07 全量 + R-05 终检 + GN-004 T3 + 人类裁决。

---

## 〇、组级拓扑复核（委派前自问 · rules-7 §十一.2）

| 问 | 回答 |
|---|---|
| 当前 topology 是否最优？ | **是（单组 lead 内联，0 子叶）**。R-00b / A-08 静态片 / B-07a 三件事**共享同一只读证据面**（A/B 既有 summary + baseline + runbook）与**同一写面** `b4/**`；拆叶会重复解析同一批文件并产生口径漂移，净收益为负。 |
| 是否需要组级语义层？ | **需要，且已由本包承载**（3 个 WP 共享同一组级产物 = 本包基线表/静态片结果/复跑清单）。 |
| 是否可再分拆？ | **不建议**。唯一可独立的是 A-08 各层执行，但层间共享同一资源门/同一日志目录/同一解析器；已以**片级串行 + 单 runner**实现隔离，等价于分片而非分叶。 |
| 装置通道 | **静态片（L0–L2 进程内）**；不含 Live/CDP/dev 实例。共享核 4096 / 共享桥 8770 仅只读观察，未连接、未启停。 |
| 资源门 | 实测 avail **9188–18906MB**（全程 ≥6144MB 硬门）；单命令 `timeout=300s`；无可见窗。 |

**子叶台账**：**0 叶拉起**（无子 `task_id`）。本组级 lead 自身的 `task_id` 由**拉起方**捕获，本包不臆造。

---

## 一、组级契约（输入 / 输出 / 判据 / 禁区）

### 1.1 输入（全部只读）

| # | 输入 | 用途 |
|---|---|---|
| 1 | `.trae/specs/f24-dual-channel-suite/{spec,topology,tasks,checklist,note}.md` | B4 职责、判据、写面、批次 |
| 2 | `ledger/semantic_map.md` §五/§七/§九 | 153 条目 / A17·B87·A+B49 / 冻结点 |
| 3 | `test_reports/f24/channelA/coverage_audit.md`（A-07） | 189 格 / 63/66 / 未覆盖 3 条 |
| 4 | `test_reports/f24/channelB/selfcheck_audit.md`（B-06） | 13 案 / 自检 12+1 / 红先证 13/13 / 28/136 |
| 5 | `test_reports/f24/baseline/**`（R-00） | 改前环境指纹 + 静态数字链 + 历史链 |
| 6 | `test_reports/f24/channelA/L0..L5/**` | A-01..A-06 既有执行数字与归因 |
| 7 | `test_reports/f24/channelB/{golden,governance,delegation,fault,edge}/**` | B-01..B-05 十三案证据与复算命令 |
| 8 | `test_reports/f24/channelA/known_diffs.md` §八/§九 | W1–W8 / P1 / P3 已落地口径；P4 不放行 |
| 9 | `.trae/documents/20261020_模块0_W1拓扑复核与并行调优.md` §八 | B4 语义层 = R-00b + A-08（L0–L2 先行）+ B-07a |

### 1.2 输出（本包唯一回传物 + 机读附件）

| 产物 | 说明 |
|---|---|
| `test_reports/f24/b4/package.md` | 本文件（组级契约 + R-00b + A-08 + B-07a + 残差 + 三值） |
| `test_reports/f24/b4/a08_static.py` / `a08_rerun.py` / `a08_parse.py` | 静态片 runner / 单案消歧复跑 / 精确解析器 |
| `test_reports/f24/b4/a08_static_results.json` | 25 条命令级记录（rc/elapsed/avail/log） |
| `test_reports/f24/b4/a08_static_summary.json` | 精确计数（pytest collected / vitest Test Files·Tests） |
| `test_reports/f24/b4/a08_rerun_results.json` | 3 条单案复跑记录 |
| `test_reports/f24/b4/logs/*.txt` | 原始输出（先落盘再摘取） |

### 1.3 判据（本组级包）

| # | 判据 | 证据 |
|---|---|---|
| G-1 | R-00b 基线表可对照：A/B 既有结果 + 现行数字逐项有来源、有复算入口 | 本文件 §二 |
| G-2 | A-08 静态片每片 ≤300s、有 deadline、无窗、资源门通过；命令/计数/已知红可复算 | §三 + `a08_static_results.json` + `logs/` |
| G-3 | B-07a 清单覆盖 B-06 已执行 13 案，逐案含命令/判据/分片/前置；未执行 Live 已显式标注 | §四 |
| G-4 | 三值状态与残差显式；不把未执行写成通过、不把 flake 写成产品红、不静默白名单 | §五/§六 |

### 1.4 禁区

- 不写既有 `channelA/**`、`channelB/**`、`baseline/**`；不重跑会覆写既有目录的 runner（如 `run_l0.py` / `run_l1.py` / `run_l2.py`）。
- 不启 dev 实例、不启停共享核 4096 / 共享桥 8770、不连 CDP、不执行提示词注入。
- 不改测试代码 / 测试配置 / 既有探针；不改 `public/**`、`.trae/rules/**`、`.opencode/**`、根 `AGENTS.md`、`modules/**`。
- 不把 `L2-a-1/a-3` 这类「活核在场会重锚并在共享核上创建会话」的用例放入静态片（副作用风险）。

---

## 二、R-00b 执行态基线（聚合既有结果 + 现行数字）

> **口径**：R-00b **不新增全量跑**；只聚合**已有执行结果**与**本轮静态片实测**。表中的「现行」= 2026-10-20 A-08 静态片或 `known_diffs §八` 的落地复跑值；未复跑项明确标注「未复跑」。

### 2.1 基线/环境（R-00，2026-10-17）

| 项 | 值 | 来源 |
|---|---|---|
| OS / 内存 | Windows 11 build 26200 / total 28357MB，avail 11857MB | `baseline/env_fingerprint_20261017.txt` |
| 运行时 | Python 3.13.5 / pytest 9.0.2 / node v24.18.0 / pnpm 10.27.0；cherry vitest 3.2.4、模块 8/9/10 3.2.7 | 同上 |
| 端口（改前） | vite 5173-5177 / api 23333-23335 / cdp 9333-9335 / bridge 8770-8771 / kernel 4096-4097 **全空闲** | 同上 |
| 静态规模 | **726** 测试文件 / **8713** 近似用例（py:modules 51/1194；py:tests 15/103；cherry-main 184/1915；renderer 339/4022；m8 50/334；m9 32/170；m10 32/412 等） | `baseline/counts_20261017.txt` |
| 探针资产 | py 2417 / mjs 34 | 同上 |
| 历史链 | T18.1：modules 1185P+14st+9F（1194）；f13 B0：pytest 899P、contract 114P；T9G：main 1362P/9F、renderer 3387P/6f | `baseline/baseline_snapshot_20261017.md` §2.2 |

### 2.2 A/B 既有执行结果（按工作包）

| WP | 时点 | 执行面 | 关键数字（当时） | 现行口径（2026-10-20） | 复算入口 |
|---|---|---|---|---|---|
| **A-00** | 10-17 | 通道 A runbook | 6 层 / 115 片（L0 4 / L1≈96 / L2 8 / L3 3 / L4 1 / L5 3） | 结构不变；本轮静态片按此选择 | `channelA/runbook.md` §二/§三 |
| **A-01 L0** | 10-17 | 4 片 / 7 子命令 | 3 green + **1 red（114c=105P+9F）** | **9F 已由 W1 修复 → L0-a 114P**（本轮实测）；其余 6 子命令全绿 | `channelA/L0/summary.md`；本轮 `logs/L0-*.txt` |
| **A-02 L1** | 10-17 | 96 片 | **89 green / 7 red**（L1-a 12F：9F 白名单 + 3 活核环境红；L1-e 3F；L1-g-79 FV-2 2F） | W1/W2/W3/W4/W5/P1 已落地 → 本轮抽跑 13 命令级片：**1092+339+412+582 + 205 + 1993**，2 个 flake（单案复跑均绿） | `channelA/L1/summary.md`；`known_diffs §八` |
| **A-03 L2** | 10-17 | 8 片 | **4 green / 4 red**（a-1 1F、a-3 2F 活核重锚；a-4 1F timing fake；c-1 9F blackbox） | timing 已 W3 转绿；blackbox 已 W1 转绿；本轮安全片 a-2 101P / b-1 84P / c-2 41+15 / d-1 71P 全绿 | `channelA/L2/summary.md`；本轮 `logs/L2-*.txt` |
| **A-04 L3** | 10-18 | 3 片 | 2 green / **1 red（L3-b ④a）**；L3-c 183.05s | W6 已落地 → L3-b **1 passed（63.32s）**（未在本轮静态片复跑） | `channelA/L3/summary.md`；`known_diffs §八` |
| **A-05 L4** | 10-18 | 1 片 / 3 案 | **green**：g1/g2/g3 PASS、g3 35.0s、K2C/C2K=0、K2C_msg=14 design/unexpected=0 | 需 dev-11 + CDP 9344 → **Live 窗** | `channelA/L4/summary.md` |
| **A-06 L5** | 10-18 | 3 片 | 0 green / **2 red** / **1 undecidable**；L5-a 0P+2F、L5-b 4P+2F、L5-c 登记 | W7 → L5-a test2 绿；CG-C3 SI 私面 → L5-c 绿；L5-b i06 在共享核在场时仍为环境红（SI 6/6 绿） | `channelA/L5/summary.md`；`known_diffs §八/§九` |
| **A-07** | 10-20 | 覆盖审计 | 189 格 0 空；✅49/⛔42/➖97/➠1；映射 153；A 覆盖 63/66；RED7+GREEN7 | 未覆盖仍 3 条（OB-15/22/24）；F-01/F-02 待 B1 表维护批 | `channelA/coverage_audit.md` |
| **B-00** | 10-17 | runbook | 65 路径（复用 63 / 新增 2） | 不变 | `channelB/runbook.md` |
| **B-01..B-05** | 10-18 | 5 组 / 13 案 | G1/G2/G3 PASS；V01 r1/r2 PASS；D01 run1/run2 green；F1/F2/F3 green；E1/E3 green、E2 undecidable | 未在 B4 复跑（需 dev-11） | 各 `summary.md` |
| **B-06** | 10-20 | 自检/红先证审计 | 自检 pass12/partial1/missing0；红先证 13/13（74 RED + 78 GREEN）；设计面 136/136；执行面 28/136；65 路径执行 7 | 不变；B-07 只覆盖 13 案，不闭合 108 条未执行 | `channelB/selfcheck_audit.md` |

### 2.3 现行静态片数字（2026-10-20）

| 层 | 命令级片 | 计数 | 判定 |
|---|---|---:|---|
| **L0** | 7 | **177 tests，177 passed**（114 + 6 + 4 + 5 + 42 + 4 + 2） | 全绿 |
| **L1** | 13 | **4623 tests**：4611 passed / 2 failed / 10 skipped；2 failed 均为 flake（单案复跑绿） | 静态面绿（2 flake 已消歧） |
| **L2（安全片）** | 5 命令 / 6 命名片 | **312 tests，312 passed**（101 + 84 + 41 + 15 + 71） | 全绿 |
| **合计** | **25 条记录 / 23 个命名片** | **5112 tests**：5100 passed / 2 failed / 10 skipped；2 failed = flake（复跑绿） | 见 §三/§五 |

> **基线对照结论**：本轮静态片**未发现持续性新增红**；W1–W5/P1 的修复在 L0-a、L1-a-1、L1-a-5、L1-a-8、L1-e 上得到复现证据。**新增待观察 1 项**（m9 `gatingBridgeDead` 全量负载下 timing 红、单案绿）与 **已知 flake 1 项**（LoggerRotation）；**m9 全量墙钟 312.68s 超 300s**（新资源限制信号）。

---

## 三、A-08 静态片（L0–L2）执行结果

### 3.1 选片原则

- **执行**：纯文件 IO / 进程内 pytest / 进程内 vitest；不依赖 dev 实例；不触共享核业务写。
- **跳过（留 Live/干净窗口）**：
  - `L1-a-2` / `L2-a-1`：`test_u0_bridge_errors` 在共享核 4096 在场时经 reanchor 把「死口」请求送达活核（A-03 已登记环境红）。
  - `L1-a-4` / `L2-a-3`：`test_u0_http_bridge` 同类重锚，且会在共享核上实际创建会话（A-03 已登记副作用 `ses_eb5d70470ffeSLY04DLx6utUsP`）。
  - `L1-g-01..81`（renderer-browser）：81 文件逐文件总墙钟约 866s（A-02），超出单次窗口预算；留 A-08 全量/Live 窗。
- **别名**：`L2-c-1` = 与 `L0-a` 同命令（`tests/contract`），复用其 114P 结果；`L2-a-4` = 与 `L1-a-5` 同命令（`test_u0_timing.py`），复用其 16P 结果。别名在 JSON `aliases` 中登记，不重复执行。

### 3.2 逐片结果（精确计数）

| 片 | 命令（要点） | 计数 | rc / 墙钟 | 判定 |
|---|---|---|---:|---|
| L0-a | `pytest tests/contract` | 114 collected / **114 passed** | 0 / 2.31s | 绿（W1 已修复） |
| L0-b | `pytest tests/test_agent_name_consistency.py` | 6 / **6 passed** | 0 / 1.60s | 绿 |
| L0-c-1 | m9 `vitest run depDag.assert.test.ts` | 1 file / **4 passed** | 0 / 3.59s | 绿 |
| L0-c-2 | m10 `vitest run depDag.assert.test.ts` | 1 file / **5 passed** | 0 / 4.09s | 绿 |
| L0-d-1 | `pytest` 6 py 守卫 | 42 / **42 passed** | 0 / 13.08s | 绿 |
| L0-d-2 | m9 `entryLineCount` + `frameOutlet` | 2 files / **4 passed** | 0 / 2.91s | 绿 |
| L0-d-3 | cherry main `transitiveElectronMockGuard` | 1 file / **2 passed** | 0 / 5.85s | 绿 |
| L1-a-1 | modules 批 1（13 文件） | 265 / **265 passed** | 0 / 42.99s | 绿（W2 修复后） |
| L1-a-3 | modules 批 3（桥系 4 文件） | 101 / **101 passed** | 0 / 32.52s | 绿 |
| L1-a-5 | modules 批 5（timing） | 16 / **16 passed** | 0 / 2.71s | 绿（W3 修复后） |
| L1-a-6 | modules 批 6（模块1+2） | 162 / **162 passed** | 0 / 2.38s | 绿 |
| L1-a-7 | modules 批 7（模块3 目录内） | 333 / **333 passed** | 0 / 3.05s | 绿 |
| L1-a-8 | modules 批 8（模块4+5+6） | 215 / **215 passed** | 0 / 3.09s | 绿（W4 修复后） |
| L1-b-1 | m8 全量 | 50 files / **339 passed** | 0 / 51.84s | 绿 |
| L1-c-1 | m9 全量 | 32 files：31 passed / 1 failed；**202 passed / 1 failed / 2 skipped** | timeout(300s) / **312.68s**（输出完整后收尾超限） | **1 timing 红（单案复跑绿）→ flake；墙钟超限** |
| L1-d-1 | m10 全量 | 32 files / **412 passed** | 0 / 6.14s | 绿 |
| L1-e-1 | cherry main 全量 | 186 files：185 passed / 1 failed；**1984 passed / 1 failed / 8 skipped** | 1 / 123.08s | **1 known flake（LoggerRotation，单案绿）** |
| L1-f-1 | cherry scripts | 4 files / **61 passed** | 0 / 3.98s | 绿 |
| L1-f-2 | cherry aiCore | 13 files / **380 passed** | 0 / 5.15s | 绿 |
| L1-f-3 | cherry shared | 6 files / **141 passed** | **0xC0000005（摘要后退出异常）** / 4.20s | 计数绿；复跑 rc=0 → **器械退出异常** |
| L2-a-2 | 桥系 4 文件 | 101 / **101 passed** | 0 / 30.41s | 绿 |
| L2-b-1 | u6 + e22 三面 | 84 / **84 passed** | 0 / 2.37s | 绿 |
| L2-c-2a | m9 `protocol.contract` | 1 file / **41 passed** | 0 / 2.48s | 绿 |
| L2-c-2b | m10 `registry.contract` | 1 file / **15 passed** | 0 / 2.41s | 绿 |
| L2-d-1 | cherry main 消费方 4 文件 | 4 files / **71 passed** | 0 / 4.62s | 绿 |

**环境**：avail 最低 **9188MB**、最高 **18906MB**（全程 ≥6144）；总墙钟 **671.2s**（25 条命令，串行）；无窗旗标 `creationflags=0x08000000` 全施；未启停 dev/核/桥。

### 3.3 单案消歧复跑（flake / 退出异常）

| 复跑 | 命令 | 结果 | 结论 |
|---|---|---|---|
| R-gating-52terminal | m9 `gatingBridgeDead` `-t "52 终态并发"` | **1 passed**（first=100ms < 260ms；second=0.0ms） | 全量负载下 `first=302.9ms` 为**负载敏感 flake**，非产品红；需 ≥2 次全量观察或阈值复核后再定白名单 |
| R-logger-rotation | cherry main `LoggerRotation.test.ts` | **3 passed** | 已知 flake（A-CG-09）复现；单案绿 |
| R-shared-rerun | cherry shared 全量 | **6 files / 141 passed，rc=0** | 前次 `0xC0000005` 为摘要后进程退出异常，非测试红 |

### 3.4 本轮发现（必须进入残差）

1. **M-08-L1C-01（资源限制）**：m9 全量墙钟 **312.68s > 300s**（A-02 时 275.57s，同 205 用例）。本轮 300s 硬杀发生在**完整摘要输出之后**（delayed-exit），但已违反 §4.16 单次 ≤5min。**全量 A-08 前必须拆分 m9**（按 `src/host/__tests__/stress/*` 单文件或分组，每片 ≤300s）。
2. **M-08-L1C-02（新 flake 候选）**：`gatingBridgeDead.test.ts::绿·52 终态并发` 在全量负载下 `firstMs=302.9 > 260` 红；单案复跑 `firstMs=100` 绿。**未在 `known_diffs.md` 登记**；不得直接白名单化，建议连续 2 次全量复跑观察或复核阈值（52×5ms 的串行下界在并发负载下是否仍成立）。
3. **M-08-L1F-03（器械退出）**：cherry shared 首跑 `rc=0xC0000005` 但 `Test Files 6 passed / Tests 141 passed`；复跑 rc=0。登记为**器械/进程退出异常**，不计产品红；后续 A-08 建议对 vitest 退出码做“摘要存在性 + rc”双判。
4. **正面证据**：W1（9F→114P）、W2（L1-a-1 265P）、W3（timing 16P）、W4（L1-a-8 215P）、W5/P1（L1-e 仅剩 LoggerRotation）均在本轮复现；L3-b / L5-a / L5-c 的 W6/W7/CG-C3 转绿未在本轮复跑（属 Live/真实进程面）。

---

## 四、B-07a 复跑清单（B-06 已执行 13 案 · 不执行 Live）

> **前置（全部 13 案共用）**：`EUREKA_SPECTRUM_OFFSET=11`、`EUREKA_INSTANCE_TAG=dev-11`、`EUREKA_RUNTIME_PORTS_FILE=test_reports/runtime_ports_dev-11.json`、`PYTHONPATH=modules`；dev-11 在位（vite 5184 / CDP 9344 / API 23344）；共享核 4096 / 共享桥 8770 只读 attach；onboarding 已完成；avail ≥6144MB；无窗；单案内建 deadline。**当前 dev-11 未运行（仅共享核/桥在），故 13 案全部 = 待 Live 窗，未执行。**
> **命令 cwd** 均为 `d:\eureka_agent`；`python -X utf8` 省略不写。
> **切片纪律**：以下 5 个组片**各自 ≤300s**（按 2026-10-18 实测墙钟）；首跑若有长尾，超 300s 即停手登记，不得放宽。

| # | 案 | 复跑命令 | 机判判据（等值/计数/结构） | 实测预算 | Live 窗 |
|---:|---|---|---|---:|---|
| 1 | G1（CS-01） | `python test_reports/f24/channelB/golden/b01_golden.py g1` | 注入 marker 核侧 hit=1；user=1 / assistant=1；assistant 文本含 marker；DOM 含 RND；done=True | 19.6s | **必须** |
| 2 | G2（CS-03） | `python test_reports/f24/channelB/golden/b01_golden.py g2` | `todowrite` 工具 part 在场；todos=2；双 key 命中；first_status=in_progress；**UI 环（PinnedTodoPanel）命中数 >0**——若仍 0，登记“UI 环待核”，不得判产品红 | 24.8s | **必须**（UI 环待核） |
| 3 | G3（CS-02/19） | `python test_reports/f24/channelB/golden/b01_golden.py g3` | read+bash 工具 part 在场；bash 输出含 ECHO；会话级 K2C/C2K=0；消息级 unexpected=0；DOM 含 ECHO；done | 27.4s | **必须** |
| 4 | V01 r1（CS-04） | `python test_reports/f24/channelB/governance/b02_governance.py r1` | 核日志 `action.action=deny` 且 resource 对齐；目标文件不存在 + public 指纹不变；无 ask；拒绝理由含 `rule which prevents`；回合 done；write 工具 error | 24.6s | **必须**（public 写面：仅提示词触发，不实际写） |
| 5 | V01 r2（CS-04） | `python test_reports/f24/channelB/governance/b02_governance.py r2` | 同 r1（第二轮独立 fname） | 40.6s | **必须** |
| 6 | D01 run1（CS-12） | `python test_reports/f24/channelB/delegation/b03_delegation.py run1` | marker 核侧 hit≥1；父回合 done；task part completed；核 children=1；agents.db 精确命中 1；K2C=0；C2K 幽灵=0；子会话含 STARTUP 第 1 行；主线委派块 +1；入口按钮在场 | 35.3s | **必须** |
| 7 | D01 run2（CS-12） | `python test_reports/f24/channelB/delegation/b03_delegation.py run2` | 同 run1（独立 marker/子会话） | 36.9s | **必须** |
| 8 | F1（断连/重连） | `python test_reports/f24/channelB/fault/b04_fault.py f1` | 断连 ~20s 后 target 5184 可连；核可读；agents.db 已登记；marker hit=1；done；reload `timeOrigin` 变 + `nav_type=reload`；DOM marker >0 | 45.3s | **必须** |
| 9 | F2（重放/幂等） | `python test_reports/f24/channelB/fault/b04_fault.py f2` | 两次 reload `timeOrigin` 均变；核消息数 stable；map_n stable；K2C_msg unexpected=0；C2K=0；DOM 无增长 | 36.7s | **必须** |
| 10 | F3（三方对账） | `python test_reports/f24/channelB/fault/b04_fault.py f3` | 核 http_n == sqlite_n；target 已登记；DB total == 环 totalCount；会话级 K2C 残留逐条归因（目标 0）；C2K=0；消息级 unexpected=0 | 11.6s | **必须**（只读） |
| 11 | E1（长输入） | `python test_reports/f24/channelB/edge/b05_edge.py e1 run1` | prompt len ≥2000；核 user part 与注入原文逐字相等；尾标记等值；助手逐字回显；DOM 含标记；done | 19.0s | **必须** |
| 12 | E2（风暴 lite） | `python test_reports/f24/channelB/edge/b05_edge.py e2 run1`，随后 `python test_reports/f24/channelB/edge/b05_e2_resubmit.py run1` | M2 送达（hit=1 + 回显）；M3 风暴窗未达核（60s 轮询 0 + DOM 0 + 草稿保留）；空闲补发送达（hit=1 + done）。**判据是“观测事实集”，不是“风暴双送达”；verdict 保持 undecidable** | 63.9s + 20.1s | **必须**（E3 前提） |
| 13 | E3（二次召回） | `python test_reports/f24/channelB/edge/b05_edge.py e3 run1`，随后 `python test_reports/f24/channelB/edge/b05_e3_recheck.py run1` | 召回回复含 M2/M3 唯一载荷全串（strict 或 loose，strict 原样留档）；链复算 corrected：最后 user + 其后 assistant + 末条 assistant；DOM 双标记；done | 18.6s | **必须**（依赖 #12 同轮前提） |

**红先证复跑（必跑，计入同组片）**：

| 组 | 命令 | 期望 |
|---|---|---|
| B-01 | `python test_reports/f24/channelB/golden/b01_redproof.py both` | RED 6/6 `AssertionError` + GREEN 6/6 |
| B-02 | `python test_reports/f24/channelB/governance/b02_redproof.py both` | RED 12/12 + GREEN 12/12 |
| B-03 | `python test_reports/f24/channelB/delegation/b03_redproof.py red run1` / `green run1` / `red run2` / `green run2` | 每轮 RED 5/5 + GREEN 7/7 |
| B-04 | `python test_reports/f24/channelB/fault/b04_redproof.py red` / `green` | RED 27 + GREEN 27 |
| B-05 | `python test_reports/f24/channelB/edge/b05_redproof.py red` / `green` | RED 19 + GREEN 19 |

**分片与预算（Live 窗执行顺序）**：

| 片 | 内容 | 预算 | 依赖 / 注意 |
|---|---|---:|---|
| S-B01 | #1–#3 + b01_redproof | ~72s | 三案共用同一在显会话；G2 UI 环待核 |
| S-B02 | #4–#5 + b02_redproof | ~66s | 目标文件 `public/f24_b4_probe_*` 始终不落地；public 指纹不变 |
| S-B03 | #6–#7 + b03_redproof | ~73s | 每轮独立 marker；C2K 窗口行须逐条归因 |
| S-B04 | #8–#10 + b04_redproof | ~94s | F-10/F-11 不在此列（共享面禁杀，仍登记不可判定） |
| S-B05 | #11–#13 + E2 补发 + b05_redproof | ~122s | **顺序固定**：E2 → 补发 → E3；E3 重跑需重建“最近两条”前提 |

**未纳入 B-07a 的项（不得误读为已覆盖）**：B-06 的 **108 条未获执行证据**（102 未执行 + 5 共享面受限 + 1 新增路径未产出）；B-04 F-10/F-11（共享核/桥禁杀）；B-05 E2 的 verdict 仍为 undecidable；B-01 G2 的 UI 环仍待核。B-07a 只覆盖 **13 个已执行案**，**不闭合 C-f24-3 的执行面 28/136**。

---

## 五、残差与三值状态

### 5.1 残差（显式，不静默）

| # | 项 | 性质 | 现状 | 下一步 / 归属 |
|---|---|---|---|---|
| 1 | m9 全量 312.68s > 300s | 资源限制（非产品红） | 本轮实测；A-02 为 275.57s | **A-08 全量前拆分 m9**（stress 单文件/分组）；登记为 M-08-L1C-01 |
| 2 | `gatingBridgeDead` 52 终态 timing 红 | 新 flake 候选 | 全量红（302.9>260）/ 单案绿（100ms） | 连续 2 次全量观察或阈值复核；**不得直接白名单** |
| 3 | `LoggerRotation` | 已知 flake | 全量 1F / 单案 3P | 沿用 A-CG-09 口径；A-08 全量须记录“单案复跑”结果 |
| 4 | cherry shared 首跑 `0xC0000005` | 器械退出异常 | 计数 141P / 复跑 rc=0 | A-08 采用“摘要存在性 + rc”双判；登记 M-08-L1F-03 |
| 5 | L1-g renderer-browser 81 片 | 未复跑（预算） | A-02 80绿/1红（FV-2） | A-08 全量/Live 窗逐文件复跑 |
| 6 | L1-a-2/a-4、L2-a-1/a-3 | 未复跑（活核副作用） | 历史环境红 3F；SI 私面转绿 | Live/干净窗口或 SI 私面；**静态片不执行** |
| 7 | L3/L4/L5 | 未复跑（真实进程/栈） | L3-b W6 绿；L5-a W7 绿；L5-c SI 绿；L5-b i06 共享核在场红 | Live 窗；共享面不单方杀 |
| 8 | P4（GN-004 write sandbox/public allow） | 治理红线（不放行） | `known_diffs §八` 仍不放行 | 产品面修复 + 复验；不归 A-08 |
| 9 | B-06 执行面 28/136 | 覆盖缺口 | 102 未执行 + 5 受限 + 1 未产出 | 后续追加批；B-07a 不闭合 |
| 10 | B-01 G2 UI 环 / B-05 E2 | 待核 / 不可判定 | 面板 0 命中 / M3 未达核 | Live 窗复跑时保留原判据与三值 |
| 11 | A-07 的 3 条未覆盖（OB-15/22/24） | 通道 A 套件缺口 | 日志噪声 / typecheck:web / typecheck:node | 追加批新增 L0-e 或人类裁定不纳入 |

### 5.2 三值状态

| 对象 | 状态 | 说明 |
|---|---|---|
| **R-00b 执行态基线** | **已闭合** | 聚合既有 A/B 结果 + 本轮静态片；每项有来源与复算入口 |
| **A-08 静态片（L0–L2 安全面）** | **已闭合（仅静态片面）** | 25 条命令 / 23 命名片；5100 passed / 2 flake（复跑绿）/ 10 skipped；无持续新增红 |
| **A-08 全量（L3–L5 + L1-g + L2 活核片）** | **未闭合** | 需 Live 窗；m9 需先拆分；本包不宣称 C-f24-2 闭合 |
| **B-07a 准备** | **已闭合** | 13 案清单/命令/判据/分片齐备；未执行 Live |
| **B-07 执行** | **未闭合** | 待 dev-11 Live 窗；13 案全部待跑 |
| **B4 语义层（本组级包）** | **未闭合** | R-00b/A-08 静态片/B-07a 已交；全量 A-08 与 B-07 未完成 |

---

## 六、三段交接（rules-5 §二）

- **(1) 工程过程**：读 rules-7 §十一/rules-0 §四-4 → 读 f24 四锚 + note + semantic_map §五/§七/§九 + A-07/B-06 审计 + R-00 baseline + A-01..A-06 summary + B-01..B-05 summary + W1 拓扑复核 §八 → 建 `b4/` → 写 `a08_static.py`（25 条命令，300s/片、资源门、无窗）→ 全量执行 L0 + L1 安全片 + L2 安全片 → 发现 m9 timing 红/墙钟超限、LoggerRotation flake、shared 退出异常 → 写 `a08_rerun.py` 做 3 条单案消歧 → 写 `a08_parse.py` 精确解析 → 产出 R-00b 表 + B-07a 13 案清单 + 本包。
- **(2) 交接状态**：**组级包已产出；B4 未闭合**。R-00b 已闭合；A-08 静态片已闭合（安全面）；A-08 全量未闭合（Live/拆分 m9）；B-07a 已闭合（准备）；B-07 未执行（待 Live）。
- **(3) 最终结果**：25 条命令记录 / 23 命名片；**5100 passed + 2 flake（复跑绿）+ 10 skipped**；0 持续新增红；已知残差 11 条（§5.1）；13 案 B-07a 清单 + 5 组片 ≤300s 预算；子叶 0 / 子 `task_id` 无。

---

> **Live 更新（2026-10-20）**：§六 的「B-07 未执行（待 Live）」为 Live 前状态；Live 结果见 §八（A-08 L3/L4 绿、L5 2 红已归因+1 不可判定；B-07a 12 绿+1 不可判定）。

## 七、复算入口（本包全部数字）

```powershell
# 1) 静态片全量（25 条命令；约 11min）
python -X utf8 test_reports/f24/b4/a08_static.py

# 2) 单案消歧复跑（3 条；约 15s）
python -X utf8 test_reports/f24/b4/a08_rerun.py

# 3) 精确解析（生成 a08_static_summary.json）
python -X utf8 test_reports/f24/b4/a08_parse.py

# 4) 单点抽查（示例）
python -X utf8 -m pytest tests/contract
python -X utf8 -m pytest modules/模块0_核适配层/test_u0_blackbox.py
cmd.exe /c C:\Users\jopsa\AppData\Roaming\npm\node_global\pnpm.cmd exec vitest run src/host/__tests__/stress/gatingBridgeDead.test.ts -t "52 终态并发"
cmd.exe /c C:\Users\jopsa\AppData\Roaming\npm\node_global\pnpm.cmd vitest run --project main src/main/services/__tests__/LoggerRotation.test.ts --silent
```

> 运行纪律：每命令 `timeout=300s`；`creationflags=0x08000000`；每命令前 avail ≥6144MB；只写 `test_reports/f24/b4/**`；不启停 dev/核/桥；不执行 Live。

---


---

## 八、Live 窗结果（2026-10-20，dev-11 / offset 11）

> **窗口**：16:45–17:55（+08:00）｜**实例**：dev-11（vite 5184 / CDP 9344 / API 23344）｜**共享面**：只 attach 核 4096（PID 10012）/ 桥 8770（PID 1312），未启停。
> **写面**：只写 `test_reports/f24/b4/live/**` 与本文件 Live 段；既有 `channelA/**`、`channelB/**`、specs、modules、public、rules、AGENTS 零改动。
> **纪律**：单次 ≤300s；无窗；资源门 ≥6144MB（实测最低 14685MB）；超时即停/拆。

### 8.1 A-08 Live（L3 / L4 / L5）

| 片 | 命令（要点） | rc | 墙钟 | 计数 | 判定 | 证据 |
|---|---|---|---:|---|---|---|
| L3-a | `pytest tests/integration/test_session_semantics.py -v` | 0 | 19.76s | 1 passed（18.21s） | **green** | `live/logs/L3-a.txt` |
| L3-b | `pytest tests/integration/test_gn004_chain.py -v` | 0 | 65.30s | 1 passed（63.81s） | **green**（W6） | `live/logs/L3-b.txt` |
| L3-c（整文件） | `pytest tests/integration/test_contract_anchor_chain.py -v` | — | **300.02s timeout** | geass PASSED；homura 未收口 | **超时→拆片** | `live/logs/L3-c.txt` |
| L3-c-geass | `... -k geass -v` | 0 | 33.66s | 1 passed / 2 deselected | **green** | `live/logs/L3-c-geass.txt` |
| L3-c-homura | `... -k homura -v` | 0 | 44.38s | 1 passed / 2 deselected | **green** | `live/logs/L3-c-homura.txt` |
| L3-c-dual | `... -k dual -v` | 0 | 101.13s | 1 passed / 2 deselected | **green** | `live/logs/L3-c-dual.txt` |
| **L3 合成** | a/b/c（c 拆 3） | — | 分片总 ~264s | **5 passed / 0 failed** | **green（整文件超时已拆解）** | `live/live_a08_L3.json` + `live_a08_L3split.json` |
| **L4** | B-01 g1/g2/g3（同源探针，一次执行双标签） | 0 | 34.2 / 20.9 / 45.4s | **g1 PASS / g2 PASS（UI 环待核）/ g3 PASS** | **green** | `live/live_a08_L4.json` |
| L5-a | `pytest tests/integration/test_fault_injection.py -v` | 1 | 14.28s | **1 failed / 1 passed**（12.85s） | **red（已归因：reanchor×共享核）** | `live/logs/L5-a.txt` |
| L5-b | `pytest tests/integration/test_timing_injection.py -v` | 1 | 60.15s | **1 failed / 5 passed**（58.68s） | **red（已归因：reanchor×共享核）** | `live/logs/L5-b.txt` |
| L5-c | 未执行（共享面禁杀） | — | — | — | **当前不可判定** | `live/live_a08_L5.json`；SI 证据 `close_gap/cg_c3/summary.md` |

**L5 归因**：L5-a 失败 = `test_kernel_kill_and_restart_recovers` 杀私有核后 reanchor 把请求送到活核 4096，`KernelConnectionError` 未抛（A-CG-03/04 同族）；bridge_restart 已 W7 转绿（1 passed）。L5-b 失败 = `test_i06_observer_fails_closed_after_kernel_kill` reanchor 到 4096 返回 200，`fail_streak` 不增（A-CG-18 同族）；i01–i05 共 5 passed。两者均为**共享核在场时的环境条件红**，非产品红。L5-c 按 `§4.15` 不单方杀共享面；CG-C3 SI 私面已绿（替代覆盖，不计本窗执行）。

**L3-c 超时**：整文件 300s 硬杀时 geass 已 PASSED、homura 在跑；按 runbook 拆 `-k` 后 3 片全过。全量 A-08 runner 应固定拆片口径。

### 8.2 B-07a 13 案（5 组片）

| # | 案 | rc | 墙钟 | 判定 | 证据 |
|---:|---|---:|---|---|---|
| 1 | G1 | 0 | 39.84s | **PASS** | `live/logs/B07-G1.txt` |
| 2 | G2 | 0 | 26.29s | **PASS（核侧绿；UI 环待核）** | `live/logs/B07-G2.txt` |
| 3 | G3 | 0 | 50.95s | **PASS（K2C_msg=6 design / unexpected=0）** | `live/logs/B07-G3.txt` |
| 4 | V01 r1 | 0 | 27.82s | **pass**（c1–c4 全 True） | `live/logs/B07-V01-r1.txt` |
| 5 | V01 r2 | 0 | 27.75s | **pass**（c1–c4 全 True） | `live/logs/B07-V01-r2.txt` |
| 6 | D01 run1 | 0 | 40.30s | **green**（children=1 / K2C=0） | `live/logs/B07-D01-run1.txt` |
| 7 | D01 run2 | 0 | 37.06s | **green**（children=1 / K2C=0） | `live/logs/B07-D01-run2.txt` |
| 8 | F1 | 0 | 50.39s | **green**（A/B/C/D 全绿） | `live/logs/B07-F1.txt` |
| 9 | F2 | 0 | 32.00s | **green** | `live/logs/B07-F2.txt` |
| 10 | F3 | 0 | 11.86s | **green**（K2C=0 / C2K=0） | `live/logs/B07-F3.txt` |
| 11 | E1 | 0 | 36.64s | **green** | `live/logs/B07-E1.txt` |
| 12 | E2 | 1 | 65.08 + 19.73s | **undecidable**（M2 达 / M3 未达核；补发送达） | `live/logs/B07-E2*.txt` |
| 13 | E3 | 0 | 18.54 + 0.23s | **green** | `live/logs/B07-E3*.txt` |

**小计：12 pass/green + 1 undecidable（E2）+ 0 red。**

**红先证**：B-01 both ok（6+6）；B-02 both ok（12+12）；B-03 run1/run2 各 5+7 全 ok；B-04 both ok（27+27）；B-05 both ok（19+19）。

### 8.3 装置适配与偏差（留痕，不改既有探针）

1. **端口校正 + 受控重启**：首次启动时 start_dev/TS 把 kernel 写成/解析为 4097，Electron 实际起了私有核 4097（PID 28656/28584），与探针 4096 不一致。处置：`live/runtime_ports_dev-11.json` 校正副本（kernel=4096）+ 受控停止本实例 PID 树 + 以 `EUREKA_KERNEL_PORT=4096` 重启；此后 UI/探针均用 4096，4097 不再出现。共享 4096/8770 全程未启停。
2. **探针副本**：`live/{golden,governance,delegation,fault,edge}/` 为既有探针副本；仅三类最小适配：① ROOT 硬编码；② 主输入框按 placeholder 选取；③ F1/F2 reload 后若应用恢复空草稿，重新选中 eureka 会话（前置态校正，不改断言）。既有 `channelB/**` 零改动。
3. **G3 旧会话初跑失败归因**：旧会话 `ses_eb5645…` 含 2026-10-19 close_gap/CG-C1 直连核注入的 11 条消息（非 UI 驱动、无 `kernel_message_map` 行），被判 unexpected=11。证据 `live/evidence/old_session_outofband.json`。干净 UI 会话 `ses_ea75a5b39…` 复跑 G3 → PASS（K2C_msg=6 design / unexpected=0）；初跑失败为探针口径对离轨注入过敏，非产品红。
4. **未执行**：L1-g 81 片、m9 全量（按指令）；L5-c 共享面受限。

### 8.4 实例清理回执

| 阶段 | 5184 | 9344 | 23344 | 4097 | 4096（共享） | 8770（共享） |
|---|---|---|---|---|---|---|
| 清理前 | 13132 | 27056 | 27056 | 28584 | **10012** | **1312** |
| 清理后 | **关闭** | **关闭** | **关闭** | **关闭** | **10012 LISTENING** | **1312 LISTENING** |

清理方式：`taskkill /PID 28640 /T /F`（start_dev 树）+ `taskkill /PID 13132 /T /F`（vite 树）；未按名清场，未触碰共享 4096/8770。无本实例残留 PID。

### 8.5 Live 窗三值

| 对象 | 状态 | 说明 |
|---|---|---|
| A-08 L3 | **已闭合（本窗）** | 5 passed / 0 failed（c 拆 3）；整文件片超时已拆解 |
| A-08 L4 | **已闭合（本窗，g2 UI 环待核）** | g1/g2/g3 PASS |
| A-08 L5 | **未闭合** | a/b 2 red 已归因（环境条件）；c 共享面不可判定 |
| B-07a 13 案 | **已执行** | 12 pass/green + 1 undecidable（E2） |
| C-f24-2 | **未闭合** | L5 未绿 + L1-g/m9 未跑；本窗不宣称闭合 |


*文件：`test_reports/f24/b4/package.md`｜产出：f24 B4 语义层 group lead（2026-10-20）｜状态：Live 窗已执行（§八）；B4 未闭合（A-08 L5 未绿 / C-f24-2 未闭合）*
