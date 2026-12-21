# f24 · 通道 A（全局过饱和机械化）· 全局 runbook（A-00 交付物）

> **锚位**：f24 支线 Route A · 工作包 **A-00**（B1 主体批次；[P] 组 = {A-00..A-06}）｜ 叶执行者 = A-00 委派叶（task_id 由拉起方捕获登记，本文件不臆造）。
> **承载判据**：topology §三 A-00 独立闭合判据（「L0–L5 分层清单 + 各层入口命令，以便按层复算；运行套件内建分片，每片 ≤5min」）｜ checklist §2.2 A-00 闭合信号（**层计数 = 6；片时长断言**）｜ 上游 = spec §6.2（六层定义）+ §七 红线、`AGENTS.md §4.10`（L0–L5 + 三硬约束）、§4.13（MDLT/自检/红先证）、§4.15（多开 offset）、§4.16（资源护栏）。
> **产出日期**：2026-10-17 ｜ **状态三值**：本叶 = **已闭合**（交付 = 本文件）；Route A 主体（A-01..A-08）= 未开始。
> **写面 / 边界声明（本工作包）**：**只写** `test_reports/f24/channelA/runbook.md`（目录本次新建）；**只读**引用 `test_reports/**`、`modules/**`、`cherry-studio-v1.9/**`、`tests/**`、`.trae/**`。**禁改**：测试代码、测试配置（含 vitest 配置与 include 清单）、`public/**`、`.trae/rules/**`、`.opencode/**`、根 `AGENTS.md`、`modules/**`。**本工作包不执行任何套件**（A-01..A-06 执行）；不调用 `question` / GN-004（遇阻塞返回闸门包）。
> **命令真实性声明**：本文所有命令均取自**现行真实资产**（`test_reports/f13_run_suite.py`、`test_reports/f13_b2_batch_run.py`、`test_reports/s45_t18/20261013/run_modules_batches.py` / `run_integration.py`、`cherry-studio-v1.9/package.json` + `vitest.config.ts`、`tests/integration/conftest.py`、模块 8/9/10 `vitest.config.ts`），**无编造**。无法确证者显式标注「**待 A-xx 核实 / 当前不可判定**」（见 §三 各层注记与 §六 末）。

---

## 〇、口径与对照物（复算来源）

| 项 | 来源 | 用途 |
|---|---|---|
| 六层定义 + 饱和定义（每边界最低层钉一次 / 每流程一黄金路径 / 每类故障一注入） | `AGENTS.md §4.10`；f24 spec §6.2 | 分层口径 |
| 单次 ≤5min / deadline / 迭代上限 / 资源阈值 / 无窗 | `AGENTS.md §4.16`（v32/v35） | 护栏 |
| offset 领用 / 不得按名清场 / 共享核桥不可单方杀 | `AGENTS.md §4.15` | L4/L5 装置纪律 |
| 器械自检（观测动作发生性）+ 红先证（两跑制） | `AGENTS.md §4.13` | 每层证据要求 |
| **零劣化对照物 = R-00 基线** | `test_reports/f24/baseline/baseline_snapshot_20261017.md`（§2.1 静态数 + §2.2 历史链） | A-08 对照 |
| 历史数字链（引用，不重算） | f13 B0（`.trae/documents/f13-infra-sweep/evidence/B0/02..12`）；f13 B2（`evidence/B2/21_B2批次汇总.md`）；T9B/T9G（cherry 侧）；T18.1（`test_reports/s45_t18/20261013/SUMMARY.md`） | 预期时长/数字参照 |
| 探针资产索引（复用不重写） | `.trae/specs/f24-dual-channel-suite/ledger/reuse_index.md`（R-02） | L4/L5 触发路径 |
| 分片 runner 先例（直接复用其分片定义） | `test_reports/s45_t18/20261013/run_modules_batches.py`（modules 8 批）、`run_integration.py`、`test_reports/f13_b2_batch_run.py`（renderer-browser 逐文件）、`test_reports/f13_run_suite.py`（vitest/module 包装） | 分片方案 |

**Python / 工具版本（R-00 实测）**：Python 3.13.5（`D:\miniconda3\python.exe`）· pytest 9.0.2 · node v24.18.0 · pnpm 10.27.0（`C:\Users\jopsa\AppData\Roaming\npm\node_global\pnpm.cmd`）· cherry vitest 3.2.4 / 模块 8·9·10 vitest 3.2.7。
**本机纪律**：`node.exe` 直启被安全层拦截 ⇒ 一切 node/pnpm 调用**经 Python subprocess**（本文件给出的 `python ...runner.py ...` 形态即此纪律的载体）。

---

## 一、前置（每次复跑前的环境段 —— 所有层共用）

1. **环境指纹（只读，<5s）**：`python test_reports\f24\baseline\probe_env.py` → 对照 R-00 §一（OS/内存/端口/版本）。端口现状与 R-00 不同时先判定差异性质（L0–L3 对端口无依赖；L4 依赖 offset 11 实例；L5 依赖私有进程能力）。
2. **spawn 门（硬门）**：空闲内存 **≥6144MB**（目标 8192MB）。低于硬门 ⇒ **不得开始任何层**，停手上报（§4.16 规则 2/7）。
3. **Python 环境（工程根 cwd）**：
   ```powershell
   $env:PYTHONPATH = "D:\eureka_agent\modules"; $env:PYTHONIOENCODING = "utf-8"
   ```
   pytest 一律 `python -X utf8 -m pytest <targets> -q`（-X utf8 已由 T18 runner 实证）。
4. **子进程无窗**：一切 spawn 必须带 `creationflags=0x08000000`（py）/ `windowsHide`（node）；复用历史装置前先核旗标（§4.15 红线）。
5. **实例前提**：**L0–L3、L5 不需要 dev 实例在跑**（L0–L2 纯进程内；L3/L5 自起私有核）；**L4 需要 offset 11 实例在场**（见 §三 L4）。共享核（4096）/共享桥（8770）不是任何层的启动前提，**不得被本通道启停**。
6. **`--run` 必带**：一切 vitest 调用必须显式 `run`/`--run`，防误入 watch 挂死（挂死只会被 300s deadline 兜底，浪费窗口）。

---

## 二、L0–L5 六层清单表（**层计数 = 6**）

> 列义：层 / 全局套件内容 / 入口命令（真实可执行；细节与逐片命令见 §三）/ 预期时长（证据或标注待实测）/ 分片方案（**每片 ≤300s 硬限**）/ 证据落点 / 红先证 + 器械自检要求。
> 「入口命令」为**命令级入口**；A-01..A-06 执行时按 §三 复制/参数化 runner（只改输出目录与 timeout=300s，其余不改）。

| 层 | 全局套件内容 | 入口命令（命令级） | 预期时长 | 分片方案（每片 ≤300s） | 证据落点 | 红先证 + 器械自检要求 |
|---|---|---|---|---|---|---|
| **L0** 静态/契约 | 契约套件（`tests/contract/`）+ 三族标准名一致性（五腿）+ 依赖方向 depDag（模块 9/10）+ 静态/守卫断言（py 6 件 + m9 assert ×2 + cherry mock guard ×1） | `python -X utf8 -m pytest tests/contract tests/test_agent_name_consistency.py -q`；ts 经 `python test_reports/f13_run_suite.py module --dir <模块目录> run <file>`；cherry 经 `python test_reports/f13_run_suite.py vitest run --project main --silent <file>` | B0 契约 = 114P（历史）；4 片合计 ≈1–3 min（待实测） | **4 片**：L0-a 契约 / L0-b 三族名 / L0-c depDag / L0-d 静态守卫 | `channelA/L0/{L0-a..L0-d}.txt` | 红先证：判据脚本反事实期望必 `AssertionError`（RED）→ 正跑绿（GREEN）落 `L0/redproof.md`；自检：pytest 输出 `collected N items` **N>0** 且 rc 可读；vitest `Test Files N` **N>0** |
| **L1** 进程内逻辑 | modules（51 文件全量，8 批）+ 模块 8/9/10（各自 vitest 链）+ cherry `main`/`scripts`/`shared`/`aiCore` + `renderer-browser`（逐文件） | modules：复用 `run_modules_batches.py` 8 批定义（§三 L1-a）；模块 8/9/10：`python test_reports/f13_run_suite.py module --dir "modules/模块8_IDE协同面" run`（9/10 同构）；cherry：`python test_reports/f13_run_suite.py vitest run --project main --silent`（scripts/aiCore/shared 同构）；renderer-browser：`f13_b2_batch_run.py` 逐文件版（BATCH=1） | modules 8 批 ≈5 min（T18 实测 11s~216s 墙钟/批）；m8≈3.3s、m10≈3.7s（B0）；main≈2–4 min（T9G 1379 用例 115.56s + 增长）；renderer-browser 逐文件 ≈20–30 min（81 文件 × 单片） | **7 组 ≈96 片**：L1-a×8（modules 按文件批）/ L1-b m8 / L1-c m9 / L1-d m10 / L1-e main×1（>300s 则 `--shard=1/2,2/2`）/ L1-f scripts+aiCore+shared×3 / L1-g renderer-browser **逐文件×81**（+1 ghost 过滤） | `channelA/L1/`（每片 txt + 组汇总 md） | 红先证：数字链核对器反事实掉数必红；自检：vitest `Test Files`/`Tests` 计数行存在；0 passed 且无 Test Files 行 = 判「器械异常」不得报红/绿 |
| **L2** 跨进程契约 | 桥接端点（模块 0 桥系 13 文件）+ U6 信号 schema（三面：模块 6 + E22 消费/路由）+ IPC payload（契约双拒绝）+ 消费方 schema 钉死（cherry main 4 件） | 桥系：`python -X utf8 -m pytest modules/模块0_核适配层/test_u0_bridge_*.py ... -q`（§三 L2-a 4 片，照 T18 批 2/3/4/5）；U6：`python -X utf8 -m pytest modules/模块6_人机信号网关/test_u6.py modules/模块3_控制面闸门/test_e22_advisory_routing.py modules/模块0_核适配层/test_e22_consumer_advisory.py -q`；IPC/双拒绝：`python -X utf8 -m pytest tests/contract -q` + m9 `protocol.contract.test.ts` + m10 `registry.contract.test.ts`；消费方：`pnpm vitest run --project main <4 文件>`（§三 L2-d） | 桥系 61–66s/批（B0 批 2/3，批 4 墙钟 216s）；其余各片 ≤1–2 min（待实测） | **4 组 8 片**：L2-a×4 / L2-b×1 / L2-c×2 / L2-d×1 | `channelA/L2/` | 红先证：非法载荷双拒绝判据须能红（喂合法载荷给「拒绝断言」必失败）；自检：pytest `collected` N>0；合法样本先过再拒非法（双通过/双拒绝成对） |
| **L3** 真实进程集成 | `tests/integration` 真实核 + 进程内真桥 + 真 DB（**harness 自起私有核：随机端口；进程内桥：随机端口；账本隔离临时目录**——`conftest.py` 实证，不动共享核/桥） | `python -X utf8 -m pytest tests/integration/<file> -v --durations=15`（逐文件 3 片；**默认排除** `test_dev_coldstart.py`，登记见 §三 L3） | f13 B0 全量 346.84s（含 coldstart）；去 coldstart 后 3 片合计 ≈4–12 min（LLM 波动） | **3 片**：L3-a session / L3-b gn004 / L3-c contract+anchor | `channelA/L3/` | 自检：核子进程健康（`/api/health` 200）+ 账本文件生成；器械自检失败（skip 门 2 条命中）→ 判「当前不可判定」登记；红先证：断言脚本（MD5 不变/六段序）反事实必红 |
| **L4** 全栈 E2E 黄金路径 | 每用户可见流程**一条黄金路径**：复用 f13 case9 golden 触发链（注入提示词 → 核 join 四能力面 + DOM/R3 到场）——**行为活测，不得点选代替**（§4.13） | 基线实例原版：`python test_reports/f13_b3_case9_golden_v3.py run1`（原版硬编码 CDP 9333/核 4096/`CherryStudioDev` DB）；**offset 11 适配版 = 待 A-05 产出**（见 §三 L4） | case9 历史单轮 ≈3–8 min（含 3 轮提示 + reload 复扫）——**超 300s 须拆 run1/run2 分轮或请示豁免** | **1 片**（+实例前置；超限拆 2 轮） | `channelA/L4/` | **强制自检（§4.13 注入类）**：注入内容核侧可检索（`/session/{id}/message`）+ reload 时 `timeOrigin` 已变 + DOM 锚点 `querySelector` 命中 >0；红先证：不存在的 needle 断言必失败 |
| **L5** 故障注入 | 每类一注入：杀核 / 杀桥 / 断连 / 重连 / 重放 / 超时——**只允许对自起/私有进程注入** | 私有核两件：`python -X utf8 -m pytest tests/integration/test_fault_injection.py -v`；`... test_timing_injection.py -v`（6 案 I-01..I-06）；dev-stack 级（私有栈前提）：f13_b6a case50/51（杀核/杀桥）、`f13_t9h_b1_run`（guardian 自愈）——**待 A-06 核实装置端口前提** | 私有核两件 ≈2–5 min（窗口已缩） | **3 片**：L5-a fault_injection / L5-b timing_injection / L5-c dev-stack 级（**条件片**，共享面不可杀 ⇒ 判「当前不可判定」并登记） | `channelA/L5/` | 自检：私有核 PID / 端口 owner 与预期一致（双栈去重，**禁 `Select-Object -First 1`**）；共享面（4096/8770）注入 = **当前不可判定** + 登记，不得报红/绿 |

> **饱和定义对照**（§4.10 三硬约束）：L0 钉调试契约边界 / L1 全量回归（**已饱和，禁止加码**）/ L2 钉每条跨进程边界 / L3 钉进程拓扑真实性 / L4 一条黄金路径 / L5 六大类故障各一注入——**无空格**（审计由 A-07 以映射表对照）。

---

## 三、逐层分片与入口命令（命令级详表）

> 分片纪律（全层统一）：**每片 ≤300s hard deadline**（subprocess `timeout=300`，超时 = 终止 + 该片判红 + 停手上报）；**分片间串行**（不并发整套）；批间冷却 4s（renderer-browser 先例）；输出**落盘避管道吞输出**（T18 runner 口径）。
> **runner 复制纪律**：执行工作包（A-01..A-06）把既有 runner **复制**到 `test_reports/f24/channelA/<层>/` 后仅改 **OUTDIR → channelA/<层>/** 与 **timeout → 300s**（既有 runner 内部 900/1800/3600 超时一律收紧；不动定义、不动被测代码/配置）。

### L0（4 片）

- **L0-a 契约套件**：`python -X utf8 -m pytest tests/contract -q`（2 文件：ide_panel host_protocol + blackbox；B0 = 114P）。
- **L0-b 三族标准名（五腿一致性）**：`python -X utf8 -m pytest tests/test_agent_name_consistency.py -q`（GN-004/Homura/Geass 五腿同源 + 旧形态零残留；读 `.opencode/tool/governance_submit.ts` 为第五腿）。
- **L0-c 依赖方向 depDag（ts）**：
  - `python test_reports/f13_run_suite.py module --dir "modules/模块9_IDE监视宿主" run src/shared/__tests__/depDag.assert.test.ts`
  - `python test_reports/f13_run_suite.py module --dir "modules/模块10_黑盒真相感知" run src/shared/__tests__/depDag.assert.test.ts`
  - **注**：模块 8 未见 depDag 断言文件（现状核实 2026-10-17）；m8 依赖边界（react externalize / 跨模块零导入）覆盖状态 → **待 A-01 与 A-07 审计登记**（不得默认「已覆盖」）。
- **L0-d 静态/守卫断言**：
  - py 6 件（一命令）：`python -X utf8 -m pytest tests/test_bridge_guardian.py tests/test_bridge_supervisor.py tests/test_r93_guardian_strict_bind.py tests/test_start_dev_r9b_sidecar.py tests/test_start_dev_r95.py tests/test_start_dev_live_kernel_port.py -q`
  - ts 2 件（m9）：`python test_reports/f13_run_suite.py module --dir "modules/模块9_IDE监视宿主" run src/host/__tests__/entryLineCount.assert.test.ts src/host/__tests__/frameOutlet.assert.test.ts`
  - cherry mock 守卫 1 件：`python test_reports/f13_run_suite.py vitest run --project main --silent src/main/__tests__/transitiveElectronMockGuard.test.ts`

### L1（7 组 ≈96 片）

- **L1-a modules（8 批，定义复用不重写）**：分片表 = `test_reports/s45_t18/20261013/run_modules_batches.py` 的 `BATCHES` 常量（8 批 / 51 文件全量；批 7 = 模块 3 **在其目录内跑**，其余 cwd = 工程根；env `PYTHONPATH=modules`）。执行形态：`python test_reports/f24/channelA/L1/run_modules_l1.py [批号]`（= T18 runner 复制 + OUTDIR/超时调整）。**基线**：T18.1 2026-10-13 = **1185P + 14 subtests + 9F（1194 用例）**——9F 为**已归因白名单**（明细 = `test_reports/s45_t18/20261013/modules_summary.md`；批 1 ×1 / 批 5 ×1 / 批 8 ×7）；**新增失败 = 红**。
- **L1-b/c/d 模块 8/9/10**：
  - `python test_reports/f13_run_suite.py module --dir "modules/模块8_IDE协同面" run`（jsdom，pool=forks；B0 = 6F/59T，现 50 文件——实测数为准）
  - `python test_reports/f13_run_suite.py module --dir "modules/模块9_IDE监视宿主" run`（B0 = 32F/205T，含 **6a4 风暴历史 flaky（1F/2S）**——若复现，单文件复核后归因登记）
  - `python test_reports/f13_run_suite.py module --dir "modules/模块10_黑盒真相感知" run`（B0 = 18F/270T；现 32 文件）
- **L1-e cherry main**：`python test_reports/f13_run_suite.py vitest run --project main --silent`
  - 参照：T9G（2026-09-28）= **1371P + 8S（1379）**；**当前数待 A-02 实测**（09-28 以来各支线新增用例属正常增长，须归因）。
  - 超 300s 回退：`... vitest run --project main --shard=1/2 --silent` + `--shard=2/2`（vitest v3 原生分片）。
- **L1-f cherry scripts / aiCore / shared**（3 片，各自独立）：
  - `python test_reports/f13_run_suite.py vitest run --project scripts --silent`（B0 = 55T/2.14s）
  - `... --project aiCore --silent`（B0 = 380T/2.96s）
  - `... --project shared --silent`（B0 = 122T/1.30s）
- **L1-g renderer-browser（逐文件独立进程 ×81）**：
  - 分片器 = `test_reports/f13_b2_batch_run.py` 复制版（**BATCH=1 不变**——多文件同进程有 **0 passed 挂死** 前科，见 §六-1）；逐文件命令形态：`pnpm vitest --project renderer-browser --run <file>`（cwd = cherry）。
  - **ghost 预检**：include 共 82 条、其中 `src/renderer/src/pages/home/Messages/Tools/__tests__/GovernanceQuestionCard.test.tsx` **磁盘不存在（1 条幽灵，已知登记）**——runner 先 `Test-Path` 过滤 + 计数登记，**不得**把 no-match 当挂死/当红。
  - 预期：**81 文件全绿**（每片 ≤300s；单片失败先单文件复跑 1 次区分 flake/真红，仍红 = 红 + 归因）。

### L2（4 组 8 片）

- **L2-a 桥接端点（pytest，照 T18 批 2/3/4/5 集合）**：
  - a-1：`python -X utf8 -m pytest modules/模块0_核适配层/test_u0_bridge_backlog.py modules/模块0_核适配层/test_u0_bridge_capacity_params.py modules/模块0_核适配层/test_u0_bridge_coalesce.py modules/模块0_核适配层/test_u0_bridge_errors.py modules/模块0_核适配层/test_u0_bridge_overload.py modules/模块0_核适配层/test_u0_bridge_slot_decouple.py modules/模块0_核适配层/test_u0_bridge_sse_pool.py -q`（B0 批 2 = 59P/61s）
  - a-2：`... test_u0_bridge_standalone.py test_u0_connection_pool_limits.py test_u0_governance_consumer.py test_u0_governance_submission.py -q`（B0 批 3 = 101P/66s）
  - a-3：`... test_u0_http_bridge.py -q`（B0 批 4 = 55P；**墙钟 216s，其余因单文件大**——单独成片）
  - a-4：`... test_u0_timing.py -q`（B0 批 5 = 16 用例；SSE 断流/重连底层判据）
  - **效率可选路径**：若 L1-a 同集合（批 2/3/4/5）已在**同一复跑窗口**跑过且输出在案，L2-a 允许**引用 L1 输出 + 差量补跑**（证据须双链接、时间戳同窗口），否则独立重跑。
- **L2-b U6 信号 schema（三面）**：`python -X utf8 -m pytest modules/模块6_人机信号网关/test_u6.py modules/模块3_控制面闸门/test_e22_advisory_routing.py modules/模块0_核适配层/test_e22_consumer_advisory.py -q`
- **L2-c IPC payload + 非法载荷双拒绝 + 契约投影**：
  - py：`python -X utf8 -m pytest tests/contract -q`（host_protocol R2 = 缺必填/类型错/越界/未知型/未知字段/条件必填违例**全拒**；blackbox 四契约）
  - ts：`python test_reports/f13_run_suite.py module --dir "modules/模块9_IDE监视宿主" run src/shared/__tests__/protocol.contract.test.ts`；`python test_reports/f13_run_suite.py module --dir "modules/模块10_黑盒真相感知" run src/shared/__tests__/registry.contract.test.ts`
- **L2-d 消费方 schema 钉死（cherry main 4 件）**：`python test_reports/f13_run_suite.py vitest run --project main --silent src/main/services/agents/services/__tests__/SessionService.test.ts src/main/apiServer/routes/agents/__tests__/sessions.test.ts src/main/services/idepanel/__tests__/idePanelIpc.test.ts src/main/services/agents/services/channels/__tests__/sessionStreamIpc.r17d5.test.ts`（样板 = `SessionService.test.ts` 的 insert→deserialize→safeParse 全回路；IPC mock 须从 schema 生成，§4.10 约束 1）。

### L3（3 片 + 2 排除登记）

- **L3-a 会话语义**：`python -X utf8 -m pytest tests/integration/test_session_semantics.py -v --durations=15`
- **L3-b GN-004 链（真核运行期求值）**：`python -X utf8 -m pytest tests/integration/test_gn004_chain.py -v --durations=15`（④a deny → MD5 不变 + ④b sandbox allow；边界：run/delete 两族**不在**自动化内，属 S3b 人类活测口径）
- **L3-c contract/anchor 链 + 双请示并发**：`python -X utf8 -m pytest tests/integration/test_contract_anchor_chain.py -v --durations=15`
  - **已知预算风险**：anchor 型（Homura 真核执行）历史单案 **>420s**（f13 B2 已登记）——300s 硬限下若超时：① 先拆 `-k geass` / `-k homura` / `-k dual` 分跑；② 单案仍超 ⇒ **停手上报**（依 §4.16 v32，须人类显式豁免该特定轮次，不得自动放行）。
- **排除登记（不静默）**：`test_dev_coldstart.py` **默认排除**——固定端口 5173/23334 与基线实例冲突（`conftest`/脚本实证：API 期望 23334 而实测 23333，且 5173 与任何 dev 实例互斥），且其含 electron-vite 冷构建（墙钟曾 216–346s 贴近上限）；如需覆盖：单独跑 + 先确认 5173/23334 **全空闲**（双栈）+ 人类知悉后用专用窗口，**不并入 L3 常规分片**。
- **私有性声明（红线）**：本层核 = `conftest._spawn_kernel_process` **随机端口私有核**；桥 = `create_bridge_server("127.0.0.1", 0)` **进程内私有桥**；账本 = 临时目录；**不触碰共享核 4096 / 共享桥 8770**（`runtime_ports*.json` 仅作参照，本层不连）。
- **skip 门（2 条，属环境依赖）**：核二进制存在 + 核配置含 GN-004 权限（先跑过 Cherry dev 即满足）；**LLM 不可达不是 skip——是真信号（红）**。

### L4（1 片 + 实例前置）

- **实例**：**offset 11**（`EUREKA_SPECTRUM_OFFSET=11`；计划口 vite 5184 / cdp 9344 / api 23344；**applied 事实面 = `test_reports/runtime_ports_dev-11.json`**，2026-10-17 实测在场；领用行已登记 `test_reports/instances/OFFSET_REGISTRY.md`）。
  - **叠界警示**：api 23344 与 §4.15 f17 保留段括注上限（…-23344）**叠界**——启动前实测该口空闲 + owner 核验（双栈去重）；撞号则顺延 offset 12（5185/9345/23345）并登记，**不得抢他路口**。
  - offset 实例挂共享核 4096 / 共享桥 8770（attach）——**共享面不启停**。
- **原版命令（基线实例形态）**：`python test_reports/f13_b3_case9_golden_v3.py run1`（hardcode：CDP 9333 / 核 4096 / DB `CherryStudioDev`）。仅当以 offset 0 基线实例复跑时可用——须在 `OFFSET_REGISTRY.md` 追加「f24 L4 用基线实例」登记行。
- **offset 11 适配版（推荐；待 A-05 产出并核实）**：复制触发资产到 `test_reports/f24/channelA/L4/case9_golden_offset11.py`，经 `test_reports/lib/runtime_ports.py`（`EUREKA_RUNTIME_PORTS_FILE` 指向 dev-11 文件）换算 CDP/API/核口与 userData/DB 落点；**适配动作登记**于 `L4/`（探针改动 = 新增副本，不动原资产）。
  - 判据不变：核 join 四能力面 + R3 user prompt 到场（v3 已定判）；**行为活测纪律**：提示词注入（原生 setter + input + Enter）驱动端到端链，**不得点选代替**；纯 UI 形态项（如入口可达）才允许 UI 手法。
- **强制器械自检（§4.13）**：① 注入内容核侧可检索（`GET /session/{id}/message`）；② 若发生 reload：`timeOrigin` 已变 + `nav_type=reload`；③ DOM 锚点 `querySelector` 命中 >0。**任一不成立 → 该轮判「当前不可判定」，不得报产品红/绿**。
- **红先证**：以不存在的 needle 断言须失败（RED）→ 真 needle 全绿（GREEN），落 `L4/redproof.md`。

### L5（3 片）

- **L5-a 私有核故障（杀核/重启自愈 + 桥投影重建）**：`python -X utf8 -m pytest tests/integration/test_fault_injection.py -v`（核 = 私有随机口硬杀 → 调用面报错不悬挂 → 同端口重启自愈；桥 = 新建 server 实例自同一账本重建投影——**进程级桥重启的等价语义已登记**）。
- **L5-b 时序故障族 6 案**：`python -X utf8 -m pytest tests/integration/test_timing_injection.py -v`
  - 映射：I-01 断连+重连（杀核→恢复→帧仍达）/ I-02 请示不丢失 / I-03 超时 fail-closed（504）/ I-04 崩溃窗口恢复（≈重放恢复）/ I-05 投影冷重建 / I-06 核重启收口。窗口已缩（禁 sleep 撞概率）。
- **L5-c dev-stack 级注入（条件片）**：f13_b6a case50/51（杀核/杀桥 = **端口 owner 精确圈杀**）+ `f13_t9h_b1_run`（桥 guardian 自愈闭环）。
  - **准入条件（全部满足才可执行）**：环境为**自起私有栈**（如自管桥先例 f17_r3 的 8775；或本线自起 dev 且桥为私有）＋ 非共享核 4096 / 非共享桥 8770 ＋ 跨线协同已通告（涉共享面时按 `cross-branch-coordination`）。
  - **共享核/桥不可单方杀**：若唯一可行路径是杀共享 4096/8770 ⇒ **判「当前不可判定」并登记**（登记格式：面 / 原因 / 替代覆盖路径 / 复算命令），**不得**执行、不得报红/绿。
  - 该片具体探针的端口/栈前提 → **待 A-06 核实**（本 runbook 不臆断其现端口形态）。

---

## 四、全局复跑入口（A-08 将使用；本节为**草案规范**，A-08 产出实现）

### 4.1 一键/命令级入口（草案）

- **全量**：`python test_reports/f24/channelA/run_all.py --mode full --out test_reports/f24/channelA/`（A-08 产出；内部按 §二/§三重演 8+96+8+3+1+3 片，串行 + 冷却）。
- **点测（改动点测两档之二）**：`python test_reports/f24/channelA/run_all.py --mode incremental --layers L0,L2 --shards L0-a,L2-d --out ...`（只跑指定层/片；适用「改一处、只想证明没动基线」）。
- **命令级兜底（不依赖新脚本，逐片手跑）**：直接按 §三 各行命令执行；执行器须自记「cmd/cwd/started/elapsed/rc/计数」并按 4.3 格式落盘。

### 4.2 分片顺序（拓扑序 + 实例依赖）

```
[前置] 环境段（§一）→ [L0 4 片] → [L1 96 片] → [L2 8 片] → [L3 3 片]
→ [L4 1 片（须先起/确认 offset 11 实例）] → [L5 3 片（私有进程；L5-c 条件片）] → [汇总 vs R-00]
```

- 层内片序：L1 建议 `modules 8 批 → m8/m9/m10 → cherry main → scripts/aicore/shared → renderer-browser 逐文件`（长尾最后，防拖累整批）。
- 失败即停的粒度 = **片**：单片红 → 记录 + 继续后续片（保持其余层结论可用），但汇总判「未全绿」；**超时（300s）= 立即终止该片进程 + 停手上报**（不得自动重试覆盖）。

### 4.3 数字链落盘格式（每片 JSON + 汇总）

`test_reports/f24/channelA/numbers_<run_id>.json`：

```json
{
  "schema": "f24.channelA.numbers/1",
  "run_id": "20261017T2155+0800",
  "mode": "full",
  "env": {"avail_mb": 11857, "offset": 11, "ports": {"vite": 5184, "cdp": 9344, "api": 23344},
           "python": "3.13.5", "pytest": "9.0.2", "node": "v24.18.0", "pnpm": "10.27.0"},
  "shards": [
    {"id": "L0-a", "layer": "L0", "cmd": "python -X utf8 -m pytest tests/contract -q", "cwd": "D:/eureka_agent",
     "rc": 0, "elapsed_s": 12.3, "files": {"p": 2, "t": 2}, "tests": {"p": 114, "f": 0, "s": 0},
     "status": "green", "artifacts": ["L0/L0-a.txt"], "notes": ""}
  ],
  "totals": {"shards_total": 115, "shards_green": 0, "shards_red": 0},
  "vs_r00": {"degeneration": [], "attributed_known": [{"shard": "L1-a", "reason": "T18.1 已归因 9F"}]}
}
```

- 每片原始输出另存 `channelA/<层>/<片>.txt`（**先落盘再摘取**，防管道吞输出）。
- `status` 三值：`green` / `red` / `undecidable`（器械自检不成立或共享面不可注入——**必须**带 `notes` 归因）。

### 4.4 对照 R-00 的零劣化判据（4 条，全过才算）

1. **集合一致**：本次执行的片集合 = 本 runbook §二分片清单（**层计数 = 6**；新增分片须先登记再执行）；**分片减少 = 红**。
2. **逐片判定**：每片 `rc=0` 且计数行存在；例外仅限**白名单**（逐条归因、不得批量套用）：① T18.1 modules 9F 已归因清单；② renderer-browser ghost include 1 条；③ m9 6a4 风暴（**须先单文件复核为绿**才可入白名单）；④ 环境级 skip（L3 skip 门 2 条）。**未归因差异 = 红**。
3. **存在性对照 R-00 §2.1**：测试文件数不得减少（`py:modules 51` / `tests 15` / `cherry-main 184` / `m8 50` / `m9 32` / `m10 32` / `renderer-browser include 82 实 81+1ghost` 等）；**新增（用例增长）允许并归因；减少 = 红**。
4. **数字链落盘 + 可复算**：4.3 JSON 存在且各片 `artifacts` 可打开；对照 R-00 §2.2 历史链的每处差异有归因记录（`channelA/known_diffs.md` 维护白名单；A-07/A-08 各更新一次）。

---

## 五、内建护栏（全局强制；写入 runner，非纸面承诺）

1. **单次 ≤5min**：每片 subprocess `timeout=300`；超时 = kill + 判红 + **停手上报**；>300s 需求须人类显式豁免该特定轮次（§4.16 v32）。
2. **deadline + 迭代上限**：所有循环（分片枚举/扫描/轮询）显式上限（建议 ≤ 文件数+常数，禁 `while True`）；runner 入口先记 deadline（`time.monotonic()` 基准）。
3. **资源阈值断言**：每片开始前断言 `avail_mb ≥ 6144`（目标 8192）；**<6144 立即停手**；单进程 RSS >1GB 停手；测试进程 `join/wait` 全部带超时（§4.15 压测护栏的适用子集；本通道无压测装置，不启桥/核容量装置）。
4. **子进程无窗**：`creationflags=0x08000000`（py）/`windowsHide:true`（node）；复用历史探针前先核旗标。
5. **offset 纪律**：L0–L3/L5 不依赖实例；L4 用 **offset 11**（`EUREKA_SPECTRUM_OFFSET=11`；CDP 一律连 **9344** 本实例口）；探针读 `runtime_ports_dev-11.json` 事实面；领用/释放按 `OFFSET_REGISTRY.md` append；**跨线清场禁按进程名，禁杀他路口**。
6. **共享面不可变**：共享核 4096 / 共享桥 8770 只读 attach；重启/替换须跨线协同（`cross-branch-coordination`）。
7. **spawn 门**：L4 起 dev 实例前查 `avail ≥6144`；实例串行启动（峰值 ~2.9GB/台）。

---

## 六、已知陷阱规避清单（标题即“先看这里”索引；正文判法一行）

1. **renderer-browser 多文件同进程 = 0 passed 挂死**（f13 B2 实证）→ BATCH=1 逐文件独立进程 + 4s 冷却；no-match 且无 `Test Files` 行 = 器械异常，不得判产品红/绿。
2. **jsdom `renderer` project 环境级不可用**（§4.8 定论）→ **不跑、不修**；L1 只收 `renderer-browser`；`renderer` 层留「不适用 + 理由」给 A-07 矩阵。
3. **bare `node vitest.mjs` 破坏 vi.mock 拦截**（f13 两次事故）→ 一律 `pnpm vitest ...`（经 Python subprocess）。
4. **node.exe 直启被安全层拦截** → 一切 node/pnpm 走 runner 包装（本文件命令形态即纪律）。
5. **模块 3 从工程根跑会收集错**（`test_provider_mapper` 收集错误）→ 模块 3 必须在**其模块目录内**跑（T18 批 7 口径）。
6. **ghost include**：`GovernanceQuestionCard.test.tsx` 在 include 但文件不存在 → 逐文件 runner 先 `Test-Path` 过滤 + 显式计数（已知登记，非缺陷）。
7. **coldstart 固定口 5173/23334**：与基线/任何 dev 实例互斥 + 含冷构建 → **默认排除**（登记见 §三 L3）。
8. **anchor 案真核执行可 >420s**（B2 登记）→ 300s 硬限下拆 `-k` 分跑；仍超 ⇒ 停手 + 请示豁免，禁放宽。
9. **m9 6a4 风暴 flaky 前科（1F/2S）** → 单文件复核转绿才可入白名单；否则红。
10. **main collect ~100s 属正常**（T9G 实证 99.6s~101.45s）→ 挂死判据须区分 collect 长耗时 vs 死挂（窗口化观察）。
11. **模块 8 盘符大小写**：以 `realpathSync` 钉 root（配置已处理）→ 复制/比对路径时保持启动 cwd 实际大小写，防 React 双实例复发。
12. **watch 误启** → 一切 vitest 带 `run/--run`（否则 300s 兜底触发）。
13. **端口 owner 判定禁 `Select-Object -First 1`**（IPv4/IPv6 双栈去重，§4.13 器械自检项）；L4 的 api 23344 与 f17 保留段**叠界**（§三 L4）。
14. **主进程 bundle 不热加载** → L4 前若改过 `collector/orchestrator` 依赖，须受控重启 dev 实例（本通道不改产品码，仅触发）。
15. **器械假红两前科**：D-B5-1（selector 永不匹配 + 判据混同）/ D-3a'（`localhost` ≠ `127.0.0.1` → reload 静默吞）→ L4 自检三项必做；锚点命中 = 0 时禁报「渲染缺陷」。
16. **DOM 文本无分隔连读**（`seq` 正则不可靠）+ **rAF 节流 ~1Hz** → L4 判据用结构/等值/计数，禁脆文本切片。
17. **点击链面 toggle 副作用**（面板开合）→ UI 辅助动作用前先读状态，结束后复位。
18. **判据区分「压缩」与「裁剪」**（overflow:hidden + flex 收缩陷阱）→ DOM 类判据须显式测布局可承载性，不得只查文本存在。
19. **L3 skip 门 ≠ 通过**：核二进制/核配置两门任一缺 → skip（登记）；**LLM 不可达 = 红信号**（不得当 skip）。
20. **共享核/桥不可单方杀**（L5）→ 共享面注入一律「当前不可判定 + 登记」；静默跳过 = 违规。
21. **无窗旗标的历史探针复用前复核**（f20 live 110s 轮询弹窗前科）→ 无旗标先补，再跑。
22. **`--shard` 仅作 main 超限回退**：分片命令加入 runner 后仍需 300s deadline 包裹。
23. **超时分层**：外部 300s 硬限 ≠ 探针内部窗口（窗口化判据照旧缩小）；两层都写，缺一不可。

---

## 七、器械自检与红先证（A-01..A-06 逐层必交证据）

| 层 | 器械自检（观测动作发生性，至少其一可证） | 红先证（两跑制） | 落点 |
|---|---|---|---|
| L0 | pytest `collected N items` N>0；vitest `Test Files N` N>0 | 判据脚本反事实期望 → `AssertionError`（RED）→ 正跑绿（GREEN） | `L0/selfcheck.md` + `L0/redproof.md` |
| L1 | 各片计数行存在（`N passed`）；renderer-browser 每文件实收 ≥1 test | 数字链核对器喂错误期望必红（非恒真） | `L1/selfcheck.md` + `L1/redproof.md` |
| L2 | `collected` N>0；契约双拒绝对：合法过/非法拒双双成立 | 「拒绝断言」喂合法载荷必失败（RED） | `L2/` 同上 |
| L3 | 私有核健康 200 + 账本文件生成 + 端口 owner 属本进程 | MD5 不变/六段序断言反事实必红 | `L3/` 同上 |
| L4 | **注入类**：注入内容核侧可检索；reload 类：timeOrigin 变；DOM 类：锚点命中 >0 | 不存在 needle 断言必失败（RED） | `L4/` 同上 |
| L5 | 私有核 PID/端口 owner 与预期一致（双栈去重）；共享面 = 不可判定登记 | 恢复判据反事实必红 | `L5/` 同上 |

> 判「红/绿」前先过自检；任一项不成立 → **该案判「当前不可判定」**，不得报产品红/绿（§4.13 红线）。模板参照：`test_reports/f13_b1_redproof.py`、`test_reports/f16_live/e1_i8_redgreen.py`、`test_reports/f24/baseline/verify_r00.py`（red/green 两模式）。

---

## 八、写面与禁区（本通道全部工作包）

- **写面**：`test_reports/f24/channelA/**`（含本 runbook、各层 runner 副本、原始输出、数字链、自检/红先证记录）。runner 复制件只改 OUTDIR/timeout，不改分片定义。
- **禁区**：测试代码与配置（含 `vitest.config.ts` include 清单）、`public/**`、`.trae/rules/**`、`.opencode/**`、根 `AGENTS.md`、`modules/**`、`cherry-studio-v1.9/**`（除经其自带脚本只读调用）、`opencode/**`（核基线零改动）；各支线 `test_reports/f2N/**` 只读不写（L-I3 / R-03）。
- **纪律**：不调用 `question`/GN-004（叶层纪律；遇 `[V]`/裁决点返回闸门包）；探测/复算命令一律只读；不改被测物；**复跑不改断言**（红就是红，禁止改判据迁就）。

---

## 九、A-00 复算（本叶闭合信号核对）

```powershell
# ① 层计数 = 6（期望输出 6）
Select-String -Path "test_reports/f24/channelA/runbook.md" -Pattern "^\| \*\*L[0-5]\*\* " | Measure-Object | Select-Object -ExpandProperty Count
# ② 片时长断言在案（期望 >0：每片 ≤300s 硬限）
Select-String -Path "test_reports/f24/channelA/runbook.md" -Pattern "≤300s 硬限|timeout=300" | Measure-Object | Select-Object -ExpandProperty Count
# ③ 六层入口命令齐（§三各层「入口」小节存在）
Select-String -Path "test_reports/f24/channelA/runbook.md" -Pattern "^### L[0-5]" | Measure-Object | Select-Object -ExpandProperty Count
```

---

## 十、三段交接（rules-5 §二）

- **(1) 工程过程**：接收 A-00 brief（topology §三/§八）→ 读四锚（spec §6.2/§七、topology A-00 行、checklist §2.2、tasks L3-A-00 行）+ `AGENTS.md §4.10/§4.13/§4.15/§4.16` → 读 R-00 基线快照（§一/§2.1/§2.2/§三）→ **实探真实命令**（cherry `package.json` + `vitest.config.ts`（含 renderer-browser include 82 条与 1 幽灵实测）、模块 8/9/10 `package.json`/`vitest.config.ts`/launcher、`tests/contract`/`tests/integration/conftest.py`/root 7 py 件、f13 runner 四件（`f13_run_suite.py`/`f13_b2_batch_run.py`/T18 两 runner）、reuse_index 与 OFFSET_REGISTRY（offset 11 在用事实面））→ 命令去伪存真后成文（无法确证 5 处显式标注，见下）→ 产出本 runbook。
- **(2) 交接状态**：**本叶（A-00）产出完成，待主线程按 §九 复算核对后闭合**（层计数 = 6 + 片时长断言 + 六层入口齐）；**Route A 主体（A-01..A-08）= 未开始**（A-01..A-06 消费本文件 §二/§三 执行；A-07 以本文件为覆盖矩阵空格判据之一；A-08 实现 §四 入口）。
- **(3) 最终结果**：`test_reports/f24/channelA/runbook.md` = L0–L5 六层清单（7 列全填）+ 各层真实可执行入口命令 + 分片方案（**115 片：L0×4 / L1≈96 / L2×8 / L3×3 / L4×1 / L5×3**，每片 ≤300s）+ A-08 复跑入口草案（命令级入口 / 分片顺序 / 数字链 JSON 格式 / 零劣化 4 条判据）+ 内建护栏 7 条 + 陷阱清单 23 条 + 自检/红先证逐层要求。
  **显式标注的不可确证项（不得臆造，交下游核实）**：① L4 offset 11 适配版探针命令**尚不存在**——待 **A-05** 产出并核实（原版仅 hardcode 9333/4096）；② L5-c dev-stack 级探针（f13_b6a case50/51、t9h）现端口/栈前提——待 **A-06** 核实（默认共享面 = 当前不可判定）；③ L3-c anchor 案 300s 内拆分方案——待 **A-04** 实证；④ L1-b/c/d 与 L1-e 的**当前运行数字**（B0/T9G 数字为历史参照，2026-10-17 现数）——待 **A-02** 实测后回填为首次基线；⑤ m8 侧 depDag 断言覆盖状态——待 **A-01/A-07** 核实登记。

---
*文件：`test_reports/f24/channelA/runbook.md`｜产出：f24 A-00（2026-10-17）｜状态：本叶已闭合（待复算核对）*


---

---

## 十一、L0-e typecheck（2026-10-20 追加批 · A-07 OB-22/OB-24）

> **触发**：A-07 覆盖审计判 OB-22（typecheck:web）/ OB-24（typecheck:node）无 A 侧承载套件。本节为 **append-only 追加节**，不改动 §一~§十 既有内容。
> **写面**：本节仅追加本文件；执行输出落 `test_reports/f24/b4/closure/l0e/`。

| 片 | 命令 | rc | 墙钟 | 证据 |
|---|---|---:|---:|---|
| **L0-e-web** | `cmd.exe /c pnpm.cmd run typecheck:web`（cwd=`cherry-studio-v1.9`） | 0 | 15.38s | `b4/closure/l0e/logs/L0-e-web.txt` |
| **L0-e-node** | `cmd.exe /c pnpm.cmd run typecheck:node`（cwd=`cherry-studio-v1.9`） | 0 | 2.67s | `b4/closure/l0e/logs/L0-e-node.txt` |

**判定**：两腿均 **green**（tsgo `--noEmit` 零错）。L0 分片由 4 增至 **5 个命名片**（L0-a..L0-e），层计数仍为 6（L0 子片扩展，不改六层定义）。**OB-22/OB-24 的 A 侧承载已补口**；A-07 原审计文件不改，补口 addendum 见 `test_reports/f24/b4/closure/a07_gap_closure.md` 与 `known_diffs.md §十`。

---

## 十二、L5-c SI 判据修订登记（2026-10-21 · T3 复审 SB-B′）

> **背景**：L5-c SI 桥杀复起首跑 `si_l5_c.json` 的 `all_ok=false`；**原因 = 判据过粗**，非产品红。守护自愈 <1s，端口 down 窗口未被 1s 轮询捕获。
> **首跑证据（保留）**：`b4/live_si/si_l5_c.json`——
> - `b-down` = **GREEN-FAIL**（「bridge 28770 down within 30s」断言未成立；实测守护 2s 内复起，端口未持续 down）；
> - `b-counterfactual-healthy` = **RED-FAIL**（反事实「杀后仍 healthy」本应 AssertionError，但因复起后 health=200，反事实成立 → 红证未如期）。
> **取代证据**：`b4/live_si/si_l5_c_bridge.json`——判据改为 **「PID 变更 + health 200」**：杀前 owner=25176 → 杀后 owner=22080，health=200，2.0s 内复起；`red_ok=true`（反事实 owner 不变 → AssertionError 如期）、`respawn_ok=true`、`all_ok=true`。
> **判据修订**：端口 down 判据在「守护自愈 <1s」场景下不可用（观测动作可能从未发生）；改用 **PID 变更 + health** 作为 GREEN，反事实 **owner 不变** 作为 RED。两跑制 = RED（owner 不变断言抛 AssertionError）/ GREEN（PID 变 + health 200 通过）。
> **共享面口径**：本窗 8770 owner 为空（缺席），`shared-untouched` **仅对 4096 有效**；**8770 不可判定**（不得以「前后都为空」冒充 untouched）。
> **证据**：`b4/live_si/{si_l5_c.json,si_l5_c_bridge.json}`；`b4/closure/summary.md §1.3`。

> **O-5 复核注**：本次 RED **仅覆盖「PID 变更」半段**（反事实 owner 不变 → AssertionError）；**「health 200」半段无独立反事实断言**（仅 GREEN 正向），列为待补。
