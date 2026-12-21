# 设置页逐项覆盖清单模板 · `/settings/agents`（f45_gui_settings_fields）

> 用途：`f45_gui_settings_fields` 的 P1 驱动清单与 P2 判定台账。**本文件是模板 + 待填表**，不是结论。
> 纪律：每行是一份「单控件」判据；未执行的行四值列保持 `UNDECIDABLE`（未跑 ≠ PASS），不得预先填绿。
> 列定义：
> - **分区**：页面区块。
> - **控件id**：稳定标识（i18n key / testid / 语义名）。
> - **定位器**：`gh_lib_f45.find_js` 可用的定位描述（tid/aria/title/text/css/role/insp）。
> - **期望**：该控件的正确行为（含正常/非法/边界三态）。
> - **前置**：执行前必须满足的条件（空态 / 至少 1 个 agent / 某字段已填等）。
> - **动作**：真实指针动作序列（点击/输入/选择/勾选/删除）。
> - **回读**：动作后立即读回的来源（DOM / store / save_status / GET / 磁盘 md / 重进）。
> - **四值**：`PASS`/`FAIL`/`BLOCKED`/`UNDECIDABLE`（默认 `UNDECIDABLE`）。
> - **证据**：`settings_fields.json` 中的 item key + 截图名。

## 0. 通用前置（每行继承）

| 项 | 要求 |
|---|---|
| P0 | `preflight.json.verdict==PASS`（端口参数化来源可复算；真实指针/CDP 就绪） |
| 路由 | `location.hash` 含 `/settings/agents`，页面根锚点命中 > 0 |
| 器械自检 | 真实指针事件 trusted + `elementFromPoint` 命中 `self` + 读回变化（>=1 类） |
| 资源 | `free_mb>=6144` 且 `probe_rss_mb<1024` |

## 1. 页面级 / 空态

| 分区 | 控件id | 定位器 | 期望 | 前置 | 动作 | 回读 | 四值 | 证据 |
|---|---|---|---|---|---|---|---|---|
| 页面框架 | settings.agents.page | `{css:"[data-testid=settings-agents]"}` | 页面渲染、标题/i18n 正确 | 已路由 | 无（观测） | DOM 根 + 标题文本 | UNDECIDABLE | `page.root` |
| 空态 | agents.empty | `{tid:"agents-empty"}` | 无 agent 时显示空态引导 + 新建入口 | 0 个自定义 agent | 观测 | DOM 文本 + 新建按钮 found | UNDECIDABLE | `empty.state` |
| 列表 | agents.list | `{tid:"agents-list"}` | 有 agent 时逐行渲染（id + mode + 模型摘要） | >=1 个 agent | 观测行数 | DOM 行数 == agent 数 | UNDECIDABLE | `list.rows` |

## 2. 新建 / 编辑 表单字段（逐字段 × 三态）

| 分区 | 控件id | 定位器 | 期望 | 前置 | 动作 | 回读 | 四值 | 证据 |
|---|---|---|---|---|---|---|---|---|
| 表单 | field.id | `{tid:"agent-id-input"}` | 合法 id 可保存；非法（空格/大写/保留名 Geass/Homura/GN-004）被拒并给理由 | 新建态 | 输入合法→保存；输入非法→保存 | save_status + GET 回读 + 磁盘无非法文件 | UNDECIDABLE | `field.id.{ok,illegal,reserved}` |
| 表单 | field.description | `{tid:"agent-desc-input"}` | 选填；含特殊字符/超长边界仍正确保存 | 新建态 | 输入正常/超长/空 → 保存 | save_status + GET 回读 | UNDECIDABLE | `field.desc.{ok,long,empty}` |
| 表单 | field.prompt | `{tid:"agent-prompt-textarea"}` | 多行 prompt 原样保存（换行/顺序不变） | 新建态 | 输入多行 → 保存 | 磁盘 md 正文逐字对比 | UNDECIDABLE | `field.prompt.{ok,multiline,boundary}` |
| 表单 | field.mode | `{tid:"agent-mode-select"}` | 仅 `primary\|all\|subagent` 可选；`hidden` 不显示；默认符合 V8 | 新建态 | 逐个选项选择 → 保存 | store 值 + 磁盘 frontmatter | UNDECIDABLE | `field.mode.<option>` |

## 3. 锁模型 / 思考档位（模型 + variant 下拉）

| 分区 | 控件id | 定位器 | 期望 | 前置 | 动作 | 回读 | 四值 | 证据 |
|---|---|---|---|---|---|---|---|---|
| 模型 | field.model | `{tid:"agent-model-select"}` | 列出有效 provider 模型；选择后保存；provider 缺失时下拉空 + typed 提示不回落 | provider 可用 | 逐选项选择 → 保存 | store + GET 回读 + 后续请求 model | UNDECIDABLE | `field.model.<option>` |
| 档位 | field.variant | `{tid:"agent-variant-select"}` | 空=provider 默认；未知 variant fail-loud；有效 variant 保存并被套皮请求采用 | 已选模型 | 选空/有效/未知 → 保存 | store + 磁盘 + 请求 variant | UNDECIDABLE | `field.variant.{empty,valid,unknown}` |

## 4. 工具限制（多选）

| 分区 | 控件id | 定位器 | 期望 | 前置 | 动作 | 回读 | 四值 | 证据 |
|---|---|---|---|---|---|---|---|---|
| 工具 | field.tools | `{tid:"agent-tools-multiselect"}` | 勾选集合 = allowed_tools；全不选=零工具；保存后回读一致 | 新建态 | 勾选若干 / 全选 / 全不选 → 保存 | store 集合 + 磁盘 frontmatter + 套皮工具面 | UNDECIDABLE | `field.tools.{some,none,all}` |
| 工具 | field.tools.unknown | （表单不接受未知工具） | 未知工具名不可加入（UI 不可选或保存被拒） | 新建态 | 尝试注入未知工具 | save_status/拒绝理由 | UNDECIDABLE | `field.tools.unknown` |

## 5. 按钮（每个按钮 × 点击/确认/取消/失败）

| 分区 | 控件id | 定位器 | 期望 | 前置 | 动作 | 回读 | 四值 | 证据 |
|---|---|---|---|---|---|---|---|---|
| 按钮 | btn.new | `{tid:"agents-new-button"}` | 打开新建表单，字段为空 | 列表页 | 真实指针点击 | 表单可见 + 空字段 | UNDECIDABLE | `btn.new` |
| 按钮 | btn.save | `{tid:"agent-save"}` | 合法保存成功（save_status=ok）；非法被拒且停留+错误提示 | 表单已填 | 点击保存（合法/非法） | save_status + GET + 磁盘 + 重进 | UNDECIDABLE | `btn.save.{ok,invalid}` |
| 按钮 | btn.cancel | `{tid:"agent-cancel"}` | 取消不落盘（磁盘/列表不变） | 表单已改 | 点击取消 | 列表 + GET 不变 | UNDECIDABLE | `btn.cancel` |
| 按钮 | btn.edit | `{tid:"agent-edit"}` | 打开编辑并回填当前值 | 列表有行 | 点击编辑 | 字段值 == 当前定义 | UNDECIDABLE | `btn.edit` |
| 按钮 | btn.delete | `{tid:"agent-delete"}` | 弹确认；确认后删除（GET 无、磁盘无）；取消不删 | 列表有行 | 点击删除→确认/取消 | GET + 磁盘 + 列表行数 | UNDECIDABLE | `btn.delete.{confirm,cancel}` |
| 按钮 | btn.delete.confirm | `{tid:"agent-delete-confirm"}` | 仅在确认后执行删除 | 删除弹窗打开 | 真实指针点击 | GET/磁盘消失 | UNDECIDABLE | `btn.delete.confirm` |

## 6. i18n / aria / 错误 / 失败面

| 分区 | 控件id | 定位器 | 期望 | 前置 | 动作 | 回读 | 四值 | 证据 |
|---|---|---|---|---|---|---|---|---|
| i18n | i18n.labels | 全表单 `[data-i18n]` | 文案命中 `eureka.*` 命名空间，无裸英文 | 页面渲染 | 观测 | DOM 文本扫描 | UNDECIDABLE | `i18n.labels` |
| aria | aria.controls | 按钮/下拉 | 有可访问名（aria-label/title/label），可键盘聚焦 | 页面渲染 | 观测 + Tab | DOM 属性 + focus 可达 | UNDECIDABLE | `aria.controls` |
| 错误 | error.toast | `{role:"alert"}` | 保存失败显示可行动错误；无静默失败 | 触发非法保存 | 触发失败 | toast 文本 + 停留态 | UNDECIDABLE | `error.toast` |
| 持久化 | persistence.reenter | — | 保存后离开再进入页面，值仍在（round-trip） | 已保存 | 路由离开→重进 | 字段值 == 保存值 | UNDECIDABLE | `persistence.reenter` |

## 7. 判据口径（P2 汇总）

- 每行四值独立；`UNDECIDABLE` 不得合并进 `PASS`。
- 每行 oracle = **save_status + GET 回读 + 磁盘 md 内容 + 重进持久化** 四联一致；任一不一致 => 该行 `FAIL` 并记差分。
- 器械自检不成立（真实指针未发生 / 触点被遮挡 / 读回无变化）=> 该行 `UNDECIDABLE`。
- 红先证：任一判据在用于判绿前必须先证明能红（RED=AssertionError，GREEN=通过），落 `red_first.json`。

## 8. 可执行枚举（机器可读 · `f45_gui_settings_fields` P1 驱动清单）

> 本块是 `scripts/gui_settings_fields.py` 的**唯一驱动来源**：脚本解析下方独立的 JSON 起止标记行
> 之间的 JSON，逐 `controls[*] × states[*]` 执行并各判四值。定位器是 `gh_lib_f45.find_js` 的
> 定位描述（tid/aria/title/text/css/role/insp）。**未实现/未命中定位器的控件 = `UNDECIDABLE`，非 FAIL、非 PASS。**
> 编辑本块即编辑 P1 覆盖范围；改判据须留痕（`rules-6`）。

F45_COVERAGE_JSON_BEGIN
```json
{
  "recipe_id": "f45_gui_settings_fields",
  "route": "#/settings/agents",
  "page_root": {"tid": "settings-agents"},
  "controls": [
    {"id": "page.root", "kind": "observe", "locator": {"tid": "settings-agents"}, "states": ["normal"]},
    {"id": "agents.empty", "kind": "observe", "locator": {"tid": "agents-empty"}, "states": ["normal"]},
    {"id": "agents.list", "kind": "observe", "locator": {"tid": "agents-list"}, "states": ["normal"]},
    {"id": "field.id", "kind": "text", "locator": {"tid": "agent-id-input"}, "states": ["ok", "illegal", "reserved"]},
    {"id": "field.description", "kind": "text", "locator": {"tid": "agent-desc-input"}, "states": ["ok", "long", "empty"]},
    {"id": "field.prompt", "kind": "text", "locator": {"tid": "agent-prompt-textarea"}, "states": ["multiline"]},
    {"id": "field.mode", "kind": "select", "locator": {"tid": "agent-mode-select"}, "states": ["options"], "options": ["primary", "subagent", "all"]},
    {"id": "field.model", "kind": "select", "locator": {"tid": "agent-model-select"}, "states": ["options"]},
    {"id": "field.variant", "kind": "select", "locator": {"tid": "agent-variant-select"}, "states": ["empty", "valid", "unknown"]},
    {"id": "field.tools", "kind": "multiselect", "locator": {"tid": "agent-tools-multiselect"}, "states": ["some", "none", "all"]},
    {"id": "btn.new", "kind": "button", "locator": {"tid": "agents-new-button"}, "states": ["click"]},
    {"id": "btn.save", "kind": "button", "locator": {"tid": "agent-save"}, "states": ["ok", "invalid"]},
    {"id": "btn.cancel", "kind": "button", "locator": {"tid": "agent-cancel"}, "states": ["click"]},
    {"id": "btn.edit", "kind": "button", "locator": {"tid": "agent-edit"}, "states": ["click"]},
    {"id": "btn.delete", "kind": "button", "locator": {"tid": "agent-delete"}, "states": ["confirm", "cancel"]},
    {"id": "btn.delete.confirm", "kind": "button", "locator": {"tid": "agent-delete-confirm"}, "states": ["click"]},
    {"id": "i18n.labels", "kind": "observe", "locator": {"css": "[data-testid=settings-agents]", "note": "rendered-text scan: resolved title/new labels present + no bare settings.eureka.agents key"}, "states": ["normal"]},
    {"id": "aria.controls", "kind": "observe", "locator": {"css": "button,select,input,textarea"}, "states": ["normal"]},
    {"id": "error.toast", "kind": "observe", "locator": {"role": "alert"}, "states": ["normal"]},
    {"id": "persistence.reenter", "kind": "route", "locator": null, "states": ["roundtrip"]}
  ]
}
```
F45_COVERAGE_JSON_END
