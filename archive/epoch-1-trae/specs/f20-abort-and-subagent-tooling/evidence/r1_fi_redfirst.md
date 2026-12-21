# F20 R1 — 五注入点红先证清单（I8 两跑制）

> run = `r1_abort_replay.py` v3 + `fi2_v2.py`（补测）。原始 JSON：`test_reports/f20_live/r1/summary.json`（i7.red_first 数组）+ `test_reports/f20_live/r1/fi2_v2.json`。
> 口径：每点「注入 → 期望 → 实测（红/绿）」；判据先证能红（反事实断言期望 AssertionError）再判绿；I8 不成立 ⇒ 该案只能「当前不可判定」。

## FI-1 id 错配（未注册 Cherry id 不经 ses_ 前缀）

- **注入**：`interruptGovernanceChild("session_f20r1_fake_8cfebo", <parent>)`（IPC 面真调）
- **期望（spec §一.3 表）**：S3 失败关闭（不得原样透传）
- **I8**：RED ✓（反事实「ok==true」被实测 `ok:false` 证伪——判据有区分力）；GREEN ✗（断言里引用的 `P0-3-S1` 透传证据口径已不存在于当前构建——判据脚本基于 spec §二#3 旧口径编写）
- **实测真值**：`{ok:false}` + 桥日志零 POST + 核 `/session/status` 无幽灵条目 ⇒ **现状已是失败关闭 = 期望达成（绿）**；spec §二#3「原样透传（:3098-3099）」为过时口径，**更正登记**（当前 `resolveGovernanceChildId` 行为 = 非 `ses_` 前缀且查无映射 → fail-close）
- **判定**：**绿（现状已失败关闭）**；三源证据（IPC 返回/桥反查/核反查）闭环，I8-GREEN 失败属判据脚本引用旧口径，不掩盖行为真值

## FI-2 桥不可达 → unknown 可重试

- **注入**：taskkill 桥（sidecar pid）→ healthz 确认不可达 → interrupt ×2 → 复桥 → interrupt（v2 补测用**真 `ses_` id**，v3 教训 = fake id 在 S3 解析层即被拦、根本不达桥）
- **期望**：不可达时 `{ok:false}`（不假成功）+ 复桥后同 id 重发可成功（无 isTerminal 毒化）
- **I8**：RED ✓（桥死时 ok=false 实测，反事实证伪）；GREEN ✗（复桥后 r3 `{ok:false}`——但归因 = **业务拒绝**「未找到子会话对应的上交记录」，非毒化：桥日志显示 r3 的 POST 达桥且核 abort 200，仅结算环节因无上交记录拒）
- **实测真值**：桥死不假成功 ✓钉死；「unknown 可重试不毒化」的**正向半边未验证**——合法对象须为**有上交记录的治理子会话**（Geass/Homura/GN-004），本轮无此对象（治理通道=上交记录门，见分段表 S5）
- **判定**：**部分钉死**（不可达不假成功=绿；可重试语义=当前不可判定，余项挂起 → 归批2/E3 行为断言或人类活测，需真治理子会话场景）

## FI-3 无委派块子会话被级联

- **注入**：2×`background=true` task 子会话（bg 子会话不在渲染层委派块枚举）+ 1×fg，主视图点终止
- **期望**：全部运行中子会话核端停（级联完整）
- **I8**：RFA（主 busy 判据）✓ + RFB（暂停钮在场判据）✓（双红先证全过）
- **实测真值**：21:10:07.846-861 核 `cancel`×4（15ms 内主+3 子全体）+ `error=Aborted`×4；`/session/status` 2s 内全体退出；**级联机制 = 核原生 task 子树取消，cherry 侧零子向 interrupt**（桥日志无任何子向 POST）——bg 子会话同样被覆盖
- **判定**：**绿（级联完整）+ 机制更正**：spec §二#1/#2「主 abort 无级联 / 级联面=委派块枚举∩running」口径**被推翻**（对该两行做更正登记）；E1 修复面收窄为：①主 idle 后补停场景 ②核 task 树之外的子会话（API 建树/治理 spawn 直建，见 FI-5）

## FI-4 background 通道确认一致性

- **注入（设计）**：主停止后手动 interrupt 一个仍 busy 的 background 子会话，验证核 idle 与协调器结算一致
- **实测**：主停止后**无任何仍 busy 的 background 子会话**（全被核子树级联停掉）→ 场景对象在本轮不存在；且 bg task 子会话**无上交记录**，不可经治理 interrupt 通道手动停（S5 已证）
- **判定**：**当前不可判定（对象不存在）**——「手动停单个 bg 子会话」在当前架构下需重设计为治理子会话形态或内核直 abort；「bg 被级联停」的部分已被 FI-3 覆盖（绿）

## FI-5 树级递归（父 P→子 C→孙 G，abort P）

- **注入**：核 API `POST /session`（parentID 链）建 P/C/G → `prompt_async` 令 C/G busy → `POST /session/P/abort`（200）
- **期望**：C/G 核端 idle（树级递归）
- **I8**：RED ✓（反事实「C/G 均 idle」被实测 busy 证伪）+ GREEN ✓（abort 前 C/G 双 busy 场景成立性断言通过）——判据有效
- **实测真值**：abort P 后 **C=busy、G=busy**（8s 观测窗）——内核单会话 abort 对 **API 建的 parentID 树无递归**；与 FI-3 合并构成机制分界：**task 工具子树 = 核原生级联；parentID 链 = 不级联**。清理：C/G 已补 abort（200）
- **判定**：**红（确认）**——内核无 parentID 树递归；宿主补偿口径（E2-P5）按内核零改动约束走「显式登记 + 宿主补偿方式待定」

## 附：本轮新增事实登记（非 FI 编号，入 note 与 spec §二）

| 编号 | 事实 | 证据 |
|---|---|---|
| **R1-F1** | **abort 后登记链全灭**：主回合被中止 → `persistAgentSessionId` 永不执行（`SessionMessageService.ts:347` 注释自证）→ agents.db 本轮**零行**（父映射+子登记全无；对照：完整跑完的回合有父行+子行） | agents.db 直查（`session_1791205786247_zug2cxon8` 无行；≥13:00Z 零新行）vs 前轮完整回合有行 |
| **R1-F2** | **bg 环境门**：产品核 env 带 `OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS=true`（`OpenCodeKernelManager.ts:473`，2026-09-24 人类裁决）；**手工起核不传则 bg 全灭**（17:22 轮假红根因——器械性环境缺陷，已修正） | `task.ts:100` + `runtime-flags.ts:43` + 17:22 轮 task part `status=error` |
| **R1-F3** | **主 abort 首跳桥外直连**：核 cancel（07.846）早于桥转发 abort（08.375）0.5s——存在未定位的直连通道 | 核日志 vs 桥日志时间戳差 |
| **R1-F4** | **`/session/status` absence 陷阱**：abort 后条目直接消失（absence≠idle）；与 `getStatus` 默认 idle 陷阱叠加 | busy_timeline dt=0 全 busy → dt=2 全 null |
