# Leaf-V — 独立验证叶（盲复审）· 核+桥响应延迟调优 第二波

> 角色：独立验证叶（general），≠实现者(Leaf-C)、≠测量者(Leaf-T)。只读产品代码，证据仅写本目录。
> 元纪律 Zero/lelouch 已召回（加载 `G0-zero-mask-meta-discipline-ritual` + `references/leaf.md`）；本文件为**独立观察结论**，不自证整体闭合，闭合归 lead/人类。
> 复核时刻：2026-12-01 ~17:46-17:52（本机）。共享核 23336 / 桥 8770，未重启、未 kill、未按名杀。
> **资源门**：avail 持续 4600–4900MB（< 6144 硬门，系多个 opencode 子代理进程所致）⇒ 按指令**不注入 live 新负载**；live 项以只读 DB + 代码 + 既有原始证据独立取证。

## 环境自证
- 核 23336：pid **20764**，health `ok=true / ready=true`，uptime≈58s（idle-flap 于 17:41:23 respawn）。
- 桥 8770：pid **39292**，`kernelChannel=up`，uptime≈25.93h（**本波未重启**）。
- guardian `kernel_standalone_guard.json`：`state=ready`，canonicalPort=actualPort=23336。
- live 核 env（psutil pid 20764）：`EUREKA_DELTA_SINK=1`、`EUREKA_SSE_POLL_MS=20`、`EUREKA_ROUTER_GLOBAL_COALESCE_TTL_MS=20`、`EUREKA_ROUTER_GLOBAL_REFRESH_MS=20`、`EUREKA_ROUTER_DISCOVERY_INTERVAL_S=0.15`、`EUREKA_DELTA_FLUSH_MS=20`；`DEEPSEEK_API_KEY` 存在（未打印）。

---

## V1 改动落位与合规 — **PASS**（含 doc-code 漂移提示）
- rules-6 合规：变更档 frontmatter 五字段齐（timestamp/issue_id/status/related_files/affected_modules）+ 四章（问题分析/修复方案/实现步骤/预期效果+回退）。`status=修复中`（诚实，未伪闭合）。
- `kernel_guardian.py` `prepare_env` (1356-1396)：5 个新键**全部存在**（SSE_POLL_MS=20 / ROUTER_GLOBAL_COALESCE_TTL_MS=20 / ROUTER_GLOBAL_REFRESH_MS=20 / ROUTER_DISCOVERY_INTERVAL_S=0.15 / DELTA_FLUSH_MS=20）+ DELTA_SINK=1；`py_compile` 语法 OK。
- `u0_bridge_standalone.py:1376` `child_env.setdefault("EUREKA_BRIDGE_COALESCE_FLUSH_MS","10")` 存在；`u0_capacity_params.py:119` 默认 20。均语法 OK。
- 保护面未动：`public/**` 与 `.eureka/rules/**` 今日(>2026-12-01 00:00) **无任何文件被改**（mtime 扫描为空）；模型/provider 未变。
- **doc-code 漂移（提示，非不合规）**：变更档 §三 步骤1 写「另留**注释掉的** `EUREKA_DELTA_FLUSH_MS=20` 待裁决行」，但代码 `kernel_guardian.py:1387` 为**启用态**（注释标「group lead 批准」）。doc 应更新为「已启用（lead 批准）」。

## V2 隔离红先证盲复算 — **PASS**（统计逐位吻合）
独立读 leafC 原始逐帧 `deliveries`（recv_ms − appended_at_ms）重算 p50/p95（脚本 `recompute.py`→`recompute_out.json`），**与 Leaf-C SUMMARY 全部 6 run 精确吻合**：

| run | 核 p50/p95 (我算) | 桥 p50/p95 (我算) | delta 帧/轮 |
|---|---|---|---|
| RED (50/50/50/0.5, 桥20, flush120) | **151.65 / 246.38** | **206.8 / 461.3** | ~17–21 |
| GREEN-suggested (20/20/20/0.15, 桥10, flush120) | 142.1 / 428.64 | 165.7 / 747.64 | — |
| GREEN+flush20 | **41.65 / 2393.09** | **76.1 / 2708.22** | ~22（turn6=14，模型流中断） |
| GREEN+flush40 | 64.2 / 592.71 | 86.6 / 888.0 | — |
| dbase(flush120) | 135.6 / 257.63 | 197.3 / 490.11 | — |
| dflush(flush20) | 56.6 / 507.79 | 90.25 / 518.65 | — |

- 任务预期「核 152→42、桥 207→76」**量级一致且精确吻合**。delta 事件量放大**确实小**（受模型 chunk 节拍支配，~22 vs ~17–21/轮）。
- **口径诚实**：此为「从 Leaf-C 原始逐帧延迟**重算统计**」，非我重跑隔离探针（隔离重跑未做；V2 定义即 JSON 重算）。

## V3 共享栈 post-restart P0 回归 — **PASS（只读 DB 取证）/ 自注入 BLOCKED（资源门）**
- **自注入未执行**：avail 4600–4900 < 6144 ⇒ 按指令停手（BLOCKED），不新增 live 负载。
- 独立读 truth DB（mode=ro，`db_recon.py`→`db_recon_out.json`）核对 >17:26 会话：
  - 多会长答 turn：`terminal=completed`（核原生 reason）、`usage.prompt_tokens=47127`、`has_stream=true`（`part.reasoning.started/delta`）、n_events≈27 —— ①终止 ✓ ②token≈47k ✓ ③流式 ✓。
  - 工具 turn：`tool_call=1 / tool_result=1`（bash）且 `terminal=completed`（ses_vytvbvoi@p17:40、ses_4bqbjm@p17:39、ses_vpy2milq@p17:45 含 read/list）—— ④工具卡 ✓。
- **残余风险（flag）**：同窗有 3 个 `terminal=interrupted` + 1 个 `failed` 的短会话（各 4 事件，p17:33–17:38），时间与 idle-flap respawn 段重叠，**疑为核 respawn 打断在飞 turn**（pre-existing idle-flap 风险，见 V5，非本波旋钮引入）。

## V4 Leaf-T「tool.result 投递饥饿」独立裁决 — **编号属 replay/poll 读路径 artifact；真实 GUI 可见性 UNDECIDABLE**
**硬事实（DB，读侧非写侧）**：`tool.call → tool.result` 写入差 = read/list **8–9ms**、bash **73–95ms**（server exec span 50–72ms）。⇒ **写入侧不慢**，「725ms」非写延迟，实锤。
**帧序盲析（`v4_tool_frames.json`，源自 Leaf-T `after_seq=-1` 原始帧）**：读端按**模型回合边界成批**到达——session.status 被 hold ~900ms 跨 turn1 生成；tool.result 被 hold **670–862ms ≈ 整个 turn2 生成时长**。典型「逐请求轮询在模型生成期被饿死、回合末一次冲出」。
**路径判定（关键）**：
- Leaf-T 探针 = **核直连 per-session** `GET /api/event?session_id=<sid>&after_seq=-1` + fresh-GET，走 `RouterService.fetch_events(session_id)` → `port.fetch_events` **逐请求同步拉取**（`router.py:1645-1647`）——此路径在生成期被饿死（上段实测）。
- **真实 GUI 路径** ≠ 此：桥 `_NativeTerminalPump._run` 以 `connect_native_event_stream(last_event_id=anchor)`、**session_id=None** → 核**全局** `/api/event` → `fetch_events_multi` → `_fetch_events_multi_coalesced`（`router.py:1664-1682`）= **单一定时刷新器后台线程 + 有界共享缓冲**，按会话游标分流，**与逐请求轮询解耦**。
- ⇒ 被测的 725ms 是 **探针读/回放路径 artifact**，非 GUI 读架构，数值不直接迁移。
**残余（诚实）**：两路径最终都落 `port.fetch_events` 上游拉取；后台刷新器在生成期是否也被延迟，未做 **桥/GUI live 实测**（avail<6144 blocked）⇒ **真实 GUI 是否仍有较小延迟 = UNDECIDABLE**。
**裁决**：`725ms = replay/poll 读路径 artifact（写入侧已排除）`；`真实用户可见缺陷` **未获证据支持**；`GUI-live 端残留 = UNDECIDABLE`。若 lead/Leaf-T 据此断定「GUI 要等 turn2 才见 tool.result」= **过度外推**。

## V5 idle-flap 归因 — **PASS（pre-existing，非本波）**
`kernel_guardian_events.log`：`event=half_dead` 计 **1492**（任务称 1489，为其快照），含 `probe_miss:half_dead:event_append_lag_ms_exceeded` 总 **2984**；**首次 2026-11-21 12:39:18**（早于本波 10 天）。按日分布连续存在（11-21..12-01 每天都有）。本波(`>2026-12-01 17:26`)新增 `half_dead=30 / 58` 行——idle 延续，非新引入。结论：**pre-existing，本波仅随空闲时长自然新增**。

## V6 桥侧 P1a-7 复核 — **PASS（Leaf-C「不改」成立）**
- `u0_http_bridge.py:7118-7135`：send **前** `await fetch_session_state` 捕获 `run_start_seq`，并在 `send_prompt` **之前** `_bp4_run_start_seq_record`（R15：先有 run 起点，否则 await send 期间新 run 事件串到旧 run→假闭合）；捕获失败记 None 不阻断 prompt。**移除/缓存会破坏 run 作用域** ⇒ Leaf-C「不改」**成立**。
- coalesce env 落点确认：`u0_capacity_params.py:119` 默认 20、`u0_bridge_standalone.py:1376` setdefault 10。
- **live 未生效确认**：共享桥 pid 39292 uptime **25.93h**（早于今日改动），其 env `EUREKA_BRIDGE_COALESCE_FLUSH_MS=None` ⇒ 现跑 **默认 20**。**coalesce 20→10 仅在下一次桥重启生效；本波共享桥未重启，未生效**（与任务预期一致）。

---

## 与 lead / Leaf-C / Leaf-T 结论不符或存疑
1. **doc-code 漂移**：变更档 §三 写 `EUREKA_DELTA_FLUSH_MS` 为「注释掉待裁决」，实际代码 **已启用**（lead 批准）。需回填 doc。
2. **Leaf-T `tool.result` 饥饿外推**：725ms 数字在**核直连 per-session replay** 路径成立，但不等价于「真实 GUI 要等 turn2」——GUI 走 coalesced 后台缓冲读架构（不同）。测试数字→GUI 可见性的外推**不成立（UNDECIDABLE）**。
3. 与 Leaf-C 一致点：桥 39292 未重启、coalesce 未生效、RED→GREEN+flush20 核/桥 p50 量级（152/207→42/76）经我独立重算**精确吻合**。

## 残余 / 未决
- V3 自注入 BLOCKED（avail<6144）；V4 GUI-live 路径未测 ⇒ 真实 GUI tool.result 延迟 **UNDECIDABLE**。
- idle-flap 可能打断在飞 turn（3 interrupted + 1 failed 近 respawn 时段）——pre-existing，需归属方处理（本波未引入）。
- p95 长尾（2.4–2.7s，模型/上游偶发停顿）未 live 复核（沿用 Leaf-C 归因，未独立证伪）。

## 证据（本目录）
`recompute.py` / `recompute_out.json`（V2 重算）· `db_recon.py` / `db_recon_out.json`（V3/V4 DB 取证）· `v4_tool_frames.json`（V4 帧序盲析）· 本 SUMMARY。
