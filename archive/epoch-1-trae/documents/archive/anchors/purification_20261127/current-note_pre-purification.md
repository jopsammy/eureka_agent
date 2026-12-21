---
timestamp: "2026-11-24"
issue_id: "S2-20260813-02（S2 时代 id，历史保留；现行断面见 status_now）"
status_now: "2026-11-24 首个断面：三线锚点（F34/F701/F701-a）program-level 闭合并接受残余；R18 root 811.4/976.0 显著优于旧核 993.5/1144.8（n=21），child p95 2049.1 FAIL；磁盘止血 ≈139GB→≈70.0GB；F41 MDLT 闭合。S5 阶段 E·W1 全局未闭合。锚点净化三波（current-note 激进档 / AGENTS 状态段 / 任务族折叠 14 族）已闭合；残余 6 族与 22 条待裁项见 `.trae/documents/20261124_模块0_锚点净化.md`。**2026-11-26 增补：f42-tui-surface Phase 1 执行收束——P1.0 / P1.5–P1.9 点级已闭合，P1.1 / P1.2 / P1.3 / P1.4 未闭合（残余 R1–R5，R4 = 上游无 permission 生产者）；单元整体未闭合；Phase 2 入口门 BLOCKED。详见本文件「f42-tui-surface 断面登记」。**2026-11-27 增补：TUI 语义对标复刻六波完成——七域 227 案 / 218 PASS / 0 FAIL / 8 BLOCKED(Phase2) / 1 UNDECIDABLE，P0 覆盖 81/98，已修 23 项缺陷，215 tests；挡用残余仅 3 项（历史水合 + 真实审批/提问，均 Phase 2）；单元仍未闭合，待人类试用。**"
status_closed: "F34 / F701 / F701-a（program-level，human directive 2026-11-24）；磁盘止血与写面治理（程序级）；F41 MDLT 12/12（人类签收）；锚点净化三波（程序级：current-note 激进档 + AGENTS 状态段 + 任务族折叠 14/20 族）；S0–S4.5。明细 → 本文件「当前基线」。"
status_open: "R18 child p95 尾部 + B_bridge 残差；F702 面-A 交接完成（执行门 OPEN 2026-11-25，面-B/面-C 可起）；HSG / H-14f 签收；F35 / G20；MDLT 8 项；磁盘 6 项；**f42 Phase 1 残余 R1–R5**（thinking 帧未观测 / manual 追新 UNDECIDABLE / 真机粘贴+IME / root 真实裁决 BLOCKED / TX4 真帧+SSE 续读）。明细 → 本文件「未闭合项」+「f42-tui-surface 断面登记」。**f42 语义复刻残余**：P0 81/98，挡用 3（SS-013 历史水合 / SS-053·055 真实审批·提问，均 Phase 2），其余 GAP 见 `test_reports/f42/mdlt/FINAL_REPORT.md`。"
---

# Eureka Agent 跨阶段 current-note

> **2026-11-24 锚点净化（激进档，人类授权）**：本文件现状层只留「此刻有效」；历史断面 / 过程叙事 / 更正链已**原文逐字**迁入 [ANCHORSHISTORY.md](file:///d:/eureka_agent/ANCHORSHISTORY.md) **§四-11 ~ §四-20**（来源 = 净化前快照 sha256:`c21e423b51be45e0e512fa831a357486033d18a6a6b9213285b903fb20034a17`）。**本文件不再内联承载历史登记**，历史块一律按 §四 分区回溯。

## 全局判断（一句话）

**三线锚点已按人类 2026-11-24 指令 program-level 闭合（接受残余、不伪填、不宣称技术全绿）；root 路径新核已显著优于旧核，但 child p95 尾部仍 FAIL；F702 执行门已于 2026-11-25 开启（R15 收口签收，面-B/面-C 可起）；S5 全局未闭合；f42 TUI 表面 Phase 1 已执行收束（6/10 点闭合、4 点残余、单元未闭合、Phase 2 门 BLOCKED）；f42 语义对标复刻六波完成（227 案 0 FAIL、P0 81/98），待人类试用。**

## 七字段（接续第一落点 · 2026-11-24 断面）

> **口径更正登记（2026-11-24 锚点净化）**：本节取代原 L208–L216「2026-11-07 09:xx 历史状态」块——旧块标题自称历史、实为全文唯一七字段（C-05）；旧文原文已逐字迁入 ANCHORSHISTORY §四-19，旧表述保留于此登记。
> 1. **做到哪里**：S5 阶段 E · W1 进行中（判据口径待裁，见风险 D5）；三线锚点 F34/F701/F701-a = program-level 已闭合；R18 主线报告已出；磁盘止血与写面治理已闭合（程序级）；F41 MDLT 已闭合（人类签收）。
> 2. **为什么**：人类 2026-11-24 直接指令闭合三线并接受残余（不伪填 accepted residual）；R18 以同桥同 n=21 口径证明 root 改善可归因；磁盘止血是继续推进的资源前提。
> 3. **已闭合**：见「当前基线 A1/A2/A4」+「活跃支线路由」中标注已闭合的支线（f13 / f14 / f23 / f32 / f24 条件闭合 / f30 / f31 / f33）。**+ f38-b 阶段 1–3（阶段 3 = G3 限定闭合，2026-11-27；限定见其 `note §五十六`）**。
> 4. **未闭合 / 残余**：见「未闭合项 B1–B8」（R18 child p95 尾 / F702 门 / HSG 签收 / F35 / G20 / MDLT 8 项 / 磁盘 6 项 / D7-D8 暂缓）。**+ f38-b：阶段 4–7 未开始（迭代 0 轮）；S1 `BLOCKED(producer T7)`；S4 条件外；阶段 3 限定项（① 弱认证 95% 上界 .1840；③ S3 n=28/30）**。
> 5. **当前不可判定**：W1-β 定义与验收入口（本文件与 spec 均无定义，C-13 断链）；F41 签收治理锚点的 target 路径不可解析（C-14）；S5 阶段 E·W1 口径（唯一来源为 2026-11-04 口径）。
> 6. **下一步**：见「下一步 C1–C4」（R18 尾部归因 → PKG-U 待批〔consent 2026-11-27〕→ **F702 门已于 2026-11-25 开启：面-B 起 E1 下游同步 → A1/A2；面-C 等 B1 安全阀基线** → 锚点净化三波已闭合、残余见 C4）。**+ f38-b：下一步 = 阶段 4（q 校准 + Pareto 搜索），交接包 `execution/E4/STAGE4_HANDOFF.md`；复盘 `execution/E3/RETRO_STAGE3.md`（仪器返工 57.1% / 产品缺陷 14.3% / 真实测量 28.6%）；启动须人类指示**。
> 7. **失败回退点**：**V=0**（git `main` 无 commit）⇒ 一切回退 = **快照文件级重建**；本轮净化快照 = `.trae/documents/archive/anchors/purification_20261124/current-note_pre-purification.md`（sha256 `C21E423B…34A17`）。

## 当前基线（磁盘可证）

| # | 基线 | 证据 |
|---|---|---|
| **A1** | **三线锚点 program-level 闭合**（非技术全绿）：F34 四锚 append `已闭合（program-level, human directive 2026-11-24）`；F701 gen18 FIXED `sha256:f2a67af398cbbbbbf599c02377f7aa6d3d02624284580939ae478b0a3cd8d823`；F701-a gen9 FIXED `sha256:21d64ef08fa1b085ef9251370d6ccaebf40e9ecaedc72934b656bc68a570439d` | 变更档 `.trae/documents/20261124_模块0_F34_F701_F701a闭合.md`；`.trae/specs/f34-subagent-hang-guard/` 四锚；`test_reports/homura_closure_20261124/gen18_sha256.txt` / `gen9_sha256.txt` |
| **A2** | `anchor_validate` verdict=PASS / **block=0** / warn=2（`AH-MISSING`×2，F701-a legacy 头）；F701-a ledger 原值 `52/25` + `STILL_NOT_ELIGIBLE` 保留、未伪填 | `test_reports/homura_closure_20261124/integrity.json` |
| **A3** | **R18 性能基线（n=21，唯一权威口径）**：root p50/p95 = **811.4 / 976.0ms** vs 旧核同新桥 **993.5 / 1144.8ms**（Δp50 −182.1，95% CI[−286.6,−98.2]）；分段 B_bridge 629.1→481.0；child p50 **209.8** / p95 **2049.1 = FAIL(p95>300)**（R17 P5 为 207.3 / 258.6） | `test_reports/r18/R18_REPORT.{html,md}`；变更档 `.trae/documents/20261124_模块0_R18停止时延内核join异步化.md` |
| **A4** | **磁盘止血（程序级闭合）**：工程 ≈139GB → **≈70.0GB**（test_reports 112.3→**57.32GB**）；F1–F8 + R1/R2 修复；通道 A 五案全 PASS（207 例） | 变更档 `.trae/documents/20261121_模块0_磁盘空间止血与写面治理.md`；`test_reports/f40_test_adapter/runs/20261124T0236*` |
| **A5** | **运行栈**：以 `test_reports/runtime_ports*.json` + 实际监听 owner 为准（`status_20261123_mdlt` 的「23336 / 8770 未运行」已被磁盘实测反证：四端口 LISTEN；C-02 登记于 ANCHORSHISTORY §四-14） | 端口实测 |

## 未闭合项（接续必须带走）

- **B1 R18 尾部**：child p95 尾部（同 target 3 尾 392.3 / 2049.1 / 2814.1，跨进程分裂 + 低 avail 带）；B_bridge 残差（仍高于旧核 300.3）；Delta 队头 / 停止确证未量化。
- **B2 F702 执行门已开（2026-11-25）**：门 = **R15 收口（program-level，人类签收）+ F701-a 形式校验（17/17）**；V2(G07)=批准 / V5(G19)=A 已裁。**面-A 交接完成**（`test_reports/f702/gate/GATE_RECORD.md`、`test_reports/f702/r15/CLOSURE_RECORD.md`、锚点 v2.2 gen2）。**面-B / 面-C 可起**（C 的 B2 需等面-B 的 B1 安全阀基线）。面-A 余项：1-01a 规范门红（模块12 TS6133，他线）、1-01c SSE 绿侧、1-01e 签名 accepted residual（OSS 免费通道）、FC12 38 项待裁、R15 残差 R-1/R-2。
- **B3 HSG / H-14f 人类签收未发生**；三镜 OI-1（历史死代码）/ OI-2（`public/schema` active 枚举，s0601 候选）/ OI-3（serve 动态活测）仍 open。
- **B4 F35 未全局闭合**（V4 已批准全冻结 + 代码级接线完成，`root_pacing` 生产者缺位）；原七字段残余清单漏列，本清单已补。
- **B5 G20 无关闭记录**：新核 SSE `part.text` / `message.assistant` 未被桥 `DELTA_EVENT_TYPES` 与主进程 `TYPE_MAPPERS` 识别，H1/H2 BLOCKED；此后无一处声明已修。
- **B6 MDLT 未闭合 8 项**：U2 陈旧映射 404 / U3 `sessions.index.db` 跨实例 / U4 `madokaEnabled=false` / U5 seed 明文 / 核健康根修 / `input_ok` 抖动 / `parallel_pairing_full` 未演练 / 多栈 guardian 抢绑。
- **B7 磁盘残余 6 项**：r15 / r16 / f17_r4 ≈8GB 判据证据未动；dev70 / 77 stdout ≈6.4GB（被引用）；baselines `.json` 无配额；cold 归档 20GiB 仅告警；整房箱创建者未定位；正式取证未覆盖 `kernel_guardian` 侧。
- **B8 已裁暂缓 / 未起**：启动面 D7（f34 挂起守卫入复活链）/ D8（OS 自启）经人类裁决暂不纳入；R17 dedicated 8781 / 23342 未起。
- **B9（2026-11-27 新增）prokaryon 租约心跳修复 · 残余**：缺陷 = 活跃 turn 在检查点之间阻塞 >TTL 时租约仍过期（`lease_expired` 回收杀在飞 turn，f38-b 空窗根因）；根因 = 心跳 cadence 与续租 margin 不自洽（默认 TTL 30s 下 beat 全落在续租窗口外、到期点 renew 得 STALE → 首次即静默停跳）。修复 = `execution.py::lease_heartbeat_interval_s`（`interval=min(10, ttl/3, margin/2)`，默认 TTL ⇒ 2.5s）+ 连续失败 3 次才受控停跳 + `sess.lease_renew_failures`；默认 TTL / fencing / 过期判定均未改。证据 = `.trae/documents/20261127_模块i_租约心跳默认TTL修复.md`、`test_reports/f701a/lease_heartbeat_review_20261126T161950Z/`、独立复核 `test_reports/f701a/lease_heartbeat_indep_20261126T164535Z/round2/`（判 FIXED）。**残余**：① 未做进程级 live e2e（隔离核 + provider，曾 BLOCKED）；② renew-STALE 连续 3 次停跳后不 re-acquire 自愈；③ 持 `sess.lock` 的 >margin 长操作会饿死心跳；④ legacy runner 路径无心跳；⑤ f38-b note「跨模块待修：prokaryon `_maybe_renew_locked`/TTL」登记已过期，待该支线 owner 回执；⑥ GN-004 首次观察返回非实质结论（仅开场句，未作证据）。

## 下一步

- **C1 R18 后续**：child p95 尾因归因（跨进程分裂 / 低 avail 带）、B_bridge 残差收敛、Delta 队头量化。
- **C2 PKG-U 待人类批**：Rd 刺探轮唯一行动 = PKG-U 生产规模 G1 定向 trace；**consent expiry 2026-11-27**。
- **C3 F702 门已开（2026-11-25）** → 面-B 起 E1（公共契约面已落 1.1.0，待 16 项下游同步 S1–S16）→ A1/A2；面-C 等 B1 安全阀基线。
- **C4 锚点净化后续**：三波已闭合（current-note −75.5% / AGENTS 状态段 / 任务族折叠 14 族 53 件 sha 全对账）。**残余**：① 未折叠 6 族（f30 / f9 / f32 / f31 / f23 / s3a）待 owner 回执；② 22 条待裁项（R-01..R-22，含 F702 门 vs R18 已改产品码、双 HSG root、W1-β 口径、AH §四-11~§四-20 结构位置）；③ `ANCHORSHISTORY.md` 255,004 B 触发按域拆分评估（本轮不拆）。入口 = `.trae/documents/20261124_模块0_锚点净化.md`。

## 风险

- **D1 密钥**：R18 早前误打印 `opencode.json` 泄露 DeepSeek key，已脱敏 20 处、残留 0，**建议轮换该 key**（清单 `.trae/documents/20261124_模块0_R18密钥脱敏清单.json`）。**2026-11-26 f42 主线程再次误回显同一文件（`ConvertFrom-Json` 失败）⇒ D1 复发；强烈建议立即轮换该 key。**
- **D2 运行链 P0 设计缺陷未修**（prokaryon 无看护 / lease 无 TTL / 桥 `kernelChannel` 读缓存且半死不置 down / `counters()` 吞异常造假绿 / 多栈竞抢共享桥）→ **故障会复发**。**（2026-11-27 更新：其中「lease 硬 TTL / 活跃 turn 不续租」一项已修——心跳 cadence 与续租 margin 不自洽致默认 TTL 下零成功续租；修复已由独立复核判 FIXED，见 `.trae/documents/20261127_模块i_租约心跳默认TTL修复.md` 与 B9；本行其余项仍 open。）**
- **D3 写者冲突**：current-note 在 2026-11-24 盘点窗口内曾被并发改写一次（139,260 → 143,228 B）；Wave1 落笔前已重算 sha256 比对一致。
- **D4 七字段陈旧**（本轮已修）：原七字段停在 2026-11-07 且被标为「历史」（C-05）→ 已按 11-24 断面重写，旧文原文见 ANCHORSHISTORY §四-19。
- **D5 S5 阶段 E·W1 口径**：current-note 内无 ≤2026-11-24 的更新，唯一来源为 2026-11-04 口径（`.trae/specs/s5-finalization/spec.md:17`）→ **待人类裁定**。

## 现行约束（非进度、仍生效；原文 → ANCHORSHISTORY §四-17 / §四-19 / §四-20 与归档 `03`）

- **F702 规划基线**（**v2.2 / gen2 已固定**；四锚 + FOLLOWUP sha 6/6，`anchor_validate` rc=0 / block=0）：36 点 / 6 波次 / 9 个 [P] 组（含 P-EF-1）/ MIS=12 / 令牌 25 / 覆盖 29/29；人类 [V]：V1=A（`interrupt()` 接 TX4 14 字段）、V2=批准（G07 MINOR）、V3=完整开放 shell + `public/` OS 级只读（无审批门 / 无沙箱）、V4=B（`task` 默认异步 + 同步兼容开关）、V5=A（tool_intent 默认给工具）、V7–V11 已裁、V12 取消、V6 预注册；**执行门 = R15 收口 + F701-a 形式校验 → 2026-11-25 已 OPEN**。
- **N 口径**（2026-11-15 裁决）：**N 不设产品硬上限**；本阶段实验 / 验收基线最高 **160**，N 档 `10/20/50/100/160`（每档 21），**N=200 不做**。160 为阈值设计语义（防无界过度工程），非产品上限；`MAX_SUBTREE_NODES` 已降为可配置采集安全界（默认 256 + 时间预算 + 显式截断）。FPS 目标 60fps（`p95 frame_time ≤16.7ms`）/ 底线 30fps（`p99 ≤33.3ms`），不锁 60。
- **档位语义**（f26）：狂奔档 = 指挥档关闭人类干涉版（禁止 question / 对齐、未闭合不得终止 / 暂停）；治理权委托边界：资源自主处置不骚扰人类 / 契约变更视作预授权 / `public/` 保护全局生效 / 一级事故写档不上报 / GN-004·Homura·Geass 生效但关人类裁决；**指挥 / 疯狂档均强制显式调用 `G0-zero-mask-meta-discipline-ritual`**。

## 口径更正登记（2026-11-24 锚点净化）

> **frontmatter 去重（C-01）**：原 `status`（L10）与 `status_20261107`（L11）两键同文、均停在 2026-11-07，原文为「2026-11-07 现状对齐：S5 阶段 E · W1 进行中……**当前先做锚点净化，不跑测试**」——该「现状」已过期 17 天。现折叠为 `status_now` / `status_closed` / `status_open`；旧两键与其余 21 个历史 `status_*` 键原文逐字存 ANCHORSHISTORY §四-20 / §四-11~§四-20。
> **七字段（C-05）**：见「七字段」节首口径更正登记（旧块标题「2026-11-07 09:xx 历史状态」）。
> **共享栈运行态（C-02）**：`status_20261123_mdlt` 的「共享核 23336 / 桥 8770 当前未运行（仅 8779 / 23333 在听）」被磁盘实测反证（23336 / 8770 / 8779 / 23333 四端口均 LISTEN）；现行以 `test_reports/runtime_ports*.json` + 实测 owner 为准，原文存 ANCHORSHISTORY §四-14。
> **F702 门状态对齐（2026-11-25）**：按人类指令「检查。对齐现状，更新锚点」，由 F702 面-A 权威主线程回写 `status_open` / 七字段 6 / B2 / C3 / 现行约束 F702 行。**改动依据** = `test_reports/f702/gate/GATE_RECORD.md`（门 OPEN）+ `test_reports/f702/r15/CLOSURE_RECORD.md`（R15 program-level 签收）+ `.eureka/.anchors/specs/F702-kernel-potential-release/FIXED.json`（v2.2 gen2→gen3）。**旧文原文（保留可回溯）**：①`status_open` 原含「F702 执行门（R15 未收口）」；②七字段 6 原为「F702 两裁 + R15 收口」；③B2 原为「F702 未闭合：执行门 = F701-a 闭合 + R15 收口……R15 无任何闭合记录；V2/V5 待裁」；④C3 原为「F702 两裁 + R15 收口 → 未过不得发生产品改动」；⑤现行约束 F702 行原为「v1.4……V2/V5 待裁；执行门 = F701-a 闭合 + R15 收口」。
> **REMINDER-C-START 已按约删除（C 已启动，2026-11-26）**：人类 2026-11-26 确认「批准，授权 live 窗口；我去隔壁启动面-C」，按提醒块删除条件同步删除 `AGENTS.md` §六 与 `current-note.md` 两处提醒块；三锁证据保留于 `test_reports/f702/b/b1/SAFETY_VALVE_BASELINE.md` / `test_reports/f702/b/b3/VERDICT.md` / 面-C 写面 mtime 记录。

## f42-tui-surface 断面登记（2026-11-27 · 主线程 G2）

> **权威四锚** = `.eureka/.anchors/specs/f42-tui-surface/`（FIXED **v2.3 gen6**）；**Phase 1 证据** = `test_reports/f42/phase1/PHASE1_CLOSURE.md` + `EVIDENCE_INDEX.md`（71/71）；**语义复刻证据** = `test_reports/f42/semantics/**`（511 项）+ `test_reports/f42/mdlt/FINAL_REPORT.md`（七域 227 案）+ `defects.json`（23 RESOLVED）；**主线程台账** = `test_reports/f42/_ledger/MAIN_THREAD_LEDGER.md`。

- **已交付**：`modules/模块16_TUI终端面/`（Rust 单文件，release exe **2,414,080 B**，`cargo test` **215 passed**；sha256 `13BB9618…C3136A`）；`public/schema/surface/surface_protocol.schema.json` **1.0.0**（payload 保留名封禁 + 与 `protocol.rs` 的双源一致性锁）；cherry **8 文件**（深链订阅 / 起源令牌 / 一键拉起 / `ProtocolClient` 协议注册修复）；MDLT `f42_p11`–`f42_p19` 升 **1.0.0** + `runbook.md` TUI 手法节；**opencode TUI 语义清单 511 项** + **七域 MDLT 227 案**（harness 含 VT 网格/ConPTY 驱动）。
- **点级三值**：**已闭合** = P1.0 / P1.5 / P1.6 / P1.7 / P1.8 / P1.9；**未闭合** = P1.1 / P1.2 / P1.3 / P1.4；**单元整体 = 未闭合**。
- **追加批 2（opencode TUI 语义对标复刻，2026-11-27）**：七域 **227 案 = 218 PASS / 0 FAIL / 8 BLOCKED(Phase 2) / 1 UNDECIDABLE(platform)**；**P0 覆盖 81/98**；已修 **23 项 RESOLVED**（含 Ctrl-J 换行吞输入、多行粘贴丢行、重复帧、乱序缩水、中断后旧流、spinner 静态、Ctrl-B 首发无效、模态背景泄漏、确认框默认 Yes 等）；**挡人类试用仅 3 项** = SS-013 历史水合 / SS-053·055 真实 permission·question（均 Phase 2）。三值 = **未闭合**（CP5 待人类试用）。
- **残余**：**R1** thinking 帧未观测（模型未发，非缺陷）；**R2** manual 态追新未直接观测（UNDECIDABLE）；**R3** 真机粘贴 UNDECIDABLE（ConPTY 无法注入 CSI paste，代码已修 + 单测绿）+ IME 组合态 BLOCKED(platform)；**R4** root 真实裁决 BLOCKED（prokaryon 无 permission 生产者、桥 reply 较验前拒）；**R5** TX4 14 字段真帧 / SSE 断线续读未单独取证。
- **判定口径（2026-11-26 人类裁决）**：SurfaceMode = **起源判定**——终端直起 / GUI 人点 = `root`（TUI 内 question 框可裁）；命令信号 / TUI 内命令 / 管道 / SSH = `spawned`（无裁决，只上行）；agent 完全模拟人类启动不在防护范围。
- **Phase 2**：入口门 **BLOCKED**（T1 面-C 工具注册 / T2 1-01b launcher / T3 3-09 无头 init 均未满足；[V2] 未发生；C1/C2/C3 未记录；且 P1.4 未闭合）。
- **回退**：V=0（无 commit）⇒ 删 `modules/模块16_TUI终端面/` + 撤销 `public/schema/surface/`（并回滚根 CHANGELOG 条目）+ cherry 逐文件快照恢复。
- **装置**：`dev-11`（offset 11；桥 8770 / 核 23336 / vite 5184 / cdp 9344 / api 23344）**仍在运行**，停止命令见 `test_reports/f42/phase1/_LIVE/DEVICE_STATE.md §四`。

## 活跃支线路由（一跳可达族入口）

> **2026-11-24 口径更正登记**：表内 **f34 / f41** 两行状态为 2026-10-19 / 11-03 时点快照（原文保真、未改写）；**现行**——f34 = program-level 已闭合（人类 2026-11-24 指令，见基线 A1）；f41 = 已闭合（人类签收；治理锚点 `F41-MDLT-STATE-20261123-03`）。其余行仍为各自时点状态。

| 支线 | 状态 | 族入口（唯一进度源） |
|------|------|---------------------|
| **f42-tui-surface**（TUI 终端表面 · 模块16） | **TUI 语义复刻六波完成（2026-11-27，单元未闭合）**——Phase 1：P1.0/P1.5–P1.9 闭合、P1.1–P1.4 残余 R1–R5；追加批 2：七域 227 案 / 218 PASS / **0 FAIL** / 8 BLOCKED(Phase2) / 1 UNDECIDABLE，P0 81/98，挡用残余 3（Phase 2）；`cargo test` 215；**待人类试用**；Phase 2 门 BLOCKED；契约 `surface_protocol` 1.0.0 已落 public | [FINAL_REPORT.md](file:///d:/eureka_agent/test_reports/f42/mdlt/FINAL_REPORT.md) / [PHASE1_CLOSURE.md](file:///d:/eureka_agent/test_reports/f42/phase1/PHASE1_CLOSURE.md) / [FIXED 四锚](file:///d:/eureka_agent/.eureka/.anchors/specs/f42-tui-surface/spec.md) |
| **f13-infra-sweep**（T17 增强执行体 · 基建全谱扫测） | **已闭合**（2026-09-30）——B0~B7.5 全闭合 + T9 收尾扩展批（E1~E30）+ T9-N 全批收口 + **T10′（E31~E37）七项全闭合** + **T8⑤ H2 人类终审签收**（2026-09-30「认可并批准」）+ ⑥ 上游承接回写 + ⑦ 支线闭合登记；**GN-004 终审 = 警示放行无 `[SOFT_BLOCK]`（`ledger/48`）**；**呈人类项 7 条**（O-47-11 复核 / E31 残留 / E33 桥增强建议 / E34 多开寻址边界 / E35 实例接线 / 旧 `.log.N` 处置 / O-48-3·6）待终验。旧 append-log → `archive/anchors/note/20`。 | [note/00_支线总纲与进度.md](file:///d:/eureka_agent/.trae/documents/f13-infra-sweep/note/00_支线总纲与进度.md) |
| **f14-session-abstraction**（会话层抽象与子会话呈现统一） | **已闭合**（2026-10-04 人类批准闭合）——F14 主体（E38~E58）+ F14d 追加批（E59~E62 + E51 重定位）全闭合；**E51 整体 = 已闭合**（V-1 四项判据落定）；**E51-b（OB-36/OB-51）= 当前不可判定**（人类裁决挂起、不影响闭合）；**I9-#4 真实打包 = 当前不可判定**（结构性）；F15（调度器/集群编排/可视化治理面板）= 预定·未启动。旧 append-log → `archive/anchors/note/20`。 | [note/00_支线总纲与进度.md](file:///d:/eureka_agent/.trae/documents/f14-session-abstraction/note/00_支线总纲与进度.md) |
| **f23-ac-paradigm-migration**（AC 范式全谱融汇迁移 · S5 阶段 E · W0 基座） | **已闭合**（2026-10-17 人类批准「批准F23正式闭合」）——B0~B1-R + E/E4/E5/E5b/E5c 全链；GN-004 全链警示放行或通过；产出 `.eureka/` 全形态（rules 9 / skills 落位 16 件〔E5c 后 13 活性 + 归档 3；E6 +3 → 现 16 活性〕/ 三族 / `.anchors/`）；闭合登记 = `ledger/closure_20261017.md`。**→ 2026-10-18 重开：E6 更正批（S0/S1 三件就地转化 + f25 定向修订；二级对齐事故更正）→ E6b 复核微调批**（人类复核四点：S0 结构对齐检查 / S1-gen 维度决策分层 / S1-merge 分层+TSL 协同态合流 / M4 描述补「TSL＝协同纪律缩写」；双通道全绿 + GN-004 警示放行〔F1/O3 修正已落〕；见 `ledger/E6_s0s1_conversion.md §十`）**——E6/E6b = 2026-10-18 人类批准「批准批核」，双批闭合**。** | [f23 spec](file:///d:/eureka_agent/.trae/specs/f23-ac-paradigm-migration/spec.md) |
| **f32-guidance-reconciliation**（规则载体一致性与误导治理 · 一级事故整改） | **已闭合（2026-10-18 人类批准「批准F32闭合」）**——事故档 + 四锚 + 补丁 + lint/sync/probe 落盘；T1 四轮 + T3 第四次 = 警示放行；V-f32-1/2 授权；P0 传染源清除批 + 二次更正批 + 元污染清污批已落；闭合批 = `ledger/closure.md §六`。 | [f32 spec](file:///d:/eureka_agent/.trae/specs/f32-guidance-reconciliation/spec.md) |
| **f24-dual-channel-suite**（全局双通道测试套装 + 语义映射表 · S5 W1） | **包圆攻坚 + P4/P5 修复批（2026-10-19）**——人类裁「要求包圆」→ 攻坚批：假阳性实证（黑盒 9F / GN-004 7F 族）、**b 类 8 项全授权落地（W1~W8 全绿）**、P1（测试侧；产品源已 fail-close）、P3 同步 E3、P2 草案在案（s0601 待上交）、CG-C1 5/5 + CG-C2 部分 + **CG-C3 SI 双 PASS（L5-c 转绿）**、CG-C4 待资源窗；**新发现 P4（治理红线·GN-004 write sandbox/public 双侧 allow）/ P5（Homura 闸门倒挂）** → 人类裁「按 A 修复」+ GN-004 审=警示放行（必改 F3/F8）→ **修复批：P4 代码阶段完成（A3 deny + module3 333 + module5 115）；P4 内核 config 阶段卡死（case C）未完成；P5 未开始**。known_diffs 24 条。 **→ 2026-10-19 P4 修复落地：阶段1（a3_declaration GN-004 组补 write sandbox/public deny 后置；module3 333P/module5 115P）+ 阶段2（内核 config canonical 整键重建 + 幂等 True；静/动复核 PASS）+ 核 4096 受控重启 live `/config` 键序已核（pid→21676）；残余 P5 待 GN-004+人类、CG-C4 待资源窗。**→ W1 条件闭合（2026-10-21）**：T3 六审警示放行 + SB-A′；CP-f24-0/1/final 已闭合；V-f24-1/2/4 批准；R-04 写入 AGENTS v39；f28-G3 = `IDEM-CAP-01`；**F24-β 预留**（S5 全部支线闭合后、分发前再冻结）；残余 B-07b / G2 UI / P5 R3/R5/R9。 | [f24 spec](file:///d:/eureka_agent/.trae/specs/f24-dual-channel-suite/spec.md) |
| **f24-beta-final-freeze**（F24-β · 分发前最终基线复跑/再冻结） | **预留（未启动）**——S5 全部支线闭合后、分发前执行；最终复跑通道 A/B、刷新 R-00b、对照当前冻结基线，零劣化后再次冻结；闭合 = 人类 [V] + GN-004 T3 + 冻结快照。**未执行前不得宣称分发基线最终冻结**。 | [F24-β spec](file:///d:/eureka_agent/.trae/specs/f24-beta-final-freeze/spec.md) |
| **f26-mode-switch-system**（模式与启闭体系 · S5 W1） | **F3-A 机器面 + 加固 + 受控 contract live + 8770 token gate 已闭合**（GN-004 final2 = 警示放行，无 SOFT_BLOCK）；**未闭合**：human Cherry UI live / b7 `persistentInconsistencies=13` / 生产 8770 正向令牌路径 UNDECIDABLE；8770 最终 pid **24132**（无 guardian，需恢复看护）。 | [f26 spec](file:///d:/eureka_agent/.trae/specs/f26-mode-switch-system/spec.md) |
| **f27-agent-cluster-tree**（agent 集群树 · S5 W1） | **已移交 W1-β（2026-10-19 人类裁决：f27 挂起 + 隔壁线程；F34+F27 并列运行）**——原线程退出；contract 裁决 / IS2 / F34 联动（D1~D3）均由 W1-β 承接；移交锚点 = `20261019_模块0_F34F27_集群树仲裁联动协同.md`。原状态（2026-10-17）：——B0 契约冻结（C1/C2/C3）完成 + B1/IS1 两叶完成（WP-A 纯函数层 29 绿 / WP-D 终止+留言 main 22+browser 9+preload 6 绿；回归 657 绿）；**IPC 落位已裁 = b 正式契约化（s0601 链上：草案 `subagent_cluster_actions` 1.0.0 + 适配包 GN-004 警示放行 `ses_eb64cbec0ffek6NYoI5O5I1o66` → contract 已受理〔`awaiting_human`，`f27-cluster-ipc-v1.0.0-20261017`〕）；IS2 待落定**。 | [f27 spec](file:///d:/eureka_agent/.trae/specs/f27-agent-cluster-tree/spec.md) |
| **f30-brand-presentation**（品牌与表现层统一 · S5 W1） | **收尾推进（2026-10-19）**——配色定稿 **03 Ember 暖橙** + D5a-r2 整体批准 + 动效通过（GN-004 审=警示放行）→ D5b 全实施（α→δ：Madoka 开关 + 清理面 + AgentRow；通道 A 26/26 + 通道 B J1~J6 red-green-ok）+ B2 定稿（Ember 全套 + 转曲）+ **字体换 Inter（OFL）重转曲** + **B3 置换 18/18** + B4 更新铲除（UPDATES_DISABLED + publish 移除）+ i18n D8~D10（scan 436→244；sidebar_title=Eureka）+ **残余清除批**（品牌面/死键 13/i18n:check 修复/resources/配置三件）；未决项已登记（保守保留项/法律文本/功能标识迁移/托盘观感一瞥）。**→ H1 终裁：已闭合（2026-10-21）**；品牌资产归档 `modules/模块11_品牌资产/`（28 文件 / MANIFEST 0 不符）；U15 推荐包（⑥保留/⑦自用声明/⑧兼容别名/⑨另批/⑩排序修复 i18n:check 0/⑪转 f26 W2）。 | [f30 spec](file:///d:/eureka_agent/.trae/specs/f30-brand-presentation/spec.md) |
| **f31-architecture-audit**（架构审计与清理 · S5 W1） | **执行与收口推进（2026-10-19）**——B1/C-01/C-02 全完成（CP-f31-1 闭合；G-f31-2 全裁含 Q3/Q9/C02-054 重裁）；**T6-A 执行**（cherry-studio/ 仅 .git；v1.9 完好）+ **D2 引导切除**（Router 引导门已切；RED/GREEN + 核侧命中；GN-004 检查点审=警示放行）+ **P1-A1/B1 两叶完成**（product_*.md 43789B/44278B；台账已回填）；**原 L1 两次卡死（case A/B）→ 已弃用（R4）**；新会话接续批：D3-A 半成品（seed_instance.py + assert_provider_ready.py 在案）、会话异常终止待续（验证 battery / 手册候选 / C-03 / GN-004 T2/T3）。**→ W1 审计闭合（2026-10-21 人类终裁）**：M4 确认；P1-C1 **216 = 可切 67 / 需适配 7 / 保留 142 / 不可判定 0**（3 探针已执行）；D3-A 最小修复追认、C-f31-6 条件解除；F4 共享核 `POST /config/reload` 200 已验证（no restart）；残余 = 执行期清理 / D3 agent 行·UI 门 / P1 67 项执行 / F4 正式替换（可选）。 | [f31 spec](file:///d:/eureka_agent/.trae/specs/f31-architecture-audit/spec.md) |
| **f33-cherry-skill-harvest**（上游技能清收转化 · 追加支线） | **收口（2026-10-19）**——B1 转化 3 件（demand-first-review / code-review / react-best-practices → `.opencode/skills/`）；B2~B4 删除（95+102 件 + scripts/CI/引用面；对账 0 残留；协同通告在案）；**GN-004=警示放行**（`ses_ead3c3145ffefwoB59Jdf4zp0Y`）；**H1 已批准闭合（2026-10-21）**；G6 产品面孤儿（24 件）/D1/D2/D7 收口后残余登记；v2 副本随 T6-A 删除（可逆）。 | [f33 spec](file:///d:/eureka_agent/.trae/specs/f33-cherry-skill-harvest/spec.md) |
| **f34-subagent-hang-guard**（subagent 无响应仲裁 · 追加支线，人类 10-18 立项） | **已立项（2026-10-19）**——机制：会话窗口（默认 15min）无活动 → 强制终止 + 上级「疑似卡死」上报（判「无活动」非总时长；特批参数可放宽；全类型全覆盖）；case 0/1/C 三形态已登记；**2026-10-19：已补「嵌套委派级联分析」至 note ⑦⑧⑨ + spec §七**（缺陷定位已清晰 = 引擎层 task/bash 挂起或 error 后父会话不恢复，case C 单 task 亦卡 → 非并行/bash 专属；子/孙/多重嵌套级联同源，仲裁须覆盖**每层会话** + **逐层解链** R-a~R-e）；待 B0 设计 → GN-004+人类批 → 实现 → 双通道（含多级嵌套用例）。**2026-10-19 规划批准（人类「F34 涵盖本工程+eureka，支线下分两条独立支线」；「W1∥ 并行启动 F34 B0 设计」）→ B0 机制设计 v2 已产（`ledger/B0_design.md`，F34-E/F34-D 双支线，含树级活动豁免/只 abort+确认/活动白名单/决策点①~⑭）；**GN-004 一审+二审均「阻断」**（引擎级约束：abort 必然级联取消后代 task job / 「疑似卡死」无信号承载+被阻塞父收不到 / 信号源词表错配）→ **人类 2026-10-19 裁决：F34 = 定向改核**（奠基期核心命题；以「委派 subagent 深度嵌套集群运行」为前提；该动核/桥/渲染层即动；**联动 f27 集群树可视化**；父等待=不算/树级豁免）→ **v6 定稿**（单一权威 + 人类决策并入 + 五审处置；4 件取证 `ledger/v3/**`）；**GN-004 一~六审均「阻断」**（六审根因 = **锚点集未同步**：spec/tasks/tests/f27_iface 仍旧口径）→ **v7 = 全锚点集整合 + 安全修正（D2/D4/D6/D7/D8/D9）+ 新裁（SB-A 以 B0 为准 / N6 retry 算无活动 / N7 特批允许自填+留痕）→ 七~十二审逐轮修正 → 十三审 = 警示放行（无硬阻断/无 SOFT_BLOCK，明确「可进入人类批准 C-f34-1」）**；四锚齐 + 人类决策①~⑰（含 N6/N7/起搏 42 次/两档续跑）全并入。**当前 = 待人类批准（C-f34-1）→ 即可启 W2 拓扑推进；F27 IS2 不受阻可并行。** **〔2026-10-22 更新：B2 已实现并部署（核 `0.0.0-dev-202610211805`）；真机 T1/T8 通过；T2/T3 旧口径通过、V10.3 未通过（父 fallback 违规，待 R2-4；T2 双叶静默终止/活跃存活、T3 depth2 多级解链，见 `test_reports/f34/f34e/b6_live/REPORT.md` §8/§9 + 本支线 `tasks.md` §十一 / `checklist.md` §六）；**root auto-repacing 真实仍 = 当前不可判定**；C-f34-3 双通道全绿未达成，**f34 未闭合**〕** | [f34 spec](file:///d:/eureka_agent/.trae/specs/f34-subagent-hang-guard/spec.md) |
| **f35-ux-soundscape**（关键行为音效系统 · 追加支线，人类 10-18 立项） | **V4 已批准全冻结 + 代码级接线完成（2026-11-09）**——V1~V4 四版保留；catalog 22 音全指 V4；question_asked 接通；settings v2+212；root_pacing 三段代码路径已验证。12:45 整机意外关机（Kernel-Power 41）/12:52 重启；**当前共享栈由他方恢复（核 4096=20004 + guardian 8988、桥 8770=3084，新路由在线）**；**F34-E guard 仍未运行 → root_pacing 生产者缺位**；5173/23333 FREE；W9 人类全量批准；typecheck:web BLOCKED(resource)；F35 未全局闭合。 | [f35 spec](file:///d:/eureka_agent/.trae/specs/f35-ux-soundscape/spec.md) |
| **S4.5 支线（F16~F22 · 含主控伞）** | **已闭合 · 冷藏收纳（2026-10-13）**——支线三件套+note 31 档移入冻结区 `archive/anchors/branches/**`（原文保真，旧路径留指针桩）；子 task 台账 → [converge-s45-unified/spec.md §九](file:///d:/eureka_agent/.trae/specs/converge-s45-unified/spec.md)；残余 → 本文件七字段④；路由 → ANCHORSHISTORY §三。 | [S4.5 主干 spec](file:///d:/eureka_agent/.trae/specs/converge-s45-unified/spec.md) |
| **f37-homura-s-gun**（Homura-s-gun System · 锚点契约与信号系统 · 活跃主线） | **W1 已闭合 + W2 已闭合（2026-10-30，均 CAUTION-PASS 级；P0=0、P1=0）；W3 已闭合（CAUTION-PASS；P0=0、P1=0）；W4 已闭合（CAUTION-PASS）；W5 机器闭环 + T3 接受（警示放行）；W6/H-13 P0 产品 dev 验证通过（archive 86；待人类观感）；**S5 模块0 四边界接线 = 已接线（机器面，2026-11-04；cherry 未写）**；F37 未最终闭合**——W1：H-00 模块13 拓扑登记（15）、H-01 schema（`asserted_at`/14 字段/L-07/L-04/L-08 豁免）、H-04 scope（14/37）、H-05 legacy 86（62/12/12=86）；W2：P2-1~P2-3 清障 + H-02 `anchor_validate`（L-01~L-08/批量/必终止/legacy 0 violations）+ H-06 提取 L0–L3（L2/L3 永不 SUPPORTED）；**Homura/Geass/GN-004 保留完整工具能力**；H1 四项已裁；W3 建议先并入 P2 小修 | [f37-homura-s-gun spec](file:///d:/eureka_agent/.trae/specs/f37-homura-s-gun/spec.md) |
| **f37-b7-reconcile-overhaul**（B7 对账重构 · 前身/冻结） | **已冻结为 predecessor（2026-10-30）**——W1–W6/W7-02/W7-03 为历史基线；B7 未闭合；其 5 项稳定门不足以证明“锚点说对了”；不再新增 W1–W7 工作；R9 L2-LIVE 继续暂停 | [f37-b7 spec](file:///d:/eureka_agent/.trae/specs/f37-b7-reconcile-overhaul/spec.md) |
| **f37-anchor-discovery**（Homura's Gun 锚点发现落地 · S5 新增支线） | **落地包 [V] 已接受（2026-11-16，带残差）；LAND-GN004 R2 CAUTION-PASS；LAND-G2 done；current-note 已同步；不宣称全包闭合**——WP-04 当前 `15EA17B3` PASS / WP-06 生产接线 / WP-08 P0 20/0/1 / WP-09 pack on；残差见 spec §13 / checklist §11。 | [f37-anchor-discovery spec](file:///d:/eureka_agent/.trae/specs/f37-anchor-discovery/spec.md) |
| **f38-cui-panguan-system**（崔判官系统 · S5 W1 独立支线） | **已立项（2026-11-03）**——规划产物齐备（四件套 + 四锚 00/01/02/03 + 05 双轨 + 06 工程规格 + 04 测试/红队 + scenarios 70 案 + 07 自检 + 08/09 GN-004）；**GN-004 T1/R2/R3 均 HARD=0（CAUTION-PASS，无硬阻断）**；**未闭合；V1（spec 冻结）待人类裁决**；Track A/B 未实现、550k 未授权。 | [f38 spec](file:///d:/eureka_agent/.trae/specs/f38-cui-panguan-system/spec.md) |
| **f38-b-cui-strategy-search**（稀疏策略搜索与产品化 · f38 子支线） | **阶段 1–3 已闭合（阶段 3 = G3 限定闭合，2026-11-27）；阶段 4–7 未开始；迭代轮次 0**。① 阶段1 E1 四件 + H1 批准推荐包 H；② 阶段2 J 冻结（body sha `4d78a70f…de571`）；③ 阶段3 实验台 + 真实 trace + 首轮消融 + G3：SPLIT_V9 可复现 100%；① 弱认证 n=47（p=.5830/TVD=.0563/95% 上界 .1840）；② 排序 PASS；③ S2k3 PASS（v6.12 同画布 \|Δ\|=0）、S3 `n_limited 28/30`（\|Δ\|=.0449 带内）；④ 6/6；validity CB-4 PASS；dense `NOT_APPLICABLE`；fake 自阶段 4 起仅筛查。**产品级硬结论：稀疏不免费（90% 稠密覆盖需 ~64% 密度、95% ~85%、21% 密度仅 67%）**。**本阶段真实产品修复 4 项**：silent_corruption fail-open（CAS blob 内容哈希）、producer 多窗核算 3 缺陷、模块0 producer arm 接线；**共享面修复 1 项**：模块3 上报账本重复 seq6 隔离。prokaryon 租约见 B9（env 接线已由 r17 W10 闭合；本支线仅用 `EUREKA_LEASE_TTL_MS` 规避）。claim `model-conditional`；**未闭合**：阶段 4–7、S1 `BLOCKED(producer T7)`、S4 条件外。 | [f38-b spec](file:///d:/eureka_agent/.trae/specs/f38-b-cui-strategy-search/spec.md) |
| **f41-mdlt-acceleration**（MDLT 体系升级 · 开发侧支线） | **执行态：10/12 WP 闭合、任务未闭合**——语义层/作业卡/预制件/结构闸门已落地；WP-2.4 `BLOCKED`(资源门)、FC11 不可判定；GN-004 #2 6 HARD（3 已整改，2 待人：V 留痕 / 密钥轮换）。 | [f41 spec](file:///d:/eureka_agent/.trae/specs/f41-mdlt-acceleration/spec.md) |

> f13 承接原 T17 四场坐签（机判部分）+ T16 残余归零 + f8 遗留复验；spec 三件套 = [.trae/specs/f13-infra-sweep/](file:///d:/eureka_agent/.trae/specs/f13-infra-sweep/spec.md)。人类裁决（2026-09-23）：除 spec 计划内关键裁决（H1~H6）外一路冲到 T8，不额外请示。**T17 人类终验 = f13 的 H2 [V]**。

## 下一断面接续：额外必读文件（除基本锚点外）

> 基本锚点见 [AGENTS.md](file:///d:/eureka_agent/AGENTS.md) §4.3。

**P0（最小闭集）**：⓪ **★ [renderer OOM 排查与插桩](file:///d:/eureka_agent/.trae/documents/20260913_模块0_渲染进程OOM排查与插桩.md)（已于 2026-09-14 01:40 闭合——保留为回退/归因依据；含现象/排除清单/E1-E2 实测/消融/插桩清单）**；① **[F7 支线融合定稿 v3](file:///d:/eureka_agent/.trae/documents/20260906_模块0_F7支线融合定稿v3_watcher极致优化.md)**（F7 设计真相源）；② [F7 故障分析](file:///d:/eureka_agent/.trae/documents/20260906_模块0_IDE面板watcher卡死主进程级联死亡.md)（输入契约，冻结）；③ [S4.5 spec 三件套](file:///d:/eureka_agent/.trae/specs/converge-s45-unified/spec.md)（§四 A 活测指引 + §七 审查记录）；④ [STARTUP.md](file:///d:/eureka_agent/STARTUP.md)（重启 dev/桥接唯一最短路径）；⑤ [IDE 集成设计书 v2](file:///d:/eureka_agent/.trae/documents/20260902_模块0_IDE集成设计书_v2.md)（T13-T15 冻结基线，F7 越界清单对照对象）。

**P1+（机器活测 / 对账专用——动手前必读）**：**★ [10_机器活测与对账手册.md](file:///d:/eureka_agent/.trae/documents/工艺锚点族/10_机器活测与对账手册.md)**（**族实例**（本类独立收纳点 = `.trae/documents/工艺锚点族/`）——〔口径更正登记（F12 T6.1/T6.2，2026-09-22）〕原表述「**永久锚点** · 2026-09-22 冻结」；原根级件 2026-09-22 冻结后由 F12 迁入族收纳点，**根级件本体已按人类 `V4` 批准于 T6.2 删除**；本册即该类**唯一权威与唯一扩写落点**）——含通道与环境事实 / 既有探针资产清单（复用勿重写）/ UI 级机械化手法 / **已知陷阱** / 三方证据通道取法 / 首战案例 + **§B-增补（T9 二次判断迁移 4 条实现内通用手法与陷阱）**；`AGENTS.md` §4.13·§4.14 为其**规则性摘要 + 指针**（新增手法一律追加至该手册）；**总纲指针**：★ [00_核心理论_锚点分析与分类理论.md](file:///d:/eureka_agent/.trae/documents/理论存档_锚点体系/00_核心理论_锚点分析与分类理论.md)（**锚点分析与分类理论总纲** · 研究笔记姿态 · 关键理论存档点）。

**P1+ 补（F12 锚点体系建立 · 2026-09-22）**：★ [rules-8.md](file:///d:/eureka_agent/.trae/rules/rules-8.md)（**实现工艺锚点类规则** · AC 范式下一代规则能力初版 · 含过渡期声明）+ [00_核心理论_锚点分析与分类理论.md](file:///d:/eureka_agent/.trae/documents/理论存档_锚点体系/00_核心理论_锚点分析与分类理论.md)（**锚点分析与分类理论总纲** · 研究笔记姿态 · 关键理论存档点）。

**P1（按需）**：F7 支线支撑档（[立项档](file:///d:/eureka_agent/.trae/documents/20260906_模块0_F7支线立项_watcher第一性原理优化.md) + [增强A](file:///d:/eureka_agent/.trae/documents/20260906_模块0_F7支线增强A_基线与性能框架.md)/[B](file:///d:/eureka_agent/.trae/documents/20260906_模块0_F7支线增强B_承诺契约与鲁棒性.md)/[C](file:///d:/eureka_agent/.trae/documents/20260906_模块0_F7支线增强C_模块化与解耦.md)，四方案 α/β/γ/δ 文档）；T15/T14.5 变更文档（20260903 系列）；`archive/anchors/note/` 历史档案（回溯用）。

## 工程根与资产边界（Task 1 冻结，不重新裁决）

- 工程根：`d:\eureka_agent`；自建资产落点：根级 `public/`、`.trae/specs/`、`modules/`、`.trae/documents/`、根级 `AGENTS.md`/`README.md`/`current-note.md`、根级 `ANCHORSHISTORY.md`（2026-10-13 人类授权——留痕与路由中枢）
- 参考资产：`opencode/`（基线零改动 + S1 定向修复：edit/write 错误映射透传 `CorrectedError.feedback`，2026-08-08 人类裁决）、`cherry-studio-v1.9/`（S1 定向改造 + claudecode 彻底铲除 + S2 经 U0 桥接收敛）、`vscode/`
- 施工依据：`工程预思考/`（第一轮 + 第二轮）

## 历史归档指针（原位保留，一行一跳）

> **2026-11-04 旧七字段 / 历史状态块索引 / 状态传递口径** → 已抽离至 [note/30](file:///d:/eureka_agent/.trae/documents/archive/anchors/note/30_current-note_20261104_旧七字段与状态块索引.md)（原文保真；现行状态只以上方 2026-11-07 块为准）。

> **2026-09-24 人类指令增强（两批，已落锚点）**：① **两条机测纪律**——`I7 器械自检（观测动作发生性断言）` + `I8 红先证全案强制`，落 f13 spec §四 / §6.2 每案必备七要素 / checklist §六 + 根级 `AGENTS.md` **§4.13（v21）**；② **新增 `T7.5/B7.5`「设计性决策逐个裁决批」（spec §七 + §11.4 **H7** + tasks T7.5 + note/00 §六 决策点台账）**——把「已查出但属设计决策」的项（D-3b/F6-γ、D-B6-D、D-B6-G、D-B4-A、D-4、D-B5-2、OB-9、OB-16、f8①④、D-B6-C bash 开始帧、craft C-1·C-2）**从 H2 批量呈报中剥离**，**B7 收口后逐个呈递、逐个裁决（人话五段，不打包），决策完再进 T8**。**原「呈报清单 + craft H4 全部并入 T8/H2 批量呈报」的安排已由 H7 取代。** 留痕 = `.trae/documents/20260924_模块0_f13纪律增强与设计决策批.md`；改前快照 = `.trae/documents/archive/assets/{entry,spec}/20260924_f13纪律增强_改前快照/`。

## 历史留痕与路由（2026-10-13 迁移至 ANCHORSHISTORY）

> 归档路由表（note 00~25 / spec 01~15 / 技能治理证据路由 / 快照索引）原文 + 本批新增 spec 收敛归档 08~15 登记 → [ANCHORSHISTORY.md](file:///d:/eureka_agent/ANCHORSHISTORY.md) §三。

## 七字段（历史 · 2026-10-13 口径，原文已归档）

> 旧七字段（2026-10-13 S4.5 收口口径 + 2026-10-23/28/29 增量）原文已逐字保真迁入 [note/27](file:///d:/eureka_agent/.trae/documents/archive/anchors/note/27_current-note_20261104_旧七字段.md)。**现行七字段 = 本文件首屏 §七字段**；本段仅作历史回溯，不得据以接续。

## GN-004 审查记录（索引）

> 历史审查记录全文（S1~S3b + 锚点对齐 ×2）→ 归档 06；S4.5 / F7 / 净化批审查索引与原文 → [ANCHORSHISTORY.md](file:///d:/eureka_agent/ANCHORSHISTORY.md) §四-2；S4.5 权威落点 = [spec §七](file:///d:/eureka_agent/.trae/specs/converge-s45-unified/spec.md)（本批收口 T3 = 合并交付前审查：**警示放行（无 `[SOFT_BLOCK]`）**，task_id = `ses_eca74f9b0ffeZQyp6AwtbQIWsS`——见收口登记档 §8）。

## 历史断面带（已归档）

> 2026-09-03 ~ 09-06 共 7 个断面带原文 → [archive/anchors/note/08_历史断面带_20260903-0906.md](file:///d:/eureka_agent/.trae/documents/archive/anchors/note/08_历史断面带_20260903-0906.md)（原文保真）；路由 → ANCHORSHISTORY §三。**不得据历史断面带接续**——现行状态一律以本文件七字段为准。

## 闭合登记索引（F20 / F21 / F22 / S4.5）

> 全文（F20 支线闭合登记 + F20RT 运行态修复批追加 + G1 边界总账 + F21 R17 lane B1 登记 + F21 支线闭合登记 + S4.5 闭合登记 2026-10-13）→ [ANCHORSHISTORY.md](file:///d:/eureka_agent/ANCHORSHISTORY.md) §四-3（2026-10-13 迁移，原文保真）。

> **2026-10-25 ~ 2026-11-05 append-only 历史** → 已抽离至 [note/31](file:///d:/eureka_agent/.trae/documents/archive/anchors/note/31_current-note_20261105_append-only历史.md)（原文保真；接续不读）。
