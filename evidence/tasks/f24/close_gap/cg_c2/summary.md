# CG-C2 live 快批 · 逐案裁决与证据总表

> 执行：f24 包圆攻坚批 CG-C2 live 快批执行者（opencode 子会话）
> 时间：2026-10-19 02:05–03:10（+08:00）
> 环境：dev-11（vite 5184 / CDP 9344 / API 23344；共享核 4096 = healthy attach；共享桥 8770 = healthy attach；U1/账本 = dev-11 实例 files）
> 纪律声明：单案 ≤300s（内建 deadline）；无窗；未重启/杀共享核桥与 dev；未按名清场；未调 question/GN-004；**未 approve 任何会写 public 的契约**（V03 用 anchor 型）；f13 原件 / 产品 / 配置 / public/** / tests/** 零修改。写入面 = `cg_c2/**`（+ DUT 运行期对 `cg_c2/B01-G04/work/` 的编辑，属被测行为产物）。

## 一、逐案结论

| 案号 | 状态 | 类 | 关键证据 | 备注 |
|---|---|---|---|---|
| **B01-G02 多轮会话** | **PASS** | — | `B01-G02/r1.json` / `r1_dom.json`；红先证 6/6 | 核 3+3、轮2 回显 `f24c2mt-pvwv`、轮3 大写 `F24C2MT-PVWV`、UI 3/3 键全到、三轮 done（60.8s） |
| **B02-V03 裁决批准（anchor）** | **部分通过** | **c 候选**（跨模块支持事件语义缺口） | `B02-V03/r1.json` / `child_c2_v03_transcript.json` / `child_c1_v04_contrast.json` / `c1_v04_gate_reasoning_excerpt.json` / `card_state_after.json` | 批准链路 PASS（卡 DOM 批准→human_approved→dispatch→execution_started）；终态 `execution_failed`——Homura 写前判定 `supported=false` 合规拒绝；根因见 §三 |
| **B01-G04/edit** | **PASS** | — | `B01-G04/edit_r1.json`；红先证 5/5 | `edit` completed；文件含 NEW 无 OLD、MD5 变化；UI 尾段 key 在场 |
| **B01-G04/webfetch** | **PASS**（判据修正 1 处） | a（判据假红修正） | `B01-G04/webfetch_r1.json` / `webfetch_ui_recheck.json`；红先证 5/5（修正后） | `webfetch` completed；输出含 `<!doctype`/`<html` 等特征；UI 内容 token（页面标题/Eureka Agent/vite/marker）在场 |
| **B01-G04/applypatch** | **不可判定/不适用** | **b 候选**（案例前置不成立） | `B01-G04/applypatch_r1.json`；`cg2_toolsurface_probe.py` | `apply_patch` 不在 eureka 工具面（模型自述「未注册」+ 核 DB 全史 0 次 + f13 case12 同观「核无 apply_patch…已用等价 edit」）；等价追加效果已由 edit 子案闭环 |

**覆盖说明**：任务要求"至少 3 条"——本批执行 3 条主案（B01-G02 / B02-V03 / B01-G04×3 子案），共 5 个执行单元。

## 二、逐案判据明细

### B01-G02（多轮会话）
- **K1 计数**：核 `user==3 / assistant==3`（等值断言 + 反事实 `==4` 均红先证通过）。
- **K2 marker 等值**：轮2 助手回复精确回显 `f24c2mt-pvwv`；轮3 回显全大写 `F24C2MT-PVWV`；轮1「已记住」。
- **K3 UI ⊇ 核真值**：末 5 条新消息的核侧 key（含 `已记住` / MARK / MARK_UP）在 DOM `innerText` 全命中（miss=0；无需滚扫）。
- **K4 会话状态 done**：三轮 `wait_done` 全绿；末条 assistant `finish=stop`、`time.completed=true`。
- **器械自检**：注入类（marker 核侧 user 命中 1）+ DOM 类（textarea 命中 3）+ env 三通道全绿。
- **会话**：`ses_eb564517bffec2v01jFfXtA1Ev`（UI 主会话；与 C1 钉定会话一致）。

### B02-V03（裁决批准 · anchor 型）
- **A 环（注入→工具受理）**：UI 注入驱动 eureka 调 `governance_submit`（anchor, wait=false）→ 工具 `completed`、input 含 ref、输出 `ok:true awaiting_human`；U1 `accepted:awaiting_human` 落账。
- **B 环（U6 请示卡 DOM）**：`#/agents` 路由卡列表实测挂载；我的卡按 `F24:CG:C2:V03-a-5284124` 命中 → 点「批准（交由 Homura 执行）」→ 提交按钮 enabled → `SUBMITTED`（一次成功）→ 卡消散（`card_gone=true`）；列表回到基线 1 卡（= V02 存量，未触）。
- **C 环（账本段序）**：`accepted→question_asked→human_approved→dispatch_started→execution_started→execution_failed`（seq 单调、`question_asked` 恰 1）；dispatch child=`ses_eafc57fb5ffe3rEI07YzdyHUBo`（agent=Homura）。
- **D 环（执行）**：`execution_failed`，payload error=`目标文件不存在：…\.anchors\F24_CG_C2_V03-a-5284124.json`；Homura 子会话 23 条消息完整记录合规拒绝过程（调用 `produce_write_before_decision` → `supported=false` → 依 Homura_prompt §状态写入流程-1 拒绝写入）。
- **红先证**：链序/Homura 子会话 2 项两跑通过；终态成功/锚点落盘 2 项当前为红态（其值本身即失败面，红先证无法"通过"——红态即事实）。
- **public 零写入**：anchor 型 + 终态失败，未发生任何 public/.anchors 写入。

### B01-G04（工具族）
- **edit**：预置 `work/edit_target.txt`（含 `cg2edit-f9h6`）→ 注入 → 核 `edit` part completed（另有 read）→ 文件含 `cg2fixed-f9h6`、无 OLD、MD5 变化 → DOM 含助手终文尾段 key。
- **apply_patch**：注入后模型明确回复「`apply_patch` 未注册到我的调用面」（列出 bash/edit/read/write/glob/grep 等），未执行任何工具；文件未变。**前置排查**：非探针假阳性——(1) 核 DB 全史 `apply_patch` 调用 0 次；(2) f13 case12（同 agent/同路径）2026-09 两轮即录「未闭合（核无 apply_patch tool part…已用等价 edit 完成追加）」；(3) 等价路径（追加）已由本批 edit 子案 PASS 覆盖。→ 判「不可判定/不适用（b 候选）」。
- **webfetch**：`webfetch` part completed；输出 633 字符（截断自 73,248 字节 tool-output 文件）含 `<!doctype`/`<html`；模型用 bash/grep 复核完整文件得标题/`vite`/`root` 结论。**判据修正（a）**：长消息渲染层折叠（clamp）→ 助手终文尾段 24 字 key 不可见（原 T3 假红）；改用可见内容 token 合取（页面标题/Eureka Agent/vite/marker）→ 全在场；修正后红先证 5/5。

## 三、c 候选发现（B02-V03 根因，需主线程/GN-004 复核）

**现象**：批准驱动的 anchor 写入，在 Homura 合规执行时 **必然失败**；仅当模型跳过强制闸门时才"成功"（且被 U2 事后标注为疑似人类介入）。

**证据链**：
1. U2 写前判定语义（`modules/模块2_状态投影引擎/u2_upgrade_reconcile.py:490-549`；单测 `test_u2_write_before_decision.py` 固化）：`supported` 要求事件 `checkpoint_ref == anchor_ref` 且 `closure_status == claimed_state` 且 `source ∈ {人类裁决,规则引擎,GN-004}`。
2. U3 上交批准记录（`u0_governance_consumer.py:1490-1510` `_record_submission_decision` → `record_human_decision`）：`checkpoint_ref = submission_id`（**不是 anchor_ref**）、`closure_status = 已闭合`（决策自身闭态）、`source=人类裁决`；anchor_ref 仅出现在 `resource` 字段。
3. 实测：U1 replay(`F24:CG:C2:V03-a-5284124`) = ∅ → `supported=false` → 合规 Homura 拒绝（子会话 23 条消息完整轨迹）。
4. 对照（同一 dev-11、同一流程、21 分钟前 C1-V04）：`execution_succeeded`，但 C1 子会话仅 5 条消息、**无** gate 调用；其 reasoning 原文自述「my system prompt mandates a write-before decision via produce_write_before_decision」后仍直接 write。写入 2s 后 U2 锚点变更检测落 `状态_标注`「锚点状态 未闭合 与事件流投影 当前不可判定 不一致且无治理决策支撑（疑似人类介入/外部变更）」。
5. 结论：**合规 → 恒失败；非合规 → 表面成功且被事后标记**。属跨模块支持事件词表/键位不对齐（U2 gate ↔ U3 批准记录），建议归 §五（c 类候选），修复方向由主线程裁定（例如：批准时按 anchor_ref 落 `closure_status=claimed_state` 的支撑事件，或 gate 认领 submission-scoped 批准记录）。

**注**：本批不自行修改任何产品/契约文件；C1-V04（成功路径）的"宽"判据与本发现不冲突——其成功依赖模型跳过必经闸门，属上下文事实，已在本证据链中标注。

## 四、观察项（不判产品红）

- **OB-CG2-1：dev-11 UI 批次起始态 = chatbox（Eureka 关闭）**——`#/` 路由下 `#/agents` 被守卫重定向回 `#/`（f30 J3 同源）；本批以开关点击 engage（`engaging→idle`、state=eureka、hash=#/agents、u6 mount=on）恢复 eureka agent 视图后执行。后续 live 批需先做该 UI 前置检查（否则注入会落在首页/或无法命中会话）。记录：`_ui_prep.json` / `_recon.json`。
- **OB-CG2-2：长消息渲染 clamp**——webfetch 助手终文为长消息，DOM 仅渲染前段（尾段 key 不可见）；核侧与 tool-output 文件全量落地。UI 判据应使用可见内容 token，不宜用"末 N 字"。
- **OB-CG2-3：`apply_patch` 工具面缺失**（见上）——工具面当前为 bash/read/task/write/glob/grep/webfetch/edit/todowrite/question/skill/governance_submit/governance_query（核 DB 全史统计）。
- **OB-CG2-4：纯工具轮次不落 U1**——本批 G02/G04 的普通工具调用在 dev-11 U1 无新增权限行（U1 仅治理决策留痕）；与 C1 观察一致，供对账口径参考。

## 五、副作用登记（不静默）

- **V03 上交终态**：`f24c2-v03-a-5284124` = `execution_failed`（Homura 合规拒绝；无锚点文件、无 public 写入）。dev-11 `submission_events.jsonl` +6 行（29→35）。
- **U1**：V03 链 6 行（submission-context）+ 裁决 allow 1 行（`checkpoint_ref=f24c2-v03-a-5284124`）；G02/G04 无新增 U1 行（纯工具轮不落 U1）。U1 总行数 63。
- **治理子会话**：Homura ×1（`ses_eafc57fb5ffe3rEI07YzdyHUBo`，23 条消息，产品路径产生）。eureka UI 主会话新增：G02 6 条消息、V03 工具轮、G04×3 轮（含 applypatch 轮的说明性回复）——均产品路径。
- **工作区文件（DUT 行为）**：`B01-G04/work/edit_target.txt` 被 edit 修改（`cg2edit-f9h6`→`cg2fixed-f9h6`）；`patch_target.txt` 未变（applypatch 未执行）。**sandbox/ 与 public/ 零写入**。
- **UI 状态**：Madoka 开关由 chatbox → eureka（engage 点击；`_ui_prep.json`），页面停留 `#/agents`。
- **pending 存量（非本批）**：`f13b4-c18-ask-1182076` 仍 `question_asked`（V02 遗留；本批未触、未批准）；U6 卡列表基线 1 卡保持不变。

## 六、未执行项

- 台账 §六 CG-C2 另含 **B01-G07（导出五腿）**、**B01-G09（bb6_live5 UI 四项）**、**B03-D06（嵌套）**、**B05-E04（X-1 治理×委派 case56）**、**B05-E12（长会话 20 轮）**——本批候选清单优先前三条已执行；上述项建议主线程另批派发（B01-G09 的脚本仅存于 f17 快照，需先恢复/重写；B05-E12 需分片 ≤5min）。

## 七、复算命令

```powershell
# 逐案复跑（dev-11 在场；自动 ensure_agents_view）
python test_reports\f24\close_gap\cg_c2\cg2_b01_g02_multiturn.py r1
python test_reports\f24\close_gap\cg_c2\cg2_b02_v03_approve.py r1
python test_reports\f24\close_gap\cg_c2\cg2_b01_g04_tools.py edit r1
python test_reports\f24\close_gap\cg_c2\cg2_b01_g04_tools.py applypatch r1
python test_reports\f24\close_gap\cg_c2\cg2_b01_g04_tools.py webfetch r1
# V03 终态兜底复算 / 根因证据封装
python test_reports\f24\close_gap\cg_c2\cg2_v03_finalize.py r1
python test_reports\f24\close_gap\cg_c2\cg2_v03_evidence.py
python test_reports\f24\close_gap\cg_c2\cg2_v03_diag.py r1
python test_reports\f24\close_gap\cg_c2\cg2_v03_diag2.py
python test_reports\f24\close_gap\cg_c2\cg2_v03_diag3.py
# 工具面 / UI 判定复核
python test_reports\f24\close_gap\cg_c2\cg2_toolsurface_probe.py
python test_reports\f24\close_gap\cg_c2\cg2_g04_ui_recheck.py
```

## 八、产物路径

- 适配器/器械：`cg_c2/_c2_adapter.py`（dev-11 补丁：CDP 9344/5184、U1/账本实例重定向、会话钉定）、`_c2_helpers.py`（env 自检/ring/两跑 harness/注入配方/norm）、`_c2_ui.py`（eureka agent 视图 engage）、`cg2_recon.py`、`cg2_uistate.py`、`cg2_cards_probe.py`、`cg2_toolsurface_probe.py`。
- 案脚本：`cg2_b01_g02_multiturn.py`、`cg2_b02_v03_approve.py`、`cg2_v03_finalize.py`、`cg2_v03_evidence.py`、`cg2_v03_evidence2.py`、`cg2_v03_diag*.py`、`cg2_b01_g04_tools.py`、`cg2_g04_amend.py`、`cg2_g04_ui_recheck.py`。
- 证据：`cg_c2/B01-G02/**`、`B02-V03/**`、`B01-G04/**`（run JSON + 子会话轨迹 + 红先证 + 卡态 + DUT 工作文件）。
- 批次级：本 `summary.md`、`_recon.json`、`_ui_prep.json`、`_ui_state.json`、`_u6_cards_probe.json`。

> 注：控制台经 GBK Tee 时个别中文/符号可能乱码；**权威证据以 UTF-8 JSON 为准**（各 run/diag/evidence 均有完整字段）。f13 原件未修改，本批全部为运行期包装/复制适配。
