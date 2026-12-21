# 01 · current-note frontmatter 历史 status 键（原文逐字，2026-11-24 锚点净化）
> **来源**：`D:\eureka_agent\current-note.md`（2026-11-24 净化前快照 sha256:`c21e423b51be45e0e512fa831a357486033d18a6a6b9213285b903fb20034a17`；143,228 B / 312 行 / CRLF）；收录 21 个历史断面键 + 2 个重复口径键 + 1 个非 status 历史键（`v10_3_freeze`）
> **抽离日期**：2026-11-24
> **保真声明**：以下为**原文搬运，未改写**（逐行逐字；换行统一 CRLF）
> **关联**：中枢登记 = `ANCHORSHISTORY.md` §四-11 ~ §四-20；物理归档 = `.trae/documents/archive/anchors/purification_20261124/`；现行源 = `current-note.md` 首屏

**口径**：现状键（`status_20261124_closure` / `_r18` / `_f41_closed` / `_disk_reclaim`）与现行保留键（`status_20261119_f702`）不入本档，其压缩前原文 → `03_removed_current_state_20261124.md`。

## 四-11 · 性能线（R18 / R17+ / R17 V16）

| 键 | 原行 | 原字符数 |
|---|---|---|
| `status_20261123_r17plus_report` | L7 | 220 |
| `status_20261123_r17_v16` | L8 | 299 |

```yaml
status_20261123_r17plus_report: "R17+ 语义对齐重做：旧核 10n n21 993.5/1144.8，新核 V16 1179.6/1357.7；旧核仍快 186.1ms（18.7%），p95 快 212.9ms；根因在新桥 B_bridge +328.8ms，新核 kernel -90.3ms、render -24.3ms；child 207.3（−50.4%）n21；808.2 旧 13n 作废。"
status_20261123_r17_v16: "R17 root-stop V16 PASS：valid_n=21/23，D_total p50=1179.6/p95=1357.7ms，真实指针 23/23，KPI DOM click=0，identity 21/21，kernel dropout=0；P5 canonical child-stop 207.3/258.6，root/child 5.69× 属 scope，不判回归；F701-a 后续已按 2026-11-24 人类指令 program-level 闭合（见 status_20261124_closure），P6 暂缓。"
```

## 四-12 · 锚点闭合与 F34 / F701 / F701-a / R13.5 史

| 键 | 原行 | 原字符数 |
|---|---|---|
| `status_20261122_f701a_e2e` | L9 | 289 |

```yaml
status_20261122_f701a_e2e: "F701-a E2E/MDLT/P5 终局：A–F+F6 7/7 PASS；P5 valid_n=21 D_total p50=207.3/p95=258.6（<300），B p50=119.3/p95=128.6，A p50=80.3/p95=143.9；GN-004 PASS_WITH_CAUTION；可再次重跑 R17；F701-a 后续已按 2026-11-24 人类指令 program-level 闭合（W1/TX/BP/IS/R14 作为 accepted residual）；不宣称技术全绿/全局闭合。"
```

## 四-13 · 运行链 / 启动 / 磁盘止血

| 键 | 原行 | 原字符数 |
|---|---|---|
| `status_20261120_startup` | L21 | 704 |
| `status_20261120_dev_restore` | L26 | 848 |
| `status_20261120_guardian` | L27 | 1212 |
| `status_20261121_startup_defects` | L28 | 790 |

```yaml
status_20261120_startup: "2026-11-20 startup 修复（组级，非全局闭合）：start_dev.py 冻结 8ACE927C…D56757（145102B，FREEZE.json/快照一致）；默认 detached、--foreground/--status/--stop；provider 默认 fail-closed（空 key→provider_absent，无 spawn），--allow-no-provider 仅显式 opt-in；S3 exit=0 但 dev 不健康→dev_bringup；HSG 8779 可 attach/disable/failed 可见；launch_dev70_r17.py 改为 --foreground --require-provider，cache 按 offset 对齐（75→23408、76→23409）、per-offset userData/kernel-data、reconcile 20000/10；R17 dedicated 8781/23342 未起→preflight BLOCKED(infra_absent)，offset76 外部 9409→BLOCKED(port_occupied)，23407 只读不杀；真实 provider key len=0→默认/launch BLOCKED(provider_absent)；当前 dev-59/8770/23336/8779/11108 未受影响；F40 A/B/C/D 0 阻断，仍有上述外部 BLOCKED/UNDECIDABLE。"
status_20261120_dev_restore: "2026-11-20 dev 启动链路全局恢复（运行链已通，非全局闭合）：根因三层=①核 10508 孤儿（ppid 9132 已消失、无看护）+ 进程内写网关 8823 accept 停摆（LISTENING + 3 ESTABLISHED 未被 accept + 核自身 SYN_SENT）→ lease/append/counters 全不可用、健康端点白付 ≈2.03s（本机对不可建立连接统一 ≈2s 才 10061；timeout=10s 从未触发）②start_dev 无 prokaryon 看护（detach 后无人回收/重启，全仓无 watchdog）③kernel lease 无 TTL/续约（pid 33776/4096 已死仍 ready）。恢复（人类授权、精确单 PID、无 /T、无按名杀）=停 dev-71/59/桥/核 → lease 与 bridge_instance 改名 .stale-20261120.bak（未删）→ 起唯一 offset=78 栈 → 停 11108 重启 HSG。现状：start_dev healthy/ready；核 30760(23336)、桥 31192(8770)、vite 36252(5251)、electron 36972(23411)、HSG 20780(8779)、b7 28364、shard 30732、root 21988；健康 27ms（原 2045ms）、counters 3053→3054、lease 336 无 409。MDLT=eureka_toggle_live v1.0.0（hard）PASS，wall 19.135s，证据 test_reports/f41/accept78/run-20261120T124830Z/。剩余 P0 设计缺陷未修（故障会复发）+ 核无 DELETE /session。不宣称启动面缺陷闭合。"
status_20261120_guardian: "2026-11-20 新核/新桥看护机制落地 + 多开隔离（A′ 两条独立守护线；非全局闭合）：裁决=A′（kernel_guardian 扩展守新核 + u0_bridge_standalone 守新桥，两个进程不是同一个）+ lease 由守护唯一写方 + 多开可配置两模式(EUREKA_ISOLATION=shared|full) + lease TTL 保持旁路文件(不走 s0601)。已落地：W1 kernel_guardian 多后端(`ProkaryonOwnershipPredicate`/`resolve_backend`/跨后端双核阻断/`half_dead` 写平面判据/写 lease)；W2 u0_bridge_standalone `launch_detached` + start_dev 默认 attach-only + `--legacy-bridge-guard` 回退 + kernelBaseUrl fail-loud；W3 lease TTL 旁路(`<lease>.ttl.json` 30s, env 可覆盖)+HSG 有界重试(10s×6)+runtime_ports 退出 unlink/启动清死 pid+guardian_config 单点收敛；W4 shared/full 两模式(shared: 核23336/桥8770/HSG8779 共享；full: 六端口按 offset 全隔离, 每实例独立 guardian)。生产栈 78(shared)重启后：root 19740 / kernel guardian 9864 / 核 33908(23336) / bridge standalone 22560 / 桥 23496(8770) / HSG 18164(8779)；healthy。实测：杀核 16.2s 复活(gen 1→2, leaseId 换新)、TTL`renewedAtMs` Δ15.1s 单调递增、full 两实例(dev-87/88)六端口全隔离且双向会话零交集、red-first 两跑成立、回归 106+ passed。文档=.trae/documents/20261120_模块0_多开实例MDLT使用指南.md(323 行)；变更档=20261121_模块0_W3收尾与多开隔离.md + 20261120_模块0_新核新桥看护机制落地.md。残余：lease 内嵌 ttlMs 需 s0601(已裁保持旁路)、GN-004 未观察(madoka_inactive)、两 full 并存需起始 avail≥15GB、`--status` 的 kernel.pid 投影滞后于 respawn、守护 PPID 仍为 start_dev(按树整杀会带走)。不宣称全局闭合。"
status_20261121_startup_defects: "2026-11-21 启动面 P1/P2 缺陷收敛（非全局闭合）：D1-D6 全修并红先证通过（改前 22 failed / 4 passed → 改后 26 passed）。D1 `--scope=all` 按名全局杀已彻底删除（`/IM` 计数 0；all 降为 instance 兼容别名+迁移提示）；D2 `--no-kill` 废弃（默认不清场，空操作），docstring/help/行为三处一致；D3 核复用前校验 server.py+--port+--db，不符 fail-loud（真机核 33908 判真）；D4 runtime_ports 无 env 时按 tag 精确读单文件（不再 glob last-wins）；D5 `--status` 的 kernel/bridge.pid 改为实时端口 owner，快照降级 spawn_pid+pid_source（真实 respawn 40364→38544 验证）；D6 无 state 时核对投影 pid==端口 owner，不一致 stop_refused，活 pid 旧 state 拒删。回归：start_dev 5 文件 + lease TTL = 52 passed；py_compile OK。D7（f34 挂起守卫）与 D8（OS 自启）经人类裁决=暂不纳入，已登记为已裁决暂缓（非遗漏）。生产栈全程未动（8 PID 活、5 端口 owner 不变）。文档：新建 .trae/documents/20261121_模块0_启动面缺陷收敛.md；同步 多开实例MDLT使用指南 §2.6/§5/§7 与 STARTUP.md。残余：full 端到端活测因 avail 8870MB 未跑（需 ≥15GB）。不宣称全局闭合。"
```

## 四-14 · MDLT / F41

| 键 | 原行 | 原字符数 |
|---|---|---|
| `status_20261119_f41` | L19 | 278 |
| `status_20261120_f41` | L20 | 376 |
| `status_20261123_mdlt` | L30 | 615 |

```yaml
status_20261119_f41: "2026-11-19 F41 MDLT 加速套件 · 四锚冻结 v1.0.0（开发侧规划支线）：人类 [V] 已批 CP0；12 WP / 4 组级语义层 + 1 直派叶 / 7 批次 T0–T6 / 4 个[P]组 / 实际宽度 2（结构上限 3）/ 深度 2；GN-004 无 HARD（11 SOFT 已处置）；0/12 执行、AGENTS.md 零改动；U7（证据写失败语义）/U11（§4.13·§4.16 文本）未裁；锚点 = .trae/specs/f41-mdlt-acceleration/。"
status_20261120_f41: "2026-11-20 F41 执行态：10/12 WP 闭合；rules-MDLT.md 77 行常驻 + mdlt-machinery（SKILL 61/runbook v1.2.0/4 manifests/mdlt_lib 22 用例/runner 归位）+ 适配器 26 自测 id 全绿（gate off|warn|hard、证据唯一性 S22/S23）+ AGENTS.md §4.13 收敛/§4.16 两处改写 + 手册 110/110 索引；采纳 warn 5/5、hard 3 案 BLOCKED、逃逸 0；WP-2.4 BLOCKED(资源门) FC11 不可判定；GN-004#2 6 HARD（1/3/4 已整改；5=V1/V2/V5 留痕、6=密钥回显 待人类）；任务三值未闭合。"
status_20261123_mdlt: "2026-11-23 MDLT 现状对齐：装置 = rules 77行/8,130B + runbook v1.4.1/286行 + SKILL 64行 + lib 1,038行(三级绑定+ensure_provider_binding) + runner 159行 + adapter 3,482行 + 13 recipes/manifests（R17 支线补 9 条 r17add_*/r17_dtotal_*）; 修复已落地：start_dev seed 注入（11-23 他线改动后仍在）、AgentService agent.model 回填、provider 绑定三级判定 + runner --ensure-binding(exit 0/2/3); lib 测试 31 例双跑; 现实态：共享核 23336 / 桥 8770 当前未运行（仅 8779/23333 在听），按需 start_dev 拉起; MDLT 未见再阻断（人类观察）; 未闭合：U2 陈旧映射404/U3 sessions.index.db 跨实例/U4 madokaEnabled=false/U5 seed 明文/核健康根修/input_ok 抖动/parallel_pairing_full 未演练/多栈 guardian 抢绑; F41 12/12 工作包闭合、任务三值未闭合(待签收)。"
```

## 四-15 · HSG / f37 / 三镜

| 键 | 原行 | 原字符数 |
|---|---|---|
| `status_20261119_hsg` | L17 | 506 |
| `status_20261119_hsg_final` | L18 | 380 |
| `status_20261120_h14f` | L22 | 470 |
| `status_20261120_three_lens` | L23 | 384 |
| `status_20261120_three_lens_relfix` | L24 | 353 |
| `status_20261120_three_lens_docs` | L25 | 270 |
| `status_20261121_hsg_entry_fix` | L29 | 407 |

```yaml
status_20261119_hsg: "2026-11-19 Homura's Gun 全面产品化/B1：contract v2 已 Geass 落 public（anchor_header_v2/anchor_relations/change_record 1.1.0；v1 冻结）；Homura prompt v2 89 行已三份同步且运行时确认；W1 已重启加载（prokaryon/strict，snapshot/pending 200，injection 503 无 index）；B1 44 篇 H-14 v2 真相发布（asserted_status 恢复原文、generation=1/null、2 篇 status declared、3 条 s3a depends_on；body_hash/正文/源 SHA 44/44 不变）；root 874ec35b→3af74ba9，oracle 已显式重钉，selfcheck PASS；V=unknown 44 为 assert_status 原文结果；H-14f 未签、B2/B3/UI 未迁、probe_v3 有 10 条旧预期待重基线。"
status_20261119_hsg_final: "2026-11-19 HSG 机器链收口（非人类闭合）：B1.1 root 6db48b4e（旧 3af74ba9）；f37 evidence refresh only；body_hash 44/44；B2 59 CONDITIONAL_PASS（R2 resolved；3 out-of-scope；另 f41 新目录 out-of-scope）；B3 86 PASS_WITH_RESIDUAL（62/12/12、74/8/4）；W2 default static + ?source=prokaryon；probe_v3 467/0；W3 MDLT 3/3；B1.1 R1 PASS；H-14f/C-HSG-6/C-HSG-12 未签；8781 有 503 flake；H-14/F37 不闭合。"
status_20261120_h14f: "2026-11-20 H-14f 审阅包刷新（人类签收仍未发生）：REVIEW_PACKAGE_20261120.md 22,744B/sha c2e7cdbb…507fd8c65；44 docs=44 claims、header v2 44、body_hash 44/44；root 6db48b4e…（五方一致）；counts 30/13/1；relations 3（s3a→s1/s2-b/s2-continuity，depends_on）；state44 1a9e8f67、oracle f15b802a、snapshot 83ce1a63、f37 H14 37c4df2a；独立复核 PASS_WITH_CAUTION（唯一 CAUTION=旧包正文未改不可独立证明；13 处 §二 旧 evidence hash 已披露）；H-14f/C-HSG-6/C-HSG-12/H2 全部 false/未签；B2 59/B3 86/W2/W3 残余已列入；不宣称 H-14/F37 闭合。"
status_20261120_three_lens: "2026-11-20 三镜组级包（非全局闭合）：global 135 / unclosed 19 / archive 116；rings 30 closed + 18 declared + 1 unverified；archive band 86（legacy all archived）；root d7c02b25…25928，root_leaf_count=135；producer v3 + UI 同画布三镜；新快照/发布链删除 active/current/fixed；H14 30 closed 归档、14 未闭合；F701 5 未闭合；T3 独立 A 38/38、B 35/35；人类签收未做；OI-1 死代码、OI-2 public active 枚举待清；不宣称 H-14/F37 全局闭合。"
status_20261120_three_lens_relfix: "2026-11-20 三镜关系回归修复：v3 快照恢复 H14 3 条真实 depends_on（s3a→s1/s2-b/s2-continuity），UI 真实关系 3 / demo 10 / 合计 13；全局可见 3 / 归档 3 / 未闭合 0；root d7c02b25…25928 与 135/116/19/30/18/1/86 全部未变；独立复核 A PASS 62 checks+3 RED、node 23+4 RED、B 22+3 RED；修复叶 `ses_e0782beafffeqKL8CnSiG4q3Xz`，独立复核 `ses_e0770b530fferaJ04swHsd84Hh`；不宣称全局闭合/人类签收。"
status_20261120_three_lens_docs: "2026-11-20 三镜人类包整合：HUMAN_REVIEW/OPEN_ITEMS 补入关系修复 3/10/3/3/0 与独立复核；D-1/D-2/D-4 已处理，D-3 历史死代码清理 defer（未修）；OI-1/OI-2/OI-3 保留 open/deferred 且不阻断本次签收（除人类另行要求）；文档整合叶 task_id=ses_e07652090ffeQmXvc7sX24kM2D（task 返回未显式捕获，已由主线程登记）；不宣称人类签收/全局闭合。"
status_20261121_hsg_entry_fix: "2026-11-21 HsgEntry 空页根因已修：8779/?source=prokaryon 为 live 空态 0（非三镜数据丢失）；HsgEntry 默认 URL 改为 http://127.0.0.1:8779/ 静态 v3 135；ui/dist 重建（index.js 673522B sha 3c467125…）；F40 build/typecheck 2/2、vitest 40 tests、Playwright 8779 19/19 + red-first 2/2；默认 DOM 135/19/116、rings 30/18/1、band 86、真实关系 3；live ?source=prokaryon 仍显式空态保留；task_id=ses_e02b78a1bffeNuLkW5go9Ax937；不宣称全局闭合/人类签收。"
```

## 四-17 · 核潜力审计 / F702 / 人类轴心 UI 复测

| 键 | 原行 | 原字符数 |
|---|---|---|
| `status_20261118` | L14 | 617 |
| `status_20261119` | L15 | 707 |

```yaml
status_20261118: "2026-11-18 核潜力审计（隔离双核 × 9 格 × 21 样本，经 F40）：已兑现 终态 −65.7%（p50 2239.7→767.3ms）/ 建会话 −53.1% / 消息读 −68.5%；剩余潜力 7 项可量化 + 2 未定量 + 1 UNDECIDABLE；缺陷 28（v1.1；P0 3 / P1 10 / P2 15：G01 SSE 50ms 新建 TCP→端口耗尽 M*≈6.33；G02 工具轮 3/4 硬截断；G03 终态 6 vs 14 字段→桥 /state 503+~600ms；新增 W4-06 UI 不认 canonical terminal、W4-07 mirror 静默回落 4096）；U1–U8 覆盖 6 已补齐 / 1 部分（U3）/ 1 已设计测量（U8）。人类裁决：D1 工具轮不设产品硬上限（保留非计数安全阀）；D2 G01/G03 归 R15 后新适配支线；D3 bash 放开为完整受治理 shell；D4 先静态补覆盖、P0 修完跑 Baseline v1（n≥50）；D5 授权落盘。报告=test_reports/kernel_potential_audit/final/REPORT.{html,md}；诊断档=.trae/documents/20261118_模块0_核潜力审计总报告与裁决.md；G2 已同步；R15 未闭合。"
status_20261119: "2026-11-19 人类轴心 UI 复测（真实 Cherry，self-iteration，F40）：旧核+eureka S1 H1 1914.4 / H2 2165.0 / H4(点击停止→终止可见) 1602.0ms（n=21/21/5）；新核+eureka S2 H4 1068.9ms（−533.1），但 H1/H2 **BLOCKED(renderer_event_contract_mismatch)** 0 样本。**新 P0 G20**：新核 SSE `part.text`/`message.assistant` 未被桥 `DELTA_EVENT_TYPES`（u0_http_bridge.py:2843-2848）与主进程 `TYPE_MAPPERS`（EurekaAgentService.ts:785-813）识别 → assistant block unknown、`.message-assistant=0`；核侧 user+1/assistant+1 已完成。缺陷计数 28→29（P0 4 / P1 10 / P2 15）。2.24s 为 11-18 18:32 窗口历史值，同臂 11-19 0.92–1.18s，跨窗对比作废；B8 是 5 轮总和（旧核 eureka 14.6–19.3s，单轮 ~3s）。F34 D_total ~0.35s vs H4 1.6s = UNDECIDABLE(instance/predicate，待分解)。报告 v1.3；S2 H1/H2 待 G20 修复后补测；S0(Madoka OFF) 未测。"
```

## 四-19 · 2026-11-07 ~ 11-15 旧现状断面与旧七字段

| 键 | 原行 | 原字符数 |
|---|---|---|
| `status_20261108_f3a` | L12 | 263 |
| `status_20261109_f35` | L13 | 452 |

```yaml
status_20261108_f3a: "F3-A（UI 唯一模式通道）机器面 + 加固 + 受控 contract live + 8770 token gate 已闭合（GN-004 final2 = 警示放行，无 SOFT_BLOCK）；8770 最终 pid 24132（加载 06:01 bridge；无 guardian，需恢复看护）；未闭合：human Cherry UI live / b7 persistentInconsistencies=13 / 生产 8770 正向令牌路径 UNDECIDABLE。"
status_20261109_f35: "F35 V4 已获人类批准并全冻结；代码级接线完成（catalog 22 条全指 assets/audio/v4、question_asked、settings v2 + 212、root_pacing 三段触发链；F40 桥/guard/vitest 全 PASS）。2026-11-09 12:45:17 整机意外关机（Kernel-Power 41），12:52:22 重启；当前（20:21）共享栈已由他方恢复：核 4096=PID 20004 + kernel guardian=PID 8988、桥 8770=PID 3084（新路由在线，无令牌 POST=403），5173/23333 FREE；F34-E guard 仍未运行（heartbeat 陈旧于 12:47）→ root_pacing 生产者缺位；V4 运行态 UI 未起；真实起搏+发音未诱发；typecheck:web BLOCKED(resource)；F35 未全局闭合。"
```

## 四-20 · AGENTS 状态段旧口径与 2026-11-07 追加

| 键 | 原行 | 原字符数 |
|---|---|---|
| `v10_3_freeze` | L4 | 609 |
| `status` | L10 | 216 |
| `status_20261107` | L11 | 325 |

```yaml
v10_3_freeze: "2026-10-23 批准；test_reports/f27/redesign/v10.3-frozen；H1=A/H2=E/H3=D/H4=A 已裁；GN-004 第十次 R0 就绪终审=警示放行（P0=0）；M13 共享记录/H4 措辞修正/background M3 纳入 已裁；R0-M13 修订包已交付（G0-r2）→ GN-004 阻断 → 修复批 → 复审 `ses_e974cea84ffevDL6sALhNYHG7P` = 警示放行（P0=0）；包 A/F 已获人类批准；人类 21:56 批准 → 旧 s0601 `m13-terminal-record-1.1.0-20261023` 因 Geass 派发时核不可达、桥重启 P4-2 失败关闭（无派发记录）→ 2026-10-23 22:03 首发 / 22:11 注释口径修正后按人类显式授权直接写入 public 1.1.0（15937B/md5 `59d118f…`；校验 36/36 PASS）；GN-004 `ses_e96eb55b1ffeLQaX6pU0w1PMjh` = 警示放行（P0=0，观察项已修）；public 写入完成，但内核修改未开始，R0-M13 已闭合（警示放行级，GN `ses_e96dc4282ffec9U0LdsqFUtd61`；O-1~O-3 已登记）；W1-β 未闭合"
status: "2026-11-07 现状对齐：S5 阶段 E · W1 进行中；F40 唯一测试入口适配器已落并上提 AGENTS；f39 run-state T10/T11/T13(B/root)/LIVE-1/2/3 经适配器 PASS，T10 main runId 逐字一致未完成；f24-golden-baseline v4 GN-004 T1-R4 阻断（HARD-5），GB1 未开启；当前先做锚点净化，不跑测试。"
status_20261107: "S5 阶段 E · W1 进行中；F40 唯一测试入口适配器已落并上提 AGENTS §4.13/§4.10/§4.16；f39 run-state T10/T11/T13(B/root)/LIVE-1/2/3 经适配器 PASS；f39 T10 main runId 逐字一致未完成（runId parity 任务因直跑探针卡死被取消，无适配器证据）；cherry renderer-browser/typecheck 已获人类批准 1536MB 但未复跑；f24-golden-baseline v4 GN-004 T1-R4 = 阻断（HARD-5），GB1 未开启；当前先做现状对齐与锚点净化，不跑测试。"
```

