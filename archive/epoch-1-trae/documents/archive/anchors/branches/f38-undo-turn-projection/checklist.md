# f38-undo-turn-projection · checklist（证据面）

> 闭合判据 → 独立证据映射；双通道；硬闸门；盲审；停手条件。
> 闭合由 lead / 人类裁决；GN-004 若拉起，其反馈为输入，不构成闸门。
>
> **C6 适用范围（lead 定性，待人类确认）**：C6「无空计划 applied」约束 **turn（UI）路径**；`scope.kind="checkpoint"` 空窗为**既有引擎边界 E-1**（本片零改动，V1 已用 v1/v2 同场景复算证明与本次改动无关），不计入本片 FAIL，但必须登记。

---

## 1. 闭合判据 → 证据

| # | 判据 | 证据文件 | 判定方式 |
|---|---|---|---|
| C1 | 投影字段合法：`changes`/`turns` 可被 `CheckpointView.from_dict` 接受；`leg=="artifact"`；`turn_id` 前缀合规 | `report_projection.json` | 机判（from_dict 异常数=0） |
| C2 | 无投影 → `blocked/no_previous_turn`（空 DAG） | `red_first.json` R1 | 两跑：GREEN 断言 blocked；RED 断言 applied（须失败） |
| C3 | 有投影 → `status=applied` 且 `applied` 非空、`verdict=complete`、`target.seq` == 前一 checkpoint | `e2e_receipt.json` + `red_first.json` R2 | 逐字比对请求回显 + 收据 |
| C4 | 跨 turn / 跨会话 / 未闭合 → 拒绝（不产生 applied） | `red_first.json` R3 | 两跑：RED 断言成功（须失败） |
| C5 | 撤销窗口 ⊆ 目标 turn 窗口（不越界）：`set(applied) ⊆ set(window_paths)` | `report_projection.json` | 集合包含 + 反例（故意超集 → RED） |
| C6 | 无空计划 applied：任何 `applied==[]` 且 `status=applied` 的收据 = FAIL | `report_projection.json` | 计数=0 |
| C7 | 引擎语义零改动：`modules/模块3/**`、`cui/core/**` 源码 mtime/sha256 不变 | `manifest.json` | sha256 前后一致 |
| C8 | 写面纪律：`public/**`、`.eureka/**`、cherry、rules、AGENTS、current-note 零改动 | `manifest.json` | 路径扫描 + mtime |
| C9 | 真实 HTTP 端到端（私有桥 + 真实 CUI） | `e2e_receipt.json` | 请求/响应原文落盘 |
| C10 | 资源/清理：RSS<1GB、avail≥6144MB、orphans=0 | `resources.json` / `orphans.json` | 数值断言 |
| C11 | UI 端到端（dev-59 真实点击）：DOM 出现 verdict 锚点且为诚实 blocked；无空 applied | `wave4/undo_turn_ui/e2e_dom_receipt.json` + `red_first.json` | DOM attrs 机判 + 两跑制 |
| C12 | UI 端到端·受控夹具（dev-59）：真实 CUI checkpoint（cp1/cp2）→ 真实鼠标 `scope=turn` 点击 → DOM `receipt=1/verdict=complete`、无 blocked、真实 fetch 200 `applied` 非空且 ⊆ 本窗、`target.seq` = 紧邻前一 cp、文件恢复、journal `undo_execution` | `wave4/undo_turn_ui/seed/{report_ui_applied,red_first_applied,e2e_dom_receipt_applied,seed_manifest,bridge_log_evidence}.json` | DOM + CDP Network 原文 + 磁盘 + journal 四源机判；红先证 11 对全 PASS |

---

## 2. 双通道

### 通道 A（机械化，经 F40 唯一入口）

- [ ] 执行命令经 `test_reports/_harness/test_entry_adapter.py`（含 `--script`、`--case/--whole` 墙、证据目录）
- [ ] 红先证 R1/R2/R3 两跑（RED 必须 `AssertionError`；GREEN 通过）
- [ ] 契约测试：`from_dict` 通过 + 非法载荷拒绝（双通过/双拒绝）
- [ ] 回归：`test_u0_gb2_endpoints.py` 全绿（或语义变更逐条登记）
- [ ] 器械自检：目标 checkpoint 存在、端口 owner、投影非空前提

### 通道 B（MDLT / 端到端）

- [ ] 前置门：实例归属 / 端口三源 / agent API / madoka / 路由 / 模型 / 输入口 / 资源
- [ ] 私有桥（新代码）+ 真实 CUI：turn intent → 真实 receipt（`applied` 非空）
- [ ] 条件层：dev UI 点击 → DOM 锚点；**若共享桥 8770 仍旧代码 → `BLOCKED(shared_bridge_old_code)`**，不得写产品红
- [ ] 四值判定（PASS/FAIL/BLOCKED/UNDECIDABLE），不得二值化

---

## 3. 硬闸门（任一不满足 → 不得报闭合）

1. 空计划 applied 计数 = 0（C6）。
2. 跨会话/未闭合 turn 未被列出（C4）。
3. 模块3/CUI core 零改动（C7）。
4. 写面零越界（C8）。
5. 证据 10+3 齐全且 `manifest.json` 有 sha256。
6. 任何自检不成立 → 该案只能 `UNDECIDABLE`，不得报产品红/绿。
7. 未获批超墙（>5min/单案 >120s）= 第一等工程事故 → 停手上报。

---

## 4. 盲审（GN-004，按需）

- 触发建议：I1 完成 → V1 独立复验前；或 V1 结论为 FAIL/SOFT_BLOCK 争议时。
- GN-004 必须独立读取：本四锚 + I1 产物 + 证据原文；不得只读摘要。
- 反馈处置：HARD/SOFT_BLOCK 原文 + 证据交人类（`question`）；不自行判"无效"。

---

## 5. 停手条件（立即）

| 条件 | 动作 |
|---|---|
| avail < 6144MB 或本进程 RSS >1GB | 停手，不 spawn，记录 resources |
| 需要改 `public/**` / reason 枚举 | 停手 → s0601 流程，不在本片 |
| 需要改 cherry 未授权区段 | 停手 → 闸门包（列名/授权） |
| 需要重启共享桥 / 共享核 | 停手 → `cross-branch-coordination` |
| 投影必须改编译器/执行器才成立 | 停手 → 上报（语义 owner 变更） |
| 出现"无投影也 applied"（假闭合） | 立即判 FAIL，保留现场 |

---

## 6. 未闭合项登记

（由 I1/V1 填写，lead 汇总）

- [x] 通道 A 红先证 R1/R2/R3（含 ≥3cp 双夹具 + 反事实）— V1 R2 PASS
- [x] 通道 B 第一层（私有桥真实 HTTP + 真实 CUI）— V1 R2 PASS（2cp / 3cp）
- [x] **通道 B 第二层（dev-59 真实 UI 点击）** — 2026-11-19：共享桥 8770 已为新码，UI 链路
      （更多→撤销→撤销上一回合→确认 OK）真实鼠标执行成功，DOM 得 `blocked/no_previous_turn`；
      无空 applied；证据 `wave4/undo_turn_ui/**`（`report_ui_e2e.json` / `red_first.json` /
      `e2e_dom_receipt.json` / `manifest.json`）
- [x] **C12（UI 端到端·受控夹具）** — 2026-11-19：CUI 公开 API 发布真实 cp1/cp2（complete，同 session，
  发布后释放写锁）→ 真实鼠标 `scope=turn` 点击 → DOM `receipt=1 / verdict=complete`，真实 fetch 200
  `applied=[sandbox/undo_turn_e2e/ui_seed_1324423532.txt]`、`target.seq=7`，文件恢复 v1，journal
  `undo_execution`；红先证 11 对全 PASS。证据 `wave4/undo_turn_ui/seed/**`
- [ ] **CUI checkpoint 生产端未接线**（dev 运行树无 producer；数据目录仅 journal、无 checkpoints.jsonl）
      ⇒ 第一片 `applied` 分支结构性不可达；**第二片已用受控 seed 证明「有真实 checkpoint 时 UI 必得
      applied」**，但生产端仍未接线 ⇒ `DEFERRED_PRODUCER`（另批）
- [ ] **`eureka` agent 无写权限**（`tool_not_allowed`，会话内已上交咨询裁决 awaiting_human）
      ⇒ 写类回合需人类授权或改派有写权限执行方
- [ ] **cherry UI 观察（需授权）**：agents 页 round assistant 状态滞留 PROCESSING → menubar 需 reload 才挂载；
      composer Enter 不提交 / 发送图标真实鼠标点击被拦截（DOM click 有效）。均不在 `cherry-write-surface.md`
      H 行 f28 区段 → 闸门包
- [ ] **场景 D（重复 undo）**：本轮二次确认弹层未出现（菜单开而确认层缺）→ 语义未实测，建议另批「先 D 后 A」复测
- [ ] **E-1（既有引擎边界）**：`scope.kind="checkpoint"` 空窗 → `applied=[]`（`compiler.py:359-394,540-566` + `cui/api.py:1293-1301`）；本片零改动，需人类定性是否另批修
- [ ] coverage=partial 回合的 UI undo 需要 `allow_partial`（cherry 写面，另批）
- [ ] 生产端 turn 埋点（`trigger="turn:*"`）未做（前向兼容读取已留）
- [ ] 删除类写入若不带 before image → 该 path 无 reverse 记录（CUI 既有边界，登记不修）
- [ ] 无变更 checkpoint 自我为父 → `_ancestors` 截断，老目标 turn 可能 `no_safe_checkpoint`（CUI/模块3 既有边界）
- [ ] 二次 undo（新 request_id）语义未定义（当前因 `_ancestors` 截断 → 诚实 `no_safe_checkpoint`）
- [ ] `current-note.md` mtime 窗口内变更：非 I1/V1 写入，`external_unattributed`（§4.15 降级观察）

---

## 7. B1 追加（2026-11-19）

| # | 判据 | 证据 | 状态 |
|---|---|---|---|
| C13 | CUI 生产端在真实回合边界 publish（真实 `checkpoints.jsonl` + reverse） | `wave4/undo_turn_producer/{report_projection,bridge_e2e,producer_run_last}.json` | PASS（进程内/私有桥）；**未接 dev** |
| C13-red | 无 producer → `blocked/no_previous_turn`；有 producer → `applied/complete` | `red_first.json`（10 case 两跑） | PASS |
| C14 | 真实 eureka 回合 → checkpoint → UI undo applied | — | **BLOCKED**：共享桥/核/Cherry 全 down + eureka 写被 `tool_not_allowed` |
| C15 | 测试实例写权限放行且不碰人类 Cherry/生产治理配置 | note §10.2 / tasks §11.2 | **BLOCKED**：无实例级通道；最小改动需改共享执行器并重启 |
| C16 | 写面零越界（B1） | `builtin_tools.py` 11/17、`start_dev.py` 11/18、AGENTS 11/18、public 最新 12:00（均早于 P1 14:55） | PASS |

**不得**把 C13 的 PASS 当作 C14 的 applied 绿；C14/C15 保持 BLOCKED，待人类三选一（tasks §11.5）。

---

## 8. U undo A 续接叶追加（2026-11-20）

| # | 判据 | 证据 | 状态 |
|---|---|---|---|
| C14 | 真实 eureka 回合 → checkpoint → UI undo applied | `undo_a/report_real_turn_applied.json` + `adapter_applied5/**` | **BLOCKED(real_checkpoint_unreachable)**：真实回合与真实写入已达成；但生产者未适配 prokaryon 事件，且桥 live 流不投递新 `session.terminal` ⇒ `published=0`，applied 分支结构不可达（未伪绿） |
| C15 | 测试实例写权限放行且不碰人类 Cherry/生产治理配置 | `undo_a/resume_preflight.json`（sha/diff + owner） | **PASS（写权限面）**：1 行 `+ "eureka": ("sandbox/undo_turn_e2e/",),` 已加载（10508 启动晚于 mtime 17:51:25），真实回合写盘成功；23333 全程 FREE；本轮零重启、零 kill |
| C17 | 真实回合 + 真实 UI 撤销：空窗口 → 诚实 blocked、不回退 | `undo_a/report_real_turn_blocked.json` + `adapter_blocked5/**` | **PASS**：DOM `blocked=1/reason=no_previous_turn`、无 receipt、journal 无 `undo_execution`；红先证 3 对全 PASS；adapter PASS 47.0s |
| C18 | 恢复前置按实际 LISTEN（不采信旧 sidecar） | `undo_a/resume_preflight.json`.detail.stale_bridge_sidecar | **PASS**：记录 sidecar pid 29264 ≠ 实际 owner 23188（D-T2 器械事实） |
| C19 | 共享栈零重启 / 零越界写 | `undo_a/manifest.json`、`orphans.json` | **PASS**：owner 不变；写面仅 `undo_a/**` + 三份锚点 |
| C20 | 最终状态与恢复前置一致 | `undo_a/final_state.json` | **PASS**：23336→10508 / 8770→23188 / 5232→5160 / 9392·23392→22648；23333 null；`builtin_tools.py` sha 未变；`shared_stack_restarted=false` |

**器械（D-T2）补记**：渲染窗口未聚焦时 rc-menu 子菜单不挂载 → 需 `Page.bringToFront` + `Emulation.setFocusEmulationEnabled`；antd portal 内不得 `scrollIntoView`；真实鼠标点击在本窗口被指针覆盖层吞掉（菜单/turn 项以 DOM click 作 setup，确认 OK 为真实鼠标）。

---

## 8.1 P-3 生产端 prokaryon 适配追加（2026-11-20）

| # | 判据 | 证据 | 状态 |
|---|---|---|---|
| C21 | 真实 eureka 回合 → 真实 checkpoint → 真实鼠标 undo `applied` | `undo_a/p3/report_real_turn_applied.json` + `adapter_applied_p3j/**` | **PASS**：cp 26/27 complete；DOM receipt `applied/complete`；applied ⊆ 本窗；`target.seq=26`（前一 cp）；文件 v2→v1（=reverse `before_hash`）；journal `undo_execution status=applied`；红先证 6/6；F40 PASS 55.9s |
| C22 | producer 适配 prokaryon 事件（不伪造 / 不 seed） | `undo_a/p3/test_producer_prokaryon.py` + `channel_a_result.json` + `adapter_channel_a_final/**` | **PASS**：a（opencode-only 不发布/产品归一发布）、b（两窗 applied/文件恢复）、c（无 terminal 不发布）、d（空窗 compile blocked）；原回归 `test_cui_producer` PASS 22.8s |
| C23 | 空窗绝不 applied / 绝不回退（长会话 noop 语义） | `undo_a/p3/report_real_turn_blocked.json` + `adapter_blocked_p3d/**` | **PASS（不变式）**：producer `published=0`；UI `status=noop`（长会话已 checkpoint / 末窗已 undo，不是 `blocked/no_previous_turn`）；无 applied、无 `undo_execution`、无回退。fresh-session 的 `blocked` 证据仍见 `undo_a/report_real_turn_blocked.json`（上一批） |
| C24 | 共享面零触碰 | `undo_a/p3/*/orphans.json` + 实测 owner | **PASS**：23336→10508、8770→23188、5232→5160、9392/23392→22648、`start_dev.py` 24292；23333 FREE；`builtin_tools.py` sha 未变；orphans=[]；未改桥/核 |

**器械补记（P-3）**：CDP 取回的 undo 收据文本偶有中文乱码（英文 `status/verdict`、`#seq`、`sandbox/` 路径完好）→ 判据按结构解析；producer 的 replay drain 偶发 503/504（`drain_empty`）按「本轮无新数据」重试；停止 producer 后其 CUI 写锁即释放（view runtime 必须 `close()`，否则 UI undo 变 `write_locked`）。

### 8.2 P-3 独立复验追加（2026-11-20）

| # | 判据 | 证据 | 状态 |
|---|---|---|---|
| C21-A | applied 可独立复现（非 P-3 自述/非 seed） | `undo_a/p3_audit/report_audit_applied.json` + `adapter_audit_applied4/**` | **PASS**：独立 fresh turn；latest cp34→target cp33；applied 非空 ⊆ 本窗；文件 v2→v1（=reverse before_hash）；journal `undo_execution`；DOM `applied/complete`；桥日志 200 |
| C22-A | 通道 A / 原回归独立复现 | `undo_a/p3_audit/adapter_channel_a_final/**` + `adapter_channel_a_regression_final/**` | **PASS**：3.618s / 22.741s；映射红先证 product=1 / legacy=0 |
| C23-A | P-3 自述 blocked 证据 | `undo_a/p3/adapter_blocked_p3d/**` | **UNDECIDABLE**：UI 实际 `status=noop`（长会话末窗已 undo），不是 `blocked/no_previous_turn`；不得把 noop 当 blocked 绿 |
| C23-B | 独立 fresh-session blocked 行为 | `undo_a/p3_audit/report_audit_blocked.json` + `adapter_audit_blocked/**` | **PASS**：fresh session 零 checkpoint；DOM `blocked=1/reason=no_previous_turn`；无 receipt、无 `undo_execution`、无回退 |
| C24-A | 共享面零触碰 | `undo_a/p3_audit/owners_audit.json` | **PASS**：owner 前后一致；23333 FREE；零重启/零 kill；只停自起 producer |

**口径**：C21/C22 主判据以独立复验为准；C23 的 P-3 自证据按 `UNDECIDABLE` 记录，独立 fresh-session 的 blocked 行为另立 C23-B=PASS；不得用 C23-B 反向宣称 P-3 原 blocked 证据为 PASS。
