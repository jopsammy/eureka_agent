# F21 R10 M3-B 批证据包（时间线下线 + diff 认知重造）

> 变更档：`.trae/documents/20261008_模块8_时间线下线与diff认知重造.md`（模块8-20261008-05）。
> 本目录 = M3-B 执行面证据（诊断 / 红绿 / 回归 / 复算命令）。所有装置零常驻进程、零可见窗、
> 未重启任何实例、未重建 dist（收口批统一）。

## 一、诊断证据（"无高亮"根因判定）

### 1.1 dev-300 已关闭 → 数据链复算（任务书允许的替代路径）

- 现场核对（只读）：dev-300 PIDs 16088/13704 均死、vite 5473 / CDP 9633 停止（bridge 8770 存活为共享桥）。
- 复算脚本：`scripts/n3b_diff_recompute_dev300.py`（纯只读；对齐 cherry `sessionBaseline.ts` 的
  BFS + 跳过集 + 指纹算法，逐条核对快照文件与内容）。
- 命令：`python test_reports/f21/r10/m3_b_panel/scripts/n3b_diff_recompute_dev300.py`
- 结论（`evidence/n3b_diff_recompute_dev300.json`）：
  - 人类会话 `session_1791384509147_cz3gifr8p`：基线 `truncated=true`（2000 上限，root=全仓）；
  - `changed` 共 93：**82 条无内容快照**（>256KB/二进制/预算）⇒ 点击即回退「仅打开当前版本」；
    10 条有快照且两侧内容真不同（AGENTS.md 等）；1 条 deleted；
  - 清单头部以 `.nodejs/*.zip`、`__pycache__`、`*.log` 等噪声为主 ⇒ 「一点弹一大堆文件」的数据侧共因。

### 1.2 本地受控 Monaco 复现（dev-300 不可达；不改产品代码）

- 装置：`probe_monaco/`（vite build 独立探针 + 进程内静态服务 + playwright headless chromium）。
- 命令：`python test_reports/f21/r10/m3_b_panel/scripts/probe_monaco_diff.py`
- 结论（`evidence/probe_monaco_result.json`，四案）：
  1. **small-in-viewport**：两侧内容不同 → `.monaco-diff-editor` + `.line-insert 2/2 可见` +
     `.line-delete 2/2` + `.char-*` 在场（**差异 decoration 管线正常**——排除 Monaco 缺陷）。
  2. **large-diff-far**（500 行、差异在第 400 行）→ `getLineChanges=[{400..401}]` 但初始视口
     （scrollTop=0）**可见 decoration = 0**（`lineDelete 1 total / 0 visible`）——「两张几乎一样的
     文件摆在面前、没有高亮」的复现；`goToDiff('next')` 后 scrollTop=6296、decoration 2/2 可见。
  3. **large-overview-on**：`renderOverviewRuler:true` → `.diffOverview` 30px 变动位置轨在场；
     生产旧配置 false → `.diffOverview` 完全不创建（无空间线索）。
  4. **identical**（负向基准）：零 decoration、`lineChanges=[]`——若两侧相同，用户看到的就是
     「无任何对比」。
- 支撑件：`evidence/probe_vite_build.log`（构建自检）、`evidence/probe_monaco.png`（截图）、
  `probe_monaco/`（探针源码，可复跑）。

### 1.3 baseline 快照时机判定（c）

- `captureBaseline` 幂等（二次捕获不覆盖）+ `runBeforeFirstPrompt` 在 sendKernelPrompt 前 await；
  渲染侧读快照路径公式与主进程写入公式双侧同构（已核）⇒ 无「快照=当前内容」bug；
  复算实证 10 条可 diff 条目两侧内容均真不同。
- 对照截图（W7-1 既存）：`zoom_w7b_diffview_bottom.png`（面板被挤压时 diff 区近乎零高的旧形态）。

## 二、红绿证据（通道 A）

| 阶段 | 文件 | 结果 |
|---|---|---|
| RED（时间线批量·最终版测试 vs 改前实现） | `red/red_m3b_timeline_batch.txt` | **11 failed / 40 passed**（watcherHealthTimeline 6F · e2DefaultFace 3F · e25 1F · e49 1F；w4FollowFocus 数据面保留 3P） |
| RED（diff 认知·最终版测试 vs 改前实现；受控回摆复跑） | `red/red_m3b_diff_final.txt` | **8 failed**（工具栏/纯函数/选项全部缺位） |
| RED（diff 认知·初版） | `red/red_m3b_diff.txt` | 8 failed（历史留档；其后仅修正夹具期望 +2→+3 并以回摆复跑重证） |
| GREEN（受影响 6 文件） | `green/green_m3b_batch.txt` | **6 files / 59 tests 全通过** |
| GREEN（diff 认知单文件·回摆还原后） | `green/green_m3b_diff_after_restore.txt` | 8/8 通过 |
| GREEN（module8 全量回归） | `green/green_m3b_full_suite.txt` | **33 files / 251 tests 全通过** |
| typecheck | （现场命令；见下） | `tsc --noEmit` exit 0 |

复算命令（本批全部）：

```
python test_reports/f21/r10/m3_b_panel/scripts/n3b_diff_recompute_dev300.py
python test_reports/f21/r10/m3_b_panel/scripts/probe_monaco_diff.py
python test_reports/f21/r10/m3_b_panel/scripts/run_vitest_capture.py <log> <vitest 过滤...>
# typecheck：python -c "import subprocess; subprocess.run(['node.exe', r'...\typescript\bin\tsc','--noEmit'], cwd=<模块8>)"
```

## 三、改动清单（本批）

- `src/IdePanel.tsx`：时间线区下线 + FollowSelect 下线；diff 清单 UX（kind 图标/选中态/自动打开首条 diff）。
- `src/IdeStatusBar.tsx`：承接 F7 §七 watcher 降级可见性（最新帧条目 + gov-block--governance-push）。
- `src/IdeDiffView.tsx`：认知重造（自动定位首处差异 / 统计 / 导航 / renderOverviewRuler+advanced 差分）。
- `src/IdeTraceTimeline.tsx`：**删除**；`src/index.ts`：导出清理（dist 不重建——旧产物留待收口批）。
- 测试：e2DefaultFace / watcherHealthTimeline / w4FollowFocus / e25RevealMatrix /
  e49OutsideMalformedRoot / r1aTerminalFold / b1TerminalTabs / r9GatePos / w3TerminalScope.ui /
  w4SessionDiffPreview / e21Reveal 更新 + 新增 m3bDiffCognition（8 案）。

## 四、残余与新发现

1. **基线覆盖噪声/截断（数据侧）**：dev-300 实况（truncated 2000、82/93 无快照、清单头部噪声）——
   超出本批授权面；建议收口批次评估基线枚举优先级（噪声目录名扩展 / 深度优先度调整）。
2. **dist 旧产物**：`dist/IdeTraceTimeline.d.ts` 与旧 bundle 仍含时间线导出——收口批重建后自然消失。
3. **store UI 孤儿字段**：`traces/timelineCollapsed/followSessionId/selectedSessionId` 保留（数据面最小动），
   其中 `timelineCollapsed` 已无 UI 消费者——收口批可评估随重建一并收敛。
4. **recovered 帧常驻**：状态条显示最新帧（含「已恢复」）——当前态语义；如需自动消退需主进程帧级带 TTL，非本批。
