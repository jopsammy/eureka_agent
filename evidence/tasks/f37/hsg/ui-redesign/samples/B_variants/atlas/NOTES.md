# B1 · Celestial Atlas（纸面星图）

> 性质：B 方向视觉深化样张，供人类审查；不是生产实现。
> 打开：`file:///D:/eureka_agent/test_reports/f37/hsg/ui-redesign/samples/B_variants/atlas/index.html`
> 单文件：内联 CSS/JS，只加载 `../../../data/archive86.js`（因为多了 `B_variants/` 一层，比旧样张多一级 `../`，仍然只读同一份共享数据）。

## 1. 视觉 idea

一张**纸面天图**，不是深空星空。三块真实星座区（placeholder 62 / open 12 / unbacked 12）以三枚大小、线型、位置不同的椭圆壳落在一张砂纸上；86 颗星不是同质圆点：填充/亮度表达 `asserted_status`，空心/断环表达 `bucket`，每颗星用极细 `part_of` 射线连回 scope 核心。默认只有 12 枚关键标签（8 未闭合 + 4 已闭合），其余靠悬停、聚焦或缩放揭示。

## 2. 信息架构

1. 顶栏：archive 86 · f37/b7 · closure · 1 批导入；只读快照；本地重载。
2. 首屏三问条：①这是什么；②74/8/4 + 62/12/12 + authority none 86 + evidence 86/86 + 0 supported；③先看 8 未闭合 / 12 unbacked，两组按钮可点。
3. 左栏：scope；状态 3 行、桶 3 行（可点筛选）；归档级结论。
4. 主图：三星座壳 + 86 星 + 12 标签 + scope 核心；壳与壳内状态小字都可点。
5. 右栏：总览 12 个关键 claim；筛选后精确清单；选中后卷宗。
6. 底栏：seq / 生成时间 / 导入批次 / 只读 / 快照年龄；主图下沿常驻上下文条（默认 4 枚 chip，选中后换成祖先/兄弟/证据/generation）。

## 3. 数据映射（真实 86，不造差异）

| 通道 | 绑定 | 取值 |
|---|---|---|
| 星填充/亮度 | `asserted_status` | 未闭合 8（暖 amber）· 已闭合 4（墨绿）· 当前不可判定 74（低对比灰） |
| 星轮廓 | `bucket` | placeholder 62 空心 · unbacked 12 断环 · open 12 实心 |
| 空间分区 | `bucket` | 3 个椭圆星座壳，大小按 62/12/12；不是 8 条伪辐条 |
| 标签数量 | 关键 claim | 12 = 8 未闭合 + 4 已闭合（本数据集恰好全在 open 桶） |
| 射线 | `part_of` | 86 颗星各一条到 scope 核心；不画星间连线 |
| authority / evidence / supported | 归档级结论 | none 86；文件存在 86/86；0 supported；不做 per-claim 伪造 |
| 时间 / generation | 归档级常量 | 同一批次 2026-10-30 09:40；全量 generation 1；不画时间轴 |

## 4. 布局与自动 LOD

- 布局是纯函数：无随机、无手动远中近；三壳位置/半径由容器尺寸推导。
- open 内 8 未闭合在外环、4 已闭合在内环；placeholder 用确定性 phyllotaxis；unbacked 用确定性 12 等分环。
- 相机：连续 wheel 缩放 / 拖拽平移 / 适配；缩放范围 1–5。
- 自动 LOD 按星屏显半径：`<7px` dot、`7–11px` compact、`≥11px` full；界面只显示“自动布局：3 组 / 0 手动档位”，没有远/中/近按钮。
- 默认 12 个关键标签；选中后隐藏其余关键标签，只保留选中 claim 的聚焦标签（避免放大后被裁切），组壳/计数仍在。

## 5. 动效

- 首屏一次性星点落位：420ms + 最多 72ms 错峰（约 492ms）。
- 选中：320ms 相机轻推（1.18×，围绕图心，保留三壳上下文）+ 320ms 证据线一次性画出。
- 筛选：180ms 透明度过渡。
- archive 默认 0 循环 / 0 粒子 / 0 闪烁；`prefers-reduced-motion` 全部瞬时。

## 6. 与 B2 / B3 的差异

- **B1**：纸面星图；三块星座壳；星点 + 细射线；标签在 open 星座左右两列；阅读像天图/图谱。
- **B2**：深石墨轨道仪；三圈同心轨道带；黄铜珠 + 空心核心；标签在上下两排“仪表铭牌”。
- **B3**：深墨引力场；三个引力井 + 同心等势环；一条信任边界包住全场；标签围绕 open 井以 4/4/4 分布。

## 7. 已知不足

1. 12 个关键 claim 恰好全在 open 桶；这是真实数据，不是布局假设。若未来关键 claim 分散到其它桶，标签求解器需要重新分配（当前 columns 逻辑按 x 左右分栏，仍可用但密度会变）。
2. 1100×760 下左栏顶部第一枚标签贴近图头上沿；已留 14px 内边距，但再窄的视口未验证。
3. `authority none / evidence 86/86 / 0 supported` 是归档级结论；详情页明确写“不是 per-claim 差异”，没有伪造每条 claim 的 authority/evidence。
4. `valid_until` 在数据中不存在，详情页写“未提供（归档数据无该字段）”，不填 `—` 冒充。
5. “打开源文件 / 查看活锚点”在只读样张中禁用并给出原因；未做真实 `.anchors` 文件解析或真实会话跳转。
6. 机器验证只覆盖 1600×980 / 1100×760；未覆盖 1280×720、窄屏、触屏。

## 8. 验证

```powershell
$env:PYTHONIOENCODING='utf-8'
python D:\eureka_agent\test_reports\f37\hsg\ui-redesign\samples\B_variants\verify_b_variants.py
```

截图：`../shots/atlas-{1600x980,1100x760}-{default,detail}.png`。
