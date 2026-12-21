# G3（CS-02/CS-19）cherry↔核 对账：回合锚点口径（K2C_msg 设计值 ≠ 0 的归因）

> 生成：2026-10-18（B-01 工作包 · `test_reports/f24/channelB/golden/`）
> 性质：**对账口径登记**（描述性，供 B-06/映射表与复跑消费）——避免把「设计内非锚点不落行」误判为红。

## 一、结论

`kernel_message_map`（渲染层 UPC rekey 桥）的**设计覆盖口径 = 回合锚点**：每个回合（以 user 消息起始）
**至多两行**——user 一条 + **首个** assistant 一条；多步回合的**第二个及以后 assistant（终文本）不落行**。

⇒ 消息级差集判读修正：

| 量 | 原口径（本包初版） | 修正口径（本文件） |
|---|---|---|
| `K2C_msg`（核有/映射无） | 期望 = 0 | **期望 = 多步回合数**（终文本消息）；`design` 项登记 |
| `K2C_unexpected`（锚点消息未落行） | 未区分 | **期望 = 0**；非 0 即红（未归因 / 真缺口） |
| 会话级 `K2C/C2K`（全量集） | 0 / 0 | 不变（应 0；C2K=幽灵口径） |

## 二、依据

**写侧直读**（`cherry-studio-v1.9/src/renderer/src/services/messageStreaming/BlockManager.ts`）：

- `scheduleMessageRekey(recordId)`：raw `message.updated(assistant)` 触发，注释「**每实例至多绑定一次**」；执行砌 `_rekeyCompleted = true`，map 写 `{cherryMessageId: oldId, kernelMessageId: recordId, roundMessageId: deriveTurnMessageId(recordId)}`。
- `executeUserEchoRekey(recordId)`（user 域对称）：单次绑定 `_userRekeyCompleted`，map 写 `roundMessageId = recordId`（恒等式）。
- ⇒ 每回合 map 行 ≤ 2（user 锚 + assistant 锚）；「锚」= **首个**触发绑定的 assistant 消息。

**实测复核**（2026-10-18，本会话 7 回合）：`kernel_n=19, map_n=14, round_anchor_n=14, K2C_msg=5, K2C_unexpected=0, C2K_msg=0`。

7 回合 × 2 锚 = 14 行；5 条未落行 = 全部 5 个「多步回合（tool-calls 回合）的终文本 assistant」：

| 回合 | user 锚 | 首 assistant（tool-calls）锚 | 终文本 assistant（design 不落行） |
|---|---|---|---|
| R1 smoke（单步） | ✓ | ✓（唯一 assistant 即锚） | — |
| R2 G1（单步） | ✓ | ✓ | — |
| R3 G2-1 | ✓ | ✓ | ✗ design |
| R4 G2-2 | ✓ | ✓ | ✗ design |
| R5 G3-1 | ✓ | ✓ | ✗ design |
| R6 G3-2 | ✓ | ✓ | ✗ design |
| R7 G3-3（本判） | ✓ | ✓ | ✗ design |

单步回合（smoke/G1）只有一个 assistant ⇒ 该条即锚 ⇒ 全覆盖（无 design 项）——与上表一致。

## 三、可复核性

```powershell
# 案卷（含 round_anchor_n / k2c_design / k2c_unexpected / attribution）
python -c "import json;d=json.load(open('test_reports/f24/channelB/golden/cases/g3.json',encoding='utf-8'));print(json.dumps(d['message_map_diff'],ensure_ascii=False,indent=1))"
# 源码写侧（只读）：BlockManager.ts —— scheduleMessageRekey / executeUserEchoRekey / executePendingRekey（map 写点）
```

## 四、注意（判读边界）

- 本口径由**写侧设计**推导并经**单会话实测**复核；跨会话/跨版本若写侧变更（如「每实例至多一次」放宽），本口径随之失效 ⇒ 复跑时以 `k2c_unexpected`（而非 `k2c_msg`）为准。
- 会话级全量 K2C/C2K 仍按 `AGENTS.md §4.14` D1 终态口径：**K2C 应=0（非 0 逐条归因）；C2K=幽灵/已删**。
