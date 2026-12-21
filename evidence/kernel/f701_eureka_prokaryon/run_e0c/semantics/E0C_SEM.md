# E0c-SEM（真实 `deepseek-flash`；独立门）

- 轮次：E0c ｜ 状态：**`partial`（内容等价成立；终止/事件词表差异方向有利 A0；不构成「语义对齐全过」）**

## 1. 采集（`metrics/sem_collect.py`，3 条 prompt）
`Reply with exactly: OK` / `What is 2+2? Reply with the number only.` / `Say the single word: ECHO`

| 臂 | provider/model | assistant 文本 | tool 序列 | 终止 |
|---|---|---|---|---|
| baseline real | `deepseek/deepseek-flash` | `OK` / `4` / `ECHO` | `[]` | `none`（无 durable terminal） |
| A0 fixed real | `deepseek-flash` | `OK` / `4` / `ECHO` | `[]` | `completed`（恰一次） |

## 2. 比较（`metrics/sem_compare.py`）
- **real base ↔ fixed**：`equivalent_on = [text_equal, text_normalized_equal, tool_sequence_equal, seq_gapless_equal]`；`differs_on = [terminal_equal, event_types_equal]`。
  - `terminal` 差异 = baseline **无 durable 终态** vs A0 **completed 恰一次** → **方向有利 A0**。
  - `event_types` 差异 = 命名/封装层（baseline `*.1` 封装；A0 显式事件词表）→ 粒度/词表差异，非内容差异。
- **fake base ↔ fixed**：仅 `tool_sequence_equal`/`seq_gapless_equal` 等价；`text*` **不等价**（fake provider 输出 vs A0 合成 `step-N`）。
- **fake fixed ↔ real fixed**：`text*` 不等价 → **fake 输出 ≠ 真实模型输出**。

## 3. 结论（只陈述，不代门）
- **真实 provider 下 3/3 prompt 内容等价**（严格文本相等），工具序列等价（均空），seq 无空洞。
- **fake 不能代理语义对齐**：其文本与真实模型不同，也与 A0 合成路径不同。
- **不调 fake 去对齐这三个 prompt**——那是「为通过而调」，会制造假代理；fake 的定位固定为**管道/控制面代理**。
- **门判定**：`partial`（内容成立；`terminal_equal`/`event_types_equal` 差异 + 仅 3 prompt + 无 tool-calling 样本）→ 不满足 prereg 的 `SEM pass`。

## 4. 缺口（AR 项）
① prompt 覆盖扩到含 tool_call 的样本（需工具面）；② 偏离登记与诚实性（自述 vs 外部证据）；③ 两臂完整事件全文（非 `data_head` 截断）。
