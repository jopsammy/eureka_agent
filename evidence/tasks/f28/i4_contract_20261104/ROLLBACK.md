# f28 I4 · 回滚方案

> 本变更是“**新增 public 契约 + 新增生产者/消费者 + 改桥消费方式**”；无数据迁移、无账本、无核路由、无 cherry UI。
> 回滚目标 = 回到 C2 已知有效状态：`u0_http_bridge.py` 直接 `from 模块3_控制面闸门 import capability_semantics`，`GET /api/capability/semantics` 返回 12 项。

---

## 一、回滚触发条件

任一条成立即回滚（Geass / 主线程执行并留痕）：

1. 人类 / GN-004 否决契约；
2. 落位后消费者对真实生产者投影出现**新增**拒绝（回归）；
3. 桥启动因 artifact/schema 缺失或校验失败而 fail-closed，且无法在 MINOR 内修复；
4. 发现契约形状无法承载已知消费者（C6 / 观测面）且需 MAJOR 重设计；
5. 路径 / `$id` 裁决与已批准路径冲突且无法就地纠正。

---

## 二、回滚步骤（有序）

| # | 动作 | 说明 |
|---:|---|---|
| 1 | 记录现状 | 1 个 public schema + `public/schema/CHANGELOG.md` + 家族 CHANGELOG + 生产者/消费者/artifact + 桥 diff 的 sha256 |
| 2 | 恢复桥 | `u0_http_bridge.py` 恢复 `from 模块3_控制面闸门 import capability_semantics as _cap_semantics`；`capability_semantics_projection()` 恢复原实现（每次 `validate_semantics` + 直接投影） |
| 3 | 删除消费者 | 删 `modules/模块0_核适配层/u0_capability_semantics_consumer.py`；恢复 `test_f28_capability_semantics_consumer.py` 到 C2 版本 |
| 4 | 删除生产者 / artifact | 删 `modules/模块3_控制面闸门/capability_semantics_projection.py` + `data/capability_semantics.projection.json` + 生产者测试；**不改** `capability_semantics.py` / `capability_keys.py` |
| 5 | 撤销 public | 删 `public/schema/capability/capability_semantics.schema.json` + 家族 CHANGELOG；撤销根 CHANGELOG 条目（保留历史其它条目） |
| 6 | 复验 | `python -m pytest modules/模块0_核适配层/test_f28_capability_semantics_consumer.py -q` → 恢复 8 passed / 1 skipped；桥路由回归；`GET /api/capability/semantics` → 200/12 |
| 7 | 留痕 | 回滚档写入 `.trae/documents/`；f28 `checklist.md` 追加回滚记录；I4 状态回到“未闭合（G-C2-I4-1）” |

---

## 三、不可逆点与预防

- **不可逆点**：无。公共契约是新增；生产代码改动可用 `git` / 文件快照还原；无数据写入。
- **预防**：
  - 落位前后各一份 `public/schema/**` 的 sha256 快照（Geist/Geass 侧，按既有契约落位做法）；
  - 实施批改桥前先保存 `pre/u0_http_bridge.py` 快照（C2 叶已有同类做法）；
  - 生产者 `--check` 与 `snapshot_fresh` 在落位后各跑一次；
  - 任何路径/`$id` 调整只改落位，不改内容（内容哈希可校验）。

---

## 四、回滚后状态

- 回到 **C2 已知有效状态**：模块0 直接 import 模块3 语义表；`GET /api/capability/semantics` 返回 12 项（无 `schemaVersion`）。
- **I4 残余重新登记**：`模块0 → 模块3.capability_semantics` 仍是 G-C2-I4-1 未闭合项；不得因回滚而宣称 I4 已闭合。
- 无残留引用：消费者仅被桥引用；删除后桥恢复原 import；测试同步恢复。
- **不影响**：模块3 语义值、`capability_keys`、C6 账本、核路由、cherry UI、共享核/桥运行（除非已经重启过，需再协同重启回旧码）。
