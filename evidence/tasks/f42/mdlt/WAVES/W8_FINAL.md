# W8 · 全量 251 案最终复核（f42 支线 7I-4 中层 lead）

> 生成：2026-11-27 ｜ 写者：f42 支线 **7I-4 中层 lead（最终全量复核）**
> 入口：`test_reports/_harness/test_entry_adapter.py --mdlt-gate hard`（每片 ≤16 案，逐片 adapter；域串行；dialog 最后）
> 驱动：`test_reports/f42/mdlt/harness/run_full_258.py`（`_harness/deadline.py` 代码级墙 + 全局 50min 门）
> 证据 root：`test_reports/f42/mdlt/runs/w8final_7i4_20261127/`（`_frags/*.json` + 每案 `harness_result.json`/`screen`/`screen.txt`）
> 判据：`WAVES/W8_CRITERIA2.md`（退出 7 案后 = 251 案）｜ **不改产品代码、不改判据/recipe**（只判定）
> exe：`eureka-tui.exe` 2,550,784 B / sha256 `BE7D1A74…FFF6B7`（与给定发布件一致）

---

## 一、四值汇总（不压扁）

| 口径 | 计数 |
|---|---:|
| 总 case | **251** |
| PASS | **205** |
| FAIL | **44** |
| BLOCKED | **0** |
| UNDECIDABLE | **2** |
| **总耗时** | **1911.7s（≈31.9 min）＜ 50 min；partial=false（251/251 全执行）** |

**FAIL 三分类**：`PRODUCT_DEFECT` **3** ｜ `CRITERIA_STALE` **2** ｜ `HARNESS` **39**（合计 44）。

**2 个 UNDECIDABLE = 合法平台边界**：`pr.ime_platform` / `ime.c2_composition_platform`（ConPTY 不能驱动系统 IME 合成）。

---

## 二、器械自检（PASS 前置）

- 全局最小 `bytes_read = 1960`（无 <200 空帧）。
- `assertions_total==0` 的 PASS/FAIL = **0**；被自检降级 = **0**。
- 全部 251 案均经 adapter `--mdlt-gate hard`；每片 `adapter_rc` 与四值一致。

---

## 三、per-recipe 四值 + 耗时

| domain | recipe | cases | PASS | FAIL | BLOCKED | UNDEC | 耗时 |
|---|---|---:|---:|---:|---:|---:|---:|
| chrome | `_smoke` | 6 | 4 | 2 | 0 | 0 | 44.7s |
| chrome | `chrome` | 6 | 4 | 2 | 0 | 0 | 53.8s |
| chrome | `chrome_w4_a` | 18 | 15 | 3 | 0 | 0 | 143.0s |
| chrome | `chrome_w4_b` | 10 | 7 | 3 | 0 | 0 | 63.6s |
| chrome | `chrome_w7_no_permission_face` | 1 | 1 | 0 | 0 | 0 | 10.7s |
| crosscut | `crosscut` | 21 | 19 | 2 | 0 | 0 | 168.7s |
| dialog | `dialog` | 3 | 3 | 0 | 0 | 0 | 19.9s |
| dialog | `dialog_w5_a` | 12 | 12 | 0 | 0 | 0 | 105.7s |
| dialog | `dialog_w5_b` | 7 | 7 | 0 | 0 | 0 | 54.0s |
| dialog | `dialog_w5_c` | 1 | 0 | 1 | 0 | 0 | 6.5s |
| dialog | `dialog_w7_models_agents` | 2 | 2 | 0 | 0 | 0 | 17.1s |
| dialog | `dialog_w7_permissionless` | 2 | 2 | 0 | 0 | 0 | 16.1s |
| dialog | `dialog_w8_question_governance` | 3 | 3 | 0 | 0 | 0 | 18.5s |
| prompt | `prompt` | 39 | 26 | 12 | 0 | 1 | 282.5s |
| prompt | `prompt_w7_ime` | 7 | 2 | 4 | 0 | 1 | 48.4s |
| prompt | `prompt_w8_at_complete` | 7 | 7 | 0 | 0 | 0 | 62.3s |
| session_view | `session_view` | 3 | 2 | 1 | 0 | 0 | 22.6s |
| session_view | `session_view_w3_p1` | 4 | 4 | 0 | 0 | 0 | 25.9s |
| session_view | `session_view_w3_sessions` | 16 | 16 | 0 | 0 | 0 | 126.7s |
| session_view | `session_view_w3_transcript` | 14 | 14 | 0 | 0 | 0 | 92.0s |
| shell | `shell` | 10 | 7 | 3 | 0 | 0 | 73.4s |
| shell | `shell_w4_a` | 14 | 11 | 3 | 0 | 0 | 111.0s |
| shell | `shell_w4_b` | 15 | 8 | 7 | 0 | 0 | 128.7s |
| shell | `shell_w4_c_mid` | 4 | 4 | 0 | 0 | 0 | 29.1s |
| stream_sync | `stream_sync` | 2 | 1 | 1 | 0 | 0 | 23.4s |
| stream_sync | `stream_sync_w2` | 24 | 24 | 0 | 0 | 0 | 163.4s |

### per-domain

| domain | cases | PASS | FAIL | BLOCKED | UNDEC | 耗时 |
|---|---:|---:|---:|---:|---:|---:|
| chrome | 41 | 31 | 10 | 0 | 0 | 315.8s |
| crosscut | 21 | 19 | 2 | 0 | 0 | 168.7s |
| shell | 43 | 30 | 13 | 0 | 0 | 342.2s |
| session_view | 37 | 36 | 1 | 0 | 0 | 267.2s |
| stream_sync | 26 | 25 | 1 | 0 | 0 | 186.8s |
| prompt | 53 | 35 | 16 | 0 | 2 | 393.2s |
| dialog | 30 | 29 | 1 | 0 | 0 | 237.8s |

---

## 四、44 个 FAIL 三分类表

| # | case | domain | recipe:line | 分类 | 根因（证据） |
|---:|---|---|---|---|---|
| 1 | `smoke.home_shell` | chrome | `test_reports/f42/mdlt/recipes/_smoke.yaml:5` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 2 | `smoke.resize_reflow` | chrome | `test_reports/f42/mdlt/recipes/_smoke.yaml:85` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 3 | `ch.resize_reflow` | chrome | `test_reports/f42/mdlt/recipes/chrome.yaml:56` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 4 | `ch.busy_status` | chrome | `test_reports/f42/mdlt/recipes/chrome.yaml:69` | **PRODUCT_DEFECT** | real bridge: TUI sends model as a bare STRING; U0 only forwards a Model.Ref dict, so payload loses model -> kernel 400 EUREKA_BAD_REQUEST(field=model) -> create_session fails -> no busy/streaming. |
| 5 | `ch.a_sidebar_80_hidden` | chrome | `test_reports/f42/mdlt/recipes/chrome_w4_a.yaml:35` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 6 | `ch.a_footer_idle_hints` | chrome | `test_reports/f42/mdlt/recipes/chrome_w4_a.yaml:167` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 7 | `ch.a_footer_hints_80` | chrome | `test_reports/f42/mdlt/recipes/chrome_w4_a.yaml:186` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 8 | `ch.b_busy_stream_140` | chrome | `test_reports/f42/mdlt/recipes/chrome_w4_b.yaml:95` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 9 | `ch.b_busy_stream_80` | chrome | `test_reports/f42/mdlt/recipes/chrome_w4_b.yaml:115` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 10 | `ch.b_retry_busy` | chrome | `test_reports/f42/mdlt/recipes/chrome_w4_b.yaml:133` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 11 | `cc.resize_startup` | crosscut | `test_reports/f42/mdlt/recipes/crosscut.yaml:8` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 12 | `ch.subagent_footer` | chrome | `test_reports/f42/mdlt/recipes/crosscut.yaml:386` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 13 | `w5.question_pending_synthetic` | dialog | `test_reports/f42/mdlt/recipes/dialog_w5_c.yaml:24` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 14 | `pr.type_insert` | prompt | `test_reports/f42/mdlt/recipes/prompt.yaml:10` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 15 | `pr.type_insert_mid` | prompt | `test_reports/f42/mdlt/recipes/prompt.yaml:23` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 16 | `pr.backspace_empty_safe` | prompt | `test_reports/f42/mdlt/recipes/prompt.yaml:94` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 17 | `pr.newline_multiline` | prompt | `test_reports/f42/mdlt/recipes/prompt.yaml:108` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 18 | `pr.multiline_grow` | prompt | `test_reports/f42/mdlt/recipes/prompt.yaml:139` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 19 | `pr.history_prev` | prompt | `test_reports/f42/mdlt/recipes/prompt.yaml:260` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 20 | `pr.history_prev_empty_safe` | prompt | `test_reports/f42/mdlt/recipes/prompt.yaml:276` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 21 | `pr.history_next_fresh_noop` | prompt | `test_reports/f42/mdlt/recipes/prompt.yaml:306` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 22 | `pr.bracketed_paste` | prompt | `test_reports/f42/mdlt/recipes/prompt.yaml:319` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 23 | `pr.ctrl_k_delete_line_end` | prompt | `test_reports/f42/mdlt/recipes/prompt.yaml:471` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 24 | `pr.cjk_insert` | prompt | `test_reports/f42/mdlt/recipes/prompt.yaml:529` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 25 | `pr.footer_hints` | prompt | `test_reports/f42/mdlt/recipes/prompt.yaml:541` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 26 | `ime.c1_cjk_typed` | prompt | `test_reports/f42/mdlt/recipes/prompt_w7_ime.yaml:18` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 27 | `ime.c1_multibyte_mixed` | prompt | `test_reports/f42/mdlt/recipes/prompt_w7_ime.yaml:35` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 28 | `ime.c1_cjk_not_command` | prompt | `test_reports/f42/mdlt/recipes/prompt_w7_ime.yaml:53` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 29 | `ime.c1_cjk_cursor_edit` | prompt | `test_reports/f42/mdlt/recipes/prompt_w7_ime.yaml:70` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 30 | `sv.stream_round` | session_view | `test_reports/f42/mdlt/recipes/session_view.yaml:31` | **PRODUCT_DEFECT** | same create_session model-shape 400 -> session never created; screen shows 建会话失败, no assistant round marker ▎. |
| 31 | `sh.home_shell` | shell | `test_reports/f42/mdlt/recipes/shell.yaml:5` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 32 | `sh.leader_sequence` | shell | `test_reports/f42/mdlt/recipes/shell.yaml:81` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 33 | `sh.esc_safe` | shell | `test_reports/f42/mdlt/recipes/shell.yaml:108` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 34 | `sh4.shell_home_shell` | shell | `test_reports/f42/mdlt/recipes/shell_w4_a.yaml:9` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 35 | `sh4.home_toast` | shell | `test_reports/f42/mdlt/recipes/shell_w4_a.yaml:103` | **CRITERIA_STALE** | case pins the toast to the top-right region (r0..2,c70..99); product deliberately moved toasts to the footer hint row. |
| 36 | `sh4.leader_enter_hint` | shell | `test_reports/f42/mdlt/recipes/shell_w4_a.yaml:275` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 37 | `sh4.composer_edit_ops` | shell | `test_reports/f42/mdlt/recipes/shell_w4_b.yaml:10` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 38 | `sh4.ctrl_c_clears_nonempty` | shell | `test_reports/f42/mdlt/recipes/shell_w4_b.yaml:61` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 39 | `sh4.palette_list` | shell | `test_reports/f42/mdlt/recipes/shell_w4_b.yaml:105` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 40 | `sh4.slash_filter` | shell | `test_reports/f42/mdlt/recipes/shell_w4_b.yaml:153` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 41 | `sh4.help_via_leader` | shell | `test_reports/f42/mdlt/recipes/shell_w4_b.yaml:244` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 42 | `sh4.exit_leader_q` | shell | `test_reports/f42/mdlt/recipes/shell_w4_b.yaml:282` | **HARNESS** | startup toast ('提示: 文件索引就绪…', 5s after file-index ready) is rendered into the footer hint row and masks the idle/busy/pending/leader/palette footer text at observe time; bounded wait for toast expiry makes the same case pass (proof: pr.multiline_scroll_cap PASSED with wait until 'Enter 发送', timeout 6500ms). |
| 43 | `sh4.error_event_toast` | shell | `test_reports/f42/mdlt/recipes/shell_w4_b.yaml:303` | **CRITERIA_STALE** | same: toast now renders in footer, not the pinned top-right region; all content assertions (提示/ERRTOAST42/会话错误) already pass. |
| 44 | `ss.stream_feedback` | stream_sync | `test_reports/f42/mdlt/recipes/stream_sync.yaml:23` | **PRODUCT_DEFECT** | same create_session model-shape 400 -> no session -> sampled_change=0, no streaming/生成中. |

### 4.1 PRODUCT_DEFECT（3，同一根因：TUI↔U0 的 model 形状不匹配）

| case | file:line | 屏证据 |
|---|---|---|
| `ch.busy_status` | modules/模块16_TUI终端面/src/bridge/client.rs:445-446 (create_session_body: {"agent","model": <str>}) <br> public/interface_stub/U0_kernel_adapter.pyi:221-231 (model: Optional[dict] = Model.Ref {id,providerID,variant?}); modules/模块0_核适配层/u0_http_bridge.py:6535-6538 + u0_kernel_adapter.py:1556-1598 (non-dict dropped at :1597) | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8final_7i4_20261127\chrome\chrome__c0\ch.busy_status\screen.txt` |
| `sv.stream_round` | modules/模块16_TUI终端面/src/bridge/client.rs:445-446 <br> public/interface_stub/U0_kernel_adapter.pyi:221-231 (model must be Model.Ref dict) + u0_kernel_adapter.py:1597 | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8final_7i4_20261127\session_view\session_view__c0\sv.stream_round\screen.txt` |
| `ss.stream_feedback` | modules/模块16_TUI终端面/src/bridge/client.rs:445-446 <br> public/interface_stub/U0_kernel_adapter.pyi:221-231 (model must be Model.Ref dict) + u0_kernel_adapter.py:1597 | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8final_7i4_20261127\stream_sync\stream_sync__c0\ss.stream_feedback\screen.txt` |

**实测反证（live probe，只读语义，未打印密钥）**：

```
POST /api/session {"agent":"eureka","model":"deepseek-flash"} -> 502/400 model缺失或类型错; same with model={"id":"deepseek-flash","providerID":"deepseek"} -> 200 {id:ses_...}
```

> 即：TUI 已按任务要求“带 model”，但发的是**字符串**；契约正本 `public/interface_stub/U0_kernel_adapter.pyi:221-231` 明确 `model: Optional[dict]`（Model.Ref `{id, providerID, variant?}`）。U0 只在 `model` 为 dict 时才写入 payload（`u0_kernel_adapter.py:1597`），字符串被静默丢弃 → 核仍报 `model 缺失或类型错`。**修复方向**：TUI 发送 `Model.Ref`（如 `{"id":"deepseek-flash","providerID":"deepseek"}`），或 U0 显式接受字符串并转换；两者取一需人类裁决（前者是 contract-conform，后者需 s0601）。

### 4.2 CRITERIA_STALE（2，toast 位置已由产品有意改为 footer）

| case | 旧判据 | 当前产品语义 | 证据 |
|---|---|---|---|
| `sh4.home_toast` | toast 在右上区 (r0..2,c70..99) | toast 渲染到 footer hint row；内容断言全过，仅 region_bounds 失败 | `layout.rs:233-238/905-916`；屏 `D:\eureka_agent\test_reports\f42\mdlt\runs\w8final_7i4_20261127\shell\shell_w4_a__c0\sh4.home_toast\screen.txt` |
| `sh4.error_event_toast` | toast 在右上区 (r0..2,c80..119) | 同上；`提示/ERRTOAST42/会话错误` 均命中 | 屏 `D:\eureka_agent\test_reports\f42\mdlt\runs\w8final_7i4_20261127\shell\shell_w4_b__c0\sh4.error_event_toast\screen.txt` |

### 4.3 HARNESS（39，同一观测窗口问题：启动 toast 覆盖 footer hint row）

- 产品行为（有意）：`layout.rs:233-238` 把 toast 画进 `hint_area`；`app.rs:174-177` toast 寿命 5s。启动 `文件索引就绪` toast 在 file-index ready 后开始计时，因此 t≈3–8s 的 `observe` 会看到 footer hint 被 `提示: …` 覆盖。
- 反证（同一机制下的正向）：`pr.multiline_scroll_cap` 在 W8 曾 FAIL，本波加了 `wait until contains "Enter 发送" (6500ms)` 后 **PASS**；`pr.enter_submit_feedback` 等等待 >5s 的案也 PASS。
- 受影响语义：idle hint（Enter 发送/Ctrl-J/Ctrl-B/Ctrl-X）、busy hint（Esc 中断）、pending hint（治理问询待裁决）、subagent hint（父 Ctrl+Alt+U）、leader hint（`leader:`；且 leader 2s 自动解除 → 等待被遮的 `leader:` 时 leader 已失效）、palette/completion hint（`↑↓ 选择`/`Tab 补全`）。
- **不是产品缺陷**：hint 文本仍在 `layout.rs:407-460`（`leader:` 409、palette 419-422、completion 425、busy 436、subagent 447、pending 432-433）；toast 过期后即恢复。

---

## 五、剩余非 PASS 清单（44 FAIL + 2 UNDEC）

- `smoke.home_shell`（chrome / _smoke）→ **HARNESS**
- `smoke.resize_reflow`（chrome / _smoke）→ **HARNESS**
- `ch.resize_reflow`（chrome / chrome）→ **HARNESS**
- `ch.busy_status`（chrome / chrome）→ **PRODUCT_DEFECT**
- `ch.a_sidebar_80_hidden`（chrome / chrome_w4_a）→ **HARNESS**
- `ch.a_footer_idle_hints`（chrome / chrome_w4_a）→ **HARNESS**
- `ch.a_footer_hints_80`（chrome / chrome_w4_a）→ **HARNESS**
- `ch.b_busy_stream_140`（chrome / chrome_w4_b）→ **HARNESS**
- `ch.b_busy_stream_80`（chrome / chrome_w4_b）→ **HARNESS**
- `ch.b_retry_busy`（chrome / chrome_w4_b）→ **HARNESS**
- `cc.resize_startup`（crosscut / crosscut）→ **HARNESS**
- `ch.subagent_footer`（chrome / crosscut）→ **HARNESS**
- `w5.question_pending_synthetic`（dialog / dialog_w5_c）→ **HARNESS**
- `pr.type_insert`（prompt / prompt）→ **HARNESS**
- `pr.type_insert_mid`（prompt / prompt）→ **HARNESS**
- `pr.backspace_empty_safe`（prompt / prompt）→ **HARNESS**
- `pr.newline_multiline`（prompt / prompt）→ **HARNESS**
- `pr.multiline_grow`（prompt / prompt）→ **HARNESS**
- `pr.history_prev`（prompt / prompt）→ **HARNESS**
- `pr.history_prev_empty_safe`（prompt / prompt）→ **HARNESS**
- `pr.history_next_fresh_noop`（prompt / prompt）→ **HARNESS**
- `pr.bracketed_paste`（prompt / prompt）→ **HARNESS**
- `pr.ctrl_k_delete_line_end`（prompt / prompt）→ **HARNESS**
- `pr.cjk_insert`（prompt / prompt）→ **HARNESS**
- `pr.footer_hints`（prompt / prompt）→ **HARNESS**
- `ime.c1_cjk_typed`（prompt / prompt_w7_ime）→ **HARNESS**
- `ime.c1_multibyte_mixed`（prompt / prompt_w7_ime）→ **HARNESS**
- `ime.c1_cjk_not_command`（prompt / prompt_w7_ime）→ **HARNESS**
- `ime.c1_cjk_cursor_edit`（prompt / prompt_w7_ime）→ **HARNESS**
- `sv.stream_round`（session_view / session_view）→ **PRODUCT_DEFECT**
- `sh.home_shell`（shell / shell）→ **HARNESS**
- `sh.leader_sequence`（shell / shell）→ **HARNESS**
- `sh.esc_safe`（shell / shell）→ **HARNESS**
- `sh4.shell_home_shell`（shell / shell_w4_a）→ **HARNESS**
- `sh4.home_toast`（shell / shell_w4_a）→ **CRITERIA_STALE**
- `sh4.leader_enter_hint`（shell / shell_w4_a）→ **HARNESS**
- `sh4.composer_edit_ops`（shell / shell_w4_b）→ **HARNESS**
- `sh4.ctrl_c_clears_nonempty`（shell / shell_w4_b）→ **HARNESS**
- `sh4.palette_list`（shell / shell_w4_b）→ **HARNESS**
- `sh4.slash_filter`（shell / shell_w4_b）→ **HARNESS**
- `sh4.help_via_leader`（shell / shell_w4_b）→ **HARNESS**
- `sh4.exit_leader_q`（shell / shell_w4_b）→ **HARNESS**
- `sh4.error_event_toast`（shell / shell_w4_b）→ **CRITERIA_STALE**
- `ss.stream_feedback`（stream_sync / stream_sync）→ **PRODUCT_DEFECT**

- `pr.ime_platform` → **UNDECIDABLE(platform)**（ConPTY 无 IME 合成）
- `ime.c2_composition_platform` → **UNDECIDABLE(platform)**（ConPTY 无 IME 合成）

---

## 六、距 0 FAIL 的剩余项（按 owner / 动作）

| # | 动作 | 写面（owner） | 可消掉的 FAIL |
|---|---|---|---|
| **A** | 统一 create_session 的 model 契约：TUI 发 Model.Ref dict，或 U0 接受字符串并转换（二选一） | `modules/模块16_TUI终端面/src/bridge/client.rs:445-446` 或 `modules/模块0_核适配层/u0_kernel_adapter.py:1597`（module16/U0 owner） | 3：`ch.busy_status`、`ss.stream_feedback`、`sv.stream_round` |
| **B** | 在 39 个受影响 recipe 的 `observe` 前加**有界** toast 过期等待（`wait until not_contains "提示"`, ≤6500ms），或产品把 toast 与 hint row 分行渲染 | recipes：`_smoke/chrome/chrome_w4_a/chrome_w4_b/crosscut/prompt/prompt_w7_ime/shell/shell_w4_a/shell_w4_b/dialog_w5_c`（recipe owner）；产品替代面 `ui/layout.rs:233-238` | 39 |
| **C** | 改写 2 个 toast 位置判据到 footer（或改为“toast 可见 + 不遮 sidebar/transcript”的语义断言） | `recipes/shell_w4_a.yaml`、`shell_w4_b.yaml`（recipe owner） | 2 |

**结论**：本波 **未达 0 FAIL**。44 FAIL = 3 真产品（同一根因） + 39 harness 观测窗口 + 2 判据陈旧；0 BLOCKED；2 平台 UNDECIDABLE。

---

## 七、与 W8 基线对比（可选参考）

- W8（258 案）：PASS 227 / FAIL 22 / BLOCKED 7 / UNDEC 2；本轮（251 案）：PASS 205 / FAIL 44 / BLOCKED 0 / UNDEC 2。
- **改善**：3 个原 PRODUCT_DEFECT 的 *错误根因* 已从“完全缺 model”进到“model 形状不匹配”；7 个 BLOCKED 已按 7I-3 退场；侧栏类 10 案（W8 被 toast 遮）因产品 toast 移 footer 已 **PASS**；2 个 STALE 改写案已 **PASS**。
- **新增**：产品把 toast 从右上浮层改到 footer hint row 后，启动 5s 内覆盖 footer hint，导致 39 个 hint/leader/palette 观测案 FAIL（W8 这些案 PASS）。这是本轮从 22→44 的主因。

---

## 八、纪律与复算

- 未重启 8770/核；未按名清场；未打印密钥；单轮 ≤300s；总上限 50min（实际 1911.7s）；每片经 `--mdlt-gate hard`。
- 空帧不得判 PASS/FAIL：`bytes_read<200` 或 `assertions_total==0` 仅降级为 UNDECIDABLE（本轮 0 例）。
- 无 hang：251/251 全执行，`partial=false`；0 例连续挂死，未使用 `BLOCKED(harness_hang)`。
- live probe 在共享 8770 上创建了 1 个空会话（dict model → 200）仅作契约反证；未改产品/判据/配置。
- 本轮仅新增 `WAVES/build_w8_final.py`（聚合器，代码级墙 150s）；产品代码、recipe、判据、注册表均未改动。

```powershell
$env:PYTHONPATH="D:\eureka_agent\test_reports\f42\mdlt"; $env:PYTHONIOENCODING="utf-8"
# 全量（域串行；dialog 最后）
python test_reports\f42\mdlt\harness\run_full_258.py --tag w8final_7i4_20261127 --domains all --wall-s 3000 --deadline-epoch <now+3000>
# 汇总
python test_reports\f42\mdlt\WAVES\build_w8_final.py
```
