# F702 面-B · A1（投递复用）/ A2（终态 /state）live 腿 — 判定

> run：`test_reports/f702/livebackfill/l1/run-20261126T054659Z/`
> **判定 owner ≠ 实现者**：本文件为**叶（live 回填）视角判定 + 待独立复核**；不构成 A1/A2 点闭合。
> 装置：隔离 prokaryon 核 23471 + 专用桥 8793 + 真模型 `deepseek-flash`（无 Electron）。
> 参照：`test_reports/f702/a/a1/run-20261125T161046Z/`（机制级）、`a2/run-20261125T164110Z/`（机制级）。

## 0. 前置与门

- provider key：可得（`read_provider_config` 返回 api_key，只读注入 env，未打印/未落盘）。
- 资源门：avail ≈13.4GB（≥6144）；本进程 RSS≤1GB；串行。
- prereg 门：本 run 为 live 回填（无新 prereg 阈值）；判据/阈值沿用 A1/A2 机制级 prereg + checklist §二（A1：端口速率≈0 / 无 10048 / 21/21 / ledger_but_not_live=0；A2：200 / p95≤5ms / TX4 14/14 / 503=0 / exactly-once）。
- offset：47（登记两行：领用/释放）。

## 1. A1 四项 live（单流 / 21 会话 / 真模型）

| 判据 | 阈值 | live 实测 | 值 | 证据 |
|---|---|---|---|---|
| ①单流新建连接速率≈0 | `≤0.1 /s` | **0.0 /s**（r1 空闲窗 30.0s：baseline 15 客户端口 → 窗内 0 新端口；r2 5s 辅：0.0） | **PASS** | `round-r1/summary.json m1` |
| ②无未处理 WinError 10048 | `==0` | **0**（核 kernel.log + 桥 bridge.log + SSE error 全 0 命中） | **PASS**（passive live；注入吸收=机制级已 PASS） | `round-*/summary.json m2` |
| ③21/21 terminal 投递 | `==21` | **21**（r1 11/11 + r2 10/10，均经**同一**核全局 SSE 流收到 `session.terminal`） | **PASS** | `round-*/sse_frames.json`、`summary.json sessions` |
| ④`ledger_but_not_live=0` | `==0` | **0**（DB `session.terminal` 21 会话 ×1；未投递=0） | **PASS** | `aggregate.py`（DB 对账） |

- 明细：21 会话 prompt→terminal 帧 latency 505–1369ms；DB 21 `message.assistant`（真模型，文本「好的」）；21 终态全 `reason=completed`。
- m1 采样口径：对**核进程自身 → inline gateway 端口**的 loopback 新建连接采样（含 TIME_WAIT 客户端口）；桥启动前度量以隔离归属。

## 2. A2 五项 live（桥 `/api/session/{id}/state` / 21 终态会话）

| # | 判据 | 阈值 | live 实测 | 值 | 证据 |
|---|---|---|---|---|---|
| c1 | /state 200 | `==200` | **21/21 status=200** | **PASS** | `round-*/summary.json sessions[*].state_status` |
| c2 | p95 ≤5ms | `≤5`（**投影计算**，prereg m2 口径） | **投影 p95=2.0062ms**（n=21，nearest-rank；样本 0.958–4.629ms） | **PASS** | `verdict.json criteria.A2.c2` |
| c3 | TX4 14/14 字段 | `==14/14` | **21/21 会话 14/14**（`tx4_missing=[]`） | **PASS** | `round-*/summary.json tx4_*` |
| c4 | 503=0 | `==0` | **0**（非 200=0） | **PASS** | 同 c1 |
| c5 | exactly-once | 每 run `terminal_count==1` | **21/21**（每会话 durable `session.terminal` 恰 1 条） | **PASS** | `aggregate.py`（DB count） |

### 2.1 披露项（非 prereg m2 口径）：/state 端到端 HTTP 延迟

- `GET bridge:8793/api/session/{id}/state` 端到端 p95 = **2007.952ms**（n=21）：冷起首调 ≈2.0–2.4s，稳态 ≈0.51s/次。
- 归因：适配层 `fetch_session_state` 每次 terminal 投影前会 `_tx_find_terminal_event` →
  `_tx_replay_raw_events`（SSE 回放，`_TERMINAL_REPLAY_IDLE_S=0.5` 主导）；该回放**不在**
  a2 prereg `m2_state_p95_ms`「进程内投影」口径内（机制级 green 亦以 monkeypatch 直喂事件排除回放）。
- 结论：c2 按 prereg 口径 **PASS**；e2e 延迟作为**观察/残差**单列（非 A2 判据失败），供面-B leader 裁定是否登记为性能残差。

### 2.2 14 字段清单（`u0_kernel_adapter._TERMINAL_PAYLOAD_MARKERS`，21/21 全命中）

`terminal`（/state.terminal 视图非空）· `terminal_seq`（事件 data）· `terminal_id` · `terminal_event_id` · `terminal_reason` · `terminal_confirmed`（=true）· `transaction_id` · `idempotency_key`（事件 data）· `scope_kind` · `scope_digest` · `cascade_policy` · `confirmed_at` · `accepted_at` · `fencing_token`。
解析＝live `/state` body（顶层 + `terminal` 视图）∪ live durable `session.terminal` 事件 data（与 a2 探针一致）。

## 3. 清理

- 每轮：bridge `--stop`（guard path，rc=0，guardKilled+bridgeKilled）+ kernel `taskkill /PID /T /F`（本自起 PID）；端口 FREE 复核（kernel/bridge/gateway）。
- run 后复测：23471 free / 8793 free；共享核 23336 / 桥 8770 / HSG 8779 仍 OPEN（他人持有，未触/未重启）；4096 / 人类 Cherry 23333 free。见 `ports_snapshot.json`、`round-*/cleanup.json`。

## 4. 是否发现真实缺陷

- **A1 / A2 判据范围内：未发现真实缺陷**（九项 live 全绿；真实核+桥+真模型）。
- **观察（非 A1/A2 判据，交面-B leader 裁定；本叶未修）**：
  1. **AEP 自适应缩容会 `drain` 正在跑的会话 → 收口为 `interrupted`**：非受控 recon（autoscaler on，7 shard / 少数会话）下 prompt 约 0.5–0.8s 即 `session.terminal(reason=interrupted, cause=user_interrupt)`，无 assistant 文本。属 AEP `shrink_to → router.drain` 对 busy 会话的既有语义，与 A1/A2 正交；本 run 以 `EUREKA_AUTOSCALE=0` 受控条件隔离（21/21 `completed`）。**非本叶修复范围**，flag 供裁定。
  2. **/state 端到端延迟**（§2.1，回放 0.5s 主导）：非 prereg m2 口径，单列观察。

## 4.1 附：OFFSET_REGISTRY 编码往返事故与恢复（透明留痕）

- 误操作：登记 offset 47 的 RELEASED 时间戳时，用
  `(Get-Content | Set-Content -Encoding UTF8)` 往返，PowerShell 5.1 以 ANSI(cp936) 读入
  无 BOM 的 UTF-8 → 中文被转码为 mojibake，随后被 UTF-8 写出。
- 恢复：以 `mbcs`（Windows 活动 ANSI 码页）反向编码 + UTF-8 解码，还原至**编辑前等价**
  （首屏逐行核对与编辑前一致；`多开并行`/`已释放`/`共享核`/`保留段`/`R15 W1-E14`/`dev-64`/
  `8772`/`strict6` 等关键内容均在场）。
- 现状：文件为 UTF-8 无 BOM；中文正文主体清晰；**残留 `�?` 处（1628 处）为编辑前既有
  多处 lossy 码点 + 个别往返不可逆码点**（如行首 `计划面）`、`面-B` 的 `面`），非本次新增
  数据丢失；操作字段（offset/端口/日期/`IN_USE`/`RELEASED`/证据路径）ASCII 完整。
- 备份：事故态字节 `_registry_corrupted_backup.md`（同 run 目录）。
- 建议：面-B leader 若持有该表近期干净副本，可据此覆盖恢复编码；本叶不再二次改写他人行
  （仅保留 offset 47 两行）。

## 5. 残余 / 回退

- live 证据以单 run 两轮（r1 11 + r2 10）串行构成；无重试、无超墙。
- 受控条件 `EUREKA_AUTOSCALE=0` 已在 MANIFEST §二 明示（仅隔离 A1/A2 无关 churn；不改产品代码/契约）。
- **不宣称 A1/A2 点闭合**：本 run 只补 live 证据；闭合由面-B leader / GN-004 观察 / 人类裁决。
