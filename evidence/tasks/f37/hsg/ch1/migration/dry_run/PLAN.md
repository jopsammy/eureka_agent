# CH-HSG-1 · 严格 uuid 迁移方案（v2.1，GN-004 警示放行；真账本未改）

> 裁决：人类 **「严格 uuid + 迁移」**（2026-11-03）。
> GN-004 首审结论 = **阻断**（task `ses_e62667d4bffegZxrClFa8QQ2e5`），阻断点 = **账本完整性侧车 `events.manifest.json` 未纳入**；另有 CRLF 字节保真、dry-run 备份、`--expect-sha`、schema default、文档陈旧等修正项。**本 v2 已逐项修正。**

---

## 一、盘点（as-of `2026-11-03T03:00:01`，只读）

| 项 | 值 |
|---|---|
| 总行数（非空） | **10,258** |
| 标准 uuid | **9,330** |
| 32hex / `evt_*` | **915 / 13** |
| 待迁移 | **928** |

> **账本仍在增长**（01:25 10,246 → 03:00 10,258；manifest generation 150）。真实执行必须**冻结窗口 + 重新快照**；执行工具在替换前二次校验 sha，变化即 `ABORTED_LEDGER_CHANGED`。
> 计数以**执行时重新盘点**为准，本表只是方案期快照。

---

## 二、引用完整性

- 928 个坏 id 在**全部事件字段**（除自身 `/id`）中精确匹配 **0**、子串匹配 **0**。
- 迁移后悬空 **0**；`MAPPING.entries[*].referenced_by` 全空。
- 仓内**非事件字段**的旧 id 引用（陈旧引用，不随迁移改写，仅登记）：
  - `modules/模块1_治理事件日志/test_u1_read_side.py:153`（历史非 uuid 容忍夹具）
  - `.trae/documents/f37-homura-s-gun/leaf-L2.md:109`（证据摘录）
  - `f14-session-abstraction/.../bridge_stdout.log`、`bridge_debug.log`（历史日志）
- `.anchors/**` 不在本 lane 可读/可写范围，未审计（`PLAN` 声明不碰）。

---

## 三、映射（确定性）

```
new_id = str(uuid.uuid5(uuid.NAMESPACE_URL, "eureka/event/" + old_id))
```

- 928 条全部可复算；与现有 uuid **0 碰撞**；**新值之间 0 重复**（v2 已加 `new_seen` 断言）。
- sidecar `MAPPING.json`（dry-run）/ `MAPPING.applied.json`（执行后），均含 new→old 反查能力。
- 不加 `legacy_id` 字段（`additionalProperties:false`）。

---

## 四、改写策略（字节级，v2 修正）

1. 以**字节**读写：`data.split(b"\n")` → 只对 928 行替换 `"id"` 的字节区间 → `b"\n".join(...)`。
   **行尾（含 CRLF）与文件尾部原样保留**（GN-004 指出的第 1–7 行 CRLF 不再被归一化）。
2. 每行改写后重新解析并**深比较**：除 `id` 外所有字段一致；字节级 `before != after` 仅限 id 区间。
3. 其余 **9,330 行**按原字节写回（逐行 `before == after`）。
4. 写前备份：`backup/events.<ts>.jsonl`（**byte-identical**，`read_bytes()` 直写 + sha 校验）→ 已实测 `backup_byte_identical = true`。
5. **manifest 侧车**：同窗口备份 `events.manifest.<ts>.json`。

---

## 五、验证（v2 新增 V8–V10）

| # | 检查 | 期望 | 状态 |
|---|---|---|---|
| V1 | 迁移前（严格 uuid） | 928 非法，全 `/id` | ✅ |
| V2 | 迁移后 | 0 非法 | ✅ |
| V3 | 改动行 | 928 | ✅ |
| V4 | 未改动行逐字节相同 | 9,330 | ✅ |
| V5 | 改动行仅 id 变化（对象级 + 字节级） | 928 | ✅ |
| V6 | 引用悬空 | 0 | ✅ |
| V7 | 真账本执行前 sha 不变（dry-run） | 一致 | ✅ |
| **V8** | `validate_manifest(...).ok` | True | ✅（dry-run probe：generation 151） |
| **V9** | `events.manifest.json` generation 单调 +1 | +1 | ✅（probe） |
| **V10** | `manifest.schema_sha` 与当前 public schema 一致 | 一致 | ✅（build_manifest 读 public schema） |

---

## 六、真实执行步骤（待批准；v2 已含 manifest）

| # | 步骤 | 说明 |
|---:|---|---|
| 1 | **冻结写入窗口** | 停 U1/U3 写入（或跨支线协同通告 + 只读窗口）；**账本仍在增长，无静默不能开始** |
| 2 | 重新快照 | `--check` 取行数/sha/mtime；`--expect-sha` 作为冻结锚 |
| 3 | 备份 | ledger（bytes）+ manifest（bytes）→ `backup/`；逐个 sha 校验 |
| 4 | 迁移 | 只改 928 行 `id`（字节级）；原子替换 |
| 5 | **重建 manifest** | `build_manifest`（全扫）+ `generation+1` + `_atomic_write_manifest` + `validate_manifest` |
| 6 | 校验 | 行数不变 / 0 非法 / 悬空 0 / manifest ok / 未改动行逐字节相同 |
| 7 | 归档映射 | `MAPPING.applied.json` + `EXECUTION.json`（含两侧车回滚点） |
| 8 | 解冻 + 观测 | 恢复写入；观察新事件是否仍产生非 uuid（U1 写入侧本已强制 UUID，需全链路确认） |
| 9 | 留痕 | `.trae/documents/` + CHANGELOG + note |

> **schema 顺序**：本次迁移不依赖 1.1.0 落地（1.0.0 无 `format` 约束，迁移后仍合法）。若 1.1.0 随后落 public，**须再重建一次 manifest**（`schema_sha` 变化），否则 U1 strict 会 `schema_drift` fail-closed。

---

## 七、风险

| # | 风险 | 缓解 |
|---|---|---|
| R1 | 执行期账本增长 → 覆盖他人写入 | `--expect-sha` 强制 + 替换前二次 sha + 行数断言；变化即中止 |
| R2 | manifest 未重建 → B7/U1 fail-closed | v2 已纳入（build + generation + validate），失败自动还原两侧车 |
| R3 | 回放主键变化 → 仓外消费者断 | `MAPPING.applied.json`（new→old）+ 陈旧引用登记 |
| R4 | 备份/映射丢失 → 不可回滚 | 双份归档；回滚工具校验 sha |
| R5 | 写后校验异常 → 停在已替换态 | try/except 全包，异常同样走原子还原并复核 sha |
