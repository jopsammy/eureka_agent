# 样张 B · Focus + Context Map（聚合环 + 焦点上下文）

> 性质：可人类审查的发散样张，不是生产实现。只读 `data/archive86.js`；不启动 dev、不连核/桥、无 CDN/字体/图片/构建。
> 打开：`file:///D:/eureka_agent/test_reports/f37/hsg/ui-redesign/samples/B_focus/index.html`

## 1. 人类任务

保留“结构感”，但取消 8 条伪辐条与手动远/中/近。人类先看**聚合环**：外环 74/8/4、内环 62/12/12；点击环段进入该段清单，再选单条 claim 进入**焦点 + 上下文**：祖先 chip、同 scope 其他 85 条、本组其他 N 条、证据与代际，右栏卷宗。

## 2. 信息架构

1. 顶栏：archive 86 / f37/b7 / closure / 批量导入 2026-10-30 09:40、快照年龄、重新加载本地快照。
2. 首屏三问条：显式文本 + 「8 未闭合」「12 无证据」入口。
3. 面包屑：全部 › f37/b7 › 状态/桶 › claim；点击可逐级回退。
4. 左栏索引：scope；外环状态 8/4/74；内环桶 12/12/62；结论（authority none 86、evidence 86/86、0 supported、archived ≠ 已闭合）。
5. 中心 cluster glyph：外环 3 段 = 断言状态，内环 3 段 = 桶；中心写 86 claims · archive。
6. 默认只显示 **12 个关键 claim 宝石**（8 未闭合 + 4 已闭合），不铺 86 个等价点；右侧总览列出这 12 条全名，可点选。
7. 相机：连续 wheel 缩放 + 拖拽平移 + 适配；**自动 LOD 按宝石屏幕半径**（dot <12px、compact 12–18px、full ≥18px），没有远/中/近按钮。
8. 焦点：选中宝石放大高亮、其余降透明度；底部上下文条给祖先、兄弟汇总、本组其他、证据、generation；右栏卷宗含原文/证据折叠。
9. 返回：保留筛选、面板滚动位置与选中撤销，不重置相机。

## 3. 数据映射（真实 86）

| 环/段 | 计数 | 来源 |
|---|---|---|
| 外环 未闭合 / 已闭合 / 当前不可判定 | 8 / 4 / 74 | 逐条 `asserted_status` |
| 内环 unbacked / open / placeholder | 12 / 12 / 62 | 逐条 `bucket` |
| 关键 claim 宝石 | 12 = 8 未闭合 + 4 已闭合 | 逐条 `asserted_status != 当前不可判定` |
| 兄弟汇总 | 同 scope 其他 85 条；本组其他 N-1 条 | 逐条计数（**不写死 84**：86 条中选中 1 条，兄弟为 85） |
| authority / evidence | none 86；文件存在 86/86；0 supported | 归档级常量与审计口径 |
| 导入批次 | 2026-10-30 09:40（1 批） | 审计记录（86 条同一时间戳） |

环段长度由真实计数 / 86 计算；页面启动时复算汇总并在不一致时显示自检警告。

## 4. 表面语言

**纸面砂 / 墨**（与集群树一致）：纸面 `#F3ECDF`、次级 `#E8DDCA`、墨 `#3B352B`、amber `#B4762F`、线 `rgba(90,74,52,.17)`、圆角 7px。平面材质、无阴影、无渐变、无星点、无霓虹。archive 默认 0 常驻动画、0 粒子；只有选中/筛选的 160–320ms 过渡；`prefers-reduced-motion` 全部瞬时。

## 5. 与其他两案的差异

- **B**：一级对象 = 聚合环与关键 claim；回答“问题在结构的哪个位置”，保留空间上下文。
- **A**：一级对象 = 矩阵/队列；回答“先处理什么”。
- **C**：一级对象 = 86 行账本；回答“来源/证据/哪一行”。

## 6. 已知不足

1. 默认 LOD 为 compact/dot 时，12 个宝石只有 hover / 选中 / 放大到 full 才显示完整标签；默认通过右侧 12 条清单提供全名。这是为避免 1600 宽度下 12 条长标签互相遮挡与越界。
2. `authority` 与 `supported` 是归档级结论；数据文件无 per-claim authority/support 字段，样张未伪造。
3. 环段是 `stroke-dasharray` 聚合弧，不是 74 个独立点；这是“聚合优先”的刻意选择。
4. 86 条全部同一导入时刻，页面不画时间轴；generation 全 1，故只写“无前驱/后继”。
5. 焦点上下文只汇总兄弟计数，不把所有 85 条都画到画布上；完整清单仍在右栏/环段清单中。
6. 相机缩放会让边缘宝石移出视口，这是相机行为，不是标签裁切；适配按钮可回到总览。

## 7. 如何验证

```powershell
start "" "D:\eureka_agent\test_reports\f37\hsg\ui-redesign\samples\B_focus\index.html"
python D:\eureka_agent\test_reports\f37\hsg\ui-redesign\verify\verify_samples.py
python D:\eureka_agent\test_reports\f37\hsg\ui-redesign\verify\redgreen.py
```

自动验证覆盖：环段点击精确 8/12、选中标签在画布内、放大到 full 显示 12 条标签、返回保留筛选、0 手动档位、0 紫蓝/星点、0 ellipsis。
截图：`verify/shots/B_focus-{1600x980,1100x760}-{default,detail}.png`。
