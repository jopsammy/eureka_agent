# R3 最终独立复核

> 复核者：叶（独立复核，不改被审代码）。时间 2026-11-30。成本：约 30 分钟 / ~40 工具调用。
> 依据：只读代码 + 亲自跑回归 + 自测活体桥。

## 0. 裁决

**FIXED？否（有条件）。** 阻断 **1** 项（契约漂移），非阻断应修 **1** 项（reclaim 附件泄漏），残余风险 2 项。回归全绿。

最严重 3 条：
1. **[阻断·契约漂移]** X2：`modules/模块8_IDE协同面/src/types.ts:133` 的 `IdePanelPanelTraceEvent.kind` 已扩 8 值，但 `public/schema/ide_panel/types.schema.json` 的 `PanelTraceEvent.kind.enum` 仍为 4 值 `["edit","write","bash","fs"]`。契约测试 `idePanelContract.test.ts` 仅覆盖 `write`/`bash` 样例，**不会**触红 → 静默漂移。须走 s0601 MINOR 升级 schema（+grep/glob/webfetch/websearch），或回退 TS 至 4 值。
2. **[非阻断·应修]** W1d：`execution.py:2605-2613` lease-reclaim 路径清 `sess.pending` 但**未清 `sess.pending_attachments`**（`_finish_turn:2308`/`_terminate_locked:2360` 都清了，唯 reclaim 漏）。reclaim 后 state=idle，下个 turn 经 `_merge_pending_attachments:1708` 会把陈旧附件并入新 user 消息。
3. **[残余]** `builtin_tools.py:661-665`：`EUREKA_RUNTIME_PORTS_FILE` 盲信 env 文件、无归属校验 → 若指向他实例文件可串桥（隔离实例 env 被剥离，仅影响非隔离场景）。

## 1. A–J 逐项

**A. X4 解析。** 共享核（truth DB 全局、非 `dev-N`）**不会**被误判到 8770+N：`derived` 分支 `return 8770+offset` 仅在 `offset is not None` 时触发，而 offset 只由 `_INSTANCE_DEV_RE=instances[\\/]dev-(\d+)` 命中产生（builtin_tools.py:689-690）。共享 DB 路径不含 `instances/dev-N` → offset=None → 落 default 8770（正确）。`EUREKA_RUNTIME_PORTS_FILE` 指向他实例文件**可能串桥**（661-665 无归属校验）——残余，隔离实例已剥该 env。

**B. W1d 生命周期。** `_finish_turn`(2308) 与 `_terminate_locked`(2360) 均清 `pending_attachments`；`_ensure_turn_terminal`(1603) 兜底走 `_terminate_locked`，故 completed/failed/interrupted/safety-valve 全覆盖。**缺口 = reclaim 路径 2605-2613**（清 `pending` 不清 `pending_attachments`），见裁决 #2。跨会话不泄漏（每 SessionState 独立 list；测试 `test_attachment_isolated_per_session_and_cleared_on_terminal` 覆盖）。并发/取消的早退（1706/1714/1720/1739/1757）均在 halt→terminal 之后，已被 `_terminate_locked` 清。

**C. W1d multipart。** 文件名 `"`/`\r`/`\n` 已替换为 `_`（2881），无 CRLF/引号注入；`resolved.name` 为 basename 无路径分隔。非 ASCII 以 UTF-8 原始字节入 header（未按 RFC7578 百分号编码）——桥侧 `_handle_files_upload`(u0_http_bridge.py:7846) **原始 body 直转**不解析，本地不炸；仅末端严格解析器有理论兼容风险。边界 = `----eureka`+128bit 随机 hex，与文件内容碰撞概率可忽略但**未做显式检测**。结论：结构合法。

**D. W1d 权限。** `attach_file` 复用读矩阵：`_resolve_in_root`(745, resolve+根边界) + `_read_allowed`(762)。`public/../secret` 解析为根内 `<root>/secret`：Geass 拒（非 public/ 前缀）、Homura 拒（非锚点）、general/eureka 允许（与 read 一致）。出仓 `public/../../x` 被 `_resolve_in_root` 拒。与 read 权限语义一致，通过。

**E. X1。** `/prompt` 经 `_validate_attachments`(678)→400(details:{type,param,code})；`/prompt_async` 经 `_opencode_prompt_payload` 原样透传→execution `_canonical_attachments`(174)→400(details:{field})。**两路径都是 400**，仅 details 形状不同——可接受，属轻微不一致（非阻断）。测试覆盖 `test_prompt_rejects_invalid_attachments` / `test_prompt_async_rejects_invalid_attachments`。

**F. X2。** **不一致**（见裁决 #1）：schema 4 值 vs TS 8 值。`tsc --noEmit` RC=0（0 error）。

**G. X3。** `sanitize_tool_param`(transcript.rs:1451) 折叠 `\r\n\t`→空格、丢弃 `<0x20` 与 `\x7f`；`tool_param_summary` 在 **plain(738)** 与 **styled(1293)** 两路径均调用。截断 `truncate_chars`(1501) 按 `.chars()`（CJK 安全）。通过。

**H. G4。** `EurekaConfigSettings.tsx:599` `upload: (opts)=>window.api.eurekaFiles.upload(opts)` 真实调用 preload(1225→IPC `eureka-files-upload`)。renderer 状态仅存 filePath/name/fileId/status/error，**不读文件内容、无密钥**；内容由主进程 `EurekaFilesService` 从磁盘读。i18n `settings.eureka.files.upload*` 在 en-us/zh-cn 存在。通过。

**I. C1。** JSON 合法（version 1.1.1）。`tool_whitelist.allowed` 13 项与 `ALLOWED_TOOL_NAMES`(builtin_tools.py:79-80) **逐项同序一致**。`denied=["public/ 写入（非 Geass）","任意未登记工具名"]` 均成立（write 824-833 / dispatch 3045），不再含已不成立项。`bash_is_open_shell=true`、`tool_loop_bound=DEFAULT_MAX_TOOL_ROUNDS=None`(execution.py:158)、`default_model=deepseek-flash`(model_runner.py:41) 均与实现一致。通过。

**J. 桥重载。** 8770 现 PID **39292**；`GET /healthz` 200，含新构标志 `data.bridgeCounters.files={uploads,upload_failures,lists:4,deletes,upstream_errors}`；`GET /api/files?limit=1` **200**（非 404，返回真实 file-api 列表）。共享核 23336（PID 13388，reachable）、cherry 5173（PID 28160，200）**均在，未误伤**。通过。

## 2. 真实测试数字

- `pytest session/test_attach_file.py test_attachments.py test_web_tools.py test_search_tools.py -q` → **123 passed in 11.79s**
- `pytest 模块0/test_search_tool_frames.py test_bridge_files.py -q` → **30 passed in 1.89s**
- 模块8 `tsc --noEmit -p tsconfig.json` → **RC 0（0 error）**
- 模块16 TUI `cargo test` → **399 passed, 1 ignored, 0 failed (3.06s)**

## 3. 需修复清单

| 位置 | 问题 | 复现 | 建议 | 阻断 |
|---|---|---|---|---|
| `public/schema/ide_panel/types.schema.json:133` + `模块8/src/types.ts:133` | kind enum 4 vs 8 漂移，契约测试未覆盖新值而静默通过 | 用 ajv 校验 `{kind:'grep',...}` 于 PanelTraceEvent → schema 拒绝 | 走 s0601 MINOR 升级 enum 至 8 值（并补 contract test 新 kind 样例）；或回退 TS 至 4 值 | **是** |
| `session/execution.py:2605-2613` | reclaim 路径未清 `pending_attachments`，陈旧附件泄漏至下 turn | lease-reclaim 后同会话发新 prompt，`_merge_pending_attachments` 并入旧 file_id | 在 2612 `sess.pending.clear()` 旁加 `sess.pending_attachments.clear()` | 否（应修） |
| `session/builtin_tools.py:661-665` | `EUREKA_RUNTIME_PORTS_FILE` 无归属校验，可串桥 | env 指向他实例 runtime_ports 文件 → 用其 bridge 口 | 校验文件归属本实例（或与 TRUTH_DB offset 交叉核对） | 否（残余） |
| `session/builtin_tools.py:2881` | multipart 文件名非 ASCII 未百分号编码；边界未查重 | 传中文名文件 → 原始 UTF-8 header | 如需 RFC7578 严格，用 `filename*=UTF-8''…` | 否（残余） |

## 4. 通过项

X4 共享核不误路由 / dev-N 正确派生（含 default 8770 与 8777/9547 用例）；W1d 权限复用读矩阵、路径越界拦截、completed/failed/interrupt 清附件、跨会话隔离；W1d multipart 字段顺序与 Content-Length；X1 双路径 400 + 透传；X3 双路径净化 + 按 chars 截断；G4 真实上传调用且无内容/密钥入 renderer；C1 JSON 合法且白名单/默认模型/轮次口径与实现逐项一致；桥 8770 新构 files 计数块与 /api/files 200、共享核/前端未误伤；回归全绿（123+30+tsc0+cargo399）。
