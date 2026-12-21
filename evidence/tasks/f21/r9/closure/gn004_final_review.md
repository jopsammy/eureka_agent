# GN-004 交付前独立终审报告 —— F21 R9 批 + 弹窗全歼批 + Wave3/修复批收口包

> 审查对象：F21「IDE 工作台舒适度与入口」R9 批 + 弹窗全歼批 + Wave3/修复批收口包（Wave 4 交付前终审）。
> 审查者：GN-004 独立审查 subagent。task_id = `ses_ee8e4ec30fferfFOy9TKVb5aNO`（parent = `ses_eee721904ffe09A4Nav8bCiEbq`；经 opencode.db 只读反查自证：该会话首条消息 = 本任务提示词原文，且 parts 含本审首批 bash 调用）。
> 时点：2026-10-08（本地）。执行纪律：**全程只读**（零锚点/代码改动；零进程启停/零服务触碰；未 spawn 带窗子进程；唯一系统命令 = netstat 只读与 opencode.db/sqlite 只读反查）。
> 审查协议：GN-004（P0 方向软校验 / P1 独立阅读先行——全部锚点与证据均取原文、未接受执行者摘要替代 / P5 输出可审查）+ rules-6（文档闸门）+ rules-8（craft 准入三刻面）。
> 缩窄读取范围检查：**未发现**执行者试图缩窄读取范围的行为；全部指定锚点/证据均在盘可读；0:03 锚点回填脚本（replacement 对带 n==1 断言）为更新性质、未见删史。

---

## 〇、总判定

**警示放行（CAUTION-PASS）**。**[SOFT_BLOCK]：无**。

| 闸门 | 结果 | 说明 |
|---|---|---|
| P0 方向软校验 [SC-1] | 通过 | 执行方向 = spec 价值目标（IDE 工作台舒适、可操作）∩ 人类第四轮五项反馈 + 追命（弹窗）。未发现方向漂移、低成本最低合规替代、价值目标静默修改。写面扩展（OBS-12）属「能开≠能用」整改必要触面，非方向性偏离，建议呈报知悉。 |
| 硬红线 | 通过 | 见 §2.B：public/ 本轮零触碰（仅 10-06 已授权契约两件）/ rules 零触碰 / 根 AGENTS.md 未被 F21 触碰 / current-note 未截断（非 0 字节）/ opencode 仓零改动 / f17 未被 F21 越界改杀。 |
| 假闭合排查 | 未发现 | 勾选项均有在盘证据；发现偏差均为「文档层滞后 / 计数小差 / 证据形式弱化」，且偏差方向多为保守侧（下修/待办），非虚报侧。 |
| [SOFT_BLOCK] 三类 | 均未触发 | SB-A 方向偏离无；SB-B 假闭合证据无（实质性闭合声明全部有可复核证据）；SB-C 批量模板化 [V] 确认无（本轮无 [V] 确认批——craft H4 与人类终审本身待呈）。 |

残留风险（非阻断）集中于「收口材料簿记一致性」与「少量证据形式弱化」，见 §3 观察项 / §5 新发现问题 / §6 未独立验证项。

---

## 一、读取实体清单（独立读取；▸=全文，·=抽读 key 件）

**锚点（全文读）**
1. `.trae/specs/f21-ide-workbench/spec.md` ▸（421 行）
2. `.trae/specs/f21-ide-workbench/tasks.md` ▸（176 行）
3. `.trae/specs/f21-ide-workbench/checklist.md` ▸（148 行）
4. `.trae/specs/f21-ide-workbench/note.md` ▸（162 行，唯一进度源）
5. `.trae/documents/` 13 件变更档 ▸：`20261007_模块0_F21四轮不通过问题登记与R9策略.md`、`20261007_模块0_弹窗全歼_窗口守卫与守护误判修复.md`、`20261007_模块0_桥过载与实例可用性修复.md`、`20261007_模块0_R9拉起黑框与桥就绪屏障.md`、`20261007_模块10_blackbox实例标识.md`、`20261007_模块8_锁定徽标入标题行.md`、`20261007_模块8_红钮文案极简.md`、`20261007_模块8_顶栏徽标精简.md`、`20261007_模块0_实例侧车attach刷新修复.md`、`20261007_模块0_F21Wave3统一活测.md`、`20261007_模块0_核口漂移与实例agent缺失修复.md`、`20261007_模块0_SI配置生成源修复.md`、`20261006_模块0_F21收口通道Bsubagent台账.md`
6. `test_reports/f21/r9/closure/dossier_openitems.md` ▸、`craft_candidates_r9.md` ▸、`backfill_anchors.py` ▸（回填机制核验）
7. `current-note.md` 七字段区 L78-138 ▸（含 F21 行现状）；`public/schema/CHANGELOG.md` L1-60 只读（验 B1 契约条目）
8. `.trae/documents/工艺锚点族/10_机器活测与对账手册.md`（体量/SHA256/节头核验：185,490B / `01088C8303…434F`；尾节=§B-增补10，B-45 在册、B-46/B-64 未在册、§B-增补11 零残留）
9. 相邻只读抽读：`.trae/documents/20261007_模块0_波普尔之剑手法库回填增强.md`（F22 FA-1 件，非 F21 面，仅知悉）

**证据（抽读核验；按目录）**
- `r9/console/`：`t6c10_turn.json`▸、`t6b_reload_green.json`▸、`green_r96.txt`▸、`green_r96_realfs.json`▸、`t6a_spawn.json`▸、`t6a_spawn_500.json`▸、`t5_attribution.md`▸、`t5_counterfactual.json`、`console_report_r96.md`▸、`audit_spawn_r96.json`（结构+计数）、`verify_nofw_r96.txt`（存在）、`presnap_r96/`（存在）
- `r9/inv/`：`inv_report.md`▸（五假设定谳全文）
- `r9/blackbox-id/`：red/green cherry export 摘要、red/green m10 wiring 摘要、`live_panel_tag.json`▸
- `r9/badge/`：red/green 摘要、`badge_frame.json`▸
- `r9/gatepos/`：red/green 摘要、`frame_probe.json`▸、`dist_manifest.txt`▸（26 件）
- `r9/redcopy/`：red/green/回归摘要、`live_probe_result.json`▸
- `r9/fix/`：`FIX_SUMMARY.json`▸、red/green 摘要（bridge/main/startdev）、`typecheck_node.txt`、`presnap/`（存在）
- `r9/fixf/`：`f1_b2_start.txt`▸、`f1_b2_anchor_redgreen.txt`▸、`f1_b2_reanchor2.txt`▸、`f1_final_check.txt`▸、`f1_ges_probe3.txt`▸、`f2_dev400_evidence.txt`▸、`f2_f4_dev300_evidence.txt`▸、`f2_spawn_400.json`▸、`f3_si_agents_check.txt`▸、`f3_turn_si_run6.txt`▸、`f3_turn_dev400.json`▸、`f3_turn_dev400_watch.json`▸、`unit_reanchor_run1.txt`▸、`unit_startdev_kernel_run1.txt`▸、`unit_ts_eureka_green_run1.txt`▸、`redfirst_ts_eureka_red.txt`▸、`redfirst_f1_f2.json`▸、`redfirst_f1_f2_final.txt`▸、`regress_*` 摘要（含 3 件 0 字节）
- `r9/si_cfg/`：`red_ignite.json`▸、`green_ignite.json`▸、`red_generated_config.json`/`green_generated_config.json`（python 逐键复算）、`green_probe.json`▸、`green_turn.json`▸、`ablate_model.json`▸、`taskB_evidence.txt`▸、`redfirst_ocm_red.txt`▸、`unit_ocm_run1/run2.txt`▸、`cleanup_final.txt`▸、`windows_guard.txt`▸
- `r9/unified_w3/`：`w3_summary.json`▸、`phase2_fix1.json`▸、`health_snapshot.json`▸
- `r9/unified/export_out/`：`blackbox_20261007_163728/{instance.json,README.txt}`▸、`blackbox_20261007_164546/{instance.json,README.txt}`▸（Phase0 首拉在盘件）
- `r9/sidecar/`：`red.json`▸、`green.json`▸、`live_dev100_refresh.json`▸、`presnap/`（存在）
- `r9/health_snapshot/snapshot_20261007_2110.md`▸（并发流活缺陷快照）

**代码落点（只读 grep/头部核验）**
- `modules/模块0_核适配层/u0_kernel_adapter.py`：`KERNEL_CHANNEL_STATE:216` / `_probe_kernel_port:333` / `reanchor_kernel_base:381`（重锚族在）
- `u0_http_bridge.py`：healthz `kernelChannel/kernelBaseUrl/kernelCheckedAtMs:1593-1609` / sidecar 核锚对账 `:2180,:2290` / `_bind_server_with_scan` / `strict_port_mismatch` + `enforce_strict_bound_port`（exit(2) 自杀哨）
- `start_dev.py`：`refresh_runtime_ports_bridge:212` / `wait_bridge_health_barrier:252` / `resolve_live_shared_kernel_port:295` / `_kernel_port_alive` / `EUREKA_WATCHER_HOST_ENTRY` / `EUREKA_BRIDGE_BIND_MODE`
- `bridge_guardian.py`：`_adopt_correct_sidecar:606`（reason 形参）/ `attach:776-790`（reason='attach'）/ 常量 `SHARED_MISS_THRESHOLD=3`、`SHARED_POLL_INTERVAL_S=5.0`、`SHARED_HEALTH_TIMEOUT_S=5.0`、`SHARED_PORT_PROBE_TIMEOUT_S=2.0` / `_NO_WINDOW`
- `cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts`：`normalizeGovernanceToolPermission:160` / `isResolvableKernelModelRef:174` / `readCanonicalGlobalKernelModel:186` / 三族 `webfetch/websearch:'allow':407,433,476` / 归一接线 `:485` / model 注入 `:490-501` / `preseedKernelPluginDeps:752`（调用 `:653`）
- `AgentService.ts:402 initEurekaAgent`；`BuiltinAgentBootstrap.ts:27-32,140-148`；`src/main/index.ts:140-174 publishRuntimePorts`（prevApi 读回透传）
- `src/main/services/devOriginGuard.ts`（5,206B，零 electron import；导出 collectSpectrumDevPorts/isOwnDevOriginUrl/decideWillNavigate）+ `__tests__/devOriginGuard.test.ts`（在盘）
- 红线扫描：`public/**` 全目录 mtime 扫描、`.trae/rules/**`+`.opencode/rules/**`、`opencode/**`（6,372 源文件 mtime 扫描，排除 node_modules/.git/dist）、根 AGENTS.md/README/current-note/f17 两件 mtime、netstat 只读

---

## 二、逐项判定表

### A. 锚点一致性

| # | 项 | 判定 | 依据 |
|---|---|---|---|
| A1 | tasks.md R9 段勾选 vs 证据 | 通过 | tasks.md L127-135 六项 [x] 均对应在盘证据（badge/gatepos/redcopy/inv/fix/console/sidecar/unified_w3/fixf/si_cfg）；Wave 4 [ ] 留待终审 |
| A2 | checklist.md R9 段勾选 vs 证据 | 通过 | checklist.md L114-123；红线区 [ ] 留点检（与 GN-004 O-3 惯例一致，见 A6） |
| A3 | note.md 七字段（唯一权威）vs 执行链 | 通过 | note.md §一：item1 尾=Wave3/S4/S5；item4 残余登记齐；item5 obs⑧ kernel 腿移列（Wave3 闭合）；item6=GN-004 终审呈报。与 13 变更档链自洽 |
| A4 | note.md 批次台账 R9/CP5 行 | **不一致（过时）** [HC-3][SC-3] | note.md L145（R9 行仍「已立项·待人类指示…未开工」）/ L146（CP5「挂起」）与七字段互斥；0:03 回填脚本未覆盖此两行（backfill_anchors.py 覆盖清单可证） |
| A5 | note.md 三段交接 (2)(3) | **不一致（过时，R 批态）** [HC-3] | note.md L160-162 未含 R8/R9；与同文件七字段冲突（弱冲突：头部已声明七字段为权威） |
| A6 | spec.md 状态字段 + §十一 | **不一致（过时）** [HC-3] | spec.md L11「R9 已立项待人类指示（未开工）」+ L419-421（R 批态）；mtime=10-07 14:37 未被回填覆盖 |
| A7 | 台账行 14~18（收口台账档）数字链 | 通过（附 2 处小差） | 见 §2.D；小差=fixf「84 件」/dossier「13 项」（OBS-9） |
| A8 | tasks.md 台账表 vs R9 批行 | 部分（登记位置） | tasks.md 台账表含行 14~19（R 批收口/D1/seed/d1live/sidecar/craft 撤回）；R9 Wave1~3 批全 8 字段在台账档 #5~#18 + R9 段文字——建议表内加指针行（OBS-4） |
| A9 | tasks/checklist 与证据目录交叉 | 通过 | 所有 [x] 项均在 `test_reports/f21/r9/**` 找到对应目录与 key 件；未发现「勾选但无证据文件」 |

### B. 红线核验

| # | 项 | 判定 | 依据 |
|---|---|---|---|
| B1 | `public/**` 本轮（10-07 14:36 起） | 未触碰（通过） | 全目录 mtime 扫描仅 2 件=10-06 18:35（`schema/ide_panel/types.schema.json` + `schema/CHANGELOG.md`）——CHANGELOG 首行实证=B1 invocation_id 契约 1.0.0→1.1.0（s0601 MINOR + 人类「契约授权」），非本轮 |
| B2 | `.trae/rules/**` + `.opencode/rules/**` | 未触碰（通过） | 0 件 mtime>=10-06 |
| B3 | 根 `AGENTS.md` | 未被 F21 触碰（通过） | mtime=10-07 13:55（F19 v27 闭合登记，人类授权档；早于 F21 R9 开工 14:36） |
| B4 | `current-note.md`（0 字节检查） | 完好、非 0 字节（通过） | 41,314B / 25,889 字符在盘完整；F21 未更新（登记为「主控登记待 GN-004 后」=待办态，见 OBS-16）；10-08 00:05 mtime 归属并发流（回填脚本范围=note/tasks/checklist/台账 4 件，不含本件） |
| B5 | `opencode/` 仓（除两处既有豁免） | 零改动（通过） | 6,372 源文件（排除 node_modules/.git/dist）mtime 扫描 0 件 >=10-06；豁免两件 edit.ts/write.ts mtime=2026-08-11（既有 S1） |
| B6 | f17 分支未被越界杀/改 | 通过（附归属说明） | 4 处旗标行复核**仍为裸 taskkill**（d_d_seq.py:247/250/351、d_d_run_arm.py:289）——未被 F21 代改；两文件 mtime 10-07 22:29 与 f17 自身 R6B2P2/P3 批（10-07 22:05/22:23/23:05 变更档×3）同窗=时序推断（见 §6 未独立验证 #3）；f17_r4c 收尾归属「f17 批自身」=F21 单侧声明（#4） |

### C. 证据充分性（批级；红先证/器械自检/前后对照）

| # | 项 | 判定 | 依据（key 件） |
|---|---|---|---|
| C1 | R9-1 顶栏徽标精简 | 通过 | RED 5F 全可归因（AssertionError 旧形态取数）→ GREEN 14/14（badge/red_ui.txt、green_ui.txt）；回归 24/24；活测帧 badge_frame.json：textContent='' / dataTag=dev-default / tone=regular + shell 器械自检 |
| C2 | R9-1a blackbox 实例标识 | 通过（附升级线索） | export RED 4F|1P→GREEN 5P + wiring RED 3F→GREEN 3P（blackbox-id/）；回归 115/115 + 412/412；live_panel_tag.json PASS（tag=dev-default；timeOrigin 变+reload+锚命中自检三件）。**导出面「当前不可判定」被更晚证据超越**（unified/export_out 16:37/16:45 = present:true + README 实例行；见 OBS-8/NF-3） |
| C3 | R9-2α 调查 | 通过 | inv_report.md：H1/H2 证伪、H3/H4/H5 定谳；决定性对照=核 /event 20390 帧 vs 桥 /api/event 1 帧（h3_sse_compare）；器械自检/红先证记录齐（§三） |
| C4 | R9-2β 修复（F1~F9 + R9-5 + P1） | 通过 | fix/：bridge RED 9(5F4E)→GREEN 9/9×4 连；startdev RED 4F3E→GREEN 7/7；TS RED 6 败→GREEN 10/10；桥受控重启实证（touch 5×200+10×202 / healthz/touch INFO 行 0 / 健康 19~69ms / 自连 0 / SSE 245 帧/20s / dev-100 GES 重连）；回归 86/89（3 既有 presnap 差分）+28/28+16/16+8/8+1713/4（2 连带+2 既有）+47/47+tsgo rc0（FIX_SUMMARY.json 全录） |
| C5 | 弹窗全歼批（T1~T7） | 通过 | console/：r96 RED 6F/3P→GREEN 9P；realfs 探针族口全对（green_r96_realfs.json）；t6b reload 绿测（timeOrigin 变 + 五口历史增量 0 + 读取通道有信号 257/41/53）；补丁 64 文件+verify 63 OK+审计 2482 点（audit_spawn_r96.json total_calls=2482）；看护闸 RED-OK+8 事件归属（6=f17+2=自证，t5_attribution.md）；t6a 生拍（dev-400 2 窗归因 f17 / dev-500 delta=0）；t6c10 回合 GREEN（sid=ses_eea256365ffeMXSbPkIRHmYbKF / needle F21R9-T6C10-181345 / db_hit+3.3s / text·tool·text） |
| C6 | R9-3 锁定徽标入标题行 | 通过（附 dist 形式项） | gatepos RED 5F（可归因）→ GREEN 26 文件/219；frame_probe.json：badgeInHeader=true / titleBadgeSameRow=true / statusBar=false / 徽标实时锁态；dist 重建 26 产物（dist_manifest.txt，16 位前缀制——见 OBS-7） |
| C7 | R9-4 红钮文案极简 | 通过 | redcopy RED 3F|8P→GREEN 11/11；回归 21/21；live_probe_result.json（tooltip「不要点这个按钮」/弹层「都说了不要点」无正文/「饶他一命」「我就要按下去」/零 spawn） |
| C8 | 侧车 attach 刷新（S1） | 通过 | sidecar/：red.json=RED_CONFIRMED（J1~J3 失败）→ green.json=GREEN_CONFIRMED（J1~J5 过、guardian 事件 reason='attach'）→ live_dev100_refresh.json=LIVE_OK；回归 37 用例 36 绿+1 环境 flake（登记） |
| C9 | Wave3 双形态统一活测 | 通过（红→修→绿链完整） | w3_summary.json：Phase0=核/桥绿+GES 500 红（归因闭环、不重启基线，health_snapshot.json 3/3×500 实录）；Phase1=8 绿 1 红(g)；Phase2=4 绿 1 红(d)；redfirst index 含 pair_ok=false 如实记录；obs⑧ kernel 腿=5.7s 闭合（phase2_fix1.json）；零窗/零弹窗 delta；dev-100 误杀事故+恢复登记 |
| C10 | F1~F4 修复批（S4） | 通过（附 1 处表述注记） | F1：redfirst 5/5 pair_ok + 隔离桥实弹 req1 200/4.26s（f1_b2_reanchor2.txt）+ 生产桥 kernelChannel=up/GES 3/3 200（f1_final_check/f1_ges_probe3）；F2：spawn 日志 22:52:43 `source=runtime_ports`（f2_dev400_evidence.txt）+ unit 5/5；F3：dev-300/SI-20100 eureka 行实建（f3_si_agents_check.txt）+ TS 11/11（red 2/2 举起）；F4：api 23633/23733/23334 非 null；双形态回合 GREEN（dev-400 watch=ses_ee9247c2…；SI run6=ses_ee9000fbeffe…）。注记：fixf 实弹存两跑（5.67s/500 与 4.26s/200，NF-9） |
| C11 | S5 SI 配置生成源修复 | 通过（附 needle 字串笔误） | 配置形状逐键复算：RED object_form_count=6/model=None → GREEN 0/6/model=Cherry-deepseek/deepseek-flash（red/green_generated_config.json）；green_probe.json（/config 200 含 model、核 24396 懒起）；green_turn.json=GREEN 6.0s 零手工；消融 ablate_model.json（A/B 均 TURN_COMPLETE=model 非硬阻断，归因更正）；unit 8/8×2；finding6 判按设计（taskB_evidence.txt：无周期 timer、实测间隔非周期）。笔误：档述 needle 「F21SICFG-005747」vs 实值「F21SICFG-235616」（OBS-5/NF-4） |
| C12 | 「能开≠能用」端到端链 | 通过（双形态） | 多开：t6c10（18:13 真键盘 trusted→核 DB 三件套）+ dev-400（22:53）；SI：run6（23:33）+ si_cfg green（23:56）；全部真键盘 + 核侧持久化终判（DOM=过程观测） |

### D. 数字链（收口台账档 #14~#18 vs 变更档）

| 台账行 | 声明 | 复核 | 判定 |
|---|---|---|---|
| #14 侧车刷新 | RED→GREEN→LIVE_OK；回归 37 用例 36 绿 | red/green/live 三件在盘吻合；T3 环境 flake 登记 | 通过 |
| #15 dossier+craft 编纂 | 13 项 / 20 条草案 | craft=19+1 对；dossier 实载 12 项（小差） | 通过（OBS-9） |
| #16 Wave3 收口重跑 | 骨架全绿 + obs⑧ 5.7s + 抓出 F1/F2/F3 + F4~F9 | w3_summary.json 逐项吻合 | 通过 |
| #17 F1~F4 修复 | 实弹 4.26s / source=runtime_ports / 首启建行 / api 落盘 / 红先证 py5/5+ts11/11 / 双形态回合 GREEN | 各 key 件吻合；「84 件」vs 现盘 88（小差） | 通过（OBS-9） |
| #18 SI 配置生成源 | 非法键实锤 + 字符串化+自愈+model 注入；SI-20200→20300 零手工；siConfig 8/8 | 逐项吻合；26 件=26 | 通过（OBS-5 needle） |

### E. 残余登记诚实性

| 项 | 判定 | 依据 |
|---|---|---|
| f17 4 处 spawn 旗标 | 如实（未改、登记、看护闸兜底在岗） | 四行复核仍裸；t5 归属表 f17×6；note 4a |
| F5（徽标仅 #/agents）/ F6（SI 首页 CherryAI key）/ F9（上游 PS 点） | 如实登记未修 | w3_summary new_findings + note 4d；F9 与弹窗档 §5.6 残余 3 互证 |
| T-18（providersReadFailure 既有稳定红） | 如实（既有、非本批） | si_cfg 档 §单测；多批登记在案 |
| finding5（核静默吞不存在 agent）/ finding①（{file:} 转义敏感） | 如实登记 | 核口漂移档 新发现 5；si_cfg 档 新发现 1；note 4d |
| D2（帧丢失窗） | 当前不可判定（维持） | dossier #7；本轮无新证据、未偷换 |
| R4 C4b（onboarding 直接读数） | 当前不可判定/待裁决（维持） | dossier #8；两独立实例替代链在档 |
| N1/N2/N3/N5 | 需人类裁决（维持） | dossier #1~#4 选项齐 |
| O-1（F1 跨侧一致性） | 建议可闭合（附备案）——**且窄面已修复+活证** | dossier #5；S4-F1 重锚+healthz kernelChannel up+GES 3/3（OBS-13） |
| O-3（加 root 可移除） | 如实仍缺活体（未偷换） | dossier #6；W3 证库实证未触 root 移除面 |
| stale sidecar | 已修复（原文引文式更新） | note 4b（~~删除线~~+S1 结论）；三件证据吻合 |
| 主线程两起自伤 | 如实登记（PS 风暴 / 孤儿清理首版缺陷） | 弹窗档追记课②③；未伤活实例自证 |
| obs⑧ kernel 腿 | 已闭合并如实移出不可判定列 | Wave3 P2 5.7s；note item5 |

---

## 三、观察项清单（不阻断，须登记/小修）

| # | 观察项 | 条件映射 | 建议 |
|---|---|---|---|
| OBS-1 | note.md 非七字段区段滞后：批次台账 R9/CP5 行 + 三段交接仍为立项/R 批态，与七字段互斥 | [HC-3][SC-3] | 收口前补齐（或以原文保真引文式追加更正），防后续续接者误读 |
| OBS-2 | spec.md 状态字段 + §十一 为 R9 立项/R 批态（未被回填覆盖） | [HC-3] | 按既有「口径更正登记+原文保真」惯例随终审更新 |
| OBS-3 | R9 策略档 frontmatter status 与 §三勾选仍「未开工」文案 | [HC-3] | 更新为已执行/已收口，回填 Wave1~4 实际与证据指针 |
| OBS-4 | tasks.md 台账表未含 R9 Wave1~3 批行（8 字段在台账档 #5~#18） | [HC-3] | 表内加指针行（rules-0 §四-11 落位可追溯即可） |
| OBS-5 | si_cfg 变更档 needle 字串「F21SICFG-005747」与 green_turn.json 实值「F21SICFG-235616」不符 | [EC-3][SC-3] | 更正为实值（GREEN 与 6.0s 均以实值吻合） |
| OBS-6 | fixf 3 件回归证据 0 字节（bridge_guardian/bridge_supervisor/r93_strict_bind，声明 RC=0）+ fix/typecheck_node.txt 0 字节 | [EC-3] | 补含 RC/摘要的最小留痕（先例：green_bridge.txt 的 Ran/OK 形态） |
| OBS-7 | R9-3 dist 重建 26 产物 vs 锚点「现行基线=25 件」未同步；manifest 为 16 位前缀制 | [EC-3] | 补 26 件全量 SHA256 复核（或显式声明前缀制口径并更新 checklist/note） |
| OBS-8 | blackbox 导出面「当前不可判定」登记已被超越（unified/export_out 两包 present:true+README 实例行，pid 35080 主进程 16:29 重启后） | [HC-1][EC-3] | 升级为已闭合（或「活体件已补、待并入 R9-1a 挂账」） |
| OBS-9 | 计数小差三处：fixf「84 件」vs 现盘 88（回填时点约 87）；台账档 #15「13 项」vs dossier 12 项；console 报告 §0「7 事件」vs §4/归属表 8 事件 | [HC-3][EC-3] | 逐处更正/加口径注 |
| OBS-10 | 引名差：弹窗档 §5.5/console 报告 §7 引 `t6a_spawn_400.json`，磁盘实名 `t6a_spawn.json`（内容吻合） | [EC-3] | 引名更正 |
| OBS-11 | fixf regress_u0_bridge_errors 首跑 FAILED(errors=2)→run2 OK(7/7) 未登记 | [EC-3][SC-3] | 补注首跑差异与重跑原因（同批对 flake 有登记惯例） |
| OBS-12 | 写面扩展：R9 各批触面含 modules/模块0 + 根 start_dev.py + modules/模块10 + cherry main（超 spec §九 预声明写面） | [EC-2][EC-7] | 纳入呈报「知悉项」（R8 批 GN-004 O-11 先例：各案变更档+人类整改诉求为依据） |
| OBS-13 | O-1 归档理由增量：dossier #5 判「现有证据可闭合」；此后 S4-F1 已把「桥→核寻址 vs 实际核口」窄面修复并活证 | [HC-1][EC-3] | 呈报时以「修复+活证」更新归档理由 |
| OBS-14 | craft 体量评估未引用现行「150KB 拆分再评估线」与 10-06 基线（145,821B→现 185,490B 已越线） | [HC-1] | H4 材料补一句对照说明（越线后仍不拆的理由=同域收敛，已具） |
| OBS-15 | f1 实弹两跑并存（5.67s/500 与 4.26s/200）未注明关系 | [EC-3] | 档内注明「首跑与收口跑」，防复核混淆 |
| OBS-16 | current-note.md F21 行仍为旧态（「通道 B B2」）——已登记为「主控登记待 GN-004 后」 | [HC-3] | 终审前由主线程完成（或呈报明示待办），与 G2 后回填惯例一致 |

---

## 四、craft 候选审查（§11.3 通道 · GN-004 通道审查结论）

> 审查对象：`test_reports/f21/r9/closure/craft_candidates_r9.md`（拟 §B-增补11 = F21-B-46~B-64 共 19 条 + §A 增补 1 条）。
> 准入口径（rules-8 §3.2/§3.3 三刻面）：实现内跨任务成立（k3 不通过）+ 描述性非规范 + 实证+日期。逐条核验证据文件均在盘可读；元信息（作用域标签/证据/日期/失效条件）齐备（§5.6③）。
> 编号连续性：手册现状尾节=§B-增补10、尾条=B-45（本审实读复核），F21-B-46 起接续连续；去重互引（B-47↔F16-E2-8/F19-B-3；B-48↔B-13 族）成立。

| 编号 | 标题（摘要） | 判定 | 建议落分区 |
|---|---|---|---|
| F21-B-46 | spawn 无窗旗标全链检查单（新工具/探针必带 CREATE_NO_WINDOW） | 值得更新 | §B |
| F21-B-47 | JS 派发键盘事件对聊天提交静默失效 + DOM 输入镜像假绿（trusted 输入增补案例） | 值得更新 | §B（互引 F16-E2-8/F19-B-3） |
| F21-B-48 | 进程/清单类判定必须以落盘文件快照为准（CIM ConvertTo-Json 截断陷阱） | 值得更新 | §B |
| F21-B-49 | Python AST 批量补丁坐标陷阱（col_offset 字节偏移 + 尾逗号双逗号） | 值得更新 | §B（建议与 B-13 族互引） |
| F21-B-50 | 隐藏型看护下「零窗」判据须生拍 + 时间线归因 | 值得更新 | §B |
| F21-B-51 | 观测类工具器械自检对照窗（匹配窗隐藏 ∧ 不匹配窗可见） | 值得更新 | §B（与 C-2 器械自检族互补） |
| F21-B-52 | 浏览器弹窗判据 = Chrome 历史增量 + 读取通道有信号自检 | 值得更新 | §B |
| F21-B-53 | 守卫/拦截类修复的隐性连带核查（onboarding 依赖 location.reload 一族） | 值得更新 | §B |
| F21-B-54 | frozen schema 边界内增强第三路径（导出包独立文件 + present/absent 诚实缺席） | 值得更新 | §B |
| F21-B-55 | 红形态审查分流（AssertionError=产品红 vs TypeError=器械炸红） | 值得更新 | §B |
| F21-B-56 | 「同行/同排」布局判据用垂直区间重叠（禁 .top 严格相等） | 值得更新 | §B |
| F21-B-57 | 结构断言脆弱性分层 + 跨界影响清单须实跑核对 | 值得更新 | §B |
| F21-B-58 | 零文字 UI 元素保留 data-* 属性承载机器可读身份 | 值得更新 | §B |
| F21-B-59 | 文案变更缺席判别（新文案是旧文案子串时 toContain 无区分力） | 值得更新 | §B |
| F21-B-60 | 进程自激洪水三件套取证（netstat 直方图 / socket 归属 / 日志窗计数） | 值得更新 | §B |
| F21-B-61 | `python -m` 双模块实例陷阱（模块级守卫失效；env 进程级全局守卫） | 值得更新 | §B |
| F21-B-62 | 调试插桩残留排查（debug-point 向无监听口 POST → SYN_SENT 堆积） | 值得更新 | §B |
| F21-B-63 | 纯 ctypes 看护闸手法（EnumWindows + ShowWindow 即时隐藏 + 记账归属表） | 值得更新 | §B |
| F21-B-64 | 长驻守护的 spawn 闭包吃旧码（修复验证须确认执行体是新代码） | 值得更新 | §B |
| §A 增补 | 整页 reload 调用点目录（92 处）+ devOriginGuard 判定三源 + Chrome 历史基准值 | 值得更新 | §A |

**结论**：**值得更新 = 20/20（§B 19 条 + §A 1 条）**；**不宜入册 = 0 条；需改写 = 0 条**。
- 边界注记（不影响准入）：B-49/B-61 等属本工程工具链（Python/PowerShell/Windows）一般事实——按册内既有 B-13 族同置惯例收纳为 [实现内通用] 成立；不升格 [范式候选]（未过 k3 冲顶，且此为册内一贯边界）。
- 体量评估（§5.6⑥）：报告已载「无需拆分+理由」（同域收敛）；仅建议按 OBS-14 补 150KB 线对照说明，供 H4 留痕完整。
- 撤回恢复复核：手册现盘 185,490B / SHA256 `01088C8303001119FA0C51ACB33FC10FD4999931DCED488331EC1F89B961434F`——与「§B-增补11 直注撤回、恢复原状」声明一致；§B-增补11 零残留、B-46~64 未在册。
- **H4 呈报建议**：本审查（§11.3 通道「GN-004 通道审查」环节）结论 = 20/20 值得更新；待 H4 人类批准后，由主线程按拟落节注入（§B-增补11 19 条 + §A 增补 1 条），并同步头部双区结构索引表。

---

## 五、独立发现的新问题（均非阻断；已并入观察项编号）

| # | 新发现 | 此前是否登记 | 建议 |
|---|---|---|---|
| NF-1 | fixf 3 件回归证据文件 0 字节（bridge_guardian/bridge_supervisor/r93_strict_bind，声明 RC=0）+ fix/typecheck_node.txt 0 字节——RC 不可从文件复算 | 未登记 | 同 OBS-6 |
| NF-2 | fixf `regress_u0_bridge_errors` 首跑 FAILED(errors=2)（34.186s）→ run2 OK(7/7) 未登记 | 未登记 | 同 OBS-11 |
| NF-3 | blackbox 导出面「当前不可判定」登记被更晚在盘证据超越（unified/export_out 16:37/16:45 两包 instance.json present:true + README「实例标识」行；主进程 pid 35080=16:29 重启后） | 未登记（旧登记为不可判定） | 同 OBS-8（升级并挂证据） |
| NF-4 | si_cfg 档 needle 字串与实值不符（005747 vs 235616） | 未登记 | 同 OBS-5 |
| NF-5 | 计数/引名小差四处：fixf 84/88、dossier 13/12、console 7/8、t6a 引名 | 未登记 | 同 OBS-9/OBS-10 |
| NF-6 | R9-3 dist 26 产物 vs 锚点 25 基线未同步（SHA 口径=前缀制） | 未登记 | 同 OBS-7 |
| NF-7 | note.md 非七字段区段（台账/三段交接）与 spec 段位滞后、与七字段互斥；策略档状态未更新 | 部分（0:03 回填只覆盖部分段） | 同 OBS-1/OBS-2/OBS-3 |
| NF-8 | f1 实弹两跑（5.67s/500 与 4.26s/200）关系未注明 | 未登记 | 同 OBS-15 |

**批量模板化复核（SB-C 排查）**：本轮无 [V] 确认批（人类确认节点 = 第五次验收与 craft H4，均未到）；0:03 回填为脚本化精确替换（带 n==1 断言），非「模板化人类确认记录」；未触发 SB-C。

---

## 六、未独立验证项（不得伪装已证伪）

1. 人类 R9 开工指令与「追命」原话未见保真件（策略档为「等待指示」态；tasks/note 为转述）——未独立核对授权措辞。
2. 现行桥/核实时通道状态未由本审触碰复核（零触碰纪律：未 GET 8770/4096）；仅 netstat 只读证实 4096/5173/8770/9333/23334 LISTENING（owner 依次 3776/23296/27488/23352/23352）——与任务约束描述一致；桥功能健康以上批活证为准。
3. f17 两文件 mtime 10-07 22:29 的改方归属 = 依并发变更档时序推断（f17 R6B2P2/P3）；未见 f17 侧对账文件。
4. f17_r4c 实例 23:02:56 收尾归属「f17 批自身」= F21 单侧声明（时刻与杀单核对在档于 F21 侧，未与 f17 侧交叉）。
5. 全部 vitest/py 套件未由本审重跑（证据为在盘产物）；3 件 0 字节回归的 RC=0 不可从文件复算（NF-1）。
6. 弹窗批 red_r96 6F 明细未逐条复读（已核 green 9P、realfs 全对、t6b/t5 器械自检）。
7. cherry main 全量 1713/4 与 presnap 差分（diff_ec7/diff_ocm_sess）未逐 diff 行复核。
8. craft 报告对 F16-E2-8 / F19-B-3 的互引条号未在手册逐条复读（抽查了 §B-增补7~10 节头与 B-45）。
9. audit_spawn_r96.json 的 2270 no_flag 明细未逐条核对（核了 total_calls=2482、f17_points=105、powershell 组结构与对账文件在盘）。
10. 本审 task_id 自证（opencode.db 反查：首条消息=任务原文+首批工具调用）为强匹配；最终以主线程 task 工具返回原文为准。

---

## 七、呈报建议（供人类第五次验收）

1. **裁定项（dossier #1~#8）**：N1 / N2 / N3 / N5 / O-3 / R4 C4b 逐项选项；O-1 建议以「修复+活证」升级归档理由（OBS-13）。
2. **craft H4**：20/20 值得更新（§四），批准后注入 §B-增补11 + §A 增补。
3. **知悉项**：写面扩展（OBS-12）；R9 覆盖证据升级（导出面 OBS-8）。
4. **处置/协调项**：F5 / F6 / F9 / T-18 / finding5 / finding① 维持登记；f17 4 处旗标随 F17 收口协调代改（看护闸兜底在岗）。
5. **收口簿记项**：OBS-1/2/3/4/7/9/10/11/16 建议在呈报前由主线程逐项小修（或以「原文保真+更正登记」方式登记）——均为簿记级，不影响实质闭合。

---

## 附：审查自身可证伪声明（P5）

后续审查者以本报告 + 相同实体（上列读取清单）复读，应能复算全部判定：锚点行号（note.md L145-146/L160-162、spec.md L11/L419-421、tasks.md L127-135、checklist.md L114-123）、证据文件（§一清单）、计数（fixf 88 件、dossier 12 项、dist 26 件、audit 2482）、红绿摘要（各 txt 的 Tests/Ran 行）。凡本审未能独立复算者，已逐条列入 §6 未独立验证项，未伪装已证伪。

—— GN-004 独立审查（session `ses_ee8e4ec30fferfFOy9TKVb5aNO`），2026-10-08。
