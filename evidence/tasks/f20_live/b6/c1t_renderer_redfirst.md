# F20 B6-2b · C1-T 渲染层红先证与两跑制证据（2026-10-07）

> 范围：C1 渲染实施批（C1-1 / C1-1b / C1-1c / C1-1d / C1-2）——半终止态 intent + 投影 + 组头计数统一 + 确证级收口。
> 依据：AGENTS §4.13（红先证全案强制 · 两跑制）+ 协同 MD §5.3（C1 行）/§4.1；spec §5.1 P1' v3（机判锚 `[data-subagent-stopping]` / `[data-delegation-stopping]`，MB-2 双计数器）。
> 权威 project：`renderer-browser`（真实 Chromium headless；§4.8，禁 jsdom 路线）。本机 node 经 Python subprocess 调用。

## 一、方法（两跑制）

- **RED（预实施跑 + 反事实红锚）**：实施前（组件未接线 / `delegationAbort` 未升级 / `subagentStopIntent` 的 TTL 判定临时消融）运行新用例 ⇒ 8 条断言以**真实 AssertionError** 失败（判据有区分力）；另每条判据在终版用例中**内联反事实红锚**（故意断言错误期望 → 捕获 AssertionError 并 console 留痕，防判据恒真）。
- **GREEN（后跑）**：实施完成后同命令重跑 ⇒ 24/24 全绿；反事实 AssertionError 留痕仍在原始输出中可见。
- 原始输出与复算命令全部落盘（见 §五 工件表）。

## 二、RED 跑（预实施，8 failed / 16 passed）

命令（cwd = `d:\eureka_agent\cherry-studio-v1.9`）：

```powershell
python -c "import subprocess,sys; r=subprocess.run(['node','node_modules/vitest/vitest.mjs','run','--project','renderer-browser','F20B6C1StopIntent','DelegationAbortBadge']); sys.exit(r.returncode)"
```

原始输出：`test_reports/f20_live/b6/c1t_red_pre.txt`（23,818 B）。

| # | 用例 | RED AssertionError（原始输出摘录） |
|---|---|---|
| J1 | A2 TTL 30s 越界失效（消融态） | `红锚：TTL 越界反事实断言必须抛出 AssertionError: expected undefined to be an instance of Error` |
| J2 | B1 SubagentBlock 半终止态投影 | `Unable to find an element with the text: message.subagent.stopping` |
| J3 | C1-1d C2 半终止双计数器 | `点击瞬间「N 运行中」归零: expected '3' to be '0' // Object.is equality` |
| J4 | C1-1d C3 UNKNOWN 口径统一 | `UNKNOWN 不计运行: expected '1' to be '0' // Object.is equality` |
| J5 | C1-2 C1 确证级终态写入 | `expected { failureReason: 'human_aborted' } to match object { status: 'failed', … }` |
| J6 | C1-2 C3 unknown 轮询确证 | `unknown ⇒ 1c 轮询核真相腿: expected "spy" to be called 1 times, but got 0 times` |
| J7 | C1-2 C4 轮询上限不写（T-13） | `expected "spy" to be called undefined times, but got 0 times`（`STOP_CONFIRM_POLL_MAX_ATTEMPTS` 未导出 ⇒ 修复后为 10） |
| J8 | C1-2 C5 确证清 intent | `expected true to be false // Object.is equality` |

## 三、GREEN 跑（后跑，24/24）

同命令重跑 ⇒ `Test Files 2 passed (2) / Tests 24 passed (24)`；原始输出 `c1t_green_post.txt`。反事实红锚留痕（GREEN 原始输出内可见，判据非恒真）：

```
[C1-T 红锚] A1 反事实 AssertionError: expected false to be true // Object.is equality
[C1-T 红锚] A2 反事实 AssertionError: expected false to be true // Object.is equality
[C1-T 红锚] B2 反事实 AssertionError: expected null not to be null
[C1-T 红锚] C1 反事实 AssertionError: expected null not to be null
```

## 四、回归与静态检查

| 项 | 数字 | 判定 | 证据 |
|---|---|---|---|
| `renderer-browser` 全量 | **45 文件：42 passed / 3 failed；306 测试：304 passed / 2 failed** | 3 个失败文件全部为**既有登记项**（非本批因果） | `c1t_browser_full.txt` |
| ├ AgentChat.test.tsx | collect 失败 `Cannot access 'MermaidPreview' before initialization` | **pre-existing 环境级不可导入（TDZ）**——F19 E4 / F17R4 已登记「改前基线同签名」 | `c1t_agentchat_solo.txt`（单独跑同签名复现） |
| ├ IdePanel.test.tsx | `[data-testid="ide-panel-diff-empty"]` 缺席 | **R8 批已登记基线红**（「基线 5 项（AgentChat collect / IdePanel / …）」；导入图与本批不相交） | `20261007_模块0_R8多开自迭代体验与资源优化.md` §数字链 |
| └ IdePanelBatch3.test.tsx | terminal E6 回显断言 | **R8 批已登记「新增 1 红 IdePanelBatch3·E6」**（注：「非本批因果，归在飞支线」——与本批导入图不相交） | 同上 + `c1t_idepanel_solo.txt` |
| `tsgo --noEmit -p tsconfig.web.json` | EXIT 0（零错误） | 通过 | `c1t_tsgo_web.txt` |
| oxlint（本批 8 个改动文件，`--deny-warnings`） | 0 warnings / 0 errors | 通过 | `c1t_oxlint.txt` |

> 归因说明（防误判）：本批改动文件（store/intent、Inputbar、AgentChat、SubagentBlock、DelegationGroup、delegationAbort、i18n、两测试文件）与 IdePanel/IdePanelBatch3 的导入图（`@ide-panel` / u6Signal / U6SignalPresenter）**不相交**；AgentChat.test 的 TDZ 为既有登记环境级缺陷（同签名单独复现）。全量跑中新用例与 DelegationGroup 全系（f18a5 / NxM / ExecutionGroup）均绿。

## 五、工件表（含复算命令）

| 工件 | 路径 | SHA256（前 16） |
|---|---|---|
| RED 预实施原始输出 | `test_reports/f20_live/b6/c1t_red_pre.txt` | `B8E6F0F647980A9C…` |
| GREEN 后跑原始输出 | `test_reports/f20_live/b6/c1t_green_post.txt` | `17F9EB8D6271B5F8…` |
| renderer-browser 全量原始输出 | `test_reports/f20_live/b6/c1t_browser_full.txt` | `03A6012B06146075…` |
| tsgo web 输出 | `test_reports/f20_live/b6/c1t_tsgo_web.txt` | `7EB70257593DA06F…` |
| oxlint 输出 | `test_reports/f20_live/b6/c1t_oxlint.txt` | `2BE632953F8EE3FC…` |
| AgentChat 单独复跑（TDZ 归因） | `test_reports/f20_live/b6/c1t_agentchat_solo.txt` | `B82D14F2F8BB8F99…` |
| IdePanel 两文件单独复跑 | `test_reports/f20_live/b6/c1t_idepanel_solo.txt` | `7A1C02C36348FD95…` |

复算命令（幂等；均以 `d:\eureka_agent\cherry-studio-v1.9` 为 cwd，经 Python subprocess 调 node）：

```powershell
# 定向两跑
python -c "import subprocess,sys; r=subprocess.run(['node','node_modules/vitest/vitest.mjs','run','--project','renderer-browser','F20B6C1StopIntent','DelegationAbortBadge']); sys.exit(r.returncode)"
# 全量
python -c "import subprocess,sys; r=subprocess.run(['node','node_modules/vitest/vitest.mjs','run','--project','renderer-browser']); sys.exit(r.returncode)"
# tsgo（web）
python -c "import subprocess,sys; r=subprocess.run(['node','node_modules/@typescript/native-preview/bin/tsgo.js','--noEmit','-p','tsconfig.web.json','--composite','false']); sys.exit(r.returncode)"
```

## 六、判据非恒真与器械自检

- **判据非恒真**：RED 预实施 8 条真实 AssertionError（J1~J8，§二）+ 4 条内联反事实红锚（§三 console 留痕）双证。
- **器械自检（观测动作发生性）**：组件用例含显式在场断言（`器械自检：委派组在场` / `SubagentBlock 停止分支在场`）；查询类断言锚均以 `querySelector('[data-…]')` 实测命中（B1/C2 正例命中、反例缺席），不依赖正则文本。
- **窗口标定**：本批新增唯一时间常量 = `STOP_INTENT_TTL_MS = 30_000`（标定依据：C1-2 轮询最坏窗 500ms×10=5s + 停链 ~4.3s + 15s 反查一周期 ⇒ ≥2× 余量；对齐 `RUNNING_EVIDENCE_FRESH_MS` 同族惯例）与 `STOP_CONFIRM_POLL_INTERVAL_MS=500 / MAX_ATTEMPTS=10`（协同 MD §4.1 指定）。均记入变更档。
- **遗留**：`zh-tw.json` 缺 `omittedHint`（F18 A5 期既有缺键，非本批引入；本批三语键一致——`stopping`/`groupStopping` 三语齐）。
