# GB-M1 · 映射增量静态核验报告（2026-11-16 GB1 静态批）

> **状态**：**未闭合（静态骨架完成）**。本报告不宣称 GB1 / CP-GB-B / CP-GB-final / B2 / 136 / 基线可信闭合。
> **角色**：f24 黄金基线支线 GB1 静态批 · GB-M1 叶（映射增量）。
> **adapter_required = false**：纯静态 JSON/文本解析；不 spawn 子进程、不执行产品/测试代码、不启 dev、不碰共享核 4096 / 桥 8770。

## 一、四锚 / 契约已读

- 开发侧四锚（原文）：`.trae/specs/f24-golden-baseline/{spec,topology,tasks,checklist}.md`（本叶重点：spec §二 GB-I4/GB-I5、§五 5.2、§六、§十一；checklist §一 C-GB-5、§二 GB-M1/GB-M2、§五、§八）。
- 组级契约：`test_reports/f24gb/gb1_static_20261116/GROUP_CONTRACT.md`。
- 增量全文：`.trae/specs/f24-golden-baseline/ledger/semantic_map.delta.md`（§一~§十三）。
- 既有证据（只读）：`test_reports/f24gb/m1/{audit_delta.py,counts.json}`、`test_reports/f24gb/m2/{audit_m2_delta.py,counts_m2.json}`。
- f24 主表（只读引用，不复制全文）：`.trae/specs/f24-dual-channel-suite/ledger/semantic_map.md`。

## 二、哈希与计数

- f24 主表 SHA-256：`5D26E63D794705D4FF2EA6A96BD0CB385AFBE473F02BDF4F926D829CACDC4B0A`（匹配 = **True**）。
- delta 头部登记 SHA-256 与实算一致：**True**。
- delta 既有条目：base **37** + supplement **43** + inflight **7** = **87**；无重复 id = **True**。
- 本批新增 `S5-GB-*`：**4** 条；登记合计 **91**。
- base 域分布：`{"f39": 8, "ursl": 8, "f28": 4, "f34": 5, "f37": 6, "f38": 6}`。
- 未标注开放项：**[]**（空 = 无未标注）。
- `mapping_verified`：**False**（R-05/GN-004 未复核，不得置真）。

## 三、append-only 证明

- old_size = **65998**；old_sha256 = `78787A5AB95978B269585A95C6C8A399C0249D669BE471B48BB946DB12495425`。
- new_size = **73681**；appended_bytes = **7683**；already_appended = **False**。
- `new_bytes[:old_size] == old_bytes`（prefix_equal）= **True**（独立重算，非仅读 proof 标志）。

## 四、断言明细

| 断言 | 结果 |
|---|---|
| `f24_hash_match` | **True** |
| `delta_registered_hash_match` | **True** |
| `no_duplicate_ids` | **True** |
| `base_37` | **True** |
| `supplement_43` | **True** |
| `inflight_7` | **True** |
| `m1_total_87` | **True** |
| `base_domain_8_8_4_5_6_6` | **True** |
| `new_entries_4` | **True** |
| `new_entries_complete` | **True** |
| `no_unlabeled_open_items` | **True** |
| `section_14_present` | **True** |
| `m1_counts_consistent` | **True** |
| `m2_counts_consistent` | **True** |
| `mapping_verified_false` | **True** |
| `append_only_prefix_equal` | **True** |
| `append_only_new_size_match` | **True** |
| `append_only_proof_flag` | **True** |
| `existing_evidence_unchanged` | **True** |

- issues：`[]`。

## 五、本批新增语义条目

| id | 类型 | 状态 | 通道 | 未归因 |
|---|---|---|---|---|
| S5-GB-D10-01 | 语义 | 待实现 | A+B | 无 |
| S5-GB-D10-02 | 动作 | 待实现 | A+B | 无 |
| S5-GB-B2-01 | 语义 | 已实现 | A | 无 |
| S5-GB-B2-02 | 语义 | 待实现 | A | 无 |

## 六、未闭合 / 阻塞（静态骨架内的显式项）

| # | 项 | owner | 最小下一步 |
|---|---|---|---|
| O-1 | D10 产品红（委派区/DB governance-child 行不可见）复核时点未修 | 模块0 U0 + cherry `EurekaAgentService` | 桥受控重启后按 D10 原 oracle 复取 LIVE1/LIVE3=true |
| O-2 | D10 修复件存在但同步补发未 live 生效；post-fix settled-drop live PASS 未捕获 | 模块0 / GB-B lead | 桥 8770 受控重启批后复跑 |
| O-3 | `mapping_verified=false` + 18 条孤立路径未复核 | GB-B lead + R-05/GN-004 | 逐条 extension_mapping/exemption + 136↔65 双向复核 |
| O-4 | 136 点数仅派生（覆盖 71 / 严格 51），权威 chains 未重算 | GB-B lead | B2 收口按两口径分别登记 |

## 七、时间墙与资源

- step / case / whole / stall = 30s / 120s / 300s / 30s。
- wall_actual = **0.007s**（limit 300s）；wall_violation = **False**；wall_trigger = `None`。
- resource：RSS max **21.83MB**（limit 1024MB）、avail min **14497.62MB**（floor 6144MB）；subprocesses_spawned = **0**。
- cleanup：`{"required": false, "orphans": [], "note": "static in-process run; no subprocess/browser/dev instance spawned"}`。

## 八、证据路径

- `mapping/mapping_verify.json`
- `mapping/entry_counts.json`
- `mapping/append_only_proof.json`
- `mapping/time_wall.json`
- `mapping/audit_mapping_static.py`（纯校验器）
- `mapping/append_mapping_section.py`（append + proof）
- `mapping/run_mapping_static.py`（静态驱动 + 墙）

## 九、复算

```powershell
python test_reports/f24gb/gb1_static_20261116/mapping/run_mapping_static.py
python test_reports/f24gb/gb1_static_20261116/mapping/audit_mapping_static.py
```

## 十、嵌套委派

- 无嵌套（本叶未向下委派任何 subagent）。

