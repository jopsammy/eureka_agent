# F17 R6-St1b DOM 虚拟化刺探 STATUS（B1 重渲染源审计 + B2 成本分解 + B3 优化空间量化 + B4 对标）

> 更新：2026-10-07 17:15（定稿）
> 口径：spec §十三 + note §五-3（DOM 虚拟化扩面不许后移）；方法：popper-sword-coding（观测先行→器械自检→红先证两跑制）
> 变更档：`.trae/documents/20261007_模块0_F17R6St1全链插桩.md` 第六章；证据：本目录（`run_ZB1~ZB10.json` 的 `st1b_suite`/`st1b_fiber_census` 字段 + `st1b/` 脚本）
> 状态：**已闭合**（B1 全链定谳 + B2 分解 + B3 量化 + B4 清单；原型 a1 实测否定、a2 定位级；未决项见 §6）

---

## 1. B1 订阅/重渲染源审计

### 1.1 源审计（grep 全订阅面普查，file:line）

**全量 `selectEntities`（整表订阅）订阅者清单**（`updateOneBlock` ⇒ entities 新引用 ⇒ 全部订阅者引用失效）：

| # | 订阅点 | 范围 | 备注 |
|---|---|---|---|
| 1 | `pages/agents/components/AgentSessionMessages.tsx:124` | 容器级（agents UI 主容器） | 仅传给 GovernancePushNotice；但容器每次 commit 重渲染 |
| 2 | `pages/home/Messages/Blocks/index.tsx:292`（MessageBlockRenderer） | **每消息 ×1** | 每次渲染重算 `groupCompletedExecutionBlocks` + `groupDelegations`（:230/:233） |
| 3 | `pages/home/Messages/MessageMenubar.tsx:233` | **每消息 ×1** | isTranslating 等消费（:236-243） |
| 4 | `pages/home/Messages/MessageOutline.tsx:28` | 单例 | — |
| 5 | `hooks/agents/useDelegatedSubagentBlocks.ts:24` | hook 消费方 | — |
| 6 | `hooks/useChatContext.ts:106` | createSelector 输入 | 派生计算 O(blocks) |

- memo 现状：`Message`（:316=`memo(MessageItem)`）、`MessageGroup`（:457）、`MessageContent`（=memo）、`MessageBlockRenderer`（:480=`React.memo`）、`Markdown`（=memo）——**但 memo 防不住「自订阅」**：MB/Menubar 各自的 `useSelector(selectEntities)` 在每次块更新时令其重渲染，与父级 memo 无关。
- `Markdown.tsx`：memo 按 block 对象（内容变更即整文重解析，无解析级缓存）；`remarkPlugins/rehypePlugins/components` 均 useMemo。

### 1.2 运行时直证（DevTools hook 探针，零产品码）

- **挂载事实（纤维普查，ZB5）**：`#messages` 内 `MessageItem` 纤维 **4**、`MessageBlockRenderer` 纤维 **4**、Markdown **2**（总纤维 2846）——**全树仅 4 个消息项**（本会话断面）；`md_for_bid_len=52` = 目标块内容在渲染树中的实际长度（内容达渲染树）。
- **全扇出直证（ZB5/7/8/10 四跑一致）**：单次 `updateOneBlock` ⇒ **MB 重渲染数 = 挂载数（4/4、5/5、5/5、3/3）**——任意块更新 ⇒ 全部挂载消息的块渲染器重渲染。
- **驱动路径直证（mb_info 探针，ZB10）**：所有重渲染 MB 均 **`props_changed=1 + state_changed=1`**（如 `[[msg_1159d177,1,1],[msg_1159d530,1,1],[round_msg_11,1,1]]`）——**扇出为「上游克隆对象传新 props」的父链驱动**，非各 MB 自订阅所致（否则 props 不变）。

### 1.2b 扇出完整链（源审计 + 运行时互证，逐环 file:line）

```
updateOneBlock ──entities 新引用──▶ AgentSessionMessages 容器全量订阅（:124）
  └─▶ messageHasVisibleContent useCallback 依赖 [blockEntities]（:452-466）⇒ 每块更新换引用
       └─▶ groupedMessages useMemo 依赖 [displayMessages, messageHasVisibleContent]（:470-480）⇒ 重算
            └─▶ getGroupedMessages：**逐消息克隆 `{...message, index}`**（filters.ts:99）★★克隆点
                 └─▶ <MessageGroup messages={新数组+新对象}> memo 失效 → 重渲染
                      └─▶ renderMessage → <MessageItem message={克隆体}> memo 失效（:316）→ 重渲染
                           └─▶ <MessageContent message={克隆体}> memo 失效 → 重渲染
                                └─▶ <MessageBlockRenderer blocks message> memo 失效 → **全部消息 MB 重渲染**
```
- 该链与 mb_info（pchg=1）逐环吻合；MB/Menubar 的 `selectEntities` 自订阅为**并行的第二路径**（窄化原型实测对其单点收效为零，见 §3(a1)）。

### 1.3 环境次生发现（B1 附带）

- 页面在无用户操作时仍有 **~5~8 commits/s** 的次生提交（live 轮窗口 56~223 commits/轮；成分含 `MarqueeText`/`SessionLabel`/`Scrollbar`/`Trigger`/`Tooltip`/`Dropdown` 等侧栏与 chrome 组件）；didRender 修正后单提交执行纤维量级仍达千级（`div/styled.div/path/svg` 等宿主元素占多）。登记为次生负载（与 B2 的 mut_dt 波动相关），本轮不改动。

## 2. B2 成本分解（ZB5~ZB8，dispatch=真实 `updateOneBlock`）

| 段 | 实测（ms） | 占比（沿 mut_dt≈250ms 主链） | 标注 |
|---|---|---|---|
| dispatch 同步（store reducer） | **4.6~6.6** | ~2% | 实测 |
| 帧解析/适配器（St1a 口径复证） | ~2~14 | ~4% | 实测 |
| **React render（root_ms = HostRoot actualDuration，单提交渲染总时）** | **125~252**（census 149.9；cost 148~212；md 167~252） | **~60~80%** | 实测 |
| commit/layout/paint + 排队等待（mut_dt − root_ms） | **~60~120** | ~20~35% | 实测（含次生提交干扰） |
| dispatch→DOM（mut_dt 总） | **227~350**（census 227；cost 295/317/348） | 100% | 实测 |

- L 依赖（didRender 探针版）：L=500/8000/50000 ⇒ mut_dt 295/317/348ms、root_ms 212/178/148ms——**近平坦**（与 St1a 结论一致：内容长度非主因）。
- **markdown 复杂度消融（DOM 突变数为主信号）**：plain6000 = 36 muts；mdheavy = **600 muts**；base = 362 muts——重 markdown 的 DOM 写入量 ~16×；渲染耗时读数跨跑波动（root_ms 154~252）不单列结论（标注：`main_dur` 为子树累计值不可作组件归因；**per-component self-time 未采，登记为器械缺口**）。
- 宿主元素大头（didRender 计数）：`div/styled.div/path/svg/span` + antd 系（`Trigger/Tooltip/Dropdown/Scrollbar/ResizeObserver`）——与「每消息的 chrome 组件全量随 MB 扇出重渲染」一致（见 §1.2）。

## 3. B3 优化空间量化

| 候选 | 实测/估计 | 预计效果 | 达标性（≤16.7ms/commit 可行？） | 风险副作用 | 标注 |
|---|---|---|---|---|---|
| **(a1) 块级订阅窄化（MB/Menubar equality）** | **实测无净收益**：baseline MB=5 vs narrow MB=5（drop 0.0，ZB7/8）；root_ms 噪声内（216/155/125 vs 141/132/132） | 单点为零——因并行克隆链仍全量重渲染（两路径叠加，杀其一不降总量） | 否（单独） | 低（门控原型） | **实测（否定·单点）** |
| **(a2) 克隆链修复**（`getGroupedMessages` `{...message,index}` 克隆点 filters.ts:99 + 可选 `messageHasVisibleContent` deps 稳定化 :452-466） | **定位级**：链逐环证据（§1.2b + pchg=1）；**预测**：切断克隆后 MessageItem 起 memo 可拦，扇出收敛至目标消息 1 条链 | 单提交重渲染从 N 全量 → ~1；root_ms 预计 150~250 → ~30~60ms | **是（必要件）** | 中（index 传递方式改造 + 可见性 memo 语义保持；须回归空泡抑制用例） | **实测定位 + 预计收益** |
| (a1+a2 组合) | — | 双路径同治：克隆链断 + 订阅路径收敛 ⇒ 全量扇出塌缩 | 是 | 中 | 预计（组合必要性：a1 单杀其路径实测不降总量；a2 单修后 a1 路径仍在） |
| (b) 增量 markdown 渲染 | muts 600（mdheavy）vs 36（plain） | 削减重 markdown DOM 写入与解析 | 部分（配合 a2） | 中 | 实测信号 + 估计 |
| (c) 消息列表虚拟化 | N=5 实测 root_ms 150~250ms；扇出∝挂载消息数 | 大 N（45/200/500）把挂载钉在视口级，防线性劣化 | 规模化场景必要；小 N 非瓶颈 | 高（架构级，须 [V]；E2 N-2） | **估计**（锚：N=5 实测） |
| (d) 其他：工作分离/双缓冲/帧预算配合刀② | — | 与刀②组合治理节奏与尾拍 | 辅助 | 低 | 估计 |

- **B3 结论（给 St2 的选刀输入）**：单点窄化（a1）**实测否定**；**主修 = (a2) 克隆链修复**（`filters.ts:99` 克隆点 + 容器派生 deps），且**须与 (a1) 订阅收敛组合**（两路径并行，实测单杀一路不降总量）；(c) 虚拟化为规模化第二刀；(b) 增量 markdown 为三级项。S5 复放口径的「固定 30 突变/commit」由本链解释（全消息 chrome 组件随克隆扇出重渲染）。

## 4. B4 opencode 桌面版可采纳清单（E2 资产 → 本仓适配）

| # | 手法（opencode 出处） | 本仓映射（React） | 采纳方式 | 适配成本 | 标注 |
|---|---|---|---|---|---|
| A-2 | 行对账引用复用（row-reconciliation.ts:6-29：key+深比较→复用旧引用；全同→返回 previous 数组） | 消息/块级稳定引用 + `React.memo` 粒度对齐到块 id；MB 订阅窄化（订阅收敛） | 原型级（本批实测），范式移植 | 低（2 文件 ~6 行/处） | 实测 |
| A-3 | 增量 delta 追加（event-reducer.ts:363-386）替代全量 REPLACE | 渲染层 Markdown 增量（仅追加增量段解析） | 中期（需渲染层缓存设计） | 中 | 估计 |
| C6 | 虚拟化时间线（@tanstack/solid-virtual 1865 行机制区） | `@tanstack/react-virtual` 重组装（N-2 已注：架构级决策须 [V]） | 规模化场景（200/500 项） | 高 | 估计 |
| B1 | 刷新队列 take(2)+tick 让出（queue.ts:50-73） | 流式消费/批量 store 写入点分批让出（配合刀②） | 范式移植 | 中低 | 估计 |
| C2' | resize 防抖 + 锚定循环（message-timeline.tsx:351-409/468-495） | 消息区滚动/尺寸突变锚定（K-d 域） | 后续轮 | 中 | 估计 |

（不可采纳项沿用 E2 §三：SolidJS 机制本体 / solid-virtual 本体 / sidecar 打包 / 窗口注册表等。）

## 5. 器械自检 / 红先证 / 器械缺陷登记

- **红先证**：`st1b_judge_redfirst.py` RED 2/2（无改善不得 PASS；零观测走 UNOBSERVABLE）+ GREEN 3/3（45→1 判 PASS；部分改善防凑数；解析）。
- **器械自检（观测发生性）**：dispatch 状态回读（`len_after` = 派发内容长度，对账 ✓）；纤维普查存在性（MessageItem/MB/Markdown 计数>0）；`picked_kind` 标注主选依据（target-mb）；窄化开关前后 `window.__st1b_narrow` 显式切换 + served 模块代码抽查（`http://127.0.0.1:5175/src/...` 含窄化参数 ✓）。
- **器械缺陷登记（本批迭代修出，全部留痕）**：
  1. memo/forwardRef 纤维 `type` 为对象 ⇒ nameOf 未解包（tag15/tag11 吞名）→ 已修（递归解包 memo/forwardRef/lazy）。
  2. 主 commit 误选（按纤维数/名数被环境提交挤出）→ 已修（**按目标消息 mb id 定位派发提交**；`picked_kind` 显式标注）。
  3. **flags&1（PerformedWork）为「历史曾渲染」位、跨提交残留** ⇒ 恒定组成的假象（ZB1~ZB6 数据受污染）→ **改 props/state 引用差判「本提交真渲染」**（`alt===null || props≠ || state≠`）。
  4. 环境提交风暴（~5~8 commits/s 次生提交）掩蔽 → 目标消息定位后免疫。
  5. ZB9 空回轮（模型空回复 → 当前 topic 无挂载块）→ 登记为轮次运气，ZB10 补跑成功。
- **口径边界**：`main_dur` 为子树累计 actualDuration（不可作组件归因）；per-component self-time 未采（登记 §6）。

## 6. 未决项（呈主线程）

1. **a2 修复的实测收益未测**（本批只做定位与单点原型；克隆链修复属产品改动，留 St2 实施后按双通道复验）。
2. **a1 路径的隔离效应未单测**（narrow 是否确杀自订阅路径，被并行克隆链掩蔽；若 St2 采纳组合方案，建议实施时补一次路径隔离消融）。
3. per-component self-time 探针缺口（B2 只有 root 级 + 计数级归因）。
4. `MessageOutline`/`useDelegatedSubagentBlocks` 订阅点在本次会话断面未挂载（未覆盖），St2 改动时按静态清单检查。
5. 刷新率偏移：ZB9 标定得 60Hz（前序均 120Hz）——显示器/系统状态漂移，登记（不影响 ms 级成本结论）。

## 7. 证据索引

- `run_ZB1~ZB10.json`（`st1b_suite`/`st1b_round`/`st1b_fiber_census` 字段）；探针代码 `d_d_run_arm.py`（`ST1B_HOOK_JS`/`ST1B_SUITE_JS`/`ST1B_ROUND_SUM_JS`/`ST1B_FIBER_CENSUS_JS`）；判据 `st1b_judge.py`+`st1b_judge_redfirst.py`；分析 `st1b_analyze.py`。
- 原型：`Blocks/index.tsx:292-300`、`MessageMenubar.tsx:233-239`（门控 `window.__st1b_narrow`，默认 undefined=现状；可回退）。
- 关键源锚：`AgentSessionMessages.tsx:124/:452-466/:470-480`、`filters.ts:99`、`Blocks/index.tsx:292`、`MessageMenubar.tsx:233`、`Message.tsx:316`、`Blocks/index.tsx:480`。

## 8. 结论速览（回执口径）

- **谁在重渲染**：任意 `updateOneBlock` ⇒ **全部挂载消息**（4/4、5/5 实测）重渲染；驱动源 = 容器全量订阅 `:124` → `messageHasVisibleContent[blockEntities]` → `groupedMessages` → **`getGroupedMessages` 逐消息克隆（filters.ts:99）** → memo 链（MessageGroup→MessageItem→MessageContent→MB）全程击穿（mb_info: pchg=1 全中）。
- **成本**：单提交渲染 125~252ms（root_ms）+ 提交后段 ~60~120ms；内容长度 L 近平坦；重 markdown DOM 写入 16×（600 vs 36）。
- **优化空间**：a1 单点否定；**a2 克隆链 = 主修（预计 150~250→30~60ms）须与 a1 组合**；虚拟化大 N 第二刀；增量 markdown 三级。达标性：a2+a1 组合后方具备「刀②帧节拍」达 60Hz 的物理前提。
