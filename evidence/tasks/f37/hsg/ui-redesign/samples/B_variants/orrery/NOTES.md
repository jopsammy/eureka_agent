# B2 · Orrery（轨道仪）

> 性质：B 方向视觉深化样张，供人类审查；不是生产实现。
> 打开：`file:///D:/eureka_agent/test_reports/f37/hsg/ui-redesign/samples/B_variants/orrery/index.html`
> 单文件：内联 CSS/JS，只加载 `../../../data/archive86.js`（B_variants 多一层，故比旧样张多一级 `../`）。

## 1. 视觉 idea

一台**深石墨 / 黄铜的轨道仪**，Cherry 暗色中性，不是紫蓝星云。中心是空心 scope 核心（`0 supported` = 中心无实心核），三条轨道带分别承载 placeholder 62 / open 12 / unbacked 12；86 个锚点是轨道上的黄铜珠，按确定性角度分布。open 带用两段弧强调 8 未闭合 / 4 已闭合；unbacked 珠断环；placeholder 珠空心；authority none 用**全局断环框**表达一次，不逐星重复。默认不旋转。

## 2. 信息架构

1. 顶栏 + 首屏三问条与 B1/B3 一致（archive 86 / f37/b7 / closure / 1 批；74/8/4 + 62/12/12 + authority none + evidence 86/86 + 0 supported；先看 8 / 12）。
2. 左栏：scope、状态、桶、归档级结论；状态/桶可点筛选。
3. 主图：三条可点轨道带 + 86 珠 + 中心核心 + 12 个关键标签（上下两排仪表铭牌，带引线）。
4. 右栏：总览 / 精确清单 / 卷宗。
5. 底栏 + 主图下沿上下文条（默认显示自动布局、86 在场、12 标签；选中后换成祖先/兄弟/证据/generation）。

## 3. 数据映射

| 通道 | 绑定 | 取值 |
|---|---|---|
| 三条轨道带 | `bucket` | 外圈 placeholder 62 · 中圈 open 12 · 内圈 unbacked 12 |
| 珠填充/亮度 | `asserted_status` | 未闭合 8（亮黄铜）· 已闭合 4（哑绿）· 当前不可判定 74（低亮石墨） |
| 珠轮廓 | `bucket` | placeholder 空心 · unbacked 断环 · open 实心 |
| open 带弧段 | `asserted_status` | 8 未闭合弧 + 4 已闭合弧 |
| 中心核心 | 归档级结论 | 空心 = 0 supported；不是 per-claim 字段 |
| authority / evidence | 归档级结论 | 全局断环框 + 侧边标注；evidence 86/86 存在，不声称支撑 |
| 标签 | 关键 claim | 12 = 8 未闭合 + 4 已闭合（本数据全在 open 带） |

## 4. 布局与自动 LOD

- 轨道半径按容器短边推导；珠角度 = 桶内确定性排序后的等分角（open 加 15° 相位）。
- placeholder 62 使用内外两条子轨道交替落位，避免 62 珠同圈拥挤。
- 相机连续 zoom / pan / fit；缩放 1–5。
- 自动 LOD 按星屏显半径（dot / compact / full）；没有远/中/近。
- 默认 12 标签在上下两排；选中后隐藏其余关键标签，只保留聚焦标签，避免放大裁切。

## 5. 动效

- 轨道一次性绘制（600ms，stroke-dashoffset 1→0）。
- 珠落位 480ms + 最多 88ms 错峰（约 568ms）。
- 选中：320ms 围绕图心轻推至 1.18×，保留三条轨道上下文；320ms 证据线一次性画出。
- archive 默认不旋转、0 循环、0 粒子；`prefers-reduced-motion` 全部瞬时。

## 6. 与 B1 / B3 的差异

- **B2**：同心轨道仪；黄铜/石墨；上下铭牌标签；中心空心核。
- **B1**：纸面星图；三块星座壳；细射线；左右两列标签。
- **B3**：引力井 + 等势环 + 信任边界；暖墨/暖灰；4/4/4 环绕标签。

## 7. 已知不足

1. 1100×760 下上下标签排与最外轨道之间只剩约 10–20px 呼吸；再窄的视口未验证。
2. 12 个关键 claim 全在 open 带是真实数据；若关键 claim 分布到其它带，标签仍会按 y 分上下两排，但引线会变长。
3. authority/evidence/supported 是归档级结论，详情页明确注明不是 per-claim 差异。
4. `valid_until` 数据缺失，详情写“未提供”，不伪造。
5. 禁用动作（查看活锚点 / 打开源文件）只给原因，不生成映射页。
6. 机器验证仅覆盖 1600×980 / 1100×760。

## 8. 验证

```powershell
$env:PYTHONIOENCODING='utf-8'
python D:\eureka_agent\test_reports\f37\hsg\ui-redesign\samples\B_variants\verify_b_variants.py
```

截图：`../shots/orrery-{1600x980,1100x760}-{default,detail}.png`。
