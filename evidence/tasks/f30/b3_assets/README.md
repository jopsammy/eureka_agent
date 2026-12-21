# f30 · B3（D6）— Ember 图标族置换（cherry 落地批）

> **状态（2026-10-18）**：**置换已执行**——18 个目标文件已在 cherry 原位替换为 Ember 图标族（源 = `../b2_logo/final/`，含 Inter 转曲批）。
> **通道**：本批证据 = **通道 A（红先证 + 全量正向断言 + 静态核验）**；**通道 B（实机 dev 活测）归后续合并 dev 批**（波 2 观测项见 §四）。
> **纪律**：写面仅限 cherry 上列目标文件 + `test_reports/f30/**`；未触碰 `CodeToolsService` / `electron-builder.yml` / `src/main` 代码等。

---

## 一、置换执行（可复算）

```powershell
cd D:\eureka_agent\test_reports\f30\b3_assets
python run_b3.py             # ① 快照(仅首次) ② 生成 tray/文字标 ③ 置换 18 件 ④ hash_map
python verify_b3.py --mode red     # 反事实断言（期望报错）
python verify_b3.py --mode green   # 全量正向断言
python make_preview.py             # 人工复查图 evidence/tray_preview.png
```

- **快照（回退锚点）**：`pre_change/`（21 文件字节级副本：18 目标 + 3 未动基线）＋ `SNAPSHOT_MANIFEST.txt`（sha256）；置换前逐项核对现存尺寸（防目标漂移）。
- **生成件**：先落 `generated/`（证据源）再复制到 cherry——
  - `tray_icon{,_dark,_light}.png`：**PIL 直绘**（**选择理由**：与 final 生成链同源同几何参数、超采样 LANCZOS 锐利、零 Node/sharp 依赖；sharp 路径不需要）；几何自 `final/brand_assets/mark_16.svg` 派生（tight 小尺寸形态），颜色 = 彩色 / 黑 / 白；
  - `cherry-text-logo.svg`：自 Inter 转曲 lockup 派生（viewBox 收紧为 `32 30 421 80` = 内容 + 6px padding）。
- **证据**：`evidence/hash_map.json`（18 目标 old→new sha256 全变化）· `evidence/red_run.txt` · `evidence/green_run.txt` · `evidence/tray_preview.png`。

## 二、B3 资产图（落实表）

| cherry 目标 | ← 源 | 说明 |
|---|---|---|
| `build/icons/{16..1024}x{n}.png`（9 档） | `../b2_logo/final/icons/icon_{n}.png` | 16/24 = tight 变体渲染 |
| `build/icon.png` · `build/logo.png` | `final/icons/icon_1024.png` | 1024×1024 |
| `build/icon.ico` · `build/icon.icns` | `final/icon.ico` · `final/icon.icns` | 7 档 PNG 条目 / 11 条目 |
| `build/tray_icon.png` | `generated/tray_icon.png` | 66×66 **彩色**（win/linux 单图；理由：跨主题稳健 + 与旧版"彩色单图"同性质） |
| `build/tray_icon_dark.png` | `generated/tray_icon_dark.png` | 63×66 **黑**（`TrayService.ts:31` 浅色系统选用 → 深色内容） |
| `build/tray_icon_light.png` | `generated/tray_icon_light.png` | 63×66 **白**（深色系统选用 → 浅色内容） |
| `src/renderer/src/assets/images/logo.png` | `final/icons/icon_1024.png` | 渲染层 |

### cherry-text-logo 决策（记录理由）

**决策 = 保持原文件名替换内容**（最小改动）。理由：① import 在 `NpxSearch.tsx:3`（不在写面），改名须同步动该文件 = 越界；② 原用途 = npx 搜索空态插画（`<img width={120}>`），新内容 = Ember lockup 适配版（120px 宽下高约 23px），比例 421:80；③ 配色沿用 ember token（`#C2410C` / `#5C6472`）；**明暗适配**：深色主题下 mark 与 "Eureka" 醒目、"Agent" 灰为中等可见度（已知取舍，记录在案）。

## 三、通道 A 证据摘要（红绿两跑 + 静态核验）

- **RED（3/3 PASS）**：反事实断言全部按预期抛 `AssertionError`——① "置换后旧 hash 仍在"（期望报错，证明"已替换"为真）；② 错误 tray 尺寸期望；③ "基线文件已变化"（事实未动）。⇒ hash / 尺寸 / 未动三类判据均**有区分力（非恒真）**。
- **GREEN（ALL PASS）**：
  - 18 目标 `actual == new_sha256`（全变化，含 `icon.png`/`logo.png`/渲染层 logo 与 `1024x1024.png` 同源同 hash）；
  - 15 项尺寸断言（9 档 icons + icon.png + build/logo.png + 渲染层 logo + tray×3；全部重开解析为 RGBA）；
  - `icon.ico` 7 档容器解析 + 逐条目独立解码 OK；`icon.icns` 11 条目 + 逐条目解码 OK；
  - tray 色彩性质：color 含饱和暖色像素（ember）、dark 均亮度 0.0（纯黑）、light 均亮度 255.0（纯白）；
  - **残留检查**：`icons/1024` 竖轴采样 == `#C2410C`（ember 命中，非 cherry 色）；`cherry-text-logo.svg` well-formed + viewBox 正确 + 无 `<text>`/`font-family`/`Segoe`；
  - **静态核验**：`build/entitlements.mac.plist` / `build/nsis-installer.nsh` / 渲染层 `avatar.png` 与快照一致（未动）。

## 四、回退点与波 2 观测项

**回退点** = `pre_change/`——18 个目标的**置换前字节级副本** + `SNAPSHOT_MANIFEST.txt`（sha256）。还原方式：按 manifest 逐项复制回 cherry 原位（回退锚点 = cherry 原图标族，完整无损）。

**波 2 待观测项（合并 dev 批执行，本批不做）**：
1. **托盘图标实机截图**：新 mark 在 Windows 通知区域 / macOS 菜单栏（浅、深主题双检）的观感——含 tray_icon 彩色版在 Win 两种主题下的可见度；
2. **dev 加载路径复核**：`build/icon.png`（Linux 窗口图标分支 `WindowService.ts:15`）/ 渲染层 `logo.png`（启动画面 `index.html`）/ `cherry-text-logo.svg`（NpxSearch 空态）实机可见性；
3. （可选）打包后 ico/icns 观感抽查（Windows 资源管理器全档 / macOS Dock）。

## 五、未闭合项

| # | 项 | 说明 |
|---|---|---|
| 1 | 通道 B 未执行 | 实机 dev 活测归后续合并 dev 批（波 2 观测项 §四）——本批不启动 dev |
| 2 | 托盘 HiDPI @2x 源 | 现为单档 63×66/66×66（沿用现存口径）；若实机 HiDPI 观感偏糊，B4+ 可补 @2x 渲染 |
| 3 | 置换范围外零变动 | 已由静态核验断言（§三）；若后续批次触碰 build/** 其它文件，新批次需重新快照 |
