# f28 C4/C5 UI 活测（dev-25 / offset 25）— 2026-11-03

- 装置：offset 25（vite 5198 / cdp 9358 / api 23358），attach 共享核 4096 + 桥 8770；f26 同窗（单 lane，串行）。
- 真实回合：`f28_live_round.json` — UI 原生 setter + input + Enter 注入 → 真实 eureka 回合（8.1s）→ DOM 1 user + 1 assistant；needle `S5W1R2-20261103` 在核 HTTP **与** 核 SQLite 均可检索；DB 映射 `ses_e618ad858ffeKLC6Ek8nEEjfol`。

## 三值判定

| 项 | 判定 | 证据 |
|---|---|---|
| C4-a 菜单三锚可见（sage: revert/fork；command: revert/compact/fork） | **已闭合** | `f28_gate_and_fork.json` sage kinds=[revert,fork]；`f28_fork_evidence.json` command kinds=[revert,compact,fork]；截图 `f28_menu_sage.png` / `f28_menu_command.png` |
| C4-b revert 端到端 200 | **未闭合（产品红）** | UI 点击发出 `POST /api/session/<sid>/revert {"messageID":"round_msg_…"}` → **502**（核 400：Expected a string starting with "msg"）；同一会话改用 `msg_…` → **200**（`f26_rollback2.json`）→ 缺陷在渲染层 message id 前缀未归一（`round_` 前缀） |
| C4-c fork 端到端 200 | **未闭合（产品红）** | 同上：`POST /api/session/<sid>/fork {"messageID":"round_msg_…"}` → **502**（`f28_fork_evidence.json`） |
| C4-d compact 门控 | **已闭合** | sage 菜单无 compact；command 菜单有；sage `POST /summarize`=403（`f26_rollback2.json`） |
| C4-e “会话标题”项 | **当前不可判定 / 口径不符** | MessageMenubar 实际只有 revert/compact/fork 三项，无“会话标题”菜单项；会话标题（kernel title “回复 OK 并保留标记 S5W1R2-20261103”）存在但重命名归 f29 |
| C5-a Topics 组件/标题可见 | **未闭合** | agents 页无 Topics 根（`topicsRoot=false`，`titles=[]`）；会话列表项 “Eureka Agent” 可见 |
| C5-b `data-eureka-topic-state` 锚 live 可见 | **未闭合（产品红）** | `topicStates=0`；源码 `Tabs/index.tsx` 渲染 `<Topics>` 未传 `getSessionState`，`resolveTopicSessionState` 恒 null → 徽标分支不可达（`Topics.tsx:72-82,679-684`） |

## 红先证（两跑）

- RED：`red_first_RED.txt`，5 条反事实断言全部 AssertionError（rc=1）→ 判据非恒真。
- GREEN：`green.txt`，11 条 judge 全 PASS（rc=0）；3 条 product 红单列（P1 revert / P2 fork / P3 Topics 锚）。

## 器械自检

- reload 类：`reload_check.json` / `proxy_mode_none.json` / `f28_ui_live2.json` 均 `timeOrigin` 变 + `nav_type=reload`。
- DOM 类：`f28_live_round.json` `dom_message_anchor_hits=2`、`menubar=1`；`f28_fork_evidence.json` 下拉打开 1、锚 3。
- 注入类：`self_check.needle_in_kernel_http=true` + `needle_in_kernel_db=true`。
- 点击可信性：网络录制到真实 `POST /api/session/<sid>/revert|fork`，响应体为桥真实错误（非合成）。

## 复算

```
python test_reports/f28/w1/ui_live_20261103/check_evidence.py red    # 预期 rc=1 + 5 AssertionError
python test_reports/f28/w1/ui_live_20261103/check_evidence.py green  # 预期 rc=0 + PRODUCT_RED 3 项
```

## 待裁决 / 后续

1. revert/fork UI id 归一（`round_` 前缀剥离或改传 kernel id）——涉 cherry 渲染层写面（`useMessageOperations.ts` / `MessageMenubar.tsx`），**本波未改，需写面授权**。
2. Topics 徽标数据链（`getSessionState` 来源 + f29 命名链）——跨 f28/f29 设计取舍。
3. “会话标题”项与用户口径不一致，需确认是否指 f29 命名能力。
