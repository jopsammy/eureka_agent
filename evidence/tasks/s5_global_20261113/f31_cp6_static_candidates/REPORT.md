# f31 · CP6 残余 53 项「静态可关候选」登记（2026-11-13）

> **叶身份**：f31 CP6 残余静态候选登记叶（叶，独立闭合，不建下级）。**只登记候选，不做清理、不改代码、不删文件**。
> **写面（实际）**：`test_reports/s5_global_20261113/f31_cp6_static_candidates/**`（本报告 + `candidates.json` + 核验器 + 两跑证据）。
> **未写**：`opencode/**`、`cherry-studio-v1.9/**`、`public/**`、`.eureka/**`、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`.trae/specs/**` 四锚正文、任何产品码。
> **动作边界**：未启 dev、未连 CDP、未跑 live/MDLT、未碰共享核 4096 / 桥 8770 / 23333、未按名杀进程、无进程启停。
> **口径**：**仅登记候选；不宣称 CP6 闭合；不宣称 f31 闭合；不接受人类签收；接受 ≠ 闭合；可静态关闭 ≠ 签收。**
> **生成时间**：2026-11-13（+08:00）。

---

## 〇、四锚已读（原文）

| 锚 | 路径 | 读取 |
|---|---|---|
| 定形面 | `.trae/specs/f31-architecture-audit/spec.md` | 2026-11-13 逐份原文 |
| 结构面 | `.trae/specs/f31-architecture-audit/topology.md` | 同上 |
| 执行面 | `.trae/specs/f31-architecture-audit/tasks.md` | 同上 |
| 证据面 | `.trae/specs/f31-architecture-audit/checklist.md` | 同上 |
| 交接 | `.trae/specs/f31-architecture-audit/note.md §⑬/§⑭` | 同上 |

> 记录：`f31 四锚已读: spec.md / topology.md / tasks.md / checklist.md`（2026-11-13，逐份原文）。
> 另读原文：`test_reports/f31/cp6_residual_20261112/{REPORT.md,res59.json}`、`ledger/f31_rem_brief.md`、`ledger/second_decision_f31_rem.md`。

---

## 一、结论（一份，不并列多口径）

| 项 | 值 |
|---|---|
| 账本剩余 | **59**（54 核侧 + 5 渲染侧；1 real / 56 residue / 2 dup / 0 sd） |
| 本登记范围 | **53 条「静态可关项」**（= 54 核侧 − `P1-A-020`〔需人类〕） |
| **`candidate_static`** | **53** |
| **`candidate_needs_human`** | **0** |
| **`candidate_invalid(stale/dup)`** | **0** |
| 范围外在册（不属本登记） | `candidate_needs_human` 5（A-020 / B-091 / B-086 / B-089 / B-098）+ `void` 1（B-082，对象不在盘） |
| 计数偏差 | **0 处计数错误**；3 处**口径/路径**差异（§四 D1–D3，均已在案、不改数） |
| 禁写面实质触及 | **0**（未产生任何写操作；53 项全部为「登记 = 无动作」） |
| 已修对象实体 | **0**（不伪造） |
| wall | GREEN **1.058s** / RED **0.542s**（F40 唯一入口；合计 ≤ 2s，远低于 120s 单案墙） |

> 判读：53 项的**技术命题**均可由静态证据唯一确定（存在性 / 静态可达性 / 通道暴露 / 构建输入 / 所有权落位），**不需 live、不需新的价值或架构裁决**。
> 但 CP6 的 G1/G2 是「**关闭或人类显式接受**」——**签收动作仍属人类**，本登记只把「技术上还欠不欠 live 或裁决」分开，**不代签**。

---

## 二、复核方法（对既有分类做独立复核，不复制粘贴）

三条独立判据，同时满足才登记为 `candidate_static`：

| # | 判据 | 本批核验方式 |
|---|---|---|
| J1 | **静态可判**：命题是存在性 / 静态可达性 / 通道暴露 / 构建输入 / 落位，源文本即可裁定 | 逐项对象在盘 + kind 匹配；构建输入类读构建脚本与依赖声明原文 |
| J2 | **证据可解析**：basis 引用的路径/锚点真实存在且能定位 | 158 条悬空路径全部重解析（发现 1 处简写，§四 D1） |
| J3 | **不触禁写**：关闭该候选不需要任何写动作（禁写面内一律「保留 / 无动作」） | 53 项路径前缀全在 `opencode/**`；写动作计数 = 0 |

> 判据 J1–J3 与「`candidate_needs_human`」的分界：只要候选的**终态处置**含删除/修改/解红线/架构取舍，即不进本类——这解释为何 `P1-A-020`（opencode 备份目录删除）与 5 项渲染侧被排除在 53 之外。

### 2.1 机器核验（5 检查 + 红先证 4/4）

| 检查 | 断言 | 结果 |
|---|---|---|
| CHECK 1 | 三源计数一致：res59 `items=59` / `static=53`；REPORT §3.1 rows=53；brief `43+11=54` 核侧 | **PASS** |
| CHECK 2 | 53 条对象全部在盘且 kind（file/dir）匹配 | **PASS（53/53）** |
| CHECK 3 | 构建输入类证据可解析（A-065 / A-094 / A-075 / A-068） | **PASS** |
| CHECK 4 | 「无桥/适配器静态引用」定向复核：`modules/**` 代码级对 10 个 protocol groups 及该包 **import=0** | **PASS（code_hits=0）** |
| CHECK 5 | 53 项路径全部落在 `opencode/**`（禁写面）⇒ 终态一律「无动作」 | **PASS** |
| RED | 反事实 4/4（static 记 54 / A-015 记不在盘 / `opencode/script/build.ts` 简写路径存在 / 两源集合不一致——全部期望 `AssertionError` 并被捕获） | **PASS（4/4 captured）** |

> 器械自检：`cmd.json` 有 argv、`stdout.log` 有 `CHECK n ... PASS` 行、RED 有 `RED_CAPTURED` 行、`orphans=[]`、无可见窗。
> **观测动作确实发生**，故上面的绿≠器械假绿；RED 4/4 证明判据非恒真。

### 2.2 构建输入类逐条证据（4 项）

| ID | 证据（可解析原文） | 结论 |
|---|---|---|
| `P1-A-065` | `opencode/packages/opencode/script/build.ts:26` `createEmbeddedWebUIBundle`，`:28` `path.join(import.meta.dirname, "../../app")`，`:30` 据此 build | Web UI 由该包构建并**嵌入二进制** ⇒ 活动构建输入，**不可删** |
| `P1-A-094` | `opencode/packages/opencode/package.json:95` `"@opencode-ai/tui": "workspace:*"`；`src` 内多处 `import ... from "@opencode-ai/tui/..."` | 硬工作区依赖 ⇒ **不可删** |
| `P1-A-075` | `opencode/packages/core/package.json:93` `"@opencode-ai/effect-sqlite-node": "workspace:*"` | 工作区依赖 ⇒ 保留 |
| `P1-A-068` | `opencode/packages/opencode/src/tool/code-mode.ts:4` `import { CodeMode, Tool as SandboxTool, toolError } from "@opencode-ai/codemode"` | 源码被直接 import ⇒ **不可删源码** |

> 口径重申（承 W3-G / F31-REM）：「K-CUT 分发不携带」= **分发口径**（运行时 = 编译二进制 `dist/opencode-windows-x64/bin/opencode.exe`），**≠ 可删**。源码仍是构建输入。

### 2.3 「静态无暴露」类的定向复核（16 项）

- 对象：`packages/{session-ui,slack,stats,storybook,ui,web}` + `packages/protocol/src/groups/{agent,command,credential,fs,integration,location,project-copy,pty,reference,skill}.ts`。
- 核验：`modules/**`（`.py/.ts/.tsx/.js/.mjs/.cjs`，剪除 `node_modules/dist/build` 等）内对 `groups/<name>` 的**代码级** import/require = **0**。
- **发现的唯一文本级引用**：`modules/模块i_EurekaProkaryon/wire/MANIFEST.json:205,216` 的 `contract_ref` 字段写 `opencode/packages/protocol/src/groups/（permission reply / question reply）`——① 是**文档级契约引用**，非 import；② 指向 `groups/` **目录**，且 `permission` / `question` **不在**这 10 个文件内。⇒ **不改变**「无桥/适配器静态引用」结论，但作为残余风险显式登记（§六 R2）。

---

## 三、53 条逐项登记

> 完整机器可读版：`candidates.json`（字段 `id / side / category / evidence_path / static_basis / residual_risk / status / notes`）。
> 判据组三分类：**构建输入·不可删**(4) / **静态无暴露·保留**(16) / **§4.2 基线内·保留**(33)。

| # | ID | 对象 | 在盘 | 判据组 | 静态判据（摘要） | 状态 |
|---|---|---|---|---|---|---|
| 1 | `P1-A-015` | `artifacts/` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 2 | `P1-A-033` | `README.ar.md` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 3 | `P1-A-034` | `README.bn.md` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 4 | `P1-A-035` | `README.br.md` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 5 | `P1-A-036` | `README.bs.md` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 6 | `P1-A-037` | `README.da.md` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 7 | `P1-A-038` | `README.de.md` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 8 | `P1-A-039` | `README.es.md` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 9 | `P1-A-040` | `README.fr.md` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 10 | `P1-A-041` | `README.gr.md` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 11 | `P1-A-042` | `README.it.md` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 12 | `P1-A-043` | `README.ja.md` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 13 | `P1-A-044` | `README.ko.md` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 14 | `P1-A-045` | `README.md` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 15 | `P1-A-046` | `README.no.md` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 16 | `P1-A-047` | `README.pl.md` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 17 | `P1-A-048` | `README.ru.md` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 18 | `P1-A-049` | `README.th.md` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 19 | `P1-A-050` | `README.tr.md` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 20 | `P1-A-051` | `README.uk.md` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 21 | `P1-A-052` | `README.vi.md` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 22 | `P1-A-053` | `README.zh.md` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 23 | `P1-A-054` | `README.zht.md` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 24 | `P1-A-055` | `screenshot-uk.png` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 25 | `P1-A-057` | `sdks/` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 26 | `P1-A-065` | `packages/app` | 是 | 构建输入·不可删 | build.ts L26/L28 嵌入 packages/app | `candidate_static` |
| 27 | `P1-A-066` | `packages/cli` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 28 | `P1-A-067` | `packages/client` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 29 | `P1-A-069` | `packages/console` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 30 | `P1-A-072` | `packages/desktop` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 31 | `P1-A-073` | `packages/docs` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 32 | `P1-A-075` | `packages/effect-sqlite-node` | 是 | 构建输入·不可删 | core package.json:93 依赖声明 | `candidate_static` |
| 33 | `P1-A-076` | `packages/enterprise` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 34 | `P1-A-077` | `packages/function` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 35 | `P1-A-080` | `packages/identity` | 是 | §4.2 基线内·保留 | opencode/** 基线零改动；源码=构建输入；无动作 | `candidate_static` |
| 36 | `P1-A-090` | `packages/session-ui` | 是 | 静态无暴露·保留 | U0 仅 HTTP 接核；桥/适配器代码 import=0 | `candidate_static` |
| 37 | `P1-A-091` | `packages/slack` | 是 | 静态无暴露·保留 | U0 仅 HTTP 接核；桥/适配器代码 import=0 | `candidate_static` |
| 38 | `P1-A-092` | `packages/stats` | 是 | 静态无暴露·保留 | U0 仅 HTTP 接核；桥/适配器代码 import=0 | `candidate_static` |
| 39 | `P1-A-093` | `packages/storybook` | 是 | 静态无暴露·保留 | U0 仅 HTTP 接核；桥/适配器代码 import=0 | `candidate_static` |
| 40 | `P1-A-094` | `packages/tui` | 是 | 构建输入·不可删 | package.json:95 tui workspace + src import | `candidate_static` |
| 41 | `P1-A-095` | `packages/ui` | 是 | 静态无暴露·保留 | U0 仅 HTTP 接核；桥/适配器代码 import=0 | `candidate_static` |
| 42 | `P1-A-096` | `packages/web` | 是 | 静态无暴露·保留 | U0 仅 HTTP 接核；桥/适配器代码 import=0 | `candidate_static` |
| 43 | `P1-A-097` | `packages/protocol/src/groups/agent.ts` | 是 | 静态无暴露·保留 | U0 仅 HTTP 接核；桥/适配器代码 import=0 | `candidate_static` |
| 44 | `P1-A-098` | `.../command.ts` | 是 | 静态无暴露·保留 | U0 仅 HTTP 接核；桥/适配器代码 import=0 | `candidate_static` |
| 45 | `P1-A-099` | `.../credential.ts` | 是 | 静态无暴露·保留 | U0 仅 HTTP 接核；桥/适配器代码 import=0 | `candidate_static` |
| 46 | `P1-A-101` | `.../fs.ts` | 是 | 静态无暴露·保留 | U0 仅 HTTP 接核；桥/适配器代码 import=0 | `candidate_static` |
| 47 | `P1-A-103` | `.../integration.ts` | 是 | 静态无暴露·保留 | U0 仅 HTTP 接核；桥/适配器代码 import=0 | `candidate_static` |
| 48 | `P1-A-104` | `.../location.ts` | 是 | 静态无暴露·保留 | U0 仅 HTTP 接核；桥/适配器代码 import=0 | `candidate_static` |
| 49 | `P1-A-108` | `.../project-copy.ts` | 是 | 静态无暴露·保留 | U0 仅 HTTP 接核；桥/适配器代码 import=0 | `candidate_static` |
| 50 | `P1-A-110` | `.../pty.ts` | 是 | 静态无暴露·保留 | U0 仅 HTTP 接核；桥/适配器代码 import=0 | `candidate_static` |
| 51 | `P1-A-112` | `.../reference.ts` | 是 | 静态无暴露·保留 | U0 仅 HTTP 接核；桥/适配器代码 import=0 | `candidate_static` |
| 52 | `P1-A-114` | `.../skill.ts` | 是 | 静态无暴露·保留 | U0 仅 HTTP 接核；桥/适配器代码 import=0 | `candidate_static` |
| 53 | `P1-A-068` | `packages/codemode/` | 是 | 构建输入·不可删 | code-mode.ts:4 import @opencode-ai/codemode | `candidate_static` |

小计：**53**（`candidate_static` 53 / `needs_human` 0 / `invalid` 0）。

### 3.1 范围外（仅为 59 完整性对照，不属本登记）

| ID | 归属 | 为何不在 53 |
|---|---|---|
| `P1-A-020` | `candidate_needs_human` | 处置 = 删除 `opencode/dist_backup_20260925/`（opencode/** 破坏性 + §4.2 授权）；非静态可关 |
| `P1-B-086` / `P1-B-089` / `P1-B-098` | `candidate_needs_human` | 死组件删除需 G-f31-1 + cherry 逐文件写面 + G-f31-3 跨线 |
| `P1-B-091` | `candidate_needs_human` | `run()` L950 永久红线 + SD-2 终裁 |
| `P1-B-082` | `candidate_invalid(void)` | 对象不在盘（归因未留痕，属记录项） |

---

## 四、计数与口径差异（发现即登记，不静默改数）

| # | 差异 | 事实 | 影响 |
|---|---|---|---|
| **D1** | 证据路径简写 | 前批 basis 写「`script/build.ts`」；实测 `opencode/script/build.ts` **不存在**，实际 = `opencode/packages/opencode/script/build.ts`（L26/L28 与所述一致） | 仅**相对路径简写**；重解析后证据成立，判定不变。本登记已给可解析位置。 |
| **D2** | 「58」与「53」口径不同 | `f31_rem_brief §5.1`「保留登记 58 项」**含执行批 5**（A-020/B-082/B-086/B-089/B-098） | 非计数错误：58 = 53 static + 5 执行批。**不得把 58 当 static 数**。 |
| **D3** | 行数统计口径 | `CodeToolsService.ts`：res59 记 1499 行，本叶按「换行数+1」测 **1500**；`bytes=58474`、`claude` 大小写敏感 **33** 与 res59 一致 | 仅末行换行口径；该项属**需人类 5 项中的 B-091**，不在 53 内，不影响本登记计数。 |

> **计数结论**：59 / 54+5 / 53+5+1 / 43+11 / REPORT 53 行 —— **全部自洽，0 处计数偏差**。
> 另：`note.md §⑭` 已登记 `CodeToolsService` 旧记「1332 行 / 41 命中」→ 现测 1499–1500 行 / 33 命中，本叶复核**与 §⑭ 一致**（旧值仅作历史留痕，不回写）。

---

## 五、禁写面触及情况

| 禁写面 | 本批动作 | 说明 |
|---|---|---|
| `CodeToolsService.run()`（L950） | **未触** | 未打开该文件做写；仅 `res59.json` 既有度量被引用 |
| 未列名 cherry 文件 | **未触** | 未写 `cherry-studio-v1.9/**` |
| `opencode/**` | **未触（只读）** | 53 项全部位于此面，处置一律「登记 = 无动作」；**0 写操作** |
| `public/**` / `.eureka/**` / `.trae/rules/**` / 根 `AGENTS.md` | **未触** | — |
| `current-note.md` | **未触** | 主线程写权；本叶只读 |
| f34 / `_freeze` / `r12_equiv3` | **未触** | — |

> **结论**：本批写面 = `test_reports/s5_global_20261113/f31_cp6_static_candidates/**` 单一目录；**禁写面实质触及 0**。
> 特别说明：53 项「静态可关」的实现方式**不是**删改 opencode 文件，而是**确认其保留 / 不可删**——因此不需要、也不得申请 opencode 写权。

---

## 六、残余风险与不闭合原因（逐类 + 全局）

| # | 风险 | 适用 | 处置 |
|---|---|---|---|
| **R1** | 处置「无动作」依赖 `§4.2 opencode 基线零改动` 仍有效；若人类重开 §4.2（如对备份目录授权删除），同类项须重新逐项过 G-f31-1 | 53 项全体 | 本登记**不构成删除授权**；重开即整体重评 |
| **R2** | 「静态无暴露」仅就**代码级**引用成立；存在 1 处**文档级** contract_ref（`模块i wire/MANIFEST.json:205,216` → `groups/` 目录，含 permission/question，**不在这 10 个文件内**）。桥/适配器未来新增直接 import 会改变判定 | 16 项 no_exposure | 已登记；不改变当前结论 |
| **R3** | 构建输入类判定绑定具体声明位置（`build.ts:26-30` / `package.json:95` / `core/package.json:93` / `code-mode.ts:4`）；上游升级或重构可能移动锚点 | 4 项 build_input | 证据锚点已逐条写明行号，便于重评 |
| **R4** | `P1-A-015`（`artifacts/`）与 `P1-A-057`（`sdks/`）的「域外」是**既有口径**，本批未新裁其去留 | 2 项 | 保留登记；如需删除另走授权 |
| **R5** | 53 项**技术上可关 ≠ CP6 已关**：G1/G2 要求人类「关闭或显式接受」 | 53 项全体 | **不闭合原因显式登记**（见下） |

**不闭合原因（全局，逐条同文）**：
1. 本叶职责为**登记候选**，无签收权；CP6 的关闭/接受动作属人类（G2）。
2. 53 项全部处于 `opencode/**` 禁写面，本叶无任何处置权（含删除、修改、移动）。
3. 因此 53 项当前状态只能是 `candidate_static`，**不是**「已关闭」。

---

## 七、证据与复算（F40 唯一入口）

| 项 | 值/路径 |
|---|---|
| 核验器 | `test_reports/s5_global_20261113/f31_cp6_static_candidates/verify_candidates.py`（只读；代码级 DEADLINE 60s，超时 exit 3） |
| 生成器 | `test_reports/s5_global_20261113/f31_cp6_static_candidates/gen_candidates.py`（从 res59 生成 candidates.json，不硬编码 53） |
| 机读断言 | `.../candidates_check.json`（counts / build_inputs / adapter_protocol_refs / wall） |
| 登记主体 | `.../candidates.json`（53 条逐项） |
| F40 GREEN（最终） | `runs/green_final/01_verify_candidates.py/**`，run `20261112T201645Z_21708`，**PASS**，`total_wall=1.076s`（5/5 检查） |
| F40 GREEN（首跑） | `runs/green/01_verify_candidates.py/**`，run `20261112T201136Z_476`，**PASS**，`total_wall=1.058s`（同一判据；登记文本修订前） |
| F40 RED（红先证 4/4） | `runs/red/01_verify_candidates.py/**`，run `20261112T201148Z_31504`，**PASS**，`total_wall=0.542s` |
| 器械自检 | `stdout.log` 含 `CHECK 1..5 ... PASS` 与 `RED_CAPTURED` ×4；`orphans=[]`；适配器 `CREATE_NO_WINDOW` |

复算命令（逐字）：

```powershell
python test_reports\_harness\test_entry_adapter.py --script test_reports\s5_global_20261113\f31_cp6_static_candidates\verify_candidates.py --script-arg=--green --script-arg=--emit-json --script-arg=D:\eureka_agent\test_reports\s5_global_20261113\f31_cp6_static_candidates\candidates_check.json --case-timeout-s 100 --whole-timeout-s 120 --stall-s 30 --evidence-dir test_reports\s5_global_20261113\f31_cp6_static_candidates\runs\green

python test_reports\_harness\test_entry_adapter.py --script test_reports\s5_global_20261113\f31_cp6_static_candidates\verify_candidates.py --script-arg=--red --case-timeout-s 60 --whole-timeout-s 120 --stall-s 30 --evidence-dir test_reports\s5_global_20261113\f31_cp6_static_candidates\runs\red
```

> 过程留痕（诚实登记）：首次 GREEN 以 `--whole-timeout-s 180` 触发适配器审批门 → `BLOCKED(approval_required)`、**未 spawn**（`total_wall=0.008s`）。随后按门限改用 `whole=120` 复跑得 PASS。审批门生效本身即器械正常。

---

## 八、未闭合项 / 接续 / 不宣称

| # | 未闭合项 | 性质 | 接续入口 |
|---|---|---|---|
| U1 | 53 项 `candidate_static` **尚未人类聚合接受（G2）** | CP6 签收 | 本报告 §三 + `candidates.json.items` |
| U2 | 5 项 `candidate_needs_human`（A-020 / B-086 / B-089 / B-098 / B-091） | 裁决/授权 | `cp6_residual_20261112/REPORT.md §四` |
| U3 | `P1-B-082` `void` 归因无留痕 | 记录项 | 主线程确认是否记为「已消解」 |
| U4 | batch2 运行期冒烟未做 | **非 59 项**，CP6 live 门 | CP6 主线程 live 批次单列 |
| U5 | 本叶 `task_id` | 流程项 | 由拉起方从 task 工具结果逐字回填 |

- **仅登记候选；不宣称 CP6 闭合；不宣称 f31 闭合；不接受人类签收；接受 ≠ 闭合；可静态关闭 ≠ 签收。**
- **已修对象实体 = 0；产品代码改动 = 0；删除/移动动作 = 0。**
- 本登记**不构成**对 `opencode/**`（或任何禁写面）的删除/修改授权。
