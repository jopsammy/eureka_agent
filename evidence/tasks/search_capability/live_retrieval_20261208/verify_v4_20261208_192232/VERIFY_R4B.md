# R4b 独立验证报告（P0 / scan_incomplete / UI / 工具批并行）

- 角色：独立验证叶 R4b（只读复核，不改生产代码，只写 test_reports/）
- 本节点召回：翁法罗斯之环 M4-ringofamphoreus + 石心十人 TSL(cross-branch-coordination 卡4 对方=只读) + lelouch G0-zero-mask-meta-discipline-ritual（叶卡：自闭合、请求独立复核）
- 证据目录：test_reports/search_capability/live_retrieval_20261208/verify_v4_20261208_192232/
- 结论口径：以下均为独立实跑/直调函数；不采信 A/B/E 自报。

## 判定汇总

| # | 项 | 判定 | 证据 |
|---|---|---|---|
| 1 | 读代码核 P0/_apply_claim/glob/grep/execution/UI | PASS | 见下 file:line |
| 2 | 行为复算（直调函数） | PASS | H_behavior_recompute.log |
| 3 | pytest 全绿（391 passed/0 failed） | PASS | A–G log |
| 3B | 前端 searchReceipt(16)/ToolDispatch(15)/typecheck 改动文件 0 错 | PASS | I/J/K log |
| 4 | 并行行为 8 项 | PASS | test_tool_parallel.py 8 passed |
| 5 | 写面/证据（本轮 public 零改动 + 变更档 + 接线报告存在） | PASS（附归属观察） | L log |
| 6 | 残余 | 单列（不作本轮 FAIL） | 见末节 |

## 1. 代码核对（file:line）

- execution.py:284 `PARALLEL_SAFE_TOOLS = frozenset({"glob","grep","list","read"})`
- execution.py:289-298 `_tool_parallel_enabled`（默认开，0/false/no/off 关）/ `_tool_parallel_max`（默认4，钳1..8）
- execution.py:2689-2695 并行门：enabled && workers>=2 && len>1 && all(name in SAFE_SET)；否则顺序
- execution.py:2747-2808 `_execute_tool_batch_parallel`：缓存命中不 submit(2765)、`contextvars.copy_context()`(2781)、submit `_dispatch_tool_safe`(2784)、0.1s 取消轮询(2788-2793)、原序装配(2807-2808)
- execution.py:2810-2817 worker 只算 result，不写事件/缓存
- builtin_tools.py:4181-4195 `_adjudicate`（ABSENT 仅在 path_complete&&content_complete&&!unstable）
- builtin_tools.py:4212-4254 `_apply_claim`（scan_incomplete 4226/4249；next_action INCOMPLETE→continue/narrow、FOUND partial→continue/narrow 绝不 trust 4228-4238；message 4250）
- builtin_tools.py:4260-4291 `_unsupported_pattern_result`（INCOMPLETE/unsupported_pattern/narrow/scan_incomplete True/message，绝不 ABSENT）
- builtin_tools.py:5647-5666 `_glob_unsupported_reason`（[] 外花括号→reason；[{}] 合法→None）
- builtin_tools.py:5669-5686 `_glob_validate`（反斜杠/花括号/未闭合[）
- builtin_tools.py:5798-5804 `_run_glob` 花括号前置→unsupported_pattern；5802 畸形→glob_bad_pattern
- builtin_tools.py:5364-5369 `_run_grep` include 花括号→unsupported_pattern
- builtin_tools.py:4172-4178 `_search_claim_enabled` 默认开启
- UI types.ts:667-683 SearchReceipt(scan_incomplete/scanIncomplete/message)；703-718 SIGNAL_KEYS 含 scan_incomplete/scanIncomplete/message；757-759 isScanIncomplete；762-780 classify（INCOMPLETE→incomplete、FOUND+partial→found_partial、ABSENT 仅 scan_incomplete=false+claim+full cover→absent_complete，否则 absent_not_proven）
- UI index.tsx:276-323 banner（scan_incomplete 293-297、message 316-320、partial 298）、329-341 badge

## 2. 行为复算（直调 dispatch_tool/_apply_claim/_adjudicate）

- glob `*{会议,纪要}*` / `*{AGENTS,README}*` → ok=False/error=unsupported_pattern/state=INCOMPLETE/claim=no_match_not_proven/next_action=narrow/scan_incomplete=True/paths_len=0/message present
- glob `*[AR]*.md` → FOUND paths=[AGENTS.md,README.md]；`*会议*` → FOUND paths=[彗星计划第115次会议(marp验证).md]
- grep include `*{a,b}*` → INCOMPLETE/unsupported_pattern，match_count=0、matches=[]（不是零命中 ABSENT）
- grep FOUND-partial(too_large, max_file_bytes=10) → scan_incomplete=True/next_action=narrow
- grep complete-ABSENT → ABSENT/claim=no_match_in_complete_universe/scan_incomplete=False/next_action=trust
- grep 零命中预算(MAX_FILES=5) → INCOMPLETE/scan_incomplete=True/stop_reason=budget/message present
- `_apply_claim` FOUND partial 无 cursor → next_action=narrow/scan_incomplete=True
- `_adjudicate` 矩阵：witness→FOUND；!witness+complete→ABSENT；!witness+incomplete/unstable→INCOMPLETE+search_incomplete
- `_glob_unsupported_reason("[{}]")`=None（合法字符类）

## 3. 测试实跑（Python/pytest + node via Python subprocess）

- test_search_unsupported_pattern.py：13 passed（A）
- test_tool_parallel.py：8 passed（B）
- test_execution.py：21 passed（C）
- test_a1_model.py：45 passed（D）
- test_cancel.py+test_task_bash.py：34 passed（E）
- 搜索族 11 文件：148 passed（F）
- prompt/system-hint 族 8 文件：122 passed（G）
- 合计 pytest：391 passed / 0 failed
- searchReceipt.test.ts（jsdom renderer）：16 passed（I）
- ToolDispatch.test.tsx（renderer-browser/Chromium）：15 passed（J）
- typecheck web（tsgo -p tsconfig.web.json）：4 error，全部在无关既有测试文件（SemGuiSidebar.f702 / SemGuiInputbarTools.f702 / remarkClickableFilePaths）——**改动文件（types.ts/index.tsx/handleToolCallChunk.ts）= 0 错**（K）

## 4. 并行行为（test_tool_parallel.py 8 项全绿）
两个安全工具 0.3+0.3 → max_active≥2、span<0.5、原序回填；含 bash 整批顺序；单工具失败另一保留且顺序不变；同 tool_call_id 跨轮缓存命中不重复执行（dispatch 仅1次）；CURRENT_REPO_ROOT 经 copy_context 进 worker（线程名 tool-par*）；EUREKA_TOOL_PARALLEL=0 / MAX=1 → 顺序（max_active=1、span≈0.6）。

## 5. 写面/证据
- 本轮两变更档 `public/` 引用计数=0：20261208_模块i_文件发现WPD_WFTS.md（36988B，含「报告追加（P0漏报修复+完备说明+通讯增强）2026-12-08」新节）、20261208_模块i_工具批并行.md（6068B，PARALLEL_SAFE_TOOLS/EUREKA_TOOL_PARALLEL/copy_context/原序等均命中）→ **本轮变更集未触 public/**。
- 产品接线报告：test_reports/search_capability/product_wiring/REPORT.md（31521B）存在。
- 无共享栈重启：本次仅跑 pytest（进程内 127.0.0.1:0 临时栈）与 vitest（jsdom/自起 Chromium），未触碰 23336 共享 Prokaryon。

## 6. 残余 / 观察（单列，不作本轮 FAIL）
1. public/ 今日确有 4 文件 mtime（18:50–18:52：governance_mode_preset.presets/schema、U7_mode_configurator.pyi、schema/CHANGELOG.md）——属**另一并发工作流（档位预设/U7）**，非本轮 WPD/并行主题；仓库无 commit（git 无基线），无法用 VCS 精确归属 → 「无未授权文件」全局判定=UNDECIDABLE（仅能按主题归属）。
2. 其他静默语法（glob/grep 之外扩展）：未覆盖。
3. 全仓 grep 结构与内容索引：未覆盖。
4. 模型 turn 延迟 / 真实 provider 时延：未覆盖。
5. 真机 UI 观感（badge/banner 视觉）：仅 jsdom/Chromium 功能级，未做人眼观感验收。
6. 「2 慢工具 0.6+0.4→0.6s」精确数值为委派方探针口径；本次独立以 0.3+0.3 复算并行重叠语义（span<0.5、max_active≥2），机制一致。

## 自报证实/证伪
- P0（花括号 INCOMPLETE / [AR]/会议 FOUND / grep include INCOMPLETE）：**证实**
- 完备说明（_apply_claim 注入/partial→narrow/零命中预算 INCOMPLETE/完整 ABSENT keep/batching hint ≤200）：**证实**
- B UI（scan_incomplete/message 识别、INCOMPLETE/partial 警示、ABSENT 仅 complete、旧 v2 透传）：**证实**
- E 并行（安全集合/并行分支/开关/copy_context/原序/失败保留/缓存）：**证实**

（不自闭合；交上级裁决。）
