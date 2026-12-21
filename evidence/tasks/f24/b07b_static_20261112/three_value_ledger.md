# f24 B-07b 静态切片 · 108 条三值台账

> 只读审计；不跑 live、不起 dev/共享面、不改产品代码。**本表不构成执行覆盖，不宣称闭合。**
> 分档：`可立即静态执行` = 无须 dev/CDP/LLM，可用静态源码断言、既有证据复核、离线 recalc 或确定性单测/契约命令完成；`需 live` = 须真实 dev+CDP+提示词注入或真实核桥进程；`需人类（restricted）` = 涉共享核/桥杀灭；`缺失前置` = 复算资产缺失（本次 = 0）。

## 计数

| 分档 | 条数 |
|---|---:|
| 可立即静态执行 | 31 |
| 需 live | 72 |
| 需人类（restricted） | 5 |
| 缺失前置 | 0 |
| **合计** | **108** |

| 子型 | 条数 |
|---|---:|
| 可立即静态执行/S-read | 15 |
| 可立即静态执行/S-recalc | 3 |
| 可立即静态执行/S-src | 3 |
| 可立即静态执行/S-test | 10 |
| 需 live/L | 72 |
| 需人类（restricted）/R | 5 |

## 逐条台账

| # | id | 类型 | 通道 | 分档 | 子型 | 静态覆盖度 | 判据（截断） | 复算/证据 | 在盘 | 停手条件 | 备注 |
|---:|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `CS-05` | 语义 | A+B | 可立即静态执行 | S-test | 部分（A 侧腿；B 侧 DOM/账实需 live） | 结构（请示卡 DOM 锚点 u6-question-card-list 在位）＋账实一致（U6 信号行↔U1 状态_标注 join）＋计数（请示恰 1） | `.trae\documents\f13-infra-sweep\evidence\B4\case18_ask_question` | 是 | 命令若拉起真实核/桥或 dev 实例 → 停手转 live；正式执行须经 §4.13 F40 适配器 + 代码级时间墙；不改产品码 | A 侧 modules/模块6_人机信号网关/test_u6.py（单测）；B 侧 f13_b4_case18_ask.py 需 live |
| 2 | `CS-06` | 语义 | A+B | 需 live | L | —（须 live 全链） | 等值（终态∈｛approved,rejected｝；链恰 accepted→question_asked→human_*）＋计数（挂起消散恰 1）＋账实一致（账本↔U1 join  | `.trae\documents\f13-infra-sweep\evidence\B4\case19_adjudication` | 是 | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | 仅 tests/integration/test_fault_injection.py（真实核+桥）→ 无纯静态腿 |
| 3 | `CS-07` | 语义 | A+B | 可立即静态执行 | S-test | 部分（A 侧腿；B 侧 DOM/账实需 live） | 结构（信封 schema 对齐 6/6）＋单调性（状态机段序单调 6/6）＋等值（三型×2 触发形态齐） | `.trae\documents\f13-infra-sweep\evidence\B4\case20_threetype` | 是 | 命令若拉起真实核/桥或 dev 实例 → 停手转 live；正式执行须经 §4.13 F40 适配器 + 代码级时间墙；不改产品码 | A 侧 modules/模块0_核适配层/test_u0_governance_submission.py（单测） |
| 4 | `CS-08` | 语义 | A+B | 可立即静态执行 | S-test | 部分（A 侧腿；B 侧 DOM/账实需 live） | 等值（非法载荷拒码 5/5）＋计数（validate 前置不落账；零半执行） | `.trae\documents\f13-infra-sweep\evidence\B4\case21_madoka_reject` | 是 | 命令若拉起真实核/桥或 dev 实例 → 停手转 live；正式执行须经 §4.13 F40 适配器 + 代码级时间墙；不改产品码 | A 侧 modules/模块3_控制面闸门/test_madoka_orchestrator.py（单测） |
| 5 | `CS-09` | 语义 | A+B | 可立即静态执行 | S-test | 部分（A 侧腿；B 侧 DOM/账实需 live） | 结构（.anchors JSON 三段交接 16 字段全过）＋计数（U1 每 step 恰 1 行零重复；Homura 子会话恰 2） | `.trae\documents\f13-infra-sweep\evidence\B4\case22_homura_anchors` | 是 | 命令若拉起真实核/桥或 dev 实例 → 停手转 live；正式执行须经 §4.13 F40 适配器 + 代码级时间墙；不改产品码 | A 侧 modules/模块2_状态投影引擎/test_u2_b2.py（单测） |
| 6 | `CS-10` | 语义 | A+B | 需 live | L | —（须 live 全链） | 等值（child agent＝GN-004；结论∈四值）＋计数（无双拉起）＋账实一致（账本＋U1 五 phase 镜像链） | `.trae\documents\f13-infra-sweep\evidence\B4\case23_gn004_hardspawn` | 是 | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | 仅 tests/integration/test_gn004_chain.py（真实核+桥）→ 无纯静态腿 |
| 7 | `CS-11` | 语义 | A+B | 可立即静态执行 | S-test | 部分（A 侧腿；B 侧 DOM/账实需 live） | 账实一致（Geass 子会话∪派发记录∪草稿指纹变更∪execution_succeeded 四方 join） | `.trae\documents\f13-infra-sweep\evidence\B4\case24_geass_dispatch` | 是 | 命令若拉起真实核/桥或 dev 实例 → 停手转 live；正式执行须经 §4.13 F40 适配器 + 代码级时间墙；不改产品码 | A 侧 modules/模块3_控制面闸门/test_geass_agent_config.py（单测） |
| 8 | `CS-13` | 语义 | A+B | 需 live | L | —（须 live 全链） | 结构（核 parentID 链逐层正确；各层 agent＝eureka）＋等值（最内层暗语逐层回传顶层）＋计数（ask 逐层 reply 200；收口 pending＝0） | `.trae\documents\f13-infra-sweep\evidence\B5\case29_d_b5_2_nest` | 是 | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b5_case29 / f13_b7_case64 需 live（嵌套 task） |
| 9 | `CS-14` | 语义 | A+B | 可立即静态执行 | S-test | 部分（A 侧腿；B 侧 DOM/账实需 live） | 集合（双会话 marker 零交叉、消息集交集空；双请示 id 不相交）＋计数（children 恰 2；allow 六段／deny 三段零串段） | `.trae\documents\f13-infra-sweep\evidence\B5\case33_d_b5_3a_concurrent` | 是 | 命令若拉起真实核/桥或 dev 实例 → 停手转 live；正式执行须经 §4.13 F40 适配器 + 代码级时间墙；不改产品码 | A 侧 concurrency.6a4.test.ts（vitest 单模块；spawnHostProbe 起 node 子进程，非 dev 实例；须无窗+超时） |
| 10 | `CS-15` | 语义 | A+B | 可立即静态执行 | S-test | 部分（A 侧腿；B 侧 DOM/账实需 live） | 波形差分（状态条出现→消散时间线）＋账实一致（reload 后账本恒 awaiting；badge 恰 +1 不丢不重） | `.trae\documents\f13-infra-sweep\evidence\B5\case36_d_b5_4a_awaiting_hang` | 是 | 命令若拉起真实核/桥或 dev 实例 → 停手转 live；正式执行须经 §4.13 F40 适配器 + 代码级时间墙；不改产品码 | A 侧 modules/模块0_核适配层/test_u0_timing.py（fake 流） |
| 11 | `CS-16` | 语义 | A+B | 可立即静态执行 | S-test | 部分（A 侧腿；B 侧 DOM/账实需 live） | 等值（反查命中 id＝正确子会话；外层零交集）＋集合（回传键集完整）＋计数（二次查询幂等） | `.trae\documents\f13-infra-sweep\evidence\B5\case30_d_b5_5_recall` | 是 | 命令若拉起真实核/桥或 dev 实例 → 停手转 live；正式执行须经 §4.13 F40 适配器 + 代码级时间墙；不改产品码 | A 侧 test_u0_governance_submission.py（recall） |
| 12 | `CS-17` | 语义 | A+B | 可立即静态执行 | S-test | 部分（A 侧腿；B 侧 DOM/账实需 live） | 结构（四 schema 钉死正负例；导出四件／schemaVersion＝1.2.0／processBus 六段）＋集合（零路径泄露） | `.trae\documents\f13-infra-sweep\evidence\B3\case8_export` | 是 | 命令若拉起真实核/桥或 dev 实例 → 停手转 live；正式执行须经 §4.13 F40 适配器 + 代码级时间墙；不改产品码 | A 侧 test_blackbox_contract.py（纯 schema 契约；fixture 中 8770 仅为数据串，不发起网络） |
| 13 | `CS-18` | 语义 | A+B | 可立即静态执行 | S-test | 部分（A 侧腿；B 侧 DOM/账实需 live） | 指纹（锁态下零写盘：四文件 SHA 等值；fail-closed 杀桥→locked＋2.0s 自愈解锁）＋账实一致（重启重建：树 69=69、diff 清单增量全归因） | `.trae\documents\f13-infra-sweep\evidence\B6\case45_gate_adversarial` | 是 | 命令若拉起真实核/桥或 dev 实例 → 停手转 live；正式执行须经 §4.13 F40 适配器 + 代码级时间墙；不改产品码 | A 侧 tests/contract/ide_panel/test_host_protocol_contract.py（契约） |
| 14 | `CS-19-a` | 语义 | A+B | 需 live | L | —（须 live 全链） | 集合（Cherry 集 ⊇ 核真值集，差集为空）＋计数（reload 后首屏 5/5×2）＋等值（子会话 parentID 归属） | `.trae\documents\f13-infra-sweep\evidence\B3\case6_hist_recall` | 是 | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b3_case6_hist_recall_v3 / f13_b5_case31 需 live |
| 15 | `CS-19-b` | 语义 | A+B | 需 live | L | —（须 live 全链） | 单调性（16 条 draggable-id DOM y 序 vs updated_at 严格单调） | `test_reports\bb6_live3_20260922.py` | 是 | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | bb6_live3_20260922.py（CDP）需 live |
| 16 | `D-3` | 坑 | A+B | 需 live | L | —（须 live 全链） | 计数+等值（单测三件 14/14；live 20/20 marker 到场、R3 user prompt 在场） | `.trae\documents\20260923_模块0_核快照回填第三态缺失修复.md` | 是 | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b3_case6_hist_recall_v3（CDP）需 live |
| 17 | `D-3a'` | 坑 | A+B | 需 live | L | —（须 live 全链） | 等值+计数（reload_effective=true；4/4 断言含双 user prompt） | `.trae\documents\20260923_模块0_核快照回填第三态运行时失效归因.md` | 是 | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b3_d3a_reverify（CDP+kernel）需 live |
| 18 | `D-B4-A` | 坑 | A+B | 需 live | L | —（须 live 全链） | 等值+结构（域外 target 受理即拒 `target_domain`；域内 anchor 型 execution_succeeded + 锚点 MD5） | `.trae\documents\20260924_模块0_契约上交target域前置校验.md` | 是 | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | t75_d4_live_probe（live 上交） |
| 19 | `D-B4-B` | 坑 | A+B | 需 live | L | —（须 live 全链） | 等值+波形差分（外部 reply 后 badge 4→0 ≤8s；单测 browser 47/47 + jsdom 33/33） | `.trae\documents\20260923_模块0_U6裁决卡外部裁决同步修复.md` | 是 | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_d4b_live（CDP） |
| 20 | `D-B5-1` | 坑 | A+B | 需 live | L | —（须 live 全链） | 账实一致+计数（Dexie 19→20 与 DOM 0→1 一致；r2 终态 DOM=2 done×2；套件 74/74） | `.trae\documents\20260923_模块8_委派块渲染断链归因与器械判据修复.md` | 是 | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b5_case27（live 委派渲染） |
| 21 | `D-B5-2` | 坑 | A+B | 需 live | L | —（须 live 全链） | 等值+结构（reload 后 bar=true、store.awaitingHuman=1、账本 awaiting；用例 25/25 + browser 182/182） | `.trae\documents\20260924_模块8_awaiting重建与裁决忽略态.md` | 是 | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_t75_d6_live（live reload） |
| 22 | `D-B6-A` | 坑 | A+B | 需 live | L | —（须 live 全链） | 结构+计数（role=link≥1；renderer 45/45） | `.trae\documents\20260924_模块0_对话流跳转入口参数形态归一.md` | 是 | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b6_fix_live（live 渲染） |
| 23 | `D-B6-B` | 坑 | A+B | 可立即静态执行 | S-read | 部分（既有证据产物复核；不新增行为观测） | 结构+计数（monacoReady=1、view-lines 6、textLen>0、revealLineEl≥1；browser PASS） | `.trae\documents\20260924_模块8_编辑器面挂载时序断裂修复.md` | 是 | 证据文件缺失/结构变更 → 停手记「缺失前置」；只读复核，不新跑 live |  |
| 24 | `D-B6-D` | 坑 | B | 需 live | L | —（须 live 全链） | 结构+等值（两轮 ide-panel-diff-empty=true；publishEc7Context 生产零调用；定性=非缺陷） | `.trae\documents\f13-infra-sweep\evidence\B6\case42_ec7_workbench\run1.json` | 是 | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b6_case42（live DOM）；publishEc7Context 零调用可静态 grep 佐证 |
| 25 | `D-B6-E` | 坑 | A+B | 需 live | L | —（须 live 全链） | 等值+波形差分（fresh locked=true ↔ DOM 锁+LockTag；重启 fail-closed→轮询→双源解锁；单测 7/7+22/22） | `.trae\documents\20260924_模块0_门控活跃信号核真相派生修复.md` | 是 | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b6ef_restart_convergence（live 重启） |
| 26 | `D-B6-F` | 坑 | A+B | 需 live | L | —（须 live 全链） | 等值+指纹（桥接直驱回合 locked=true、saveFile 拒、SHA×3 等值；消融摘联合行→1 红→还原绿） | `.trae\documents\20260924_模块0_门控活跃信号核真相派生修复.md` | 是 | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b6c_case45（CDP 对抗） |
| 27 | `D-B6-G` | 坑 | B | 需 live | L | —（须 live 全链） | 计数+等值（冷重启 govexec_overlap 14 采样 locked_during_executing=false、busy_n=1；暖 relay 对照 v2r4 全绿） | `.trae\documents\f13-infra-sweep\evidence\B6\d_b6ef_fix\govexec_overlap.json` | 是 | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b6ef_govexec_overlap（live 冷重启） |
| 28 | `D-B7-A` | 坑 | A+B | 需 live | L | —（须 live 全链） | 等值+计数（coldstart channelAlive=true；killbridge 12.5s/13.6s 自愈；单测 9/9） | `.trae\documents\20260924_模块0_GES断连自愈看护修复.md` | 是 | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b7a_live（live 桥自愈） |
| 29 | `D-T9-1` | 坑 | A+B | 需 live | L | —（须 live 全链） | 计数（自检 7/7；轮询期 spawn 增量=0；冷路径无驻留） | `test_reports\start_dev_fix_selftest_result.txt` | 是 | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | start_dev_fix_selftest（spawn start_dev → 装置窗口） |
| 30 | `OB-3` | 坑 | B | 可立即静态执行 | S-read | 部分（既有证据产物复核；不新增行为观测） | 结构（按进程名一刀切致 5 端口全灭；纪律=按端口/启动时间精确圈杀） | `.trae\documents\f13-infra-sweep\evidence\B2\21_B2批次汇总.md` | 是 | 证据文件缺失/结构变更 → 停手记「缺失前置」；只读复核，不新跑 live |  |
| 31 | `OB-6` | 坑 | B | 可立即静态执行 | S-read | 部分（既有证据产物复核；不新增行为观测） | 计数（2/11 复现；fresh restart 5/5 零缺席；累计 2/16） | `.trae\documents\f13-infra-sweep\evidence\B3\case10_longsession\v3_run1.json` | 是 | 证据文件缺失/结构变更 → 停手记「缺失前置」；只读复核，不新跑 live |  |
| 32 | `OB-7` | 坑 | B | 可立即静态执行 | S-read | 部分（既有证据产物复核；不新增行为观测） | 计数（1/2 首试空完结；重试成功；累计 1/6） | `.trae\documents\f13-infra-sweep\evidence\B4\case19_adjudication\approve3_attempt1.json` | 是 | 证据文件缺失/结构变更 → 停手记「缺失前置」；只读复核，不新跑 live |  |
| 33 | `OB-8` | 坑 | B | 需 live | L | —（须 live 全链） | 结构（UI 注入 value 不清空/needle NOT_FOUND×3；桥接 prompt 全过） | `test_reports\f13_b4b_inject_probe3.py` | 是 | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b4b_inject_probe3（CDP 注入） |
| 34 | `OB-9` | 坑 | B | 需 live | L | —（须 live 全链） | 计数（非订阅会话 badge/卡/awaiting 零入列；active 对照 badge 差分 +1） | `.trae\documents\f13-infra-sweep\evidence\B5\case36_d_b5_4a_awaiting_hang\` | 是 | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b8_d1_face3_ob9_r2（CDP+DB） |
| 35 | `OB-11` | 坑 | B | 可立即静态执行 | S-read | 部分（既有证据产物复核；不新增行为观测） | 等值（monacoReady=0 恒 90s+；/@fs/ 拒绝 ×10+） | `test_reports\start_dev_latest.log` | 是 | 证据文件缺失/结构变更 → 停手记「缺失前置」；只读复核，不新跑 live |  |
| 36 | `OB-12` | 坑 | B | 需人类（restricted） | R | —（须人类裁决 + SI） | 等值+计数（首调 typed error；37.2s 后 healthy；spawn 不回滚） | `.trae\documents\f13-infra-sweep\evidence\B6\case50_killoff\r1.json` | 是 | 禁杀共享核/桥（§4.15）；须人类批准 + SI 私有栈（自管核/桥）方可执行；未批不得执行 |  |
| 37 | `OB-16` | 坑 | B | 需 live | L | —（须 live 全链） | 结构（治理子会话 todowrite allow；task 路径同动作工具面摘除） | `.trae\documents\f13-infra-sweep\evidence\B7\case56_x1_govdeleg\r1.json` | 是 | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b7_case56（live 治理委派） |
| 38 | `OB-17` | 坑 | A+B | 需 live | L | —（须 live 全链） | 计数+等值（console +1886 帧；文件日志停写；E32 后零停写/hash audit PASS） | `test_reports\f13_b7_case59_diag2.py` | 是 | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b7_case59_diag2（live 日志停写） |
| 39 | `OB-20` | 坑 | B | 可立即静态执行 | S-read | 部分（既有证据产物复核；不新增行为观测） | 计数+等值（长跑态 text/tool/reasoning 帧归零；核侧数据完好；冷重启恢复） | `.trae\documents\f13-infra-sweep\evidence\T9B\b3_sse_probe_b4p.json` | 是 | 证据文件缺失/结构变更 → 停手记「缺失前置」；只读复核，不新跑 live |  |
| 40 | `D-T9C-2` | 坑 | A+B | 可立即静态执行 | S-read | 部分（既有证据产物复核；不新增行为观测） | 计数（A 15/15；毒化行 19=20−1 + warn + DOM 无失败文案；还原 462=462 SHA256） | `.trae\documents\20260927_模块0_zod逐行容错防毒化.md` | 是 | 证据文件缺失/结构变更 → 停手记「缺失前置」；只读复核，不新跑 live |  |
| 41 | `D-T9B-1` | 坑 | A+B | 需人类（restricted） | R | —（须人类裁决 + SI） | 计数+等值（A 3 红→7/7 绿；杀核桥 502→cherry 保留→核恢复召回；三态 502/502/200[]） | `.trae\documents\20260927_模块0_桥历史端点核不可达错误语义.md` | 是 | 禁杀共享核/桥（§4.15）；须人类批准 + SI 私有栈（自管核/桥）方可执行；未批不得执行 |  |
| 42 | `D-T9D-2` | 坑 | A+B | 需 live | L | —（须 live 全链） | 结构+计数（reveal 红 3f→绿 3p；摘 setActiveFile 仅用例②回红；模块8 81p/0f） | `.trae\documents\20260928_模块8_E21文件reveal接线.md` | 是 | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_t9j4_e21_green（CDP+start_dev） |
| 43 | `OB-25` | 坑 | A+B | 可立即静态执行 | S-read | 部分（既有证据产物复核；不新增行为观测） | 计数+结构（左栏镜像行 165/309 污染；B1-B4 4/4 PASS；main 1376p/8s） | `.trae\documents\20260928_模块0_E19会话来源归一与委派区.md` | 是 | 证据文件缺失/结构变更 → 停手记「缺失前置」；只读复核，不新跑 live |  |
| 44 | `OB-26` | 坑 | A+B | 可立即静态执行 | S-read | 部分（既有证据产物复核；不新增行为观测） | 等值+计数（kill→自动重启 @kill+4.146s；B2 三阶梯洪峰零死亡零重启） | `.trae\documents\20260928_模块0_E17桥守护与并发韧性.md` | 是 | 证据文件缺失/结构变更 → 停手记「缺失前置」；只读复核，不新跑 live |  |
| 45 | `D-T9H-1` | 坑 | A+B | 需人类（restricted） | R | —（须人类裁决 + SI） | 等值（respawn_ok started_at 非 null；A6 6/6；live 双证 null vs 内层有值） | `.trae\documents\20260928_模块0_E17桥守护与并发韧性.md` | 是 | 禁杀共享核/桥（§4.15）；须人类批准 + SI 私有栈（自管核/桥）方可执行；未批不得执行 |  |
| 46 | `OB-28` | 坑 | A+B | 可立即静态执行 | S-read | 部分（既有证据产物复核；不新增行为观测） | 结构+计数（treeData 深链回缩可复现→修复红绿+消融；watcher 调用链定位+域内回收） | `.trae\documents\f13-infra-sweep\evidence\T9J\e21_ob28_red_attribution.md` | 是 | 证据文件缺失/结构变更 → 停手记「缺失前置」；只读复核，不新跑 live |  |
| 47 | `OB-31` | 坑 | B | 可立即静态执行 | S-src | 完整（源码判据可静态判定） | 结构（反斜杠/盘符大小写→祖先链 []；编辑器正常、树不定位；搜索入口有 toPosix 而 chat_ref 无） | `modules\模块8_IDE协同面\src\IdeFileTree.tsx` | 是 | 文件/行号漂移或断言串改写 → 判据失效，停手重核；只读，不改产品码 |  |
| 48 | `OB-32` | 坑 | B | 可立即静态执行 | S-src | 完整（源码判据可静态判定） | 结构（全局 selector 无 session 维度；AgentChat:355 未传 sessionId；level 本地 state 跨会话串扰） | `cherry-studio-v1.9\src\renderer\src\pages\agents\components\u6\U6AdjudicationCenter.tsx` | 是 | 文件/行号漂移或断言串改写 → 判据失效，停手重核；只读，不改产品码 |  |
| 49 | `OB-33` | 坑 | B | 可立即静态执行 | S-src | 完整（源码判据可静态判定） | 结构（仓外工具 enum 仅三型，无 advisory/skip_human_review；zod 剥离未声明键） | `cherry-studio-v1.9\src\main\services\OpenCodeKernelManager.ts` | 是 | 文件/行号漂移或断言串改写 → 判据失效，停手重核；只读，不改产品码 |  |
| 50 | `T17-2` | 动作 | B | 可立即静态执行 | S-read | 部分（既有证据产物复核；不新增行为观测） | 结构+计数（②-2 Homura 每轮恰 1 拉起+U1 无重复行；②-4 红线差分全零；②-1 逐字流式子判据未绿；②-3 标记由 T10 单测承载）——2/4 已达成 | `` | — | 证据文件缺失/结构变更 → 停手记「缺失前置」；只读复核，不新跑 live |  |
| 51 | `T17-3` | 动作 | B | 可立即静态执行 | S-read | 部分（既有证据产物复核；不新增行为观测） | 结构+账实 join（③-2 四件实证链各六段+U1 6/6；③-3 gov token 零混用；③-1 三区非空未达成：diff 恒空 D-B6-D+终端 D-B6-C）——2/ | `` | — | 证据文件缺失/结构变更 → 停手记「缺失前置」；只读复核，不新跑 live |  |
| 52 | `T17-4` | 动作 | B | 可立即静态执行 | S-read | 部分（既有证据产物复核；不新增行为观测） | 结构+指纹+账实一致（④-1/④-2/④-5/④-6/④-8/④-9/④-10 已达成；④-3 判据②/④-4 终端腿/④-7/④-11 部分）——7/11 已达成 | `` | — | 证据文件缺失/结构变更 → 停手记「缺失前置」；只读复核，不新跑 live |  |
| 53 | `case5` | 动作 | B | 需 live | L | —（须 live 全链） | 等值（child=GN-004 在核列表）+结构（DB 登记+DOM 文本）+等值（conclusion 严格 ∈ 四值） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b3_case5_gn004_live |
| 54 | `case6` | 动作 | B | 需 live | L | —（须 live 全链） | 集合（首屏层 5/5 全到；原红 5/20 改判=恰一页分页设计） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b3_case6_hist_recall_v3 |
| 55 | `case8` | 动作 | B | 需 live | L | —（须 live 全链） | 结构（四件+schemaVersion=1.2.0+processBus 6段）+等值（零绝对路径） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b3_case8_export |
| 56 | `case9` | 动作 | B | 需 live | L | —（须 live 全链） | 账实 join（same_session 四能力面全命中）+结构（首屏 3/3） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b3_case9_golden_v3 |
| 57 | `case10` | 动作 | B | 需 live | L | —（须 live 全链） | 计数（核 user==20/asst==20）+等值（marker 20/20）+账实（UI⊆核） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b3_case10_longsession_v3 |
| 58 | `case11` | 动作 | B | 需 live | L | —（须 live 全链） | 指纹（edit 后含新串无旧串）+账实（edit part completed）+结构（首屏 2/2） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b3_case11_edit_v3 |
| 59 | `case12` | 动作 | B | 需 live | L | —（须 live 全链） | 集合（applypatch_part_n=0 稳定=工具面摘除）+指纹（基线保留+追加在场=效果面达成） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b3_case12_applypatch_v3 |
| 60 | `case13` | 动作 | B | 需 live | L | —（须 live 全链） | 等值（webfetch part completed+output 含 doctype/html 特征）+结构（首屏 2/2） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b3_case13_webfetch_v3 |
| 61 | `case18` | 动作 | B | 需 live | L | —（须 live 全链） | 结构（u6-question-card-list 在位+卡文本含 target）+账实（U1 状态_标注行+双通道信号） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b4_case18_recalc 内含 CDP（eventTail 补采）→ 非纯离线 |
| 62 | `case19` | 动作 | B | 需 live | L | —（须 live 全链） | 等值（终态 approved/rejected+链恰六段/三段）+计数（消散恰 1）+指纹（锚点落盘/目标不变） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b4_case19_approve3 |
| 63 | `case20` | 动作 | B | 可立即静态执行 | S-recalc | 部分（复算既有案卷；不重跑 live） | 结构（信封 dump 对齐 schema）+单调性（状态机段序）+计数（awaiting 恰 1） | `` | — | **recalc 的 save() 落 `.trae/documents/f13-infra-sweep/evidence/**`（超 f24 写面 L-I9）→ 须先改落点至 `test_reports/f24/b07b_static_*/` 或取得授权，否则停手**；案卷 json 缺失/字段变更亦停手 |  |
| 64 | `case21` | 动作 | B | 需 live | L | —（须 live 全链） | 等值（5/5 拒码精确）+计数（非法载荷账本 0 行）+指纹（零副作用） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b4_case21_reject |
| 65 | `case22` | 动作 | B | 可立即静态执行 | S-recalc | 部分（复算既有案卷；不重跑 live） | 结构（三段交接 16 字段过）+计数（U1 每步恰 1 行零重复+Homura 恰 2） | `` | — | **recalc 的 save() 落 `.trae/documents/f13-infra-sweep/evidence/**`（超 f24 写面 L-I9）→ 须先改落点至 `test_reports/f24/b07b_static_*/` 或取得授权，否则停手**；案卷 json 缺失/字段变更亦停手 |  |
| 66 | `case23` | 动作 | B | 可立即静态执行 | S-recalc | 部分（复算既有案卷；不重跑 live） | 等值（child agent=GN-004+结论∈四值）+结构（prompt 四要素+无知之幕）+计数（dispatch 恰 1） | `` | — | **recalc 的 save() 落 `.trae/documents/f13-infra-sweep/evidence/**`（超 f24 写面 L-I9）→ 须先改落点至 `test_reports/f24/b07b_static_*/` 或取得授权，否则停手**；案卷 json 缺失/字段变更亦停手 |  |
| 67 | `case24` | 动作 | B | 需 live | L | —（须 live 全链） | 账实一致（Geass 子会话∪派发∪草稿 MD5 变更∪execution_succeeded 四方 join） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b4_case24_geass |
| 68 | `case26` | 动作 | B | 需 live | L | —（须 live 全链） | 结构（委派区 DOM 条目+主线块）+计数（Dexie 差分） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b5_case26 |
| 69 | `case27` | 动作 | B | 需 live | L | —（须 live 全链） | 计数（Dexie subagent 块每轮 +1）+结构（DOM 三时点）+等值（核 child tools） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b5_case27 |
| 70 | `case28` | 动作 | B | 需 live | L | —（须 live 全链） | 等值（核 bash part output=MARKER）+结构（UI 卡/入口） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b5_case28 |
| 71 | `case29` | 动作 | B | 需 live | L | —（须 live 全链） | 结构（parentID 逐层精确）+等值（最内层暗语回传）+计数（ask 全 reply 200） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b5_case29 |
| 72 | `case30` | 动作 | B | 需 live | L | —（须 live 全链） | 等值（治理 child 精确命中）+集合（与外层零交集）+计数（二次查询幂等） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b5_case30 |
| 73 | `case32` | 动作 | B | 需 live | L | —（须 live 全链） | 结构（条目集/点击探针+下钻三入口） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b5_case32 |
| 74 | `case33` | 动作 | B | 需 live | L | —（须 live 全链） | 等值（marker 零交叉）+集合（消息 id 交集空）+计数（overlap=0） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b5_case33 |
| 75 | `case34` | 动作 | B | 需 live | L | —（须 live 全链） | 集合（两 pending 不相交）+计数（差分 +2→-2）+账实（分轨 join 零串） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b5_case34 |
| 76 | `case35` | 动作 | B | 可立即静态执行 | S-read | 部分（既有证据产物复核；不新增行为观测） | 计数（children 恰 2 无重复）+等值（父 task_result 各含各 MK） | `` | — | 证据文件缺失/结构变更 → 停手记「缺失前置」；只读复核，不新跑 live |  |
| 77 | `case36` | 动作 | B | 需 live | L | —（须 live 全链） | 等值（账本恒 awaiting+bar 恒 True）+波形差分（消散 1193/328ms）+计数（badge 恰 +1） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b5_case36 |
| 78 | `case37` | 动作 | B | 需 live | L | —（须 live 全链） | 账实（reload 后账本恒 awaiting+badge 恰 +1）+结构（状态条重建） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b5_case37 |
| 79 | `case38` | 动作 | B | 需 live | L | —（须 live 全链） | 结构（chipsBar+label）+等值（消息 ref 块 md5=磁盘+回复=首行） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b6_case38 |
| 80 | `case39` | 动作 | B | 需 live | L | —（须 live 全链） | 结构（编辑器挂载+内容+行高亮+三文件多轮稳定） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b6_case39_verdict 内含 cdp_eval_sync → 非纯离线 |
| 81 | `case40` | 动作 | A+B | 需 live | L | —（须 live 全链） | 结构（入口 role=link+跳转链）+等值（打开态/定位）；断链降级=当前不可判定 | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b6_case40 |
| 82 | `case41` | 动作 | B | 需 live | L | —（须 live 全链） | 单调性（编辑器 DOM 流式 19→93）+结构（终端帧）+结构（不阻塞） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b6_case41 |
| 83 | `case42` | 动作 | B | 需 live | L | —（须 live 全链） | 结构（ask 呈现+树 root）+账实 join（三区内容与请示相关） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b6_case42 |
| 84 | `case43` | 动作 | B | 需 live | L | —（须 live 全链） | 账实一致（三链各六段 seq 单调+U1 6/6）+等值（contract 磁盘 marker=after） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b6_case43 |
| 85 | `case44` | 动作 | B | 需 live | L | —（须 live 全链） | 结构（gov token 零混用+五区锚点）+等值（色系 token） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b6_case44 |
| 86 | `case45` | 动作 | A+B | 需 live | L | —（须 live 全链） | 指纹（锁窗 SHA256 四采样等值零写盘）+结构（DOM 锁+LockTag）+等值（saveFile 拒码） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b6c_case45 |
| 87 | `case46` | 动作 | B | 需 live | L | —（须 live 全链） | 账实一致（树 69=69+diff 471→473→475 全归因）+指纹（零写盘） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b6c_case46（start_dev+CDP） |
| 88 | `case47` | 动作 | A+B | 可立即静态执行 | S-read | 部分（既有证据产物复核；不新增行为观测） | 计数（五链全绿+4 files/61 tests 全绿+证据四件套） | `.trae\documents\test_reports\frontend_gate_20260924_045800\` | 是 | 证据文件缺失/结构变更 → 停手记「缺失前置」；只读复核，不新跑 live |  |
| 89 | `case48` | 动作 | B | 需 live | L | —（须 live 全链） | 等值（受控截断语义明确）+结构（PNG 安全降级）+等值（FILE_TOO_LARGE 显式拒绝） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b6c_case48 |
| 90 | `case49` | 动作 | B | 需 live | L | —（须 live 全链） | 结构（targets 盘点=单真实窗口页） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b6c_case49 |
| 91 | `case50` | 动作 | B | 需人类（restricted） | R | —（须人类裁决 + SI） | 等值（恢复全绿+核 health）+计数（U1/账本零分叉）+结构（三态机判） | `` | — | 禁杀共享核/桥（§4.15）；须人类批准 + SI 私有栈（自管核/桥）方可执行；未批不得执行 |  |
| 92 | `case51` | 动作 | A+B | 需人类（restricted） | R | —（须人类裁决 + SI） | 等值（checkpoint 200+静态历史双读等值）+账实（anchor 链）+计数（D-B6-C 红锚→绿 69 passed） | `` | — | 禁杀共享核/桥（§4.15）；须人类批准 + SI 私有栈（自管核/桥）方可执行；未批不得执行 |  |
| 93 | `case52` | 动作 | B | 需 live | L | —（须 live 全链） | 计数（空窗同内容写 delta=0+核日志 read 零差分）+指纹（SHA256 等值） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b6a_case52 |
| 94 | `case53` | 动作 | B | 需 live | L | —（须 live 全链） | 等值（5s 窗 typed 超时+abort 200 true）+结构（busy/gate 释放）+等值（终态 stop∈四值） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b6a_case53 |
| 95 | `case54` | 动作 | B | 需 live | L | —（须 live 全链） | 等值（fresh locked=true+reason=source_unavailable）+指纹（拒写零盘 SHA256 等值）+波形差分（2.0s 自愈） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b6a_case54 |
| 96 | `case55` | 动作 | B | 需 live | L | —（须 live 全链） | 等值（bar 存在→reload 后不重建+store=0）+计数（badge persist 恢复恰常） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b6a_case55 |
| 97 | `case56` | 动作 | B | 需 live | L | —（须 live 全链） | 等值（accepted payload.session==child）+单调性（三段链段序）+计数（零串扰） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b7_case56 |
| 98 | `case57` | 动作 | B | 需 live | L | —（须 live 全链） | 结构（parentID 逐层）+等值（治理 child 精确命中+零交集）+计数（幂等） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b7_case57 |
| 99 | `case58` | 动作 | B | 需 live | L | —（须 live 全链） | 结构（三零：part/日志/pending）+结构（行为差分：工具面摘除） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b7_case58 |
| 100 | `case59` | 动作 | B | 需 live | L | —（须 live 全链） | 集合（两 sub 不相交+零交叉行）+等值（B 恒 awaiting 至各自裁决）+计数（badge 一一对应） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b7_case59 |
| 101 | `case60` | 动作 | B | 需 live | L | —（须 live 全链） | 指纹（锁窗零写盘 SHA256 等值）+等值（外部 root 可写+互不污染）+计数（62.7s×3 采样锁恒） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b7_case60 |
| 102 | `case61` | 动作 | B | 需 live | L | —（须 live 全链） | 计数（U1 每轮恰 1 行+Homura 恰 1 id 互异）+结构（锚点三段 16 字段）+账实（差分零未归因） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b7_case61 |
| 103 | `case62` | 动作 | B | 需 live | L | —（须 live 全链） | 计数（DOM marker 恰 1）+等值（消息文本+probe SHA256）+单调性（seq 零重复+seqCursor 单调） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b7_case62 |
| 104 | `case63` | 动作 | B | 需 live | L | —（须 live 全链） | 结构（四件+schemaVersion+九段）+等值（BRG state=FAILED+null/reason 合规）+等值（复起恢复） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b7_case63 |
| 105 | `case64` | 动作 | B | 需 live | L | —（须 live 全链） | 结构（链长 6+parentID 逐层）+等值（暗语回传）+计数（ask×6 全 200+pending 0） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b7_case64（selftest 离线；r1/r2 案卷在盘） |
| 106 | `case65` | 动作 | B | 需 live | L | —（须 live 全链） | 计数（51/51+marker 50/50）+结构（part_hist 零 compaction）+账实（closeout 差分全归因） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b7_case65（redfirst 离线；r1/r2 在盘） |
| 107 | `case66` | 动作 | B | 需 live | L | —（须 live 全链） | 计数（400 落盘+哨兵变更帧 4/4）+单调性（seq 全窗单调）+结构（渲染三态机判）+计数（marker 零交叉） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b7_case66（selftest 离线；r1~r4 在盘） |
| 108 | `case67` | 动作 | B | 需 live | L | —（须 live 全链） | 计数（sub 恰 8+U1 同构+零重复 event_id）+单调性（前段恰 accepted 到 question_asked）+计数（Homura=0+pending 0） | `` | — | 本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED | f13_b7_case67（selftest 离线；r1/r2 在盘）；= uncovered_new_path |
