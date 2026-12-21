# F21 R17 lane J1 证据汇总：UI 活动状态（暂停/停止位）解除改挂「核回合完成」

> 执行 = 2026-10-11 23:13–23:5x · 变更档 = `.trae/documents/20261011_模块8_R17活动解除挂核回合完成.md` · 全链路 node 经 Python subprocess、无窗（`creationflags=0x08000000`）、单跑 ≤290s（§4.16）。
> 纪律：**未启/未杀 dev/核/桥**（live 验证留 R17 收口批）；只读取证 + 本 lane 单文件修复 + 测试资产。

## 一、定位（“当前解除条件”钉死 + n4 复核证据链）

| # | 项 | 文件:行 | 结论 |
|---|---|---|---|
| ① | **当前解除条件** | `AgentSessionInputbar.tsx:626-627`（改前）`isLoading={canAbort \|\| delegatedRunning}` | 暂停/停止位（`svg.lucide-circle-pause`，渲染于 `InputbarCore.tsx:623-624`）由两分量复合 |
| ② | 主回合分量 `canAbort` | 同文件 :377-378 | `isTopicRunning(loading) && streamingAskIds.length > 0` |
| ③ | 活动消息集 `streamingAskIds` | 同文件 :356-375 | `isActiveMessageStatus`（processing/pending ⇒ active） |
| ④ | **治理委派分量 `delegatedRunning`** | 同文件 :386-392（改前） | `runningChildIds`（registry 投影）/ `isActiveBlockStatus` 回退 |
| ⑤ | 委派链收敛点 | `subagentCallbacks.ts:566-599` | `subagent-finish` 帧 ⇒ block DONE ⇒ registry 结算 |
| ⑥ | 核回合完成链（口径源） | `EurekaAgentService.ts:1905-1920`（isTurnComplete） / `:1442-1482`（R15BC reconcile） | `finish !== 'tool-calls'` 终端枚举 |

**n4 复核证据链（本 lane 只读重放，产出见 §五）**：

1. **核真值**（`evidence_kernel_timeline.txt`，opencode-dev.db 只读）：主会话末条 assistant `finish='stop'` **te_rel=+13.07s**；此前各步均 `tool-calls`（R15BC 口径自洽）。治理 S2:步1 核侧完成 +20.27s；S2:步2 +74.10s。
2. **主回合流收口**（`evidence_devlog_turn_window.txt`，CherryStudioDev 日志 JSONL）：「Eureka stream finished」20:39:51（rel +12.3s±）；其前 step.ended 事件帧全数投递。
3. **DOM 活动位**（`evidence_n4_timeline.txt`，n4 事件流重放）：+13.29s 回合合并、+13.50s 最终文本尾帧全显；**+13.5s→+25.6s 无任何 msg/block/text 事件且 pause=1**；+25.666s 委派卡文案收敛（`block_header` "Homura（锚点已写入 S2:步1…）"）→ **+25.667s pause 1→0**。
4. **turn poll**（`evidence_n4_turnpoll.txt`）：pause=1 持续至 20:40:03（elapsed 24s），20:40:04（elapsed 26s）pause=0 spin=0（spin=7 = 恰 1 个 antd Spin = DelegatedRunningBar）。

⇒ 绑定分量 = **④ 治理委派链**（非核回合完成）；解除时刻与委派卡收敛同刻、与核回合完成错位 **12.6s**（n4 REPORT 数字复现）。

## 二、修复（单点最小改动）

```diff
- isLoading={canAbort || delegatedRunning}
+ isLoading={canAbort}
```

- 解除条件改挂**核回合完成**：`canAbort` = 主回合流式生命周期（消息 processing → success 由主进程 finish 帧驱动；该帧在核回合终态事件发射：`step.ended finish≠'tool-calls'` / `step.failed` / `session.status idle`）——**与 R15BC `reconcileTurnState`「末条消息 finish」终端枚举同源，不新增第二判据（防双口径分叉）**；R14A「核 busy ⇒ 不结算」前置原样保留（零触碰）。
- `delegatedRunning` 局部变量删除；`runningChildIds` 保留（仅服务 `abortAgentSession` 的「停止全停」子会话枚举）；删除随之无用的 `isActiveBlockStatus` 导入。
- 治理卡更新路径零触碰（`subagentCallbacks` / `SubagentBlock` / `DelegatedRunningBar` / registry）——卡片仍实时独立更新。
- 原 O-3 语义（2026-08-24 停止钮保持在场）以〔原文保真〕引文形式登记于代码注释 + 变更档（非静默删除）。

改动文件：`AgentSessionInputbar.tsx`（`0572F4B2…EC2E0`）· `vitest.config.ts`（include 登记，`73065289…866C50`，与 D5 lane 登记共存）。

## 三、红先证（两跑制）

| 跑 | 文件 | 结果 | 红锚 |
|---|---|---|---|
| **RED（预修代码）** | `out/red_prefix_j1.txt` | **3 failed / 2 passed**（5 例） | J1-1 核心红锚 `expected 'true' to be 'false'`（delegatedRunning 保持暂停位）；J1-3（error 边界）、J1-5（abort 边界）同型红 |
| **GREEN（修后）** | `out/green_j1.txt` | **5 passed / 0 failed** | — |

- 判据非恒真对照：J1-2（主回合活动 ⇒ 在场 `true`）两跑恒过 + 案内嵌反事实红锚（翻转断言 ⇒ AssertionError）通过。
- 器械自检（每案前置断言）：InputbarCore 桩 `data-has-pause='true'`（onPause 接线）+ 委派块/运行集夹具非空 + `useRunningChildSessions` 桩被消费（观测动作发生）+ isLoading 桩捕获非 null。
- 新套件：`AgentSessionInputbar.r17j1.test.tsx`（`3641D8D8…2AD2EF`；5 例：核心红锚 / 正例对照 / error 边界 / 无委派基线 / abort 边界）。

## 四、回归与 typecheck

| 批 | 套件 | 结果 | 说明 |
|---|---|---|---|
| thunk 族（jsdom `renderer`） | `store/thunk/__tests__` 全目录（14 文件 76 例） | **73 passed / 3 skipped / 0 failed**（`out/reg_thunk_after.txt`） | messageThunk.r12b/r14a/f17r4/w9send + setupChannelStream + burstReveal 等 |
| 渲染相邻（renderer-browser） | AgentChat(32) / AgentSessionMessages.r14e(6) / R14ESubagentRunning(5) / Sessions.r14e(2) / **J1 新套件(5)** | **全绿**（`out/reg_browser_after.txt`） | — |
| 既有红（非本 lane 目标） | f19e5（R2C）×1 | AFTER = BEFORE（`out/reg_browser_before_ab.txt`） | **A/B 对称差 0**（任务已注明 R2C 为既有红） |
| 既有红（登记） | DelegationDrilldownE2E ×2 | AFTER = BEFORE（同上） | A/B 同集（该套件 mock 输入栏，与本改动无因果） |
| typecheck（web） | tsgo `tsconfig.web.json` | 第 1/2 跑各见 1 个**外部文件** in-flight 错误（D5 lane `useSessions.ts`，mtime 23:52 编辑中）→ **第 3 跑 rc=0 零错误**（`out/typecheck_web_after3.txt`） | 本 lane 文件零错误；未触碰对方文件 |

A/B 说明：BEFORE = 快照 `AgentSessionInputbar.tsx.before` 换入跑（`reg_browser_before_ab.txt`），跑毕已还原 AFTER（SHA256 校验一致）。

## 五、证据文件

| 文件 | 内容 |
|---|---|
| `out/red_prefix_j1.txt` / `out/green_j1.txt` | 红先证两跑日志 |
| `out/reg_thunk_after.txt` / `out/reg_browser_after.txt` / `out/reg_browser_before_ab.txt` | 回归日志（A/B） |
| `out/typecheck_web_after*.txt` | typecheck 三跑（终跑 rc=0） |
| `out/evidence_kernel_timeline.txt` | 核 DB 主/治理会话时间线（R15BC 口径复核） |
| `out/evidence_n4_timeline.txt` | n4 事件流重放（activity/block 时间轴） |
| `out/evidence_n4_turnpoll.txt` | n4 turn poll（pause=1→0 与 asst 状态） |
| `out/evidence_devlog_turn_window.txt` | dev 日志 20:39:38–20:40:08（主进程回合面） |
| `snapshots_before/` · `snapshots_after/` · `out/SHA256_FINAL.txt` | 改前/改后快照与 SHA256 |
| `scripts/` | 复跑入口：`run_vitest_j1.py` / `run_typecheck_j1.py` / 证据提取脚本 |

**复跑**：

```powershell
python test_reports/f21/r17/j1/scripts/run_vitest_j1.py renderer-browser test_reports/f21/r17/j1/out/replay.txt AgentSessionInputbar.r17j1
python test_reports/f21/r17/j1/scripts/run_vitest_j1.py renderer test_reports/f21/r17/j1/out/replay_thunk.txt store/thunk/__tests__
python test_reports/f21/r17/j1/scripts/run_typecheck_j1.py test_reports/f21/r17/j1/out/replay_tc.txt
```

## 六、未闭合 / 登记（如实）

1. **通道 B（MDLT live）未跑**：dev 全停、禁自行启动（任务约束；R17 收口批统一 live 验证）——本批以 R16 n4 实证链定向 + 通道 A 红先证两跑收口。
2. **停止入口可达性边界（裁决方向登记）**：主回合结束后治理委派若仍在跑，输入栏暂停钮不再驻留（本次裁决语义）；停止路径 = ①主回合期间点击全停 ②`DelegatedRunningBar` 下钻 → 子会话视图头部停止钮。如收口批认为需保留主 idle 期的「补停」入口，建议另立增量（不改本语义）。
3. **f19e5 R2C / DelegationDrilldownE2E ×2 = 既有红**（A/B 已证与本批无因果）。
4. **`kernelTruth.ts classifyKernelTraces`「any assistant completed」型判据**为 R15BC 口径变更后的**既有**渲染侧残留（busy 前置遮蔽下未见实证血案）——本批零触碰、如实登记，建议另案对账。
5. **D5 lane `useSessions.ts` in-flight typecheck 现象**：typecheck 第 1/2 跑捕捉到其编辑中瞬时错误，第 3 跑随其完稿归零；本 lane 未触碰对方文件（仅现象登记）。
