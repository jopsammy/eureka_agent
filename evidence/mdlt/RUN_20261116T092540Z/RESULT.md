# RESULT — MDLT RUN_20261116T092540Z (dev-58, co-tenant, 模型 v4-flash 豁免)

## 0. 一句话结论

**PASS（第 2 次运行）**：真实 UI 注入 `MDLT-MIN-173225` → 新建会话 `ses_e1c4c84a7ffeqpslt3t3LpdYFO`（eureka）→ assistant 返回 `OK`（`deepseek-v4-flash` / `Cherry-deepseek` / finish=stop）→ 桥事件增量 +24 SSE 帧 / +6 accepted → UI 命中 needle 与 assistant 文本 → Cherry 登记行存在。第 1 次运行因 **co-tenant 于 17:30:29 重启实例**（页面被关闭）判 `UNDECIDABLE`（内核侧仍已完成 `OK`），已如实保留。

- 模型口径：**`deepseek-v4-flash`（人类书面豁免，仅本轮；v47 标准仍为 `deepseek-flash`）** → 见 `WAIVER.md`
- 独立核对（外置）：`evidence/independent/independent_verdict.json` → **PASS**（独立复算内核 DB / Cherry DB / 适配器证据；并纠正 needle 实为 `173225`，非任务书示例 `173232`）

## 1. 前置（真实 UI 实测）

| 项 | 实测 | 判定 |
|---|---|---|
| dev / 端口 | dev-58；5231 LISTEN（owner 21024）/ 9391 & 23391（owner 26768）；runtime_ports dev-58 一致 | PASS |
| owner / lease | `runtime_ports_dev-58.json` pid=31028（electron，17:30 重启版）；三源一致；共享 4096(15880) / 8770(25864) 未动 | PASS |
| 模型 | UI 选择器当前 `deepseek-v4-flash \| 深度求索`；`/v1/agents` = `deepseek:deepseek-v4-flash`；**未改动绑定** | PASS（豁免口径） |
| eureka / 路由 | `madokaEnabled=true`、`#/agents`、textarea=2、发送按钮可用 | PASS |
| co-tenant 静默窗 | 注入前 co-tenant 最近适配器运行为 vitest（17:29:04），无 UI 注入；本 run 串行执行 | 记录（见 §4） |
| 资源 | avail ≈8.0–8.6GB（≥6144）；harness RSS ≤135MB（<1024） | PASS |

## 2. 注入与逐环（第 2 次运行，17:32:25–17:33:03）

| 环 | 实测 | 判定 |
|---|---|---|
| 新会话 | 点击「添加会话」→ 注入前无 co-tenant 文本残留；新建 `ses_e1c4c84a7ffeqpslt3t3LpdYFO`（`pre_existing=false`，`created_after_inject=true`） | PASS |
| 注入 | textarea 原生 setter + input + Enter；readback=true；value_len=32 | PASS |
| user 环 | 内核 DB part 命中 needle `MDLT-MIN-173225` → 上述 session（dt≈6.3s） | PASS |
| assistant 环 | role=assistant、`modelID=deepseek-v4-flash`、`providerID=Cherry-deepseek`、`finish=stop`、`error=null`、text=`OK`；parts=step-start/text/step-finish | PASS |
| 事件环 | 桥 `/healthz` before→after：`sseWriteFrames` 1194→1218（+24）、`accepted` 1725→1731（+6）、`sseWriteFailures=0`、kernelChannel=up | PASS |
| UI 环 | `#/agents` DOM：needle 命中 1；assistant 尾串 `OK` 命中；无 `session_list_failed` 横幅；`assistant_tail_present=true` | PASS |
| 登记环（附加） | Cherry agents.db：`session_1794821549123_6ha2t0vlw` ← `agent_session_id=ses_e1c4c84a7ffeqpslt3t3LpdYFO`、source=user | 观察到 |
| 器械自检 | textarea/readback/DB 命中/assistant 文本/模型/bridge 可读/UI 锚点/foreign-session guard/无实例重启 全部 true | PASS |
| 红先证 | 3/3 `AssertionError(expected)`：缺 needle 不命中、v47 标准模型断言失败（证明本轮非 v47 标准）、assistant 非空反事实失败 | PASS |
| 时间墙 | 适配器 case 120s / whole 120s / stall 30s；实际 38.3s；orphans=[] | PASS |

## 3. 第 1 次运行（17:29:49–17:30:26）— 如实记录

- 内核侧同样完成：session `ses_e1c4ee528ffeRi1hvcSl3MTzyS`，user part 含 `MDLT-MIN-172949`，assistant text=`OK`、`deepseek-v4-flash`、finish=stop。
- UI 环失败：`Page.evaluate: Target page, context or browser has been closed`。
- 根因（外部）：**dev-58 于 17:30:29 被重启**（`start_dev.py`，新 electron pid 31028；新 vite 21024），页面 target 关闭 → 判 `UNDECIDABLE`（UI 观测未发生），非产品红。
- 证据：`evidence/attempt1_probe_stdout.log`、`adapter_mdlt/**`。

## 4. co-tenant 冲突与处置

- dev-58 由 `模块0/12（gn004_semantics_20261116）` 持有；本 run 仅串行借用，**未 kill / 未 restart**。
- 期间发生一次**外部重启**（17:30:29，非本 run 发起）→ 未重启核/桥、未与重启方争夺；按纪律保留 BLOCKED/UNDECIDABLE 证据并在新实例上重跑一次（第 2 次）成功。
- 本 run 未改动 co-tenant 的模型绑定、未改动共享核/桥；注入仅创建**本 run 自己的新会话**（foreign-session guard=true）。

## 5. 独立核对（外置，非自审）

- 执行者：独立核对叶（task `ses_e1c4ba3deffecCuraIXkcgHqeH`），**未告知其预期结论**；只给证据路径与复算项。
- 结论：**PASS**；独立复算 session/model/assistant text/finish/Cherry 行/适配器墙与 orphans；反事实自检成立（不存在的 needle 命中 0 行）。
- 诚实边界：`inject_readback`/DOM 锚点/历史 bridge 差值/重启时序属**单源或不可事后复算**，已在 `independent_verdict.json` 标注。
- 纠错：独立核对发现 needle 实际为 `MDLT-MIN-173225`（本轮任务书示例 `173232` 为注入时刻，非脚本 needle）——已按实际值更正本报告。

## 6. 交付物

| 路径 | 内容 |
|---|---|
| `mdlt/RUN_20261116T092540Z/WAIVER.md` | 人类豁免记录（仅本轮；v47 标准不变） |
| `mdlt/RUN_20261116T092540Z/RESULT.md` | 本报告 |
| `mdlt/RUN_20261116T092540Z/evidence/mdlt_min_result.json` | 第 2 次运行脚本结果（含全部 checks/rings/redfirst） |
| `evidence/attempt1_probe_stdout.log` / `attempt2_probe_stdout.log` | 两次运行的探针 stdout |
| `evidence/adapter_mdlt1_summary.json` / `adapter_mdlt2_summary.json` | F40 适配器摘要 |
| `evidence/independent/**` | 独立复算脚本 + 原始数据 + verdict |
| `adapter_mdlt/**`、`adapter_mdlt2/**`、`adapter_recon*` | 适配器完整证据（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans） |
| `mdlt_min_inject_dev58.py`、`recon_new_session.py`、`_schema_probe*.py` | 本 run 探针源码 |

## 7. 三段交接

**(1) 工程过程**
1. 召回 G0；读 STARTUP/OFFSET_REGISTRY/runtime_ports；确认 dev-58（co-tenant、17:30 重启版）。
2. 只读 recon（新会话按钮/overlay/模型绑定）→ 修正探针（assistant 角色过滤、页面关闭容错、foreign-session guard、实例重启探测）。
3. 第 1 次注入 → 外部重启打断 UI 环 → UNDECIDABLE（保留证据）。
4. 第 2 次注入 → 全环 PASS。
5. 外置独立核对 → PASS + 纠错 needle。

**(2) 交接状态**
- 本轮闭合：**已闭合（PASS，第 2 次运行）**；`G2=N/A`（不涉全局现状；未写 current-note）。
- 未闭合项：无（本轮范围）；co-tenant 实例归属不变。

**(3) 最终结果**
- 可交主线程：**是**（结论已外置独立核对）。
- 端口/进程后置：5231(21024)/9391+23391(26768)/4096(15880)/8770(25864) 均未变；探针进程 0 残留。
