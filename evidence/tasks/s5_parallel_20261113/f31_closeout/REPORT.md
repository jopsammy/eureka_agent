# f31 · CP6 残余 53 条 `candidate_static` 收口材料（E3 · 2026-11-13）

> **叶身份**：S5-PARALLEL 组 E3 叶（general）——f31 CP6 残余 53 条「静态可关候选」的**逐项处置表 + 计数三源复核 + 人类门材料**。
> **组级契约**：`test_reports/s5_parallel_20261113/GROUP_CONTRACT.md`（2026-11-13 07:39:38 冻结）。本报告遵守其 §〇 硬约束与 §四 不宣称。
> **写面（实际）**：`test_reports/s5_parallel_20261113/f31_closeout/**`（本报告 + `disposition.json` + `counts_check.json` + `human_items.md` + `selfcheck.md` + 核验器 + `f40_*/**` 证据）。
> **未写**：`opencode/**`（0 写）、`cherry-studio-v1.9/**`、`public/**`、`modules/**`、`.eureka/**`、`.trae/rules/**`、`current-note.md`、`.trae/specs/**` 正文、`note.md`、F34 / `r12_equiv3` / `_freeze`。
> **动作边界**：未启 dev、未跑 live / MDLT / CDP、未跑 550k、未碰共享核 4096 / 桥 8770 / Cherry 23333、未按名杀进程。
> **口径（最高优先）**：**「技术可关」= 可静态确认该条无需继续动作（保留 / 无动作）**；**技术可关 ≠ CP6 已关**；**≠ G1/G2 已签收**；**接受 ≠ 闭合**；本叶**不代人类签收、不宣称 CP6 / f31 闭合**。

---

## 〇、四锚已读（原文）

| 锚 | 路径 | 读取 |
|---|---|---|
| 定形面 | `.trae/specs/f31-architecture-audit/spec.md` | 2026-11-13 逐份原文 |
| 结构面 | `.trae/specs/f31-architecture-audit/topology.md` | 同上 |
| 执行面 | `.trae/specs/f31-architecture-audit/tasks.md` | 同上 |
| 证据面 | `.trae/specs/f31-architecture-audit/checklist.md` | 同上 |
| 交接 | `.trae/specs/f31-architecture-audit/note.md §⑬/§⑭`（CP6 残余 59 / 53 条静态候选 append） | 同上 |

> 记录：`f31 四锚已读: spec.md / topology.md / tasks.md / checklist.md`（2026-11-13，逐份原文）。
> 另读原文：`test_reports/f31/cp6_residual_20261112/{REPORT.md,res59.json,verify_res59.py}`、`test_reports/s5_global_20261113/f31_cp6_static_candidates/{candidates.json,REPORT.md,candidates_check.json,verify_candidates.py}`、`ledger/{f31_rem_brief.md,second_decision_f31_rem.md,w3g_p1_67_triage.md}`、`ledger/f31_a_removal_brief.md`。

---

## 一、结论先看（一份，不并列多口径）

| 项 | 值 |
|---|---|
| 53 条可寻址 | **53 / 53**（逐项 `file:line` 或产物路径存在；0 不可判定） |
| 53 条位于 `opencode/**` 禁写面 | **53 / 53**（逐个路径前缀独立核验；0 例外） |
| 53 条处置 | **`register_no_action` 53 / `needs_human` 0 / `void` 0** |
| 53 条 `human_action_needed=true` | **0**（CP6 G2 聚合接受属人类签收，不计为逐项技术动作） |
| 计数三源 | **一致**：59 = 53+5+1；54 核侧 + 5 渲染侧；brief 43+11=54；53 = 54−1 |
| 本叶写 `opencode/**` | **0 次**（53 对象 mtime + 递归指纹 + git status 摘要 T0→T1 无变化） |
| 已修对象实体 | **0**（不伪造） |
| **CP6** | **未闭合**（53 项仅登记为静态可关候选；G1/G2 = 人类「关闭或显式接受」仍待） |
| **f31** | **未闭合**（本叶不宣称） |

> **一句话**：53 条的**技术命题**均能由静态证据唯一确定（存在性 / 静态可达性 / 通道暴露 / 构建输入 / 落位），**不欠 live、不欠逐项裁决**；但「关闭或人类显式接受」是 CP6 的签收动作，**只能由人类完成**。本叶交付的是**可交给人类的逐项处置表**，不是签收。

---

## 二、口径（「技术可关」的边界）

| 概念 | 本报告定义 | 不是什么 |
|---|---|---|
| **技术可关（`candidate_static`）** | 可静态确认该条**无需继续动作**：保留 / 无动作 / 不可删，证据唯一确定，不需 live、不需新的价值或架构裁决 | **不是**「已删除」、**不是**「已修复」、**不是**「CP6 已关」 |
| `register_no_action` | 本叶对该条的处置记录：**登记无动作**（不删、不改、不移动） | **不是**签收、**不是**人类接受 |
| `needs_human` | 处置含删除授权 / 永久红线段 / 架构契约取舍，机器不得代签 | — |
| `void` | 对象不在盘，该项无剩余技术含义（归因另记） | **不是**本叶将其消解 |
| **CP6 G1/G2** | 「剩余项关闭**或人类显式接受**」 | 本叶无权执行；接受 ≠ 闭合 |

> 53 项全部位于 `opencode/**`。按 `AGENTS §4.2`（核参考源码基线零改动）与 `spec.md I3`（禁写），本叶**不申请写权、不改源码**；因此 53 项的唯一合法处置只能是 `register_no_action` 或 `needs_human`，**没有第三种**。

---

## 三、证据（独立核验，不照抄上游）

### 3.1 独立重导出与核验（13 项检查，最终轮 14 项）

> 核验器：`test_reports/s5_parallel_20261113/f31_closeout/verify_closeout.py`（只读；代码级 DEADLINE 60s）。
> 唯一入口：`test_reports/_harness/test_entry_adapter.py`（F40）。

| # | 检查 | 结果 | 要点 |
|---|---|---|---|
| S1 | 59 = 53 static + 5 human + 1 void | **PASS** | 从 `res59.json` 独立重算 |
| S2 | 54 核侧（P1-A）+ 5 渲染侧（P1-B）= 59 | **PASS** | 按 ID 前缀独立分侧 |
| S3 | brief §3.1 43 + §3.2 11 = 54 核侧（§3.3=5） | **PASS** | 从 `f31_rem_brief.md` 表格解析，不硬编码 |
| S4 | 53 static = 54 核侧 − A-020（human） | **PASS** | A-020 在 human 集 |
| S5 | candidates 53 条、ID 唯一 | **PASS** | — |
| S6 | candidates ID 集 == res59.static ID 集 | **PASS** | 对称差 = ∅ |
| S7 | candidates ID 集 == brief 核侧 ID 集 − A-020 | **PASS** | 对称差 = ∅ |
| S8 | 53 条 status 全为 `candidate_static` | **PASS** | needs_human 0 / invalid 0 |
| S9 | **53/53 可寻址**（file:line 或路径存在） | **PASS** | missing 0 / kind 不匹配 0 / 行号不可解析 0 |
| S10 | **53/53 位于 `opencode/**`**（逐个路径前缀） | **PASS** | outside = 0（不采信上游 `all_53_under_opencode_baseline`） |
| S11 | 4 项构建输入锚点可解析（行号 + token） | **PASS** | `build.ts:26` / `opencode/package.json:95` / `core/package.json:93` / `code-mode.ts:4` |
| S12 | 16 项「静态无暴露」独立复核：`modules/**` 代码级 import = 0 | **PASS** | 扫描 948 个代码文件，hits = 0 |
| S13 | 53 条处置约束（`register_no_action` + `opencode/**`） | **PASS** | bad = 0 |
| S14 | **对象 mtime / 递归指纹 / git status 摘要 T0→T1 无变化** | **PASS**（final 轮） | 53 对象 + git 摘要一致；证明核验窗口内 `opencode/**` 零写 |

### 3.2 计数三源（详见 `counts_check.json`）

| 源 | 计数 |
|---|---|
| `res59.json`（59 行明细） | 59 = static **53** + human **5** + void **1**；kernel(P1-A) **54** + renderer(P1-B) **5** |
| `candidates.json`（53 条登记） | static **53**；范围内 needs_human 0 / invalid 0 |
| `f31_rem_brief.md` | §3.1 **43** + §3.2 **11** = 核侧 **54**；§3.3 渲染侧 **5** |

**差异（0 处计数错误，3 处口径/路径差异，逐条解释）**：

| # | 差异 | 事实（本叶独立核验） | 影响 |
|---|---|---|---|
| D1 | 上游 basis 写 `script/build.ts` | 实际文件 = `opencode/packages/opencode/script/build.ts`（`opencode/script/build.ts` 不存在） | 仅路径简写；锚点 L26/L28 与所述一致，判定不变 |
| D2 | brief §5.1「保留登记 58 项」与 53 口径不同 | 58 = 53 static + 5 执行批（A-020 + B-082 + B-086 + B-089 + B-098）；B-091 另 1 项升 R，58+1=59 | 非计数错误；**58 不可当作 static 数** |
| D3 | `CodeToolsService.ts` 行数 1499 vs 1500 | bytes=58474、`claude`(cs)=33 与 res59 一致；差异仅「末行换行 +1」口径 | 该项属 human 5 项（B-091），不在 53 内 |

### 3.3 53 条分组（逐项见 `disposition.json`）

| 判据组 | 条数 | 含义 |
|---|---|---|
| `build_input`（活动构建输入 / 工作区依赖） | **4** | A-065 / A-094 / A-075 / A-068 —— 不可删 |
| `no_exposure`（代码级静态无暴露） | **16** | 6 个非活跃包 + 10 个 protocol groups 文件 —— 保留 |
| `baseline`（§4.2 基线内，域外文档/演示物/品牌/非活跃包） | **33** | 保留登记、无动作 |
| **合计** | **53** | `register_no_action` 53 |

### 3.4 F40 跑次（证据索引）

| 轮次 | run_id | 状态 | wall | 证据 |
|---|---|---|---|---|
| RED（红先证 5/5） | `20261112T235802Z_40784` | **PASS** | 0.551s | `f40_red/**` |
| T0 快照 | `20261112T235809Z_25796` | **PASS** | 0.548s | `f40_t0/**` + `mtime_snapshot_t0.json` |
| GREEN（13 检查） | `20261113T000256Z_21304` | **PASS** | 0.551s | `f40_green/**` + `green_result.json` |
| FINAL（14 检查 + T0/T1 比对） | `20261113T000301Z_27464` | **PASS** | 1.063s | `f40_final/**` + `mtime_snapshot_t1.json` + `final_result.json` |

> 复算命令见 `selfcheck.md §四`（逐字）。
> 器械自检：`cmd.json` 有 argv、`stdout.log` 有 `CHECK n ... PASS` / `RED_CAPTURED` 行、`orphans=[]`、`CREATE_NO_WINDOW`、资源远低于阈值。

---

## 四、三值（本叶 / CP6 / f31）

| 对象 | 三值 | 说明 |
|---|---|---|
| **本叶交付（执行级）** | **已闭合** | 53/53 可寻址、53/53 禁写面、三源计数一致、处置表与人类门材料齐备、F40 两跑 + final 齐 |
| **CP6** | **未闭合** | 53 项仅登记为静态可关候选；G1/G2「关闭或人类显式接受」未发生；5 项 human 待裁；1 项 void 归因待确认；batch2 运行期冒烟（非 59 项）未做 |
| **f31** | **未闭合** | 支线审计闭合（C-f31-1~8）≠ f31 全闭合；本叶不宣称 |

> 本叶「执行级已闭合」**只**指本任务包（收口材料）交付完整，**不向上传递为 CP6 / f31 闭合**。

---

## 五、人类选择题（材料索引，不代裁）

**范围外 5 项**（不属 53；证据与 2–4 选项详见 `human_items.md`）：

| # | ID | 对象 | 待决 |
|---|---|---|---|
| H1 | `P1-A-020` | `opencode/dist_backup_20260925/` | ①保留 ②授权删除（G-f31-1 + §4.2 授权） |
| H2 | `P1-B-086` | `PermissionModeDisplay.tsx` | ①保留 ②授权删除（G-f31-1 + cherry 写面 + G-f31-3） |
| H3 | `P1-B-089` | `EurekaQuickStartButton.tsx` | ①保留 ②授权删除（同上） |
| H4 | `P1-B-098` | `UpdateAppButton.tsx` | ①保留 ②授权删除（同上） |
| H5 | `P1-B-091` | `CodeToolsService.ts` claude 残余 | SD-2：**A 继续退役 / B 接受残余（推荐）/ C 分阶段 / D 解红线彻底删** |

**53 项**（本报告主体）：人类动作 = **CP6 G2 聚合接受**（一次性），不是 53 次逐项裁决。选项见 `human_items.md §一`（①接受为「保留/无动作」静态处置 ②不接受并要求重审具体项）。

> 本叶只把选项、代价、证据摊平；**不预判人类选择、不代签**。

---

## 六、残余风险与缺口

| # | 风险 / 缺口 | 影响 | 处置 |
|---|---|---|---|
| R1 | 「无动作」依赖 `§4.2 opencode 基线零改动` 仍有效 | 若人类重开 §4.2（如授权删备份目录），同类项须重评并逐项过 G-f31-1 | 已登记；本表**不构成删除授权** |
| R2 | 「静态无暴露」仅就**代码级**引用成立 | 存在 1 处**文档级** `contract_ref`（`modules/模块i_EurekaProkaryon/wire/MANIFEST.json:205,216` → `groups/` 目录）；桥/适配器未来新增 import 会改变判定 | 已登记；不改变当前结论 |
| R3 | 构建输入判定绑定具体声明位置（行号） | 上游升级/重构可能移动锚点 | 锚点已逐条写明行号，便于重评 |
| R4 | `P1-A-015`（`artifacts/`）/ `P1-A-057`（`sdks/`）「域外」为既有口径 | 本叶未新裁其去留 | 保留登记；如需删除另走授权 |
| R5 | **技术可关 ≠ CP6 已关** | G1/G2 仍需人类 | 本叶不闭合、不签收 |
| R6 | `P1-B-082` void 归因无留痕 | 记录项，非裁决 | 主线程确认是否记为「已消解」 |
| R7 | batch2 运行期冒烟未做（**非 59 项**） | CP6 live 门单列 | 不冲抵任何 59 项 |

---

## 七、不宣称

- **不宣称** CP6 闭合；**不宣称** f31 闭合；**不宣称** P1 67 整体闭合；**不宣称** S5 闭合。
- **不接受**人类签收；**接受 ≠ 闭合**；**技术可关 ≠ 签收**；**执行级已闭合（本叶材料）≠ 支线闭合**。
- 已修对象实体 = 0；产品代码改动 = 0；`opencode/**` 写操作 = 0；删除/移动动作 = 0。
- 本报告**不构成**对 `opencode/**`（或任何禁写面）的删除/修改授权。
