# f33 · batch_1 —— B1 转化批记录（3 件落地）

> 日期：2026-10-19｜性质：新增侧转化（不删不移；cherry 源侧只读）
> 计划依据：[03_conversion_plan.md](file:///d:/eureka_agent/test_reports/f33/03_conversion_plan.md)｜闸门：[s0401_gate_record.md](s0401_gate_record.md)

## 一、转化件清单

| # | 目标（`.opencode/skills/`） | 来源（cherry-studio v2 副本，只读） | 件数 | 处理方式 |
|---|------------------------------|-----------------------------------|------|---------|
| M1 | `demand-first-review/SKILL.md` | `.agents/skills/demand-first-review/SKILL.md` | 1 | 字节保真复制 + 2 处微改（bilingual description；"PR description"→"change or PR description"） |
| M2 | `code-review/`（SKILL.md + references×6） | `.agents/skills/gh-pr-review/` | 7 | SKILL.md 重写（路由去 gh/teams；`question`/`task` 映射；与 GN-004 分工）；references 五件枚举式改写 + 一件逐字复制；丢弃：pr-review / teams-review / cherry-review-guidance / agents/openai.yaml |
| M3 | `react-best-practices/`（SKILL.md + rules×48） | `.agents/skills/vercel-react-best-practices/` | 49 | SKILL.md 重写（49→48 说明/范围注记/How to Use/Removed Rules）；rules 62→48（剔 14 条 Next/SSR/RSC 专属，字节保真复制） |

合计新文件 **57**（1 + 7 + 49）。

## 二、s0401 判定

- T1 活性技能面·规范内新增 = **ALLOWED（附条件）**；T2/T3 工程交接锚点 = ALLOWED（格式合规后）。
- 条件执行情况：源侧只读 ✅（本批未写 cherry 任何文件）；零覆盖 ✅（3 目录均为新建，命名冲突复算=0）；自检 ✅（见下）；留痕 ✅（变更档 + 本目录）。

## 三、自检结果（机械校验，输出原文在案）

| 检查 | 命令/脚本 | 结果 |
|------|----------|------|
| 扫描器自检（红先证两跑） | `tools/scan_residual.py --selftest` | RED=3 命中 / GREEN=0 → **PASS**（[scan_output.txt](scan_output.txt)） |
| 残留硬 token 扫描 ×3 | `scan_residual.py scan <dir>` | demand-first-review=0；code-review=0（1 处命中已修复）；react-best-practices=0 硬命中 |
| frontmatter 合规 ×3 | `acp-skill-creator-6-1/scripts/quick_validate.py` | 3× "Skill is valid!"，exit=0（[validation_output.txt](validation_output.txt)） |
| 结构对齐 | `tools/post_checks.py` | 既有 29 + 新增 3 = 32；三件均 SKILL.md 在位；name==dir 全 True（[structure_output.txt](structure_output.txt)） |
| 源↔目标差异复核 | `tools/post_checks.py`（unified diff） | 仅枚举式改动（M1 -2+2；code-checklist -34+26；doc-checklist -2+2；judgment-matrix -29+16；diagnosis -5+5；checklist-evolution 0）（[diffs_summary.txt](diffs_summary.txt)） |
| description 长度 | quick_validate（≤1024 硬校验） | 通过 |
| 命名冲突 | 对照既有 29 项 | = 0 |

## 四、软残留登记（waived，逐条检视）

**定义**：非硬命中；属"说明性提及/范围注记"或经裁定的可接受残留。均须逐条登记（不静默）。

| # | 位置 | 内容 | 裁定 |
|---|------|------|------|
| S1 | `react-best-practices/SKILL.md`（description/正文/Removed Rules 节） | Next.js / RSC / SWR / hydration 等词 | **waive**：均为「已剔除说明」与「适用范围注记」，为改造留痕必要信息 |
| S2 | `react-best-practices/rules/bundle-barrel-imports.md` L40/L59 | "Alternative (Next.js 13.5+)" 段与 Next.js 参考链接 | **waive**：示例性内容；SKILL.md 范围注记已覆盖（"Next.js 风格示例仅示意原理"） |
| S3 | `react-best-practices/rules/bundle-defer-third-party.md` | "after hydration" 措辞 + next/dynamic 示例 | **waive**：同上（56 规则粒度改写不在本批范围；如需本地化另开小批） |
| S4 | `react-best-practices/rules/client-event-listeners.md` | useSWRSubscription 示例 | **waive**：同上 |
| S5 | 非功能性外引补录（GN-004 观察①）：`code-review/SKILL.md:6` tgfx 溯源注（经 v2 HEAD 核对为上游自带）/ `:7` GitHub-PR 移除说明；`react-best-practices/rules/` 外链 3 处（`async-dependencies.md:51`、`js-batch-dom-css.md:107`、`js-cache-function-results.md:80`） | 溯源/示例链接 | **waive**：非功能性（不构成工具调用/路径残留） |

## 五、器械自检 + 备注

- **器械自检（观测动作发生性）**：scan --selftest 的 RED 侧证明扫描器"能红"（非恒真）；GREEN 侧证明"能绿"；目标目录扫描非空（57 文件、74KB）在场的观测成立。
- **行尾注记**：新增文件均为 LF（与 cherry 源一致；既有 29 项为 CRLF）——功能无影响，如需统一可后续批量归一。
- **零触碰证据口径**：`.opencode/` 在根仓为未跟踪（`??`），无法用 git diff 作既有 29 项"零触碰"的机器证据；本批以**程序性保证**为准：本批只向 3 个新目录写入（无覆盖/无改名/无移动），结构复核显示既有 29 项仍在位、未被改动路径命中。
- **工具链注记**：本批文件操作用 Python 字节级保真（源文件含 U+2192 等非 ASCII 字符，规避 PowerShell/文本管线的编码风险）；脚本与 fixtures 见 [tools/](tools/)。
