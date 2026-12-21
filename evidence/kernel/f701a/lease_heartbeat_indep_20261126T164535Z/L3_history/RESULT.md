# f701a · L3 独立复核叶（Q5 历史矛盾复核 + 实现方证据审计）

> 角色：独立复核 L3 叶（只读；只写本目录 `test_reports/f701a/lease_heartbeat_indep_20261126T164535Z/L3_history/`）。
> 边界：未改 repo / 未 git / 未杀进程 / 未起实例；未重启共享核/桥；仅 python 只读 sqlite + Get-Item/Get-Content。
> 命令均内建 deadline（脚本内 time.time 上限 100–110s），单次 ≤5min；本进程 RSS 远低于 1GB。
> 采信纪律：实现方目录 `lease_heartbeat_review_20261126T161950Z/` **仅作对照，不采信其结论**；下面每条结论均给本叶自算的原始行/命令。
> 审计时刻（UTC）：2026-11-26T16:51:34Z（execution.py mtime 仍为 16:32:06Z，审计期间无新写）

## §0 召回记录（本叶已显式加载 G0=Zero/lelouch；未向下委派）

| 节点 | 动作 | 产物 |
|---|---|---|
| N1 读入 | 读 note:1031-1036 / f38b REPORT / 实现方 REPORT·C_forensics（仅对照） | 本文件 §1/§2 |
| N2 原始取证 | 只读 sqlite 逐会话重建 fencing_token 递增时刻；Get-Item 取 mtime/sha | §1/§2 |
| N3 判据 | 断言逐条判 成立/不成立/不可判定；不采信二手结论 | §1–§3 |
| N4 收口 | 四值归并 + 复算命令；不越级宣称闭合 | §4 |

---

## §1 断言1 —— 「成功续租 token 增长只在检查点、不在 10s 心跳节拍」→ **成立 [已证实]**

**数据源（本叶自选、自带原始 token 序列的默认 TTL 臂）**：
- run A = `test_reports/f38/f38b_w38b2_arms_20261126T122242Z/kernel/truth_eureka.db`（默认 TTL=30000，47 turn / 23 次 lease_expired）
- run B = `test_reports/f38/f38b_w39b_arms_20261126T135021Z/kernel/truth_eureka.db`（默认 TTL=30000，29 turn / 17 次 lease_expired）

**原始行摘录（run A，逐字来自 `event` 表；t 为会话内偏移，dTurn=相对最近 message.user/busy 的偏移）**：

```
ses_hmxlqmdjltaizgqgiyn5lsn6
seq=18  t= 31.626s message.user       2->4  dTurn=0.000            ← prompt acquire
seq=48  t= 57.025s message.assistant  4->5  dTurn=25.397           ← 检查点续租成功 (on10res=4.603s)
seq=53  t= 87.027s session.status     5->6  dTurn=55.399 reason=lease_expired  (距上次成功续租 +30.002s)

ses_uaqislfqgizn3zi2pn4iok4z
seq=79  t=167.859s message.assistant 10->11 dTurn=29.465           ← 检查点续租 (on10res=0.535s，但落在[25,30)=临近到期)
seq=121 t=197.373s message.assistant 11->12 dTurn=58.979           ← 检查点续租（第二窗口）
seq=153 t=227.500s session.status    12->13 dTurn=89.106 reason=lease_expired (距末次续租 +30.127s)

ses_5rdfnn7ji2vo7juhxg2ksfeq
seq=86  t=139.315s message.assistant  9->10 dTurn=25.349           ← 检查点续租
seq=156 t=203.098s session.status    12->13 dTurn=30.098 reason=lease_expired
```

**自算聚合（本叶脚本 `probe_agg.py`，非采信实现方）**：

| run | token 递增总数 | 分类：message.user(prompt acquire) / lease_expired(reclaim) / message.assistant(检查点) | 检查点偏移(相对 turn 起点,s) |
|---|---|---|---|
| w38b2 | 84 | 50 / 23 / 11 | 25.349, 26.373, 29.856, 55.905, 25.399, 28.618, 29.985, 25.856, 29.465, 58.979, 26.575 |
| w39b | 52 | 31 / 17 / 4 | 26.345, 28.419, 28.635, 27.334 |

**判读（关键）**：
1. 15 次“成功续租（非 prompt、非 reclaim）”**全部挂在 `message.assistant`（检查点）**，偏移落在 **~25–30s / ~55–59s**。
2. **没有任何一次落在 +10s 或 +20s**（即心跳 beat 应出现的整数节拍）。这正是区分“检查点续租 vs 心跳装置”的判别量。
3. 表中少数“接近 10s 整数倍”的样本（29.856 / 29.985 / 29.465）实为 **~30.0s = TTL 到期点**，不是 10/20s 节拍；而心跳若真在 +30.0s 打拍，按 `expires_at<=now` 必被判 STALE，故这些恰是“抢在到期前的检查点”，不是 beat。
4. 机制自洽：pre-fix 心跳 `interval=max(0.5,min(10,ttl/3000))=10s`（对 30s/300s 均 10s），续租仅在 `now+margin(5000)>=expires` 发生 ⇒ beat 在 +10/+20 被跳过、+30 命中到期点判 stale ⇒ **beat 结构性无法成功**。因此“成功续租只在检查点”是唯一可能，账本与机制一致。

**抽样是否足够支撑/否证该断言**：该断言是**时序结构断言**（成功续租的时相是否对齐 beat），而非频率统计。两个独立默认 TTL run 的 15 次成功续租一致落在检查点窗口、无一次在 10/20s，且与代码机制互证 ⇒ 足以支撑「这些 run 内成立」；**不外延为所有 TTL/所有 run 的普适命题**（本叶只复核被引 run 的历史断言）。

---

## §2 断言2 —— 「核启动晚于 execution.py mtime、且用 repo 源码而非冻结副本」→ **PARTIAL**

**先给硬事实（本叶实测）**：

| 项 | 实测值 | 命令 |
|---|---|---|
| 当前 `session/execution.py` mtime | **LastWriteTimeUtc = 2026-11-26 16:32:06Z**（本地 2026-11-27 00:32:06 +08:00）；SHA256 `CCB7757C…98F848`；size 125163 | `Get-Item … \| fl LastWriteTime,LastWriteTimeUtc` |
| 冻结副本 `_freeze/E2B_20261111/src/session/execution.py` | 2026-11-11 07:50:26Z，size 51255，SHA `75C909F6…A55E` | 同上 |
| 8 个被引 f38 run 核启动（kernel.log 首行，本地时） | 20:05:29 / 20:22:43 / 21:31:08 / 21:51:02 / 22:23:31 / 22:31:27 / 23:14:09 / 23:22:21（= 12:05–15:22 UTC） | `Get-Content …\kernel\logs\kernel.log -TotalCount 1` |
| run 元数据（w38b2 例） | `cmd = [D:\miniconda3\python.exe, D:\eureka_agent\modules\模块i_EurekaProkaryon\session\server.py, …]`；`pid=28932`；`server_sha256=5da7d207…` | `kernel_prokaryon_report.json` |

**分项判定**：

- **（b）「用 repo 源码而非冻结副本」→ 成立 [已证实]**：
  - launcher `driver/w5a_launch_prokaryon.py:27` `SERVER=os.path.join(MODULE,"session","server.py")`；`:99` `cmd=[sys.executable,SERVER,…]`；`:102` `cwd=MODULE`；`:106` `server_sha256=sha256_file(SERVER)`。**直接直载 repo `session/server.py`，无拷贝、无 `_freeze`**。
  - run 元数据 `cmd` 路径为 repo `模块i_EurekaProkaryon\session\server.py`；8 run `server_sha256` 一致（`5da7d207…`）、PID 各异（37496/28932/30524/37484/38020/23924/16196/38744），且各自独立 run-scoped `truth_eureka.db`。
  - 运行期模块树除 `_freeze/` 自身外，**无任何 `import _freeze` 引用**（grep 仅命中 test 内 `_publish_and_freeze_cold` 等无关名）⇒ `execution.py` 取自 repo `session/`，非冻结副本。
  - 旁证（仅对照）：实现方 `CONTRACT.md` 亦记 `_freeze/E2B_20261111` 为旧照、非运行代码。

- **（a）「核启动晚于 execution.py mtime」→ 取决于“哪个 mtime”，不能笼统判成立**：
  - **vs 当前 mtime 16:32:06Z：不成立**。8 个 f38 run 启动在 12:05–15:22Z，**早于**当前 mtime（当前 mtime 是修复后的写，晚 1–4h）。
  - **vs run 当时实际执行的 pre-fix 版本 mtime（实现方记 17:49:23 本地 = 09:49:23Z）：成立 [推断-强 / 行为反证已证实]**。理由：f38 run 用的是 **pre-fix** 代码——直接反证：`ses_juyfhl6c3hs6vsp35g4rkud6` 在 busy 后 **精确 +30.1s 被杀且无任何 2.5s 级节拍救活**；若跑的是修复后代码（心跳节拍 `interval=margin/2=2.5s`），必在 ~+27.5s（落在 [T−5,T)）续租、不会被杀。故 run 确实早于修复、执行 pre-fix 源码。
  - 语义澄清：C_forensics/REPORT 中的「mtime 17:49:23（本地）」是 **pre-fix mtime**；当前文件已被修复覆盖（16:32:06Z），两者不是同一时相。任务侧「疑约 17:49:23 本地」与实测当前值不符，**以实测 16:32:06Z（= 本地 00:32:06）为准**。

**断言2 总判**：**repo 非冻结副本 = 成立；「启动晚于 mtime」在当前 mtime 口径下不成立、在 pre-fix 口径下成立**。其**真实意图（H3 旧实例排除）成立 [已证实]**——被引 run 皆为 run 时新起、直载 repo 源码的独立核；「不成立」只是因修复落在 run 之后，并非旧实例/冻结副本所致。故判 **PARTIAL**（同时断言的两半不同值），总体四值亦 PARTIAL。

---

## §3 附加审计 —— 证据目录名早于 execution.py 当前 mtime，是否「REPORT 后代码又被改」→ **否；且不致命**

**时间序列（本叶实测/取证）**：

| 时刻(UTC) | 事件 | 来源 |
|---|---|---|
| 16:19:50Z | 证据目录**派发/命名**时间（`…_20261126T161950Z`；REPORT 头部“派发”） | 目录名 + REPORT §头 |
| 16:29:13Z | RED 首跑写盘（`logs/red_first_run.txt` mtime） | Get-Item |
| **16:32:06Z** | **execution.py 修复写入（当前 mtime/SHA `CCB7757C…`）** | Get-Item |
| 16:33:16Z / 16:33:21Z / 16:34:19Z | GREEN/消融 心跳适配器 run（`adapter_runs/heartbeat_*`；日志首行 `2026-11-26T16:34:19+00:00`） | 目录 mtime + `logs/adapter_heartbeat.txt` |
| 16:35:58–16:36:26Z | 回归适配器（r15e12 / tx6 / test_execution / a1model） | `adapter_runs/*` mtime |
| 00:35 本地(=16:35Z) / 16:41:20Z | 变更档 `20261127_模块i_租约心跳默认TTL修复.md` timestamp / 文件 mtime | frontmatter + Get-Item |

**结论 [已证实]**：
1. 目录名 16:19:50Z **早于** 16:32:06Z，是因为 **16:19:50Z 是“派发/命名”时刻，修复在 16:32:06Z（同一 review 内）落地，再于其后跑 RED→修复→GREEN→回归→收口 REPORT**。**不是「REPORT 生成后代码又被改」**：GREEN（16:33:16+）与回归（至 16:36:26Z）均在修复之后，变更档（16:35–16:41Z）亦在之后；REPORT 内容（§Q1 的 GREEN 证据）对应修后代码。
2. **证据内是否含最终代码版本快照能对齐**：
   - **未**记录 `execution.py` 自身的 sha/mtime 快照（`A_code_audit.md` 是 **pre-fix 旧行号快照**；`server_sha256=5da7d207…` 是 `server.py` 的哈希，本修复未动 server.py；`model_runner_sha256` 亦非 execution）。
   - **可对齐的替代证据 [已证实]**：修复 mtime 16:32:06Z **<** 首个 GREEN 16:33:16Z，且**审计时（16:51:34Z）mtime 仍为 16:32:06Z** ⇒ 自修复后**无任何新写**，故 GREEN/回归实际执行的字节 = 当前字节（`CCB7757C…`）；严格哈希相等无法从“证据内记录”取得（无 exec sha），但由 **mtime 不变性 + 内容含修复常量**（`execution.py:45-46 LEASE_RENEW_MARGIN_MS=5000 / LEASE_HEARTBEAT_MAX_CONSECUTIVE_FAILURES=3`；`:1165 interval=…margin_ms/2000.0`）可判定执行体即当前文件。
3. **是否要命**：**不要命**（无缺陷）——mtime 错位纯属派发名 vs 写入时相；不存在“报告后偷改代码”。**建议（非阻断）**：证据宜补记 `execution.py` 的 sha256+mtime，避免下次只能靠 mtime 不变性间接对齐。

---

## §4 四值归并与残差

- **断言1**：**成立 / FIXED**（[已证实]；15 次检查点续租 vs 0 次 10/20s 节拍，机制互证）。
- **断言2**：**PARTIAL**（repo 非冻结副本 已证实；「启动晚于 mtime」仅对 pre-fix mtime 成立、对当前 mtime 不成立；H3 旧实例排除 成立）。
- **附加审计**：无缺陷（mtime 错位=派发/写入时相差，非报告后改码）；证据缺 exec sha 快照（改进项，非阻断）。
- **残差/不可判定**：
  1. pre-fix execution.py 的**精确 mtime 已不可直接测得**（文件被修复覆盖）→ 直接测量 [不可判定]；以“被杀于 +30.1s 无 2.5s 救活”行为反证其确为 pre-fix 代码 [已证实]。
  2. 证据内无 `execution.py` sha 快照 → “GREEN 的字节==当前字节”由 mtime 不变性 [已证实]（审计期无新写），而非由记录哈希 [不可判定-by-record]。
  3. 本叶只复核被引断言，**不外延**为所有 TTL/run 的普适结论；不改判据、不宣称全局/修复闭合。

---

## §5 复算命令（原文）

```powershell
# mtime / sha（本叶实测）
Get-Item -LiteralPath 'D:\eureka_agent\modules\模块i_EurekaProkaryon\session\execution.py' |
  Format-List LastWriteTime,LastWriteTimeUtc,Length
(Get-FileHash -LiteralPath 'D:\eureka_agent\modules\模块i_EurekaProkaryon\session\execution.py' -Algorithm SHA256).Hash
# => mtimeUTC 2026-11-26T16:32:06Z ; sha CCB7757C…98F848 ; size 125163

# 8 run 核启动（kernel.log 首行，本地时）
foreach($r in @('f38b_w38_arms_20261126T120507Z','f38b_w38b2_arms_20261126T122242Z','f38b_w39_arms_20261126T133057Z','f38b_w39b_arms_20261126T135021Z','f38b_w40_arms_20261126T142331Z','f38b_w40b_arms_20261126T143105Z','f38b_w40c2_arms_20261126T151408Z','f38b_w40c3_arms_20261126T152220Z')){
  Get-Content "D:\eureka_agent\test_reports\f38\$r\kernel\logs\kernel.log" -TotalCount 1 }
# => 20:05:29 … 23:22:21（本地）= 12:05–15:22 UTC

# run 元数据（直载 repo server.py）
Get-Content 'D:\eureka_agent\test_reports\f38\f38b_w38b2_arms_20261126T122242Z\logs\kernel_prokaryon_report.json' -Raw
# => "cmd":[...,"D:\\eureka_agent\\modules\\模块i_EurekaProkaryon\\session\\server.py",...]; "server_sha256":"sha256:5da7d207…"
```

```python
# 断言1 复算：逐会话重建 fencing_token 递增（只读 sqlite）
import sqlite3, json
db = r"D:\eureka_agent\test_reports\f38\f38b_w38b2_arms_20261126T122242Z\kernel\truth_eureka.db"
c = sqlite3.connect("file:%s?mode=ro" % db.replace("\\","/"), uri=True); c.row_factory = sqlite3.Row
for sid in [r[0] for r in c.execute("select distinct aggregate_id from event")]:
    ev = c.execute("select seq,type,fencing_token,appended_at_ms,data from event where aggregate_id=? order by seq",(sid,)).fetchall()
    prev=None; turn=None
    for e in ev:
        tok=e["fencing_token"]; t=e["appended_at_ms"]
        try: reason=json.loads(e["data"] or "{}").get("reason","")
        except: reason=""
        if e["type"]=="message.user": turn=t
        if tok is not None and prev is not None and tok>prev:
            off=(t-turn)/1000.0 if turn else None
            print(sid, e["seq"], e["type"], "%d->%d"%(prev,tok), "dTurn=%.3f"%off if off is not None else "-", reason)
        if tok is not None: prev=tok
# 结果：成功续租(message.assistant)全在 ~25–30s/55–59s；无 +10/+20；其余为 message.user(prompt) 与 lease_expired(reclaim)
```

```powershell
# 附加审计：RED/GREEN 时相 vs 修复 mtime
Get-Item 'D:\eureka_agent\test_reports\f701a\lease_heartbeat_review_20261126T161950Z\logs\red_first_run.txt' | Select-Object LastWriteTimeUtc
# => 2026-11-26 16:29:13Z（< 修复 16:32:06Z ⇒ RED 在修前）
Get-Content 'D:\eureka_agent\test_reports\f701a\lease_heartbeat_review_20261126T161950Z\logs\adapter_heartbeat.txt' -TotalCount 1
# => 2026-11-26T16:34:19+00:00 …（> 修复 ⇒ GREEN 在修后，执行当前字节）
```

---

*(本叶唯一写面 = 本文件；未改 repo、未 git、未杀进程、未起实例；不越级宣称闭合。)*
