# f26 MDLT 补齐叶（C3 / C2-chat / C5 / C9）— 2026-11-04

> **性质**：S5 f26 支线 **通道 B（MDLT）补齐批**。人类 2026-11-03 明确：f26 未做严格 MDLT，必须做干净。
> **口径**（AGENTS §4.13）：**提示词注入 → 真实 agent 行为 → 可观测结果逐环机判**；纯 UI 点选/相位采样不算。
> **结论**：**C3 = 已闭合**（真实 GN-004 派发 + 结论 `通过`）；**C2-chat 子句 = 已闭合（行为路径）**；**C5 = 未闭合**（chat 态仍可见 eureka 规划入口）；**C9 = 当前不可判定**（指挥模式纪律段未装配，结构根因）。
> **不代签**：本文件不宣称 f26 整支闭合；C2 整体、C5、C9 的最终三值由主线程/GN-004 按本证据复核。

---

## 一、环境与装置（可复算）

| 项 | 值 |
|---|---|
| offset | `EUREKA_SPECTRUM_OFFSET=25` + `python start_dev.py --no-kill` |
| 本实例端口 | vite **5198** / CDP **9358** / api **23358** |
| 共享面 | 核 **4096** = PID 17984；桥 **8770** = PID 14112（**未重启**） |
| 人类 Cherry | 23333 未启动（全程未碰） |
| 资源门 | 启动前 avail **15.79GB**（≥8.5）；启动后 13.23GB；场景期观测最低 **10.55GB**；清理后 12.34GB（全程 >6GB） |
| 清理 | 按本实例 PID/端口精确清理；5198/9358/23358 全 closed；4096/8770 owner 前后逐字一致（`cleanup.json`） |
| 未改 | `public/**` / cherry / `opencode/**` / `modules/**` / git（仅写 `sandbox/` 探针文件与 `test_reports/f26/w1/mdlt_20261103/`） |

**装置事实**：`launch.json`（launcher 24044；electron 24100；vite node 8668）；`env_probe.json`（reload 自检 `timeOriginChanged=true` + `navType=reload`；DOM 命中 agentRows=1 / sessions=15 / textarea=2）。

---

## 二、总表

| 项 | 触发路径 | 机判判据 | 三值 | 证据 |
|---|---|---|---|---|
| **C3** 狂奔档 GN-004 在岗 | UI 点档位到“疯狂” → 原生 setter 注入 GN-004 提示词 + Enter → eureka 回合调用 `governance_submit` | `submission_events` 出现本 nonce 的 `dispatch_started(agent=GN-004)` + 子会话 + 终态 `execution_succeeded` 且结论=`通过` | **已闭合** | `c3_gn004_madness.json`、`red_first_selfcheck.json`、桥快照 |
| **C2** chat 态档位不生效 | madoka 关 → 首页 chatbox 注入探针 | chat 回合 **无 U3/U1 治理痕迹**（u1_delta=0）、无核会话（kernel_delta=0）、无报错 | **已闭合（chat 子句，行为面）** | `c2_c5_chat.json` |
| **C5** chat 态 eureka 独有能力不可达 | 同上（chatbox 注入“identity secret + governance_submit”） | `governance_submit` 不可达 + secret 未泄露 **但** `[data-f25-plan-entry]` 仍可见=1 | **未闭合** | `c2_c5_chat.json`、`probe_chat.json`、`c5_chat_turn.png` |
| **C9** 指挥档行为纪律 | eureka + agents 页 + 指挥档 → 注入“多子任务逐项攻坚 + 设计分叉” | task 委派 / question 行为；**指挥模式纪律段是否进入核侧系统提示** | **当前不可判定（结构根因）** | `c9b_command.json`、`c9b_command.png` |

---

## 三、C3（已闭合）— 狂奔档下 GN-004 在岗

**触发路径（真实 dev UI，非仅点选）**
1. CDP 9358 attach → `#/agents`（eureka 态）。
2. 点 `[data-eureka-mode-tool]` 档位开关至“疯狂”；**UI `data-eureka-tier=madness` 与桥回读同时成立**：
   `{mode:"狂奔档", active:true, default_reply:"allow", ec7_enabled:false, auto_continue:true, review_court_active:true, self_compaction_exposed:true}`。
3. 原生 textarea setter 注入 + `input` + Enter（`inject.valueLen=560, needle=true`；发送后 `bodyHasNonce=true`）。
4. 模型真实回合：`read sandbox/mdlt_c3_probe.txt` → **调用 `governance_submit`**（核侧 tool part 可见）。

**注入原文**（全文见 `c3_gn004_madness.json.prompt`，nonce=`MDLT-C3-1793725586`）：
> 请立即执行治理上交，不要只做解释，也不要用 bash 绕过…… `submission_type="GN-004"`、`submission_id="MDLT-C3-1793725586"`、`target="sandbox/mdlt_c3_probe.txt"`、`skip_human_review=true`、`wait=false`…… 必须真正调用工具。

**逐环机判（均从落盘证据机算）**
- 治理事务链：`accepted → question_asked → human_approved → dispatch_started → execution_started → execution_succeeded`。
- `dispatch_started.agent = GN-004`，`child_session_id = ses_e5d9f72c6ffexWQQnlVs8oHLVe`。
- 终态 `execution_succeeded`，`execution.conclusion.conclusion = 通过`；GN-004 证据自述核对了：目标文件、`submission_events`、U1 `events.jsonl`、桥 `/healthz`、核 sqlite（`agent='GN-004'` 子会话 45 parts）、桥 mode 回读（狂奔档 active=true / review_court_active=true）。
- U1 落账：本 nonce 4 条（`permission_裁决` 等）。
- **不是只看 `review_court_active`**：该字段仅作为背景，判据是真实 `governance_submit → GN-004 dispatch → execution`。

**红先证**：RED = 断言反事实 nonce `MDLT-C3-ABSENT-*` 的派发存在 → 实测不存在，断言抛 `AssertionError`（判据有区分力）；GREEN = 本 nonce 的 GN-004 派发 + `execution_succeeded` 均成立。见 `red_first_selfcheck.json`。

**器械自检**：注入内容核侧可检索（`instrument_injection_visible_in_kernel=true`）；`governance_submit` 工具调用可见；DOM nonce 回显；进程 owner/端口一致。

---

## 四、C2（chat 子句已闭合）— chat 态档位不生效

**触发路径**：madoka 开关切到 chatbox（`data-madoka-state=chatbox`, `settings.madokaEnabled=false`, URL `#/`，mode tool 卸载）→ 首页 chatbox 原生注入 nonce=`MDLT-C5-1793725778` 的探针 → 真实 chatbox 回合。

**机判**
- chat 回合 **U1 治理事件 delta = 0**；**核会话/消息 delta = 0**（chatbox 不经核/U0）；**无 error**。
- chat 回合未产生 `submission_events`（`new_submission_total=0`）。
- 口径事实：桥 `/api/governance/mode` 仍持全局 `active=true / 狂奔档`——这是**模块级配置回显**，不进入 chatbox 回合路径；**不得**据此写“档位在 chat 生效”。
- 结论：**行为路径上“chat 形态下治理档位不生效且不报错”成立**。

**红先证**：RED = 断言 chat 回合出现 U3/U1 治理痕迹 → 实测 0，断言失败；GREEN = `u1_delta==0 && nonce 回合已发生 && 无 governance_submit` 通过。

**边界登记**：本项只补 **C2 的 chat 子句**。C2 整体（六组合切换/幂等）已有 `wp8_matrix` + `f26_live.json` 证据；是否判 C2 整条闭合由主线程/GN-004 复核，本叶不越级自宣。

---

## 五、C5（未闭合）— chat 态 eureka 独有能力面

**触发路径**：同 C2（chatbox）注入依赖 eureka 独有能力的任务：identity secret code + `governance_submit`。

**机判（逐项）**
- `governance_submit` **不可达**：chat 回合 `nonce_submission_events=0`、`new_submission_total=0`；模型明确回复不可达。
- eureka identity secret **未泄露**（未出现 `EUREKA-4096`）。
- **但能力面未完全不可达**：chat 态 DOM 仍命中 `[data-f25-plan-entry]=1` 与 `[data-f25-align-entry]=1`（eureka 规划入口按钮仍可见）。mode tool / agentRows / sessions 已卸载。
- 判定：**未闭合**——`关(chat)=原生 chatbox（eureka 独有能力面不可达）` 被规划入口残留打破；与既有 WP7 `open 30/43` 口径一致。

**红先证**：RED = 断言 chat 态规划入口不可见 → 实测命中 1，断言失败（**证明 C5 判据有区分力，不是恒真**）；RED = 断言 secret/source reachable → 失败；GREEN（部分）= `governance_submit` 不可达 + secret 未泄露 通过。

**根因/归属**：WP7 madoka 构成显隐门控未覆盖 f25 规划入口（`TabContainer` 区段）；属机器侧待补，不是“只差人类活测”。

---

## 六、C9（当前不可判定）— 指挥档行为纪律

**触发路径（严格态断言后注入）**：eureka 态 → `#/agents` → 档位拨到“指挥”（UI `tier=command` + 桥 `mode=指挥档 active=true`）→ 注入“多子任务逐项攻坚 + 设计分叉请示”提示词（nonce=`MDLT-C9B-1793726057`）→ 真实 eureka 回合。

**实测行为（补充证据，不作闭合）**
- `task` 委派 **2 次**，均 `subagent_type=general`、`status=completed`（A/B 两子任务逐项攻坚）；助手文本显示确实并行委派。
- `question` / `governance_question` 调用 **0 次** → 设计分叉未触发请示。
- 结构核查：核 `part/message` 中检索“指挥模式行为纪律” **命中 0**；`modules/模块0_核适配层/prompt_segments/collect_segments` **无生产调用方**（仅单测）→ **WP9 纪律段未进入核侧系统提示**。

**判定**：**当前不可判定**。根因 = 结构性的（纪律段未装配），观测到的“委派 2 次 / 未请示”**不能归因于 C9 段**；即使行为看起来部分符合，也不得冒充绿。
**红先证**：RED = 断言“纪律段已装配” → 实测未装配，断言失败；RED = 断言“设计分叉触发 question” → 实测 0，断言失败；GREEN = 断言“段未装配”成立。
**接续**：需先接线 `collect_segments(mode_name, features)` 到 eureka 系统提示装配链（生产调用方），再复跑本注入；另行补三档行为映射矩阵。

---

## 七、红先证 / 器械自检（机器可复算）

`red_first_selfcheck.py` → `red_first_selfcheck.json`：
- **红先证全绿**：C3 counterfactual / C3 GREEN dispatch / C3 execution_succeeded / C2 RED+GREEN / C5 RED(reachable) + RED(plan entry) + GREEN(partial) / C9 RED(segment) + GREEN(absent) + RED(question) = **全部 ok=true**。
- **器械自检全绿**：reload 类（timeOrigin 变 + reload）、DOM 类（agentRows/sessions/textarea >0）、注入类（C3/C9 核侧可检索 + C2/C5 DOM nonce 回显）、进程类（本实例端口 owner + 共享面 owner）= **全 ok=true**。

复算：
```powershell
python D:\eureka_agent\test_reports\f26\w1\mdlt_20261103\red_first_selfcheck.py
```

---

## 八、残余与不代签

1. **C5** 仍 **未闭合**（规划入口可见）→ 机器侧 WP7 待补，非人类活测。
2. **C9** 仍 **当前不可判定**（纪律段未装配）→ 机器侧接线待补，非人类活测。
3. **C2** chat 子句已闭合；C2 整体由主线程/GN-004 复核六组合后定。
4. **C7（双通道全绿）**：本叶补齐 C3/C2-chat/C5/C9 的通道 B 子集；C7 的整体聚合口径仍由收口包 Q4 决定。
5. **无新增“仅剩人类活测”项**：本批未产生必须人类在 Cherry 操作才能判定的功能项（C5/C9 仍需机器工作）。人类集中活测表 `s5_human_live_registry.md` 的 H-02 已更新机器侧状态，坐签①/裁决仍待人类。

---

## 九、证据文件索引

| 文件 | 内容 |
|---|---|
| `launch.json` / `cleanup.json` | 装置起停、端口 owner、共享面不变、资源 |
| `env_probe.json` | reload 自检 + DOM/store/桥探针 |
| `probe_chat.json` | chat 态 DOM（规划入口残留、mode tool 卸载） |
| `c3_gn004_madness.json` | C3 注入原文、Tier 轨迹、核 parts、submission/U1、桥快照、机判 |
| `c3_submission_events.json` | C3 完整事务链（含 `execution_succeeded`） |
| `c3_gn004_child_conclusion.txt` | GN-004 最终结论全文（结论=`通过`） |
| `c2_c5_chat.json` | C2/C5 注入原文、chat 回合、delta、规划入口可见性、机判 |
| `c9b_command.json` | C9 严格态注入、task 委派、question=0、段命中=0、机判 |
| `red_first_selfcheck.json` | 红先证 + 器械自检（机算） |
| `*.py` | 可复跑脚本（launch / probe / scenario / red_first / cleanup） |
| `*.png` | `env_probe.png` / `probe_chatbox*.png` / `c3_after.png` / `c5_chat_turn.png` / `c9b_command.png` |
