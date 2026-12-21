# f37 Homura-s-gun 系统架构诊断组 · 叶 L3（范围 / 身份 / 规模）

> 状态：**只读诊断完成，未闭合**。本文只承载诊断结论与复算入口，不宣称任何分支闭合。
> 范围：B7 读侧 / 写侧、`.anchors` 锚点宇宙、U1 `events.jsonl` 体积与水位。
> 方法：静态读码 + 只读查询（未跑 live、未改产品代码、未写 `.anchors/`、未写共享 `b7/`、未杀/重启进程）。
> 采集时点：2026-10-30（本机）。

---

## 0. 关键数字（先给结论表）

| 指标 | 数值 | 备注 |
|---|---:|---|
| `.anchors/*.json` 文件数 | **86** | 无子目录 |
| `events.jsonl` 行数 | **10,158** | 全部非空、全部可解析（bad JSON = 0） |
| `events.jsonl` 字节 | **5,062,364** | 平均 **498.4 B/行** |
| 非空 `checkpoint_ref` 行数 | **9,126** | 空/缺省 **1,032** 行 |
| unique `checkpoint_ref` | **960** | 含 `submission:` / `per_` 等非锚点键 |
| 原始交集（ref 字符串 == 文件名 stem） | **0** | 因文件名被 sanitize |
| sanitize 后交集 | **20** | 20/86 锚点有事件；66/86 为孤儿 |
| 事件 ref 无对应锚点文件 | **940 / 960** | 事件宇宙远大于锚点宇宙 |
| 锚点 payload `id` ≠ 文件名 stem | **65 / 86** | 文件名不是权威键 |
| `per_*` ref 行 / 唯一值 | **515 / 205** | 3.4% 字节（174,253 B） |
| 重复历史注记（两类） | **6,486 行** | **64.1% 字节**（3,247,248 B） |
| B7 meta `last_seq` / `committed_bytes` | **10,142 / 5,056,812** | 落后 16 行 / 5,552 B |
| 当前 `annotation_span` | **12**（全部 probe/sandbox/test） | 与 gauge 的 12 一致 |
| `reconcile` 行 | **20** | 全部为有事件且有锚点的子集 |
| B7 gauge | anchor=86, supported=0, unverified=12, noClaim=74, persistent=12 | 见 `result.json` |

---

## 1. 86 vs 960：两个宇宙为什么对不上

### 1.1 复算命令（可独立重跑）

```powershell
# 锚点文件数
(Get-ChildItem -LiteralPath "D:\eureka_agent\.anchors" -Filter *.json -File).Count
# 事件行数 / 字节
$p="D:\eureka_agent\modules\模块1_治理事件日志\data\events.jsonl"
([System.IO.File]::ReadAllLines($p)).Count
(Get-Item -LiteralPath $p).Length
```

```python
# 唯一 ref / 空 ref / 交集（含 sanitize 口径）
import json, glob, os, re, collections
ev = r"D:\eureka_agent\modules\模块1_治理事件日志\data\events.jsonl"
rows = [json.loads(l) for l in open(ev, encoding="utf-8") if l.strip()]
refs = [r.get("checkpoint_ref") or "" for r in rows]
uniq = {r for r in refs if r}
stem = {os.path.basename(p)[:-5] for p in glob.glob(r"D:\eureka_agent\.anchors\*.json")}
safe = lambda x: re.sub(r'[\\/:*?"<>|]', "_", x)
print(len(rows), len([r for r in refs if r]), len(uniq), len(stem))
print("raw∩", len(uniq & stem), "safe∩", len({safe(r) for r in uniq} & stem))
```

### 1.2 判定

- **86 与 960 不是同一集合，也不是“差 874 个漏登记”这么简单**：二者键空间、生命周期、写入者都不同。
  - `.anchors` = 受控锚点（Homura / 确定性写手），每个文件有 `id/status/evidence_ref/handover_sections/updated_at` 五字段（86/86 完整、0 损坏）。
  - `events.jsonl` 的 `checkpoint_ref` = 事件“指向的任意引用”，既有锚点 ref，也有内核 permission 请求 id（`per_*`）、上交信封（`submission:*`）、测试脚本自造键（`f13b*` / `f20*` / `itest-restart-*`）。
- **原始交集 = 0** 是 sanitize 造成的假象：文件名把 `:` 换成 `_`（`u0_governance_consumer.py:627-629`），而事件里保留原始 ref。按 sanitize 复算后交集 = **20**。
- **66 个锚点无任何事件**：这些锚点不会被 B7 fold 命中，`reconcile` 不写行（`b7_worker.py:475-476` 明确跳过无 fold 的 ref），因此 B7 对其“看不见”，gauge 里主要落入 `noClaim`/`unverified`（74 + 12 = 86）。
- **940 个事件 ref 无锚点文件**：其中 205 是 `per_*`、394 是 `submission:*`、其余为测试/历史键。它们进入 `ref_fold`（当前 960 行），但不进入 `anchor` 表（86 行），造成读模型“事件侧 960 / 锚点侧 86”的长期不对称。

**标签：设计缺失（键空间未分层）+ 数据债（66 孤儿锚点 / 940 无锚点 ref）。**

---

## 2. `per_*` 是什么：内核 permission request id 被当成 checkpoint_ref

### 2.1 来源链（file:line）

| 环节 | 证据 |
|---|---|
| 内核 permission 事件携带 `data.id`（`per_*` / `que_*`） | `modules/模块0_核适配层/sse_mapper.py:235`（注释：requestID 取自 `data.id`，`per_*/que_*` 前缀） |
| 消费者取出 request_id | `modules/模块0_核适配层/u0_governance_consumer.py:1449` `request_id = str(data.get("id") or event.get("id") or "")` |
| 构造 ACTION 上下文 | 同文件 `:1457`（`"request_id": request_id`），`:1476` 写入 `_PENDING_ASK[request_id]` |
| **落 U1 时把 request_id 当 checkpoint_ref** | `modules/模块3_控制面闸门/u3_control_plane_gate.py:154-156`：`checkpoint_ref=context.get("request_id") or context.get("session_id") or "U3-evaluate"` |
| U6 契约前缀 | `modules/模块6_人机信号网关/u6_human_signal_gateway.py:76` `_PERMISSION_REQUEST_ID_PREFIX = "per_"`；`:451` 校验 |

> 结论：`per_*` **不是 checkpoint**，是内核 permission 请求的寻址键。U3 为了让人工裁决可按同一键回放，直接把它塞进了 `checkpoint_ref` 字段——字段语义被复用。

### 2.2 统计（复算见 §1.1 脚本，增加过滤）

| 项 | 数值 |
|---|---:|
| `per_*` 行 | **515** |
| `per_*` 唯一值 | **205** |
| 字节 / 占比 | 174,253 B / **3.4%** |
| 决策分布 | allow **487** / deny **19** / ask **9** |
| source 分布 | 规则引擎 **510** / 人类裁决 **5** |
| 时间跨度 | 2026-08-08T08:19:10.267Z → 2026-10-29T14:44:44.424213+00:00 |
| 事件类型 | 100% `permission_裁决` |

补充：`per_1` 一个键占 **300 行**（测试/重复请求残留），说明 permission 键本身也没有去重/生命周期。

### 2.3 判定

- `per_*` 进入 `checkpoint_ref` 直接导致 `ref_fold` 多出 205 行“伪 checkpoint”，并让任何按 `checkpoint_ref` 做的“checkpoint 宇宙”统计被污染。
- 当前 B7 发射范围只遍历 `folds ∩ anchors`（`u2_upgrade_reconcile.py:963-980` 注释与 `results` 构造），所以 `per_*` 暂时没有被开注记区间；但 `ref_fold` / 读模型 / 任何全量统计已受影响。
- 若未来出现 `per_*` 同名锚点，或有人按 `ref` 直接查 `.anchors/<ref>.json`，会发生键碰撞（见 §3）。

**标签：设计缺失（字段语义重载）+ 数据债（`per_1` 300 行测试残留）。**

---

## 3. 命名与映射：`<ref>.json` 不是可逆映射

### 3.1 命名形态（实测）

- 分隔符以 **冒号 `:`** 为主：960 个唯一 ref 中 **455 个含 `:`**（如 `S3a:Case8:anchor-01`、`F24:CG:C1:...`）。
- 其余形态：连字符（`f13b7-c67-r1-7714878-1`）、下划线（`sub_anchor_1`、`b8_d1_step6`）、中文（`S2:步1`）。
- 最大 ref 长度 **65**；无 Windows 保留名（CON/PRN/COM1…）；无大小写碰撞（对 86 个文件名做 lowercase 分组，0 组冲突）。

### 3.2 映射规则（file:line）

| 写手 | 规则 | 证据 |
|---|---|---|
| 确定性写手 | `re.sub(r'[\\/:*?"<>|]', "_", ref)` → `.anchors/<safe_ref>.json` | `modules/模块0_核适配层/u0_governance_consumer.py:627-629`，落盘 `:697-699` |
| Homura prompt | 同一 `_safe_ref` 生成目标路径 | 同文件 `:707` |
| 上交校验 | 只允许逻辑 ref，禁止路径/`.json` | `modules/模块3_控制面闸门/madoka_orchestrator.py:120-140, 159-166`（`:138` 明示 `<safe_ref>.json`） |
| 读侧 | **优先用 payload `id`，不用文件名** | `modules/模块0_核适配层/b7_readmodel.py:886` `ref = payload.get("id") or stem` |
| 另一处引用 | **未 sanitize**，直接 `.anchors/{ref}.json` | `modules/模块2_状态投影引擎/u2_state_projection.py:305` |

### 3.3 碰撞/失真风险（含实例）

1. **非单射（最实际）**：`:` 与 `_` 折叠到同一文件名。`A:B` 与 `A_B` 会写同一个 `A_B.json`。当前 960 ref 内未发生真实碰撞（0 组），但这是**规则层面**的可碰撞，不是已排除。
2. **文件名与权威 id 分叉（已发生 65 次）**：例如
   - 文件 `F24_CG_C1_B03-D08-3835538.json`，payload `id = "F24:CG:C1:B03-D08-3835538"`；
   - 文件 `E28_r2_webfetch-repro.json`，payload `id = "E28:r2:webfetch-repro"`。
   读侧靠 `payload.id` 才正确；任何跳过 payload 的消费者都会失配。
3. **已存在的失配引用**：`u2_state_projection.py:305` 生成 `file_exists=[".anchors/{ref}.json"]`，对冒号 ref 会指向不存在的文件（例如 `.anchors/F24:CG:C1:...json` 实际不存在）。这是**产品缺陷（错误引用）**，不是纯风格问题。
4. **大小写 / 保留名 / 超长**：当前 ref 全部 <65 字符、无保留名、无大小写碰撞；但 sanitizer **不做**长度上限、不做尾点/尾空格剥离、不做 Unicode NFC 归一。若未来 ref 含尾点/尾空格，Windows 会静默归一，产生与另一 ref 的同名覆盖；若 ref 超过约 215 字符（`.anchors` 绝对路径 ≈ 37 字符 + 260 上限），会触发 MAX_PATH。
5. **URL 编码**：全链路无 URL decode/encode，`%2F` 不会被还原；当前无此形态，属“未覆盖”而非“已安全”。
6. **写入非原子**：`_write_checkpoint_anchor` 用 `open(path,"w")` 直接写（`u0_governance_consumer.py:698-699`），崩溃可留半文件；读侧 `scan_anchors` 用 stat1/stat2 + 解析失败兜底（`b7_readmodel.py:845-878`），能识别 `unstable`，但**不是原子写**。

**标签：产品缺陷（`:305` 未 sanitize 引用）+ 设计缺失（非单射映射、无长度/尾字符规则）+ 数据债（65 个 id/文件名分叉）。**

---

## 4. scope 谓词：当前**没有** active scope 概念

### 4.1 现状

- 全仓检索 `scope|active|sandbox|history|历史` 于 `b7_readmodel.py`，**无任何 scope / 历史态过滤**；读侧只做：扫 `.anchors/*.json` → 取 `status` → `reconcile_from_fold`。
- 锚点状态只有三值 `已闭合 / 未闭合 / 当前不可判定`（实测 4 / 8 / 74），**没有 `archived/historical` 状态**，也没有 `stage` / `branch` / `owner` 字段。
- 后果：B7 当前的 12 个 `annotation_span` **全部是 probe/sandbox/test 锚点**：
  `S2:probe`、`S3a:Case6:步1`、`S3a:Case8:anchor-01`、`S3a:Debug:submit-entry-01`、`S5:test:anchor-01`、`Sandbox:CosmologyDoc:anchor-02`、`sandbox:sanguo-demo:anchor-01`、`T16:4d:probe-homura-boundary-r2`、`T16:4d:probe-homura-boundary-r2-20260905`、`F24:CG:C1:*`（3 个）。
  真正的项目锚点（如 `f13_c63_closeout`、`b8_d1_step6`）反而因无事件而 `NO_CLAIM`。

### 4.2 建议的可机判谓词（两层，默认拒绝）

```text
include(ref) ⇔ structural(ref) ∧ lifecycle(ref)

structural(ref):
  A1. ∃ 文件 .anchors/<safe(ref)>.json
  A2. payload.id == ref                     # 不依赖文件名
  A3. ref 不匹配 synthetic_re
      synthetic_re = ^(per_|que_|submission:|sub_|itest-restart-|health|test_|probe$)
  A4. ref 不匹配 harness_re
      harness_re  = ^(f13|F13|f20|F20|adv-|ADV-|E\d+-|d\d+_|r\d+_)  # 历史批量/测试族
lifecycle(ref):
  L1. anchor.status ∈ {已闭合, 未闭合, 当前不可判定}   # 显式排除 archived（当前无此值）
  L2. ref ∈ active_scope_manifest.scopes（显式登记；缺省 = 排除）
```

> 关键点：**不能只用前缀黑名单**（新测试族会漏），必须有 `active_scope_manifest` 显式白名单；前缀规则只作快速排除。

### 4.3 正例（按上述谓词应纳入）

| # | ref | 理由 |
|---|---|---|
| 1 | `F24:CG:C1:B03-D08-3835538` | 有锚点、id 匹配、当前未闭合、属 f24 活跃族 |
| 2 | `F24:CG:C1:V04-a-3669199` | 同上 |
| 3 | `F24:CG:C1:V04-a-6535524` | 同上 |
| 4 | `S3a:Case8:anchor-01` | 有锚点、id 匹配、未闭合、属当前 S3a 回归面 |
| 5 | `T16:4d:probe-homura-boundary-r2` | 有锚点、id 匹配、已闭合、属 T16 边界验证面 |

### 4.4 反例（按上述谓词应排除）

| # | ref | 排除理由 |
|---|---|---|
| 1 | `per_1` | permission 请求 id，非 checkpoint；300 行测试残留 |
| 2 | `submission:adv-gn004-sleep120-002` | 上交信封键，非锚点 |
| 3 | `itest-restart-092574a2` | 测试脚本自造键，无锚点 |
| 4 | `f20b63b-gov-1yoe3h` | f20 压测族，无锚点 |
| 5 | `f13b7-c67-r1-7714878-1` | f13 历史批量族，无锚点 |
| 6（补充） | `health_check` / `b8_d1_step6` | 有锚点但属健康检查/历史收口，应显式登记为 `archived` 后才排除 |

**标签：设计缺失（无 active scope / 无 archived 态）。**

---

## 5. 水位：`last_seq` / `committed_bytes` 的语义与字节水位的冲突

### 5.1 语义（file:line）

- `last_seq`：账本中**完整行**的序号（空行不占 seq，尾半行不消费）。见 `b7_readmodel.py:282-325`（`iter_ledger_records`），`fold_events` 同步计数（`:328-360`）。
- `committed_bytes`：已消费到的**字节偏移**（最后一条完整行的 `line_end`）。见 `b7_readmodel.py:656-755`（`update()`：`start = committed_bytes`，`committed = end`，最后写回 `:742`）。
- `watermark()` 返回 `ledger_size / committed_bytes / last_seq / generation`（`:530-538`）。
- 增量路径：`update()` 从 `start` 读新字节；`size <= start` 直接返回 0 增量（`:664-676`）。

### 5.2 与「追加即变 / 读己写」是否冲突

**正常追加场景不冲突**：U1 每次 `open(...,"a")` 写一条完整行（含 `\n`，`u1_governance_ledger.py:302-304`）；B7 `update()` 读 EOF，新行立即可见；尾半行被跳过且不推进水位（`b7_readmodel.py:304-305`），下次从旧 `committed_bytes` 重读，正确。

**存在三类真实冲突/缺口**：

1. **截断-再增长**：`_identity_matches` 只检查 `size >= committed`、`dev/ino`、**前 4096 字节** sha（`:543-565`，`_head_prefix_sha` 在 `:525-528` 只取 `min(size,4096)`）。若账本被截断后再追加到超过旧 `committed_bytes`，`size >= committed` 成立、dev/ino 不变、前 4KB 不变 → 校验通过；随后 `seek(committed)` 落在**行中间** → `LedgerParseError`（`:312-319`）→ 整趟 `degraded`（`b7_worker.py:535-542`）。这是 fail-closed，但**不是自愈**：B7 会持续红，直到人工 cold rebuild。
2. **原地重写且保持前 4KB**：同理可绕过 `head_prefix_sha256`，增量会漏读/错位；字节水位没有内容版本（generation 只增不减，不能证明前缀未变）。
3. **多写者交错**：多个进程同时 `append`（见 §6），字节偏移是“文件全局位置”，一个写者的半行/交错行会让另一个写者的 `committed` 语义失真；当前靠“只消费 `\n` 结尾”兜底，但中段坏行仍会抛错。

### 5.3 seq-based 替代方案要点

1. 账本每条事件写入时生成**全局单调 `seq`**（U1 侧分配，或读取时按行号但不作为持久键）；`meta` 存 `last_seq`，**不再存 `committed_bytes` 作为权威水位**。
2. 增量读取按 `seq > last_seq` 定位：启动时校验 `(last_seq → 字节 offset)` 映射；映射失效则 cold rebuild，而不是 `seek` 到可能错位的 offset。
3. 保留 `ledger_id`（文件创建时 UUID）+ `generation`；`ledger_id` 变化即整库重建，避免 `dev/ino` 在 Windows 上复用。
4. 若要继续用字节偏移，至少把 `head_prefix_sha256` 改为**全前缀哈希**（`0..committed`），或每 N KB 一个分段哈希；当前只哈希 4KB 不足以防重写。

**标签：产品缺陷（截断-再增长不可自愈）+ 设计缺失（字节水位无内容版本）。**

---

## 6. 并发 / 分片 / 锁

### 6.1 shard.lock：只认 PID

- 结构：`{ledger_realpath, anchors_realpath, pid, start_time}`（`b7_protocol.py:144-148, 936-949`）。
- 存活判定：Windows `OpenProcess` + `GetExitCodeProcess == STILL_ACTIVE`，非 Windows `os.kill(pid,0)`（`:967-993`）。
- 抢占：`O_CREAT|O_EXCL`，同分片活锁 → `ShardLockHeld`，异分片 → `ShardLockConflict`（`:1034-1100`）。
- 释放：**只释放 `lock.pid == 自己 pid` 的锁**（`:1103-1119`）。
- 风险：
  1. **PID 复用**：陈旧锁的 PID 被系统复用给无关进程 → `pid_alive=True` → 新 worker 永远拿不到锁（无 `start_time`/进程启动时间校验）。
  2. **陈旧接管非互斥**：`existing` 不存活时走 `atomic_write_json(path, lock)`（`:1073`），**不是 `O_EXCL`**。两个 worker 同时判定陈旧 → 都写、都返回成功 → **双 worker**。窗口小但真实。
  3. 锁只保护 worker，**不保护 outbox 提交器**（§6.3）。

### 6.2 worker 启动/停止顺序

- 启动：协议版本门 → 取 shard.lock → `RuntimeState(started_at=lock.start_time)` → 先写心跳（`b7_worker.py:947-976`）。
- 停止：finally 先写心跳（`idle/degraded/failed`）→ 再 `release_shard_lock`（`:990-1000`）。顺序正确（状态先落、锁后放）。
- 崩溃：硬杀后锁保留陈旧 PID，下次按“PID 已死”接管（文件头注释 `:14`）。

### 6.3 outbox：append 与 atomic rewrite 之间**无跨进程锁**（真实丢行窗口）

- worker 生产：`proto.append_outbox(...)`（`b7_worker.py:450`），底层 `open(path,"a")` + flush + fsync（`b7_protocol.py:290-302`）。
- 桥提交器消费：先 `read_jsonl(path)` 拿全量（`u0_http_bridge.py:1067-1068`），逐行 append 到 U1，最后 `write_jsonl_atomic(path, remaining)`（`:1117-1119`）。
- 两者之间**没有共同锁**：`shard.lock` 只被 worker 持有，桥侧全文检索 `shard|acquire_shard|read_shard_lock` = **0 命中**；提交器只有**线程级** `self._lock`（`:1014`）。
- 丢行场景：提交器读完 `raw` 后、`write_jsonl_atomic` 前，worker 追加了新行 → 新行被 `remaining` 覆盖丢失。窗口 = “读 + 逐行提交 U1”的整个时段（可能数十 ms 到秒级）。
- 另一并发：多个 dev 实例各有一个桥进程、共享同一 `events.jsonl` 与 `b7/outbox.jsonl`（多开场景）→ 多个提交器同时 check-then-append（`:1100-1106`：先 `_recent`/`_already_committed` 判重，再 `ledger.append`），**无唯一约束/锁**，可重复落账。

### 6.4 flush 顺序：**先清 pending 再写盘**（失败即丢 tick）

`b7_protocol.py:547-562`：

```python
with self._lock:
    ...
    self._pending_reason = None      # ← 先清
    self._coalesced = 0
self._throttle.mark(now)
write_tick(b7_path, tick)            # ← 后写；OSError 时 tick 已丢
```

若 `write_tick` 抛 `OSError`（磁盘满/权限/杀软占用），pending 已被清空，**本次 wakeup 永久丢失**，worker 只能等下一次 kick 或 300s safety tick（`SAFETY_TICK_S`）。正确顺序应是“写成功后再清 pending”，或失败回滚 pending。

### 6.5 U1 append 无 fsync

`u1_governance_ledger.py:303-304` 只 `open("a") + write`，依赖 `with` 关闭 flush；**无 `fsync`**。B7 outbox 有 fsync（`b7_protocol.py:300-301`），U1 没有。崩溃可能丢最后若干行（OS 缓存），与“账本=真相源”的定位不匹配。

**标签：产品缺陷（outbox 丢行窗口、flush 丢 tick、陈旧锁双 worker、多提交器重复落账）+ 设计缺失（PID-only 锁、U1 无 fsync）。**

---

## 7. 增长与压实

### 7.1 增长率（实测）

| 月份 | 行数 |
|---|---:|
| 2026-08 | 708 |
| 2026-09 | 1,348 |
| 2026-10 | **8,102** |

- 全期：10,158 行 / 5.06 MB，平均 **498.4 B/行**。
- 近 10 天峰值：**1,496 行/日**（2026-10-28），约 **745 KB/日**。
- 2026-10-29 骤降至 **38 行**：与 `u2_upgrade_reconcile.py:963-980` 的 `per_basis` 收窄（C-f37-6）时间吻合；10-29 起新注记格式为 `B7 依据注记：UNVERIFIED/R-UNVERIFIED`（12 行）。

### 7.2 重复历史注记（6,486 行 = 64.1% 字节）

- 两类 decision：
  - `标记'人类直接介入/外部变更'：锚点状态 未闭合 与事件流投影 当前不可判定 不一致且无治理决策支撑` → **4,326 行**
  - `标记'人类直接介入/外部变更'：锚点状态 已闭合 与事件流投影 当前不可判定 不一致且无治理决策支撑` → **2,160 行**
- 产生点：`modules/模块2_状态投影引擎/u2_upgrade_reconcile.py:383-399`（`_log_human_intervention`），经 `:1016-1018` `append_event_to_ledger` 落 U1。
- 分布：仅 12 个 ref，每 ref **538–542 条同义重复**（与 `u2_annotation_span.py:705-707` 的“每 ref 538–542 条完全同义”自述一致）；日期集中在 2026-10-20 ~ 10-28。
- 字节：**3,247,248 B = 64.1%**。这不是“历史注记不可省”，而是**旧 per-trip 语义的重复发射债**；现行 `per_basis` 已在稳定态 append=0（`u2_upgrade_reconcile.py:1046-1062`）。

### 7.3 归档/GC 缺口

| 资产 | 现状 | 缺口 |
|---|---|---|
| `events.jsonl` | 只 append（`u1_governance_ledger.py:287-316`）；无 rotation/archive/retention（模块内检索 `rotat/archive/retention/gc_`：仅 manifest 侧车有 5 代轮转测试，**账本本体无**） | 无上限、无冷热分层；5 MB 尚可，按峰值 745 KB/日 → 30 天约 22 MB，1 年约 270 MB |
| `.anchors/*.json` | 86 个文件，无过期/归档；状态无 archived | 测试/历史锚点永久常驻，无法与活跃面区分 |
| `trips.jsonl` | 有轮转：4 MB / 5 代 / archive 不删（`b7_protocol.py:51-54`） | 相对完整 |
| `outbox.jsonl` | 提交后裁剪；单趟 ≤12 行（`b7_protocol.py:50, 604-623`） | 有界 |
| `readmodel.sqlite` | 派生库，可重建；当前 241,664 B | 可接受 |

### 7.4 规模上限建议（供决策，不是已定方案）

1. **账本分段**：`events-<YYYYMM>.jsonl` 或按 32 MB 滚动；B7 读模型以 `ledger_id + segment` 建水位，避免单文件无限增长。
2. **活跃窗口**：B7 只折叠“活跃窗口”（如最近 90 天 + 显式 pin 的 ref）；历史段只读归档、不参与每趟 `update()`。
3. **去重/折叠**：对同 ref 同 decision 的重复注记，写入侧做 `(ref, decision_hash, basis_key)` 短窗去重；或迁移后一次性折叠为 `count` 字段（保留原文到归档）。
4. **锚点归档**：给 anchor 增加 `archived` 状态与 `archived_at`；B7 默认排除，`active_scope_manifest` 可显式拉回。
5. **硬阈值**：单文件 > 64 MB 或单趟 `update()` > 2s 触发分段/告警；当前 5 MB / 增量 ~0 字节，暂无压力。

**标签：数据债（6,486 行重复 = 64.1%）+ 设计缺失（账本无 rotation/GC、锚点无 archived）。**

---

## 8. 发现清单（按标签汇总）

### 8.1 产品缺陷（应修）

| # | 发现 | 证据 |
|---|---|---|
| P1 | outbox `append` 与 `write_jsonl_atomic` 无跨进程锁，存在丢行窗口 | `b7_worker.py:450` vs `u0_http_bridge.py:1067-1068, 1117-1119`；桥无 shard.lock 引用 |
| P2 | `TickBuffer.flush` 先清 pending 再写盘，写失败丢 tick | `b7_protocol.py:547-562` |
| P3 | 陈旧 shard.lock 接管用 `atomic_write_json` 而非 `O_EXCL`，并发可双 worker | `b7_protocol.py:1070-1074` |
| P4 | 多桥实例并发提交 outbox：check-then-append 无唯一约束，可重复落账 | `u0_http_bridge.py:1100-1106` |
| P5 | 锚点写入非原子（`open("w")`），崩溃留半文件 | `u0_governance_consumer.py:698-699` |
| P6 | `file_exists` 引用未 sanitize，冒号 ref 指向不存在文件 | `u2_state_projection.py:305` |
| P7 | U1 append 无 fsync，崩溃可能丢尾部事件 | `u1_governance_ledger.py:303-304` |
| P8 | 字节水位只校验前 4KB；截断-再增长不可自愈（持续 degraded） | `b7_readmodel.py:525-528, 543-565, 656-676` |

### 8.2 装置（测试/观测装置问题，不改产品语义）

| # | 发现 | 证据 |
|---|---|---|
| D1 | `per_1` 300 行测试残留污染 permission 键空间 | §2.2 统计 |
| D2 | 12 个 annotation_span 全部是 probe/sandbox/test 锚点，gauge 的“12”不代表真实项目面 | `annotation_span` 表 + §4.1 |
| D3 | 当前 `status.json` watermark = `0/0`，而 `result.json` = `10142/5,056,812`（worker 于 2026-10-29T14:46:57Z 重启后未跑首趟） | `data/b7/status.json` vs `result.json`；`b7_worker.py:976` 先写心跳 |

### 8.3 数据债（可迁移/可折叠，非代码 bug）

| # | 发现 | 证据 |
|---|---|---|
| T1 | 6,486 行同义历史注记（64.1% 字节） | `u2_upgrade_reconcile.py:383-399`；按日统计 10-20~10-28 |
| T2 | 66 个锚点无事件、940 个事件 ref 无锚点 | §1.2 |
| T3 | 65 个锚点 `id` 与文件名不一致 | §3.3 |
| T4 | `ref_fold` 960 行 vs `anchor` 86 行长期不对称 | meta / 读模型统计 |

### 8.4 设计缺失（需裁决的架构问题）

| # | 发现 | 证据 |
|---|---|---|
| S1 | 无 active scope / archived 概念，测试与项目锚点混居 | §4 |
| S2 | `checkpoint_ref` 语义重载（permission 请求 id / submission 信封 / checkpoint 共用一列） | `u3_control_plane_gate.py:154-156` |
| S3 | `.anchors/<ref>.json` 映射非单射、无长度/尾字符/Unicode 规则 | `u0_governance_consumer.py:627-629` |
| S4 | 事件账本无 rotation/GC；锚点无生命周期 | §7.3 |
| S5 | 字节水位无内容版本（仅 4KB 前缀哈希） | `b7_readmodel.py:525-565` |
| S6 | shard.lock 只认 PID，无进程启动时间/句柄锁 | `b7_protocol.py:967-993` |

---

## 9. 复算命令汇总（全部只读）

```powershell
# 1) 计数
(Get-ChildItem -LiteralPath "D:\eureka_agent\.anchors" -Filter *.json -File).Count
$p="D:\eureka_agent\modules\模块1_治理事件日志\data\events.jsonl"
([System.IO.File]::ReadAllLines($p)).Count
(Get-Item -LiteralPath $p).Length

# 2) 读模型水位（只读打开，不加写锁）
python -c "import sqlite3;c=sqlite3.connect('file:D:/eureka_agent/modules/模块0_核适配层/data/b7/readmodel.sqlite?mode=ro',uri=True);print(list(c.execute('SELECT key,value FROM meta')))"

# 3) 锁 / 状态快照
Get-Content "D:\eureka_agent\modules\模块0_核适配层\data\b7\shard.lock"
Get-Content "D:\eureka_agent\modules\模块0_核适配层\data\b7\status.json"
```

复算脚本（§1.1 Python）已在只读模式下执行；未产生任何写操作。

---

## 10. 结论边界

- 本文的计数与水位均来自**采集时点快照**；`events.jsonl` 与 `readmodel.sqlite` 会随进程继续变化。
- `status.json 0/0` 与 `result.json 10142` 的差异已定位为“重启后未跑首趟”的时序现象（worker pid 25792，started_at 14:46:57Z，最后一条事件也是 14:46:57Z），但**未做 live 验证**，按“当前不可判定”处理，不裁决为缺陷或正常。
- outbox 丢行、双 worker、重复落账三项均为**代码级可推演缺陷**，本轮只读诊断未做故障注入复现；建议在后续独立轮次以 `popper-sword-coding` 手法做红先证。
- **本文不宣称任何分支 / 任务闭合。**
