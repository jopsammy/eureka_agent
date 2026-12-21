# f27 第二轮统一基线（design baseline v1）

> **V10.3/H3=D 口径（2026-10-23）**：本文件为旧 V4 设计基线，`turnKey` 相关表述已被 **`originInputId` 因果原点** 取代（不存 `turnKey`）；正式计划以 `w1b_topology_reoptimization.md` 与 `20261023…md` 为准。本文保留作历史论证。

> 日期：2026-10-22　性质：**设计基线**。不写样张、不改生产代码、不改 `public/`、不启动 dev/核/桥。
> 输入：`geometry.md`、`motion-labels.md`、`interaction.md`、人类第二轮反馈（`20261022_模块0_f27集群树视觉交互重构.md` §七）、V1~V4 样张与 NOTES、`geometry-spec.json` / `motion-labels.params.json` / `interaction.acceptance.json`。
> 用途：**样张制作者的唯一施工依据**。三份设计稿正文仍是论证来源；凡本文件与三稿冲突，以本文件 §1 的裁决号为准。
> 边界：本文件不声明 f27 闭合，也不声明 R1 状态真相 / R2 终止语义 / R3 回合 / R4 视觉已完成。

---

## 0. 一句话基线

**真等轴测实心立方体（G1 为体、G2 为小尺寸降级、G3 只给根/分支根/焦点链）用「体量 / 内芯 / 切口 / 接地影」四通道讲九态；动效只留 running 呼吸与父→子边流（D2），blocked 只做一次性双拍；全屏标签按「面积+占用+尺寸」单一预算实时求解、异常与焦点强留、其余按驾驶舱优先级填满；点击=选中+自动聚焦+动作卡（跳转会话/详情/终止），终止只走结构化 tool-result 回执、父会话 user 消息差集恒 0。**

---

## 1. 冲突裁决（权威，不得再含糊）

> 编号在样张 NOTES 与本基线引用；实现时**只允许一种取值**。
> 唯一例外：`variants.md` 的三个 divergent 样张可在「体量策略 / 动效强度 / 标签密度 / 温度」四个维度**显式分歧**（须在各自 NOTES 的"偏离基线的取值"表登记），但 §11 红线、D-09、D-17、D-18 与投影数学**一律不可偏离**；两个融合稿（F1/F2）按本基线取值。

| # | 争点 | 三稿原状 | **裁决** | 理由 / 依据 |
|---|---|---|---|---|
| **D-01** | 镜头时长 / 取景 | `geometry.md §3.6`：380ms、节点 38% 高、`zoom=clamp(1.35, cur×1.25, 1.8)`；`motion-labels.md §2.4`：320ms、节点 (55%,50%)、子树 72% | **聚焦 320ms / 回退 280ms / 适配 320ms / 双击 320ms**，曲线 `cubic-bezier(.2,.7,.2,1)`，无回弹、可中断；取景 = 子树 bbox 占安全区 **72%**，选中节点落在 **(55%, 50%)**，`k` 优先 `[1.35,1.8]`，`k_fit` 会裁切时降到 `k_fit`（下限 0.6）；全局 `k∈[0.6,2.4]`。**380ms / 38% / cur×1.25 全部废止。** | `interaction.md §0.5` 已登记该冲突并选 motion-labels；镜头参数有机读件 `motion-labels.params.json:14-15`。`geometry.md P-7` 的「500ms 内」只是验收容差，不是时长。 |
| **D-02** | blocked 动效 | `motion-labels.md §2.2`：双拍 2.4s **持续（低频）**；`geometry.md §2.3`：「无循环，最多 6s 暗呼吸，默认关」；`geometry-spec.json:164`：`motion:"none"` | **D2 默认 = 进入 blocked 时一次性双拍（2×120ms，240ms 内结束）+ 之后完全静止**；静态常驻双竖条 + 缺口环 2×18°。**禁止持续循环。** D3（显式 opt-in）才允许 ≤6 个 blocked 节点做 2.4s 低频双拍。 | 机读 spec 明确 `motion:none`；大样本 blocked 可达 9~32 个，持续双拍会变成满屏闪烁并违反 idle 静止。状态区分由 split core + 缺口环 + 双竖条承担，不需要循环。 |
| **D-03** | 动效预算 | `geometry.md §2.5`：流动边 ≤12、周期 8–12s、线宽 1.2–1.5；`motion-labels.md §2.5`：呼吸 ≤24、流动边 ≤32、2.0s/12px | **以 motion-labels 为准**：呼吸 ≤24（3.2s，±4%）、流动边 ≤32（2.0s/12px，父→子）、一次性动效五档 160/200/240/420/700ms。**「12 条 / 8–12s」不再作为 D2 默认**（D1 改用静态方向箭头，见 §5）。 | motion-labels 是动效专稿且有机读参数；geometry 那一行属早期预算。33 条边同时流动在 1600 宽可接受，8s 周期过慢会被读成"卡住"。 |
| **D-04** | 标签预算公式 | `geometry.md P-5`：`stageArea/(avgW×avgH×4.2)`；`motion-labels.md §5.5`：`min(area 8.5%, occ, cap)` | **唯一公式 = motion-labels §5.5**（`computeBudget`）。P-5 降级为**断言**：`visibleLabels ≤ Number(data-label-budget)`，渲染与测试**不得各算一套**。 | motion-labels 自己的对齐注（`:476-479`）已指出双公式风险。 |
| **D-05** | G1 / G2 / G3 使用范围 | `geometry.md §1.5`：G1 主体、G2 LOD 下限、G3 只给根/分支根/焦点链；`§1.3` 又写 G2「适合 ≥80 节点」 | **按节点屏幕边长 L 切换，不按节点数切换**：`L≥22` → G1 full；`17≤L<22` → G1 compact；`13≤L<17` → G2 tiny（只保 6 桶）；`L<13` → 聚合/提示放大。**G3 仅用于 根 + 分支根 + 焦点链，总数 ≤9**；普通叶子永不用 G3。`β<0.45` 硬禁止。 | 「≥80 节点」是需求描述，不是触发条件；按 L 切换才能保证同一屏内不出现两套视觉。 |
| **D-06** | 图例形态 | L1 托盘 / L2 语法条 / L3 状态镜 | **L2 默认 + L1 全屏按需 + L3 hover 教学**，三者共用同一 `CubeGlyph` 与 `data-geom-version`；**任何独立色块/色点/胶囊图例条均禁止**。 | 人类 §7.1-2「所有图例都不好」；`geometry.md §4` 八条硬约束。 |
| **D-07** | 终止预设 | V4：无理由 / 方向偏离 / **成本超限** / **重复无效** / 自定义；`interaction.md §4.3`：3+1+无理由 | **方向不对了 / 证据不够，没法确认 / 我不需要了（计划变了）/ 其他原因（自填 ≤120 字）/ 不提供理由（人类终止）**；**废除「成本超限」「重复无效」**；**废除二次确认**（改用后果预览 + 理由未选禁用 + 提交中禁用）。 | 人类 §7.3 明列 3+1+无理由并明确不纳入成本/重复；`interaction.md §4.4`。 |
| **D-08** | 点击语义 | 生产/旧稿：点击=导航或开详情；底栏有「聚焦」按钮 | **单击 = 选中 + 自动聚焦 + 打开节点卡**；卡内主按钮「跳转会话 →」，次「详情」，危险「终止」；**删除「聚焦」按钮作为主路径**；双击 = 聚焦整棵分支；点击空白 = 关卡拉回一级。 | 人类 §7.1-8；`interaction.md §2.1/§3.1`。 |
| **D-09** | failed vs cancelled | 二者同属 terminated，V4 只靠文案 | **人类终止 → `cancelled`（竖直切面 shear）**；**引擎/工具失败 → `failed`（裂缝 fracture + chip）**；`unknown` 永远不缺面之外的语义。禁止只换颜色或只换文案。 | `geometry.md §2.3` 第 7/8 行；与 `reason_code` 对齐（`interaction.md §4.3`）。 |
| **D-10** | 面板（非全屏）标签 | `geometry.md P-6` 暗示异常常驻；`motion-labels.md §5.10`：面板默认 0 | **面板默认 0 常驻标签**；仅 hover / selected / focus + 聚焦链（focus + 最近 3 祖先，共 ≤4）。异常在面板中也**不**常驻，只靠节点本体 + 底栏计数 + hover。 | 窗口态画布只有 ~380–1100px，异常常驻会立刻压满。 |
| **D-11** | settling 是否保留 | `geometry.md §7.3` 开放项：是否跳过 settling | **必须渲染 settling（不得静默并入 succeeded）**；但它**不参与标签优先**，且结束后 `animation-name:none`。数据若 <300ms 直接跳到 succeeded，则允许**不出现** settling 帧（以数据为准，不为演出补帧）。 | 状态真相优先于演出（R1 纪律）。 |
| **D-12** | 默认主题 | `geometry.md §7.1` 开放项 | **暖砂 `sand` 默认**；`ink` 为全屏/夜间第二主题。两主题同 DOM、同布局、同几何，只换 token。 | 人类 §7.1-1「裸眼立体」+ V2 暖砂长读性好；V4 已双主题同布局（`v4-merged/NOTES.md:84-91`）。 |
| **D-13** | 1100 / 大样本 L<13px | `geometry.md §7.5` 开放项：聚合 vs 视口裁剪 | **聚合 completed 叶（可点开/放大）**；异常节点**永不聚合**；并在 HUD 标 `+N 已聚合`。不得把节点缩到 <13px 硬塞。 | 保全局形状；异常优先是硬约束。 |
| **D-14** | 缩略图与全屏 | 未定义 | **全屏不常驻缩略图**；归档抽屉内缩略图最多 M2（≤640×320），**不随全屏放大**；退出全屏恢复原归档滚动位置。 | `interaction.md §1.3`（`:103`）。 |
| **D-15** | 治理是否上画布 | V4 治理舱；`interaction.md §7.4` 允许 ≤8 锚点 | **治理节点/边永不进主树布局**；主画布只允许 ≤8 个 10px 盾形锚点（表示"此处有治理"）；计数业务/治理**分列**；点击默认只读详情。 | `interaction.md §7.4`；人类第 8 条。 |
| **D-16** | 颜色 / 分支色的权限 | V4 每状态一套渐变、分支洗色 + 色条 + 字母 | **3 个面色 token + 4 个状态通道**；颜色面积 ≤节点 12%；**分支色只用于边线 + 角点 + 分支根字母，永不填充立方体**；标签**不按状态上色**。 | `geometry.md §5.3`（`:390-398`）；V4 的 9 套渐变不可维护。 |
| **D-17** | 标签视觉 | V4：3px 浅色 halo 在沙底近似白框；motion-labels L1 贴地墨字 | **无底板、无圆角、无阴影**；文字 + **3px 同舞台底色 halo（85%）** + 0.75px 引线（α0.25，端点 1.5px）；A/B/C 三层字号 11.5/11/10.5。 | 人类 §7.1-7「标签框常驻难看」；`motion-labels.md §6.1`。 |
| **D-18** | 终止与父会话 | 生产存在树内「向上级留言」prompt 注入 + F34 兜底 | **人类终止路径的 `prompt` 调用必须为 0**（含 F34 兜底）；回执只走 `tool_result`；父会话 `role=user` 消息 id 差集 = 0。 | `interaction.md §5.7`（`:668-676`）；这是"假绿"最大来源。 |

---

## 2. 立方体几何 / 材质 / 主题

### 2.1 投影与硬约束（机测可判）

```
sx = (X − Z) · cos30° = 0.8660254 (X − Z)
sy = (X + Z) · sin30° − Y = 0.5 (X + Z) − Y
```

- 正交等轴测，θ=30°，**无透视**（`geometry.md §3.1:235-239`；与 d1 参考 `d1-isometric/index.html:297-324` 一致）。
- 顶面菱形宽高比 **1.732:1（±2%）**；左/右面竖直棱 `|x1−x2| ≤ 0.5px`。两条任一不成立即"不是等轴测"。
- 节点 DOM 只用 `polygon/path/ellipse`；**节点内 `<rect>` 数 = 0**（结构性防卡片化）。

### 2.2 三档几何（无第四档）

| 档 | 触发 | β（体高比） | 倒角 | 可见面 | 状态粒度 |
|---|---|---|---|---|---|
| **G1 full** | `L≥22px` | 0.85（**固定，不随状态变**） | 0.10L × 3 条（后左/后右/前） | 6 本体（顶+3倒角+左+右）+ core | 9 态 |
| **G1 compact** | `17≤L<22` | 0.85（固定） | 0.10L × 1 条（前） | 4 本体 + core | 9 态 |
| **G2 tiny** | `13≤L<17` | 0.52（固定） | 0 | 3 本体 + core（前倒角不计） | **6 桶** |
| 聚合 | `L<13px` | — | — | — | 只聚合 completed 叶；异常不聚合 |

- **体量与状态的归属**：`G1/G2` 的体量**恒定**，九态由内芯/切口/接地影/面透明度承担（`geometry.md §1.2`「状态编码：体量固定」）；**只有 G3 的体量随生命周期变化**。`data-body-ratio` 记实际值：G1=0.85、G2=0.52、G3=按生命周期（0.40/0.55/0.75/0.85/1.00）。
- `β≥0.45` 为硬地板（低于即回到"卡片"）；**唯一例外** = G3 的 `requested` 种子块 0.40（仅根/分支根/焦点链，且不得再低）。
- **G3（生长块体）**：`β` 随生命周期 0.40→0.55→0.75→1.00 单调增长，不回缩；倒角 0.12L（圆角 path）；**仅根 / 分支根 / 焦点链，≤9 节点**；插槽只画当前回合可见分支，历史与 ≤17px 降为单线。**高度只表达生命周期，不表达优先级。**
- 96 节点 DOM 上限：`stage.querySelectorAll('*') ≤ 1400`（`geometry.md M-5:509`）。

### 2.3 材质与主题 token

| 面 | 亮度关系 | 细节 |
|---|---|---|
| 顶面 | 最亮 | 比左面亮 ~10 L*；内缘 0.75px 高光 α0.22（不是白描边） |
| 左面 | 中 | 与顶面交界 1px AO 暗带 α0.10 |
| 右面 | 最暗 | 比左面暗 8–10 L*；右下轮廓**不加**白线 |
| 倒角 | 顶左 +12%，右下 −14% | 只用面色带，不加描边 |
| 内芯 | 比顶面暗 6–10 L*；`core-side` 再暗 8% | 读作凹槽，不是贴纸 |
| 高光 | 4–6%，仅顶面靠左 1/3 | **禁止**大面积 gloss 矩形 |

- `sand`：stage `#EDE4D4` / top `#F6EFE2` / left `#E0D2BA` / right `#CBBA9C`；`ink`：`#14120F` / `#403A30` / `#2C271F` / `#1E1A15`（`geometry-spec.json:70-100`）。
- 浅色主题允许 **0.75–1px 暖墨语义描边**（非白）；深色主题**无描边**。白色描边 = 红线。
- 两主题都必须满足：面色 ΔL* ≥10（浅色 ≥12）、标签文字对比 ≥4.5:1。

### 2.4 遮挡与"地"

- `[data-z] = round(底面屏幕 sy ×10)`，DOM 顺序单调不减（远的先画）。
- 关系线先于节点绘制，两端各裁 0.75L；穿过第三方 bbox 处断开 2px。
- **每深度一层台**：`Y_d = d·0.60L`；同深度分支走 Z 车道错开 0.9L；兄弟走 X 槽位间距 ≥1.9L；内部节点 x = 子均值。
- 96 节点只画 3 条台带（根/中/顶），其余用层曲线 + 短刻度。
- 接地影两层：紧影 `1.05L×0.55L` α0.12–0.16；散影 `2.0L×1.0L` 偏移 0.18L α0.04–0.06。**禁止** `drop-shadow` 整组投影、矩形阴影；紧影中心到底面中心 ≤0.25L。

---

## 3. 状态语法（9 态 / 6 桶）

### 3.1 映射（唯一）

`requested` | `running{spawning,running,settling}` | `blocked` | `completed{succeeded}` | `terminated{failed,cancelled}` | `unknown`（`clusterTree.ts:19-20,120-129`）。

### 3.2 四通道 + 符号 / 环 / 影（D2 基准）

> 术语消歧：**「环」= 节点轮廓环**（贴立方体）；**「接地影」= 地面投影**。两者不是一回事——这是三稿唯一一处看似冲突实为用词重叠的地方。

| 状态 | 桶 | 体量 G3 | 面α | 内芯 | 切口 | 顶面符号 | 环 | 接地影 | D2 动效 |
|---|---|---|---|---|---|---|---|---|---|
| requested | requested | 0.40（种子） | 0.22 | `core-outline` 0.42L 虚线，无填充 | 无 | 空心菱形 | 无 | 虚线环 α0.06 | 160ms 淡入 → 静 |
| spawning | running | 0.55 | 0.60 | `rising` 0.14L→0.30L | 无 | 上升点 | 完整细环 | 紧影随体量生长 | **700ms 一次性** |
| running | running | 0.75 | 1.00 | `fill` 0.42L | 无 | 实心点 | 完整环（随呼吸） | 紧影 0.14 + 散影 0.05 | **呼吸 3.2s（唯一循环）** |
| blocked | blocked | 0.85 | 1.00 | `split` 两半，中缝 ≥1.5px | 无 | 双竖条 `‖` | 缺口环 2×18° | 紧影 held + 压住暗带 | **一次性双拍 2×120ms** |
| settling | running | 0.85 | 1.00 | `settling` 0.42L→0.30L | 无 | 收束点 | 渐隐 | 紧影收紧 0.12 | **420ms 一次性 → 静** |
| succeeded | completed | 1.00 | 1.00 | 无（凹槽填平） | 无 | 短横 / 无 | 无 | 紧影 + 散影（最稳） | 240ms 沉降一次性 |
| failed | terminated | 1.00 | 1.00（去饱和 30%） | 无 | `fracture`：2 段折线 1.6px + `chip` 0.12L | 裂纹 | 断环 22° | 偏移 +0.15L、软化 | 240ms 闪/沉降一次性 |
| cancelled | terminated | 1.00 | 1.00 | 无 | `shear`：过顶面右角竖直切面，切掉 0.22L | 竖切 | 断环 36° | 正常 | 200ms 塌缩一次性 |
| unknown | unknown | 0.55（幽灵） | 0.30 | 无 | `open`：右面缺失、上缘不闭合 | 无 | 无 | 断影（2 段弧） | 无 |

> 「体量 G3」列只对 G3 生效；**G1/G2 一律恒定（0.85 / 0.52），不随状态变**。`spawning` 的"长出来"在 G1/G2 上由面α 0.60 + `core=rising` + 紧影生长表达，不靠改体高。

- 颜色只做低饱和辅助（running 琥珀 `#B4762F`、blocked 灰紫 `#7E5C86`、terminated 锈红 `#A5543E`，浅色主题值），面积 ≤12%。**灰度化后 9 态仍须可区分。**
- `failed`（裂）与 `cancelled`（切）是两种物理叙事，不得合并。

### 3.3 6 桶结构性签名（不看颜色）

| 桶 | 签名 |
|---|---|
| requested | 面α ≤0.25 + `core-outline` 存在 + 虚线接地环 |
| running | `core` ∈ {rising, fill, settling} |
| blocked | `[data-face^=core]` 数 = 2（split）+ 中缝 ≥1.5px |
| completed | 无 core + 无 cut + 倒角高光 + 实心投影 |
| terminated | 无 core + `cut != none` + 投影偏移或切面 |
| unknown | `[data-face=right]` 不存在 + 面α ≤0.35 |

**验收**：灰度后 6 桶签名两两不同；`L≥17px` 时 9 态签名两两不同。

### 3.4 必备 DOM 契约（样张必须照此写）

```html
<g data-node="C1a1" data-state="spawning" data-bucket="running"
   data-geom="G1" data-geom-version="f27-cube-1" data-lod="full"
   data-body-ratio="0.85" data-z="4123" data-terrace="4" data-turn-key="…"
   aria-label="C1a1 · 出生→运行断言 · 启动中">
  <ellipse data-role="contact"/>
  <polygon data-face="top"/><polygon data-face="bevel-nw"/>
  <polygon data-face="bevel-ne"/><polygon data-face="bevel-front"/>
  <polygon data-face="left"/><polygon data-face="right"/>
  <polygon data-face="core-top" data-core="rising"/><polygon data-face="core-side"/>
</g>
```

---

## 4. 图例三件套（同一渲染器）

| 层 | 形态 | 常驻成本 | 触发 |
|---|---|---|---|
| **L2 状态语法条（默认）** | 一行：`运行 5（启动1·运行3·收束1） · 阻塞 1 · 完成 14 · 中断 6（失败2·取消4） · 请求 1 · 未知 0`；每数字前是 **10px 立方体字形**，不是色点 | ≤32px 高 / ≤280px 宽 | 面板与全屏都常驻底栏 |
| **L1 状态托盘（全屏按需）** | 折叠为 24×24 立方体按钮；展开 300×360 材料板，9 个 **26px 真立方体**（3 族分组），每行：立方体 + 状态名 11px + 计数 tabular + ≤18 字定义 | 折叠 28px | 点 `?` / 立方体按钮；`Esc` 关闭 |
| **L3 状态镜（hover 教学）** | hover 节点 350ms（或 `Alt`）后浮出 180×120 镜片：该桶 3 个兄弟态，当前实心、兄弟 25% 幽灵 | 0 | hover；`Alt` 钉住 |

硬约束（任一不满足 = 不合格）：

1. `[data-role=swatch]` 数 = 0；每个 `[data-legend-item]` 内 `[data-face]` ≥3。
2. 图例项与节点 `data-geom-version` 相同；同状态同 LOD 下面数相同。
3. 展开态立方体 ≥18px、状态名 ≥11px、6 桶在折叠态即可读；默认不显示 9 个状态名。
4. 点击组 = 筛选，`aria-pressed` 与 DOM 一致，再次点击恢复；**不得默认隐藏任何状态**。
5. 折叠态 bbox 与 `[data-node]` bbox 交集 = 0（容差 2px）；展开可覆盖但必须可关。
6. **关掉图例后节点仍可读**（`aria-label` + 几何）；图例只做确认/筛选/教学。

---

## 5. 动效档位与预算

| 档 | 持续动画 | 一次性 | 用途 |
|---|---|---|---|
| **D1 静态** | **0**（无限动画 = 0） | 状态切换 180ms 交叉淡入；方向用**静态小箭头（每 48px）** | 低功耗 / reduced-motion / 长时审阅 |
| **D2 呼吸+线流（默认）** | running 呼吸 ≤24（3.2s，3.0–3.4 按 id 相位错开，α0.55→1、scale ≤1.035）；running 边流 ≤32（2.0s/12px，父→子） | 160 / 200 / 240 / 420 / 700ms 五档；blocked 2×120ms 一次性 | 日常 / 全屏驾驶舱 |
| **D3 生长+粒子（opt-in）** | D2 + 粒子 ≤12 @30fps（1 边最多 1 粒）；blocked 可选 ≤6 节点 2.4s 双拍 | 新增"出生生长"一次性（≤8 节点/批）；>60 节点自动关粒子 | 演示 / 引导 |

硬规则：

- **全部循环只允许 running**（呼吸 + 边流）；`requested / succeeded / cancelled / failed / unknown` 循环 = 0。
- 边：**颜色 = 分支身份，节奏 = 状态**；running 边不得改成状态色；流动方向只能父→子。
- blocked = 进入时一次性双拍（D-02），**不是"活着"的平滑呼吸**——平滑读作活着，双拍读作卡住。
- 状态在一次更新中多次变化：只播最后一次；禁止动画排队追赶。
- 镜头动效只在显式动作时存在（§8）；空闲漂移 / 自动旋转 / 常态视差一律禁止。
- `prefers-reduced-motion` ⇒ 强制 D1，一次性压到 0.001ms，粒子 0，hover/聚焦直接到位。
- **空闲可机判**：`getAnimations()` 中 `iterations===Infinity` 数 = 0；500ms 内 rAF 回调 = 0；标签求解 = 0（除 resize/数据变化）；截图哈希相同（**排除 HUD 时钟**）。
- 全屏进入允许一次 320ms 淡入，之后必须静止；**环境呼吸只允许根/分支根地面光池 1 个**（6s，α0.03–0.06），不做全树光晕。

---

## 6. 全屏标签实时求解（唯一算法）

### 6.1 定义

在给定舞台、镜头、节点屏幕坐标、优先级与标签尺寸估计下，选出一个**可复算、稳定、无碰撞、有上限**的常驻标签集合；异常/焦点/hover 强制保留。

### 6.2 预算（唯一公式，取代 P-5）

```
usableH = stage.h − topInset − bottomInset
area    = stage.w × usableH
cell    = (74+6) × (16+5) = 1680
areaBudget = floor(area × 0.085 / 1680)
occBudget  = visible ≤ 32 ? visible : ceil(visible × 0.5)
cap        = clamp(24, round(48 × sqrt(area / (1600×820))), 72)
B = min(cap, occBudget, areaBudget)
if k < 0.55: B = min(B, 12)
if k > 1.6 : B = min(cap, B+4)
B = max(4, B)

// 面板（非全屏）不走上式：
//   B = 0；budget = min(4, |forced|)，forced 按 hover > selected > focus > 祖先链 截断到 4
budget = max(B, |forced|)     // 仅全屏口径；极端时允许突破 B，须记 data-label-overflow
```

| 舞台 | 可见节点 | B |
|---|---|---|
| 1600×900 | 23 | 23 |
| 1600×900 | 96 | 48 |
| 1100×760 | 96 | 36 |
| 800×600 | 40 | 20 |
| 380×720 面板 | 90 | 0（聚焦链 4） |
| 3840×2160 | 200 | 72 |

> 上表的 820 / 680 可用高度沿用 `motion-labels.md §5.5` 的示例口径；**预闸一律按样张实际 `data-stage-*` 重算**（标准 insets = top 64 / bottom 72，见 `acceptance.md §2.2-2.3`）。按该口径 1100×760 实算 ≈34，与上表 36 的差异以重算值为准，不得两处各算一套。

`data-label-budget` 必须等于上式结果；`data-label-ink-ratio ≤0.06`（墨迹面积 / 舞台可用面积）。

### 6.3 优先级（集群驾驶员）

1. **绝对强留**：hover(`100000`) / selected(`97000`) / focus(`95000`) / focus 祖先链(`92000`)。
2. **异常强留**：depth ≤2 的 blocked/failed/cancelled **全部强留、不设配额**；depth >2 的按 blocked→failed→cancelled 取前 **12**；超出 → HUD `异常 +N`（可点击筛选），**不静默丢失**。
3. 其余按分数填满：`running 最久前 4 (70000)` → `分支根 64000` → `浅层关键 depth≤2 且 children≥3 (58000)` → `其余 running 48000` → `requested 44000` → `completed 10000`。
4. **completed 默认不进候选池**（非分支根、非焦点/选中）；完成的分支根按分支根进入。
5. 迟滞加分 +800（上一轮在集合内）；平局：分数降序 → 层号 → depth → id 字典序（显式比较，不许依赖不稳定 sort）。
6. 治理聚合**不参与画布竞争**，只在 HUD/dock 一行。

### 6.4 放置与稳定性

- 障碍集 = 可见节点矩形（inflate 2px）+ 安全区（pad 10）+ 顶/底栏 + 治理舱 + hover 卡 + 已放标签（pad 3）。
- 候选锚点顺序：上一轮锚点 → R → L → T → B → RT → RB → LT → LB；节点边缘到标签 ≥6px，标签间横 ≥6 / 纵 ≥5，引线 6–26px。
- **引线只在 gap>10px 时画**；标签不得压自己的节点（单独断言）。
- 成员冻结 140ms（镜头移动/缩放中不增删，只重定位）；成员集合不变时 `revision` 不递增（保证同输入同输出）。
- 重解时机：进出全屏 / 数据变化（节流 80ms）/ hover-selected-focus 变化（立即）/ 缩放平移停止 140ms / resize 防抖 120ms / 聚焦 tween 结束一次。**无心跳重解。**
- 强制项放不下：先降级到 C 层短名 → 贴最近边缘 + 引线 → 仍不行则 HUD 条带钉住（`pinned`），**绝不静默丢弃**。
- 复杂度：O(n log n + n·9·k)，100 节点 ≤2ms、200 节点 ≤4ms、最坏 8ms。

### 6.5 层级与形态

| 层 | 内容 | 出现条件 |
|---|---|---|
| A | 异常 + 焦点链 + 分支根，完整名（≤14 字） | 始终 |
| B | 运行最久 / 浅层关键，短名（≤10 字） | 预算有富余 |
| C | 其他运行，短名（≤6 字） | 仅 `k>1.2` 且预算富余 |
| D | 完成（非分支根） | 不常驻 |

- 视觉按 D-17：贴地墨字 + 3px 同底色 halo + 短引线；**`pointer-events:none`**（hover/点击由节点承担）。
- 分支根可加侧面短码（`C2`/`GOV`，8.5–9px），仅当立方体屏幕尺寸 ≥18px；**异常节点不用短码**。
- hover 增量**恰好 3 项**：运行时长 / 工具量 / 最后命令；卡高 ≤96px，每字段 1 行。

---

## 7. 缩略扩补图（结构指纹，不是小号主树）

| 形态 | 触发 | 尺寸 | 节点半径 | 上限 | 标签 | 交互 |
|---|---|---|---|---|---|---|
| **M0 指纹** | 当前回合钉住卡 | 196×66（≤1280 → 158×56） | 2.1（根 3.4） | 30 | 0 | 整图 → M2 |
| **M1 行内扩补** | 历史行展开 | 240×104（窄 190×92） | 1.8（根 3.0） | 60 | 仅分支根字母 ≤4 | 整图 → M2 |
| **M2 大扩补** | 点 M0/M1 / 「扩补」 | 560×280（420×220 ~ 640×320） | 2.4（根 3.8） | 120 | 分支根字母 + 异常编号 1~8 + 右侧补注列表 | 点编号 = 只读详情；点空白 = 关 |

- 只画 L1 结构 + L2 状态 + L3 异常；**治理出图**（图外一行 `治理 9 · 最深 3`）；无标签、无呼吸、无渐变、无阴影、无发光。
- 节点最小间距：M0 ≥4.5 / M1 ≥5 / M2 ≥7px；低于阈值 ⇒ **聚合**，不缩小硬塞；边宽 0.8 / 0.9 / 1px。
- **`[data-thumb] [data-node]` 数必须 = 0**；缩略图内**禁止** pan / zoom / hover 标签 / 右键 / 终止 / 跳转。
- 采样：`branchRoots ∪ anomalies ∪ root` 必保留；completed 按 `k=ceil(completed/max(1,B-|保留集|))` 采样，省略处在最近保留祖先画扇形刻度并在图外标 `+N`；**省略就是省略，不伪造节点**。
- 异常优先：异常永不因拥挤被撤；M2 异常 >8 时前 8 给编号，其余标 `+K 异常`。
- 只读：`[data-readonly=true]`；历史行展开/回放中终止与跳转全部禁用。

---

## 8. 自动聚焦 / 跳转会话 / 相机栈

### 8.1 点击语义

| 手势 | 结果 |
|---|---|
| 单击节点 | 选中 + **自动聚焦** + 打开节点卡 |
| 拖拽（位移 >4px） | 平移，不聚焦 |
| 滚轮 | 缩放，不聚焦；结束后 **250ms** 内点击只选中 |
| Shift/Ctrl/⌘ + 单击 | 多选，不聚焦 |
| 单击按钮/标签/操作 | 只执行动作（`stopPropagation`） |
| 双击节点 | 聚焦整棵分支（不是导航） |
| 单击空白 | 关节点卡；聚焦态则回退一级 |
| `Esc` | 模态 > 抽屉 > 预览 > 聚焦 > 全屏 |

### 8.2 聚焦取景（D-01）

```
safe = { left:16, right: drawerOpen? drawerW+16 : 16, top:64, bottom:72 }
pad  = 48（常规）/ 32（全屏）/ 24（≤1100）
F    = bbox(subtree(n)) ∪ bbox(ancestors→branchRoot) ∪ {n}
k_fit = min((safe.w-2pad)*0.72/F.w, (safe.h-2pad)*0.72/F.h)
k = clamp(k_fit, 1.35, 1.8)   // 若 1.35 会裁掉子树 ⇒ 用 k_fit（下限 0.6）
```

- 选中节点落在安全区 (55%, 50%)；节点卡由锚定层避让，**不反向推镜头**。
- 非聚焦节点 opacity 0.28、祖先链 0.72、边 0.18（120ms 内完成降权）。
- 目标已完整可见且 `k ≥ targetK×0.9` ⇒ **保持当前 k**（不抖）。
- 抑制清单 S1–S10 全保留（`interaction.md §2.4:238-251`）。

### 8.3 相机栈

- 每次聚焦/双击分支 push 当前相机，栈深 8；`Esc`/面包屑上级/空白 = pop（280ms）；`0`/适配/面包屑「本轮」= fit（320ms，清栈）。
- 用户手动 pan/zoom 后清栈，回退与全图都走 fit。
- 节点被移除 → 优先聚焦父节点，无父则 fit。
- 回合切换：清栈 + 清 `focusSession`，直接 fit；**不跨回合恢复镜头**。

### 8.4 跳转会话

- 入口只在节点卡 / 详情抽屉头部：`跳转会话 →`（副文案「只读查看该 subagent 会话」）。**hover 卡与缩略图不出现**；治理节点不出现（改「查看治理详情」）。
- 复用 `NAVIGATE_SUBAGENT` + `navChain`（根→…→目标），**不新增事件/不通路**；链不合法则省略 `navChain`，由消费侧回落。
- 点跳转时保存 `ReturnAnchor`（`rootSessionId/turnKey/nodeId/cam/fitMode/selectedId/focusNodeId/labelMode/govOpen`）并冻结相机；**不做镜头动画**。
- 返回：`← 返回集群树 · C2` → 恢复 anchor，**不重跑聚焦动画**（最多 160ms 淡入）；离开期间回合已变则丢弃 anchor、打开当前回合并 fit + toast。
- 禁用矩阵：root（隐藏）、治理（隐藏）、`requested` 且 session 缺失（禁用 + 原因 tooltip）、archive/replay（禁用）、终止模态打开/提交中（禁用）。**不做二次确认**。

---

## 9. 终止弹窗与回执

### 9.1 入口与前置

- 入口：节点卡「终止」、详情抽屉「终止」。
- 仅 `running | blocked | requested` 可终止；`completed | terminated | unknown` 不可；root 不可；`arbitrationStatus='arbitrating'` 禁用；历史/回放无入口。
- 点「终止」不导航、不聚焦（`stopPropagation`）。

### 9.2 范围 / 理由 / 流程

- 范围：**`subtree` 默认（含全部下级）** / `node`（仅当前，显示孤儿警告）。叶子隐藏范围选择。
- 后果预览（取代二次确认）：`将终止 1 个运行中 + 0 个已请求 / 2 个已完成保留 / 1 个阻塞保留（标上游已终止）/ 影响 6 个节点`。
- 理由（D-07）：`direction_drift 方向漂移` / `insufficient_evidence 证据不足` / `human_withdrawal 人类撤回` / `human_note`（原文 ≤120 字）/ `null`（无理由）。
- 弹窗**只说人话**（不出现 `EC-7`/`reason_code`）；回执保留术语。
- **无二次确认**：理由未选时确认禁用；custom 空 ⇒ 仍禁用；提交中全禁用、忽略连点。
- 幂等：`request_id = hash(target+scope+requested_at+actor)`；同目标已有 `confirmed_at` 不再弹窗；并发以先确证者为准。

### 9.3 回执（唯一通道 = `tool_result`）

```
actor=human | cause=human_terminated
reason_code ∈ {direction_drift, insufficient_evidence, human_withdrawal, human_note, null}
reason_text = 预设规范短标签 | 自定义原文 | null
confirmed_at != null          // 缺失 ⇒ 不得显示「已终止」
evidence ≥ 2（action_receipt + idle_confirm / cancel_reason）
scope ∈ {node, subtree} ; affected ⊆ subtree(target)（不含 completed/blocked）
delivery = tool_result ; renderer_visibility = hidden
parent.user_messages_added = 0 ; parent.interrupted = false
parent.turn_state ∈ {continued, not_active}   // 已结束不得写 continued
```

- **A/B 完成 + C 终止并存**：三条独立回执，互不覆盖；C 终止不改 A/B 为 terminated，也不把整回合标 terminated。
- 事件流只允许：`human.terminate.requested/confirmed`、`subagent.<t>.cascade`、`parent.receipt.delivered`、`parent.turn.continued`。**禁止** `user.message` / `prompt.injected` / `delivery=steer`。
- 无理由 = `reason_code=null` **且** `reason_text=null` **且** `confirmed_at!=null` **且** `evidence≥2`；UI 文案含「已确证 ≠ timeout / ≠ error」。
- `confirmed_at=null` ⇒ 节点**不**变 terminated，出现 `[data-term-unconfirmed]`，不出现「人类终止」。
- **硬红**：人类终止路径 `POST /api/session/*/prompt` 调用数 ≠ 0（含 F34 兜底、根起搏不得落在此路径）。

---

## 10. 归档 / 治理

### 10.1 回合

- 一次用户发送 = 一回合：`turnKey = ${rootSessionId}#round_<messageId>`；节点归属 = **spawn 回合**，不随后续活动漂移。
- 当前画布只渲染 live 回合；归档/回放用**快照 VM**，live 事件不得改变回放 DOM。
- 归档结构：当前回合钉住卡（LIVE 徽标 / 回合号 / 标题 / 提示词摘要 / 分支完成度 / **M0 指纹** / 「回到当前回合」）→ 日期组（今天默认展开，较早折叠）→ 历史行（时间 / 回合号 / 标题 / 节点数·深度·耗时 / 状态印章 / chevron）→ 行展开（摘要 + 状态桶 + 分支完成度 + 治理摘要 + **M1 指纹** + 「载入只读回放」）。
- 状态印章：`已完成 / 含终止 / 含阻塞 / 未确证`；**只要有 `requested` 或 `unknown` 就不得标「已完成」**。
- 隔离：两回合 `[data-node]` id 交集 = 0；`unassigned` 显式计数 `[data-unassigned-count]`，不静默并入 live。
- 历史只读：终止/跳转/重派/留言全部禁用；回放中 live 到达不改画面。

### 10.2 治理

- 折叠摘要 ≤4 字段：`治理 9 · 运行 3 · 阻塞 1 · 最深 3 层`；业务与治理计数**分列**（`业务 22（深 4）` / `治理 9（最深 3）`），禁止合成"总计"。
- 展开三族固定顺序 Geass → Homura → GN-004；成员按治理内部**相对**深度缩进；`unknown` 单独成组（不得默认归 Homura）。
- 点击成员 = **只读详情抽屉**（族/角色/父/相对+绝对深度/状态/时长/最后命令/证据）；默认**不发** `NAVIGATE_SUBAGENT`；「定位业务父节点」= 关抽屉并聚焦业务父节点（治理回主树唯一入口）。
- 展开/收起/点击**不改业务相机、不改业务节点数、不改业务统计**。
- 全屏：dock 隐藏，只留底栏 `治理 N` chip，点开只读 sheet；不铺治理标签。

---

## 11. 不得做（红线清单，样张一出现即判不合格）

1. **白框 / 白描边 / 浅色 halo 被读成白框**：面 `stroke` 亮度 >85% 且 α>0.4（语义虚线除外）；标签不得有填充底板。
2. **独立色块图例**：`[data-role=swatch]`、色点、胶囊、`role=legend` 常驻条、底部 `span.dot + 文字`。
3. **全显标签**：全屏"每个节点都有标签"；无预算、无优先级、无迟滞、无强制集合。
4. **药丸 / 卡片节点**：节点内 `<rect>`、`rx` 圆角矩形主体、体高比 <0.45、"顶面 + 34% 侧壁"。
5. **把终止当 user message**：任何 `prompt` 注入、`delivery=steer`、父会话 user 气泡、`user_messages_added≠0`。
6. **把 requested 当 completed / 把未确证当已终止**：`requested` 实心、`confirmed_at=null` 却显示「人类终止」、乐观更新。
7. **独立色点表达状态**，或**标签按状态上色**（标签第二套图例）。
8. **9 套状态渐变 + 分支色填充立方体**（不可维护 + 与状态通道竞争）。
9. **缩略图里放节点/标签/缩放/拖拽/终止/跳转**（退化成小号主树）。
10. **治理节点进主树画布**、治理计入业务统计、治理抢占相机。
11. **空闲不静止**：无限动画 ≠0、rAF 常驻、心跳重解标签、自动旋转/漂移/常态视差。
12. **「聚焦」按钮作为主路径**、hover 直接导航、双击导航（双击 = 聚焦分支）。
13. **`filter: drop-shadow` 于 `[data-node]`**、整组卡片投影、逐节点 `blur()`、4r 大光晕、旋转弧。
14. **零信息文案**（`SOLVER FIELD` / `求解器 = …`）、伪造节点/伪造历史行、把省略说成完成。
15. **把全屏标签泄漏到面板**；面板常驻异常标签（D-10）。

---

## 12. 机判锚点（样张必须提供的 DOM）

| 域 | 锚点 |
|---|---|
| 节点 | `[data-node]`、`data-state`(9)、`data-bucket`(6)、`data-geom`、`data-geom-version`、`data-lod`、`data-body-ratio`、`data-z`、`data-terrace`、`data-turn-key`、`aria-label` |
| 面 | `[data-face=top|left|right|bevel-nw|bevel-ne|bevel-front|core-top|core-side|chip|cut]`、`[data-face^=core]`、`[data-role=contact]` |
| 标签 | `[data-label]`、`data-label-count`、`data-label-budget`、`data-label-tier`(A/B/C)、`data-label-forced`、`data-label-overflow`、`data-label-ink-ratio`、`data-hover-field` |
| 图例 | `[data-legend-item]`、`[data-role=swatch]`（必须 0）、`aria-expanded`、`aria-pressed` |
| 缩略图 | `[data-thumb]`、`data-thumb-tier`(M0/M1/M2)、`data-thumb-nodes`、`data-thumb-anomalies`、`data-thumb-omitted`、`[data-anomaly-index]` |
| 镜头 | `[data-cam-world]` 的 transform 或 `data-cam-k/tx/ty` |
| 动作 | `[data-node-card]`、`[data-jump-session]`、`[data-detail]`、`[data-terminate]`、`[data-nav-path]`、`[data-return-cluster]` |
| 终止 | `[data-term-modal]`、`[data-term-scope]`、`[data-term-reason]`、`[data-term-consequence]`、`[data-term-unconfirmed]`、`#termConfirm` |
| 回执 | `[data-receipt-kind="task_terminated"]`、`data-receipt-delivery`、`[data-receipt-badge]` |
| 治理 | `[data-gov-dock]`、`[data-gov-field]`（≤4）、`[data-gov-family]`、`[data-gov-member]`、`[data-gov-node]`（必须 0）、`[data-gov-anchor]`（≤8） |
| 回合 | `[data-turn-key]`、`[data-readonly]`、`[data-unassigned-count]` |
| 全屏 / 运动 | `data-fs`、`data-motion-active`、`data-motion-breathing`、`data-motion-flow`、`data-motion-particles`、`data-idle-static` |

---

## 13. RED 先证项（两跑制，≥10 条必跑）

> 每案先跑 RED（故意期望失败，必须拿到 `AssertionError`），再跑 GREEN（正向断言通过）；两条同时成立才判"判据非恒真"。记录复算命令与断言原文入案卷。

| # | 案 | RED（期望失败） | GREEN（期望通过） | 为什么现在会红 |
|---|---|---|---|---|
| R1 | running ≠ completed | `expect(runningSignature).toEqual(completedSignature)` | running 有 core + 琥珀 + `animationName!=='none'`；completed 无 core 且 `animationName==='none'` | 生产 `running` 与 `completed` 同为 `#e8e4dc` 且无 core |
| R2 | 全屏密度 96 | `expect(labelCount).toBe(96)` | `labelCount ≤ 48` 且 `inkRatio ≤ 0.06` | V4 实测 77/96 |
| R3 | 380 面板无溢出 | `expect(outOfStage).toBeGreaterThan(0)` | `outOfStage===0 && overlapPairs===0` | 生产给每个非根节点固定 164px 标签，无预算/裁剪 |
| R4 | terminated 桶样式 | `expect(termStyle).toEqual(completedStyle)` | failed/cancelled 计算样式 ≠ completed（cut/环/去饱和） | 生产 CSS 混用桶名/状态名，`terminated`/`completed` 永不命中 |
| R5 | hover 强留 | `expect(hoverLabel).toBeNull()`（预算已满时） | hover 深层 completed ⇒ 标签出现并挤掉最低分 | 现有贪心按固定顺序、无强制集合 |
| R6 | 求解确定性 | 注入 `Math.random()` 抖动后 `expect(a.labels).not.toEqual(b.labels)` | 同输入两次 `labels+budget` 序列化一致（排除 `solveMs/revision`） | 任何抖动/时间依赖 |
| R7 | 空闲静止 | `expect(infinite).toBeGreaterThan(0)` | 500ms 内 rAF=0、无限动画=0、求解=0 | 任何常驻 rAF/粒子循环 |
| R8 | reduced-motion | `expect(infiniteAfterReduce).toBeGreaterThan(0)` | 无限动画 0、粒子 0、一次性 ≤1ms | 只写 media query 但 JS 仍在跑 |
| R9 | hover 增量 | `expect(fields).toBe(5)` | 恰好 3 个 `[data-hover-field]`，卡高 ≤96px | V4 hover 字段更杂 |
| R10 | 标签器械自检 | `expect(labelCount).toBe(0)` | `labelCount>0 && labelCount===data-label-count` | 选择器/层未挂载时，重叠断言会"恒真"→ 假绿 |
| R11 | 卡片回归 | `expect(nodeRects).toBeGreaterThan(0)` | `[data-node] rect === 0`、computed filter 不含 `drop-shadow`、`[data-role=stage-frame]===0` | V4 节点是 `rect rx` 圆角矩形 + 11 层叠加 |
| R12 | 等轴测真值 | `expect(ratio).toBe(1)` | 顶面 `w/h` 与 1.732 偏差 ≤2%；竖直棱 `|Δx|≤0.5px` | 2:1 伪等轴测 / 平面菱形贴片 |
| R13 | 缩略图隔离 | `expect(thumbNodes).toBeGreaterThan(0)` | `[data-thumb] [data-node]===0`、M0/M1 标签=0、无 `NAVIGATE_SUBAGENT` | 直接把主树 DOM 塞进缩略图 |
| R14 | 终止不注入父会话 | `expect(promptCalls).toBeGreaterThan(0)` | `promptCalls===0` 且父会话 `role=user` id 差集=0 | 树内留言 + F34 兜底仍在（`interaction.md §5.7`） |
| R15 | 未确证不显示终态 | `expect(nodeState).toBe('terminated')`（mock `confirmed_at=null`） | 节点保持原态 + `[data-term-unconfirmed]` 存在 | 乐观更新 / 把请求当确证 |
| R16 | 聚焦时序与抑制 | `expect(camK).toBe(beforeK)`（点击后） | 320±80ms 内 `cam` 变化且目标在 safe 内；拖拽 6px 后点击 `|Δk|≤0.01` | 瞬移聚焦 / 拖拽也聚焦 |

器械自检（任一项不成立 ⇒ 本案例只能判"**当前不可判定**"，不得报红/绿）：`[data-node]`>0；`getComputedStyle(face).fill` 非空非 none；顶面 4 点可解析；`getAnimations` 可枚举且 running 至少 1 条（或标注 reduced）；图例折叠/展开各命中一次；截图非空像素方差>0；`file://` 且无外部请求；reload 类须 `timeOrigin` 变化 + `nav_type=reload`；进程类须 PID/端口 owner（IPv4/IPv6 去重）。

---

## 14. 样张最小施工清单

1. 一份样张 = 单文件 `index.html`（无 CDN / 无构建 / 无外部图片字体）+ `NOTES.md`（写清与三份 divergent/融合配方的一致性）。
2. 必须实现 5 场景：`current`（23 节点）/ `archive` / `idle` / `large`（96 节点）/ `fullscreen`；4 视口：1600×980、1280×900、1100×760、380×720（面板）。
3. 必须可操作：点击聚焦、跳转会话（mock 可回退）、终止（有理由 / 无理由）、回执抽屉、缩略图 M0→M1→M2、治理聚合、全屏进出、主题切换（F 类）。
4. 必须提供 §12 全部锚点，并在 `NOTES.md` 自报"哪些锚点没做"——**没做就写没做，不得留空装作通过**。
5. 机器预闸按 `acceptance.md` 跑（每稿 5×4），绿了才算"可交给人类试玩"；机器绿 ≠ 人类批准。

---

## 15. 本轮不阻塞样张的开放项（登记，不自行拍板）

1. `reason_code` 与生产 `CancelReason.Source` 的字段对齐（需 s0601）。
2. 归档是否允许「只读跳转会话」（本轮按禁用实现）。
3. 治理成员是否允许「在只读会话中查看」（本轮次按钮，历史禁用）。
4. D3 是否进入任何默认场景（本轮一律 opt-in，不默认）。
5. `settling` 在真实链路里是否稳定可得（若常在 300ms 内跳过，D-11 的"允许不出现"即为实际形态）。

> 以上任何一项需要改变 **D-01~D-18** 的取值时，必须回到本文件改裁决号，不得在样张里私自换一套。
