# F21 R10 M4-A-live 批 · 结果索引（dev-300 热更 + 通道 B 冒烟）

- 批次：M4-A（diff 区全屏最大化）live 小批 = **dist 重建 + dev-300 热更 + 冒烟**（人类立即可试）
- 实例：dev-300（vite 5473 / CDP 9633 / api 23633；offset=300）；F20 栈（5173/9333/8770/4096）全程零触碰
- 变更档：`.trae/documents/20261008_模块8_diff区全屏最大化.md`（第六章=本批验证）
- 单次测试时长：最终跑 23.1s（≤5min 硬上限内；预算守卫 260s 未触发）

## 一、dist 重建核验（两次构建幂等）

| 项 | before（M3-C 态） | after1 / after2（M4-A 态） |
|---|---|---|
| 文件数 | 25 | 25 |
| index.js SHA256 | `E85981805718FC4C8FC23E12B80D60681B30F0A2E2200E32CBECF1FF668059C6`（与 m3_c handover 逐字一致） | `9568B33D0A9B63FC1D38D9AA7ABFB88E449E25AFBB6DCB0F8580B64EA76B1704`（两跑逐文件字节全等） |
| M4-A 标记 | `ide-panel-diff-maximize`=0 / `data-diff-maximized`=0 / `ide-panel-terminal-header`=0 | 1 / 1 / 1（+ `agent.idePanel.diffMaximize`=2） |
| M3 不回退（缺席） | `ide-panel-timeline`=0 / `follow-select`=0 | 保持 0 / 0 |
| M3 不回退（在场） | stats/prev/next/position=1/1/1/1、处差异=6、revealFirstDiff=1 | 保持同值 |

- 构建日志：`build_run1.log`（EXIT=0，10.36s）/ `build_run2.log`（EXIT=0，10.27s）；配方承 m3_c/w7_2（`node vite.js build`，node 经 python subprocess + `creationflags=0x08000000`）
- 快照：`dist_snap_before.json` / `dist_snap_after1.json` / `dist_snap_after2.json`（含 25 件逐文件 SHA256）

## 二、热更与冒烟（live_m4a_smoke.json，最终跑）

- **热更**：CDP 9633 `Page.reload`（仅渲染层；未重启 electron）；自检 = timeOrigin `1791475085008`→`1791475156737` 已变 + `nav_type=reload` ✓
- **器械自检**：面板/搜索锚命中>0；diff 区在场且 `.monaco-diff-editor`=1；热更生效面 = `ide-panel-diff-maximize` 命中 1（旧 bundle 则为 0 判红）
- **夹具**：复用 M3-C 夹具会话 `session_1791467741469_w3q1p4xjo`（manifest 在场核验）；统计期望由快照×当前内容线差复算（+2 −2 · 2 处差异，与 UI 等值）

| 判据 | 结果 | 要点 |
|---|---|---|
| G_REST | 绿 | 按钮 data-maximized=false；BodySplit data-diff-maximized=false；编辑器 data-hidden=false（h>0）；终端头 data-hidden=false；折叠体 data-folded=false；树区在场 |
| G_MAX | 绿 | BodySplit=true；按钮=true；编辑器保挂载（zone 仍在 DOM）且 display:none（rect 0×0）；终端头隐藏（rect 0）；折叠体折叠（rect 0）；树区卸载；diff 区高度 99→319、宽 239→385（占满面板宽） |
| G_RESTORE | 绿 | 全部属性回场；编辑器/树高度恢复；diff 区保持在场（幂等往返） |
| G_M3KEEP | 绿 | 清单 2 条、选中 modify.md（自动打开首条、零条目点击）；stats +2−2·2 处差异；位置 1/2；上/下一处在场 |
| G_TIMELINE | 绿 | `ide-panel-timeline` / `follow-select` 仍零命中 |
| G_CONSOLE | 绿 | pageerror 0；未知类报错 0；ambient 分类见下 |

- **红先证 6/6 成立**（反事实断言均按预期 AssertionError）：R1 还原态按钮=true / R2 还原态 BodySplit=true / R3 还原态编辑器隐藏 / R4 最大化态 BodySplit=false / R5 最大化态终端头未隐藏 / R6 还原后 BodySplit=true
- **F20 铁律**：5173/9333/8770/4096 owner 前后逐口一致（3308/21040/15720/23900）✓；dev-300 三口 owner 恒定 ✓；资源：avail 11172→11947MB（≥6144 门），本进程 RSS 30→49MB（<1GB）
- 截屏（`frames/`）：`m4a_rest.png`（全布局：编辑器+diff+终端+资源树）→ `m4a_maximized.png`（diff 独占面板内容区，编辑器/终端/树隐藏）→ `m4a_restored.png`（全布局回场）

## 三、console ambient 归因（跨批 + URL 证据）

| 类 | 次数（终跑） | 归因证据 |
|---|---|---|
| I18N missing-key | 177 | 环境既有模式（内联兜底文案生效）；其中 M4-A 新增 2 键：`agent.idePanel.diffMaximize` / `agent.idePanel.diffRestore`——**新发现，建议后续批补 i18n 键**（与既有 `addRoot*`/`diffClose` 同模式） |
| bb-probe 遥测 | 3 | `f21/r9/inv/h3_observe.json`（R9 批，pre-M4-A）同款 module-top/t+1500ms/t+5000ms；随页面 reload/navigation 触发 |
| cherry DnD 告警 | 1 | `f21/r10/m3_c/live_search.json` L168（M3-C 期，pre-M4-A）同款 DraggableVirtualList/Droppable 告警 |
| 桥对账瞬态 | 0（终跑未复发；run2 曾 1 次） | `reload_netattrib_probe.json` 实锤 URL = `http://127.0.0.1:8770/api/governance/session/<旧 ses_ee*>/submissions`（renderer `useU6GovernanceLedgerReconcile`）；`start_dev_dev-300.log` L49652+（22:04 起持续「治理账本对账轮失败（下轮重试）」）；8770 healthz 现测 200/kernelChannel=up；重试语义 ⇒ ambient 实例级现象，非 M4-A |

## 四、残余 / 新发现

1. M4-A 新增 2 个 I18N missing-key 提示（cosmetic；建议补键）。
2. 帧取证前置发现：面板上层容器 scrollTop=979 会把 IDE 面板顶出视口（视图卷动态，非缺陷）；截图前已回卷（`scroll_fix`），全流程未改任何状态属性。
3. 桥对账瞬态与共享桥负载相关（检查时 healthz：workerBusy 21/24、queueDepthMax 1）——F20 域事实，仅登记；M4-A 无关。
4. `run1/` = 首跑产物（分类器修正前；G_CONSOLE 因 ambient 未分类判红）——保留供回溯，终态以根目录 `live_m4a_smoke.json` 为准。

## 五、复算命令（PowerShell 5.1；node 均经 python subprocess）

```powershell
python D:\eureka_agent\test_reports\f21\r10\m4_a_diff_max\live\scripts\m4a_dist_snap.py afterX   # dist 快照
python D:\eureka_agent\test_reports\f21\r10\m4_a_diff_max\live\scripts\m4a_build.py build_runX.log # dist 重建
python D:\eureka_agent\test_reports\f21\r10\m4_a_diff_max\live\scripts\m4a_live_smoke.py          # 全链（含 reload+冒烟；单跑 ~25s）
```
