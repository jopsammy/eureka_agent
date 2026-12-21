# f34 核 id → Cherry 会话 id 映射 · 器械自检（SELFCHECK）

- 叶：GL-S5-W1-INFRA / f34
- 时间：2026-11-03
- 本轮范围：**代码 + 离线单测**；live 由 GL 排程（避免与 f27 抢实例）

## 一、观测动作发生性

| 观测类型 | 自检项 | 证据 | 结论 |
|---|---|---|---|
| 映射（DB 类） | 目标锚点命中数 > 0 | 夹具 `agents.db` 插入 1 行后 `resolve()` 命中 `session_child` | ✅ 观测发生 |
| 映射（DB 类） | 真实登记簿可读且命中 | `MAPPING_SMOKE_real_dev24.json`：`ses_e6274c919…` → `session_1793644511835_sguux5ga9` | ✅ 观测发生 |
| 映射（失败类） | 未命中不伪造 | `test_mapping_miss_is_none_and_registered`：`ok=False` / `mapping=None` / `mapping_missing:not_found` | ✅ |
| 只读性 | DB 前后 SHA256 不变 | `test_mapping_is_read_only`：查询前后 `sha256` 相等 | ✅ |
| 注入类（父消息） | 父/根 prompt 调用数 | E-m9：`main_action_parent_calls == []`；E-m8：无父消息路径 | ✅ 零注入 |
| 进程类 | 未启 dev / 未连 CDP / 未触共享面 | 本轮仅 `python -m pytest` 与 SQLite `mode=ro`；无 spawn、无 HTTP | ✅ 观测动作未越界 |

## 二、红先证（两跑制）

| 类型 | 断言 | 结果 |
|---|---|---|
| RED | 映射实现存在且命中 | **AssertionError**（改前无实现） |
| RED | 未命中返回 None + mapping_missing | **AssertionError**（改前无实现） |
| RED | 守卫接受映射源配置 | **AssertionError**（`agents_db_paths` 不存在） |
| RED | 映射失败登记字段 | **AssertionError**（无登记助手） |
| GREEN | 同上 4 条 | **4/4 通过** |

改前/改后同一脚本 `red_first.py` ⇒ 判据非恒真。详见 `RED_FIRST.md`。

## 三、测试结果

| 文件 | 结果 |
|---|---|
| `test_f34_session_mapping.py` | **20 passed** |
| `test_f34_eureka_guard.py` | **26 passed** |
| `test_f34_hang_guard_logic.py` | **29 passed** |
| `test_f34_hang_guard_integration.py` | **8 passed** |
| 四文件合计 | **83 passed**（`pytest_all_f34.log`） |

新增 guard 用例：

- `test_main_action_uses_mapped_cherry_session_id`：主行动收到 Cherry 目标/父 id；record 回流；`terminal` 可求值且归因为 `guard/failed/arbitrated`。
- `test_main_action_mapping_missing_is_honest`：跳过主行动；核直连兜底；`recordAbsent=true` / `parentState=unknown` / `mappingMissing=true`；零父 prompt。
- `test_main_action_unconfigured_mapping_keeps_legacy_kernel_ids`：未配置映射源时既有行为不变。

## 四、边界与红线

- 未改 cherry / `opencode/**` / `public/**` / `.eureka/**` / `AGENTS.md` / f27 / f36 / s5-finalization；未做 git 写。
- 未起 dev、未连 CDP、未触碰共享核 4096（36228）/ 桥 8770（39560）。
- SQLite 一律 `mode=ro` + `PRAGMA query_only=ON`。
- 映射失败一律 `None` + `mapping_missing:<reason>`，不猜 id、不伪造 record。
- 未命中「需改 cherry/核」闸门 ⇒ 本轮不返回闸门包。
