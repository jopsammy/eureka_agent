# F21 通道 B 第一棒（B1）——K1~K4 渲染/观感类判据活体复核报告

> **执行**：B1 执行 subagent（2026-10-05 17:29–18:37，真实 dev 实例：vite 5173 / CDP 9333 electron PID 9160 / kernel 4096 / bridge 8770——四口全程存活，零重启、零 23333 触碰、零产品代码改动）。
> **方法**：F16 手法（playwright attach CDP 9333：prewarm→connect_over_cdp 主轨；真实输入 isTrusted 留证；送显帧真值 = playwright 截图 + PIL 逐像素判据；I7 器械自检前置；I8 红先证两跑）。skill = popper-sword-coding（骨架六步）。
> **前驱**：本目录存在一次中断的前驱 B1 尝试（16:41–17:10，30 件证据已归档 `attempt1_interrupted/`，其 K1/K2/K3 证据有效并被本报告交叉引用；其器械缺陷〔svg 判据无区分力〕被本轮发现并更正——见 K1 归因）。

## 环境事件登记（如实，均非本人进程操作所致）

| 时刻 | 事件 | 影响 |
|---|---|---|
| ~17:32–17:42 | kernel 4096 owner PID 12676→7612（核被守护重启；本人零触碰进程） | 旧会话核 id 映射过期（404）；第一次注入回合与核重启同窗 |
| 17:53:58 | 页面 reload（本人观测性动作，C-2-1 自检：timeOrigin 变更 + navType=reload 在案 `k1_preview_v2` 前置） | store 重置；终端帧不回放 |
| 17:40 / 17:53–17:59 / 18:00 / 18:29 起 | 渲染线程分钟级忙碌窗（evaluate 超时→playwright 弃靶；恢复后 timeOrigin 不变 ⇒ 非 reload 非崩溃） | 与树展开/mermaid import/全仓搜索等重操作相关；等待即恢复 |
| 18:25 | 发现面板被关闭（panel_present=false；关闭者未归因——本人脚本无关闭面板动作） | 第二次注入的终端观察结构性无效 |

**注入会话登记**：两次真实键入注入均入 cherry 会话 `session_1790511177578_y9ic1nt3d`（active）；核 id：旧 `ses_f1d379b68ffeOyvoppdWWYB84R`（重启后 404）、新 `ses_ef492a821ffe4D6VDpTJJsutwW`（needle hits=2，user+assistant×2——`k1_inject.json@18:25`）。

---

## K1 默认渲染上屏 —— **未达成**（markdown 半场达成；mermaid 半场产品红）

**判据原文**（spec §四）：默认态对 `.md` 以「预览态」呈现最简 markdown 渲染；含 \`\`\`mermaid 代码块时按 mermaid 渲染（解析失败降级为代码块+提示）。

**触发路径**：样张 `sample_k1.md`（attempt1 注入产物，磁盘在案，含 h1/GFM 表/flowchart mermaid 块）→ IDE 面板编辑器打开 → 默认预览态（`data-preview="true"`，未点过切换时）。

**I7 器械自检**：预览体锚点命中（present+h1）✓；帧非空白 ✓（k1_preview_frame/k1_source_frame 双帧）；帧差异 ✓（changed_ratio=0.1432，mean_abs=22.25）；样张在盘 ✓；注入类由第二次注入 needle（hits=2）+ 终端帧+exit 0 承载 ✓。

**I8 红先证**（`k1_preview.json`）：RED1「断言预览体无 svg」如期 AssertionError ✓；RED2「断言两态帧零差异」如期 AssertionError ✓；GREEN（h1/table/svg/帧差异/源码态 Monaco）全过 ✓。
**⚠ 器械假绿抓获与更正**：上述 svg 判据（`svg>0`）无区分力——实测预览体内唯一 svg 是 `ant-spin-dot` 加载转圈（26×26）。更正后判据（mermaidish = 非 spin 且 children>2 / shadow svg）下，**mermaid 半场判红**，红侧区分力证明：spinner=1 与 mermaidish=0 同时在案（两子判据分离，`k1_mermaid_final.json` 16 个 30s 采样全一致）；正向区分力由页内直接渲染探针证（真实 svg 11792B 产生，`diag_parse_race.json`）。

**mermaid 半场红证链**（三独立窗口一致）：
1. 16:51 首开样张 → `import('mermaid')` 单例 Promise 永不结算 → 转 40+ 分钟至本人 reload（attempt1 期观察 + 本人 17:32 recon 印证）；
2. 17:53 reload 后全新 import + 8 分钟耐心轮询（16×30s）→ 永不渲染、无 error 元素（`k1_mermaid_final.json`）；
3. 18:20 模块已就绪（isLoading=false, error=null）下重挂载 → 仍永久 Spin（`k1_v4_remount.json`）。
**排除法归因**（`diag_*.json` 系列）：vite 服务层无罪（/@fs URL 200 真 JS 46KB；deps 目录 6269 件在盘）；mermaid 库无罪（页内直调 initialize/parse(5ms)/render(含容器三参调用) 全通）；**卡点 = MermaidPreview 组件管线**（hooks 实况 `diag_mermaid_fiber.json`：isRendering 恒 true）。降级路径（解析失败降级不炸）也未触发——卡在渲染管线而非 parse。
**帧证据**：`k1_preview_frame.png` / `k1_source_frame.png` / `k1_v3_final_state.png`（mermaid 区永久转圈实录）。

**三值结论：未达成**（归因：F21-E1 mermaid 组件集成层缺陷，产品红；markdown 半场达成）。

---

## K2 切换往返+持久 —— **达成**

**判据原文**：存在明显按钮一键切回「原始文本」（Monaco 源码态）；开关状态可复现（先红后绿）。

**触发路径**：playwright trusted click `ide-panel-editor-preview-toggle` → 源码态 → 再点回预览；折叠/重开 IDE 面板后断言状态保持（store 单例语义，双向）。

**I7**：四次点击全部 isTrusted=true（4×{clicks:2, trusted:2}，mousedown+click 成对）；状态迁移观测（false↔true + monaco/preview_body 互斥挂卸载）✓。
**器械缺陷更正**（`k2_toggle_persist_v2.json`）：17:43 首跑的 i7 项 `reopen_reached_file` 因检查代码读错键恒 False（already_open 分支 toolbar 记在 `od["toolbar"]`）——纯器械层误判；案件实质 GREEN×5（切源码/切回/持久 A true/持久 B false——**双向持久，区分默认值与真持久**/trusted）+ RED（断言全部 untrusted 如期 AssertionError）在案原样全过，且在案记录内含文件在场的机械再证（pa.preview_body=1 / pb.monaco=1）。

**帧证据**：`k2_preview_before.png` / `k2_source.png` / `k2_reopen_true.png` / `k2_reopen_false.png`（+ attempt1 `attempt1_interrupted/k2_*.png` 四帧互证，其独立跑 8/8 trusted）。

**三值结论：达成**（归因：E1 实施符合判据；双向持久语义坐实为 store 单例非默认值）。

---

## K3 按需浮现 —— **达成（分半场）**：diff 缺席 ✓ / 时间线浮现+折叠 ✓；两处「当前不可判定」为环境性/结构性登记（非产品缺陷）

**判据原文**：对比/时间线不再无条件同屏；无数据时不以空态占有效屏位。

**触发路径**：真实 dev 当前会话面板（follow=filesystem）无数据态采样 → 注入驱动 → 有数据态采样 + 折叠头真实点击往返。

**I7**：面板/终端锚点命中 ✓；帧非空白 ✓（`k3_nodata_panel.png` / `k3_data_panel.png` / `k3_timeline_collapsed.png`）。
**I8**：RED「断言无数据态 diff 折叠头在场」如期 AssertionError ✓；GREEN：diff_collapse=0 **且旧空态占位件 `ide-panel-diff-empty`=0**（不占位的双证）✓；时间线半场 GREEN（折叠头在场→点折叠 data-collapsed=true 且条目 100→0→复挂 100）✓。

**两处登记**：
1. **时间线缺席 = 环境性当前不可判定**：面板 follow=filesystem（`d:/eureka_agent` 根 watcher 流）⇒ traces 恒非空（attempt1 25s reload 竞速 0 缺席样本、首现 0.05s；本人 recon items=100 印证）——按实现语义 traces>0 即有数据，缺席断言在 live 环境不可观测。
2. **diff 浮现 = 结构性当前不可判定**：`publishEc7Context` 生产调用点 = 0（attempt1 findstr + 本人 grep 独立双证：cherry src 仅测试命中；模块8 仅定义点 `idePanelContext.ts:56` + 测试）⇒ `ctx.affectedFiles` 永不被发布——T13 期 EC-7 上下文发布未接线，非 F21 实施回归（条件渲染判据本身已由缺席半场 + 通道 A 单测 R3 有数据对照格钉住）。

**三值结论：达成（diff 缺席半场 + 时间线浮现/折叠半场）；diff 浮现/时间线缺席两半场当前不可判定（结构性/环境性登记）**。

---

## K4 终端可读 —— **达成**

**判据原文**：按定稿字号/精确 fit/滚动策略，agent 运行内容达可读判据。

**触发路径**：真实注入回合（17:38，deepseek-flash）bash 执行 → TerminalStreamEvent 帧流入面板终端 → fiber 求值 xterm 实例度量（`core._renderService.dimensions.css.cell`）+ 送显帧。

**I7**：终端锚点命中 ✓；xterm 句柄 fiber 可达 ✓；帧非空白 ✓（`k4_terminal_frame.png`）。
**度量与复算**（`k4_terminal.json@17:43` 活体度量 + `k4_terminal_v2.json` 复算）：**fontSize=12** ✓（RED：断言 11 如期 AssertionError）；cell=7.207×14（dpr=2）；**精确 fit**：渲染屏宽 209px = 29 列 × 7.207（差 ≤0.01px）且 (29+1)×7.207=216.2 > 209（无浪费列）✓；**旧近似公式对照**：floor(容器宽/7.2)=31 列 → 渲染宽 223.4px **溢出实际屏宽 +14.4px**（精确 fit 语义差异实证）✓；rows=5=floor(屏高 70/14) ✓。内容半场：buffer 有内容（回显+exit 0）+ 帧非空白 ✓。
**判据工艺注**：复算首轮曾用 `floor(screen/round(cell,3))` 作「无浪费列」断言——cell 三位小数取整在整倍边界翻转 floor（28≠29）致器械假红，已更正为 (cols+1)×cell > screen 形式（判据自身缺陷，登记）。

**观察级登记（不阻断判据）**：终端 stdout 行未流至面板（命令回显 `$ python -c …` 与 `[exit 0]` 在场、96 字符输出行缺席，bufLen=5）——与核重启同窗，归因未定；第二次注入因面板被关结构性无效。建议收口批复核（若复现则为 E6 流式路径缺陷）。

**三值结论：达成**（归因：E3 实施符合 12px+精确 fit+内容可读判据）。

---

## 结论汇总

| 案 | 三值结论 | 一句话归因 |
|---|---|---|
| K1 | **未达成** | markdown 预览+切换帧真值全绿；mermaid 永久转圈不渲染（组件管线缺陷，库/服务层已排除）；降级路径未触发 |
| K2 | **达成** | trusted 往返 + 双向持久（true/false 重开均保持）全绿 |
| K3 | **达成（分半场）** | diff 缺席+零占位双证、时间线浮现+折叠往返全绿；diff 浮现=结构性（publishEc7Context 零生产调用点）、时间线缺席=环境性（follow=filesystem 恒有 traces）→ 两半场当前不可判定登记 |
| K4 | **达成** | 12px + screen=cols×cell 精确 fit + 旧公式溢出 +14.4px 实证 + 内容帧可读 |

**异常/偏差登记**：① K1 mermaid 组件缺陷（上详）；② 终端 stdout 观察缺失（归因未定）；③ 面板 18:25 被关（未归因）；④ 核重启致旧核 id 映射 404；⑤ 本人两次器械缺陷（K1 svg 判据无区分力→已更正；K2 reopen 检查读错键→已更正）+ 一次判据浮点脆性（K4 floor 边界→已更正）均如实留痕；⑥ 渲染线程分钟级忙碌窗 4 次（重操作触发，等待恢复，非崩溃）。

**零改动声明**：零产品代码改动、零 public/ 改动、零实例重启、零 23333 触碰、零 start_dev.py 运行；全部夹具/证据落 `test_reports/f21/live/`（含 attempt1_interrupted/ 归档 30 件）。
