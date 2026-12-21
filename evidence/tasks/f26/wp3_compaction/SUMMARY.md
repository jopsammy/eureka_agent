# f26 WP3 · 自压缩压缩点纪律段 —— 证据（除段库 + 机械断言外，WP3 其余组成项不在本叶写面）

- **批次**：B3 · f26 WP3（提示词段栈成员，区段所有权隔离）
- **时间**：2026-11-01（CST）
- **性质**：只写 `modules/模块0_核适配层/prompt_segments/**` + 本证据目录；**未写 `public/`、未写 `modules/模块3`、未写 `modules/模块7`、未改既有模块0 文件、未改核、未启 dev、未动共享核/桥**
- **三值状态**：本叶交付（段库 + 机械断言）**已闭合**；WP3 级 f26-C4 **未闭合**（暴露过滤 hook `u0_capability_exposure.py` 与 f28 compact 接口不在本叶写面）

---

## 一、交付物

| 文件 | 作用 |
|---|---|
| `modules/模块0_核适配层/prompt_segments/__init__.py` | `Segment` / `register_segment` / `collect_segments` / `list_segments`；显式导入并各注册一次（禁自动发现，导入失败即抛） |
| `modules/模块0_核适配层/prompt_segments/compaction_discipline.py` | `COMPACTION_DISCIPLINE_KEY` + `COMPACTION_DISCIPLINE_SEGMENT`（`modes={"指挥档","狂奔档"}` + `features={"compaction"}` + `order=20`） |
| `modules/模块0_核适配层/test_prompt_segments.py` | T1~T8 + 红先证反事实（`F26_RED_FIRST=1` 启用） |

## 二、段文本与锚点命中

- **段字数**：`COMPACTION_DISCIPLINE_TEXT` = **299 字符**（11 行）。
- **锚点命中（逐字 `in`，全部命中）**：
  - `关键节点` ✅
  - `批准冻结后` ✅
  - `批收口后` ✅
  - `自压缩` ✅
  - `不得在未收口时压缩` ✅
- 门控口径：**档位用 `modes` 表达（指挥档 / 狂奔档），能力用 `features` 表达（`{"compaction"}`）**——不用 `features` 表达档位，否则贤者档带上 compaction 特性时会错误命中。

## 三、测试命令与真实结果

```
cd D:\eureka_agent
python -m pytest modules/模块0_核适配层/test_prompt_segments.py -q
```

| 跑次 | 命令尾部 | 计数 | 退出码 |
|---|---|---|---|
| 绿（正向） | `-q` | **14 passed, 3 skipped**（共收集 17） | **0** |
| 红（反事实） | `-q -k red_first -vv`（`F26_RED_FIRST=1`） | **3 failed, 14 deselected**（共收集 17） | **1** |

真实输出：`pytest.txt`（绿）、`red_first.txt`（红）。

## 四、判据逐条

| # | 判据 | 断言实现 | 结果 | 归属 |
|---|---|---|---|---|
| T1 | 两段均已注册、`list_segments()` 含两 key；order/门控字段正确 | `test_t1_*` / `test_t1b_*` | 绿 | WP3+WP9 |
| T2 | 指挥档 + `{"compaction"}` → 两段都在，compaction(20) 先于 command(30)，且连接符 = `\n\n` | `test_t2_*` | 绿 | WP3+WP9 |
| T3 | 指挥档无 features → 仅 command 段 | `test_t3_*` | 绿 | WP9 |
| **T4** | 常规档（贤者）**恒不命中**（有/无 compaction 均为空串）；贤者不在任何一段的 `modes` 中 | `test_t4_*` | 绿 | WP3 |
| T5 | 狂奔档 + `{"compaction"}` → 仅压缩段；无 features → 空串 | `test_t5_*` | 绿 | WP3 |
| T6 | 六个行为纪律锚点 / 五个拓扑复核触发词 / 三条反义约束逐条 `in` | `test_t6*`（3 支） | 绿 | WP9（证据另存 `wp9_command/`） |
| **T7** | 压缩段五个锚点逐一断言 | `test_t7_*` | 绿 | WP3 |
| T8 | 重名注册 `ValueError` 且注册表不变；未知档位空串不抛错；非 Segment `TypeError`；特性子集语义 | `test_t8*`（4 支） | 绿 | WP3+WP9 |

## 五、红先证（两跑制 · 判据非恒真）

- 红侧 = 反事实断言（期望 `AssertionError`）：`test_red_first_t2_order_inverted`（故意断言 command 先于 compaction）、`test_red_first_t4_expects_non_empty`（故意断言贤者档非空）、`test_red_first_t6_anchor_absent`（故意断言 `委派逐项攻坚` 不在段内）。
- 实测：**3 failed / 退出码 1**（`red_first.txt` 含真实 `AssertionError` 现场）。
- 绿侧：同名判据正向断言通过（`pytest.txt`，退出码 0）。**两跑同时成立 ⇒ 判据具区分力、非恒真。**
- 复算命令：`$env:F26_RED_FIRST="1"; python -m pytest modules/模块0_核适配层/test_prompt_segments.py -q -k red_first -vv`

## 六、器械自检（观测动作发生性）

| 自检项 | 证据 | 成立 |
|---|---|---|
| 收集数 > 0 | 绿跑/红跑均 `collected 17 items` | ✅ |
| 段确实被装配（非空串假绿） | T2 断言 `result == compaction + "\n\n" + command` 双侧等值 | ✅ |
| 锚点判据非恒真 | 红先证 T7 同族（T6 反事实）与 T4 反事实均红 | ✅ |
| 退出码可判 | 绿 = 0 / 红 = 1（原始输出见 `pytest.txt` / `red_first.txt`） | ✅ |
| 静默缺段防线 | 段由 `__init__.py` 显式导入并注册；缺文件即导入错误（无 try/except 兜底） | ✅ |

## 七、未闭合项

1. **f26-C4 的「暴露清单断言」未做**：`u0_capability_exposure.py`（贤者档移除 compact）不在本叶写面，属同批另一交付项。
2. **f28 compact 接口未接入**：本叶只落段库与门控声明，未验证真实 compact 工具暴露（接口依赖 f28）。
3. **mode_name 契约键以 WP0 基线（`常规档/指挥档/狂奔档`）为准**；若 V3 改口径（改用产品词），本叶 `modes` 常量需同批替换（单点：两文件的 `modes` 字段）。

## 八、禁区声明

未触碰：`public/**`、`modules/模块3/**`、`modules/模块7/**`、`u0_http_bridge.py`、`u0_kernel_adapter.py` 及模块0 其余既有文件、cherry、opencode、`.trae/**`、`.eureka/**`。未启 dev 实例，未连共享核/桥。

---

## 九、同批追加 · 暴露过滤 hook 交付（2026-11-02，f26 WP3 后行 / f28 WP2 同批）

> 文首 §六-1 所述「`u0_capability_exposure.py` 不在本叶写面」为**历史段**（前一段栈叶口径），原文保留不改；同批本叶已交付该 hook。

### 9.1 交付物

`modules/模块0_核适配层/u0_capability_exposure.py`（新建）：

| 导出 | 形状 |
|---|---|
| `COMPACTION_TOOL_NAMES` | `frozenset({"compact", "summarize"})` |
| `register_compaction_gate` / `get_compaction_gate` / `reset_gate` | 门控注入（非 callable → `TypeError`）/ 读取 / 重置 |
| `filter_exposed_tools(tools, mode_name, gate=None)` | `list`；门控 False / 无门控 / 门控抛错 → 移除压缩工具；保持原对象与原顺序 |
| `is_tool_exposed(tool, mode_name, gate=None)` | 非压缩工具恒 True |
| `last_gate_status()` | `"injected"` / `"fail_closed"` / `None` |

### 9.2 测试与证据

```
python -m pytest modules/模块0_核适配层/test_u0_capability_exposure.py -q
```

| 跑次 | 命令 | 计数 | 退出码 | 证据 |
|---|---|---|---|---|
| 绿 | 上述命令 | **10 passed, 1 skipped** | **0** | 本文件所在目录 `pytest.txt` 末尾追加段 |
| 红（反事实） | `F26_RED_FIRST=1` + `-k red_first -vv` | **1 failed, 10 deselected** | **1** | `red_first_hook.txt` |

- 红侧断言：门控 False 时故意断言 `compact` 保留 → `AssertionError: 'compact' not found in ['read', 'bash']`。
- 绿灯同名判据（移除 compact/summarize）通过 ⇒ **判据具区分力、非恒真**。
- `pytest.txt` 原段（`test_prompt_segments.py`，14 passed / 3 skipped）保留，本叶输出以 `# [f26 WP3 暴露过滤 hook · 本叶追加]` 分隔**追加**，未覆盖。

### 9.3 判据逐条

| # | 判据 | 结果 |
|---|---|---|
| E1 | 门控 False → 移除 `compact`/`summarize`，其他保留且顺序不变 | 绿 |
| E2 | 门控 True → 全保留原顺序 | 绿 |
| E3 | 无门控 → fail-closed，`last_gate_status()=="fail_closed"` | 绿 |
| E4 | 门控抛错 → 视为 False（fail-closed），其它工具不被吞 | 绿 |
| E5 | 字符串 / dict（`name` / `id`）两形态；dict 对象身份保真 | 绿 |
| E6 | `is_tool_exposed`：非压缩工具恒 True；压缩工具随门控 | 绿 |

### 9.4 器械自检

| 自检项 | 证据 | 成立 |
|---|---|---|
| 测试确实被收集 | 绿 11 collected（10+1 skip）；红 11 collected（10 deselected + 1 selected） | ✅ |
| 红侧失败类型 = `AssertionError` | `red_first_hook.txt` 原文 `E AssertionError` | ✅ |
| 判据非恒真 | 红绿两跑同案不同结论 | ✅ |
| 顺序/类型保真非假绿 | `assertIs` 校验 dict 原对象 | ✅ |
| 未触共享面 | 未启 dev、未连 4096/8770、未改既有模块0 文件 | ✅ |

### 9.5 未闭合项

1. **f26 WP1 门控尚未注入**：`register_compaction_gate` 需由 `模块7.self_compaction_gate` 接线；当前仅测试门控验证语义。
2. **桥/渲染层尚未调用 hook**：`u0_http_bridge.py` 零改动，暴露清单尚未进入真实工具暴露链路（需 f28 WP2 收口授权）。
3. **f28 compact 桥端点未接入**：hook 只消费门控，不证明 compact 端到端可用。

### 9.6 禁区声明

未触碰：`u0_http_bridge.py`、`u0_kernel_adapter.py` 及模块0 其余既有文件（零改动）、`public/**`、`modules/模块3/**`、`modules/模块7/**`、cherry、opencode、`.trae/**`、`.eureka/**`。未启 dev，未连共享核/桥。
