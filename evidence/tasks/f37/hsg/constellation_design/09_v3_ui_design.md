# 09 · V3 UI 设计：三环主视图、单一过滤与信息减法

> **性质**：设计/勘察/计划文档。**未改任何 UI、产品代码、数据、`public/`、`.eureka/`、四锚、Homura prompt**；未启停 dev/核/桥；未跑 live/1e6。唯一写面 = 本文件与 `10_v3_ui_implementation_plan.md`。
> **日期**：2026-11-18　**角色**：lelouch/Zero 权威支线下的 UI V3 设计叶。
> **读法**：`[事实]` 带文件/行号、快照统计或截图；`[推断]` / `[设计判断]` 是设计选择，不作闭合依据。**V2a 已获独立复验 PASS，但人类明确不批准 V2a**；本文不把 V2a 当验收基线，只把它当素材与反面证据。
> **输入**：用户本轮 8 条反馈（提炼，见 §1.1）、V1 最终实现（`test_reports/f37/hsg/constellation_v1/rollback/20261118_post_p1fix_pre_focusfix/`）、`20261118_pre_v1`、V2a 当前实现与 `20261118_pre_v2a`、`05_v2_design.md`、`06_v2_implementation_plan.md`、`constellation_v2/08_independent_verification.md`、`工艺锚点族/11_集群树与星座信息设计手册.md`、`01/02` 研究、`real_snapshot.json`、`ui/README.md`、`HsgEntry/HsgButton`、`ClusterTreeTrigger`（集群树入口语言参考）。

---

## 0. 结论速览

| # | 决策 | V3 结论 | 关键理由 |
|---|---|---|---|
| V3-1 | 主视图 | **恢复 V1 三环骨架**：内环已闭、中环未闭、外环不可判；中心空心 + 极淡「本批」 | V1 截图与几何可复核；V2a 三段弧过短、画面空，像未完成 |
| V3-2 | 收纳态 | **不再有长条 trajectory**；收纳 = 同一三环 + 隐藏清单/标签/来源辐条，只留概览与点云 | 用户明确「删除长条作为收纳态」「两态都基于三环」 |
| V3-3 | 两态差异 | 展开 = 三环 + 左清单 + 风险预算标签 + 选中来源辐条；收纳 = 三环 + 概览 + 无清单/标签/辐条，点仍可开卷宗 | 「收纳更干净但读得出态势；展开更丰富但不密」 |
| V3-4 | 状态语义 | **单一过滤枚举** `all / current / open / unknown / closed`；`现状=未闭∪不可判`，`全部=all`；不再是「清单模式 + 状态筛选」两套 | 用户要求统一为过滤态；点击一个状态，其余**灰显**而非消失/换图 |
| V3-5 | 去校验 | 首屏/统计/卷宗不出现 `证据/校验/oracle/audit/sha256/root/一致性/完整性/V 可疑`；技术细节删除，不保留调试面板 | 用户要求去校验语义；手册 B-11-02「一事实一处」 |
| V3-6 | 按钮 | 入口 = **图标 + 数字**（待看数）、无灰底 pill；页面按钮同语言；未接线刷新**显式 disabled + 原因** | 集群树 `ClusterTreeTrigger` 已是 icon-only；V2a pill 被点名 |
| V3-7 | 阅读卷宗 | 卷宗主按钮「阅读卷宗」→ `hsg:open-document` → 宿主 `requestJump` + **收起整个 overlay**；standalone 才 disabled + 说明，**不以复制路径冒充** | 用户明确「不是复制路径」「点击收起整个星轨 UI」 |
| V3-8 | 卷宗密度 | 必要信息（名称/状态/判断/所属/授权/文档/预览）+ **机械头后 18 行原文预览**（可再读 18 行）+ 来源折叠；删除重复状态长文/原始 S·V·I·C/代次/carrier | 44 篇文档机械头与正文重复；用户要求「必要信息 + 原文预览」 |
| V3-9 | 4 视图 | 全局 / 状态锚点 / 工艺锚点 / 其他锚点；**无时间视图**；视图 = 数据子集，过滤 = 强调与清单子集，二者正交 | 保留已裁决 4 视图；消除「视图/状态/现状」三套语义 |
| V3-10 | 契约 | **V3 不改公共契约**；快照 v1/v2 双读；预览走 8779 既有仓库根静态服务；宿主协议沿用现有 `hsg:*`（G-B 债不变） | 本轮是 UI 信息设计，不启动 V2b |

**一句话**：V3 = 把 V1 的「三环仪表盘」拿回来，把 V2a 的「四视图 / 来源 / 刷新 / IDE 协议」留下，删掉 V2a 的长条收纳态、双过滤语义、校验字段与药丸按钮，并把卷宗压缩成「判断 + 原文前 18 行」。

---

## 1. 反馈映射与事实基线

### 1.1 用户 8 条反馈（提炼，非逐字）

> 本轮对话原文不在本文件复述；以下 **F1–F8 为本叶按任务 A–G 与用户指令归并的意图编号**，若与人类原话编号/措辞不一致，以人类原话为准。每条在 §13 有对应的 V3 验收锚。

| # | 提炼意图 | 对应任务 | 本设计的响应 |
|---|---|---|---|
| F1 | **不要 V2a 的长条轨迹**；主视图回到旧版三环，收纳态也必须是三环 | A | §4；删除 `#trajectory` / `renderTrajectory` / `.traj-*` |
| F2 | 收纳态更干净但读得出整体态势；展开态更丰富但不密 | A | §4.3 两态差异表；同一几何、只改 chrome |
| F3 | 未闭/不可判/已闭 与「现状/全部」统一为过滤态；点一个状态，其他**变灰**，不消失、不换图 | B | §5 单一过滤状态机 + `is-dimmed` |
| F4 | 明确「现状/全部」到底是清单模式还是状态过滤，不能两套语义 | B | §5.1 明确裁决：**是过滤预设，不是清单模式** |
| F5 | 删除 UI 中「校验/oracle/audit/sha256/root/一致性/证据」等无人类决策价值字段；统计重算 | C | §6 禁用词与删除表；§6.3 新统计口径 |
| F6 | 按钮参考集群树 trigger：**图标 + 数字**、hover 有真实信息、不要灰底/无意义 pill；页面内按钮同语言 | D | §7.1 / §7.2；HsgButton 与 topbar 统一 |
| F7 | 「锚点轨迹更新」未接线必须明确 disabled/不可点及原因；「阅读卷宗」是按钮，点击收起整个星轨 UI 并让 IDE 指向文件，不是复制路径；standalone 才降级 | D | §7.3 能力探测 + 文档动作；宿主成功即卸载 overlay |
| F8 | 卷宗不能每篇重复状态长文；要「必要信息 + 机械头后 N 行原文预览」；无关/重复字段折叠 | E | §8 必要字段表 + 机械头剥离算法 |

> `[推断]` 用户对 V2a 的不满集中在「主视图被长条取代」「过滤一按就消失」「卷宗像校验报告」「入口像灰色药丸」四类；V3 的取舍按这四类排序，而不是做配色打磨。

### 1.2 只读边界（事实）

- `[事实]` V1 最终源码在 `test_reports/f37/hsg/constellation_v1/rollback/20261118_post_p1fix_pre_focusfix/src_constellation.js`（61707 B），V1 截图在 `constellation_v1/screens/`；V1 报告 `REPORT.md` §8/§9 记录 P1 两轮修复与 PASS。
- `[事实]` V2a 当前源码 = `modules/模块13_Homura-s-gun锚点契约/ui/src/constellation.js`（V2a），改前副本在 `test_reports/f37/hsg/constellation_v2/rollback/20261118_pre_v2a/`；独立复验 `08_independent_verification.md` §10 最终 PASS（IDE live 仍 `UNDECIDABLE`，V2b 未闭合）。
- `[事实]` 当前快照（`ui/data/real_snapshot.json`，`generated_at=2026-11-18T11:49:09Z`，本叶只读）：`members=44`，`S={settled:32, open:11, unknown:1}`，`families={state:36, craft:5, structural:3}`，`authority={human:35, gn004:8, none:1}`，`claim_type={closure:30, evidence:14}`，`doc_kind={closure:30, evidence:13, deferred:1}`，来源引用 **184** 条、去重 **55** 个；关键簇 `f37/homura-s-gun::evidence`（14，`critical_reasons=["authority:insufficient"]`）。
- `[事实]` `serve.py` 以 `directory=str(REPO_ROOT)` 提供静态文件（`serve.py:430`），因此 `document_ref`（仓库相对路径）可由页面**同源** `fetch` 读取；不需要新增端点。`[事实]` `HsgEntry` 在 `hsg:open-document` 回调 `ok:true` 后 `setTimeout(handleClose, 0)` 卸载整个 overlay（`HsgEntry.tsx:207-231`）。
- `[事实]` 当前页面默认 `data-fold-state="collapsed"`（`constellation.html:268`），首屏即长条轨迹；V1 默认 collapsed 仍是三环（V1 截图 `1440x900-collapsed.png`）。
- `[事实]` 当前 `HsgButton` 是 28px 药丸：深色底 `rgba(16,24,48,.72)` + 边框 + 文案「星轨」（`HsgButton.tsx:143-173`）；集群树 `ClusterTreeTrigger` 是透明 icon-only 按钮 + tooltip（`ClusterTreeTrigger.tsx:165-202`）。

### 1.3 设计原则来源（描述性，不作合规判据）

- 手册 11 `B-11-01` 首屏四问、`B-11-02` 一事实一处、`B-11-03` 状态即物、`B-11-04` 诚实三态、`B-11-10` 默认安静 + 渐进披露、`B-11-12` 死控件/隐形热区是缺陷、`B-11-13` 局部失效隔离。
- 02 审计：现状五问全 FAIL、中心文字压环、未知注释错位、8/13 标签、隐形状态带、桌面无清单、根 hash 抢注意力、`clusters 2` 惰性胶囊。
- 01 迁移原则：入口即状态指示器、单击=选中+开卡、近场标签、钻取不换舞台、默认最保守；红线：不伪造活性、不单父树、不按尺寸编码重要性、不造假 ghost。

---

## 2. 现状对比：V1 / V2a / V3

### 2.1 三版对照（事实 + 判断）

| 维度 | V1（PASS，但人类仍要改） | V2a（独立 PASS，人类明确不批准） | V3 |
|---|---|---|---|
| 主视图 | **三环**：inner 104 / middle 166 / outer 232，中心 36；closed 满环、open 56° 弧、unknown 外环 | 三条**按比例截断的弧**（同半径 104/166/232），画面空、段短 | **三环满环**：三条完整细环 + 三组点；开放/闭合/不可判各占一环 |
| 收纳态 | 三环 + 中心「44 members」+ 清单 | **18px 长条轨迹** + 风险 tick | **三环本身**；隐藏清单/标签/辐条，只留概览与点云 |
| 标签 | 只标 open，预算按 id 长度丢弃最长者；closed/unknown 无身份 | 同 V1（继承），18 字符截断 | 风险预算 6/4/0；**仅当前过滤的强调对象** + 选中焦点；其余身份由清单/卷宗兜底 |
| 状态筛选 | 状态按钮；`filtered-out` 直接 `display:none` | 同 V1：隐藏节点；另有「现状/全部」清单模式 | **单一过滤**；非匹配**灰显**、不消失；清单保留全部行（强调排前） |
| 入口 | 页面内 | HsgButton 药丸 + 状态点 | HsgButton **icon + 待看数**；页面 topbar 同语言 |
| 卷宗 | 判断/意义/四分量/关系/文档/证据/复制/技术细节 | 全中文，但仍有状态长文、来源列表、技术细节；无原文预览 | 判断 1 行 + 所属/授权 + 文档 + 动作 + **原文 18 行** + 来源折叠；删技术细节 |
| 统计 | 规模/验证/授权/声明/来源/校验 | 同 V1 六段（校验/验证仍在） | 只留**授权/声明/文档类别/来源/簇**；删校验/验证/完整性/root |
| 刷新 | 无 | 真实 `/api/refresh`，但页面默认按钮常可点；失败态才知 | 启动探测；未接线**显式 disabled + 可见原因**；运行中 disabled |
| 文档动作 | 新窗 | 复制路径（IDE 未接入）/ 打开锚点文档 | **阅读卷宗**：宿主跳 IDE + 收起 overlay；standalone disabled + 说明 |
| 4 视图 | 5 视图伪图（任务/证据/时间/责任） | 4 视图（全局/状态/工艺/其他），无时间 | 保留 4 视图；与过滤正交 |

### 2.2 V1 的可用遗产（恢复）

- `[事实]` 三环几何：`polar(500,350)`；outer 246（装饰）/ status arc 230 / open claim 166 / closed claim 104 / seal 86 / core 36（V1 `src_constellation.js:467-579`；CSS `.ring-evidence/.seal-ring/.core-hollow/.band-open`）。
- `[事实]` V1 截图 `1440x900-collapsed.png` 显示：外环、内环、中心空心 + 闭环节点 + 右上 open 弧；一眼能读「三层」。
- `[设计判断]` 恢复 **232/166/104 三环 + 36 中心**，删除 V1 的 r=246 装饰外圈与 r=86 内圈（会被读成第四/第五环，正是 02 审计的「无意义虚线外圈」问题）。
- `[事实]` V1 标签预算/碰撞/引线 ≤140px、焦点徽标、roving tabindex、空白点击 no-op 已独立复验 PASS（V1 `03_independent_verification.md`）。V3 继承这些约束。

### 2.3 V2a 的可用遗产（保留/重写）

| 资产 | 处置 | 说明 |
|---|---|---|
| 4 视图（global/state/craft/other）与计数 | **保留** | 用户已裁决；不设时间视图 |
| `sourcesOf` / `claimTypeLabel` / `sourceStats` / v1+v2 双读 | **保留** | 避免 V2b 前返工；来源不叫证据 |
| 刷新状态机 `/api/refresh` + 轮询 + 失败不伪装成功 | **保留并加启动探测** | V2a 的 idle/running/ok/refused/failed/timeout 可复用 |
| `hsg:open-document` → `HsgEntry` → `onOpenDocument` → 关闭 overlay | **保留并改语义** | V2a 已能在 ok 后关闭；V3 把按钮变「阅读卷宗」，standalone 不再以复制为主 |
| 中文卷宗、来源列表、复制、焦点回退、Esc 阶梯 | **保留骨架，重写密度** | 删除重复状态长文与原始字段 |
| 统计面板 | **重写口径** | 删除校验/验证/完整性/root；只留决策字段 |
| 三段弧 + 长条轨迹 | **删除** | 用户明确不要；改回三环 |
| `filtered-out` 隐藏 | **删除** | 改 `is-dimmed` |
| 药丸 HsgButton / 灰底 topbtn | **重写** | 改 icon + 数字 / 透明按钮 |
| 技术细节（卷宗/统计） | **删除** | 用户要求去校验语义；原始值不进入 UI |

---

## 3. V3 设计总则（取舍）

1. **一套几何，两种密度**：三环与节点坐标是唯一几何；收纳/展开只改「清单、标签、辐条、卷宗侧栏」的可见性，不另造图形。
2. **一套过滤，两个维度**：`view`（数据子集）与 `filter`（强调/清单子集）正交；`现状/全部` 是 filter 的两个预设，不是第二套清单模式。
3. **状态变灰，不消失**：画布与清单都保留**当前视图全部成员**；非匹配的 `is-dimmed`，仍可 hover/点击开卷宗。清单把强调行排前、灰显行排后，但**不删除行**（明确写「强调 N / 总 M · 其余灰显」）。
4. **只留人类决策字段**：状态、关键缺口、授权、来源数量、文档原文；校验/审计/哈希/root 不进 UI。
5. **按钮是控件，不是装饰**：可见即可用；不可用必须 disabled + 可见原因；入口用 icon + 数字，不用无意义药丸。
6. **卷宗是「判断 + 原文」**：不重复机械头与状态解释；原文预览取机械头之后的 N 行，完整阅读交给 IDE。
7. **4 视图是数据分区，不是四种图**：同一三环，按 family 过滤成员；不设时间视图；不为视图另造图形语言。
8. **不改契约**：V3 是 UI/DOM/本地读取；快照 v1/v2 双读；V2b 另批。

---

## 4. A · 主视图：恢复三环（精确几何）

### 4.1 页面骨架

```
.app  grid-template-rows: 48px auto minmax(0,1fr)
├─ header.topbar
│  ├─ .brand                 全局进展锚点星轨图
│  ├─ .scope-chip            范围 f37/homura-s-gun · 本批
│  ├─ nav.views[role=tablist] 全局 44 / 状态锚点 36 / 工艺锚点 5 / 其他锚点 3
│  └─ .top-actions           更新 | 统计 | 收纳 | ? | ×（仅嵌入式）
├─ section.overview
│  ├─ .filterbar[role=group] 现状 12 | 全部 | 未闭 11 | 不可判 1 | 已闭 32
│  ├─ [data-ov-critical]     关键 支撑组（授权不足）
│  ├─ [data-ov-asof]         轨迹追踪时点 11-18 11:49（刚刚）
│  └─ #filterNote            清单 12 行 · 图中其余 32 个灰显
└─ main.stage  grid: 268px | 1fr | 0（detail-open: 420px）
   ├─ section.roster          清单（无模式按钮）
   ├─ section.mapwrap         svg#map：三环 + 点 + 选中来源辐条 + 标签
   │                          loading / error / empty
   └─ aside.dossier           卷宗（detail-open 时）
```

- `[事实]` 当前 `.app` 已是三行网格（topbar/overview/stage，`constellation.html:26`），V3 不重做外壳。
- `[事实]` 当前仍有 `#trajectory`、`.traj-*`、`#glyphLayer`、`data-fold-state="collapsed"`（`constellation.html:76-91,268,316`），V3 **全部删除/改写**。
- `[设计判断]` 顶栏保留 `范围` chip，但只显示 scope + 本批，不显示 hash/生成时间。

### 4.2 精确几何（SVG viewBox `0 0 1000 700`，中心 `(500,350)`）

| 元素 | 半径 / 坐标 | 样式 | 说明 |
|---|---|---|---|
| 已闭合环 | `r=104` | 1px 细线，`rgba(90,74,52,.30)` | 内环；32 个点 |
| 未闭合环 | `r=166` | 1px 细线，`rgba(90,74,52,.28)` | 中环；11 个点 |
| 不可判定环 | `r=232` | 1px 细线，`rgba(90,74,52,.26)` | 外环；1 个点 |
| 中心空心 | `r=36` | 1px 细线，`rgba(140,130,114,.55)` | 不承载计数 |
| 中心文字 | `(500,354)` | 9px mono，`--ink4` | 仅「本批」，不写 44 |
| 已闭合环名 | 90°，`r=118` → `(500,468)` | 10px mono，`--ink2` | text-anchor middle；paint-order stroke 纸底 |
| 未闭合环名 | 150°，`r=181` → `(343.2,440.5)` | 10px mono，`--amber-ink` | 同上 |
| 不可判定环名 | 30°，`r=247` → `(713.9,473.5)` | 10px mono，`--undet` | 同上 |

- **不保留** V1 的 `r=246` 装饰圈、`r=86` seal 圈、`arc-status` 比例弧、`band-open` 56° 弧、中心「44 members」大字。理由：02 审计已把外圈/中心大字列为装饰压过决策；三环语义只需 104/166/232 + 36。
- **点分布（精确）**：
  - `angle(i,n) = -90 + 180/n + (360*i)/n`（度）；即每个状态环从正上方偏移半步，避免三环在 12 点方向完全对齐。
  - 已闭合：`r=104`，`n=32`，`i=0..31`。
  - 未闭合：`r=166`，`n=11`，`i=0..10`。
  - 不可判定：`r=232`，`n=1`，固定在 `-90°`（正上方）；`n>1` 时用同一公式。
  - 所有点视觉半径 `3.2`；命中圆 `r=10`（SVG；1440 屏幕直径约 22.7px，沿用 V1 `CLICK_HIT_RADIUS_PX=16` 的最近点判据）。
  - **无 jitter / 无半径差**：状态由环位置 + 填充表达，尺寸恒常（手册 B-11-03 / N-11-05）。
- **状态语法（单通道）**：
  - 已闭合：实心墨 `fill: var(--ink)`，`opacity:.96`。
  - 未闭合：实心琥珀 `fill: var(--amber)`，`opacity:.96`。
  - 不可判定：空心 + 虚线描边 `fill: transparent; stroke: var(--undet); stroke-dasharray: 2 2; stroke-width:1.2`。
  - 关键簇：**不叠图标、不画簇弧**；节点 `data-critical="true"`，只用于 tooltip 与总览「关键缺口」；避免第二套符号语言。
  - 选中：外圈 `.sel`（`r=6.4`）琥珀细环；hover：`.fr`（`r=9.2`）淡焦点环；均不改变点尺寸。
- **过滤变灰**：`.claim.is-dimmed .star { opacity:.18 }`，`.is-dimmed .sel/.fr { opacity:0 }`；点仍在 DOM、仍可点击；**不 `display:none`**。
- **标签**：沿用 V1 `placeLabels`：预算 6（≥1280）/ 4（≥900）/ 0（<900）；四槽位；碰撞拒绝（含其它点命中圈外扩 2px）；引线 ≤140px；文本仅 `subject.id`（18 字符截断）；`pointer-events:none`。V3 只对 **emphasized** 对象显示标签；选中对象恒有画布外焦点徽标（左下，`#focusBadge`）。
- **中心/环语义**：半径 = 状态（已闭内、未闭中、不可判外）；中心 = 本批（scope），不承载计数；计数只在上方过滤条与视图 tab。

### 4.3 收纳态 vs 展开态（同一三环）

| 元素 | 展开态（默认） | 收纳态 |
|---|---|---|
| 三环 + 44 点 | 显示 | **显示**（同一坐标与状态语法） |
| 环名 + 中心「本批」 | 显示 | 显示 |
| 左侧清单 | 显示（268px） | **隐藏**（stage 变 `0 / 1fr / 0`） |
| 风险预算标签 | 显示（6/4/0） | **隐藏**（0 标签） |
| 选中来源辐条 | 显示（仅选中） | **隐藏**（relationLayer 清空） |
| 卷宗 | 右侧 420px | 右侧浮层 360px（覆盖画布，不挤压） |
| 过滤条 | 显示 | 显示（仍可灰显/清单计数） |
| 焦点徽标 | 显示 | 隐藏（无选中） |
| 进入方式 | 默认 | 点顶栏「收纳」 |
| 退出 | — | 点「展开」；Esc 不切换 |

- `[设计判断]` **默认展开**：首屏直接看到三环 + 清单，避免 V1「默认 collapsed 但仍有清单」与 V2a「默认长条」的两种误导；收纳是用户显式动作，不是首屏形态。
- `[设计判断]` 收纳时隐藏清单是「干净」的来源；身份仍可通过 hover tooltip、点击点开卷宗、再展开清单获得。**这是需要人类确认的价值取舍（见 §12 K1）**。
- `[事实]` 收纳不再调用 `renderTrajectory`；`setFold` 不再清空 `expandedLayer`，只切 class/可见性；`layout()` 在同一 tick 重新测量。
- **收纳态可读性**：概览过滤条给出 32/11/1/12，环名给出三条语义，点云给出分布；即使无清单也能回答「多少、哪层、关键缺口」。

### 4.4 响应式

| 视口 | 舞台 | 标签预算 | 说明 |
|---|---|---|---|
| ≥1280 | 268 / 1fr / 420 | 6 | 三环完整；清单 268 |
| 900–1279 | 224 / 1fr / 380 | 4 | 清单 224；环同坐标 |
| <900 | 200 / 1fr / 0 | 0 | 卷宗全屏 fixed（沿用）；收纳时清单隐藏 |
| <760 | 纵向：概览 / 画布 260px / 清单 | 0 | 顶栏换行；无横向滚动 |

- `[事实]` 当前 CSS 已有 1150/900/760 断点（`constellation.html:230-261`）；V3 只改舞台列宽与 trajectory 删除，不新增断点体系。

### 4.5 交互与命中（无隐形热区）

- 点节点 = 选中 + 开卷宗；点空白 = **无操作**（V1 已修，V3 保持）；无整画布折叠、无透明状态带、无 grab/拖拽。
- hover 点 = `.fr` 焦点环 + tooltip（名称 / 状态 / 关键缺口 / 来源 N 条），250ms 渐显；标签不响应指针。
- 键盘：`#map` 恰 1 个 `tabindex=0`；方向键只在 **emphasized** 点间移动；Enter/Space = 开卷宗；dimmed 点可用鼠标点，但不进 Tab 序列。
- 收纳态：点仍可开卷宗（浮层）；空白仍无操作；Esc 先关卷宗，再清 filter，再发 `hsg:close`（嵌入式）。
- 折叠只经 `#foldBtn`；Esc 不折叠（V1 约束保持）。

---

## 5. B · 状态语义：单一过滤状态机

### 5.1 明确裁决：`现状/全部` 是过滤预设，不是清单模式

> **V3 只保留一套语义**：`filter` 是唯一状态；`现状` = `{open, unknown}` 的预设，`全部` = `all`。原「现状 12 / 全部 44」清单模式按钮**删除**；清单只是 filter 的强调/排序投影（不删行），不再有自己的 mode。

`[事实]` V2a 同时存在 `rosterMode=attention|all` 与 `statusFilter` 两套（`constellation.js:90,960-1002,1173-1215`），导致「筛选作用于 which」「现状是否受筛选影响」等歧义；V3 用单枚举消除。

### 5.2 状态枚举与转移

```
type Filter = 'all' | 'current' | 'open' | 'unknown' | 'closed'

初始: all
click current   -> current（= open ∪ unknown）
click open      -> open
click unknown   -> unknown
click closed    -> closed
click all       -> all
click active    -> all（再点取消）
view 切换       -> filter 不变
Esc             -> dossier -> filter=all -> close overlay
```

- **唯一例外**：点击当前 active 的 `current/open/unknown/closed` 回到 `all`（toggle off）；点击 `all` 永远 `all`。
- `现状` 不是独立状态：它由 `open + unknown` 计算，`data-filter="current"`；`data-filter` 永远只有一个值。
- 过滤不改变 `view`；`view` 不改变 `filter`。

### 5.3 三个集合（避免「消失/换图」）

| 名称 | 定义 | 消费者 |
|---|---|---|
| `viewClaims` | 当前视图的 family 子集 | 画布点云（**全部渲染**）、视图计数 |
| `emphasizedClaims` | `filter` 匹配的 `viewClaims` | 标签预算、roster 排序优先、键盘、计数 |
| `dimmedClaims` | `viewClaims - emphasizedClaims` | 画布/清单 `is-dimmed`、`data-dimmed-claims` |

- **画布**：`dimmed` 仍显示（opacity .18），不 `display:none`；点击 dimmed 节点仍开卷宗（filter 不变）。
- **清单**：列 `viewClaims` 全部行；`emphasized` 行排前（风险排序），`dimmed` 行排后并灰显；不删除行。`#filterNote` 明写「强调 N / 总 M · 其余灰显」。
- **标签**：只给 `emphasized` 的风险前 N；选中对象即使被 dim 也显示焦点徽标（画布外），但不显示画布内标签。
- **键盘**：`tabindex=0` 只在 emphasized 中轮转；dimmed 点鼠标可点、不进 Tab。

### 5.4 DOM / 属性契约（页面内，非公共契约）

| 属性 | 值 | 用途 |
|---|---|---|
| `#app[data-filter]` | `all/current/open/unknown/closed` | 单一过滤真相 |
| `#app[data-fold-state]` | `expanded/collapsed` | 两态 |
| `#app[data-view]` | `global/state/craft/other` | 视图 |
| `.claim[data-emphasis]` | `match/dim` | 点灰显 |
| `#app[data-emphasized-claims]` / `[data-dimmed-claims]` | 数字 | 探针 |
| `#overview [data-filter]` | 5 个按钮 | 唯一过滤控件 |
| `#rosterList [data-roster-claim]` | 仅 emphasized | 清单 |
| `#filterNote` | 人话 | 「强调 N / 总 M · 其余灰显」 |

- **删除**：`data-status-filter`、`data-roster-mode`、`.filtered-out`、`#filterChip`、`#rosterFilters`。
- `aria-pressed`：只在 5 个 filter 按钮上；恰一个 `true`。视图 tab 用 `aria-selected`；节点用 `aria-current`。

### 5.5 计数口径（一事实一处）

| 数字 | 唯一出口 | 说明 |
|---|---|---|
| 44（本批） | `全局` tab 的 `[data-view-count=global]` | 中心不写 44；全部按钮不写 44 |
| 36 / 5 / 3 | 三个视图 tab | 视图总数 |
| 32 / 11 / 1 | 过滤条三个状态按钮 | 当前视图内状态计数；切视图后重算 |
| 12（现状） | 过滤条「现状」 | `open+unknown` 派生；`#filterNote` 解释 |
| 强调 N / 总 M | `#rosterCount` / `#filterNote` | 当前 filter 的 emphasized 数 / view 总数（清单始终 M 行） |
| M（灰显） | `#filterNote` | view - emphasized |
| 关键缺口 | 总览 `[data-ov-critical]` | 只在总览；卷宗可重复一次「所属」 |
| as-of | 总览 `[data-ov-asof]` | 只在总览；按钮 tooltip 可复用 |

### 5.6 边界

- 视图为空（理论不会）：显示「该视图暂无锚点」，不画假星座；过滤条计数为 0。
- 过滤无匹配：清单仍列 M 行但全部 dim；`#filterNote` 写「本视图没有「X」· 全部灰显」；画布全部 dim；不自动切 filter。
- 切视图导致选中不在新视图：关闭卷宗、清选中（V2a 已如此）；filter 保留。
- 刷新后：保留 view/filter；若选中仍存在且匹配则重开卷宗，否则关闭。
- **不引入**：「现状/全部」独立列表模式、按状态换图、按状态重排坐标（过滤只改透明度，不改坐标）。

---

## 6. C · 去校验语义（字段减法）

### 6.1 可见文本禁用词（首屏 / 统计 / 卷宗 / 帮助）

```
证据  校验  交叉校验  独立审计  oracle  audit  sha256  root
一致性  完整性  验证有效  验证可疑  V 可疑  S=  V=  I=  C=
代次  carrier  position_ok  provenance
```

- `[设计判断]` 允许词：`来源`、`来源 N 条`、`授权`、`关键缺口`、`状态`、`已闭合/未闭合/不可判定`、`轨迹追踪时点`。
- `[事实]` V2a 仍在统计里显示「验证/完整性/校验/oracle/audit」，卷宗显示 `状态：完整性…验证…完备性…`（`constellation.js:1449-1451,1711-1756`），V3 全删。
- 实现上 `member.evidence` / `views.evidence` 仍在数据层（V1），但 UI 只经 `sourcesOf` 读取并显示「来源」；DOM 闭合态不含 `evidence` 文本（技术细节删除，无需懒加载）。

### 6.2 删除表

| 位置 | 删除 | 保留/替代 |
|---|---|---|
| 总览 | root/hash/生成器/文档根/`V 可疑`/`oracle` | 状态 3 计数 + 关键缺口 + as-of + 现状 |
| 统计 | 「验证」段（完整性/有效/可疑）、「校验」段（oracle/audit/一致）、「有来源 44/44」 | 授权 / 声明 / 文档类别 / 来源引用与去重 / 簇 |
| 统计技术细节 | `#statsTechnical`、`#provPanel`、root/document_root/schema/producer/生成时点复制 | 全删；生成时点已在总览 |
| 卷宗 | 状态四分量（I/V/C/S）、`claim_type` 标签、文档类别、代次、carrier、position_ok、asserted_status、技术细节、来源 hash | 状态 pill + 1 行判断 + 所属 + 授权 + 文档 + 原文 + 来源折叠 |
| 帮助 | 「证据」「独立验证数」「校验」 | 「来源」「授权」；8 段内 |
| 按钮/tooltip | `oracle`、`root` | 待看数、未闭/不可判/已闭、as-of |

### 6.3 统计重算（当前快照，值现算不硬编码）

| 分区 | V3 内容 | 当前值 | 数据来源 |
|---|---|---|---|
| 簇 | `簇 N`（不重复总锚点） | 2 | `clusters.length` |
| 授权 | 人类 / GN-004 / 未授权 | 35 / 8 / 1 | `counts.authority`（缺失时从 members 现算） |
| 声明 | 闭合 / 支撑 | 30 / 14 | `counts.claim_type`；`evidence→支撑` 显示映射 |
| 文档类别 | 闭合 / 支撑 / 延后 | 30 / 13 / 1 | `members[].doc_kind` |
| 来源 | 引用 N 条 · 不同来源 M 个 | 184 / 55 | `views.sources ?? views.evidence`；缺失时从 members 现算 |

- **删除**：完整性 43/1、验证 32/12、校验一致/44 行、有来源 44/44、root/sha、generated_at 原始值（总览已有 as-of）。
- `[事实]` `sourceStats` 已能从 v1/v2 现算 184/55（`real_model.js:106-148`），V3 直接复用，不再显示 `present/total`。
- `[设计判断]` 「来源 184/55」是唯一出现该数字的地方；「状态 32/11/1」只在过滤条；「授权 35/8/1」只在统计；「文档类别 30/13/1」只在统计。无重复计数。
- 缺失字段：整行不渲染（不写 `—` / `0`）；`counts.claims` 与 `members.length` 不一致时页面 fatal（沿用 `assertRealSnapshot`）。

### 6.4 技术细节策略

- **删除**卷宗 `#dosTechnical` 与统计 `#statsTechnical`。用户要求「删除无决策价值字段」；保留折叠技术细节仍会诱导打开，且实现成本高于收益。
- 如果未来需要调试：通过快照 JSON / 探针读取，不进入产品页面。**不在 UI 里留后门**。

---

## 7. D · 按钮：图标 + 数字，一个控件一个效果

### 7.1 Cherry 顶栏 `HsgButton`（入口）

**参考对象（事实）**：`ClusterTreeTrigger` 是透明 icon-only 按钮：`ListTree size=16` + 状态点/呼吸 + tooltip（`ClusterTreeTrigger.tsx:165-202`）。V3 采用同样的「图标即入口」语言，但**不呼吸**（锚点静态，不伪装活性，手册 N-11-01）。

```
[orbit 图标 16px] [12]      ← 透明按钮，28px 高，无填充；hover 只出 hairline
```

| 项 | 规格 |
|---|---|
| 图标 | orbit：椭圆 + 2 个点（复用 V2a `OrbitIcon` 造型，缩到 15–16px） |
| 数字 | `open + unknown`（待看数）；当前 = **12**；`data-hsg-attention="12"` |
| 颜色 | `open>0` 琥珀；`open=0 & unknown>0` 灰；全闭墨；unreachable 空心灰 |
| 背景 | **无**（透明）；hover/focus 只加 1px 边框；**不要深色药丸** |
| tooltip（4 行） | `全局进展锚点星轨图` / `待看 12 · 未闭 11 · 不可判 1 · 已闭 32` / `轨迹追踪时点 11-18 11:49（刚刚）` / `点击查看` |
| aria-label | `打开全局进展锚点星轨图（待看 12）` |
| unreachable | 图标灰 + 无数字；点击只出 toast「星轨页未启动：请运行 serve.py」，**不打开空白 iframe** |
| 动效 | 无呼吸、无闪烁、无扫光 |

- `[事实]` 当前 `HsgButton` 计算了 `attention = open+unknown`（`HsgButton.tsx:77`），但显示为文本「星轨」+ 状态点；V3 把该数字直接露出，文本移入 tooltip。
- `[设计判断]` 数字放右侧、11px mono、`font-variant-numeric: tabular-nums`；不要圆形红点徽标（像未读消息，语义不符）。

### 7.2 页面 topbar（与入口同语言）

| 控件 | 图标 | 文案 | 状态/行为 |
|---|---|---|---|
| 更新 | `rotate-cw` | `更新` | `idle` 可点；`probing` disabled；`running` disabled +「追踪中…」；`unavailable` **disabled + 可见「未接线」**；`ok/refused/failed/timeout` 短文案 |
| 统计 | `bar-chart` | `统计` | `aria-expanded`；打开面板 |
| 收纳/展开 | `minimize-2` / `maximize-2` | `收纳` / `展开` | 只切两态；不碰 filter/view |
| 帮助 | `?` | 无（icon） | `aria-label=说明与边界` |
| 退出 | `×` | 无（icon） | 仅嵌入式；发 `hsg:close` |

- 样式：28px 高、透明底、14px 图标 + 11px 文案、hairline hover；**删除**当前 `.topbtn` 的无背景文字按钮与 `.view-tab` 的选中底色（改为 hairline + 色字）。
- **未接线判定（F7）**：启动时 `GET /api/refresh`（2s 超时）：
  - 204/200 → 端点存在，`idle` 可点；
  - 404/网络失败 → `unavailable`；按钮 `disabled=true`、`aria-disabled=true`、`data-refresh-state="unavailable"`；top-actions 内显示 `#refreshHint`「更新未接线：需 serve.py」；`title` 同文；
  - `file://` → 同 unavailable；
  - **不允许**按钮看起来可点、点了才报错。
- `[事实]` V2a 只在点击后 404 才变 unavailable（`constellation.js:1862-1866`），V3 前移到启动探测。

### 7.3 「阅读卷宗」：收起整个星轨 UI → IDE 定位

**按钮语义（F7）**：

- 卷宗主按钮文案固定 `阅读卷宗`（不再叫「打开锚点文档」）。
- 点击 → `postMessage({type:'hsg:open-document', path: document_ref, anchor_id})`；宿主 `onOpenDocument`：
  1. `idePanelStore.isHostActive()` 为真 → `requestJump({path, source:'anchor_doc'})`；
  2. 回 `{ok:true}`；
  3. `HsgEntry` 收到 ok → `setOpen(false)`，**整个星轨 overlay 收起**，焦点回 trigger。
- 失败（`ok:false` / 超时 8s）→ 页面保留，卷宗内 `#dosDocNote` 显示「IDE 未能定位，页面已保留」；**不复制路径冒充成功**。
- **standalone（无宿主能力）**：按钮 **disabled** + `#dosDocNote`「需在 Cherry IDE 中打开；当前为独立页面」；旁边保留一个**次要**「复制路径」工具按钮（不是主按钮，不自动复制）。
- 嵌入式但 `hostCapabilities.openDocument=false`：同 standalone。
- 路径校验：仓库相对、无 `..`/scheme/反斜杠、≤1000 字符；宿主仍二次校验。

`[事实]` V2a 的 `paintDocButton` 在无 IDE 时把主按钮文案改成「复制路径（IDE 未接入）」（`constellation.js:1416-1429`），点击直接 `copyPathWithHint`（`:2262-2269`）。这正是用户说「不是复制路径」要改的行为。

### 7.4 统一按钮语言（验收）

- 入口、topbar、卷宗主按钮、清单行、过滤条、视图 tab 全部有：hover 产物、`:focus-visible` 环、`aria-label/title`、disabled 语义。
- **删除**：灰底药丸、无效果控件、隐形热区、`grab` 光标、`aria-pressed` 误用于「打开卷宗」。
- 每个「看起来可点」的元素必须有效果；每个有效果的元素必须有可见形态。

---

## 8. E · 卷宗：必要信息 + 机械头后原文预览

### 8.1 必要字段 / 删除字段

| 字段 | 处置 | 理由 |
|---|---|---|
| `subject.id`（名称） | **必要** | 身份；标签/清单兜底 |
| 状态（已闭合/未闭合/不可判定） | **必要** | 唯一判断 |
| 一句话判断 | **必要**（模板 1 行） | 未闭「不能当作已完成」；不可判「不能当作已闭合，也不能推断为未闭合」；已闭「判定为已完成」 |
| 所属簇 + 关键缺口/授权不足 | **必要** | 组级风险 |
| 授权（人类 / GN-004 / 未授权） | **必要** | 回答「谁批准的」；不是校验 |
| 文档路径（basename + 完整 path title） | **必要** | 阅读卷宗定位 |
| 原文预览（机械头后 18 行） | **必要** | 用户明确要求 |
| 来源（N 条，折叠） | **保留但折叠** | 回答「凭什么」；默认不占首屏 |
| 复制 id / 复制路径 | **次要工具** | 不是主动作 |
| `claim_type` / `family` 标签 | **删除** | 分类已在视图/簇；重复 |
| 文档类别（closure/support/deferred） | **删除** | 无决策价值 |
| 代次 / carrier / position_ok / asserted_status | **删除** | 机械实现细节 |
| S/V/I/C 原始值 / 「完整性/验证/完备性」 | **删除** | 校验语义；用户明确去 |
| 来源 hash | **删除** | 无人类决策价值；不显示 sha256 |
| 技术细节 disclosure | **删除** | 见 §6.4 |
| 「引用存在≠逐份核验」长句 | **压缩**为来源折叠标题的副文案「引用存在」 | 避免每篇重复 |

### 8.2 卷宗布局（精确 DOM）

```html
<aside class="dossier" id="dossier" hidden aria-label="锚点卷宗">
  <div class="dos-scroll">
    <div class="dos-head"><span>卷宗</span>
      <button class="dos-close" data-dos-action="close" aria-label="关闭卷宗">×</button>
    </div>
    <div class="dos-title">
      <h2 id="dosName" tabindex="-1"></h2>
      <span class="pill" id="dosPill"></span>
    </div>
    <p class="dos-verdict" id="dosVerdict"></p>
    <div class="dos-meta">
      <div><span class="g">所属</span><span id="dosCluster"></span></div>
      <div><span class="g">授权</span><span id="dosAuthority"></span></div>
      <div><span class="g">文档</span><span class="mono" id="dosDocPath"></span></div>
    </div>
    <div class="dos-actions">
      <button class="dos-primary" id="dosDocLink" data-dos-action="document">阅读卷宗</button>
      <button class="dos-mini" data-dos-action="copy">复制 id</button>
      <button class="dos-mini" data-dos-action="copy-path">复制路径</button>
    </div>
    <p class="dos-note" id="dosDocNote" hidden></p>
    <section class="dos-preview" aria-label="原文预览">
      <div class="dos-preview-head">
        <span>原文预览</span>
        <span id="dosPreviewMeta" class="mono"></span>
        <button id="dosPreviewMore" type="button" hidden>再读 18 行</button>
      </div>
      <pre id="dosPreviewBody" data-preview-state="idle"></pre>
    </section>
    <details class="dos-sources" id="dosSourcesDetails">
      <summary>来源 <span id="dosSourcesCount">0</span> 条（引用存在）</summary>
      <div id="dosSources"></div>
    </details>
  </div>
</aside>
```

- 卷宗宽度：展开 420px / 1260 以下 380px / <900 全屏 fixed 100%（沿用 V1/V2a）。
- 收纳态：卷宗改为 `position:absolute; right:16px; top:16px; width:min(360px, calc(100% - 32px)); max-height:calc(100% - 32px)` 浮层，不挤压三环。
- 焦点：打开卷宗焦点到 `#dosName`；关闭回触发元素（V1 已修）；Esc 关闭。
- 卷宗高度：`overflow:auto`；`pre` 最大高 46vh（可滚），不把页面撑爆。

### 8.3 原文预览：取哪一段

**目标**：跳过顶部机械头（`# 标题` + `anchor-header` JSON 块）与紧随其后的重复状态 blockquote/映射元数据，展示**正文前 18 个非空行**。

**算法（确定性，逐篇可复算）**：

```
1. 读取 document_ref 文本（UTF-8，去 BOM），按 /\r?\n/ 分行。
2. 若第 1 行以 "# " 开头 → 丢弃。
3. 找第一行匹配 /^```anchor-header\s*$/；从该行起找下一个 /^```\s*$/；
   两者都存在 → 丢弃这段（含围栏）；否则从第 1 行开始。
4. 跳过开头空行。
5. 若接下来是连续 blockquote（行首 ">"）且块内包含
   "claim_type=" 或 "status=" 或 "scope=" 或 "状态锚点" → 整块丢弃。
6. 跳过开头空行。
7. 丢弃连续的元数据 bullet：
   /^- \*\*(task 标题|来源目录|映射来源|生成器)\*\*：/
8. 从当前位置取前 18 个「非空行」作为预览；保留原行文本（不渲染 Markdown、
   不剥 bullet），空行折叠为单空行。总字符上限 2000，超出截断并标 truncated。
9. 记录起始行号（1-based，相对原文件）与总行数，显示在 meta：
   "机械头后 · 第 59–76 行 / 共 143 行"。
```

- **示例（事实）**：`converge-s3a-runtime.md` 共 143 行；机械头为 1–58 行；第 60–62 行是重复状态 blockquote；64–67 行是映射元数据；算法从第 69 行「## 一、本文件是什么」开始预览。
- **不显示**：机械头 JSON、`body_hash`、`evidence` 字段、hash、root、schema。预览是「人话正文」，不是校验视图。
- **再读 18 行**：本地追加，最多 72 行 / 4000 字符；不重新 fetch；超出显示「预览到此为止，完整阅读见 IDE」。
- **失败**：404/网络/非 `.md`/路径越界 → `data-preview-state="unavailable"`，正文显示「原文预览需本地服务；请用「阅读卷宗」在 Cherry 中打开」；不影响卷宗其他字段。

### 8.4 取文件的能力边界（静态 8779 / 宿主）

| 运行形态 | 取法 | 边界 |
|---|---|---|
| 8779 本地服务（当前 dev） | `fetch(documentHref(claim))`；`serve.py` 以 `REPO_ROOT` 为根（`serve.py:430`） | 同源；只读；按 `document_root` 前缀 + `.md` + 无 `..` 校验；响应 >2MB 拒绝 |
| 嵌入式 Cherry（iframe 8779） | 同上；iframe 源仍是 8779 | 不需要宿主能力；宿主只负责 IDE 跳转 |
| standalone `file://` | fetch 失败 | 预览显示 unavailable；「阅读卷宗」disabled + 说明 |
| 未来打包进 app（非 8779） | 需宿主 `hsg:read-document` 能力（**V3 不做**） | 若做，属于 host 协议扩展，走 G-B / s0601 |

- **不做**：新 `/api/document` 端点（当前 serve 根已够；新增端点会增加服务面与路径审计成本）。若后续打包/权限需要，再单开。
- **安全**：路径必须 `startsWith(document_root + '/')`、`.md`、无 `..`/反斜杠/scheme/绝对路径、长度 ≤1000；仅 GET；不写。
- **缓存**：按 claim id + generated_at 缓存正文；刷新成功清空；选中切换用 `AbortController` 取消旧请求，避免旧响应覆盖新卷宗。

### 8.5 卷宗密度验收

- 任一成员卷宗：可见文本 ≤ 12 行（不含预览） + 预览 18 行；无重复状态长文、无 S/V/I/C、无「证据」、无技术细节。
- 44 篇抽查：预览均非空（若某篇无正文，显示「正文为空」整行，不伪造）。
- 760 宽：卷宗全屏，预览可滚，关闭回触发元素；无横向滚动。

---

## 9. F · 4 视图与过滤的统一模型

### 9.1 视图定义（保留 V2a 裁决）

| tab | 集合 | 当前计数 | 说明 |
|---|---|---|---|
| 全局 | 全部 members | 44 | 总数唯一出口 |
| 状态锚点 | `family=state` | 36 | |
| 工艺锚点 | `family=craft` | 5 | |
| 其他锚点 | 非 state/craft | 3 | 标题「其他 = 总锚点 − 状态 − 工艺」；不硬编码 structural |

- 无时间视图；不显示任务/来源/责任伪视图。
- 视图切换：`app.dataset.view`；选中不在新视图 → 关卷宗；filter 保留；重绘三环（成员数变，角度重排）；计数现算。
- 视图 tab 的 `aria-selected` 唯一；左右箭头/Home/End 移动。

### 9.2 视图 × 过滤（统一模型）

```
view     = 数据子集（family）
filter   = 强调 + 清单子集（status/scope）
canvas   = viewClaims 全部（dim 非匹配）
roster   = emphasizedClaims
labels   = top-N(emphasizedClaims) + selected
counts   = tab: view total; filter bar: view 内 status; note: emphasized / dimmed
```

- **冲突解决**：不存在「视图=状态」的复合枚举；`view=craft` + `filter=closed` 合法，结果是 craft 内的 closed 强调、其余 dim；清单仍列全部 craft 行（closed 排前）；若无 closed，清单全 dim + 说明。
- **不做**：视图切换自动清 filter（V2a 会保留，V3 也保留）；视图切换自动展开（已默认 expanded）；视图切换换图形（同一三环）。
- **其他锚点** 只是 family 兜底，不是「杂项」垃圾桶文案；技术细节不显示原始 `structural`。

---

## 10. 交互、可访问性与状态机汇总

### 10.1 主状态机

```
boot(loading)
  ├─ fetch snapshot fail -> error（红条 + producer 命令，不白屏）
  └─ ready
       ├─ fold: expanded(default) <-> collapsed（仅 #foldBtn）
       ├─ view: global|state|craft|other（tab）
       ├─ filter: all|current|open|unknown|closed（5 按钮；单值）
       ├─ dossier: closed <-> open(claim)（点节点/清单行；Esc/×）
       ├─ stats: closed <-> open（#statsBtn；Esc/×）
       ├─ help: closed <-> open（?；Esc/关闭；焦点陷阱）
       ├─ refresh: probing -> idle|unavailable -> running -> ok|refused|failed|timeout -> idle
       └─ document: idle -> pending -> ok|failed|blocked（host capability）
```

### 10.2 Esc 阶梯（唯一、可预期）

1. 帮助打开 → 关帮助；
2. 统计打开 → 关统计；
3. 卷宗打开 → 关卷宗（焦点回触发）；
4. filter ≠ all → filter=all（不清 view）；
5. 嵌入式 → 发 `hsg:close`（宿主卸载 overlay）；standalone → 无操作（`announce("已在总览")`）。
- **Esc 永不折叠**；**Esc 永不切视图**；折叠只经按钮（V1 约束）。

### 10.3 可访问性

- 所有控件有 `role` / `aria-label` / `title` / `focus-visible`。
- `#map [tabindex=0]` 恰 1；dimmed 不进入 Tab；方向键只在 emphasized 间。
- 帮助焦点陷阱；卷宗/统计打开时焦点进入，关闭回触发。
- `aria-pressed` 仅 filter；`aria-selected` 仅 tab；`aria-current` 仅选中节点/行。
- 三视口无横向滚动；`prefers-reduced-motion` 下无过渡。

### 10.4 空态/错误/加载

- 加载：「正在读取锚点轨迹…」+ `aria-busy=true`；
- 快照坏：红条 + 错误卡 + producer 命令，不白屏；控件 disabled；
- 视图空：「该视图暂无锚点」，不画假星座；
- 预览失败：卷宗其他字段照常，预览区说明；
- 宿主握手失败：HsgEntry 角落 chip（沿用 V2a）「星轨页未响应 · 关闭/重试」。

---

## 11. 与契约的关系

| 对象 | V3 关系 | 说明 |
|---|---|---|
| `real_snapshot.json` v1 | 只读；UI 仍读 `evidence` 经 `sourcesOf` 映射 | 不改 producer |
| v2（未来 `sources`/`support`） | `sourcesOf` / `claimTypeLabel` 已双读 | V2b 落地后 UI 无需改主逻辑；统计读 `sources_present` |
| `document_ref` 原文 | 只读 GET 仓库相对路径；`serve.py` 根 = `REPO_ROOT` | 不新增端点；不改 schema |
| `hsg:open-document` host 协议 | 沿用 V2a 字段；无新增 | G-B（落 `public/schema/`）仍未决，V3 不扩大债务 |
| `onOpenDocument` / `requestJump` | 沿用；成功卸载 overlay | 不新 API |
| 过滤/折叠/统计 | UI 内部语义 | 不写快照、不改 public |
| V2b 机械头迁移 | **V3 不依赖、不启动** | 未闭合项如实登记 |

- **禁止**：以 V3 设计为由改 `public/`、44 篇机械头、`classification.json`、`oracle_frozen.json`、`state44.json`；V3 不碰 V2b。
- **V3 完成 ≠ V2b 完成**；人类界面无「证据」不等于机械头已改名。

---

## 12. 未决点 / 人类裁决岔路

### 12.1 必须人类裁决（价值取舍，影响身份可达）

| # | 岔路 | 选项 | 本叶建议 | 影响 |
|---|---|---|---|---|
| K1 | **收纳态是否隐藏左侧清单** | A 隐藏（本文默认，画面最干净） / B 保留 12 行现状清单（身份常驻） | **A**，因为用户要「收纳更干净」；身份可由 hover/点开/展开获得 | 若选 B，收纳态仍占 200–268px，干净度下降 |
| K2 | **「现状/全部」是否接受「过滤预设」** | A 统一为 filter（本文默认） / B 保留独立清单模式 + status filter（V2a 双语义） | **A**，因为用户要求「不要两套语义」 | 若选 B，需重新定义「现状受不受状态筛选影响」，否则歧义回归 |
| K3 | **standalone「阅读卷宗」** | A disabled + 说明 + 次要复制（本文默认） / B 主按钮直接复制路径 | **A**，因为用户明确「不是复制路径」 | 若选 B，回到 V2a 被点名行为 |

### 12.2 设计选择（本叶已定，若人类否决再改）

- **默认展开**：首屏三环 + 清单；收纳是显式动作。若人类要「默认最干净」，改默认 collapsed（一行配置），但身份可达性下降。
- **dimmed 点仍可点**：不消失、可变灰、可开卷宗；若人类要「过滤后不可点」，改为 inert（会削弱“不是消失”的可探索性）。
- **环名不带计数**：计数在过滤条；避免中心/环重复。若人类要环上计数，必须删过滤条对应数字，保持一事实一处。
- **删除技术细节**：不保留折叠后门；若人类要调试，走快照/探针。
- **原文预览 18 行**：初始 18、再读 18、最多 72；若人类要更短/更长，改常量 `PREVIEW_LINES`。
- **其他锚点**：保留，定义 = 非 state/craft。

### 12.3 未闭合（设计层）

- 真实 Cherry/Electron 的 `requestJump` 定位与 overlay 收起仍需人类真机签收（V2a 遗留 `UNDECIDABLE`）。
- host 协议未落 `public/schema/`（G-B 债）；V3 不解决。
- 打包进 app 后的原文预览需要宿主读取能力；V3 只覆盖 8779 dev。
- 1e6 规模、跨坐标缩放/平移、深链、跨视图 id 归一：V3 不做。

---

## 13. 反馈 → 设计 → 验收映射

| 反馈 | 设计节 | 可执行验收（V3） |
|---|---|---|
| F1 三环回滚、无长条 | §4.2/§4.3 | `#trajectory`=0；`#map circle.ring` 三环 r=104/166/232；collapsed 仍有 44 个点 |
| F2 两态差异 | §4.3 | collapsed：清单隐藏、标签=0、辐条=0、点=44；expanded：清单可见、标签≤预算、辐条=选中来源数 |
| F3 状态灰显不消失 | §5.3/§5.4 | 点「未闭」后 `[data-emphasis=dim]`=33、`[data-emphasis=match]`=11、DOM 点数=44；无 `display:none` |
| F4 现状/全部统一 | §5.1/§5.2 | `[data-filter]` 单值；`aria-pressed=true` 恰 1；无 `data-roster-mode`；清单行=view 全部、行带 `data-emphasis` |
| F5 去校验/重算统计 | §6 | body 可见文本不含禁用词；统计只有 5 区；无 `#statsTechnical` |
| F6 按钮 icon+数字 | §7.1/§7.2 | HsgButton 无背景填充、含数字 12、tooltip 4 行；topbar 按钮 icon+label；无 `.pill` 入口 |
| F7 刷新 disabled/阅读卷宗 | §7.2/§7.3 | 无 `/api/refresh` 时 disabled + 可见原因；embedded mock：点击「阅读卷宗」发 `hsg:open-document` 且 overlay 卸载；standalone disabled + 说明、无 clipboard 调用 |
| F8 卷宗密度/原文 | §8 | 卷宗可见文本 ≤12 行（不含预览）+ 18 行预览；无 S/V/I/C/证据/技术细节；44 篇预览非空；来源折叠 |

---

## 14. 交接（三段）

- **(1) 工程过程**：读用户 8 条反馈（提炼）→ 读 V1 最终实现与两份回滚、V2a 当前实现与 `08` 独立复验、`05/06`、手册 11、`01/02`、快照、`ui/README`、`HsgEntry/HsgButton`、`ClusterTreeTrigger` → 形成三环几何、单一过滤、去校验、按钮、卷宗、4 视图判断 → 写本文件与 `10_v3_ui_implementation_plan.md`。
- **(2) 交接状态**：**设计已交付**；未改任何产品代码/UI/数据/`public/`/`.eureka/`/四锚/Homura prompt；未启停 dev/核/桥；未跑 live/1e6。V3 可进入施工计划评审；K1/K2/K3 待人类裁决。
- **(3) 最终结果**：明确「V1 三环恢复 + 无长条 + 状态变灰 + 按钮 icon+数字 + 阅读卷宗收起 UI + 原文预览 + 无校验」的可执行设计；每条对应用户反馈（§13）；未宣称 V3 已实现或已获批准；V2b 仍未闭合。
