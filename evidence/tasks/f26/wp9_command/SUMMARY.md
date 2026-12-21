# f26 WP9 · 指挥模式行为纪律段 —— 证据（除段库 + 机械断言外，WP9 其余组成项不在本叶写面）

- **批次**：B3 · f26 WP9（提示词段栈成员，区段所有权隔离：与 WP3 `compaction_discipline.py` 各占一文件，不互写）
- **时间**：2026-11-01（CST）
- **性质**：只写 `modules/模块0_核适配层/prompt_segments/**` + 本证据目录；**未写 `public/`、未写 `modules/模块3`、未写 `modules/模块7`、未改既有模块0 文件、未改核、未启 dev、未动共享核/桥**
- **三值状态**：本叶交付（段库 + 机械断言）**已闭合**；WP9 级 f26-C9 **未闭合**（编译产物断言 `wp1_contract/`、三档映射矩阵与注入活测不在本叶写面）

---

## 一、交付物

| 文件 | 作用 |
|---|---|
| `modules/模块0_核适配层/prompt_segments/command_discipline.py` | `COMMAND_DISCIPLINE_KEY` + `COMMAND_DISCIPLINE_SEGMENT`（`modes={"指挥档"}` + `features=frozenset()` + `order=30`） |
| `modules/模块0_核适配层/prompt_segments/__init__.py` | 注册表 + 装配（`collect_segments` / `list_segments`），显式注册两段 |
| `modules/模块0_核适配层/test_prompt_segments.py` | T1~T8 + 红先证反事实（`F26_RED_FIRST=1` 启用） |

## 二、段文本与锚点命中

- **段字数**：`COMMAND_DISCIPLINE_TEXT` = **703 字符**（19 行）。
- **六个行为纪律锚点（逐字 `in`，全部命中）**：
  - `委派逐项攻坚` ✅（第 1 条）
  - `关键节点拓扑复核` ✅（第 2 条）
  - `中层语义层` ✅（第 3 条，含「中层语义层与波次调优」）
  - `设计意图分叉请示` ✅（第 4 条）
  - `关键节点总体汇报` ✅（第 5 条）
  - `决策点集中化` ✅（第 6 条）
- **五个拓扑复核触发词（全部命中）**：`波次结束` / `人类新意图` / `裁决` / `遇到新局面` / `变更`
- **三条反义 / 来源约束（全部命中）**：`集中 ≠ 沉默跳过` / `未裁决项必须显式登记` / `复用 rules-7 §十一`
- **红线落点（spec §八-7）**：段内明写「自主执行 ≠ 无提呈——不得以「已获自主权」跳过设计分叉请示」；「集中 ≠ 沉默跳过」；「汇报不替代请示，也不替代未裁决项的显式登记」。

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

| # | 判据 | 断言实现 | 结果 |
|---|---|---|---|
| T1 | 两段均已注册、`list_segments()` 含两 key；order/门控字段正确 | `test_t1_*` / `test_t1b_*` | 绿 |
| **T2** | 指挥档 + `{"compaction"}` → 两段都在，compaction(20) 先于 command(30) | `test_t2_*` | 绿 |
| T3 | 指挥档无 features → 仅 command 段（压缩段被特性门控挡住） | `test_t3_*` | 绿 |
| T4 | 常规档（贤者）+ compaction → 空串 | `test_t4_*` | 绿（红证据在 `wp3_compaction/`） |
| T5 | 狂奔档 + compaction → 仅压缩段（command 段仅指挥档） | `test_t5_*` | 绿 |
| **T6** | 六锚点 + 五触发词 + 三反义约束逐条 `in` | `test_t6_*`（3 支） | 绿 |
| T7 | 压缩段五锚点逐一断言 | `test_t7_*` | 绿（红证据在 `wp3_compaction/`） |
| T8 | 重名注册 `ValueError`；未知档位空串不抛错；非 Segment `TypeError`；特性子集语义 | `test_t8*`（4 支） | 绿 |

> T2/T4 为两段共享判据，红先证输出同时存于两目录（`wp3_compaction/red_first.txt` 与 `wp9_command/red_first.txt` 内容一致）。

## 五、红先证（两跑制 · 判据非恒真）

- 红侧反事实断言：`test_red_first_t6_anchor_absent`（故意断言 `委派逐项攻坚` 不在段内）、`test_red_first_t2_order_inverted`（故意断言 command 先于 compaction）、`test_red_first_t4_expects_non_empty`（故意断言贤者档非空）。
- 实测：**3 failed / 退出码 1**（`red_first.txt` 含真实 `AssertionError` 现场，退出码与收集数均在文件内）。
- 绿侧：同名判据正向断言通过（`pytest.txt`，退出码 0）。**两跑同时成立 ⇒ 判据具区分力、非恒真。**
- 复算命令：`$env:F26_RED_FIRST="1"; python -m pytest modules/模块0_核适配层/test_prompt_segments.py -q -k red_first -vv`

## 六、器械自检（观测动作发生性）

| 自检项 | 证据 | 成立 |
|---|---|---|
| 收集数 > 0 | 绿跑/红跑均 `collected 17 items` | ✅ |
| 段确实被装配（非空串假绿） | T2 等值断言整段文本；T6 直接对段文本逐锚点 `in` | ✅ |
| 锚点判据非恒真 | 红先证 T6 反事实（断言锚点不存在）实测红 | ✅ |
| 退出码可判 | 绿 = 0 / 红 = 1（原始输出见 `pytest.txt` / `red_first.txt`） | ✅ |
| 门控可区分 | T3（指挥档无花特性）/T5（狂奔档）与 T2 三种结果互异，非恒同一分支 | ✅ |

## 七、未闭合项

1. **f26-C9 的编译产物断言未做**：`{default_reply:"allow", ec7_enabled:true}` + `auto_continue` + `review_court_active` 属 WP1（`test_reports/f26/wp1_contract/`），本叶无写权。
2. **「注入指挥档提示词 → 设计分叉触发 question、普通推进不触发」的行为层判据未做**：需共享核注入活测（通道 B），本叶为纯静态段库 + 机械断言。
3. **f25 规划体系接口未接**（topology §八 WP9 允许降级：以 `rules-7 §十一` 文本为语义来源，本叶即按降级路径执行）。
4. **三档行为映射矩阵**（权限/EC-7/续跑/审查庭/自压缩/行为纪律逐列）待 WP8 收口合并，本叶只交行为纪律一列。

## 八、禁区声明

未触碰：`public/**`、`modules/模块3/**`、`modules/模块7/**`、`u0_http_bridge.py`、`u0_kernel_adapter.py` 及模块0 其余既有文件、cherry、opencode、`.trae/**`、`.eureka/**`。未启 dev 实例，未连共享核/桥。
