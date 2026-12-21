# B3 · Gravity Field（引力场）

> 性质：B 方向视觉深化样张，供人类审查；不是生产实现。
> 打开：`file:///D:/eureka_agent/test_reports/f37/hsg/ui-redesign/samples/B_variants/gravity/index.html`
> 单文件：内联 CSS/JS，只加载 `../../../data/archive86.js`（B_variants 多一层，故多一级 `../`）。

## 1. 视觉 idea

一张**深墨 / 暖灰的引力场图**，不是星云紫。三个真实“引力井”对应三个 bucket：placeholder 62（大井）、open 12（上井）、unbacked 12（右井）。86 个锚点按确定性径向/螺旋求解落在井周围；每口井有 3 圈等势环。中心 scope 核心被一条**信任边界**（不规则七边形）包围，边界上写 authority none 86 / evidence 86/86 / 0 supported。井内状态用亮度/环，unbacked 断环，placeholder 低亮；不制造星间伪关系。

## 2. 信息架构

1. 顶栏 + 首屏三问条（与 B1/B2 一致：86 / f37/b7 / closure / 1 批；74/8/4；62/12/12；authority none；evidence 86/86；0 supported；先看 8 / 12）。
2. 左栏：scope、状态、桶、归档级结论；可点筛选。
3. 主图：三井 + 等势环 + 信任边界 + 86 锚点 + 12 关键标签（open 井周围 4 上 / 4 左 / 4 右）。
4. 右栏：总览 / 精确清单 / 卷宗。
5. 底栏 + 上下文条（默认 4 枚 chip；选中后祖先/兄弟/证据/generation）。

## 3. 数据映射

| 通道 | 绑定 | 取值 |
|---|---|---|
| 三口引力井 | `bucket` | placeholder 62 · open 12 · unbacked 12 |
| 星填充/亮度 | `asserted_status` | 未闭合 8（暖亮）· 已闭合 4（哑绿）· 当前不可判定 74（低对比） |
| 环型 | `bucket` | placeholder 空心 · unbacked 断环 · open 实心 |
| 等势环 | 布局/组壳 | 每井 3 圈，仅作空间分区提示，不编码数据差异 |
| 信任边界 | 归档级结论 | authority none 86 + evidence 86/86 + 0 supported |
| 标签 | 关键 claim | 12 = 8 未闭合 + 4 已闭合（本数据全在 open 井） |

## 4. 布局与自动 LOD

- 三井位置/半径由容器尺寸推导；星位是纯函数：open 外环 8 + 内环 4；placeholder 确定性 phyllotaxis；unbacked 12 等分环。
- 相机连续 zoom / pan / fit；缩放 1–5；默认总览。
- 自动 LOD 按星屏显半径；无远/中/近按钮；界面显示“自动布局：3 组 / 0 手动档位”。
- 默认 12 标签；选中后隐藏其余关键标签，只保留聚焦标签，避免放大裁切。

## 5. 动效

- 首屏星点“被吸入井位”：660ms + 最多 35ms 错峰（约 695ms，B3 规格的 700ms 量级）。
- 选中：320ms 围绕图心轻推至 1.18×（保留三口井上下文）+ 320ms 局部引力/证据线一次性画出。
- 筛选：180ms；archive 无持续漂移、0 循环、0 粒子；`prefers-reduced-motion` 全部瞬时。

## 6. 与 B1 / B2 的差异

- **B3**：引力井 + 等势环 + 信任边界；暖墨/暖灰；标签在 open 井周围 4/4/4。
- **B1**：纸面星图；三星座壳 + part_of 细射线；左右列标签。
- **B2**：石墨/黄铜轨道仪；同心轨道带；上下铭牌标签。

## 7. 已知不足

1. 1100×760 下左侧标签列与 placeholder 井之间只剩约 20–30px；再窄的视口未验证。
2. 信任边界是不规则七边形，是视觉边界不是数据边界；它不声称每颗星都在“安全区”内。
3. authority/evidence/supported 是归档级结论，详情页明确注明不是 per-claim 差异。
4. `valid_until` 数据缺失，详情写“未提供”。
5. “查看活锚点 / 打开源文件”禁用并给原因；不做真实文件解析/会话跳转。
6. 机器验证仅覆盖 1600×980 / 1100×760。

## 8. 验证

```powershell
$env:PYTHONIOENCODING='utf-8'
python D:\eureka_agent\test_reports\f37\hsg\ui-redesign\samples\B_variants\verify_b_variants.py
```

截图：`../shots/gravity-{1600x980,1100x760}-{default,detail}.png`。
