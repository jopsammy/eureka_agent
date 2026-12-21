---
timestamp: "2026-11-19 12:55:00"
issue_id: "模块0-20261119-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/test_reports/f24gb/gb2_20261116/wave4/undo_turn_ui/probe_ui_e2e.py"
  - "d:/eureka_agent/test_reports/f24gb/gb2_20261116/wave4/undo_turn_ui/assemble_ui_evidence.py"
  - "d:/eureka_agent/test_reports/f24gb/gb2_20261116/wave4/undo_turn_ui/report_ui_e2e.json"
  - "d:/eureka_agent/test_reports/f24gb/gb2_20261116/wave4/undo_turn_ui/red_first.json"
  - "d:/eureka_agent/test_reports/f24gb/gb2_20261116/wave4/undo_turn_ui/e2e_dom_receipt.json"
  - "d:/eureka_agent/test_reports/f24gb/gb2_20261116/wave4/undo_turn_ui/cleanup.json"
  - "d:/eureka_agent/test_reports/instances/OFFSET_REGISTRY.md"
affected_modules: ["模块0"]
---

# f38 undo-turn 投影 · UI 端到端收口（dev-59 / offset 59）

## 第一章：问题分析

### 1.1 背景

f38 第一片已把桥侧投影补上（`build_turn_projection` + `covered`），私有桥真实 HTTP 复验 PASS；
wave4 的 `dev_ui_click` 层当时登记为 `BLOCKED(shared_bridge_old_code)`。本批目标 = 在**真实 dev 实例**
上完成 UI 端到端收口：真实点击「撤销 → 撤销上一回合」→ intent → 共享桥 8770（新码）→ CUI →
DOM 收据/阻止锚点，并按四值 + 红先证留证。

### 1.2 前置事实（本轮实测）

| # | 事实 | 证据 |
|---|---|---|
| 1 | 共享桥 8770 已是新码（pid 19076，start 07:16 > 代码 mtime 00:20），turn 路由 200 | `8770_restart_evidence.json`；本轮 `POST …/undo` 200 |
| 2 | 共享 CUI 数据目录 `%LOCALAPPDATA%\eureka\cui\eed2ccbfb972e1fc` **存在但无 `checkpoints.jsonl`**（仅 `journal.log`/`objects`/`leases`/`tombstones`） | `report_ui_e2e.json.cui_survey` |
| 3 | 仓库内**无 CUI checkpoint 生产端**：`create_runtime(` 的生产调用点只有 `u0_gb2_endpoints.py`（请求作用域只读投影）；dev 运行树（start_dev）不启动任何 CUI host/watcher | 全仓 `create_runtime(` 扫描；进程扫描 |
| 4 | 真实 dev-59 的 `eureka` agent **无写权限**：`write` 被治理拒绝（`agent=eureka 无写权限`，`error_code=tool_not_allowed`），且会话内上交咨询裁决 `adv-undo-turn-e2e-…`（awaiting_human） | `report_ui_e2e_a.json.kernel.assistant_texts` |
| 5 | dev-59 初建时 agent 未绑定模型（`agents.model=''`），选择模型弹层「暂无数据」；启用内置 `deepseek` provider（无 key）并绑定 `deepseek:deepseek-v4-flash` 后 `/v1/models` 返回 2 个模型 | `diag_provider.json` / `diag_switch.json` / `agents.db` |
| 6 | agents 页的 assistant 消息是**合并 round**；回合结束后其消息状态在内存里仍为 PROCESSING，`MessageMenubar` 不挂载（90s/45 样本无一出现）；**页面 reload 后** menubar 正常出现（menus=2） | `diag_assistant_settle.json` |
| 7 | 该窗口内 composer 的 **Enter（keyDown/rawKeyDown）不提交**，发送图标的**真实鼠标点击被拦截**（`elementFromPoint` 命中图标本身，但点击无效）；对同一元素 `DOM .click()` 可正常提交并达核 | `diag_submit_matrix.json` |
| 8 | 「撤销」子菜单为 antd portal：hover 父项展开，turn 项为 `[data-eureka-undo-scope="turn"]`（无 priority） | `diag_click_more.json`；`MessageMenubar.tsx:546-616` |
| 9 | UI 收据/阻止面板 DOM 锚点：`data-eureka-undo-receipt` / `-verdict` / `data-eureka-undo-blocked` / `-blocked-reason`（Modal 内） | `MessageMenubar.tsx:164-285,1000-1008` |

### 1.3 结论

- **UI 链路本身可用**：真实鼠标完成 更多 → 撤销 → 撤销上一回合 → 确认 OK，渲染层向共享桥发出
  `POST /api/session/ses_r6q5jxohwh7oc5uryulsik5e/undo`（bridge.log 12:46:08），桥返回 blocked，
  Modal 渲染 `data-eureka-undo-blocked="1" data-eureka-undo-blocked-reason="no_previous_turn"`。
- **拿不到 `applied` 的原因不是投影缺陷**，而是 dev 运行树**没有 CUI checkpoint 生产端**（事实 2/3）：
  投影永无 turn；叠加 `eureka` agent 无写权限（事实 4），连"产生文件变更"都不可达。
- 依据 spec §2.2 / D-1，本片不补生产端埋点；该缺口登记为未闭合项，需另批（生产端 CUI 接线）。

## 第二章：修复方案

本批**不修改任何产品代码**（模块0/模块3/CUI core/cherry 零改动）。产出为：

1. 新增可复跑探针 `probe_ui_e2e.py`（三模式 `a` / `b` / `ui`）：前置门 → 模型绑定 → 真实提示词注入 →
   真实鼠标菜单/确认 → DOM 收据采集；全部经 F40 适配器执行。
2. 新增证据装配器 `assemble_ui_evidence.py`：10 件机器证据 + `report_ui_e2e.json` / `red_first.json` /
   `e2e_dom_receipt.json` / `manifest.json`（sha256）。
3. 记录三个环境级阻碍（不是本片修复目标）：
   - CUI 无生产端（需生产端接线批）；
   - `eureka` agent 无写权限（治理配置，需人类裁决是否授权写面）；
   - agents 页 round 消息 menubar 需 reload 才挂载 + composer Enter/鼠标发送失效（UI 侧问题，见 §四）。

## 第三章：实现步骤

- [x] 拉起 dev-59（offset 59：5232/9392/23392），OFFSET_REGISTRY 领用登记
- [x] 前置门（15 项）：实例归属/端口三源/owner/agent API/kernel/共享桥/Madoka 真实开关/路由/
      textarea/provider-model-key/资源 —— **全 PASS**
- [x] 模型绑定：启用内置 `deepseek` provider（不写 key）→ 选择 `deepseek-v4-flash` → agents.db 变为
      `deepseek:deepseek-v4-flash`；`auth.json` 提供 deepseek 凭证（只读，未复制落盘）
- [x] 场景 A（write 提示词 ×2）：注入成功、回合完成；agent 回「write 被拒绝（无写权限）」
- [x] CUI 观测：checkpoint 文件**不存在**（0 条）；所有会话均无 turn
- [x] UI 点击（真实鼠标）：更多 → 撤销（hover 子菜单）→ 撤销上一回合 → 确认 OK
- [x] DOM 断言：`blocked/no_previous_turn`；无空 applied
- [x] 场景 C（跨会话/伪造 session，桥 HTTP）：`blocked/no_previous_turn`
- [x] 场景 D（重复 undo）：本轮未观测到二次确认（菜单一次后确认弹层未出现），如实登记
- [x] 红先证 6 条（RED=AssertionError / GREEN=PASS；`applied_nonempty` = NOT_SATISFIED）
- [x] 证据 10+3 + manifest；清理（精确 PID 树）+ 端口/共享面/孤儿复核

## 第四章：预期效果

### 4.1 验证方式（可复算）

```powershell
# 1) 拉起（若实例已释放）
python test_reports/f24gb/live_window/launch_instance.py --offset 59
# 2) 前置门（经唯一入口）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f24gb/live_window/preflight_offset.py `
  --script-arg --offset --script-arg 59 --case-id preflight-59 --approved-overrun --approval-ref "f38 ui preflight"
# 3) UI 链路（经唯一入口）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/gb2_20261116/wave4/undo_turn_ui/probe_ui_e2e.py `
  --script-arg --mode --script-arg ui --script-arg --offset --script-arg 59 `
  --case-id f38-ui-chain --evidence-dir test_reports/f24gb/gb2_20261116/wave4/undo_turn_ui/adapter_run_ui `
  --case-timeout-s 120 --whole-timeout-s 180 --approved-overrun --approval-ref "f38 UI e2e chain"
# 4) 证据装配（红先证复算）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/gb2_20261116/wave4/undo_turn_ui/assemble_ui_evidence.py --case-id f38-ui-assemble
```

### 4.2 结果

| 项 | 结果 |
|---|---|
| UI 链路（按钮→intent→桥→CUI→DOM） | **PASS（到 verdict 锚点）** |
| 收据类型 | `blocked`，reason `no_previous_turn`（诚实拒绝） |
| 空 applied | 0（未出现 `status=applied, applied=[]`） |
| `applied` 非空分支 | **NOT_SATISFIED**（CUI 投影为空，非投影缺陷） |
| 场景 C | PASS（`blocked/no_previous_turn`） |
| 场景 D | 未观测到第二次确认（登记，不判红） |
| 墙 | case 71.3s ≤120s；whole 180 获批；无超墙 |
| 资源 | avail_min 10184MB ≥6144；child RSS max 89.5MB <1024 |
| 清理 | launcher 15520 树终止；5232/9392/23392 FREE；8770(19076)/23336(9568)/23333(6728) owner 不变；orphans=[] |

### 4.3 回滚方案

本批无产品改动；回滚 = 删除 `wave4/undo_turn_ui/**` 新增探针/证据（不影响运行时）。
`OFFSET_REGISTRY` 已追加 RELEASED 行（append-only，不删）。

## 五、经验教训 / 未闭合

1. **dev 运行树无 CUI checkpoint 生产端**：UI `applied` 分支在 dev 上结构性不可达；需生产端接线批
   （`trigger="turn:*"` 或 fs→checkpoint 生产者），本片按 spec §2.2 不做。
2. **`eureka` agent 无写权限**：写类场景需人类授权或改派具备写权限的执行方；本轮 agent 自行上交
   咨询裁决（awaiting_human），未被机器代答。
3. **cherry UI 观察（需另批/授权，本片零写）**：
   - agents 页 round assistant 结束后状态滞留 PROCESSING → 菜单栏不挂载，**reload 后才出现**；
   - 该窗口内 composer Enter 不提交、发送图标真实鼠标点击被拦截（DOM click 有效）。
   二者属 `MessageMenubar`/输入栏行为，不在 `cherry-write-surface.md` H 行 f28 区段 → **闸门包**。
4. 场景 D（二次 undo）本轮未取到确认弹层，语义仍未实测；建议另批用「先 D 后 A」顺序复测。
5. 本轮 `~/.config/opencode/opencode.json` 的 `options.apiKey` 在 12:11:15 变为空（`auth.json` 仍有
   deepseek key，模型调用正常）；非本批写入（本批未写该文件），登记为外部观察。
