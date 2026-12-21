# F702 面-B · D1/D2/D3 LIVE 回填 · verdict（四值逐条）

> **判定 owner = 本叶（执行）；整体仍 `待独立复核`**（owner ≠ reviewer）。不宣称产品全绿。
> run = `20261126T055302Z`；证据目录 = `test_reports/f702/livebackfill/l3/run-20261126T055302Z/`。
> 判据来源 = 面 `face-checklist` §二 D1/D2/D3；父 `topology` §八 brief；本任务书 D1–D3 五项。
> **运行形态 = main-process harness（vitest main project）+ 真隔离核 + 专用桥 + 计数反代；不是 Electron/DOM live**（未起 dev/Cherry；诚实标注）。
> 装置/端口/manifest = `MANIFEST.json`；原始请求计数 = `proxy_kernel.jsonl` / `proxy_bridge.jsonl`；清理 = `cleanup.json`。

## 总览

| 点 | 四值 | 一句话 |
|---|---|---|
| **D1** | **FAIL（部分）** | 机制级 a/b/c（无 4096 / fail-closed / 计数器）live 全 PASS；**d「设合法 env 后恢复正常」live FAIL = 真实缺陷**（见 §D1 缺陷）。 |
| **D2** | **PASS** | 空闲 0 请求；活跃无 1Hz（2.5s 仅 1 次热扫）；事件驱动恰 +1；增量含 `start=`；安全扫 ≤1/间隔不叠加。附 prokaryon 侧 `start` 未生效的次级观察（§D2 附注）。 |
| **D3** | **PASS** | 真终态 `terminal_confirmed ⇒ completed`；零事件看门狗走 `/state`；`/state` 不可用 ⇒ fail-closed reject；**全程 `/message` 请求计数 = 0**。 |

---

## D1 —— 去 4096 暗路 / fail-closed（`sections.D1`）

| 判据 | 四值 | 证据（可复算） |
|---|---|---|
| **a** 不设 `EUREKA_KERNEL_BASE_URL` → 全链路无 `:4096` 连接尝试 | **PASS** | `harness_result.json §D1.unset`：`zero_fetch_calls=true`、`zero_kernel_proxy_requests=true`、`no_4096_attempt=true`；`fetch_log.D1_unset=[]`；`proxy_kernel.jsonl` 该相试期 0 条。 |
| **b** fail-closed（显式错误，不静默回落） | **PASS** | `listKernelSessionsFromKernel()` 抛 `EUREKA_KERNEL_BASE_URL`；`__resolveKernelMirrorBaseUrlForTest()` 亦抛（`resolver_fail_closed=true`）。 |
| **c** 拒绝/未配置计数器递增 | **PASS** | `unset.rejected_counter=1`；`valid.rejected_counter=0`、`valid.succeeded_counter=2`。 |
| **d** 设合法 env 后恢复正常 | **FAIL（真实缺陷）** | env 置为真核代理后：解析成功（succeeded=2）、请求全部命中合法基址、且无 4096；但 `listKernelSessionsFromKernel()` **reject `kernel session list HTTP 400`**（`valid.resolved=false`）。见下缺陷。 |

### D1 缺陷（真实，停手返回，不修）

**一句话**：当 `EUREKA_KERNEL_BASE_URL` 指向 prokaryon 核时，`listKernelSessionsFromKernel()` **必然失败**——v2 `/api/session` 不存在（404），旧路由兜底默认 `limit=3000` 超过 prokaryon 硬上限 `200`（400）；即 D1「合法 env 恢复」在实际 prokaryon 形态下无法达成。

**最小复现**（隔离核直连，`repro_d1.json` / `repro_d1.py`，本 run 实测状态码原文）：

| 请求（真 prokaryon 核 23462） | 实测 |
|---|---|
| `GET /api/session?limit=200` | **404** `EUREKA_SESSION_NOT_FOUND`「未知路径: GET /api/session」 |
| `GET /session?limit=3000`（EAS legacy 默认） | **400** `EUREKA_BAD_REQUEST`「limit 必须在 1..200」 |
| `GET /session?limit=200` | **200** `{"sessions":[],"next_cursor":null}` |
| `GET /session?limit=200&start=1` | **200**（`start` 被忽略，见 D2 附注） |
| 桥 `GET /api/session?limit=200` / `/session?limit=200` | **404**（桥未暴露 list） |

**归因行号**：
- `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:9821-9823` —— `KERNEL_MIRROR_LEGACY_LIMIT` 默认 **3000**。
- 同文件 `:9913-9926`（`listKernelSessionsLegacy`）—— `!response.ok` 即 `throw new Error('kernel session list HTTP '+status)`（对 400 非降级）。
- 同文件 `:9911-9994`（`listKernelSessionsFromKernel`）—— v2 `/api/session` 4xx→null 后转旧路由，旧路由 400 直接抛。
- `modules/模块i_EurekaProkaryon/readmodel/query.py:34` `_MAX_LIMIT = 200`；`:284-286` `_check_limit`（>200 抛 ValueError→400）。

**性质**：D1 本叶写面（resolver/计数器）无误；缺陷在 **R17 时代 legacy 兜底默认值 vs prokaryon 上限** 的跨面集成缺口（暴露于 D1 live 腿）。**按任务纪律：停手返回，不写产品修复。**
**建议修法（仅建议，未实施）**：legacy 下限取 `min(KERNEL_MIRROR_LEGACY_LIMIT, 200)` 或对 400/limit 越界做截断重试；或将 prokaryon 清单语义并入内核 v2 `/api/session`。属 R17/面-B 集成交接，非本叶写面。

---

## D2 —— 热扫改事件驱动 + 增量（`sections.D2`，PASS）

> 计数口径：`/session`（prokaryon legacy list）= 每次热扫 1 条（v2 `/api/session` 在 prokaryon 恒 404，单独计 `v2_404_count` 不入扫次）。

| 判据 | 四值 | 证据 |
|---|---|---|
| **①** 空闲期请求速率 ≈0（不再 1 req/s） | **PASS** | `d2.idle.legacy_list_requests_2600ms=0`（无活跃 turn，热扫自停）。 |
| **②** 活跃期无 1Hz + 增量含 `start=` | **PASS** | 活跃 + 安全间隔 60s：2.5s 内 `/session` = **1**（1Hz 应为 ≈2–3）；`d2.incremental.second_query="limit=200&start=1795672847326"`（`second_has_start=true`）；`d2.event_driven.delta_after_event=1`（`session.created` 触发恰 1 次增量扫）。 |
| **③** 低频安全扫存在且不叠加（间隔内恰 1 次） | **PASS** | 安全间隔 1500ms，按间隔对齐采样：`at_1_6s=2 / at_3_1s=3 / at_4_6s=4`；`delta_1_2=1, delta_2_3=1`（每 1.5s 恰 +1，间隔内不叠加）。 |

原始请求序列（`fetch_log.D2_kernel`，尾部为增量 `start=`）：
```
/api/session?limit=200            (v2 → 404)
/session?limit=200                (legacy → 200, 首屏)
/api/session?limit=200&start=...  (v2 → 404)
/session?limit=200&start=...      (legacy → 200, 增量)
...
```

**D2 附注（次级观察，非本点判据失败）**：prokaryon `/session` **忽略 `start=`**（repro：`/session?limit=200&start=1` 返回与无 start 相同的 `{sessions,next_cursor}`；时间下界语义未实现）——即 EAS 侧已发增量请求（判据成立），但 prokaryon 侧行数不因 `start` 而减少（仍按 cursor/created_at 分页）。能否观测到「行数下降」需内核支持 `start`（time_updated 下界）或 v2 cursor。登记为跨面契约观察，未在本叶处理。

---

## D3 —— 看门狗证据源 canonical `/state`（`sections.D3`，PASS）

| 判据 | 四值 | 证据 |
|---|---|---|
| **①** 零事件场景不重放 `/message`（计数=0） | **PASS** | 真 SSE（`/api/event`）+ 缩短 watchdog idle(500ms)：看门狗对账 **`/state`×3、`/message`×0**（缺失会话→不可达→3 重试→reject；`zero_event_no_message`）。 |
| **②** 证据源不可用 → fail-closed（不得「无证据=已收敛」） | **PASS** | 代理对 `/state` 注入 502：`outcome=rejected`（`settleReject`）、`/state`×3、`/message`×0（`d3.fail_closed`）。 |
| **③** 终态判定仍正确 | **PASS** | 真 completed turn（`terminal_confirmed=true,state=terminal,reason=completed`）→ `reconcileTurnState ⇒ "completed"`；`/state`×1、`/message`×0（`d3.terminal_completed`）。 |

`D3_bridge` 原始序列（全 `GET`，**无一条 `/message`**）：
```
/api/session/<completed_sid>/state
/api/event
/api/session/ses_l3_probe_absent/state  ×5
```
**D3 器械自检**：`/api/event` 真连（实 SSE）；`/state` 命中真桥（真 SessionStateView，`parseKernelSessionStateData` 通过）；`/message` 全程 0。

---

## 清理（`cleanup.json`）

- 桥：`u0_bridge_standalone --stop`（本 run 自 guard）rc=0，`guardKilled=true, bridgeKilled=true, pidfileRemoved=true`。
- 核：`taskkill /T /F <own pid>`（3924）。
- 端口：`kernel/bridge/kernel_proxy/bridge_proxy` 全 **FREE**。
- 共享面（23336/8770/8779/4096、f42 offset11、人类 Cherry 23333）**未触**；未按名清场；未重启共享核/桥。
- 临时 harness 已从 `cherry-studio-v1.9/.../__tests__/` 删除（`harness_removed=true`；模板留存于本 run 目录）。

## 装置与诚实边界

- **main-process harness**：EAS 生产码在 vitest main 环境运行；`SessionService`/`OpenCodeKernelManager`/`apiServer utils` 按 D1/D2/D3 单测同款 mock（非被测面）；被测机制（resolver / 热扫 / 对账）为真码，HTTP 为真请求。
- **非 Electron/DOM live**：未起 dev/Cherry；D5/C5 式事件流等效不等同 Electron DOM live。
- 资源门：avail before 12941MB / after 12854MB（≥6144）；整轮 ≈39.5s（≤300s）；单例 ≤120s。

## 结论（不夸大）

- **D2 = PASS、D3 = PASS**（live，真核+真桥+真 EAS 码；请求计数原始日志在案）。
- **D1 = FAIL（部分）**：机制 a/b/c live PASS；**d 恢复 = 真实缺陷**（prokaryon 无 v2 + legacy 默认 3000 > 上限 200），已按纪律**停手返回 + 最小复现 + 行号**，未改产品代码。
- 整体 **待独立复核**（owner≠reviewer）。
