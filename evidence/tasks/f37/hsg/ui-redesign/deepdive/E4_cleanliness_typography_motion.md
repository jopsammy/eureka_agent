# E4 · 洁净度 / 排版 / 动效 / 响应式

> 性质：**只读设计收敛**（B1 Celestial Atlas 深化 · E4 specialist 面）。未修改任何代码/样张，未启动 dev/核/桥，未跑任何测试，未弹窗。本文是唯一写面。
> 唯一推荐：**「纸面账本星图」**——纸面保留，星图退为背景，排版承担主要信息。以下所有数值为单一定论，不提供并列方案；被否决项集中在 §2 并明确否决。
> 依据：`samples/B_variants/atlas/{NOTES.md,index.html}`、三张 1600×980 / 1100×760 截图、`audit/ui_diagnosis.md`（DC-1/4/9/10/11/12、P2-5）、`audit/cluster_tree_principles.md`（P2.1–2.5、P7.1–7.4、P8.1–8.4、P9.3–9.5）、`data/archive86.js`（已核对，不重推）。

---

## 0. 一句话定论

**把「星空」从信息载体降级为方位提示，把「排版」升级为信息载体。** 具体：标签去框改裸字等宽、去网格留外框、去旋转铭文、去掉三问条/面包屑行/常驻 chip 条三整行噪音，HUD 收敛为 44 + 44 + 28 三段；archive 86 全静态（0 循环 / 0 rAF 空闲 / 0 粒子），一次性动效只用 160 / 240 / 320 三档。

---

## 1. 提案（单一定论）

### 1.1 字体系统

**三条硬规则**（先于字号表）：

1. **家族按"内容性质"分，不按"装饰"分**：`serif` 只给**地名/品牌**（纯拉丁字形）；`mono` 给**一切标识符与数字**（anchor_id、hash、source_file、计数）；`sans` 给**一切叙述与 UI**。理由：Georgia 默认使用**旧式数字**（`20260905` 会高低错落），而本数据集 12 个关键标签里 8 个含长数字串——用 serif 排 id 是排版缺陷，不是风格。
2. **中文永远走 sans**：serif 栈只列拉丁字形，CJK 自然回落到 sans 栈（Windows 宋体在 11–13px 发糊，明令不用宋体）。
3. **字号阶梯只有 5 级：11 / 12 / 13 / 15 / 19，最小 11px**。相邻层级**不得只靠 0.5px 字号差**，必须同时改变 ≥2 个维度（size / weight / family / color / letter-spacing）。这直接消灭当前 `10.5 / 10.8 / 11 / 11.5 / 12` 五种近邻字号造成的"全 11px 平铺"。

| 角色 | family | size / weight | line-height | letter-spacing | color | 备注 |
|---|---|---|---|---|---|---|
| 品牌 brand | serif | 15 / 600 | 20 | .02em | ink | 只放 "Homura-s-gun · 纸面星图" |
| 顶栏元数据 sub | sans + tabular | 11 / 400 | 16 | 0 | ink3 | 单行，超宽按档位截短（不省略号） |
| verdict 数字 | sans tabular | 19 / 600 | 22 | -.01em | 见 1.3 状态色 | 74 / 8 / 4；单一最大字 |
| verdict 单位 | sans | 11 / 500 | 16 | .02em | ink3 | 不可判定 / 未闭合 / 已闭合 |
| shell name | serif | 13 / 600 | 18 | .08em（大写） | ink2 | OPEN · 12 / PLACEHOLDER · 62 / UNBACKED · 12 |
| shell 计数副行 | sans tabular | 11 / 400 | 16 | 0 | ink3 | 未闭合 8 · 已闭合 4 |
| **claim label** | **mono** | **12 / 400** | **15** | **0** | ink | 裸字 + 3px 纸色 halo，无底板无边框 |
| key（字段名） | sans | 11 / 500 | 16 | .01em | ink3 | 卷宗 dt、sumcard k |
| value（字段值） | sans | 12 / 400 | 17 | 0 | ink | 卷宗 dd、列表行 |
| id / hash / source_file | mono | 11 / 400 | 16 | 0 | ink2 | 仅出现在卷宗与折叠区 |
| panel title | sans | 13 / 600 | 18 | .01em | ink | 总览 / 状态：未闭合 · 8 条 / Claim 卷宗 |
| panel body | sans | 12 / 400 | 18 | 0 | ink2 | 段间距 12 |
| section header | sans | 11 / 600 | 16 | .08em（大写） | ink3 | 左栏 group 标题（SCOPE / 状态 / 桶） |
| metadata / 底栏 | sans tabular | 11 / 400 | 16 | 0 | ink3 | 数字 tabular-nums 强制 |
| button / chip | sans | 11 / 500 | 16 | .02em | ink | 高度 ≥ 26，内边距 8×12 |
| tooltip 标题 | mono | 12 / 500 | 16 | 0 | ink | anchor_id 原样，不截断 |
| tooltip 字段 | sans | 11 / 400 | 15 | 0 | ink2 | 仅 3 行 |

**字体栈（系统字体，禁止 webfont）**：

```
--font-display: Georgia, "Times New Roman", "PingFang SC", "Microsoft YaHei", serif;
--font-ui:      -apple-system, "Segoe UI", "PingFang SC", "Microsoft YaHei", system-ui, sans-serif;
--font-mono:    ui-monospace, "Cascadia Mono", Consolas, "SFMono-Regular", monospace;
```

> 单行 40 字符 id 在 mono 12px（字宽 ≈7.2px）下需 288px；标签宽 192px ⇒ 2 行 56 字符容量 > 40 字符上限 ⇒ **本数据集 100% 不出现 2 行以上，不出现省略号**。

### 1.2 间距与 HUD（可验收）

**间距尺度唯一**：`{0, 2, 4, 8, 12, 16, 20, 24, 32}`。所有 padding / margin / gap 取值必须落在此集合内（当前 5/6/7/9/10 混用的写法全部改）。高度与宽度不受该尺度约束，单独列出。

| 区块 | 高度 / 宽度 | 内边距 | 内容上限 | 说明 |
|---|---|---|---|---|
| 页面 padding | — | 12 / 16 / 10（上/左右/下） | — | 1600 档；其余档见 1.5 |
| 全局 gap | 10 | — | — | 4 行网格 3 条 gap |
| **顶栏** | **44** | 0 16 | 品牌 + 1 行元数据 + 只读徽章 + 年龄 + 重读按钮（5 项） | 单行 nowrap；"归档"字样全页只出现 1 次（此处徽章） |
| **结论条** | **44** | 0 12 | ① 状态 3 数（19px）② 桶 3 数（12px）③ 2 个"先看"按钮 | 无卡片盒子；组间 1px 竖线；数字下沿对齐 |
| 面包屑 | **0（删除独立行）** | — | 并入图头 11px | 省 18px + 一条横线 |
| 图头 | 32 | 0 12 | 标题 + 面包屑 + 相机 3 按钮 | 单行；<1200 时面包屑优先于标题 |
| 主图安全区 | — | inset **32 / 24 / 24 / 24**（上/右/下/左） | 壳、星、标签、卷宗核一律在内 | 由 `mapwrap` 实测尺寸计算，不用 `window` |
| 壳标签 ↔ 壳上沿 | 10（基线到上沿） | — | — | `y = cy - ry - 10` |
| 星点 ↔ 标签 | ≥ 12 | — | 引线 ≤ 220 | 引线 0.75px |
| 标签 ↔ 安全区边 | ≥ 8 | — | — | 标签 bbox 在安全区内再内缩 8 |
| 左栏宽 | 200 | 12 | 2 组（状态 / 桶） | 组间 1px；组标题 margin-bottom 8；行高 32 |
| 中栏 | 1fr（1600 档 ≈ 1008 × 780） | — | — | 图头 32 + 图 1fr |
| 右栏宽 | 340 | 12 / 14 | 面板头 32 + 面板体 | 宽度**永不参与动画** |
| 面板内分组间距 | 14 | — | — | 卷宗 kv 行距 4/10 |
| 底栏 | **28** | 0 16 | 5 项单行（seq / 生成 / 1 批 / 快照 / 年龄） | `nowrap`，任何宽度不换行（降级=删项） |

**总 HUD 预算**：44 + 10 + 44 + 10 + 28 + 10 + padding 22 = **168px**（1600×980 下主图 812px 高）。
相对现状（顶栏 ~26 + 三问条 ~55 + 面包屑 18 + chip 条 30 + 底栏 16 + 行间 4×6）净减 **约 60px**，全部转为图高。

### 1.3 颜色 / 线宽 token 表

**收敛原则**：面 2 个 + 交互面 1 个；状态色**只作辅助**，形状/环语法承担主编码；**任何状态色不得作为唯一通道**。

| token | 值 | 用途 | 对比度（对纸 #F3ECDF） |
|---|---|---|---|
| `--bg` | `#F3ECDF` | 页面 / 面板（面板不再单独填色） | — |
| `--chart` | `#F6F0E4` | 仅主图 | — |
| `--panel2` | `#E8DDCA` | **仅** hover / pressed / 选中行底 | — |
| `--ink` | `#3B352B` | 主文本 | **10.3 : 1** ✅ |
| `--ink2` | `#5A4A34` | 次文本 | **7.3 : 1** ✅ |
| `--ink3` | **`#6E6150`**（原 `#7C6E5C` 仅 4.2:1，**不合格**） | 元数据 / 字段名 | **5.1 : 1** ✅ |
| `--ink4` | `#8C8272` | 非文本：星轮廓、壳描边下限 | 3.2:1（图形 ≥3 ✅） |
| `--border-ctl` | **`#8C8272` 1px solid**（原 `rgba(90,74,52,.32)` 仅 ≈1.65:1，**不合格**） | 按钮 / 输入 / 可选行边界 | **3.2 : 1** ✅ |
| `--hairline` | `rgba(90,74,52,.12)` | 分隔线（纯装饰，不承担控件识别） | — |
| `--frame` | `rgba(70,58,40,.20)` | 主图外框 1px | — |
| `--st-open` | fill/stroke `#B4762F`；**text `#8A5518`** | 未闭合 | 图形 3.2 / 文本 **5.3 : 1** ✅ |
| `--st-closed` | fill/stroke `#6F7B62`；**text `#55604A`** | 已闭合 | 图形 3.8 / 文本 **5.7 : 1** ✅ |
| `--st-undet` | **`#857C70`**（原 `#9A9184` 仅 2.6:1） | 当前不可判定 | **3.6 : 1** ✅ |
| `--ust` | `#A34A3A` | 证据缺口 / 责任缺口（文本 5.0:1 ✅） | 4.97 : 1 ✅ |
| `--focus` | `#8A5518`，2px + 2px offset + 1px 纸色内衬 | 焦点环 | 5.3 : 1 ✅ |

**线宽表（唯一取值）**：外框 1 ｜ 壳 1 ｜ 选中壳 2 ｜ 星描边 1 ｜ 引线 0.75 ｜ 射线 0.5 ｜ 分隔 1 ｜ 焦点环 2 ｜ 核环 1。
**透明度表**：射线 占位 `.06` / 开放 `.18` / 无证据 `.12`；命中筛选 `.28`；未命中 `.04`。壳 tint 填充 ≤ `.035`。dim 态 `.30`；disabled `.40`。**禁止** `blur` / `box-shadow` / `text-shadow` / `drop-shadow` / 渐变背景 / 纸纹图片。

### 1.4 动效表

只允许 **3 个时长（160 / 240 / 320）+ 3 条曲线**。每条动效必须回答一个具体问题，答不出的直接删（当前 420ms 落位 + 90ms 错峰属"答不出"，缩短）。

| 事件 | 属性 | 时长 | easing | 次数 | reduced-motion |
|---|---|---|---|---|---|
| 首屏落位 | opacity 0→1 + translateY −4px + scale .92→1 | 320 | `cubic-bezier(.2,.7,.2,1)` | **1 次**（仅首次 build；resize/筛选不重播） | 0（直接终态） |
| 落位错峰 | 每星 `(i % 12) * 12ms`，上限 132ms | — | linear | 1 | 0 |
| hover 卡进入 | 延迟 **120** + opacity 0→1 | 160 | ease-out | 每次 | 0 |
| hover 卡退出 | 延迟 **120**（保持） + opacity 1→0 | 160 | ease-in | 每次 | 0 |
| 拖动 / 缩放 / wheel 期间 | **立即隐藏**，0ms | 0 | — | 每次 | 0 |
| 选中相机推近 | transform | 320 | `cubic-bezier(.2,.7,.2,1)` | 每次 | 跳变 |
| 选中环 | opacity 0→1 | 240 | ease-out | 每次 | 0 |
| 证据射线画出 | stroke-dashoffset 1→0 | 320 | ease-out | 每次 | 0 |
| 筛选 | opacity（星/标签/射线） | 160 | linear | 每次 | 0 |
| 区域筛选描边 | stroke-width 1→2 + opacity | 160 | ease-out | 每次 | 0 |
| 面板内容交换 | opacity 0→1（**不位移、不测宽动画**） | 160 | linear | 每次 | 0 |
| panel 宽度 / 栏位 | **禁止动画** | — | — | — | — |
| 空闲 / archive 常驻 | **0 循环 / 0 粒子 / 0 rAF / 0 setInterval** | — | — | 常驻 = 0 | 0 |

`--t-fast:160ms; --t-mid:240ms; --t-slow:320ms; --t-hover-delay:120ms;`
三个 easing 之外**不得新增**（机判：`document.styleSheets` 中 distinct timing-function ≤ 3）。

### 1.5 响应式表（四档，均可断言）

| 档 | 视口 | 栏数 | 顶栏 | 结论条 | 底栏 | 面板宽 | 左栏 | gap / padding | 标签数 | 标签宽 | scope core / key 清单 | 安全区 | 列表模式 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **A** | 1600×980 | 3 | 44 | 44 | 28 | 340 | 200 | 10 / 12·16·10 | **12** | 192 | 核在 (0.51W, 0.50H)；清单在右栏 | 32/24/24/24 | 否 |
| **B** | 1280×800 | 3 | 44 | 44 | 28 | 300 | 184 | 8 / 10·14·8 | **12** | 176 | 同上；清单右栏 | 同 | 否 |
| **C** | 1100×760 | **2**（左栏消失） | 44 | 44 | 28 | 288 | — | 8 / 8·12·6 | **8**（丢 4 已闭合） | 160 | 核在 (0.51W, 0.50H)；6 个筛选进图头 chip 行；清单右栏 | 同 | 否 |
| **D** | 380×720 | 1 | 44（元数据隐藏） | 64（2 行） | **隐藏（信息移顶栏）** | — | — | 8 / 8 | **0** | — | 120px 静态指纹带（3 椭圆 + 计数）+ 下方列表 = 唯一内容 | 16/12/12/12 | **是** |

- **C 档必须优先测**（现状 1100 首枚标签贴图头上沿，根因 `top = max(14, …)` 与安全区缺上 inset）：改后首枚标签 `bbox.y ≥ 36`。
- 200% 浏览器缩放（1600 → 等效 800×490）落入 **D 档行为**：列表可滚、无横向滚动、字号仍 ≥11。

**每档断言**：

| 档 | 断言 |
|---|---|
| A/B | `documentElement.scrollWidth ≤ clientWidth`；`.mapwrap` 无横向溢出；`.stage` 三列宽之和 + gap == `.stage.clientWidth ±1`；12 个 `[data-key-label]` 全在安全区内；面板无横向滚动（`panelBody.scrollWidth ≤ clientWidth+1`） |
| C | `.rail` 不在布局流（`offsetParent === null` 或 `display:none`）；`.maphead` `scrollHeight ≤ 34`（单行）；筛选 chip 数 == 6；`[data-key-label]` == 8；首枚 `bbox.y ≥ 36` |
| D | `[data-key-label]` == 0；`[data-schematic] ellipse` == 3；所有按钮 `getBoundingClientRect().height ≥ 44`；`documentElement.scrollWidth ≤ 380`；无 `position:fixed` 遮挡滚动区 |
| 200% | 等效 800×490：无横向滚动；`[aria-live]` 仍存在；面板/列表可纵向滚动到底 |

### 1.6 标签求解（定论）

**允许且强制外置**（永不放进壳内），双列（左/右）贴 open 壳两侧：

1. 列宽 `lw = clamp(0.19·W, 160, 208)`；列锚点：左列右缘 `= open.cx − open.rx − 16`，右列左缘 `= open.cx + open.rx + 16`。
2. 归属：`star.x < open.cx → 左`，否则右；再按"离 cx 最近的标签"做一次 6/6 平衡（最多移 1 个）。
3. 列内按 `star.y` 升序排列（与星序单调）→ **引线互不交叉**；出现交差时只做相邻两枚交换（最多 3 轮，确定性）。
4. 垂直打包：可用区 `[max(32+4, openTop−66), min(H−24−4, openBottom+8)]`；`gap = clamp((avail − Σh)/(n−1), 4, 40)`；仍溢出则整列整体上移（不缩字号）。
5. 引线：星边缘 → 标签 bbox 最近点，直线 0.75px / `.32`；星端 1.5px 圆点；**引线画在 `#under` 层（星点之下）**，避免压过星点。
6. 换行：按 `: - / _` 分词优先，超宽退化为按字符断；**最多 2 行**；行距 15px。
7. 12 → 8 降级：`<1200` 只保留未闭合 8，壳副行补写 `已闭合 4（标签省略，见清单）`。**任何档位不允许省略号截断主标签。**
8. 出界/重叠判据（机判，见 §3）：标签 bbox 内缩 8 于安全区；两两间距 ≥4（垂直）/ ≥8（水平）；不与壳标签副行相交；引线长度 ≤220；引线两两相交数 = 0。

### 1.7 hover / 焦点 / 键盘（定论）

- **延迟 120ms**（防扫过抖动），淡入 160ms；离开后 **保持 120ms** 再淡出 160ms（允许指针从星移入卡片）。
- 卡片：`role="tooltip"`，`max-width: 260px`，padding 8，radius 6，1px `--border-ctl`，无阴影；**恰好 3 个字段** `anchor_id`(mono 12, 原样) / `asserted_status` / `bucket`（`claim_type` 86/86 恒定，按 DC-3 移除）。
- 定位：光标 +14px 右下，右/下越界则翻转到左/上，最终 clamp 在安全区内 8px；**永不覆盖指针**。
- 拖动 / wheel / 相机补间期间：**立即隐藏**（0ms），相机静止 200ms 后若指针仍在星上则重新显示。
- 键盘：`focus` 触发**同一张卡**（同一 DOM、同一内容、锚定元素 bbox 中心 +14），`blur` 隐藏；星点用 `aria-describedby` 指向该 tooltip；**选中态抑制 hover 卡**（避免双卡）。
- 星点键盘：地图作为单一 tab 停靠点 + **roving tabindex**（任意时刻恰 1 个 `[data-anchor][tabindex="0"]`），方向键移动、`Home/End` 首末、`Enter/Space` 选中、`Esc` 逐层返回。**禁止 86 个星点全部可 Tab**。

### 1.8 可访问性（定论）

- 对比度：见 §1.3，全部文本 ≥4.5:1，全部状态图形 ≥3:1；**原 `--ink3` / `--line2` / `--amber 文本` / `--green 文本` 均不合格，已给替换值**。
- 焦点环：`2px solid #8A5518` + `outline-offset: 2px` + 1px 纸色内衬；作用面：按钮、筛选行、claim 行、星点（SVG 用 `r+6` 虚线环 1.5px）、壳（`is-focus` 描边 2px）、面包屑。
- 键盘顺序：顶栏重读 → 结论条 2 按钮 → 筛选（C 档 chip 行 / A-B 档左栏 6 行）→ 图头 3 相机按钮 → 地图（单停靠点 + 方向键）→ 右栏列表/卷宗 → 底栏（不可聚焦）。
- `aria-live`：**全页恰 1 个** `polite` 区域，只在 3 类事件播报：筛选生效（"已筛选 未闭合，8 条"）、选中（"已选中 F24:…，未闭合，open"）、重读完成。**hover 永不播报**。
- 颜色非唯一通道（环形语法，灰度可分）：未闭合 = 单实环 `r+3`；已闭合 = **双环** `r+3` 与 `r+5.5`；不可判定 = **无环**。桶：open = 实线描边；unbacked = 虚线 `2.6 2`；placeholder = 空心内点。五种组合的（环数 / 虚线 / 空心）三元组两两不同。
- reduced-motion：全部时长 0，相机跳变；**JS 层必须同时归零**（`animateCam` 走 `reduce` 分支；build 后不再排任何 rAF）。
- 200% 缩放：等效 800×490 → D 档，字号仍 ≥11（SVG 随缩放放大，允许），列表可滚。

### 1.9 诚实可供性（定论）

| 事实 | 视觉处理 | 禁止 |
|---|---|---|
| 只读快照 | 顶栏一枚纸质徽章 `只读归档快照` + 年龄 `14 小时 21 分前`；全页"归档"字样 **仅此 1 处** | 绿色 live 点、脉冲、"实时"、"同步" |
| 1 批导入 | 顶栏元数据一行 `1 批导入 10-30 09:40`；**无时间轴、无趋势线、无流向箭头** | "更新于"、刷新图标旋转、时间轴刻度 |
| 0 supported | 右栏默认卷宗事实行：`支撑 0 条（文件存在 86/86，未核验为支撑）`——**陈述句，非警告色、非错误图标、非红叉** | 成功对勾、绿底、红色警示边框 |
| authority none | `责任：authority none 86/86`（中性文本 + 一句"这是责任缺口，不是 per-claim 差异"） | 把它做成"失败/异常"或"通过" |
| 重载按钮 | **保留**，文案固定 `重新读取本地快照`；`aria-label="重新读取本地快照（不连接核、不连接网络）"`；点击后只播报 `已重新读取本地快照，seq 10161，14 小时 21 分前` | "刷新""重新加载""更新"；自动刷新；`setInterval` 走秒 |
| 年龄 | 加载时算一次，**静态不跳** | 每 60s 重算 |

### 1.10 图例美术一致性建议（交 E1，不越权）

- **不要色块 swatch 图例**：用与主图同源的**语法球**（10px：单环 / 双环 / 无环 / 虚线 / 空心），一眼对应，不新造第二套视觉。
- 每行结构固定：`语法球 12px` + `名称 11px` + `计数 11px tabular`，行高 24，最多 6 行；**每行的计数必须是真实非零值**，恒定维度（claim_type / scope / generation）不列。
- 图例**不进主视野**：置于右栏默认卷宗底部或帮助浮层；主图区永无常驻图例（E1 若坚持常驻，位置只允许图头右侧 11px 文本，不得彩块）。
- 颜色只做辅助：图例中若出现颜色，必须同时出现环/虚线语法，否则删掉颜色。

---

## 2. 拒绝项（明确不做 + 理由）

| # | 拒绝 | 理由 |
|---|---|---|
| R1 | **保留矩形网格**（现 `L290-291` + `.grat`） | 36 条装饰线 0 信息量，与 86 条射线、12 条引线交叠制造噪点；空间定位由 3 个壳 + 外框承担。**删除**。 |
| R2 | **12px 以下正文** | 11px 是下限；现 10.5 / 10.8 / 10 px 全部并档到 11。低视力与 150% DPI 下 10px 不可读（P2-5 已证）。 |
| R3 | **常驻星点闪烁 / 呼吸 / 呼吸描边** | archive 是封存断面，任何常驻循环都在暗示"活着"。archive 常驻动效 = 0（P7.1/P7.4）。 |
| R4 | **每帧重排** | 布局与标签求解只在 build / resize / filter 触发；rAF 仅限相机补间（≤320ms）。禁止 force layout in loop。 |
| R5 | **1100 挤压三栏** | 三栏在 1100 下每栏 <220px，标签必然贴边。改两栏 + 8 标签（§1.5）。 |
| R6 | **模糊 / 发光 / 阴影 / 毛玻璃 / 渐变背景** | 与 P8.4 的"画布例外"纪律冲突，也让纸面失去"印刷"可信度。全部 0。 |
| R7 | **标签底板 / 边框 / 圆角 chip** | 12 个矩形 = 卡片化，违背 P8.3（裸字 + halo）。改文字 halo，无底板。 |
| R8 | **旋转竖排铭文**（`L318`） | 竖排中文/长英文 10.5px 旋转在 1600 下已难读，且与左栏重复。删除，事实只出现在右栏默认卷宗。 |
| R9 | **Georgia 全站 / serif 排 id** | Georgia 旧式数字让 `20260905` 高低错落，id 扫描变慢。serif 只给拉丁地名。 |
| R10 | **时间轴 / 趋势线 / "最近更新"** | 1 批导入、86 同时刻，无时间方差；画轴即造假（DC-3/P1-3）。 |
| R11 | **常驻长图例**（"大小=影响 · 亮度=覆盖 · 脉冲=变化…"） | 承诺不存在的编码（P1-7）。改为语法球短图例且不常驻。 |
| R12 | **tooltip 超 3 字段** | 悬停是判别器不是详情页（P1.2）；第 4 字段起一律进右栏。 |
| R13 | **颜色作为唯一状态通道** | 灰度/色觉差异必须可分；用环形语法（§1.8）。 |
| R14 | **380 视口保留星图 + 标签** | 380 下 12 标签必然重叠；切列表 + 120px 静态指纹（§1.5 D 档）。 |
| R15 | **webfont / 纸纹贴图 / 噪点 overlay** | 外部请求 + 渲染成本 + 与"系统字体一致性"冲突；纸感靠色与留白，不靠贴图。 |
| R16 | **手动远/中/近档位** | 已被 DC-6 否决，本轮维持不引入。 |
| R17 | **跨档位使用 0.5px 字号差建立层级** | 这是"全 11px 平铺"的直接成因；层级必须≥2 维差异（§1.1 规则 3）。 |
| R18 | **面板出现 "—" 占位** | 无值就整行省略（P5.1）；`valid_until` 不存在就写"归档数据无该字段"并整行降级为元数据。 |

---

## 3. 可验收约束（机器可判）

> 通道：**S** = 静态/DOM 断言，**I** = 交互断言，**V** = 视觉可计算（截图/计算样式）。全部为二值判据；先红后绿（RED 必须 `AssertionError`）。

| ID | 断言 | 选择器 / 方法 | 阈值 |
|---|---|---|---|
| AC-01 | 最小字号 | 遍历可见文本节点 `getComputedStyle().fontSize` | `min ≥ 11px` |
| AC-02 | 字号集合受控 | 同上，去重 | `⊆ {11,12,13,15,19}` 且 `count ≤ 6` |
| AC-03 | 主标签字号 | `[data-key-label] .lab-text` | `12px`，`line-height = 15px` |
| AC-04 | 主标签无省略号 | `[data-key-label] textContent` 拼接后与 `anchor_id` 全等 | `===`，且 `tspan` 数 ≤ 2 |
| AC-05 | 标签家族 | `.lab-text` | `fontFamily` 含 `monospace` 且不含 `Georgia` |
| AC-06 | 文本对比度 | 逐 token 计算 WCAG 比值（见 §1.3 表） | 文本对 ≥ 4.5；图形对 ≥ 3.0 |
| AC-07 | 控件边界对比度 | `.btn` border `#8C8272` vs `--bg` | ≥ 3.0 |
| AC-08 | 无背景图 / 无网格 | `getComputedStyle(mapwrap).backgroundImage === 'none'`；`document.querySelectorAll('.grat').length` | `=== 0` |
| AC-09 | 无装饰性效果 | 全 DOM 扫描 `box-shadow / filter / backdrop-filter / text-shadow` | 非 `none` 的元素数 `=== 0` |
| AC-10 | 间距尺度 | 全部元素 `padding/margin/gap` 数值 | `⊆ {0,2,4,8,12,16,20,24,32}` |
| AC-11 | HUD 高度 | `.topbar / .verdict / .statusline` `offsetHeight` | `44 / 44 / 28`（±0） |
| AC-12 | 底栏单行 | `.statusline` 子元素 bbox `top` 极差；总宽 | 极差 ≤ 2px；`scrollWidth ≤ clientWidth` |
| AC-13 | 标签数（A/B/C/D） | `document.querySelectorAll('[data-key-label]').length` | `12 / 12 / 8 / 0` |
| AC-14 | 标签 0 重叠 | 逐对 `getBBox()` 膨胀 2px 求交 | 交点数 `=== 0` |
| AC-15 | 标签 0 出界 | 每个 bbox 与安全区矩形（32/24/24/24 内缩 8）比较 | 全部 `inside === true` |
| AC-16 | 1100 首枚标签不贴上沿 | `[data-key-label]` 最小 `bbox.y` @1100×760 | `≥ 36` |
| AC-17 | 引线 0 交叉 | 全部 `line.leader` 两两线段相交 | `=== 0` |
| AC-18 | 引线长度 | 每个 leader 长度 | `≤ 220px` |
| AC-19 | 引线层序 | `#under` 中含有全部 `.leader`；`#stars` 在 `#labels` 之前 | `true` |
| AC-20 | hover 延迟 | 派发 `pointerover` 后 t=60ms / t=200ms 读 `.tip` 可见性 | `60ms: hidden`，`200ms: visible` |
| AC-21 | hover 卡片字段数 | `.tip [data-tip-field]` | `=== 3`；`max-width = 260px` |
| AC-22 | 拖动/缩放隐藏 | `pointerdown` 后 1 帧读 `.tip` | `hidden`；相机停止 200ms 后若指针仍在 → `visible` |
| AC-23 | 焦点卡同一 DOM | 键盘 focus 与 hover 命中的 `.tip` 节点 | 同一 `id`，字段 `textContent` 全等 |
| AC-24 | 动效时长受控 | 全 CSS 规则 `animation-duration / transition-duration` 去重 | `⊆ {0s, 0.16s, 0.24s, 0.32s}` |
| AC-25 | easing 受控 | 去重 `timing-function` | `count ≤ 3` |
| AC-26 | 空闲 0 动画 | 静置 600ms 后 `document.getAnimations().filter(a=>a.playState==='running')` | `=== 0` |
| AC-27 | 空闲 0 无限动画 | 同上过滤 `iterations === Infinity` | `=== 0` |
| AC-28 | 空闲 0 rAF | 注入 rAF 计数桩后静置 500ms | `counter === 0` |
| AC-29 | 无 SMIL / 粒子 | `querySelectorAll('animate,animateTransform,animateMotion')` | `=== 0` |
| AC-30 | 无定时器走秒 | 记录 `[data-age]` 文本，等 3s | 文本不变；`setInterval` 调用 `=== 0` |
| AC-31 | reduced-motion 全瞬时 | `emulateMedia({reducedMotion:'reduce'})` 后选中 | 1 帧内 `transform` 到位；`getAnimations().length === 0` |
| AC-32 | reduced-motion 无 JS 循环 | 同上 + rAF 桩 500ms | `=== 0` |
| AC-33 | 焦点环 | 键盘 `Tab` 后 `document.activeElement` 计算样式 | `outlineWidth = 2px`，`outlineColor = rgb(138,85,24)`，`outlineOffset = 2px` |
| AC-34 | 星点 roving tabindex | `[data-anchor][tabindex="0"]` | `=== 1`（任意时刻） |
| AC-35 | aria-live 唯一 | `[aria-live]` | `count === 1`，`aria-live="polite"` |
| AC-36 | 灰度可分 | 5 类组合的（环数/虚线/空心）三元组 | 两两不同，`distinct === 5` |
| AC-37 | 无横向溢出（四档） | `documentElement.scrollWidth ≤ clientWidth` + 各滚动容器 | 四档全部通过 |
| AC-38 | 200% 缩放 | 等效视口 800×490 | 无横向滚动；字号 ≥11；列表可滚到底 |
| AC-39 | 380 点击目标 | 全部 `button` bbox 高 | `≥ 44px` |
| AC-40 | 诚实词表 | 可见文本正则 | 不含 `实时|同步|已更新|成功|刷新|live`（`已闭合` 为数据值除外） |
| AC-41 | "归档"计数 | 主 chrome 可见文本 | 出现次数 `=== 1` |
| AC-42 | 默认右栏无长段落 | `.pbody` 中单段文本长度 | `≤ 80 字符`（折叠 JSON 除外） |
| AC-43 | 默认右栏 0 个 "—" | `.pbody` 文本含 `—` 的 `dd` | `=== 0` |
| AC-44 | 12 关键 claim 齐全 | 默认清单 `[data-claim-id]` | `=== 12`；点击 `8 未闭合` 后 `=== 8` |
| AC-45 | 器械自检 | 选择器命中：`#map/#mapwrap/.stage` 宽高 >0、`[data-anchor] === 86`、`[data-key-label]` 命中数 >0 | 任一为 0 → 判"当前不可判定"，不报红/绿 |

---

## 4. 对 B1 的具体改法（逐项对应 `samples/B_variants/atlas/index.html`）

| # | 位置（现有） | 现状 | 改为 |
|---|---|---|---|
| 1 | `L9` `:root` | `--r:7px; --label-size:11.5px` | `--r:6px`；新增 `--t-fast/mid/slow`、`--t-hover-delay`、字号 token；删除 `--label-size` |
| 2 | `L14` `.app` | rows 5 行、`gap:6px`、`padding:10px 14px 8px` | `grid-template-rows:44px 44px minmax(0,1fr) 28px; gap:10px; padding:12px 16px 10px` |
| 3 | `L15-21` `.topbar` 及子项 | 13/11.5/11px 混排，flex-wrap | 高度 44、`flex-wrap:nowrap`；`brand` 15 serif；`sub` 11；`badge` 11；`snap` 11；`btn` 11 高 26 |
| 4 | `L25-32` `.qbar` + `L175-190` 标记 | 三格带边框卡 + 长句（约 120 字） | 改 `.verdict` 单行 44px：① 状态 3 数 19px ② 桶 3 数 12px ③ 2 按钮；删 `border-radius` 卡盒，保留 1px 竖线分隔；文本总量 ≤64 字符 |
| 5 | `L33-37` `.crumb` + `L192` | 独立 18px 行 | **删行**；面包屑移入 `.maphead`（11px，`nowrap`，溢出时先隐藏标题） |
| 6 | `L38` `.stage` | `190px 1fr 320px; gap:8px` | `200px minmax(0,1fr) 340px; gap:10px`；`@media(max-width:1439px)` → `184/1fr/300`；`@media(max-width:1199px)` → `minmax(0,1fr) 288`（左栏 display:none） |
| 7 | `L41-43` `.block` / `.rail h3` | padding 7/9；10.5px 标题 | padding 12；`h3` 11px/600 `letter-spacing:.08em` 大写；行间距 4 |
| 8 | `L47-51` `.srow` / `.sw` | 11px、8×8 方色块 | 12px 文本 + 12 计数 tabular；`min-height:32`；swatch 改 9px 圆环（复用主图环语法，非纯色块） |
| 9 | `L52` `.mini` + `L217-220` 归档级结论块 | 11px 长段，与图内铭文重复 | **整块删除**（事实迁至右栏默认卷宗，全页只出现 1 次） |
| 10 | `L53` `.mapsec` rows | `auto 1fr 30px`（含 chip 条） | `auto minmax(0,1fr)`；删除 `.focusbar`（`L67-70` + `L242`） |
| 11 | `L54-58` `.maphead` | padding 5/9，含 lod 长句 | 高 32、padding 0 12；`lod` 文案压成 `自动布局 · 3 组 · 12 标签`（≤24 字符）；相机按钮 26×28 |
| 12 | `L63` `.tip` | max-width 250、4 字段、无延迟 | max-width 260、padding 8、**3 字段**、`role="tooltip"`、延迟 120ms、拖动即隐藏 |
| 13 | `L71-76` `.panel` / `.phead` / `.pbody` | padding 6/9、7/9 | phead 32 + padding 0 14；pbody padding 12 14；分组间距 14 |
| 14 | `L77-85` `.claim-row` / `.sumcard` | 行距紧、sumcard 15px 大数字 | row `min-height:32`、`padding:8px 4px`；**删 sumgrid**（数字已由 verdict 承担）；`rid` 12 mono |
| 15 | `L87` `.kv` | 92px 键列、11px | 96px 键列、12px 值；`gap:4px 10px`；无值整行省略 |
| 16 | `L96` `.statusline` | 10.8px、`min-height:16`、可换行 | 11px、高 28、`flex-wrap:nowrap`、`white-space:nowrap`；5 项 |
| 17 | `L100-105` `@media(max-width:1250px)` | 单一断点，仍三栏 | 换成 1439 / 1199 / 899 三断点（数值见 §1.5） |
| 18 | `L106` `prefers-reduced-motion` | 只关 CSS 动画 | 保留 + JS 侧 `reduce` 分支（`L488` 已有）+ 新增"build 后不排 rAF"约束 |
| 19 | `L109-118` 颜色 root | `ink3 #7C6E5C`、`line2 .32`、`amber` 文本使用 | 按 §1.3 全量替换：`ink3 #6E6150`、新增 `--border-ctl #8C8272`、`--st-undet #857C70`、`--st-open-text #8A5518`、`--st-closed-text #55604A`；`line` → `.12` |
| 20 | `L119` `.brand` | 14px serif | 15px serif，`letter-spacing:.02em` |
| 21 | `L121` `.grat` + `L290-291` 网格循环 | 78×72 网格 | **删规则 + 删循环**；改 `backgroundImage:none` |
| 22 | `L122` `.ray` | 统一 `.14` | 按桶分层：`.06 / .12 / .18`；筛选命中 `.28`、未命中 `.04`；由 `L292` 分支加 class |
| 23 | `L123-127` `.region / .region-name / .region-sub` | 12px serif 名称、11px 副行 | 名称 13 serif/600 `.08em`；副行 11 sans；`y = cy − ry − 10`；副行与壳底距 16 |
| 24 | `L129` `.subzone` + `L294-295` | 两个内圈虚线 | **全部删除**（不编码任何差异） |
| 25 | `L133-134` `.authority-frame` / `.frame-label` | 虚线框 + 旋转竖排铭文 | 框改 **1px solid `--frame`**、inset 6、radius 2；**删 `.frame-label` 与其 DOM（`L318`）**；框内不放文字 |
| 26 | `L148` `.land` | `420ms` + `L463` 的 `(i%10)*8ms` | `320ms`；错峰 `(i%12)*12ms`，上限 132ms；仅首次 build 播放（加 `data-landed` 守卫） |
| 27 | `L151-154` `.claim-label` | 带 rect 底板 + 描边 + serif 11.5 | 删 rect 与描边；文字 mono 12 + `paint-order:stroke` 3px 纸色 halo；leader `.75px/.32`；max 2 行 |
| 28 | `L155` `.is-dim` | `.24` | `.30` |
| 29 | `L328` 标签宽 | `clamp(W*0.18,118,190)` | `clamp(W*0.19,160,208)` |
| 30 | `L336-337` 上下界 | `top=max(14,…)`（1100 贴边的根因） | `top=max(36, openTop−66)`；`bottom=min(H−32, openBottom+8)` |
| 31 | `L341` 打包 gap | `max(2, …)` | `clamp(…, 4, 40)` |
| 32 | `L346` 列 x | `open.cx ∓ rx ∓ 12` | `∓ 16`；另加 6/6 平衡与单调排序（`L331-335` 保留排序，补平衡） |
| 33 | `L409-418` `labelMarkup` | rect + 单行 13px 步进 | 去 rect；`x+4` 文本偏移；行距 15；`tspan` ≤2；leader 拆出到 `#under` |
| 34 | `L318` `frame-label` 文本 | 旋转 −90 | 删除；"authority none 86 · evidence 86/86 · 0 supported" 只写在右栏默认卷宗 |
| 35 | `L321-323` core label | 三行（含 `0 supported` 重复） | 两行：`scope core` / `f37/b7 · closure`；删第三行 |
| 36 | `L517-524` 默认总览 | 长段 `VARIANT.desc` + sumgrid + 清单 | 改三块：① 1 行 scope/批次 ② 3 行归档级事实（责任/证据/支撑）③ 12 关键清单；删长段与 sumgrid |
| 37 | `L559-561` 不可用动作说明 | 一段解释 | 保留为 11px 单行 ×2（每按钮 `<span>` title 补原因），面板内不写长段 |
| 38 | `L466` 星点 `tabindex="0"` | 86 个全可 Tab | roving：仅 1 个 `tabindex="0"`，其余 `-1`；方向键遍历 |
| 39 | `L231` svg `aria-label` | 描述性长句 | 保留一句 + `role="group"`；新增 `#live`（polite）节点 |
| 40 | `L698-712` hover 事件 | pointermove 即刷新卡（拖动时也刷） | 加 `if(drag || camRaf) { hideTip(); return; }`；`focusin/focusout` 复用同一卡 |
| 41 | `L811` reload | `location.reload()` + 文案"重新加载本地快照" | 文案改 `重新读取本地快照`；`aria-label` 加"（不连接核、不连接网络）"；点击后 `#live` 播报 |
| 42 | `L813-820` build / ResizeObserver | 每次尺寸变化全量重建 | 加 160ms 去抖（拖窗时不要每帧重建 86 星） |

---

## 5. 风险（误读与防护）

| 风险 | 为什么会发生 | 防护 |
|---|---|---|
| **纸面 = 低对比** | 用户看到米色底以为"字发灰、不能用"，实测却是 10:1 | ① 全部文本对比度写进 token 表并机判（AC-06/07），`ink3`、`line2`、amber/green 文本四个不合格值已替换；② 主标签改 mono + 3px 纸色 halo（只托底不改色），保证 12px 在 `#F6F0E4` 上仍清晰；③ 状态色文本化只允许 `#8A5518 / #55604A` 两支。 |
| **大留白 = 信息少** | 删掉三问条/面包屑行/chip 条后画面更空，容易读成"没什么内容" | ① 空白只从"装饰行"回收，**三问答案全部保留在 44px 结论条**（74/8/4 + 62/12/12 + 2 个入口），首屏 5 秒可答；② 右栏默认卷宗承接 3 条归档级事实，无空态；③ 机判 AC-42/43/44：默认右栏 0 个"—"、12 条清单齐全、无长段。 |
| **动效 = 装饰** | 星点落位、相机推近都像氛围特效 | ① 每条动效在表里必须绑一个事件（落位=首次在场、相机=选中定位、射线=证据关系），绑不上就删；② archive 常驻动效硬性为 0，AC-26/27/28 三连机判；③ 时长只用 160/240/320，AC-24 卡死取值集合。 |
| **1100 挤压** | 三栏在 1100 每栏 <220px，标签必贴边（现存缺陷已实证） | ① 1100 直接改两栏 + 筛选进图头 chip 行，**不挤压第三栏**；② 标签降到 8 枚（丢已闭合 4，明确告知），标签宽 160，首枚 `bbox.y ≥ 36`（AC-16）；③ **1100 先测、1600 后测**，避免宽屏绿掩盖窄屏红。 |
| **reduced-motion 仍有 JS 循环** | CSS `animation:none` 只关声明式动画，`requestAnimationFrame` 相机补间与 ResizeObserver 重建仍在跑 | ① JS 侧 `reduce` 分支已存在（`L488`），本轮补"build 后不再排 rAF"守卫；② AC-31/32 用 emulated reduce + rAF 计数桩双判；③ 禁止 `setInterval`，年龄静态（AC-30）。 |
| **裸字标签变不可读** | 去掉底板后，标签压在壳描边/射线上会糊 | ① 3px 纸色 halo（`paint-order:stroke`）+ 引线在星之下（AC-19）；② 标签区强制在安全区内缩 8，永不进壳（AC-15）；③ 若与壳描边相交，外壳描边在该处降为 `.6` 透明（实现约束，非新装饰）。 |
| **去网格后失去方位感** | 网格原本提供"这是张图"的空间参照 | ① 保留 1px 外框 + 3 枚壳的形状差异（大小/线型/位置）+ 壳名；② 若人类复审仍觉得"飘"，升级路径是回到人类裁决（`§4.11` 类），**不得自行加回网格或加装饰点阵**。 |
| **"去重复"删过头** | 每个事实只留一处后，某些视图（筛选后/选中后）事实暂时不可见 | 防护规则：事实去重按**默认态**计；筛选/选中态允许把同一事实以**不同粒度**（计数 → 清单）再现，但**不得同屏同粒度重复**（同屏同字符串出现次数 = 1 为默认态判据，AC-41 即此）。 |

---

## 6. 对收敛 spec 的 3 个最关键取舍

1. **标签从"带框卡片"改为"裸字等宽 + 引线藏在星下"** —— 一次性消掉 12 个矩形与所有压星引线，是"洁净"的最大单笔收益；代价是画面更"账本"不像星图，但本数据集的标签本质是 id 串，账本化是正确的诚实。
2. **删三整行（三问条 / 面包屑行 / 常驻 chip 条）并把答案压进 44px 结论条** —— 换来主图净增约 60px 高与三条横线的消失；代价是首屏文字变少、依赖排版精度，因此"三问答案必须在结论条里 5 秒可读"被写成硬断言（AC-11/13/44）。
3. **1100 直接降级为两栏 + 8 标签，而不是把三栏压窄** —— 用"少一个常驻栏 + 少 4 个标签"换 0 重叠 0 出界；代价是左栏筛选在窄屏变一行 chip，可发现性略降，因此这一档必须优先测（AC-16/17/37），不能用 1600 的绿掩盖。
