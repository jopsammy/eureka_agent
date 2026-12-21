# f48 · A2 托盘图标品牌化 — 证据与笔记（`test_reports/gui-tray-lifecycle/fc1/brand_tray/`）

> 叶任务：把 W2 临时纯色块托盘图标，替换为**品牌 Sliced-E mark（mark_16）**的橙/灰两态渲染（32×32 透明 PNG）。
> 只承接 A2 的图标资产（N7/N8）；**不**承接 FC1/FC2 端到端 MDLT，**不**越级宣称 f48 闭合。

## 〇、锚点读取

- 四锚已读: `spec.md` / `topology.md` / `tasks.md` / `checklist.md`（`.eureka/.anchors/specs/f48-gui-tray-lifecycle/`，2026-12-04）+ `note.md` + `FIXED.json`。
- 相关不变量：J6（人类感知与后台一致：橙=后端在跑 / 灰=仅壳）、V3（图标资产 N7/N8 属写面附录 A.1）；本轮只读消费品牌模块（模块11 AGENTS：只读、变更须人类授权）。

## 一、结论

| 项 | 结果 |
|---|---|
| 资产级通道 A（尺寸/alpha/非纯色/橙灰区分/同形） | **PASS**（`green.status=PASS`，全部 check ok） |
| TrayService 图标选择映射 | **PASS**（静态断言；源码**未改动**，既有 `selectEurekaTrayIcon` 已正确） |
| 红先证（纯色块当品牌图标必须失败 / 灰态判橙必须失败） | **RED_CONFIRMED ×3** |
| 部署一致性（evidence ↔ build 字节一致） | **一致**（SHA256 相同） |
| §4.13 适配器正式 GREEN | **PASS**（`case_status=PASS`, exit 0） |

产品级收口口径：**仅 A2 图标资产级**。FC1/FC2 为 live 图标的端到端行为，属 W2 其它节点的 MDLT，不在本叶范围。

## 二、品牌源与渲染

- 品牌源（只读）：`modules/模块11_品牌资产/brand_assets/mark_16.svg`（viewBox 0 0 96 96；ink `#C2410C`、dot `#F5A623`、透明背景）。
- 橙态：保留品牌原色；灰态：同形替换 ink→`#6B7280`、dot→`#9CA3AF`（**不是**纯色块）。
- 渲染：`sharp`（来自 `cherry-studio-v1.9/node_modules`，自带 librsvg/cairo），`resize(32,32,{fit:contain,background:透明})` → PNG。
- 渲染命令（node 经 Python subprocess 调用，规避本机 node.exe 直调拦截）：

```
node render_tray.mjs <evidence_dir>
# orange.png 32x32 channels=4 hasAlpha=true bytes=381
# gray.png   32x32 channels=4 hasAlpha=true bytes=376
```

## 三、像素校验（GREEN 关键指标）

| 指标 | 橙态 `orange.png` | 灰态 `gray.png` | 判据 |
|---|---|---|---|
| 尺寸 | 32×32 | 32×32 | =32×32 |
| alpha | 透明 490 / 不透明 432 | 同 | 有透明背景 + 前景 |
| 不透明覆盖 | 0.4219 | 0.4219 | 0.12–0.9 |
| 不透明 distinct RGB | 11 | 9 | ≥5（非纯色块） |
| 饱和度 mean / max | 0.9345 / 0.9433 | 0.1616 / 0.1719 | 橙高饱和；灰 max≤0.22 |
| ember ink 像素 | 824（含 hue 6–22° 高饱和） | — | ≥30 |
| amber dot 像素 | 40（hue 30–45°） | — | ≥8 |
| 灰双阶 | — | ink 412 / dot 20 | 均存在 |
| 灰含 ember 色相 | — | `ember_like_px=0` | =0 |
| 橙/灰均值 RGB 距离 | 153.15（橙均值≈(196,70,13)；灰≈(109,116,130)） | | ≥30 |
| 同形 IoU | 1.0 | | ≥0.98 |

复算：`python verify_tray_icons.py --mode green --orange orange.png --gray gray.png --json-out green_verify.json`

## 四、红先证（两跑制，RED = 反事实断言必须失败）

| 证明 | 对象 | 结果 | 被拒断言 |
|---|---|---|---|
| RED-a 纯色橙块当品牌图标 | `old_orange_block.png`（旧 159B，distinct RGB=1） | **RED_CONFIRMED** | `non_solid_distinct_rgb>=5` |
| RED-b 纯色灰块当品牌图标 | `old_gray_block.png`（旧 160B，distinct RGB=1） | **RED_CONFIRMED** | `non_solid_distinct_rgb>=5` |
| RED-c 灰态判橙 | `gray.png`（品牌灰） | **RED_CONFIRMED** | `ember_ink_present` / `amber_dot_present` / `saturated_ember` |

复算：`python verify_tray_icons.py --mode red-solid --image old_orange_block.png`；`--mode red-gray-as-orange --image gray.png`。
旧块快照：`old_orange_block.png` sha256 `99af0f3c…`、`old_gray_block.png` sha256 `badc1bde…`（保留以便回溯）。

## 五、TrayService（未改动）

- `src/main/services/TrayService.ts` **未改动**。既有实现已正确：
  - 导入 `eurekaOrangeIcon ← build/tray_icon_eureka_orange.png?asset`、`eurekaGrayIcon ← build/tray_icon_eureka_gray.png?asset`；
  - `selectEurekaTrayIcon(state)`：`orange → eurekaOrangeIcon`，否则 `eurekaGrayIcon`；
  - `createTray` / `applyEurekaTrayIcon` 均经 `selectEurekaTrayIcon(this.eurekaHealth)`。
- 静态断言：`python check_tray_mapping.py` → **PASS**（5 项全 ok）。
- 既有单测 `src/main/services/__tests__/TrayService.eureka.test.ts` 已覆盖该映射（A2 通道 A），本轮未改、未重跑整包。

## 六、部署与一致性

| 目标（cherry build） | 字节 | SHA256 | 与 evidence |
|---|---|---|---|
| `tray_icon_eureka_orange.png` | 381 | `2998513d5612dcef1222f94322394d2e3bd9284d2680c323e5a6dc664eda1cd1` | 一致 |
| `tray_icon_eureka_gray.png` | 376 | `59212bf64453f21feec4efb944580b2639cd819d931c1078180477c4586f6de2` | 一致 |

旧纯色块（159/160B，单色）已被覆盖。

## 七、§4.13 适配器（唯一入口）

- 命令：`test_entry_adapter.py --script verify_tray_icons.py … --mdlt-gate off --whole-timeout-s 120 --case-timeout-s 60`。
- 结果：`counts={PASS:1,…}`，`case_status=PASS`，exit 0（`run_id=20261204T121830Z_28808`，证据目录 `_adapter_green_20261204_201829/`）。
- 说明：`--mdlt-gate off` 合规于**通道 A**（rules-MDLT §四-4）；本轮为静态资产断言，非 MDLT 正式案。

## 八、残余 / 未宣称

- **未宣称 f48 闭合**：仅 A2 图标资产。
- **FC1**（后端 healthz→橙/灰切换）、**FC2**（多实例 N 托盘）属 live 端到端 MDLT，待 W2 live 节点。
- 主观观感（品牌识别度/配色偏好）属人类活测终验，不由本叶代替。
- 16×16 备用量未生成（主用 32×32；如某任务栏需 16 另出，可复用同一脚本改 `SIZE`）。

## 九、工具事实（可复用工艺）

- 本机 `cairosvg` Python 包可 import，但运行期缺 `cairo-2` 原生库（`OSError: no library called "cairo-2"`）→ **不可用**；改用 `sharp`（cherry node_modules 自带 librsvg/cairo）稳定成功。
- 本机 `node.exe` 直调被安全层拦截，须经 **Python `subprocess`** 调 `node`（AGENTS 工具链约束）。

## 十、文件清单

- 改动：`cherry-studio-v1.9/build/tray_icon_eureka_orange.png`、`..._gray.png`（覆盖）。
- 未改动：`TrayService.ts`；品牌模块（只读）；`public/`、`.eureka/**`、`current-note.md`、`cherry-write-surface.md` 均未触碰。
- 新增证据（本目录）：`render_tray.mjs`、`verify_tray_icons.py`、`check_tray_mapping.py`、`consolidate.py`、`orange.png`、`gray.png`、`green_verify.json`、`red_solid.json`、`red_solid_gray.json`、`red_gray_as_orange.json`、`old_orange_block.png`、`old_gray_block.png`、`verify.json`、`_adapter_green_*/**`、本 `notes.md`。
