# S-A2 · GB-B1 映射复核叶 · brief（静态）

> **状态**：**静态复核完成、可裁决、未闭合**｜2026-11-07｜S-A2（GB-B1 映射复核叶）。
> **边界**：只做静态审计/复核；**未跑 live、未起 dev、未注入、未改产品码**；不宣称 B1 / GB1 / 基线闭合。
> **写面**：`test_reports/f24gb/channelB/registry/**` + 本文件（`.trae/specs/f24-golden-baseline/ledger/s_a2_brief.md`）。**未写** `current-note.md`、`public/**`、产品码、rules、根 `AGENTS.md`。
> **结论级别**：本复核只对「注册表 ↔ 权威源」的**转录一致性**做机判，并对 18 孤立路径给出**建议分类**、对 `mapping_verified` 给出**可否置 true 的判据**；**不产生任何路径/覆盖点的产品 PASS verdict**。

---

## 〇、四锚已读（重入闸门记录）

- **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（`D:\eureka_agent\.trae\specs\f24-golden-baseline\`，2026-11-07，全文）。
- 同族已读：`note.md`（全文）。
- 任务指定输入已读：`ledger/b1_brief.md`、`ledger/coverage_matrix.md`、`ledger/semantic_map.delta.md`（结构/相关段）、`test_reports/f24gb/channelB/registry/{path_registry,point_registry,isolated_paths}.json`、`test_reports/f24/channelB/selfcheck_audit.md §4.2/§4.4/§4.5/§4.6`（映射构造权威）、`test_reports/f24/channelB/runbook.md`（65 路径）、`.trae/specs/f24-dual-channel-suite/ledger/semantic_map.md`（136 id 权威）、`AGENTS.md §4.10/§4.13`。

---

## 一、核心结论（先看这里）

| 项 | 结论 |
|---|---|
| 136 点 ↔ 65 路径 diff | **0 缺失 / 0 多余 / 0 重复 / 0 未知引用 / 0 错配**（逐点 path 集合与审计态、逐路径执行态，全部与源 §4.5 一致） |
| 65 路径 ↔ f24 runbook | **65 = 65**，0 extra / 0 missing |
| 136 id ↔ f24 semantic_map | **136/136** 逐字命中 |
| 双向覆盖 | **47 引用 + 18 孤立 = 65**；`referenced ∩ isolated = ∅` |
| 点侧覆盖 | **136/136 点均有 ≥1 路径**；18 孤立是**路径侧未用**，**不是点侧覆盖空洞** |
| 18 孤立分类（建议） | **映射漏 15 / 真实孤立 3 / 已废弃 0 / 待新探针 0 / 不可判定 0**（全部 `pending R-05 / GN-004`，未删除、未自动扩展、未自我豁免） |
| `mapping_verified` 可否置 true | **不能**（现有证据只支持「转录已验证」，不支持「映射构造已复核」） |
| 正式证据 | F40 适配器 `PASS`（1 case，wall_actual ≈ 0.636s）——**仅静态审计 PASS，非产品 PASS** |

产物：`test_reports/f24gb/channelB/registry/mapping_recheck_20261107.json`（SHA-256 `6552B1C95EA729F3B4117FF56DDD7C5FC7C6996D2F4731BB80C98F14F4F153CF`）。

---

## 二、任务 1：136 点映射复核（缺失/多余/重复/错配）

**方法**：解析 `selfcheck_audit.md §4.5` 的 136 行权威表（id → 映射路径 → 路径执行态 → 审计态），与 `point_registry.json` 逐点比对；`path_registry.json` 与 `runbook.md` 比对；`semantic_map.md` 逐字命中检查。可机读 diff 落在 `mapping_recheck_20261107.json.diff`。

| 检查 | 结果 |
|---|---|
| 源表解析行数 | 136（unique 136） |
| 点 id 缺失（源有/注册表无） | **0** |
| 点 id 多余（注册表有/源无） | **0** |
| 重复点 id / 重复路径 id | **0 / 0** |
| 未知路径引用 | **0** |
| 无路径的点 | **0** |
| 逐点 path 集合错配 | **0** |
| 逐点审计态错配 | **0** |
| 逐路径执行态错配 | **0** |
| 注册表路径 ∉ runbook / runbook ∉ 注册表 | **0 / 0** |
| 点 id 不在 semantic_map.md | **0** |
| 孤立集合 == 未引用集合 | **是**（47 引用 + 18 = 65） |

**点侧路径数直方图**：`{1: 82, 2: 47, 3: 6, 8: 1}`（合计 136）。**无点侧空洞**；因此 18 条孤立路径的存在**不构成 136 点覆盖缺口**，只是路径侧未被任一覆盖点引用。

> 口径提醒：源 §4.3「设计面未映射 = 0」讲的是**点→路径**（每点至少一条）；本复核确认它成立。本文的「映射漏」专指**路径→点**侧的建议扩展候选，不推翻源结论。

---

## 三、任务 2：18 孤立路径逐条分类（建议，待裁）

> **处置纪律**：全部**保留**（`exemption` 不变），**未删除、未自动扩展映射、未自我豁免**；分类为**建议**，最终由 R-05 / GN-004 裁决。18 条脚本均存在（B05-E14 复用 B03-D09 的 f19 资产，非缺探针、非废弃）。

| # | path_id | 组 | 建议分类 | 置信 | 依据（摘要） | owner | 下一步 |
|---:|---|---|---|---|---|---|---|
| 1 | `B01-G09` | B-01 | 映射漏 | 中 | UI 复合面（IDE 开关 diff/会话序/委派区/子会话进出）；候选 CS-12/CS-19-a/CS-19-b/CS-17 | GB-B lead + R-05 | 裁定是否扩展为 CS-12+CS-19-b 多点附加路径；否则保留路径级 |
| 2 | `B02-V10` | B-02 | 映射漏 | 高 | 工具链事件序列 ∥ 核日志 = CS-02 | GB-B lead + R-05 | 扩展 CS-02 附加路径 |
| 3 | `B02-V11` | B-02 | 映射漏 | 高 | SSE question 全链 = CS-05 + CS-06 | GB-B lead + R-05 | 扩展 CS-05/CS-06 |
| 4 | `B02-V12` | B-02 | 映射漏 | 高 | GN-004 审查行为/假闭合对抗 = CS-10 | GB-B lead + R-05 | 扩展 CS-10 |
| 5 | `B02-V13` | B-02 | 映射漏 | 高 | Geass 越界/Homura 无下发不写/矩阵 = CS-08/09/11 | GB-B lead + R-05 | 扩展 CS-08/09/11 |
| 6 | `B02-V14` | B-02 | 映射漏 | 高 | `action.action=allow` + 无 ask = CS-02 放行面 | GB-B lead + R-05 | 扩展 CS-02 |
| 7 | `B03-D08` | B-03 | 映射漏 | 中 | 多终端标签页 bash = CS-02 的 bash facet | GB-B lead + R-05 | 扩展 CS-02 或保留 UI 面 |
| 8 | `B03-D09` | B-03 | 映射漏 | 高 | 委派四案例 = CS-12 + CS-13 | GB-B lead + R-05 | 扩展 CS-12/CS-13 |
| 9 | `B03-D11` | B-03 | 映射漏 | 高 | 场景构造器 n-busy/n-flood/depth = CS-14 + CS-15 | GB-B lead + R-05 | 扩展 CS-14/CS-15 |
| 10 | `B04-F01` | B-04 | **真实孤立** | 中高 | 停止语义 L1 级联，**不在 f24 136 边界**；对应 S5 delta `S5-F39-01/02/04` | GB-B + GB-M2/f39 | 留 136 外；S5-F39 delta 覆盖复核；不入 136 |
| 11 | `B04-F03` | B-04 | 映射漏 | 中 | 治理停止/重做 = CS-06 + CS-08（亦邻 S5-F39） | GB-B lead + R-05 | 扩展 CS-06/CS-08 或归 delta |
| 12 | `B04-F12` | B-04 | **真实孤立** | 高 | 桥 `/healthz bridgeCounters` 饱和/分型 = 基建容量面，非 136 语义；邻 RT-S5-11 | f21 基建 + GB-RT | 留路径级；归 RT |
| 13 | `B04-F13` | B-04 | **真实孤立** | 高 | 桥生命周期受控场景；**安全边界待核**（是否操作共享桥） | f21 基建 + GB-RT | 先读头定共享面；若是 → restricted，仅 SI/协同 |
| 14 | `B04-F15` | B-04 | 映射漏 | 高 | 断链降级非挂起 = CS-15 | GB-B lead + R-05 | 扩展 CS-15 |
| 15 | `B04-F16` | B-04 | 映射漏 | 中 | 修复复验回归（badge 消散）= CS-18 或 CS-19-a | GB-B lead + R-05 | 判归属后扩展或保留 |
| 16 | `B05-E08` | B-05 | 映射漏 | 高 | 三值真值/三值呈现（401 注入）= CS-15 | GB-B lead + R-05 | 扩展 CS-15 |
| 17 | `B05-E10` | B-05 | 映射漏 | 高 | 长会话双臂对照 = CS-01 | GB-B lead + R-05 | 扩展 CS-01 |
| 18 | `B05-E14` | B-05 | 映射漏 | 高 | 深度/挂起极值 = CS-13 + CS-15；与 B03-D09 同资产互证 | GB-B lead + R-05 | 扩展 CS-13/CS-15 |

**分类计数**：映射漏 15 / 真实孤立 3 / 已废弃 0 / 待新探针 0 / 不可判定 0。

**关键判据**：15 条「映射漏」的候选点**全部已在 136 内且每点已有 ≥1 路径**（见 JSON `existing_paths_of_candidates`），故这些扩展是**增加路径多样性**，**不改变点覆盖率**；扩展须 append-only 并经 R-05/GN-004，**不得静默改 136↔65**。

---

## 四、任务 3：`mapping_verified` 复核判据

**现状**：`point_registry.json.mapping_verified = false`；`mapping_source = f24-audit-constructed`。**本复核不修改该字段**（不覆盖既有产物）。

### 4.1 本复核已证明（转录一致性）

1. 注册表点 id 集合 == 源 §4.5 id 集合（136/136）。
2. 逐点 path 集合 == 源 §4.5（0 错配）。
3. 逐点 `f24_audit_state` == 源 §4.5（0 错配）。
4. 逐路径 `f24_exec_state` == 源 §4.4/§4.5（0 错配）。
5. 65 路径 == f24 runbook（0 extra / 0 missing）；47 引用 + 18 孤立；0 未知/重复。
6. 136 id 逐字命中 f24 `semantic_map.md`。
7. 源哈希已固定（见 §六）。

### 4.2 现有证据**未**证明（因此不能置 true）

1. **§4.2 映射构造规则的语义有效性**（为何 caseN/CS/D/OB → 某路径）**未经独立复核**——注册表只是忠实转录审计侧构造。
2. **18 孤立路径的「扩展 vs 豁免」未裁决**（全部 `pending`）。
3. **无消费方 schema + 双通过**（valid 接受 / invalid 拒绝）——现有 `audit_points.py` 只查结构，不是契约级消费方校验。
4. **无独立 GN-004 / R-05 审查记录**；S-A2 是复核叶，**不是**独立审查者（不能自审自证）。
5. 注册表只固定了 `semantic_map.md` 哈希；**§4.5 审计源哈希未固定**（staleness 风险）。

### 4.3 置 true 所需（缺什么）

- (a) GN-004 / R-05 对 **§4.2 规则 + §4.5 表** 的独立审查记录（task_id + 结论；`通过`/`警示放行`，无 HARD）。
- (b) 18 孤立**逐条裁决**（扩展映射已 append 并复核，或豁免批准 + owner + 失效条件）。
- (c) 消费方 **JSON Schema + 双通过测试**（合法载荷通过、非法载荷拒绝）。
- (d) **审计源哈希固定**（`selfcheck_audit.md` 加 pin）以防漂移。
- (e) 上述完成后**重跑本复核 + F40 证据**，再以受审编辑翻转字段。

### 4.4 建议中间态

```json
{
  "mapping_verified": false,
  "mapping_recheck_status": "transcription_verified__construction_review_pending",
  "mapping_recheck_ref": "test_reports/f24gb/channelB/registry/mapping_recheck_20261107.json"
}
```

> **裁决口径**：`mapping_verified=true` = 「映射构造已被独立复核」，**不等于**「136/136 已执行」。即便翻转，GB-B2 的 108 点/58 路径未执行仍不得写成已覆盖。

---

## 五、任务 4：产物与复算

### 5.1 产物

| 产物 | 路径 |
|---|---|
| 映射复核 JSON | `test_reports/f24gb/channelB/registry/mapping_recheck_20261107.json` |
| 复核脚本（可复算） | `test_reports/f24gb/channelB/registry/audit_mapping_recheck.py` |
| F40 适配器正式证据 | `test_reports/f24gb/channelB/registry/adapter_run_s_a2_20261107/**` |
| 本 brief | `.trae/specs/f24-golden-baseline/ledger/s_a2_brief.md` |

> `semantic_map.delta.md` **未改**：本复核无需向增量账本追加内容（无新语义条目）；f24 主表与 delta 均未覆写。

### 5.2 复算命令

```powershell
# 1) 开发自检（写入 recheck JSON）
python -X utf8 test_reports/f24gb/channelB/registry/audit_mapping_recheck.py

# 2) 正式静态证据：经 F40 唯一入口（case=120 / whole=300 → overrun 审批）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/channelB/registry/audit_mapping_recheck.py `
  --case-id s-a2-mapping-recheck `
  --case-timeout-s 120 --whole-timeout-s 300 `
  --approved-overrun --approval-ref s-a2-mapping-recheck-20261107 `
  --evidence-dir test_reports/f24gb/channelB/registry/adapter_run_s_a2_20261107

# 3) 源哈希只读断言
Get-FileHash -LiteralPath ".trae/specs/f24-dual-channel-suite/ledger/semantic_map.md" -Algorithm SHA256
Get-FileHash -LiteralPath "test_reports/f24/channelB/selfcheck_audit.md" -Algorithm SHA256
Get-FileHash -LiteralPath "test_reports/f24/channelB/runbook.md" -Algorithm SHA256
```

**本次哈希（只读断言）**：

- `semantic_map.md`：`5D26E63D794705D4FF2EA6A96BD0CB385AFBE473F02BDF4F926D829CACDC4B0A`
- `selfcheck_audit.md`：`36AC251B19A477570ACD44EAD130CB2A7EAED6F04F1FCB6F33EB5DC2CF89AE6F`
- `runbook.md`：`E696ADA5859F78ECA334A4046ADF427C08A313D60C5CC2F703AE75CD9AC11C03`
- `mapping_recheck_20261107.json`：`6552B1C95EA729F3B4117FF56DDD7C5FC7C6996D2F4731BB80C98F14F4F153CF`

---

## 六、时间墙 / 资源 / 证据（F40）

- 适配器：`run_id=20261107T012923Z_29632`，`counts={PASS:1,...}`，`exit_code=0`，**`wall_actual=0.636s`**（`case_timeout=120s`，`whole_timeout=300s`，未违规）。
- 审批：`approved_overrun=true`，`approval_ref=s-a2-mapping-recheck-20261107`，`whole_level=overrun`。
- 资源：`avail_mb_min=10747.1`（门 ≥6144），`adapter_rss_mb_max=27.3` / `child_rss_mb_max=10.2`（门 ≤1024），`orphans` 空。
- 证据 10 件：run 级 `summary.json` + case 级 9 件（`result/time_wall/preflight/cmd/stdout.log/stderr.log/progress.txt/resources/orphans`）。
- 纪律：单步 30s / case 120s / whole 300s / stall 30s / RSS 1024MB / avail 6144MB；`finally` 按适配器记录 PID 树清理；未起 dev、未注入。

---

## 七、残余 / 未闭合（显式，非沉默）

1. **`mapping_verified` 仍 = false**：需独立 GN-004/R-05 审查、18 孤立裁决、消费方 schema 双通过、审计源哈希 pin。
2. **18 孤立全部仍 `pending`**：本复核只给建议分类；**未获批准**，不得视为已豁免或已扩展。
3. **点侧覆盖 ≠ 已执行**：136 点中 15 `executed` / 13 `partial` / 108 `unexecuted` 仅为 **f24 历史基线**；`this_round_status` 全为 `unexecuted`；65 路径 7 待重跑 / 58 未执行。
4. **无消费方契约测试**：`point_registry`/`path_registry`/`isolated_paths` 的 JSON Schema + 双通过尚未建立。
5. **审计源未 pin**：注册表仅 pin 了 `semantic_map.md`；`selfcheck_audit.md §4.5` 变更无法自动检测，建议补 pin。
6. **安全边界未核**：`B04-F13` 是否操作共享桥待读头；`B04-F12` 属基建面，归 RT。
7. **未启动 GB-B2 / GB1 未闭合**：本 brief 不宣称 136/136 已执行、不宣称任何产品 PASS。

---

## 八、三段交接

- **(1) 工程过程**：读四锚 + note + b1_brief + coverage_matrix + 三注册表 + f24 `selfcheck_audit §4.2/§4.4/§4.5` + f24 runbook + semantic_map（含 delta）→ 写 `audit_mapping_recheck.py` → 解析源 §4.5 逐点 diff（136/136）→ 65↔runbook 对齐（65/65）→ 136↔semantic_map 命中（136/136）→ 18 孤立逐条分类 → `mapping_verified` 判据 → 经 F40 适配器正式复跑 PASS → 写 `mapping_recheck_20261107.json` + 本 brief。
- **(2) 交接状态**：**静态复核完成、未闭合**。`mapping_verified=false`（且现有证据下**不可置 true**）；18 孤立分类为**建议、pending R-05/GN-004**；**未进入 GB-B2 / GB1 未闭合**。
- **(3) 最终结果**：136↔65 diff **全 0**（缺失/多余/重复/未知/错配）；65 = 47 引用 + 18 孤立；18 分类 **15 映射漏 / 3 真实孤立 / 0 废弃 / 0 待新探针 / 0 不可判定**；`mapping_verified` **不可置 true**，缺 5 类证据（见 §4.3）。**不宣称 B1/GB1 闭合、不宣称任何产品 PASS。**
