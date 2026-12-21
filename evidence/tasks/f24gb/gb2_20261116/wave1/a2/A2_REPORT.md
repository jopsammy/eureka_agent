# GB2 Wave1 · L-A2B2 · offset 45 · A2(L3–L5) + B2 抽样 — 结果摘要

> 叶：L-A2B2｜窗口：offset 45（vite 5218 / cdp 9378 / api 23378；共享核 23336 / 桥 8770 / 人类 Cherry 23333 只读）｜2026-11-18
> **状态声明：未宣称 B2 / GB1 / 136 / 基线闭合；六值原样，`BLOCKED`/`UNDECIDABLE` 未写成 PASS。**

## 1. 前置门（14 项，`preflight_45.json`）

首跑用 `live_window/preflight_offset.py` 得 BLOCKED（`ports_owned_live` / `kernel_api` 失败：解析器把 runtime_ports 的 kernel=23336 当失配并整体回退到已下线 4096 — D-T5 方言缺陷）。
改用 `runners/preflight45_gb2.py`（逐键取 runtime_ports，判据与 14 项一致）→ 首跑仅 `avail_floor=false`（3390MB），执行 WinMemoryCleaner（StandbyListLowPriority → StandbyList/WorkingSet）后 **PASS 14/14**（avail 10326MB）。

| 检查 | 结果 | 检查 | 结果 |
|---|---|---|---|
| instance_ownership | PASS | route_agents | PASS |
| ports_match_spectrum | PASS（vite/cdp/api/bridge 谱值；kernel=23336 方言） | textarea_ready | PASS |
| ports_owned_live | PASS（5218/9378/23378/23336/8770） | madoka_eureka | PASS |
| owner_matches_instance | PASS（pid 36708） | provider_model_key | PASS（Cherry-deepseek/deepseek-flash） |
| human_cherry_untouched | PASS（23333=19856 未触） | avail_floor | PASS |
| kernel_api | PASS（23336 /session/status 200） | probe_rss_under_1g | PASS（41MB） |
| agent_api | PASS（23378 /health） | instance_rss_under_1g | PASS（401MB） |

## 2. A2 逐片（六值）

| 片 | 六值 | 关键读数 | 证据 |
|---|---|---|---|
| L3-a 会话语义 | **PASS** | pytest 1 passed；私有核 4044/4054；wall 21.6s | `a2_evidence/L3/L3-a.txt` |
| L3-b GN-004 链 | **BLOCKED(resource_rss_high)** | 先 503 madoka_inactive（共享状态漂移）→ 隔离 fixture 后跑到治理+subagent，child RSS 1001.7/1013.6MB >1024 被适配器早停 | `adapter_runs/L3-b_r3|r4` |
| L3-c contract/anchor 链 | **BLOCKED(resource_rss_high)** | 前两跑 503；隔离后 child RSS 1094.6MB @87s 停 | `adapter_runs/L3-c_r3` |
| L4-g1/g2/g3 黄金路径 | **BLOCKED(D-T5 probe 契约漂移)** | `b01_golden.locate_session` 假设 `/session` 为 list；prokaryon 返回 dict → `'str' object has no attribute 'get'`（g3 另见一次 WinError 52） | `a2_evidence/L4/l4_golden_*.dev45.log` |
| L5-a 私有核/桥故障 | **FAIL(known-baseline, fixture-interacting)** | `kernel_kill_and_restart_recovers` PASSED；`bridge_restart_rebuilds_projection_from_ledger` FAILED（本轮断言 `decision_approved != awaiting_human`；基线 2/2 为 DID NOT RAISE）→ 不判新产品红，需干净态复跑 | `a2_evidence/L5/L5-a.txt` |
| L5-b 时序故障 6 案 | **BLOCKED(resource_rss_high)** | child RSS 1006.5MB @82s | `adapter_runs/L5-b` |
| L5-c dev-stack 杀核杀桥 | **BLOCKED(si_not_provisioned)** | 共享 23336/8770 禁止杀；SI 私面（24096/28770）未配给 → 替代覆盖缺口，未执行 | `ledger.json` |

L4 覆盖替代说明：用户可见流程黄金路径的**行为链覆盖**由 B2 `B2S-session-core` 探针承担（真实 textarea 注入 → 核侧 nonce 定位 → agent 回复 → DOM → agents.db），但本轮该点因 X1 只到注入环（UNDECIDABLE）；故 **L4 层本轮无 PASS 覆盖**，登记为缺口而非绿。

## 3. B2 抽样（6 点；目标 10–20）

| case | 六值 | 说明 |
|---|---|---|
| B2S-session-core | UNDECIDABLE(D-T3) | 注入 ok、核侧 nonce 45s 未出现；app log `Eureka session has no bound model` |
| B2S-todo-g2 (R3) | UNDECIDABLE(D-T3) | 同屏障；PinnedTodoPanel 未观测（不得判红/绿） |
| B2S-d10-delegate (①) | FAIL(caveated) | t_decide=95.4s 完成但 LIVE1/LIVE3/LIVE2 全 false；与 11-16 PASS 的环境不同（当时显式 model），需绑模型复跑后才可谈回归 |
| B2S-e12-selfcheck | PASS(器械only) | 大文件探针 RED/GREEN pair ok；live 未跑 |
| B2S-e13-selfcheck | PASS(器械only) | 账本高频探针 pair ok；live 未跑 |
| B2S-e15-selfcheck | UNDECIDABLE(设计) | 恒 NOT_EXECUTED(exit 2) |

未达 10–20 的原因：风险清单里 ①~⑩ 除器械自检外**全部需要 agent 回合**，而实例 session 无绑定 model（X1）是全局屏障；两次消除尝试（agents.model 绑定 → UI `Not a valid Agents array` → 已回滚；重启用例无效）留证于 `a2_evidence/fixture/model_bind_dev45.json`。owner = GB-B lead / f24gb fixture。

## 4. 器械修正（不动 oracle）

| ID | 类 | 问题 | 修法 |
|---|---|---|---|
| IF-1 | D-T5 | dev-45 侧车 `kernelBaseUrl=4096`（11-09 遗留）致 start_dev fail-loud | 以 live `/healthz` 造本地只读侧车（不写共享） |
| IF-2 | D-T5 | `live_ports.resolve` 把 kernel=23336 当失配、整体回退 4096 | 逐键取 runtime_ports（preflight/probe 包装） |
| IF-3 | D-T2 | 单个 pytest 静默 >30s 被判 STALL | 包装器写 `TEST_WALL_PROGRESS_FILE` 心跳 |
| IF-4 | D-T4/D-T3 | 全机 madoka_state 被其他支线 UI 反复切 chatbox（14:55/15:03 事件）→ 503 | 分片进程隔离 `EUREKA_MADOKA_STATE_PATH`（eureka fixture） |
| IF-5 | D-T2 | f24 L3/L4 runner 写死 f24 证据根 | OUTDIR 重定向到 f24gb（f24 只读保持） |

## 5. 资源 / 清理

- adapter child RSS max **1094.6MB**（L3-c-r3，>1024 被停）；adapter RSS max 28.6MB；avail_min **6120.1MB**（L5-a 首跑，BLOCKED）。
- CPU 观测峰值 ~96%（他支线并发），未持续 100%。
- 清理：`taskkill /PID 27516|30112 /T /F`（仅自起 launcher 树）；5218/9378/23378 全部 FREE；共享 23336(9712)/8770(28480)/人类 Cherry 23333(19856) owner 前后不变；`orphans.json` 空。
- offset 45 已释放（`OFFSET_REGISTRY.md` 追加行）。

## 6. 未闭合 / 阻塞（owner + 最小下一步）

| # | 项 | 六值 | owner | 最小下一步 |
|---|---|---|---|---|
| 1 | L3-b/L3-c/L5-b 私有核+agent 树 RSS >1GB | BLOCKED(resource) | GB-A lead / 人类 | 为 L3/L5 私有核类申请资源门类别裁定（现仅 renderer-browser/web typecheck 有 1536/2048 例外） |
| 2 | L4 golden 探针 prokaryon 契约漂移 | BLOCKED(D-T5) | GB-A lead | `locate_session` 兼容 dict 形 `/session`（改探针=测试变更，须重新红先证） |
| 3 | L5-a 断言形态变化 | FAIL(caveated) | GB-A lead + f24 L5 owner | 干净 madoka 态（非 fixture）复跑确认基线红形态 |
| 4 | L5-c SI 私面 | BLOCKED(si_not_provisioned) | GB-LIVE lead | 配给 24096/28770 后做 dev-stack 杀核/杀桥替代覆盖 |
| 5 | B2 X1 无绑定 model | UNDECIDABLE(D-T3) | GB-B lead / fixture owner | 正确模型表示（Cherry agent.model 结构）或 fixture_prepare 建显式 model 会话并让探针复用该会话 |
| 6 | D10 FAIL(caveated) | FAIL | f39/f27 + GB-B lead | 绑模型实例复跑 D10 recheck；对照 11-16 最终字节 |
