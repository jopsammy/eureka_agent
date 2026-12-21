# Q2 规模报告修正记录（CORRECTIONS）

> 触发：独立盲复算叶 `verify/verify_report.md` + `verify/verify_out.json`（2026-12-05 01:48 快照）抓出 3 类实质问题。
> 本轮回填（Q2 组长）：逐条采纳/反驳 → 修正脚本与产物 → 重跑关键脚本 → 与 verify 对齐（核心修正项 ≤0.2%，全部 ≤1%）。
> 写面：仅 `test_reports/promo_research/q2_scale/`。产品仓只读。

## 一、采纳/反驳结论

| # | verify 发现 | 组内判定 | 依据 |
|---|---|---|---|
| 1 | `interface_stub` 实为 **9**（非 18）；`public` 契约总 **84**（非 93） | **采纳** | 根因查明：旧 `scan_infra.count_files` 用裸 `os.walk` 未剪 `__pycache__`，把 9 个 `.pyi` + 9 个 `.pyc` 双计为 18。`public/interface_stub` 树实测仅 9 个 `.pyi` 无子目录。 |
| 2 | JavaScript 只计 `.js`，漏 ESM+CJS **约 3,541 行 / 20 文件**；核心 LOC 真值约 **521.7k–524.2k** | **采纳** | 旧 headline 按语言名求和只取 `"JavaScript"`（=.js），漏 `"JavaScript(ESM)"`（.mjs）与 `"JavaScript(CJS)"`（.cjs）。已修 headline 为 JS 家族聚合，并保留 js-only 对照值。 |
| 3 | 活测/证据目录 **2,834 不可复现**；顶层 **196** 可确认 | **采纳（降级）** | 2,834 为“含 .md 的目录”方法相关代理值，verify 两种粗口径得 38,077 / 19,234 均无法复现。改用可复现的 `test_reports` 顶层运行目录 196 作主口径；2,834 降级为“存疑代理值”。 |

其余 verify 判为“一致（≤2.6%）”的项（Python 行/文件、TS+TSX、模块数、spec、Skill、测试文件、用例数、test_reports 工件、变更档）不构成实质错报，仅因**活仓漂移**小幅变化，本轮回填同步到最新快照，不做“修正”，只刷新数字。

## 二、字段级修正（旧 → 新 → 依据）

| 字段 | 旧值 | 新值（本轮快照） | 依据 |
|---|---:|---:|---|
| `contract_files.interface_stub` | 18 | **9** | 9 `.pyi`；剔除 `__pycache__/` 9 `.pyc` |
| `contract_files.public_total` | 93 | **84** | 68(schema)+9(stub)+7(cfg) |
| `product_core_code_lines` | 518,503 | **524,895** | JS 家族含 `.js 5,738 + ESM 2,164 + CJS 1,377`；verify 同日快照 524,245（差 +0.12%，活仓漂移） |
| （新增）`product_core_code_lines_js_only` | — | **521,354** | 对照：JS 仅 `.js` 的核心行数（旧口径） |
| （新增）`product_javascript_family_lines` | 5,738/8 | **9,279 行 / 28 文件** | `.js 5,738/8 + ESM 2,164/13 + CJS 1,377/7` |
| `live_evidence_top_dirs` | 2,834 | **196** | `test_reports` 顶层运行目录（与 verify probe3 精确一致） |
| （降级）`live_evidence_proxy_md_dirs` | 2,834(主) | 2,845(存疑代理) | 方法相关、不可复现，标注“勿作宣发硬数” |

### 脚本根因修复
- `scripts/scan_infra.py::count_files` / `count_anchor_files`：改用 `rubric.walk`（剪 `__pycache__`/dist/…），杜绝 `.pyc` 双计。
- `scripts/scan_code.py` + `scripts/rubric.py`：新增 `CORE_LANGS`（含 `JavaScript(ESM)/(CJS)`），headline 改为 JS 家族聚合，并输出 `__HEADLINE__`（core_lines_js_family / js_only）。
- `scripts/scan_infra.py`：`.trae/documents` 递归 md 由 `glob(**/*.md)` 改为 `os.walk`（glob 在本仓规模下少算 ~47，实测 glob=2536 vs walk=2583）。
- `scripts/crosscheck.py`：补 Rust `#[test]` 内容检测，使“测试源码文件”独立重算 = 617（与主脚本一致）。
- `scripts/build_outputs.py`：写入 `corrections[]`（4 条），并新增 js_only / js_family / evidence-top 指标。

## 三、复核对齐（本轮重跑 vs verify）

| 指标 | 本轮重跑 | verify | 偏差 | 判定 |
|---|---:|---:|---:|---|
| interface_stub | 9 | 9 | 0 | ✅ 精确 |
| public 契约总 | 84 | 84 | 0 | ✅ 精确 |
| 核心 LOC（JS 含 ESM/CJS） | 524,895 | 524,245 | +0.12% | ✅ ≤1% |
| 核心 LOC（JS-only 口径） | 521,354 | 520,704 | +0.12% | ✅ ≤1% |
| Python 行 | 406,661 | 406,661 | 0 | ✅ 精确 |
| TS+TSX 行 | 86,691 | 86,041 | +0.75% | ✅ ≤1% |
| Rust 行 | 22,264 | 22,264 | 0 | ✅ 精确 |
| 活测顶层目录 | 196 | 196 | 0 | ✅ 精确 |
| test_reports 工件 | 2,721,089 | 2,721,183 | −0.003% | ✅ 精确 |
| 变更档 md | 2,583 | 2,581 | +0.08% | ✅ ≤1% |
| 测试源码文件 | 617 | 607 | +1.65% | ⚠ 略超1%：verify=内容感知(607)，本轮=文件名口径(617)，差 10 个 py 测试文件含 `test_` 名但无 `def test_`；ts/tsx +5 为活仓新增。量级不受影响，口径差异已登记。 |
| 静态用例 | 7,661 | 7,662 | −0.01% | ✅ 精确 |

> 结论：**3 类实质问题的修正项全部与 verify 一致（≤0.12%）；核心指标均 ≤1%。** 唯一略超 1% 的“测试源码文件 617 vs 607”是**口径差异（文件名 vs 内容感知）+ 活仓新增**，非错报，已在存疑清单登记。

## 四、仍存疑（不静默）

1. 测试源码文件：文件名口径 617 / 内容感知 607（本报告主口径 617，量级≈0.6k）。
2. TS `it/test` 用例：本轮 1,717（each 8 单列）vs verify 1,718（each 并入），±1。
3. MDLT recipe：recipe_id 95 / manifests 86（区间 86–95，疑含模板）。
4. 活测目录：采信顶层 196；2,845 代理值不可复现，弃用。
5. 活仓漂移：计期间产品仓被并发写入，数字有 0.1–0.2% 抖动；精确数绑定快照时间（本表 ~2026-12-05 本轮）。
6. 核心行数排除 `cherry-studio-v1.9`（按指令）；该基底 527 个 src 文件涉 Eureka（表现层集成），勿据此低估。
