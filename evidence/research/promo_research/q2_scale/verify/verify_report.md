# Q2 规模指标独立盲复算报告

> 复算者：独立叶（盲复算）。流程：**先自写脚本、跑出自己的数字，之后才打开 `scale.json` / `REPORT.md` 比对**。
> 脚本与原始输出均在本目录（`test_reports/promo_research/q2_scale/verify/`）。
> 判定值：一致 / 偏差（>5%）/ 存疑（口径不可复现或方法相关）。

## 0. 复算元信息

| 项 | 内容 |
|---|---|
| 复算时间 | 2026-12-05 01:48（快照时刻） |
| 产品根 | `D:\eureka_agent` |
| 主脚本 | `verify.py` → `verify_out.json`（主复算，含 `scale_rubric` 段） |
| 辅助脚本 | `probe2.py`（内容感知测试 + Rust `#[test]` + interface_stub 树）、`probe3.py`（test_reports 总量/`.md`目录/顶层目录）、`probe_stability.py`（活仓漂移） |
| **活仓漂移（重要）** | 复算期间产品仓**正被并行进程写入**：近 30 分钟 `modules/模块0_核适配层`、`模块8_IDE协同面`、`模块i_EurekaProkaryon` 等 **19 个源文件 mtime 变更**（含新增 `test_*.py` / `*.test.tsx`）。同一脚本连续两次跑，`modules/` 源码文件数 1418→1421、LOC 514,959→515,583。**故本报告数字为 01:48 快照，与 scale.json（同为 2026-12-05）存在 0.1%–0.2% 的自然漂移。** |
| 复算口径 | 采用 `scale.json` 的 rubric：product = `modules`+`tests`+`public`+`tools`；排除 vendor（opencode / cherry-studio* / vscode）、node_modules、dist/out/build/target、test_reports、历史目录 |

## 1. 方法说明（独立性与口径）

- **LOC 双实现**：① 文本 `splitlines()` 行数；② 二进制读入后数 `\n` 字节（末行无换行 +1）。两法在全部 4 个 scope（strict_modules / core / product / broad）**差 0**。
- **用例双实现**：① 全文 `re.findall`；② 逐行扫描。两法**差 0**，但二者共用同一正则，故该一致主要验证**遍历实现**，不验证模式选择（模式敏感性单列：JS `it/test` 计 1,718，若用更窄的 `.js`-only 或不同后缀边界有 ±2% 波动）。
- **Rust 用例须内容检测**：Rust `#[test]` 内联在 `src` 文件里，文件名不一定含 `test`。按文件名会得 **0**，按内容检测得 **26 个 `.rs` 文件 / 461 个 `#[test]`**——与 scale.json `rs_test=461` **精确吻合**。这证明必须用内容检测，否则严重漏计。

## 2. 逐项比对表（我的复算 vs scale.json）

> 复算命令统一在 §分项后给出；主命令：`cd test_reports/promo_research/q2_scale/verify && python verify.py`

### 指标 1 · 产品自建核心源码

| 子项 | 我的复算 | scale.json | 差异 | 差异% | 判定 |
|---|---:|---:|---:|---:|---|
| 核心源码行数（JS 含 ESM/CJS） | **524,245** | 518,503 | +5,742 | +1.11% | 一致 |
| 核心源码行数（JS 仅 `.js`，即 scale 的加总口径） | **520,704** | 518,503 | +2,201 | +0.42% | 一致 |
| Python 行 | 406,661 | 405,790 | +871 | +0.21% | 一致 |
| Python 文件 | 1,023 | 1,022 | +1 | +0.10% | 一致 |
| TS+TSX 行 | 86,041 | 84,711 | +1,330 | +1.57% | 一致 |
| TS+TSX 文件 | 366 | 358 | +8 | +2.23% | 一致 |
| Rust 行 | 22,264 | 22,264 | 0 | 0% | 一致（精确） |
| JS 行（`.js`+`.mjs`+`.cjs`） | 9,279 = 5,738+2,164+1,377 | 5,738（指标值仅 `.js`；ESM 2,164、CJS 1,377 于 module_breakdown 单列） | 0（全家桶） | 0% | 一致（**但 scale 的 summed 指标漏计 ESM/CJS**） |
| 全代码文件（含 css/html/svelte） | 1,466 | 1,457 | +9 | +0.62% | 一致 |
| 全代码行（含 css/html/svelte） | 528,775 | 526,574 | +2,201 | +0.42% | 一致 |

**说明**：`product_core_code_lines=518,503` = Python 405,790 + TS/TSX 84,711 + Rust 22,264 + JavaScript 5,738。其中 `JavaScript` **只取了 `.js`**，把 `.mjs`(ESM) 2,164 与 `.cjs`(CJS) 1,377 共 **3,541 行 JavaScript 漏掉**。若按定义「JavaScript」本应含 ESM/CJS，则核心行数应约 522,044（scale 自身分桶相加）～524,245（本复算）。这是**加总口径遗漏**，非源数据错。

复算命令：`python verify.py`（看 `scale_rubric.by_language_loc` / `core_code_loc`）。

### 指标 2 · 模块数

| 我的复算 | scale.json | 差异 | 判定 |
|---|---:|---:|---|
| **19** | 19 | 0 | 一致（精确；已排除 `.pytest_cache`） |

### 指标 3 · 任务 spec 目录数

| 我的复算 | scale.json | 差异 | 判定 |
|---|---:|---:|---|
| **82**（`.trae/specs` 71 + `.eureka/specs` 11） | 82（trae 71 / eureka 11） | 0 | 一致（精确） |

备查：`.eureka/specs` 含 `_template` 目录；剔除模板为 81，但 scale 口径计 82。

### 指标 4 · 变更档 md 数（`.trae/documents` 递归）

| 我的复算 | scale.json | 差异 | 差异% | 判定 |
|---|---:|---:|---:|---|
| **2,581** | 2,578 | +3 | +0.12% | 一致（活仓新增 1–3 个 md 导致） |

### 指标 5 · 契约文件数

| 子项 | 我的复算 | scale.json | 差异 | 差异% | 判定 |
|---|---:|---:|---:|---:|---|
| `public/schema` | 68（57 json + 10 md + 1 py） | 68 | 0 | 0% | 一致 |
| `public/config_template` | 7（7 json） | 7 | 0 | 0% | 一致 |
| `public/interface_stub` | **9（9 `.pyi`，无子目录）** | **18** | −9 | **−50%** | **偏差 >5% / 存疑** |
| public 总文件 | **84**（68+9+7） | 93 | −9 | −9.7% | **偏差 >5%（连带）** |

**根因核查**：`probe2.py` 完整打印 `interface_stub` 树 = 9 个 `.pyi`（U0…U7、U5p），**无子目录、无第二份**；`.eureka/interface_stub` 仅 1 个占位文件。故 **18 系双重计数/重复 walk**，实际应为 **9**，public 总应为 **84**。（schema 68、config 7 与 scale 一致，进一步定位差异只在 interface_stub。）

复算命令：`python probe2.py`（首段打印 interface_stub 树）+ `python verify.py`（`metric5_contracts`）。

### 指标 6 · Skill 数（含 `SKILL.md` 的目录）

| 我的复算 | scale.json | 差异 | 判定 |
|---|---:|---:|---|
| **`.opencode` 43 / `.eureka` 22**（合计 65，去重名 57） | `43/22` | 0 | 一致（精确） |

### 指标 7 · 测试源码文件数（产品根内）

| 我的复算（scope 对齐 modules+tests+public+tools，内容感知） | scale.json | 差异 | 差异% | 判定 |
|---|---:|---:|---:|---|
| **607** | 612 | −5 | −0.82% | 一致 |
| · `.py` 382 | 392 | −10 | −2.6% | 一致 |
| · `.ts` 126 | 124 | +2 | +1.6% | 一致 |
| · `.tsx` 66 | 63 | +3 | +4.8% | 一致 |
| · `.mjs` 7 | 7 | 0 | 0% | 一致 |
| · `.rs` 26（内容检测） | 26 | 0 | 0% | 一致 |

> `verify.py` 的 `metric78.product`（含 `.trae`/`.opencode`、纯文件名模式、未做 Rust 内容检测）= 598，与 scale 612 差 −2.3%，口径不同，仅供参照。上表为**同口径**（product roots + 内容检测）复算。

### 指标 8 · 静态测试用例数

| 我的复算（同口径） | scale.json | 差异 | 差异% | 判定 |
|---|---:|---:|---:|---|
| **7,662** | 7,612 | +50 | +0.66% | 一致 |
| · JS `it/test` 1,718 | 1,679（+each 5 = 1,684） | +34~+39 | +2.0% | 一致 |
| · PY `def test_` 5,483 | 5,472 | +11 | +0.20% | 一致 |
| · RS `#[test]` 461 | 461 | 0 | 0% | 一致（精确） |

> scale 的 `static_test_cases=7,612` = 1,679 + 5,472 + 461（**不含** `ts_each=5` 与 `ts_describe=466`）。My 口径把 `.each` 并入 JS 计数，故对其 1,679 应加 5 比较。

### 指标 9 · 活测/证据目录数

| 子项 | 我的复算 | scale.json | 差异 | 判定 |
|---|---:|---:|---:|---|
| test_reports 顶层运行目录（含 infra） | **196** | `top_level_dirs=196` | 0 | 一致（精确） |
| test_reports 顶层运行目录（除 infra） | 189 / 187 | — | — | 参照 |
| test_reports 工件文件总量 | **2,721,183** | 2,721,089 | +94 | 一致（+0.003%，精确） |
| 「活测/证据运行目录」 | 无法复现 2,834 | `report_dirs=2,834`（confidence=存疑） | — | **存疑（口径不可复现）** |

**口径核查**：我按「含 `.md` 的目录」两种粗口径试算：全量 **38,077**、剔除 instances/userdata/frames 后 **19,234**，均无法得到 2,834；scale 自身 `confidence=存疑` 且 `open_questions` 明示「下界=顶层任务族目录 196」「真实 run-scoped 口径以 adapter 为准」。**结论：196 可确认；2,834 为方法相关代理值，不建议作为宣发硬数。**

### 指标 10 · 交叉核对（两独立方式）

| 对象 | 方法 A | 方法 B | 差 | 结论 |
|---|---|---:|---:|---|
| LOC（strict/core/product/broad） | 文本 splitlines | 二进制 `\n` | 0 / 0 / 0 / 0 | 一致 |
| 用例（modules / +tests / product） | 全文 regex | 逐行扫描 | 0 / 0 / 0 | 一致（共用 regex，仅验遍历） |

补充：scale.json 自带 crosscheck 存在**内部不一致**——`test source files` computed 586 vs recorded 612（match=false）、`ts it/test` computed 1,674 vs recorded 1,679（match=false）。复算确认 recorded 值（612 / 1,679）与我方同口径结果接近，差额在正则/参数化边界噪声内。

## 2.5 与 REPORT.md 头部宣发数字对账

> 初版 §2 的表相对 `scale.json`；本节专门核对 `REPORT.md`「一、规模总览表」的**对外说法**。

| REPORT.md 头部说法 | 我的复算 | 差异 | 根因 / 说明 |
|---|---:|---:|---|
| 核心源码 **518,503 行 / 1,428 文件** | 524,245 行（JS 含 ESM/CJS）/ 1,457 文件 | +5,742 行 / +29 文件 | **可精确分解**：`+3,541 行 / +20 文件` = REPORT/scale 漏计 ESM(2,164 行/13 文件)+CJS(1,377 行/7 文件)；`+2,201 行 / +9 文件` = 活仓漂移。校验：518,503+3,541+2,201=**524,245** ✓；1,428+20+9=**1,457** ✓ |
| 其中 JavaScript **5,738 行 / 8 文件（标“ESM/CJS”）** | JS 家族 **9,279 行 / 28 文件**（`.js`8 + `.mjs`13 + `.cjs`7） | −3,541 行 / −20 文件 | **标签错误**：REPORT 称“ESM/CJS”但数字只含 `.js`；真实 ESM+CJS = 3,541 行 / 20 文件未计入 |
| **契约 93**（schema 68 / stub 18 / cfg 7） | **84**（schema 68 / stub **9** / cfg 7） | −9 | interface_stub 双计（实为 9 个 `.pyi`）；93 结论因此高报 |
| 测试源码文件 **612** | 607（py382/ts126/tsx66/mjs7/rs26） | −5 | 文件命名/正则边界 + 活仓新增，−0.82% |
| 静态用例 **7,607–7,612** | 7,662 | +50~+55 | +0.66%~0.73% |
| 活测/证据目录 **~2,834（顶层 196）** | 顶层 **196** 可确认 | 2,834 不可复现 | 方法相关代理值，REPORT 自标“存疑” |
| test_reports 工件 **~2,721,089** | 2,721,183 | +94 | +0.003%，一致 |
| 变更档 **2,578** | 2,581 | +3 | 活仓新增 md |

> **核心结论**：核心 LOC 的差额**不是矛盾**，而是「**ESM/CJS 漏计（定义）+ 活仓漂移（时点）**」两项可精确加总解释（518,503 → 524,245）。契约 93 与 JavaScript 5,738/8 文件两处是**实质性错报**（前者双计、后者漏计并标签错误）。

## 3. 偏差 >5% 项（汇总）

1. **`public/interface_stub`：9（我）vs 18（scale）= −50%**。`interface_stub` 实为 9 个 `.pyi`，无子目录、无第二份副本。**判：scale 双重计数，采信 9。**
2. **`public` 契约文件总数：84（我）vs 93（scale）= −9.7%**。由 interface_stub 双计连带导致。**采信 84。**

其余全部指标偏差 ≤2.6%，且多数 <1% 或精确吻合。

## 4. 最大风险项与建议采信

| 风险 | 说明 | 建议 |
|---|---|---|
| **① interface_stub 双计** | scale=18，实为 9；连带 public 总 93 vs 84 | 采信 **9 / public 84** |
| **② 核心行数漏计 ESM/CJS** | `product_core_code_lines=518,503` 仅加 `.js`，漏 ESM 2,164 + CJS 1,377 = 3,541 行 JS；按「JavaScript」本义应约 521.7k–524.2k | 宣发若称「核心源码 ≈518.5k」属**低报 ~0.4–1.1%**；建议标注「JS 是否含 ESM/CJS」 |
| **③ live_evidence 2,834 不可复现** | 方法相关代理值，scale 自评「存疑」+open_question 下界 196 | 建议用 **196（顶层运行目录）** 或 adapter run-scoped 口径，不用 2,834 |
| **④ 活仓漂移** | 复算期间 modules 被并发写入（19 文件近 30min 变更），计数 0.1–0.2% 抖动 | 精确数须绑定快照时间；本报告 = 01:48 快照 |
| **⑤ 测试文件/用例小差** | test files −0.82%、cases +0.66%，源于正则边界与活仓新增 | 可采信，量级不受影响 |

## 5. 逐指标采信结论

| 指标 | 采信值 | 判定 |
|---|---|---|
| 核心源码行/文件 | 约 520.7k–524.2k 行 / 1,457 代码文件（Python 406.7k、TS+TSX 86.0k、Rust 22.3k、JS 9.3k） | 采信本复算（与 scale 差 ≤1.6%） |
| 模块数 | 19 | 采信（精确） |
| 任务 spec 目录 | 82 | 采信（精确） |
| 变更档 md | 2,581 | 采信（+0.12%） |
| 契约文件 | schema 68 / interface_stub **9** / config 7；public 总 **84** | **修正 interface_stub=9、public=84** |
| Skill | 43 / 22 | 采信（精确） |
| 测试源码文件 | 607 | 采信（−0.82%） |
| 静态用例 | 7,662 | 采信（+0.66%） |
| 活测/证据目录 | 顶层 **196** 可确认；2,834 不采信 | 采信 196 |
| test_reports 工件 | 2,721,183 | 采信（精确） |

## 6. 复算命令（一键复现）

```powershell
cd D:\eureka_agent\test_reports\promo_research\q2_scale\verify
python verify.py            # 主复算 → verify_out.json（含 scale_rubric 逐语言分桶）
python probe2.py            # interface_stub 树 + Rust #[test] 内容检测 + 内容感知测试文件/用例
python probe3.py            # test_reports 文件总量 / 含 .md 目录 / 顶层目录
python probe_stability.py   # 活仓漂移（近 30min 源码 mtime 变更）
```

> 注：本目录为唯一写面；产品仓全程只读。所有差异照实报告，未为对齐数字而调口径。
