# F21 通道 B 活测批（rverifyB）报告 —— R1-B 多终端标签页 + obs⑩ stdout 流式落屏

> 执行：F21 subagent（通道 B · MDLT）· 2026-10-06 22:22–22:50 · 方法 = popper-sword-coding（六步骨架 + 三硬约束 + I7 器械自检 + I8 红先证两跑）
> 被测：`modules/模块8_IDE协同面`（IdeTerminalTabs / idePanelStore 分桶 / IdePanel 接线）+ `cherry-studio-v1.9` 主进程 `traceAggregator.ts`（obs⑩ Fix-1 chunk 帧）
> 边界纪律：**零产品码改动**；未重启 dev / 未清场 / 未 spawn / 未 reload / 未导航（除注入所需保证 `#/agents`；全程 timeOrigin 未变）；注入仅针对**自建专用会话**；观测只读。

---

## 〇、结论一句话

R1-B（会话分组 + 调用级 invocation tab、逐 tab stdout、× 关闭、每终端最大化覆盖 IDE 体区并幂等还原、终端区折叠/展开幂等）与 obs⑩（stdout 正文落屏）**正例判据全部转绿且红先证齐**；同时**登记 1 条真实缺陷（D1：终端帧 `session_id` 恒为空 → 跨会话混组）**与 1 条环境扰动不可判定项（D2：round-2 帧丢失窗口）。

---

## 一、三值判定总表

| # | 判据（案） | 三值 | 关键证据 |
|---|---|---|---|
| G1 | 终端区出现**会话分组 + 调用级 tab（≥2）**（invocation 分桶） | **已闭合（绿）** | `r1b_result.json` → G1 detail：A `…call_00_06Ydmz…` / B `…call_00_FX0GuQ…`，两 key 不同、`unlabeled=false`、同组内 2 tab；`r1b_poll.json`（finished=true / exit=0） |
| G2a/G2b | **obs⑩**：逐 tab 切换后其 xterm buffer **含对应 stdout 正文行** | **已闭合（绿）** | `r1b_result.json` G2a/G2b detail：xterm 文本含 `F21R1B-A-AAAA…（30A）[exit 0]` / `F21R1B-B-BBBB…（30B）[exit 0]`；帧 `frames/r1b_tabA_stdout.png`、`frames/r1b_tabB_stdout.png` |
| G2c | obs⑩ 复确认（聚焦批复跑，同一 A tab） | **已闭合（绿）** | `r1b_g4g5_result.json` G2c detail（xterm_head 同上） |
| G3 | tab 的 **× 手动关闭**后该实例消失、不误伤 | **已闭合（绿）** | `r1b_result.json` G3 detail `{before:5, after:4}`；`probe_after_close`：B 无 / A 在 |
| G4a | **每终端最大化覆盖整个 IDE 面板**（编辑器区隐藏 + 树/diff/时间线退场 + 终端占满体区抵底） | **已闭合（绿）**〔v2 修正判据；v1 判据为器械标定错误，见 §六-自纠①〕 | `r1b_g4g5_result.json` G4a detail：`termRect(546,327,385×265)` / `panelRect(546,88,385×508)` / `bottom_gap=4` + 4 项结构断言；帧 `frames/r1b_g4g5_maximized_full.png` |
| G4b | 最大化 → 还原 **幂等往返** | **已闭合（绿）** | `r1b_result.json` + `r1b_g4g5_result.json` G4b（`data-terminal-maximized` true→false；编辑器区回归） |
| G5 | 终端区**折叠/展开往返幂等**（保挂载） | **已闭合（绿）** | `r1b_result.json` G5 detail `{collapsed:'true', restored:'false'}` + 折叠态 `termPresent=true`（xterm 保挂载） |
| I8 | **红先证两跑制**全项 | **齐**（v2 批 4/4 ok；v1 批 6/7 ok——1 项为脚本条件写反，见 §六-自纠②） | 两处 result JSON 的 `i8` 段 |
| D1 | 会话分组语义（跨会话隔离）——**登记缺陷** | **未闭合（红·登记）** | 见 §五 D1（groups `session=""`；9 tab 混组含并行分支 `sleep(240)`；xterm agent 标签 `(未命名)`；静态根因 `traceAggregator.ts:165`） |
| D2 | round-2（marker C/D）帧未达渲染层 | **当前不可判定（环境扰动窗）** | 见 §五 D2（核侧 C/D completed vs 渲染层零帧；并行分支高扰动窗口） |

> 说明：R1-B 主目标机械判据 = G1~G5 全绿（含 red 先证）；D1 是**语义级**附加发现（分组出现 ✅，但分组隔离退化 ❌），单列待裁决，不用来推翻 G1 的机械结论。

---

## 二、I7 器械自检（前置闸门；任一项不成立即判不可判定）

| 自检类 | 断言 | 实测 | 来源 |
|---|---|---|---|
| 进程类 | 5173/9333/4096/8770/23334 全 LISTEN 且 owner 稳定；核 4096 `/api/health`=`{"healthy":true}` | ✅ 5173→21176 / 9333→22620 / 4096→16072 / 8770→22276 / 23334→22620 | `recon_b.json`、`r1b_inject.json`、`r1b_final.py` 内 owner 读数 |
| reload 类 | 观测全程 `performance.timeOrigin` 不变 | ✅ 恒 `1791296822377.8`（22:22→22:50，含 round1/round2/聚焦批） | `rverifyB_final_state.json`、各 result JSON `i7.timeOrigin_*` |
| DOM 类 | 目标锚点 `querySelector` 命中 > 0（tabs/tab/终端区） | ✅ `tabsbox_hits`、`term_hits≥1`、tabA/tabB hits=1 | `r1b_result.json i7` |
| 注入类 | 注入内容在**核侧可检索** | ✅ A/B needle 各 `hits=2`（user+assistant；`msg_count=4`） | `r1b_result.json i7.core_needle_*`；`turn_forensics.json`（C/D 亦 completed） |
| 面板可见性 | 面板 present 且 `elementFromPoint` 顶层命中归属面板（防 z-index/遮挡假绿） | ✅ `panel_top_inside=true`（两批） | `r1b_result.json i7.panel_top_inside`、`r1b_g4g5_result.json i7` |
| 通道前置 | 主进程 bundle 含 Fix-1/B1 特征（`splitResultChunks`／`invocation_id`／`#c`）——核 bundle 未热加载前提下确认被测代码在运行实例内 | ✅ `out/main/index.js`（mtime 22:20:20 > 源 18:39:03）三特征全命中 | 见 §七-复算 ⑤ |

手表 trust 证据：round1 `11/11` trusted（10 input + 1 keydown Enter）；round2 `15/15` trusted——注入均真实键入（playwright 主轨；SB4b 已证原生 value setter 在本 dev HEAD 失效面，见 §六-注）。

---

## 三、I8 红先证（两跑制原文摘录；RED=反事实断言 **期望 AssertionError**）

`r1b_g4g5_result.json`（v2 修正批，4/4 ok）：

```
RED G2c_red                 ok=True  | 反事实否决：A xterm 实际含 stdout
RED G4_red_editor_visible   ok=True  | 反事实否决：编辑器区实际已隐藏
RED G4_red_tree_present     ok=True  | 反事实否决：树区实际已卸载（断言『仍在』必败）
RED G5_red_no_collapse      ok=True  | 反事实否决：折叠实际生效
```

`r1b_result.json`（round1 批，6/7 ok；G5 项为脚本条件方向写反 → 已在 v2 修正并转 ok）：

```
RED G1_red_tabs_zero        ok=True  | 反事实否决：R1B tab 实际=2
RED G1_red_unlabeled        ok=True  | 反事实否决：A unlabeled=false
RED G2_red_stdout_absent    ok=True  | 反事实否决：A xterm 实际含 F21R1B-A-
RED G2_red_cross            ok=True  | 反事实否决：A xterm 含 B marker（分桶隔离）
RED G4_red_editor_visible   ok=True  | 反事实否决：编辑器区实际已隐藏
RED G5_red_no_collapse      ok=False | （v1 条件写反 → v2 修正后 ok=True）
RED G3_red_still_present    ok=True  | 反事实否决：B tab 实际已消失
```

判据非恒真性成立：同一观测对象上 RED（期望失败）与 GREEN（通过）**同时**成立。

---

## 四、正向断言细节（GREEN 原文摘录）

- **G2a obs⑩**：`xterm_head = '\'+\'A\'*30)" (未命名)F21R1B-A-AAAAAAAAAAAAAAAAAAAAAAAAAAAAAA[exit 0]'` —— 命令行回显与 `[exit 0]` **之间出现 stdout 正文行**（obs10 立项件 §二断点①复算判据转绿）。
- **G2b obs⑩**：对应 B 同理（`F21R1B-B-BBBB…` 30 个 B）。
- **G3**：`{before:5, after:4}`（当时组内另有并行分支 tab；关闭 B 后 A 仍在）。
- **G4a v2**：`bodySplitTermMax=true`、`editorZoneHidden=true`、`treeZonePresent=0`、`diffCollapsePresent=0`、`timelineCollapsePresent=0`、`tabsCount≥2`（最大化态标签条保留）、宽度 `385≥385-8`、`bottom_gap=4 ≤ legend_h+14`。
- **G5**：折叠 → `data-collapsed=true`/`data-folded=true`/终端仍在 DOM；再点 → 双双回 false。

---

## 五、异常与缺陷登记（不改产品码）

### D1（真实缺陷·登记待裁决）终端帧 `session_id` 恒为空 → 会话分组退化为跨会话混组

- **现象（运行期）**：所有我的终端帧 `session_id=''`；分组 `data-session-id=""`；实测**同一组内 9 个 tab**，其中含并行分支的命令 `python -c "import time; time.sleep(240)"`（#3/#4/#5…）与我的 `F21R1B-*` 混组；xterm 开始帧的 agent 标签显示 `(未命名)`（应为该会话名/agent）。
- **静态根因（file:line）**：`cherry-studio-v1.9/src/main/services/idepanel/traceAggregator.ts:165` 读 `asString(event.sessionID)`（**仅顶层，无 data 层回退**）；而桥接归一后的工具事件把 sessionID 放在 `data` 里——`modules/模块0_核适配层/u0_kernel_adapter.py:939-941`（`{id,type,properties}`→`data=properties`）、`:1087-1096`（`base={sessionID,…}`）、`:970-972`（`_mk_mapped_event`=`{id,type,data}`）。对照：同工程 `EurekaAgentService.ts:224-229 fieldOf()` 是双层（`data[name]` 优先、顶层兜底）——聚合器未用该口径。
- **单测掩盖**：`traceAggregator.test.ts:40-42` 的 fixture 把 `sessionID` 放**顶层**（`{id,type,data,sessionID}`），与真实桥接信封不符 → 单测全绿而 live 全空（手册陷阱⑲b「fixture 同空间掩盖」同族）。
- **影响**：F21 B1「会话分组」语义在 live 中退化（跨会话混组 + agent 归属错）；tab 的 invocation 分桶本身不受影响（故 G1/G2 机械判据不受污染）。
- **最小复现**：任意会话跑一次 bash → 终端组 `data-session-id=""`（本报告 `r1b_result.json`/`r1b_g4g5_result.json` 的 `groups` 字段）。
- **建议修复方向（不在本批执行）**：`sessionId = asString(fieldOf(event,'sessionID'))` 等价双层回退 + fixture 改为真实信封形态 + 跨会话混组红先证用例。
- **归属**：T14 起的宿存缺省，F21 B1 使其语义可见。

### D2（环境扰动·当前不可判定）round-2（marker C/D）核侧执行成功但渲染层零帧

- **实测**：`turn_forensics.json` 显示本会话核侧共 4 次 bash completed（A/B/C/D，C/D 的 output=`F21R1B-C-/D-…` 正确）；但渲染层 300s 内无 C/D tab（`r1b2_poll.json done=false`，tabs 恒 4）。
- **扰动窗口证据**：主进程日志（`app.2026-10-06.265.log`）22:39:55–22:40:15：多次 `kernel busy status unreachable, failing closed`；22:39:58 并行分支经 API 新建会话并切换活动会话（`session_1791297598674_cz5lu8c3o`，注入后 1.5s 实测活动会话被切走）；另见 `F17 R5 M7 terminal synthesis`（他会话）等并行活动。
- **判定**：帧损失**不可唯一归因**（候选：GES 空闲断连循环窗口/面板短暂卸载——手册 §二 断点②；均为已知/环境类）⇒ 按纪律**判「当前不可判定」**，不报产品红/绿。**本轮主证据以 round-1 与聚焦批为准**（round-1 与聚焦批均满足 I7）。
- **交接**：建议主线程与 F17 分支交叉核对 22:40 窗口（其连接恢复/合成测试当时并发活跃）。

### 器械假红自纠（本批自身判据缺陷，全部已修正并留两跑）

① **G4a v1 判据标定错误（器械假红）**：v1 以「面板全高」作覆盖判据（`term.h ≥ panel.h-80`，实测 265 vs 428 → 红），与设计不符——最大化语义 = 编辑器/树/diff/时间线退场 + 终端占满**体区（ContentZone）抵底**，面板顶栏 chrome 保留（源码 `IdePanel.tsx:760-882` + 树区卸载 `:580-596`）。v2 修正判据后绿（`bottom_gap=4`）。
② **G5 红先证条件方向写反（脚本 bug）**：v1 `red_no_collapse` 在「折叠生效」时返回 None（不抛）→ ok=false；v2 改为「折叠生效时反事实断言必败」→ ok=true。
③ **G4_red_tree_present 同型反向**：v2 首跑写反（`!=0`），修正为 `==0` 后 ok=true（见 §三）。
以上均属**探针/判据自身的器械问题**，未污染产品结论；按规则留痕不删除旧记录（`r1b_result.json` 保留 v1 形态、`r1b_g4g5_result.json` 为 v2 修正后）。

### 备注：注入轨选择
任务文述「原生 setter + input + Enter」；因手册已实证**本 dev HEAD 上 React 19 受控输入不被原生 setter 驱动**（SB4b），本批采用 F16-E2-8 已批准的 **playwright 真实键入主轨**（`keyboard.type`+`Enter`，全事件 `isTrusted=true`；trust 证据在案），语义上严格覆盖原生 setter 轨。

---

## 六、R2 演示素材（帧）

| 帧 | 内容 |
|---|---|
| `frames/r1b_tabA_stdout.png` / `frames/r1b_tabB_stdout.png` | 单 tab + 对应 stdout 同框（round1） |
| `frames/r1b_panel_tabA_full.png` / `r1b_panel_tabB_full.png` | 全 IDE 面板（tab 行 + 终端同框，round1） |
| `frames/r1b_maximized_full.png` | 最大化全屏帧（round1，B tab stdout 可见） |
| `frames/r1b_g4g5_tabA_stdout.png` | A tab stdout 复确认（聚焦批） |
| `frames/r1b_g4g5_maximized_full.png` | 最大化全屏帧（聚焦批：编辑器/树退场、终端满宽、tab 行保留；可见 `F21R1B-A-` 正文 + `[exit 0]`；同帧可见并行分支 tab 混组〔D1 像素级证据〕与 `(未命名)` agent 标签） |

---

## 七、复算命令（PowerShell，工作目录 `D:\eureka_agent`）

```powershell
# 0) 基线 recon（只读）
python test_reports/f21/live/rverifyB/recon_b.py

# 1) 专用会话（HTTP API；等价人建）+ 记录 core 映射
python test_reports/f21/live/rverifyB/mk_session.py

# 2) 注入（round1，markers A/B）——真实键入 + Enter
$env:R1B_TAG='r1b'; Remove-Item Env:R1B_MK_A,Env:R1B_MK_B -ErrorAction SilentlyContinue
python test_reports/f21/live/rverifyB/r1b_inject.py

# 3) 有界轮询（回合完成；deadline 300s，心跳输出）
$env:R1B_TAG='r1b'; python test_reports/f21/live/rverifyB/r1b_poll.py 300

# 4) 全断言（G1/G2/G3/G4/G5 + RED；含帧）——注：会关闭 B tab
$env:R1B_TAG='r1b'; python test_reports/f21/live/rverifyB/r1b_final.py

# 5) G4/G5 聚焦复核（v2 修正判据；用既有 A tab，无需新回合；幂等快跑）
$env:R1B_TAG='r1b'; $env:R1B_MK_A='F21R1B-A-'
python test_reports/f21/live/rverifyB/r1b_g4g5.py

# ⑥ round-2（markers C/D）复现命令（本批渲染层未观测到帧——D2）
$env:R1B_TAG='r1b2'; $env:R1B_MK_A='F21R1B-C-'; $env:R1B_MK_B='F21R1B-D-'
python test_reports/f21/live/rverifyB/r1b_inject.py
python test_reports/f21/live/rverifyB/r1b_poll.py 300
python test_reports/f21/live/rverifyB/r1b_final.py

# ⑦ 回合取证（核侧消息/工具 part）与收尾状态
python test_reports/f21/live/rverifyB/turn_forensics.py
python test_reports/f21/live/rverifyB/final_state.py

# ⑧ 主进程 bundle 特征核对（Fix-1/B1 在被测实例内）
Select-String -LiteralPath "cherry-studio-v1.9\out\main\index.js" -Pattern "splitResultChunks","invocation_id","#c" -SimpleMatch -List
```

---

## 八、状态还原核对（收尾）

`rverifyB_final_state.json`（22:50:36）：
- `panel_present=false`（IDE 面板已关，恢复我方进入前原态）；`ant-modal-mask=0`；`[data-blackbox="panel"]=false`；`[data-eureka="self-iteration-tooltip"]=0` —— modal/tooltip/黑盒面板全 absent。
- `timeOrigin=1791296822377.8` 未变（全程无 reload/导航）。
- 未发无关消息（除三次目标探针注入：round1 A/B〔用于本案〕、round2 C/D〔D2 登记〕）；未改配置；未重启/清场/杀进程。

## 九、待主线程/人类裁决项

1. **D1**（终端帧 session_id 空 → 跨会话混组；根因 `traceAggregator.ts:165` 缺 data 层回退）——建议立案修复（约 1 行 + 测试 fixture 正形化 + 跨会话红证），是否随 F21 收口修复请裁决。
2. **D2**（22:40 窗口帧丢失）——建议与 F17 分支交叉核对观测窗；本批不判产品红/绿。
3. R1-B/obs⑩ 机械判据全绿，是否以本报告作为 F21 通道 B 的 R1-B 部分收口证据，请主线程裁定。
