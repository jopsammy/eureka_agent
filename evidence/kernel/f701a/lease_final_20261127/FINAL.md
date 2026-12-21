# f701a · prokaryon 租约心跳修复 —— 最终整合报告（FINAL）

- 生成：2026-11-27（UTC）；角色：中层整合（不自闭合）；最终 GN-004 复核由主线程提交。
- 最终冻结代码：`modules/模块i_EurekaProkaryon/session/execution.py`
  sha256 = `3eafe81d6575af3d10a16c73c246eb9217702f513c354a4b2216eaa7dd301059`（= 红队 Phase C `C1_frozen.json`）。
- 变更档：`.trae/documents/20261127_模块i_租约心跳默认TTL修复.md`（第一～五轮补记）。
- 结论分层（不以单一 FIXED 覆盖全部）：
  1) **核心缺陷（正常长阻塞 → 静默丢写）= FIXED（含进程级实机）**；
  2) **鲁棒性容错 = 第四轮窗口内退避重试**（k≤4 恢复；k≥5 可见过期）；
  3) **契约级 open = G1 / G2**（见 §5）。

## 1. 修复链（根因 → 修复 → 加固 → 红队）

| 阶段 | 内容 | 关键证据 |
|---|---|---|
| 根因 | 心跳 cadence `ttl/3`（默认 10s）> 续租 margin 5s ⇒ beat 落在到期点，renew 必 STALE，旧心跳一次失败即永久停跳（静默） | `lease_heartbeat_review_20261126T161950Z/`（A/B/C + REPORT） |
| 修复 | cadence 由 margin 推导（≤margin/2，默认 2.5s）；失败计数+probe；`FENCING_STALE` fail-closed、不 re-acquire | 同上；`test_f701a_lease_heartbeat.py` |
| 加固 | R1/R2/R3/R4：终态 fail-closed、锁超时可见、legacy 起心跳、墙钟/TTL 错配可观测；legacy 续租失败安全收敛 | `lease_hardening_20261127T034139Z/` |
| B3 收口 | 红队打穿「容错窗过窄」：窗口内退避重试（5 次尝试，0.2/0.4/0.8/0.8s）；耗尽→`retry_exhausted` 可见过期 | `lease_hardening_20261127T050637Z/round4/` |
| 红队终验 | Phase B（pre-round4 `D6B34A1C…`）实证 B3；Phase C（final `3EAFE81D…`）复跑 C2 k 矩阵/回归/healthz | `lease_redteam_20261127T114213Z/phaseB|phaseC/` |

## 2. 最终 sha256（关键文件）

- `execution.py` = `3eafe81d6575af3d10a16c73c246eb9217702f513c354a4b2216eaa7dd301059`
- `test_f701a_lease_renew_retry.py` = `2ad0fc0b1e0ff1c3de7b41a808c1cf424002c1eff7117064de65b246263923fe`
- 其余（heartbeat/hardening 测试、变更档、round4 证据）见 `lease_hardening_20261127T050637Z/round4/sha256.txt`。
- 红队 C1 复核：prod = frozen = `3EAFE81D…301059`（`phaseC/C1_frozen.json`，各 arm 前后不漂移）。

## 3. 测试矩阵与计数

| 轮次/套件 | 结果 | 证据 |
|---|---|---|
| 第一～三轮：心跳 RED/GREEN + 去 flaky 5× + 默认 TTL slow30 适配器 | GREEN；slow30 适配器 PASS 33.7s（preflight avail **8587.9MB**） | `lease_heartbeat_review_20261126T161950Z/`（RED/GREEN 及 adapter_runs） |
| 第三轮残余加固（R1–R4） | RED 4 failed/2 passed；GREEN 6 passed；全量 81 passed/1 skipped | `lease_hardening_20261127T034139Z/` |
| 第四轮 B3 容错窗 | RED 6 failed/1 passed；GREEN 7 passed；全量 **88 passed / 1 skipped / 0 failed / 无 warning** | `lease_hardening_20261127T050637Z/round4/` |
| 适配器（第四轮） | 新套件 PASS 2.1s；heartbeat PASS 39.7s；hardening PASS 55.9s；回归组 PASS 10.7s（70 passed） | `round4/logs/adapter_*.txt` |
| 回归明细 | e12 8 + tx6 1 + execution 20 + a1_model 41 + hardening 6 + heartbeat 5(+1 skip) + renew_retry 7 = **88 passed / 1 skipped** | `round4/logs/reg_*.txt`、`reg2_*.txt` |
| healthz（exec shard additive） | 三键存在；k=5 后 `lease_lost_total≥1` | `round4/logs/healthz_counters_*.json` |

## 4. 进程级实机 arm 表（红队）

> Phase B 冻结 `execution.py=D6B34A1C…`（第四轮前）；Phase C 冻结 `3EAFE81D…301059`（final）。B3 的 FAIL 与 C2 的 PASS 是修前/修后两跑。

| arm | 四值 | 关键数字 / 判据 |
|---|---|---|
| B1 真 provider 长阻塞 | **PASS** | 2/2 轮 42.21/42.20s，completed，lease_expired=0，span 41.98/42.03s，model=deepseek-flash；neg PASS |
| B2 挂起 34s 后恢复 | **PASS**（可见 fail-closed） | `idle/lease_expired`=1、terminal=0、`lease.lost` probe、renew_failed rem=-9044ms；neg（1s）completed |
| B3 续租失败 k 注入（pre-round4） | **FAIL**（缺陷实证） | k1 PASS；k2/k3/k5 FAIL：第 3 拍 `remaining=-131ms`→STALE→idle/lease_expired |
| B4 reclaim 竞态（6 trials） | **PASS** | t1–t6：terminal=1 + idle=1、无共存/无重复；stall 5–9s |
| B5 并发两会话 | **PASS** | A 41.35s completed、B 0.55s completed；lease_expired=0 |
| B6 dev 隔离栈 | **PASS** | 2/2 rounds completed；lease_expired=0；span 41.5/41.96s；`render_visibility=undecidable(cdp/budget)` |
| C2 B3 复跑（final） | **PASS** | k0 55.1s / k1 55.3 / k2 55.8 / k3 56.6 / k4 57.4：全 completed、无过期、token 前进；k5 → interrupted + idle=1 + lease_lost + span 30.0s（可见过期） |
| C3 回归（B1/B2/B4） | C3_B1 **PASS**；C3_B2 **PASS**；C3_B4 **FAIL** | B1 41.55s completed；B2 可见 idle/lease_expired（terminal=0）；C3_B4 真值 **1/2 terminal**（trial1 `kgighvutjo` seq0–3 无 terminal；trial2 `d2xvpfqghm` seq4 有 `session.terminal(token=3)`，但叶 `events.jsonl`/trial 文件漏采 seq4 ⇒ 叶报告 2/2 为采集漏采）；收口形态属 E12 既有，**是否本轮引入 = 不可判定**，G1 保持 open |
| C4 healthz | exec **PASS** / router **FAIL** | shard 三计数 Δ=k、k5 lost Δ=1；router `:23554/healthz` 未聚合 → G2 |
| C5 延迟放大对抗 | **PASS**（可见 fail-closed，**由读路径 reclaim 触发**） | k=4+1.2s/失败 rem=-1317ms；k=3+1.8s/失败 rem=-1162ms；`lease_lost_probe=false`、`lease_lost_total Δ=0`、renew_failed=4×`EUREKA_NOT_READY` ⇒ 收口来自读路径 reclaim（非心跳自身 lease.lost） |

## 5. 残余与契约级 open 项

- **G1 租约过期收口 = `idle` 无 `terminal`**（`[已证实]`，C3_B4 真值 **1/2** + Phase C 中层复核）：心跳先判旧 token STALE → `terminal.fallback_failed`（过期 token 被拒）→ reclaim 落 `idle/lease_expired` 时 **durable 无 terminal**（trial1）；若 reclaim 先到则新 token 成功写 `terminal`（trial2 seq4）。
  - 既有语义 `20261118_模块i_lease回收.md` U-3：回收终止为 idle，`TERMINAL_REASONS` 为冻结契约，要 terminal 须 s0601。
  - 待裁：**A** 接受 idle/lease_expired 为收口语义（无契约变更，消费者按此处理）；**B** s0601 新增终态 reason。
- **G2 full-kernel 租约计数未聚合**（`[已证实]`，C4_router）：router `healthz` 不含三键；生产 `lease.lost` 探针被 Pool stderr 丢弃，外部仅 idle durable 可见。
  - 待裁：**A** 不聚合（现状）；**B** router 定期抓 shard `/healthz`（跨进程只读接口，需契约评审）。
- **回收依赖读路径**：`state()` / `list_sessions()` 触发 reclaim，无后台定时器；心跳死亡后任何 `GET /session*` 仍会杀 turn（B2/C3_B2 的可见收口路径）。**C5 的可见收口即此路径**（`lease_lost_probe=false`、`lease_lost_total Δ=0`，由读路径 reclaim 落 `idle/lease_expired`），不是心跳自身 `lease.lost`。
- **容错边界**：k≤4 由退避重试恢复（C2）；k≥5 按设计可见过期；**latency-amplified（C5）仍可过期但 visible**；墙钟/TTL 错配仅可观测；`_renew_exhausted` 真实等待受剩余+2s/safety 墙约束。
- legacy 生产行为为 `[推断]`（测试双 FakeEventPort 不校验过期；生产 store 会拒绝过期 append）。
- **UI/CDP e2e 未闭合 = `BLOCKED`**：B6 `drive=kernel-http`、`cdp_reachability=false`、`render_visibility=undecidable(cdp_or_budget_unavailable)`（CDP 握手超时）；且受既有 G20/H1/H2 渲染缺口影响，**不与租约缺陷混判**。**核 truth 已闭合**（2/2 completed、lease_expired=0），**UI 侧未闭合**。
- **F 叶 n=4「4/4 丢 terminal」不采信**：`phaseC/F_B4/` 零产物（无 summary/trial/DB）⇒ 判 `UNDECIDABLE`（证据缺失），**不入结论**；B4 仅以已落盘、可复算的 `C3_B4`（真值 1/2）为准。
- **环境债（非本轮引入，不在本轮结论内）**：观测到 **70+ 个 2026-11-26 起创建的 `aep.shard_worker --port 0` 孤儿进程**；未按名清理（§4.15 禁按名清场），需环境侧有界清理（按自身 PID 树/owner 精确处置）。
- **G1 成因补充（B4 2/2 vs 1/2）**：有序竞态——(a) `terminal.fallback` 用旧 token 被拒 → 只剩 `idle(lease_expired)`；(b) reclaim 先到 → 新 token 成功写 `terminal`。GN-004 只读复算 truth.db 得真值 **1/2**（trial1 seq0–3 无 terminal；trial2 seq4 `session.terminal(token=3)`）；叶 `events.jsonl`/trial 文件**漏采 seq4** → 误报 2/2。收口形态属 E12 既有，**是否本轮引入 = 不可判定**，G1 保持 open。
- **cosmetic**：死常量 `LEASE_HEARTBEAT_MAX_CONSECUTIVE_FAILURES=3` 已无引用；本轮**不改代码**（冻结 sha `3EAFE81D…301059`），待下次改动清理。

## 6. 证据索引（相对工程根）

- `test_reports/f701a/lease_heartbeat_review_20261126T161950Z/`（根因/A/B/C/REPORT/round1-2 证据）
- `test_reports/f701a/lease_hardening_20261127T034139Z/`（R1–R4）
- `test_reports/f701a/lease_hardening_20261127T050637Z/round4/`（B3 容错窗、sha、adapter_runs、REPORT_R4）
- `test_reports/f701a/lease_redteam_20261127T114213Z/`
  - `phaseB/B1..B6`、`phaseB/leafB_summary.json`、`phaseB/MIDDLE_VERIFY.md`
  - `phaseC/C1_frozen.json`、`phaseC/C2/k0..k5`、`phaseC/C3_B1|C3_B2|C3_B4`、`phaseC/C4_healthz/`、`phaseC/C4_router/`、`phaseC/C5/`
  - `phaseC/D_SUMMARY.md`、`phaseC/E_summary.json`、`phaseC/MIDDLE_VERIFY.md`
  - **数值勘误**：`phaseB/MIDDLE_VERIFY.md` 的 B1 span 数值有误（写 55.1–55.3s）；**以 `phaseB/B1/verdict.json` 的 41.98/42.03s 为准**（不改他线文件）。
  - **F 叶**：`phaseC/F_B4/` 零产物 ⇒ F 叶 n=4 结论 `UNDECIDABLE`（证据缺失），**不入结论**。
  - **C3_B4 采集缺口**：`phaseC/C3_B4/main/events*.jsonl` 漏采 trial2 seq4；真值以 GN-004 只读复算 truth.db（1/2）为准。
- `.trae/documents/20261127_模块i_租约心跳默认TTL修复.md`（六轮补记）
- `.trae/documents/20261118_模块i_lease回收.md`（G1 既有语义 U-3）
