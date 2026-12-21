# Phase B 中层独立核验 + 红队总判定（红队 lead）

> 冻结：`execution.py` sha256=`D6B34A1C1737CFFC8BD549A80B70A4C4E12EB6C26A48F4CB4D0DB49733CC9A57`。本文件由中层**独立重开 truth DB 复算**，非采信叶 self-report。复核时刻 UTC 2026-11-27T04:5xZ。

## 0. 独立复算（我直接只读 DB/端口，不看叶的 verdict 摘要）

| arm | 独立观测（DB 事件 / lease） | 与叶一致 |
|---|---|---|
| B1 | 多会话；长回合 `message.assistant(model=deepseek-flash, tool_calls=1)`→`tool.call bash`→`tool.result(exit 0)`→`DONE`→`terminal completed`；lease span≈55.1–55.3s；无 `lease_expired` | ✅ |
| B5 | A: 完成 41.35s（span 55.15s）；B: 完成 0.55s（span≈0.55s，A 在飞时完成）；均 completed、lease_expired=0 | ✅ |
| B2 main | `busy(f2)`→`idle reason=lease_expired(f3)`；**无 terminal**；无 assistant | ✅ |
| B3 k1 | completed；span 57615ms | ✅ |
| B3 k2/k3/k5 | `busy(f2)`→`idle reason=lease_expired(f3)`；**无 terminal**；renew 探针 attempt1..3/4 remaining 4894→2377→**−131ms** | ✅ |
| B3 persistent | idle lease_expired；7 次 renew 失败（6×NOT_READY+1×STALE），非静默 | ✅ |
| B4 t3 | `idle reason=lease_expired(f3)`→`terminal failed(f3)`（双收口）；post-idle assistant=0 | ✅ |
| B6 | dev-21 truth DB：2/2 会话 completed + bash 对 + DONE + model deepseek-flash；span 55146ms；无 lease_expired；核 23560≠23336 | ✅ |

生产 `execution.py` sha 全程 = D6B34A1C…；B6 共享 `submission_events.jsonl` mtime 仍为 2026-11-26（本支线未写共享账本）。

## 1. Arm 四值（中层整合，供主线程 + GN-004）

| arm | 四值 | 关键时序 / 说明 |
|---|---|---|
| B1 真实 provider | **PASS** | 2/2 `deepseek-flash`；阻塞 42.2s；completed；lease_expired=0；span≈42s |
| B2 调度停顿 | **PASS（可见 fail-closed）** | 暂停 +5s→恢复 +39s（超 expires@+30s）；`lease.lost`（remaining −9044ms）+ `idle(lease_expired)`；**无 terminal**；阴性(暂停1s)=completed |
| B3 连续续租失败 | **FAIL（打穿）** | k=1 恢复(completed, span 57615ms)；**k=2/3/5 未恢复**：margin=5s/interval=2.5s 仅容≈2 拍，第 3 拍 remaining=−131ms 即过期→STALE→可见 `idle(lease_expired)`（非静默） |
| B4 reclaim 竞态 | **PASS** | 6/6 trials 不变量成立：无 idle+assistant 并存、terminal 恒 1、无重复/丢失；双收口 idle→terminal(failed/interrupted)≈28ms |
| B5 并发两会话 | **PASS** | B 0.55s 完成（A 在飞 41.35s 未饿死）；均 completed、lease_expired=0；`lease_heartbeat_lock_timeouts` 未投影 → 子项 UNDECIDABLE |
| B6 dev 实机 | **PASS（lease 以核 truth 为准）** | 2/2 completed、lease_expired=0、span≈41.5s、model=deepseek-flash；核 23560(owner 17080)≠23336；**drive=kernel-http（非 CDP）**，CDP 握手超时 → CDP/render=UNDECIDABLE |

## 2. 红队总判定

- **原始缺陷（正常长阻塞 → 静默丢写）在真实系统上已修复**：B1（真 provider 42s 工具阻塞 ×2）、B5（并发）、B6（dev full 隔离 ×2）全部 completed、`lease_expired=0`、lease 跨 TTL 续租；B2/B3/B4 的阴性对照全部 completed。这是**真实运行路径**，非组件级。
- **唯一打穿 = B3 k≥2**：续租在最后 5s 窗口内只有≈2 次机会，故 ≥2 次连续瞬时失败必然跨过 expires → 过期。**但收口是可见的**（`lease.renew_failed`/`lease.lost` 探针 + durable `session.status{idle,reason=lease_expired}`），**不是静默丢写**。这是「续租容错窗过窄」的鲁棒性上限，不是原始 silent-loss 缺陷复发。
- **重要残余（请人类裁）**：B2/B3 过期路径的可见收口是 **`idle(lease_expired)` 且无 terminal**（reclaim 归口设计）。durable 事件可查=非静默，但对「等 terminal」的消费者等同悬置；生产 full-kernel 下 shard 的 `lease.lost` 探针会被 Pool stderr 丢弃，只剩 idle 事件可见。

## 3. 「未能打穿」的证明强度

- **真对抗性尝试**（有负控、故障注入）：B2（进程 suspend 34s）、B3（网关 renew 503×k / 持续失败）、B4（到期瞬间 reclaim vs 在飞终写，6 trials）。其中 B2/B4 未能打穿（收口正确）；B3 打穿「不过期」但不打穿「不静默」。
- **非对抗（正向/真实路径）**：B1、B5、B6 证明修复在真实 provider/并发/dev 栈上成立，但不构成「无法打穿」的对抗证据。
- 结论：**修复对原始 silent-loss 成立；对「续租瞬时失败」只到 k=1，k≥2 退化为可见 fail-closed。**

## 4. 环境观察（未处置）

- 存在 70+ 个 2026-11-26 创建的 `aep.shard_worker --port 0` 孤儿进程（早于本轮，非本支线 PID 树）；禁按名清理，未触碰，登记为环境债。
- 共享面 owner 全程未变：23336=4556、8770=28544、8779=27472、23333=32644；本轮使用端口 23554–23560/8871/8872/5194/9354/23354-23355 均已释放。
