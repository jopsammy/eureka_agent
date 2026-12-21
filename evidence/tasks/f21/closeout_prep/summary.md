# F21 收口整备批（closeout_prep）汇总

- **批**：F21 收口整备（① E4 zIndex 同族修复 · ② 组件测试基建攻坚 · ③ 全量回归 + 终版 dist + SHA256）
- **时间**：2026-10-06 16:5x–18:5x
- **环境纪律**：全程零重启 / 零 spawn / CDP 未触（四口 5173/9333/4096/8770 全程 LISTENING，基线 dev 未受扰）

## ① E4 Popover zIndex 同族修复（R3 移交）

- **位置漂移登记**：R3 档载 `:142` 为 R4-B 改前位置；Popover 实际 = `SpawnInstanceButton.tsx:176-188`。
- **修复**：`zIndex={1250}` + 三行注释（chain 1000 < panel 1200 < 钮 1201 < **popover 1250** < modal 1300）。
- **通道 A 红绿**：RED `expected 1030 to be 1250`（antd 5.27 实测缺省 1030）→ GREEN **7/7 passed**（既有 6 用例零回归）。证据：`e4_ta_red.txt` / `e4_ta_green.txt`。
- **不修登记**：内嵌 Tooltip（:188）宿主钮在 navbar（z<panel），被面板压时不可 hover，弹层不可达——非可达缺陷面。
- **变更档**：`.trae/documents/20261006_模块8_E4弹层zIndex同族修复.md`。

## ② 组件测试基建攻坚（null.useState 全炸）

- **根因（file:line 级）**：**启动 cwd 盘符大小写**。Windows 文件系统大小写不敏感，Node 模块缓存 key 大小写敏感——小写 `d:\` 入口下 vitest root/测试文件 URL（`import.meta.url`）继承小写 → runner 加载的 react 与 react-dom 原生 require 的 realpath 大写份**分裂为两实例**（探针实证：`useState` 函数引用 `staticEqNode=false`）→ reconciler 把 dispatcher 挂在 require 份、组件 hooks 用 runner 份 → `ReactCurrentDispatcher.current` 恒 null → `react.development.js:1263` 处 `resolveDispatcher().useState` 炸。
- **「劣化窗口」真相**：非环境劣化——**跑批入口切换**。R5（15:07）/R6（15:19）自 PowerShell 原生（大写 `D:`）绿；R1-A（16:24）起 python `subprocess(cwd='d:\\...')`（小写）全炸；其五方向排除实验全在小写 cwd 下重复 → 变因未隔离 → 全部无效。
- **修复**：① `run_tests.py`（模块8 统一跑批入口，realpath 护栏，结构性）；② `vitest.config.ts` root `realpathSync` 纵深归一；③ R1-A 最小复现（probePureJsx + probe_case）**转正为哨兵回归资产**；④ `vite.config.ts` dts exclude 探针（保 dist 24 件口径）；⑤ tsconfig types +node、devDep `@types/node@24.19.1`。
- **红先证（反事实两跑）**：小写裸入口全套件 **87 红 / 95 绿**（14F/8P 文件，tsx 组件域红、纯 TS 域两态皆绿——与 R1-A 登记受影响面吻合）vs 规范化入口 **22 文件 / 182 测试全绿**。证据：`red_full_suite_raw_lower_cwd.txt` / `green_full_suite_normalized_entry.txt` / `final_module8_full.txt`（+ pnpm 重链后复跑 `final_module8_full_postrelink.txt` 仍全绿）。
- **R1-A 资产解封**：22 = R6 期 19 + R1-A 3 件（r1aTerminalFold.test.tsx 12 用例 / r1aTerminalFold.logic.test.ts / probe_case.test.tsx），数目对账通过；文件头注「基建阻断」更正为已解除（原始登记保留为历史引文）。
- **变更档**：`.trae/documents/20261006_模块8_组件测试基建修复.md`（含探针三态数据表与反证记录）。
- **诊断探针清理**：probe_dual / probe_inline / probe_pureinline / probe_triple / vitest.config.probe.ts 五件已删；dist 孤儿 `probeDual.d.ts` 已清。

## ③ 全量回归 + 终版 dist + typecheck

| 套件 | 数字 | 判定 |
|---|---|---|
| 模块8 全套件（规范化入口） | **22 文件 / 182 测试全绿** | ✅（头注更正后复跑仍全绿） |
| cherry main | 146 文件：143 绿 + **3 红**（1633 测试：1622 绿 / 8 skip / 3 红） | ⚠️ 见归因表 |
| cherry renderer-browser | 43 文件：40 绿 + **3 红**（280 测试：276 绿 / 4 红） | ⚠️ 见归因表 |
| typecheck 模块8（tsc --noEmit） | exit 0 | ✅ |
| typecheck cherry node + web（tsgo） | 双 exit 0 | ✅ |
| dist 终版 | 24 件（口径对齐前版），index.js **474,602 B**、governance.js 1,072 B | ✅ SHA256 → `test_reports/f21/dist_sha256_final.json` |

### cherry 侧 7 红归因（pristine 比对 + 隔离复跑，全部「并行批在飞域」，非本批因果）

| 红 | 隔离复跑 | 归因 |
|---|---|---|
| main·serverTiming T-15A 对照组 | **绿** | 并发端口竞态噪声（环境性） |
| main·providersReadFailure T-18 | 稳定红 | `OpenCodeKernelManager.ts` **14:37 并行批在飞**（F19R2 档已登记同现象并报告主线）；真桥 8770 在线绕过 mock——dev 在线窗口不可 pristine 复核 |
| main·SessionMessageService.e1e2abort | 稳定红 | `AgentMessageDataSource.ts` **14:58 并行批在飞**（F19R2 档已登记）；persist info 日志缺失形态指向该域 |
| rb·AgentChat.test.tsx（collect 炸） | 稳定红 | **TDZ 环 = E1 批已登记**（MermaidPreview→constants→Preview barrel，见 MarkdownPreview.f21e1 头注）——AgentChat 链未断环；与本批 zIndex 纯属性改动无因果（TDZ 发生在 import 期） |
| rb·DelegationGroup.f18a5 G1/G2/G4 | 稳定红 | **16 = 8×2 双倍渲染**——F19 在飞域（AgentMessageDataSource 14:58） |
| rb·IdePanel 空上下文 | 稳定红 | timeout 形态（2485ms），同在飞域嫌疑；非本批因果（模块8 dist js 内容与 R1-A 16:56 重建同源，本批仅排除探针件） |

**处置口径**：与 F19R2 批一致——共享 harness `vitest.config.ts`（03:05 + 16:47 两改）与 OCM 14:37 / AgentMessageDataSource 14:58 均为并行支线（F17/F19/F20 域）在飞变更；本批不越界修，**报告主线责成对应支线收尾复核**。

### 异常与残留登记

1. cherry 7 红 = 并行在飞域（上表）；主线裁决归属支线后复跑全量收口。
2. dist 口径曾两度漂移（probeDual.d.ts 孤儿 / probePureJsx 将入 dts）——已归一 24 件并固化 exclude。
3. 模块8 devDep `@types/node@24.19.1` 新增（pnpm +13/-11 重链）——重链后全套件复跑零回归。
4. vitest 3.2.7 Windows cwd 盘符大小写行为属上游缺陷，未上报（超批界）。
5. E4 视觉级（elementFromPoint）复核归 F21 下一统一活测批（本批 CDP 未触）。

### 证据清单（test_reports/f21/closeout_prep/）

`debug_resolve.txt` / `probe_resolve_log.txt`（解析层探针）· `green_full_suite_normalized_entry.txt` / `red_full_suite_raw_lower_cwd.txt`（红绿对照）· `e4_ta_red.txt` / `e4_ta_green.txt` · `dist_build_final.txt` · `final_module8_full.txt` / `final_module8_full_postrelink.txt` · `final_cherry_main.txt` / `final_cherry_main_red3_isolated.txt` · `final_cherry_renderer_browser.txt` / `final_cherry_rb_red4_isolated.txt` · `typecheck_module8.txt` / `typecheck_cherry_node.txt` / `typecheck_cherry_web.txt`
