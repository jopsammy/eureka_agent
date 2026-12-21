---
timestamp: "2026-11-27 00:00:00"
issue_id: "模块1-20261127-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块1_治理事件日志/test_u1_ch1.py"
  - "d:/eureka_agent/modules/模块1_治理事件日志/u1_governance_ledger.py"
  - "d:/eureka_agent/modules/模块0_核适配层/b7_readmodel.py"
affected_modules: ["模块1"]
---

# U1 support_mask 9bit 语义切薄测试对齐（D-T5 stale）

## 第一章：问题分析

### 1.1 问题现象

`python -m pytest modules/模块1_治理事件日志/test_u1_ch1.py`：**1 failed, 6 passed**。

失败例 `test_u1_ch1.py::test_support_mask_9bit_semantics_and_w2_parity`，首个断言：

```
assert u1._support_bit_index(_event(source="gn004")) == 2 * 3 + 0
E   AssertionError: assert None == 6
```

该例后续还断言 `snap["support_mask"] == (1 << 9) - 1`（0x1FF，即 bit0..bit8 全置位）。

### 1.2 根因分析（分类 = 口径过时 / D-T5，非产品缺陷）

- **2026-11-16 人类授权契约 MAJOR 语义切薄**：`public/schema/CHANGELOG.md`（governance_event_log 2.0.0）删除 `审查_结论`；同批 GN-004 不再作为 support source 参与求值。权威登记：`.trae/documents/20261116_模块0_GN004语义切薄与UI族判定_逐条呈裁.md`（M8 条）、`.trae/documents/20261116_模块0_f24GB1_DT5stale测试对齐.md`。
- **当前实现（切薄后，U1 与 W2 一致）**：
  - `u1_governance_ledger.py:62,400-418`：`_SUPPORT_SOURCES` 仍含 `GN-004`（保位宽），但 `_support_bit_index` 只允许 `source ∈ {人类裁决, 规则引擎}` 且 `event_type == permission_裁决` 且 `decision == allow` 且 `rationale` 含 `【锚点域】`；GN-004 归一后返回 `None`。
  - `b7_readmodel.py:213-234`（W2 差分 oracle）：同一谓词，GN-004 / 审查_结论 均返回 `None`。
- **测试期望是切薄前旧语义**：仍期望 GN-004 置 bit6、`审查_结论` 置 bit1/bit4、整表 0x1FF。故失败。
- 判定：产品实现（U1）与 oracle（W2）一致且符合 2026-11-16 授权语义 → **测试口径过时**。不改产品实现、不放宽为更弱断言；把测试钉到当前精确语义。

### 1.3 影响范围

仅 `modules/模块1_治理事件日志/test_u1_ch1.py` 单个用例；无关产品行为。

## 第二章：修复方案

- 期望 mask 由 `0x1FF` 改为切薄后精确值 `(1<<0)|(1<<2)|(1<<3)|(1<<5) = 0x2D`（合成记录中仅 人类裁决/已闭合、人类裁决/当前不可判定、规则引擎/已闭合、规则引擎/当前不可判定 四类置位）。
- `gn004` 别名断言改为：归一表仍 `gn004 -> GN-004`，但归一后按切薄谓词**排除**（`is None`），且与 `_support_bit_index(source="GN-004")` 相等（归一 + 排除同义）。
- 保留 9-bit 位布局结构断言（3 source × 3 status，GN-004 历史位索引 = 2*3+0 = 6），仅“是否置位”按切薄语义。
- 新增正向锚：`人类裁决/已闭合 -> 0`；`审查_结论 -> None`。
- 红先证升级：保留 bit0 反事实；新增“GN-004 仍置 bit6 = 旧语义”反事实（必抛 AssertionError），证明新断言非恒真。
- **不放宽**：新值为精确等值断言（非“非 0 / 子集”），W2 parity 逐字段保留。

## 第三章：实现步骤

- [ ] 1. 写本变更档（先写后改）。
- [ ] 2. 改 `test_u1_ch1.py::test_support_mask_9bit_semantics_and_w2_parity` 断言与注释。
- [ ] 3. 红先证（反事实 RED）→ GREEN（新断言经 W2 parity）。
- [ ] 4. 回归 `modules/模块1_治理事件日志` 全部测试。

## 第四章：预期效果

- 验证方式：目标例 GREEN；`test_u1_ch1.py` 7 passed；模块1 全量回归绿。
- 回滚方案：仅测试文件，按本档逐条旧断言还原；不涉产品/契约/数据。

## 结果

### 执行结果

- 根因分类：**口径过时（D-T5 stale）**，非产品缺陷。
- 改动：仅 `modules/模块1_治理事件日志/test_u1_ch1.py`（`test_support_mask_9bit_semantics_and_w2_parity` 同步切薄语义）。产品实现 U1/W2 零改动。
- 红先证（两跑制，独立探针）：
  - RED-1：旧语义 `_support_bit_index(gn004) == 2*3+0` → `AssertionError`（旧期望不成立）。
  - RED-2：`mask & (1<<0) == 0` → `AssertionError`（bit0 必须置位）。
  - GREEN：`_support_bit_index(gn004) is None`；`人类裁决 -> bit0`；`审查_结论 -> None`；`mask == 0x2D`。
- 回归：`python -m pytest modules/模块1_治理事件日志 -q` → **46 passed**；目标例单跑 **1 passed**。
- 需人看点：`u2_annotation_span.py:190-212`（W4）`support_bit_index` 仍在编码层保留 GN-004 位（下游 `assess_evidence` 以 `mask_for_evidence` 过滤）；与 U1/W2 编码层“GN-004 返回 None”不一致，属相邻面潜在口径分歧，未纳入本例修复范围。

