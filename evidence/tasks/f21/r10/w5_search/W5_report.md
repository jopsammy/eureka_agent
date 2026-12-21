# F21 R10 W5 —— 工作区搜索修复 · 汇总报告

> 2026-10-08 · subagent W5 · 结论：**修复完成（功能层面），双通道证据齐备，观察项已登记**
> 变更档（权威）：`D:/eureka_agent/.trae/documents/20261008_模块8_工作区搜索修复.md`
> 本报告 = 快速索引与数字速览；细节（根因链/方案/回滚）以变更档为准。

## 1. 根因（一句话）

搜索组件绑定「单 root」（`activeRoot ?? roots[0]`），而工作区可多 root（E14 `accessible_paths`）——
人类会话 = `[iaw2ltlea工作目录, D:\eureka_agent\sandbox]`，搜索域只含第一个 root（工作目录），
sandbox 的 `eureka_probe_note.md` 永远不在搜索域 → 永久「无命中」。

## 2. 链路逐环排查结论（全部实测）

| 环 | 状态 | 证据 |
|---|---|---|
| rg 二进制本体 | OK（同参数命中） | `p1_rg_baseline_output.txt` |
| 主进程搜索服务（含 R6 文件名通路） | OK（sandbox root → 命中含目标文件） | `p7_service_roots.json` |
| preload/IPC | OK | 同上 |
| 前端渲染 | OK（切对 root 即命中） | `p8_ui_repro_before.json` |
| **root 解析（断点）** | **缺陷**：单 root 搜索域 | `p3_target_session_output.txt` + 红绿对照 |

## 3. 修复

- `IdeSearchBar.tsx`：props `root` → `roots: string[]`；全量 fan-out（allSettled）+ 合并（跨 root 文件名命中置首）+ truncated 聚合 + 空 roots 禁用；`toRelativePath` 多 root。
- `IdePanel.tsx`：`roots={roots}`（原 `root={activeRoot ?? roots[0] ?? null}`）。
- 契约零变更（主进程 search 单 root 签名保留；`public/` 零触碰）。

## 4. 红绿数字

| 项 | 数字 | 日志 |
|---|---|---|
| 通道 A RED（改前组件 × 新判据 5 用例） | 4 failed / 1 passed | `red_run.log` |
| 通道 A GREEN（含 R6 回归） | 2 files / 9 passed | `green_run.log` |
| 全量回归（模块8 全套） | 31 files / 244 passed | `regression_run.log` |
| typecheck | EXIT 0 | `typecheck_run.log` |
| dist 构建 | EXIT 0（index.js 497.12 kB；SHA256 `94FCED5686E57E0BB990D726517A96D99850535181522DE715E2D74FB1049ECD`） | `build_run.log` |
| 通道 B RED（复现） | activeRoot=empty_root → 「无命中」（emptyPresent=true） | `p8_ui_repro_before.json` |
| 通道 B GREEN（修复后 ×2 轮） | activeRoot=empty_root → resultsCount=2 含 `eureka_probe_note.md` | `p8_ui_verify_after.json` |
| 通道 B 对极（判据区分力） | activeRoot=sandbox → 命中 2 条 | 同上 |

## 5. 器械自检（发生性）

- reload 类：timeOrigin 变化=True（`p14_reload_selfcheck.json`）
- DOM 类：`ide-panel-search-input` 命中=1；roots 构造断言（含 empty+sandbox、active=empty）
- 注入类：`input_value` 回读 `"probe_note"`（p8 两模式）
- 判据两极：empty 可见（改前）/ results 可见（改后/对极）双向出现——非恒真

## 6. 环境事件与桥状态登记（影响面已核）

- **02:21:22 环境全局清理**（非本 subagent 操作）：dev-180/baseline/dev-100/核 3776/桥 27488/看护 13516 等同窗口下线；本 subagent **未 kill 任何进程**；02:33 以 offset-180 重启自己的 dev-180 继续（端口 5353/9513/23513 均 free 无冲突）。
- **桥 8770**：探测（`bridge_probe.json`）healthz 200 / session-status 200 / SSE 首读 5s 超时；重启后由 dev-180（shared 首启方）重新拉起 **8770=27488 的替代进程**（start_dev shared 正常语义）。**W5 搜索链不经过桥**（renderer→preload→main 本地 IPC），桥状态对 W5 判据无影响。

## 7. 残余 / 当前不可判定（观察项）

- **O-W5-1 搜索时延波动**：verify_after 呈现耗时 56~77s（对照 p7 单 root 直调 ~4s）。候选 = 重渲染风暴 × `onSearch` 每渲染新引用 → debounce 重置（旧代码同构，非本修复引入）。**当前不可判定**（环境负载因素未排除）。
- **O-W5-2 慢 root 拖累**：fan-out 等待全部 roots（max(root)）。后续可评估流式合并。
- **O-W5-3 失败态可见性**：搜索失败与 0 命中在 UI 不可区分（catch → 空态）。

## 8. 新发现（副产品）

- dev-180 与 dev-100 共享核（4096）→ 首次启动 20s 后 `kernel mirror registration` 把核上历史会话批量镜像登记进本地 DB（`session_1791396877xxx` 批）——**共享核设计下的正常现象**（shared 模式承认共享），对隔离性无破坏；但**活测时间线解读**时需注意「实例 DB 含他实例会话行」非异常。
- E11（`useAccessiblePathsIdeSync`）双向写回：IDE 面板 addRoot 会写回**当前会话** `accessible_paths`——W5 构造场景时利用（幂等）；无会话时静态禁。
- 加 root Modal 的确认按钮文本含字间空格（「添 加」）——CDP 自动化匹配需去空白（MDLT 手法，可入 craft 候选）。

## 9. 文件索引（本目录）

```
red_run.log / green_run.log / regression_run.log / typecheck_run.log / build_run.log
p1_rg_baseline_output.txt / p3_target_session_output.txt / p6_dev180_db_check2.txt
p7_service_roots.json / p8_ui_repro_before.json / p8_ui_repro_before.png
p8_ui_verify_after.json / p8_ui_verify_after.png / p14_reload_selfcheck.json
bridge_probe.json / p9_ui_identity.json / p6b_agents_output.txt
presnap/edit_hunks_before_after.md / presnap/SHA256.txt / presnap/SHA256_dist_after.txt
presnap/dist_0203/（旧 dist 26 件）
probe_scripts/（p1~p14 全部探针，可复跑）
```
