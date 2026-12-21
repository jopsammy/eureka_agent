# B1 Celestial Atlas v2 · 验收报告

> 日期：2026-10-31。对象：`samples/B1_v2/index.html`（单文件，`file://` 直开，只读 `data/archive86.js`）。
> 方式：Playwright headless Chromium；无 server、无网络、无可见窗；脚本内建 300s deadline。
> 结论：**241 / 241 条机器断言通过，0 失败**；红先证 **R1–R6 全部 RED=AssertionError / GREEN 通过**；8 张截图已生成。
> 边界：机器断言不替代人类 5 秒三问、观感签收与 GN-004；本报告不宣称 F37/W6 闭合。

## 1. 运行命令与用时

```powershell
$env:PYTHONIOENCODING='utf-8'
python D:\eureka_agent\test_reports\f37\hsg\ui-redesign\verify_b1_v2\verify.py
python D:\eureka_agent\test_reports\f37\hsg\ui-redesign\verify_b1_v2\redgreen.py
```

| 项 | 值 |
|---|---|
| 机器验收 | 241 / 241 通过，0 失败，28.11s |
| 红先证 | 6 / 6 条，RED 均 `AssertionError`，GREEN 均通过 |
| 视口 | 1600×980 / 1280×800 / 1100×760 / 380×720；另 800×490（200% 等效） |
| 外部请求 | 0（`http/https` 请求计数 0） |
| console / pageerror | 0 / 0 |
| 截图 | 8 张（4 视口 × 默认/详情） |
| 原始日志 | `verify_log.md` / `report.json` |

## 2. 覆盖（spec §9.1 A01–G08）

| 组 | 覆盖 |
|---|---|
| A 数据真实性 | 86 / unique 86；74 / 8 / 4；62 / 12 / 12；交叉表精确；archive / 0 active / archived 86 |
| B 禁止伪造 | 0 per-claim authority/evidence/support/impact/generation/time；0 形状通道；0 逐颗环/点；0 时间轴；`1 批` 1 次；0 绿色成功态 |
| C 文本预算 | chrome 69（≤90）；+cartouche 102（≤130）；+labels 308（≤350）；无 `。`；非标签串 ≤24；8 标签；`归档/只读` 各 1；`closure/seq/sha256/authority/evidence/导入` 默认 0；常驻文本元素 10 |
| D 图形与图例 | 四签名 62/12/8/4；断口 70°；封环无 dash；灰度结构可分；placeholder α .50 / r 2.6；unbacked α .75 / r 3.4 / 壳线虚线；cartouche 非表格、默认 33 字 / 展开 120 字；断框缺口 14px；细环无 dash；空心核双层；glyph 映射；1600/1100 默认态 0 交集 |
| E 布局与标签 | 0 左栏/qbar/底栏/focusbar；默认面板 width 0；顶栏 44；map full-bleed；四档无横向溢出；标签完整无省略、≤2 行、≥11px、0 重叠、安全区 +8；1100 首标签 y=204（≥36）；标签不压壳/标题/核/cartouche；选中星不被面板遮 |
| F 卷宗与交互 | 首屏 10 行 / 79 汉字；3 组 / 2 折叠 / 3 enabled / 0 disabled / 2 aria-disabled 有原因；seal 19px；判断区 122px（≤140）；面包屑 2/3 段、无 f37/b7 段、nowrap；chips 2；0 kv/dl；壳 body 0 行 + chip；计数清单 8 / 12；62 摘要 → `data-total=62` 且渲染 20；roving 1；Esc 四级 + 焦点归还；aria-live 1 polite；诚实词表 |
| G 动效与响应式 | 时长 {160,240,320}；easing ≤3；idle running=0 / infinite=0 / rAF=0；650ms 两次截图字节一致；reduced-motion 0 动画 / 0 rAF / 相机跳变；首屏 320ms + 错峰 ≤132ms 一次性；四档 0 溢出/0 裁切；800×490 无横向滚动、字号 ≥11、列表可滚到底；380 标签 0 / 指纹 3 椭圆 / 按钮 ≥44px |

## 3. 红先证（两跑制）

日志原文：`redgreen_log.txt`。

| # | 反事实注入 | RED（必须 AssertionError） | GREEN |
|---|---|---|---|
| R1 | 注入 4 个 `[data-key-label][data-label-status="已闭合"]` | `expected 8 key labels, got 12` | 8 个未闭合标签；0 个已闭合标签 |
| R2 | 给首颗星注入 `data-authority/evidence/supported/generation` + `.authority-ring` + `.evidence-dot` | `per-claim constant attributes found: 1` | 0 per-claim 常量通道；0 环/点 |
| R3 | 顶栏注入 `authority none 86（…不是 per-claim 差异）` + 第二个 `归档` | `归档 must appear exactly once, got 2` | chrome ≤90；`归档` 1 |
| R4 | 把首颗 placeholder 的 `strokeOpacity` 改成 1.0 | `placeholder must stay low-contrast (alpha .5, r<=2.8, visible)` | 62 颗 α .50 / r 2.6 / 0 标签 |
| R5 | 点壳 body 后手工插入 62 个 `.claim-row` | `shell body must not render a list, got 62 rows` | 0 行；1 枚筛选 chip |
| R6 | 把 cartouche 换成 `<table>` + `.swatch` | `cartouche must not be a table/swatch legend, got 2` | 0 table / 0 swatch |

## 4. 器械自检

- 浏览器 headless launch 成功；`file://` `goto` 成功；`readyState=complete`。
- 选择器命中：`[data-anchor]` = 86（唯一 86）；`[data-region-bucket]` = 3；`[data-key-label]` 1600/1280=8、1100=6、380=0；`[data-cartouche]`/`[data-verdict]`/`#srLive` 命中 >0。
- 观测动作确实发生：壳 body 点击后 chip 出现且 0 行；verdict 未闭合 → 8 行；开放壳标题 → 12 行；占位 → `data-total=62` 且 20 行；详情面板 h2 / seal / 3 组实测存在。
- 地图 / stage 尺寸：1600×980 时 map (0,45,1600,935)，stage 宽 1600；非零。
- 截图非空白：8 张 PNG 均 >22KB，默认/详情均含可见纸面、壳、标签、面板。
- 保护面：`public/` + `.anchors/` + `modules/*/AGENTS.md` 元数据 hash 前后一致（verify `91e3846dafd8`；redgreen `47c59a4dde70`）；本次只写 `samples/B1_v2/**` 与 `verify_b1_v2/**`。
- 未启动 dev / 核 / 桥；未弹可见窗；未写生产代码。

## 5. 截图索引

```
verify_b1_v2/shots/B1_v2-1600x980-default.png / -detail.png
verify_b1_v2/shots/B1_v2-1280x800-default.png / -detail.png
verify_b1_v2/shots/B1_v2-1100x760-default.png / -detail.png
verify_b1_v2/shots/B1_v2-380x720-default.png  / -detail.png
```

- `default` = 无选中、无筛选，cartouche 折叠。
- `detail` = 选中第一枚未闭合（380 为列表首行）后的卷宗态；1100 面板 292，其余 320；380 为全屏 sheet。

## 6. 已知不足与「当前不可判定」

1. **人类 5 秒三问未执行**：机器可判项不等于可读性/观感；5 名未参与设计者的签收仍待人类评审。
2. **D01 的 spec 内部矛盾**：`(fill≠none, gapArc, sealRing)` 三元组无法区分 62/12（两者都空心无弧）；实现与验证改用组合结构签名（半径/墨量/data-signature）。见 `samples/B1_v2/NOTES.md §3.3`。
3. **真实 200% 浏览器缩放未测**：仅用 800×490 等效视口验证列表模式；强制颜色、高对比、Firefox/Safari 未测 → 当前不可判定。
4. **剪贴板未做系统级校验**：`file://` 下 `navigator.clipboard` 可能被拒，已回退 `execCommand`；按钮文本「已复制」只验证 UI 反馈。
5. **cartouche 展开浮层**：1100 展开会覆盖 unbacked 壳局部；D09 的 0 交集按折叠默认态判定，展开态未宣称不遮挡。
6. **62 列表**为滚动追加（最多渲染到 62），非严格窗口化；只钉首屏 ≤20 与 `data-total=62`。
7. **档位之间**（1100–1279、899–1099）未逐像素穷举；本报告只对 spec 四档 + 200% 等效负责。
8. **字体实机差异**：标签换行按 canvas 实测字符宽度，但不同系统 mono 字体仍可能改变换行点；未做跨机器像素对比。
9. 未接真实核/桥，未验证 live 事件流；本样张是只读归档快照。

## 7. 与 spec 的实现差异（摘要）

- E04 full-bleed 优先于 §4.1 的 app padding；安全区用于地图内部。
- 同组提亮 opacity 用 160ms（120ms 仅作为 hover 进入延迟），以满足 G01 时长集合。
- cartouche 展开 1100 为浮层，默认折叠态参与 D09。
- 其余按 spec 执行；详见 `samples/B1_v2/NOTES.md §3`。
