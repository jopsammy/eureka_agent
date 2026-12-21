# f26 · WP1 契约证据：U7 档位配置器实装（T1–T9 + 红先证）

- **批次**：S5 W1 · f26 WP1 执行叶
- **时间**：2026-11-01（CST）
- **性质**：实装 + 契约自测；**未写 `public/`、未碰 cherry/opencode/`.trae/`、未启 dev、未动共享核 4096 / 桥 8770**
- **契约依据**：`public/interface_stub/U7_mode_configurator.pyi` 1.1.0、`governance_mode_preset.schema.json` 1.1.0、`governance_mode_preset.presets.json`
- **闭合状态**：`已闭合`（WP1 单点范围；不等同 WP2/WP3/WP9 运行时对位已验证）

## 一、产出文件

| 路径 | 行数 | 说明 |
|---|---|---|
| `modules/模块7_档位配置器/u7_mode_configurator.py` | 190 | `load_preset` / `self_compaction_gate` / `compile_to_u3_strategy` / `DISPLAY_TO_PRESET` / `PRESET_TO_DISPLAY` |
| `modules/模块7_档位配置器/test_u7.py` | 297 | T1–T9（23 test + 12 subtest） |
| `modules/模块7_档位配置器/__init__.py` | 29 | 公开面导出（`__all__` 11 项） |
| `test_reports/f26/wp1_contract/red_first_probe.py` | 233 | 红先证两跑探针 |
| `test_reports/f26/wp1_contract/red_first.txt` | — | 两跑真实输出（探针自写，UTF-8） |
| `test_reports/f26/wp1_contract/pytest.txt` | — | 全量 pytest `-v` 输出（含命令与退出码） |

## 二、逐条判据与结果

| 判据 | 内容 | 结果 |
|---|---|---|
| T1 | 三档 `load_preset` 7 字段 == `presets.json`；dataclass 字段序同 `.pyi` | 通过（含 3 subtest） |
| T2 | 编译产物：常规档 `ask/ec7=T/auto=F/review=T`；指挥档 `allow/T/T/T`；狂奔档 `allow/F/T/T`；`decision_rules` 反映 preset | 通过 |
| T3 | `self_compaction_gate` 三档 = `False/True/True`，且与 `RulesetPreset.self_compaction_exposed` 同源 | 通过 |
| T4 | 缺失 `self_compaction_exposed` 键 → 归一 `False`（tmp JSON + `EUREKA_MODE_PRESETS_PATH`） | 通过 |
| T5 | 未知档位 → `PresetNotFoundError`（`load_preset` 与 `self_compaction_gate`）；真值源缺失 / JSON 非法同样抛该异常 | 通过（4 test） |
| T6 | 非法 `permission_default` / 非布尔字段 / 字段缺失 → `PresetCompileError` | 通过（3 test） |
| T7 | `DISPLAY_TO_PRESET` 三映射正确；`PRESET_TO_DISPLAY` 反查自洽且等长 | 通过 |
| T8 | 三函数参数名 + 返回注解与 `.pyi` 一致；`self_compaction_gate` 返回注解为 `bool`；`U3Strategy` 字段序对齐 | 通过（4 test） |
| T9 | 三档键集 == `presets.json` 键集；模块源码中无 `"permission_default": ...` 类档位取值字面量；映射仅在模块7 出现 | 通过（3 test） |

**实现口径要点（可复核）**：

- 真值源路径由 `pathlib.Path(__file__).resolve().parent.parent.parent / "public" / "config_template" / ...` 推导（无绝对路径、无 `..\\` 拼接）；`EUREKA_MODE_PRESETS_PATH` 仅作测试覆盖。
- 失败语义不静默兜底：真值源缺失/JSON 非法/档位不存在/必填字段缺失 → `PresetNotFoundError`；preset 字段非法 → `PresetCompileError`。
- `self_compaction_gate` 实现 = `load_preset(mode_name).self_compaction_exposed`（单点判定，未写第二套三档布尔表）。

## 三、红先证两跑制证据

- 证据文件：`test_reports/f26/wp1_contract/red_first.txt`（探针 `red_first_probe.py` 自写，UTF-8）
- 命令：`python test_reports/f26/wp1_contract/red_first_probe.py`（退出码 0）
- 被反事实证明的判据（RED 均实抛 `AssertionError`，GREEN 均通过）：

| 判据 | RED 反事实断言 | RED 结果 | GREEN 结果 |
|---|---|---|---|
| T1 | 常规档 `permission_default == "allow"` | AssertionError（实际 `'ask'`) | 通过 |
| T2 | 狂奔档编译 `default_reply == "ask"` | AssertionError（实际 `'allow'`） | 通过 |
| T3 | `self_compaction_gate("指挥档") is False` | AssertionError（实际 `True`） | 通过 |
| T4 | 缺失键归一后 `is True` | AssertionError（实际 `False`） | 通过 |
| T5 | 对恒不抛异常的 `lambda: None` 期待 `PresetNotFoundError` | AssertionError（未抛出） | 通过 |
| T6 | 合法 preset（`permission_default="allow"`）期待 `PresetCompileError` | AssertionError（未抛出） | 通过 |
| T7 | `DISPLAY_TO_PRESET["贤者"] == "狂奔档"` | AssertionError（实际 `'常规档'`） | 通过 |
| T8 | `load_preset` 参数名 == `["mode_name"]` | AssertionError（实际 `['preset_name']`） | 通过 |
| T9 | 对含 `{"permission_default": "ask"}` 的合成样本断言扫描无命中 | AssertionError（命中 `span=(1,22)`） | 通过 |

> T9 的 RED 兼作**器械自检**：证明静态扫描判据确能识别违规字面量（非恒真），再对真实模块源码断言无命中。

## 四、器械自检

| 项 | 值 |
|---|---|
| 测试收集数 | 23 test（+12 subtest），> 0 |
| pytest 退出码 | 0 |
| pytest 结果行 | `23 passed, 12 subtests passed in 0.23s` |
| 观测动作发生性 | 已读真值源 `public/config_template/governance_mode_preset.presets.json`（T1 断言取自该文件）；tmp 环境变量路径实写实读（T4/T5） |
| 红先证 | 9/9 判据 RED 实抛 AssertionError，GREEN 通过 |

## 五、未闭合 / 不可判定项（三值）

| 项 | 状态 | 说明 |
|---|---|---|
| WP1 契约层（本文件范围） | 已闭合 | T1–T9 全绿 + 红先证两跑成立 |
| `auto_continue` / `review_court_active` 的**运行时对位**（U3/核侧是否真正消费） | 未闭合 | 属 WP2/WP3 刺探与活测范围；本模块只保证契约值正确，不宣称运行时生效 |
| 通道 B（MDLT 机械活测） | 未闭合 | 本 WP 为纯库层契约实现，无运行路径可注入；由 WP5/WP8 活测承载 |
| 「第二轴（行动/工作台）」 | 不可判定 | 明确不在 f26 范围（WP0 §四已登记，不实装） |

## 六、禁区触碰

**否。** 仅写 `modules/模块7_档位配置器/**` 与 `test_reports/f26/wp1_contract/**`；`public/**` 只读未改；未触 `modules/模块3/**`、`modules/模块0/**`、cherry、opencode、`.trae/**`。
