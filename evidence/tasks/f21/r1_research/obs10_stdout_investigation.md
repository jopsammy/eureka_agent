# F21 人类活测返工批 · obs⑩ 立项件 —— 终端 stdout 流式路径排查（「终端 stdout 未流至面板」归因）

> 调研 subagent 产出 · 2026-10-06 · popper-sword-coding 调研型使用（观测优先、假说留证、零产品改动——本件为立项排查，未执行任何修复）。
> 观察源：施工期多次观察「终端 stdout 未流至面板」（归因未定）+ F21 批 K4 探针登记（`test_reports/f21/live/k4_terminal_v2.json` marker_observation）+ 人类 R2 线索「没有正确的实例让我看到终端的显示效果」（判定同源）。
> 方法：证据勘察（file:line 逐链）→ 候选断点清单 → 便宜取证先行（静态判据 + 既有实测证据复用）→ 根因排序 + 修复草案。按六步骨架，本批止于步骤③/④（取证与注入设计），不进步骤⑤⑥。

---

## 一、stdout→终端数据流全链路图（file:line）

```
核 opencode（:4096，V1 兼容 SSE 面）
 │  message.part.updated（tool part 状态机：pending → running×N → completed/error；
 │  state.input = 入参；state.output = 输出；running 期间多次推送〔output 渐增〕）
 ▼
桥接 u0_kernel_adapter.py（V1 part → v2 风格工具事件映射 _map_tool_part）
 │  pending   → session.next.tool.called（input={} 核设计性为空）        :1093-1096
 │  running   → session.next.tool.called（input 完整；同 callID 仅首次）   :1097-1116〔D10 修复 2026-09-24〕
 │  completed → session.next.tool.success（tool+input+result=output）      :1117-1126〔D-B6-C 修复 + result 转发〕
 │  error     → session.next.tool.failed（tool+input+error）               :1127-1133
 ▼  bridge /api/event SSE（多客户端扇出，per-stream 去重）
cherry 主进程 GlobalEventStream（consume SSE → dispatch → tapListeners）
 │  GlobalEventStream.ts:245-261（consume/dispatch）、:100-107（tap，R-07）
 ▼  idePanelWiring.ts:73-78（tap → TraceAggregator，agent 名 sessions 表反查 :37-52）
TraceAggregator.handleKernelEvent（traceAggregator.ts:123-204）
 │  called+bash   → emitTerminal 开始帧（$ cmd 回显，无 chunk/exit_code）  :139-155
 │  success/failed+bash → emitTerminal 结束帧（[exit N]，无 chunk）        :159-177
 │  ★ data.result（bash 输出全文，桥接 :1125 已转发）在此分支被无视——
 │    唯一可发射 stdout 正文的时机，未使用
 │  ★ chunk 增量帧：从不发射（:17-19 设计注释自认「核事件面无 stdout 增量流，
 │    通路为未来核扩展预留」——该前提已被 D10 勘察部分推翻，见 §四 Fix-2）
 ▼  emitIdePanelPush（idePanelIpc.ts:124-129）
 │  mainWindow.webContents.send —— fire-and-forget，无环 buffer、无迟到订阅者回填
 ▼  preload（preload/index.ts:623-626，ipcRenderer.on IdePanel_TerminalEvent）
 │  ★ 订阅挂载点 = IdePanel 组件 effect（IdePanel.tsx:125-146）
 │  ★ 面板折叠 → IdePanel 整体卸载（IdePanelDock.tsx:48 {open && ...}）→ 订阅消失
 ▼  idePanelStore.addTerminalFrame（idePanelStore.ts:270-280）
 │  event_id seen-set 去重 → 200ms 批合并（:282-297）→ TERMINAL_MAX=1000 尾窗
 ▼  IdeTerminal（IdeTerminal.tsx）
    replayFrames 三态写入 xterm（:26-39 写入 / :127-145 增量消费）：
    开始帧 = `$ cmd (agent)`；chunk = 原样写入（ANSI 保真）；结束帧 = `[exit N]`
```

## 二、候选断点清单 + 取证方法

### 断点①（设计性）：聚合器从不发射 stdout 正文——chunk 帧通路未使用，`data.result` 被丢弃 【已证·静态+实测互证】

- **静态证据**：`traceAggregator.ts:159-177` success/failed 分支仅读 `input.command`（回显用）与退出码，`data.result`（bash 输出全文）无任何读取；全文件无 `chunk` 字段发射点。三态契约（schema oneOf）与渲染端 chunk 写入（`IdeTerminal.tsx:32-35`）均已就绪——**消费端在等一个从不来的生产者**。
- **实测互证**：F21 K4 探针（`k4_terminal_v2.json` marker_observation）：`$ python -c ...` + `[exit 0]` 到场、96 字符 stdout 行缺席、bufLen=5——与「开始/结束帧通路正常、chunk 通路不存在」的形态精确吻合。
- **判据（复算用）**：任何 bash 回合后，xterm buffer 中命令行与退出码行之间无输出正文行 ⟺ 本断点成立（已由 K4 复算过一次；修复后同判据转绿）。
- **归属定性**：非 bug 性断链，是**设计预留未兑现**（20260902_模块0_T14Batch2主进程落地.md:81「chunk 增量帧：当前核事件面无 stdout 增量流——通路为未来核扩展预留」）。但该前提已被后续勘察部分推翻：① 完成时输出全文已在事件面（result 字段）；② 执行期间核发多个携带 output 的 running part.updated（`u0_kernel_adapter.py:1105-1106` 注释实证），增量流在 V1 面**结构性存在**，桥接刻意只转发首个。设计书原意（20260902_模块0_IDE集成设计书_v2.md:244「stdout/stderr 输出流增量滚动」）从未落地。

### 断点②（结构性）：面板关闭窗口丢帧——订阅生命周期错位 + 主进程无回填 【已证·静态+实测互证】

- **静态证据**：订阅挂载在 `IdePanel.tsx:125-146`（组件 effect）；`IdePanelDock.tsx:48` 折叠即卸载组件（AnimatePresence exit）；`idePanelIpc.ts:124-129` 推送为 fire-and-forget（对照：fs-event/gate 均有轮询或首拉兜底，terminal/trace 无）。⇒ **面板关闭期间发生的 bash 帧，重开后不可见**（store 只回放「开面板期间收到过的帧」）。
- **实测互证**：K4 18:22 二次注入「面板在注入窗口被关闭（panel_present=false 实测）⇒ 该次终端观察结构性无效」。
- **取证脚本（复现用，未执行）**：CDP 9333 连 dev → 关面板 → 提示词注入触发 bash → 等回合完成 → 开面板 → 断言 xterm buffer 无该命令行（红）——即断点②独立复现（与断点①解耦：断点②下连开始帧都没有）。

### 断点③（前史·已修）：D-B6-C 桥接 tool 帧断链 / D10 开始帧缺失 【已修绿·2026-09-24】

- `20260924_模块0_桥接tool帧断链修复.md`（结束帧）+ `20260924_模块0_核pending态工具入参暴露.md`（开始帧：running 态转发 called）。f13 案41「终端零帧到达（D-B6-C 管道冻结）」即此期证据（`f13-infra-sweep/note/13_域D4_表现层与观测.md` 案41 行）。
- **对施工期观察的解释力**：2026-09-24 前的观察「未流至面板」可能撞的是此断点（已修）；之后的稳定形态 = 断点①（正文永不至）+ 断点②（关面板期全丢）。D10 留有未闭合项「GUI DOM 级开始帧目验」——本立项件的排查闭合后该项可一并收口。

### 断点④（低概率）：`input.command` 缺失静默丢弃 【未证·判据登记】

- `traceAggregator.ts:141-142`（called 无 command → return）与 `:163-164`（success 无 command 且无 called 记忆 → return）——防御性丢弃。桥接 D-B6-C 后 completed 必带 input，正常路径不触发。**取证方法**：主进程日志无专门锚行（丢弃是静默的）——若要证，可查 `bridge_stderr.log`/桥接 SSE 实采对照（核 completed part 的 state.input 是否非空）。仅当断点①②修复后仍有缺席个案时才需上此证。

### 断点⑤（排除项）：事件名不匹配 / v2 信封提取错位 【已排除】

- 事件名真实在场（`EurekaAgentService.ts:247-249` 白名单 + blackbox `kernelEventFields.test.ts:80` v2 信封提取用例）；聚合器 `asRecord(event.data)` 提取与桥接 `_mk_mapped_event` 产出形态一致（K4 实测开始/结束帧到场即为通路证据）。

### 断点⑥（观察项）：核重启同窗（K4 归因提及 PID 12676→7612） 【环境噪音·保留观察】

- 只影响重启窗口内的回合，**不能解释**「开始/结束帧稳定到场而 stdout 永不到场」的跨窗口稳定形态——故不作主因，保留为个案噪音登记。

## 三、根因排序

| 排序 | 根因 | 性质 | 置信 |
|---|---|---|---|
| 1 | **断点①：聚合器不发射 chunk 帧（result 丢弃）**——「stdout 未流至面板」的主体与稳定形态 | E6 流式路径缺陷候选（设计预留未兑现，原料已到场） | 高（静态+K4 实测双证） |
| 2 | **断点②：面板关闭窗口丢帧（订阅卸载+无回填）**——施工期「跑了但没看见」的重要放大器 | 订阅生命周期缺陷候选 | 高（静态+K4 实测双证） |
| 3 | 断点③：D-B6-C/D10 前史（已修）——解释 2026-09-24 前的早期观察 | 已修缺陷（历史） | 已闭合 |
| 4 | 断点④：command 缺失静默丢弃 | 尾部个案候选 | 低（未证） |

**归属建议**：obs⑩ 判定为 **E6 流式路径缺陷候选（非环境噪音）**——主断点① + 副断点②，建议以一个变更档立项（rules-6：`YYYYMMDD_模块0_终端stdout流至面板修复.md`，涉及 cherry 主进程聚合器 + 渲染层订阅，模块0/模块8 联合）。断点⑥保留为环境噪音观察项不影响主判。

## 四、修复方案草案（供人类裁决，本批不执行）

- **Fix-1（最小 · cherry 侧约 10 行 · 建议随 R1 批先行）**：`TraceAggregator` success/failed 分支在发射结束帧**之前**，若 `asString(data.result)` 非空 → 先发射 `{..., stream:'stdout', chunk: result, ...}` 一帧（event_id 用独立后缀防撞 `term:${kernelId}` dedup）。**零 schema/桥接/核改动**（三态契约已支持 chunk；渲染端 `writeTerminalFrame:32-35` 已实现）；效果：bash 完成时输出正文整段上屏（非逐行流式，但正文可见——R2 即刻有「正确实例」）。stderr 不可分（V1 result 合流）→ stream 标 'stdout' 如实。
- **Fix-2（真流式 · 桥接+cherry）**：桥接 running 分支扩展——running part.updated 携带的 output 渐增内容差分后映射为 chunk 帧（当前 `:1108-1113` 只发首次 input 后即静默）。**前置实证项**：一次 SSE 实采判定 running 的 state.output 是「累计快照」还是「增量」（决定差分还是直通；D10 证据 `db6c_verdict3_native.json` 只钉了 input，output 形态未钉）。价值：长命令执行期间正文逐段上屏（设计书原意「增量滚动」）。
- **Fix-3（丢帧补漏 · 渲染层或主进程）**：二选一——(a) 订阅上移至常驻层（IdePanelDock 或 app 级，面板折叠期持续喂 store，store 单例本就跨开合存活——改动最小）；(b) 主进程 terminal/trace 环 buffer + 面板订阅时回填（对齐 watcher host seed 先例，含重连/SSE 重放去重——event_id 去重已天然支持）。建议 (a) 先行、(b) 留作规模化。
- **验证设计（双通道，红先证）**：
  - 通道 A：聚合器新用例「success 带 result → chunk 帧先于 exit 帧发射」+「result 空 → 零 chunk 帧」（两跑制：RED = 反事实断言 chunk 后于 exit / 恒有 chunk；GREEN = 正向）；Fix-3(a) 用例「面板折叠期 dispatch 帧 → 重开面板 buffer 含该帧」。
  - 通道 B（MDLT）：真实 bash 回合（提示词注入 `python -c "print('OBS10-'+'B'*20)"`）→ CDP 抓 xterm buffer 断言 stdout 行在场（判据 = 断点①复算判据转绿）；关面板重开往返幂等。器械自检：面板 present 断言前置（K4 教训：panel_present=false 的观察结构性无效）。

## 五、状态

- 本件 = 立项排查（未闭合）：断点①②已证并排序，Fix-1/2/3 为草案，**未经人类裁决、未实施**。
- 与 R1 的关系：Fix-1 先行可让 R1 的人类活测真正「有东西可看」（见 [research_report.md](./research_report.md) §四推荐）。
- D10 遗留未闭合项「GUI DOM 级开始帧目验」建议并入本立项件的通道 B 一并收口。
