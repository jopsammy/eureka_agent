# F21 R10 W7-2 报告 —— dist 终版重建 + SHA256 清单

> 批次：W7 收口批 W7-2（subagent 执行）；日期：2026-10-08 18:58~19:0x（承接 W7-1 四案全绿后的收尾项）。
> 结论：**重建幂等、零字节漂移**；dist 终版 = **26 件**，`index.js` = `94FCED5686E57E0BB990D726517A96D99850535181522DE715E2D74FB1049ECD`（497,117 B）；
> 与 W5 期重建记录 **26/26 全等**（重建前后皆然）⇒ W3/W4/W5 变更早已入 dist，且自 W5 重建（10-08 02:36）至今零漂移。
> 纪律：F20 dev-default 栈全程免碰（5173/9333/23334 + 桥 8770 + 核 4096，端口与 PID 未变）；不 spawn 实例/核/桥；不碰
> f17/f20_live/cross_branch/snapshot_rollup/public/rules/AGENTS.md/current-note.md；看护闸 6344 勿动；
> subprocess 全带 `creationflags=0x08000000`；node 经 python subprocess；资源门（avail≥6GB）全程满足（前 11,439MB / 后 11,469MB）。
> 证据落点：`test_reports/f21/r10/w7_2/`。

## 一、重建前快照与旧清单比对（步骤①）

- 重建前快照（`dist_sha256_before.json`，26 件，18:58 采）与 **W5 期记录**（`w5_search/presnap/SHA256_dist_after.txt`）逐件比对：
  **26/26 全等**——含 `index.js` = `94FCED…`（497,117 B）、`governance.js` = `62BB08…`。
  ⇒ dist 状态 = W5 重建产物原样（10-08 02:36:14），此后（W6/W7/W8/W9/W10 各批）无任何 dist 变动（W10-4b 未触 dist 得证）。
- 对照更早的 **B1 存档**（`b1/dist_sha256_after_rebuild.json`，25 件，10-05）：17/25 等；差异 9 项见 §三（= 10-06~10-08 各批产品变更）。

## 二、重建（步骤②）

- 方式：python subprocess调 `node <module8>/node_modules/vite/bin/vite.js build`（cwd=module8；无窗旗标 0x08000000；隐藏窗）。
- **两跑**（脚本卫生修正，见 §六-1）：
  - run1（推算起 ~18:59:32，止 18:59:46，EXIT 0，全程 13.65s；vite 内建 8.56s / dts 6857ms / 24 modules）→ 首跑后快照与 before 全等（首轮 finalize: 0 变更）。
  - run2（19:00:59~19:01:08，EXIT 0，全程 8.42s；vite 内建 6.51s / dts 4891ms / 24 modules）→ 复跑后快照仍与 before 全等。
- 重型步骤：无（单次 vite lib build；DTS 生成数秒级）。日志：`build_run.log`（run2，权威；START/END 双字段）+ `build_run_run1.log`（首跑留档）。
- 构建告警（非阻断，与 W5 同构）：`IdePanel.tsx` 动态+静态双导入提示（vite:reporter，info 级）。

## 三、重建后比对（步骤③）

- **before vs after：26 件、0 变更、0 增删 ⇒ 构建幂等、无字节漂移**（两跑均成立）。
- **vs W5 记录：before 26/26、after 26/26**（重建产物与 W5 期逐字节一致）。
- **vs B1 25 件存档（10-05 15:26）**：17/25 等；8 变更 + 1 新增，与本批批次时序自洽：
  | 差异件 | 归属批（src mtime） |
  |---|---|
  | `IdeGateBadge.d.ts` | **新增**（r9 gate badge，10-07 14:47） |
  | `IdeFileTree.d.ts` | r8 add-root（10-07 03:04） |
  | `IdeStatusBar.d.ts` | r9 gate pos（10-07 14:48） |
  | `IdeTerminalTabs.d.ts`、`deps.d.ts` | **W3 终端聚合**（10-08 01:18~01:19） |
  | `IdeTraceTimeline.d.ts`、`idePanelStore.d.ts` | **W4 会话改动 diff**（10-08 01:27~01:32） |
  | `IdeSearchBar.d.ts` | **W5 工作区搜索**（10-08 02:33） |
  | `index.js` | 全部变更的聚合产物 |
- **边缘发现（登记）**：旧清单副本件数不一致——根级 `test_reports/f21/dist_sha256_after_rebuild.json` 为 **24 件**（缺 `IdeTerminalTabs.d.ts`）、`test_reports/f21/dist_sha256_final.json`（10-06）亦 24 件；而 `b1/` 存档为 **25 件**（含之）。本批以 `b1/` 存档为基线引用；旧文件一律未动。
- 独立交叉校验（异工具）：PowerShell `Get-FileHash` → `index.js` = `94FCED…`、`governance.js` = `62BB08…`，与 python 快照一致。

## 四、产出物（步骤④）

| 文件 | 说明 |
|---|---|
| `dist_sha256_final.json` | **主产出**：全量清单 26 件（before/after/w5/b1 四列 SHA256 + bytes）+ before-vs-after 结论 + vs W5/B1 基准比对 |
| `dist_sha256_final.txt` | 人类可读版（before/after/w5 三行式） |
| `dist_sha256_before.json` / `dist_sha256_after.json` | 重建前/后快照（26 件，含 bytes/SHA256） |
| `build_run.log`（run2 权威）/ `build_run_run1.log` | 构建日志（CMD/CWD/START/END/EXIT/DURATION + 完整输出） |
| `scripts/w7_2_snap.py` / `w7_2_build.py` / `w7_2_finalize.py` | 全链可复跑（快照 / 构建 / 比对） |

## 五、结论与关键数字

- 文件数：**26**（重建前后一致；新增 0 / 删除 0）。
- SHA 前后：**全 26 件一致**；`index.js` before = after = `94FCED5686E57E0BB990D726517A96D99850535181522DE715E2D74FB1049ECD`。
- 判据：`build_idempotent_no_byte_drift`；vs W5 `26/26`；vs B1（25 件）`17/25`（差异 = 10-06~10-08 产品变更面）。
- 幂等性声明范围：同工具链（node+vite 7.3.6）同环境两跑逐字节一致；跨机/跨版本可复现性未声明。

## 六、残余 / 当前不可判定 / 新发现

1. **探针脚本头部缺陷（已修）**：首跑日志 `START` 字段误写为构建完成时刻（记录点在 subprocess 之后）。修正为 START/END 双字段后复跑 run2；首跑日志留档 `build_run_run1.log`（其 EXIT/DURATION/产物均有效，仅头部时间语义在场勘误）。探针卫生类，非产品面。
2. **跨工具链幂等性未验证**（当前不可判定，不声称）：本次只证明同环境同版本两跑零漂移。
3. **旧清单副本不一致**（24 vs 25 件）：登记为证据域边缘发现；未来清单建议带件数原子校验（或直接引用 snapshot 文件），避免同源副本漂移。
4. **观察（craft 候选线索，登记不扩写）**：vite lib build 在本环境两次运行逐字节确定（无时间戳注入）——可作「构建幂等取证」手法候选，按 §4.13/§11.3 通道另行报批。
5. F20 面零扰动（端口/PID 全程未变）、零 spawn、看护闸 6344 未触碰。

## 七、三段交接

- (1) 工程过程：前置勘察（package.json / b1 体例 / W5 记录 / W10-4 未触 dist 核对）→ before 快照 + W5 比对 → run1 构建 → 快照全等 → 发现日志头缺陷 → 修正复跑 run2 → after 快照 → finalize（before/after + W5 + B1 三方比对）→ 交叉校验 → 报告。
- (2) 交接状态：**本批任务全闭合**（五步 ①②③④⑤ 全完成；主产出与日志齐备）。
- (3) 最终结果：dist 终版 26 件、`94FCED…`、两跑零漂移；残余 4 项登记（1 已修 / 2 范围声明 / 2 登记级）。

> s0401：本批写入仅 `modules/模块8_IDE协同面/dist`（构建产物重写，属模块8 资产）与 `test_reports/f21/r10/w7_2/`（证据域免检通行区）；核心资产零触碰。
