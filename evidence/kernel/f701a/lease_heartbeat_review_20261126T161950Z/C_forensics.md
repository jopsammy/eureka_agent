# f701a · 叶C — 租约心跳取证与归因（C_forensics）

- **角色**：叶C（只读取证/归因；不宣称闭合，不越级）。
- **组级契约**：`test_reports/f701a/lease_heartbeat_review_20261126T161950Z/CONTRACT.md`（已读，冻结 v1）。
- **写面**：本文件（唯一交付物；按指派未另建 `logs/`，命令原始输出直接内嵌于 §9/§6）。
- **边界**：未重启/未杀共享核/桥；未按进程名清场；未 `git commit`；最小复现只用临时目录 sqlite，未触真实核。单条命令均 ≤5min。
- **标注**：`[已证实]` = 有原文/命令输出/账本行；`[推断]` = 有依据未直接取证；`[不可判定]` = 观测未发生/器械自检不成立。

---

## §0 Q2 结论（先行）

**主因（证据最强）——心跳续租在本次观测的两个 TTL 下都结构性无效，不是“旧实例”也不是“env 没生效”。`[已证实]`**

- 心跳间隔 = `max(0.5, min(10.0, ttl_ms/3000.0))` 秒（`modules/模块i_EurekaProkaryon/session/execution.py:1147`）。TTL=30000 与 TTL=300000 都得到 **10s**。
- 但续租只在 `now + margin(5000ms) >= expires_at` 时发生（`execution.py:1007-1019`），即只有落在 **[T−5s, T)** 窗口的续租尝试才可能成功；`renew` 在 `expires_at_ms <= now` 时直接判 stale（`modules/模块i_EurekaProkaryon/event/lease.py:271-274`）。
- 30s TTL 下，心跳 beat 在 +10s / +20s 因 `now+5s < expires` 被跳过；下一次 beat 在 **+30s，正好等于 expires_at** → `EUREKA_FENCING_STALE` → 心跳线程 `return`（`execution.py:1150-1158`）。300s TTL 同构：+290s 跳过，+300s 判过期。
- 账本直接证据：默认 TTL 的 55 次 `lease_expired` 中，**54 次发生在「busy 或最近一次 token 增长」之后 30.0–30.5s**，1 次（`ses_hmxlqmdj…` 的 steer prompt，kill 于 1795696249648）因 token 变化只能随事件观测而显示 27.2s（精确 acquire 时刻 `[不可判定]`）——不影响“到期由 TTL 驱动”的结论。账本中的成功续租（token 增长）都挂在**执行检查点（message.assistant 边界，如 +25.3s / +29.5s / +55.9s / +59.0s）**，没有一处在 10s 整数倍的心跳节拍上。

**第二成因（与主因同根、但在生产路径上独立可观测）——生产续租实际靠“执行检查点”兜底，长阻塞段跨过 5s 续租窗口即到期。`[已证实]`**

- `_maybe_renew_locked` 只在模型/工具检查点被调用（`execution.py:1312/1354/1360/1508/1539/1566/1730/1763`）；若一个 turn 在 provider 长阻塞或工具链阻塞期间跨过 `[T−5s,T)`，没有检查点进来 → 租约到期 → `reclaim_expired_leases` 判 busy+expired → 落 `session.status idle reason=lease_expired` → 在飞 turn 被 halt（`execution.py:2033-2047`、`2068-2128`）。
- 证据：同一会话先有 +25397ms 的检查点续租（token 4→5，`message.assistant`），随后在 **+55399ms** 被杀（差值 **30002ms**）；无检查点落入窗口的会话则每次 **+30105ms** 整点被杀。

**排除项：不是“旧实例未重启”。`[已证实]`**

- `execution.py` 文件 mtime = **2026-11-26 17:49:23（本地）**；被取证各 run 的核都是 run 时新起进程，`kernel.log` 首行时间 **20:05:29 / 20:22:43 / 21:31:08 / 21:51:02 / 22:23:31 / 22:31:27 / 23:14:09 / 23:22:21（本地）**，均晚于 mtime；每次 PID 不同；launcher 直接执行 repo 内 `server.py`（无拷贝/无旧构建）。

**`env=300000` 归零的解释：不是心跳生效，而是 TTL 大于“无检查点间隙”+ 每个 prompt 都会 acquire 续租。`[已证实]`（心跳无效性）/ `[推断]`（单间隙<300s）**

- 300s 臂 DB：w40/w40c2 的 active 行 `expires_at−updated_at` = **300000ms**，w40b 多行 `expires_at−acquired_at` = **300002~300005ms**；默认臂对应值 = **30000ms**（w38 仅 released 行，max 29992）。env 确实进了生效面。
- 账本里所有 token 增长都与 `message.user`（prompt）或 reclaim 对齐；**没有一处在 10s 整数倍上出现无 prompt 的续租**，即 300s 臂也未观察到心跳续租，只是租约从未活到需要心跳救命。
- 特别地：`_ensure_lease_locked` 在**每个 prompt** 都 `acquire`，同 holder 的 acquire 等价续租且 token+1（`execution.py:945/990-1005`，`lease.py:95-116`）；因此 run 中途的 steer prompt 本身就在刷新租约（w40b 541.0s 的“长 turn”由中途 4 次 prompt 撑住，最后一次 token 更新后到 terminal 仅 188.4s < 300s）。

**证据强度排序**

1. `truth_eureka.db` 的 `aep_lease` 到期/续租时间 + `event` 中 `lease_expired` 与 busy 的精确差值（可直接复算）。
2. 每次 run 的 PID / `kernel.log` 首行启动时间 vs `execution.py` mtime + 相同 `server_sha256`（排除旧实例）。
3. DB 中 TTL 实测值（30000 vs 300000）与 `LEASE_ENV.txt`（env 生效面）。
4. 生产代码行 + 最小复现（机制闭环）。
5. `REPORT.md` / note 的二手结论（与上述一致，仅作交叉印证）。

---

## §1 取证对象与证据清单

| # | 证据 | 路径 | 用途 |
|---|---|---|---|
| E1 | 跨模块待修口径 | `.trae/specs/f38-b-cui-strategy-search/note.md:1031-1036`（旁证 `:1017`、`:1020`、`:1033`） | 待核说法原文 |
| E2 | 根因复核报告 | `test_reports/f38/f38b_rootcause_emptywin_20261126T142045Z/REPORT.md:26`、`:54-62`、`:82`、`:86` | 原始结论 + 对照表 |
| E3 | 默认 TTL 臂（W38/W38b2/W39/W39b）核账本 | `test_reports/f38/f38b_w38*/kernel/truth_eureka.db`、`f38b_w39*/kernel/truth_eureka.db` | lease_expired / lease 行 / turn 时长 |
| E4 | 300s 臂（W40/W40b/W40c2/W40c3）核账本 | `test_reports/f38/f38b_w40*/kernel/truth_eureka.db` | 对照 TTL 与 0 kill |
| E5 | env 声明 | `test_reports/f38/f38b_w40*/LEASE_ENV.txt` | `EUREKA_LEASE_TTL_MS=300000 (env only)` |
| E6 | 每次 run 的核启动与 PID | 各 run `kernel/logs/kernel.log:1`、`logs/pids_kernel.json`、`logs/kernel_prokaryon_report.json`、`logs/bridge_instance.json` | 新旧实例判定、端口 owner |
| E7 | 代码 | `session/config.py`、`session/execution.py`、`event/lease.py`、`aep/shard_worker.py`、`aep/pool.py` | 机制归因 |
| E8 | 最小复现 | 临时脚本（工作区外 `%TEMP%\opencode\c_repro.py`），输出见 §6 | 直接执行生产 `_maybe_renew_locked` |

---

## §2 机制链（代码级，逐行）

1. **默认 TTL**：`session/config.py:91` `lease_ttl_ms: int = 30000`；env 覆盖在 `config.py:157-159`（`EUREKA_LEASE_TTL_MS`）。`event/lease.py:35` 另有 `DEFAULT_LEASE_TTL_MS = 30000`。`[已证实]`
2. **心跳节拍**：`execution.py:1141-1161`。`ttl_ms = config.lease_ttl_ms`（`:1146`），`interval = max(0.5, min(10.0, ttl_ms/3000.0))`（`:1147`）→ 30s/300s 均为 **10.0s**。循环每 `interval` 调一次 `_maybe_renew_locked`；异常只 probe 后 `return`（`:1156-1158`），**线程静默退出**（probe 默认关闭，见 §3.3）。
3. **续租条件**：`execution.py:1007-1023`。`if sess.lease_expires_at_ms and now + margin_ms < sess.lease_expires_at_ms: return`（`:1017-1019`，`margin_ms=5000`）→ 只有 **[T−5s, T)** 才真正 `renew`。
4. **renew 的过期拒绝**：`event/lease.py:271-274` `if int(row["expires_at_ms"]) <= now: raise _stale("lease expired")`。因此 T=30s 时 +30s 的心跳必失败；T=300s 时 +300s 同理。
5. **acquire 即续租**：`event/lease.py:95-116` 同 holder 且未过期时 `fencing_token+1`、`expires=now+ttl`；`execution.py:990-1005` 的 `_ensure_lease_locked` 在**每个 prompt** 调用 acquire（`execution.py:945`）。这解释了 prompt 对租约的刷新作用。
6. **终态释放**：`execution.py:880-898`，release 后心跳有终态守卫（`:1015-1016`），不会误续租——排除“released 被续租”的假说。
7. **回收**：`execution.py:1989-2031`（有界扫描）、`2033-2047`（仅 `_BUSY` 且 `expires<=now`）、`2056-2128`（先取回 lease 再落 `idle reason=lease_expired` 再 halt 在飞 turn）。因此 `lease_expired` 是**真实到期**触发，不是显示口径。
8. **runner 前提与子进程 env**：`aep/shard_worker.py:61-82` 默认 `EUREKA_MODEL_RUNNER=active` → runner 非 None；`:85-92` 把 `config.lease_ttl_ms` 与 runner 一并注入 `ExecutionService`；`aep/pool.py:418-428` shard 子进程 `env=dict(os.environ)`（server env 继承），`aep/shard_worker.py:125` `ExecConfig.from_env()` 再读同名 env。

> 结论：心跳只有在“节拍恰好落在 [T−5s,T)”时才救命；对 T=30s、T=300s 且 interval=10s（T 为 interval 整数倍），心跳的**首个合格节拍正好等于 T**，必然 stale。检查点续租与心跳共用同一 margin，故长阻塞仍会漏。

---

## §3 运行时取证（实例 / TTL / 计数来源）

### 3.1 核实例是 run 时新起（H3 旧实例排除）`[已证实]`

`execution.py` mtime = **2026-11-26 17:49:23 本地**（`Get-Item`，见 §9 命令 C1）。各 run 的核启动时间（`kernel/logs/kernel.log:1`）与 PID：

| run | kernel.log 首行（本地） | kernel PID | server_sha256 | TTL 实测 |
|---|---|---|---|---|
| f38b_w38_arms_20261126T120507Z | 2026-11-26 20:05:29 | 37496 | `5da7d207…` | ≈30000（exp−acq≈30000；该 run 仅 3 行 released，max exp−upd=29992） |
| f38b_w38b2_arms_20261126T122242Z | 2026-11-26 20:22:43 | 28932 | `5da7d207…` | 30000（max exp−upd=30000） |
| f38b_w39_arms_20261126T133057Z | 2026-11-26 21:31:08 | 30524 | `5da7d207…` | 30000（max exp−upd=30000） |
| f38b_w39b_arms_20261126T135021Z | 2026-11-26 21:51:02 | 37484 | `5da7d207…` | 30000（max exp−upd=30000） |
| f38b_w40_arms_20261126T142331Z | 2026-11-26 22:23:31 | 38020 | `5da7d207…` | 300000（active 行 exp−upd=300000） |
| f38b_w40b_arms_20261126T143105Z | 2026-11-26 22:31:27 | 23924 | `5da7d207…` | 300000（多行 exp−acq=300002~300005；max exp−upd=260390 为 release 后剩余，仍 ≫30000） |
| f38b_w40c2_arms_20261126T151408Z | 2026-11-26 23:14:09 | 16196 | `5da7d207…` | 300000（active 行 exp−upd=300000） |
| f38b_w40c3_arms_20261126T152220Z | 2026-11-26 23:22:21 | 38744 | `5da7d207…` | 300000（exp−acq=300003；max exp−upd=242158 为 release 后剩余） |

- 所有启动时间均 **晚于** `execution.py` mtime（17:49:23），故“进程启动早于心跳代码”**不成立**。`[已证实]`
- 每 run PID 不同（37496/28932/30524/37484/38020/23924/16196/38744），且 launcher `w5a_launch_prokaryon.py:78-102` 以 `cmd=[sys.executable, SERVER, …]`、`cwd=MODULE` 直起 repo `server.py`（未复制旧构建），`server_sha256` 全程一致。`[已证实]`
- `bridge_instance.json.kernelBaseUrl` 均为 `http://127.0.0.1:24814`，核执行的是该 run 的独立 DB（`kernel/truth_eureka.db`）——不是别的端口/旧实例。`[已证实]`（`logs/bridge_instance.json`）
- 只读复查（未杀任何进程）：当前 `24814` 无监听，上表 8 个 PID 均已退出；故“当下 live owner”不可回看（`[不可判定]`），但 run 时三方（`pids_kernel.json` / `kernel.log` / `bridge_instance.kernelBaseUrl` + run-scoped DB）自洽。`[已证实-历史记录]`
- 运行期只有当前文件内容可核（无 git commit；`execution.py` 在工作区为未跟踪文件，`git log` 无 HEAD）。故“运行时加载的字节与当前完全一致”属 `[推断-强]`（mtime 早于启动 + 之后无写 + 同路径直载）；但不影响 H3 的排除——即使有中间差异，mtime 与启动时序已排除“启动早于心跳代码”。

### 3.2 TTL 生效面（server 与 shard）

- 默认臂：无 `LEASE_ENV.txt`；DB `aep_lease` 的 `expires_at_ms - updated_at_ms` 最大为 **29992~30000ms**（w38b2 / w39 / w39b 均命中 30000，w38 仅有 released 行 29992）、w38b2/w39/w39b 的 `expires_at_ms - acquired_at_ms` 为 30000ms → TTL=30000 在写 lease 的进程（server 侧 gateway/controller）生效。`[已证实]`
- 300s 臂：`LEASE_ENV.txt` = `EUREKA_LEASE_TTL_MS=300000 (env only)`；DB 中 w40/w40c2 有 active 行 `expires_at_ms - updated_at_ms = 300000ms`，w40b 多行 `expires_at_ms - acquired_at_ms = 300002~300005ms` → env 生效。`[已证实]`
- shard 子进程：`pool.py:418-428` 继承 `os.environ`；`shard_worker.py:125` `ExecConfig.from_env()`；`shard_worker.py:85-92` 把 `lease_ttl_ms` 传给 pool/controller 与 `ExecutionService`。故 shard 侧心跳 interval 也按 300000 计算（仍为 10s）。`[推断-强]`（无 shard env 直录；由继承代码路径 + 同源 env 推得）

### 3.3 `lease_expired` 计数从哪来

- **计数来源 = 核账本事件**：`event` 表 `type=session.status`、`data` 含 `"reason":"lease_expired"`。REPORT 与 driver 汇总读取的是 `/api/event` 导出的 `raw_replay/*.jsonl`（例：`f38b_w38b2_arms_…/s2k3i1/raw_replay/s2k3i1.jsonl`，含 5 条；同 run `arm_step_summary.json` 的 `empty_window.produced=true`、`write_ok_delta=0`）。`[已证实]`
- **不是 probe**：`execution.py:1269-1275` 的 `_probe` 默认关闭，仅 `EUREKA_EXEC_PROBE=1` 输出；各 run `kernel/kernel.log` 只有一行 `listening`（如 `f38b_w38b2_…/kernel/logs/kernel.log:1`），无 `[exec-probe] lease.renew_failed`。故本次无法看到心跳失败的 probe，只能用账本 infer。`[已证实]`（probe 未开）/ `[推断]`（心跳确实在 +30s 失败）

### 3.4 逐会话时间线（默认 TTL，钉死“到期时点”）

来自 `test_reports/f38/f38b_w38b2_arms_20261126T122242Z/kernel/truth_eureka.db`：

- `ses_juyfhl6c3hs6vsp35g4rkud6`（s2k3i1，5 次 lease_expired）：
  - busy 1795696798832 → 首次 `lease_expired` 1795696828937 = **+30105ms**；随后 4 个 turn 分别在 **+30334 / +30084 / +30265 / +30343ms** 被杀。整段**无任何中途（非 reclaim）token 增长**（token 2 直到 reclaim 才 2→3）。
  - 账本：该会话 `aep_lease` 为 reclaim 后的末次行（acquired 1795697024153，expires 1795697054153 = +30000）。`[已证实]`
- `ses_hmxlqmdjltaizgqgiyn5lsn6`：`message.assistant` 在 **+25397ms** 把 token 4→5（检查点续租成功），随后 `session.status` 在 **+55399ms** 落 `lease_expired`，与上次续租差 **30002ms**。`[已证实]`
- `ses_uaqislfqgizn3zi2pn4iok4z`：`message.assistant` 在 **+29463ms / +58977ms** 两次续租（token 10→11、11→12），随后 **+89104ms** 被杀（距末次续租 **30127ms**）。`[已证实]`
- `ses_5rdfnn7ji2vo7juhxg2ksfeq`：`message.assistant` 在 **+25347ms** token 9→10；另一 turn 在 **+30096ms** 直接 reclaim。`[已证实]`

> 这些“+25~29s 的 token 增长”全部挂在 `message.assistant`（检查点），**不在 10s 整数倍**（心跳节拍）上；可据此判定：**续租成功者是检查点，不是心跳**。`[已证实]`

默认臂汇总（DB 直查）：

| run | TTL | lease_expired 事件 | turn 总数 | >30s turn | 被 lease 杀 |
|---|---|---|---|---|---|
| f38b_w38_arms | 30000 | 12 | 18 | 14 | 12 |
| f38b_w38b2_arms | 30000 | 23 | 47 | 27 | 23 |
| f38b_w39_arms | 30000 | 3 | 4 | 3 | 3 |
| f38b_w39b_arms | 30000 | 17 | 29 | 20 | 17 |

`ses_juyfhl…` 的 5 次 kill 与 `arm_step_summary.json` 的 `turn_info` 完全对账：turn 2–5 均为 W 且 `writes_so_far=0`，`empty_window.produced=true`。`[已证实]`

### 3.5 300s 对照臂

| run | TTL | lease_expired | turn 总数 | >30s turn | 被 lease 杀 |
|---|---|---|---|---|---|
| f38b_w40_arms (tA2) | 300000 | 0 | 4 | 0 | 0 |
| f38b_w40b_arms | 300000 | 0 | 48 | 27 | 0 |
| f38b_w40c2_arms | 300000 | 0 | 3 | 1 | 0 |
| f38b_w40c3_arms (d2a) | 300000 | 0 | 4 | 2（57.8s / 150.4s） | 0 |

- 关键对照：**同为 27 个 >30s turn，默认 30s 杀 23 个，300s 杀 0 个**。`[已证实]`
- 300s 下 `expires_at−updated_at` = 300000 的 active 行（如 `ses_mc7zuh5rkbyg5ftm6lb63ag5`：acquired 1795703148898、expires 1795703573910、updated 1795703273910）；`updated_at − acquired_at = 125012ms` 对应第二次 prompt 的 acquire，不是心跳。`[已证实]`
- w40b 的 541.0s 会话 `ses_imevugc2jv2sha4l5qzf6u2m`：token 变化全在 `message.user`（1795705105774 / 1795705198612 / 1795705279879 / 1795705367327 / 1795705458396），末次 token 8 至 terminal 1795705646780 仅 **188.4s** < 300s → 未到期，**没有心跳功劳**。`[已证实]`

> 300s 归零的正确解释：TTL 大于“无检查点间隙”（且 driver 的每次重试/steer prompt 都 acquire 续租）；**不是心跳被验证有效**。`[已证实]`（无 10s 节拍续租）/ `[推断]`（所有间隙 <300s，由 0 次到期反推）

---

## §4 为什么 30s/300s 的心跳必然失效（含 H1 精确化）

- 对 TTL=30000：interval=10s，合格窗口 [25s,30s)；beat 序列 10/20/30 → 10、20 跳过，30 时 `expires_at<=now` → stale。
- 对 TTL=300000：interval=10s，合格窗口 [295,300)；beat 290 跳过、300 stale。
- 机制原因是 **interval(10s) 恰为 TTL 的整除因子**，导致首个合格 beat 精确落在 T；不是“renew 坏了、锁坏了或 token 丢了”——同一 `_maybe_renew_locked` 在 +25.3s（检查点）可以成功续租（§3.4），说明 renew 路径本身正常。`[已证实]`

> **对契约 H1 的修正**：H1 的机制（interval>margin 导致 beat 错过窗口）对 **30s/300s** 成立；但“对**所有** ttl>15s 心跳永久停跳”**过宽**。反例：TTL=45000、interval=10s 时，+40s 的 beat 落在 [40,45) 内，可成功续租（见 §6 复现输出 `TTL=45000` 行）。`[已证实]`

---

## §5 空窗率对照（与 lease 的因果）

- 默认 TTL：w38b2 `aggregate.json` 的 `by_arm_empty` = `S2|empty 8/18`、`S3|empty 3/5`、`S2k3|empty 5/6`，合计 **16/29 ≈ 55.2%** 空窗；同期 `lease_expired=23`、`s2k3i1` 5 turn 全空。`[已证实]`
- 默认 TTL 的另一校准：W39b `calB2` 空窗 **76.9%**（`.trae/specs/f38-b-cui-strategy-search/note.md:1017`）。`[已证实]`（note 记录）
- 300s：w40b `aggregate.json` `S3_by_ec.empty 3/13`、`S2k3_by_ec.empty 3/10`，合计 **6/23 ≈ 26.1%**，`lease_expired=0`；note 记 W40 标定空窗 25%（`note.md:1033`）。`[已证实]`
- 因果方向：note/REPORT 的“lease_expired↑ ⇒ write_ok↓”单调关系（`REPORT.md:82`、`:86`）与本处 `s2k3i1` 逐 turn 对账一致；且 turn 被杀后 `producer_turn_counter=1`、`step_records=0`、`writes_so_far=0`。`[已证实]`

---

## §6 最小复现（直接执行生产 `_maybe_renew_locked`）

- 脚本：`%TEMP%\opencode\c_repro.py`（工作区外；`sys.path` 指向 repo 的 `modules/模块i_EurekaProkaryon`，用真实 `event.store.EventStore` + `event.lease.LeaseStore`，写入 `tempfile.mkdtemp()` 的临时 sqlite；不碰共享核/桥）。
- 方法：`types.MethodType` 直接调用 `execution.ExecutionService._maybe_renew_locked`，用一个 shape 与 `aep.controller.AepController` 相同的适配器包住真实 `LeaseStore`；用假时钟把时间推到各 beat 点。
- 原始输出（逐字）：

```text
heartbeat interval for ttl=30000: 10.0 s
heartbeat interval for ttl=300000: 10.0 s

TTL=30000ms initial expires_at=30000
  beat +  10.0s -> OK                                                      token 1->1 expires_in=20.0s
  beat +  20.0s -> OK                                                      token 1->1 expires_in=10.0s
  beat +  30.0s -> EventStoreError: EUREKA_FENCING_STALE                   token 1->1 expires_in=0.0s
  checkpoint +  25.3s -> OK                                                 token 1->2 expires_in=30.0s

TTL=300000ms initial expires_at=300000
  beat + 290.0s -> OK                                                      token 1->1 expires_in=10.0s
  beat + 300.0s -> EventStoreError: EUREKA_FENCING_STALE                   token 1->1 expires_in=0.0s
  checkpoint + 295.1s -> OK                                                 token 1->2 expires_in=300.0s

TTL=45000ms initial expires_at=45000
  beat +  40.0s -> OK                                                      token 1->2 expires_in=45.0s
  beat +  45.0s -> OK                                                      token 2->2 expires_in=40.0s
```

- 读法：30s/300s 的心跳节拍在到期点被判 stale（心跳线程按 `execution.py:1156-1158` 直接 return）；同刻附近的检查点（25.3s / 295.1s）能成功续租。45s 反例证明不是“永远失败”，而是“节拍与 TTL 对齐”导致。`[已证实]`
- **复现的是时序机制**，不是对某次 run 的逐字节重放；它与 §3.4 的账本 token 变化时刻一致。`[已证实]（机制）/ [推断]（各 turn 的精确 beat 相位）`

---

## §7 H1 / H2 / H3 判定

| 假设 | 判定 | 依据 |
|---|---|---|
| **H1**：心跳 interval(10s) > margin(5s) ⇒ 默认 30s / 300s 的续租窗口只落在到期点 ⇒ 心跳停跳 | **成立（对 30s/300s）**，但“所有 ttl>15s”过宽 | §4、§6、§3.4；45s 反例 |
| **H2**：30000→300000 归零，是“turn < 290s 从不需续租”掩盖（非心跳生效） | **成立**；并补充“每个 prompt 的 acquire 也在续租” | §3.5、§5；token 与 message.user 对齐 |
| **H3**：lease_expired>0 有第二成因 = 旧实例（进程启动早于心跳代码 mtime） | **不成立（排除）** | §3.1（8/8 run 均晚于 mtime、PID 各异、同 server_sha、直载 repo 源码） |

**第二成因的准确表述（若必须单列）**：不是“另一类独立故障”，而是同一缺陷的**生产表现面**——续租只在执行检查点发生，长阻塞（provider / 工具链 / 治理往返）跨过 [T−5s,T) 就没有机会续租；心跳本应覆盖长阻塞，但因 §4 的节拍对齐问题不覆盖。`[已证实]`

**被排除的其他候选**

- env 未生效：否，DB TTL 实测 30000 vs 300000。`[已证实]`
- shard_worker 是子进程导致 env 丢失：否，`pool.py:418-428` 继承、`shard_worker.py:125` 读取；且心跳间隔与 lease TTL 同源。`[推断-强]`
- renew 路径/锁/token 本身坏：否，检查点在 +25.3s 成功续租（token+1、expires 刷新）。`[已证实]`
- released lease 被误续租：否，`execution.py:1015-1016` 终态守卫。`[已证实]`
- lease_expired 是回收误报：否，`_reclaim_eligible` 要求 `_BUSY` 且 `expires<=now`；被杀时 turn 仍在飞（最后事件为 tool.call / 无 terminal）。`[已证实]`

---

## §8 不可判定 / 局限

1. **心跳线程是否“确实启动”**：本次 `EUREKA_EXEC_PROBE` 未开，`kernel.log` 无心跳日志；runner=active（launcher `w5a_launch_prokaryon.py:84`）→ `_run_turn` 会走 `_start_lease_heartbeat`（`execution.py:1102`），但无直接线程日志。→ `[推断]`“已启动”；**无论是否启动，账本都无 10s 节拍续租，主因结论不变**。
2. **运行时字节与当前 `execution.py` 完全一致**：无 VCS 提交、launcher 未记录 `execution.py` 的 sha。→ `[推断-强]`（mtime 早于启动 + 之后无修改 + 同路径直载）。
3. **shard 侧实际 `lease_ttl_ms`**：无 shard env 直录。→ `[推断-强]`（继承链 + 同源 env）。
4. **300s 臂“最大无检查点间隙”**：未逐毫秒测量；仅由“0 次到期”反推所有间隙 <300s。→ `[推断]`。
5. **H1 的逐 turn beat 相位**：复现证明“TTL 为 interval 整数倍时必失败”，但未对每次 run 记录线程起点的微秒级相位。→ `[推断]`（与账本 55 次 kill 中 54 次落在 30.0–30.5s 一致；另 1 次 27.2s 的精确 acquire 时刻受 token 观测粒度限制，`[不可判定]`）。
6. 本报告不复核 W40 的 G3 统计结论（n/caliber 等），只回答 Q2。

---

## §9 复算命令（原始输出摘要）

C1（mtime vs 启动时序）：

```powershell
Get-Item 'D:\eureka_agent\modules\模块i_EurekaProkaryon\session\execution.py' | Select-Object LastWriteTime
# LastWriteTime : 2026/11/26 17:49:23
Get-Content 'D:\eureka_agent\test_reports\f38\f38b_w38b2_arms_20261126T122242Z\kernel\logs\kernel.log' -TotalCount 1
# 2026-11-26 20:22:43,619 [INFO] [exec] listening http://127.0.0.1:24814 shards=1 state=ready
```

C2（TTL 与 lease_expired，只读 sqlite）：

```python
import sqlite3
c = sqlite3.connect("file:D:/eureka_agent/test_reports/f38/f38b_w38b2_arms_20261126T122242Z/kernel/truth_eureka.db?mode=ro", uri=True)
print(c.execute("select count(*) from event where type='session.status' and data like '%lease_expired%'").fetchone())
# (23,)
print(c.execute("select max(expires_at_ms-updated_at_ms) from aep_lease").fetchone())
# (30000,)  ← 默认 TTL =30000
```

```python
import sqlite3
c = sqlite3.connect("file:D:/eureka_agent/test_reports/f38/f38b_w40_arms_20261126T142331Z/kernel/truth_eureka.db?mode=ro", uri=True)
print(c.execute("select count(*) from event where type='session.status' and data like '%lease_expired%'").fetchone())
# (0,)
print(c.execute("select max(expires_at_ms-updated_at_ms) from aep_lease where state='active'").fetchone())
# (300000,) ← env 生效
```

> 说明：w40b/w40c3 结束时无 active 行（全部 released），`max(expires_at_ms-updated_at_ms)` 会因 release 改写 `updated_at` 而小于 TTL；应改看 `expires_at_ms-acquired_at_ms`（w40b 多行 300002~300005）或用有 active 行的 w40/w40c2（本块）。`[已证实]`

C3（复现）：`python %TEMP%\opencode\c_repro.py`，输出见 §6。

C4（对比表）：对每个 run 的 `kernel/truth_eureka.db` 做 `busy→terminal/idle` 差值统计；汇总见 §3.4/§3.5。

---

## §10 三值交接（过程 / 状态 / 结果）

- **(1) 工程过程**：读 `CONTRACT.md` → 读 note/REPORT → 逐 run 定位核实例（PID/kernel.log/server_sha）→ 只读 sqlite 取 `aep_lease` 与 `event` → 逐会话重建 busy→lease_expired 与 token 变化 → 读生产代码链 → 临时目录最小复现 `_maybe_renew_locked`。
- **(2) 交接状态**：Q2 已给出可核对归因；**主因 = 心跳节拍与 TTL 对齐导致结构性不续租**；**第二成因 = 仅检查点续租、长阻塞跨 5s 窗口即到期**；**旧实例假说排除**；`env=300000` 归零 = TTL 掩盖 + prompt acquire 续租，不是心跳生效。未宣称 Q1/Q3 或组级闭合。
- **(3) 结果**：证据与复算路径见 §1–§9；未闭合/不可判定项见 §8。
