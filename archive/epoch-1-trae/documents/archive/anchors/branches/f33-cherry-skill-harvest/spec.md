# f33 上游技能清收（cherry 技能面转化适配 + 切净）· spec（简版）

> 支线：`f33-cherry-skill-harvest`｜性质：轻量支线档（非 S5 大支线规模）｜创建：2026-10-19
> 分析件（完整证据与方案）：[test_reports/f33/](file:///d:/eureka_agent/test_reports/f33/README.md)（01 盘点 / 02 矩阵 / 03 转化方案 / 04 切净清单 / 05 执行计划）

## 一、目的

把 cherry 上游遗留技能面（`.agents/skills` + `.claude/skills`，v1.9 95 件 / v2 副本 102 件）**收干净**：
1. **转化**：将用得上者按 opencode 规范改造落地 `.opencode/skills/`；
2. **切净**：cherry 仓内上游技能遗留删除（B2-B4，另批、须人类确认 + 协同）；
3. 裁决依据（2026-10-18 人类，逐字）：「原有上游的skill应该切掉……独立立起支线，继续分析……用不上的就删，用得上就转化。然后落地直接是.opencode\skills」

## 二、范围

| 在 | 不在 |
|---|---|
| `.opencode/skills/` 新增转化件（B1） | cherry 本体删除（B2-B4，另批） |
| `.trae/specs/f33-cherry-skill-harvest/**`、`.trae/documents/**` 留痕 | v2 副本 `cherry-studio/` 技能面（D1 待决） |
| 分析/自检证据 `test_reports/f33/**` | G6 产品面孤儿资源（D3 待决） |

## 三、不变量（硬约束）

1. **只转化用得上者**：转化件必来自评估矩阵 ①/② 类（demand-first-review / code-review / react-best-practices）；③ 类不转化；
2. **切净不留遗**（B2-B4 判据）：切后 cherry 树内技能相关跟踪文件 = 0、引用面（scripts/package.json/ci/CLAUDE.md）零残留（执行批适用）；
3. **description ≤1024**（f31 C02-028 教训）且 frontmatter 合规（name==目录名、kebab-case、无尖括号）；
4. **落地位置唯一 = `.opencode/skills/<name>`**（扁平，SKILL.md + 可选 references/rules）；
5. **命名去上游前缀**（D5）：`code-review`（非 gh-pr-review）、`react-best-practices`（非 vercel-react-best-practices）；
6. **cherry 只读**（B1 批）：转化抽取不修改源侧任何文件；
7. **既有 29 项零触碰**：不覆盖、不改名、不移动。

## 四、闭合判据（支线级）

- [x] B1：3 件转化件在位 + 自检全绿（frontmatter / 残留扫描 / 结构对齐 / description 复核）；
- [x] B2-B4：切净 D 集合 = 预期（98 / 引用面；G6 登记不执行）+ 残留检索 = 0；人类批准 + G-f31-3 协同通告已发；
- [x] B5：f31 C02-005 回写 ✅ + GN-004 独立审查 ✅（警示放行 + J1~J3 修补）+ 人类闭合裁决（**已批准，2026-10-21**）；
- [x] 留痕：变更档（rules-6）+ tasks/checklist/note 三段交接完整。

> 勾选更新（2026-10-19，GN-004 观察③修补）：B1/B2-B4/留痕 = 已完成；B5 中「人类闭合裁决」为唯一未闭合段。
>
> **H1 闭合（2026-10-21）**：人类批准 f33 闭合。G6（24 件）/D1/D2/D7 为收口后残余登记，不阻塞闭合；G6 如后续要切，另立独立批。

## 五、写面红线

- 禁碰：`public/**`、`.anchors/**`、`.trae/rules/**`、根 `AGENTS.md`、`.opencode/skills/` 既有 29 项（只读对照）、cherry 源侧任何文件（B1 期）；
- 破坏性动作（cherry 删除）一律另批 + 逐项闸门（`ec7_action_gate`）+ 人类确认；
- 一切新增写盘先过 s0401 判定（B1 判定记录 → `test_reports/f33/batch_1/s0401_gate_record.md`）。

## 六、批次引用

任务分解与执行计划 = [tasks.md](tasks.md)；每批判据 = [checklist.md](checklist.md)；执行细节 = [test_reports/f33/05_execution_plan.md](file:///d:/eureka_agent/test_reports/f33/05_execution_plan.md)（B1-B5 正文）。
