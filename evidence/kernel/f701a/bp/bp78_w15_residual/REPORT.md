---
timestamp: "2026-11-16 22:40:00"
issue_id: "模块0-20261116-W15"
status: "已完成（只读评估；未自闭合）"
related_files:
  - "d:/eureka_agent/modules/模块0_核适配层/u0_kernel_adapter.py"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_http_bridge.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/readmodel/query.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/readmodel/projector.py"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"
affected_modules: ["模块0", "模块i", "cherry-renderer/main"]
---

# BP78-RESIDUAL W15 · 7b/7d 静态残余只读评估（叶报告）

> 叶：BP78-RESIDUAL（只读评估）。日期：2026-11-16。
> G0 已召回（Zero/lelouch；按叶角色执行）；`popper-sword` + `popper-sword-coding` 已载入。
> **写面**：仅 `test_reports/f701a/bp/bp78_w15_residual/**`。**未改 bridge 产品码**、未写 public/current-note、未跑 live；命令均 ≤30s。
> **边界句**：本报告是**静态/只读**评估，不证真实运行期行为；不把 `PARTIAL_UNDECIDABLE` 写成产品红/绿；不宣称 BP 子支线/F701-a 闭合。

## 〇、方法（popper-sword 静态观测）

| 项 | 内容 |
|---|---|
| 对端 | 7b/7d 的**兼容契约**（spec/checklist）与**消费者实际读取**之间的差；不是单一可重放函数 |
| 观测面 | spec/checklist 条文；adapter 映射函数；bridge 兼容投影；module i readmodel 查询/投影；Cherry 消费代码与测试 |
| 参照通道 | ① spec §3.3.1 / FC-BP-7 7b/7d；② adapter 现行输出；③ Cherry `mapTextEnd` / `fetchKernelSessionMessages`；④ readmodel `query.py` 返回的形状 |
| 注入 | **无**（只读静态；不做 live/故障注入；不需要红跑，因为没有产品改动） |
| 证据 | `probe_w15.py` → `probe_w15.json`（机器可读）；`residual_matrix.json` |

## 一、7b：ended 全文 / delta 口径

### 1.1 静态事实（file:line）

| # | 事实 | 证据 |
|---|---|---|
| 1 | spec 要求 `part.text` 最终全文经 **delta 一次**承载，`ended` 只收口、**不带 text** | `.eureka/specs/F701-a/subs/F701-a-BP/spec.md:170-175` |
| 2 | FC-BP-7 7b 硬判据：「最终全文只发一次 delta；ended 不再带全文」 | `.eureka/specs/F701-a/subs/F701-a-BP/checklist.md:93` |
| 3 | adapter 现行 `_map_text_part` 在 `time.end` 帧生成 `session.next.text.ended`，**payload 含 `"text": text or ""`** | `u0_kernel_adapter.py:2143-2166`（ended 行 `:2155-2156`） |
| 4 | adapter `_map_part_delta` 的 `session.next.text.delta` 只从 `data.get("delta")` 取增量 | `u0_kernel_adapter.py:2317-2343`（delta 行 `:2330`） |
| 5 | Cherry `mapTextEnd` **不读取** event 的 `text` 字段；只透传 `textID`/`messageID` | `EurekaAgentService.ts:564-572`；探针 `cherry_mapTextEnd_reads_text_field=false` |
| 6 | Cherry 渲染层 `onTextComplete` 的最终文本来自 **accumulator 的 `finalText`**，不是 ended payload | `textCallbacks.ts:173-195`（`:177` `slicePartText(finalText)`） |
| 7 | W14 测试钉的是**现行 adapter 口径**（ended 全文；delta 只增量一次） | `test_u0_bridge_compat_reconcile.py:578` |

### 1.2 判断

- **能否静态闭合：不能（按硬契约）**。spec/checklist 明确「ended 不带全文」，而 adapter 稳定输出 `ended.text`；这不是测试假象，是 adapter 映射的确定性行为（`u0_kernel_adapter.py:2155-2156`）。
- **能静态证明的部分**：
  - `delta` 只承载增量，不重复全文（`_map_part_delta` 只取 `data.delta`）；
  - Cherry 当前 mapper **忽略** `ended.text`（`mapTextEnd` 不读 `text` 字段），渲染层最终文本来自 accumulator；
  - 因此对**当前 Cherry 消费者**，未观察到「全文重复」的消费路径；这只能证明**消费兼容性 PASS**，不能证明**契约一致性 PASS**。
- **结论**：**`PARTIAL_UNDECIDABLE`**（不是产品红；是硬契约口径未满足，且修复面不在本叶）。

### 1.3 最小 patch 建议（仅建议，不落盘）

| 选项 | 做法 | 写面 / 风险 | 评价 |
|---|---|---|---|
| **A（推荐）契约修正** | 修订 spec §3.3.1 / checklist FC-BP-7 7b：允许 `ended.text` 作为**additive 最终全文**（要求 delta 不重复全文 + 消费者契约测试钉 `mapTextEnd` 不读 text） | 契约/PL；不碰 bridge/adapter | 与现行稳定行为一致，风险最低；需 PL/人类裁决 |
| B adapter 修 | `_map_text_part:2143-2166` 改为「full-text delta 一次 + ended 不带 text」；需对已流式 delta 去重 | adapter（TX owner） | 非最小；无 delta 的非流式路径可能丢全文；需 per-part 状态 |
| C bridge 剥离 | 在兼容 SSE 路径剥离 `ended.text` | bridge | **不建议**：ended 可能是非流式路径唯一全文载体，剥离会丢文本 |

> 本叶**不实施** A/B/C；7b 维持 `PARTIAL_UNDECIDABLE`，交 PL/contract owner + TX/INT。

## 二、7d：native `model` 是否有源

### 2.1 静态事实（file:line）

| # | 事实 | 证据 |
|---|---|---|
| 1 | native `/session/{id}/message` 返回 `messages[].data`（readmodel `data` 列）；`list_messages` 明确返回 `data` | `modules/模块i_EurekaProkaryon/readmodel/query.py:193-229`（SELECT `:212`；`"data"` `:223`） |
| 2 | readmodel 的 `rm_message.data` 摘要**包含 `"model": data.get("model")`** | `modules/模块i_EurekaProkaryon/readmodel/projector.py:1111-1129`（`:1119`） |
| 3 | readmodel 测试直接断言 `assistant_msg["data"]["model"] == "deepseek-flash"` | `modules/模块i_EurekaProkaryon/readmodel/test_readmodel.py:796` |
| 4 | adapter 原生归一只映射 `message_id/role/created_at_ms/parts`，**完全未引用 `model`** | `u0_kernel_adapter.py:1573-1671`（探针 `mentions_model=false`） |
| 5 | bridge 原生兼容投影 `_bp2_compat_messages_with_seq` **持有 raw**，已 additive 补 `seq/role`，但**未补 `model`** | `u0_http_bridge.py:3300-3341`（raw `:3322`；additive `:3333-3338`） |
| 6 | Cherry 消费 `record.model.id`（期望 `model` 为对象） | `EurekaAgentService.ts:2542-2549`；测试形状 `model: { id: 'glm-4.7' }`（`EurekaAgentService.f20b3nest.test.ts:154`） |
| 7 | W14 的 native 测试 fake 不含 `model`，故当时判「无源」 | `test_u0_bridge_compat_reconcile.py:692` |

### 2.2 判断（修正 W14 的边界）

- **native `model` 不是真的无源**。真实原生响应在 `messages[].data.model` 带 model（`query.py:223` + `projector.py:1119` + `test_readmodel.py:796`）；W14 的「无源」结论只在 **fake + adapter 投影层**成立，不等于真实 readmodel 无源。这是本轮的关键修正。
- **能否静态闭合：可以（bridge-local 补源），但当前产品未补**。补源不需要 adapter/module i：`_bp2_compat_messages_with_seq` 已拿到 `raw`，在 `item` 投影后从 `raw["data"]["model"]` 取值即可；不越过 bridge 写面（属于 BP-2 compat additive），但**需要新的显式写授权 + 红先证契约测试**，不在本只读叶落盘。
- **是否伪造/猜字段**：只要遵守「有源才加、无源省略」即不伪造；不要把字符串硬编 provider。建议只做以下确定性归一：
  - `raw.data.model` 为非空 `str` → `item["model"] = {"id": model}`（Cherry 读 `.id`，见 `:2542`）；
  - `raw.data.model` 为 `dict` → 原样 `item["model"] = model`；
  - 缺失/空 → 不写 `model`（保持 `UNDECIDABLE`，不补默认值）。
- **结论**：**`PARTIAL_UNDECIDABLE`（当前冻结 bridge）**；**静态可闭合（bridge-local patch 后）**。不是 `BLOCKED`（源在、写面可达）；也不是当前 `PASS_STATIC`（产品尚未补）。

### 2.3 最小 patch 建议（仅建议，不落盘）

目标：`modules/模块0_核适配层/u0_http_bridge.py:3300-3341`，在 `item = _kernel_cfg._project_message(normalized)` 之后（`:3332` 后）追加：

```python
raw_data = raw.get("data")
if isinstance(raw_data, dict):
    model = raw_data.get("model")
    if isinstance(model, str) and model:
        item["model"] = {"id": model}
    elif isinstance(model, dict):
        item["model"] = model
```

配套契约测试（红先证）：
- fake native `messages[].data.model = "deepseek-flash"` → compat 数组 item `model == {"id": "deepseek-flash"}`；
- fake 无 `data.model` → item 不含 `model`（不补造）；
- 既有 `seq/role` additive 与排序不变。

> 这属于 bridge `BP-2` compat additive，不是 adapter/module i；若 PL 允许，可在下一 W 批以红先证落盘。本叶**不改**。

## 三、三值结论

| 项 | 结论 | 依据 | 是否产品红/绿 |
|---|---|---|---|
| **7b** | **`PARTIAL_UNDECIDABLE`** | 硬契约要求 ended 不带全文（spec `:170-175` / checklist `:93`），adapter 稳定带全文（`u0_kernel_adapter.py:2155-2156`）；Cherry 忽略该字段（`EurekaAgentService.ts:564-572`）→ 消费兼容可证，契约一致性不可静态闭合 | **否**（不得写成产品红/绿） |
| **7d** | **`PARTIAL_UNDECIDABLE`（当前）；静态可闭（bridge-local patch）** | 源存在：`query.py:223` / `projector.py:1119` / `test_readmodel.py:796`；adapter 丢弃、bridge 未补（`u0_http_bridge.py:3300-3341`）；Cherry 读 `model.id`（`:2542`） | **否**（当前未补；补后需红先证再判 PASS） |

## 四、残余 / 未闭合

| # | 残余 | 去向 |
|---|---|---|
| 1 | 7b 契约口径与 adapter 实现冲突；本叶只读，不裁决 | PL / contract owner + TX adapter owner |
| 2 | 7b 真实 Cherry 运行期是否出现「仅 ended、无 delta」的非流式丢文本 | INT / 通道 B（本叶无 live） |
| 3 | 7d bridge-local 补源未落盘（需新写授权 + 红先证） | 下一 W 批 / bridge owner |
| 4 | 7d 真实 provider 的 `data.model` 形态（string vs dict）未 live 采样；readmodel 测试已证 string | INT / 通道 B；补源逻辑同时覆盖 str/dict |
| 5 | 无 live、无通道 B；未改产品码 | 本叶边界 |

## 五、证据清单

| 文件 | 内容 |
|---|---|
| `probe_w15.py` | 只读探针：定位 7b/7d 相关符号与消费点 |
| `probe_w15.json` | 机器可读结果（adapter ended 带 text、Cherry 不读 text、readmodel 有 model、bridge 未补 model 等） |
| `residual_matrix.json` | 7b/7d 三值、file:line、最小 patch 建议 |
| 本文件 | 叶评估报告（方法 / 事实 / 判断 / 残余） |

## 六、三段交接

- **(1) 工程过程**：读 spec/checklist 7b/7d → 读 adapter 文本/原生归一 → 读 bridge 兼容投影 → 读 module i readmodel 查询/投影/测试 → 读 Cherry `mapTextEnd`/`fetchKernelSessionMessages` → 运行只读探针落 JSON → 评估三值。
- **(2) 交接状态**：本叶评估 **已完成（未自闭合）**；7b = `PARTIAL_UNDECIDABLE`；7d = `PARTIAL_UNDECIDABLE`（当前）/ 静态可闭（bridge-local patch 后）；BP-8 子支线 / F701-a 仍**未闭合**。
- **(3) 最终结果**：未改 bridge/public/current-note；未跑 live；证据见本目录；无越界写面。
