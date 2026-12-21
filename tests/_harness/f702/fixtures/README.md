# F702 fixtures（36/36 已铺 · authoring only · 不宣称可跑 / 不闭合）

> **已铺满声明（2026-11-25 · v1）**：36 点 `prompt_sets/<point>.prompts.jsonl` 与 `assertion_templates/<point>.assertions.json` 均已按 `_BASELINE.md §十一.1` schema 铺满；**仍不生成本波样本数据**、不含密钥、不触网、不写产品路径。
> 全部 fixture 仅 authoring；点级三值 = `未闭合`，**不宣称可跑**；正式执行属 run 期，经唯一入口适配器。

## 一、结构

```
fixtures/
  prompt_sets/          # <point>.prompts.jsonl 逐点已铺（36）；含 _template.prompts.jsonl 通用骨架
  assertion_templates/  # <point>.assertions.json 逐点已铺（36）；含 _template.assertions.json 通用骨架
  sample_builders/      # F1 21 样本 / F4 n=31 BC1–BC6 构造器说明（已补；本波不生成样本数据）
```

## 二、逐点登记（36 点，prompt_set / assertions / sample_builder 状态）

| # | point | wave | prompt_set | assertions | sample_builder | 待补 |
|---|---|---|---|---|---|---|
| 1 | E1 | W1 | 已铺（E1.prompts.jsonl） | 已铺（E1.assertions.json） | N/A | 否 |
| 2 | C4a | W1 | 已铺（C4a.prompts.jsonl） | 已铺（C4a.assertions.json） | N/A | 否 |
| 3 | F3 | W1 | 已铺（F3.prompts.jsonl） | 已铺（F3.assertions.json） | N/A | 否 |
| 4 | A1 | W2 | 已铺（A1.prompts.jsonl） | 已铺（A1.assertions.json） | N/A | 否 |
| 5 | A2 | W2 | 已铺（A2.prompts.jsonl） | 已铺（A2.assertions.json） | N/A | 否 |
| 6 | C4b | W2 | 已铺（C4b.prompts.jsonl） | 已铺（C4b.assertions.json） | N/A | 否 |
| 7 | A3 | W2 | 已铺（A3.prompts.jsonl） | 已铺（A3.assertions.json） | N/A | 否 |
| 8 | A5 | W2 | 已铺（A5.prompts.jsonl） | 已铺（A5.assertions.json） | N/A | 否 |
| 9 | A6 | W2 | 已铺（A6.prompts.jsonl） | 已铺（A6.assertions.json） | N/A | 否 |
| 10 | B1 | W3 | 已铺（B1.prompts.jsonl） | 已铺（B1.assertions.json） | N/A | 否 |
| 11 | C3 | W3 | 已铺（C3.prompts.jsonl） | 已铺（C3.assertions.json） | N/A | 否 |
| 12 | D5 | W3 | 已铺（D5.prompts.jsonl） | 已铺（D5.assertions.json） | N/A | 否 |
| 13 | B2 | W3 | 已铺（B2.prompts.jsonl） | 已铺（B2.assertions.json） | N/A | 否 |
| 14 | D1 | W3 | 已铺（D1.prompts.jsonl） | 已铺（D1.assertions.json） | N/A | 否 |
| 15 | B4 | W3 | 已铺（B4.prompts.jsonl） | 已铺（B4.assertions.json） | N/A | 否 |
| 16 | B9 | W3 | 已铺（B9.prompts.jsonl） | 已铺（B9.assertions.json） | N/A | 否 |
| 17 | D2 | W3 | 已铺（D2.prompts.jsonl） | 已铺（D2.assertions.json） | N/A | 否 |
| 18 | B5 | W3 | 已铺（B5.prompts.jsonl） | 已铺（B5.assertions.json） | N/A | 否 |
| 19 | C2 | W3 | 已铺（C2.prompts.jsonl） | 已铺（C2.assertions.json） | N/A | 否 |
| 20 | D3 | W3 | 已铺（D3.prompts.jsonl） | 已铺（D3.assertions.json） | N/A | 否 |
| 21 | E2 | W3 | 已铺（E2.prompts.jsonl） | 已铺（E2.assertions.json） | N/A | 否 |
| 22 | B6 | W3 | 已铺（B6.prompts.jsonl） | 已铺（B6.assertions.json） | N/A | 否 |
| 23 | A4 | W3 | 已铺（A4.prompts.jsonl） | 已铺（A4.assertions.json） | N/A | 否 |
| 24 | C1 | W3 | 已铺（C1.prompts.jsonl） | 已铺（C1.assertions.json） | N/A | 否 |
| 25 | D4 | W3 | 已铺（D4.prompts.jsonl） | 已铺（D4.assertions.json） | N/A | 否 |
| 26 | B8 | W3 | 已铺（B8.prompts.jsonl） | 已铺（B8.assertions.json） | N/A | 否 |
| 27 | B7 | W3 | 已铺（B7.prompts.jsonl） | 已铺（B7.assertions.json） | N/A | 否 |
| 28 | D6 | W3 | 已铺（D6.prompts.jsonl） | 已铺（D6.assertions.json） | N/A | 否 |
| 29 | D8 | W3 | 已铺（D8.prompts.jsonl） | 已铺（D8.assertions.json） | N/A | 否 |
| 30 | C5 | W3 | 已铺（C5.prompts.jsonl） | 已铺（C5.assertions.json） | N/A | 否 |
| 31 | D7 | W4 | 已铺（D7.prompts.jsonl） | 已铺（D7.assertions.json） | N/A | 否 |
| 32 | F5 | W4 | 已铺（F5.prompts.jsonl） | 已铺（F5.assertions.json） | N/A | 否 |
| 33 | F1 | W5 | 已铺（F1.prompts.jsonl） | 已铺（F1.assertions.json） | 已补（sample_builders/README.md） | 否 |
| 34 | F2 | W5 | 已铺（F2.prompts.jsonl） | 已铺（F2.assertions.json） | N/A | 否 |
| 35 | F4 | W5 | 已铺（F4.prompts.jsonl） | 已铺（F4.assertions.json） | 已补（sample_builders/README.md） | 否 |
| 36 | B3 | W3 | 已铺（B3.prompts.jsonl） | 已铺（B3.assertions.json） | N/A | 否 |

## 三、模板格式约定（来自基线 §六 / §十一.1 v1 冻结 schema）

- `prompt_sets/<point>.prompts.jsonl`：**每行一个纯 JSON**（禁注释行），字段 `{id, mode, prompt, needle, expect_ring}`；`mode ∈ {inject, static}`（live 点 `inject`、static 点 `E1/C4a/D4/F5` 用 `static`）；**行为链必须提示词注入**。
- `assertion_templates/<point>.assertions.json`：`{"point","probe_class","assertions":[{"ring","expr","expect"}]}`；`expr` 为可机判表达式（`ctx` = 运行期观测事实字典），`assertions` 非空且每点含 RED 反事实断言（`expect` 可为正/负）；run 期钉消费方 schema。
- `sample_builders/`：F1 21 样本 / F4 n=31 BC1–BC6 构造器说明；**只说明，不生成本波样本数据**。
