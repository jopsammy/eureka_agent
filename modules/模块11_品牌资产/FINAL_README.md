# f30 · B2（D4-r3）— logo 定稿件（Ember）与 B3 资产图

> **状态（2026-10-18）**：人类选定配色 **03 · Ember 暖橙**；本目录 = 定稿资产（**供 B3 置换直接使用**）；**本批未执行任何置换**——写入 cherry 属 B3（D6）批次。
> **基座**：造型 A · Sliced E（2026-10-18 选定，几何不变）；尺寸 / 边距 / 托盘明暗语义口径与 [`../derivation.md`](../derivation.md) 一致。
> **定稿裁决记录**由 L1 落 `V5_decision.md`——本目录不改动该文件。

---

## 一、定稿 token（Ember）

| 角色 | Hex | 备注 |
|---|---|---|
| primary 主墨 | `#C2410C` | E 字形、lockup "Eureka" |
| accent 点缀 | `#F5A623` | 句点（锚点） |
| wordmark_sub | `#5C6472` | lockup "Agent" |
| mono | `#000000` | currentColor 可覆写（白版 = 根 color 改 `#FFFFFF`） |

---

## 二、B3 资产图（每个文件 → 目标位）

### 2.1 `brand_assets/`（矢量源）

| 文件 | 说明 | B3 去向 |
|---|---|---|
| `logo-mark-ember.svg` | 定稿彩色主形态（96×96 viewBox，透明底，纯矢量） | 派生源——若不用本目录现成 PNG，则由此重派生 icons/logos 全部位图 |
| `logo-mono-ember.svg` | 定稿单色 / 模板形态（currentColor） | tray 派生源（见 §2.3） |
| `logo-lockup-ember-curves.svg` | 横排组合 · **转曲版**（无字体依赖、无外部引用） | 文档 / 关于页 / 欢迎页等人类向物料（**不进图标管线**） |
| `mark_16.svg` / `mark_24.svg` | 小尺寸 tight 变体（接缝加宽 / 圆点放大 / 边距收紧，见 §四） | icons 16/24 的矢量源（本目录 PNG 已按此渲染） |

### 2.2 `icons/` 与容器 → cherry 目标位

| 本目录文件 | 目标位 | 渲染变体 |
|---|---|---|
| `icons/icon_16.png` | `cherry-studio-v1.9/build/icons/16x16.png` | **tight16 变体** |
| `icons/icon_24.png` | `cherry-studio-v1.9/build/icons/24x24.png` | **tight24 变体** |
| `icons/icon_32.png` | `cherry-studio-v1.9/build/icons/32x32.png` | 标准 |
| `icons/icon_48.png` | `cherry-studio-v1.9/build/icons/48x48.png` | 标准 |
| `icons/icon_64.png` | `cherry-studio-v1.9/build/icons/64x64.png` | 标准 |
| `icons/icon_128.png` | `cherry-studio-v1.9/build/icons/128x128.png` | 标准 |
| `icons/icon_256.png` | `cherry-studio-v1.9/build/icons/256x256.png` | 标准 |
| `icons/icon_512.png` | `cherry-studio-v1.9/build/icons/512x512.png` | 标准 |
| `icons/icon_1024.png` | **一处源 → 四处目标**：`build/icons/1024x1024.png` ＋ `build/icon.png`（electron-builder 主图）＋ `build/logo.png` ＋ `src/renderer/src/assets/images/logo.png`（渲染层） | 标准 |
| `icon.ico` | `cherry-studio-v1.9/build/icon.ico` | 7 档 PNG 条目：16/24/32/48/64/128/256（16/24 = tight 变体） |
| `icon.icns` | `cherry-studio-v1.9/build/icon.icns` | 11 条目：icp4/ic11/icp5/ic12/icp6/ic07/ic13/ic08/ic14/ic09/ic10（16 = tight16，其余标准） |

### 2.3 tray 派生建议（B3 执行）

- **源形态**：tray 是 16/24px 环境 → 用 **tight 小尺寸几何**（`mark_16.svg` / `mark_24.svg` 的坐标），以**单色渲染**（fill 全黑 / 全白）——即"从 mark_16/24 派生 mono"。
- `tray_icon_dark.png`（mac 浅色系统使用 → 深色内容）= tight 几何黑版
- `tray_icon_light.png`（mac 深色系统使用 → 浅色内容）= tight 几何白版
- `tray_icon.png`（Win/Linux 单图）= 彩色（`logo-mark-ember`）或 mono——**B3 按实机托盘观感择一**（口径见 `../derivation.md` §一）
- 画布尺寸：按现存文件约定（`tray_icon.png` 66×66 / `tray_icon_dark|light` 63×66）或规范化 16/32 双档——**B3 实测后定**。

---

## 三、生成命令（可复算）

```powershell
cd D:\eureka_agent\test_reports\f30\b2_logo\final
python gen_final_assets.py     # 重新生成 mark/mono/tight/png/ico/icns（幂等；不含 lockup）
python gen_wordmark_inter.py   # lockup 重转曲（Inter OFL-1.1；旧版留痕仅首次）
python selfcheck_final.py      # 全量校验 → evidence/selfcheck_final.txt
```

## 四、小尺寸变体设计（16/24 专用，构造口径）

| 参数（96-unit） | 标准 | tight16 | tight24 | 目标 |
|---|---|---|---|---|
| 内容边距 | 14 | 8 | 10 | 小尺寸图形显大 |
| 竖轴宽 | 16 | 18 | 17 | 16px 下笔画 ≥2.7px |
| 接缝（轴-杠） | 8 | 10 | 9 | 16px 下 ≥1.5px（可见） |
| 杠高 | 16 | 18 | 17 | 加粗 |
| 垂直间隙 | 10 | 13 | 12.5 | 16px 下 ≥2px |
| 圆点直径 | 13 (r6.5) | 16 (r8) | 15 (r7.5) | 16px 下 ≥2.5px |
| 点-中杠缝 | 5 | 9 | 9 | 16px 下 ≥1.5px（不糊） |

16px 实测渲染：笔画 3.0px / 接缝 1.67px / 点 2.67px / 点缝 1.5px——全部特征存活。

## 五、工具链记录

| 组件 | 版本 / 来源 | 用途 |
|---|---|---|
| PIL (Pillow) | **12.3.0** | PNG 直绘：按 96-unit 几何在 4×~16× 超采样画布绘制后 LANCZOS 降采样（锐利、尺寸精确；**无子进程 spawn**） |
| fontTools | **4.58.4** | lockup 转曲：Segoe UI Bold / Light → SVG path（y 轴翻转 + advance 排版） |
| 字体文件 | `fonts/Inter-Bold.ttf` / `Inter-Light.ttf`（**Inter 4.001**，OFL-1.1；详见 §5.1） | 转曲源（2026-10-18 换源批：Segoe UI → Inter） |
| 容器构造 | 自写（见 `gen_final_assets.py` 内 `build_ico` / `build_icns`） | `.ico`（PNG 条目，Vista+）/ `.icns`（PNG-based 容器）——**不依赖 PIL 写 icns** |
| 校验 | PIL 重开 + 自写容器解析器（`selfcheck_final.py`） | 见 §六 |

> 未采用 sharp / Node 路径：PIL 直绘与 SVG 使用**同一套几何参数**（同源），已达"几何不糊、尺寸精确"——校验证实 bbox 偏差 ≤1px、色值采样命中（§六）。

### 5.1 字体与许可记录（wordmark 转曲源，2026-10-18 换源批）

| 项目 | 值 |
|---|---|
| 字体名 / 版本 | **Inter**，`Version 4.001;git-9221beed3`（静态字重，UPM 2048） |
| 使用文件 | `fonts/Inter-Bold.ttf`（700 → "Eureka"）· `fonts/Inter-Light.ttf`（300 → "Agent"） |
| 来源（真实下载 URL） | `https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip`（release **v4.1**，published 2024-11-16；经 GitHub API 查询后下载） |
| sha256 | Bold `288316099B1E0A47A4716D159098005EEF7C0066921F34E3200393DBDB01947F` · Light `164414F0AACBE98A7E64ADDC43F7B3BFD2E32F7B90E101FEEAB227F14C371BDA` · LICENSE `262481E844521B326F5ECD053E59B98C8B2DA78C8EE1BDBB6E8174305E54935A` |
| 许可 | **SIL OFL-1.1**（`Copyright (c) 2016 The Inter Project Authors`）——官方许可全文存档 `fonts/LICENSE.txt`；字形转曲/嵌入允许，字体本体不随产品分发 |
| 记录全文 | `fonts/FONT_INFO.md` |

### 5.2 换源变更注（Segoe UI v5.71 → Inter 4.001，2026-10-18）

- **背景**：人类批复「**现在换开源字体**」→ 消除系统字体（Segoe UI）授权不确定性；Inter 为 OFL-1.1 且与 Segoe 观感相称（选型理由见 `fonts/FONT_INFO.md` §四）。
- **旧版留痕**：Segoe 版 lockup = `evidence/pre_brand_assets/logo-lockup-ember-curves.SegoeUI.svg`（sha256 `D4994319AD890EB7DC3244E97C9347643AED511AC0B716A0CA7AF7F944CDC3AE`；随附 `SegoeUI_snapshot_info.txt`）。
- **比对方法（观感对齐口径）**：同布局参数（字号 46px / 起点 x=152 / 基线 y=86 / 字重 Bold↔700、Light↔300 / advance-only 排布、未应用 GPOS kerning——与旧版口径一致）＋ 转曲后解析墨迹 bbox 数值对比：

| 指标 | Segoe UI（旧） | Inter（新） |
|---|---|---|
| Eureka advance | 146.0px | 156.1px |
| " Agent" advance | 128.8px | 139.1px |
| text_end（含起点 x） | 426.8px | 447.2px |
| Eureka 墨迹 y 范围（cap 段） | 51.9–86.6（高 34.6） | 52.5–86.5（高 34.0） |
| Agent 墨迹 y 范围（含 g 降部） | 53.8–96.8 | 52.5–95.9 |

→ **cap 高度差 ≤0.7px（体量感一致）**；总宽多 ~20px，右 margin 72.8px（≥16 保底满足）——viewBox / 布局 / token 全部不变，满足"同布局、观感相称"要求。

## 六、校验结果（`evidence/selfcheck_final.txt` 摘要）

- **RED 先证 8/8**：坏 XML 必抛 ParseError；坏 ICO magic 必拦；坏 ICNS magic 必拦；全透明图必被 bbox 检查拦；伪转曲 `<text>` 必被转曲检查拦；单档 ICO 必被"尺寸集合断言"拦；**含 "Segoe" 字样必被字体自由检查拦**；**越界 bbox 必被量级检查拦**。
- **SVG 5/5**：well-formed + viewBox（96×96 / 520×140）+ 颜色 ⊆ Ember token + 非 lockup 无隐式文字 + lockup 转曲断言（无 text / 无 font-family / **无 Segoe 残留**）+ lockup 墨迹 bbox 量级（≥2 条路径；x[155.0,446.3] ⊂ [140,490]、y[52.5,95.9] ⊂ [35,110]）。
- **PNG 9/9**：重开解析、尺寸精确、RGBA 透明底、内容 bbox 与理论值偏差 ≤1px（如 1024 档 bbox 726 ≈ 理论 725.3）、主墨/点缀色采样命中（64px+ 容差 ≤20/通道）。
- **icon.ico**：容器解析 7 档 ✓ ＋ **逐条目独立解码 7/7 @声明尺寸** ✓ ＋ PIL 重开 `info.sizes` 集合吻合 ✓。
- **icon.icns**：容器解析 11 条目 ✓ ＋ **逐条目独立解码 11/11 @声明尺寸** ✓ ＋ PIL 重开 `(1024,1024)` ✓。

## 七、未闭合项

| # | 项 | 说明 / 去向 |
|---|---|---|
| 1 | ~~置换未执行~~ → **已执行（2026-10-18 B3/D6 批）** | 全部 §2 映射已落地 cherry（18 目标；tray 三件按 §2.3 从 mark_16 几何派生渲染、win/linux 单图取彩色版）；执行与通道 A 证据 → `../b3_assets/README.md` + `../b3_assets/evidence/` |
| 2 | ~~字体授权提示~~ → **已解决（2026-10-18 换源批）** | 人类批复「现在换开源字体」→ lockup 已重转曲为 **Inter（OFL-1.1）**（§五-1 / §五-2）；许可全文与 sha256 存档 `fonts/`；Segoe 版仅存证据留痕。**无遗留授权项** |
| 3 | tray 从 tight 几何的 mono 派生 | 建议与机制已备（§2.3）；实际派生与两主题实机观感验收 = B3 活测项 |
| 4 | ico/icns 实机观感抽查 | Windows 资源管理器全档 / macOS Dock 建议 B3 置换后就地抽查 |
| 5 | lockup 栅格化物料 | 如关于页需要位图，本转曲 SVG 可直接栅格化（无转曲前置条件——已解除） |
