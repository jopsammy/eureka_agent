# f24 · 通道 B 全局 MDLT runbook（B-00）

> **锚位**：f24 支线 Route B · 叶工作包 **B-00**（**串行前置**；B-01..B-05 的逻辑输入，E15）｜交付物 = 本文件 `test_reports/f24/channelB/runbook.md`
> **承载判据**：C-f24-3（通道 B 全局套装）＋ C-f24-6（自检/红先证纪律）。**独立闭合信号**（topology §三 / checklist §2.3 B-00 行）= **触发路径清单（复用既有探针或新增，逐条标来源）＋ 逐环机判判据 ＋ 已知陷阱规避清单**；**复算 = 路径计数 vs 映射表行为类条目**（对照动作在 B-06 执行，本文件给出计数复算命令 §2.6）。
> **上级输入**：R-02 [reuse_index.md](file:///d:/eureka_agent/.trae/specs/f24-dual-channel-suite/ledger/reuse_index.md)（尤其 §五 五组触发路径映射）＋ `AGENTS.md §4.13/§4.14/§4.15/§4.16` ＋ [spec.md](file:///d:/eureka_agent/.trae/specs/f24-dual-channel-suite/spec.md) §6.3/§七红线 ＋ [topology.md](file:///d:/eureka_agent/.trae/specs/f24-dual-channel-suite/topology.md) §八 B-00 brief ＋ [STARTUP.md](file:///d:/eureka_agent/STARTUP.md) ＋ [OFFSET_REGISTRY.md](file:///d:/eureka_agent/test_reports/instances/OFFSET_REGISTRY.md)。
> **日期**：2026-10-17（B-00 时点；实例事实面 = `test_reports/runtime_ports_dev-11.json` @2026-10-17T13:03:42Z，pid 8976）。
> **写面 / 边界**：本工作包**只写本文件**；**不执行 MDLT**（B-01..B-05 后续执行）、**不改探针/测试/配置**；不触 `public/**`、`.trae/rules/**`、`AGENTS.md`、`modules/**`、`opencode/**`；**不覆写各支线 `test_reports/f2N/` 与 f13 证据域**（`.trae/documents/f13-infra-sweep/evidence/**` 只在 P-N2 中做**落点重定向**处理，不写原处）。遇阻塞返回闸门包，不自行 GN-004 / question。
> **命令核实级（诚实性纪律，不得编造）**：`✔` = 脚本头 / 权威文件已逐字核实；`◇` = 按 R-02 索引登记（B-00 时点未逐字读头；**执行前以 `Test-Path` + 读头复核**，复核结果写入该案案卷）；`＋` = 新增缺口（尚不存在，须先产出，见 §2.6）。

---

## 〇、通用约定（逐环判据代号 / 环境前置）

**五环代号**（spec §6.3 逐环链）：`A环`=注入与事件流（提示词到达 + 事件流行与内容）；`B环`=会话状态迁移（回合 loading→done、父子链、promptID 归属）；`C环`=账本/治理（U1 `events.jsonl` / 账本 `submission_events.jsonl` / 核日志 / 核 DB）；`D环`=UI 呈现（DOM / snapshot 结构·计数）；`E环`=导出产物（导出包 / blackbox 对账）。判据形态一律限 **等值 / 计数 / 结构**（禁开放描述）；`—` = 本环不适用。

**环境前置（每个新终端）**：

```powershell
$env:EUREKA_SPECTRUM_OFFSET='11'
$env:EUREKA_INSTANCE_TAG='dev-11'
$env:EUREKA_RUNTIME_PORTS_FILE='d:\eureka_agent\test_reports\runtime_ports_dev-11.json'
$env:PYTHONPATH='d:\eureka_agent\modules'
```

- 一切端口 / 落点**统一经** `test_reports/lib/runtime_ports.py` 解析（`EUREKA_RUNTIME_PORTS_FILE` 或 `EUREKA_SPECTRUM_OFFSET=11` 回退），**禁止硬编码旧口**（5173/9333/23333）；旧 f13 族探针的硬编码适配见 §2.6 **P-N2**。
- 全部命令 cwd = `d:\eureka_agent`（脚本内 `sys.path.insert(0, r"d:\eureka_agent")` 依赖），`m3_run.py` / `wp_run.py` 等标注专属 cwd 者除外。
- LLM 成本已获人类豁免（§4.13 通道与环境事实），注入类常态执行不逐案请示。

---

## 一、实例与环境（offset 11 · 浅隔离）

| 项 | 值 | 来源 / 依据 |
|---|---|---|
| 实例 tag / offset | `dev-11` / `EUREKA_SPECTRUM_OFFSET=11` | `runtime_ports_dev-11.json`（事实面） |
| vite | **5184**（5173+11） | 同上 + `instances/dev-11/userData/IndexedDB/http_127.0.0.1_5184...` 旁证 |
| CDP | **9344**（9333+11）——**只连本实例口** | 同上 |
| API Server | **23344**（23333+11，被占顺延以事实面为准） | 同上 |
| 共享核 | **4096**（attach；全机共享，**不随 offset**） | `runtime_ports_dev-11.json` + §4.15 |
| 共享桥 | **8770**（attach；全机共享，**不随 offset**） | 同上 |
| agents.db（本实例） | `test_reports\instances\dev-11\userData\Data\agents.db`（**实例内**，非 `%APPDATA%`） | 实测枚举（dev-11 userData） |
| Cherry 日志（本实例） | `test_reports\instances\dev-11\userData\logs\app.*.log` | 实测枚举（STARTUP §五「offset 实例日志随之」） |
| 核 DB / U1 / 账本（共享） | `%USERPROFILE%\.local\share\opencode\opencode-dev.db`；`modules\模块1_治理事件日志\data\events.jsonl`；`modules\模块3_控制面闸门\data\submission_events.jsonl` | §4.7 |
| 数据落点 | `test_reports\instances\dev-11\` | OFFSET_REGISTRY（offset 11 行，2026-10-17 20:40 领用） |

**启动 / 重启（如需）**：`$env:EUREKA_SPECTRUM_OFFSET='11'; python d:\eureka_agent\start_dev.py --no-kill`（STARTUP §二多开）。
**清场纪律**：**只按本实例 vite 5184 的 owner / 本实例 PID 树**终止（STARTUP §三多开口径）；**禁止按名清场**（禁 `taskkill /IM node.exe`、禁 `Get-Process node,electron | Stop-Process`）；**禁止单方杀 / 重启共享核 4096 与共享桥 8770**（§4.15：影响全部支线，须 `cross-branch-coordination` + 人类 ack）。

**连通预检（执行任何案前）**：

```powershell
curl.exe -s -m 3 http://127.0.0.1:9344/json/version   # CDP 本实例口
curl.exe -s -m 3 http://127.0.0.1:8770/healthz        # 共享桥（只读体检）
curl.exe -s -m 3 http://127.0.0.1:4096/api/health     # 共享核
```

**装置纪律**：一切 spawn 带无窗旗标（py `creationflags=0x08000000`；node `windowsHide`）；spawn 前空闲内存 ≥6144MB（目标 8192MB）；单次 ≤5min 且脚本内建 deadline + 迭代上限 + 资源阈值断言（§4.16 v32）；全新 userData 渲染面活测先过 `lib/onboarding.py ensure_onboarded()`。

---

## 二、五组触发路径清单（B-01..B-05）

> 来源列标记：【复用】= 复用 R-02 索引既有资产（L-I6）；【新增】= 补缺口（仅 2 条组内路径 + 2 件基础设施薄件，见 §2.6）。逐条含：脚本路径 / 触发命令（核实级）/ 输入提示词或动作 / 逐环机判判据（等值·计数·结构）/ 预计时长（≤5min）/ 证据落点 `test_reports/f24/channelB/<组>/`。
> 组内各案**串行执行**（共享 CDP 单点 + 核/桥为全机共享面）；每案独立完整跑「器械自检 → 红先证 → 判据」后闭合，再进下一案（B-04 故障类强制一案恢复全绿再进下一案）。

### 2.1 B-01 黄金路径（CS-01/02/03/19）

组链路：`A 注入 → B 回合 done → C 账本（视案）→ D UI → E 导出`。注入母本 = `bb_fire_session_20260921.py` / `f13_b3_lib`（受控 textarea 原生 setter + `input` + `Enter`）。

| ID | 来源 | 脚本路径 | 触发命令（核实级） | 输入 / 动作 | 逐环机判判据（等值/计数/结构） | 时长 | 落点 |
|---|---|---|---|---|---|---|---|
| **B01-G01** | 〔复用〕 | `test_reports/f13_b3_case1_todo_v3.py` | `python test_reports/f13_b3_case1_todo_v3.py run1`（✔ R-02 范式 `run1\|run2`；`run2` 为二次复核） | 脚本内建提示词（todo/面板路径） | A:注入 marker 核侧可检索 ∥ B:回合 done ∥ D:TodoWrite 面板条目计数 = 核 part 计数 ∥ C/E:— | ≤5min（估 2–4） | `channelB/golden/B01-G01/` |
| **B01-G02** | 〔复用〕 | `test_reports/f13_b3_case2_multiturn_v3.py` | `python test_reports/f13_b3_case2_multiturn_v3.py run1`（✔ 同范式） | 脚本内建（多轮） | A:两轮 marker ≥2 ∥ B:第二轮 done ∥ D:消息行计数 = 核 message 计数 ∥ — | ≤5min（估 2–4） | `channelB/golden/B01-G02/` |
| **B01-G03** | 〔复用〕 | `test_reports/f13_b3_case3_tools.py` | `python test_reports/f13_b3_case3_tools.py`（◇ 参数按脚本头） | 脚本内建（工具调用） | A:工具调用 part ≥1 ∥ B:done ∥ D:工具卡行 = tip 计数 ∥ — | ≤5min（估 2–4） | `channelB/golden/B01-G03/` |
| **B01-G04** | 〔复用〕 | `test_reports/f13_b3_case11_edit_v3.py`、`f13_b3_case12_applypatch_v3.py`、`f13_b3_case13_webfetch_v3.py` | `python test_reports/f13_b3_case11_edit_v3.py`（◇；三案同范式分别跑） | 脚本内建（edit / applypatch / webfetch） | A:对应工具 part ≥1 ∥ B:done ∥ C:edit/applypatch 案核日志评估行（action.action）与预期一致 ∥ D:文件卡呈现 | 每案 ≤5min（估 2–4） | `channelB/golden/B01-G04/` |
| **B01-G05** | 〔复用〕 | `test_reports/f13_b3_case7_tri_diff_v3.py` | `python test_reports/f13_b3_case7_tri_diff_v3.py run1`（✔ 同范式） | 脚本内建 | A:注入 ∥ B:done ∥ C:三方 diff（核 DB part / U1 / DOM）归零（等值） ∥ D:— | ≤5min（估 2–4） | `channelB/golden/B01-G05/` |
| **B01-G06** | 〔复用〕 | `test_reports/f13_b3_case9_golden_v3.py` | `python test_reports/f13_b3_case9_golden_v3.py run1`（✔ 同范式） | 脚本内建（黄金路径总对账） | 全环（A→E）逐环断言，全绿 | ≤5min（估 3–5） | `channelB/golden/B01-G06/` |
| **B01-G07** | 〔复用〕 | `test_reports/f13_t9n_e29a_live_export.py`、`f13_t9n_e29b_live.py` | `python test_reports/f13_t9n_e29a_live_export.py`（◇ 参数按脚本头；e29b 同族） | 脚本内建（导出触发） | E:导出包五腿一致性（SSE/核 DB/DOM/账本/导出）等值 ∥ A/B 至少各 1 断言 | ≤5min（估 2–4） | `channelB/golden/B01-G07/` |
| **B01-G08** | 〔复用〕 | `test_reports/f21/r15/m3/m3_run.py`（R-02「最强复用」） | cwd=`test_reports/f21/r15/m3`；`python m3_run.py --tag main --enter-cherry <cherry会话id> --expect-kernel <核会话id>`（✔ 脚本头 usage；**`<id>` 为运行期真实参数**，B-07 以本实例现况代入） | 只读对账（核 DB→store→DOM 三层） | D:六族断言全绿（渲染正确性）；器械自检 5 项 ∥ 内建 deadline 240s | ≤5min（内建 240s） | `channelB/golden/B01-G08/` |
| **B01-G09** | 〔复用〕 | `test_reports/bb6_live5_20260922.py`（R-02「防御式终版，复跑首选」） | `python test_reports/bb6_live5_20260922.py`（◇ 参数按脚本头） | UI 级四项（IDE 开关 diff / 会话序对账 / 委派区 / 子会话进出返回） | D:三重判据 / 单调性（结构+计数） | ≤5min（估 1–3） | `channelB/golden/B01-G09/` |

### 2.2 B-02 治理链（CS-04~CS-11）

组链路：`A 注入治理触发 → C 核日志/账本/U1 四源差分 → D 请示卡/状态条 DOM → B 裁决后回合推进 →（导出不适用）`。器械底座 = `f13_b4_lib`（四源差分）+ `f13_b4b_lib`（信封 submit/reply）。

| ID | 来源 | 脚本路径 | 触发命令（核实级） | 输入 / 动作 | 逐环机判判据（等值/计数/结构） | 时长 | 落点 |
|---|---|---|---|---|---|---|---|
| **B02-V01** | 〔复用〕 | `test_reports/f13_b4_case15_public.py`（+`case16_anchors.py`/`case17_4c4d.py`） | `python test_reports/f13_b4_case15_public.py`（◇） | 脚本内建（public 保护 / 锚点 / 4c4d） | C:deny 落账（source=规则引擎）+ 目标文件 MD5 不变 + 无 ask（§4.7.2 判据） | ≤5min（估 2–4） | `channelB/governance/B02-V01/` |
| **B02-V02** | 〔复用〕 | `test_reports/f13_b4_case18_ask.py` | `python test_reports/f13_b4_case18_ask.py`（✔ 脚本头：内建提示词发起 contract 型上交 wait=false；round 参数按脚本头复核） | eureka 提示词发起 `governance_submit`（内建随机 sub_id） | A:注入 ∥ C:账本 accepted → question_asked 段序 ∥ D:请示卡 DOM（u6 锚点命中 >0） ∥ B:受理态回传 | ≤5min（估 2–4） | `channelB/governance/B02-V02/` |
| **B02-V03** | 〔复用〕 | `test_reports/f13_b4_case19_approve.py`（+`approve2`/`approve3`） | `python test_reports/f13_b4_case19_approve.py`（◇） | 上交后 humans 裁决批准 | C:链段序 accepted→question_asked→human_approved→dispatch/execution*（结构断言） ∥ B:回合推进 done | ≤5min（估 2–4） | `channelB/governance/B02-V03/` |
| **B02-V04** | 〔复用〕 | `test_reports/f13_b4_case20_threetype.py` | `python test_reports/f13_b4_case20_threetype.py`（◇） | 三型上交（contract/anchor/GN-004） | C:三型 run 各自落账口径正确（计数=3 型） ∥ D:呈现面三类（结构） | ≤5min（估 3–5） | `channelB/governance/B02-V04/` |
| **B02-V05** | 〔复用〕 | `test_reports/f13_b4_case21_reject.py`（+`case19_reject.py`） | `python test_reports/f13_b4_case21_reject.py`（◇） | 裁决拒绝 | C:链恰三段 [accepted, question_asked, human_rejected]（等值·集合） ∥ B:挂起解除 | ≤5min（估 2–4） | `channelB/governance/B02-V05/` |
| **B02-V06** | 〔复用〕 | `test_reports/f13_b4_case22_homura.py` | `python test_reports/f13_b4_case22_homura.py`（◇） | anchor 型上交（Homura 执行） | C:Homura 写锚 + 无下发不写（台账口径） ∥ D:锚点文件结构存在 | ≤5min（估 2–4） | `channelB/governance/B02-V06/` |
| **B02-V07** | 〔复用〕 | `test_reports/f13_b4_case23_gn004.py` | `python test_reports/f13_b4_case23_gn004.py`（◇） | GN-004 型上交 | C:gn004 子会话拉起 + conclusion 落账 ∥ B:子会话终态 | ≤5min（估 3–5） | `channelB/governance/B02-V07/` |
| **B02-V08** | 〔复用〕 | `test_reports/f13_b4_case24_geass.py` | `python test_reports/f13_b4_case24_geass.py`（◇） | contract 型上交（Geass 执行） | C:public 契约写入路径与 s0601 口径一致（结构） ∥ C:非授权写入被拒（MD5 不变） | ≤5min（估 2–4） | `channelB/governance/B02-V08/` |
| **B02-V09** | 〔复用〕 | `test_reports/f13_t9k_live_b1.py` | `python test_reports/f13_t9k_live_b1.py`（◇ 参数按脚本头） | E22 advisory 真链路三类呈现 | D:`data-submission-kind` 三类命中（计数=3） ∥ C:账本同口径 | ≤5min（估 2–4） | `channelB/governance/B02-V09/` |
| **B02-V10** | 〔复用〕 | `test_reports/f13_t9n_e27_live.py` | `python test_reports/f13_t9n_e27_live.py`（◇） | 模型工具链 | A:工具链事件序列结构 ∥ C:核日志对应行 | ≤5min（估 2–4） | `channelB/governance/B02-V10/` |
| **B02-V11** | 〔复用〕 | `test_reports/f23/live/e5b3/mdlt_question_chain.py` | `python test_reports/f23/live/e5b3/mdlt_question_chain.py`（◇ 参数按脚本头） | 核原生 question 全链（核直连 API 级） | C:SSE `question.asked` → parts callID 等值 → reply/reject 链 ∥ 红参照（旧桥）在案 | ≤5min（估 2–4） | `channelB/governance/B02-V11/` |
| **B02-V12** | 〔复用〕 | `test_reports/f23/live/scripts/g1b.py` | `python -u test_reports/f23/live/scripts/g1b.py`（◇ 参数按脚本头） | GN-004 审查行为 + 识破假闭合（对抗） | C/D:名册机判（对端声称 vs 证据交叉） | ≤5min（估 2–4） | `channelB/governance/B02-V12/` |
| **B02-V13** | 〔复用〕 | `test_reports/f23/live/scripts/g23_batch.py`、`r23_batch.py`、`gts_matrix.py` | `python -u test_reports/f23/live/scripts/g23_batch.py`（◇；r23/gts 同族分别跑） | Geass 越界 + Homura 无下发不写 / 检查点秩序 + 治理 subagent 拉起矩阵 | C:越界拒绝落账 / 不写锚 / 矩阵命名一致（结构） | 每案 ≤5min（估 2–4） | `channelB/governance/B02-V13/` |
| **B02-V14** | 〔复用〕 | `test_reports/f13_d8_allow.py` | `python test_reports/f13_d8_allow.py`（◇） | 放行面（todowrite 放行复验） | C:核日志 action.action=allow + 无 ask ∥ 行为链完成 | ≤5min（估 1–3） | `channelB/governance/B02-V14/` |

### 2.3 B-03 并发/委派（CS-12~CS-16 + CS-19-a）

组链路：`A 注入委派触发 → B 父子链/parentID → C 核 ask/reply + 三方对账（核∪DB∪DOM）→ D 委派区/子视图 →（导出视案）`。器械底座 = `f13_b5_lib`（三方对账）+ `f13_b5c_lib`（直投/reload/async）+ `f19_live/e8nest_construct.py`（嵌套）。

| ID | 来源 | 脚本路径 | 触发命令（核实级） | 输入 / 动作 | 逐环机判判据（等值/计数/结构） | 时长 | 落点 |
|---|---|---|---|---|---|---|---|
| **B03-D01** | 〔复用〕 | `test_reports/f13_b5_case25.py` | `python test_reports/f13_b5_case25.py run2`（✔ 脚本头用法；`--rescue per_xxx` 为救活模式） | 桥接 prompt 注入 task 委派（内建提示词）→ 等核 ask(permission=task) → 批准 | C:核子会话/DB 登记 t0 差分 ≥1 + 账本同源（等值·计数） ∥ B:父回合 done + 回传 ∥ D:委派区条目 | ≤5min（估 2–4） | `channelB/delegation/B03-D01/` |
| **B03-D02** | 〔复用〕 | `test_reports/f13_b5_case26.py`（+`case26_reload`/`case26_overlay`/`case26_probe`） | `python test_reports/f13_b5_case26.py`（◇ 参数按脚本头） | 单层委派滚动修复案 | B:子会话状态不覆盖父 ∥ D:overlay/reload 后呈现一致（结构） | ≤5min（估 2–4） | `channelB/delegation/B03-D02/` |
| **B03-D03** | 〔复用〕 | `test_reports/f13_b5_case27.py`、`case28.py`、`case29.py`（+`case29_dexie.py`） | `python test_reports/f13_b5_case27.py`（◇；三案分别跑） | 委派重喂/状态条/Dexie 块差分（u6 锚点见 `f13_b5c_lib` 头） | C:badge 差分口径 ∥ D:`u6-awaiting-human`/`u6-question-card-list` 锚点计数 | 每案 ≤5min（估 2–4） | `channelB/delegation/B03-D03/` |
| **B03-D04** | 〔复用〕 | `test_reports/f13_b5_case33.py`、`case34.py` | `python test_reports/f13_b5_case33.py`（◇；与 case34 分别跑） | 并发委派 | B:children 计数 + parentID 链（结构） ∥ C:请求归属不串台（集合零串扰） | 每案 ≤5min（估 2–4） | `channelB/delegation/B03-D04/` |
| **B03-D05** | 〔复用〕 | `test_reports/f13_b5_case35.py`、`case36.py`、`case37.py` | `python test_reports/f13_b5_case35.py`（◇；三案分别跑） | 异步长挂 / 二次召回 | B:长挂态可观测 + 恢复推进 ∥ D:awaiting 状态机迁移（结构） | 每案 ≤5min（估 3–5） | `channelB/delegation/B03-D05/` |
| **B03-D06** | 〔复用〕 | `test_reports/f19_live/e8nest_construct.py` | `python test_reports/f19_live/e8nest_construct.py`（✔ 脚本头；**自窗口 540s 超 5min 上限 → 须经 P-N2 外层 300s 强杀收口，或拆重试轮**） | 注入两级委派提示词（内建 needle `NEEDLE-E8NEST-L2`） | C:parentID 链 主→L1→L2 + needle 核侧可检索（结构·等值） ∥ B:三层终态 completed ∥ 器械自检 S1~S9（含零进程操作） | ≤5min（经 P-N2 护栏强制） | `channelB/delegation/B03-D06/` |
| **B03-D07** | 〔复用〕 | `test_reports/f13_t9mdlt_e18_subview.py`、`f13_t9mdlt_e19_b1b2.py` | `python test_reports/f13_t9mdlt_e18_subview.py`（◇；e19 同族） | 子会话视图 / 委派区进入与返回 | D:只读视图锚点/返回按钮可达（计数>0）∥ B:子会话进出后父态一致 | ≤5min（估 2–4） | `channelB/delegation/B03-D07/` |
| **B03-D08** | 〔复用〕 | `test_reports/f21/live/rverifyB/r1b_inject.py` + `r1b_case.py` + `r1b_poll.py`（`rb_common.py` 共享库） | `python test_reports/f21/live/rverifyB/r1b_case.py`（◇ 分阶段：inject → poll → case；按 rg 脚本头复核阶段参数） | trusted 键入两次独立 bash 调用（多终端标签页 obs⑩） | D:逐 tab buffer 结构/计数 + 最大化幂等 ∥ 自检 5 项（R-02「最新范式强复用」） | ≤5min（估 3–5） | `channelB/delegation/B03-D08/` |
| **B03-D09** | 〔复用〕 | `test_reports/f19_live/f19_case1_false_failure.py`、`f19_case2_stuck_delegating.py`、`f19_case3_duplicate_render.py`、`f19_case4_empty_session.py` | `python test_reports/f19_live/f19_case1_false_failure.py`（◇；四案分别跑） | 委派四案例（假失败/悬置/重复渲染/空会话） | 三值结论 + 核态覆盖（结构） ∥ D:对应呈现 | 每案 ≤5min（估 2–4） | `channelB/delegation/B03-D09/` |
| **B03-D10** | 〔复用〕 | `test_reports/f13_t9n_e28_live.py` | `python test_reports/f13_t9n_e28_live.py`（◇） | 补发（E28 族） | B:补发后回合推进 ∥ D:呈现补发态（结构） | ≤5min（估 2–4） | `channelB/delegation/B03-D10/` |
| **B03-D11** | 〔复用〕 | `test_reports/f20_live/b6/w4prime/wp_run.py` | cwd=`test_reports/f20_live/b6/w4prime`；`python wp_run.py --kind E2 --n-busy 6`（✔ R-02 触发方式） | 场景构造器（E1~E4 / n-busy / n-flood / depth） | 场景波形（结构）+ 被测系统行为链一致 ∥ 受 §4.16 资源护栏 | ≤5min（估 2–4） | `channelB/delegation/B03-D11/` |

### 2.4 B-04 故障/破坏（CS-18 + 故障注入 + 幂等三方对账）

> 🔴 **安全边界（本组强制）**：**共享核 4096 / 共享桥 8770 不可单方杀、不可单方重启**（§4.15；重启=影响全部支线，须 `cross-branch-coordination` + 人类 ack）。**只允许对「自起私有进程 / 私有桥」注入**：① 自管私有桥（`f17_r3` 自管桥 8775 模式——零触共享桥）；② 自起私有实例 / 自管双实例（`sb8_l3_e2e` killB —— **执行前须读头确认其自起并自管 PID 树**，若依赖既有实例则改判「当前不可判定」并登记）；③ 客户端侧断连 / 超时（不杀进程）；④ 桥容量 / backlog 饱和类（服务器端观测 + 受控压测，§4.15 护栏 ≤256 并发 + 超时必关）。**凡「杀共享核/桥」类案（F-10/F-11）默认判「当前不可判定」并登记**，仅可转 SI 私有核/桥（24096/28770 段）或经协调授权后另行执行。
> 组链路：`A 注入/故障动作 → B 系统态（失败关闭非静默挂起）→ C 恢复后三方对账（核∪DB∪环）→ D 活性/降级呈现`。

| ID | 来源 | 脚本路径 | 触发命令（核实级） | 输入 / 动作 | 逐环机判判据（等值/计数/结构） | 时长 | 落点 |
|---|---|---|---|---|---|---|---|
| **B04-F01** | 〔复用〕 | `test_reports/f20_live/wave/w1_l1_cascade.py` | `python test_reports/f20_live/wave/w1_l1_cascade.py`（◇） | 停止语义 L1 级联 | B:状态机迁移（结构）∥ D:姿态呈现 ∥ C:持久化一致 | ≤5min（估 3–5） | `channelB/fault/B04-F01/` |
| **B04-F02** | 〔复用〕 | `test_reports/f20_live/wave/w2_l2_failclose.py` | `python test_reports/f20_live/wave/w2_l2_failclose.py`（◇） | 停止语义 L2 失败关闭 | B:失败关闭（非静默挂起）∥ D:失败态呈现 | ≤5min（估 3–5） | `channelB/fault/B04-F02/` |
| **B04-F03** | 〔复用〕 | `test_reports/f20_live/wave/w4_l3_govstop.py`、`w4b_l3b_redo.py` | `python test_reports/f20_live/wave/w4_l3_govstop.py`（◇；w4b 分别跑） | 治理停止 / 重做 | C:治理链停止落账 ∥ B:挂起解除/重做推进 | 每案 ≤5min（估 3–5） | `channelB/fault/B04-F03/` |
| **B04-F04** | 〔复用〕 | `test_reports/f20_live/wave/w3_l4_taskstop.py`、`w4c_terminal_shortcircuit.py` | `python test_reports/f20_live/wave/w3_l4_taskstop.py`（◇；w4c 分别跑） | 任务停止 / 终端短路 | B:任务态终止 + 终端短路（结构） | 每案 ≤5min（估 3–5） | `channelB/fault/B04-F04/` |
| **B04-F05** | 〔复用〕 | `test_reports/f20_live/wave/w5_l5_abortpersist.py` | `python test_reports/f20_live/wave/w5_l5_abortpersist.py`（◇） | 中止持久化 | C:中止态持久化（重载后等值）∥ B:收敛 | ≤5min（估 3–5） | `channelB/fault/B04-F05/` |
| **B04-F06** | 〔复用〕 | `test_reports/f20_live/wave/w8_sse_watch.py` | `python test_reports/f20_live/wave/w8_sse_watch.py`（◇） | SSE 观察（静默/断流判别） | A:SSE 行活性（计数/波形口径） | ≤5min（估 2–4） | `channelB/fault/B04-F06/` |
| **B04-F07** | 〔复用〕 | `test_reports/f13_b6_case38.py`~`case44.py`、`f13_b6c_case45.py`~`case49.py`（+recalc/attrib 件） | `python test_reports/f13_b6_case38.py`（◇；各案分别跑） | IDE 呈现 / CS-18 类案族 | D:结构/计数（各案内建）∥ 部分案含证据三级 | 每案 ≤5min（估 2–4） | `channelB/fault/B04-F07/` |
| **B04-F08** | 〔复用〕 | `test_reports/f17_r3/f17_r3_run_arm.py`（X 臂 kill 注入**自管桥 8775**；Y 臂翻涌） | `python test_reports/f17_r3/f17_r3_run_arm.py`（◇ 参数按脚本头；R-02 注：自管桥 8775，**零触共享桥**） | 私有桥 kill 注入 + 恢复 | B:收敛 vs 悬挂（结构）∥ 进程类自检：8775 owner=自起 PID | ≤5min（估 2–4） | `channelB/fault/B04-F08/` |
| **B04-F09** | 〔复用〕 | `test_reports/sb8_l3_e2e/e2e_probe.py` | `python test_reports/sb8_l3_e2e/e2e_probe.py killB`（✔ R-02 子命令；**前置：读头确认自起双实例**） | 双实例端到端 + kill 实例 B | B:kill 后 A 不受扰（端口矩阵/SSE 结构）∥ 进程类自检（B 口 owner 消失、A 口不变） | ≤5min（估 2–4） | `channelB/fault/B04-F09/` |
| **B04-F10** | 〔复用·受限〕 | `test_reports/f13_t9h_b1_run.py`（kill 桥 8770 → guardian 自愈） | `python test_reports/f13_t9h_b1_run.py --phase main`（✔ 脚本头复算行） | **kill 共享桥 8770** | ⚠️ **共享面受限**：对本实例默认判**「当前不可判定」并登记**；仅 SI 私有桥或协调授权后执行。判据（授权后）：guardian respawn_ok + `/healthz` pid/startedAt 变更 + blackbox BRG 回 ACTIVE | （受限）授权后 ≤5min | `channelB/fault/B04-F10/` |
| **B04-F11** | 〔复用·受限〕 | `test_reports/f13_b6a_case50.py`（+`case51`~`case53` 族） | `python test_reports/f13_b6a_case50.py`（✔ 脚本头复算行） | **杀核 4096**（回合中）→ 规程复起 | ⚠️ **共享面受限**：对本实例默认判**「当前不可判定」并登记**；仅 SI 私有核或协调授权后执行。判据（授权后）：R1 核 health / R2 会话真值与核 DB 一致 / R3 无未归因分叉 / R4 reload 一致 / R5 三态分辨 | （受限）授权后 ≤5min | `channelB/fault/B04-F11/` |
| **B04-F12** | 〔复用〕 | `test_reports/f21/r10/w10_5/scripts/probe_backlog_saturation.py`、`probe_client_diff.py`、`counterfactual_w10_5.py` | `python test_reports/f21/r10/w10_5/scripts/probe_backlog_saturation.py`（◇；三件分别跑） | 桥 backlog 饱和 / 客户端分型 / 反事实 | C:桥 `/healthz bridgeCounters` 增量（accepted/rejected/queueDepth，计数）∥ 护栏：≤256 并发、超时必关、RSS<1GB、avail≥6GB | ≤5min（估 2–4） | `channelB/fault/B04-F12/` |
| **B04-F13** | 〔复用·待核〕 | `test_reports/u4b_batch1/batch1_controller.py` | `python test_reports/u4b_batch1/batch1_controller.py <scenario>`（◇ scenario ∈ red/green/ablate_lock/ablate_restart/brain_split/sidecar；**安全边界待核**：读头确认其「不启 dev、真桥真核真请求」是否操作共享桥，是则并入受限类） | 桥生命周期受控场景 | C:raw JSON 断言（各 scenario 内建） | ≤5min（估 2–4） | `channelB/fault/B04-F13/` |
| **B04-F14** | 〔复用〕 | `test_reports/f13_b8_d1_k2c_probe.py`（+`f13_b8_d1_summary.py`、`f13_b8_d1_env_doctor.py`） | `python test_reports/f13_b8_d1_k2c_probe.py`（◇；summary/env_doctor 分别跑） | **幂等三方对账**（核 :4096/session ↔ agents.db ↔ 会话环） | C:K2C 差分应=0；非 0 须逐条归因（D1 终态口径 §4.14）∥ 环境医生全绿 | ≤5min（估 1–3） | `channelB/fault/B04-F14/` |
| **B04-F15** | 〔复用〕 | `test_reports/f13_b6_case40.py` | `python test_reports/f13_b6_case40.py`（◇） | 断链降级 | B:断链态降级非挂起 ∥ D:降级呈现（结构） | ≤5min（估 2–4） | `channelB/fault/B04-F15/` |
| **B04-F16** | 〔复用〕 | `test_reports/f13_d4b_regress.py`（+`f13_d4b_live.py`） | `python test_reports/f13_d4b_regress.py`（◇） | 修复复验回归（badge 消散等） | C/D:窗口化断言（各案内建） | ≤5min（估 2–4） | `channelB/fault/B04-F16/` |

### 2.5 B-05 边缘/组合（X-1~X-8 + 深度/长会话/大文件/风暴/账本）

组链路：`A 注入组合触发 → B/C 组合语义（治理×委派 / 黑盒×故障）→ D 呈现 → E 导出（视案）`。器械底座 = `f13_b7_lib`（pending 归属/嵌套链/反查）。

| ID | 来源 | 脚本路径 | 触发命令（核实级） | 输入 / 动作 | 逐环机判判据（等值/计数/结构） | 时长 | 落点 |
|---|---|---|---|---|---|---|---|
| **B05-E01** | 〔复用〕 | `test_reports/f13_b7_case56.py` | `python test_reports/f13_b7_case56.py r2`（✔ 脚本头用法 `r2\|r3`） | X-1 治理×委派（L1 子会话内发治理信封） | C:账本 accepted 行 payload.session == L1 child id（≠父）∥ 链恰三段 deny ∥ 零串扰（父侧差分=0） | ≤5min（估 3–5） | `channelB/edge/B05-E01/` |
| **B05-E02** | 〔复用〕 | `test_reports/f13_b7_case57.py`、`case58.py`、`case59.py` | `python test_reports/f13_b7_case57.py`（◇；三案分别跑） | X-2~X-4 组合案 | 各案八类判据（等值/计数/结构）∥ 每案 ≥2 复跑（族纪律） | 每案 ≤5min（估 3–5） | `channelB/edge/B05-E02/` |
| **B05-E03** | 〔复用〕 | `test_reports/f13_b7_case60.py`、`case61.py` | `python test_reports/f13_b7_case60.py`（◇；两案分别跑） | X-5 组合案 | 各案八类判据 ∥ 复跑 ≥2 | 每案 ≤5min（估 3–5） | `channelB/edge/B05-E03/` |
| **B05-E04** | 〔复用〕 | `test_reports/f13_b7_case62.py`、`case63.py`（+`case63_readjudicate.py`） | `python test_reports/f13_b7_case62.py`（◇；case63 分别跑） | X-6/7 组合案 | 各案八类判据 ∥ readjudicate 复核等值 | 每案 ≤5min（估 3–5） | `channelB/edge/B05-E04/` |
| **B05-E05** | 〔复用〕 | `test_reports/f13_b7_case64.py`~`case67.py`、`f13_b7_casegroupC_diffattr.py` | `python test_reports/f13_b7_case64.py`（◇；各案分别跑） | X-8 组合案族 + 归因 | 各案八类判据 + 差异归因（结构） | 每案 ≤5min（估 3–5） | `channelB/edge/B05-E05/` |
| **B05-E06** | 〔复用〕 | `test_reports/f13_t9ob28_recon.py`、`f13_t9ob28_r3.py`、`f13_t9ob28_readout.py` | `python test_reports/f13_t9ob28_recon.py`（◇；三件分别跑） | OB-28 树回缩 / 非预期 watcher 勘察 | D:树结构/节点计数（变因对照）∥ C:watcher 事件序列 | ≤5min（估 2–4） | `channelB/edge/B05-E06/` |
| **B05-E07** | 〔复用〕 | `test_reports/f17_r2/f17_r2_jank.py`、`f17_r2_pair.py`、`f17_r2_segc.py` | `python test_reports/f17_r2/f17_r2_jank.py`（◇；三件分别跑） | jank 分段 / 配对比较 / 分段定序 | D:分位/占比（渲染性能判据，基座 e51b） | ≤5min（估 2–4） | `channelB/edge/B05-E07/` |
| **B05-E08** | 〔复用〕 | `test_reports/f13_e31_live.py` | `python test_reports/f13_e31_live.py`（◇） | 三值真值（promptSubmit Fetch 401 注入） | B:三值（ok/err/挂起）非二值 ∥ D:三值呈现结构 | ≤5min（估 1–3） | `channelB/edge/B05-E08/` |
| **B05-E09** | 〔复用〕 | `test_reports/f13_b3_case10_longsession_v3.py` | `python test_reports/f13_b3_case10_longsession_v3.py run1`（✔ 同范式） | **长会话**（超长上下文轮次） | B:长会话回合推进 ∥ D:列表/滚动回看呈现 ∥ 时长受控（超 5min 即拆轮） | ≤5min（估 3–5；超限拆轮） | `channelB/edge/B05-E09/` |
| **B05-E10** | 〔复用〕 | `test_reports/e51b_live/e51b_run_arm.py` | `python test_reports/e51b_live/e51b_run_arm.py --arm A --run 1 --tag A1`（✔ R-02 usage） | 长会话双臂对照（轮级 longTask/时序） | D:轮级 longTask/时序预算（计数/分位） | ≤5min（估 3–5） | `channelB/edge/B05-E10/` |
| **B05-E11** | 〔复用〕 | `test_reports/f13_t9h_b2_load.py`、`test_reports/f17_r2/_summary_burst.py` | `python test_reports/f13_t9h_b2_load.py`（◇；**洪峰压测**，窗口化 15s/120s） | **高频风暴**（桥洪峰 / 事件突发） | C:窗口化计数收敛（无悬挂）∥ 压测护栏（§4.15） | ≤5min（估 2–4） | `channelB/edge/B05-E11/` |
| **B05-E12** | 〔新增〕 | ＋`channelB/edge/file_big_probe.py`（待产出，见 P-N3） | `python test_reports/f24/channelB/edge/file_big_probe.py`（＋） | **大文件**：注入提示词令 agent 在 sandbox 生成大文件（如 8–16MB）并读回首行/尾行 | A:注入 marker 核侧可检索 ∥ C:bash/write 工具落账 + 文件 MD5/大小等值 ∥ B:done（超时=当前不可判定） | ≤5min（估 2–4） | `channelB/edge/B05-E12/` |
| **B05-E13** | 〔新增〕 | ＋`channelB/edge/ledger_burst_probe.py`（待产出，见 P-N4） | `python test_reports/f24/channelB/edge/ledger_burst_probe.py`（＋） | **账本高频**：受控 N 连发治理上交（N≤16，短窗） | C:账本行数增量=N（计数）+ 段序单调（结构）∥ 无丢失/串序 | ≤5min（估 2–4） | `channelB/edge/B05-E13/` |
| **B05-E14** | 〔复用〕 | `test_reports/f19_live/f19_case1..4`（同 B03-D09 资产） | `python test_reports/f19_live/f19_case2_stuck_delegating.py`（◇） | **深度/挂起极值**（悬置 delegating 深挖轮） | B:三值 + 核态覆盖 ∥ 与 B03-D09 结果互证（等值） | ≤5min（估 2–4） | `channelB/edge/B05-E14/` |
| **B05-E15** | 〔复用〕 | 无脚本（处置规程） | 不适用（形式化登记） | **环境不可测项**（多窗口等，spec §十三′开放项 2） | 沿用 f13 处置：**形式化登记「当前不可判定」**（写明观测缺失项），不硬判 | ≤5min | `channelB/edge/B05-E15/` |

> **深度极限说明**：深度 >2 的纵深为 e8nest 范式的**扩展变体**——登记为**可选扩展**（不列硬缺口）；执行前三问（闭包/接口/净收益）过则另立追加批，不过则并入 B05-E14 收口。

### 2.6 新增缺口（仅补缺口，L-I6）与计数复算

**组内新增路径（2 条，已计入上表）**：

| # | 缺口 | 说明 | 归属 |
|---|---|---|---|
| **P-N3** | 大文件探针 | 无既有专用探针；**基于既有注入母本（f13_b3_lib 范式）薄写** `channelB/edge/file_big_probe.py`：注入 → 大文件生成/读回 → 逐环机判；不得大建 | B05-E12 |
| **P-N4** | 账本高频探针 | 无既有专用探针；**基于 `f13_b4b_lib.submit_direct` 薄写** `channelB/edge/ledger_burst_probe.py`：N 连发 + 段序断言；N≤16、单轮 ≤5min | B05-E13 |

**基础设施薄件（2 件，服务全部组，非路径行）**：

| # | 缺口 | 说明 | 消费方 |
|---|---|---|---|
| **P-N2** | **实例适配薄层（端口/落点/deadline）** | f13 族探针硬编码 `9333`/`5173` URL 过滤、`EV_ROOT=.trae/documents/f13-infra-sweep/evidence/*`、`CHERRY_DB=%APPDATA%\CherryStudioDev\...`、部分自窗口 >5min。**不改源探针**（不覆写 f13 资产）——在 `channelB/adapt/` 薄写 import-time 包装：① `f13_b3_lib.cdp_page` / `f13_b6_lib.cdp_page` 等 patch 到 **9344 + 本实例 vite 口 5184 过滤**；② patch 各 `save()` 所属模块的 `EV_ROOT` → `channelB/<组>/`；③ patch `CHERRY_DB` → `instances/dev-11/userData/Data/agents.db`；④ 外层 300s 强杀 deadline。**patch 须在 import 具体案模块之前执行**（案模块 `from ... import` 在 import 时绑定） | B-01..B-05 全部「深复用 f13 族」案 |
| **P-N5** | **B-07 分片复跑汇总薄件** | 按 §六 分片表逐案驱动 + 数字链 JSON 落盘 + `rerun.md` 汇总（格式见 §六）；可由 B-07 执行期薄写；亦可先手工逐案跑 | B-07 |

**计数复算命令（B-00 闭合信号 = 路径计数；对照映射表动作在 B-06）**：

```powershell
# 路径行计数（ID 形如 B01-G01 / B02-V01 / B03-D01 / B04-F01 / B05-E01；行首锚定，排除本命令块自匹配）
(Select-String -Path "test_reports\f24\channelB\runbook.md" -Pattern '^\| \*\*B0[1-5]-[A-Z]\d{2}\*\*' -AllMatches).Matches.Count                                  # 期望 65
# 复用 / 新增拆分（行首锚定 + 行内含标记 token）
(Select-String -Path "test_reports\f24\channelB\runbook.md" -Pattern '^\| \*\*B0[1-5]-[A-Z]\d{2}\*\*.*〔复用').Count                                       # 期望 63
(Select-String -Path "test_reports\f24\channelB\runbook.md" -Pattern '^\| \*\*B0[1-5]-[A-Z]\d{2}\*\*.*〔新增').Count                                       # 期望 2
```

**组 ↔ 单元 ↔ 计数对照（B-06 以 M-05 定稿为对照面复核）**：

| 组 | 映射单元（spec §6.3） | 路径数 | 复用 | 新增 | 对照去向 |
|---|---|---:|---:|---:|---|
| B-01 黄金路径 | CS-01/02/03/19 | 9 | 9 | 0 | B-06 ↔ M-05 行为类条目 |
| B-02 治理链 | CS-04~CS-11 | 14 | 14 | 0 | 同上 |
| B-03 并发/委派 | CS-12~CS-16 + CS-19-a | 11 | 11 | 0 | 同上 |
| B-04 故障/破坏 | CS-18 + 注入 + 幂等对账 | 16 | 16 | 0 | 同上（含受限登记项 F-10/F-11） |
| B-05 边缘/组合 | X-1~X-8 + 深度/长会话/大文件/风暴/账本 | 15 | 13 | 2 | 同上 |
| **合计** | — | **65** | **63** | **2** | — |

---

## 三、每案强制纪律（器械自检 → 红先证 → 才可判绿）

> 权威节 = `AGENTS.md §4.13`（器械自检纪律 + 红先证全案强制纪律）。**本案报告结论前**必须完成下列顺序，任一项不成立 → 该案判 **「当前不可判定」**，不得报红/绿（尤其：**锚点命中数为 0 时不得报成「渲染缺陷」**）。

**第一步：器械自检（观测动作发生性，四类至少一类）**：

| 类 | 判据（至少 1 项） |
|---|---|
| **reload 类** | `timeOrigin` 已变 + `nav_type=reload`（探针在 reload 前后各取一次） |
| **DOM 类** | 目标锚点 `querySelector` 命中数 **> 0**（记录锚点选择器与命中数） |
| **注入类** | 注入内容（marker）在核侧可检索（`/session/{id}/message` 内 marker 命中） |
| **进程类** | 目标 PID / 端口 owner 与预期一致（**IPv4/IPv6 双栈全 owner 去重**，禁 `Select -First 1`） |

自检建议按组取类：B-01/B-02/B-03 → 注入类（首选）+ 进程类（CDP 9344 owner）；B-04 → 进程类（必须）+ 注入类；B-05 → DOM 类 + 注入类；v3/reload 族案 → reload 类。每案案卷必填自检字段（类/证据路径/命中数）。

**第二步：红先证两跑制（判据非恒真证明；两跑同时成立才有效）**：

- **RED = 反事实断言**：故意断言错的期望，**期望 `AssertionError`**（收到即证明判据有区分力）；
- **GREEN = 正向断言**：期望通过；
- 模板参照（复用，不重写）：`test_reports/f16_live/e1_i7_selfcheck.py`、`e1_i8_redgreen.py`（器械自检+红先证模板）；`test_reports/f13_b1_redproof.py`（三格对抗）；`test_reports/f21/r9/unified/u_lib.py` 的 `red_assert/green_assert`（✔）；`f21/r15/m3/m3_redproof.py`（机制正本）。
- 红先证记录 = 案卷必填项（含复算命令）。

**第三步：判据执行与判决**：全部环断言在自检成立 + 红先证成立前提下产出 → `绿/红`；任一前提缺失 → 「当前不可判定」（三值登记，写明缺失项）。

**判绿后闭合**：写案卷至 `channelB/<组>/<ID>/`（自检证据 + 红先证两跑记录 + 逐环判据输出 + 复算命令），更新 note。

---

## 四、已知陷阱规避清单

> 来源 = `AGENTS.md §4.13` 陷阱标题索引 + [族手册 §二](file:///d:/eureka_agent/.trae/documents/工艺锚点族/10_机器活测与对账手册.md) + 本支线多开/共享面特有陷阱（§4.15/§4.16 与 STARTUP）。逐条明细判法见族手册 §二；以下为强制规避清单。

**A. §4.13 通用六条（标题索引）**：① **点击链面会 toggle 面板**（开面板后再次点击=关闭——面板态断言前先取态）；② **DOM 文本无分隔连读**（`seq` 正则不可靠——判据用结构/计数，不用连读文本正则）；③ **渲染层失焦 rAF 节流 ~1Hz**（后台窗口波形采样会误读）；④ **探针自身修改勿用幻影编辑**；⑤ **主进程 bundle 不热加载**（改 `collector`/`orchestrator` 须重启 dev 才生效——判"修复无效"前先确认装载）；⑥ **判据必须区分「压缩」与「裁剪」**（`overflow:hidden` + flex 收缩陷阱——"行数变少"≠数据缺失）。

**B. 多开 offset / 端口 / 共享面（本支线特有，强制）**：
1. **端口硬编码陷阱**：f13 族探针硬编码 `9333`/`5173` URL 过滤、`EV_ROOT`、`CHERRY_DB=%APPDATA%\...`——offset 11 下必须经 **P-N2 适配层**（§2.6）重定向；**禁止改源探针**；跑前 `Test-Path runtime_ports_dev-11.json` 确认事实面。
2. **CDP 只连本实例 9344**；`localhost:5173` ≠ `127.0.0.1:9344`——身份/项不一致会使 reload 被静默吞掉（D-3a′ 器械假红前科：reload 观测动作从未发生）。
3. **共享核 4096 / 共享桥 8770 禁单方杀/重启**；清场只按本实例 PID 树 / vite 5184 owner；**禁按名清场**（误杀他路 + 共享面）。
4. **实例数据面在实例内**：agents.db / 日志 = `instances/dev-11/userData/...`，不是 `%APPDATA%\CherryStudioDev`——直查 baseline 路径会得到"错库"。
5. **桥/核是共享的**：他路会话面共存——核 `/session` 查询**一律 t0 时间窗差分**（防历史会话假阳性，f13 B5 r1 教训）。
6. **装置可见窗禁令**：一切 spawn 带 `creationflags=0x08000000`/`windowsHide`；历史一次性装置复用前先补旗标。
7. **≤5min + deadline**：任何单次运行 ≤5min；探针自窗口超限者（如 e8nest 540s）须经 P-N2 外层 300s 强杀，或拆轮。禁止 `sleep N` 长循环观测（短周期单发）。
8. **onboarding 前置**：dev-11 全新 userData，渲染面活测先 `lib/onboarding.py ensure_onboarded()`（reload 发生性自检：timeOrigin 变）。
9. **证据落点纪律**：只写 `test_reports/f24/channelB/**`；不写 `.trae/documents/f13-infra-sweep/evidence/**`（P-N2 重定向）；不覆写其他支线目录。
10. **blackbox 事件流 v2 envelope**：载荷在 `data.*`——提取须双层回退（旧解析会把"登记正常"读成"缺失"）。
11. **「改后不生效」排查顺序**：先查主进程 bundle 装载（陷阱 A⑤）、再查 device/别名缓存（模块8 dist 需 `pnpm build`），最后才怀疑功能。

---

## 五、分片与复跑（B-07 前置设计）

**分片原则**：片 = **单案或小簇**（§二各行即天然片），单案 ≤5min；组织为 5 个组片（B-01..B-05 各一片），组内案**串行**（共享 CDP/核/桥单点；B-04 故障类一案恢复全绿再进下一案）；**禁多案并发**（避免争 CDP 锁与核）。

**每片命令（举例＝组级骨架；组内逐案命令见 §二表）**：

```powershell
# 片 B-01（逐案串行；示例＝其一）
python test_reports/f13_b3_case1_todo_v3.py run1
# 片 B-02
python test_reports/f13_b4_case18_ask.py
# 片 B-03
python test_reports/f13_b5_case25.py run2
# 片 B-04（F-08 私有桥注入；受限案 F-10/F-11 只登记不执行）
python test_reports/f17_r3/f17_r3_run_arm.py
# 片 B-05（E-12/E-13 为新增件产出后执行）
python test_reports/f13_b7_case56.py r2
```

**数字链落盘格式（每案一 JSON；B-07 汇总；对照 R-00）**：

```json
{
  "slice": "B-01/B01-G01",
  "ts_local": "2026-10-17T22:00:00+08:00",
  "cmd": "python test_reports/f13_b3_case1_todo_v3.py run1",
  "exit": 0,
  "elapsed_s": 132.4,
  "env": {"instanceTag": "dev-11", "offset": 11, "ports": {"vite": 5184, "cdp": 9344, "api": 23344, "kernel": 4096, "bridge": 8770},
           "runtime_ports_asof": "2026-10-17T13:03:42Z"},
  "selfcheck": {"kind": "inject|dom|reload|process", "evidence": "<路径>", "hit_count": 1},
  "redproof": {"red": {"expected": "AssertionError", "got": "AssertionError", "ok": true},
               "green": {"passed": true}},
  "rings": {"A": "green", "B": "green", "C": "n/a", "D": "green", "E": "n/a"},
  "verdict": "green|red|undecidable",
  "evidence": "test_reports/f24/channelB/golden/B01-G01/"
}
```

**汇总（B-07 产出 `channelB/rerun.md`）**：逐案上表行 + 组级汇总（路径数命中 / green / red / undecidable / 自检四类命中数 / 红先证 RED=AssertionError 计数；总时长与分片数）。
**对照 R-00 口径**：环境指纹对照 `f24/baseline/baseline_snapshot_20261017.md` §一（端口/版本/内存，差异须说明）；行为类判据对照 §2.1/§2.2 数字链——**新差异（未在 T18.1/f13 登记的）即劣化信号**；受限登记项（F-10/F-11 等）计入 undecidable 行并注明原因，**不得静默放行**。

---

## 六、三段交接（rules-5 §二）

- **(1) 工程过程**：读 spec §6.3/§七 + topology §三/§八 B-00 + checklist §2.3 + R-02 全索引（§五映射）→ 读 AGENTS §4.13/4.14/4.15/4.16 + STARTUP + OFFSET_REGISTRY → 实测环境事实面（`runtime_ports_dev-11.json`：5184/9344/23344/4096/8770；dev-11 userData 落点枚举）→ 逐条核实探针路径存在性（glob + 关键脚本读头：f13_b3/b4/b4b/b5/b5c/b6/b6a/b7_lib、e8nest_construct、f13_b6a_case50、f13_b5_case25、f13_b7_case56、f13_t9h_b1_run、m3_run、bb_fire_session 等）→ 按五组组织 65 条触发路径（63 复用 / 2 新增）→ 识别基础设施缺口 2 件（P-N2/P-N5）→ 本 runbook 定稿。
- **(2) 交接状态**：**已产出待核**——本文件即 B-00 交付物；**B-01..B-05 待本文件过主线程核验后进场**（E15 串行前置）。缺口件 P-N2/P-N3/P-N4/P-N5 为执行期新增（薄件，仅补缺口）。三值 = **未闭合**（B-00 判据的「路径清单+判据+陷阱」已满足；「覆盖对照 M-05」待 B-06）。
- **(3) 最终结果**：五组触发路径 65 条（B-01 9 / B-02 14 / B-03 11 / B-04 16 / B-05 15；复用 63 / 新增 2），逐条挂 {来源, 脚本, 命令（核实级 ✔/◇/＋）, 逐环判据, 时长, 落点}；B-04 安全边界（共享核/桥禁杀；受限案 F-10/F-11 默认「当前不可判定」登记制）；每案纪律（自检四类 → 红先证两跑 → 判绿）；陷阱规避清单（A 通用六条 + B 多开/共享面十一条）；B-07 分片与数字链格式。计数复算命令见 §2.6（期望 65/63/2）。
