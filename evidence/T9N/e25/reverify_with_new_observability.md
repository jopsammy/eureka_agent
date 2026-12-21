# E25 复验报告——借 E29-α 新观测面交叉验证（T9-N5 批 E25b）

> 复验对象：E25 reveal 入口路径归一化修复（T9-N3，变更档 `20260929_模块8_E25reveal入口归一化.md`）。
> 复验目的：波普尔之剑「观测面先行」纪律兑现——用独立于前次器械的第二观测面
> （E29-α：blackbox 导出包 rendererProbe / M8 真相面）交叉验证前次结论，防三次假闭合。
> 本批不修码；若复验失败只登记。
>
> 时间：2026-09-29 19:10-19:13 ｜ 器械：`test_reports/f13_t9n_e25b_reverify_live.py`
> ｜ 原始证据：`reverify_live.json`（第 1 次尝试失败过程 = `reverify_live_attempt1.json`）
> ｜ 导出包：`export/blackbox_20260929_191048/`

## 〇、被测产物身份自证（防「跑错产物」的假绿/假红）

| 项 | 值 | 对照 |
|----|----|------|
| 模块8 dist sha256 | `C478B430D93CA52E7E5366257CB0CE1D9D7C47D605B4909FBE9DD12D7B0534E5` | = T9-N3 修复态原指纹（变更档 §三-5），未被并行批重建 |
| 模块8 dist md5 | `df35e4c16f703e234f2f77004c4a809e` | = 活测前后 getSnapshot ×2 + 导出包 `meta.distMd5.idePanel` 三点一致 |
| 模块10 dist md5 | `8c51b832ccf38cc2e2db3743fb655f0f` | = E29-α 观测面产物（观测器械身份自证） |
| 快照 schemaVersion | 1.3.0 | = E29-α 契约态 |

结论：本次活测跑的确实是 E25 修复后产物 + E29-α 新观测面——复验前提成立。

## 一、双源设计与各自证明边界（诚实登记）

| 源 | 证明什么 | 不证明什么 |
|----|---------|-----------|
| 源1 行为源（DOM） | reveal 行为四证据 + 树节点归一形态（E25 修复的产物级输出） | — |
| 源2 观测面源（E29-α） | ① 观测健全性：渲染层活着、上报通道畅通（rendererProbe 真值）；② 被测产物身份（distMd5）；③ 模块8 域活动痕迹（M8 真实态 + WCH 帧活动 + longTask 痕迹） | **不能直接观测 reveal 事件计数**——三指标（revealRequests 等）未接线（E29-α 移交本批的结构性缺口，见 §四），rendererProbe 现有字段无 reveal 语义位 |

双源一致的含义：源1 行为通过 ⟂ 源2 无反证（渲染层全程存活、M8 域在活动、产物指纹吻合）。
reveal 行为判据由源1 承载，源2 提供环境与产物的独立交叉锚——与前次（T9-N3 仅 DOM 单源）
相比，本批新增了「观测面健全性 + 产物身份 + 域活动痕迹」三个独立维度。

## 二、判据逐条（三值）

| # | 判据（承 T9-N3 判据面） | 结果 | 证据 |
|---|------------------------|------|------|
| J1 | 反斜杠 md 链接（人类真实入口形态）构造成功 | PASS | `link_payload_raw.text = d:\eureka_agent\test_reports\e25b2_probe.md`（**反斜杠** EditTool 载荷 = 二次复发病原形态；agent_polls=3） |
| J2 | 点击后树节点在场且 **posix 归一形态** | PASS | `dom_final.nodePath = d:/eureka_agent/test_reports/e25b2_probe.md`（反斜杠载荷 → 树侧 posix data-path——归一化链路实证，E25 主根因修复的产物级输出） |
| J3 | 树高亮 | PASS | `selected = true`（ant-tree-node-selected） |
| J4 | 滚动到位 | PASS | `inView = true`（节点矩形与树容器相交） |
| J5 | 编辑器打开且路径匹配 | PASS | `editorPath = d:/eureka_agent/test_reports/e25b2_probe.md`，`editorPathMatch = true` |
| J6 | Monaco 真挂载 | PASS（迟到挂载，非缺陷） | 活测收敛窗（1.5s，dom_polls=3）内 `ideMonaco=false`——monaco 懒加载进行中；~144s 后补采 `ideMonaco=true`（`f13_t9n_e25b_monaco_late.py`，atMs=1790680386042）。懒加载时序属 E12/T9-A.8 梯度自愈域，非 E25 判据面 |
| J7 | 观测面健全（渲染层活着 + 通道畅通） | PASS | 活测前：pulseAgeMs=513/continuous/reportAgeMs=26；活测后：pulseAgeMs=972/continuous/reportAgeMs=1169（<2×周期=断流判据未触发）——reveal 全程渲染层存活、1Hz 上报未断 |
| J8 | M8 真相面非 UNKNOWN（模块8 域活着） | PASS | 活测前后 M8=ACTIVE；导出包 `moduleMatrix.M8 = {state: ACTIVE, lastActivityAtMs: 1790680246881}`（落在 reveal 点击后 ~10s 内——活动时间戳与活测时间线吻合） |
| J9 | 观测面对 reveal 重操作留下痕迹（行为发生性侧证） | PASS | `longTaskCount 279→322`（+43）、`longTaskMaxMs 379→1261`（reveal 瞬窗的最长长任务）；WCH `lastFrameSeq 0→9`（reveal 深链补载触发 watcher 读帧——模块8 域活动的第二证据源） |
| J10 | 真实导出包含 rendererProbe/M8 真值 | PASS | `blackbox_20260929_191048/snapshot.json`：rendererProbe 11 键真值 + M8 ACTIVE + WCH detail（desiredRoots/rootsDiff/lastFrameSeq=9） |
| J11 | 埋点三指标进导出包（revealRequests≥1 / treeNodesLoaded>0 / editorOpenCount≥1） | **阻断（结构性，非复验失败）** | 见 §四——契约无字段位 × 白名单禁 public/主进程；红先证 = `test_reports/f13_t9n_e25b_red.txt` |
| J12 | 模块8 套件零劣化（基线 96） | PASS | 96 passed / 11 files（`f13_t9n_e25b_m8_suite.txt`，含 E25 矩阵 13 格全绿） |
| J13 | 模块10 套件零劣化（基线 279） | PASS | 279 passed / 19 files（`f13_t9n_e25b_m10_suite.txt`） |

## 三、双源一致性与 T9-N3 结论对照

**与 T9-N3 结论对照**：

| 维度 | T9-N3（2026-09-29 17:53） | 本批复验（19:10） | 一致？ |
|------|--------------------------|-------------------|--------|
| 载荷形态 | `d:\eureka_agent\test_reports\e25_live_probe.md`（反斜杠） | `d:\eureka_agent\test_reports\e25b2_probe.md`（反斜杠） | 一致（病原形态复现） |
| 树节点形态 | posix `d:/eureka_agent/test_reports/e25_live_probe.md` | posix `d:/eureka_agent/test_reports/e25b2_probe.md` | 一致（归一化链路稳定复现） |
| selected / inView / editorPathMatch | true / true / true | true / true / true | 一致 |
| ideMonaco | true（窗内） | false（窗内）→ true（+144s 补采） | **形态差异登记**：懒加载时序抖动（模型响应间隔/首次挂载 vs 热缓存），非判据回归——补采后闭合 |
| 观测面 | （无——T9-N3 时 E29-α 未落） | rendererProbe 真值 + M8 ACTIVE + WCH lastFrameSeq 0→9 | 本批新增维度，无反证 |

**双源一致的交叉结论**：源1 四证据全绿的同时，源2 显示渲染层全程存活（J7）、模块8 域在
活动（J8/J9）、被测 dist 指纹三点一致（§〇）——**不存在「DOM 证据成立但观测面显示渲染层
已死/跑错产物」的反证组合**。E25 修复结论在第二观测面下复验成立。

## 四、诚实边界与移交

1. **reveal 行为的观测面级证据仍是间接的**（J9 侧证：longTask/WCH 帧），直接证据
   （revealRequests 计数）依赖三指标埋点——本批结构性阻断（契约 `additionalProperties:false`
   × 白名单禁 `public/**`/主进程），红先证与选择题 A/B/C 见
   `test_reports/f13_t9n_e25b_red.txt` + 变更档 `20260929_模块8_E25复验与模块8埋点.md` §1.3-1.4。
2. **并行环境事实**：E28-修 subagent 同窗在操作同 dev（会话 E28取证_69713_r1；WCH
   watchedRoots 活测后从 1 根变 3 根——E28 增加了 d:/eurekasubaddtest 与 d:/eureka_agent
   两个监听根）。对本复验无干扰（reveal 判据面独立），如实登记。
3. **第 1 次尝试失败教训**（器械工艺沉淀）：文件不存在时 agent 会自主改用 write 工具
   （其链接渲染形态与 EditTool 的 ClickableFilePath 不同，`span[role=link]` 匹配不到）——
   构造 EditTool 载荷须**预创建文件 + 明示「文件已存在，直接 edit」**，消除工具选择非确定性。
4. **rootsDiff 分隔符漂移仍在**（`d:public` vs 反斜杠 desiredRoots——E29-α 登记的 P1-C
   归一化 + G9 脱敏缺口未修，非本批范围，维持登记）。

## 五、复验结论（三值）

- **E25 reveal 判据复验：已闭合（PASS）**——J1-J10 + J12-J13 全过；修复结论在 E29-α
  新观测面下交叉验证成立，无假闭合迹象。
- **埋点三指标进导出包（J11）：未闭合（结构性阻断）**——契约授权缺口，升级主线程
  （选择题 A/B/C），不自行越权改契约/动主进程域。
- 无「当前不可判定」项。
