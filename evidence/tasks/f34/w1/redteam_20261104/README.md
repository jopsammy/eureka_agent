# f34 root-auto 红队强制样本（2026-11-04）

> **叶**：f34「root-auto 红队强制模拟打断」叶。
> **人类前提（2026-11-04）**：不接受 root-auto 残余，改用红队攻击性样本强制模拟打断。
> **结论先行**：`root strict 终止 → 起搏 → 根恢复` 在**真实核 4096 / 真实桥 8770 / 真实 guard 代码**上**已取得 PASS 样本**；唯一受控替换 = **provider 上游**（本地 `127.0.0.1:1234` 挂起 + 临时 provider 可用性注入，均已在收尾精确还原）。**不宣称** Cherry 主行动路径 / TerminalRecord 主行动链已覆盖。

## 一、攻击样本设计（最终成立）

**攻击目标态**：根会话 `busy` + **无 tool in-flight part** + **无任何 delta/事件活动** + `tree_silence ≥ 3 × window`。

**构造方式**：

1. 在项目配置 `.opencode/opencode.json` **临时**加入 models.dev provider id `lmstudio`（`legacy Provider` 可见；端点 = 目录默认 `http://127.0.0.1:1234/v1`）。
2. 临时连接 `lmstudio` integration 的 dummy credential（v2 core Catalog 可见；供起搏续跑使用）。
3. 本地 `127.0.0.1:1234` 起一个真 OpenAI-compatible 端点：
   - 攻击回合：**接受请求后永不响应**（不是 500，见 §三失败归因）；
   - 起搏续跑（`CONTINUATION_TEXT`）：返回合法 SSE 文本 `F34-RT-RECOVERED`。
4. 真实核创建一个 `agent=eureka` 根会话，模型 `lmstudio/qwen/qwen3-coder-30b`。
5. **legacy prompt** `POST /session/:sid/message`（带 `agent:"eureka"`）驱动回合 → `SessionStatus=busy`，provider 请求挂起。
6. `f34_eureka_guard.py`：`--root-mode strict --root-strict-windows 3 --window-ms 3000 --tick-ms 5000 --sse-read-timeout 30 --no-main-action`（`terminatedBy=f34d_hang_guard` / kernel-direct）。

**为什么必须 legacy prompt**：`/api/session/:id/prompt` 走 v2 `SessionRunner`，**不写 legacy `/session/status`**；guard 的 `busy` 只读 `/session/status`。repacing 走桥 `/api/session/:id/prompt`（v2）→ 因此两条路径**同时**需要 provider 可见性（legacy 配置 + v2 credential），这是最终样本的关键条件。

## 二、四值结论

| 项 | 四值 | 依据 |
|---|---|---|
| **root-auto 严格级（终止+起搏+根恢复）** | **PASS**（受控 provider 边界） | `phaseB/root_strict/result.json`：`root_strict_met=true`、`treeSilenceMs=10152 ≥ 9000`、`in_flight_any_during_busy=false`（27 次采样全空）、`terminated_by=f34d_hang_guard`、`cancelReason.source=arbiter`、`repacing delivered=true`、`continuation_upstream=1`、`root_recovered=true` |
| **C-f34-3** | **未闭合（条件：root-auto 子项已清）** | root-auto 阻塞项已 PASS；但本样本**未覆盖** Cherry dev / `cherry_main_action` 终止路径与 main-action `TerminalRecord`；T1/T8 仍为历史证据。不把 kernel-direct 样本冒充为主行动全绿 |
| **CP-f34-2** | **未闭合** | 同上 + E/D 双线全量签名未完成 |
| **CP-f34-final** | **未闭合** | 同上 + W2 残余 |

> **根恢复口径**：根经起搏续跑后产出 assistant 文本 `F34-RT-RECOVERED`；`/session/status` 对 idle 会话不保留条目（`final_status=null`），故“恢复”以**真实续跑上游请求 + assistant 消息文本**为判据，不以 status 条目为空判失败。

## 三、红队失败归因（可复算；即使最终成功也留痕）

| # | 尝试 | 失败现象 | 根因 | 证据 |
|---|---|---|---|---|
| A1 | v2 会话直接用 `lmstudio` 模型 | `ModelUnavailableError` | v2 Catalog 只认已连接 integration；无 credential 不可用 | `phaseA/probe_attack_vector.json` |
| A2 | connect credential + provider 返回 **HTTP 500** | 回合直接失败，无 busy/retry | **v2 `SessionRunner` 无 retry**；500 经内部 ~3 次瞬态重试后 `LLM.Error` 结束；legacy 的 `SessionRetry` 不覆盖 v2 | `phaseA/probe_attack_vector_v2.json` |
| A3 | connect credential + provider **挂起**（v2 prompt） | session `active=true` 但 `/session/status` 无 busy | v2 runner 不写 legacy `SessionStatus`；guard 读不到 busy | `phaseA/probe_hung_provider_v3.json` |
| A4 | 新建 location 目录 + 目录内 `.opencode/opencode.json` 自定义 provider + legacy prompt | `ProviderModelNotFoundError` | v2 创建的 session `location.directory` 收敛到 project root；嵌套目录 config 只作用于该目录实例，默认实例看不到 | `phaseA/probe_location_provider.json` |
| A5 | 项目配置加 `lmstudio` + dummy credential | 两栈均可达（legacy 2 次 / v2 1 次上游请求） | 条件成立 | `phaseA/probe_both_stacks.json` |
| A6 | 首次完整跑：legacy prompt **未带 `agent:"eureka"`** + `tick=1000` | guard `root session not present in scoped inventory` + 交替 `blind: stream stale` | ① legacy prompt 把会话 agent 落成 `build`，被 guard eureka-root 过滤；② `_stream_blind = stale_factor × tick`，tick=1s → 静默 3s 即 blind，先于严格门（9s） | `phaseB/root_strict/superseded_1654_guard/` + 最终修正 |
| A7 | **修正后完整跑** | **PASS** | `agent:"eureka"` + `tick=5000`（blind=15s，先过 strict=9s）+ `sse-read-timeout=30` | `phaseB/root_strict/run_165637/` |

**关键可复算纪律**（供后续同域红队复用）：

- 必须用 **挂起（never respond）**，不能用 500（v2 无 retry）。
- 必须用 **legacy prompt + `agent:"eureka"`** 才能同时拿到 `busy` 且不被 eureka-root 过滤。
- `tick` 必须使 `stale_factor × tick > strict_ms`，否则静默本身触发 `blind`（fail-closed），严格门永远到不了。
- repacing 走桥（v2）→ provider 必须在 **v2 Catalog** 可用；终止走 guard（kernel-direct 或主行动）→ provider 必须在 **legacy Provider** 可用。**两栈同时可见**是必要条件。

## 四、红先证 / 器械自检

`phaseB/red_first_redteam.py` → `phaseB/red_first.json`：
- **RED**（反事实断言，均期望 `AssertionError`）：`red_no_termination` / `red_not_recovered` / `red_strict_not_met` → **全部 AssertionError**。
- **GREEN**：13 项验收断言 → **全绿**。
- **器械自检**：16 项（run_dir/events/heartbeat、busy≥1、in-flight 采样≥10、hung 上游请求 + attack nonce、续跑上游请求、`MessageAbortedError`、恢复文本、config 精确还原、credential 已删、owner 不变、1234 释放、free≥6144）→ **全绿**。

## 五、资源与清理

| 项 | 值 |
|---|---|
| preflight free | 8665MB |
| postflight free | 8245MB |
| 共享核 4096 owner | 前 **25096** / 后 **25096** |
| 共享桥 8770 owner | 前 **23416** / 后 **23416** |
| 人类 Cherry 23333 | 未触碰 |
| 本地 provider 1234 | 关闭并释放 |
| 配置还原 | SHA256 前后一致 `76959c13…8982086c`；`reload` 后 v2 无 lmstudio |
| 临时 credential | `cred_…` DELETE 204 |
| 会话 | 已 `/session/:sid/terminate`；`/api/session/active` = 0 |
| 单案耗时 | **18.9s**（≤120s）；hard watchdog 150s |
| A4 探索工作区 | `test_reports/instances/dev-33-f34redteam/rt-workspace/`（仅该 location 的探针工作区；未改全局配置；不影响默认 location；保留作失败归因） |
| 探针会话 | 各次探针会话均已 terminate，保留在核 DB（inert；未做破坏性删除） |

## 六、证据索引

| 文件 / 目录 | 内容 |
|---|---|
| `phaseA/probe_*.json/py` | 攻击向量探索与失败归因（A1–A5） |
| `phaseB/run_root_strict_redteam.py` | 最终红队驱动器（可复跑） |
| `phaseB/root_strict/result.json` | 最终 PASS 结果（全部字段） |
| `phaseB/root_strict/run_165637/guard/{events.jsonl,heartbeat.json,guard.log}` | guard 真实事件/心跳（**权威 run**） |
| `phaseB/root_strict/superseded_1654_guard/` | 修正前 run（stale event-file 重用 + agent/tick 问题），仅作失败归因 |
| `phaseB/red_first_redteam.py` / `phaseB/red_first.json` | 红先证两跑 + 器械自检 |
| `phaseB/ATTACK_DESIGN.md` | 攻击设计与边界/不可外推性 |
| `phaseB/SUMMARY.md` | 本次 run 摘要 |
| `phaseB/gate_package.md` | 返回上级的闸门包（证据 + 选项 + 待决） |
| `MANIFEST.sha256.json` | 证据文件完整性 |

## 七、不宣称事项

- ❌ 不宣称 C-f34-3 全绿（Cherry main-action 终止路径 / main-action TerminalRecord 未在本样本覆盖）。
- ❌ 不宣称 CP-f34-2 / CP-f34-final 闭合。
- ❌ 不把受控 provider 上游外推为“真实模型/真实上游故障”样本。
- ❌ 不宣称 T1/T8 在当前版本重跑通过（维持历史证据口径）。
- ❌ 不把 `final_status=null` 写成“未恢复”（恢复以续跑上游 + assistant 文本为判据）。
