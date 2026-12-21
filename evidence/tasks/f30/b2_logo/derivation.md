# 派生规范 — 从矢量源到全套消费资产（f30 · B2）

> **性质**：本文件是 **B2 交付物的组成部分**（f30 D4 产出），规定被选候选的矢量源如何派生到全套图标 / 托盘 / 应用资产。
> **边界**：本批 **不做任何置换**（置换 = B3 批次）。所有目标路径均为「B3 落地时的写入位置」，本文件只给方案、步骤、风险，不执行写入。
> **事实基线（2026-10-17 实测）**：目标目录 = `cherry-studio-v1.9/build/`（下称 `build/`）+ 渲染层 `src/renderer/src/assets/images/`；工具链实测 = `sharp@0.34.5`、`electron-builder@26.8.1` 已在 cherry 依赖中。

---

## 一、目标资产清单（实测现状）

| 资产 | 路径 | 实测尺寸 | 消费点（实测引用） |
|---|---|---|---|
| 应用主图 | `build/icon.png` | 1024×1024 | electron-builder 打包主图；Linux 窗口图标（`WindowService.ts:15`） |
| Windows 图标 | `build/icon.ico` | （多尺寸内嵌） | electron-builder（win 打包） |
| macOS 图标 | `build/icon.icns` | （多尺寸内嵌） | electron-builder（mac 打包） |
| Linux 图标组 | `build/icons/{16,24,32,48,64,128,256,512,1024}x{n}.png` | 16…1024 方形 | 打包脚本 / 文档 |
| 关于页 / 安装器 logo | `build/logo.png` | 1024×1024 | 安装器（NSIS 等） |
| 托盘（Win/Linux） | `build/tray_icon.png` | 66×66 | `TrayService.ts:6`（非 mac 唯一托盘图） |
| 托盘（mac 浅色系统） | `build/tray_icon_dark.png` | 63×66 | `TrayService.ts:31`（`shouldUseDarkColors=false` 时选用） |
| 托盘（mac 深色系统） | `build/tray_icon_light.png` | 63×66 | `TrayService.ts:31`（`shouldUseDarkColors=true` 时选用） |
| 渲染层 logo | `src/renderer/src/assets/images/logo.png` | 1024×1024 | `env.ts AppLogo`、`WelcomePage.tsx`、`index.html` 启动画面 |

> **托盘明暗语义（实测口径）**：`TrayService.ts:31` = `isMac ? (shouldUseDarkColors ? iconLight : iconDark) : icon`。即 mac **深色系统 → `tray_icon_light`**（图标内容应为**浅色**）、**浅色系统 → `tray_icon_dark`**（图标内容应为**深色**）；命名按"为哪种系统准备"而非"图标自身颜色"，**勿按直觉互换**。Win/Linux 只用 `tray_icon.png` 单图（现状为彩色版，66×66）。
> **非方形托盘尺寸注意**：现存 tray 图为 66×66（含 padding 的近似方形）。派生时**保持与现存文件同画布约定**（内容像素尺度对齐），避免托盘在不同 DPI 下观感跳变；如需规范化（16/32 双档），须按 B3 的实测托盘观感为准另行裁决。

---

## 二、源 → 目标映射矩阵

| 源文件（被选候选目录） | 派生产物 |
|---|---|
| `logo-mark.svg`（彩色主形态） | `icons/*.png`（16→1024 全档）、`icon.png`（1024）、`logo.png`（1024）、渲染层 `logo.png`（1024）、`tray_icon.png`（彩色托盘，66×66 或规范化档，B3 定） |
| `logo-mono.svg`（单色 / 模板） | `tray_icon_dark.png`（黑版）、`tray_icon_light.png`（白版）——两版 = 同一文件改根 `color` 后分别栅格化 |
| `logo-mark.svg` → 多尺寸集 | `icon.ico`（内嵌 16/24/32/48/64/128/256）、`icon.icns`（16→1024 iconset） |
| `lockup.svg` | **不进图标管线**（含文字，栅格化前须转曲）；仅用于文档 / 关于页等人类向物料 |

---

## 三、工具链方案（按优先级）

### 方案 S1 — sharp 脚本（推荐主链；依赖已在）

`sharp` 可直接输入 SVG（libvips 内置 SVG 加载）。建议**两步缩放**：先以高密度栅格化（或直接 1024 中间件），再用 `resize` 下降到各档，避免小尺寸直栅格导致细节丢失。

```js
// 伪代码（B3 落地时落为 node 脚本；执行环境 = cherry 仓库）
const sharp = require('sharp');
const SIZES = [16, 24, 32, 48, 64, 128, 256, 512, 1024];
const src = 'test_reports/f30/b2_logo/candidates/<被选候选>/logo-mark.svg';

// 1) 全档 PNG（icons/）——先产 1024 中间件再降采样
const master = await sharp(src, { density: 600 }).resize(1024, 1024).png().toBuffer();
for (const n of SIZES) {
  await sharp(master).resize(n, n).png().toFile(`cherry-studio-v1.9/build/icons/${n}x${n}.png`);
}
// 2) 单图（icon.png / logo.png / 渲染层 logo.png）= 1024 或 512
await sharp(master).toFile('cherry-studio-v1.9/build/icon.png');
await sharp(master).toFile('cherry-studio-v1.9/build/logo.png');
await sharp(master).toFile('cherry-studio-v1.9/src/renderer/src/assets/images/logo.png');
// 3) 托盘：彩色（Win/Linux）+ mono 黑（dark）/ mono 白（light）
//    mono 白版 = 将 SVG 根 color="#000000" 替换为 "#FFFFFF" 后同法栅格化
//    画布尺寸按现状（66×66）或 B3 决议档位
```

- `density` 只影响 SVG 的初始栅格化分辨率；**必须 ≥ 600**（16px 档的字重差在低密度下会糊）。
- 输出均为 sRGB + alpha，方形画布，**不要在导出时裁切透明边距**（见 §五）。
- `icon.ico`：sharp **不能**直接产 ico → 用 `png-to-ico`（临时依赖）汇总 `icons/16…256` 七档，或走方案 S2。
- `icon.icns`：同理 → 用 `png2icons`（临时依赖）或走方案 S2（mac 侧 iconset 可由 icons/ 重组）。

### 方案 S2 — electron-builder 主图管线（零新依赖）

electron-builder 26 可由 `build/icon.png`（1024）**自动生成** `icon.ico`（win）与 `icon.icns`（mac），打包时使用；`build/icons/` 与托盘仍需 S1 派生。**优点**：不新增依赖、ico/icns 由官方管线保证格式正确；**注意**：生成发生在打包期，若需要仓库内落盘 `icon.ico/icon.icns` 实体（现状为实体文件），还须用 `electron-builder install-app-deps` 之外的离线方式核对，或直接采用 S1 的可选依赖产出实体后由打包复用。

### 方案 S3 — 应急工具（不推荐主用）

ImageMagick（`magick convert -background none -resize n`）/ Inkscape CLI（`--export-type=png`）。仅在 S1/S2 不可用时使用；**导出后必须逐档核对 alpha 与描边**（两工具对 `stroke-linecap` 与圆角 rect 的渲染口径存在差异史）。

---

## 四、处理细节

1. **SVG 文字**：lockup 的 wordmark 依赖标准字体栈——**任何进入栅格化的文件不得含 `<text>`**（图标管线只用 mark / mono，无文字）。若未来需要含文字的位图，先转曲再入管线。
2. **mono 双色版生成**：`tray_icon_dark`（深色内容）与 `tray_icon_light`（浅色内容）由 mono 源以根属性替换生成：
   - `sed 's/color="#000000"/color="#FFFFFF"/'`（或脚本字符串替换）→ 白版；
   - 黑版直接用原文件。
3. **应用名与图标的关系**：图标不含文字，**任何语言 / 尺度下不需改名**；应用名落地见 B1（D3），两者解耦。
4. **渲染层 logo.png**：启动画面（`index.html`）与 WelcomePage 共用同一文件——较大画布（1024 或 512）皆可；保持 1024 与现状同规格最稳。

---

## 五、命名 / 尺寸 / 透明边距规范

| 项 | 规范 |
|---|---|
| 命名 | **不得改动现文件名与目录名**（`icon.png` / `icon.ico` / `icon.icns` / `logo.png` / `tray_icon{,_dark,_light}.png` / `icons/{n}x{n}.png`）；置换 = 原位覆盖内容 |
| 画布 | 全部 PNG = 方形、透明底、sRGB、alpha 保留 |
| 内容占比 | 候选 mark 的 viewBox 为 96×96、图形占 68×68（四边留 14 ≈ 14.6%）——**导出时不得再裁透明边距**；该留白已按"macOS squircle 安全区 + 托盘呼吸感"校核（内容 ~70.8% 落于安全区 80% 内） |
| 托盘档 | Win/Linux `tray_icon.png`：按现状 66×66 约定（或 B3 决议的 16/32 规范化档）；mac 两版同画布约定 |
| ICO 组成 | 16/24/32/48/64/128/256 七档（现状文件为多尺寸内嵌，B3 以 `identify` / PIL 复核内嵌档位） |
| ICNS 组成 | 16/32/…/1024 全档 iconset（electron-builder 或 png2icons 产出后复核 `iconutil -l` 等价信息） |
| 16/24px 变体 | 候选设计说明中标注的可选 tight / solid 变体**未在 B2 交付**；B3 落地时若 16px 实测偏弱，**先按原矢量直出**再决定是否需要变体（避免预优化） |

---

## 六、风险与规避

| # | 风险 | 规避 |
|---|---|---|
| 1 | 小尺寸渲染糊（16/24 档） | S1 两步缩放（1024 中间件 → resize 下降）；禁止 SVG → 16px 直栅格 |
| 2 | ico 内嵌档位缺失 | 产出后用 PIL `Image.open('icon.ico').info['sizes']` 复核；缺档重产 |
| 3 | icns 在 Windows 机器上的生成 | 优先 electron-builder（自带跨平台 app-builder）；备选 png2icons；最后手段 = mac 侧生成 |
| 4 | mono 替换漏改（黑版误当白版） | 黑/白两版分别留存中间 SVG（如 `build-tmp/tray_dark_src.svg`）可复算；替换后目检 + 像素采样断言（暗底像素 = 255） |
| 5 | 托盘明暗语义写反 | 严格按 §一 实测口径：mac 深色系统→light 文件、浅色系统→dark 文件；**以 `TrayService.ts:31` 现逻辑为唯一口径**，置换后活测托盘两主题（B3 验收项） |
| 6 | 描边 / 圆角细节在非 sharp 工具下走样 | 只用 S1/S2；S3 产物必须与 S1 产物像素级比对（允许 ≤2% 差异） |
| 7 | SVG 被意外引入外链 / 位图 | 候选源已由 `selfcheck.py` 断言（无 `<image>`、无 `data:`、无外部 `href`），B3 覆盖前重跑该断言 |
| 8 | 覆盖面遗漏（某个消费面漏换） | B3 按 §一 清单逐项核对"文件 mtime + 内容哈希变化"；渲染层与托盘为历史易漏点，**列为必查项** |

---

## 七、B3 前置检查清单（落地前逐项过）

- [ ] 被选候选的 mark / mono / lockup 三件套已由人类裁决锁定（二次 V5 记录）
- [ ] lockup 若用于任何栅格化物料：文字已转曲
- [ ] `sharp` 两步缩放脚本就绪；`density ≥ 600`
- [ ] 黑白 mono 替换脚本（含目检与像素断言）
- [ ] ico/icns 生成路径选定（S1 依赖 或 S2 builder）
- [ ] 托盘两主题在真实 mac 逻辑分支下的命名复核（§一 口径）
- [ ] `selfcheck.py` 对候选源重跑全绿（若无文件变更可跳过，有变更必须重跑）

---

## 八、r2 配色 token 附录（2026-10-18 追加；**不修改 §一~§七 的 r1 结论**）

> **状态**：造型 A（Sliced E）已由人类选定（2026-10-18）；配色重选中 → 六套候选 token 登记于下。
> **机读唯一源**：`color_schemes/<编号>/tokens.json`（本表为人类可读镜像；两者由 `selfcheck.py` 交叉断言锁定一致）。

### 8.1 token 汇总表

| 编号 | 方案 | primary 主墨 | accent 点缀 | wordmark_sub | mono_default |
|---|---|---|---|---|---|
| 01 | Blueprint · 工程蓝 | `#1E4FA3` | `#FF8A3D` | `#5C6472` | `#000000` |
| 02 | Graphite · 石墨黑 | `#22262C` | `#6E7681` | `#5C6472` | `#000000` |
| 03 | Ember · 暖橙 | `#C2410C` | `#F5A623` | `#5C6472` | `#000000` |
| 04 | Paper · 墨纸 | `#2E2C28` | `#B85C38` | `#5C6472` | `#000000` |
| 05 | Teal · 深青 | `#0F766E` | `#3DDBC8` | `#5C6472` | `#000000` |
| 06 | Violet · 紫罗兰 | `#5B45D6` | `#B9A5FF` | `#5C6472` | `#000000` |

（wordmark_main ≡ primary，未单列。）

### 8.2 与 r1 派生规范的关系（落地口径）

- **几何**：r2 全部 SVG 由 `make_color_schemes.py` 从 r1 A 基座**仅替换色值**生成（脚本内置"无残留基座色值"断言）——几何逐 path 与 r1 A 一致，§一~§七 的一切尺寸 / 边距 / 托盘口径**原样适用**，无需修订。
- **落地机制（B3）**：裁决选定某套后，以该套 `mark.svg` / `mono.svg` 按 §三 S1 管线派生全部消费资产；tray 明暗语义仍按 §一 实测口径（mac 深色系统 → `tray_icon_light` 文件…）。
- **色值纪律**：B3 产出的任何栅格化源必须使全部色值 ⊆ 选定套的 token 集合；该断言可复用 `selfcheck.py` r2 检查（`evidence/selfcheck_r2.txt` 同款口径）。
- **lockup**：r2 lockup 的 "Eureka" 使用该套 primary、"Agent" 用 `#5C6472`；栅格化前转曲要求不变（§四-1）。

### 8.3 转曲字体口径更新（2026-10-18 追加 · 换源批）

- **背景**：人类批复「现在换开源字体」——原 Segoe UI 转曲（D4-r3 初版）存在系统字体授权不确定性。
- **现行口径**：**凡文字件转曲，一律使用 OFL 类开源字体**；当前 lockup 转曲源 = **Inter 4.001（OFL-1.1）**，字体与许可存档 `final/fonts/`（sha256 / 来源 URL / LICENSE.txt 全文见 `final/fonts/FONT_INFO.md`）；旧 Segoe 版仅存留痕（`final/evidence/pre_brand_assets/`）。
- **生成链**：lockup 由 `final/gen_wordmark_inter.py` 负责（`final/gen_final_assets.py` 已移除 Segoe 转曲段，重跑不会回退）；比对口径与新旧数值见 `final/FINAL_README.md` §5.2。
- **本更新不修改 §一~§七 其余任何结论**（对象清单 / 尺寸 / 边距 / 托盘语义均不变）。
