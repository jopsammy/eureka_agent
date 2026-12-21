# f28-C6 · 跨层幂等贯通（wp5_idempotency，2026-11-04）

> **叶**：f28「全量补干净」批 C6（跨层幂等贯通）。批次变更档 = `.trae/documents/20261104_模块0_f28全量补干净.md`。
> **边界**：只写 `modules/模块0_核适配层/` 的 3 个生产文件 + 2 个测试 + 本证据目录；**未写** `public/`、`opencode/`、cherry、模块3；**未重启**共享核 4096（pid 25096）/ 共享桥 8770（pid 23848）。
> **不自宣 f28 闭合、不代人类签收**；本目录 `SUMMARY.md` / `capture.py` / `pytest.txt` / `red_first.txt` 是 **2026-11-02 旧 WP5 线索**，不属本叶产出，未改动。

## 一、三值结论（本叶范围）

| 判据 | 三值 | 依据 |
|---|---|---|
| **缺陷 1** 账本失效边（删除后仍回放已删 child） | **已闭合（本叶机器面 + 私有桥实机）** | tombstone + 回放前存活校验 + `session.delete` 失效；单测新增（tombstone / 边界 / liveness / S9）+ 通道 B live 3 段 fork 全绿 |
| **缺陷 2** 跨层重复触发（revert / compact） | **已闭合（本叶机器面 + 私有桥实机；compact 顺序重复）** | compact 内容边界键 + `dedupe=True`；同边界两次 → 核 message 仅 1 条 compaction；revert 同 target 两次 → `revert.messageID` 一致 |
| **C6 整体** | **未闭合（新码 live PASS；8770 部署面仍旧码；O3 残余；跨进程 in-flight 残余）** | 8770 进程启动早于本叶改动（见 §七），未重启；O3 见 §八-1；跨进程 in-flight 见 §八-2 |

## 二、改动清单

| 文件 | 变更 | pre → post SHA256 |
|---|---|---|
| `u0_capability_ledger.py` | `LEDGER_CREATIVE_CAPABILITIES`（S9 重命名，避免与模块3 同名常量混同）、`REPLAYABLE_CAPABILITIES`（fork/branch/compact）、`resource_ids` 记录、`row_resource_ids`、`invalidate`/`invalidate_session`（append-only tombstone）、`_load` 识别 tombstone（旧账本兼容）、`active_rows` | `59FADEDC…2A80` → `6D4CB66C…F53F` |
| `u0_http_bridge.py` | `compact_boundary_targets`（排除 compaction 消息的稳定指纹）、`_fetch_compact_boundary_targets`、`_replay_is_alive` / `_probe_session_alive`、同 key in-flight 锁；`_forward_kernel` 回放前存活校验 + tombstone 后重执行 + 删除后 `invalidate_session`；`compact` 传边界 targets 且 `dedupe=True` | `00B96B79…B5EF` → `52E1A2E3…BA89` |
| `u0_session_capability_bridge.py` | `build_request(..., targets=)` 显式键目标覆盖（compact 内容边界键）；缺省仍为旧 `"session"`（12 能力集合不变） | `5D0B826B…D357` → `EE2F3255…0D3E` |
| `test_f28_capability_ledger.py` | 新增 `TestLedgerTombstone`（加载/回放拒绝、旧账本兼容、delete 按 resource 失效、复活、resource_ids 衍生、red-first）+ S9 常量断言（子集/compact/regenerate/无同名常量） | `A793B661…6463` → `2CF414B5…17A6` |
| `test_f28_cross_layer_idempotency.py` | 新增 compact 边界键、liveness 门、真实 `_forward_kernel` 回放/失效/删除 tombstone、red-first | `FD28C4CD…2398` → `C53E946C…ECD9` |

- `pre/` = 3 个生产文件改前**字节备份**；`post_manifest.json` + `diff.patch`（复算：`python test_reports/f28/wp5_idempotency/make_diff.py`）。
- 测试文件仅有改前哈希（未做字节备份），已在 manifest 注明。
- S9 复跑输出：`pytest_green_r2.txt` / `pytest_red_first_r2.txt`（原始 `pytest_green.txt` / `pytest_red_first.txt` 保留不覆盖）。

## 三、缺陷 1：账本失效边

**实现**

1. `session.delete` 成功（核 2xx）后 → `_cap_ledger.invalidate_session(sid)`：按 `session_id` / `resource_ids`（fork 响应里的 child id）失效**所有引用行**，每行追加一条 `{"key":..., "invalidated": true}` tombstone。
2. fork/branch 回放前 → `_replay_is_alive`：对 row 的每个 session 型 resource 调核 `GET /session/:id`（`not_found_ok=True`）。404/探活异常 → `invalidate(key)` 后**重新执行**（不返回悬空 id）。
3. `_load` 顺序应用：record → 活跃；tombstone → 移出；同 key 再 record → 复活。**旧账本无 tombstone 行 = 活跃**（向后兼容）。
4. 账本模块本身不直连核（liveness 在 U0 桥）；`row_resource_ids` 对旧行从 response 的 `id` 字段衍生（深度 3，仅 `id`，不误收 parentID）。

**验证**：新增单测覆盖「tombstone 重载后仍生效 / 旧账本兼容 / delete 按 resource 失效且不连带无关 key / 失效后重记录复活 / 旧行 resource 衍生 / red-first」；通道 B live 见 §五（内核直删 → 新 child；桥删除 → 新 child）。

### 3.1 S9（GN-004 T3）：`CREATIVE_CAPABILITIES` 同名双定义修复

- 模块0 常量重命名为 **`LEDGER_CREATIVE_CAPABILITIES`**（`{fork,branch}`），注释明确「与模块3 `capability_keys.CREATIVE_CAPABILITIES`（`{fork,branch,regenerate}`）语义不同；本集合仅账本回放/失效判定用」。
- `is_creative()` 与模块内引用同步改为新常量；`REPLAYABLE_CAPABILITIES` 不变。
- 新增断言：`LEDGER_CREATIVE_CAPABILITIES ⊆ REPLAYABLE_CAPABILITIES`、`compact ∈ REPLAYABLE`、`compact ∉ LEDGER_CREATIVE_CAPABILITIES`、`regenerate ∈ 模块3 CREATIVE` 但 `∉ 模块0`、且模块0 `hasattr(..., "CREATIVE_CAPABILITIES") == False`（同名常量不得再现，I5）。
- 运行输出：`pytest_green_r2.txt` / `pytest_red_first_r2.txt`。

## 四、缺陷 2：跨层重复触发端到端幂等

**compact 内容边界键**

- target = `content-<非 compaction 消息数>-<sha1(非 compaction 消息 id 序列)[:16]>`。
- 排除：`info.type == "compaction"`（v2）、含 `part.type == "compaction"` 的消息（v1 compaction user）、`role=assistant && summary=true`（v1 summary 助手）。
- 压缩追加 compaction 消息 / summary 助手 → 排除后边界**不变** → 同 key → 账本回放 `true`（不发核请求）；
- 会话新增普通消息 → 指纹变化 → 允许再次压缩。
- `compact` 纳入 `REPLAYABLE_CAPABILITIES`，`_handle_session_summarize` 走 `_forward_capability(..., targets=边界, dedupe=True)`。

**revert**：同 target 重复由核语义收敛（桥不做回放，避免状态类回放陈旧）；live 验证两次 `revert.messageID` 一致、unrevert 后清空。

**in-flight**：同 key 加进程内 `threading.Lock`（单进程互斥）；**跨进程 in-flight 仍为残余**（见 §八）。

## 五、通道 A：机械化测试（计数 + 红先证）

```text
# 首轮（S9 之前，保留原始）
pytest_green.txt
  5 files: 63 passed, 8 skipped, 67 subtests passed in 0.71s   (exit 0)
pytest_u0_http_bridge.txt
  68 passed, 3 failed (TestBridgeEc7AskGate，已知共享 submission 账本污染，非本叶)
pytest_u0_http_bridge_excluding_ec7.txt
  65 passed, 6 deselected
pytest_red_first.txt（F28_CLEAN_RED=1 / F28_WP5_RED_FIRST=1 / F28_ROUTE_RED=1，-k red_first）
  7 failed（期望 AssertionError），40 deselected

# S9 复跑（r2，3 个指定文件）
pytest_green_r2.txt
  43 passed, 7 skipped, 32 subtests passed in 0.40s   (exit 0)
pytest_red_first_r2.txt（同 3 个环境开关，-k red_first）
  7 failed（期望 AssertionError），43 deselected
```

> 红先证两跑制：RED = 反事实断言（期望 AssertionError，exit 1）；GREEN = 正向断言（exit 0）。二者同时成立。S9 新增的常量断言随绿跑通过；红先用例集合不变（7 条，含本叶新增 `test_red_first_tombstone_not_applied` / `test_red_first_boundary_unstable`）。

> 红先证两跑制：RED = 反事实断言（期望 AssertionError，exit 1）；GREEN = 正向断言（exit 0）。二者同时成立。

## 六、通道 B：私有桥 28770 → 共享核 4096（live 四值）

- **verdict = PASS**（`live_28770.json`，elapsed 19.6s，单案 ≤5min；资源 10046 → 9153 MB，>6144 门）。
- 私有桥 = 当前工作区代码，pid 20644；共享 4096 pid 25096 / 共享 8770 pid 23848 **全程未重启、owner 不变**。

| 检查 | 结果 | 证据 |
|---|---|---|
| 注入 | PASS | needle `F28WP5-20261104` 在核 user 消息可检索；assistant `OK F28WP5-20261104` |
| fork 同 key ×2 | PASS | 同一 child `ses_e5aafc5b…` |
| 核直接删除 child → 同 key | PASS | 404 确认；新 child `ses_e5aafc57…` ≠ 已删 id（liveness） |
| 桥删除 child → 同 key | PASS | 404 确认；新 child `ses_e5aafc54…` ≠ 已删 id（tombstone） |
| compact 同边界 ×2 | PASS | `[200, 200]`、均 `data=True`；compaction 计数 `0 → 1 → 1`（**仅 1 条**）；边界指纹前后一致 |
| revert 同 target ×2 | PASS | 两次 `revert.messageID` 均 = user mid；unrevert 后 `revert=null` |
| 账本 | PASS | 11 行；fork record 3 行；tombstone 2 行；**effective active = 1 行且 resource = 最后 child** |

**器械自检**：注入命中（user + assistant）、核消息计数（compact 前 2 / 两次 compact 后 4）、账本行数与 effective active、28770 owner == bridge pid。四项全部成立 → 本 PASS 不是器械假绿。
**清理**（`cleanup.json`，verdict=PASS）：父/子测试会话全删（parent 404）；按 PID 精确停 20644；28770 FREE；4096/8770 owner 前后一致；`active.md` SHA256 前后一致（`E3B0…B855`，空文件）；未杀共享核/桥。

### 6.1 环境发现（重要，不在本叶修复范围）

共享 submission 账本当前含一条重复记录 `f38-a-closure-r4-20261104`，导致 `u0_http_bridge` 启动时 `governance_settle_recovery()` → `SubmissionStore._load()` 抛 `SubmissionStoreError` 退出（`bridge_stderr.log` 首轮失败可复现）。这也是 `test_u0_http_bridge.py` 3 条 EC7 用例失败的同一根因。
**处置**：私有桥启动 env 加 `EUREKA_SUBMISSION_LEDGER_PATH=<本目录>/submission_events.jsonl`（模块3 既有「多实例各写各自账本」环境变量），**未修复、未修改共享账本**。共享账本污染需归属方（f38）处理。

## 七、8770 部署差异（如实登记）

- 8770 pid 23848 `StartTime = 2026-11-04 14:23:42`；本叶生产文件 mtime：`u0_capability_ledger.py 14:35:33`、`u0_session_capability_bridge.py 14:35:52`、`u0_http_bridge.py 14:41:09`。
- ⇒ **8770 进程加载的是改前代码，当前行为仍旧（无 tombstone / 无 compact 边界键）**；本叶未重启（人类约束）。部署生效需下一次 8770 受控重启（或其他归属流程），不在本叶执行。
- 本叶 live 结论仅对「当前代码 + 私有桥 28770」成立。

## 八、残余 / 闸门包

1. **O3 残余（compact 边界键的内容盲区，未解决，仅登记）**：当前 compact 边界 = **非 compaction 消息 id 序列**（`content-<count>-<sha1(ids)>`）。因此**编辑既有 part 内容 / 更换 provider-model 不改变键** → 同边界重复压缩会**回放旧摘要**，而不是基于新内容重算。本批按 GN-004 裁定「不改边界代码」以保持既有 live 证据不漂移；**本批无资源窗重跑 live**，该残余保留，不得视为已解决。
2. **跨进程 in-flight**：同 key 并发仅做了单进程锁；多进程/多桥并发仍可能各执行一次（顺序重复已收敛）。如需跨进程互斥需共享锁/核侧幂等，属架构取舍 → 不在本叶自裁。
3. **I4（模块0 → 模块3 import）**：`u0_capability_ledger` 既有 `模块3.capability_keys` 直接 import **未变更**；本叶不裁，仅登记（clean2 H-4 待裁延续）。
4. **共享 submission 账本污染**（§6.1）：归 f38/共享面；本叶只做私有隔离，未触碰。
5. **UI 面**：本叶通道 B 为 API 级（bridge→kernel），未做渲染层点击/请求头捕获；渲染层 fork 头已由 clean2 `mdlt_dev26.json` 覆盖。
6. **compact 新消息后再压缩**：单测覆盖边界变化；live 只验证「同边界仅 1 条 compaction」，未再触发第二次真实压缩（成本/单案时限）。
7. **旧证据**：本目录 `SUMMARY.md`（2026-11-02）早于本叶，C6 状态以本 README 为准。

## 九、复算命令

```powershell
# 通道 A（绿）
python -m pytest modules/模块0_核适配层/test_f28_capability_ledger.py modules/模块0_核适配层/test_f28_cross_layer_idempotency.py modules/模块0_核适配层/test_f28_route_coverage.py modules/模块0_核适配层/test_u0_session_capability_bridge.py modules/模块0_核适配层/test_u0_bridge_f26_f28_routes.py -q
# 红先证（期望 exit 1 / AssertionError）
$env:F28_CLEAN_RED="1"; $env:F28_WP5_RED_FIRST="1"; $env:F28_ROUTE_RED="1"
python -m pytest modules/模块0_核适配层/test_f28_capability_ledger.py modules/模块0_核适配层/test_f28_cross_layer_idempotency.py modules/模块0_核适配层/test_f28_route_coverage.py -q -k red_first -vv
Remove-Item Env:F28_CLEAN_RED,Env:F28_WP5_RED_FIRST,Env:F28_ROUTE_RED
# 通道 B（私有桥 28770；不改/不重启 4096、8770）
python test_reports/f28/wp5_idempotency/launch_bridge_28770.py
python test_reports/f28/wp5_idempotency/probe_live_28770.py
# 差异
python test_reports/f28/wp5_idempotency/make_diff.py
```

## 十、交接三段（rules-5 §二）

- **(1) 工程过程**：读批次档 → 备份 3 生产文件 → 账本 tombstone → 桥回放存活/删除失效 → compact 边界键 + dedupe → 单测（红先证）→ 私有桥 live → 证据/manifest/diff。
- **(2) 交接状态**：**缺陷 1/2 本叶范围内已闭合（机器面 + live）**；C6 整体未闭合（待组级整合 + GN-004 + 8770 部署面）。
- **(3) 最终结果**：`pytest_green` 63 passed（5 文件）；红先证 7 failed（含新增 2）；live PASS（19.6s，清理 PASS）；8770 仍旧码（启动时间早于改动）。
