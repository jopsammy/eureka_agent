# Eureka Agent 工程规模调研（Q2 · 规模线）

> **统计截止日**：2026-12-05 ｜ **版本**：v2（本轮回填定稿，已采纳独立盲复算叶 3 项修正）｜ **统计者**：Q2 规模线 group lead
> **修订**：核心行数补计 ESM/CJS、契约 93→84、活测目录改用顶层 196。逐项旧→新见 [CORRECTIONS.md](CORRECTIONS.md)。
> **可复跑**：全部数字由 `scripts/` 生成，任何人可复跑（见 §五）。产物：`REPORT.md` · `scale.json` · `data_*.json` · `scripts/*.py` · `CORRECTIONS.md` · `verify/`。

---

## 〇、口径总则

| 桶 | 路径 | 计入“产品规模”？ | 说明 |
|---|---|---|---|
| **产品自建代码** | `modules/` · `tests/` · `public/` · `tools/` | ✅ 计入 | 代码规模主口径 |
| **开发侧治理/基建** | `.opencode/` · `.eureka/` · `.trae/` | ⚙️ 单列 | rules/skills/agents/specs/docs |
| **证据/活测工件** | `test_reports/` · `evidence/` · `mdlt/` · `phaseC/` | 🧪 单列 | 含大量截图/userdata/frame |
| **Vendor/参考基底** | `opencode/` · `cherry-studio-v1.9/` · `vscode/` | ❌ 排除 | 非自建，只给文件数参考 |
| **历史/预思考样本** | `工程预思考/` · `理论基础/` 等根级中文目录 | ❌ 排除 | 资料，不属产品测试套件 |

**剪枝（任意深度剔除）**：`node_modules` · `dist` · `out` · `build` · `target` · `.venv` · `venv` · `__pycache__` · `site-packages` · `.pytest_cache` · `.next` · `.cache` · `coverage` · `.git`
> 行数 = **物理行**，两套独立 Python 实现互验；PowerShell `Get-Content`（PS5.1 对 UTF-8/CJK 读取不可靠）已弃用。
> ⚠️ 本轮回填修正的一个典型坑：`public/interface_stub` 的 `__pycache__/` 含 9 个 `.pyc`，裸 `os.walk` 曾把它与 9 个 `.pyi` 双计为 18 —— 现已在 `count_files` 剪除。

---

## 一、宣发一页数字表（修正后，可直接引用）

| # | 指标 | 数值 | 置信 |
|---|---|---|---:|
| 1 | **产品自建核心源码** | **524,895 行 / 1,458 文件** | 已证实 |
| 2 | 其中 Python | 406,661 行 / 1,023 文件 | 已证实 |
| 3 | 其中 TypeScript+TSX | 86,691 行 / 367 文件 | 已证实 |
| 4 | 其中 Rust | 22,264 行 / 40 文件 | 单方法 |
| 5 | 其中 JavaScript 家族 | 9,279 行 / 28 文件（.js 5,738/8 · ESM 2,164/13 · CJS 1,377/7） | 已证实 |
| 6 | 产品全部代码（含 CSS 等） | 529,425 行 / 1,467 文件 | 已证实 |
| 7 | **模块数** | **19** | 已证实 |
| 8 | 任务 spec 目录 | 82（trae 71 + eureka 11；四锚齐全 50） | 已证实 |
| 9 | 四锚文件 | 279 | 已证实 |
| 10 | **契约文件** | **84**（schema 68 / interface_stub **9** / config 7） | 已证实 |
| 11 | 变更档（.md 递归） | 2,583 | 已证实 |
| 12 | 锚点文件 | 219（.anchors 134 + .eureka 85） | 已证实 |
| 13 | 规则 / Skill | 21 / 65（opencode 43 + eureka 22） | 规则单方法·Skill 已证实 |
| 14 | 治理 agent | 3 族（Geass/Homura/GN-004） | 已证实 |
| 15 | Harness 唯一入口 | 172 文件 / 46 py | 已证实 |
| 16 | MDLT recipe | 86–95（manifests 86 / recipe_id 95） | 存疑 |
| 17 | **测试源码文件** | **617**（py 392 / ts 126 / tsx 66 / mjs 7 / rs 26） | 已证实* |
| 18 | **静态测试用例** | **7,661** | 已证实 |
| 19 | 可执行用例量级 | **约 7.6k–8.0k**（下/估/上 = 7,647 / 7,820 / 7,984） | 估算 |
| 20 | 测试工程/project | 3（vitest main / renderer(jsdom) / renderer-browser）+ pytest | 已证实 |
| 21 | 活测/证据运行目录 | **196**（test_reports 顶层运行目录） | 已证实 |
| 22 | test_reports 工件总量 | ~2,721,000 文件（截图/userdata/frame 为主，非用例） | 已证实 |
| 23 | （参考）Cherry 基底涉 Eureka src 文件 | 527（src 总 3,469；**不计入**产品行数） | 单方法 |

> `*` 测试源码文件 617 为“文件名口径”；verify 内容感知口径为 607（差 10 个 py 文件含 `test_` 名但无 `def test_`）——量级≈0.6k，见存疑#1。
> **一句话量级**：**约 52.5 万行自建核心代码、19 模块、65 Skill、84 契约、7.6k+ 用例**，跨 Python/TS/TSX/Rust 多态栈；另有约 2,600 份变更档与 196 个活测运行目录。
> **LOC 口径提示**：524,895 = JS 家族（.js+.mjs+.cjs）；若只计 `.js` 则 **521,354**（旧口径）。宣发建议用 **≈52.5 万行**并注明“含 ESM/CJS”。

---

## 二、代码规模（按语言 + 模块）

### 2.1 按语言（产品自建）

| 语言 | 文件 | 总行 | 非空行 | 备注 |
|---|---:|---:|---:|---|
| Python | 1,023 | 406,661 | 351,680 | U0 核适配、Prokaryon 核、治理三族、探针 |
| TypeScript | 252 | 47,688 | 43,337 | 主进程/服务/桥 |
| TSX | 115 | 39,003 | 35,782 | 渲染层/IDE 面板/集群树 |
| Rust | 40 | 22,264 | 20,633 | 模块16 TUI（排除 target/） |
| JavaScript `.js` | 8 | 5,738 | 5,318 | ESM/CJS 之外 |
| JavaScript(ESM) `.mjs` | 13 | 2,164 | 1,956 | ← 本轮补计 |
| JavaScript(CJS) `.cjs` | 7 | 1,377 | 1,292 | ← 本轮补计 |
| CSS | 2 | 670 | 602 | — |
| **核心合计** | **1,458** | **524,895** | — | PY+TS+TSX+JS家族+RS |
| 数据/配置 | 555 | 122,701 | — | schema/fixture/config |
| 文档（product 内） | 102 | 10,120 | — | — |

### 2.2 按模块（代码行，剪枝后，modules 桶合计 520,765）

| 模块 | 文件 | 行 | 模块 | 文件 | 行 |
|---|---:|---:|---|---:|---:|
| 模块14_崔判官系统 | 330 | 127,538 | 模块9_IDE监视宿主 | 73 | 11,481 |
| 模块0_核适配层 | 215 | 124,580 | 模块15_音景资产 | 107 | 10,136 |
| 模块i_EurekaProkaryon | 192 | 84,640 | 模块2_状态投影引擎 | 16 | 8,347 |
| 模块12_集群树可视化 | 125 | 33,552 | 模块1_治理事件日志 | 7 | 2,999 |
| 模块13_Homura锚点契约 | 94 | 29,539 | 模块5_独立评测调度 | 5 | 2,272 |
| 模块8_IDE协同面 | 92 | 23,126 | 模块6_人机信号网关 | 3 | 2,097 |
| 模块16_TUI终端面 | 39 | 22,069 | 模块4_契约与校验器 | 3 | 1,704 |
| 模块3_控制面闸门 | 57 | 21,284 | 模块7_档位配置器 | 3 | 837 |
| 模块10_黑盒真相感知 | 69 | 14,350 | 模块11_品牌资产 | 1 | 214 |
| — | — | — | 模块5p_Subagent治理域 | 0 | 0（纯配置/契约） |

> modules 桶 520,765 + tests/public/tools 8,660 = 产品全部代码 529,425。

### 2.3 Vendor 参考（排除，仅文件数）

| 基底 | 文件数 | 说明 |
|---|---:|---|
| `opencode/` | 6,373 | legacy 核参考 |
| `cherry-studio-v1.9/` | 14,017 | 表现层基底（src 3,469，527 涉 Eureka） |
| `vscode/` | 16,721 | 版本对齐参考 |

---

## 三、工程基建数量

| 基建项 | 数字 | 口径 | 证据 |
|---|---:|---|---|
| 模块 | 19 | `modules/*` 真实目录（排除 `.pytest_cache`） | `data_infra.json:modules` |
| 任务 spec | 82（trae 71 + eureka 11） | 子目录含四锚文件；四锚齐 50 | `data_infra.json:task_specs` |
| 四锚文件 | 279 | spec/topology/tasks/checklist 存在性 | 同上 |
| 变更档 | **2,583** md（递归 .trae） | 另总文件 4,918（含附件/json/png） | `.trae/documents/` |
| 锚点文件 | 219 | `.anchors` 134 + `.eureka/.anchors` 85 | `data_infra.json:anchors` |
| 契约 | **84** | schema 68 / interface_stub **9** / config 7 | `public/` |
| 规则 | 21 | opencode 11 + eureka 10（.md） | `.opencode/rules`, `.eureka/rules` |
| Skill | 65 | 含 SKILL.md：opencode 43 + eureka 22 | `.opencode/skills`, `.eureka/skills` |
| 治理 agent | 3 族 | Geass/Homura/GN-004 | 两侧 `agents/` 目录 |
| Harness | 172 文件 / 46 py | `test_reports/_harness` | `data_infra.json:harness` |
| MDLT recipe | 86 manifests / 95 recipe_id | `recipes.yaml` + `manifests/*.md` | `mdlt-machinery/references` |

---

## 四、测试模块与测试量级

### 4.1 测试源码文件（617，按模块）

| 模块/根 | 文件 | 用例 | 模块 | 文件 | 用例 |
|---|---:|---:|---|---:|---:|
| 模块0_核适配层 | 139 | 2,123 | 模块16_TUI终端面 | 26 | 461 |
| 模块i_EurekaProkaryon | 95 | 1,002 | 模块13_Homura契约 | 12 | 147 |
| 模块14_崔判官系统 | 74 | 941 | 模块2_状态投影引擎 | 8 | 227 |
| 模块12_集群树可视化 | 61 | 564 | 模块1_治理事件日志 | 4 | 46 |
| 模块8_IDE协同面 | 57 | 388 | 模块5_独立评测调度 | 4 | 105 |
| 模块10_黑盒真相感知 | 37 | 439 | 模块4_契约与校验器 | 1 | 38 |
| tests/（根） | 33 | 275 | 模块6_人机信号网关 | 1 | 62 |
| 模块3_控制面闸门 | 32 | 634 | 模块7_档位配置器 | 1 | 35 |
| 模块9_IDE监视宿主 | 32 | 174 | **合计** | **617** | **7,661** |

- 语言：Python 392 · TS 126 · TSX 66 · mjs 7 · Rust 26。
- **测试工程**：vitest 3（`main` / `renderer`(jsdom 纯逻辑) / `renderer-browser`(真实 Chromium)）+ pytest（1 root 配置 + conftest 发现）。
- **活测/证据**：`test_reports` 顶层运行目录 **196**（可复现）；工件总量 ~2,721,000 文件，绝大多数为截图/userdata/frame，**不是用例**。

### 4.2 测试量级三档（有依据）

| 档 | 数值 | 依据 |
|---|---:|---|
| **下限** | **7,647** | 静态定义 7,656 − skip/xfail 9；每定义≥1 次 |
| **估计值** | **7,820** | 静态定义 + 2×参数化标记（82）：假设每标记≈3 组合 |
| **上限** | **7,984** | 静态定义 + 4×参数化标记：假设每标记≈5 组合 |

> 依据：pytest `@parametrize` 76 + vitest `.each` 6 = 82 参数化标记；skip/xfail 仅 9。参数化密度低 ⇒ **可执行用例约 7.6k–8.0k（≈7.8k）**，结论稳固。
> **另一维度**：活测运行证据 = `test_reports` **顶层 196** 个运行目录（旧“2,845 含 .md 目录”代理值不可复现，已弃用）。

---

## 五、复算方法（任何人可复跑）

```powershell
$env:PYTHONIOENCODING="utf-8"
cd D:\eureka_agent\test_reports\promo_research\q2_scale\scripts

python scan_code.py        # -> ../data_code.json   （代码规模 + 模块分解 + vendor 参考）
python scan_infra.py       # -> ../data_infra.json  （基建计数，已剪 __pycache__）
python scan_tests.py       # -> ../data_tests.json  （测试文件/用例/工程/证据目录）
python estimate_volume.py  # -> ../data_volume.json （三档量级）
python crosscheck.py       # -> ../data_crosscheck.json（独立实现交叉核对）
python build_outputs.py    # -> ../scale.json        （汇总 33 项结构化指标 + corrections[]）
```

独立盲复算叶的脚本与报告在 `verify/`（`verify.py` / `probe2.py` / `probe3.py` / `verify_report.md` / `verify_out.json`）。

### 5.1 交叉核对（本轮回填后）

| 指标 | 独立重算 | 记录值 | 结论 |
|---|---:|---:|---|
| Python 文件 / 行 | 1,023 / 406,661 | 同 | ✅ PASS |
| TS+TSX 文件 | 367 | 367 | ✅ PASS |
| 测试源码文件 | 617 | 617 | ✅ PASS（含 Rust 内容检测） |
| 模块数 | 19 | 19 | ✅ PASS |
| TS+TSX 行 | 86,788 | 86,691 | ≈ 差 97（0.1%，行尾/计数口径） |
| PY `def test_` | 5,484 | 5,483 | ≈ 差 1 |

### 5.2 与独立盲复算叶对齐（关键项）

| 指标 | 本轮回填 | verify | 偏差 |
|---|---:|---:|---:|
| interface_stub / public 总 | 9 / 84 | 9 / 84 | 0（精确） |
| 核心 LOC（JS 含 ESM/CJS） | 524,895 | 524,245 | +0.12% |
| 核心 LOC（JS-only） | 521,354 | 520,704 | +0.12% |
| Python 行 | 406,661 | 406,661 | 0（精确） |
| 活测顶层目录 | 196 | 196 | 0（精确） |
| 静态用例 | 7,661 | 7,662 | −0.01% |
| 变更档 md | 2,583 | 2,581 | +0.08% |

> **3 项实质修正全部与 verify 一致（≤0.12%）；核心指标 ≤1%。**

---

## 六、存疑清单（显式，不静默）

1. **测试源码文件口径**：文件名口径 617 / verify 内容感知 607（差 10 个 py 文件含 `test_` 名但无 `def test_`；ts/tsx +5 为活仓新增）。量级≈0.6k 不受影响。
2. **TS `it/test` 用例**：本轮 1,717（`.each` 8 单列）vs verify 1,718（`.each` 并入），±1。
3. **MDLT recipe**：`recipe_id=95` vs `manifests/*.md=86`，区间 **86–95**（疑含模板/别名）。
4. **活测/证据目录**：采信顶层 **196**（已证实）；旧 2,845“含 .md 目录”代理值不可复现，已弃用（曾误报 2,834）。
5. **活仓漂移**：计期间产品仓被并发写入（19 文件 mtime 变更），计数有 0.1–0.2% 抖动；精确数绑定快照时间（本表 = 2026-12-05 本轮）。
6. **Cherry 基底排除**：按指令 `cherry-studio-v1.9` 不计入产品核心行数；其 3,469 src 文件中 **527 涉 Eureka**（表现层集成），勿据此低估集成量。
7. **变更档总文件 vs md**：`.trae/documents` 总文件 4,918，其中 md 仅 **2,583**；宣发“变更档数”须用 2,583。
8. **模块5p 代码行=0**：纯配置/契约载体，已核实为真实结构。

---

## 七、结论

- **代码规模**：**约 52.5 万行**自建核心代码（PY 40.7万 + TS/TSX 8.7万 + RS 2.2万 + JS 家族 0.9万），跨 Python / TypeScript / TSX / Rust 多态栈。若只计 `.js` 则 52.1 万（差值为 ESM/CJS 0.35 万）。
- **工程规模**：**19 模块**、**82 任务 spec**（50 四锚齐全）、**84 契约**、**65 Skill**、**21 规则**、**219 锚点**、**2,583 变更档**、**3 族治理 agent**。
- **测试规模**：**617 测试源码文件**、**约 7.8k 可执行用例（7.6k–8.0k）**、**3 vitest 工程 + pytest**、**196 活测运行目录**、**~272 万测试工件**。
- 数字可经 `scripts/` 复跑；本轮回填的 3 项实质修正已与独立盲复算叶对齐（≤0.12%）。

> 产物：`test_reports/promo_research/q2_scale/{REPORT.md, CORRECTIONS.md, scale.json, data_*.json, scripts/*.py, verify/}`
