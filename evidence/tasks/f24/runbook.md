# f24 · 全局套装可复跑入口 runbook（R-01）

> **锚位**：f24 支线 Route R · 工作包 **R-01**（复跑入口聚合；E19 严格依赖 = `{A-00, B-00} → R-01`）｜ 叶执行者 = R-01 委派叶（`task_id` 由拉起方捕获登记，本文件不臆造）。
> **承载判据**：**C-f24-4**（回归基线 + 可复跑；对照基线零劣化）｜ 独立闭合信号（topology §三 R-01 行 / checklist §2.4 R-01 行）= **全局套装一键/命令级复跑入口 + 内建 deadline/迭代上限/资源阈值断言 + ≤5min 分片**，以便一键复跑；复算 = 入口存在性 + 护栏命中 + 三值状态表。
> **上游输入**：[A-00 通道 A runbook](file:///d:/eureka_agent/test_reports/f24/channelA/runbook.md) §二/§三/§四/§五 + [B-00 通道 B runbook](file:///d:/eureka_agent/test_reports/f24/channelB/runbook.md) §二/§五 + [R-00 基线快照](file:///d:/eureka_agent/test_reports/f24/baseline/baseline_snapshot_20261017.md) + [baseline/README](file:///d:/eureka_agent/test_reports/f24/baseline/README.md) + `AGENTS.md §4.10/§4.13/§4.15/§4.16` + `OFFSET_REGISTRY.md`。
> **产出日期**：2026-10-18 01:00 (+08:00)（本文件产出时点；环境实测 avail **6883MB** ≥ 硬门 6144MB；dev-11 事实面 `test_reports/runtime_ports_dev-11.json` @2026-10-17T16:02:09.278Z）。
> **写面 / 边界（本工作包）**：**只写本文件** `test_reports/f24/runbook.md`；**只读**引用 `test_reports/f24/**`、`AGENTS.md`、`.trae/specs/f24-dual-channel-suite/**`、`OFFSET_REGISTRY.md`。**不执行任何套件/探针**（本工作包为入口聚合与状态登记）；**禁改** A-00/B-00、各层/各组证据目录、测试代码、测试配置、`public/**`、`.trae/rules/**`、`.opencode/**`、根 `AGENTS.md`、`modules/**`、`cherry-studio-v1.9/**`、`opencode/**`。不调用 `question` / GN-004；遇阻塞返回闸门包。
> **命令真实性声明（诚实性纪律）**：本文所有「当前可用」入口均逐条取自**现行真实脚本**（`run_l0.py` / `run_l1.py` / `run_l2.py` / `run_l3.py` / `b01_golden.py` / `b01_redproof.py` 的脚本头 usage 与实测证据）；**尚不存在者一律标「待续批 / 当前不可执行」，不写成可用入口**（见 §二/§九）。

---

## 〇、事实源与对照物

| 项 | 来源 | 用途 |
|---|---|---|
| 六层定义（L0–L5）+ 饱和口径 | `AGENTS.md §4.10`；f24 spec §6.2；A-00 §二 | 通道 A 分层 |
| 五组触发路径（B-01..B-05，65 条 = 63 复用 + 2 新增） | B-00 §二/§2.6（复算命令已实测：65/63/2） | 通道 B 分组 |
| 单次 ≤5min / deadline / 迭代上限 / 资源阈值 / 无窗 | `AGENTS.md §4.16`（v32/v35） | 全局护栏 |
| offset 领用 / 禁按名清场 / 共享核桥只读 attach | `AGENTS.md §4.15`；`OFFSET_REGISTRY.md`（offset 11 = dev-11，2026-10-17 20:40 领用，在用） | 装置纪律 |
| 器械自检 + 红先证两跑制 | `AGENTS.md §4.13` | 逐层/逐案判绿前提 |
| **零劣化对照物 = R-00 基线** | `baseline/baseline_snapshot_20261017.md` §2.1（静态数）+ §2.2（历史链） | 复跑对照 |
| 数字链历史参照 | T18.1（`test_reports/s45_t18/20261013/`）、f13 B0/B2/T9B/T9G | 差异归因参照（引用不重算） |

---

## 一、前置（所有模式共用；每轮独立执行）

1. **环境指纹（只读，<5s）**：`python test_reports\f24\baseline\probe_env.py` → 对照 R-00 §一；端口现状与 R-00 的差异须判定性质（L0–L3/L5 不依赖 dev 实例；L4 与通道 B 依赖 dev-11）。
2. **spawn 门（硬门）**：每轮开始前断言 **avail ≥ 6144MB**（目标 8192MB）；**<6144MB 立即停手、不叠加新负载、上报**（§4.16 规则 2/7）。本文件产出时实测 6883MB（贴硬门但满足）。
3. **Python 环境（cwd = 工程根）**：
   ```powershell
   $env:PYTHONPATH = "D:\eureka_agent\modules"; $env:PYTHONIOENCODING = "utf-8"
   ```
   pytest 一律 `python -X utf8 -m pytest <targets>`；**本机 node.exe 直启被安全层拦截** ⇒ 一切 node/pnpm 调用于 Python subprocess 内进行（现有 runner 已内建）。
4. **子进程无窗（红线）**：py `creationflags=0x08000000`；node `windowsHide:true`；历史一次性装置复用前先核旗标。
5. **实例前提（仅 L4 / 通道 B）**：`dev-11` 在场（vite **5184** / CDP **9344** / API **23344**；共享核 **4096** / 共享桥 **8770** attach；applied 事实面 = `test_reports/runtime_ports_dev-11.json` + 实际监听 owner）。**L0–L3、L5 不需要 dev 实例**（L3/L5 自起私有核）。
6. **连通预检（只读；L4/B 前必做）**：
   ```powershell
   curl.exe -s -m 3 http://127.0.0.1:9344/json/version   # CDP 本实例口
   curl.exe -s -m 3 http://127.0.0.1:8770/healthz        # 共享桥（只读体检）
   curl.exe -s -m 3 http://127.0.0.1:4096/api/health     # 共享核
   ```
   任一不达 ⇒ 该轮判「当前不可判定」并登记，不得改用他路口/他实例。
7. **vitest 纪律**：一切调用必须带 `run` / `--run`，防误入 watch 挂死；**禁止 bare `node vitest.mjs`**（破坏 `vi.mock` 拦截，f13 两次事故）。
8. **运行单（run manifest）**：每轮开始前记录 `run_id / mode / target / cmd / cwd / started / avail_mb`；结束后补 `ended / elapsed_s / rc / 计数 / artifacts`（§七数字链）。

---

## 二、入口台账（append-only；当前可用性矩阵）

### 2.1 当前可用性（截至本文件产出）

| 入口 ID | 层/组 | 入口命令（当前形态） | 可用性 | 实测/预算（单次调用） | 证据目录 | 数字链产物 |
|---|---|---|---|---|---|---|
| **A-L0** | L0 静态/契约（4 片/7 子命令） | `python -X utf8 test_reports/f24/channelA/L0/run_l0.py` | **可用** | ≈28s（4 片合计） | `test_reports/f24/channelA/L0/` | `L0/numbers.json` |
| **A-L1** | L1 进程内逻辑（96 片） | `python -X utf8 test_reports/f24/channelA/L1/run_l1.py --only <片/组>`；全量导出：`... --numbers` | **可用**（须按 §五切片；全量不可单轮） | 单片上限 300s；分组见 §三 | `test_reports/f24/channelA/L1/` | `L1/numbers.json`（`--numbers` 重算） |
| **A-L2** | L2 跨进程契约（8 片） | `python -X utf8 test_reports/f24/channelA/L2/run_l2.py --only <片>` | **可用** | 分组见 §三；a-3 实测 181.45s | `test_reports/f24/channelA/L2/` | `L2/run_l2_results.json`（顶层归一化待 A-08） |
| **A-L3** | L3 真实进程集成（3 片） | `python -X utf8 test_reports/f24/channelA/L3/run_l3.py --only <片>`；`--precheck` 仅预检 | **可用** | a 22.10s / b 59.14s / c 183.05s | `test_reports/f24/channelA/L3/` | `L3/numbers.json` |
| **A-L4** | L4 全栈 E2E 黄金路径（1 片） | **不存在**（offset-11 适配版须 A-05 产出；原版 `f13_b3_case9_golden_v3.py` hardcode 9333/4096/基线 DB，**不得直接用于 dev-11**） | **待续批** | — | `channelA/L4/`（目录不存在） | 待 A-05 |
| **A-L5** | L5 故障注入（3 片） | **不存在**（L5 runner 须 A-06 产出；`test_fault_injection.py` / `test_timing_injection.py` 仅为原料） | **待续批** | — | `channelA/L5/`（目录不存在） | 待 A-06 |
| **B-00** | B 通道前置（触发路径清单） | 文档型：`Test-Path test_reports/f24/channelB/runbook.md` + 路径计数（§2.3） | **已产出（文档型，非执行）** | <5s | `test_reports/f24/channelB/runbook.md` | —（不适用） |
| **B-01** | B-01 黄金路径（G1/G2/G3） | `python -X utf8 test_reports/f24/channelB/golden/b01_golden.py g1|g2|g3|summary`；红先证：`python -X utf8 test_reports/f24/channelB/golden/b01_redproof.py both` | **可用**（须 dev-11 在场） | 单案 ≤270s（内建）；实测 19.6/24.8/27.4s | `test_reports/f24/channelB/golden/` | `golden/case_results.json` |
| **B-02** | B-02 治理链（14 条路径） | **不存在**（执行器 + P-N2 适配层待 B-02 产出） | **待续批** | — | `channelB/governance/`（目录不存在） | 待 B-02 |
| **B-03** | B-03 并发/委派（11 条） | **不存在**（待 B-03 产出） | **待续批** | — | `channelB/delegation/`（目录不存在） | 待 B-03 |
| **B-04** | B-04 故障/破坏（16 条） | **不存在**（待 B-04 产出；受限案 F-10/F-11 默认「当前不可判定」） | **待续批** | — | `channelB/fault/`（目录不存在） | 待 B-04 |
| **B-05** | B-05 边缘/组合（15 条） | **不存在**（待 B-05 产出；P-N3/P-N4 探针未产出） | **待续批** | — | `channelB/edge/`（目录不存在） | 待 B-05 |
| **一键** | A+B 全量 | **不存在**（`run_all.py` 待 A-08〔A 侧〕/ B-07〔B 侧〕产出；当前以 §三 命令级入口为准） | **待续批** | — | `test_reports/f24/` | 待 A-08/B-07 |

**计数**：层/组入口 **12**（A 6 + B 6）；当前可执行层/组 = **A 4（L0–L3）+ B 1（B-01，B-00 为文档型前置核验）**；待续批层/组 = **A 2（L4/L5）+ B 4（B-02..B-05）**。当前可执行**命令调用轮数 = 31**（A 26 = L0×1 + L1×17 + L2×5 + L3×3；B 5 = B-01×5），见 §三。

### 2.2 追加登记规则（append-only）

1. 新入口（A-05/A-06/B-02..B-05/A-08/B-07）产出后，**只在本表追加行**（标注日期 + 工作包 + 命令 + 证据目录），不覆写既有行。
2. 新分片/新触发路径须**先登记再执行**（先加行，后跑；§七判据 1）。
3. 入口失效/改名：保留原行并追加「失效/更名」行（旧行不得删除），写明失效条件与替代入口。
4. 本表是**计划面**；运行期事实面 = 实际监听 owner + `test_reports/runtime_ports*.json`，冲突时以事实面为准。

### 2.3 B-00 前置核验（文档型；无执行）

```powershell
Test-Path "test_reports\f24\channelB\runbook.md"    # 期望 True
(Select-String -Path "test_reports\f24\channelB\runbook.md" -Pattern '^\| \*\*B0[1-5]-[A-Z]\d{2}\*\*' -AllMatches).Matches.Count   # 期望 65
(Select-String -Path "test_reports\f24\channelB\runbook.md" -Pattern '^\| \*\*B0[1-5]-[A-Z]\d{2}\*\*.*〔复用').Count               # 期望 63
(Select-String -Path "test_reports\f24\channelB\runbook.md" -Pattern '^\| \*\*B0[1-5]-[A-Z]\d{2}\*\*.*〔新增').Count               # 期望 2
```

> 实测（本文件产出时）：True / 65 / 63 / 2（与 B-00 §2.6 期望一致）。

---

## 三、full 模式（A 通道 L0→L1→L2→L3→L4→L5；B 通道 B-00→B-01..B-05）

### 3.1 总序与执行单位

```
[前置 §一] → A-L0 → A-L1 → A-L2 → A-L3 → A-L4（待续批）→ A-L5（待续批）
→ B-00 前置核验 → B-01 → B-02..B-05（待续批）→ 汇总（vs R-00）
```

**关键口径**：**full 不是一次长进程调用**，而是**多个 ≤300s 的独立调用序列**（§4.16 v32 + 本工作包任务口径）；每轮只跑一个层/组/切片，轮间串行；**任一轮 >300s = 终止该轮 + 停手上报**，不得把多轮拼成单轮长跑。

**当前可执行 full 轮次**（31 轮；待续批层/组不占轮次）：

| 轮序段 | 层/组 | 轮数 | 入口 |
|---|---|---:|---|
| R0 | 前置 + 环境段 | 1 | §一（预检/资源门/连通） |
| R1 | A-L0 全量 4 片 | 1 | `run_l0.py` |
| R2–R18 | A-L1（a×8 / b / c / d / e / f / g×4） | 17 | `run_l1.py --only ...`（§3.2） |
| R19–R23 | A-L2（a-1..a-4 / b+c+d） | 5 | `run_l2.py --only ...`（§3.2） |
| R24–R26 | A-L3（a / b / c） | 3 | `run_l3.py --only ...`（§3.2） |
| R27 | A-L4 | 0（待 A-05） | — |
| R28 | A-L5 | 0（待 A-06） | — |
| R29–R33 | B-01（g1 / g2 / g3 / summary / redproof） | 5 | `b01_golden.py` + `b01_redproof.py`（§3.3） |
| — | B-02..B-05 | 0（待各自工作包） | — |

### 3.2 A 通道逐层入口（命令级；每轮一条命令）

**A-L0（1 轮；4 片/7 子命令）**：
```powershell
python -X utf8 test_reports/f24/channelA/L0/run_l0.py
```
证据：`channelA/L0/{numbers.json,summary.md,selfcheck.md,redproof.md,L0-*.txt}`。

**A-L1（17 轮；单片/组 ≤300s）**：
```powershell
# L1-a modules 8 批（每批一轮）
python -X utf8 test_reports/f24/channelA/L1/run_l1.py --only L1-a-1
python -X utf8 test_reports/f24/channelA/L1/run_l1.py --only L1-a-2
# ... L1-a-3 .. L1-a-8 同构
# L1-b/c/d（模块 8/9/10；各一轮）
python -X utf8 test_reports/f24/channelA/L1/run_l1.py --only L1-b
python -X utf8 test_reports/f24/channelA/L1/run_l1.py --only L1-c
python -X utf8 test_reports/f24/channelA/L1/run_l1.py --only L1-d
# L1-e cherry main（一轮；实测 122.37s）
python -X utf8 test_reports/f24/channelA/L1/run_l1.py --only L1-e
# L1-f scripts+aiCore+shared（一轮；实测合计 ≈11s）
python -X utf8 test_reports/f24/channelA/L1/run_l1.py --only L1-f
# L1-g renderer-browser 逐文件（4 轮 × 20/20/20/21 文件；单片 ~10.7s 含 4s 冷却）
python -X utf8 test_reports/f24/channelA/L1/run_l1.py --only L1-g --slice 1:20
python -X utf8 test_reports/f24/channelA/L1/run_l1.py --only L1-g --slice 21:40
python -X utf8 test_reports/f24/channelA/L1/run_l1.py --only L1-g --slice 41:60
python -X utf8 test_reports/f24/channelA/L1/run_l1.py --only L1-g --slice 61:81
# 全部轮结束后导出层数字链（重算全量 shards）
python -X utf8 test_reports/f24/channelA/L1/run_l1.py --numbers
```
证据：`channelA/L1/`（逐片 txt + `numbers.json` + `attribution_notes.json` + `redproof.md`）。
注：L1-c 实测 275.57s（贴 300s 上限）；L1-a-4 实测 213.52s；超时处置见 §五。

**A-L2（5 轮；a-3 单独成轮）**：
```powershell
python -X utf8 test_reports/f24/channelA/L2/run_l2.py --only L2-a-1
python -X utf8 test_reports/f24/channelA/L2/run_l2.py --only L2-a-2
python -X utf8 test_reports/f24/channelA/L2/run_l2.py --only L2-a-3
python -X utf8 test_reports/f24/channelA/L2/run_l2.py --only L2-a-4
python -X utf8 test_reports/f24/channelA/L2/run_l2.py --only L2-b-1,L2-c-1,L2-c-2,L2-d-1
```
证据：`channelA/L2/`（`L2-*.txt` + `run_l2_results.json` + `redproof.md`）。
注：A-00 允许 L1 同集合输出复用于 L2-a（须同窗口双链接）；本 runbook 默认**独立重跑**（最稳），复用仅在记录双链接与时间戳时允许。

**A-L3（3 轮；L3-c 单独成轮）**：
```powershell
python -X utf8 test_reports/f24/channelA/L3/run_l3.py --only L3-a
python -X utf8 test_reports/f24/channelA/L3/run_l3.py --only L3-b
python -X utf8 test_reports/f24/channelA/L3/run_l3.py --only L3-c
```
证据：`channelA/L3/`（`L3-*.txt` + `L3-*.kernel.txt` + `numbers.json` + `redproof.md`）。
红线：L3 私有核/进程内私有桥/临时账本；**不触碰共享核 4096 / 共享桥 8770 / 任何 dev 实例**；默认排除 `test_dev_coldstart.py`（登记不静默）。

**A-L4 / A-L5**：**当前不可执行（待续批）**——A-05 须先产出 offset-11 适配版黄金路径探针（读 `runtime_ports_dev-11.json`；CDP 只连 9344）；A-06 须先产出 L5 分片 runner（私有核故障/时序；L5-c 共享面注入默认「当前不可判定」）。产出后按 §2.2 追加本表与 §3.2 命令。

### 3.3 B 通道逐组入口（命令级；每轮一命令）

**B-00（前置核验，无执行）**：§2.3（`Test-Path` + 65/63/2）。

**B-01（5 轮；须 dev-11 在场）**：
```powershell
python -X utf8 test_reports/f24/channelB/golden/b01_golden.py g1
python -X utf8 test_reports/f24/channelB/golden/b01_golden.py g2
python -X utf8 test_reports/f24/channelB/golden/b01_golden.py g3
python -X utf8 test_reports/f24/channelB/golden/b01_golden.py summary
python -X utf8 test_reports/f24/channelB/golden/b01_redproof.py both
```
证据：`channelB/golden/`（`cases/g1..g3.json` + `case_results.json` + `redproof.md` + `summary.md`）。
注：单案内建 270s deadline（<300s 硬限）；**案间串行**（共享 CDP/核/桥单点）；G2 的 D 环当前为「待核登记」（面板未挂载/未检出），**不得改写成绿**。

**B-02..B-05（待续批）**：执行器与 P-N2（实例适配薄层：9344/5184/实例 DB/EV_ROOT 重定向）尚未产出；B-00 §2.2–§2.5 的触发路径行**是路径来源，不是当前可执行入口**（f13 族探针硬编码 9333/5173，直接跑会指错实例）。各工作包产出后按 §2.2 追加。

---

## 四、incremental 模式（改动点测）

### 4.1 原则

- **只跑受影响的最小层/组/片集合**；不受影响者不跑（但须在运行单写明「未跑 + 理由」）。
- 入口仍走 §二 命令；L1/L2/L3 支持 `--only`；B-01 支持单案（`g1|g2|g3`）。
- incremental 结果**不得替代 full**：full 是对 R-00 的零劣化判据；incremental 只回答「本次改动是否波及对应判据面」。
- 若改动同时触及 ≥2 个通道，按 **A→B** 顺序各自独立轮次执行。

### 4.2 改动点 → 受影响入口映射（8 类）

| # | 改动类型（改动点） | 受影响层/组（最小集） | 当前可用命令（示例） |
|---|---|---|---|
| 1 | 契约/数据 schema（`public/**`，走 s0601） | L0-a；L2-c（py 双拒绝 + m9/m10 投影）；L2-d（消费方 schema）；必要时 B-01-G3 | `run_l0.py`；`run_l2.py --only L2-c-1,L2-c-2,L2-d-1`；`b01_golden.py g3` |
| 2 | 核适配/桥/U0（`modules/模块0_核适配层/**`） | L2-a（4 片）；L5-a/L5-b（待续批）；B-04（待续批） | `run_l2.py --only L2-a-1,L2-a-2,L2-a-3,L2-a-4` |
| 3 | 治理三族/权限/账本（U3/U5'/核配置） | L3-b（真核运行期求值）；B-02（待续批） | `run_l3.py --only L3-b` |
| 4 | 渲染层/IDE 面板/UI（cherry renderer、模块 8） | L1-g（靶向片）；L1-b（模块 8）；B-01-G1/G2（D 环） | `run_l1.py --only L1-g-<NN>`；`run_l1.py --only L1-b`；`b01_golden.py g1` |
| 5 | 会话/委派/会话流（SessionService、subagent 链） | L1-e（main 靶向文件）；L1-g 靶向片；L3-a；B-03（待续批） | `run_l1.py --only L1-e`；`run_l1.py --only L1-g-<NN>`；`run_l3.py --only L3-a` |
| 6 | 状态投影/黑盒（U2/模块 10） | L1-d；L2-c-2（m10 契约投影）；B-04-F14（待续批） | `run_l1.py --only L1-d`；`run_l2.py --only L2-c-2` |
| 7 | 仅测试资产/测试配置（不含产品码） | 对应层/片（改哪层跑哪层）；**不跑**无关层 | 按 `--only` 靶向 |
| 8 | 仅文档/规则（锚点、note、runbook） | L0-b（三族名一致性，轻量冒烟）；B-00 核验（文档计数） | `run_l0.py`；§2.3 |

**靶向片 ID 说明**：L1-g 的片 ID 为 `L1-g-01..81`（对照 `channelA/L1/summary.md` §二 文件表）；L1-e 无单文件选择器，按「组级重跑 + 结果按文件差分」处理（不得谎称单文件靶向）。

---

## 五、分片与时限（硬规则）

1. **每片 ≤300s**：分片定义以 A-00 §二/§三 为准（L0×4 / L1≈96 / L2×8 / L3×3 / L4×1 / L5×3 = 115 片）；runner 内 `subprocess timeout=300`。
2. **每轮调用 ≤300s**：full 由多轮独立调用组成；**不得单轮超 5min**（§4.16 v32）。当前轮次切分见 §三（A 26 轮 + B 5 轮）。
3. **超 300s 处置**：① 先按分片器拆（L1 `--only/--slice`；L3-c `-k geass|homura|dual`；L1-e `--shard=1/2,2/2`）；② 单案仍 >300s ⇒ **终止 + 停手上报**；**>300s 的单轮必须人类显式豁免该特定轮次**，不得自动放行、不得放宽判据。
4. **分片间串行 + 冷却**：L1-g 片间冷却 4s；通道 B 案间串行（共享 CDP/核/桥）。
5. **输出先落盘再摘取**（防管道吞输出）；`0 passed` 且无 `Test Files` / `collected` 行 = 器械异常 ⇒ 「当前不可判定」，不得报产品红/绿。
6. **禁止**：`while True`、无界集合、无 deadline 挂跑、`sleep N` 长循环观测（短周期单发）。

**近上限观察值（复跑时重点盯）**：L1-c 275.57s、L1-a-4 213.52s、L2-a-3 181.45s、L3-c 183.05s、L1-e 122.37s。

---

## 六、护栏（内建 + 运行纪律）

| # | 护栏 | 落地要求 |
|---|---|---|
| 1 | **deadline** | 每 runner 全局 deadline + 每子命令/片 timeout=300s；入口先记 `time.monotonic()` 基准 |
| 2 | **迭代上限** | 分片枚举定长（L0 7 子命令 / L1 96 片·MAX_ITER=110 / L2 8 / L3 3+拆跑 6）；禁 `while True` |
| 3 | **资源阈值断言** | 每片/轮前 `avail_mb ≥ 6144`（目标 8192）；**<6144 停手**；单进程 RSS >1GB 停手；`join/wait` 全带超时 |
| 4 | **无窗** | py `creationflags=0x08000000`；node `windowsHide`；历史装置复用前先补旗标 |
| 5 | **offset 纪律** | `EUREKA_SPECTRUM_OFFSET=11` / `EUREKA_INSTANCE_TAG=dev-11` / `EUREKA_RUNTIME_PORTS_FILE=test_reports/runtime_ports_dev-11.json`；CDP 只连 **9344**；L0–L3/L5 不依赖实例 |
| 6 | **共享核/桥只读 attach** | 共享核 4096 / 共享桥 8770 **只读**；**禁启停/杀/重启**；确需变更 ⇒ `cross-branch-coordination` + 人类 ack |
| 7 | **清场只按自己 PID 树/端口 owner** | 禁按名清场（`taskkill /IM node.exe`、`Get-Process node,electron | Stop-Process`）；禁杀他路口；孤儿清场仅按「自起子进程 PID=PPID」 |
| 8 | **不调 question / GN-004** | 叶层纪律；遇 `[V]`/越级闭合/人类裁决点 ⇒ 返回闸门包，不自行升级 |
| 9 | **复跑不改断言** | 红就是红；禁止改判据/改测试迁就结果；已归因项按白名单逐条登记，不批量套用 |

---

## 七、数字链与零劣化对照

### 7.1 A 通道：`channelA/numbers_<run_id>.json`（每次复跑必须产出）

- **当前状态**：L0/L1/L3 各有层级 `numbers.json`（run_id 在案）；L2 为 `run_l2_results.json`；**顶层聚合 `numbers_<run_id>.json` 的生成器 = A-08（待续批）**。在 A-08 产出前，命令级复跑以「层级 numbers + 运行单 + 手工聚合」满足记录要求，但**不得宣称 full 已有一键数字链**。
- **必需字段**（A-00 §4.3 格式，顶层归一化）：

```json
{
  "schema": "f24.channelA.numbers/1",
  "run_id": "20261018T0100+0800",
  "mode": "full|incremental",
  "started_at": "2026-10-18T01:00:00+08:00",
  "ended_at": "2026-10-18T...",
  "env": {"avail_mb_min": 6883, "offset": 11, "ports": {"vite": 5184, "cdp": 9344, "api": 23344, "kernel": 4096, "bridge": 8770},
           "python": "3.13.5", "pytest": "9.0.2", "node": "v24.18.0", "pnpm": "10.27.0"},
  "shards": [
    {"id": "L0-a", "layer": "L0", "cmd": "python -X utf8 -m pytest tests/contract -q", "cwd": "D:/eureka_agent",
     "rc": 1, "elapsed_s": 2.7, "counts": {"collected": 114, "passed": 105, "failed": 9},
     "status": "red|green|undecidable", "attribution": "L0 summary §4-1（blackbox 契约历史债务）",
     "artifacts": ["channelA/L0/L0-a.txt"], "notes": ""}
  ],
  "totals": {"shards_total": 115, "green": 0, "red": 0, "undecidable": 0, "timeout": 0},
  "vs_r00": {"degeneration": [], "attributed_known": [{"shard": "L0-a", "reason": "9F 历史债务"}]}
}
```

- 每片原始输出另存 `channelA/<层>/<片>.txt`；`status` 三值必须与证据一致。

### 7.2 B 通道：`channelB/<组>/case_results.json`（每案/每组必须产出）

- 组落点：`golden/`（B-01，已产出）、`governance/`（B-02）、`delegation/`（B-03）、`fault/`（B-04）、`edge/`（B-05）。
- 必需字段（B-00 §五 格式）：`suite / generated_at / instance / cases[]（id, rings A–E, selfcheck, redproof, verdict, evidence）/ redproof / unattributed_or_undecidable`。
- 汇总：B-07 产出 `channelB/rerun.md`（逐案行 + 组级汇总 + vs R-00 + 总时长/分片数）。

### 7.3 对照 R-00 的零劣化判据（4 条，全过才算）

1. **集合一致**：A 片集合 = 本 runbook/A-00 已登记清单（**层计数 = 6**；片数基线 4/96/8/3/1/3 = **115**；新增/减少须先登记）；B 组 = 5 组、**路径 65（63 复用 + 2 新增）**。**减少 = 红**。
2. **逐片 rc/计数**：每片 `rc=0` 且计数行存在（pytest `collected N` / vitest `Test Files N`，N>0）；例外仅限**逐条归因的白名单**（§7.4）；未归因差异 = 红。
3. **文件存在性对照 R-00 §2.1**：`py:modules 51` / `py:tests 15` / `cherry-main 184` / `m8 50` / `m9 32` / `m10 32` / `renderer-browser include 82（实 81 + 1 ghost）` 等不得减少；增长（新增用例）允许并归因；减少 = 红。
4. **差异归因白名单**：A 侧维护 `channelA/known_diffs.md`（**当前不存在，待 A-07/A-08 产出**）；B 侧由 B-06/B-07 在 `selfcheck_audit.md` / `rerun.md` 维护。**新差异（未被 T18.1/f13 登记、也不在本白名单）= 劣化信号 = 红**。白名单未产出前，**不得宣布「全局零劣化」**（只能按层报告「已归因 / 未归因」）。

**受限/不可判定登记（不得静默）**：L4/L5 未执行；B-04 F-10/F-11（共享核/桥杀）默认「当前不可判定」；B-01-G2 D 环待核；L3 默认排除 `test_dev_coldstart.py`；L5-c 共享面注入不可判定。以上一律进入状态表与汇总，不得写成绿。

### 7.4 当前已归因白名单素材（供 A-07/A-08 形式化；本文件只登记，不替代白名单文件）

| 层/组 | 已归因项 | 依据 |
|---|---|---|
| L0-a | 9F = `tests/contract/blackbox` 测试侧钉旧值（probes 1.0.1 vs 1.2.0、registry 11≠9、snapshot 1.8.0 等） | `L0/summary.md` §4-1（三重登记链） |
| L1-a | 12F = T18.1 9F 白名单（F1/F2/F3-F9）+ 活核环境红 ×3（a-2 ×1、a-4 ×2） | `L1/summary.md` §四 1–5；`attribution_notes.json` |
| L1-e | 2F 持续红（providersReadFailure、EurekaInstanceLauncher.r8）+ LoggerRotation flake（复跑绿，不计红） | `L1/summary.md` §四 6 + §五 |
| L1-g-79 | FV-2 活账（by design；待 s0601 专项授权） | `L1/summary.md` §四 7 |
| L2-a-1/a-3/a-4 | 活核环境条件红（重锚送达活核）；a-4 = T18.1 F2 | `L2/summary.md` §四 |
| L2-c-1 | 9F = 同 L0-a（blackbox 契约历史债务） | `L2/summary.md` §四-4 |
| L3-b | ④a 写被审物放行 = E3「三族能力全平齐」后测试资产未同步（非产品劣化） | `L3/summary.md` §4-2（核 sqlite 取证） |
| B-01-G2 | D 环待核（面板未挂载/未检出） | `channelB/golden/summary.md` + `g2_panel_finding.md` |

---

## 八、三值状态表（截至本文件产出 2026-10-18 01:00 +08:00）

> 三值图例：**绿** = 该层/组全部片/案通过；**红（已归因）** = 存在红片/案且已逐条归因（白名单待形式化）；**当前不可判定** = 器械自检不成立/受限面/证据缺失；**待续批** = 工作包尚未产出执行入口或尚未执行。**未执行不得写成绿**。层/组内混合时按「最差片」聚合，明细列给出绿/红计数。

| 层/组 | 三值状态 | 明细（截至本文件产出） | 证据路径（只读） |
|---|---|---|---|
| **A-L0** | **红（已归因）** | 4 片：3 绿 + 1 红（L0-a 契约 114c = 105P + 9F，blackbox 契约历史债务）；0 undecidable | `channelA/L0/summary.md`；`L0/numbers.json`（run_id `20261017T224726+0800`）；`L0/redproof.md` |
| **A-L1** | **红（已归因）** | 96 片：89 绿 + 7 红（L1-a 5 片 12F / L1-e 2F / L1-g-79 2F；全部登记，0 未归因）；0 timeout / 0 undecidable | `channelA/L1/summary.md`；`L1/numbers.json`（run_id `2026-10-17T22:59:31+08:00`）；`attribution_notes.json`；`redproof.md` |
| **A-L2** | **红（已归因）** | 8 片：4 绿 + 4 红（a-1/a-3/a-4 环境红 + c-1 9F）；0 undecidable；wall 285.27s | `channelA/L2/summary.md`；`L2/run_l2_results.json`（started `2026-10-17T21:57:35`）；`redproof.md` |
| **A-L3** | **红（已归因）** | 3 片：2 绿 + 1 红（L3-b ④a E3 语义失配，测试资产族）；0 undecidable；wall 274.06s | `channelA/L3/summary.md`；`L3/numbers.json`（run_id `20261018T0036+0800`）；`redproof.md` |
| **A-L4** | **待续批** | A-05 未产出；`channelA/L4/` 目录不存在；无执行 | —（目录不存在） |
| **A-L5** | **待续批** | A-06 未产出；`channelA/L5/` 目录不存在；无执行 | —（目录不存在） |
| **B-00** | **不适用（文档型前置）** | 已产出（2026-10-17）；路径计数 65/63/2 实测一致；**非执行结果，不参与运行三值** | `channelB/runbook.md` |
| **B-01** | **绿（附 1 项待核登记）** | 3/3 案 PASS（G1/G2/G3）；`unattributed_or_undecidable = 1`（G2 D 环：面板未挂载/未检出）；红先证 RED/GREEN 双成立 | `channelB/golden/summary.md`；`golden/case_results.json`（2026-10-18 00:56:34）；`golden/redproof.md`；`golden/g2_panel_finding.md` |
| **B-02** | **待续批** | 工作包未产出；`channelB/governance/` 目录不存在 | —（目录不存在） |
| **B-03** | **待续批** | 工作包未产出；`channelB/delegation/` 目录不存在 | —（目录不存在） |
| **B-04** | **待续批** | 工作包未产出；`channelB/fault/` 目录不存在；F-10/F-11 受限登记未启动 | —（目录不存在） |
| **B-05** | **待续批** | 工作包未产出；`channelB/edge/` 目录不存在；P-N3/P-N4 未产出 | —（目录不存在） |
| **一键/汇总** | **待续批** | `run_all.py`（A-08/B-07）与顶层 `numbers_<run_id>.json` 未产出；`channelA/known_diffs.md`、`channelB/rerun.md`、`channelA/rerun.md` 未产出 | — |

**状态摘要**：A 通道已执行 4 层（L0–L3），4 层均为「红（已归因）」聚合（共 89 红片级归因项在案，0 未归因）；A 未执行 2 层（L4/L5）。B 通道已执行 1 组（B-01 绿 + 1 项待核），未执行 4 组（B-02..B-05）。**任何未执行层/组/案均未写成绿。**

---

## 九、待续批登记（append-only；按产出顺序追加）

1. **A-05（L4）**：offset-11 适配版黄金路径探针 + 3 轮提示/reload 自检 + 红先证 + `channelA/L4/` 证据与数字链。当前 `channelA/L4/` 不存在。
2. **A-06（L5）**：L5-a/b 私有核故障/时序 3 片（+ L5-c 条件片，共享面默认「当前不可判定」登记）+ `channelA/L5/` 证据与数字链。当前 `channelA/L5/` 不存在。
3. **B-02（治理链）**：14 条路径执行 + P-N2 适配层（CDP 9344 / vite 5184 / 实例 DB / EV_ROOT 重定向）+ `channelB/governance/case_results.json`。当前无执行器/目录。
4. **B-03（并发/委派）**：11 条路径 + `channelB/delegation/case_results.json`。当前无执行器/目录。
5. **B-04（故障/破坏）**：16 条路径（F-10/F-11 默认不可判定）+ `channelB/fault/case_results.json`。当前无执行器/目录。
6. **B-05（边缘/组合）**：15 条路径 + P-N3（大文件探针）/P-N4（账本高频探针）+ `channelB/edge/case_results.json`。当前无执行器/目录。
7. **A-07**：`channelA/coverage_audit.md` + `channelA/known_diffs.md`（把 §7.4 素材形式化逐条白名单；当前不存在）——A-08 宣告零劣化的前置。
8. **A-08**：`channelA/run_all.py`（一键入口）+ 顶层 `channelA/numbers_<run_id>.json` 聚合器 + `channelA/rerun.md`；当前均不存在（§二"一键"行 = 待续批）。
9. **B-06 / B-07**：`channelB/selfcheck_audit.md`（全案自检/红先证审计）+ `channelB/rerun.md`（分片复跑汇总 + vs R-00）；当前均不存在。
10. **收口类（非重跑）**：A-04 已执行（3/3 片在案）但未闭合（待 A-07/A-08 消费）；B-01 的 G2 D 环「待核」需后批复核（面板挂载/检出判据）；A-01..A-04 的归因项需 A-07 形式化后，A-08 才可作零劣化终判。
11. **一键入口**：全局 `test_reports/f24/run_all.py`（full/incremental 两档）由 A-08（A 侧）+ B-07（B 侧）联合产出；产出后按 §2.2 追加，本文件不臆造该脚本。

---

## 十、R-01 复算与三段交接

### 10.1 R-01 闭合信号复算（只读；命令级）

```powershell
# ① 当前可用入口存在性（期望 5 个 True）
Test-Path "test_reports/f24/channelA/L0/run_l0.py"
Test-Path "test_reports/f24/channelA/L1/run_l1.py"
Test-Path "test_reports/f24/channelA/L2/run_l2.py"
Test-Path "test_reports/f24/channelA/L3/run_l3.py"
Test-Path "test_reports/f24/channelB/golden/b01_golden.py"

# ② 两档模式在案（期望各 ≥1）
(Select-String -Path "test_reports/f24/runbook.md" -Pattern "## 三、full 模式").Count
(Select-String -Path "test_reports/f24/runbook.md" -Pattern "## 四、incremental 模式").Count

# ③ 护栏命中（期望 >0：deadline/迭代上限/资源阈值/无窗）
(Select-String -Path "test_reports/f24/runbook.md" -Pattern "timeout=300|deadline|MAX_ITER|6144|creationflags=0x08000000|windowsHide").Count

# ④ 三值状态表行数（层/组 12 行；期望 12）
(Select-String -Path "test_reports/f24/runbook.md" -Pattern '^\| \*\*(A-L[0-5]|B-0[0-5])\*\* \|').Count

# ⑤ 待续批层/组目录确不存在（期望全 False）
Test-Path "test_reports/f24/channelA/L4"; Test-Path "test_reports/f24/channelA/L5"
Test-Path "test_reports/f24/channelB/governance"; Test-Path "test_reports/f24/channelB/delegation"
Test-Path "test_reports/f24/channelB/fault"; Test-Path "test_reports/f24/channelB/edge"
```

### 10.2 三段交接（rules-5 §二）

- **(1) 工程过程**：读 A-00（§二/§三/§四/§五）+ B-00（§二/§五/§2.6）+ R-00（README + 主快照 §2.1/§2.2）+ topology §三 R-01 行 / §八 R-01 brief + checklist §2.4 + `AGENTS.md §4.10/§4.13/§4.15/§4.16` → 实探现有证据目录（L0–L3 的 runner/numbers/summary/redproof；B-01 的 `b01_golden.py`/`case_results.json`/summary/redproof）→ 实测环境事实（dev-11 端口事实面、offset 11 在用、avail 6883MB、L4/L5/B-02..B-05 目录不存在）→ 汇总为「当前可用入口台账 + full/incremental 两档 + 分片时限 + 护栏 + 数字链/零劣化判据 + 三值状态表 + 待续批」→ 本文件定稿。
- **(2) 交接状态**：**本工作包产出完成，未越级宣称闭合**——R-01 交付物 = 本文件；待主线程按 §10.1 复算并核验「一键/命令级入口 + 内建护栏 + ≤5min 分片 + 三值状态表」。**A-05/A-06/B-02..B-05/A-07/A-08/B-06/B-07 尚未产出**，按 §九 append-only 追加；本文件不把未执行写成绿。
- **(3) 最终结果**：层/组入口 **12**（A 6 + B 6）；当前可执行层/组 = **A 4（L0–L3）+ B-01**；当前可执行命令调用 **31 轮**（A 26 + B 5）；待续批层/组 = **A 2（L4/L5）+ B 4（B-02..B-05）**；三值摘要 = **A：4 层「红（已归因）」+ 2 层待续批；B：B-01 绿（附 1 项待核）+ 4 组待续批；B-00 文档型前置已产出**；零劣化终判**未作出**（`known_diffs.md`/`numbers_<run_id>.json`/`rerun.md` 未产出，A-08/B-07 待续批）。

---

*文件：`test_reports/f24/runbook.md`｜产出：f24 R-01（2026-10-18）｜状态：已产出，待主线程复算/核验*

---

## 十一、v-next 追加（2026-10-18 15:5x · B1 收尾后可用性更新；append-only，不改 §二/§九 历史断言）

> **性质**：§二/§九 的「L4/L5/B-02..B-05 不存在」为 **2026-10-18 01:00 产出时点**的历史快照；B1 收尾批已产出下列入口与证据，按 append-only 追加。**§二 历史断言不回写**（保留可追溯性）。

| 入口 ID | 层/组 | 入口命令（现行） | 可用性 | 证据目录 | 数字链产物 |
|---|---|---|---|---|---|
| **A-L4** | L4 全栈 E2E 黄金路径 | `python -X utf8 test_reports/f24/channelA/L4/run_l4.py` | **可用**（offset-11 适配版；g1/g2/g3 绿） | `test_reports/f24/channelA/L4/` | `L4/numbers.json` |
| **A-L5** | L5 故障注入（3 片） | `python -X utf8 test_reports/f24/channelA/L5/run_l5.py` | **可用**（L5-a/b 私有核执行；L5-c 共享面=当前不可判定登记） | `test_reports/f24/channelA/L5/` | `L5/numbers.json` |
| **B-02** | 治理链 MDLT | `python test_reports/f24/channelB/governance/b02_governance.py` | **可用**（B02-V01 两轮 4/4 PASS；V02~V14 未执行登记） | `test_reports/f24/channelB/governance/` | `case_results.json` |
| **B-03** | 并发/委派 MDLT | `python test_reports/f24/channelB/delegation/b03_delegation.py` | **可用**（CS-12 两轮绿 + 三方对账） | `test_reports/f24/channelB/delegation/` | `case_results.json` |
| **B-04** | 故障/破坏 MDLT | `python test_reports/f24/channelB/fault/b04_fault.py` | **可用**（F1/F2/F3 绿；F-10/F-11 受限登记） | `test_reports/f24/channelB/fault/` | `case_results.json` |
| **B-05** | 边缘/组合 MDLT | `python test_reports/f24/channelB/edge/b05_edge.py` | **可用**（E1/E3 绿；E2 当前不可判定；未执行清单在案） | `test_reports/f24/channelB/edge/` | `case_results.json` |

**增量复跑建议**：改动涉及治理链 → B-02；涉及委派 → B-03；涉及故障/重连 → A-L5 + B-04；涉及表现层/长文本 → A-L4 + B-05；其余按 §三 full 顺序。**一键 `run_all.py` 仍待 A-08/B-07 产出**（本追加不代造）。
