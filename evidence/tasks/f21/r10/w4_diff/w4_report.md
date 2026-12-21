# F21 R10 W4 证据总表（会话改动 diff 修复 + FollowSelect 语义审计）

- 执行：2026-10-08 01:16 ~ 01:45（subagent；实例 = dev-160 隔离口 offset-160，vite 5333 / cdp 9493；收尾已清理）
- 变更档：`.trae/documents/20261008_模块8_会话改动diff修复与FollowSelect.md`（模块8-20261008-01，状态=已完成）
- 改前快照：`presnap/SHA256_before.txt`（W4 起始）+ `presnap2_w3_base/`（并入 W3 并发改动后的合流基线）
- 改后哈希：`post_SHA256.txt`

## 一、RED → GREEN（通道 B / MDLT，dev-160）

| 判据 | RED（改前） | GREEN（改后） |
|---|---|---|
| raw `sessionDiff` IPC | 10648 ms / 1 条噪声（`red_raw_sessiondiff.json`，含覆盖恢复标注） | **4 ms / 2 条真实改动**（`green_raw_sessiondiff.json`） |
| UI 清单出现 | 5.4 s（`probe_diff.json`） | **0.9 s**（`probe_diff.json` 覆盖写入，时间在 JSON 内） |
| 清单内容 | 仅 `modified .eureka/sessions.index.jsonl`（真实改动缺席） | `added added.md` + `modified modify.md`（夹具真实改动，零噪声） |
| 条目点击 | 仅打开文件、`ide-panel-diff`=0（`probe_itemclick.json` RED 段） | **`ide-panel-diff`=1 且内容正确**：modify.md = `V1-line → V2-line-a/V2-line-b`；added.md = 空基线 → 两行全绿（`itemclick_013748.png` / `itemclick_013756.png`） |
| × 关闭 | 探针器械缺陷（误点标题 span）→ 修正探针 | **1.88 s 内清单+预览关闭**（`probe_xclose.json`） |
| FollowSelect tooltip | 无 | 活体命中「跟随会话：时间线仅显示该会话的事件；清除 = 自动跟随主线程」（`probe_follow.json` tooltip 段） |
| FollowSelect 下拉 | 含 `filesystem · d:/eureka_` 伪会话（值=路径） | 下拉可开、**选项 0**（fs 伪会话被过滤；本实例无真实会话——环境限制）(`probe_follow_dropdown.json`) |

## 二、通道 A（红先证两跑）

| 套件 | RED | GREEN |
|---|---|---|
| cherry main `sessionBaseline.test.ts` | 3 failed（BFS 覆盖 / 跳过集 / 快照+baselineId）`red/red_main_sessionBaseline.txt` | 13/13 `green/green_main_sessionBaseline.txt`（2 旧断言按 baselineId 语义升级更新） |
| module8 `w4SessionDiffPreview` + `w4FollowFocus` | 5 failed / 2 守卫过 `red/red_m8_w4.txt` | 8/8 `green/green_m8_w4_after_mutation.txt` |
| 0 条目空态（后补）| 变异红证：禁用提示块 → 恰红 `red/red_m8_empty_hint_mutation.txt` | 还原后绿 |

## 三、回归与 typecheck

- cherry main idepanel 目录：**284/284（26 文件）** `green/green_main_idepanel_final.txt`（1 旧断言按语义升级更新后 283→284）
- module8 全谱：**239/239（30 文件）** `green/green_m8_full_suite.txt`
- typecheck：module8 rc=0 `green/green_typecheck_m8_final.txt`；cherry tsgo(node) rc=0 `green/green_typecheck_cherry_final.txt`
- dist 重建：`green/green_build_m8.txt`（index.js 496.68kB；产物含 W4+W3 双侧标记）

## 四、器械自检（I7）

- 探针域：`json/list` 目标过滤 5333 页面非空；DOM 锚点命中 >0（`probe_*.json` 各 state）；截图 8 张（recon/diff/itemclick×2/follow×2/xclose 前）
- 修正 1 处器械缺陷：x-close 探针原选择器 `span[title], span` 误点标题 → 改 `button` 后命中（已留痕）
- 恢复 1 处证据文件覆盖：`red_raw_sessiondiff.json` 被 GREEN 同路径覆盖 → 按对话记录恢复并加 `_provenance: RECOVERED`

## 五、残余 / 交办

1. `baselineId` 快照根回指语义扩展 → 呈 GN-004（W7 收口）复核
2. 存量基线无快照（回退提示）与快照清理策略：登记非本批
3. 通道 B「follow 显式选择过滤」未活体演示（环境限制：共享桥 SSE 故障 → 无真实会话事件）
4. 环境缺陷移交流水：**共享桥 8770（pid 27488）`/api/event` HTTP 500 KernelTimeoutError**；核 4096 直连正常 ⇒ 属 #1 卡顿/断流归因域（本批零进程操作）
5. W3 并发改动已保留并在合流基线登记；`IdePanel.tsx` destructure 行为双方字段合并
