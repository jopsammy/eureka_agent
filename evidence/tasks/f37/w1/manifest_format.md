# W1-01 · U1 账本 manifest `format/1` 冻结规范

> **状态：冻结（W1 P0，2026-10-28）。** 本文件定义 U1 治理事件日志完整性侧车的**唯一格式基线**。
> 任何字段语义、哈希定义、阈值或守恒式的变更 = **新 major（`format/2`）**，不得就地改 `format/1`。
> 实现 = `modules/模块1_治理事件日志/u1_ledger_manifest.py`；调用点 = `u1_governance_ledger._append`（best-effort）。
> 性质：**B7 内部派生格式**（spec §6.1），不升 `public/` schema；无跨角色消费者。

---

## 1. 定位与文件

| 项 | 冻结值 |
|---|---|
| 格式标识 | `"format": "1"` |
| 侧车默认路径 | 与账本同目录、同主名：`events.jsonl` → `events.manifest.json` |
| 路径覆盖 env | `EUREKA_LEDGER_MANIFEST_PATH`（测试注入 / 多实例隔离） |
| 总开关 env | `EUREKA_B7_MANIFEST`：`0/false/off/no` 关闭；**缺省开启**（§8.2 回退 `integrity=off`） |
| 读写方向 | **只读账本字节**；只写侧车。**不回写、不重排、不删除账本历史**（I1） |
| 编码 | UTF-8，`\n` 换行；JSON 对象 |

---

## 2. 字段（`format/1` 冻结）

### 2.1 顶层

| 字段 | 类型 | 必填 | 语义 |
|---|---|---|---|
| `format` | string | ✅ | 固定 `"1"`；未知 major → 拒绝（quarantine） |
| `generation` | int ≥0 | ✅ | 侧车代数；每次成功写盘 +1；首建 = 0 |
| `committed_bytes` | int ≥0 | ✅ | **最后一条完整行**的结束字节偏移（= `tail.end`） |
| `sealed_head_hash` | string | ✅ | 已封段链哈希（§3.2） |
| `schema_sha` | string | ✅ | `public/schema/governance_event_log.schema.json` 的 SHA-256（漂移基线） |
| `segments` | array | ✅ | 已封段表（§2.2）；可为空数组 |
| `tail` | object | ✅ | 尾段（§2.3） |
| `updated_at` | string | ✅ | 本次写盘时间（ISO 8601，含时区） |

### 2.2 `segments[]`（已封段）

| 字段 | 类型 | 语义 |
|---|---|---|
| `path` | string | 账本文件名（侧车同目录，仅 basename） |
| `start` | int | 段起始字节（含） |
| `end` | int | 段结束字节（不含） |
| `rows` | int | 段内完整行数 |
| `sha256` | string | 段字节 `[start,end)` 的明文 SHA-256（§3.1） |

段是**逻辑字节区间**，不是独立文件：所有段指向同一账本文件的不同 byte range。段链必须连续：`segments[0].start == 0`、`segments[i].start == segments[i-1].end`、`tail.start == 最后一段.end`。

### 2.3 `tail`（尾段）

| 字段 | 类型 | 语义 |
|---|---|---|
| `start` | int | 尾段起始字节（= 最后一段 `end`，或 0） |
| `end` | int | 尾段结束字节（= `committed_bytes`；不含未完结半行） |
| `rows` | int | 尾段完整行数 |
| `sha256` | string | 尾段字节 `[start,end)` 的明文 SHA-256 |
| `hash_mode` | string | 固定 `"sha256"`（预留未来链式模式，`format/1` 只允许此值） |
| `started_at` | string | 当前尾段开始时间（ISO 8601）；段龄阈值基准 |

---

## 3. 哈希定义（可独立复算）

### 3.1 段 / 尾哈希

```
sha256(value)   = "sha256:" + hex(sha256(value))
segment.sha256  = sha256(bytes[segment.start:segment.end])
tail.sha256     = sha256(bytes[tail.start:tail.end])
sha256(b"")     = "sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
```

**不使用**时间戳、mtime 或增量链式哈希参与段内容校验——段哈希由字节区间直接复算（审计可独立验证）。

### 3.2 封段链哈希

```
sealed_head_hash = sha256("\n".join(seg.sha256 for seg in segments))
```

空链（无已封段）= `sha256(b"")`。校验时由 `segments` 复算，必须与顶层字段逐字相等。

### 3.3 `schema_sha`

```
schema_sha = sha256(整个 schema 文件字节)
```

校验时与当前 schema 复算值比对；**不等 = `schema_drift` = fail-closed**（I7：不得在漂移下图「一致」）。

---

## 4. 守恒式（`validate_manifest()` 强制断言）

设 `S = Σ (seg.end - seg.start)`、`T = tail.end - tail.start`、`R_s = Σ seg.rows`、`R_t = tail.rows`、`file_size = 账本实际字节数`。

| # | 断言 | 失败码 |
|---|---|---|
| C1 | `committed_bytes == tail.end` | `committed_bytes_mismatch` |
| C2 | `S + T == committed_bytes` | `bytes_conservation` |
| C3 | `committed_bytes <= file_size` | `committed_exceeds_file` |
| C4 | `R_s + R_t == [0, committed_bytes) 内 '\n' 字节数` | `rows_conservation` |
| C5 | 段链连续（§2.2） | `segment_chain_gap` / `tail_chain_gap` |
| C6 | `sealed_head_hash == sha256(段链复算)` | `sealed_head_hash_mismatch` |
| C7 | 每段 `sha256` 复算相等 | `segment_sha_mismatch:<i>` |
| C8 | `tail.sha256` 复算相等 | `tail_sha_mismatch` |
| C9 | `schema_sha` 与当前 schema 相等 | `schema_drift` |

**撕裂尾（torn tail）**：`file_size > committed_bytes` 时，`file_size - committed_bytes = pending_bytes` 记为**未提交字节**（半行 / 未完整落盘）。此时 C2/C3/C4 只对**已提交区间**成立，校验结果 `checks.torn_tail = true`，**仍判 `ok`**（A-L5-01）；不得把半行计入行数或哈希（A-L5-01 红先证：把半行当完整必红）。

**表不守恒即不得输出「一致」**：`ok = false` 时上层必须按完整性失败处理（I7 / fail-closed）。

---

## 5. 封段阈值与触发

| 触发 | 阈值 | 语义 |
|---|---|---|
| 字节 | 当前段 `>= 4 MiB`（4 194 304 B） | 在**行边界**处封段（允许略超阈值一个行宽） |
| 行数 | 当前段 `>= 20 000` 行 | 同上 |
| 段龄 | `now - tail.started_at >= 7 日`（604 800 s） | 仅在**在线更新路径**生效（首次全扫构建无历史段龄） |
| 干净关机 | `update_after_append(..., seal=True)` | 调用方（关机 / 收尾 / 冻结）显式封段；段龄与阈值不满足也封 |

封段动作：把 `tail` 区间冻结为一条 `segment`（`sha256` = 该区间明文哈希），`tail` 重置为 `{start: committed, end: committed, rows: 0, sha256: EMPTY, started_at: now}`，重算 `sealed_head_hash`。

---

## 6. 代数与 5 代轮转

- 每次成功写盘 `generation += 1`（首建写盘 = 0）。
- **保留 5 代**：当前文件 + `.1` / `.2` / `.3` / `.4`；写新代前依次 `current→.1`、`.1→.2`、`.2→.3`、`.3→.4`，`.4` 旧文件删除。
- 不产生 `.5`（A-L0-02 红先证：断言 `.5` 存在必红）。
- 轮转只作用于**侧车**，与账本段（逻辑区间）无关。

---

## 7. 原子写与 quarantine

### 7.1 原子写协议

```
write <path>.tmp (utf-8, \n) → flush → os.fsync(fd) → close
rotate: remove .4 → .3→.4 → .2→.3 → .1→.2 → current→.1
os.replace(<path>.tmp, <path>)
```

- 失败时删除残留 `.tmp` 并抛 `ManifestError`。
- 任何时刻要么旧侧车、要么新侧车（无中间态对外可见）。
- 不留下 `.tmp`（A-L0-02 红先证：断言 `.tmp` 存在必红）。

### 7.2 quarantine

触发：侧车不可解析 / 非对象 / **未知 major** / 缺必备字段 / `segments`·`tail` 类型非法。

动作：`os.replace(<manifest>, <manifest>.quarantine-<UTC 时间戳>[ -n])`——**移出原位、保留原件、不删除**；随后由账本全扫**重建**新侧车。禁止静默覆盖、禁止把损坏侧车当作基线继续增量。

> 侧车丢失 / 损坏 ≠ 静默重建冒充「历史未被篡改」：quarantine 文件本身就是取证物；重建只恢复**当前字节**的基线，不证明历史清白（审计 `report.json` 记录当前基线哈希）。

---

## 8. append 集成（W1-03）

- append **先成功落账**，再 best-effort 更新侧车（顺序不可颠倒）。
- 侧车任何异常：只记日志 + `manifest_stale = true`（`u1_governance_ledger.manifest_stale()`），**绝不阻断 append、不改 `append(event) -> None` 签名**。
- `EUREKA_B7_MANIFEST=0`：不更新侧车，等价 `integrity=off`——**不得据此宣称「有证据一致」**（spec §8.2）。
- 首次 append（无侧车）：全扫一次建基线（一次性成本），之后按 `tail.start` 增量。

---

## 9. Fixture：双通过 / 双拒绝

| Fixture | 构造 | 期望 | 覆盖 |
|---|---|---|---|
| **V1** 仅尾段 | 10 行账本、大阈值 → `segments=[]` | `validate.ok = true`；`Σ = file_size`；行数相等 | C1/C2/C4/C9 |
| **V2** 多段 + 尾 + 撕裂尾 | 12 行、`segment_max_rows=3`、尾部追加半行 | `ok = true`；`torn_tail = true`；`pending_bytes > 0` | C2/C3/C4 + 撕裂尾 |
| **I1** 段内位翻 | 封段后翻转段内 1 字节（同 size） | `ok = false`；`segment_sha_mismatch` | C7 |
| **I2** `committed_bytes − 1` | 改顶层已提交字节数 | `ok = false`；`bytes_conservation` / `committed_bytes_mismatch` | C1/C2 |
| **I3** 删段 | 删除 `segments[0]` | `ok = false`；`segment_chain_gap` / `sealed_head_hash_mismatch` | C5/C6 |
| **I4** schema 漂移 | `schema_sha` 改为伪造值 | `ok = false`；`schema_drift` | C9 |
| **I5** 未知 major | `{"format": "2"}` | `ManifestCorruptError`（quarantine） | 版本化 |
| **I6** 缺必填字段 | 删 `tail` | `ok = false`；`missing_field:tail` | §2 |

实现与红先证：`modules/模块1_治理事件日志/test_u1_manifest.py`（每案内嵌「反事实断言必抛 `AssertionError`」+ 正向断言）。

---

## 10. 已知边界（诚实登记）

1. **尾哈希复算成本**：尾段每 append 重新读取 `[tail.start, tail.end)` 计算明文 SHA-256；尾段上界 4 MiB（超出即封段），故成本有界。P0 接受；W2 读模型不得依赖该路径做热路径校验。
2. **段龄封段只在在线路径**：全量重建（`build_manifest`）不推断历史段龄，只按字节/行数封段。
3. **JSON 合法性不在本层**：manifest 只对**字节**负责；行是否合法 JSON / 合契约由写侧校验与历史一次校验（W1-04/05）负责。撕裂尾 + 半行拼接的坏行按坏行登记处理（W1-05 `EUREKA_LEDGER_STRICT`）。
4. **`format/1` 只允许 `tail.hash_mode = "sha256"`**；链式/分块模式若引入 = `format/2`。
5. **manifest 是权威侧车，不是可弃缓存**：丢失 = 丢失篡改基线；必须由全扫重建并留 `quarantine`/审计记录，不得静默视为「从未被篡改」。

---

## 11. 证据与复算入口

| 项 | 路径 |
|---|---|
| 实现 | `modules/模块1_治理事件日志/u1_ledger_manifest.py` |
| append 集成 | `modules/模块1_治理事件日志/u1_governance_ledger.py`（`_feed_manifest`） |
| 单测 + 红先证 | `modules/模块1_治理事件日志/test_u1_manifest.py`；证据 `test_reports/f37/w1/red_first/**` |
| 历史只读审计 | `tools/ledger_audit.py` → `test_reports/f37/w1/audit/report.json` |
| 规范正本 | 本文件（`test_reports/f37/w1/manifest_format.md`） |

复算命令：

```powershell
python -m pytest "modules/模块1_治理事件日志/test_u1.py" "modules/模块1_治理事件日志/test_u1_manifest.py" -q
python tools/ledger_audit.py            # 只读；输出 12 区间 / 6,486 行 / 10,107 行 / 守恒 ok
```
