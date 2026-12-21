# B1 Celestial Atlas v2 · 实现说明

> 文件：`test_reports/f37/hsg/ui-redesign/samples/B1_v2/index.html`（单文件，内联 CSS/JS）
> 数据：只加载 `../../data/archive86.js`（真实 86 条）；`file://` 直开；无 CDN / 外链字体 / 图片 / 网络请求。
> 依据：`deepdive/B1_V2_SPEC.md`（逐节实现）与 `SPEC_SUMMARY.md`；旧 `samples/B_variants/atlas/index.html` 仅作底座参考。
> 性质：设计样张，不是生产实现；不宣称 W6/F37 闭合。

## 1. 一句话结构

三壳（开放 12 / 占位 62 / 无背书 12）+ 两个真实 per-claim 通道（bucket 壳位/线型/墨量、status 空心/断口/封环）+ 三个全局图形（cartouche 断框、证据细环、图心空心核）。默认只有 8 个未闭合名字；点击开 320px（1100 292）三段卷宗。左栏、三问条、底栏、focusbar、默认右栏、网格、86 射线、12 个标签框全部删除。

## 2. 实际文本预算（1600×980 实测）

| 项 | 实测 | 上限 |
|---|---|---|
| chrome（含品牌/ chip / verdict / 3 壳标题 / 先看 / 适配 / ? / reload 图标） | 69 | 90 |
| trust cartouche 默认 | 33 | 40 |
| 常驻非标签 | 102 | 130 |
| 8 枚未闭合标签（完整 anchor_id） | 206 | 220 |
| 默认总计 | 308 | 350 |
| cartouche 展开 | 120 | 120 |

默认无 `。`；最长非标签串 ≤21；8 标签单枚最长 40 字（2 行、无省略、mono 12）。

## 3. 取舍与 spec 差异（逐条）

1. **full-bleed 优先**：spec §4.1 的 `.app padding:12/16/10` 与 §9.1 E04（`#map` top=44、width≥innerWidth−2、height=innerHeight−44）冲突。实现按 E04（可机判项）优先：topbar 44px，stage/map 铺满视口；§4.2 的 32/24/24/24 等安全区改由地图内部几何使用。
2. **同组提亮 160ms**：§7 表写 120ms，但 G01 只允许 {0,160,240,320}ms。hover 进入延迟仍为 120ms（JS timer），opacity 过渡用 160ms；避免 120ms 过渡导致 G01 失败。
3. **D01 三元组不足**：`(fill≠none, gapArc, sealRing)` 对 62 placeholder 与 12 unbacked 都是 `(false,false,false)`，无法两两不同。实现额外用 `data-signature`（empty-small / empty-mid / amber-gap / ink-seal）+ 半径/描边墨量区分；verify 用组合结构签名判 D01/D03。这是 spec 的内部矛盾，按“结构可区分”的意图实现。
4. **cartouche 展开是浮层**：1100 下默认 160×60 @ 右下（bottom 46，避开 unbacked 壳与浮动控件）；展开 176×178 会覆盖地图局部（浮层语义）。D09 的“0 交集”按 **collapsed 默认态**机判；展开态不宣称不遮挡。
5. **h2 1 行**：320/292 面板下 40 字 anchor 需 1 行不省略；用 mono 13px + `letter-spacing:-.4px`（1100 的 292px 面板用 12px + `letter-spacing:-.5px`），实测 1600/1280 为 299/299、1100 为 271/271。
6. **camera**：选中 1.12×、320ms，作用于 SVG + 壳标题层（cartouche / crumb / 浮动控件不缩放）。1100 选中态壳标题仍可见；不改变面板宽度。
7. **380 列表模式**：`.stage` 用 `display:contents`（否则 fixed 面板被父级 `display:none` 裁掉），mapwrap 隐藏，保留 120px 三椭圆指纹 + 44px 行高列表；`?` 打开帮助浮层。
8. **reload**：按钮 title/aria-label 为「重新读取本地快照；不连接核/网络」；点击先播报「已重新读取本地快照」，再 `location.reload()` 重读本地文件。年龄在加载时算一次，静态不跳。
9. **无绿色**：已闭合用 ink 实心 + 完整封环；`#6F7B62` 未使用。
10. **术语**：默认不出现「空 / 缺失 / 无数据 / 无证据」；统一「无背书」；证据文件存在写「证据 86/86」，支撑写「支撑 0」。

## 4. 交互实现要点

- 标签只标 open×未闭合（8）；1100 取最短 6 枚（丢 40/30 字两枚，amber 星仍在）；<900 为 0。
- 壳 body 点击 = 隔离 + 1 枚筛选 chip，不出列表；壳标题 = 隔离 + 清单；占位壳标题先出 0 行摘要，再「逐条查看 62 条」→ `data-total=62`，首屏渲染 20 行、滚动追加。
- 卷宗：3 组（判断/归属/证据）+ 2 折叠 + 3 enabled 动作 + 2 `aria-disabled` 文本行（折叠内）；首屏约 10 行 / 79 汉字；0 `dt` / 0 `—` / 0 可见 `sha256`。
- Esc 四级：折叠 → 卷宗（保筛选回清单）→ 清筛选 → 无操作；焦点归还触发元素（实测 Esc3 回 verdict 按钮）。
- 86 星只有 1 个 roving tab stop，属于 12 关键 claim；方向键 / Home / End / Enter/Space；Tab 一次离开星图。
- `#srLive` 唯一 polite；hover 不播报；选中 / 筛选 / 重读播报。
- 动效：首屏 320ms + `(i%12)*12ms` 错峰（≤132ms）仅首次 build；idle 0 循环 / 0 rAF / 0 粒子；reduced-motion 全 0。

## 5. 已知不足 / 未覆盖

1. **人类 5 秒三问未执行**；本样张的观感、体感、价值裁决仍需人类评审，机器断言不替代。
2. **200% 只做了等效 800×490 视口**，没有做真实浏览器 200% 缩放；强制颜色 / 高对比模式 / Firefox / Safari 未测。
3. **剪贴板**：`file://` 下 `navigator.clipboard` 可能被拒，已回退 `execCommand('copy')`；未做真实系统剪贴板校验。
4. **62 虚拟列表**是滚动追加（最多渲染到 62），不是严格窗口化；F08 只钉首屏 ≤20 与 `data-total=62`。
5. **标签安全区**只在 1600/1280/1100 三档与 380 列表模式实测；1100–1279 之间、899–1099 之间未做逐像素穷举。
6. 1100 的 cartouche 展开态会覆盖 unbacked 壳局部（浮层）；默认折叠态无交集。
7. 相机 wheel/drag 为轻量实现，没有惯性；未做触屏手势专项测试。
8. 系统字体栈无外链字体；不同机器的 mono/serif 实机会有字宽差异（标签换行按 canvas 实测，不按硬编码字符数）。
9. 四档截图 DPR=1；未做高 DPI 像素级对比。
10. 本样张未接核/桥，未验证真实 live 行为；数据是归档快照。

## 6. 打开与验证

```powershell
# 打开
start "" "D:\eureka_agent\test_reports\f37\hsg\ui-redesign\samples\B1_v2\index.html"
# 机器验收 + 红先证
$env:PYTHONIOENCODING='utf-8'
python D:\eureka_agent\test_reports\f37\hsg\ui-redesign\verify_b1_v2\verify.py
python D:\eureka_agent\test_reports\f37\hsg\ui-redesign\verify_b1_v2\redgreen.py
```
