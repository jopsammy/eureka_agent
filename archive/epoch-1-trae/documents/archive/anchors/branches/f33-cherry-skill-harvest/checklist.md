# f33 checklist —— 每批判据

> 对应 tasks.md 的 T-B0~T-B5；详细口径 = [05_execution_plan.md](file:///d:/eureka_agent/test_reports/f33/05_execution_plan.md)。

## B0 分析批（已完成 ✅）

- [x] `test_reports/f33/` 6 文件在位（README + 01~05）
- [x] manifest 计数复算：95 / 102 / 25 / 25（`git ls-files` 实测）
- [x] 零写 cherry / 零写 `.opencode`（只读批纪律）

## B1 转化批（已完成 ✅，证据 `test_reports/f33/batch_1/`）

- [x] s0401 写前闸门判定（记录在案，T1/T2/T3 = ALLOWED 附条件）
- [x] 3 件目标目录在位；结构对齐既有 29 项（SKILL.md + 可选子目录）
- [x] frontmatter：name==目录名 / kebab / description ≤1024 / 无尖括号（quick_validate 全绿）
- [x] 残留扫描：零硬命中（扫描器自检 = 红/绿两跑通过）
- [x] 命名去上游前缀（无 gh-/vercel- 残留于 name）；冲突复算 = 0
- [x] `skills:sync|skills:check|.agents/skills|.claude/skills|AskUserQuestion|$ARGUMENTS` 等硬 token 零命中
- [x] 变更档在案；tasks/note 回填完成
- [x] cherry 源侧只读（本批未改源侧任何文件）

## B2 主体删除批（已完成 ✅ 2026-10-19）

- [x] 前置：人类批准 B2~B4 + G-f31-3 协同通告已发（知会制）+ B1 完成
- [x] 快照：HEAD `da22fb7973` + before_status + 98 件 md5 清单 + 6 编辑件字节快照
- [x] 删除后 D 集合 == 预期：G1 95（.agents 85 + .claude 10）+ G2 3 = 98（逐步复核）
- [x] 无预期外文件变动（scripts 在产 2 M + 5 新增件零触碰；空壳父目录 `.claude`/`.agents` 同批清理）
- [x] 回退演练命令在案（逐路径 `git restore`；禁整树）

## B3 引用面清理批（已完成 ✅ 同日并入 B2 执行）

- [x] package.json（2 删 + 链尾改；JSON 有效性复核通过）
- [x] ci.yml（Skills Check 步骤删）/ prepare-release.yml（L40 删）/ PR 模板（L57 链接改）/ CLAUDE.md（L20/L36 两句改）/ .gitignore（2 行删）
- [x] 残留检索 = 0（限定 scripts/.github/CLAUDE.md/package.json/.gitignore；并以 pre-edit 快照做判据「能红」自证）
- [x] `ci:basic-check` 字符串不再含 skills ✅

## B4 产品面孤儿批（登记·不执行 ⏸）

- [~] 2026-10-19 人类指令：G6 **登记不执行**（独立批另议）
- [ ] （另批）D 集合 = 24；引用扫描 0；打包核对；agent.json `skills` 元数据悬挂观察项

## B5 对账收口批（已完成 ✅ / H1 已批准）

- [x] f31 C02-005 回写（已执行 + 执行回执 + 证据指针）
- [x] 三方对账：预期清单 / git 实测（D=98）/ 抽取记录一致
- [x] GN-004 独立审查 = 警示放行（`ses_ead3c3145ffefwoB59Jdf4zp0Y`；J1~J3 已修补）
- [x] 人类闭合裁决 = **已批准（2026-10-21）**
- [x] tasks/checklist/note 回填完成
