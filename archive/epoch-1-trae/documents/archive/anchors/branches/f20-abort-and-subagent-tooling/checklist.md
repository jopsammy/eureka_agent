# Checklist —— F20 停止语义与子代理工具面

> 逐条判据。渲染类 / 人类可见类判据须经 **F16** 复核；F16 未就绪一律「当前不可判定」，`[ ]` 不得勾选。
> 内核 `opencode/**` 零改动、`public/**` 零擅动。

## 〇、R1 首轮可执行起点（先做）

- [ ] 受控复现场景拉起（多 subagent 并发：≥2 个 `eureka` task 子会话 + ≥1 个无委派块子会话）
- [ ] 停止链路**分段表**产出（六环节：S1 渲染 → S2 IPC → S3 服务 → S4 协调器 → S5 桥 → S6 核）
- [ ] 每段真值判 `accepted` / `unknown` / `失败`（三值之一，非「跑通」）
- [ ] S6 核端 idle 真值**独立采集**（不采信 HTTP 200）
- [ ] 五注入点红先证清单：FI-1 id 错配 / FI-2 不可达可重试 / FI-3 无委派块级联 / FI-4 background / FI-5 树级
- [ ] 主进程 logger 落盘「被级联 child id 集合」

## 一、E1 停止级联（主 abort → 子会话）

- [ ] 主 abort 级联**全部**子会话（含**无委派块者**）
- [ ] 主会话 idle 时仍级联其子会话
- [ ] 级联面来源 = **会话树全集**（父 `parentID` 链 / 子会话注册表），非「委派块枚举 ∩ running」（`AgentSessionInputbar.tsx:395-397`）
- [ ] actor 语义保持**严格祖先**（`guardChildAction` fail-loud；`EurekaAgentService.ts:3109`）
- [ ] 不落入「`getStatus` 未注册 key 返回默认 `idle`」陷阱（历史 F-A）
- [ ] 红先证 FI-3 / FI-5 先红后绿
- [ ] P1 核端可独立验证通过

## 二、E2 子会话 abort 确认收敛（六环节）

- [ ] 六环节分段表复核完成（承接 R1）
- [ ] **id 错配**：`resolveGovernanceChildId`（`EurekaAgentService.ts:3080-3100`）解析失败**不再原样透传**（失败关闭；现 `:3098-3099`）
- [ ] **`ok` 判定**：覆盖 `human_aborted`（`sessionStreamIpc.ts:77`）
- [ ] **核无树级递归**：`handlers/session.ts:232-235` / `run-state.ts:77-86` 有明确口径（宿主补偿或显式登记，**内核零改动**）
- [ ] **background 通道**：`task.ts:337-338` 与前台收敛到同一确认语义
- [ ] 子 abort **真达内核**并核端 idle（无静默假停；HTTP 200 不算证据）
- [ ] 「核端 idle（真停）」与「事务 human_aborted（结算）」**两层分别验证**（防 F-B 假闭合）
- [ ] 双层轮询（桥 `u0_http_bridge.py:1337-1340` × 协调器 `ChildSessionCoordinator.ts:196`）时序不误判
- [ ] unknown 毒化不复发（`ChildSessionCoordinator.ts:186-190` 允许重试；复核 isTerminal 短路）
- [ ] 红先证 FI-1 / FI-2 / FI-4 / FI-5 先红后绿
- [ ] 历史档回链 `20260829_…实证.md` F-A / F-D

## 三、E3 治理族能力矩阵全平齐（2026-10-05 人类裁决）

> 原「subagent `task` 工具暴露策略」已深化为全平齐矩阵（终版 = `evidence/e3_matrix_decision.md`；理论核查 = `e3_theory_check.md`）；静态部分已完成（`e3_static_recon.md`）。

- [x] 静态对账完成（工具面摘除机制 + 宿主/role 现状；产物 `evidence/e3_static_recon.md` + `_snippets.md`）
- [x] `subagent_depth` 实测核对 = `999`（**更正**：非 `1000000`；漂移登记 spec §二 #10）
- [x] **`[V]` 人类裁决闭合** = 全平齐（2026-10-05 批准；留痕 `e3_matrix_decision.md`）
- [x] 声明层修订完成（`a3_declaration.py`）：Homura/Geass +`run`；GN-004 write 平齐化；`* run sandbox/**` 收窄 + 属主例外；受保护路径 delete 红线（14→26 条）
- [x] 编译器分发补齐（`madoka_compiler.py`）：`*` 兜底规则覆盖全部活跃 agent（`general`/`explore` 红线无缝；**+ 批 2-B F-1 bash 变体键六段分发**，`20261006_模块3_F20E3bash变体键补齐.md`）
- [x] 提示词修订（`OpenCodeKernelManager.ts` 硬编码）：能力性条款移除；身份/方法论条款保留（Homura L293 / Geass L350-351；GN-004 words.md 本无削减条款）
- [x] 配置落地：六类型显式 `task:allow`；`subagent_depth` 定格 `1000000`（保险丝语义）
- [x] `.opencode` 脚手架双源处置（GN-004 段删除；words.md 生效源唯一）
- [x] 三层对账通过：L1 332 passed（含 F-1 新增 6）→ L2/L2-extended `GET /config` 32/32 + 39/39（核 27184）→ L3 运行探针矩阵 12 案 11 绿 + 0 红 + 2 观察项 + bash 语义运行期标定（`e3_batch2_L3_report.md`；F-1 修复后 c5 复测 general 转 deny + 属主非回归绿）
- [x] 每角色探针矩阵一致（GN-004 跑 sandbox 脚手架 ✓ / Homura 运行核对 ✓ / Geass 校验脚本 ✓ / `general` 写 public 被拒 ✓ / 非属主写 anchors 被拒 ✓ / task 各类型可达 ✓）
- [x] 红先证（先红后绿）完成；`popper-sword-coding` 显式调用留痕（L1 17 红两跑 + L3 全案 R/G 双过 + F-1 补齐测试类；skill 骨架执行声明 = L3 报告 §一）
- [ ] GN-004 独立审查（随 CP-F20-2）
- [x] 历史档回链（`20260923` 被 `e3_matrix_decision.md` §五 取代登记 / `20260924` 静态对账引用 / `20261005` 裁决档在册；批 3 侧 `20260828`/`20260829` 回链 = E1E2 变更档 §八五行对应表）

## 四、B 组（F16 已就绪（2026-10-05 闭合）⇒ 判据已升级为 spec §5.1 P1'/P2'；**P1' 于 2026-10-06 经人类裁定升级 v2、2026-10-07 再升级为 v3 终稿**，见下）

> **P1' 口径注记（v3 终稿·2026-10-07 人类裁定「完整口径采纳」）**：a.「终止中」上屏 ≤300ms = 感知达标；b. 终态「N 运行中」归零 ≤2s = 收敛达标（C2 达标线；C1 观测线 ≤3s 呈报）；c.「终止中」在场不计滞留；d. **停留下限判**：stopping/intent 在场且块零终态进展 >5s（初值）⇒ 判红/告警（上限随 B6-3 实测标定、算式记变更档）。
> 〔原文保真·v2〕P1' 口径更新注记（2026-10-06 人类裁定）全文 → 归档 13 §C2（现行判据 = 上方 v3 终稿）。

- [x] 二次规划已触发并落地（2026-10-05：§一.2 触发登记 + §一.3 R1 脚本化 + §5.1 P1'/P2' + CP-F20-3 升级；变更档 `20261005_模块0_F20支线开工与二次规划.md`）
- [ ] GAP-1 停止**人类可见收敛**闭合（spec §5.1 P1' **v3 终稿**；口径演进 v1→v2→v3）——**2026-10-06 终波复跑判红**（strict 12.329s > 2s；spec 字面子集 0.741s 不足以判绿）⇒ 归**追加批 B6**（见下「四·B6」）
- [x] GAP-2 主/子**双面收敛一致**闭合（spec §5.1 P2'）——**已绿**：G4=T 首次成立（子视图「已中止」徽章 + 三面上屏证明 ok；证据 `w6_p1p2_fixed_2315.json`，SHA256 `805C5552…74C7A`）
- [x] GAP-3 复现脚本 = **playwright 主轨**（`test_reports/f20_live/r1_abort_replay.py`；核侧持久化前置 F16-E2-4 + CDP 锁 F16-E2-6 两道闸门）——R1/终波已实证
- [x] GAP-4 机测（核端 idle）与人类所见**一致性**对账（F16-E4-1 第④步）——已随 G4 完成同窗对账（M(C) 核端全 idle=T；双面上屏 ok）
- [ ] **CP-F20-3 控制面跃迁**：多 subagent 并发下终止即停且主/子双面收敛一致（送显帧 + 核端全 idle + 事务全 human_aborted + 双面一致）——**2026-10-06 复跑 = 3/4**（G2/G3/G4 绿、G1 红 12.329s）⇒ 未达；G1 归 B6

### 四·终波活测登记（2026-10-06 夜）

- [x] 批 3 通道 B 干净复跑 = **L-1/L-2/L-3/L-4/L-5 全绿**（L-1 c2 db 3/3；L-2 失败关闭；L-3 治理停 + ledger `execution_failed`；L-4 task 停 c1~c4；L-5 abort 登记链 ≤5s 落位）——证据 `test_reports/f20_live/wave/rerun_summary.md` §一
- [ ] L-3b succeeded 竞态 = 残留（b1=T / b2=F / b3=F；succeeded 变体构造受模型周配额阻断 ⇒ **当前不可判定**，三值纪律保留）
- [x] 批 4 修正探针复跑执行并取值：**G1=F（strict 12.329s / spec 字面子集 0.741s）· G2=T · G3=T · G4=T**（P2' 首次绿）——证据 `w6_p1p2_fixed_2315.json`（SHA256 `805C55523D8B493701CC07A8A121A058E140B13C7679F2610D6D581A1CA74C7A`）+ `rerun_summary.md` §七
- [x] P2' 产品缺口修复（子视图终态徽章 `data-subagent-terminal`）并实证：变更档 `20261006_模块8_F20子视图终态呈现补齐.md`（status = 已完成）；G4 首绿

### 四·B6（追加批 F20-B6，人类 2026-10-06 夜裁决；**2026-10-07 计划定稿**〔协同 MD §九/§十/§十一 + 人类裁定 §10.5；P1' v3 口径见上〕）

- [x] **B6-1 深度定位**（波普尔之剑·`ses_eee28eac9ffejF3Q2hzZtgQR8M`）：根因 = 15s 反查冷却窗拦委派块收口链（`AgentChat.tsx:91/:244-248`）+ 停链 3.4~4.3s 串行叠加；报告 `test_reports/f20_live/b6/b6_1_localization.md` + 红先证 `b6_1_redfirst.json`（J1/J2/J3 有效）
- [ ] **B6-2 = C1 实施（七项）**：
  - [x] ① 半终止态 ≤300ms（点击即「终止命令传递中」：主视图 Inputbar `:403-427` + 子视图 `AgentChat.tsx:599-622` intent；SubagentBlock `data-subagent-stopping` + i18n key；TTL 30s+终态清）
  - [x] ② C1-2 停止确认即收口（`delegationAbort.ts`；**1c 轮询对象 = `getGovernanceChildStatus`**〔含核真相腿〕+ T-13 unknown 不写；**写者分权表**；注释契约更新）
  - [x] ③ C1-3 前置 = **第一停副作用重叠分析**（探针实证，不得纸面推定）
  - [x] ④ C1-3 停链 ≤1.8s（task 类第一停短路/并行 → 会话流端点；3.4s→~1.5s；开关回退）
  - [x] ⑤ 组头统一（`DelegationGroup`「M 终止中」+ `data-delegation-stopping`；计数统一状态机派生〔废「非 DONE/FAILED 即 running」旧口径〕）
  - [x] ⑥ C1-T 测试（先红后绿）
  - [ ] ⑦ 通道 A 全绿 + tsgo + **受控重启装载与环境验证**（人类授权；`launch_dev_detached.py`）
- [ ] **C2 独立批（六项；`→ Task 6.3`）**：
  - [x] ① C2-1 发射单点（`stopGovernanceChild` 最终返回点终态才发/unknown 不发 + kernel-only `:3530-3536` 单发 + 同子同终态幂等 Set + 级联不另发）
  - [x] ② C2-3 收帧处理器（新文件 `subagentTerminal.ts` + onChunk 特判挂点/顺序 + 禁降级分权表）
  - [x] ③ C2-5 帧型 + 封装层形态钉死 + 负向用例
  - [x] ④ KB 套件（KA-1~4 / KB-1~3 / L3 级联三子 KC-1~2）
  - [ ] ⑤ MB-2 ≤2s 稳定 + MB-3 帧计数（验收）
  - [x] ⑥ 回退开关 `EUREKA_TERMINAL_FRAME=off`
- [ ] **B6-3 复跑（四项）**：① 红先证两跑全案；② 器械自检（I7）；③ **MB-2 双计数器**（running==0 ∧ stopping==0 ∧ 块全终态）；④ **停留下限判 5s 初值**（零终态进展 >5s ⇒ 判红/告警）
> 〔2026-10-08 对齐〕B6-3 复跑两轮已执行（首轮不可判定 / 第 2 轮 G1 判红 3.412/未收敛/3.804s）；B6-6（F1+F5）与 C2（Task 7）代码完成、待装载；7.6 验收/MB-3 帧计数待装载战役。
- [ ] B6-4 三态框架定稿与登记（终止 / 终止态 / 半终止态）→ B6-5 收口（P1~P7 + GN-004 + 主控登记 + craft 呈报）

> 〔原文保真·重构前勾选项（2026-10-06 版）〕全文 → 归档 13 §C1（语义已并入上方 B6-2/C2/B6-3 分组项）。

## 五、收口与红线

- [ ] P1~P7 判据全部通过
- [ ] 渲染类 / 人类可见类判据经 F16 复核（未就绪一律「当前不可判定」）
- [ ] CP-F20-0~CP-F20-4 各检查点判据逐条对账（CP-F20-3 为跃迁点）
- [ ] GN-004 通过（含 `[V]` 裁决留痕）
- [ ] note 更新（七字段 + 三段交接）+ 主控登记

### 红线

- [ ] **禁止内核 `opencode/**` 改动**（基线零改动；树级递归/blanket-deny 只能宿主补偿或显式登记）
- [ ] **`public/**` 零擅动**（零契约改动；意外触契约须 s0601 + 人类授权）
- [ ] 未以机测单独结论替代人类可见验证
- [ ] 未把「当前不可判定」偷换为「默认完成」
- [ ] 未在未验证项上作闭合声明（`subagent_depth=1000000` 已核，其余未验证项标「未验证」）
- [ ] 台账 `actual agent id` 填真实标识（禁填状态描述）；无第二落点行视为不合规

---

## F20 支线闭合登记（2026-10-10）

- **F20 = 已闭合**（2026-10-10 人类批准闭合〔含协同〕）。唯一进度源 = F20 note §7.39（边界总账）+ §7.40（GN-004 收口）。
- **G1（t_conv ≤2s）= 条件绿**：达标域 = 暖态 ∧ push-on ∧ p50 ∧ 停止子≤3；边界 = 冷态/n≥4/环境漂移。**主修复 = C′（桥，F21）**。功能相全闭合。
- **GN-004 B6-5 = 警示放行（无 [SOFT_BLOCK]）**。协同（桥 episode §9.5 + B′ episode §九）= 已收束闭合。
