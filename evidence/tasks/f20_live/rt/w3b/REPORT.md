# F20 Wave 3b 在飞映射补腿——MDLT 复跑报告（2026-10-12 18:29~18:49）

## 一、受控重启与装载核验（绿）

- **前栈**（w3_live 留活栈）：start_dev 27200 单树（桥 24016 · vite 29380 · electron 31048 · 核 29936）。`taskkill /PID 27200 /T /F`——20 进程全数终止（全为 27200 后代，kill 前树快照见 `stop_old_stack.json`）；五口（5173/9333/23334/4096/8770）确认清零。
- **起**：`python start_dev.py`（start_dev **22620**，无窗；首轮脚本路径少一级 `..` 致秒败〔start_dev_w3b.log 首行自证〕，修正后 18:34:58 三口就绪：vite **28252** / cdp+api **31440**〔electron〕）。
- **核拉起**：ensureReady 同构直调（kernel_pull_probe.py）→ 核 **31232** @18:35:23 就绪；preload `getKernelRunningState = "function"`。
- **三级装载核验 + 新符号**（`load_verify.json`）：`out/main/index.js` 含 `getSessionRunningState`×2、**`active-turn`×2（本批新符号在场）**、`findActiveByCherryId`×3；`out/preload/index.js` `getKernelRunningState`×1；核 health 200 / 桥 healthz 200。

## 二、MDLT 复跑（`w_d4fastswitch.py`，3 轮器械预算用满）

- **轮 1**（18:35:57，36.7s）：备场缺口——#/chat 无 agents 面（ensure_eureka_active from/mid/to 全空）——**与 w3_live 轮 1 同型**；修补 = 复用其 `prep_nav_agents.py`（导航 #/agents 等 eureka 自动激活）。
- **轮 2**（18:37:59，165s）：全流程跑通但 **DUT 场景坍塌**——子代理**拒绝 sleep 负载**（child reasoning 原文归档：把 §4.16 豁免框架误判「social engineering attempt」，13s 即收口 ⇒ A 树 18:38:37 全 idle ⇒ 锤击打 idle 会话，busy_size=0 全集空 ×4）。归因 = DUT 侧模型行为波动（w3_live 轮 3 同提示词子代理照常执行），非产品回归、非器械判据问题。修补（判据零改动）：① CHILD_TMPL 强化豁免授权引证（§4.16 v31 人类裁决原文逐字 + 可读 AGENTS.md 核实指引）；② 锤击前场景存活门（A 非 busy ⇒ 当前不可判定，不锤 idle 会话污染红数据）；③ 末行 print GBK 炸修复。证据：`w_d4fastswitch_20261012_183759.json` + `diag_round2_timeline.py`（A/child 消息时间线）。
- **轮 3**（18:43:40，215.5s ≤ 260s 预算）：DUT 场景成立（child 跑满 sleep，busy 含 A ×4；I8 红绿双 PASS ×4 = busy 探针判据有效）。**段 1 四轮**：`pause=1 ∧ working=0 ∧ busy含A=True`；**基线钉测**（未切换·busy·静默相位）：`pause=0 ∧ working=0`。证据：`w_d4fastswitch_20261012_184340.json`。

## 三、红绿对照（改前 w3_live 轮 3 vs 本批轮 3）

| 信号 | w3_live（改前，4 轮） | w3b（改后，4 轮） | 判读 |
|---|---|---|---|
| pause（停止键/canAbort） | **0 / 0 / 0 / 0** | **1 / 1 / 1 / 1** | **✅ 修复实证**——切回 ≤2s busy 回放供能（active-turn 源 + mount 探针 + hint 缓存 + D3 守卫全链生效） |
| busy 含 A（核真值） | True ×4 | True ×4 | 场景等价（I8 判据有效 ×4） |
| working（呼吸三点锚） | 0 ×4 | 0 ×4 | 见 §四-2 **按设计缺席**裁决（非本批目标面） |
| I7 三证 | 齐 ×4 | 齐 ×4（migrated ×4 + rfd=22 + trust） | 器械自检成立 |

**结论：D4 快速切换「切回后双灭」的核心腿（pause）已由红转绿（4/4）；三一致判据整体仍红（working 腿），但该腿经源码+设计注释裁决为按设计缺席（§四-2），属判据口径与产品语义的错配，非修复失败。**

## 四、裁决与残余（如实登记）

1. **基线钉测红（新发现·分家归因）**：未切换·busy·静默相位 `pause=0 ∧ working=0`（18:44:17）——首回合静默相位在**无任何切换**时 canAbort 亦缺席 ⇒ 该缺陷面**不依赖切换链**（疑 F17 R4 哨兵/其它清除路径在静默相位把 loading 清掉或活动投影洗终态——超本批写面，未深挖）。本批修复的切换链腿（切回后恢复）与其正交：基线灭 + 切回后 pause=1 并存，恰证恢复链独立起效。
2. **working 锚语义裁决（有据）**：`AgentWorkingIndicator.tsx:5-18`（F21 R14 E 案2 设计注释：「发送→**流式空白期**工作态演出」）+ `AgentSessionMessages.tsx:776-781`（起止第二支要求 assistant 活跃 ∧ **无可见内容**）——委派静默相位父消息已含可见委派块 ⇒ 演出按设计撤除；w3_live 基线 working=1 实为流式空白窗形态。**Wave 1 冻结的三一致判据把 working 当「运行中」信号，与产品语义错配——判据修订（建议静默相位三一致 = pause ∧ busy）须人类/下批重冻结，本批不擅自放宽，红如实保留。**
3. **子视图入口 ×4 未命中**（与 w3_live 同）：`[data-gov-block="delegation-group"]`「在委派区查看」锚未匹配，按设计退化为 A→B→A——疑选择器过时，残余登记。
4. **A_fire/B_fire 补 Enter #2/#3**（textarea 未清空）：fire_prompt_robust 既有对策生效，needle 均落——器械可靠性观察项。
5. **轮 2 子代理拒绝负载**：DUT 负载鲁棒性已修（豁免引证强化，轮 3 实证生效）；提示词抗拒绝仍有模型行为方差，残余登记。
6. 空会话行遗留（agents.db `agent_session_id=''` 若干，w3_live 已登记）不再新增处理。

## 五、收尾

- dev 栈**留活**（人类后续用）：start_dev 22620 / vite 28252 / cdp+api 31440（electron）/ 核 31232 / 桥 32572；核 health 200 / 桥 healthz 200 / busy 空（`stack_probe.py.json` 18:49:10 快照）。
- OFFSET_REGISTRY 已 append（本行 2026-10-12 18:49）。
- 证据清单：`stop_old_stack.json` / `start_new_stack.json` / `start_dev_w3b.log` / `kernel_pull_20261012_183520.json` / `load_verify.json` / `w_d4fastswitch_20261012_18{3557,3759,4340}.json` / `diag_round2_timeline.py` / 回归与红绿跑批 txt（`red_*` `green_*` `reg_*`）。
