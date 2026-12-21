# f34 核 id → Cherry 会话 id 映射 · 红先证（RED_FIRST）

- 叶：GL-S5-W1-INFRA / f34「核 id → cherry 父会话解析」修复叶
- 时间：2026-11-03
- 方式：**离线**（无 dev / 无 CDP / 不触共享核 4096 / 不触桥 8770）
- 脚本：`red_first.py`（改前跑出 RED；改后同一脚本跑出 GREEN）
- 变更档：`.trae/documents/20261103_模块0_f34_核id映射.md`（issue_id `模块0-20261103-04`）

## 一、改前 RED（4/4）

命令：

```powershell
cd D:\eureka_agent\test_reports\f34\w1\fix_r2
python -X utf8 red_first.py
```

改前退出码 `1`，`RED_run.log` 记录 4/4 `AssertionError`：

| # | 断言 | 改前实际 | 结果 |
|---|---|---|---|
| 1 | 给定核 `ses_*`（夹具）→ 映射返回 Cherry 会话 id/父会话 id | 映射实现不存在（脚本转为 `AssertionError`） | **AssertionError** |
| 2 | 未命中必须 `ok=False` + `mapping_missing:<reason>` + 不伪造 mapping | 映射实现不存在 | **AssertionError** |
| 3 | 守卫配置接受映射源 + 具备核→Cherry 主行动目标解析 | `EurekaConfig` 不接受 `agents_db_paths` | **AssertionError** |
| 4 | 映射失败必须可登记 `mappingMissing/mappingReason` | 守卫无映射失败登记助手 | **AssertionError** |

关键异常原文（UTF-8）：

```text
RED   case1 核 ses_* → Cherry 会话 id/父会话 id
      AssertionError: 核 ses_* → Cherry 会话映射实现不存在
RED   case2 未命中返回 None + mapping_missing
      AssertionError: 核 ses_* → Cherry 会话映射实现不存在
RED   case3 守卫接受映射源配置
      AssertionError: 守卫配置尚不接受映射源（agents_db_paths）
RED   case4 映射失败登记字段
      AssertionError: 守卫尚无映射失败登记字段助手
```

## 二、改后 GREEN（4/4）

```powershell
cd D:\eureka_agent\test_reports\f34\w1\fix_r2
python -X utf8 red_first.py
```

`GREEN_run.log`：

```text
GREEN case1 核 ses_* → Cherry 会话 id/父会话 id
GREEN case2 未命中返回 None + mapping_missing
GREEN case3 守卫接受映射源配置
GREEN case4 映射失败登记字段

4/4 green, 0 red
```

## 三、判据非恒真证据

- 同一脚本、同一断言：改前 4/4 `AssertionError` → 改后 4/4 通过 ⇒ 断言具备区分力，非恒真。
- 观测动作确实发生：
  - case1/2 真实构造临时 `agents.db`（sessions 表），真实执行 SQLite 只读查询；
  - case3 真实调用 `EurekaConfig(agents_db_paths=[...])`；
  - case4 真实调用 `_mapping_failure_fields()` 并读取登记字典。

## 四、真实登记簿只读 smoke（非 live）

对既有 dev-24 的 Cherry 登记簿执行**只读**映射（`mode=ro`，未启 dev / 未连 CDP / 未触核/桥）：

```text
ses_e6274c919ffe2bwSuHRhOGH8J7
  → session_1793644511835_sguux5ga9
  → parent session_1793644489002_ha62g2rcp
```

完整结果：`MAPPING_SMOKE_real_dev24.json`。该样本即上一轮 live T2 目标，说明映射源真实可用。
