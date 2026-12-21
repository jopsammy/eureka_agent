# Phase C 中层独立核验 + 红队总判定（红队 lead）

> 冻结：`execution.py` sha256=`3EAFE81D6575AF3D10A16C73C246EB9217702F513C354A4B2216EAA7DD301059`（= round4/sha256.txt；各 arm 前后未漂移）。本文件由中层**直接重开 truth DB / 端口 / 原始 stderr 复算**，不采信叶摘要。

## 0. 独立复算

| arm | 我实测（DB / raw probe） | 叶声明 |
|---|---|---|
| C2 k0–k4 | 各 `assistant(A1-OK)`→`part.text`→`terminal completed`；lease span 55.1–57.4s；无 lease_expired | ✅ |
| C2 k5 | `idle(lease_expired)`→`terminal interrupted`；span=30000；visible | ✅ |
| C5 k4+1.2s / k3+1.8s | 均出现 `idle(lease_expired)`→`terminal interrupted`（visible）；另有一路会话 idle 无 terminal | ✅（主结果） |
| B1 | `assistant(model=deepseek-flash, tool_calls=1)`→`tool.call bash ping -n 40`→`tool.result ok`→`DONE`→`completed`；span 55127ms | ✅ |
| B2 rerun | `busy`→`idle(lease_expired)`，**无 terminal**；neg=completed | ✅ |
| B4 rerun | **trial1 `kgighvutjo`：idle(lease_expired) 后永久无 terminal**；trial2 `d2xvpfqghm`：idle→`terminal failed`（**1/2 缺 terminal**，非叶称 2/2） | ⚠ 更正 |
| C4 exec | shard `/healthz` 三计数存在；renew_failures Δ=k、lease_lost Δ=1(k5) | ✅ |
| C4 router | `:23554/healthz`（RouterService）**不含**三计数（仅 per-shard `:23561` 有） | ✅ 残余 |

**B4 缺 terminal 的机制（raw stderr 原文证实）**：
`lease.lost ... err=EUREKA_FENCING_STALE remaining=-1093ms` → `terminal.fallback_failed ... err=lease is missing, not active, expired, or fencing_token is stale; append rejected` → 随后 GET reclaim 写 `idle(lease_expired)`。即「心跳先判 STALE（旧 token）→ 回合兜底终态用过期旧 token 被拒 → reclaim 之后只落 idle」。顺序依赖，**durable 上 terminal 丢失**。

**关于追加 n=4 叶 F**：其返回 4/4 缺 terminal，但 `phaseC/F_B4/` **零产物**（无 summary/trial/DB，全盘搜索无 F_frozen）⇒ 按 MDLT 证据缺失，**判 UNDECIDABLE(证据缺失)**，不予采信；B4 结论只基于已落盘、我已复算的 `C3_B4`（1/2）。

## 1. Arm 四值

| 项 | 四值 | 关键 |
|---|---|---|
| C1 冻结 | **PASS** | prod=frozen=`3EAFE81D…301059`，前后不变 |
| C2 B3 复跑 | **PASS** | k1–4 均 completed、lease_expired=0、token 前进、span 55.3–57.4s；k5 visible（`idle/lease_expired`+`terminal interrupted`+`lease_lost_total=1`） |
| C3 B1 | **PASS** | deepseek-flash，41.55s，completed，lease_expired=0，span 41.25s |
| C3 B2 | **PASS**（可见 fail-closed） | suspend 34s→resume→`idle/lease_expired`（无 terminal）；neg ctl completed |
| C3 B4 | **FAIL** | 1/2 trials terminal 丢失（durable idle-only）；机制见上 |
| C4 exec | **PASS** | 三计数出现且递增 |
| C4 router | **FAIL（残余）** | 未聚合，仅 per-shard 可见；未自行补实现 |
| C5 新对抗 | **PASS（找到新打穿点，均 visible）** | k4+1.2s/失败、k3+1.8s/失败 → 过期但可见 |

## 2. 总判定

- **B3 已闭合 = PASS**：加固后 k=1/2/3/4 全部 `completed`、无过期、token 前进、span>30s；k=5 按设计落到**可见** fail-closed（retry_exhausted→lease.lost→idle/lease_expired+terminal interrupted），计数/探针均出现。上一轮唯一打穿点不复现。
- **最终冻结代码「可否判 FIXED」= FAIL（条件性）**：B3 修复成立，但 **B4 reclaim 竞态出现回归**——`lease.lost` 先于 reclaim 时，回合兜底终态用过期旧 token 被拒，reclaim 只落 `idle`，**durable 无 terminal**。这与 B2 的「idle-only 可见收口」同形；B2 判据接受、B4 判据（terminal 恰一）拒绝 ⇒ B4 FAIL。且生产 full-kernel 下 `terminal.fallback_failed` 探针会被 Pool stderr 丢弃，外部只剩 idle。
- **残余**：C4-router 未聚合三计数（只有 per-shard `/healthz` 可见）；B2/B4 过期路径可产出 idle 无 terminal。

> 结论：**B3 闭合 PASS；整体 FIXED 不可判 PASS**——需实现方处置「reclaim 与 lease.lost 竞态下的 terminal 收口」与「router 计数聚合」（或由人类显式接受 idle-is-terminal 语义）。本中层不自闭合，交主线程 + GN-004。
