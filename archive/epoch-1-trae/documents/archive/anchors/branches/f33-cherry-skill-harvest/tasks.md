# f33 tasks —— 执行计划与台账

> 引用：[test_reports/f33/05_execution_plan.md](file:///d:/eureka_agent/test_reports/f33/05_execution_plan.md)（B0-B5 批次定义 / 闭合判据 / 回退锚）
> 状态更新：2026-10-19（B0/B1 批 → 同日 B2 删除批（G1~G5）+ B4 对账收口；G6 登记不执行）

## 一、任务清单

| Task | 批次 | 内容 | 状态 | 闭合判据（摘要） |
|------|------|------|------|-----------------|
| T-B0 | 分析批 | 全面盘点 + 评估矩阵 + 转化方案 + 切净清单 + 执行计划（只读） | **已闭合**（2026-10-19） | `test_reports/f33/` 6 文件 + 4 manifest 在位；计数复算 95/102/25/25 ✅ |
| T-B1 | 转化批 | 3 件转化落地 `.opencode/skills/`（demand-first-review / code-review / react-best-practices） | **已闭合**（2026-10-19，待 GN-004 复核可选） | 见 §三 检查清单全绿（frontmatter/残留扫描/结构对齐/红先证） |
| T-B2 | 主体删除批 | cherry v1.9 `.claude/skills`(10) + `.agents/skills`(85) 删除（G1） | **已完成**（2026-10-19；人类批准 B2~B4 + G-f31-3 通告已发） | D 集合 = 95（G1）+ 3（G2）= 98 逐步复核 ✅；回退 = `git restore` 精确路径 |
| T-B3 | 引用面清理批 | scripts×3（G2）/ package.json（G3）/ ci.yml + CLAUDE.md + prepare-release.yml + PR 模板（G4）/ .gitignore（G5） | **已完成**（2026-10-19，与 B2 同批执行） | 残留检索 0（scripts/.github/CLAUDE.md/package.json/.gitignore）✅ |
| T-B4 | 产品面孤儿批 | `resources/skills`(19) + `cherry-assistant/.claude`(5) 删除 | **登记·不执行**（2026-10-19 人类指令：独立批另议） | 另批：D 集合 = 24；引用扫描 0；打包核对 |
| T-B5 | 对账收口批 | 复算 + f31 C02-005 回写 + tasks 回填；**GN-004 独立审查（已完成：警示放行）**；人类终裁 | **已闭合（H1 人类 2026-10-21 批准）**（复算/回写/回填 ✅ + GN-004 警示放行 ✅） | 三方对账一致 ✅；f31 联动登记在案 ✅；GN-004 J1~J3 已修补 ✅；G6/D1/D2/D7 残余登记 |

## 二、Subagent 调度台账（rules-0 §四-11）

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---------|-------|---------------|---------|-----------------|---------|-----------|------|
| T-B0 分析批 | — | 主线程拉起之分析子代理（非独立再委派） | `test_reports/f33/**`（6 文件 + 4 manifest） | **缺失**（执行者 = 本支线子代理自身，不能自视 task_id；按 rules-7 由主线程回填） | `test_reports/f33/README.md` | 无（只读批，零风险） | 已完成 |
| T-B1 转化批 | — | 同会话实施（主线程拉起；未再委派 subagent） | `.opencode/skills/{demand-first-review,code-review,react-best-practices}/**` + 自检产物 | **缺失**（同上：子代理自身；主线程回填） | 本 tasks.md + `test_reports/f33/batch_1/s0401_gate_record.md` | 删除新增目录（无覆盖面） | 已完成（自检全绿） |
| T-B2 主体删除批 | — | 同会话实施（未再委派；破坏性批已授权 + 快照先行 + 防卡切分） | cherry v1.9 G1 D=95 + G2 D=3；快照/回退纪要 + 闸门纪要（gate_record.md） | **缺失**（同上：子代理自身；主线程回填） | `test_reports/f33/batch_2/delete_log.txt` | `git restore` 精确路径（禁整树） | 已完成（复核通过） |
| T-B3 引用面批 | — | 同会话实施 | 6 文件编辑（package.json/ci.yml/CLAUDE.md/prepare-release.yml/PR 模板/.gitignore） | **缺失**（同上：子代理自身；主线程回填） | `batch_2/after_status.txt` + `rescan_output.txt` | `batch_2/snapshot/` 字节快照（package.json 为在产 M 件） | 已完成 |
| T-B4 产品面批 | — | — | 登记（不执行） | — | 本 tasks.md | — | 登记·另批（人类指令 2026-10-19） |
| T-B5 收口批 | — | **GN-004**（独立审查，已闭环） | GN-004 报告（警示放行 + J1~J3）；f31 C02-005 回写 + 对账结论 + 收口报告 | **`ses_ead3c3145ffefwoB59Jdf4zp0Y`**（task 工具返回结果逐字抄录；source = task 工具返回 `<task id=...>`） | f31 `ledger/cleanup_list.md` + `test_reports/f33/closeout.md` | — | 已完成（警示放行；J1~J3 已修补） |

> 说明：B0/B1 未再向下委派（单会话连续执行，产出均可复算，符合「净收益」准入）；B2-B4 执行方式（内联/委派）在启动前按 §4.16 规则 3 逐点评估。

## 三、B1 检查清单（完成态）

- [x] 3 件目录在位：`.opencode/skills/demand-first-review/`、`code-review/`（SKILL.md + references×6）、`react-best-practices/`（SKILL.md + rules×48）
- [x] frontmatter 合规（quick_validate.py 三件全绿）
- [x] 残留扫描零硬命中（自建扫描器 + 红先证 + 器械自检，输出见 `test_reports/f33/batch_1/`）
- [x] description ≤1024（三件实测字符数见自检输出）
- [x] 命名冲突复算 = 0（对照既有 29 项）
- [x] 既有 29 项零触碰（本批前后无改动）
- [x] 变更档在案（`.trae/documents/20261019_模块0_上游技能转化批.md`）

## 四、未闭合项与接续入口

- **已闭合（2026-10-21）**：H1 人类终裁批准；T-B5 闭合。**收口后残余**：T-B4 产品面孤儿 = **登记·另批**；D1（v2 副本，已随 f31 T6-A 客体删除——重述见 closeout）/D2（M4 形态）/D7（f24 协调）待后续批。
- **已完成面（2026-10-19）**：B2 主体删除（G1 95 + G2 3）；B3 引用面（G3~G5，6 文件）；B4 对账（残留=0 / D=98 / f31 C02-005 回写）；**T-B5 GN-004（警示放行 `ses_ead3c3145ffefwoB59Jdf4zp0Y`）+ J1~J3 修补 + 收口报告（closeout.md）**。
- GN-004 处置记录（handle 流）：结论 = **警示放行**（无阻断）；J1 台账字段 → 已按三式补注（本表）；J2 B2 闸门留痕 → 已补 `batch_2/gate_record.md`；J3 跨线交叉登记 → 已补（closeout.md §五 + batch_2 README）；观察项已择要修补（waiver 补录 / 计数口径 / checkbox / 措辞），未修补者以观察记录留存（closeout.md §六）。
- 接续入口：①人类终裁（本支线闭合闸门）；②如裁 G6/产品面 → 按 04_cut_list G6 独立批启动（前置：人类确认）；③D1 重述（v2 客体现状）待人类知悉裁决。
- 回退纪要：删除件 = `git restore -- <精确路径>`（HEAD `da22fb7973`；**禁整树 checkout**——防误还原 S1 遗留 21 件在产 D 面）；编辑件 = `test_reports/f33/batch_2/snapshot/` 字节级回拷（package.json 为在产 M 件，不可 git-restore）。
