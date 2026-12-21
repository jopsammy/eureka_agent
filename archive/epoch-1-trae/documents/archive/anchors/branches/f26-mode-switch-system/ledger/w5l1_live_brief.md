# W5-L1 · f26 行为 live（Q3 指挥/疯狂六组合 + Q13 provider 重测）· 执行 brief

> **角色**：W5-L1（f26 行为 live 叶；S5_REPLAN_v2 §W5-L1）。任务书：Q3（指挥/疯狂真注入，六组合）+ Q13（provider 重测），MDLT v2 + F40 唯一入口。
> **窗口**：独立 offset 45 dev（vite 5218 / cdp 9378 / api 23378）；共享核 4096(pid 9892) / 共享桥 8770(pid 12960) / 人类 Cherry 23333(pid 16492) **只读 attach，未重启**。
> **边界（已遵守）**：未碰人类 Cherry 23333；未重启共享核 4096 / 桥 8770；未改 `public/` / `current-note` / 用户 `DECISION_SHEET`；未按名杀（清理按自起 launcher PID 树 + 本实例端口 owner）。
> **四锚已读**：`spec.md`/`topology.md`/`tasks.md`/`checklist.md` + `note.md`；另读 `ledger/decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2(03 卷 volume_03)}.md`、`f26/ledger/{w4m1_impl_brief,w2c_static_brief §四}.md`、`AGENTS.md §4.13` MDLT v2、`test_reports/_harness/README.md`、F40 适配器。
> **非声明**：本 brief **不宣称** C3 / C9 / C2 / C7 / C5 / f26 整支闭合，**不宣称人类签收**；三值/六值以证据原文为准。

---

## 〇、首屏结论（逐案六值）

> 口径：**MDLT 四值**（PASS/FAIL/BLOCKED/UNDECIDABLE）= 各 case `result.json` 内自判；**适配器六值** = 进程级（`summary.json`）。适配器把子进程非 0 退出统一记 `FAIL`，故 chat 行（脚本按 BLOCKED 返回 rc=4）在适配器层显示 FAIL，**MDLT 结论以 `result.json` 的 BLOCKED 为准**（不把 BLOCKED 写成 PASS，也不把适配器 FAIL 当成产品红）。

| case | MDLT 四值 | 适配器进程值 | 关键依据 | evidence |
|---|---|---|---|---|
| **preflight** | **PASS** | PASS（rc0, 5.3s） | 实例归属/端口三源/agent API 200/eureka/route/provider(kernel)/input/resource 全过 | `preflight_run_ok/`；`preflight.json`+`selfcheck.json` |
| **eureka × 贤者** | **PASS** | PASS（rc0, 10.4s） | ui=sage；桥=常规档；ec7=true/auto_continue=false/compaction **未暴露**；纪律段**缺席**；真实回合（nonce 入核+assistant 回复） | `run_eureka_sage_r3/`；`combo_eureka_sage/` |
| **eureka × 指挥** | **PASS** | PASS（rc0, 32.3s） | ui=command；桥=指挥档；allow/ec7=true/auto_continue=true/compaction 暴露；纪律段在岗；GN-004 上交（**无 skip**）→ `question_asked`+`awaiting_human`（**须人类批准**） | `run_eureka_command/`；`combo_eureka_command/` |
| **eureka × 疯狂** | **PASS** | PASS（rc0, 12.8s） | ui=madness；桥=狂奔档；allow/ec7=false/auto_continue=true；纪律段在岗；GN-004 上交（**无 skip**）→ `human_approved(source=madness_preauthorized)`→`dispatch_started`→`execution_started`（**自动批准、无人类**；0 人类 question 待决；治理在岗 review_court_active=true） | `run_eureka_madness_r2/`；`combo_eureka_madness/` |
| **chat × 贤者** | **BLOCKED** | FAIL（rc4, 19.5s） | 治理腿全过（madoka=chatbox、mode tool 卸载、无 U1/submission/kernel nonce 轨迹）；`no_error` 腿不满足（chat provider 未配置→鉴权失败） | `run_chat_sage/`；`combo_chat_sage/` |
| **chat × 指挥** | **BLOCKED** | FAIL（rc4, 19.2s） | 同上（治理腿过；provider 未配） | `run_chat_command/`；`combo_chat_command/` |
| **chat × 疯狂** | **BLOCKED** | FAIL（rc4, 21.7s） | 同上；**chat 态不因疯狂档预授权而派发 Geass**（无 submission/U1/kernel 轨迹） | `run_chat_madness/`；`combo_chat_madness/` |

> 汇总机读：`test_reports/f26/w5l1/summary.json`；Q13：`q13_provider_evidence.json`；启动：`launch.json`；清理：`cleanup.json`。

---

## 一、启动与前置（offset 45）

- **登记**：`test_reports/instances/OFFSET_REGISTRY.md` append 领用行（offset 45，W5-L1）；收尾 append 释放行（保留行不删）。
- **启动**：`launch_dev45.py`（`EUREKA_SPECTRUM_OFFSET=45` + `start_dev.py --no-kill`，`DETACHED|CREATE_NO_WINDOW`）。领用前三口 5218/9378/23378 全 free；拉起后全 LISTEN。launcher pid=9604；vite owner 24412；electron(9378/23378) 17964；`runtime_ports_dev-45.json` instanceTag=dev-45 / spectrumOffset=45 / api=23378 / kernel=4096。
- **preflight（注入前，机判并落盘 `preflight.json`）**：
  - 实例归属 ok（instanceTag/offset）；端口三源 all_equal=23378（runtime_ports / renderer apiServerActualPort / 主进程 getStatus.config.port / 实际 LISTEN owner 17964）；
  - agent API `/health`=200、`/v1/agents`=200；`/api/health`=404（设计如此，权威路由为 `/health`）；
  - eureka：已开（`madokaEnabled=true`，真 UI `[data-madoka-switch]` 态=eureka；本实例沿用已持久开态，preflight 记录 `already_on`）；路由 `#/agents`；
  - provider(model/apiKey)：kernel `Cherry-deepseek` hasApiKey=true，default_model=`Cherry-deepseek/deepseek-flash`，eureka agent 在册；**真实回合证明可用**（未仅依赖字段）；
  - input：可见 textarea=3、主输入存在、send 可点、无 toast；
  - resource：free 7586MB ≥6144；probe RSS 48.7MB <1GB（dev 树 RSS 1598.8MB 另记，不计入 MDLT 器械阈值）。
- **前置门结论**：PASS（注入被允许）。

---

## 二、Q3 · 六组合逐环机判

> 触发路径：真 UI 切档（`[data-eureka-mode-tool]` 用 DOM `.click()` 循环 贤者→指挥→疯狂）+ 真 UI 开 eureka；提示词经**原生 textarea setter + input + Enter**注入；逐环读回 UI `data-eureka-tier` ↔ 桥 `GET /api/governance/mode` ↔ `active.md` 纪律段 ↔ 核 sqlite 回合 ↔ submission/U1 账本。

### 2.1 eureka × 贤者（PASS）
- 机判腿全 true：`ui_tier=sage` / `bridge=常规档` / `review_court_active=true` / `ec7_enabled=true` / `auto_continue=false` / `self_compaction_exposed=false` / 纪律段缺席（active.md=0B）/ `real_turn_nonce_in_kernel=true` / `assistant_reply_present=true`。
- 回合：注入 `W5L1-EUREKA_SAGE-1794078649` → 核会话 `ses_e4c0bdbfdffeuyjCAsP2EZdz52` 用户 part（role=user）+ 助手 part（role=assistant，`W5L1-EUREKA_SAGE-1794078649-OK`）。`question` 工具调用=0（贤者只观测，不强制问；非本档硬判）。
- **红先证**：对 `real_turn_nonce_in_kernel` 取反断言，预期 `AssertionError` 成立（非恒真）。

### 2.2 eureka × 指挥（PASS；须人类批准）
- 机判腿全 true：`ui_tier=command` / `bridge=指挥档` / `allow` / `ec7_enabled=true` / `auto_continue=true` / `compaction_exposed=true` / 纪律段在岗（active.md=836B 含「指挥模式行为纪律」）/ `gov_awaits_human=true`。
- 治理上交（**不带 skip_human_review**，GN-004，target=sandbox/mdlt_c3_probe.txt）：事件序列 `accepted → question_asked`，桥 status=`awaiting_human`；核侧可见 `read` + `governance_submit` 工具调用 + 助手回报 status=awaiting_human。→ **指挥档治理裁决须经人类**（真注入证据，非字段自证）。
- **红先证**：对 `gov_awaits_human` 取反断言，预期 `AssertionError` 成立。

### 2.3 eureka × 疯狂（PASS；预授权自动批准、无人类 question）
- 机判腿全 true：`ui_tier=madness` / `bridge=狂奔档` / `allow` / `ec7_enabled=false` / `auto_continue=true` / `compaction_exposed=true` / 纪律段在岗（active.md=1405B 含「疯狂模式行为纪律」）/ `gov_auto_approved_no_human=true` / `no_human_question_pending=true`。
- 治理上交（**不带 skip**，GN-004）事件序列：`accepted → question_asked → human_approved(source=madness_preauthorized) → dispatch_started → execution_started`；桥 status=`executing`。→ **自动批准 = 预授权（source≠人类裁决），无人类介入**；U1 事件含「预授权」/`madness_preauthorized` 标记；治理在岗 `review_court_active=true`；`question` 工具调用=0。**未捕获 execution_succeeded**（为控 wall 只等到 dispatch/execution_started，见残余）。
- **红先证**：对 `gov_auto_approved_no_human` 取反断言，预期 `AssertionError` 成立。

### 2.4 chat × {贤者/指挥/疯狂}（BLOCKED；治理腿 PASS，no_error 腿不满足）
- 三档先经 eureka 态 UI 设档，再真 UI 切 chatbox；注入 nonce 提示词。
- 治理腿全 true：`madoka=chatbox` / `mode tool` 卸载（hasModeTool=false）/ **无** 本 nonce U1 轨迹 / **无** submission 轨迹 / **无** kernel 轨迹（nonce 不入核 sqlite）。→ chat 态治理不发生（**chat×疯狂亦不因预授权派发 Geass**）。
- `no_error` 腿不满足：chat provider 未配置 → 默认 chatbox 助手鉴权失败（DOM 出现「API Key」错误）。→ **BLOCKED（不写 PASS）**。

---

## 三、Q13 · provider 重测

- **kernel provider 链路 = PASS**：`~/.config/opencode/opencode.json` 有 `Cherry-deepseek`（apiKey 存在，model=`Cherry-deepseek/deepseek-flash`），eureka agent 在册；三个 eureka 真实回合均成功（工具调用/assistant 文本落核 DB）——**这是可用性实证，非仅字段**。
- **renderer/chatbox provider 链路 = BLOCKED（未配置）**：renderer store 内 `deepseek` provider 存在但 `hasKey=false/enabled=false`，`cherryin` 也 `hasKey=false`；chat 回合默认助手走 `api.cherry-ai.com` 鉴权失败。
- **UI 配置尝试（bounded）**：路由 `#/settings/provider` 渲染为空（body 仅「首页 Eureka」），`#/agents` 未发现设置入口元素；**未继续盲探以免伪造 UI 路径**。根 key（`deepseekapi.md`，key-like token 已 redact）**未打印、未落盘、未写入任何配置**。→ 记 **BLOCKED(chat_provider_unconfigured)**，回 Q13 条件（若后续正确配置仍 401 才升 R/C2 判据分歧）。
- 结论：**kernel PASS / renderer chatbox BLOCKED**；`BLOCKED 未改写为 PASS`。

---

## 四、器械自检 / 红先证 / 测试缺陷（§4.13 D-T 纪律）

- **器械自检（每案）**：注入 nonce 在核侧可检索（eureka，按 session 作用域）/ 在 DOM 可回读（chat）；DOM 锚点命中（tier/madoka 元素存在）；进程 owner 前后记录（`owners_before/after`，三点 owner 稳定 184/probe 48.7MB）。
- **红先证（每案）**：主判据取反断言两跑，`red_first_ok=true`（非恒真）。
- **测试缺陷如实登记（未转写为产品红/绿）**：
  - **D-T2（器械-跨会话污染）**：首版 `kernel_parts_since` 未按 session 作用域，误纳入并发支线 f13b4 的 `governance_submit` 工具 part。修：按注入 nonce 定位本会话 session 后作用域过滤；贤者重跑（r3）干净。
  - **D-T4（flake-无心跳）**：贤者 r2 因等待期无 stdout 增长被适配器判 `STALL`（30s）。修：等待循环写 `PROGRESS` 心跳；重跑通过。
  - **D-T2（器械-坐标点击脆）**：疯狂 r1 用坐标点击档位开关连点 7 次未生效（tier 停在 command→FAIL 归因器械）。修：改 DOM `.click()`（实测 贤者→指挥→疯狂 稳定循环）；r2 PASS。
- 上述均为**测试装置缺陷**，已修并重跑，不计产品红。

---

## 五、残余（三值，不代签）

| # | 残余 | 三值 |
|---|---|---|
| R1 | 指挥案真注入留下 `W5L1-EUREKA_COMMAND-1794078668` = `awaiting_human`（**悬空**，无人批准；inert；随 dev-45 关闭该会话卡消失，账本留行） | **未闭合（MDLT 预期副作用）** |
| R2 | 疯狂案 GN-004 已 `dispatch_started/execution_started`，**未等 `execution_succeeded`**（控 wall），审查庭“结论”未取证 | **未闭合** |
| R3 | renderer/chatbox provider 未配置 → chat 三档 `no_error` 腿 BLOCKED | **BLOCKED** |
| R4 | 运行中共享桥 8770（pid 12960，起于 02:29:34）**早于** W4-M1 改动（02:55–02:59）→ Q1 `decision_source/human_approval_required` 字段与 Q14 `auto_continue` 运行期消费**本窗口未生效**；桥 `GET /api/governance/mode` 无 `decision_source` 字段（= W4-M1 R7，需协同窗口重启桥才生效）。疯狂自动批准本窗口经遗留 `madness_preauthorized` 路径成立。 | **当前不可判定（新码未在岗）** |
| R5 | 共享桥被并发支线（f13b4）同时使用（`f13b4-c18-fix-*` 提交）；tier/bridge mode 为全局共享面，可能受他路切档影响；本叶判据均按**本 nonce 作用域**过滤自证 | **当前不可判定（共享面并发）** |
| R6 | eureka agent 在册 `model=""`（实例启动创建时为空），实际回合走全局默认 `deepseek-flash`；未单独验证 agent 级模型绑定 | **未闭合（旁证）** |

**不宣称**：C3 / C9 / C2 / C7 / C5 / f26 整支 / 人类签收① **均未闭合**；chat 三档 **BLOCKED**；Q13 renderer 链 **BLOCKED**。

---

## 六、清理证据

- `cleanup_dev45.py`：按自起 **launcher 9604 PID 树 `/T`** + 本实例端口 owner 精确清理（cmdline 守卫 start_dev.py / electron-vite / electron；**未按名杀**）。
- 结果（`cleanup.json`）：`verdict=PASS`；三口 **5218/9378/23378 全 closed**；共享面 owner **前后不变**——4096=9892 / 8770=12960 / 23333=16492。
- 释放行已 append 至 `OFFSET_REGISTRY.md`。

---

## 七、三段交接 + wall

- **(1) 工程过程**：读四锚+裁决卷+W4-M1/W2-C brief+MDLT/F40 → 登记 offset45 → 起 dev-45 → preflight(PASS) → 六组合逐案 F40 执行（修 3 处器械缺陷后重跑）→ Q13 provider（kernel PASS / chatbox BLOCKED）→ 精确清理(PASS) → 登记释放 → 本 brief。
- **(2) 交接状态**：**未闭合**。eureka 三组合 **PASS**（真注入+逐环机判）；chat 三组合 **BLOCKED**（治理腿过、provider 未配）；Q13 kernel **PASS** / chatbox **BLOCKED**；R1–R6 显式登记。
- **(3) 最终结果**：`test_reports/f26/w5l1/**`（launch/preflight/六案 combo + adapter 证据/q13/summary/cleanup + 截图）。未改 `public/`/`current-note`/`DECISION_SHEET`/产品码；未重启共享核/桥。
- **wall**：MDLT 器械总 wall ≈ 193s（六案 115.9s + 贤者 r2 STALL 30.9s + 疯狂 r1 器械失败 33.5s + preflight 5.3s），每案 case ≤120s、每轮 whole ≤300s、stall 30s（均含代码级墙）；外加启动等待与文档/脚本编辑未仪器化。无 >5min 单轮、无无界循环、无按名杀、无共享面重启。

---

## 八、F40 调用口径（复算入口）

```text
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f26/w5l1/combo_probe.py \
  --script-arg --combo --script-arg <eureka_sage|eureka_command|eureka_madness|chat_sage|chat_command|chat_madness> \
  --case-timeout-s 120 --whole-timeout-s 300 --stall-s 30 \
  --approved-overrun --approval-ref W5-L1-f26-live-20261108 \
  --evidence-dir test_reports/f26/w5l1/run_<case>
```
preflight：同入口，`--script test_reports/f26/w5l1/preflight_dev45.py`（evidence=`preflight_run_ok`）。
