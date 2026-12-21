# f24 · 改前基线快照（R-00）· 2026-10-17

> **工作包**：L3-R-00（B0 前置批 · [P]×3 之一）｜ **承载判据**：C-f24-4（回归基线 + 可复跑；对照基线零劣化）｜ **检查点**：CP-f24-0（**[V] V-f24-4 回归基线冻结**）
> **探测时间戳**：环境指纹 = 2026-10-17 17:05:50 (+08:00)（UTC 09:05:50）｜ 静态统计 = 2026-10-17 17:08:22 (+08:00)
> **探测方式**：只读（`probe_env.py` / `probe_counts.py`；内建 deadline + 迭代上限 + 资源阈值断言；子进程无窗 `creationflags=0x08000000`）
> **冻结语义**：本快照一经冻结即为 f24 后续复跑（A-08 / B-07）的**对照物**；变更须走追加批留痕（**不覆写**）。
> **边界**：本批**未执行任何测试套件**（轻量基线，`不跑重负载全量套件`）；未启动/停止任何进程；只写 `test_reports/f24/baseline/`。

---

## 一、环境指纹（2026-10-17 实测）

| 项 | 值 |
|---|---|
| 时间戳（本地 / UTC） | 2026-10-17 17:05:50 +08:00 / 2026-10-17 09:05:50 |
| OS | Windows-11-10.0.26200-SP0（Windows 11 build 26200） |
| CPU | AMD64 Family 25（x16 逻辑核） |
| 内存 | total 28357 MB ／ avail **11857 MB**（load 58%；≥ spawn 门 6144MB ✔） |
| 磁盘 C: | free 80.92 GB ／ total 300 GB |
| Python | 3.13.5（`D:\miniconda3\python.exe`） |
| pytest | **9.0.2** |
| node | **v24.18.0**（`C:\Users\jopsa\AppData\Local\Programs\nodejs\node.EXE`） |
| pnpm | **10.27.0** |
| vitest（实际安装版本） | cherry-studio-v1.9 = **3.2.4**；模块8/9/10 = **3.2.7** |
| cherry package.json | `packageManager=pnpm@10.27.0`；vitest `^3.2.4`；vite `^7.3.1`；electron `41.2.1`；@vitest/browser `^3.2.4` |
| 关键端口监听现状 | **全部空闲**：vite 5173-5177 / api 23333-23335 / cdp 9333-9335 / bridge 8770-8771 / kernel 4096-4097 均无监听（**当前无 dev/核/桥实例在跑**） |
| 全部监听端口数 | 22（清单见 `raw_env_20261017.json`；均为系统服务/其他软件，无本项目特征口） |
| git 断点 | repo 存在（`.git`，branch=main），**无 commit（HEAD unborn）→ 版本锚不可用**，基线以文件系统为准 |

> 原始输出：`raw_env_20261017.json` + `env_fingerprint_20261017.txt`（同目录）。
> 环境语义备注：端口空闲 = 本快照的"改前"状态为**纯净环境**（无实例/核/桥占用）；后续复跑若在实例在跑时执行，须先对照本节确认环境差异。

## 二、现状数字链

### 2.1 静态统计（2026-10-17 实测；口径 = 文件系统静态计数，未执行套件）

| area | 文件数 | 近似用例数 | 口径（文件判定） |
|---|---:|---:|---|
| py:modules | **51** | **1194** | `modules/**/test_*.py`（pytest，模块0-6） |
| py:tests | **15** | 103 | `tests/**/test_*.py`（contract 2 + integration 6 + 根级 7） |
| ts:cherry-main | 184 | 1915 | `cherry-studio-v1.9/src/main/**/*.{test,spec}.{ts,tsx}` |
| ts:cherry-renderer | 339 | 4022 | `cherry-studio-v1.9/src/renderer/**`（**renderer-browser project 为其中显式文件清单子集**） |
| ts:cherry-scripts | 4 | 61 | `cherry-studio-v1.9/scripts/**` |
| ts:cherry-aicore | 13 | 361 | `cherry-studio-v1.9/packages/aiCore/**` |
| ts:cherry-shared | 6 | 141 | `cherry-studio-v1.9/packages/shared/**` |
| ts:m8-ide-panel | 50 | 334 | `modules/模块8_IDE协同面/src/**` |
| ts:m9-watcher-host | 32 | 170 | `modules/模块9_IDE监视宿主/src/**` |
| ts:m10-blackbox | 32 | 412 | `modules/模块10_黑盒真相感知/src/**` |
| **TOTAL（py+ts）** | **726** | **8713** | 全部测试文件 / 近似用例（静态） |
| probes:test_reports-py | 2417 | — | 探针资产 py 计数（排除 node_modules/presnap*/userdata*/baselines/*.snap 等快照副本） |
| probes:test_reports-mjs | 34 | — | 探针资产 js/mjs 计数（同口径） |

**旁证与校准（2 条）**：

1. **跨断面精确吻合**：`py:modules = 51 文件 / 1194 用例` 与 [T18.1（2026-10-13）运行实测](file:///d:/eureka_agent/test_reports/s45_t18/20261013/modules_summary.md)「51/51 文件 · **1185 passed + 14 subtests + 9 failed（1194 用例）**」**精确吻合**（1194 = 1185P + 9F）——静态口径经运行口径锚定。
2. **近似度校准**：cherry-main / renderer / m8 / m9 / m10 双口径复算（宽松词法 vs 行首严格）差异 ≤3/4000（<0.1%）——近似计数可靠；与历史运行口径的差异（如 cherry-main 1915 vs T9G 的 1379）为 2026-09-28 以来支线（f20/f21/f22 等）**新增用例所致（量级一致）**，精确运行口径归通道 A 复跑。

> 原始输出：`raw_counts_20261017.json` + `counts_20261017.txt`（同目录）。
> 注意：**静态近似 ≠ 运行收集**（each 展开 / include-exclude 过滤等）；运行时数字优先，静态数字用于文件级存在性与量级锚定。

### 2.2 既有报告数字（引用；历史对照链）

| # | 截面 | 日期 | 关键数字 | 来源 |
|---|---|---|---|---|
| 1 | **T18.1 回归总对账**（最近全量亲跑） | 2026-10-13 | modules **1185P+14st+9F（1194 用例；51/51 文件）**；integration **12P+2F+1S+1 未收口（16 用例全经执行）** | `test_reports/s45_t18/20261013/SUMMARY.md` + `modules_summary.md` |
| 2 | **f13 B0 首基线** | 2026-09-23 | pytest：modules **899P+14st**（128.05s）；contract **114P**；integration 11P+1F（23334 口径）。vitest：scripts 3F/55T；aiCore 13F/380T；shared 5F/122T；m8 6F/59T；m9 32F/205T（202P/1F/2S，6a4 风暴）；m10 18F/270T；renderer-browser 22F/155T；cherry-main 105F/920T（784P/128F/8S，B0 时含环境面） | `.trae/documents/f13-infra-sweep/evidence/B0/02~12_*` |
| 3 | **f13 B2 补测后** | 2026-09-23 | modules **904P**；renderer-browser **169P**（24 文件）；integration **15P** | `evidence/B2/21_B2批次汇总.md` |
| 4 | **f13 T9B/T9G cherry 侧数字链** | 2026-09-27/28 | main 1340→1357P/0f（B.6）→**1362P/9F（1379，9F 全归因）**；renderer **3387P/6f（3419）**；renderer-browser 188P（27 文件）；shared 141P；py 模块0 九套件分件 70/55/17/54/5/24/16/17/7 | `evidence/T9B/a5_regression_ledger.md` + `evidence/T9G/g3_closeout.md` |
| 5 | **f23 AC 静态资产**（规则/技能迁移，未跑全量套件） | 2026-10-16 | rules 双本 9 对（DIFF 4 / SAME 5）；skills 29 目录（18 AC 对象绿 17 红 1） | `test_reports/f23/B0_verification_20261016.md` + `B1_verification.md` |

> 备注：T18.1 自设对账基线 = 2026-09-02 B7/T11「874P+14st+0F」；本站快照**不重算历史，只引用**（引用数字的复算入口见各来源文件）。

### 2.3 对照使用说明（供 A-08 / B-07 / R-05）

- f24 的「零劣化」对照物 = **本快照（§2.1 现状 + §2.2 历史链）**；通道 A/B 复跑须产出与本快照逐项对齐的数字链。
- 已知差异的解读口径：静态/运行数字差异与 09-28 以来新增用例、未同步测试资产（T18.1 已归因的 9F）等既有登记一致；复跑发现**新**差异（未被 T18.1/f13 登记的）即劣化信号。

## 三、复算命令（每条数字的复算方式）

```powershell
# ① 环境指纹（全项，一键）
python test_reports\f24\baseline\probe_env.py          # -> raw_env_<日期>.json + env_fingerprint_<日期>.txt

# ② 静态统计（全项，一键）
python test_reports\f24\baseline\probe_counts.py       # -> raw_counts_<日期>.json + counts_<日期>.txt

# ③ 单点复算示例（抽查用；均只读）
# 内存/CPU/OS:  python -c "import ctypes;..."（见 probe_env.py mem_status()）
# node 版本:    python -c "import subprocess;print(subprocess.run(['node','--version'],capture_output=True,text=True,creationflags=0x08000000).stdout.strip())"
# pytest 版本:  python -c "import importlib.metadata as im;print(im.version('pytest'))"
# 关键端口:     netstat -ano -p TCP | Select-String "LISTENING" | Select-String ":5173 |:23333 |:9333 |:8770 |:4096 "
# modules 文件数: (Get-ChildItem -Path modules -Recurse -Filter "test_*.py" | Where-Object { $_.FullName -notmatch "node_modules|__pycache__|\.snap" }).Count   # 期望 51
# tests 文件数:   (Get-ChildItem -Path tests -Recurse -Filter "test_*.py" | Where-Object { $_.FullName -notmatch "node_modules|__pycache__" }).Count             # 期望 15

# ④ 历史数字（§2.2）：按来源文件路径直接打开对应统计行（各来源文件含原文与复算方式）
```

> 运行纪律：以上 ①② 单次运行 <5s（本次实测 env 0.9s / counts 1.8s）；脚本内建 deadline（90s/150s）+ 迭代上限（子进程 14 / 目录 60000）+ 资源阈值断言（avail ≥2048MB 硬门）。

## 四、字段清单自检（R-00 闭合信号对齐 · checklist §2.4）

- [x] **数字链**：§2.1 现状静态统计（726 文件 / 8713 近似用例）+ §2.2 既有报告数字引用（5 截面）
- [x] **环境指纹**：§一 全项（OS/内存/node/pnpm/vitest/端口/git）
- [x] **复算命令**：§三（全项一键 + 单点抽查，均已实测）
- [x] **探测时间戳**：头部 + §一（2026-10-17 17:05:50 / 17:08:22 +08:00）
- [x] 器械自检：观测动作发生性——netstat rc=0 且解析 22 端口（观测发生）；数据目录计数 9836>0（遍历发生）；子进程版本串非空（调用发生）
- [x] **红先证两跑制**（`verify_r00.py`）：GREEN = 全部断言通过（文件 8 项 / 字段 14 项 / 器械自检）✔；RED = 3/3 反事实断言如期 `AssertionError`（判据非恒真）✔ —— 复算：`python test_reports/f24/baseline/verify_r00.py green|red`
- [x] 预算：env elapsed 0.88s / subproc 7/14；counts elapsed 1.75s / dirs 9836/60000；**无 abort、无窗**
- [x] 边界合规：只读 + 只写本目录；未触碰被测物 / 配置文件 / public//.trae/rules/AGENTS.md/modules/opencode

## 五、三段交接

- (1) **工程过程**：读 f24 四锚（spec §五产出4 / §六.2 / §七红线；tasks L3-R-00 行；checklist §2.4）→ 读 f13 B0 基线材料（evidence/B0/01~13）与 T18.1 汇总（s45_t18/20261013）→ 写 `probe_env.py`（环境指纹）+ `probe_counts.py`（静态统计）→ 各跑 1 次落盘（修正 git 无 commit 与快照副本混入统计两处）→ 交叉校准（T18.1 精确吻合 + 双口径 <0.1%）→ 本快照定稿。
- (2) **交接状态**：**已产出待冻结**——R-00 交付物齐备（本快照 + 2 脚本 + 4 原始输出 + README）；待 CP-f24-0 由主线程执行 **[V] V-f24-4 回归基线冻结**（人类知悉后冻结）。
- (3) **最终结果**：环境指纹 + 现状数字链 + 复算命令 + 时间戳 四要素齐备；`py:modules 51/1194` 与 T18.1 运行口径精确吻合（跨断面锚定成立）；本文件即改前对照物（冻结后只追加不覆写）。

---

*文件：`test_reports/f24/baseline/baseline_snapshot_20261017.md`｜产出：f24 R-00（2026-10-17）*
