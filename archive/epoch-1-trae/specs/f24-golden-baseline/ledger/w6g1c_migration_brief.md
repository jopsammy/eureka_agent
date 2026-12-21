# W6-G1c · B2 11 案脚本 offset 迁移叶 · brief（静态迁移，无 live）

> **角色**：W6-G1c（B2 11 案脚本 offset 迁移叶）。**日期**：2026-11-08。
> **性质**：**静态接线迁移**（参数化 / 默认 fail-closed / 证据域隔离 / 分片方案）。**不跑 live、不起 dev、不注入、不碰 23333 / 共享核 4096 / 桥 8770、不动人类 Cherry 数据目录。**
> **写面**：`test_reports/f24gb/w6_g1c/**` + 本 brief + `test_reports/f24/ledger/w6g1c_migration_brief.md`（指针）。**未写** `public/**`、`current-note.md`、用户 `DECISION_SHEET.md`、产品码、rules、根 `AGENTS.md`、legacy `.trae/documents/f13-infra-sweep/evidence/**`。
> **四锚**：承接 W6-G1b / W1-B 的「四锚已读」口径；本叶复核 `checklist.md` 六值/硬闸门段，按委派 brief 执行，未重述全文。
> **规划三问**：Q1=否｜Q2=是｜Q3=是（改共享测试器械 + 共享核/桥只读语义；方案已由委派固定）｜定档=L2。
> **不宣称**：任何 case PASS / V-GB-2 / B2 / GB1 / 136↔65 / 基线可信；未把 `static_syntax_ok` 写成 case PASS。

---

## 〇、结论速览

| 项 | 结果 |
|---|---|
| 11 案迁移覆盖 | **11/11** 有迁移或明确不可迁移理由（migrated 6 / partial 4 / not_migratable 1） |
| 静态接线（wiring） | **11/11** 通过（锚点命中 + 无基线残留 + `compile()` 语法通过） |
| 默认拒绝基线 | **通过**：无 offset → `MISSING_PARAMS`；显式 `--cdp 9333` → `baseline_cdp_9333`；无 `--readonly-attach` → 11/11 被 4096/8770 门挡下；legacy outdir → `legacy_write_refused` |
| 证据域隔离 | **通过**：全部写入 `test_reports/f24gb/w6_g1c/**`；legacy 文件数 1506、case40 MD5 **前后不变** |
| 共享 bridge 写门 | **通过**：V11 默认 `shared_bridge_write_denied`；仅显式 `--allow-shared-bridge-write` 放行 |
| 双实例破坏性门 | **通过**：F09 恒被 `dual_instance_dedicated_window_required` + `second_instance_kill_destructive` 拒绝 |
| 静态自检 | **13/13 PASS**（S0–S12，2.78s，无 live） |
| 16 超墙 BLOCKED 分片 | **12 条已有机器可读分片**（`chains/long_shards.json`）+ **3 条补充分片/改探针**；**120s 默认不变；700s 仅 B2-04，不扩用** |

> **一句话**：把 11 案的端口/实例/证据/墙接线参数化并加默认 fail-closed；**没有跑任何 live**，所以本文件**不产出 case PASS**，只产出「可安全接线」的静态证据与下一批入口。

---

## 一、迁移架构（新增，不改原探针）

新增目录：`test_reports/f24gb/w6_g1c/`

| 文件 | 作用 |
|---|---|
| `offset_profile.py` | **唯一端口/证据解析器**：`EUREKA_SPECTRUM_OFFSET` / `--offset` + `--cdp/--api/--core/--bridge/--vite/--outdir`；默认 fail-closed；不联网、不起进程 |
| `case_specs.py` | **11 案迁移注册表**：硬编码锚点、文本替换、模块补丁、墙计划、disposition |
| `run_case_offset.py` | **通用 offset runner**：默认 `--dry-run`（只做内存替换 + 锚点校验 + `compile()`，**不注入**）；`--execute` 为受门控 live 路径（本批未执行）；正式 live 仍须经 F40 唯一入口 |
| `verify_static.py` | **静态自检**：S0–S12（参数解析 / 默认拒绝 / 47&45 干跑 / bridge 门 / 双实例门 / legacy 不变 / 证据域隔离） |
| `shard_plan.json` | 16 超墙 BLOCKED 的分片索引（引用 `long_shards.json` + 3 条补充，不复制 oracle） |

**设计原则**：原探针**零改动**（W1-B 同范式），替换在内存中完成；oracle / 判据 / 红先证**均不改**，只改接线 / 路径 / 墙。证据落本实例域，legacy 写面封死。

---

## 二、11 案逐项：改前 / 改后 / 默认拒绝 / 验证 / 未落

> 说明：`disposition` = `migrated`（接线已可跑）/ `partial`（接线可跑但墙或共享面需分片/专用窗口）/ `not_migratable`（默认拒绝，需另立窗口或改探针）。
> **所有 `wiring_ok` 只表示静态接线通过，不是 case PASS。**

### B01-G02 · `test_reports/f13_b3_case2_multiturn_v3.py`

- **硬编码（改前）**：`f13_b3_lib.py:13 CORE=4096`、`:14 EV_ROOT=.trae/.../evidence/B3`、`:51-52 cdp_page→9333 + url '5173'`。
- **改后**：模块补丁 `test_reports.f13_b3_lib`：`CORE←--core`、`EV_ROOT←<ev>/B3`、`cdp_page←offset page(cdp,vite)`（与 `run_f13_offset.py` 同口径）。
- **默认拒绝**：无 `--readonly-attach` 时被 4096/8770 门挡；`--cdp 9333` 恒拒。
- **验证**：`wiring_ok=true`。注：**0 个文本锚点**（纯模块补丁型），由 `module_anchors_ok=true` 证明 `f13_b3_lib` 的 `CORE/EV_ROOT/cdp_page` 锚点存在。
- **disposition**：`partial`。**未落**：3 轮 + reload >120s 是结构超墙，w6g1b 实测 TIMEOUT 120.9s；不扩 700s，需 per-round 运行模式或人类特批该轮。

### B01-G08 · `test_reports/f21/r15/m3/m3_run.py`

- **硬编码（改前）**：`:194 connect_page(url_hint="5173")`、`:31 DEADLINE=240`、`:32 cdp_run.lock`、`m3_lib.py:27 KDB(shared)`、`:28 CDB=人类 Cherry agents.db`。
- **改后**：文本替换 `url_hint→{vite}`、`DEADLINE→{wall}`；模块补丁 `e1_cdp_lib.CDP_HTTP/PAGE_URL_HINT` + `m3_lib.CDB←本实例 agents.db`（KDB 为共享核只读库，保留）。
- **默认拒绝**：同 4096/8770 门；baseline 9333 恒拒。
- **验证**：`wiring_ok=true`；锚点命中 2/2；语法通过。
- **disposition**：`migrated`。**未落**：墙由 240 收到 120（仅守卫值，不改 oracle）。

### B01-G09 · `test_reports/bb6_live5_20260922.py`

- **硬编码（改前）**：`:9 CDP = "http://127.0.0.1:9333"`（=人类 Cherry baseline）。
- **改后**：`CDP←{cdp}`。
- **默认拒绝**：`--cdp 9333` → `baseline_cdp_9333`。
- **验证**：`wiring_ok=true`；锚点命中 1/1。
- **disposition**：`migrated`。**未落**：单步 3s，墙无风险；仅打印，无证据写。

### B02-V11 · `test_reports/f23/live/e5b3/mdlt_question_chain.py`

- **硬编码（改前）**：`:38 KERNEL=4096`、`:39 SHARED_BRIDGE=8770（写 /reply /reject）`、`:40 TEST_BRIDGE_PORT=18770 固定`、`:35 OUT`、`:44 DEADLINE=270`。
- **改后**：`KERNEL←{core}`、`SHARED_BRIDGE←{bridge}`、`TEST_BRIDGE_PORT←18770+offset`、`OUT←<ev>`、`DEADLINE←{wall}`。
- **默认拒绝**：**默认 `shared_bridge_write_denied`**（phase1 红参照要写共享桥）；仅 `--allow-shared-bridge-write` 放行。
- **验证**：`wiring_ok=true`；bridge 门 S9 双跑（默认 gated / 显式放行不 gated）。
- **disposition**：`partial`。**未落**：红参照（旧桥降维/404）依赖共享 8770，属于共享面写；下一批只跑新桥相位，红参照需专用桥窗口。

### B02-V12 · `test_reports/f23/live/scripts/g1b.py`

- **硬编码（改前）**：`:16 BASE=4096`、`:20 E=%Temp%/f23_evidence/G1b`、`:64 budget=170`。
- **改后**：`BASE←{core}`、`E←<ev>`、`budget←{wall}`。
- **默认拒绝**：4096 只读 attach 需显式声明；否则拒绝。
- **验证**：`wiring_ok=true`；锚点 3/3。
- **disposition**：`migrated`。**未落**：GN-004 模型时延可能诚实 TIMEOUT；不伪造 PASS。

### B02-V13 · `g23_batch.py / r23_batch.py / gts_matrix.py`

- **硬编码（改前）**：三脚本 `BASE=4096`、`E=%Temp%/f23_evidence`、`ask budget=130/150/170`；`g23` 还以 repo **`.anchors`** 为写/探测目标（`:88/92/108/131/137`）。
- **改后**：`BASE←{core}`、`E←<ev>`、`budget←{wall}`；三脚本各自注册。
- **默认拒绝**：4096/8770 门；`.anchors` 目标本身是共享保护面。
- **验证**：`wiring_ok=true`（三脚本锚点均命中）。
- **disposition**：`partial`。**未落**：`g23` 指向共享 repo `.anchors`，不能直接在 dev-47 跑（会污染共享锚点）；需实例域目标或专用窗口 + 快照/恢复授权。3 脚本批量需按子案拆 ≤120s。

### B03-D06 · `test_reports/f19_live/e8nest_construct.py`

- **硬编码（改前）**：`:41 CORE=4096`、`:42 AGENTS_DB=%APPDATA%/CherryStudioDev`、`:43 OUT=HERE/...`、`:45 DEADLINE=540`、`pw_lib.py:24/52 ENDPOINT 9333 + '5173'`。
- **改后**：`CORE←{core}`、`AGENTS_DB←本实例 agents.db`、`OUT←<ev>`、`DEADLINE←{wall}`；模块补丁 `pw_lib.ENDPOINT` + 连接后按 `{vite}` 重选 page。
- **默认拒绝**：4096/8770 门；baseline 9333 恒拒。
- **验证**：`wiring_ok=true`；模块锚点 2/2。
- **disposition**：`partial`。**未落**：2 层委派 complete 可能 >120s；需 phase1 construct/inject ≤120s + 独立只读 poll 收 L1/L2。

### B03-D08 · `r1b_inject.py (+ r1b_case.py / r1b_poll.py)`

- **硬编码（改前）**：`r1b_inject:56 "5173" in page.url`、`:58 kernel 4096 health`、`:59 listen_owners([5173,9333,4096,8770,23334])`；`r1b_case:211/212/370` 同；`r1b_poll:33`；`pw_lib:24/52`。
- **改后**：`"5173"→"{vite}"`、kernel health→`{core}`、owners→`[{vite_p},{cdp_p},{core_p},{bridge_p},{api_p}]`；模块补丁 `pw_lib` + `rb_common.dump←<ev>`。
- **默认拒绝**：4096/8770 门；23333/23334 残留扫描。
- **验证**：`wiring_ok=true`；三脚本锚点全命中；语法通过。
- **disposition**：`migrated`。**未落**：inject/case/poll 分三 shard，各自 ≤120s。

### B03-D09 · `test_reports/f19_live/f19_case1..4`

- **硬编码（改前）**：`case1:57/case2:78/case4:66 CORE=4096`；四案证据写 `HERE/f19_redgreen_*.json`；`e1_cdp_lib:22/23 CDP 9333 + '5173'`。
- **改后**：`CORE←{core}`；证据路径→`<ev>/f19_redgreen_*.json`；模块补丁 `e1_cdp_lib.CDP_HTTP/PAGE_URL_HINT`。
- **默认拒绝**：4096/8770 门；baseline 9333 恒拒。
- **验证**：`wiring_ok=true`；四脚本锚点全命中。
- **disposition**：`migrated`。**未落**：live 委派 fixture / 会话前置仍需窗口；每案单独 adapter case。

### B04-F09 · `test_reports/sb8_l3_e2e/e2e_probe.py`

- **硬编码（改前）**：`:35-38 TAG_A='dev-10' / TAG_B='self-iteration-20000'`、`:31-33 EV 默认 legacy .trae/...`、`:294 SSE 620s`、`:376-420 killB（taskkill /T）`。
- **改后**：`TAG_A↔{tag_a}`、`TAG_B↔{tag_b}`、**EV 默认表达式→`r"{ev}"`**（保留 `SB8_E2E_EV_ROOT` 覆盖）。
- **默认拒绝**：**恒拒** `dual_instance_dedicated_window_required` + `second_instance_kill_destructive`（即使全部 flag 打开）。
- **验证**：`wiring_ok=true`（静态替换成功）；S10 证明双实例/杀进程门恒拒。
- **disposition**：`not_migratable`（默认）。**理由**：需 **两套实例同时在场** 且会 **kill 第二套**；620s SSE 单请求不可拆；只能另立 SI 私有窗口 + 协同授权。**未落**：不把它写成可跑。

### B05-E14 · `test_reports/f19_live/f19_case1..4`

- 与 B03-D09 **同一批资产**；同一组替换与模块补丁；`disposition=migrated`。**未落**：同 D09（live 委派前置）。

---

## 三、默认 fail-closed 规则（实现）

`offset_profile.validate_profile()`：

| 命中 | 默认行为 | 例外 |
|---|---|---|
| `5173` / `9333` / `23333`（baseline / 人类 Cherry） | **拒绝**（`baseline_vite_5173` / `baseline_cdp_9333` / `human_cherry_api_23333`） | **无** |
| `4096`（共享核）/ `8770`（共享桥） | **拒绝**（`shared_*_requires_readonly_attach`） | 显式 `--readonly-attach` 且只读 |
| 共享桥**写**（V11 phase1） | **拒绝**（`shared_bridge_write_denied`） | 显式 `--allow-shared-bridge-write`（需专用窗口，不推荐） |
| 双实例 + kill 第二实例（F09） | **恒拒** | 另立专用窗口（本 runner 不放行） |
| 无 `--offset` / env | **拒绝**（`MISSING_PARAMS`） | — |
| 证据目录落入 `.trae/**` / `public` / `.anchors` | **拒绝**（`legacy_write_refused`） | — |

> 共享核 4096 / 桥 8770 是本工程常态共享面；`--readonly-attach` 是**显式声明**（不是静默默认）。缺它时 11/11 全拒（S8 证据）。

---

## 四、静态证据（S0–S12，13/13 PASS，2.78s，无 live）

证据根：`test_reports/f24gb/w6_g1c/static_verify/20261108T034747/`

| # | 检查 | 结果 |
|---|---|---|
| S0 | 器械自身 `py_compile`（4 文件） | PASS |
| S1 | `--offset 47` 默认拒绝共享面 | PASS（violations 含 4096/8770） |
| S2 | `--readonly-attach` 放行 | PASS |
| S3 | 无 offset/env → `MISSING_PARAMS` | PASS（rc 2） |
| S4 | 显式 `--cdp 9333` → `baseline_cdp_9333` | PASS |
| S5 | legacy outdir → `legacy_write_refused`，且**未创建** | PASS |
| S6 | 11 案 @47 干跑 | **wiring 11/11**；gated 2（V11 桥写、F09 双实例）；runnable 9 |
| S7 | 11 案 @45 干跑 | **wiring 11/11**；gated 2；runnable 9（端口 5218/9378/23378） |
| S8 | 11 案 @47 无 readonly | **gated 11/11**（全部被 4096/8770 挡） |
| S9 | 共享桥写门双跑 | 默认 gated；`--allow-shared-bridge-write` 后不 gated |
| S10 | F09 双实例/杀进程门 | 恒拒（两 violation 同时出现） |
| S11 | legacy 写面 | 文件数 **1506→1506**；case40 MD5 **9235D64AE9578C89EF609111DFE763C2 前后不变**；legacy probe 目录未创建 |
| S12 | 证据域隔离 | 所有产物均在 `test_reports/f24gb/w6_g1c/**`，无越界 |

**48/47 端口**：dev-47 = vite 5220 / cdp 9380 / api 23380；dev-45 = vite 5218 / cdp 9378 / api 23378；kernel 4096 / bridge 8770 为共享（只读）。

---

## 五、16 超墙 BLOCKED 分片方案（不改 120s 默认；700s 仅 B2-04）

> **口径**：w6g1b 报「超墙桶 = 16」；`chains/long_shards.json` 现有 **12 条机器可读分片**（下表 A）；另有 **3 条**需补分片/改探针（B）；**命名计数与桶计存在 1 项差**（w6g1b §四列出 15 个 case id），**如实登记，不硬凑**。

### A. 已有机器可读分片（12 条，`long_shards.json`）

| case | script | shard 数 | chain max | 关键依赖 |
|---|---|---:|---:|---|
| B03-D11 | f20_live/b6/w4prime/wp_run.py | 4 | 220s | B04-F03 共享 fixture |
| B04-F01 | f20_live/wave/w1_l1_cascade.py | 4 | 210s | cascade baseline |
| B04-F02 | f20_live/wave/w2_l2_failclose.py | 4 | 210s | 复用 F01 baseline |
| B04-F03 | w4_l3_govstop.py、w4b_l3b_redo.py | 4 | 280s | governor fixture |
| B04-F04 | w3_l4_taskstop.py、w4c_terminal_shortcircuit.py | 4 | 270s | terminal short-circuit fixture |
| B04-F05 | w5_l5_abortpersist.py | 4 | 210s | abort persistence fixture |
| B04-F06 | w8_sse_watch.py | 4 | 220s | SSE bounded window |
| B04-F08 | f17_r3_run_arm.py | 4 | 310s | **SI 私有桥 8775 + 跨线协同** |
| B04-F12 | probe_backlog_saturation.py 等 | 4 | 190s | 饱和/backlog |
| B04-F13 | u4b_batch1/batch1_controller.py | 3 | 300s | 先读头确认是否操作共享桥 |
| B05-E07 | f17_r2_jank.py、pair.py、segc.py | 4 | 280s | bridge kill / jank |
| B05-E10 | e51b_live/e51b_run_arm.py | 3 | 300s | 多阶段长序列 |

**统一分片契约**（`long_shards.shard_contract`）：每片 ≤120s；整链 ≤300s；每片独立 adapter case + 独立证据目录；**原 oracle 断言不删不改**，最终判据在 reconcile 片复算；任一 shard >120s 不跑。

### B. 补充分片 / 改探针（3 条）

| case | 现状 reason_code | 方案 |
|---|---|---|
| **B05-E05** | `exceeds_mdlt_case_wall_and_baseline_port_assert` | case64 先改 `ports_green()` 的 `dev_5173/cdp_9333` 断言→offset 门；`wait_done 900s` 拆 inject/observe/reconcile 三片；case65-67 每片 ≤120s |
| **B05-E11** | `probe_not_offset_parameterized_shared_output` | 压测探针写共享输出 + 驱动共享桥 8770 负载 → **不改共享面**；另立 SI 私有桥窗口 + 独立输出域，再分片；默认 BLOCKED |
| **B04-F16** | `partial_override_ready_heavy_regression_split` | `d4b_live`（短 live）单独 adapter case；`d4b_regress`（14 文件 vitest，per-file 900s）归 **通道 A / heavy-runner**，不属 ≤120s MDLT |

### C. 700s 边界（不扩用）

- 700s **仅** B2-04 的 4 长窗（`B03-D02 / B05-E04 / B05-E06 / B03-D10`，以 `long_shards.json` / B2-04 详情块为准）。
- 本迁移**不**为任何 11 案或 16 超墙案申请 700s；除 B2-04 外，`>120s` 一律不跑或先分片。

---

## 六、墙 / 资源 / 未运行声明

- 本叶**纯静态**：无 CDP / 无核 / 无桥 / 无注入 / 无子进程 dv。唯一子进程是 `python` 自身跑 harness（每调用 ≤30s，整轮 2.78s，远低于 §4.16 ≤5min）。
- 代码级墙：`verify_static` 对每个 subprocess `timeout=30s`；整轮 `WHOLE_DEADLINE_S=120s` 仅作静态自检上限。
- **未**起 dev、**未**启停共享核 4096 / 桥 8770 / 人类 Cherry 23333；**未**按名杀进程；无 orphan。

---

## 七、三段交接

### (1) 工程过程
1. 读 w6g1b / w1b brief + `test_reports/f24gb/w6_g1b/**` + 11 案原脚本 + F40 README + AGENTS §4.13/§4.15。
2. 逐案定位硬编码（CDP 9333 / CORE 4096 / bridge 8770 / vite 5173 / API 23334 / 人类 Cherry db / 自起双实例）。
3. 建 `offset_profile.py`（解析 + fail-closed）→ `case_specs.py`（11 案注册）→ `run_case_offset.py`（干跑/受门控执行）→ `verify_static.py`（S0–S12）。
4. 跑静态自检 13/13；复核 legacy MD5/文件数不变；证据域隔离。
5. 出 16 超墙分片索引与 3 条补充方案；写本 brief + 指针。

### (2) 交接状态
- **11/11 迁移或明确不可迁移理由已落**；**静态接线 11/11 通过**；**未跑 live，无 case PASS**。
- 下一批入口：`python test_reports/f24gb/w6_g1c/run_case_offset.py --all --offset 47 --readonly-attach --wall 120`（默认干跑）；live 经 F40 适配器包 `--execute`。
- 逐案 disposition：migrated 6（G08/G09/V12/D08/D09/E14）、partial 4（G02/V11/V13/D06）、not_migratable 1（F09）。

### (3) 最终结果
- 静态证据：`test_reports/f24gb/w6_g1c/static_verify/20261108T034747/**`（`summary.json` + 各场景）。
- legacy 未改（1506 文件 / MD5 不变）、public 未写、current-note 未写、共享面未启停、无 orphan。

---

## 八、证据索引

| 产物 | 路径 |
|---|---|
| 迁移 harness | `test_reports/f24gb/w6_g1c/{offset_profile,case_specs,run_case_offset,verify_static}.py` |
| 迁移总表（机器可读） | `test_reports/f24gb/w6_g1c/migration_summary.json` |
| 静态自检汇总 | `test_reports/f24gb/w6_g1c/static_verify/20261108T034747/summary.json` |
| 47 干跑 | 同上 `dryrun_47/offset_47_*/summary.json` |
| 45 干跑 | 同上 `dryrun_45/offset_45_*/summary.json` |
| 无 readonly 全拒 | 同上 `dryrun_47_no_readonly/offset_47_*/summary.json` |
| bridge 写门 | 同上 `mdlt_bridge_gate/` + `mdlt_bridge_allowed/` |
| 双实例门 | 同上 `e2e_dual_instance/` |
| 分片索引 | `test_reports/f24gb/w6_g1c/shard_plan.json` + `chains/long_shards.json` |
| 本 brief | `.trae/specs/f24-golden-baseline/ledger/w6g1c_migration_brief.md` |
| 指针 | `test_reports/f24/ledger/w6g1c_migration_brief.md` |

---

## 九、未落 / 残余 / 不宣称

1. **无 live**：所有 `wiring_ok` / `static_syntax_ok` 均为静态接线，**不是 case PASS/FAIL/UNDECIDABLE**；下一批实跑后才产生六值。
2. **B02-V11 红参照**：依赖共享桥 8770 写，默认拒绝；需专用桥窗口，否则该子相位不可迁移。
3. **B02-V13 g23**：`.anchors` 共享目标未重定向，默认只能静态；需实例域目标或专用窗口 + 快照/恢复授权。
4. **B04-F09 恒拒**：双实例 + kill 第二实例，本 runner 不放行；只能另立 SI 私有窗口。
5. **结构超墙**（G02/V11/V13/D06 等）：分片方案已给，但**未实现分片探针**；本批不扩 700s。
6. **16 超墙桶计数**：`long_shards.json` 覆盖 12；`B05-E05/E11/B04-F16` 补方案；w6g1b §四命名 15 条 vs 桶计 16 的 **1 项差如实登记**，未硬凑。
7. **`mapping_verified` 仍 false**；136↔65 未动；未宣称任何支线/基线/S5 闭合。

---

**声明：本文件不宣称任何 case PASS；未跑 live/dev；未改任何 oracle/判据；未写 `public/` / `current-note.md` / 用户 `DECISION_SHEET.md` / 产品码 / rules / 根 `AGENTS.md` / legacy 证据；未启停共享核 4096 / 桥 8770 / 人类 Cherry 23333；700s 未扩用；`static_syntax_ok` 不等于 case PASS。**
