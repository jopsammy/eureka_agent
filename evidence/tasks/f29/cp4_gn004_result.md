# f29 CP4 · GN-004 独立审查结果（持久化记录）

> **审查者**：GN-004（真实子代理；`task_id = ses_e6181a8f5ffetEfXBQ87oCp3Ox`）
> **审查时间**：2026-11-03 07:05–07:15（+08:00）
> **审查对象**：`test_reports/f29/cp4_review_package.md`（取证时点 sha256 `271ce13e6ddca93dcf7299bdb425fcd70118b0ef1e197c24d74dbf65604d8217`，18296 bytes）
> **审查类型**：T2/T3 检查点复核（CP4 = `[V] V2b + W4 收口`）
> **记录方式**：正文为 GN-004 返回结论的结构化归档（结论、A1–A12、B/W/O/H、未验证项逐项保留）；持久化 = 执行叶，**结论不由执行叶改写**。
> **本轮约束**：GN-004 只读；未改 `public/`、cherry、cp4 包、既有证据文件、`.eureka/rules`、`.trae/rules`、`AGENTS.md`。

## 0. 一句话结论

**CP4 证据链 A1–A12 全部通过、无造假/无恒真判据；但 CP4 不得收口** —— **人类收口裁决未发生**（§4.4-8），且 **WP5 对 WP2 的严格依赖在锚点上未满足/未显式重划（B-1）**。**CP4 三值建议 = `未闭合`**。

## 1. A1–A12 逐条结论

| # | 断言 | 结论 | 关键证据 |
|---|---|---|---|
| A1 | 24 格无空格 | 通过 | `wp5_scenario_matrix.md` 24 行；复算 `^\| \d\d \|`=24、`\| N/A \|`=8；§二 明载 24/16/8/0 |
| A2 | 轴覆盖 2×2×2×3=24 | 通过 | 三份 channelB 合并 cell id = 01..24 无缺 |
| A3 | 通道 B 逐格全 true | 通过 | 三份 `summary.cells[*].verdict` 全 `PASS`；`checks` 无 false；`machinery=PASS`；`dom_hits={root_inputs:1, apply_buttons:1}` |
| A4 | 红先证非恒真 | 通过 | 三份 redgreen：`criteria_count` 7/7/3，逐条 `red=AssertionError`、`green=PASS`；`not_red=[]`、`not_green=[]` |
| A5 | 器械自检成立 | 通过（附口径） | 三份 machinery `checks` 6/6 true；owners 非空（5194/9354/23354/4096/8770）；DOM 命中 1/1。**口径**：checks 是「端口有 owner」，非「PID 等于固定值」；shared owners 前后一致 4096=34132、8770=12320 |
| A6 | mask < compat 方向 | 通过 | 224<735、85<595、224<735、85<595（四组） |
| A7 | dual spawn 有 markers | 通过 | `states[dual_projection].spawn.record.maskEnvKeys` 含三项 |
| A8 | compat 保留 instructions | 通过 | `states[compat].config.instructions=[".opencode/rules/*.md"]`；restore 同 |
| A9 | invalid fail-closed | 通过 | `schemaErrors=["migration/mode: 'migrated' was expected"]`；maskEnvKeys 含 `OPENCODE_DISABLE_PROJECT_CONFIG`；instructions=null |
| A10 | 消费侧非恒真 | 通过 | 文件 8/4/5/5；**独立复跑** env green 8、red 4、fallback green 5、red 5；全量 37/17/45 全绿 |
| A11 | V2b 有人类裁决记录 | 通过（附映射） | `spec.md §13.1` 载「已批准（2026-11-02，人类 S4，24 格冻结）」；人类原文=「批准当前 24 格」；「V2b 已批准」为锚点解释（非人类逐字） |
| A12 | 本包三值无越级 | 通过 | package/checklist/note 三处均 `CP4 = 未闭合` |

**§4.4 八点扫描**：1/2/3/4/5/6/7 未触发；**8 触发（阻断）**=人类收口裁决缺失。

## 2. CP4 三值建议

| 项 | 三值 | 依据 |
|---|---|---|
| `[V] V2b` | `已闭合` | `spec.md §13.1` + 人类 S4 |
| FC5 | `已闭合` | `checklist §十八` |
| WP4 / FC4 | `已闭合` | `checklist §十七/§十九` |
| WP5 | `已闭合`（条件性，见 B-1） | `checklist §十八/§21.3` |
| **CP4** | **`未闭合`** | 人类收口未发生（§4.4-8）+ B-1 依赖口径未解决 |

## 3. 阻断项

### B-1（SC-2 顺序约束）· WP5 严格依赖 WP2 的口径未闭合

- **锚点原文**：`topology.md:140/159/201`（`{WP2,WP4}→WP5` 严格依赖、阻断性门禁）、`tasks.md:57`（WP5 依赖 WP2, WP4）。
- **事实**：WP4 已闭合；**WP2/FC2 仍 `未闭合`**（`checklist §二十二`、`note §21.2`）。`checklist §十二` 明示 13–20 的迁移产物由夹具预置，但 §十八把 FC5 升为 `已闭合` 时未显式重划该严格边。
- **处理二选一**：**(a)** 显式重划（WP5 的 WP2 前置 = 选择面/契约产出，迁移执行产物由夹具替代）并落锚；**(b)** WP5/FC5 回退 `未闭合` 待 WP2 前置满足。
- **边界**：不得把 WP2 case-2 行为红本身并入 CP4。

### B-2（§4.4-8）· 人类收口裁决缺失

- CP4 为 `[V]` 双重闸门；GN-004 只完成第一闸；人类裁决前 CP4 必须保持 `未闭合`。

## 4. 警示项（可放行但须登记/修正）

| # | 项 | 建议 |
|---|---|---|
| W-1 | 主台账过期（`tasks.md §四` WP2/WP4/WP5 仍「未开始/待回填」；v7/v9/v12 未记 WP4 task_id） | 收口前追加台账更正（状态 + actual agent id/缺失说明 + 第二落点） |
| W-2 | 24 格通道 B = manifest/resolver 层 + 夹具，非真实 masked kernel 逐格端到端（§十二 已披露，但 CP4 包 §三 未列） | 在 CP4 包 §三补边界；如人类要求，补 01/03/13/15 代表格真实 mask kernel 复跑 |
| W-3 | guardian 只读工程根 `settings.json`，无全局层回退；global 格（04-06/16-18）核启动侧 mask 无对应实现 | 登记边界；如要求 global 真屏蔽，需补 guardian 全局层读取 |
| W-4 | 五态 spawn 证据（本地 02:14–02:15）早于 `opencode.eureka.json`（02:17:10）；`maskEnvKeys` 不含 `OPENCODE_CONFIG` | 若要支撑「当前 guardian 行为」，补一次五态含 `OPENCODE_CONFIG` 读回，或标注时点 |
| W-5 | 记录时点错（package 写 21:40，文件 mtime 05:43；变更档 frontmatter `进行中` 与正文 `已完成` 矛盾；21:40 在未来） | 修正为实际时点；变更档改 `已完成` |

## 5. 观察项

- O-1：`wp5_redgreen_01_08` 与 `_13_20` sha256 相同；三份 machinery sha256 相同。已核生成器为确定性采样（同一首格/同一快照），**非复制**；建议后续加 batch/timeOrigin 指纹。
- O-2：包 §1.4 把 compat `maskEnvKeys` 记为 `""（空）`，实际 JSON 为 `[]`；记法瑕疵。

## 6. 边界确认与 dual 口径

- **WP2（CP2/FC2）不并入 CP4**：package §三/§4.4-7、checklist §21.4、note §20.2 均明确；本轮 `case2_rerun_20261103/` 属 CP2 线，**未被 GN-004 采入 CP4 证据**。
- **WP9（CP3）不并入 CP4**：WP9 未启动 → CP3 `未闭合`；不阻塞 CP4，但阻塞 f29 CP6。
- **dual 只读投影**：包内明确为 **manifest 层语义**，核侧排除由 `OPENCODE_DISABLE_PROJECT_CONFIG=1` 保证；代码 `u0_eureka_settings.apply_env_markers` 只改 manifest 字段；**未误读为核侧物理屏蔽**（口径检查通过）。

## 7. 人类裁决点（GN-004 不代替）

| # | 裁决点 | 选项 |
|---|---|---|
| H-1 | B-1 依赖口径 | A 显式重划；B WP5/FC5 回退未闭合；C 暂不处置、CP4 保持未闭合 |
| H-2 | CP4 收口 | A B-1 按 A 重划后批准收口；B 先补 W-1/W-5 再裁；C 暂不收口 |
| H-3 | 证据强度（manifest 组合 vs 真实 kernel 复跑） | A 接受组合证据（登记 W-2/W-3）；B 补 4 代表格；C 全 16 格 |
| H-4 | 全局层启动侧盲区 | A 接受为已登记边界；B 要求补 guardian 全局层 |
| H-5 | 文书前置（W-1/W-5） | A 先修后裁；B 并行、收口后补 |

## 8. 未独立验证项（GN-004 明示）

1. 人类 CP4 收口裁决（本审查时点不存在）；2. B-1 是否可重划（需 owner/人类）；3. 「核侧未改源码」仅有文件系统辅助证据（仓库无提交，git diff 不可用）；4. 「桥 8770 / 人类 23333 未触」——证据文件只有 precheck 快照，无 post 字段；5. IN-02 修复后当前 guardian 行为（五态早于 opencode.eureka.json，且不记 OPENCODE_CONFIG）；6. 24 格真实 masked kernel 端到端；7. 全局层 mask 核启动侧生效；8. WP4 红先证 5/4 例未逐条复跑（仅读证据 + 全量绿）；9. 人类 S4 原文「V2b」为锚点映射。

## 9. GN-004 复算摘要

- **sha256 19/19 全命中**（§1.5 表）；cp4 包自身 sha256 `271ce13e…8217`。
- 24 格计数 = 24；N/A = 8。
- spawn 五态：mask/dual/compat/invalid/restore 与包内 §1.4 一致（compat/restore instructions 恢复、invalid fail-closed）。
- 消费侧：8/4/5/5；独立复跑全绿；全量 settings 37 / mask 17 / guardian 45 全绿。
- 通道 B：三批各 8 格全 PASS、machinery/red_first PASS、dom_hits 1/1。

## 10. 执行叶处置（handle_gn004 结果）

| 项 | 处置 |
|---|---|
| GN-004 结论 | A1–A12 通过；**CP4 = `未闭合`**；阻断 = B-1（依赖口径，需人类裁）+ B-2（人类收口未发生） |
| handle 逻辑 | 阻断项**不可由执行叶自行修正**（B-1 属拓扑/依赖口径、B-2 属人类门）→ **保持 CP4 `未闭合`**，登记 B-1/B-2 呈人类；不重跑 GN-004 试图翻绿 |
| 警示项 | W-1~W-5 登记；W-1/W-5 待人类裁 H-5 后修正；W-2/W-3 待 H-3/H-4；W-4 待补证 |
| 越级声明 | **不宣称 CP4 闭合、不宣称 W4 收口、不宣称 f29 闭合** |
| 回退点 | 删除本文件 + 本轮 case 证据目录即可回退（不改既有证据与 cp4 包） |
