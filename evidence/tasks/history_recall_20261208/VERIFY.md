# VERIFY — 历史消息召回渲染修复（独立验证叶）

- 支线：`history_recall_20261208`
- 日期：2026-12-08（验证断面 15:53–16:0x）
- 角色：**独立验证叶**（不采信实现者自述；以源码 / 真实 DB / 真实运行栈只读 / 测试复跑为准）
- 约束遵守：未改任何产品代码 / 测试 / 变更文档 / current-note；未重启 / 未杀共享核桥；未 git。
- 证据落点：本目录（`verify_A_realdata.*` / `verify_B_live.*` / `verify_D_redgreen.json` / `verify_E_audit.json` + 探针脚本）。

> 判定值：`PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE`（不压扁）。运行栈只读；DB 以 `mode=ro + PRAGMA query_only=1` 打开（写拒绝已实测）。

---

## 0. 结论速览

| 项 | 判定 | 一句话 |
|---|---|---|
| A 真实数据机制复现（旧 vs 新） | **PASS** | 4 个真实会话（含 root+child）：旧逻辑 user 文本 **0**（全空泡）；新函数 user 文本 **100%**；assistant tool/reasoning 与旧逐字一致（未破坏）。 |
| B 真实运行栈只读（kernel 23336 / bridge 8770） | **PASS** | root+child：user 有 text 比例 100%；tool/reasoning 计数与 truth DB 对拍一致；kernel `next_cursor=null`（类型 NoneType/str 合法）；live 返回 **readmodel 形态**（含 tool/reasoning），证明 H2 已生效。 |
| C 测试复跑 | **PASS** | 7 个套件全绿：9 + 84(+14 subtests) + 4 + 5 + 21 + 21 + 22；0 failed。 |
| D 红先证敏感性 | **PASS** | pre-F1 行为下测试断言 RED；现函数 GREEN（两跑制成立）。 |
| E 回归 / 写面 / 部署 | **PASS（附注）** | modules 内仅 4 个声称文件在修复窗变更；protected 面（public/.eureka/rules/AGENTS/current-note）未在窗内变更；kernel/bridge 启动时间均晚于对应源 mtime（部署生效）。cherry src 有 6 文件在窗内变更，但归属**另一条终止按钮支线**（非本次）。 |
| F 残余三值 | 见 §6 | 50ms 节流窗 / raw-replay 兜底缺 tool-reasoning / >200 分页（单元绿·实机未触发）/ TUI（代码兼容·未实机）/ UI 实机点击需 Cherry 启动。 |

**核心结论**：**可宣称「桥/核读面（历史消息召回）已修复并部署」**（A/B/C/D/E 支撑，部署时效已核）。**UI 实机点击仍未做**（只读约束下不启动 Cherry dev 栈），且 §6 残余需实机/后续闭合。

---

## 1. 环境事实（只读）

| 事实 | 值 | 取法 |
|---|---|---|
| 当前时间 | 2026-12-08 15:53:55 起 | `Get-Date` |
| kernel | pid **26020**，start **15:48:37**，port 23336，role executor，ready=true | `GET /healthz` + psutil |
| kernel shard | pid **25260**，start 15:48:37 | psutil |
| bridge | pid **21524**，start **15:48:50**，port 8770，kernelChannel=up，kernelBaseUrl=127.0.0.1:23336 | `GET /healthz` + psutil |
| b7 sidecar | pid 32732，start 15:48:51 | psutil |
| truth DB | `modules/模块i_EurekaProkaryon/data/truth_eureka.db`（mode=ro；`write_rejected=true, code=READMODEL_READONLY_VIOLATION`） | `ReadModelQuery.readonly_proof()` |

部署生效判据：`kernel.start(15:48:37) ≥ router.py mtime(15:46:08)`；`bridge.start(15:48:50) ≥ u0_kernel_adapter.py mtime(15:43:50)` ⇒ **两进程均加载修复后源码**（Python 启动后编译，源 mtime 早于启动）。

---

## 2. A —— 真实数据机制复现（独立）

脚本：`verify_A_realdata.py`（只读 `ReadModelQuery.list_messages` 取真实 `rm_message/rm_part`，喂给真实 `_normalize_prokaryon_message`+`_project_message`）。
- **旧逻辑** = 不读消息级 `content`（移除 `item.content` 后调用现函数；等价 pre-F1，F1 合成块失效，其余逐字一致）。
- **新逻辑** = 现函数。

产物：`verify_A_realdata.json`。关键结果：

| 会话 | 消息数 | user 总数 | user 有 content | **旧→有文本** | **新→有文本** | 旧空块 | 新空块 | assistant tool(新/旧) | reasoning(新/旧) |
|---|---|---|---|---|---|---|---|---|---|
| `ses_4vqws…` (root) | 62 | 3 | 3 | **0** | **3** | 3 | 0 | 80/80 | 44/44 |
| `ses_stoj5…` | 67 | 12 | 12 | **0** | **12** | 12 | 0 | 65/65 | 55/55 |
| `ses_z6uxz5…` | 134 | 42 | 42 | **0** | **42** | 42 | 0 | 92/92 | 0/0 |
| `ses_k5vb…` (child) | 26 | 1 | 1 | **0** | **1** | 1 | 0 | 41/41 | 19/19 |

- 判据：`RED_old_logic_produces_empty_user=true`、`GREEN_new_function_all_user_text=true`、`assistant_tool_preserved=true`、`assistant_reasoning_preserved=true`。
- 说明：`ses_z6uxz5…` reasoning=0 是**数据事实**（该会话 rm_part 无 reasoning 类型），非缺陷；new==old 仍成立。

**判定：PASS**（旧→0 空块 / 新→文本齐全；assistant tool/reasoning 不被破坏）。

---

## 3. B —— 真实运行栈只读（root + child）

脚本：`verify_B_live.py`（urllib GET，只读；不重启/不杀）。产物：`verify_B_live.json`。

| 会话 | 源 | 消息总数 | user(有文本) | text parts | tool parts | reasoning | next_cursor |
|---|---|---|---|---|---|---|---|
| root `ses_4vqws…` | kernel `GET /session/{sid}/message?after_seq=-1&limit=200` | 62 | **3 / 3** | 21 | **159**（=tool_call 80+tool_result 79） | **44** | `null` (NoneType) |
| root | bridge `GET /api/session/{sid}/message` | 62 | **3 / 3** | 21 | 80（call+result 合并为 1 tool/调用） | 44 | — |
| root | truth DB | rm_message 62（user3/asst59） | — | rm_text 18(+3 合成=21) | rm_tool_call 80 + rm_tool_result 79 | rm_reasoning 44 | null |
| child `ses_k5vb…` | kernel | 26 | **1 / 1** | 13 | **82**（41+41） | **19** | `null` |
| child | bridge | 26 | **1 / 1** | 13 | 41（合并） | 19 | — |
| child | truth DB | rm_message 26（user1/asst25） | — | rm_text 12(+1 合成=13) | 41+41 | 19 | null |

- kernel 返回形态为 **readmodel 原生 `{session_id, messages[], next_cursor}`**，user 消息 `parts` 首条为 `prt_content_<seq>` 合成 text（例 root msg0：`part_id=prt_content_1`，`data.text` = 原 content），**证明 H2（readmodel 优先 + user content 补齐 + next_cursor 归一）在运行期生效**。
- kernel tool/reasoning 计数与 truth `rm_part` **逐项对拍一致**；bridge tool 计数为合并后口径（call+result→1），非缺陷。
- `next_cursor` 类型：实机 `null`（合法；分页时返回 str，见 D/C 单测）。

**判定：PASS**（root+child 均：user 文本 100%、tool/reasoning 在、计数对拍一致、next_cursor 合法）。

---

## 4. C —— 测试复跑

| 命令（workdir=D:\eureka_agent） | 结果 |
|---|---|
| `python -m pytest modules/模块0_核适配层/test_20261208_history_user_content_recall.py -q` | **9 passed** in 0.63s |
| `python -m pytest modules/模块0_核适配层/test_u0.py -q` | **84 passed, 14 subtests passed** in 2.47s |
| `python -m pytest modules/模块i_EurekaProkaryon/session/test_20261208_history_readmodel_priority.py -q` | **4 passed** in 0.44s |
| `python -m pytest modules/模块i_EurekaProkaryon/session/test_f702_rootfix_durable_read.py -q` | **5 passed** in 0.40s |
| `python -m pytest modules/模块i_EurekaProkaryon/session/test_compat_opencode.py -q` | **21 passed** in 0.97s |
| `python -m pytest modules/模块i_EurekaProkaryon/session/test_execution.py -q` | **21 passed** in 3.52s |
| `python -m pytest modules/模块i_EurekaProkaryon/readmodel/test_readmodel.py -q` | **22 passed** in 4.92s |

**0 failed / 0 error**；无失败项，故「本次引入 vs 预存在」判据 N/A。**判定：PASS**。

---

## 5. D —— 红先证敏感性抽查（不改产品文件）

脚本：`verify_D_redgreen.py`（把「pre-F1 行为」= 移除 content 后走现函数，等价 F1 合成块注释；对测试文件的两条核心断言做两跑）。产物：`verify_D_redgreen.json`。

| 断言 | RED（pre-F1） | GREEN（现函数） | 敏感 |
|---|---|---|---|
| `user_content_fallback`（user parts=[] + content → text） | **FAIL**（texts=[]） | **PASS**（["历史用户消息"]） | ✅ |
| `assistant_content_fallback_appended`（无 text part + content → 末尾追加） | **FAIL**（无 text） | **PASS**（末位 text="助手历史回复"） | ✅ |

另有 A 的真实数据两跑（旧→空 / 新→全）作第二重敏感性证据。**判定：PASS**（测试对缺陷敏感、非恒真）。

---

## 6. E —— 回归 / 写面 / 部署审计

脚本：`verify_E_audit.py`、`verify_E2_cherry.py`。产物：`verify_E_audit.json`。

**modules 内修复窗（≥15:30）变更文件（仅 4 个，全部为声称文件）**：

| mtime | 文件 |
|---|---|
| 15:43:27 | `modules/模块0_核适配层/test_20261208_history_user_content_recall.py` |
| 15:43:50 | `modules/模块0_核适配层/u0_kernel_adapter.py` |
| 15:46:08 | `modules/模块i_EurekaProkaryon/session/router.py` |
| 15:46:32 | `modules/模块i_EurekaProkaryon/session/test_20261208_history_readmodel_priority.py` |

**protected 面（未在修复窗变更）**：`AGENTS.md` 12-04 16:24、`README.md` 12-04 16:24、`public/` 11-26、`.eureka/rules` 11-04、`.trae/rules` 10-16、`current-note.md` **12-08 15:00:35（早于修复窗 15:43）**。

**部署**：`kernel_after_router_mtime=true`、`bridge_after_adapter_mtime=true`（见 §1）。

**变更档**：`20261208_模块0_历史消息用户内容召回修复.md`、`20261208_模块i_历史读取统一读模型.md` 均存在、frontmatter 完整、`related_files` 与声称文件一致。

> **附注（诚实边界）**：cherry src 在窗内有 6 文件变更（`EurekaAgentService.stopPendingRetry.test.ts` / `EurekaAgentService.ts` / `sessionStreamIpc.ts` @15:33–15:34；`AgentSessionInputbar.tsx` + 2 测试 @15:53–15:57）。经文件名与同窗变更档 `20261208_模块0_终止按钮幂等修复方案.md` 判定，这些属**另一条终止按钮支线**，**不属于本历史召回修复**；本修复未改 cherry。此点登记以免「全局 cherry 未动」被误读为绝对。

**判定：PASS（附注）**。

---

## 7. F —— 残余三值

| 残余 | 判定 | 说明 / 证据 |
|---|---|---|
| in-flight 50ms readmodel 节流窗 | **UNDECIDABLE（低危，已登记）** | `router.py:347-348` `EUREKA_ROUTER_READMODEL_CATCHUP_MS=50`；刚发消息在 <50ms 内可能尚未投影，若 readmodel **非空但缺最新一条**，H2 会返回历史而非「历史+最新」（空则回退 shard 已缓解）。用户可见性未实机观测。 |
| raw-replay 仍缺 tool/reasoning | **残余（已登记）** | `router.py:1877-1912` 兜底重放仅处理 `message.user` + `part.text.delta`；仅在 readmodel 不可用（初始化失败/关闭）时触发。 |
| >200 会话分页 | **单元 PASS / 实机 UNDECIDABLE** | `_HISTORY_PAGE_LIMIT=200`、`_HISTORY_MAX_PAGES=25`；`test_fetch_messages_paginates_strict`/`_str_cursor` 绿。当前数据 max=134（无 >200 会话），实机未触发。 |
| TUI 是否受 H2 影响 | **代码兼容 / 实机 UNDECIDABLE** | `模块16/src/bridge/client.rs`：`parse_history_page` 同时解析 native `{data:{messages,next_cursor}}` 与 legacy 数组；`cursor_string` 接受 int/str（测试 `next_cursor:42 → "42"`）；`parse_native_page` 处理 text/reasoning/tool_call/tool 并合并 tool_result。H2 输出兼容且受益；未做 TUI 实机活测。 |
| UI 实机点击（Cherry） | **未进入 / BLOCKED（本叶只读约束）** | 当前仅 kernel+bridge 在跑，未启动 Cherry dev 栈；「点击会话看渲染」需 Cherry 启动后人类/活测执行。 |

---

## 8. 反例 / 未发现项

- 未发现「新逻辑破坏 assistant tool/reasoning」的反例（4 会话 new==old）。
- 未发现计数对拍矛盾（kernel↔truth 一致；bridge tool 为合并口径，解释一致）。
- `ses_z6uxz5…` reasoning=0 属数据事实，非缺陷。
- 唯一需注意：bridge `tool_parts` 与 kernel `tool_parts` 数值不同（80 vs 159）——为 bridge 把 tool_call+tool_result 合并为 1 个 tool 的既定口径，非丢数据（truth 侧 80+79 全在）。

---

## 9. 可复算命令

```powershell
python D:\eureka_agent\test_reports\history_recall_20261208\verify_A_realdata.py
python D:\eureka_agent\test_reports\history_recall_20261208\verify_B_live.py
python D:\eureka_agent\test_reports\history_recall_20261208\verify_D_redgreen.py
python D:\eureka_agent\test_reports\history_recall_20261208\verify_E_audit.py
python D:\eureka_agent\test_reports\history_recall_20261208\verify_E2_cherry.py
# 测试见 §4
```

源码锚点：`u0_kernel_adapter.py:2271-2287`（F1 合成）/`:2307-2369`（F2 分页）/`:2372-2396`（strict 分派）；`router.py:1796-1830`（H2 readmodel 优先）/`:1832-1875`（归一化 helper）；`readmodel/query.py:207-251`（rm 读取形态）。
