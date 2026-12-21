# f33 note —— 上游技能清收（cherry 技能面）

> 支线 note（长程分析中间锚点，rules-5）｜创建 2026-10-19

## (1) 工程过程

1. **2026-10-19 分析批（只读）**：全面盘点两副本技能面（v1.9 = 95 跟踪件；v2 副本 = 102 件）；逐件评估矩阵（15 件：①1/②3/③11）；转化方案（M1-M4）；切净清单（G1-G7）；执行计划（B0-B5）。产出 → `test_reports/f33/**`。
2. **2026-10-19 立案档**：spec/tasks/checklist/note 四件（本目录）。
3. **2026-10-19 B1 转化批**：s0401 闸门判定 → 3 件转化落地 `.opencode/skills/`（demand-first-review / code-review / react-best-practices）→ 自检全绿（详见 `test_reports/f33/batch_1/`）。
4. **2026-10-19 B2 删除批（G1~G5）+ B4 对账**：D=98（集合相等）/ 残留=0 / f31 C02-005 回写 / 协同通告（G-f31-3）已发（详见 `batch_2/`）。
5. **2026-10-19 T-B5：GN-004 审查（本段）**：自行发起 → 结论 = **警示放行**（无阻断；J1~J3 + 观察项）；修补：J1 台账补填（GN-004 task_id 逐字回填）/ J2 闸门纪要补件 / J3 交叉登记补录；收口报告 → `test_reports/f33/closeout.md`。

## (2) 交接状态

- **已闭合**：B0 / B1 / B2 / B3 / B4；**T-B5 = 已闭合（H1 人类 2026-10-21 批准）**（GN-004 警示放行 + J1~J3 修补）；
- **收口后残余**：T-B4 产品面孤儿 = 登记·另批（2026-10-19 人类指令）；D1/D2/D7 见下；
- **已完成（2026-10-19）**：B2 主体删除（G1 95 + G2 3，D=98）/ B3 引用面（G3~G5，6 文件）/ B4 对账（残留=0，判据「能红」自证，f31 C02-005 回写）；
- **待决项**：D1 v2 副本（**客体现状更新：已随 f31 T6-A 整体删除，可逆**——重述见 closeout §五）；D2 M4（cherry-electron-dev）形态（建议族册增补，另议）；D3 G6 产品面是否并入（登记·另批）；D7 与 f24 落地协调。

## (2.5) GN-004 审查记录（handle 流：警示放行 → 记录 note）

- **结论**：警示放行（无阻断项）。审查者 task_id = `ses_ead3c3145ffefwoB59Jdf4zp0Y`（逐字回填 tasks 台账）。
- **J1（台账字段）→ 已修补**：`actual agent id` 按三式补注（T-B0~B3 = 缺失〔子代理自身，主线程回填〕；T-B5 GN-004 = 实际 ID）。
- **J2（B2 闸门留痕）→ 已修补**：补 `test_reports/f33/batch_2/gate_record.md`（授权链/快照/先列后删/回退锚）。
- **J3（跨线交叉登记）→ 已修补**：f31 T6-A 同窗删 `cherry-studio/` 全工作树（实测 7631 条；案卷 `exec_t6_cherry_route.md`）→ 补录于 batch_2 README §五 + closeout §五；D1 客体已变（重述）。
- **观察项**：已修补 4 项（waiver S5 补录 / 计数口径 8→11 / 复选框与结果段 / §七口径注）；留存 5 项（时间戳口径 / 删除命令转录未脚本化 / 编码伪影 / 05 §二措辞 / f30 行号漂移）——详见 closeout §六。

## (3) 关键决策与理由

- 转化源 = v2 副本（超集且更新；v1.9 为子集）——哈希对照在案（01 §二）；
- `code-review` 去 gh/PR/teams 路由（eureka 无远端仓/PR 流），保留单代理交互审查 + checklists/judgment-matrix/diagnosis/checklist-evolution；
- `react-best-practices` 剔 14 条 Next/SSR/RSC 专属（62→48），加 Electron+React 19 适用范围注记；
- M4 不转化（与既有 MDLT/启动体系重叠；增量=性能排查，建议族册增补——待裁）；
- **删除策略（B2）**：先列后删、逐组复核、快照先行；删除件（HEAD-洁净）走逐路径 `git restore`，在产 M 件（package.json）走字节快照回拷——**禁整树 checkout**；`.claude`/`.agents` 空壳父目录同批清理。

## (4) 未闭合项（显式）

- **人类闭合裁决 = 已批准（2026-10-21）**（T-B5 尾段；GN-004 已审查 = 警示放行且 J1~J3 已修补）；
- T-B4 产品面孤儿（G6 = `resources/skills` 19 + `cherry-assistant/.claude` 5）：登记不执行，独立批另议；
- 学习项：本次新增「在产工作树破坏性批的双回退路径」工艺（HEAD-洁净 vs 在产 M 文件）+「同窗跨线写动须实时面核查」教训，已登记于变更档经验章。

## (5) 接续入口

- 接续 GN-004：审查对象 = f33 全链产物（B1 转化件 + B2 删除面 + batch_2 证据）；
- 接续 G6（如裁执行）：04_cut_list §G6 独立批（前置：人类确认 + 打包核对）；
- 复核入口：`test_reports/f33/batch_2/`（before/after status、delete_log、rescan_output、snapshot、apply_edits.py）。
