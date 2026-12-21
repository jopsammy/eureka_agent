# R15 W1-E5R · 器械诊断记录（工具面，非产品红）

> 目的：给「campaign 后段 bind_active_root 恒定失败」与「E5R 采集/绑定口径」留下可复算证据。
> 结论只作**器械归因**，不写成产品红/绿。

## 1. NEW_CHAT 绑定：RED（反事实断言 → 失败）与 GREEN（正向 → 成功）

同一 UI、同一 CDP 端口（9396），仅改 `NEW_CHAT_JS` 的按钮正则。

| 跑 | 正则 | 结果 |
|---|---|---|
| RED | `新建会话\|新会话\|New Chat\|New Session` | `{"ok": false}`，点击未命中；`nodes_before=1, nodes_after=1, new_ids=[]`；按钮表含 `添加会话` |
| GREEN | `添加会话\|新建会话\|新会话\|New Chat\|New Session` | `{"ok": true, "text": "添加会话", "disabled": false, "rect": [16,136.7,190,36]}`；`new_ids=["session_1794981150191_dc5g6w3dc"]` |

RED 原文（按钮清单，节选）：`["规划入口","现状对齐",...,"添加会话","加载更多（已显示 20 / 共 2664","选择模型",...]`。

**判读**：E5R 复制件 `probe_r15_e5r.py:1026` **已含** `添加会话`，故 RED 不是 E5R 探针本身；
RED 用来证明「正则缺 `添加会话` 必然点不中」这一器械判据有区分力（非恒真）。
campaign 后段 `bind_active_root` 恒定失败**不能**归因到该正则。

## 2. 后段 `bind_active_root` 失败（i 循环到 24、无新 root）

- 失败样本：c16–c20（`case_deadline_before_sample` / `sample_wall`），progress 逐步记录
  `{"phase":"bind_active_root","i":0..24}` 反复循环 → 20s 内看不到新 depth-0 root。
- 同刻渲染层健康：reload 后 `root_children=2 / textareas=2 / madoka=eureka / body_len=407`（本文件 §1 GREEN 同刻）。
- 同一刻 CDP 手工点击 `添加会话` 可创建新会话（§1 GREEN）→ **不是"按钮不可用"**；
  判定为**测试装置与页面会话规模/时序的交互缺陷（D-T2/D-T3）**，未进一步深挖（campaign 已按资源/内核条件停手）。
- 影响：c16–c20 无有效样本；不计入 n。

## 3. reload（自实例渲染层，非共享面）记录

`{"root_children": 2, "hash": "#/agents", "textareas": 2, "madoka": "eureka", "body_len": 407}`

reload 后仍出现 §2 的 bind 失败 ⇒ **不是渲染层一次性卡死**；与共享核 `busy=14`（见 incidents）
同期，按"共享核/长时间 busy 会话 + 页面 2664 会话规模的绑定时序"登记为未闭合器械问题。
