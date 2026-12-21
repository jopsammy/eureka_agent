# W6-D 独立验证报告（f29 追加波 W6 · 工程仓初始化 + 逐轮热加载）

- 日期：2026-12-02
- 角色：**W6-D 独立验证负责人（非实现者）**。不采信实现者报告，独立读代码、独立写实验、独立跑；逐项四值。
- 强制召回：`G0-zero-mask-meta-discipline-ritual`（别名 Zero / lelouch）——本回合开始及每个节点已显式召回。
- 判据来源：`spec.md §十五`（FC11–FC14）、`topology.md §十四 v7`、`tasks.md §六 v23`、`checklist.md §二十九`、变更档 `20261202_模块0_f29工程仓初始化与热加载.md`。
- 证据根：`test_reports/f29/w6/w6d/`（run 唯一目录，未覆盖他人证据）。

---

## 0. 结论速览（四值）

| 判据 | 四值 | 一句话 |
|---|---|---|
| **FC11 工程仓穿透** | **PASS** | 代码读证 + 57 pytest 独立复跑 + 真核 live（create location=A / 同会话切 B / `session.created.workspace_root`=A / 非法 location 400）+ 真桥 live |
| **FC12 初始化核心** | **PASS** | 12 单测独立复跑 + 真实服务类独立实验 32/32 断言 + 防破坏 RED/GREEN 两跑 |
| **FC13 UI 接线与时机** | **BLOCKED（未闭合）** | 通道 A 11/11 审计 PASS + 红先证两跑 PASS；**通道 B UI 注入未执行（无可安全注入的 dev 实例）** → 不把单测当 live |
| **FC14 热加载实测** | **PASS** | 直连核 / 真桥 / **真实 TUI 二进制（ConPTY 无窗）** 三面两轮 system 可检索 + 会话连续性；动画相位/reduced-motion 由组件单测覆盖 |

> 说明：`BLOCKED` 只用于 FC13 的 UI 活测（未进入被测路径），不写成产品红/绿。FC11/FC12/FC14 的所有实测项均 PASS，无 FAIL。

---

## 1. FC11 工程仓穿透 — PASS

### 1.1 独立代码读证（file:line）

| 链路 | 位置 | 结论 |
|---|---|---|
| Cherry `EurekaAgentService` workdir / location | `EurekaAgentService.ts:1366`（`accessible_paths[0] \|\| EUREKA_PROJECT_ROOT`）、`:1416` `runBeforeFirstPrompt({root})`、`:1421`/`:1726-1727`/`:1783` create+prompt 均带 `location.directory` | 通过 |
| U0 桥透传 | `u0_http_bridge.py:7047-7052`（create）、`:7115`/`:7149-7152`（prompt） | 通过 |
| U0 adapter 注入 | `u0_kernel_adapter.py:1600-1604`（create）、`:1650-1654`（prompt） | 通过 |
| 核 create location→repo_root | `execution.py:923-942`（校验绝对+存在，非法 400）、`:1026-1027`（`created_data.workspace_root`）、`:1064`（`SessionState.repo_root`） | 通过 |
| 核 prompt 逐轮切根 | `execution.py:1164-1186`（先于幂等检查更新 `sess.repo_root`+metadata）、`:1744-1750`（`CURRENT_REPO_ROOT` set/reset） | 通过 |
| prompt_assembly 双根 | `prompt_assembly.py:56-61`（workspace=sess.repo_root）、`:141-164`/`:184-197`/`:252-263`（rules/skills 相对 workspace） | 通过（见 §6 观察） |
| builtin_tools contextvar | `builtin_tools.py:491-496`（`CURRENT_REPO_ROOT`）、`:785-786`（`_repo_root_path` 优先 contextvar） | 通过 |
| task 子会话继承 | `builtin_tools.py:1228-1229`（父 repo_root）、`:1260-1262`、`:1280-1282`（child `location.directory`） | 通过 |
| HTTP 兼容别名透传 | `http_api.py:143-148`（prompt_async 原样透传 location/workspace_root）、`:699-703` | 通过 |

### 1.2 通道 A 独立复跑

- 命令：`python -m pytest`（见 §7），覆盖 `test_w6a_repo_root.py`（11，含双根/缓存失效/task 继承/read 用当前根）、`test_w6a2_prompt_root_update.py`（7）、`test_w6a2_prompt_async_location.py`（6）、`test_kernel_rules_skills.py`、`test_prompt_assembly_cache.py`、U0 `test_w6a_location_passthrough.py`（6）、`test_w6a2_prompt_location.py`（8）。
- 结果：**57 passed in 3.12s**（证据 `live/pytest_fc11.txt`）。

### 1.3 真核 live（隔离，随机端口，临时仓 A/B）

- 装置：真 gateway + 真分片子进程（`aep.shard_worker`）+ 本地 fake OpenAI upstream（记录 model messages）；内核 `http://127.0.0.1:4838`（随机）。
- 证据：`live/live_result.json`、`live/system_excerpts.json`、`live/console_rerun.txt`。
- 结果：
  - create 带 `location.directory=A` → **201**，`session.created.data.workspace_root = .../repoA`。
  - 第 1 轮 prompt → system 含 A 标记、不含 B 标记。
  - **RED 控制**：同一会话 prompt **不带 location** → system 仍含 A、**不含 B**（证明“仓 B 在盘上”本身不会注入；B 出现必须依赖 location 机制）。
  - 同会话 prompt 带 `location.directory=B` → system **含 B、不含 A**，会话 id 不变。
  - 非法 `location.directory="relative/path"` → **400 `EUREKA_BAD_REQUEST`，field=`location.directory`**（显式拒绝，不静默）。

### 1.4 真桥 live（U0 端点）

- 装置：`create_bridge_server`（真实桥 handler，随机端口，**不写共享 sidecar / 不触动 8770**）→ 指向隔离核。
- 结果：`POST /api/session`（带 location A）→ 200；`POST /api/session/{sid}/prompt` → 200，system 含 A 标记（`live_result.json.cases.bridge_endpoints`）。

**FC11 = PASS。**

---

## 2. FC12 初始化核心 — PASS（独立叶 + 主线程复核）

- 独立叶报告：`fc12/REPORT.md`；证据：`fc12/vitest_rerun.txt`、`fc12/independent_evidence.json`、`fc12/redfirst_evidence.json`、`fc12/verify_fc12.ts`、`fc12/redfirst_fc12.ts`。
- 独立复跑实现者单测：**12/12 passed**（RC 0）。
- 独立实验（真实服务类 + 构造器 DI，temp 目录）：
  - a 空仓 init：六对标物齐；rules 10 / skills 107 / agents 3 与模板一致；`config/settings.json` **不存在**。
  - b force 预置目标：`config/settings.json`、`documents/keep.md`、`.eureka/.anchors/keep.json`、`rules/user-extra.md` 四项 **sha256 完全不变**；模板 rules/skills/agents **120 文件逐文件 compare mismatch=0**；user-extra 保留。
  - c 幂等：第二次 `created=[]`；123 文件无删改。
  - d 决策记忆：set/get/clear、root 规范化、损坏 JSON 容错回写均成立。
  - e probe：无 `.eureka`→false；六标物齐→true。
- 红先证：RED-A（先删 rules 再整树复制 → `user-extra.md` 被销毁）、RED-B（直接覆盖用户文件 → sha256 改变）均可复现；GREEN（真实 force）四项保留 → `redFirstValid=true`。
- 独立断言合计 **32/32**。

**FC12 = PASS。**

---

## 3. FC13 UI 接线与时机 — BLOCKED（通道 A 绿 / 通道 B 未执行）

- 独立叶报告：`fc13/REPORT.md`；证据：`fc13/vitest_rerun.txt`、`fc13/red_first_rerun.txt`、`fc13/green_rerun.txt`、`fc13/ui_feasibility.txt`。
- 通道 A（组件/纯逻辑单测，独立复跑）：baseline **2 files / 29 tests passed**；红先证 `W6C_RED_FIRST=1` → T0 按预期失败（`expected 'prompt' vs 'noop'`），默认通过。
- 代码审计 11/11 PASS（file:line 见 `fc13/REPORT.md §三`）：off→on 探、root 变化探、exists 不弹、missing 无记忆弹、missing+agent-only 不弹、degraded 不弹、勾选+否写决策、不勾+否不写、强制按钮 `init({force:true})`、演出五相位+reduced-motion、chatbox 不弹。
- 主线程抽检核心逻辑：`eurekaProjectInitCore.ts:100-105`（decideInitPrompt 顺序：degraded→noop；exists→noop；agent-only→noop；否则 prompt）、`:377-387`（off/on 与 rootChanged 触发）、`:398-425`（decline/force）；`useEurekaProjectInit.ts:70-134`（session accessible_paths[0] → defaultRoot 回落 → updateContext effect）——与叶结论一致。
- **通道 B（UI 注入）未执行**：CDP 9333–9343 与 vite 5173–5183 均无监听；仅人类 Cherry（23333）与共享桥（8770），禁触；无安全可注入 dev，自起需 offset 登记 + MDLT recipe，本叶按纪律未擅自启动。
- 因此 FC13 **不得宣称闭合**；需在有可注入 dev 实例时补跑 UI 注入（点 eureka→无 `.eureka`→弹框→批准→落盘；已有 `.eureka`→不弹）。

**FC13 = BLOCKED（通道 A PASS；通道 B 未进入被测路径）。**

---

## 4. FC14 热加载实测 — PASS（直连 / 桥 / TUI 三面）

### 4.1 直连核（同一会话、不重启、不 dispose）

| 轮 | system 内容 | 会话 |
|---|---|---|
| 1（rule=V1） | 含 `W6D-MARKER-HOT-V1-c0ffee`，不含 V2 | sid 不变 |
| 改盘 V1→V2（写内容 + 改 mtime） | 盘上已 V2，但第 1 轮已捕获 system 仍 V1（**RED 反事实：若热加载失效，下一轮仍 V1**） | — |
| 2（rule=V2） | 含 `W6D-MARKER-HOT-V2-c0ffee`，**不含 V1** | 同一 sid；事件 seq 5→10 单调、消息序列连续 |

证据：`live/live_result.json.cases.fc14_hot_reload`、`live/system_excerpts.json`。

### 4.2 真桥（GUI / TUI 同款端点）

- 端点核对：GUI `EurekaAgentService.ts:1735` `/api/session`、`:1786` `/api/session/:id/prompt`；TUI `client.rs:155` `/api/session`、`:168`/`:173` `/api/session/:id/prompt` —— **同一组端点**。
- 桥 live：create+prompt → system 含 A；改 rule V2→V3 后第二轮 system 含 V3、旧标记均不在（`bridge_endpoints.hot_round1_V1=true / hot_round2_V3=true / hot_round2_old_absent=true`）。

### 4.3 真实 TUI 二进制（ConPTY 无窗）— 已实测（非 BLOCKED）

- 装置：`eureka-tui.exe --bridge http://127.0.0.1:9376`，经 `pywinpty` ConPTY 无窗驱动；worker 用 `EUREKA_REPO_ROOT=<临时仓>`（隔离，不碰真实 `.eureka`），fake provider 记录 model messages。
- 结果（`live/tui_live_result.json`、`live/tui_terminal.txt`）：
  - 第 1 轮 `tui-hot-v1` → system 含 `W6D-TUI-V1-a11ce`。
  - 改 rule V1→V2 → 第 2 轮 `tui-hot-v2` → system 含 `W6D-TUI-V2-b22df`。
  - 会话数 = **1**（同一会话连续，TUI 惰性建会话后复用）。
  - 进程零残留（`Get-Process eureka-tui` 为空），ConPTY 无可见窗。
- 说明：TUI 无切工程仓 UI（变更档既定残余），故其规则根经内核 `EUREKA_REPO_ROOT` 隔离到临时仓；这不影响“TUI 同端点 + 热加载 + 会话连续”的判定。

### 4.4 动画 / reduced-motion

- 由 `fc13` 通道 A 覆盖：演出五相位 `core.ts:331-344`、`Performance.tsx:169-210`；`prefers-reduced-motion` 静态降级 `Performance.tsx:87-92` + `:170`；测试 `eurekaProjectInitStatic.test.ts:109-122`。
- 未做“肉眼可见”真实 dev 演出（随 FC13 通道 B 一并 BLOCKED）；属观感终验，非本项机器判据。

**FC14 = PASS（三面热加载 + 连续性；动画由组件单测覆盖）。**

---

## 5. 红先证映射（三反事实 RED + GREEN）

| 反事实 | RED（证明判据可红） | GREEN（真实实现通过） | 证据 |
|---|---|---|---|
| 强制初始化破坏用户文件 | 朴素删目录再复制 → `user-extra.md` 被销毁；直接覆盖 → sha256 改变 | 真实 force 四项 sha256 不变、模板刷新 | `fc12/redfirst_evidence.json` |
| 切仓不换根 | 同会话不带 location → system 仍 A、不含 B | 带 location B → system 换 B、不含 A | `live/live_result.json.fc11_red_no_location` / `fc11_switch_to_B` |
| 改 rule 不生效 | 第 1 轮捕获 V1 时盘上已改 V2（若失效则第 2 轮仍 V1） | 第 2 轮 system 换 V2、V1 消失 | `live/live_result.json.fc14_hot_reload`、TUI 同构 |

---

## 6. 观察 / 残余（不改变上述四值，但需主线程知悉）

1. **双根回退顺序（观察，非判据失败）**：`prompt_assembly.py:64-72` 的 `_resolve_with_fallback` 对治理人设/segment 采取 **workspace-first → app fallback**。变更档表述为“工程仓无这些文件时回退应用根”，此实现与之一致；但若工程仓内恰好存在同名 `modules/模块3.../Geass_prompt.md` 等，会覆盖应用根正本。live 用的临时仓无这些路径，故未触发。建议登记为残余风险（如需“治理正本永远取应用根”，应改回 app-first）。
2. **create 响应不顶层暴露 `workspace_root`**：`creation_frame()` 未含该字段，但 `session.created.data.workspace_root` 已正确持久化（live 实测）。FC11 要求“核会话记录 repo_root”已满足；读面若需展示需另取事件。
3. **桥 live 的边界**：使用 `create_bridge_server`（真实 handler，未走 `run_bridge` 的 sidecar/治理接线），以避免触碰共享 `bridge_instance.json`。locations 透传路径与生产同代码；但“完整生产桥 governance 接线”未在本项复盖。
4. **FC13 通道 B**：UI 注入未执行（BLOCKED）；初始化演出“肉眼可见”随之未验。
5. **模板源**：FC12 独立实验使用真实应用模板 `D:\eureka_agent\.eureka`（只读为模板源）；打包态 `getProjectRoot()` 上探未验。
6. **环境**：运行期 avail 最低观测 ~7.0GB（≥6144 门）；未起 dev、未触共享核/桥、未重启 23336/8770、未杀他路进程；live 内核/桥均随机端口、临时仓、自 PID 清理。

---

## 7. 复算命令

```powershell
# FC11 通道 A
cd D:\eureka_agent; $env:PYTHONPATH='D:\eureka_agent\modules'
python -m pytest "modules/模块i_EurekaProkaryon/session/test_w6a_repo_root.py" `
  "modules/模块i_EurekaProkaryon/session/test_w6a2_prompt_root_update.py" `
  "modules/模块i_EurekaProkaryon/session/test_w6a2_prompt_async_location.py" `
  "modules/模块i_EurekaProkaryon/session/test_kernel_rules_skills.py" `
  "modules/模块i_EurekaProkaryon/session/test_prompt_assembly_cache.py" `
  "modules/模块0_核适配层/test_w6a_location_passthrough.py" `
  "modules/模块0_核适配层/test_w6a2_prompt_location.py" -q

# FC11+FC14 直连/桥 live（隔离；约 6–10s）
python "test_reports\f29\w6\w6d\scripts\live_probe.py"

# FC14 TUI 二进制 live（ConPTY 无窗；约 9s）
python "test_reports\f29\w6\w6d\scripts\tui_live.py"

# FC12
python -c "import subprocess,sys; sys.exit(subprocess.call([r'C:\Program Files\nodejs\node.exe', r'node_modules\vitest\vitest.mjs','run','--project','main','src/main/services/__tests__/EurekaProjectInitService.test.ts','--reporter=verbose'], cwd=r'D:\eureka_agent\cherry-studio-v1.9', timeout=240))"
python -c "import subprocess,sys; sys.exit(subprocess.call([r'C:\Program Files\nodejs\node.exe', r'node_modules/tsx/dist/cli.mjs', r'D:\eureka_agent\test_reports\f29\w6\w6d\fc12\verify_fc12.ts'], cwd=r'D:\eureka_agent\cherry-studio-v1.9', timeout=240))"
python -c "import subprocess,sys; sys.exit(subprocess.call([r'C:\Program Files\nodejs\node.exe', r'node_modules/tsx/dist/cli.mjs', r'D:\eureka_agent\test_reports\f29\w6\w6d\fc12\redfirst_fc12.ts'], cwd=r'D:\eureka_agent\cherry-studio-v1.9', timeout=240))"

# FC13
python -c "import subprocess,sys; sys.exit(subprocess.call([r'C:\Program Files\nodejs\node.exe', r'node_modules\vitest\vitest.mjs','run','--project','renderer','src/renderer/src/components/Eureka/__tests__/eurekaProjectInitCore.test.ts','src/renderer/src/components/Eureka/__tests__/eurekaProjectInitStatic.test.ts','--reporter=verbose'], cwd=r'D:\eureka_agent\cherry-studio-v1.9', timeout=280))"
```

> 说明：本次 FC11/FC12/FC14 的正式执行**未走** `test_entry_adapter.py`。理由：FC11/FC14 live 是自建隔离 harness（随机端口、临时仓、fake upstream），适配器不提供该 recipe；FC12/FC13 为通道 A 组件/主进程单测（规则允许通道 A 用 vitest/pytest，非 MDLT 取证）。全部脚本内建 deadline，单次均 <10s（TUI 9.15s、live 5.7s、pytest 3.12s、vitest ~3.5s），远低于 ≤5min；未把任何过程态写成产品红绿。

---

## 8. 产物 / 证据清单

| 路径 | 内容 |
|---|---|
| `live/live_result.json` | FC11/FC14 直连+桥 live 全部断言 |
| `live/system_excerpts.json` | 各轮 system 原文摘录（A/B/HOT-V1/V2/桥/TUI） |
| `live/console_rerun.txt` / `live/console.txt` | live 控制台 |
| `live/pytest_fc11.txt` | 57 passed |
| `live/tui_live_result.json` / `live/tui_terminal.txt` / `live/tui_console.txt` | TUI 二进制 live |
| `scripts/live_probe.py` / `scripts/tui_live.py` | 独立 live 脚本（可复算） |
| `fc12/**` | FC12 报告/脚本/证据 |
| `fc13/**` | FC13 报告/证据 |

---

## 9. task_id 台账（逐字；由拉起方捕获）

| 叶 | subagent_type | actual_agent_id（task_id） | 状态 |
|---|---|---|---|
| FC12 独立验证 | general | `ses_dcab36a04ffeqeCpZ0rorC6QPw` | completed |
| FC13 独立验证 | general | `ses_dcab3412dffeHZfcQ7XI82ewIR` | completed |
| W6-D 主线程（验证负责人） | —（主线程，非 subagent） | 缺失 / 当前不可判定 | — |

> 说明：两个叶在自身报告里写“未见 task_id”是因为它们未再派生 subagent；其真实 `task_id` 由**拉起方（主线程）**从 `task` 工具返回结果捕获并逐字登记于上表（符合 rules-7-a §二/§四）。

---

## 10. 给主线程的简短结论

- **PASS**：FC11（工程仓穿透，含真核/真桥 live）、FC12（初始化核心 + 防破坏红先证）、FC14（直连/桥/真实 TUI 三面热加载 + 会话连续）。
- **BLOCKED**：FC13 通道 B（UI 注入）——无可安全注入 dev 实例；通道 A 11/11 + 红先证已 PASS。FC13 不得宣称闭合。
- **需修/需补**：① 在有可注入 dev 实例时补 FC13 UI 注入（点 eureka→无 `.eureka`→弹框→批准→落盘；已有→不弹）；② 评估 `prompt_assembly._resolve_with_fallback` 的 workspace-first 是否要改为治理正本 app-first（`prompt_assembly.py:64-72`）；③ 若读面需展示工程仓根，`creation_frame` 未顶层带 `workspace_root`（可另取 `session.created.data`）。
- 无 FAIL；无产品红。
