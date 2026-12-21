# T9-A.6 批收口报告（f13-infra-sweep）

> 状态：已闭合（A.6 + A.6b 全部交付物落盘）。本报告含三段交接：工程过程 / 交接状态 / 最终结果。
> 证据根目录：`d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T9A\`（下称 EV）。
> 变更文档：`EV\a6b_change_doc.md`（rules-6 模板，status=已完成）。

## 一、工程过程（按序）

1. **A.6 前序（受保护上下文采信）**：dist 重建（20:25，`a6_dist_build_log.txt`）；J7 产物断言
   PASS（`a6_dist_post.json` / `a6_dist_grep.json` / `a6_dist_j7_inline_worker.json`）；
   dev 重启（`a6_dev_launch.json`）；A.3 MDLT（`a6_a3_mdlt_result.json`）；
   A.5 MDLT 修复前执行（`a6_a5_mdlt_result.json`，overall_pass=false）；fresh accept
   （`a6_fresh_accept.json` R1 PASS）。
2. **A.6b 收口续作（本批）**：
   - 证据勘察定位吞错链（utilityProcessHost.ts:112-117 单点）；
   - rules-6 变更文档先写（`a6b_change_doc.md`）；
   - 单测级 RED（`a6b_red_vitest.txt`）→ 最小修复（catch 内 rethrow）→ GREEN
     （`a6b_green_vitest.txt`）+ typecheck 对账（`a6b_green_typecheck.txt`）；
   - dev 重启（`a6b_dev_launch.json`）→ A.5 MDLT 复跑 overall_pass=true
     （`a6b_a5_mdlt_result.json`）→ fresh accept 复跑（`a6b_fresh_accept.json`）；
   - 通道 A 三套件对账（`a6b_regression_idepanel_main.txt` / `a6b_regression_renderer.txt`
     + `a6b_regression_renderer_diff.json` / `a6b_regression_module8.txt`）；
   - 冷启动复跑（`a6b_cold_*`）。

## 二、交接状态

| 项 | 状态 |
|---|---|
| A.5 MDLT 假闭合面缺陷（seedFingerprint 吞错） | **已闭合**（红→绿 + MDLT overall_pass=true + 回归无损） |
| dist 指纹前后 | 已闭合（见 §三-1） |
| MDLT 三项（A.3 / A.5 修复前 / A.5 修复后） | 已闭合（见 §三-2） |
| 通道 A 对账 | 已闭合，零劣化（见 §三-3） |
| 冷启动复跑 | 已闭合（见 §三-4） |
| J5 价值判断 | **未闭合**——提请人类裁决（见 §五-①） |
| J6/J8 | **当前不可判定**——合法登记，不偷换（见 §五-②） |
| 仓内存量债 | 未闭合（与本批无关的既有债，见 §五-③） |

dev 终态：冷启动后在跑（PID 30184，5173/9333 LISTENING，`a6b_cold_dev_launch.json`）。

## 三、最终结果

### 1. dist 指纹前后（A.6 前序，采信）

- `a6_dist_pre.json` → `a6_dist_post.json`：重建后 dist 无 `monacoEditorWorker-*.js`
  （J7 产物断言 PASS），Blob 内联 worker 在场（`a6_dist_j7_inline_worker.json`）；
  grep 复核 `a6_dist_grep.json`。

### 2. MDLT 三项

| 案卷 | 结果 | 证据 |
|---|---|---|
| A.3（monaco 加载链路） | J1-J4 PASS、J7 PASS；J5 as-written FAIL 已归因（Chromium module map 对失败 URL 缓存失败条目，同文档重试平台层不可恢复，跨文档 reload 实证恢复成立）；J6/J8 当前不可判定 | `a6_a3_mdlt_result.json` / `a6_a3_j5probe.json` |
| A.5 修复前 | overall_pass=**false**：判据2 readFile degraded=null、判据3 readFile warn 锚行缺失（红归因锚三件套见该 json attribution） | `a6_a5_mdlt_result.json` |
| A.5 修复后（A.6b） | overall_pass=**true**：判据1 不白屏 PASS、判据2 listTree `capability:'watch'` + readFile `capability:'fingerprint-seed'` 双标记在场、判据3 双 warn 锚行在场、判据4 附带观测（不阻断）、判据5 退避重启恢复 PASS（宿主 26656 杀 → 新宿主 36536） | `a6b_a5_mdlt_result.json` / `a6b_a5_mdlt_stdout.txt` |

**红→绿并排（收口对照）**：

| 面 | 修复前（a6） | 修复后（a6b） |
|---|---|---|
| readFile degraded 标记 | `null`（应含 fingerprint-seed） | `{capability:'fingerprint-seed', reason:'Error: [watcherHostClient] 子进程不在运行态'}` |
| readFile warn 锚行 | 缺失 | `ide-panel readFile degraded: watcher host unavailable, fingerprint seed skipped` 在场 |
| 单测注入（ack ok=false） | promise resolved "undefined"（吞错） | rejects.toThrow('injected host dead') PASS |
| overall_pass | false | **true** |

### 3. 缺陷修复源码 diff（A.6b 核心交付）

`cherry-studio-v1.9\src\main\services\idepanel\watcher\client\utilityProcessHost.ts`：

```diff
     seedFingerprint(path: string): void | Promise<void> {
       if (disposed) return
+      // T9-A.6b 修复（A.5 MDLT 判据2/3 红）：log 留痕后 rethrow——失败必须可透传到
+      // idePanelIpc readFile 的降级 catch（degraded={capability:'fingerprint-seed'} +
+      // warn 锚行）；此前吞掉 rejection 使降级路径在生产层断裂（假闭合面）。
       return client.seedFingerprint(path).catch((e) => {
         log(`[utilityProcessHost] seed-fingerprint 失败（不静默）：${String(e)}`)
+        throw e
       })
     },
```

文件头注释同步修正（seed 透传 / expectWrite 吞掉的分叉语义显式登记）。
**中间层 `idePanelService.seedFingerprint`（idePanelIpc.ts:249-251）勘察确认无吞错，零改动。**
**expectWrite 未改**（saveFile 写盘成功在 expectWrite 之前且无降级分支，透传会把已写盘
成功反转为 IO_ERROR；反向钉定用例在场）。

单测钉定（`__tests__\watcherHostDualForm.test.ts` 新增 describe）：FakeNackSeedChild
对 seed-fingerprint 回 ack ok=false（契约内合法拒绝回执，确定性注入、无窗口常量）→
断言 reject 透传 + log 锚行 + expectWrite 吞错保留。
红证据 `a6b_red_vitest.txt`（1 failed/10 passed）；绿证据 `a6b_green_vitest.txt`（11/11）。

**红归因锚三件套（单测级红）**：
- defect_stack：`AssertionError: promise resolved "undefined" instead of rejecting`，
  栈指 `watcherHostDualForm.test.ts:289`（断言位），产品缺陷位 `utilityProcessHost.ts:114`；
- log_line：生产侧 `start_dev_latest.log` 增量中 `[utilityProcessHost] seed-fingerprint
  失败（不静默）` 在场而 IPC 层 readFile warn 缺失（a6 版证据，证明失败确实发生但被该层吞）；
- state_snapshot：注入 ack ok=false 后 settle=resolve(undefined)（改前）vs reject（改后）；
  同套件其余 10 用例全绿 = 器械无系统性假红。
- 归因论证一句话：红的触发路径为 utilityProcessHost.ts:114 的 `.catch` 吞 rejection
  隐含前提，三件套共同排除测试自身缺陷（listTree 路径同窗同注入降级正常 = 注入/观测有效）。

### 4. 通道 A 回归对账（数字链）

| 套件 | 基线 | A.6b 复跑 | 结论 |
|---|---|---|---|
| ① cherry main idepanel（`--project main src/main/services/idepanel`） | 23 文件 / 246 tests：245 过 + 1 红（watcherHealthVisibility 层二 `app.getPath is not a function`，存量债）（`test_reports\f13_t9a6_channelA_idepanel_main.txt`） | 23 文件 / 247 tests：246 过 + 1 红（同一层二存量红）（`a6b_regression_idepanel_main.txt`） | **零劣化**；+1 = 本批新钉定用例（绿） |
| ② renderer vitest 全量（`--project renderer`） | A.4 postfix：146 失败文件 / 208 总；178 败 / 1032 过 / 1210 总（`f13_t9a4_channelA_diff.txt`） | 146 失败文件 / 208 总；178 败 / 1032 过 / 1210 总；失败文件集逐项 diff：新增 NONE、消失 NONE（`a6b_regression_renderer.txt` + `a6b_regression_renderer_diff.json`） | **零劣化**（失败集不扩大，数字全同） |
| ③ 模块8 vitest 全量 | 7 文件 / 64 tests：55 过 / 9 失败 / 2 失败文件（govVisual 3 + watcherHealthTimeline 6）/ 9 errors（`a3_green_full_suite.txt`） | 7 文件 / 64 tests：55 过 / 9 失败 / 同 2 失败文件 / 9 errors（`a6b_regression_module8.txt`） | **零劣化**（恒定基线全同） |
| typecheck（tsgo tsconfig.node.json） | 44 错（存量环境债，`a5_green_typecheck.txt`） | 44 错，逐文件分布全同，零新增（`a6b_green_typecheck.txt`；唯一差异为同一既有 @watcher-host 解析错误行号 19→22，因修复头注加行） | **零劣化** |

### 5. 冷启动复跑（最终形态通道 A 饱和）

- 杀 dev（5173/8770/9333 树）→ 删 `.vite\deps`（无 deps_temp_*；`a6b_cold_predelete_listing.json`）
  → Start-Process 脱离终端冷启动（`a6b_cold_dev_launch.json`，PID 30184）；
- deps 提交确认（`a6b_cold_metadata_include_hits.json`）：hash `4f6cf22d`（与基线一致，
  确定性重建）、optimized 219、11/11 include 命中（mermaid/shiki/@shikijs/markdown-it/core/
  @uiw/codemirror-extensions-langs/@codemirror/lang-json/@viz-js/lang-dot/@viz-js/viz/
  codemirror-lang-mermaid/qrcode.react/lucide-react/dynamic/monaco-editor/editor/editor.api.js）；
- importgraph 探针（`a6b_cold_importgraph.json`）：scanned=3000、**504=0**、failures=7
  （4×404 + 3×html_masquerade，与基线 `importgraph_cold.json` 逐项一致，≤ 基线 7 项）；
- `--selftest` **PASS**（`a6b_cold_probe_selftest_stdout.txt`，EXIT=0）。

### 6. 复算命令清单

```powershell
# 单测红→绿（cherry main 双形态套件）
python EV\a5_run_vitest.py EV\a6b_red_vitest.txt src/main/services/idepanel/__tests__/watcherHostDualForm.test.ts   # 改前跑 = RED
python EV\a5_run_vitest.py EV\a6b_green_vitest.txt src/main/services/idepanel/__tests__/watcherHostDualForm.test.ts # 改后跑 = GREEN
python EV\a5_run_tsc.py EV\a6b_green_typecheck.txt
# A.5 MDLT 复跑（需 dev 在跑：python d:\eureka_agent\start_dev.py）
python EV\a6b_a5_mdlt_driver.py        # → EV\a6b_a5_mdlt_result.json
# fresh accept
python EV\a6b_fresh_accept_driver.py   # → EV\a6b_fresh_accept.json
# 通道 A 三套件
python EV\a5_run_vitest.py EV\a6b_regression_idepanel_main.txt src/main/services/idepanel
python EV\a6b_run_renderer_vitest.py EV\a6b_regression_renderer.txt
python EV\a3_run_vitest.py EV\a6b_regression_module8.txt
# 冷启动
#   杀 5173/8770/9333 进程树 → 删 cherry-studio-v1.9\node_modules\.vite\deps* → Start-Process python start_dev.py
python d:\eureka_agent\sandbox\f13_e2_settings_importgraph.py --json EV\a6b_cold_importgraph.json
python d:\eureka_agent\sandbox\f13_e2_settings_importgraph.py --selftest
```

（EV = `d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T9A`）

## 四、判据4 与「当前不可判定」的处理纪律声明

- A.5 判据4（宿主健康推送联动）按案卷原文为**附带观测不阻断**，未计入 overall_pass，
  亦未当作阻断项——符合任务约束。
- J6/J8 维持**当前不可判定**登记（diff 视图生产无触发入口、publishEc7Context 零调用），
  未偷换为通过。

## 五、未闭合项（呈递主线程 / 人类）

1. **J5 价值判断（提请人类裁决）**：retryMonacoLoad 同文档重试在平台层无恢复力
   （Chromium module map 对失败 URL 缓存失败条目），真实恢复 = 整页 reload。
   决策点：是否把错误面重试升级为 reload 级恢复（如错误面「重试」按钮触发
   `location.reload()` 而非 retryMonacoLoad 同文档重试）。主线程将在批收口呈递。
2. **J6/J8 当前不可判定**：diff 视图生产无触发入口（publishEc7Context 零调用点），
   无结构性触发手段，按 popper-sword fallback 登记留人类闭合活测。
3. **仓内存量债（与本批无关，既存）**：
   - renderer 146 个 jsdom 失败文件集（A.4 起恒定，本批复跑确认不扩大）；
   - 模块8 9/64 jsdom 红（govVisual 3 + watcherHealthTimeline 6，React 19 hooks 环境债）；
   - watcherHealthVisibility 层二 `app.getPath is not a function`（mock 缺失，
     层一已绿、层二待补 electron app mock）；
   - tsgo 44 存量错（@watcher-host alias 解析 + 历史测试类型债）。

## 六、器械留痕

- 后台终端抢占教训：renderer 全量首跑以非阻塞方式挂后台后，终端被后续轮询命令抢占致
  进程被带走（无产出文件）；阻塞式新终端重跑成功。证据以重跑件为准。
- A.6b MDLT driver 降级捕获窗的 break 条件较 a6 版收紧为「双通道均见终态才停」
  （原条件首个 degraded 即停）——样本数据语义不变，仅采集充分性增强。
