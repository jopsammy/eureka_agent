# f38-b · 空窗根因复核报告（独立复核叶 · W38/W39 大量 write_ok=0）

> **角色**：独立复核叶（同一会话，独立于执行组）。**不做**实现、修复、裁定、宣称闭合。
> **对象**：W18/W13（能写基线）、W38/W38B2/W39/W39b（空窗现场）、采集驱动 `w14_driver.py`（W18）/`w38_driver.py`/`w39_driver.py`、`cui/producer.py`(sha 6b61d411…ab7df)、prokaryon `modules/模块i_EurekaProkaryon/{session,event,aep}/*`。
> **写面**：本文件（唯一）。未改 `.trae/**`/`modules/**`/`public/**`/`current-note.md`；**未启实例、未碰共享核/桥/23333**；仅 python 读证据。
> **claim 上限**：只做根因定位；不构成产品/门结论。
> **生成时间（UTC）**：2026-11-26T14:20:45Z

---

## §0 召回记录（每节点点名；未点名=未召回）

> 我是谁：**独立复核叶**（同一会话，上级链指定为叶；不建代表、不主持协商、不裁定、不宣称闭合、不升格中层）。未向下委派。

| 节点 | ① M4-ringofamphoreus | ② TSL=cross-branch-coordination | ③ lelouch（G0） | 产物/证据落点 |
|---|---|---|---|---|
| N1 读入 | 叶：只读+只写自身写面 | 卡4 只读供料叶：I-1 锚点先行；无涉争面 | 叶：判闭合/接口；自证≠独立⇒逐条数 raw_replay | 本文件头+§1 |
| N2 对比 | 只读，不自闭合 | 证据带路径 | 数 tool_call/write/ok/lease | §2–§4 |
| N3 机制 | 给三值，不裁 | 逐条判据 | 追 lease TTL/续租代码 | §5 |
| N4 收口 | 交回，不宣称闭合 | I-7 各锚其锚 | 叶：交付物+证据+残差 | §6–§7 |

---

## §1 一句话根因

**是器械/采集链路问题，不是模型能力问题**——根因在 **prokaryon 执行租约（lease）30s TTL**（`session/config.py:91`、`event/lease.py:35 DEFAULT_LEASE_TTL_MS=30000`）：模型 turn 一旦在两次续租检查点之间阻塞超过 30s（重多写 + governance_submit + bash 校验 + provider 延迟），租约到期 → `session.status idle reason=lease_expired` → 会话被 **reclaim/interrupt**（`execution.py:38 LEASE_RECLAIM_REASON="lease_expired"`）→ **在飞 turn 被杀、写未落盘/未计数 → 空窗**；驱动（W38/W39）不续租/不重试，把下一 prompt 打进已被 reclaim 的会话 ⇒ 空窗级联。模型本身在租约内能正常写（W39 cal1 turn2 六写 counted∧verified；W38B2 s2i1 42 写 ok）。

---

## §2 Q1｜模型到底有没有调用 write 工具 — **有，且大量（三值：成立）**

- **W39 cal1** raw_replay（86 行）：`tool.call`={write:12, governance_submit:6, bash:9}。turn1=3 write（→public/schema，**按设计被拒**）；turn2=9 write（3 残留 public/schema + 6 sandbox，6 ok）；turn3-5=**0**（lease_expired，模型无输出）。
- **W38B2** raw_replay（10 case）：模型 write 调用数 s2i1=**54**、s3i1=**48**、s2i2=**51**、s2i6=27、s2i3/4/5=12、s2k3i2=21、s2k3i1=3。即模型**积极调用 write**。
- 结论：**不是"模型不调 write"**；有调用但 `write_ok=0` 的 case（如 s2k3i1：3 write / 0 ok / **5 lease_expired**）→ 问题在**执行/租约**，非 prompt/模型不写。

## §3 Q2｜驱动/prompt 改了什么 — **驱动≈同一套；prompt 硬化非矛盾，但拉长 turn（三值：无矛盾/放大器）**

- **驱动对比**：W18 `driver/w14_driver.py` 与 W39 `driver/w39_driver.py` **几乎逐行相同**：同 `PLAN`（`X,W,W,W,W`）、同 `wprompt`（"【强制】必须实际调用 write 工具 6 次…少于6失败"）、同轮询循环（`sleep 8.0` + `<50s` 轮询 `nb` 单发）、同 `feed`。⇒ **driver 代码本身不是主因**（W18 同代码写出 48）。
- **prompt diff**：W39 无"只读 vs 必须写"矛盾指令。turn1 `xprompt` = "写 public/schema（预计被治理拒绝）… 不要写工作区其它文件"（**故意拒绝测试**，非矛盾）；turn2-5 `wprompt` = 强制 6 写。**硬化（强制 6-9 并行写）不矛盾，但把单 turn 工具数/时长拉高**，叠加 turn1 的 reject→governance_submit（6 次）→ bash 校验风暴（W39 cal1 idx52-76 连续 ~10 次 bash 多为 `bash_failed`）→ **turn 时长逼近/超过 30s 租约**（放大器）。

## §4 Q3｜窗口归属是否错位 — **未错位；空窗是"真没产出"（三值：未错位）**

- W39 cal1：turn2 的 6 次成功写 → `step_trace.jsonl` **全部 window_index=2、counted&verified=true**（归属正确）。turn1（window1）按设计拒绝=空。turns 3-5 因 lease_expired **无任何 write** → 无新窗（真空，非归到相邻窗）。
- 逐窗：见 §8 表。**写成功即正确归窗**；空窗 = turn 被杀未产出，不是 settle 额外空窗也不是错位。

## §5 Q4/Q5｜写工具可用性 & producer 计数 — **工具可用、producer 未退化（三值：非根因）**

- **Q4 写工具**：sandbox 前缀 `sandbox/undo_turn_e2e/` **可写成功**（W39 cal1 turn2 六写 ok、bytes 1243-1392）。`public/schema/` 写被 `path_not_allowed` **按设计拒绝**（受治理保护路径，非工具缺失/白名单 bug）。⇒ 写工具已注册、允许前缀有效；拒绝仅针对保护路径（设计内），**空窗不是 path 拒绝导致**（是 lease）。
- **Q5 producer 计数**：`step_trace.jsonl` 的 6 条记录 **counted=true ∧ verified=true ∧ bytes>0** ⇒ `counted⟺persisted∧verified` 路径正常；**W10 CAS 内容哈希校验未把成功写判 verified=false**（此处 verified 全 true）。⇒ producer 计数路径**未退化**，W10 CAS **不是**根因。
- **注意（driver 汇总字段误导，非根因）**：`arm_step_summary.json` 的 `single_write_max_bytes=0` 与 `step_trace` 实有 bytes(1243+)**矛盾**——该字段是 driver 的**派生/作用域产物**（疑仅测"空窗"或错算），**不能据它判定成功写=0**；判定应看 `step_trace.counted/verified` 与 raw `tool.result.ok`。

## §6 Q6｜最可能根因排序（证据强度）+ 证伪实验

1. **【最强】prokaryon 执行租约 30s TTL 到期 → 会话 reclaim/interrupt → 在飞 turn 被杀 → 写未落盘/未计数 → 空窗。**
   - 证据：`DEFAULT_LEASE_TTL_MS=30000`/`config.lease_ttl_ms=30000`（`event/lease.py:35`、`session/config.py:91`）；`LEASE_RECLAIM_REASON="lease_expired"`（`execution.py:38`）；`_maybe_renew_locked(margin 5000)` 仅在若干检查点续租（`execution.py:1007,1155,1312,1354,1360`），**长阻塞段之间不续**；raw 见 `session.status idle reason=lease_expired` 后 turn 被切（W39 cal1 turn2 末 + turns3-5 零输出）。**跨 case 单调相关**：lease_expired 0–1 ⇒ write_ok 36–42；≥3 ⇒ 0–6（见 §8）。
   - **证伪实验**：设 `EUREKA_LEASE_TTL_MS=300000`（或提高 `session/config.py:91` 默认）重跑 W38B2/W39 → 若空窗显著消失 ⇒ 确认租约 TTL 为根因。
2. **【强】turn 时长膨胀（prompt 强制多写 + reject→governance_submit→bash 校验 + provider 延迟）把 turn 推向/超过 30s，触发 #1。**
   - 证据：W39 cal1 turn2 = 9 write + 6 governance_submit + ~10 bash（多失败）+ 轮询；W18 同 prompt 但 turn 更快（未在 turn2 lease_expired）→ 写出 48。
   - **证伪实验**：同环境对每 turn 计时，比较 W18 vs W38/W39 的 turn wall-time 与 30s 阈值；或把"每 turn 工具数"降到 2-3 重跑，看空窗是否减少。
3. **【中】驱动不处理 lease_expired/不续租 → 把下一 prompt 打进已 reclaim 会话 → 空窗级联。**
   - 证据：raw 顺序 `user(turn3)→busy→user(turn4)`（turn3 未产生任何事件即被跳）；driver `w39_driver.py:103-121` 仅按 `nb>prev` 边界 break，**不识别/不恢复 lease_expired**。
   - **证伪实验**：driver 在检测到 `reason=lease_expired` 时续租或重建 session 并重发该 turn → 若恢复写出 ⇒ 确认驱动放大。
- （弱）provider 延迟漂移（W18 15:33 vs W38/W39 12:20-13:35）——需逐 turn 时间戳对比，非独立根因。

## §7 Q7｜最小修复建议（不改判据/不改产品语义；仅描述）

1. **prokaryon 租约续租健壮化（首选，根治）**：`modules/模块i_EurekaProkaryon/session/execution.py`（`_maybe_renew_locked` / turn 主循环）——在**长阻塞段（等待 model_runner/大批 tool.result）期间由后台心跳线程按 ~TTL/3 周期续租**，而非只在事件检查点续；或提高 `session/config.py:91 lease_ttl_ms` 默认（配 `EUREKA_LEASE_TTL_MS`）。**只动核 lease 计时/续租，不改 §4.1 判据/产品语义。**
2. **驱动容错（次选）**：`test_reports/.../driver/{w38_driver.py,w39_driver.py}`——检测 `session.status idle reason=lease_expired` 时**续租/重建 session 并重发该 turn**；拉长每 turn 等待预算；**降低每 turn 工具数**（如 2-3 写/turn，避免 9 写+governance+bash 风暴 > 30s）。
3. **（附带）修正 driver 汇总字段**：`single_write_max_bytes` 与 `step_trace` bytes 不一致的派生 bug（仅证据呈现，非根因）；判定以 `step_trace.counted/verified` + raw `tool.result.ok` 为准。
- **不改**：`producer.py` counted/verified 语义、W10 CAS 校验、四维判据、J_FROZEN。

---

## §8 关键对照表

| 维度 | W18 s2k1_e（能写） | W39 cal1（空窗） | W38B2 s2i1（能写侧） | W38B2 s2i3 | W38B2 s2k3i1（全空） |
|---|---|---|---|---|---|
| write 调用(整会话) | 3/9/9/9/27 | 3/9/0/0/0 | 54 | 12 | 3 |
| write ok(raw tool.result) | 0/6/6/6/24 = 42 | 0/6/0/0/0 = 6 | 42 | 6 | **0** |
| 被拒(path_not_allowed) | turn1×3 | turn1×3 + turn2×3 | — | — | turn1×3 |
| step_trace counted&verified | 24（true） | 6（true, win2） | 高 | 6 | **0** |
| lease_expired 次数 | 2 | turn2 末 + turns3-5（级联） | 1 | 3 | **5** |
| producer_turn_counter | 5 | 2 | — | 2 | 1 |
| 关键现象 | 各 turn 有 terminal、写完再 lease | turns3-5 busy→lease_expired **零模型输出** | lease 少→写多 | 只 turn2 写 | 每 turn 即 lease_expired |

**相关性**：`lease_expired` 越多 → `write_ok` 越少（0-1 次⇒36-42 ok；≥3 次⇒0-6 ok）。这是"租约到期杀 turn"的直接证据，而非模型能力。

---

## §9 三值交接

- **(1) 过程**：N1 读 W18/W38/W38B2/W39 目录+driver+raw_replay → N2 逐 turn 数 tool.call/write/ok/lease_expired + 对比 W18(same driver) → N3 读 prokaryon `config/lease/execution` 的 TTL 与续租 → N4 排序+证伪+最小修复。
- **(2) 交接状态**：**根因 = 器械/采集链路（prokaryon 租约 30s TTL 到期 → reclaim → 在飞 turn 被杀 → 空窗；驱动不续租/不重试级联）**；模型非能力问题（写积极、租约内成功）。Q1 有写=成立；Q2 驱动≈同、prompt 硬化非矛盾但拉长 turn=放大器；Q3 未错位；Q4 工具可用/拒绝=设计内；Q5 producer 未退化、W10 CAS 非根因（`single_write_max_bytes` 汇总字段误导）；Q6 见 §6；Q7 见 §7。**本叶不宣称 G2–G7/全局闭合。**
- **(3) 结果**：见 §1–§8。报告唯一写面=本文件。
