# 样张 A · Triage Board（决策台）

> 性质：可人类审查的发散样张，不是生产实现。只读 `data/archive86.js`；不启动 dev、不连核/桥、无 CDN/字体/图片/构建。
> 打开：`file:///D:/eureka_agent/test_reports/f37/hsg/ui-redesign/samples/A_triage/index.html`

## 1. 人类任务

10 秒内回答：**archive 86 里先处理什么？** 先看 8 未闭合与 12 unbacked，再批量决定 62 个 placeholder；74 当前不可判定作为背景结论，不是 74 个待办。

## 2. 信息架构（先结论，后证据）

1. 顶栏：是什么（archive 86 / f37/b7 / closure / 批量导入 2026-10-30 09:40）、只读快照、快照年龄、重新加载本地快照。
2. 诊断条：74/8/4、62/12/12、authority none 86、evidence 86/86、0 supported。
3. 首屏三问：显式文本 + 「打开 8 未闭合」「打开 12 无证据」入口。
4. 主区左：**3×3 状态 × 桶矩阵**（9 格中 4 格非空，每格计数 + 前 2 条 claim），单击某格做交集精确过滤。
5. 主区右：**先看这些**队列（8 / 12 / 62，按处理价值排序）。
6. 下方：可搜索、可按状态/桶筛选的 claim 清单（86 行列表）。
7. 右侧二级：结构指纹（状态/桶聚合条，不是 86 个点），可滚动查看。
8. 卷宗：面包屑保留 全部 › f37/b7 › 状态/桶 › claim；字段含 asserted_status、bucket、authority、evidence、scope、generation、批次、source_file；原文与证据两条折叠；返回清单保留筛选与滚动位置。

## 3. 数据映射（真实 86）

| 维度 | 取值 | 来源 |
|---|---|---|
| 总量 | 86 | `HSG_ARCHIVE.total` |
| 断言状态 | 74 当前不可判定 / 8 未闭合 / 4 已闭合 | `status_counts` + 逐条 `asserted_status` 复算 |
| 桶 | 62 legacy_placeholder / 12 legacy_open / 12 legacy_unbacked | `buckets` + 逐条复算 |
| 矩阵非空格 | 不可判定×placeholder 62、不可判定×unbacked 12、未闭合×open 8、已闭合×open 4 | 逐条交叉计数 |
| authority | none 86 | 归档级常量（样张不伪造 per-claim authority） |
| evidence | 存在 86/86；0 supported | `evidence_present=86`；0 supported 来自审计口径与 legacy 归档语义 |
| 导入批次 | 2026-10-30 09:40 | 审计记录：86 条 anchor 同一时间戳 |
| 快照 | generated_at 2026-10-31 03:52 · seq 10161 | `HSG_ARCHIVE`（页面按本机时间显示 age） |

页面启动时逐条复算并与汇总比对；不一致会显示红色自检警告，不静默。

## 4. 表面语言

**Cherry 暗色 token**：背景 `#181818`、面板 `#212121`、边框 `#333/#3d3d3d`、文本层级、主色 `#00b96b` 仅用于键盘焦点环。归档状态不使用绿色 live 语义；状态色为中性灰（不可判定）、amber（未闭合）、slate（已闭合）、muted red（unbacked）。无紫蓝渐变、无星点、无 glow、无 drop-shadow、无渐变胶囊。

## 5. 与其他两案的差异

- **A**：先结论后图；一级对象 = 矩阵/队列；最短路径回答“先处理什么”。结构指纹只是二级聚合条。
- **B**：保留空间结构；一级对象 = 聚合环 + 12 个关键 claim 宝石；回答“问题在结构的哪个位置”。
- **C**：账本优先；一级对象 = 86 行审计表；回答“来源/证据/哪一行”。

## 6. 已知不足

1. `authority=none` 与 `0 supported` 是归档级结论，数据文件没有 per-claim authority/support 字段；样张没有伪造逐条取值。
2. 矩阵每格只露前 2 条 claim，其余进入清单；这是聚合优先约束，不是数据缺失。
3. `批量导入 2026-10-30 09:40` 为审计证据中的真实批次时间，数据文件本身只带 snapshot `generated_at`；两者在页面同时标注，不混为“实时”。
4. “重新加载本地快照”只是重新读取同一份 `archive86.js`，不会产生新数据；页面没有 live 视觉。
5. 86 行清单是列表，不是证据全文；证据文件内容只以 ref/hash 呈现，未打开真实 `.anchors` 文件（样张边界）。

## 7. 如何验证

```powershell
# 直接打开（无需 server）
start "" "D:\eureka_agent\test_reports\f37\hsg\ui-redesign\samples\A_triage\index.html"

# 三案 × 两视口 headless 验证（console/pageerror、溢出、计数、三问、下钻、返回）
python D:\eureka_agent\test_reports\f37\hsg\ui-redesign\verify\verify_samples.py

# 红先证（archive≠active / 缺 74 / 26 个等价点 / 计数漂移 / 手动档位）
python D:\eureka_agent\test_reports\f37\hsg\ui-redesign\verify\redgreen.py
```

截图：`verify/shots/A_triage-{1600x980,1100x760}-{default,detail}.png`。
