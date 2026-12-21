# Eureka Agent 多档代码规模（T1–T4）+ 文档规模 · REPORT_V2

> **统计截止日**：2026-12-05 ｜ **性质**：事实校准（分层并列，不推翻原 T1 口径）｜ **统计者**：Q2 规模线 group lead
> **一句话**：自建核心 **T1≈53.3 万行**；含 Cherry-Eureka 集成的全产品相关 **T2≈68.0 万行**；开发期总代码 **T3≈76.5 万行**；含 vendor 全仓参考 **T4≈547 万行**（非自建）；另有开发期文档/规格 **≈63.1 万行 md**。
> 可复跑：`cd test_reports/promo_research/q2_scale/scripts && python scan_all_product.py`（产物 `data_all_product.json` / `data_cherry_eureka_files.txt` / `scale_v2.json`）。

---

## 〇、口径与行语义

- **代码扩展名**：核心 = `.py .ts .tsx .js .mjs .cjs .rs`；完整（full）= 核心 + `.jsx .css .scss .sass .less .svelte .vue .html .htm .pyi`。
- **代码行**：`物理行`（含空行、**含注释、不剥离注释**）；`非空行` = 去掉纯空白行。每档同时给两者。
- **剪枝（任意深度）**：`node_modules · dist · out · build · target · .venv · venv · __pycache__ · site-packages · .pytest_cache · .next · .cache · coverage · .git`，以及**构建产物目录**（如 `out-offset-*`、`dist-*` 等正则 `^(out|dist|build|target|.next|.output)([-_.].*)?$`）。
  > ⚠️ 本仓 `cherry-studio-v1.9/out-offset-*` 下有多个 ~72 万行的打包 `main/index.js`，若不剪会虚增 T4 约 6,400 万行 —— 已剪。
- **交叉核对**：每档用两种方式计行（`\n` 计数 vs `splitlines()`），T1–T3 差 **0**，T4 差 −4（可忽略）。T1 另与 `scan_code.py` 独立脚本**精确一致**（532,882 行 / 1,486 文件）。

---

## 一、四档总表（核心语言口径；full 见括号）

| 档 | 定义 | 文件数 | 物理行（核心） | 非空行（核心） | full 物理行 / 文件 | 置信 |
|---|---|---:|---:|---:|---:|---|
| **T1 自建核心** | `modules/`+`tests/`+`public/`+`tools/` | **1,486** | **532,882** | **466,955** | 538,718 / 1,504 | 已证实 |
| **T2 全产品相关** | T1 + Cherry-Eureka 集成代码 + public 生成契约(.pyi) | **1,921** | **680,351** | **600,927** | 686,187 / 1,939 | 已证实（Cherry 整文件=上限） |
| **T3 开发期总代码** | T2 + active dev-side 代码（`.opencode/.eureka/mdlt/phaseC/evidence/wave1` + 根级代码文件） | **2,152** | **765,144** | **674,907** | 774,748 / 2,176 | 已证实（排除项见 §三） |
| **T4 全仓参考** | T3 + vendor 基线（opencode + vscode + 完整 cherry + cherry-studio 旧） | **19,924** | **5,466,970** | **4,821,916** | 5,618,759 / 20,737 | **参考/单方法（含 vendor，非自建）** |

> **T1 基线说明**：交付基线为 **524,895 行**（2026-12-05 早前快照）。本轮同一 rubric/脚本重算得 **532,882 行**（+7,987，+1.5%），差异系产品仓被**并行写入**（活仓漂移），非口径变化。T2–T4 以本轮 T1 为底。
> **T1 含非核心**：`.pyi` 9 文件 / 1,306 行（public 生成契约）、`.css` 2/670、`.html` 7/3,860 → full 比 core 多 5,836 行。

### T1 按语言（核心）

| 语言 | 文件 | 物理行 | 非空行 |
|---|---:|---:|---:|
| Python | 1,034 | 410,741 | 355,116 |
| TypeScript | 261 | 48,676 | 44,214 |
| TSX | 123 | 41,922 | 38,426 |
| JavaScript `.js` | 8 | 5,738 | 5,318 |
| JavaScript ESM `.mjs` | 13 | 2,164 | 1,956 |
| JavaScript CJS `.cjs` | 7 | 1,377 | 1,292 |
| Rust | 40 | 22,264 | 20,633 |

---

## 二、T2：Cherry 中 Eureka 相关集成代码（界定方法 + 清单）

### 2.1 界定方法（可复现）
`cherry-studio-v1.9` **未纳入本仓 git 跟踪**（`git ls-files` 为空），故无 diff 基线。采用**两条并集**：
1. **权威写面**：解析 `.trae/specs/s5-finalization/cherry-write-surface.md`（Eureka 唯一授权写面）中的路径 token，规范化 `R/`→`src/renderer/src/`、展开 `{a,b}` 花括号与 `**` 目录，仅保留存在的 cherry 文件。**剔除**宽泛 token（`R/`、`R/**` 等 = 整个 renderer，非真实文件集）与构建/依赖目录。
2. **Eureka 命名路径补充**：`cherry-studio-v1.9/src/**` 下路径含 `eureka|madoka|idepanel|ide-panel|clustertree|cluster-tree|blackbox|prokaryon|hsg` 的文件（Eureka 专属新模块），排除 `__screenshots__`。
3. 去重 → **`data_cherry_eureka_files.txt`（456 文件清单）**。

### 2.2 结果
| 项 | 值 |
|---|---:|
| Cherry-Eureka 文件总数（含非代码资产） | **456** |
| 其中代码文件 | **435**（`.ts` 333 / `.tsx` 101 / `.js` 1） |
| 代码行 | **147,469**（`.ts` 115,377 + `.tsx` 31,621 + `.js` 471） |
| 非代码 | json 19（i18n/配置）、svg 1、md 1 |
| 分布（代码主） | pages 223 · main/services/agents 71 · idepanel 62 · renderer/services 50 · components 32 · `__tests__` 29 · blackbox 23 · hooks 16 · i18n 13 · store 7 |

> **口径警示（重要）**：T2 的 Cherry 部分为**整文件行数**（文件内既有的 Cherry 原始代码也计入），**非仅 Eureka 改动增量行**；因无 git 基线无法精确到 diff 行。故 **T2 为上限口径**，真实“仅改动行”必然更低。

---

## 三、T3：开发期总代码（含/排除明细）

**T3 = T2 + 以下 active dev-side 代码**：
`.opencode`（skills/agents 脚本）· `.eureka`（运行时/配置代码）· `mdlt`（MDLT 机制）· `phaseC`（研究流水线）· `evidence`（探针）· `wave1`（脚本）· **根级代码文件**（`start_dev.py`、`bridge_guardian.py`、`kill_eureka_dev.py`、`run_pnpm.py` 等）。

**显式排除（已量化，非静默丢弃）**：
| 排除项 | 量级 | 理由 |
|---|---:|---|
| `test_reports/` 工件 | ~2.72M 文件 | 活测产物（截图/userdata/frame），非代码 |
| `.eureka-self-iteration/` | ~3,894 代码文件 / 452.6k 行 | 运行时/自迭代快照（**副本**，会重复计数） |
| `.trae/` 代码 | ~505 文件 / 161.8k 行 | 历史探针/归档/`AC范式架构pipeline` 模板副本（其 md 已计入文档规模） |
| `sandbox/` | ~1,508 文件 / 9.9k 行 | 测试草稿夹具 |
| `probe-targets/`、`skill_tune_env/` | 0 / 259 行 | 临时草稿 |
| vendor（opencode/vscode/cherry 原始） | 见 T4 | 仅计入 T4（非自建参考） |
| 根级历史/预思考目录 | — | 资料，不属产品代码 |

> 若将 `.trae`/`.eureka-self-iteration` 也计入，T3 会显著增大；本表按“**产品/开发真实产出、去副本去工件**”口径，排除量已列明，读者可按需加回。

---

## 四、T4：全仓参考代码（含 vendor，非自建）

| 组成 | 核心行（估） | 说明 |
|---|---:|---|
| T3（自建+dev-side） | 765,144 | 见上 |
| `opencode/` | 654,929 | legacy 核参考 |
| `vscode/` | 3,752,199 | 工具链参考（含内置扩展） |
| `cherry-studio-v1.9/` 非 Eureka 部分 | ~294,698 | Cherry 原始代码（Eureka 部分已在 T2/T3） |
| **T4 合计** | **5,466,970** | **非自建，仅参考量级** |

> T4 仅用于“含 vendor 的体量参照”，**不得当作本项目自建成果**。vendor 占比约 **86%**（4.70M / 5.47M）。

---

## 五、开发期文档/规格规模（md，与代码行分开）

| 范围 | 文件 | 物理行 | 非空行 |
|---|---:|---:|---:|
| `.trae/documents`（变更留痕） | 2,607 | 408,408 | 309,515 |
| `.trae/specs`（任务 spec/四锚） | 926 | 192,198 | 145,212 |
| `.eureka/specs`（产品侧 spec） | 103 | 28,111 | 22,082 |
| 根 `AGENTS.md` | 1 | 570 | 382 |
| 根 `current-note.md` | 1 | 723 | 543 |
| 根 `ANCHORSHISTORY.md` | 1 | 1,172 | 878 |
| **合计** | **3,639** | **631,182** | **478,612** |

> 说明：`.trae` 目录下的**代码脚本**（历史探针等）已在 §三 排除，不计入 T3；此处仅统计其 **md 文档**。

---

## 六、复算与交叉核对

```powershell
$env:PYTHONIOENCODING="utf-8"
cd D:\eureka_agent\test_reports\promo_research\q2_scale\scripts
python scan_all_product.py      # 四档 + Cherry 清单 + 文档规模 -> data_all_product.json / scale_v2.json / data_cherry_eureka_files.txt
python scan_code.py             # T1 独立复算（与 scan_all_product 的 T1 精确一致）
```

| 核对 | 结果 |
|---|---|
| 每档 `\n` vs `splitlines` | T1/T2/T3 差 0；T4 差 −4 |
| T1 vs `scan_code.py`（独立脚本） | 532,882 行 / 1,486 文件，**精确一致** |
| Cherry 清单可复现 | 规则+逐文件清单落 `data_cherry_eureka_files.txt` |
| 构建产物剪枝验证 | `out-offset-*` 已剪（否则 T4 虚增 ~6,400 万行） |

---

## 七、存疑 / 不确定项（不静默）

1. **T2 为上限口径**：Cherry 计数为整文件行数（无 git 基线，无法只算改动行）；真实“Eureka 增量”应低于 147,469 行。
2. **Cherry 文件集边界**：写面清单 ∪ Eureka 命名路径；可能含“仅部分区段属 Eureka”的整文件，也可能漏掉未命名/未列名的间接改动。清单已落盘可复核。
3. **活仓漂移**：T1 由 524,895 → 532,882（+1.5%）系并行写入；各档数字绑定本轮快照（2026-12-05），精确值随时间小幅变化。
4. **T3 范围判断**：排除 `.trae`（161.8k 行脚本）、`.eureka-self-iteration`（452.6k 行副本）、`sandbox`（9.9k）——若“开发期总代码”口径要求全含，需加回（已量化，见 §三）。
5. **T4 参考性**：vendor 占比 ~86%，量级随 vendor 版本变化，不作自建成果；`vscode/` 3.75M 含内置扩展，口径为“含扩展源码”。
6. **注释未剥离**：物理行含注释与空行；若需“纯代码行（去注释）”，需另一套解析（当前未做）。

---

## 八、结论（宣发可选口径）

- 若宣发强调**自研内核与治理**：用 **T1 ≈ 53 万行**（自建核心，跨 PY/TS/TSX/Rust）。
- 若强调**完整产品工程（含表现层集成）**：用 **T2 ≈ 68 万行**（含 Cherry-Eureka 集成 14.7 万行整文件口径=上限）。
- 若强调**开发期全部工程产出**：用 **T3 ≈ 76.5 万行** + **63.1 万行 md 文档/规格**。
- 若需**含 vendor 的全仓参照**：T4 ≈ **547 万行**（明确标注“非自建”）。
- 建议宣发主用 **T1/T2 并注明“自建/含集成”**，T3 注明“含开发脚本”，T4 仅作背景参照。

> 产物：`test_reports/promo_research/q2_scale/{REPORT_V2.md, scale_v2.json, data_all_product.json, data_cherry_eureka_files.txt, scripts/scan_all_product.py}`
