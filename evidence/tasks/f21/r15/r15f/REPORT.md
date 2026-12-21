# F21 R15 修复批 Lane R15F：渲染层两链修复（F 案链①+链②）+ C 案渲染侧 — 证据与结论

> Lane = R15F；变更档 = `.trae/documents/20261011_模块8_R15F_渲染层两链修复.md`；人类批准开工（「批准。并行开工」）。
> 运行纪律：renderer-browser（组件）/ renderer-jsdom（纯函数/数据源）；node.exe 经 Python subprocess（无窗 `creationflags=0x08000000`）；单跑 ≤290s（§4.16）；未重启 dev、未杀任何进程。

## 一、修复点（file:line，最终态）

| # | 案 | 修复 | 落点 |
|---|---|---|---|
| 1 | F 链① 白名单扩面 | `isNewActivityStart` 增补 `tool-call`（新块创建类帧；重入后工具段不再被丢弃；文本 delta 仍不放行 = E40 恒等） | `sessionFlowIdempotency.ts:44-55` |
| 2 | F 链① 重入自愈 | 子会话只读视图挂载时若 `exchangeGuard.isComplete` 且核侧 busy（既有 IPC `getGovernanceChildStatus(child, parentActor)`）⇒ `guard.reset`（点开即恢复演出；失败关闭；单发无轮询；reset 前重验 guard） | `AgentSessionMessages.tsx:365-401`（调用 `:521`） |
| 3 | F 链② 按块 createdAt 归并 | `mergeRun` 全块按「块 createdAt（`blockEntities` 查找）→ 缺失回退承载消息 createdAt → 同键保片段内原序」稳定排序；无时间源退化为原拼接序；逻辑等值 ⇒ 输出引用复用 | `turnCoalesce.ts:52-108`（排序 `:68`）、组件传表 `AgentSessionMessages.tsx:170` |
| 4 | F 链② 覆盖碎片剥离 | keptLocal 中「round 已覆盖」的 assistant 碎片整条剥离（最新块时刻 ≤ 同回合 round 块时间上界；SUBAGENT/缺实体/无时间/无 round 一律 fail-open 保留） | `AgentMessageDataSource.ts:544-586` |
| 5 | C 渲染侧 冻结写 | keptLocal 剥离改不可变构造 `{...local, blocks: filtered}`（修 `:523` 原位赋值 TypeError → reconcile degraded 吞并） | `AgentMessageDataSource.ts:600` |
| 6 | C 渲染侧 重挂载强拉回补 | 卸载时有活动流（`streamCtrlRef`/`streamActiveRef`）⇒ `markFrameGapSuspect`；mount sync 条件增补疑云 ⇒ 核快照强拉（拉取前清；恰好一次） | `sessionFlowIdempotency.ts:158-187`、`AgentSessionMessages.tsx:213/223/550` |
| — | 测试设施 | vitest browser include 登记新用例（单行追加） | `vitest.config.ts:265-267` |

## 二、红先证（两跑制：预修红 → 修后绿）

| 判据 | 预修红（证据） | 修后绿（证据） |
|---|---|---|
| C1 tool-call 收口后必须解冻 | `red_pre_browser_r15f.txt`：`expected 1 to be 2` | `green_browser_r15f.txt` 4/4 |
| C2 核 busy 重入 ⇒ guard.reset ⇒ 续流回流 | `red_pre_browser_r15f.txt`：probe 调用 0 / 冻结 | 同上 |
| C3 核已终态 ⇒ 保持收口（防过修） | 同上（探针缺席） | 同上（不得误复位断言绿） |
| C4 离开有活动流 ⇒ 重挂载强拉一次（+无循环护栏） | `red_pre_browser_r15f.txt`：`expected 1 to be 2` | 同上（恰一次 = 2；无活动离开不重拉） |
| C5 碎片块按块时间归位 | `red_pre_jsdom_r15f.txt`：`['r1','r2','o1','o2']` vs 期望 `['r1','o1','o2','r2']` | `green_jsdom_r15f.txt` 9/9 |
| C6 同刻保片段内原序 / C7 无时间源退化 | （防过修钉，恒真方向） | 同上 |
| C8 覆盖碎片剥离 | `red_pre_jsdom_r15f.txt`：`['H1','L1']` vs `['H1']` | 同上（剥离日志 `fragment covered by history round`） |
| C9/C10 领先覆盖/SUBAGENT 保留（fail-open） | —（防过修钉） | 同上 |
| C11 冻结写不可变构造 | `red_pre_jsdom_r15f.txt`：`expected undefined to be defined`（TypeError 降级吞并） | 同上（L1.blocks=['k-keep'] 且原冻结对象未动） |
| C12 map 命中/未命中原语义 | —（回归钉） | 同上 |
| C5b/C8b 引用复用（逻辑等值） | `red_pre_jsdom_r15f.txt`：reorder 不生效 | 同上（重组序重建、同序复用引用） |

**RED 反事实**：C3（核终态不断言复位）、C7（无时间源退化保序）、C9/C10/C12（fail-open 保留）、C4 后半（无活动离开不重拉）——判据非恒真。

## 三、回归面（全绿；浏览器 + jsdom）

| 套件 | 数字 | 证据 |
|---|---|---|
| f19e4（视图切换不 markComplete 保流；5/5） | ✅ | `final_browser_r15f_f19e4_sb5.txt` |
| sb5Idempotency E39/E40（3/3） | ✅ | 同上 |
| r15f browser（4/4） | ✅ | 同上 |
| f19e5（6/7，R2C = **既有红**，见 §五-1） | 与基线恒同 | `reg_browser_core.txt` |
| r14e（6/6）、snapshotLoop（6/6，GetHistory ≤2/topic） | ✅ | `reg_browser_core.txt` / `reg_browser_loop_stick_paging.txt` |
| f21r14cStick（2/2）、historyPaging（5/5） | ✅ | `reg_browser_loop_stick_paging.txt` |
| AgentChat（32/32） | ✅ | `reg_browser_agentchat_e2e.txt` |
| DelegationDrilldownE2E（2 failed） | **既有红**（消融对照同 2 败） | 同上 + `ablation_e2e_coalesce_bypass.txt` |
| turnCoalesce.r13d（7/7）、r15f（4/4） | ✅ | `final_jsdom_r15f_f19e4_ds.txt` |
| AgentMessageDataSource f19e4（5/5）/f19r1（7/7）/threeValue（6/6）/r15f（5/5） | ✅ | `final_jsdom_r15f_f19e4_ds.txt` / `reg_jsdom_core.txt` |
| r13d 组件级（3/3）、e19Banner（3/3） | ✅ | `reg_jsdom_core.txt` |
| messageThunk r14a / r12b / f17r4（16P + 2skip） | ✅ | `reg_jsdom_thunk.txt` |
| typecheck:web（tsgo） | **exit=0** | `typecheck_web_r15f.txt` |

**消融对照（既有红归因）**：R2C —— 临时旁路 `coalesceTurnFragments`（`ablation_backup.txt` 留原文，跑后按字节还原并 SHA256 复核 = `AD80FF5D…`）⇒ f19e5 **7/7 全绿**（`ablation_r2c_coalesce_bypass.txt`）⇒ R2C 由 R13D 合并（合并体 id = 首片段 `a-empty`）所致，**非本批引入**；E2E 2 败在旁路下同型恒败 ⇒ 亦非本批。

## 四、与主进程 dirty 信号的对接状态（待对接点）

- 本次实现 = **渲染侧自洽通路**：卸载时有活动流 ⇒ `markFrameGapSuspect` ⇒ 重挂载 mount sync 与 `dirty` 等价地强拉核快照（C4 机测：恰一次）。
- **待对接**：主进程 SessionStreamBus「丢帧即置 dirty + 可查丢弃范围」接口（另一 lane）落地后：① `isSessionDirty().dirty === true` 已覆盖同形（无需渲染侧改动）；② 若其暴露丢弃范围，渲染侧沿用 `dirty===true` 触发即可，本疑云标记按其覆盖面评估收窄/淘汰（已登记于 `sessionFlowIdempotency.ts:158-169` 注释与变更档 §2.3-2）。

## 五、未闭合项（如实登记）

1. **f19e5 R2C = 既有红（非本批）**：属 R13D 合并语义（id 锚 = 首片段）与该测试「空泡消息 id 精确断言」的冲突；消融对照已证。解决方向（改测试 id 断言 vs 改合并 id 锚）属 R13D 契约决策面，交主线程/相应 lane。
2. **嵌套子会话「未卸载即自冻结」变体（m5 §1.5-4）**：`messageThunk.ts:3235`（R12 补产流自收口 `armReplaySettle`）在「有孙辈运行」窗口仍可置 guard 收口；本批未改（白名单补 `tool-call` 已部分缓解：工具段可解冻；文本续流段仍冻结至下一 start）。是否改为「自收口前核真值核对」待批次裁决。
3. **自愈探针覆盖域**：`getGovernanceChildStatus` 对「治理 registry 已登记且无 actor 传递」的 child 返回 fail-closed `!ok`（本实现以 SUBAGENT 块 `parentSessionId` 供 actor，缺失即保持收口）——治理类子会话在 parentSessionId 缺失存量块场景仍可能不解冻（fail-open 兜底 = 下一起段帧）。
4. **m3 机制（MDLT-RC）本 lane 未跑 live**（渲染修复的活体复验面）；建议 R15 合流收口时以 m3_run.py 对主/子会话复跑一轮作通道 B 证据。
5. **live 打包效应**：C 案主进程侧（丢帧置 dirty）由另一 lane 落地，本 lane 只保证渲染侧消费面就绪，两端联调需在主进程变更可见后补一次端到端验证。

## 六、证据索引（本目录）

| 类别 | 文件 |
|---|---|
| 运行器 | `run_vitest.py` |
| 基线 | `baseline_browser_e4_sb5_e5.txt`、`baseline_jsdom_ds_coalesce.txt`、`baseline_browser_r13d_r14e_loop.txt`、`baseline_jsdom_r13d_component.txt`、`baseline_jsdom_thsentinels.txt`、`baseline_browser_stick_paging.txt` |
| 红先证 | `red_pre_browser_r15f.txt`、`red_pre_jsdom_r15f.txt` |
| 修后绿 | `green_browser_r15f.txt`、`green_jsdom_r15f.txt`、`final_browser_r15f_f19e4_sb5.txt`、`final_jsdom_r15f_f19e4_ds.txt` |
| 回归 | `reg_browser_core.txt`、`reg_jsdom_core.txt`、`reg_browser_loop_stick_paging.txt`、`reg_jsdom_thunk.txt`、`reg_browser_agentchat_e2e.txt` |
| 消融对照 | `ablation_r2c_coalesce_bypass.txt`、`ablation_e2e_coalesce_bypass.txt`、`ablation_backup.txt`、`restore_verify_browser.txt` |
| 类型检查 | `typecheck_web_r15f.txt` |
| 终态指纹 | `final_sha256.txt` |
| 附加 | `jsdom_probe_r15f_component.txt`（新组件用例在 jsdom project 亦 4/4，无挂起——全量 jsdom 跑批安全） |
