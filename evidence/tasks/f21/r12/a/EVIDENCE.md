# F21 R12 案1 证据索引（会话改动/diff 性能）

> 变更档：`.trae/documents/20261011_模块8_R12案1会话改动性能.md`（模块8-20261011-01）。
> 环境：dev vite 5173 / cdp 9333（未重启，仅观测 + 受控点击）；试用会话
> `session_1791642722824_x43nahgsx`（kernel `ses_ed9c52f4cffeup05rZh6c6FOkt`）。

## 活体实测（通道 B 复现——红侧证据）

| 文件 | 内容 |
|------|------|
| `probe0_first.py` / `probe0_first.json` | 首探：IPC 冻结态（contextBridge 不可包装）+ sessionDiff 温缓存 0.5/0.6/1.4ms + readFile ≤5.6ms + 面板关闭期 fs 帧 0/10s |
| `r12a_probe1.py` / `probe1_clickflow.json` | 分段计时主探：click1 长任务 **2915ms + 2900ms**、click2 **3028ms**；红绿器械自检（btn 计数反事实/计时器反事实）；fs 帧窗 16/8s（面板开）→ 28/8s；轮分组 3 组落地；**diff 区折叠态**（auto-open 置位但不可见，登记）|
| `r12a_prof.py` / `probe2_prof.json` / `probe2_prof_raw.json` | CPU 剖面（CDP Profiler）：`addObjectDiffToProperties` 986.5ms + `addValueToProperties` 546.2ms + `run` 1294.6ms——React 19.2 dev 性能轨对树节点 props 深 diff（`react-dom-client.development.js`）|
| `r12a_probe3.py` / `probe3_measures.json` | React 性能轨 measure 收割：`MotionTreeNode` ×512（props diff 合计 **162MB**、单节点 max **1.26MB**）+ `NodeList` 5.8MB → 全树重渲定位 |
| `r12a_probe4.py` / `probe4_ab.json` | **A/B 判定实验**：A（树挂载）longtask 3009ms；B（编辑器最大化→树卸载）**0 长任务**；还原挂载 70+208ms 复现 ⇒ 主犯 = 文件树全量重渲 |
| `r12a_probe5.py` / `probe5_flow.json` | 复跑：单块 2968ms（点击→清单 ~3.0s/块尾、diff +47ms）；冷缓存 sessionDiff IPC 194/177/194/185.8ms（fs 标脏活跃期）；diff 区折叠态诊断 |
| `r12a_fswin10.py` / `fswin10.json` | **10s 静默窗 fs 帧精确量化**：39 帧 ≈3.9/s，**100% = `test_reports/start_dev_latest.log`（dev 自写日志）** ⇒ 缓存 ~4 次/s 被击穿（每次点击冷算 ~180ms）；观测后复位面板 |
| `r12a_cleanup_ui.py` / `cleanup_ui.json` | 收尾复位：diff 区折叠 + 面板关闭（恢复观测前现场）|

## 修复（绿侧）

| 文件 | 内容 |
|------|------|
| `red_r12a_newtests.txt` | **红先证（改前）**：r12aSessionDiffTreeStability `expected 2 to be 1`（结果更新 → 树重渲）；r12aTreeAffectedStore `setTreeAffectedPaths is not a function` |
| `green_r12a_newtests.txt` | **绿（改后）**：4 文件 / 13 测试（含 e21Reveal 5 + e48LoadOnExpand 5 同步更新） |
| `green_r12a_10mocks.txt` | 10 个 mock `../IdeFileTree` 的既有测试补齐导出面后 11 文件 / 90 测试全绿（首跑 10 文件 80 红 = mock 缺 `setTreeAffectedPaths`，§4.8 规1 被触发而非产品回归） |
| `r12a_patch_10mocks.py` | 10 文件 mock 导出面补齐的机械补丁脚本（留痕） |

## 回归

| 文件 | 内容 |
|------|------|
| `regression_module8_full.txt` | module8 全量：**44 文件 / 317 测试全绿**（R11 G-C2 基线 42/314 + 本批 +2 文件/+3 测试）|
| `regression_cherry_idepanel.txt` | cherry main `src/main/services/idepanel`：**30 文件 / 318 测试全绿**（与 R11 基线一致）|
| `regression_cherry_browser_idepanel.txt` | cherry renderer-browser `components/idepanel`：**既有红（23 failed/7 passed）非本批引入**——① `@ide-panel` alias 指向模块8 **dist**（`electron.vite.config.ts:151`），本批未重建 dist（dist mtime 2026-10-10 20:46:30 < 本批源码改动 2026-10-11 00:24）；② 失败签名 22/23 = `s.onHumanTerminalEvent is not a function`（测试本地 api mock 缺 M4-B2 引入的端点——陈测 vs dist 面）；③ 历史既非全绿（W3 2026-10-08、R11 G-B2 2026-10-10 均有红记录）。收口批 dist 重建后须复跑 + 同步陈测 mock |
| `typecheck_module8.txt` | module8 `tsc --noEmit`：rc 0（零输出）|
| `typecheck_cherry_node.txt` | cherry `tsgo --noEmit -p tsconfig.node.json --composite false`：rc 0（零输出）|

## 关键数字速记（供收口批复核）

- 症状：点击「会话改动」→ 主线程 longtask **2915/2900/3028/3009/2968ms**（多轮复现，树挂载时；树卸载 = 0）。
- 机制：`sessionDiff` 结果更新 → `affectedPaths` 新 Set → `MemoFileTree` props 变 → `dataNodes` 全量重建 → antd Tree 129 节点全树重渲 → React dev 性能轨对每节点 1.26MB props 深 diff（单次合计 ~162MB）→ ~3s 冻结。
- IPC 侧非主犯：温 0.5–1.4ms / 冷 177–194ms；readFile ≤5.6ms；fs 帧 39 帧/10s（100% dev 日志自写 → 缓存 ~4 次/s 击穿，登记未采纳节流）。
- 修复后（组件级）：结果更新树渲染次数不增（stub 判据）；affected 变化仅徽标订阅小件重渲。
- **live 终验移交收口批**：dist 重建 + 受控重启后复跑 `r12a_probe4.py`，判据 = 无 >200ms 长任务 + 点击→diff 呈现 ≤1s。
