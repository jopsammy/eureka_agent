# HSG UI 重设计 · 三个样张（只读）

> 目的：给人类审查三种**信息架构不同**的发散样张，不是生产实现，不是最终方案。
> 边界：只写本目录与 `../verify/`；未改 `modules/**`、`cherry-studio-v1.9/**`、`public/`、`.anchors/`；未启动 dev、未碰核/桥、未弹可见窗。
> 数据：`../data/archive86.js`（真实 archive 86：status 74/8/4，bucket 62/12/12，authority none 86，evidence 86/86，0 supported，1 批导入 2026-10-30 09:40）。

## 2026-10-31 更新：B 方向视觉深化（新三案）

人类裁决：B 的“图形化 / 空间形式”符合意图，但上一轮 B 的 donut + 12 个散点视觉 idea 不合格；A/C 的纯罗列不符合意图。**只沿 B 发散的新三案**：

- 对照页：`file:///D:/eureka_agent/test_reports/f37/hsg/ui-redesign/samples/B_variants/index.html`
- B1 Celestial Atlas（纸面星图）：`samples/B_variants/atlas/index.html`
- B2 Orrery（轨道仪）：`samples/B_variants/orrery/index.html`
- B3 Gravity Field（引力场）：`samples/B_variants/gravity/index.html`

新三案验证：`python samples/B_variants/verify_b_variants.py` → `samples/B_variants/REPORT.md` / `report.json` / `redgreen_log.txt` / `shots/`。旧 A/B/C 保留为**上一轮反例**，不删除。

## 一眼看什么（上一轮 A/B/C，保留作反例）

1. **首屏三问是否直接有答案**：这是什么（archive 86 / f37/b7 / closure / 批量导入 2026-10-30 09:40）；有没有问题（74/8/4、62/12/12、none 86、86/86、0 supported）；先看哪（8 未闭合 + 12 unbacked 的可点入口）。
2. **一级对象是不是判断/聚合**：A = 矩阵/队列；B = 聚合环/焦点；C = 86 行账本。没有一案把 86 个等价点当主画面。
3. **下钻是否走通**：状态/桶 → 精确清单 → claim 卷宗 → 原文/证据折叠；返回保留选中与面包屑。
4. **视觉是否像 Eureka/Cherry 产品**：A = Cherry 暗色；B/C = 纸面砂/墨。没有紫蓝星云、随机星点、霓虹、装饰性 glow。
5. **归档是否诚实**：页面写“只读归档快照 / 不是实时数据”，显示快照年龄与导入批次；archive 不用 live 绿。

## 如何打开

无 server、无构建、无 CDN，直接 `file://`：

- **新三案对照页**：`file:///D:/eureka_agent/test_reports/f37/hsg/ui-redesign/samples/B_variants/index.html`
- **B1 / B2 / B3**：`samples/B_variants/{atlas,orrery,gravity}/index.html`
- 上一轮反例对照页：`file:///D:/eureka_agent/test_reports/f37/hsg/ui-redesign/samples/index.html`
- 上一轮 A（Cherry 暗色）：`samples/A_triage/index.html`
- 上一轮 B（纸面砂/墨，donut + 12 散点）：`samples/B_focus/index.html`
- 上一轮 C（纸面砂/墨）：`samples/C_ledger/index.html`

每案是单文件 `index.html`（内联 CSS/JS）。旧 A/B/C 加载 `../../data/archive86.js`；新三案在 `B_variants/<name>/` 下，加载 `../../../data/archive86.js`（多一层目录，仍是同一份共享数据）。

## 人类审查问题清单

1. 5 秒内能否只读首屏答出三问？哪一问仍然要猜？
2. 你第一眼会点哪里？它是否就是“先处理”的入口（8 未闭合 / 12 unbacked）？
3. 86 条里你能否在 30 秒内找到一条 claim 的 `asserted_status`、`bucket`、`authority`、`evidence`、`source_file`？
4. 选中一条后返回，筛选/滚动/面包屑是否还在？是否丢失上下文？
5. 是否能看出“archived ≠ 已闭合”“0 supported”“authority none 是责任缺口”？
6. 标签是否完整可读（无省略号、无 1 个字截断）？字号是否吃力？
7. 画面是否像同一产品的治理工具，而不是演示星空？有没有装饰性发光/渐变胶囊？
8. 动效是否只在表达状态？archive 是否有常驻循环/粒子/闪烁？
9. 若明天有 active 会话（跨回合、状态迁移、真实时间差），哪一案的结构最容易长大？
10. 你愿意把哪一案交给实现？为什么？哪一案明确不要？

## 自动验证（headless，file://）

新三案：

```powershell
$env:PYTHONIOENCODING='utf-8'
python D:\eureka_agent\test_reports\f37\hsg\ui-redesign\samples\B_variants\verify_b_variants.py
```

上一轮 A/B/C：

```powershell
python D:\eureka_agent\test_reports\f37\hsg\ui-redesign\verify\verify_samples.py
python D:\eureka_agent\test_reports\f37\hsg\ui-redesign\verify\redgreen.py
```

- `verify_samples.py`：3 案 × {1600×980, 1100×760}，每案默认 + 详情/筛选截图；断言 console/pageerror=0、docOverflow=false、archive 86 可点达、首屏三问、计数精确、状态/桶/矩阵/环段过滤、选中详情与返回保留、0 手动远中近、0 紫蓝/星点/霓虹、0 ellipsis、实例标记 ≤12。
- `redgreen.py`：5 条红先证（archive 写成 active / 首屏缺 74 / 26 个等价点 / 计数漂移 74→75 / 手动档位），RED 必须 `AssertionError`，GREEN 通过；日志 `verify/redgreen_log.txt`。
- 结果与截图索引：`verify/REPORT.md`、`verify/shots/`。

## 文件

```
samples/
  index.html          上一轮三案并排入口（现标为反例）+ 新三案入口 banner
  README.md           本文件
  A_triage/index.html + NOTES.md         上一轮反例
  B_focus/index.html  + NOTES.md         上一轮反例（donut + 12 散点）
  C_ledger/index.html + NOTES.md         上一轮反例
  B_variants/
    index.html        新三案视觉差异对照页
    atlas/index.html + NOTES.md
    orrery/index.html + NOTES.md
    gravity/index.html + NOTES.md
    verify_b_variants.py
    REPORT.md / report.json / redgreen_log.txt
    shots/*.png       12 张（3 案 × 2 视口 × 默认/详情）
    _build.py         三案共用的单文件生成器（交付物仍是各 index.html）
verify/
  verify_samples.py   双视口 headless 断言 + 截图
  redgreen.py         红先证两跑制
  REPORT.md           验证结果、截图、限制
  report.json         机器可读结果
  redgreen_log.txt    红先证原始输出
  shots/*.png         12 张截图（3 案 × 2 视口 × 默认/详情）
```
