# 02 · current-note 历史 / 过程 / 重复块（原文逐字，2026-11-24 锚点净化）
> **来源**：`D:\eureka_agent\current-note.md`（2026-11-24 净化前快照 sha256:`c21e423b51be45e0e512fa831a357486033d18a6a6b9213285b903fb20034a17`；143,228 B / 312 行 / CRLF）；收录 161 个下沉块（历史断面 91 + 过程/重复/追加）；现状块与现行约束块原文见 03 档
> **抽离日期**：2026-11-24
> **保真声明**：以下为**原文搬运，未改写**（逐行逐字；换行统一 CRLF）
> **关联**：中枢登记 = `ANCHORSHISTORY.md` §四-11 ~ §四-20；物理归档 = `.trae/documents/archive/anchors/purification_20261124/`；现行源 = `current-note.md` 首屏

| 分区 | 块数 |
|---|---|
| 四-11 性能线（R18 / R17+ / R17 V16） | 3 |
| 四-12 锚点闭合与 F34 / F701 / F701-a / R13.5 史 | 87 |
| 四-13 运行链 / 启动 / 磁盘止血 | 5 |
| 四-14 MDLT / F41 | 4 |
| 四-15 HSG / f37 / 三镜 | 6 |
| 四-16 S5 并行 / GB2 / Rb+ / 刺探轮 | 18 |
| 四-17 核潜力审计 / F702 / 人类轴心 UI 复测 | 3 |
| 四-18 事故登记 | 16 |
| 四-19 2026-11-07 ~ 11-15 旧现状断面与旧七字段 | 16 |
| 四-20 AGENTS 状态段旧口径与 2026-11-07 追加 | 3 |

---

## 四-11 · 性能线（R18 / R17+ / R17 V16）

| 原行 | 块首（去粗体） | 字符数 |
|---|---|---|
| L40 | 2026-11-24 R18 主线（root 显著优于旧核；child p95 尾部 FAIL；非全局闭合）：① R18 | 1191 |
| L42 | 2026-11-23 R17+ 语义对齐重做（root 旧/新 10n n=21；非全局闭合）：① R17+ 旧核按 V | 728 |
| L44 | 2026-11-23 R17-RERUN-V4/V16 root-stop PASS（KPI 重跑；非全局闭合）：① 真 | 1303 |

> **2026-11-24 R18 主线（root 显著优于旧核；child p95 尾部 FAIL；非全局闭合）**：① R18 产品修复：`modules/模块i_EurekaProkaryon/session/execution.py` 的 `interrupt()` 在 terminal durable 后改为后台守护 join，202 不再同步等待 worker；`EUREKA_INTERRUPT_JOIN_SYNC=1` 回滚；`test_cancel`/`test_terminal_route`/`test_run_revival` 20/20 绿；变更档 `.trae/documents/20261124_模块0_R18停止时延内核join异步化.md`。② **root fix-arm**：F40 hard、真实指针、10n、V16 frozen predicate、n=21 PASS；**811.4 / 976.0ms**（p50/p95） vs 旧核 **993.5 / 1144.8**；p50 −182.1，5000 bootstrap 95% CI [−286.6,−98.2] 上界<0；p95 −168.8。③ 分段：A_kernel 495.0→268.7，B_bridge 629.1→481.0（−148.1），C_render 141.3→73.5；B_bridge 残差仍高于旧核 300.3。④ **child fix-arm**：正式 n=21，p50 **209.8**（R17 P5 207.3），p95 **2049.1**，3 尾 392.3/2049.1/2814.1；verdict **FAIL(p95>300)**；尾因跨进程分裂、低 avail 带/段位，非确定性产品逻辑，未改阈值。⑤ 报告：`test_reports/r18/R18_REPORT.{html,md}`、DATA/CSV、4 图；TBD=0/禁用词 0/不可比 0；root 811.4 与 child FAIL 同报。⑥ 安全：R18 早前误打印 `opencode.json` 泄露 DeepSeek key；已脱敏 20 处、残留 0（清单 `.trae/documents/20261124_模块0_R18密钥脱敏清单.json`），**建议轮换该 key**。⑦ 最终报告：`test_reports/r18/R18_FINAL_REPORT.html/.md`（R1–R18 总结归档版；Fig1 保留并按要求标注，Fig2 root 旧/新并标注旧核同新桥/新策略；Fig3/4 不入总报告）。⑧ 未闭合：child p95 尾部、B_bridge 残差、Delta 队头/停止确证量化；不宣称 F701-a/全局闭合。

> **2026-11-23 R17+ 语义对齐重做（root 旧/新 10n n=21；非全局闭合）**：① R17+ 旧核按 V16 冻结 root flip 谓词重跑 **10-node n=21**：旧核 **993.5 / 1144.8ms**，新核 V16 **1179.6 / 1357.7ms**；旧核仍快 **186.1ms（18.7%）**、p95 快 212.9ms。② 旧核 6/21 暂停后根回 running；剔除后 p50 1058.7（n=15），仍快。③ 插桩根因：新核 kernel abort 更快（A_kernel 404.7 vs 495.0，−90.3ms），render 也略快（141.3 vs 165.6，−24.3ms）；但 **新桥 B_bridge 多 328.8ms**（629.1 vs 300.3），形成 +214.3ms（mean）净差。④ child 主表：417.6→207.3（−50.4%），p95 692.8→258.6（−62.7%），n=21。⑤ 旧 13n 808.2 已作废（root activity=waiting_children / 13n / 非 V16 10n 事件），不进图表结论。⑥ 报告与证据：`test_reports/r17plus/R17PLUS_REPORT.html/.md`、`arms/old_root/runs/OR_N21_10N_POLICY/{SUMMARY,DECOMP}.json`、`r17_rerun_v4_20261122/runs/R17_ROOT_N21V16/DECOMP.json`；不宣称 F701-a/全局闭合。

> **2026-11-23 R17-RERUN-V4/V16 root-stop PASS（KPI 重跑；非全局闭合）**：① **真实指针**：R17 root-stop 全部 KPI 样本 `Input.dispatchMouseEvent`，23/23 real/trusted≥2/inAnchor/dom_click=false；KPI DOM click=0。② **V16 PASS**：attempts 23 / valid_n=21；`D_total p50=1179.6ms / p95=1357.7ms`（min 841.6 / max 1358.4）；identity 21/21=0.0ms（instrument_consistency）；max_node 全 10；valid 全 interrupted；root DOM `t_ui_basis=state:cancelled`；kernel dropout=0；10048/SHARD_DOWN 本 run 0 新增；wall 1482.9s/3600。③ **失败/分桶**：`dom_flip_missing`×2（DOM succeeded 不计 stop）；`natural_completion=0`；completed 只单列，不入 root-stop。④ **P5 对照**：P5 canonical child-stop p50 207.3 / p95 258.6；R17 是 root-stop，root/child 5.69×/5.25×，按契约 >2× 属 scope，不判 P5 回归；C2 P5 same-stack n=0 -> cannot_compare；C3 分解 no_data。⑤ **运行时根因**：`event_port._get` 每 SSE 读新建 TCP -> WinError 10048；改 keepalive 池；246 个孤儿 shard 精确 reap；children=3（1+3+6=10）；证据 `test_reports/r17_rerun_v4_20261122/**`、变更档 `.trae/documents/20261123_模块0_kernel_10048_稳定化.md`。⑥ **独立复核**：CMP8 21/21 逐样本一致；V16 与旧 V4/V6/V7/V8/V12/V13/V14/V15 case_id 交集 0，未拼旧样本。⑦ **状态**：仅 R17 root-stop KPI 重跑 PASS；F701-a 整体仍 **未闭合**，P6 仍暂缓；不宣称全局闭合。⑧ 清场：R17 六口全空、shard_worker=0；Cherry 23333=28632 未动；共享核/桥未起。证据/回滚：`test_reports/f701a/review/r17_rerun_v4_v16_20261123/`（gen8 note `31fad1b9…` / tasks `8348ceec…` / FIXED `ae89e212…`）。


---

## 四-12 · 锚点闭合与 F34 / F701 / F701-a / R13.5 史

| 原行 | 块首（去粗体） | 字符数 |
|---|---|---|
| L38 | 2026-11-24 锚点闭合：F34 + F701 + F701-a（program-level；接受残余）：① 人类 | 945 |
| L46 | 2026-11-22 F701-a E2E/MDLT/P5 终局（可重跑 R17；非 F701-a 全局闭合）：① A– | 1543 |
| L90 | 2026-11-17 F701-a 推进现状（最新）：共享核 4096=15880 ready；桥 8770=25864 | 635 |
| L114 | 2026-11-10 F701 裁决（主线程，S5 内特殊支线）：F701 纳入 S5，作为新核前置/并行特殊支线；F3 | 456 |
| L115 |  | 1 |
| L116 | 2026-11-10 F701 C1 状态：A0 八包已落并过唯一入口集成；E0 已真跑（不是 UNMEASURED）： | 350 |
| L117 |  | 1 |
| L118 | 2026-11-10 F701 M2 诊断：真/假双口径已跑（real=DeepSeek `deepseek-v4-pr | 395 |
| L119 |  | 1 |
| L120 | 2026-11-10 v47 纪律：`AGENTS.md §4.13` 新增真实 provider 模型 ID 固定 ` | 224 |
| L121 |  | 1 |
| L122 | 2026-11-10 F701 E0c（flash）：E0c real(`deepseek-flash`) closed | 377 |
| L123 |  | 1 |
| L124 | 2026-11-10 F701 E0c 补门：AEP 四键（AEP-3/aep_scale_events/aep_oom | 390 |
| L125 |  | 1 |
| L126 | 2026-11-10 F701 E0c 门全过：A0 已修纯文本误调工具（`tool_intent` 硬门；p0/p3  | 333 |
| L127 |  | 1 |
| L128 | 2026-11-10 F701 G-V3-a 就绪（待人类）：`G-ROUND-GO(E0c)=true`；E0c re | 373 |
| L129 |  | 1 |
| L130 | 2026-11-10 人类批准：G-V3-a 批准继续全面工程；V2 5 件契约已提交（`f701-a0-compat- | 179 |
| L131 |  | 1 |
| L132 | 2026-11-10 F701 E1：P1 四项已修（流式不 churn / 多 tool 因果 / scale hea | 289 |
| L133 |  | 1 |
| L134 | 2026-11-10 GN-004（独立）= BLOCK：E1 预注册落在 baseline 之后约 7m21s（G1  | 304 |
| L135 |  | 1 |
| L136 | 2026-11-11 人类裁决（F701 性能证据升级）：N=20 为解锁门；N=20 达成后才允许启动 N=50（永久 | 285 |
| L137 |  | 1 |
| L138 | 2026-11-11 进一步裁决：不做简单重跑。F701 升级为 E2 Benchmark（架构性能证据包）：先设计（假 | 242 |
| L139 |  | 1 |
| L140 | 2026-11-11 E2 基准结果：W1（fake，核架构）M1 20.8×、有效事件吞吐 5.78×、M3 不劣化； | 408 |
| L141 |  | 1 |
| L142 | 2026-11-11 E2b 完成：AR1 已修（W2 M1 390.5→223.0ms，1.75×；E2 的 2032 | 413 |
| L143 |  | 1 |
| L144 | 2026-11-11 E2b N=50/100 补跑：W1 fake N=50 63.1×、N=100 1892×（ba | 335 |
| L145 |  | 1 |
| L146 | 2026-11-11 E2b 容量修复：`--n-shards auto`（N=50→5 shards/容量80；N=1 | 452 |
| L147 |  | 1 |
| L148 | 2026-11-11 V5 批准 + 冻结令：正式进 FULL 前，先在 `modules/模块i_EurekaProk | 166 |
| L149 |  | 1 |
| L150 | 2026-11-11 冻结完成：受试体冻结 `modules/模块i_EurekaProkaryon/_freeze/E | 308 |
| L151 |  | 1 |
| L152 | 2026-11-11 FULL 推进至 V6 门：FULL-BUILD 三组（执行面 autoscaler/settin | 497 |
| L153 |  | 1 |
| L154 | 2026-11-11 V6 前置裁决：人类授权 Cherry/renderer 挂载 + 批准 V2 5 件；但 P1  | 236 |
| L155 |  | 1 |
| L156 | 2026-11-11 P1/D-T2 修复：fixed 容量 4 层收敛（N 派生 shard + ready 自检 + | 321 |
| L157 |  | 1 |
| L158 | 2026-11-11 Cherry 挂载完成：`ProkaryonSettings.tsx` + `SettingsPa | 376 |
| L159 |  | 1 |
| L160 | 2026-11-11 V6 = 有条件批准：F701 可交付状态成立；条件 = V2 5 件 public 落盘、完整  | 240 |
| L161 |  | 1 |
| L162 | 2026-11-12 运行栈恢复 + F34 R11：共享核 4096/桥 8770/Cherry 23333 已恢复； | 601 |
| L163 |  | 1 |
| L164 | 2026-11-12 F34 R12 小规模（人类授权一轮）：小规模档 = R5 档 `single n=8`（3 对  | 501 |
| L165 |  | 1 |
| L168 | 2026-11-12 人类裁决（F701 V2）：批准五件契约 `f701-a0-compat-v2-001..005` | 190 |
| L169 |  | 1 |
| L170 | 2026-11-13 F34 R13（N++）：按 `r12_equiv3/decision/DECISION_NPLU | 492 |
| L171 |  | 1 |
| L174 | 2026-11-13 R13.5 因果诊断：按 `test_reports/f34/r13_5/R13_5_GUIDE. | 623 |
| L175 |  | 1 |
| L178 | 2026-11-13 F701 接线修复（R13.5 后续）：A0-wiring 由 `WIRING_FAIL` → P | 475 |
| L179 |  | 1 |
| L180 | 2026-11-13 F701 provider/端到端：真实 provider turn PASS（session ` | 650 |
| L181 |  | 1 |
| L182 | 2026-11-13 R13.5 最终 campaign（task/bash + A0/A1/A2 + B-new）：P | 1032 |
| L183 |  | 1 |
| L184 | 2026-11-13 人类裁决（R13.5）：选 A —— 补 prokaryon task/bash + A0-sta | 241 |
| L185 |  | 1 |
| L186 | 2026-11-13 R13.5 完成（A 路线）：task/bash PASS（最小 general child +  | 765 |
| L187 |  | 1 |
| L188 | 2026-11-13 R13.5a（系统崩溃后已落盘）：152ms 矛盾归因 = 度量定义错配 + 真实停机链；`A_m | 636 |
| L189 |  | 1 |
| L190 | 2026-11-13 R13.5a 独立中层续接收口：新独立中层核验 `PASS_WITH_RESIDUALS`，8 处 | 509 |
| L191 |  | 1 |
| L192 | 2026-11-13 R13.5b 彻底归因（新独立中层）：preflight 59ms = 新核配套（truth 腿  | 937 |
| L193 |  | 1 |
| L194 | 2026-11-14 人类裁决（R13.5b P0-2）：授权该次 `public/schema/anchor/*` 7 | 163 |
| L195 |  | 1 |
| L196 | 2026-11-14 R13.5c 直接拆段：新独立中层 + popper/G0；B_render 全段直接时间戳（n= | 876 |
| L197 |  | 1 |
| L198 | 2026-11-14 R13.5c closure 补拆（同中层续接，0 新 live）：post_idle case2 | 596 |
| L199 |  | 1 |
| L200 | 2026-11-14 R13.5c 统计分析追加：#6=`p10_b_new_r135b_6:0`、#11=`p10_b | 759 |
| L201 |  | 1 |
| L204 | 2026-11-13 F701 端到端 provider + R13.5 恢复：端到端真实 turn PASS——显式  | 853 |
| L205 |  | 1 |

> **2026-11-24 锚点闭合：F34 + F701 + F701-a（program-level；接受残余）**：① 人类明确指令闭合三线；F34 四锚 append 闭合段（`已闭合（program-level, human directive 2026-11-24）`），accepted residual = O2/O3、G5/G8、D_DOM 触发/commit→paint、片墙过程违规、T1/T8 未重跑、B-old/A2 复用旧栈等；变更档 `.trae/documents/20261124_模块0_F34_F701_F701a闭合.md`。② F701 固定锚点 gen17→18（FIXED `f2a67af3…`；note §十八 / tasks §三十三），status=`已闭合（program-level）`；accepted residual = P1 容量/就绪、D-T2、s0601 文本、renderer 挂载、M3/M4、baseline/W1 N=100、spec/topology/checklist 机械头仍 gen17/未闭合、child p95 尾部。③ F701-a gen8→9（FIXED `21d64ef0…`；note §十七 / tasks §十五），status=`已闭合（program-level）`；accepted residual = W1/TX/BP/IS/R14 尾、ledger 52/blocking25/STILL_NOT_ELIGIBLE 原值保留、child p95 尾部、P6 暂缓。④ `anchor_validate` PASS/block=0/warn=2（F701-a 两份 legacy AH-MISSING）；Homura 证据 `test_reports/homura_closure_20261124/**`。⑤ **不把 accepted residual 写成技术全绿**；产品/端到端/全局未闭合。⑥ 现状基线以 R18 为准：root 新核 811.4/976.0 vs 旧核同新桥 993.5/1144.8（n=21，显著）；child R18 p50 209.8。

> **2026-11-22 F701-a E2E/MDLT/P5 终局（可重跑 R17；非 F701-a 全局闭合）**：① **A–F + F6 = 7/7 PASS**（F40 hard，最终代码）：A P0 四步 real；B 普通 UI 面板开 +12.6ms interrupted；C hit-area ownRect 非 0 四步；D 核/桥 `/state` 200、unknown 404；E root durable-only adopt 200 n=2；F 3 并行 task 3/3；F6 6 并行 task 6/6 → terminal，DOM 7 节点全 succeeded、add enabled。证据 `test_reports/f701a/e2e_final_20261122/`。② **P5 KPI PASS**：`p5_20261121_final` valid_n=21，D_total p50 **207.3ms** / p95 **258.6ms**（<300），A_main p50 80.3 / p95 143.9（唯一 381.8 归 A，不归 renderer），B_render p50 119.3 / p95 128.6，identity 21/21，root-stop=0；证据 `test_reports/f701a/p5_20261121_final/REPORT.md`、`samples.jsonl`、`runs/finalize-035511/p5-final`。③ **工具调度**：`tool.call` 先写 + 3/4/2 上限解除；根因 shard stderr PIPE 填满、dispatch 阻塞 + lease 过期、SSE `: hb` 被丢弃；修复后 6/8 并行全落账、38.95s 长等待 `kernel_frame_stall=0`；guardian 三上限键已从 launch 源剔除。④ **renderer**：`store-before-VM` + per-node facts store + narrow chat/canvas + detail defer；默认三开关 unset=ON；store-first 时帧块实际 `defer-block`（详情卡 inline 是另一口径）；回滚开关保留。⑤ **GN-004 独立复核** = **PASS_WITH_CAUTION**（`ses_e003d6ceaffefQgll3Wb7CSE0J`）：P5 逐字复算一致、无 HARD；SOFT-A n=21 恰卡下限 + 1 条 `b1#3` 结构性排除，SOFT-B 终局只引 `p5_20261121_final`，不得引 renderer §6“21=BLOCKED/不满足”。⑥ **状态**：F701-a 整体仍 **未闭合**（W1/TX/BP/IS/R14/closeout 未变）；仅 E2E + MDLT + P5 KPI 门通过，**可以再次重跑 R17**；不宣称 F701-a/全局闭合。⑦ **环境残余**：kernel guardian churn、CDP 握手超时、WinError 10048、preflight bridge_up 偶发 false；已登记，不影响本次 PASS 判定。证据/回滚：`test_reports/f701a/review/r17_e2e_p5_final_20261122/`（gen7 note `a8fea3dd…` / tasks `bbc85ea0…` / FIXED `4c2843c4…`）。

> **2026-11-17 F701-a 推进现状（最新）**：共享核 4096=15880 ready；桥 8770=25864；dev 8688/34464 与 Homura UI 28548 属隔壁线程，未碰。**V2 1.1.0 已落盘并收口**：`public/schema/terminal/` 10 文件 + `U0_kernel_adapter.pyi 2.1.0` + 根/族 CHANGELOG；`run_start_seq` 1.1.0 已落；`V2_LANDING_PACKAGE` MANIFEST 同步 1.1.0；`verify --landed` **12/12**、package 14/14、G-5 25/25、RED 17/17 + GREEN 22/22；08:20:05 写者已由人类确认=隔壁线程；`interface_stub/__pycache__` 保留登记。TX-3/4A/5/6/7、BP-2/3/7/8、adapter map、TX-4 actual exec、BP 7d model 完成未闭合；TX-4 残余/s0601 错误码命名空间等仍开；INT 2A/A′ 门 + completed B 已实现；S3/S4 通道 B；E4b live r5 2048 被 2224.137 阻断，U-42 冻结；崩溃不可归因；P0 未排除。F701-a 仍不可进入 closeout；R14 未跑；其他 S5 暂停。

> **2026-11-10 F701 裁决（主线程，S5 内特殊支线）**：F701 **纳入 S5**，作为新核前置/并行特殊支线；**F34 立即冻结**（R1–R10 证据保留，F701 完成并接线后再解冻 R11）。V2 = **A0 立即冻结契约/改名**（走 s0601 + Geas，不直写 `public/`）；V3 = **G-V3-a / G-V3-b 两门 + HTML/Python 证据**；V4 = **默认不启用 process-per-agent 隔离层，触发再裁**；V5 = **GN 三段全过才进 FULL**；V6 = **FULL + 全接线 + MDLT + 回归 + GN-004/人类终审后交付**。F701 写面仅 `.eureka/specs/F701_eureka-prokaryon/`、`modules/模块i_EurekaProkaryon/`、`test_reports/f701_eureka_prokaryon/`；不碰共享核/桥/23333。
>
> **2026-11-10 F701 C1 状态**：A0 八包已落并过唯一入口集成；E0 已真跑（不是 UNMEASURED）：M1 p50 **63.5ms vs baseline 461.0ms（PASS, 0.138）**；M2 **1.576 vs 12.041 eps（FAIL, 0.131）**；M3/M4 PASS；`verdict=not_met`、`G-ROUND-GO=false`、F0 未启动；`E0-SEM` BLOCKED（fake provider）、`secondary_aep` MISSING。G-V3-a = PARTIAL（HTML+Python 图已出）。F34 保持冻结。当前卡点 = M2 口径、真实 provider/SEM、V2 契约提交路径。
>
> **2026-11-10 F701 M2 诊断**：真/假双口径已跑（real=DeepSeek `deepseek-v4-pro`，N=20，只读 auth，不落 key）。raw 比值 fake 8.70× / real 9.35×（fake 代理相对误差 6.95%，比值方向可用）；整轮 events/s 仅 1.28×，分解为窗口占比 4.46× × 粒度 1.71×；base 有效事件 462/855（54%），A0 300/500。结论暂定 **实验语义缺陷**（非最终；closed-loop 未测）；A0 缺 `session.created` = 真功能缺口，须 REWORK；A0 无模型执行面。下一步 = E0b closed-loop + A0-REWORK（补 session.created + 模型执行面）+ 口径修正提案（不改本轮 verdict）。
>
> **2026-11-10 v47 纪律**：`AGENTS.md §4.13` 新增真实 provider 模型 ID 固定 **`deepseek-flash`**；不得自行改用 `deepseek-v4-pro` 等。此前 F701 real 臂使用 `deepseek-v4-pro` 的结果降级为 **exploratory，不得作闭合证据**；须用 `deepseek-flash` 重跑 real 臂。密钥只读注入、不复制、不落盘。
>
> **2026-11-10 F701 E0c（flash）**：E0c real(`deepseek-flash`) closed-loop N=20 完成——baseline 0.5 cps vs A0 22.4 cps（44.8×），事件/s ~4.9×；`E0c-VERDICT=met`，93/93 自检，旧 E0/E0b verdict 未改。SEM real 3/3 prompt 文本等价、tool 序列等价、seq 无空洞，但 `SEM=partial`；AEP 4 键（write token/scale counter/OOM/抢占）不可判，`AEP=undecidable`。`G-ROUND-GO=false`，F0 未启动，G-V3-a 仍 PARTIAL。下一步 = AEP 注入夹具 + SEM 扩样 + V2 提交准备。
>
> **2026-11-10 F701 E0c 补门**：AEP 四键（AEP-3/aep_scale_events/aep_oom/aep_split_brain）已补齐并 **PASS**；M4 分母修正 0.5 vs baseline 1.0。SEM 扩样仍 **partial**：4 个 prompt 中 3/4 文本严格相等，唯一缺项 = A0 在纯文本 prompt 上**未请求却调用 `f701_echo`**（p0/p3）——真实产品缺陷，须修 A0 后重跑，不得当可接受偏离。`G-ROUND-GO=false`、F0 未启动。V2 5 个候选 schema + payload 已备（`compat/proposed_schemas/prokaryon/`、`run_e0c/V2_SUBMIT_PAYLOAD.json`），未提交、public 零写入。
>
> **2026-11-10 F701 E0c 门全过**：A0 已修纯文本误调工具（`tool_intent` 硬门；p0/p3 无 tools，p2 真触发）；SEM 重跑 **pass**（4/4 文本等价、tool 样本真实、honesty 4/4）；AEP **pass**；`G-ROUND-GO=true`，F0 与 **G-V3-a** 已产出（HTML + 6 图）。F0 新发现 **P0 AR0-5**：readmodel 未消费 A1 事件（`rm_message=0/rm_part=0`，读面看不到对话）；**AR0-4**：healthz 缺 6 计数器。下一步先修这两项并更新 G-V3-a，再交人类 V3-a 审阅；V2 仍待提交。
>
> **2026-11-10 F701 G-V3-a 就绪（待人类）**：`G-ROUND-GO(E0c)=true`；E0c real(flash) M1 409.0→31.5ms、M2 0.5→22.4 cps（44.8×）、M3/M4 PASS；SEM pass、AEP pass；P0 AR0-5（readmodel 消费 A1 事件）与 AR0-4（healthz 6 计数器）已修，138 项回归全绿；F0/G-V3-a 已更新。G-V3-a HTML = `test_reports/f701_eureka_prokaryon/run_e0c/human_review/G-V3-a/GV3A_REPORT.html`。V2 5 候选 schema + payload 已备未提交。**停在人类 V3-a 审阅门**；F34 冻结。
>
> **2026-11-10 人类批准**：G-V3-a 批准继续全面工程；V2 5 件契约已提交（`f701-a0-compat-v2-001..005`，均 `awaiting_human`，未写 public；G-6 单列未提交）。下一步 = P1（AR0-1/2/3/7）修复 + E1（deepseek-flash）；V2 审批与 G-6 仍待人。
>
> **2026-11-10 F701 E1**：P1 四项已修（流式不 churn / 多 tool 因果 / scale headroom / SEM 扩样 3/3）；E1 real(`deepseek-flash`) `verdict=met`（M1 388→18.0ms、M2 1.4→30.8 cps、M3/M4 PASS），SEM pass、AEP 9/9 pass，`G-ROUND-GO=true`。F1 + GN-SEM/GN-METRIC 草稿已出；**GN-REVIEW/V5、FULL、V6 仍待人**；V2 5 件仍 `awaiting_human`。
>
> **2026-11-10 GN-004（独立）= BLOCK**：E1 预注册落在 baseline 之后约 7m21s（G1 违例）、15 字段缺 6 项、`samples_n=20<40` 与 `mem_threshold.keys != N_sweep` 未过即判 met；`checklist.md:675` FC-13 写“成立”与实体相反（SB-B）。**E1 verdict 不可认证，V5 不可进 FULL**。E0/E0b/E0c 证据/独立性/模型纪律基本成立；E1 须重发完整 prereg 后重跑 E1b。N=20 vs `N_declared=max=100` 口径需人类裁决。
>
> **2026-11-11 人类裁决（F701 性能证据升级）**：**N=20 为解锁门**；N=20 达成后才允许启动 N=50（**永久特批 8min**）与 N=100（**永久特批 15min**）。目标升级为**可说服的架构性能证据包**：证明双核四面 eureka prokaryon 相对 opencode 的核心优势与幅度，服务技术报告/发布宣发；报告与图表必须“有冲击力且与事实对齐”，不得硬吹。E1 仍 invalid；须重发完整 prereg → E1b N=20 → N=50/100 → 统计/消融/等价性 → 新 GN-004 → V5。
>
> **2026-11-11 进一步裁决：不做简单重跑**。F701 升级为 **E2 Benchmark（架构性能证据包）**：先设计（假设/基线/两 workload/消融/统计/等价性/报告叙事），再 E2-N20 解锁门 → N=50(8min) → N=100(15min)；clean baseline；fake 隔离核、real(deepseek-flash) 端到端双口径；输出可复算 HTML/图表与“强多少 + 边界”的结论。E1 保留为 invalid，不覆盖。
>
> **2026-11-11 E2 基准结果**：W1（fake，核架构）M1 **20.8×**、有效事件吞吐 **5.78×**、M3 不劣化；W2（real flash，产品路径）吞吐 **21.2×**，但 **M1 4.19× 劣化**（流式读取无中断取消，AR1 产品缺陷）→ H1 在 W2 被证伪。M4 `seed_mismatch` BLOCKED、`aep_scale_events` UNDECIDABLE；N=50/100 因 N=20 解锁门未过 **NOT_RUN**。E2 verdict `not_met`、GO=false；GN-004 R2 警示放行但非通过；报告 `e2/report/E2_REPORT.html`（fig1/2/4 待重绘）。下一步 = 修 AR1 流式取消 + M4 分母 + AEP scale 可观测 → 重跑 E2b N=20 → N=50/100。
>
> **2026-11-11 E2b 完成**：AR1 已修（W2 M1 390.5→223.0ms，1.75×；E2 的 2032.5ms 已消除）；M4 等分母 4/4，AEP 9/9。E2b verdict **met**：W1 M1 3.98×、cps 38.88×、有效事件 5.22×；W2 M1 1.75×、cps 12.89×、有效事件 4.42×；M3/M4 PASS；SEM pass 3/3。GN-004 E2b = **CAUTION-PASS（无 HARD）**，V5 仍待人。N=50/100 当时因 avail 5280MB **BLOCKED(resource)**，未外推；当前 avail 15811MB，可补跑。报告 `e2b/report/E2B_REPORT.html`；SOFT-1/2/3 待修（superseded 路径、stray BLOCKED、M4 selfcheck）。
>
> **2026-11-11 E2b N=50/100 补跑**：W1 fake N=50 63.1×、N=100 1892×（baseline 崩塌）；W2 real N=50 9.5×、N=100 78×，但窗口长度随 N 变化 → 全部 `window_mismatch`，仅 **MEASURED_EXPLORATORY**，不作超越/扩展性结论。**产品发现：W2 N≥50 主因 `EUREKA_SHARD_DOWN`（固定 2 shard，租约槽≈32 < N）**，A0 容量不足，需 adaptive/增 shard。GN-004 R3 = 警示放行（HARD=0），V5 仍待人；报告/图/soft 已修，自检 124/0；Homura Gen14。
>
> **2026-11-11 E2b 容量修复**：`--n-shards auto`（N=50→5 shards/容量80；N=100→8/128），`EUREKA_SHARD_DOWN` 200/案→0；AEP 5 shard 9/9 PASS。like-for-like Tier A（warmup1s/steady45s/drain8s/poll200ms）：W1 N=50 67.4×、N=100 157.8×；W2 N=50 56.6×、N=100 408×；但 baseline 全部 `baseline_collapsed`+`baseline_floor`，**比值只作下界**。Tier B A0 稳态：W1 N=50 37.1、N=100 35.6 cps（平台 −4%）；W2 N=100 15.5 cps；W2 N=50 STALL=UNDECIDABLE。GN-004 R4 = 警示放行（HARD=0），自检 307/307；**V5 已获人类批准，准备进入 FULL**。
>
> **2026-11-11 V5 批准 + 冻结令**：正式进 FULL 前，先在 `modules/模块i_EurekaProkaryon` 内建立冻结目录，保存当前受试体代码快照 + SHA256 清单（冻结/回滚/复现/宣发复现核）；报告与 E2b 证据另归档。冻结完成并校验后才启动 FULL；以 S5 进度最大化为目标。
>
> **2026-11-11 冻结完成**：受试体冻结 `modules/模块i_EurekaProkaryon/_freeze/E2B_20261111/`（78 files / 1,010,892B，tree_hash `7bcf31b1…b9448`，源↔副本 78/78 全等）；证据归档 `test_reports/f701_eureka_prokaryon/archive/E2B_20261111/`（625 files / 41,398,478B，tree_hash `a6c6d84a…ac645`，625/625 sha 校验 PASS）；`e2b/**` 原位保留。**FULL 现在启动**。
>
> **2026-11-11 FULL 推进至 V6 门**：FULL-BUILD 三组（执行面 autoscaler/settings/telemetry、真相热 outbox、冷面、读模型只读/重建、设置页 UI、wire 19 点）落地；通道 A **231 passed**；MDLT 黄金基线 **8/8 PASS**（1.687s）；N=20 主判定 4/4 PASS（W1 M1 62–72ms、W2 134.5–153ms；turns_failed=0）。N=50/100 容量点因 `client_10048` D-T2 器械 **UNDECIDABLE**，不作扩展性结论；fixed 池仍有 `EUREKA_SHARD_DOWN`/`NOT_READY` P1。G-V3-b 已出：`test_reports/f701_eureka_prokaryon/human_review/G-V3-b/G-V3-b.html`（62 claims/123 refs）。**V6 待人类；未宣称交付**；renderer/Cherry 挂载与 contract 同步仍需授权/V2。
>
> **2026-11-11 V6 前置裁决**：人类授权 Cherry/renderer 挂载 + 批准 V2 5 件；但 **P1 fixed 池 N≥50 SHARD_DOWN/NOT_READY 必须修完再 V6**；器械 `client_10048` 也必须就地修复并重测（产品关键核心，不把器械缺陷留成隐问题）。FULL-WIRE 挂载须按 `cherry-write-surface` 逐文件列名，不得泛化。治理服务当前连接失败，V2 落盘状态待恢复后复核。
>
> **2026-11-11 P1/D-T2 修复**：fixed 容量 4 层收敛（N 派生 shard + ready 自检 + headroom + keep-alive），N=50 409 315→0、N=100 503 321→0；D-T2 10048 862→0（probe keep-alive + 重连，红先证 2/2）。N=50/100 LFL：W1 55.93/49.38 cps、W2 47.16/45.16 cps，409/503/10048 全 0；baseline 仍崩塌，比值仅下界。全模块 241 passed；GN R5 警示放行（HARD=0）。**V6 仅剩 Cherry 挂载 + V2/契约落盘**。
>
> **2026-11-11 Cherry 挂载完成**：`ProkaryonSettings.tsx` + `SettingsPage.tsx` 四处 + 三语 i18n 10 键；`/settings/prokaryon` 可达；写面审计仅 5 改+1 新增，F40 GREEN 0.535s / RED AssertionError；iframe 默认 23336，拒绝 23333。`cherry-write-surface` 已加 Q 组；变更档已落。残余：完整 renderer typecheck 1024/1536 均 BLOCKED(resource)，仅最小 SSR 冒烟/Biome 通过；真实 Electron 可见性/CSP 留 V6 人类；模块端口运行期需确认。**V6 现在待人裁**；V2 5 件仍待治理恢复/人类落盘。
>
> **2026-11-11 V6 = 有条件批准**：F701 可交付状态成立；条件 = V2 5 件 public 落盘、完整 renderer typecheck、真实 Electron/Cherry 运行期验证。当前共享核/桥未监听（仅 Cherry 23333），治理服务不可达，V2 落盘暂不能执行；typecheck 仍 resource BLOCKED；Electron 验证属人类活测。F34 保持冻结。S5 整体仍未闭合，后续按 S5 残余支线/人类活测推进。
>
> **2026-11-12 运行栈恢复 + F34 R11**：共享核 4096/桥 8770/Cherry 23333 已恢复；根因 = dev-51 `agents.updated_at` 被写成非 ISO-Z（`datetime('now')`）→ 前端 z.iso 解析失败丢弃整个 agents 数组；次因 = 核默认 model `Cherry-deepseek/deepseek-flash` 不可解析。已修 `_fix_model.py` 为 ISO-Z、核 config 改为可解析 `deepseek-v4-flash`，未重启共享面；等价性 4 项 + UI smoke PASS（agent 12、会话非空、assistant OK）。F34 R11 已全量跑：single p50 **317.8ms / p95 693.4ms（n=21，+17.8ms 未达 <300）**；P5 入口窄化 A/B 无净收益（+2.9ms，t=0.05）已 ROLLBACK；B_render 204.0ms（store→commit 151.0，子组件 render+commit 136.5）；parent tier p50 725.3、identity 6/146 不可求值；f34 **未闭合**；GN-004 execution_failed。下一步需人类裁 R12/收口口径。
>
> **2026-11-12 F34 R12 小规模（人类授权一轮）**：小规模档 = R5 档 `single n=8`（3 对 A/B，9 样本/臂）。结果：ON p50 **355.2ms** / OFF 451.3ms，under300 1/9，Δ −63.2ms、t=−0.42 不显著 ⇒ **未达 <300，已按规则停止；未进大规模**。归因：宿主/组件 render 体≤2.8ms，`render_end→首个 layout effect` 120–170ms，开销在 **React commit 阶段（DOM 变更 + 子组件 layout effects）**；Cube memo 未降 store→commit（163.3 vs 148.5）。identity 修复：R12 探针日志指向修正后 0 例不可求值；parent tier 未实施。R12 报告 = `test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND12.html`（含图1 两幅）；四锚已 append。下一步需人类裁 commit 阶段架构取舍。
>
> **2026-11-12 人类裁决（F701 V2）**：批准五件契约 `f701-a0-compat-v2-001..005`，授权 Geass 落盘 `public/schema/prokaryon/`（1.0.0；不改产品代码）。**已记录，但按人类指令暂不推进**；当前治理状态仍为 `awaiting_human`，public 未写；等 F34 策略指示后再执行。
>
> **2026-11-13 F34 R13（N++）**：按 `r12_equiv3/decision/DECISION_NPLUSPLUS_R13.md` 完成 N++ 工程落地并跑 R13。**ON single p50 439.6ms / A_main 117.9ms ⇒ NOT_MET**；OFF 对照 p50 **263.8ms**（22 samples，已在 300ms 内）；D_DOM 双峰（>200ms ON 9/21、OFF 5/22）为端到端主导，D_commit ON 110.5 vs OFF 108.0；iso 21/21，fallback n>160 UNDECIDABLE（force-fallback 未 honored/STALL）。A_main 与 R10 119.0 持平，不能宣称新核端到端收益。报告：`test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND13.html`；R13 曲线已更新。**N++ ON 未达，OFF 反而 <300；需人类裁 N++/OFF 路线。**
>
> **2026-11-13 R13.5 因果诊断**：按 `test_reports/f34/r13_5/R13_5_GUIDE.md` + 波普尔之剑六步执行；**A0-wiring = WIRING_FAIL**（无 prokaryon 进程/监听；F34/cherry 运行期引用 0；旧核 4096/opencode-dev.db 仍在路径；无 backend flag；U0 `/api/health` vs prokaryon `/healthz` 不兼容；两点 reply 未实现）。按门停止，未跑性能臂。R13 raw 只读再分析：frame→store 2.4/2.1ms；store→commit 110.5/108.0；commit→DOM 22.5/28.9（慢 273.1/268.6）；**未归属 0.0ms（逐样本恒等式 43/43），167.4 是 p50 加法伪影**；A_main 117.9 属旧核。H7 CONFIRMED；H4 PARTIAL；H1/H8-direct FALSIFIED；H2/H10 位置成立/构成 UNDECIDABLE；H3/H9 位置成立/原因 UNDECIDABLE；H5/H6 NOT_RUN。R14 决策 = 先修 F701 接线，不优化 renderer；之后第二目标为 commit→DOM 慢簇。报告/证据：`test_reports/f34/r13_5/**`。
>
> **2026-11-13 F701 接线修复（R13.5 后续）**：A0-wiring 由 `WIRING_FAIL` → **PASS**（prokaryon 23336 health/alias、显式 backend、strict 不回落旧核、新会话 23336=200 / 4096=404、两点 reply 501 fail-closed、compat 映射、A_main_kernel 独立）。残余：**端到端 turn 未通**（`Cherry-deepseek` provider 缺失 + dummy model base）；sidecar kernelBaseUrl 仍 4096（无消费方）；A_main_kernel n=1；旧核 4096 仍供他路。证据 `test_reports/f34/r13_5/wiring_fix/**`；GN-004 `f34-r13_5-wiring-post-20261113` awaiting_human。**R13.5 性能臂尚未恢复；先修端到端 provider/turn。**
>
> **2026-11-13 F701 provider/端到端**：真实 provider turn **PASS**（session `ses_dnsu6mklcled52cnu2zupzq5`，assistant `OK`，model `deepseek-flash`，usage 33/12/45；旧核 4096 对同 session 404，prokaryon 23336 200）。根因 = prokaryon 模型面只读 env，上一实例 base 127.0.0.1:9+dummy；已加 `ProviderContractError`/`from_provider_contract()`，key 仍只读 env，无假回复。R13.5 single-tier：B-old n=21（A_main 131.9，frame→store 3.0，store→commit 165.5，commit→DOM 52.9，恒等式 0.0ms）；**B-new F34 A_main UNDECIDABLE（prokaryon 无 task/bash）**，A_main_kernel 6.7ms n=21；A0-static/A1/A2 BLOCKED(no_faithful_instrumentation)；H7 PASS，H8 UNDECIDABLE。**R13.5 尚不能支撑 R14 renderer 优化；需补 prokaryon task/bash + 忠实器械或人类裁收口。**
>
> **2026-11-13 R13.5 最终 campaign（task/bash + A0/A1/A2 + B-new）**：P8 task/bash PASS（18 tests；child truth/nonce/terminal）；P9 A0-static PASS n=100（D_DOM p99 65.73ms），A1/A2 器械 PASS；P11 child 登记 PASS（truth + cherry agents.db + synth 帧）；P13 在资源窗口（avail min 8124MB）完成 **B-new n=21**（A_main p50 **183.0** / p95 1360.8；A_main_kernel p50 **23.0** / p95 39.1；A_main−A_main_kernel gap p50 **152.1ms**；B_render 188.9；store→commit 136.2；commit→UI 40.3；逐样本恒等式 max err **0.0ms**，未归属 **0.0ms**）、**A1 n=21**（A_main 128.9；D_DOM 39.4）、**A2 n=21**（A_main 122.2；D_DOM p95 51.4；slow 7/21→**1/21**）。B-new-nplus **SKIPPED(condition)**（183.0 ≥ 131.9）。H1 FALSIFIED；H2 位置成立/成分 UNDECIDABLE；**H3 SUPPORTED**；H7 接线 PASS/A_main 转移 FAIL；H8 direct/indirect FALSIFIED；H9/H10 UNDECIDABLE。R14 第一杠杆 = 主进程/桥 frame emit（A_main tail），其次 store→commit 成分、D_DOM 终态串行化/observer 隔离；**不叠 N++、不做 memo 微优化、不改 N++ 默认**。证据 `test_reports/f34/r13_5/{task_bash,analysis,raw,f40}/**`；GN-004 `f34-r13_5-final-campaign-20261113` awaiting_human。**未自批闭合；P5 曾暴露 provider key（已 redact），建议轮换。**
>
> **2026-11-13 人类裁决（R13.5）**：选 A —— **补 prokaryon task/bash + A0-static/A1-frame-only/A2-quiescent 忠实器械，随后重跑 B-new/B-new-nplus 与完整因果账本**。执行需 popper-sword 骨架 + coding 适配 + G0；不进入 R14 renderer 优化；不写 public；不改 `r12_equiv3` 冻结区。R13.5 完成前 R14 暂缓。
>
> **2026-11-13 R13.5 完成（A 路线）**：task/bash **PASS**（最小 general child + 白名单 bash，18 tests；红先证 tool_not_allowed→PASS；递归深度 2）。A0-static/A1-frame-only/A2-quiescent **PASS**（A0 n=100，D_DOM p50/p95/p99 21.0/58.3/65.7，慢阈 95.73ms；A1/A2 n=21）。B-new n=21；**F34 A_main 183.0 / A_main_kernel 23.0（gap 152.1ms，4/21 >800ms，max 1354ms）⇒ A_main 转移 FAIL**；B_render 188.9，store→commit 136.2，D_DOM 40.3（A2 quiescent slow 7/21→1/21，p95 380.1→51.4）。逐样本恒等式 0.0ms。H1 FALSIFIED；H3 SUPPORTED；H7 接线 PASS/A_main FAIL；H8 direct/indirect FALSIFIED/弱；H2/H10 UNDECIDABLE；H9 收窄 UNDECIDABLE。R14 主杠杆 = **主进程/桥 frame emit 路径**（gap 152ms），第二 store→commit 成分，第三 D_DOM 串行化/observer。**安全事项：P5 曾把 provider key 写入 `e2e_result.json`，P10 已 redact，r13_5 扫描 0 命中；仍建议轮换该 key。** R13.5 未自批闭合；GN-004 awaiting_human。
>
> **2026-11-13 R13.5a（系统崩溃后已落盘）**：152ms 矛盾归因 = **度量定义错配 + 真实停机链**；`A_main_kernel` 是 bridge `t_interrupt_request→t_idle_confirmed` **子区间**（21/21 嵌在 A_main 内），不是核总耗时；`A_main − A_main_kernel` 不是帧路径。B-new：治理 preflight **63ms**（旧核 7，+56），idle 后主进程 confirm **67ms**（p95 1174ms），帧构建+发射 **1ms**；A_main 183.0，152 逐样本中位 151.6。H4 CONFIRMED（对矛盾）；H7 PASS；H8 对 152ms 证伪（限定）；preflight 子腿 ~59ms 与 post_idle mirror/SSE 机制 **UNDECIDABLE**。R14 = 先改指标口径；R14-A preflight 子腿插桩；R14-B idle confirm mirror/SSE 插桩；不优化帧/渲染。GN-004 **CAUTION-PASS**（`ses_e2aeb4cb2ffeIRqsVDcofUAYn4`，MF1–MF10 已修）。合并报告 = `test_reports/f34/r13_5a/report/R13_5_R13_5a_MERGED.{md,html}`。
>
> **2026-11-13 R13.5a 独立中层续接收口**：新独立中层核验 `PASS_WITH_RESIDUALS`，8 处文档不一致已最小修正；**R1 F40 单案证据缺口已闭合**（`f40/r13_5a_entry_rerun_r1/`，PASS 1/1，7/7 steps，wall 0.532s，avail 14884MB，entry 时间晚于脚本；raw 24/24 SHA 不变）。canonical `summary.json` MF10 `amk_driver_population_p50_ms` 由 null→6.7（逐键修正）。key 全树 90 文件 0 命中；`deepseekapi.md` 仅路径注释。最终包：`test_reports/f34/r13_5a/finalization/R13_5_R13_5a_FINAL.{md,html}`；GN-004 仍 CAUTION-PASS；残余 R2 generated_at=null / R3 重复键 / R4 机制 UNDECIDABLE / R5 顺序非随机与臂不平衡。**R13.5a 不闭合；R14 尚未启动。**
>
> **2026-11-13 R13.5b 彻底归因（新独立中层）**：preflight 59ms = **新核配套**（truth 腿 → 桥 `/api/session/status` → prokaryon 全量 `/session/status`；R13.5b p50 36ms: kind4/gov3/truth31/busy30；R13.5 63ms 为桥/SSE 负载下变慢）；post_idle 67ms/p95 1.17s = **SSE idle 延迟/缺失 → mirror 1200ms 兜底**（amk 23–34ms 已 idle；干净跑 p50 39/p95 78）；store→commit 110.5 = label layout ~92–101ms（iso 3.9–4.9）；D_DOM 慢簇机制已解释、精确触发 UNDECIDABLE；F701 A_main_kernel 与 F34 A_main 有 8 条不可比点。**新核缺陷未发现；主因 = 新核配套（bridge/U0/adapter）**；干净 B-new A_main 118.9 < B-old 131.9（跨栈仅方向）。逐样本闭环 max err 1.04ms；未解释时间戳 0；因果 UNDECIDABLE = D_DOM 二次 commit 精确触发 / case20 766.5ms 尾 / A0 prod commit / G5 / G8 / guard 面 21/21。合并 HTML = `test_reports/f34/r13_5b/R13_5_R13_5a_R13_5b_MERGED.html`；GN-004 CAUTION-PASS。**P0-1：四片 wall 377/386/389/445s > 300s（F40 单案仍≤120s）→ 第一等工程事故，待人类裁。P0-2：`public/schema/anchor/*` 7 文件窗口内改动归属待确认（疑模块13 WP01；public 未入 git）。O2 未重放；EurekaAgentService.ts 编码事故已从 2026-11-09 snapshot 恢复，O3 重放。**
>
> **2026-11-14 人类裁决（R13.5b P0-2）**：**授权该次 `public/schema/anchor/*` 7 文件改动**（确认为窗口内合法改动；记录授权；不再回退）。P0-1 片墙超时仍待人类裁；人类要求先解释片墙成因与残余 D_DOM/case20/G5/G8/guard/O2 的秒数与占比。
>
> **2026-11-14 R13.5c 直接拆段**：新独立中层 + popper/G0；B_render 全段直接时间戳（n=21）：frame→stream 2.9（8.5%）、stream→store_pre 0.8、store_pre→post 0.0、store_post→render_start 9.0、render_start→render_end 0.5、render_end→commit **121.1（65.6%）**（label_layout **100.8**）、commit→DOM **36.0（20.5%）**；`22.4ms` 被更正为百分位加法伪影，未拆 `frame_emit→store_post` 实测 p50 3.8/mean 33.1/p95 199.1；逐样本端点残差 0.0ms。A_main 全段：decide→kind 11.5（12.0%）、preflight 36（27.5%；kind4/gov3/truth31/busy30）、pre_dispatch 4.2、A_main_kernel 29.1（26.9%，子区间）、post_idle 39（28.8%），端点 max err 1.04ms。D_DOM 二次 commit 精确触发仍 UNDECIDABLE；O2 **NOT_REPLAYED**；G5 桥端点 UNDECIDABLE；G8 truth PASS/synth UNDECIDABLE；guard face UNDECIDABLE；commit→paint max 308.5 未纳入 D_DOM。**R13.5c 0 新 live，无新增超墙；整体 NOT CLOSED；GN-004 PASS（独立复核）。** 合并报告 `test_reports/f34/r13_5c/R13_5_R13_5a_R13_5b_R13_5c_MERGED.html`；事故档 `test_reports/f34/incidents/R13_5B_INCIDENTS.md`。
>
> **2026-11-14 R13.5c closure 补拆（同中层续接，0 新 live）**：post_idle case20 **CLOSED(mechanism)** = 579.5 SSE 断流重连（75.6%）+185 idle 确认（24.1%）+2 frame（0.3%）；case7/13/18 为 1200ms fallback（残差 +35.8/−23.2/−27.0）；G8 truth→synth **CLOSED(mechanism) / FAIL(truth_only_missing_finish)**（idle 补帧才能 finish；`interrupted→completed` 语义缺口）；guard **CLOSED(definition)** native 21/21；commit→paint max 308.5 = observer 53.6 + paint 254.9（精确原因 UNDECIDABLE）；D_DOM 二次 commit / O2 delta / G5 桥端点 / post_idle 3/4 无 idle 事件原因仍 UNDECIDABLE。新增 live 0，无新增超墙；历史 377/386/389/445s 事故保留。合并报告已更新；GN-004 closure PASS（范围限本 closure，非产品闭合）。
>
> **2026-11-14 R13.5c 统计分析追加**：#6=`p10_b_new_r135b_6:0`、#11=`p10_b_new_r135b_11:0`。SET-A 21 → SET-B 19（剔除 #6/#11）：A_main p50 118.9→122.3、B_render 190.6→178.3、D_total 352.1→344.3、D_commit 132.2→130.2、D_DOM 36.0→36.0、frame→stream 2.9→2.7。正态性 SW/K²/AD/JB：A_main A 0.284/0.423/0.249/0.479→B 0.151/0.371/0.134/0.445（均不拒）；B_render A 1.2e-5…→B 0.075/0.231/0.066/0.327（A 拒→B 不拒）；D_total A 拒→B 不拒；D_commit 两者拒；frame→stream / commit→paint 仍拒。异常：#11 Grubbs B_render 6.8e-4、D_total 1.0e-3、D_commit 1.6e-3、frame→stream 0.0198、render_end→commit 6.9e-4；commit→paint p=0.30 不拒（#20 同位）；#6 非 Grubbs 最极端，mod-z/IQR 标记、Mahalanobis 前二但协方差近奇异 p 不采信。结论：统计异常只描述位置；B_render 膨胀机制仍由直接插桩归因，二者不可互替。HTML 追加 `#r135c-stats-exclusion`；目录 `test_reports/f34/r13_5c/stats_exclusion/**`；wall 8.5s。
>
> **2026-11-13 F701 端到端 provider + R13.5 恢复**：端到端真实 turn **PASS**——显式 provider 契约（`Cherry-deepseek/deepseek-v4-flash` → `deepseek-flash`，base `api.deepseek.com/v1`，key 只读注入）；session `ses_dnsu6mklcled52cnu2zupzq5` text `OK` / usage 33+12=45 / terminal completed / 旧核 404。R13.5 single-tier：B-old **PASS n=21**（A_main 131.9/184.2，B_render 260.2/534.4，逐样本恒等式 max err 0.0）；B-new F34 A_main **UNDECIDABLE**（prokaryon 无 task/bash ⇒ single-tier 无 delegated child），`A_main_kernel` **PASS n=21**（6.7/8.3ms，分列不混）；A0-static/A1-frame-only/A2-quiescent **BLOCKED(no_faithful_instrumentation)**；B-new-nplus **SKIPPED(condition)**。H7 接线 PASS；H8/A_main 跨核转移 UNDECIDABLE；R14 前置 = 补 prokaryon task/bash + A0/A1/A2 忠实器械，不得据当前数据优化 renderer。证据 `test_reports/f34/r13_5/{provider_fix,analysis,raw,f40}/**`；GN-004 `f34-r13_5-provider-campaign-20261113` awaiting_human。**未全局闭合。**
>

---

## 四-13 · 运行链 / 启动 / 磁盘止血

| 原行 | 块首（去粗体） | 字符数 |
|---|---|---|
| L36 | 2026-11-24 磁盘止血与写面治理（已闭合·程序级）：① 体量 工程 ≈139GB → ≈70.0GB（test_ | 1688 |
| L48 | 2026-11-21 启动面 P1/P2 缺陷收敛（历史；非全局闭合）：① D1–D6 全修：D1 `--scope=a | 773 |
| L50 | 2026-11-20 新核/新桥看护机制落地 + 多开隔离（运行链；非全局闭合）：① 裁决：A′ = 两条独立守护线（k | 1307 |
| L52 | 2026-11-20 dev 启动链路全局恢复（运行链已通；非全局闭合）：① 根因三层：直接 = 核 10508 为孤儿 | 1575 |
| L58 | 2026-11-20 startup 修复（最新运行链；机器链组级交付，不是全局闭合）：① 冻结：`start_dev. | 1275 |

> **2026-11-24 磁盘止血与写面治理（已闭合·程序级）**：① **体量** 工程 ≈139GB → **≈70.0GB**（test_reports 112.3→**57.32GB**、cherry 17.46→**2.85GB**、.eureka-self-iteration 1.91→0.92GB；`D:` 可用 16.1→147.8GB，其中仅 ≈69GB 可归因本仓）。② **止血** P1-A 构建面 14.61GB / P1-B 证据域 17.70GiB / P3-A 8.14GiB / P3-B 2.18GiB / 整房副本 11.57GiB（10 箱，提取真相源 38.96MiB，10/10 `agents.db` quick_check=ok）/ dev-70 轮转段 4.335GiB（自指豁免）。③ **缺陷修复** F1 dev 日志轮转（含子进程 fd 自管）、F2 桥 events 轮转、F3 stderr 运行期多代轮转、F4 archive 配额、F5 磁盘水位门（WARN 8192 / REFUSE 2048）、F6 核日志框架、F7 **冷面端到端接线**（真机 dev-70：`outbox` 4,922 全 `published`、`cold.db` 4.46MB）、F8 渲染层计数型保留轴（20/30）；R1 子进程运行期轮转、R2 r95 断言漂移。④ **代码级天花板** 见 frontmatter；整房副本回收工具 `modules/模块0_核适配层/u0_reclaim_userdata_archives.py` + `start_dev` 启动前置自清理（fail-open，`EUREKA_RECLAIM_ON_START=0` 可关）；IDE 快照配额在 `sessionBaseline.ts`；cold 切库在 `cold/rotate.py` + `cold/archive.py`。⑤ **正式通道 A** 五案全 PASS（`test_entry_adapter`，207 例 22/66/98/9/12；证据 `test_reports/f40_test_adapter/runs/20261124T0236*`、`…02244*`）；A4 前三次 `BLOCKED(resource)` 属系统 avail/vitest forks RSS，非测试失败。⑥ **事故与更正** P1-B 误删 10 个被锚点引用日志（根因=引用匹配只认反斜杠），已在 6 档追加 18 条删除登记（append-only）并把匹配改为「反斜杠/正斜杠/纯文件名」三形式；f24 `checklist.md` 另补 1 处；`20261121` 档门禁自指误报一次已显式豁免。⑦ **未闭合** r15/r16/f17_r4 ≈8GB 判据证据、dev70/77 stdout ≈6.4GB（被引用）、baselines `.json` 清单无配额、cold 归档 20GiB 仅告警、整房箱创建者未定位、正式取证未覆盖 kernel_guardian。⑧ **不宣称** 项目全局闭合。task_id：P1-A `ses_df984ac41ffeLCPexftqd4zCAF`、P1-B `ses_df9848062ffexFryAsSxQg6u4P`、P3-A `ses_df94b5f39ffeo5Fq7KsaMeEpVC`、整房 `ses_df8b1692bffea77wBuSXezaKA7`、baselines `ses_df8b13a0bffeK4uLZ6cCmiZ2R9`、cold 切库 `ses_df8b11781ffememibCq4BVkUID`、自清理接线 `ses_df8950c1affe7wvcznF961tf5m`、取证 `ses_df4992cb7ffe1OGOmdoD7YAWyb` + `ses_df48f5fcbffehr554HCsxOwx0n`。

> **2026-11-21 启动面 P1/P2 缺陷收敛（历史；非全局闭合）**：① **D1–D6 全修**：D1 `--scope=all` 按名全局杀**彻底删除**（`/IM`=0，all 降为 instance 兼容别名+迁移提示）；D2 `--no-kill` 废弃（默认不清场、空操作，三处一致）；D3 核复用前校验 `server.py`+`--port`+`--db`，不符 fail-loud；D4 `runtime_ports` 无 env 时按 tag 精确读单文件（不再 glob last-wins）；D5 `--status` 的 kernel/bridge.pid=实时端口 owner（快照降级 `spawn_pid`+`pid_source`）；D6 无 state 时核对投影 pid==端口 owner，不一致 `stop_refused`，活 pid 旧 state 拒删。② **红先证**：改前 22 failed/4 passed → 改后 26 passed；回归 52 passed；D5 真实 respawn 40364→38544；D6 真实 owner → `stop_refused`。③ **D7/D8 人类裁决=暂不纳入**（f34 挂起守卫不在复活链；OS 自启保持手动起一次），已登记为「已裁决暂缓」遗落非遗漏。④ **生产栈未动**（8 PID 活、5 端口 owner 不变）。⑤ **文档**：新建 `.trae/documents/20261121_模块0_启动面缺陷收敛.md`；同步多开指南 §2.6/§5/§7 与 `STARTUP.md`。⑥ **残余**：full 端到端活测因 avail 8870MB 未跑（需 ≥15GB）。⑦ **不宣称**全局闭合。

> **2026-11-20 新核/新桥看护机制落地 + 多开隔离（运行链；非全局闭合）**：① **裁决**：A′ = 两条独立守护线（kernel_guardian 扩展守新核 + u0_bridge_standalone 守新桥，**两个进程、不是同一个**）；lease 由守护唯一写方；多开 `EUREKA_ISOLATION=shared|full`；lease TTL 保持旁路文件（人类已裁不走 s0601）。② **W1**：`kernel_guardian` 新增 `ProkaryonOwnershipPredicate`（python + `session/server.py` + `--port` + `--db`）、`resolve_backend(auto)`、跨后端双核阻断、`half_dead` 写平面判据、写 `kernel_instance.json`。③ **W2**：`u0_bridge_standalone::launch_detached` + `start_dev` 默认「探测→拉起→attach-only」+ `--legacy-bridge-guard` 回退 + `kernelBaseUrl` fail-loud。④ **W3**：lease TTL 旁路（`<lease>.ttl.json` 30s）+ HSG 有界重试（10s×6）+ `runtime_ports` 退出 unlink / 启动清死 pid + `guardian_config.py` 单点收敛。⑤ **W4**：`shared`（核 23336 / 桥 8770 / HSG 8779 共享，行为逐字不变）/ `full`（六端口按 offset 全隔离，每实例独立 guardian）。⑥ **生产栈（78/shared）**：root 19740 / kernel guardian **9864** / 核 **33908**(23336) / bridge standalone **22560** / 桥 **23496**(8770) / HSG **18164**(8779)，`healthy`。⑦ **实测**：杀核 **16.2s** 复活（gen 1→2、leaseId 换新）；TTL `renewedAtMs` Δ15.1s 单调递增；`full` 两实例（dev-87/88）六端口全隔离且**双向会话零交集**；红先证两跑成立；回归 106+ passed。⑧ **文档**：`.trae/documents/20261120_模块0_多开实例MDLT使用指南.md`（323 行）。⑨ **残余**：lease 内嵌 `ttlMs` 需 s0601（已裁保持旁路）、GN-004 未观察（`madoka_inactive`）、两 full 并存需起始 avail ≥15GB、`--status` 的 kernel.pid 投影滞后于 respawn、守护 PPID 仍为 start_dev（按树整杀会带走）。⑩ **不宣称**全局闭合。

> **2026-11-20 dev 启动链路全局恢复（运行链已通；非全局闭合）**：① **根因三层**：直接 = 核 10508 为孤儿进程（ppid 9132 已消失、无看护），其进程内写网关 8823 accept 停摆（LISTENING + 3 条 ESTABLISHED 未被 accept + 核自身 SYN_SENT）→ lease/append/counters 全不可用、健康端点每次白付 ≈2.03s（本机对不可建立连接的 loopback 统一 ≈2s 才 10061，`EUREKA_WRITE_TIMEOUT_S`=10s 且从未触发）；结构 = `start_dev.py` 无 prokaryon 看护（核 detach 后无人回收/重启，全仓无 watchdog，guardian 只认 opencode.exe）；登记 = kernel lease 无 TTL/续约（pid 33776/4096 已死仍 `state=ready`）。② **恢复（人类授权，精确单 PID、无 `/T`、无按名杀）**：停 dev-71(27316)/dev-59(24292)/桥(37080)/核(10508) → 陈旧 `kernel_instance.json` 与 `bridge_instance.json` 改名 `.stale-20261120.bak`（未删、sha256 不变）→ 起唯一 offset=78 栈；再按人类裁决停 11108（占 HSG 8779）重启至 ready。③ **恢复后**：`start_dev --status` = healthy/ready；核 **30760**(23336)、桥 **31192**(8770)、vite 36252(5251)、electron 36972(23411)、HSG **20780**(8779)、b7 28364、shard 30732、root 21988；健康端点 **27ms**（原 2045ms）；counters 3053→3054（建会话 +1）、lease 336 可读无 409。④ **MDLT 实跑 PASS**：`recipe_id=eureka_toggle_live` v1.0.0（manifest hard），P0 六项全 true，P1 真实 UI 开关 chatbox→eureka + 注入 `GD-W22-A-204847`，P2 核侧 `message.user` 命中 + assistant 200/`deepseek-flash`/644ms + terminal completed，`case_verdict=PASS`，wall 19.135s，证据 `test_reports/f41/accept78/run-20261120T124830Z/`。⑤ **剩余（P0 设计缺陷未修，故障会复发）**：prokaryon 无看护、lease 无 TTL、桥 `kernelChannel` 读缓存且半死不置 down、`counters()` 吞异常造假绿、多栈竞抢共享桥；另核无 `DELETE /session`（测试会话 `ses_55dxn2m5vzkdfsmvvtgvenj2` 无法清理）。⑥ **清理**：删 78 个死 pid `runtime_ports*.json` + `dev-12-d3a2`（pid 被 Weixin 复用），留 `dev-78`。⑦ **不宣称**启动面缺陷/全局闭合；审计 `test_reports/dev_chain_audit/G1_report.md`，执行证据 `test_reports/dev_restore/`。

> **2026-11-20 startup 修复（最新运行链；机器链组级交付，不是全局闭合）**：① **冻结**：`start_dev.py`=`8ACE927C…D56757`（145,102B），`test_reports/start_dev/w4/freeze/FREEZE.json`+快照逐字一致；旧 `2904…` 为回滚基线；单一写者 `startup-remediation-middle-2`；② **启动语义**：默认 detached（父就绪后返回）、`--foreground` 调试、`--status`/`--stop`；provider 空 key **默认 fail-closed**（`provider_absent`，无 kernel/bridge/dev spawn），`--allow-no-provider` 仅显式 UI 诊断；S3 `exit=0` 但 dev 不健康→`dev_bringup`；HSG 8779 可 attach/disable/failed 可见；③ **R17 启动器**：`launch_dev70_r17.py`=`CA4C3812…C7778`，改为 `--foreground --require-provider --no-kill`；cache 按 offset 对齐（75→23408、76→23409，apiKey 不打印）；`userData-<offset>`/`kernel-data-<offset>`；reconcile 20000/10；端口/owner/磁盘/日志四值；④ **实测**：offset-75 dry-run 计划正确；真实 launch=`BLOCKED(provider_absent)`；preflight=`BLOCKED(infra_absent: 8781/23342)`；offset-76=`BLOCKED(port_occupied: 9409 foreign)`；23407 只读不杀；⑤ **当前共享面未变**：dev-59 5232/9392/23392、桥 8770=23188、核 23336=10508、HSG 8779=11108、Cherry 23333 均未启停；⑥ **残余**：真实 provider key len=0（需人类恢复）、R17 dedicated 8781/23342 未起、offset-75 cdp 9408 外部瞬时风险、真实 provider/dev/HSG live 未验；不宣称 startup 全链 live 闭合。F40 A/B/C/D 0 阻断；A/B/C/D task_id = `ses_e08a4c0bcffessoviWzUNSOEzA` / `ses_e08a49a3effewfYhxPn6mmEkI1` / `ses_e08a4710affeMEtkHvWBMFnaq5` / `ses_e088abbabffeLtZm6dEKN5E2xU`。


---

## 四-14 · MDLT / F41

| 原行 | 块首（去粗体） | 字符数 |
|---|---|---|
| L66 | 2026-11-23 MDLT 现状对齐（可用态；非闭合）：① 装置实体：`rules-MDLT.md` 77 行 /  | 1025 |
| L68 | 2026-11-21 MDLT 通用性修复（dev seed / provider 绑定 / 历史加载）：① `star | 1110 |
| L70 | 2026-11-20 F41 MDLT 体系升级 · 执行态（最新）：① 已落地：`rules-MDLT.md`（77  | 1795 |
| L72 | 2026-11-20（早）F41 四锚冻结记录 · 已被上方执行块取代（历史）：① 规划闭合：`.trae/specs/ | 730 |

> **2026-11-23 MDLT 现状对齐（可用态；非闭合）**：① **装置实体**：`rules-MDLT.md` 77 行 / 8,130 B；`runbook` **v1.4.1** / 286 行；`SKILL.md` 64 行；`mdlt_lib` 1,038 行（三级绑定 + `ensure_provider_binding`）；`mdlt_runner` 159 行（默认 `hard` + `--ensure-binding` exit 0/2/3）；`test_entry_adapter` 3,482 行 / 156 KB；**registry 已被 R17 支线扩到 13 条**（`r17add_*` / `r17_dtotal_*` 9 条 + 原 4 条），本轮只登记现状、不接管其判据。② **已落地修复（11-21）**：`start_dev.py` spawn 前写 `eureka_config_seed.json`（11-23 他线改动后仍在）；产品侧 `AgentService` 对 `agent.model` 空串条件回填；MDLT 入口三级真绑定 + `--ensure-binding`。③ **现实态**：**共享核 23336 / 桥 8770 当前未运行**（在听：8779 HSG、23333 api），MDLT 需先经 `start_dev.py` 拉起；人类观察「未见 MDLT 再阻断」。④ **未闭合**：U2 陈旧映射→核 404、U3 `.eureka/sessions.index.db` 跨实例、U4 新实例 `madokaEnabled=false`、U5 seed 明文一次性文件、核健康端点根修、`input_ok` 探针抖动、`parallel_pairing_full` 未演练、多栈 guardian 抢绑 8770。⑤ **F41 = 已闭合**（2026-11-24 人类签收「直接授权…任务闭合」）：12/12 工作包闭合；治理锚点 `F41-MDLT-STATE-20261123-03`（Homura `ses_65mualtfevn7xqxhtch4izxq`）；锚点 = `.trae/specs/f41-mdlt-acceleration/`。⑥ 文档：`20261121_模块0_dev实例seed与历史加载.md`（含 §九 收口表）。

> **2026-11-21 MDLT 通用性修复（dev seed / provider 绑定 / 历史加载）**：① **`start_dev.py` seed 缺口已修**——CLI 起的实例原先不写 `eureka_config_seed.json`（仅 UI spawn 写）→ 已加 spawn 前播种（来源 `~/.config/opencode/opencode.json` 的 `Cherry-deepseek`，密钥零打印），dev-95/96 验证写入→消费→store 生效；② **产品侧时序已修（人类授权）**——`AgentService` 在 `agent.model` 为空时用 `defaultModels` 回填（条件 UPDATE，幂等），dev-99 实测 `deepseek:deepseek-v4-flash`、DOM `has_unbound_model=false`、vitest 15/15、tsgo 绿；③ **MDLT 入口改为真判定**（v1.4.1）——`provider_model_input` 三级（L1 seed / L2 运行期 `agent.model` / L3 probe），四个 `blocked_code` + remediation，`ok` 不再由 provider 文件 modelid 兜底；新增 `ensure_provider_binding` + `runner --ensure-binding`（exit 0/2/3，L2 优先 `bound_via_runtime`）；31 例双跑；④ **正式入口复验闭合**——dev-86 经 `mdlt_runner` 单案 `PASS`，`provider_model_input.ok=true`、`agent_model_bound=true`、DOM 无未绑定提示；⑤ **「历史加载失败」判定：不是启动脚本**——新实例空历史不报错；横幅来自**陈旧映射**（映射 id 在核 `404 SESSION_NOT_FOUND`），归属核×产品，**未改**，留待跟进；⑥ **跟进项**：U2 陈旧映射、U3 `.eureka/sessions.index.db` 跨实例 3966 行、U4 新实例 `madokaEnabled=false`、U5 seed 明文一次性文件、**共享核被 guardian 多次外部重启**（39208→29252→39252）。文档：`.trae/documents/20261121_模块0_dev实例seed与历史加载.md`。

> **2026-11-20 F41 MDLT 体系升级 · 执行态（最新）**：① **已落地**：`rules-MDLT.md`（77 行 / 8,130 B / 七节，常驻加载）+ `mdlt-machinery`（SKILL 61 行 / runbook v1.2.0 / 4 份 per-recipe manifest / `mdlt_lib` 三函数 22 用例 / runner 归位 `scripts/`）+ 适配器（26 自测 id 全绿 18.1s；`--mdlt-gate off|warn|hard`；证据目录唯一性闸门 S22/S23；`runbook_version` 运行期读首行）+ `AGENTS.md §4.13` 收敛为指针、`§4.16` 第 1/2 条改写（旧文逐字归档）+ 手册 110/110 索引与 3 条 deprecated 登记。② **进度**：**10/12 WP 闭合**；**WP-2.4 = `BLOCKED(resource_gate)`**（avail 8,820 < 11,000MB，无实地配对样本 → FC11 当前不可判定）；WP-3.1 = 登记层闭合。③ **采纳证据**：`warn` 5/5 命中（真实 dev + `deepseek-flash` + 真实注入）、`hard` 3 案全 `BLOCKED` 且未 spawn、逃逸 grep = 0。④ **独立观察**：GN-004 #2 = **6 HARD / 16 SOFT**；HARD-1（状态未同步）本块即整改、HARD-3（默认闸门）→ `rules §四-3~5`、HARD-4（证据唯一性）→ 已实现并取证；**HARD-5 与 HARD-6 均已于 2026-11-20 由人类处置**：V1/V2 首版被否决→改后批准（留痕 `§附录六`）；密钥裁「收尾脱敏」；`§4.15` 实例数口径同轮删除。⑤ **共享桥已修复**：核 `/api/health` ≈2.03s vs 桥探针默认 1.5s 失配 → 默认改 **5.0**（`u0_kernel_adapter.py`，回归 ALL PASS）；8770 从「他路 legacy 栈→死核 4096」收回归属，现 owner 37080 / `kernelChannel=up` / 转发抵达内核层。**新登记 N3**：多栈 guardian 竞抢全局 8770 属结构缺陷（本轮仅单 PID 收回归属），建议单独立项。⑥ **12/12 工作包达闭合**（11-21）：核重启后 `R76-A=PASS`；FC11 按**预注册 v2 口径**复跑——`EUREKA_ISOLATION=full`、**强制 off→on 差分**（9/10 案有差分）、`n=5`、`lower_bound=0.0pp ≥ −5pp`、`degenerate=false`、会话互不串通过；绝对 8/10 PASS（P4-A/P5-B `input_ok` 抖动、P5-A `BLOCKED(resource)`）。⑦ **多开手法已并入 MDLT**：runbook **v1.3.1**/283 行新增「多实例与隔离档」（shared vs full、六口跨模式碰撞、预算台数、归因硬闸门）+ recipe `parallel_pairing_full`（1.0.0，`not_yet_executed`）。⑧ **GN-004 #3 = 2 HARD / 12 SOFT**：HARD-1（锚点未同步）本块即整改、HARD-2（预注册口径不一致）已复跑对齐；S1/S2/S4/S5/S7/S8/S12 已修。⑨ **任务三值 = 未闭合（待人类终审签收）**；残余：`input_ok` 探针抖动、`parallel_pairing_full` 未演练、**核健康根修待专项**（桥侧仅放宽到 5s 容忍）。⑥ **接续**：资源回升 → 跑 2→6 对出非劣下界；`adoption/RESIDUALS.md R-20261120-01` 单案复绿（需 avail ≥8,800MB）。⑦ 锚点 = `.trae/specs/f41-mdlt-acceleration/`。

> **2026-11-20（早）F41 四锚冻结记录 · 已被上方执行块取代（历史）**：① **规划闭合**：`.trae/specs/f41-mdlt-acceleration/` 五件（spec / topology / tasks / checklist / note）定稿 **v1.0.0**，人类 `[V]` 已批 CP0；**任务本体 0/12 WP 执行**，台账 `actual agent id` 全空；② **结构**：12 WP / 4 组级语义层（G-A 适配器、G-B 预制件、G-C 规则、G-D 迁移）+ 1 直派叶（手册收敛）/ 7 批次 T0–T6 / 4 个 `[P]` 组 / 实际并行宽度 2（结构上限 3）/ 深度 2；③ **独立观察**：GN-004 **无 HARD**、11 项 SOFT 已处置（S1–S5/S7–S11 已修，S6 字符数双口径），`ses_e0c87154fffeNZrzoAPO3GejsA`；④ **零工程改动**：`AGENTS.md` 未动；`§4.13` 收敛与 `§4.16` 修订仅为草案（`note.md §九`），待人类给文本；⑤ **事实更正**：工艺手册实测 **110 个 B-ID（B-1..B-110）**（非 195 条）/ 188,264 字符（LF 归一化；含 CRLF 190,254）/ 337,030 字节 / 2,022 行；⑥ **待裁**：U7 证据写失败语义（建议对齐 README→UNDECIDABLE）、U11 两段规则文本、U9 覆盖率分母冻结；⑦ **接续**：四锚 + `note.md §九`；下一步等人类指示派 T0。


---

## 四-15 · HSG / f37 / 三镜

| 原行 | 块首（去粗体） | 字符数 |
|---|---|---|
| L54 | 2026-11-20 三镜组级包（HSG；非全局闭合）：① 语义冻结 = root 全局 135；三镜同一画布 = 全局 | 912 |
| L56 | 2026-11-20 H-14f 审阅包刷新（最新 HSG；人类签收仍未发生）：① 新包 `test_reports/f | 913 |
| L74 | 2026-11-19 Homura's Gun 机器链收口（最新；不是人类闭合）：① B1.1 修正 f37 H14 两 | 1005 |
| L76 | 2026-11-19 Homura's Gun 全面产品化/B1（历史锚点现状）：① 契约 v2 已落 public：` | 895 |
| L92 | 2026-11-16 f37-anchor-discovery 落地 [V] 接受（最新）：人类接受落地包（带残差）。L | 439 |
| L94 | f37-anchor-discovery 七字段（2026-11-16；[V] 后）：① 做到哪：WP-01..09 落 | 450 |

> **2026-11-20 三镜组级包（HSG；非全局闭合）**：① 语义冻结 = **root 全局 135**；三镜同一画布 = **全局 135 / 未闭合 19 / 归档 116**；三环 **30 closed / 18 declared / 1 unverified**；archive band **86**（legacy 全部 `status=archived`，asserted_status 仅散文）；② **`active` 从新快照/新发布链永久删除**；`status` 是唯一机械判据；H14 30 closed 归档、14 未闭合；F701 5 未闭合、无固定档；③ producer `ui/real_snapshot.py` v3 / 135，root `d7c02b25…25928`（`root_leaf_count=135`）；UI `constellation.html + constellation.js + real_model.js` 三镜同画布，archive band 非第四环，4 个 family view 保留；④ T3 独立验证 **A 38/38 PASS / B 35/35 PASS**，无 BLOCKED/UNDECIDABLE；T1/T2/T3/T4 task_id = `ses_e07b799c6ffeAmpFU4poQNXQyv` / `ses_e07b76c4fffe8hFfmf9t5hFbad` / `ses_e0791894dffeUfdN3a3mE9b9dU` / `ses_e07882845ffem3ag3NpXyqFEPm`；⑤ 人类签收未做；OI-1 历史死代码、OI-2 `public/schema` active 枚举（s0601 候选）、OI-3 serve 动态独立活测尚开；**不宣称 H-14/F37/全局闭合**。证据 = `test_reports/f37/hsg/three_lens/{CONTRACT,HUMAN_REVIEW,OPEN_ITEMS}.md` + `VERIFY/REPORT.md`。

> **2026-11-20 H-14f 审阅包刷新（最新 HSG；人类签收仍未发生）**：① 新包 `test_reports/f37/hsg/h14/f/REVIEW_PACKAGE_20261120.md`（22,744B，`sha256:c2e7cdbb…507fd8c65`）+ `SHORTEST_PATH_20261120.md` + `CURRENT_STATE_20261120.json` + `PACKAGE_MANIFEST_20261120.json`；② 44 docs=44 claims、header v2 44、`body_hash` **44/44**；root **`6db48b4e…`**（独立 merkle/state44/oracle/snapshot 五方一致）；counts **30/13/1**；relations **3**（s3a→s1/s2-b/s2-continuity，`depends_on`）；③ `CURRENT_STATE` 44 行与 state44 逐项 0 mismatch；184 evidence refs 存在、header drift=0；13 处 §二正文旧 evidence hash 已披露（header 权威，非 header 错误）；④ 独立复核 **PASS_WITH_CAUTION**：唯一 CAUTION = 旧包正文“未改”无仓内基线/git 历史不可独立证明；4 条红先证成立；**H-14f/C-HSG-6/C-HSG-12/H2 全部 false/未签**；⑤ 新包已并列 B2 59 CONDITIONAL、B3 86 PASS_WITH_RESIDUAL、W2 静态/`?source=prokaryon`、probe_v3 467/0、W3/R1 MDLT 3/3 与残余；**包是审阅输入，不是结论；不代签、不宣称 H-14/F37 闭合**。task_id：包 `ses_e0870fb33ffeknGZL3kc19IEYn`；独立复核 `ses_e086a89f7ffe07ieCb59JqJidG`。

> **2026-11-19 Homura's Gun 机器链收口（最新；不是人类闭合）**：① **B1.1** 修正 f37 H14 两条 evidence hash（spec `ff5d414c…`→`2be96757…`、tasks `727efce6…`→`6c92256a…`）+ `valid_until.dependency`；body_hash **44/44 不变**，仅 f37 文件 SHA 变化；**root `3af74ba9…`→`6db48b4e…`**；state44 `1a9e8f67…`、oracle `f15b802a…`；snapshot 诊断 `oracle/audit=match`（R1 独立 PASS）；② **B2 59**：观测时 62 目录 − 3 out-of-scope = 59；现 `f41-mdlt-acceleration` 为第 4 个 out-of-scope（当前 63），不并入；44/44 claim 唯一、12 列名新增、3 空目录；R2（f37 hash drift）已 resolved；③ **B3 86**：86/86、62/12/12、74/8/4；130 JSON = 86 legacy + 32 nonlegacy distinct + 12 nested；无 tombstone；④ **W2**：默认静态 B1 不动，`?source=prokaryon` 经 serve 代理 8781；live 空 0 确认空 / 503 显式 static fallback；HsgEntry 生产 URL 加 query；⑤ **F40/MDLT**：probe_v3 **467 checks/0 failed/33 red-first**；W3 UI MDLT 3/3；B1.1 R1 后 probe_ui/probe_v3 再 PASS；⑥ **残余/人类门**：H-14f、C-HSG-6、C-HSG-12 未签；真实 live 非空态与 Cherry live 未证；8781 有短暂 503 `madoka_inactive` 抖动；B2 3+1 out-of-scope owner 未定；B3 8 root 字节漂移/2 重复 id/30 非 ASCII；**不宣称 H-14/F37 全局闭合**。

> **2026-11-19 Homura's Gun 全面产品化/B1（历史锚点现状）**：① **契约 v2 已落 public**：`anchor_header_v2.schema.json`、`anchor_relations.schema.json`、`change_record.schema.json 1.1.0`（source 含 `prokaryon_tool`）；v1 冻结；Geass 60/60 正反测试；② **Homura prompt v2** 三份同文（6,328B/89 行，`bc52c625…`），运行时已确认九节结构；③ **W1 已加载**：bridge prokaryon/strict，`/api/hsg/snapshot`、`/pending` 200，`injection/segment` 503（无 index，不空段）；④ **B1 44 篇 H-14 已发布 v2**：`asserted_status` 恢复 H-14a 原文、`generation=1/supersedes=null`、两篇 status→declared、3 条 s3a `depends_on`；body_hash/正文/源 SHA 44/44 不变，validator 0 violations；⑤ **root** `874ec35b…`→`3af74ba9…`，oracle 已重钉，`real_snapshot.py --selfcheck` PASS；`V=unknown 44` 是 assert_status 原文结果；⑥ **未闭合**：H-14f 未签、B2 `.trae/specs`/B3 legacy 未迁、生产 UI 数据源未接、probe_v3 10 条旧预期待重基线、f31 owner 未确认；⑦ **接续**：`B1_PUBLISH_REPORT.md`、`b1/publish/**`、`w1/REPORT.md`、`prompt_v2/LANDING_REPORT.md`；**不宣称 H-14/f37 全局闭合**。

> **2026-11-16 f37-anchor-discovery 落地 [V] 接受（最新）**：人类接受落地包（带残差）。LAND-GN004 R2 = **CAUTION-PASS**；BLK-8 当前 `15EA17B3` PASS；P0 当前码 **20/0/1**（A-B07 UNDECIDABLE）；C-AD-14 `during=产品 I/O`（人类 2026-11-16 确认；CPU-spin 2.06–2.64 为接受残差）；MDLT PASS（v4-flash 豁免仅本轮）；BLK-9 PASS。**LAND-G2 = done；current-note 已同步**。残余：WP-08 8态/G-7/GC/R4；WP-09 0.40/1e5；通道 B 全 UI/1e6/1e8；WP-05/07/08/09 `can_close=false`。**不宣称全包/S5 全局闭合**；F701-a/F34/f37-homura-s-gun 仍未闭合。

> **f37-anchor-discovery 七字段（2026-11-16；[V] 后）**：① 做到哪：WP-01..09 落地 + LAND 审查 + [V] 已接受；② 为什么：LAND-GN004 R2 无 HARD、C-AD-14 已确认、BLK-8/P0 当前证据；③ 已闭合：WP-02/03/04/06 + BLK-8/9 + MDLT + 文档同步；④ 未闭合/残差：C-AD-14 CPU-spin 2.06–2.64、A-B07、WP-08 8态/G-7/GC/R4、WP-09 0.40/1e5、通道 B 全 UI、1e6/1e8、can_close=false；⑤ 当前不可判定：A-B07（真实断连/replay）；⑥ 下一步：按 [V] 接受残差，后续支线按各自四锚推进；⑦ 接续入口：`f37-anchor-discovery/{spec,topology,tasks,checklist,note}.md` + `land/verify/LAND_G2.md`。


---

## 四-16 · S5 并行 / GB2 / Rb+ / 刺探轮

| 原行 | 块首（去粗体） | 字符数 |
|---|---|---|
| L60 | 2026-11-23 Rd 刺探轮执行收口（最新）：R0 Full Rd + opt-in trace 已获批；R1 B | 1155 |
| L62 | 2026-11-20 P-3 生产端适配 + 独立复验（历史）：① P-3 真实 applied 已达成：produce | 899 |
| L78 | 2026-11-19 S5 并行现状（Rb+ / undo / G-21；供重入；本条为早间历史，当前共享面以顶部 HS | 1046 |
| L96 | 2026-11-16 S5 并行推进（排除人类活测签收；f38 / f24 / f31）：① f38 W8 经 F40  | 1009 |
| L98 | 2026-11-16 裁决执行（D1–D7）：D1=B f24 33 片静态：28 PASS / 0 FAIL / 5  | 679 |
| L100 | 2026-11-16 裁决执行（D6/D8/D9/B2）：D6=C1 RT-U-19 场景接受 `CUI-E-202`（ | 894 |
| L102 | 2026-11-16 规则清理与 L1-g：2048MB 已永久获批（`AGENTS.md` §4.13/§4.16；L | 705 |
| L104 | 2026-11-16 GB2 Wave2 + L1-g 收口：GB2 Wave2 45→59 case：B2 4P/3U | 1041 |
| L106 | 2026-11-16 GB2 端点接线 + H0 5 轮：GB2 四端点已接线并独立复验 PASS——`POST /ap | 1105 |
| L108 | 2026-11-16 H0 梯队复算 + 8770 重启 + undo 投影：H0 梯队校准（用已有 5 轮数据，不重跑 | 911 |
| L110 | 2026-11-19 Rb+ 追加轮 + undo/G-21：Rb+ G0 `RB+PREREG-20261119-v1 | 1502 |
| L166 | 2026-11-12 S5 静态并行：f38 fixtures 26→28/84（A-PERF-01、RT-U-15 P | 201 |
| L167 |  | 1 |
| L172 | 2026-11-13 S5-GLOBAL：V2 五件仍 `awaiting_human`（治理人工未落），`public | 311 |
| L173 |  | 1 |
| L176 | 2026-11-13 S5-PARALLEL：f38 28/84（静态可扩张 0；impl 20/human 3/liv | 269 |
| L177 |  | 1 |
| L253 | D1 已提前裁决（2026-09-24 人类即时裁）= C「核镜像 + 来源过滤」：登记语义之争结案（核镜像为准）——F | 294 |

> **2026-11-23 Rd 刺探轮执行收口（最新）**：R0 **Full Rd + opt-in trace** 已获批；R1 B0 采集 12s/29w + 补跑 6s/12w（18 成功写 / 12 checkpoint），**G1 总 NOT_ALIGNABLE**（core `checkpoint_bytes` 28B vs 1321B；run1 tools D=0.0937/p=0.9412、run2 tools D=0.7144/p=1.08e-6；live=window/offline=turn，T1 未定）；R2 **G2a/G2b 300+300 PASS**，`false_protection=0/300`，CP 上界 **0.009936≤0.01**，独立审计复核一致；R3 **1/4/2/1**（保留1/修正4/删除2/U1；T1、T6 仍悬空）；R4 **S0 wired / S1–S5 not_wired**，候选前沿仅 `model-conditional`；R5/R6 **当前类=U**（U-BLOCKED：n_main 未预注册+阈值占位；U-UNDECIDABLE：coverage/q/G1/T1），唯一行动 **PKG-U 生产规模 G1 定向 trace**；GN-004 **HARD=0**，2 项高偏差（R3 状态、G1 KS 仪器）已修；残余：consent 人类来源待 closeout、逐类 ε_fp、event_loss checkpoint 盲区、session-leg、T1/T6、run2 provenance。未改产品、未宣称闭合/产品可用。主报告 `test_reports/f38/rd_20261120/RD_REPORT.md`；task ids：R0 `ses_df9094e91ffeG4n4ZClhB50qKu`、R1 `ses_df90477c4ffexUmzcWnFIv5Ptt`、R2 `ses_df9045440ffes0fYQtGWoSGZFa`、R2 audit `ses_df8cfc810ffeQ1ee56cGVazQ55`、R3 `ses_df90434c9ffe6T4V6LTeR7HyUL`、R4 `ses_df8c190abffelNtjQbndV2IlzK`、R5/R6 `ses_df8b89792ffeGGlvy6tOCxupta`、G1 fix `ses_df8960f93ffefkUIfnTufNsLr4`、GN-004 `ses_df8acef1dffei27bGkM4jlcBHU`。下一步待人类批 PKG-U（consent expiry 2026-11-27）。

> **2026-11-20 P-3 生产端适配 + 独立复验（历史）**：① **P-3 真实 applied 已达成**：producer 适配 prokaryon `tool.call/tool.result/session.terminal` + `after_seq` replay 终态补读；真实回合发布 cp 26/27（complete）→ 真实鼠标 undo → DOM `receipt=1/verdict=complete`、`applied` 非空 ⊆ 本窗、`target.seq=26`（前一 cp）、文件 v2→v1（=reverse before_hash）、journal `undo_execution status=applied`；F40 55.9s PASS。② **独立复验**：applied / 通道 A / 原回归均 PASS（独立 fresh turn cp34→target 33；bridge 200 @ 13:04:59）；P-3 自述 blocked 证据为 **UNDECIDABLE**（UI 实际 `status=noop`，非 `blocked/no_previous_turn`），独立 fresh-session blocked **PASS**；未发现 seed 冒充/空 applied/伪造 journal。③ **残余**：桥 live 段仍漏投新 terminal（replay 兜底）；replay drain 偶发 503/504；DOM 中文乱码（结构解析）；madoka gate 漂移需 UI switch off→on（器械）。④ **状态**：undo A 的 C21/C22 以独立复验 PASS 为准；C23 按 noop≠blocked 记 UNDECIDABLE，另立独立 blocked PASS；**f38 仍不闭合**，人类闭合裁决未做。P-3 `ses_e08e4a4faffe84gQy53N0kW48C`；独立复验 `ses_e08be7cfbffezvfAJlDbFLJ7dv`。

> **2026-11-19 S5 并行现状（Rb+ / undo / G-21；供重入；本条为早间历史，当前共享面以顶部 HSG 段为准）**：① **Rb+** 已按指导文件跑完 P0→O/R/F→H1/H2→D→Report；**O G1 PASS / R G4 PASS / F PASS / H2 G5 PASS（7/7，RTO 16.3–44.8ms、data_loss=0、event_fidelity=1.0）**；**H1 FAIL**（C5/C6：must_protect_high .8446<.90；C8：CVaR95 .2522>.10L 与 C=.25L 互斥；C7 严格差 .0028），但 **gap vs oracle ≤.0069（低带 ≤.00385）**；**D = 不改算法**（信息/模型归因不成立，决策/severity 成立）。Claim = **L0 + H2 的 L1-局部**；**RT-H0-04 仍 FAIL、f38 未闭合**；人类思考用报告 = `.trae/documents/20261119_模块0_Rb+追加轮报告.md`；**cui-panguan 已暂停，等人类指示**。② **undo**：P-1 生产端已落地（`cui/producer.py` + `u0_cui_producer`；真实 checkpoint + 桥级 `applied/complete`；10 case 红先证）；P-2 + 真实回合 UI E2E **BLOCKED**（eureka 写权限为 Prokaryon 进程级 `_WRITE_PREFIXES` 硬编码；无实例级通道；放行需改共享执行器并重启，影响人类 Cherry）；**待人类选 A/B/C**（A 改 1 行+重启 / B 隔离栈 / C deferred）。③ **G-21 已修 A+C1**：GN-004/Homura/Geass spawn 失败统一走哨兵 → `execution_failed`；`test_u0.py` 98/0、预算 9/0、Submission 6/0、GN-004 7/0、Consumer 32/0；残留 R1 孤立 finish / R3 仅 WARN。④ **环境事实**：最近核查 8770/23336/23333 全部 FREE（无 LISTEN）；任何 dev/E2E 前先按实际 owner 复核，不按口述 pid。

> **2026-11-16 S5 并行推进（排除人类活测签收；f38 / f24 / f31）**：① **f38 W8** 经 F40 推进 registry：fixture-ready **28→31**、PASS **27→30**、UNDECIDABLE **56→53**、FAIL **1**（RT-H0-04 不变）；新增 2 个只读报告面钩子（`cui_sigma.t_star_conditional_report`、`track_b.rd.rd_identifiability`），3 条 human_needed 仅出决策包（A-CON-02 / RT-H2-10 / RT-U-19）；**f38/CP5/V1 未闭合**。② **f24 GB1 静态批**：GB-M1 91 条（append-only、SHA 匹配）、GB-B1 136/65/18（roundtrip bad=0）、GB-RT1 98/98 schema、GB-A1 34 分片仅 L0-b smoke、GB-RUN/GB-WALL 模板、GB-LIVE prep；`static_verify` **77/77** + 红先证 pair_ok；**GB1/B2/136 未闭合，GB2 live 未启动**。③ **f31 CP6 决策包**：59=53+5+1，53 项全在 `opencode/**` 禁写面 → `register_no_action`，5 项人类选择题（A-020 / B-086 / B-089 / B-098 / B-091），无写入取证 PASS；**CP6/f31 未闭合**。task_id：f38 `ses_e1bd78952ffeXy1zra1t5h0psL`；f24 lead `ses_e1bd75120ffeiA8Fjmx9TYNcVa`（叶 `ses_e1bd2715affeipn3A2LQoKAx3Y` / `ses_e1bc91cdaffeCY1sN0Lktn6I63` / `ses_e1bbf3b38ffeaf3T450BdUF0mx`）；f31 `ses_e1bd71c54ffe0U8uGzDqWeY0g7`。流程缺口：f38 代码变更档为事后补记（`.trae/documents/20261116_模块14_W8fixture钩子落地.md`），已登记。

> **2026-11-16 裁决执行（D1–D7）**：**D1=B** f24 33 片静态：**28 PASS / 0 FAIL / 5 BLOCKED**（4×RSS + L1-g >300s）；7 个原 FAIL 经 D-T5 stale 测试修复后全转 PASS（`test_reports/f24gb/gb_a1_dt5_20261116/`，变更档 `20261116_模块0_f24GB1_DT5stale测试对齐.md`）；静默窗源码零写入 **PASS**。**D2** D10：现码已含 settle reconcile（最终 sha256 `ce867b06…`），未改产品码；最终字节 **D10 4/4 PASS**（runE 覆盖 settled-drop）。**D3=A** `fixture_prepare.py` 完成，red/green pair_ok；live 留 GB2。**D4=A1** A-CON-02 **PASS**；**D5=B1** RT-H2-10 **PASS**，**B2 = BLOCKED（A6 不在 live 决策路径，无注入点）**；**D7=A** f31 53 项 `human_accepted_no_action` 已登记（CP6 未闭合）。f38 registry：fixture-ready **33**、PASS **32**、FAIL 1（RT-H0-04）、UNDECIDABLE 51。**D6/D8/D9 + B2 待人类裁**；f24 GB2 live 未启动。

> **2026-11-16 裁决执行（D6/D8/D9/B2）**：**D6=C1** RT-U-19 场景接受 `CUI-E-202`（`cas_miss`/409）→ **PASS**，产品零改；f38 registry **fixture-ready 34 / PASS 33 / FAIL 1（RT-H0-04）/ UNDECIDABLE 50**。**D8=H1–H5 全部切干净**：删除 6 文件（`opencode/dist_backup_20260925/edit.ts.debugstub.bak`、`PermissionModeDisplay.tsx`、`EurekaQuickStartButton.tsx`、`UpdateAppButton.tsx`、`CodeToolsService.ts` + 其 test），快照 `test_reports/f31/deletions_20261116/snapshots/**`，真实 import 0，`typecheck:web/node` exit 0；**H5 删除 = 解除 `run()` L950 红线，AGENTS §4.2.1 条文待人类追认修订**。**D9**：`P1-B-082` 追溯无批次归属 → 记 `resolved_deleted_unattributed`（已删干净、归因未留痕）。f31 计数 **53 accepted + 5 deleted + 1 resolved = 59**；**CP6 静态残余归零，live 门（batch2 冒烟）未过，CP6/f31 未闭合**。**B2=红队攻击剧本**：A6 攻击集 4/4 REJECT、`violations=0`/`leak_probe=0`、无产品改动；RT-H2-10 = PASS（B1 + 红队）。f24：33 片 **28P/0F/5B**（4×RSS + L1-g）；D10 最终字节 4/4 PASS；D3 fixture 就绪、live 未跑。2 条 f31 受影响测试为前置 D-T5（非删除所致）。

> **2026-11-16 规则清理与 L1-g**：**2048MB 已永久获批**（`AGENTS.md` §4.13/§4.16；L1-g p2–p5 永久适用；F40 `--mem-cleaner` 已接入，self-test 16/16）。**H5 条文已按人类“直接删、只记历史”清理**——`AGENTS.md` §4.2 / §4.2.1 禁止项1 / §4.4 的 `CodeToolsService.ts run()` 禁令已删并重编号；`cherry-write-surface.md` 禁止项1 + C/G 组活动引用已删；历史登记 = `ANCHORSHISTORY.md §四-9`，变更档 = `20261116_模块0_f31H5红线条款移除.md`，改前快照在 `archive/assets/doc/20261116_f31H5条文清理_改前快照/`。**L1-g 7 片**：PASS 1 / FAIL 2 / BLOCKED 4；覆盖 70/135 文件；p2–p5 child RSS 1566–1667MB > 1536 → 需 **2048MB 例外**（待人类裁）；p1/p7 FAIL 为 D-T2/D-T5 候选，不判产品红。**RT-H0-04**：`corr(q,p_true)` 在真实路径不可得（p_true 是隔离的 latent 真值）→ 停手，呈 A/B/C（A 真实校准实验 / B s0601 改可观测代理 / C 保持 FAIL）。f24 D3 live、f31 batch2 live、GB2 全量 live 未跑（待资源窗/授权）。

> **2026-11-16 GB2 Wave2 + L1-g 收口**：**GB2 Wave2** 45→59 case：B2 **4P/3U**、RT2 **1P/20U**、A2 **4F(D-T5)/1U**；**产品红 0**。根因更正：不是实例 `model=''`，而是探针只解析裸数组（prokaryon 返回 `{sessions:[...]}`，D-T2）；已修读取层。**产品缺口**：`undo`（URSL 有、`u0_http_bridge._ROUTES` 未注册，桥 502/核 404）、`idempotency` 404、`HSG /api/hsg/anchor` 404、`/session/:id/children` 404（cluster-tree 可由 parentID 派生）；A2 4 FAIL 为 `awaiting_human` 旧断言（GN-004 2.0.0 已 `decision=allow`，D-T5）；RT-S5-15 三源前提失效。资源：avail_min 5342MB（双实例 boot 瞬态）、CPU max 91%、内存 max 81%、child RSS 1058.3MB；手动 WinMemoryCleaner 1 次（5756→11750MB）；共享面 owner 不变。**L1-g**：135/135 覆盖；p1/p2/p3/p7 的 D-T5 测试已对齐（6 文件，RED→GREEN pair_ok 6/6）；L1-g 7 片 **P4/F3/B0**（p2/p3 为 295s inner shim 时间墙、文件级 20/20 全绿；p7 Fva2B3 known-red）；L1-b-1 **PASS**、L1-e-1 **FAIL 2×D-T5**（DataMigrationService 10008≠10009、mock 缺 `onTerminalRecordProduced`）。**RT-H0-04**：3 轮完成，R3 Pearson **0.7096** / Spearman 0.6844 / CI[0.6740,0.7461]，但生成器信息上限实测 0.7082 → **边缘 +0.0082**，非稳健；**RT-H0-04 仍 FAIL**，待人类裁 A/B/C。2048MB 永久获批 + F40 `--mem-cleaner` 已落（self-test 16/16）。

> **2026-11-16 GB2 端点接线 + H0 5 轮**：**GB2 四端点已接线并独立复验 PASS**——`POST /api/session/{sid}/undo`（真实 checkpoint → 200 `eureka.undo.receipt/1`，applied/complete；锁/幂等/空工作区均实测）、`POST /api/session/{sid}/recovery`、`GET /api/idempotency`（+`/api/capability/ledger` 别名；同键二次 fork 核 1 次）、`GET /api/session/{sid}/children`（bridge 由 `parentID` 派生，逐元素等 oracle）、`GET /api/hsg/anchor`（on_hold_hsg；无源 503 `hsg_not_ready`，注入后 200）。**R-1：共享桥 8770 仍跑旧代码，产品面仍 404 → 需受控重启窗口 + 跨线通告**；R-2：渲染层默认 `scope.kind="turn"` 缺 TurnRecord/ChangeRecord 投影，UI undo 诚实 blocked；R-6：验证叶 rogue 子桥曾覆写 `bridge_instance.json`/`prompt_segments/active.md`，已按活桥真值重建（语义一致、非逐字节）。RT2 依赖端点 case 仍 UND，因探针仍打核 `:4096` 老路径（R-3）。**RT-H0-04 5 轮 FAIL**：逐轮 Pearson 0.7096/0.7084/0.6663/0.6903/0.6744（2/5 达 0.70）；两次算法调整 v4/v5 仍 FAIL；真参数 Bayes oracle pooled 上限 **0.6904 < 0.70** → 瓶颈是生成器信息上限；RT-H0-04 仍 FAIL，待人类裁“新 PREREG 生成器 / 接受上限”。**f24 测试面**：A2 4 条 → PASS（GN-004 2.0.0 `decision=allow`）、L1-e-1 p6/p14 → PASS、L1-g p2/p3 拆片 → PASS；L1-g **P6/F1**（p7 Fva2B3 known-red）；**新发现产品红 G-21**：GN-004 spawn 失败时事务滞留 `decision_approved` 未收口 `execution_failed`（闸门包 A 复用哨兵 / B 扩迁移表）。

> **2026-11-16 H0 梯队复算 + 8770 重启 + undo 投影**：**H0 梯队校准（用已有 5 轮数据，不重跑）**：p_true 0.01→mean q 0.118（bias +0.108）、0.05→0.165、0.10→0.198、0.20→0.246（最贴）、0.40→0.336（bias −0.064）、0.80→**0.512（bias −0.288，系统性收缩）**；**p_true=0.7 插值 mean q≈0.468（bias −0.232）**；`TIER_CALIBRATION.md` 结论 = **之前用 Pearson（跨档排序）是错尺，未回答“p=0.7 时 q≈0.7”；梯队与滑块不同轴且缺 0.70 档**。算法层面确有水平收缩（p=0.8 时 q≈0.51），mock 信息损失（n_obs 4–32、π0 地板、partial 0.55）是主因；Bayes oracle 同样收缩。**8770 已受控重启**：pid 28480→**35724**，不可用 **26.45s**；`/healthz` 200、kernelChannel up；undo/idempotency/children 路由生效并端到端 PASS；HSG anchor 503 `hsg_not_ready`（on_hold）；核 23336 / Cherry 23333 owner 未变。**undo turn 投影已立项并落第一片**：`modules/模块0_核适配层/u0_gb2_endpoints.py` 补 `TurnRecord/ChangeRecord` 投影（turn=checkpoint 窗口，显式降级语义），V1 PASS、无需 cherry 写面；UI 层原本已支持 turn undo，dev UI e2e 待 8770 新码后补。**G-21 产品红待裁**：GN-004 spawn 失败时事务滞留 `decision_approved`，未收口 `execution_failed`（A 复用哨兵 / B 扩迁移表 / C 只登记）。

> **2026-11-19 Rb+ 追加轮 + undo/G-21**：**Rb+** G0 `RB+PREREG-20261119-v1` 冻结（p_band≤.20、p_refuse=.20、C=.25L、H2 7 案、N=10k/2k/1k/500×5、G0–G7）；O **G1 PASS**（独立复算 1.67e-16）、R **G4 PASS**（真实 CUI+FS replay 15 断言）、F PASS（`eureka.risk_evidence/1`）。**H1 FAIL**：低 p bias/MAE/ESS/CI 全过；C5/C6 FAIL（must_protect_high .8446<.90；.40 档 .724 / .80 档 .930）、C7 严格收敛差 .0028、C8 CVaR95 .2522>.10L（与 C=.25L 结构性互斥）；**gap vs oracle ≤.0069（低带 ≤.00385）→ 估计器近信息上限**。**H2 G5 PASS**（7 案；RTO 16.3–44.8ms；data_loss=0；event_fidelity=1.0；false_complete=0；DR-04/08 partial 合法）。**D**：信息/模型归因不成立，决策/severity 归因成立 → **不改算法**；τ=.17 过 C5 但 C8 需 .32–.40，窗口不交。Report claim = **L0 + H2 L1-局部**；不可写阈值达标/完整 L1/RT-H0-04 通过/f38 闭合；唯一残留“未有广泛实证”。**undo**：UI 五环（按钮→intent→桥→CUI→DOM）在受控 seed checkpoint 下拿到真实 `applied/complete`；真实 agent 回合仍不可达（P-1 无 CUI checkpoint 生产端；P-2 eureka agent 写权限被 `awaiting_human` 拦）。**G-21** 已修（GN-004 spawn 失败走哨兵 → `execution_failed`；单测/回归 PASS；同型缺陷仍在 Homura/Geass spawn）。8770 实测 owner 29264（新码生效，applied 收据为证）。**续接（2026-11-19 14:55+）**：undo **P-1 生产端已落地**（`cui/producer.py` + `u0_cui_producer`；真实 checkpoint `seq=1/2`、桥级 undo 200 `applied/complete`；10 case 红先证；F40 3×PASS）；**P-2 + 真实回合 UI E2E = BLOCKED**（eureka 写权限是 Prokaryon 进程级 `_WRITE_PREFIXES` 硬编码，无实例级通道；放行需改共享执行器并重启，影响人类 Cherry；且 8770/23336/23333 当前全部 FREE）。**G-21 C1 已扩到 Homura/Geass**：同哨兵收口 `execution_failed`；`test_u0.py` 98/0、预算 9/0、GN-004/Submission/Consumer 全 PASS；RED 4/3→GREEN 4/0。**Rb+ 报告** `.trae/documents/20261119_模块0_Rb+追加轮报告.md` 已落盘，等人类思考；cui-panguan 暂停。

> **2026-11-12 S5 静态并行**：f38 fixtures 26→28/84（A-PERF-01、RT-U-15 PASS；剩余 O-1 4/O-2 18/O-2b 4/O-3 30；550k 未授权）；f24 B-07b 静态 108 条分类（31 可立即静态/72 需 live/5 需人类/0 缺前置）；f31 CP6 59 项 53 静态可关/5 人类/1 失效。均未宣称闭合。
>
> **2026-11-13 S5-GLOBAL**：V2 五件仍 `awaiting_human`（治理人工未落），`public/schema/prokaryon/` 不存在；f38 28/84（+0，26 条 probe 重评）；f24 31 静态执行 25 PASS/2 FAIL/4 BLOCKED；f31 53 项 `candidate_static`（不宣称 CP6 闭合）；人类门 44 项/129 选项（f36/f29/f38 V1.1+550k/f39/URSL）。V2 阻塞 = `BLOCKED(governance_human_approval)`，非 Geass 不可用；未直写 public。
>
> **2026-11-13 S5-PARALLEL**：f38 28/84（静态可扩张 0；impl 20/human 3/live 33）；f24 6 争议项产品红 0/6（case20=D-T1+D-T2，CS-15=D-T5，OB-31/32/33 已修复登记过期，CS-14=D-T4 维持 BLOCKED）；f31 53/53 禁写面 register_no_action；人类门 44 项/129 选项刷新，10 条 stale 校正；V2 5/5 仍 awaiting_human、public 不存在、治理可达。未闭合。
>
> **D1 已提前裁决（2026-09-24 人类即时裁）= C「核镜像 + 来源过滤」**：登记语义之争结案（**核镜像为准**）——**F6-γ / F5 / D-B6-G / OB-9 及受影响判据重判一并归 B8 批落地**（人类指令「这个部分带来的影响也加入 B8 批一起做」）；**D-3b「懒登记=设计内」被否决** ⇒ 按「懒登记预期 0 = 绿」书写的判据须 B8 重判。详见 `note/00` §六「D1 裁决记录」；改前快照 = `.trae/documents/archive/assets/spec/20260924_f13D1裁决_改前快照/`（7 件）。


---

## 四-17 · 核潜力审计 / F702 / 人类轴心 UI 复测

| 原行 | 块首（去粗体） | 字符数 |
|---|---|---|
| L80 | 2026-11-19 人类轴心 UI 复测（真实 Cherry + self-iteration + F40）：① S1 | 846 |
| L82 | 2026-11-19 F702 已固定（v1.4；规划基线）：① 四锚+FOLLOWUP 已 Homura 固定 `.e | 461 |
| L84 | 2026-11-18 核潜力审计（最新；隔离双核 × 21 样本）：① 做到哪：波1 基线 + 波2 深挖 + 波3 报 | 710 |

> **2026-11-19 人类轴心 UI 复测（真实 Cherry + self-iteration + F40）**：① **S1 旧核+eureka**：H1 发送→首字 **1914.4ms**（p95 2129.1，n=21）、H2 完成 **2165.0ms**（n=21）、H4 点击停止→终止可见 **1602.0ms**（n=5）；② **S2 新核+eureka**：H4 **1068.9ms**（比旧核 −533.1），但 **H1/H2 BLOCKED(renderer_event_contract_mismatch)，0 样本**；③ **新 P0 G20**：新核 `part.text`/`message.assistant` 未被桥 `DELTA_EVENT_TYPES`（`u0_http_bridge.py:2843-2848`）与主进程 `TYPE_MAPPERS`（`EurekaAgentService.ts:785-813`）识别 → assistant block `unknown`、`.message-assistant=0`，而核侧 user+1/assistant+1 已完成；**缺陷 29（P0 4 / P1 10 / P2 15）**；④ **2.24s 降级**：11-18 18:32 窗口历史值，同臂 11-19 0.92–1.18s，跨窗对比作废；⑤ **B8** 是 5 轮总和（旧核 eureka 14.6–19.3s，单轮 ~3s；新核 5 轮 8.4s，单轮 ~0.95s）；⑥ **F34 D_total ~0.35s vs H4 1.6s = UNDECIDABLE(instance/predicate，待分解)**；⑦ **接续**：报告 v1.3 `final/REPORT.{html,md}`；G20 修复后补 S2 H1/H2 21 样本；S0（Madoka OFF）未测；R15 写面仍优先。

> **2026-11-19 F702 已固定（v1.4；规划基线）**：① **四锚+FOLLOWUP 已 Homura 固定** `.eureka/.anchors/specs/F702-kernel-potential-release/`（sha 6/6 一致，anchor_validate PASS/block=0）；② **36 点 / 6 波次 / 8 个 [P] 组 / MIS=12 / 令牌 25 / 覆盖 29/29**；③ **人类 [V]**：V1=A（`interrupt()` 接 TX4 14 字段，消 503 双写路）、V3=完整开放 shell + `public/` OS 级只读（无审批门/无沙箱）、V4=B（`task` 默认异步 + 同步兼容开关）；V2(G07)/V5(G19) 待裁；④ **执行门 = F701-a 闭合 + R15 收口，未过不执行产品改动**；F702 三值=未闭合；⑤ 接续入口：固定区四锚 + `FOLLOWUP.md`；报告 v1.3 为证据源。

> **2026-11-18 核潜力审计（最新；隔离双核 × 21 样本）**：① **做到哪**：波1 基线 + 波2 深挖 + 波3 报告（HTML/MD）+ 独立复核 + GN-004 已落；② **为什么**：新核已上线但终止语义未达预期，需量化"还有哪些旧核假设在压制新核潜力"；③ **已兑现**：终态 −65.7%（p50 2239.7→767.3ms）、建会话 −53.1%、消息读 −68.5%、经桥操作 −50.5%（仅完全可比格）；④ **未闭合/剩余**：缺陷 28（v1.1；P0 3 / P1 10 / P2 15：G01 SSE 端口耗尽、G02 工具轮 3/4、G03 终态 6 vs 14 字段；新增 W4-06/07 等）、剩余潜力 7 项可量化 + 2 未定量 + 1 UNDECIDABLE；U1–U8 覆盖 6 已补齐/1 部分（U3）/1 已设计测量（U8）；⑤ **当前不可判定**：桥建会话残差 46ms（G18）、G01 精确根因分支、子会话全链未 live；⑥ **裁决**：D1 工具轮无产品硬上限（非计数安全阀保留）；D2 G01/G03 归 R15 后新支线；D3 bash 放开为完整受治理 shell；D4 先静态补覆盖、P0 修完跑 Baseline v1（n≥50）；D5 授权落盘；⑦ **接续入口**：`test_reports/kernel_potential_audit/final/REPORT.{html,md}` + `.trae/documents/20261118_模块0_核潜力审计总报告与裁决.md`；R15 仍未闭合，其写面优先。


---

## 四-18 · 事故登记

| 原行 | 块首（去粗体） | 字符数 |
|---|---|---|
| L64 | 2026-11-20 一级事故复盘 + undo/Rc 续接（前序）：① 事故（P0）：U undo A 原始叶把 `s | 1167 |
| L255 | ## 一级事故登记（2026-10-17） | 21 |
| L256 |  | 0 |
| L257 | 等级：一级（P0）。事故：S5 W1 主会话把「独立性纪律」误读为「能力缺失」，并在未核对 `task` 权限 / `s | 1482 |
| L259 | ## subagent 卡死登记与防卡规范（2026-10-19） | 33 |
| L260 |  | 0 |
| L261 | 三次卡死（两个会话）：case A（f31 L1，02:43——bash 起实例：前台长驻 + 管道持有 → 工具不返回 | 481 |
| L304 | ## 系统事故登记（2026-11-09 12:45/12:52 · Kernel-Power 41） | 51 |
| L305 |  | 0 |
| L306 | 按 AGENTS §4.16（资源/崩溃护栏）登记；停手不叠加负载、上报人类。 | 41 |
| L307 |  | 0 |
| L308 | - 事实：Event 6008 记录「上一次系统在 12:45:17 的关机是意外的」；12:52:24 Kernel- | 99 |
| L309 | - 影响：重启后全部先前运行时进程不存在——桥 8770（PID 8400）、核 4096（PID 26016）、ker | 231 |
| L310 | - 归因：未定（整机级意外关机；崩溃前无可用实时采样，不能归因到单个 agent/进程）。 | 53 |
| L311 | - 恢复进展（20:21）：共享栈已由他方恢复——核 4096（PID 20004）+ kernel guardian（ | 165 |
| L312 | - 后续：如需 root_pacing 实机生效，仍需重新拉起 F34-E guard（另批/另经确认）；本轮未自行重启 | 70 |

> **2026-11-20 一级事故复盘 + undo/Rc 续接（前序）**：① **事故（P0）**：U undo A 原始叶把 `start_dev.py` 放前台执行；该脚本在 `start_dev.py:1392` `dev.wait()` 常驻，工具取消后子进程树未退，共享栈与 25MB 日志持续约 17h。**根因**：主线程委派契约只给测试加了墙，未给启动器加“禁止前台长驻 / 必须后台+重定向 / 就绪即返回”的生命周期约束；不是产品红、无数据损失、人类 Cherry 23333 全程未起。复盘 = `.trae/documents/20261120_模块0_undoA叶卡死一级事故复盘.md`。② **U 续接**：attach 既有健康栈（23336=10508 / 8770=23188 / 5232=5160 / 9392·23392=22648；24292 保留），零重启；1 行写前缀已加载；真实回合真实写入 `sandbox/undo_turn_e2e/rt_*.txt` **PASS**；真实 UI 空窗口撤销 `blocked/no_previous_turn` **PASS**；**applied 仍 BLOCKED**：`u0_cui_producer` 只认 opencode 事件形状，dev 桥为 prokaryon（`tool.call/tool.result/session.terminal`），且桥 live 流不投递新 terminal（重连重放可见）→ `published=0`；C14=BLOCKED、C15=PASS、C17=PASS；不伪绿。续接叶 `ses_e091ee73fffeDorL2fEo7j72lT`。③ **Rc**：G0 PASS、G2 PASS、G3 model-conditional pass、G4 已报告、G1 **未闭合**（tools/checkpoint 分布失败，ESS 40.8）、G5 **NOT_RUN**；d=10 A0/A1/A2 = **0.9558/0.9613/0.9601**（Wilson CI 见报告；**只能 model-conditional**）；独立审计 15/15 格复算一致（最大差 3.8e-5），红旗：时间戳不自洽、`p_cap` 每族 CI 偏窄、重加权分层偏离预注册、目录混入 undo A；可进人类摘要，**不闭合**。Rc lead `ses_e0ccbbdfbffeXtGQsXwR1eK5TE`；审计 `ses_e091ee54bffe3t4B6evC3i2CDT`。④ **下一步**：生产端 prokaryon 事件适配（P-3）另派；不启动前台长驻、不重启共享栈。

## 一级事故登记（2026-10-17）

> **等级**：一级（P0）。**事故**：S5 W1 主会话把「独立性纪律」误读为「能力缺失」，并在未核对 `task` 权限 / `subagent_depth` 的情况下把嵌套不确定性当作能力受限，由主线程直接并行发出 9 个叶工作包，越过 S5「主线 → 支线（闭包单元）」层；f24/f30 的内部分层被压平，f27/f31 内部扁平本身不是缺陷。**根因**：`.opencode/rules/rules-7.md` 旧本无嵌套语义（`.eureka/rules/rules-7.md` 已有修正版但未加载）；Trae 时代压测指南仍保留旧能力结论；S5 specs 仍用旧类型名，只有纪律句而无闸门返回-续接协议。**整改**：支线 [f32-guidance-reconciliation](file:///d:/eureka_agent/.trae/specs/f32-guidance-reconciliation/spec.md)（规则载体一致性与误导治理）已起；事故档 = [20261017_模块0_规则载体误导一级事故.md](file:///d:/eureka_agent/.trae/documents/20261017_模块0_规则载体误导一级事故.md)。**状态**：**f32 已闭合（2026-10-18 人类批准「批准F32闭合」）**；GN-004 T1 四轮 = 警示放行（`ses_eb6d72d86ffeIsB1Hl2b5R5jYN`）；V-f32-1/2 人类 2026-10-17 授权；补丁 + lint/sync/probe 已落盘；**T3 首次 = 阻断（T3 第四次=警示放行；可交人类活测）**；W1 暂停期零改写（hash 对账）。 **续（2026-10-17）**：人类指令继续 W1——首批（B0/R0 9 叶）完成 + 台账回填（核 DB 验证 9/9）；后续批次按嵌套委派与审查层级语义推进（闭包单元下沉、嵌套可用，不得压平）。**P0 传染源清除批（2026-10-17 晚）已执行**：rules-0 两侧种子句就地替换、runtime skills 补 canonical、根锚点去种子复述、W1 四支线 12 文件加映射注记、`.eureka` skills 五件补注、Homura 双落点对齐；变更档 = [20261017_模块0_f32传染源清除.md](file:///d:/eureka_agent/.trae/documents/20261017_模块0_f32传染源清除.md)。**二次更正（2026-10-17 晚，人类指令）**：① GN-004 方向更正——子代理可在自身委派范围内自行发起并闭环审查（不得越级自行宣称闭合）；② 委派深度语义更正——废止「L1→L2→L3 / 根→分支→叶」固定层数模型，改为**深度自定、不设上限**（层数由闭包结构涌现；相对词：拉起方/被拉起方/上级链/自身委派范围/越级）。已同步 `.opencode`/`.eureka` rules 与 skills + 根锚点 + modules 侧提示；`.trae` 遵令未触。 **清污批（2026-10-17 晚~18）**：集群假设去《AC》旧参照系辩护、两族治理工艺移出 rules-7（归各自提示词）、「opencode 工具约定」→「工具约定」、s0102/s0203 残留清除；**闭合登记 = f32 `ledger/closure.md §六`**。

## subagent 卡死登记与防卡规范（2026-10-19）

> **三次卡死（两个会话）**：**case A**（f31 L1，02:43——bash 起实例：前台长驻 + 管道持有 → 工具不返回）；**case B**（f31 L1，05:56——同 step 并行 task×2〔一 error 一长跑〕后父会话不恢复）；**case C**（f24 L1，14:31——**单 task 调用 error 后父会话不恢复；守了 R1 仍卡**）。共核：**工具调用异常（挂起/error）后父会话不能恢复**（引擎层缺陷）；R1~R6 为缓解、不能根治。**归因档 + 防卡规范（R1~R6）= [20261019_模块0_subagent卡死归因与防卡规范.md](file:///d:/eureka_agent/.trae/documents/20261019_模块0_subagent卡死归因与防卡规范.md)**（后续 agent 必读）；**机制修复 = 支线 f34**（无活动仲裁）；**卡死过会话不 resume（R4）**——f31 原 L1 已弃用；f24 原 L1 依 R4 换新会话接续。

## 系统事故登记（2026-11-09 12:45/12:52 · Kernel-Power 41）

> 按 AGENTS §4.16（资源/崩溃护栏）登记；停手不叠加负载、上报人类。

- **事实**：Event 6008 记录「上一次系统在 12:45:17 的关机是意外的」；12:52:24 Kernel-Power 41；LastBootUpTime = 12:52:22。
- **影响**：重启后全部先前运行时进程不存在——桥 8770（PID 8400）、核 4096（PID 26016）、kernel guardian（PID 8072）、F34-E guard（PID 25800）均 DEAD；8770/4096 端口 FREE；`bridge_instance.json` / `kernel_instance.json` / `heartbeat.json` 均陈旧。F35 运行时接线随之中止（V4 资产/代码未失）。
- **归因**：**未定**（整机级意外关机；崩溃前无可用实时采样，不能归因到单个 agent/进程）。
- **恢复进展（20:21）**：共享栈已由他方恢复——核 4096（PID 20004）+ kernel guardian（PID 8988）UP（lease ready）、桥 8770（PID 3084）UP（新路由在线，无令牌 POST→403）；**F34-E guard 仍未运行**；5173/23333 FREE。
- **后续**：如需 root_pacing 实机生效，仍需重新拉起 F34-E guard（另批/另经确认）；本轮未自行重启任何共享面。

---

## 四-19 · 2026-11-07 ~ 11-15 旧现状断面与旧七字段

| 原行 | 块首（去粗体） | 字符数 |
|---|---|---|
| L86 | 2026-11-15 现行状态（F701-a 启动 / W1 续推）：F701-a 已由人类批准并 Homura 固定（ | 731 |
| L88 | 2026-11-15 F701-a N 口径裁决落账：N 不设产品硬上限；本阶段实验/验收基线最高 160，N 档 `1 | 547 |
| L112 | 2026-11-10 现状（R10 后；历史，已由 2026-11-15/16 F701-a + f37 [V] 段覆盖 | 620 |
| L113 |  | 1 |
| L202 | 2026-11-14 现状收口 / 等待指示：R13.5b/R13.5c 及统计敏感性已落；F34 note/tasks | 159 |
| L203 |  | 1 |
| L206 | 2026-11-09 20:21 历史状态（由 2026-11-10 R10 段取代）：12:45 整机意外关机（Ker | 292 |
| L208 | 2026-11-07 09:xx 历史状态（共享栈事故与 f35 已由 2026-11-09 段取代；其余沿用） | 62 |
| L209 |  | 1 |
| L210 | 1. 做到哪里：S5 阶段 E · W1 进行中。A1 最终整合 = 32 PASS / 2 intentional F | 511 |
| L211 | 2. 为什么：A/B/C 类测试问题已按裁决修复；D 类资源 GN-004 = 警示放行但当前不批准永久 2G，建议暖增 | 173 |
| L212 | 3. 已闭合：S0–S4.5；F40 适配器与 AGENTS/手册上提；AGENTS 净化 + B+C（82,875B） | 292 |
| L213 | 4. 未闭合 / 残余：f24 A1 typecheck web 冷构建 + 2 intentional-red（s06 | 325 |
| L214 | 5. 当前不可判定：f24 A1 冷构建；B2 大量 BLOCKED/未执行；RT2 UNDECIDABLE/BLOCK | 90 |
| L215 | 6. 下一步：B2 补 7/9 条 per-script offset 包装 + 长窗 shard；RT-F13 等资源 | 130 |
| L216 | 7. 失败回退点：V=0（main 无 commit）→ 文件级人工重建；改前快照 `.trae/documents/a | 210 |

> **2026-11-15 现行状态（F701-a 启动 / W1 续推）**：F701-a 已由人类批准并 Homura 固定（`.eureka/.anchors/specs/F701-a/FIXED.json`，17/17 sha；CP0b 已闭合）。**F701-a 纳入 S5，作为新增核心支线；F34 保持冻结，R14 仍为 F701-a 的 FC6 尾巴。** 已建 `F701-a-PL`（`ses_e21f131a1ffekz9xVa5z8pNjWm`）并启动 W1：MB / TX-1 / IS-P0 三线并行；BP 仅 prep（TX 契约前不实现）。A 决策已落：TX-2/2.3（限定）、BP-1（形状层限定）、IS 视图层 + GN-004 HARD 0、MB live 6×7（N≥100 截断）、E1 fence 修复（新核单写路径；opencode legacy 零改）、V3/V4 记录、共享 4096/8770 恢复（三源一致，23333 未动）。**V2 `f701a-v2-terminal-20261115-01` 仍 `awaiting_human`；public 零写入**。P0：E4 未复现冻结；E4b panel 已开但 state-only 注入 0/0，H2 未支持/未排除，H8 强线索（`/agents`/panel 后 renderer 停摆，8/16 boot）。**E4b 有流程偏差：16 次 boot、ON panel case 120.49s >120s、STALL 未立即停手 ⇒ 只作线索，不作证据；已停止 live。** F701-a 整体未闭合；R14 未跑；不得写“全局闭合”。

> **2026-11-15 F701-a N 口径裁决落账**：**N 不设产品硬上限**；本阶段实验/验收基线最高 **160**，N 档 `10/20/50/100/160`（每档 21），**N=200 不做**。**160 是产品级阈值设计语义（baseline/压测阈值），不是产品上限**：N≤160 强制 GPU/WebGL 收益极有限；N>160 更需折叠收纳而非硬件硬堆；160 用于防无界过度工程，超过 160 的真实问题留未来迭代。追溯：`MAX_SUBTREE_NODES=64` 非 Cherry 原生，是我们 F19 R4b 的 BFS 采集防御界（`useChildSessions.ts:30`；2026-10-06 变更档；2026-10-21 GN-004 已指出真实路径到不了 160）；已降为可配置采集安全界（默认 256 + 时间预算 + 显式截断 + 可续采），N=160 可达，N=200 不测。FPS 采用 60fps 目标 `p95 frame_time ≤16.7ms`、30fps 底线 `p99 ≤33.3ms` + long task/jank；不锁 60，不惩罚 >60。F701-a 仍未闭合；public 零写入；R14 未跑。

> **2026-11-10 现状（R10 后；历史，已由 2026-11-15/16 F701-a + f37 [V] 段覆盖）**：S5 W1；F02 终止链 R10 完成——single `D_total p50 363.4ms`（距 300ms 仍差 63.4ms），`A_main 119.0ms / B_render 231.4ms`；P4 mirror 事件唤醒保留（配对 A/B −64.7ms），P1 共享 facts store、P2 跳过终态重探、P3 结构复用均被 A/B 证伪并回滚；B_render 内 `store→commit 175.2ms` 为主项，`帧→renderer 6.4ms` 但 p95 441ms 双峰；<300ms 未达、f34 未闭合。其余已落：f26 U7 契约 1.2.0 已由 Geass 落盘；f31 A 移除 /code /openclaw；f39 V1/V2、f25 C4-8/V4 已确认；f36 W6 R1–R8；f28 8770 新桥已部署；f27 B7 严格 5/5；F35 实现 + 20 音资产迁入模块15；X-M4 skill 60/60 召回；URSL 静态。仍待人/机器：f34 <300ms、f24 B2 残余、f38 fixtures/live、f29 WP8、f36 final/GN-004、f27 CP-V-Value、F35 听感、V6/G2。
>
> **2026-11-14 现状收口 / 等待指示**：R13.5b/R13.5c 及统计敏感性已落；F34 note/tasks/checklist 已 append；事故档已记；`current-note` 已对齐。F34 整体仍 **NOT CLOSED**；R14 未启动。等待人类下一步指示，不再自主推进。
>
> **2026-11-09 20:21 历史状态（由 2026-11-10 R10 段取代）**：12:45 整机意外关机（Kernel-Power 41）→ 12:52 重启；共享栈已由他方恢复（核 4096=PID 20004 + guardian 8988、桥 8770=PID 3084，新路由在线），5173/23333 FREE；**F34-E guard 仍未运行**。F35 V4 已全冻结 + 代码级接线完成、运行态 UI 未起（详见 `status_20261109_f35` 与文末「系统事故登记」）。其余支线本轮未复核，沿用下段（除共享栈事故/f35 外）。

> **2026-11-07 09:xx 历史状态（共享栈事故与 f35 已由 2026-11-09 段取代；其余沿用）**
>
> 1. **做到哪里**：S5 阶段 E · W1 进行中。A1 最终整合 = **32 PASS / 2 intentional FAIL / 0 shard BLOCKED**；2 个 intentional-red 为 Fva2B3 2 用例（s0601 缺 unknown→running 边）；typecheck web 冷构建仍 BLOCKED。B2 = partial（1 PASS；19 BLOCKED 解除；路径 34 BLOCKED/30 待执行；点 54 BLOCKED/80 待执行），主要阻断面 = 旧 f13 探针硬编码、长窗 >120s、资源窗、缺失探针。RT2 = 98/98 有记录：PASS 47 / UNDECIDABLE 22 / BLOCKED 29；RT-F38 45 案真实复跑 PASS；RT-F13 剩余 20 资源 BLOCKED。M1 补充 = 50 条（14 域 + F40 8 条）；覆盖矩阵 22/22 域（13 部分）。S5 缺口审计约 61 组；最关键的全局阻塞见 `s5-finalization/ledger/branch_gap_audit.md`。
> 2. **为什么**：A/B/C 类测试问题已按裁决修复；D 类资源 GN-004 = 警示放行但**当前不批准永久 2G**，建议暖增量 + 分段类型检查 + 一次性诊断；1536 仍为上限。B2/RT2 已真实执行但受资源/探针参数化阻断面限制，B2 仍远未闭合。多窗口 46 环境 BLOCKED，47/48 ready；47 已清理。
> 3. **已闭合**：S0–S4.5；F40 适配器与 AGENTS/手册上提；AGENTS 净化 + B+C（82,875B）；f39 T10/T11/T13(B/root)/LIVE-1/2/3 历史证据；**f39 T10 main runId parity（4 samples exact）**；f24 T1-R3 HARD-1/2/3；f24 T1-R5 HARD=0 警示放行；A/B/C 修复（R7/R8/L0-a/L2-c-1/L1-a-1/L1-e-1/R9 4 stale）；RT-F38 45 案复跑；M1 50 条；覆盖矩阵/F40 纳入；S5 缺口审计。
> 4. **未闭合 / 残余**：f24 A1 typecheck web 冷构建 + 2 intentional-red（s0601）；B2 路径 34 BLOCKED/30 待执行、点 54 BLOCKED/80 待执行；RT2 22 UNDECIDABLE + 29 BLOCKED；B1 `mapping_verified=false` + 108 点/58 路径未执行；f39 T11 专用 turn1→turn2 + heavy 资源残余；f25/f26/f27/f28/f29/f34/f37/f38/f39/f40/f24-β 未闭合；S5 C1–C12/V1–V6/GN-004 T3/G2 未达成；V-GB-1/2/3 未裁决。
> 5. **当前不可判定**：f24 A1 冷构建；B2 大量 BLOCKED/未执行；RT2 UNDECIDABLE/BLOCKED；f39 T11 fixture；分支缺口。
> 6. **下一步**：B2 补 7/9 条 per-script offset 包装 + 长窗 shard；RT-F13 等资源窗；分支缺口静态修复（f37/f34/f40/f36 等）；A2 待 A1 资源/冷构建处置；F1/F2 待三通道；不宣称闭合。
> 7. **失败回退点**：V=0（main 无 commit）→ 文件级人工重建；改前快照 `.trae/documents/archive/anchors/purification_20261107/pre/`；f39/f24/f40 四锚为各自回退点；f24 `L0-a/L0-b` 污染已登记 D-T2/D-T3；多窗口 47/48 按 launcher PID 精确清理，不碰共享核/桥/人类 Cherry。


---

## 四-20 · AGENTS 状态段旧口径与 2026-11-07 追加

| 原行 | 块首（去粗体） | 字符数 |
|---|---|---|
| L221 | 2026-11-07 追加（疯狂档 Geass 免裁决机制）：审查确认原机制未关闭（`is_human_review_r | 790 |
| L223 | 2026-11-07/08 追加（F3-A UI 唯一模式通道）：机器面 + 加固批 + 受控 contract liv | 2065 |
| L225 | 2026-11-07 追加（f26 疯狂档提示词与 G0 角色纪律）：已落——狂奔档 = 指挥档关闭人类干涉版（禁止 q | 1029 |

> **2026-11-07 追加（疯狂档 Geass 免裁决机制）**：审查确认原机制**未关闭**（`is_human_review_required` 对 contract 恒 True、无档位感知；schema 硬拒 contract+skip）。已就地修复：`madoka_orchestrator` 增 `MADNESS_MODE_NAME` + `mode_name` 感知；`validate_submission` 对疯狂档 contract+skip 归一化；`is_human_review_required` 在狂奔档恒 `False`（人类预授权）；`u0_governance_consumer` 经 `_active_mode_name()` 传档位，疯狂档 `actor=madness_preauthorized`，U1 `source=规则引擎` + rationale 前缀 `【疯狂档预授权】`（F1 复审后修正，`ledger_record_ok=True`），自动批准并派发 Geass；指挥/常规档不变，档位不可读 fail-closed；工具描述同步。证据：GREEN `e22 16P+1S` / `u0 62P` / `madoka 22P`；RED `e22 1F(AssertionError)`。GN-004 复审 = **警示放行、无 SOFT_BLOCK**（F1 审计来源已闭合；O-1~O-3 低级别残余；F3 档位切换鉴权/留痕待人类裁定）。变更档 = `.trae/documents/20261107_模块0_疯狂档Geass预授权机制.md`。**live 未闭合**（需 dev/共享桥协同窗口）。详见 `.trae/specs/f26-mode-switch-system/note.md §二十六`。

> **2026-11-07/08 追加（F3-A UI 唯一模式通道）**：机器面 + 加固批 + 受控 contract live + 8770 重启已落——桥机器令牌门（无/错令牌 403、GET 公开）+ 最简审计 `.eureka/config/mode_switch.jsonl` + cherry UI IPC（渲染层无直接 fetch，主进程带 `X-Eureka-Mode-Token`）+ `IpcChannel.ts/.js` 同步 + 重启档位持久化/回放 + 令牌轮换 ACL `(R,W,D)` + 段写事务回滚 + UI gate 去除。MDLT（SI-20000 独立桥 28770）：**B1 UI 三连切+审计（重试 PASS）/ B2 疯狂档 anchor 自动批准（Homura、U1 规则引擎+【疯狂档预授权】）/ B3 切回 sage 人类裁决 / B4 无·错令牌 403 全 PASS**；受控 contract live = Geass 写 `public/config_template/_f3a_contract_live_probe.json` 27B，pre/mid/post 目录 SHA 已记（pre=post=`186b40f3…d0a0`，mid=`df75441d…e5fc`），删除复原无残留。**8770 最终精确 PID 11180→12960→9636→24132 重启（加载 06:01 最新 bridge）**：最终只读复核（F40 适配器 `closeout_final/8770_verify_final2`，0.248s）PASS——GET 200、无/错令牌 403、模式/审计 44 不变、sidecar 含 `modeControlTokenPath`、令牌 ACL `(R,W,D)`；b7 当前 running（`persistentInconsistencies=13` 仍在）；**当前 8770 无 guardian 托管（叶以同令手动启动 24132）**，需恢复看护。**未闭合**：human Cherry UI live、b7、生产 8770 正向令牌路径（UNDECIDABLE，刻意未发正确令牌）。GN-004 direct 终审（`ses_e48360c30ffemgaLyvr5wj7aeG`）= **警示放行**；**GN-004 final2（`ses_e47e8dc1cffeZefWGHY2KYqukQ`）= 警示放行（无 SOFT_BLOCK）**。观察项处置：E 回滚已补测 **8P/2S**（pytest 0.86s / adapter 2.602s；2F-red；1 条 test-only coroutine warning 登记）；`active.md` 0B 快照已存 `closeout_final/active_md_pre/`；preflight 三源 = **UNDECIDABLE（部分；main config_port 未暴露；证据 `closeout_final/preflight_three_source_run2`）**；写面两个测试文件已补入 `cherry-write-surface.md` L 组；9636 代码时点已随 24132 重启消解。残余：human Cherry UI live / b7 `persistentInconsistencies=13` / 生产 8770 正向令牌路径 UNDECIDABLE。`token tmp` 已清（sweep 补回退 + 测试）。f24gb hung 进程 pid 18952 未触碰（他路；当前不可判定）。共享核 4096 在窗口内由 pid 3300→9892（外部支线，非本叶；已登记）。变更档 = `.trae/documents/20261108_模块0_F3UI唯一模式通道与测试计划.md`；证据 = `test_reports/f26/f3_ui_only_20261107/{channel_a,channel_a_ui,channel_a_fix,mdlt,mdlt_r2,mdlt_r3,closeout_final}/**`；E 回滚补测 8P/2S（适配器 0.86s；1 条 test-only coroutine warning 登记）；active.md 快照 0B 已存 `closeout_final/active_md_pre/`；preflight 三源 = **UNDECIDABLE（部分；main config_port 未暴露；证据 `closeout_final/preflight_three_source_run2`）**；`GN004_final2` = 警示放行（见上）；8770 当前无 guardian 托管（pid 24132，需恢复看护）。

> **2026-11-07 追加（f26 疯狂档提示词与 G0 角色纪律）**：已落——狂奔档 = 指挥档关闭人类干涉版（禁止 question/对齐、未闭合不得终止/暂停；治理权委托边界按人类 Q1：资源自主处置不骚扰人类 / 契约变更自主决定视作预授权 / `public/` 保护全局生效 / 一级事故写档不上报 / GN-004·Homura·Geass 生效但关人类裁决）；指挥/疯狂档均强制显式调用 `G0-zero-mask-meta-discipline-ritual`。G0 skill 四位置：①「点名锚定」保留在 SKILL.md（点名 lelouch/Zero/skill 名或别名 → 主线程 + 进度最大化 + 反元污染 + 防叶漂移）；②「主线程派遣义务」已按人类指令移入 `references/main-thread.md` §七（SKILL.md 本体仅留指针；主线程最大义务 = 委派 subagent；常规唯一例外 = 脚本脚手架只读查询/审计；current-note/G2·task_id 台账·人类信号出口属角色义务；纯胶水/瞬时单步与异常条款见 ref）；references 同步限定「单动作/单文件小改→自做」仅为只读/审计/纯胶水。Q2 裁定不改 `rules-7-b`。GN-004 两轮独立审查均**警示放行**（HARD=0）；机器面 GREEN `20 passed + 7 skipped` / `7 passed + 3 skipped`，红先证 `7/7` + `3/3` AssertionError。终态：四位置 SKILL.md `84A02468…1B9C`、references `2C16E0E0…5DFF`；证据 `test_reports/f26/prompt_segments_20261107/{segments_r5,sink_r4,segments_red_r4,sink_red_r4}`。变更档 = `.trae/documents/20261107_模块0_f26疯狂档提示词与G0锚定.md`（status=已完成，未升已关闭）。**live 未闭合**：真实 dev prompt 注入 / 疯狂档行为级（无 question、不暂停）待协同窗口。详见 `.trae/specs/f26-mode-switch-system/note.md §二十六`。


