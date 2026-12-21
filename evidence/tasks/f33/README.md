# f33 上游技能清收支线 · 产出索引

> 2026-10-19 · 分析批（只读）+ B1 转化批 + B2 删除批（G1~G5）+ B4 对账收口｜依据：人类 2026-10-18 裁决（切掉上游技能 / 独立支线 / 转化落地 `.opencode/skills`）+ 2026-10-19 批准 B2~B4
> 批界：01-05 = 分析批（只读）；`batch_1/` = B1 转化；`batch_2/` = B2 删除（G1~G5）+ B4 对账；G6 产品面 = 登记不执行。

## 产出清单

| 文件 | 内容 |
|---|---|
| [01_inventory.md](01_inventory.md) | 全面盘点：两个 cherry 副本技能面（95 / 102 跟踪件）+ 机制脚本 + 引用面 + 产品面孤儿资源（25/副本）+ 关联 S1 残留 |
| [02_eval_matrix.md](02_eval_matrix.md) | 逐件评估矩阵（15 件：①1 / ②3 / ③11）+ 重点件摘要 + 命名冲突检查（对照既有 29 项） |
| [03_conversion_plan.md](03_conversion_plan.md) | 转化方案：源版本选择（v2 为准）、映射表 M1-M4、改写原则（工具名映射/裁剪/语义保真）、draft 结构、B1 闭合判据 |
| [04_cut_list.md](04_cut_list.md) | 切净清单 G1-G7（转化后删 / 直接删）+ 执行序 + 风险表 R1-R9 |
| [05_execution_plan.md](05_execution_plan.md) | 执行计划：前置条件 P1-P5、批次 B0-B5（闭合判据 / 回退锚）、回退锚总表、待决点 D1-D7 |
| [batch_1/README.md](batch_1/README.md) | **B1 转化批记录**：3 件落地（demand-first-review / code-review / react-best-practices，57 文件）+ s0401 判定 + 自检输出（scan/validate/structure/diffs） |
| [batch_2/README.md](batch_2/README.md) | **B2 删除批记录（G1~G5）+ B4 对账**：D=98、残留=0、f31 C02-005 回写、快照/回退锚 |
| manifest / head 证据 | `manifest_v19_tracked.txt`(95) / `manifest_v2_tracked.txt`(102) / `manifest_v19|v2_runtime_resources.txt`(25) / `v19_head.txt` / `v2_head.txt` |

> 立案档：`.trae/specs/f33-cherry-skill-harvest/`（spec/tasks/checklist/note）；变更档：`.trae/documents/20261019_模块0_上游技能转化批.md`（已完成）。

## 核心结论（速览）

1. **盘点总数**：主对象 cherry-studio-v1.9 = **95 跟踪件**（`.agents/skills` 85 + `.claude/skills` 10）；参照副本 cherry-studio v2.0.0-rc.4 = **102 件**（90+12，多 2 技）；配套基建 = scripts×3 + package.json 2 命令 + ci.yml 1 步 + 4 引用面文件 + .gitignore 2 行；产品面孤儿资源 = 25/副本（删除对象 24）。
2. **评估**：① 可直接用 = `demand-first-review`；② 需改造 = `gh-pr-review`→`code-review`、`vercel-react-best-practices`→`react-best-practices`、`cherry-electron-dev`（低优先/族册增补）；③ 弃用 = 其余 11 件（gh-create-pr / gh-create-issue / cherry-pr-test / prepare-release / create-skill / find-skills / skill-creator〔已吸收〕/ cherry-assistant 4 件）。
3. **转化源以 v2 副本为准**（超集且更新）；目标全部落 `.opencode/skills/<name>`，与既有 29 项零命名冲突。
4. **切净 = 分组执行**（G1 转化后删 / G2-G5 直接删 / G6 产品面独立批 / G7 v2 副本待决）；回退锚 = cherry HEAD（`git restore` 精确路径）。
5. **待决 D1-D7**：v2 副本归属、M4 形态、G6 并入、引用面深度、命名、授权登记落点、f24 协调时机。
6. **B1 已执行（2026-10-19）**：3 件转化落地（57 文件）——`demand-first-review`（直移）/ `code-review`（gh-pr-review 改造）/ `react-best-practices`（62→48 裁剪）；自检全绿（红先证扫描 0 硬命中 / quick_validate 3×通过 / 结构对齐）。
7. **B2 已执行（2026-10-19，人类批准 G1~G5）**：G1 `.agents/skills`(85)+`.claude/skills`(10) 删除；G2 scripts×3；G3~G5 引用面 6 文件清理；复算 D=98、残留=0；f31 C02-005 回写「已执行」。G6 产品面 = 登记不执行；GN-004 + 人类终裁待启动。
