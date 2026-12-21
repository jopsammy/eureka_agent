# B 方向视觉深化 · 验证报告

> 日期：2026-10-31。性质：只读设计样张验证；不改生产代码，不碰 `modules/**`、`cherry-studio-v1.9/**`、`public/`、`.anchors/`；不启动 dev/核/桥；Playwright headless `file://`。
> 范围：`samples/B_variants/{atlas,orrery,gravity}/index.html` + 本目录对照页 + `verify_b_variants.py` + `shots/`。

## 1. 三案一句话视觉差异

| 案 | 视觉 idea | 一句话 |
|---|---|---|
| B1 `atlas` | 纸面星图 | 三块真实星座壳 + 86 颗星 + part_of 细射线；标签像天图注记。 |
| B2 `orrery` | 轨道仪 | 深石墨 + 黄铜三圈轨道带 + 空心核心；8 未闭 / 4 已闭是 open 带的两段弧。 |
| B3 `gravity` | 引力场 | 三口真实引力井 + 等势环 + 一条信任边界包围全场。 |

## 2. 机器验证结果

命令：

```powershell
$env:PYTHONIOENCODING='utf-8'
python D:\eureka_agent\test_reports\f37\hsg\ui-redesign\samples\B_variants\verify_b_variants.py
```

结果：**312 / 312 断言通过，0 失败，RED/GREEN PASS，耗时约 36.4s**（`report.json`）。

覆盖：3 案 × `{1600×980, 1100×760}` × {默认, 详情}。每案断言：

- `console errors = 0` / `pageerror = 0` / `external requests = 0`；
- `docOverflow=false`（宽/高）；
- `source=archive` 且 `active claims=0`；`total=86`；`[data-anchor]=86` 且 id 唯一；
- 86 个星点全部落在 map 内；3 个真实空间分区（`[data-region-bucket]=3`）；
- 默认 `[data-key-label]=12` 且可见 12；标签字号 ≥11px；标签文本不溢出标签框；0 ellipsis；
- 首屏三问文本存在且三问块在首屏内；首屏含 74/8/4、62/12/12、authority none 86、evidence 86/86、0 supported；
- 0 手动远/中/近；0 紫蓝 chrome；0 `star/neon/glow` class；0 radial-gradient；0 drop-shadow；
- archive 默认 running animation=0、infinite animation=0；**两次相隔 650ms 的截图字节完全一致**（无持续动画/粒子/闪烁）；
- 点 8 未闭合 → 精确 8 行；点 12 unbacked → 12 行；点 62 placeholder → 62 行；
- 选中后卷宗含全部要求字段与动作；不可用动作 disabled 且带原因；选中后只 1 个 `.anchor.is-selected`；聚焦保留 4 枚上下文 chip；
- 返回后筛选保留（8 行）且面包屑保留 `状态：未闭合`；
- 悬停只给 `claim_type / asserted_status / bucket` 三字段，不触发导航。

截图（12 张）：

```
shots/atlas-1600x980-default.png     shots/atlas-1600x980-detail.png
shots/atlas-1100x760-default.png     shots/atlas-1100x760-detail.png
shots/orrery-1600x980-default.png    shots/orrery-1600x980-detail.png
shots/orrery-1100x760-default.png    shots/orrery-1100x760-detail.png
shots/gravity-1600x980-default.png   shots/gravity-1600x980-detail.png
shots/gravity-1100x760-default.png   shots/gravity-1100x760-detail.png
```

## 3. 红先证（两跑制）

日志：`redgreen_log.txt`。三条必需红先证均为 **RED=AssertionError → GREEN=通过**：

1. archive 写成 active：`check_archive_not_active(fake_active)` → `AssertionError: source must be archive, got 'active'`；真实 archive → GREEN。
2. 首屏缺 74：把 `data-count="74"` 改为 `data-count="0"` → `AssertionError: first screen missing 74 status count`；三案真实 HTML → GREEN。
3. 手动远/中/近注入：`</header>` 前注入 `<button>远</button>` → `AssertionError: manual far/mid/near control found: ['远']`；三案真实 HTML → GREEN。
4. 附加：26 个实例标签超预算 → AssertionError；12 个关键标签 → GREEN。

## 4. 数据口径（未造差异）

- 86 claims：status **74 当前不可判定 / 8 未闭合 / 4 已闭合**；bucket **62 legacy_placeholder / 12 legacy_open / 12 legacy_unbacked**。
- 12 个关键 claim（8 未闭合 + 4 已闭合）在本数据集中**恰好全部在 legacy_open 桶**；三案都按真实数据落位，不假设分散。
- `authority=none 86`、`evidence 文件存在 86/86`、`0 supported` 是**归档级结论**；卷宗明确写“不是 per-claim 差异”。
- 全部 `status=archived`、`generation=1`、同一导入批次 2026-10-30 09:40；不画假时间轴，不把 archived 写成已闭合。
- `valid_until` 数据中不存在；卷宗写“未提供（归档数据无该字段）”，不填 `—` 冒充。

## 5. 已知不足

1. 只验证 1600×980 / 1100×760；未验证 1280×720、窄屏、触屏。
2. 12 个关键 claim 全在 open 桶是真实数据；若未来分布变化，标签列/行数需要重新求解（逻辑可复用，密度需重估）。
3. 三案都在 `file://` 下用本地 canvas 估算标签宽度；系统字体 fallback 在不同机器上可能有 1–2px 差异，验证已留 ≥5px 余量。
4. “打开源文件 / 查看活锚点”按只读样张边界禁用并给原因，未做真实 `.anchors` 解析或真实会话跳转。
5. B2 的轨道仪隐喻可能被读成“循环/运行中”；样张用静态、空心核与“archive 只读”文案明确反对这一读法，但仍需人类观感裁决。
6. 三案都是设计样张，不是生产实现；不宣称 W6/F37 闭合。

## 6. 推荐（供人类审查）

**推荐 B2 · Orrery**：它最像 Eureka/Cherry 的产品工具（深石墨中性 + 黄铜单一强调，无星云/星点），三条轨道带把 62/12/12 的空间分区做得最干净，中心空心核直接表达 `0 supported`，静态不旋转满足 archive 纪律；上下两排仪表铭牌让 12 个关键标签在 1100 宽度仍可读。

若人类更想要“纸面图谱”的叙事与更温和的表面语言，**B1 · Celestial Atlas** 是第二选择；它的三块星座壳和 part_of 射线最接近“锚点—scope”的原始图表语义，但“星图”仍可能被读成上一轮的星座隐喻。

B3 的引力井与信任边界概念最强，但“信任边界包住全部 86 条”有被误读为“这些都被信任”的风险；在 authority none / 0 supported 的负结论下，需要更强的文案或边界断口才能避免误读。
