# 样张 C · Audit Ledger（审计账本）

> 性质：可人类审查的发散样张，不是生产实现。只读 `data/archive86.js`；不启动 dev、不连核/桥、无 CDN/字体/图片/构建。
> 打开：`file:///D:/eureka_agent/test_reports/f37/hsg/ui-redesign/samples/C_ledger/index.html`

## 1. 人类任务

用最快路径回答“**来源是什么、证据在哪、哪一行有问题**”。86 条 claim 一行一条；顶部先给句结论；左侧 scope/状态/桶索引；右侧卷宗；结构缩略图仅作可选第二面。

## 2. 信息架构

1. 顶栏：archive 86 / f37/b7 / closure / 批量导入 2026-10-30 09:40、快照年龄、重新加载本地快照。
2. 结论条：74 不可判定 / 8 未闭合 / 4 已闭合；62 placeholder / 12 open / 12 unbacked；authority none 86；evidence 86/86；0 supported；右侧明确“1 批导入，不是时间演化”。
3. 首屏三问条：是什么 / 有没有问题 / 先看哪，并提供 8 与 12 的精确入口。
4. 左栏：scope 索引、状态索引（8/4/74）、桶索引（12/12/62）、导入批次/快照卡、可折叠结构指纹（聚合条）。
5. 主区：**86 行审计表**（claim id、状态、桶、权威、证据、source_file、代际），支持搜索、状态/桶过滤、面包屑。
6. 右栏：默认显示 scope/批次/权威/证据的来源结论；选中行后显示卷宗（字段 + 原文折叠 + 证据折叠 + 返回）。
7. 窄视口（≤1250px）右栏变为覆盖式抽屉，账本获得全部横向空间；返回后筛选与滚动位置保留。
8. 行点击/回车打开卷宗；归档只读，无编辑/终止/重新打开。

## 3. 数据映射（真实 86）

| 列/项 | 取值 | 来源 |
|---|---|---|
| claim id | `legacy.*` 完整 id | `claims[].id` |
| 状态 | 74 当前不可判定 / 8 未闭合 / 4 已闭合 | `claims[].asserted_status`（与 `status_counts` 复算） |
| 桶 | 62 placeholder / 12 open / 12 unbacked | `claims[].bucket`（与 `buckets` 复算） |
| 权威 | none | 归档级常量（数据文件无 per-claim 字段，未伪造） |
| 证据 | 文件存在 86/86；0 supported | `evidence_present` + 审计口径 |
| source_file | 每行真实文件名 | `claims[].source_file` |
| 代际 | generation 1 | `claims[].generation` |
| 批次 | 2026-10-30 09:40（1 批） | 审计记录（86 条同一时间戳） |
| 快照 | 2026-10-31 03:52 · seq 10161 | `generated_at` / `seq` |

## 4. 表面语言

**纸面砂 / 墨（干净、密、可读）**：纸面 `#F3ECDF`、卡片 `#EDE3D2`、墨 `#3B352B`、amber `#B4762F`、1px 暖墨线、圆角 7px。正文/表格/标签 11px（低于 11px 的仅不存在），无 ellipsis、无渐变、无星点、无霓虹、无阴影；archive 无 live 绿色。动效仅首屏一次性 300ms 与选中过渡，reduced-motion 瞬时。

## 5. 与其他两案的差异

- **C**：一级对象 = 86 行账本；来源/证据/行级下钻最快，最“密”。
- **A**：一级对象 = 矩阵/队列；先给处理顺序。
- **B**：一级对象 = 聚合环 + 12 个关键 claim；保留空间结构。

## 6. 已知不足

1. 86 行表是**列表**（允许 >50 实例的列表呈现），不是 86 个图标记；默认未画空间图。
2. authority=none 与 0 supported 为归档级结论，数据文件无逐条字段；样张未造逐条值。
3. source_file 较长时换行显示（不省略），行高会变化；1100 宽下仍保持可读。
4. 没有逐条 created/asserted 时间，只有同一导入批次；页面明确拒绝画假时间轴。
5. 证据文件只显示 ref/hash（折叠区），未打开真实 `.anchors` 文件；这是样张边界。
6. “重新加载本地快照”只重新读取同一份 `archive86.js`，不产生新数据。

## 7. 如何验证

```powershell
start "" "D:\eureka_agent\test_reports\f37\hsg\ui-redesign\samples\C_ledger\index.html"
python D:\eureka_agent\test_reports\f37\hsg\ui-redesign\verify\verify_samples.py
python D:\eureka_agent\test_reports\f37\hsg\ui-redesign\verify\redgreen.py
```

自动验证覆盖：86 行可点达、8/12 精确过滤、详情与返回保留、0 溢出、0 手动档位、0 紫蓝/星点、0 ellipsis。
截图：`verify/shots/C_ledger-{1600x980,1100x760}-{default,detail}.png`。
