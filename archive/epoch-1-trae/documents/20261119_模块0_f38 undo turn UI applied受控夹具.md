---
timestamp: "2026-11-19 13:30:00"
issue_id: "模块0-20261119-02"
status: "已完成"
related_files:
  - "d:/eureka_agent/test_reports/f24gb/gb2_20261116/wave4/undo_turn_ui/probe_ui_applied.py"
  - "d:/eureka_agent/test_reports/f24gb/gb2_20261116/wave4/undo_turn_ui/assemble_seed_manifest.py"
  - "d:/eureka_agent/test_reports/f24gb/gb2_20261116/wave4/undo_turn_ui/seed/report_ui_applied.json"
  - "d:/eureka_agent/test_reports/f24gb/gb2_20261116/wave4/undo_turn_ui/seed/red_first_applied.json"
  - "d:/eureka_agent/test_reports/f24gb/gb2_20261116/wave4/undo_turn_ui/seed/e2e_dom_receipt_applied.json"
  - "d:/eureka_agent/test_reports/f24gb/gb2_20261116/wave4/undo_turn_ui/seed/seed_manifest.json"
  - "d:/eureka_agent/test_reports/f24gb/gb2_20261116/wave4/undo_turn_ui/seed/bridge_log_evidence.json"
  - "d:/eureka_agent/test_reports/instances/OFFSET_REGISTRY.md"
affected_modules: ["模块0"]
---

# f38 undo-turn 投影 · UI e2e 第二片（受控 CUI checkpoint 夹具 → 真实 applied 收据）

## 第一章：问题分析

### 1.1 背景

第一片（`20261119_模块0_f38 undo turn UI e2e 收口.md`）已证明 UI 五环链路全通，但：

1. dev 运行树**没有 CUI checkpoint 生产端**（`create_runtime(` 的生产调用点只有桥的请求作用域只读投影；`start_dev` 不启动 CUI host/watcher），共享 CUI 数据目录只有 `journal.log`、无 `checkpoints.jsonl`；
2. `eureka` agent **无写权限**（`tool_not_allowed`）。

⇒ 桥侧投影恒空，UI undo 只能诚实 `blocked / no_previous_turn`，`applied` 分支结构性不可达。

### 1.2 本片目标

**不改产品代码**，用 **CUI 公开 API** 在桥实际使用的 data dir 里发布**真实 checkpoint**（真实 CAS / reverse delta / coverage），再走**真实鼠标 UI 点击**，验证：

- DOM 出现 `data-eureka-undo-receipt="1"` + `data-eureka-undo-verdict="complete"`（真实 applied）；
- 无 `data-eureka-undo-blocked`；
- 文件真实恢复为 cp2 之前内容；
- 桥侧 200 + `scope.kind="turn"`；
- CUI journal 出现 `undo_execution`；
- `applied` 非空（DOM 文本 + 渲染层真实 fetch 响应体双证）。

### 1.3 前置事实（本轮实测）

| # | 事实 | 证据 |
|---|---|---|
| 1 | 共享 CUI 数据目录 `%LOCALAPPDATA%\eureka\cui\eed2ccbfb972e1fc` 与 `_default_data_dir("D:\eureka_agent")` 一致（basename 比对） | `seed_manifest.json.cui_data_dir` |
| 2 | 该目录 `journal.log` 起始为空（0 字节），`checkpoints.jsonl` 不存在 ⇒ 无历史 head 污染 | `report_ui_applied.json.seed_primary.journal_before` |
| 3 | 发布前 `lock.json` 不持锁；`runtime.close()` 之后 `lock.json` 不存在 ⇒ 桥 undo 不会降级 read-only | `seed_manifest.json.cui_data_dir.lock_present_after_close=false` |
| 4 | **外部环境变更**：`~/.config/opencode/opencode.json` 的 `Cherry-deepseek.options.apiKey` 被清空（第一片记录 12:11:15），`start_dev` prokaryon 前置 **fail-loud**，dev-59 以 `--legacy-kernel` 启动（不读 provider 配置、不 spawn 核；lease 4096 陈旧→absent WARN）；共享桥 8770 attach 正常 | `seed_manifest.json.env_note`；`dev-59.legacy.err.log` |
| 5 | legacy 模式下 UI 仍从本地 DB 渲染既有会话与 menubar（5 节点 / 3 assistant / 3 menubar），撤销链路不依赖核 | `report_ui_applied.json.instrument_self_check` |
| 6 | CUI journal 是**帧文件**（`u32_le(len) || canonical_json || u32_le(crc32c)`），**不是 JSONL**；按行读会得「1 行 / 0 kinds」的假空 | `cui/core/journal.py:5`；本轮 D-T2 教训 |
| 7 | 共享桥 8770 的 stdout 落在 `test_reports/instances/dev-58/logs/bridge.log`（由 dev-58 guardian 启动），不在 `test_reports/bridge.log` | `seed/bridge_log_evidence.json` |

### 1.4 根因与本片边界

- 本片**不修产品**：`DEFERRED_PRODUCER` 仍在——产品缺 CUI checkpoint 生产端 + agent 写权限。
- 本片证明的是**「有真实 checkpoint 时，UI 撤销必然拿到真实 applied」**，把第一片的「结构性不可达」从**未验证**推进到**已用受控夹具验证**，并把「生产端缺口」从「阻塞一切验证」降级为「产品功能缺口（另批接线）」。

## 第二章：修复方案

### 2.1 方案（受控夹具，非产品改动）

1. **dev-59（offset 59）** 单实例，只读 attach 共享桥 8770 / 共享核 23336；不重启、不 kill 共享面，不碰人类 Cherry 23333。
2. **seed 发布**（同一 workspace=`D:\eureka_agent`、`data_dir=None` ⇒ 与桥一致）：
   - cp1：把 `sandbox/undo_turn_e2e/ui_seed_<nonce>.txt` 写为 v1（真实写入）→ `ingest(op=add|change, before=当前盘面, data=v1)` → `checkpoint(coverage="complete")`；
   - cp2：把同一文件写为 v2（真实写入）→ `ingest(op=change, before=v1, data=v2)` → `checkpoint(coverage="complete")`；
   - `session_id` = UI 会话核 id（`agents.db` 最新 eureka 行 `agent_session_id`）；
   - **发布后立即 `runtime.close()` 释放写锁**；读回 `checkpoints.jsonl` 断言 2 个 complete + session 正确。
3. **真实 UI 点击**：复用第一片已跑通的真实鼠标流程（更多 → 撤销 → `[data-eureka-undo-scope="turn"]`（无 priority）→ 确认 OK）。
4. **双证据源**：DOM 收据锚点 + **CDP Network 抓渲染层真实 fetch**（`Network.requestWillBeSent.postData` = intent 原文；`getResponseBody` = 收据原文），另加 CUI journal `undo_execution` 与磁盘文件恢复。

### 2.2 替代方案与否决理由

| 方案 | 否决理由 |
|---|---|
| 把 `auth.json` 的 key 复制进 `opencode.json` 以 prokaryon 启动 | 违反 v47「密钥只读注入，不复制、不落盘」；且是共享全局配置写面（跨支线影响） |
| 用 dev-58 等既有实例 | 任务明确「单实例 offset 59，不得用 58」 |
| 直改 localStorage/store 或伪造 receipt | 明令禁止；且无法证明桥/CUI 真执行 |
| 只做私有桥 HTTP（第一片已做） | 无法证明 UI 点击这一环 |

### 2.3 风险评估

- seed 写的是 `sandbox/undo_turn_e2e/` 下的测试文件，不触碰产品源码；
- 唯一跨会话副作用是共享 CUI 数据目录新增 checkpoint/CAS 对象（预期内、可审计，`seed_manifest.json` 记 sha256）；
- 未写任何密钥、未改 `public/**`、`.eureka/**`、cherry、rules、AGENTS、current-note。

## 第三章：实现步骤

- [x] 复用 `live_window/launch_instance.py` 语义，以 `--legacy-kernel` 启动 dev-59（launcher pid 31568），记录外部 apiKey 清空事实
- [x] 写 `probe_ui_applied.py`：前置门（15 项）→ reload 挂 menubar → 取会话 id → seed cp1/cp2 → 真实点击 → DOM + Network 双抓 → journal/文件核对 → 场景 D → 红先证 11 对
- [x] 经 F40 唯一入口适配器执行（case 120s / whole 300s / `--approved-overrun` + `--approval-ref`）→ `PASS`（62.3s）
- [x] 写 `assemble_seed_manifest.py`：manifest（cp1/cp2、数据目录、sha256、适配器/资源/清场）+ `bridge_log_evidence.json`
- [x] 精确清理（`taskkill /PID 31568 /T /F`）；5232/9392/23392 FREE；8770(29264)/23336(9568)/23333(6728) owner 不变；orphans=[]
- [x] 更新 OFFSET_REGISTRY / tasks §9 / note / checklist C11

## 第四章：预期效果

### 4.1 验证结果（实测）

| 环 | 实测 |
|---|---|
| seed | cp1 `seq=7 root=6a3574…` / cp2 `seq=8 root=a83845…`，均 `coverage=complete`、`session_id=ses_r6q5…`，发布后 `lock.json` 已释放 |
| DOM 收据 | `data-eureka-undo-receipt="1"` + `data-eureka-undo-verdict="complete"`；文本「状态: applied / 目标检查点: #7 … (complete) / 已应用 (1) sandbox/undo_turn_e2e/ui_seed_1324423532.txt / 冲突: 0 · 跳过: 0」 |
| 真实 fetch | `POST http://127.0.0.1:8770/api/session/ses_r6q5…/undo` → **200**；intent `scope.kind="turn"`, `actor="human"`, `priority="normal"`；response `v=eureka.undo.receipt/1` / `status=applied` / `verdict=complete` / `target.seq=7` / `applied=["sandbox/undo_turn_e2e/ui_seed_1324423532.txt"]` |
| 文件 | 撤销后磁盘内容 = `ui-seed-v1-seeded_checkpoint_2cp-1324423532`（cp2 之前） |
| journal | `undo_execution` ×3（含本轮），`status=applied`、`target.seq=7`、`applied` 同上 |
| bridge.log 旁证 | `instances/dev-58/logs/bridge.log`：`13:24:51 POST /api/session/ses_r6q5…/undo 200` |
| 红先证 | 11 对全 PASS（GREEN 通过 / RED 反事实均 AssertionError） |
| 墙/资源 | case 62.3s ≤120s；avail_min 11492MB ≥6144；adapter RSS 28.4MB / child 127.5MB <1024 |

### 4.2 未闭合项

- **场景 D（重复撤销）**：第二次点击菜单后确认弹层未出现（`confirm_modal_absent`，与第一片同形）→ 记录实际，不判产品红；建议另批「先 D 后 A」复测。
- **生产端缺口（DEFERRED_PRODUCER）**：产品仍缺 CUI checkpoint 生产端 + agent 写权限；本片 seed 为受控夹具，**不代表**「agent 回合能自动产生 checkpoint」。
- **环境缺陷（外部）**：`opencode.json` 的 `Cherry-deepseek.options.apiKey` 被清空（12:11），prokaryon 前置 fail-loud；本片以 legacy 模式绕开（不读 key、不 spawn 核），属环境侧待修，不是产品红。
- **D-T2 器械教训**：CUI journal 是帧文件不是 JSONL；共享桥日志落在 instances/dev-58/logs。两处已修正并加自检（`instrument.journal_frames_parsed`）。

### 4.3 回滚方案

seed 只影响共享 CUI 数据目录与 `sandbox/undo_turn_e2e/` 测试文件；如需回滚，删除该目录下的 seed checkpoint 记录/对象与 `sandbox/undo_turn_e2e/ui_seed_*.txt` 即可（本片不产生产品代码差异）。
