# 攻击设计：root strict 严格级（f34 红队）

## 1. 判据（代码真值）

`modules/模块0_核适配层/f34_hang_guard.py`：

- `_candidate`（:1545-1577）：`busy` ∧ ¬awaiting ∧ window resolved ∧ warm-up ∧ session/tree 静默 ≥ window ∧ descendants safe。
- root 分支（:1641-1689）：`stream_mode` 必需；`root_mode=strict`；`strict_ms = root_strict_windows × window`；**`tree_silence ≥ strict_ms` 且 `not in_flight_part`** 才 `terminate`；否则 `root_strict_pending`。
- `_stream_blind`（:1085-1107）：`now - lastFrame > stale_factor × tick_ms` ⇒ `blind`（fail-closed，先于 evaluate）。
- 终止（:1817-1969）：kernel `/session/:id/terminate`；`--no-main-action` 时 `terminatedBy=f34d_hang_guard`。
- 起搏（`f34_eureka_guard.py:1093-1187`）：`_schedule_root_repacing` → 桥 `POST /api/session/<sid>/prompt` + `CONTINUATION_TEXT` → 事件 `root_repacing_attempt/result`（`syntheticContinuation=true`、`originSource=synthetic_inherited`）。

## 2. 必要条件推导

| 条件 | 为什么 | 构造 |
|---|---|---|
| `busy` | guard 只仲裁非 idle | legacy prompt `POST /session/:sid/message`（v2 runner 不写 `/session/status`） |
| 无 in-flight tool | strict 分支显式豁免 in-flight | 不调用工具；provider 调用挂起 |
| 事件静默 ≥9s | strict = 3×window(3000) | provider 接受请求后**永不响应**（无 delta） |
| 不被 root 过滤 | guard 只保留 `agent=eureka` 根树 | legacy prompt payload 显式 `"agent":"eureka"` |
| guard 不先 blind | blind 阈值 = stale_factor×tick | `tick=5000` ⇒ blind=15s > strict=9s；`sse-read-timeout=30` |
| 终止 | kernel `/terminate` | guard `--root-mode strict`（默认） |
| 起搏 + 恢复 | 桥走 v2 `/api/session/:id/prompt` | provider 必须**同时**在 v2 Catalog 与 legacy Provider 可见 |

## 3. 受控上游（唯一替换件）

- 本地 `127.0.0.1:1234`（lmstudio 目录默认端点）真 OpenAI-compatible：
  - 非续跑 POST：读入请求体后**保持连接、不写响应**；
  - 含 `CONTINUATION_TEXT` 的 POST：返回合法 SSE（`F34-RT-RECOVERED`）。
- 可用性注入（临时、精确还原）：
  1. `.opencode/opencode.json` 追加 `provider.lmstudio = {"name":"LMStudio"}`（legacy 可见）；
  2. `POST /api/integration/lmstudio/connect/key`（v2 Catalog 可见，dummy key）。
- 收尾：`DELETE /api/credential/:id` + 配置文件字节级还原 + `POST /config/reload`；SHA256 前后一致。

## 4. 边界与不可外推性

- **是**真实：核 4096（owner 25096）、桥 8770（owner 23416）、guard 代码、SSE `/event`、legacy prompt、`/session/:id/terminate`、session runner。
- **不是**真实：provider 上游（本地挂起/恢复；非真实模型推理）；provider 可用性（临时 config + dummy credential）。
- **未覆盖**：Cherry dev/渲染层；`cherry_main_action` 终止传输；main-action `TerminalRecord`；T1/T8 当前版本重跑。
- 因此：本样本证明 **guard 侧 root strict 判据 + 终止 + 桥起搏 + 根恢复机制**；**不外推**为“Cherry 端到端主行动链全绿”。

## 5. 复跑命令（≤5min，代码级 deadline）

```powershell
python D:\eureka_agent\test_reports\f34\w1\redteam_20261104\phaseB\run_root_strict_redteam.py
python D:\eureka_agent\test_reports\f34\w1\redteam_20261104\phaseB\red_first_redteam.py
```

前置：free ≥6144MB；4096 owner=25096；8770 owner=23416；1234 FREE；`.opencode/opencode.json` SHA256 = `76959c135dc1d72afbb281aa9b58a6cd78c6adddf65d8687271001ff8982086c`。脚本内 preflight 不满足即 `BLOCKED`（不注入）。
