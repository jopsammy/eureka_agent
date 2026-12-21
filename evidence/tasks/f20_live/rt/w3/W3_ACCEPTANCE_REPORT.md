# F20 修复批 Wave 3 —— 离线全量验收报告

- **验收执行体**：Wave 3 离线全量验收 subagent（popper-sword-coding 对账收口模式）
- **时间**：2026-10-12（全部命令 17:29–17:4x 段）
- **约束遵守**：零 live / 零进程重启 / 不碰 dev（无 kernel/bridge/dev 实例操作）；node.exe 全部经 Python subprocess（`run_w3.py`，无窗 `creationflags=0x08000000`，单跑 deadline 290s ≤5min，§4.16/v32）；写面 = 本目录（w3）——唯一例外 = vitest browser 失败例自动落盘的 `__screenshots__`（运行器副作用，Wave 2 先例同路径）；资源门检查通过（spawn 前 FreeMB≈11,645 ≥ 6144）。
- **嵌套子**：0 个（未拉起；全程本会话内联执行，≤1 层授权未使用）。

## 一、三轨新套件全绿并排（通道 A 复验）

| # | 轨 | 套件（project） | 预期 | 实测 | 结论 | 证据 |
|---|---|---|---|---|---|---|
| G1 | M（主进程 D1+D2-main） | `EurekaAgentService.d4runningstate.test.ts`（main） | 13/13 | **13 passed（13），rc=0，1.15s** | ✅ 达成 | `G1_main_d4runningstate.txt` |
| G2 | R（渲染 D2 信封+D3+SG） | `messageThunk.f20rt.test.ts`（renderer/jsdom） | 8/8 | **8 passed（8），rc=0** | ✅ 达成 | `G2_jsdom_messageThunk_f20rt.txt` |
| G3 | T-A（渲染 D4 组件） | `AgentSessionMessages.d4fastswitch.test.tsx`（renderer-browser） | 3/3 | **3 passed（3），rc=0** | ✅ 达成（A3/A6 首次全量 GREEN 取证） | `G3_browser_d4fastswitch.txt` |
| G4 | T-B（渲染 D4 投影） | `AgentSessionInputbar.d4canAbort.test.tsx`（renderer-browser） | 4/4 | **1 failed / 3 passed（4），rc=1** | ❌ **A4-F1 稳定红（2/2 复跑同签名）= 残余项② 预登记分支**（见 §四） | `G4_browser_d4canAbort.txt` + `G4b_browser_d4canAbort_rerun.txt` |

G1 环境注：STDERR 含 `[portSpectrum] bridge sidecar 缺席 → 回退谱期望口（显式 WARN）` = 离线预期遥测，非失败。

## 二、定向回归（零新增红判定）

| # | 通道（project） | 范围 | 实测 | 对照基线（Track M/R 留证） | 结论 |
|---|---|---|---|---|---|
| REG1 | main | `src/main/services/agents` 全部 `__tests__`（database/services/builtin/channels/adapters/cherryclaw/security） | **67 files / 635 tests 全绿，rc=0** | M 轨回归子集基线 8 files/108 全绿（⊂ 本次范围）；vitest 配置注记全 main 稳态 899 passed/8 skipped | ✅ 零新增红 |
| REG2 | renderer（jsdom） | `store/thunk/__tests__` 全目录 | **15 files / 81 passed + 3 skipped（84），rc=0** | R 轨基线 15 files / 83 passed + 3 skipped（86）；差 −2 = `messageThunk.f20rt` 由红期 10 例**定稿为 8 例**（任务口径 8/8，G2 证），非缺跑 | ✅ 零新增红（数字差可解释） |
| REG3 | renderer-browser | AgentSessionMessages/AgentSessionInputbar 全族（include 清单内 13 文件） | **13 files / 1 failed + 58 passed（59）** | R 轨基线 browser_asm 8 files/40 全绿（⊂ 本次范围，本次同绿）；新增面 = historyPaging/f21r14cStick/r17j1/d4fastswitch/d4canAbort | ✅ 族内零新增红（唯一红 = A4-F1 已知项，见 §四） |
| REG4 | renderer（jsdom） | 组件族 jsdom 安全面（e19Banner/r13d）+ DataSource 套件（4 文件） | **6 files / 29 passed，rc=0** | R 轨 green_run3（DataSource 4 文件绿）+ wide_jsdom（e19Banner/r13d 绿） | ✅ 零新增红 |

## 三、typecheck 双侧（tsgo）

| 侧 | 命令 | 结果 |
|---|---|---|
| node | `tsgo --noEmit -p tsconfig.node.json --composite false` | **EXIT=0**（`TYPE_node.txt`） |
| web | `tsgo --noEmit -p tsconfig.web.json --composite false` | **EXIT=0**（`TYPE_web.txt`） |

## 四、红绿对照并排表结论 + A4-F1 红归因

**并排表** → `redgreen_side_by_side.md`（每锚一行：改前/改后/反事实锚状态；M 轨 8 红锚全转绿、R 轨 6 红锚全转绿〔D2r-a 移组件层由 A3 承接〕、T 轨 A3/A6 转绿）。

**A4-F1 稳定红（唯一未绿锚）——性质 = 测试资产预登记的「恢复落点与断言面错配」分支（变更档《20261012_模块8_F20RT测试资产批.md》残余项②），非本批产品修复的回归**：

- 红归因三件套齐备（见并排表内 yaml）：①缺陷栈 = D2 恢复写实现于 `AgentSessionMessages.tsx:216-234`（mount 链）而测试 :329 仅渲染 `<AgentSessionInputbar>`（独立面）⇒ 恢复写在本测试 store 永不发生；②无异常日志、`getKernelRunningStateCalls` 恒 0（恢复链未启动）；③洗写终态 loading=false + 2s 窗 20 拍走满 data-loading="false" 不变（G4/G4b 两次逐字一致 = 确定性红）。
- 排除「产品修复未生效」解释的同链证据：A3/A6（同一 D2 恢复链的 Messages 面）G3 全绿；M/R 轨 G1/G2 全绿。
- 器械自检（§4.13）全过：DOM 锚命中 / I7 初始投影 = 夹具预期（真桥读真 store）/ F2/F3 翻转锚在场 / 复跑 2/2 同签名。
- **处置（按预登记口径，不留假绿）**：本批无权改断言面或产品码（写面仅 w3）；升级主线程 → 修复批二选一决策：改写 A4-F1 断言面（挂 Messages 同渲染树）或将 D2 恢复升为 store 级写（Inputbar 独立面可见）。

## 五、一致性抽查（读码核验三点）

| # | 检查点 | 结果 | 证据 |
|---|---|---|---|
| ① | preload 暴露名 vs 渲染层调用名 | ✅ 逐字一致：`preload/index.ts:783` 于 `:741 agentSessionStream` 下暴露 `getKernelRunningState`（签名 `{running, kernelSessionId?, source}`）；渲染层调用 `AgentSessionMessages.tsx:218` `window.api.agentSessionStream.getKernelRunningState(sessionId)` | grep 全仓无第二拼写 |
| ② | IPC 通道常量两侧同字符串 | ✅ 主进程 `sessionStreamIpc.ts:27` 常量 `AGENT_SESSION_STREAM_GET_KERNEL_RUNNING_STATE = 'agent-session-stream:get-kernel-running-state'` **且 :172 实际用于 `ipcMain.handle`**（防空定义假匹配）；preload `:786` `invoke('agent-session-stream:get-kernel-running-state')` —— 两字符串逐字节一致 | grep 全仓仅此两处 |
| ③ | D3 三守卫点全走 `guardedClearTopicLoading` | ✅ 三点（守卫块注 `messageThunk.ts:312` 自定义范围）：finishTopicLoading `:132` / 快照 REPLACE 后 finally `:1933`+`:1935` / channel adapter finally `:3407` —— 全部经守卫原语（`:318`），三点处无裸 `setTopicLoading(false)` | 逐点读码 |

**③ 附带观察（如实登记，非违规判定）**：范围外仍存 4 处裸 `setTopicLoading({topicId, loading:false})`——`:262`（= 守卫原语内部 `doClearTopicLoading`，合法本体）、`:1543`（直发路径 `fetchAndProcessAgentResponseImpl` 收口 finally）、`:1740`（同链错误保险 finally）、`:2768`（`loadTopicMessagesThunk` 普通主题加载 finally）。均在 D3 声明的三点范围之外；R 轨 D3 测试只钉三点且全绿。建议修复批确认 `:1543`（发送链可达）是否需纳入守卫面——本批仅登记，不判违规。

## 六、异常与观察汇总（如实）

1. **A4-F1 稳定红**（§四）——残余项② 预登记分支，待主线程决策。
2. REG2 数字 −2（86→84）= f20rt 定稿 8 例形态变迁，非缺跑（G2 独立证 8/8）。
3. `:1543/:1740/:2768` 裸清点观察（§五③）。
4. vitest 失败例自动截图落 `cherry-studio-v1.9/.../__tests__/__screenshots__/`（运行器副作用，Wave 2 同例）。
5. 无其他新增红；无崩溃/超时/无窗违规（全部单跑 ≤30s 级，deadline 290s 未触顶）。

## 七、证据清单（本目录）

`run_w3.py`（跑批器）｜`G1_main_d4runningstate.txt`｜`G2_jsdom_messageThunk_f20rt.txt`｜`G3_browser_d4fastswitch.txt`｜`G4_browser_d4canAbort.txt`｜`G4b_browser_d4canAbort_rerun.txt`｜`REG1_main_agents_dir.txt`｜`REG2_jsdom_thunk_dir.txt`｜`REG3_browser_asm_family.txt`｜`REG4_jsdom_family_datasource.txt`｜`TYPE_node.txt`｜`TYPE_web.txt`｜`redgreen_side_by_side.md`｜本报告。

## 八、身份登记（rules-7）

- **本 subagent task_id**：主线程 task 工具返回值，本会话内不可自见——请主线程以调度记录回填台账（第二落点 = 本报告）。
- **嵌套子**：0（未拉起）。
- 台账回填义务：因写面限定 w3，`.trae/documents/` 台账回填由主线程承接。
