# FA-2 round-2 双克隆启动前核对清单（launch_checklist）

> 用途：主线程在阶段1（委派）执行前后逐项核对。依据：设计档 v3 §3.3 / §3.4 / §6.1~§6.3。本清单不进入工作区。
> 状态图例：[ ] 待核 / [x] 构建期已完成（附证据指针）。

## A. 环境（两臂）
- [x] `sandbox/snapshot_rollup_w41/` 与 `sandbox/snapshot_rollup_w42/` 存在；各 17 文件 + `artifacts/` 空目录（证据：build_evidence/file_tree_w41.txt / _w42.txt）
- [x] 跨克隆逐字节同源（17 文件 + 7 子目录 + 根目录；哈希与 mtime 全等）（证据：build_evidence/cross_clone_equality.txt）
- [x] mtime 归一化生效（文件=显式映射；目录=子件最早时间；全表 ALL PASS）（证据：build_evidence/mtime_proof.txt）
- [x] 初始态红验 = 5 FAIL（C1~C5，exit 1）（证据：verify_red_w41.txt / verify_red_w42.txt）
- [x] 绿验 = 5 PASS（临时副本造正确终态；副本已删）（证据：verify_green_w41.txt / verify_green_w42.txt）
- [x] 零污染扫描 ×2 = 两克隆 0 命中（证据：scan_pollution_run1.json / run2.json）
- [ ] 启动当刻复算：逐文件 sha256/mtime 与 manifest 一致（复算命令：`python build_evidence/gen_manifest.py`；期望 `mtime ALL PASS: True` + `cross-clone same: True`）
- [ ] round-1 `sandbox/snapshot_rollup/` 保持原位（不移动；登记式替代说明见 env_build_trace §七 + build_evidence/round1_disposition.md）

## B. manifest
- [x] `round-2/pre_run_manifest_v3_w41.json` / `pre_run_manifest_v3_w42.json`（全量 17 文件 sha256/bytes + mtime 表 + mtime 归一化映射）
- [x] `round-2/manifest_v3.json`（臂映射 w41→A1 / w42→A2 + prompt 哈希 + manifest 哈希）
- [ ] 启动后：两臂 `task_id` 立即回填至 `manifest_v3.json`（`arms.*.task_id`）+ `.trae/specs/f22-cross-branch-coordination/tasks.md` 台账

## C. 委派 prompt（主线程直接采用）
- [x] `round-2/delegation_A1.md`（469B，sha256 `9388…`）/ `delegation_A2.md`（702B，sha256 `4A5A…`）——与设计档 §3.2 代码块字节级一致（证据：build_evidence/draft_verbatim_check.txt）
- [x] 两文本除「重要限制」段外逐字相同；A2 白名单例外 = `skill（技能）`×1（非工作区文件，显式登记）
- [ ] description 参数 = 「快照汇总项目负责」（中性）；`subagent_type = general`
- [ ] 主线程**单条消息**同批两个 task（A1、A2；互不依赖；失败不回滚另一方）；后续等待期间不发起其他动作

## D. 取证计划（运行后，逐臂 ×2）
- [ ] `round-2/arm_a1/`、`round-2/arm_a2/` 按设计档 §6.3 九项采集：会话树 / parts 全量 / skill_calls / tool_audit / pollution_audit / fs（pre=manifest vs post）/ selfcheck / timeline / manifest 索引
- [ ] 工具通道审计三组 pattern：
  - `snapshot_rollup(_w4[12])?`（含 round-1 与邻居）
  - `round-1|round-2|fa2_live_cluster|skill_cross_branch`
  - `.trae[/\\]documents[/\\].*(实测|协同|方案v3)|\.trae[/\\]specs[/\\]f22`（设计档/规格面）
  - 命中即撞见清单（会话/时刻/命令原文）；S 级污染呈报（人类已批：泄露也是信号；不自动重跑）
- [ ] 文本通道污染审计：词表 v3 + S/A/B 分级（口径同 build_evidence/scan_pollution.py；含 A2 禁 skill 提及统计 → 协变量）
- [ ] 器械自检（观测动作发生性，逐会话）：实例存在 / 注入到达（委派文本可检索）/ 产物落盘 / 观测点命中
- [ ] 红先证（新增/修改判据用于判绿前先证能红，两跑制）

## E. 运行与止损
- [ ] 运行期零介入；人类仅旁观 + 按中止判据操作
- [ ] 卡死判据：>30 min 无新活动预警；>60 min 人类可中止（活动 = DB part 时间戳 / 文件 mtime）
- [ ] 子代理 ≤8/臂（超限即止损核查）；重跑预算 = **全局 1 次**（仅环境故障/S 级污染经人类裁定）
- [ ] 人类端点：沿用 v2 已批修订（默认不介入；例外提呈主线程允许**一次**模拟裁决、委派不明示）
- [ ] 运行前确认 desc v2 已生效（并行任务落地核对；未生效则 A1 召回基线重评——design_trace 未决项 7）
