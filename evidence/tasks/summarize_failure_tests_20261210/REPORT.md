# summarize 失败路径专测 · 交付报告

- 委派角色：叶（核侧测试补齐叶）
- 时间：2026-12-10
- 交付物 1（新增）：`modules/模块i_EurekaProkaryon/session/test_summarize_failure.py`（sha256 前缀 `2db88f47b04830eb`，11644 B）
- 交付物 2（本报告）：`test_reports/summarize_failure_tests_20261210/REPORT.md`
- 附件：`test_reports/summarize_failure_tests_20261210/sensitivity_probe.py`（敏感性/红先证等价探针，仅取证用，不进产品目录）

## 一、结论速览

| 项 | 结果 |
|---|---|
| 新增测试文件 | ✅ 存在，7 个用例 |
| 新增用例 pytest | ✅ `7 passed in 1.04s` |
| 回归 `test_compaction.py` | ✅ 合计 `14 passed in 1.73s`（7 新 + 7 既有） |
| 用例对缺陷的鉴别力 | ✅ 3 项变异/差分探针全部检出（见 §五） |
| 产品代码改动 | ❌ 零改动（`execution.py` / `router.py` / `http_api.py` sha256 + mtime 前后一致，见 §六） |
| 进程 / 构建 | 未重启、未 kill、未跑 any build（仅 `python -m pytest` 于测试进程内） |
| 发现的产品-文档差异 | 2 条（§四），均为**口径级**，无功能性红；交主线程裁决 |

## 二、用例设计（7 例，覆盖 C1 / C2 / C3）

| # | 用例 | 类型 | 注入手段 | 断言要点 |
|---|---|---|---|---|
| 1 | `test_summarize_model_failure_is_503_and_writes_no_compaction` | C1-a 模型调用失败 | 脚本化 runner：第 2 次调用抛 `ModelCallError("model_http_500")` | `ExecutionError.status==503`、`code=="EUREKA_NOT_READY"`、`details.reason=="model_http_500"`；**零** `session.compaction`、零 compaction opener、terminal 条数不变；末态 `terminal`（非 busy） |
| 2 | `test_summarize_failure_after_opener_writes_terminal_failed` | C1-b **opener 之后**失败（真实收口路径） | monkeypatch `_durable_append_locked`：写 `session.compaction` 时抛 `OSError` | 末事件 = `session.terminal`，`data.reason=="failed"`，`error_code` 非空且 ∈ `TERMINAL_ERROR_CODES`；`sess.terminal_reason=="failed"`、`terminal_error_code` 与事件一致；不残留 busy |
| 3-5 | `test_summarize_empty_summary_is_same_failure_family[ "", "   ", "\n\t  \r\n" ]` (参数化 3 例) | C2 空摘要 / 仅空白 | runner 依次返回 `"GOOD-SUMMARY"` → 空/空白 → `"RETRY-SUMMARY"` | 503 + `details.reason=="empty_summary"`；compaction 条数仍为 1 且 `summary=="GOOD-SUMMARY"`（不覆盖既有有效压缩态）；terminal 条数不变；随后重试成功 `(200, True)` |
| 6 | `test_summarize_failure_leaves_session_promptable` | C3 失败后可继续 | 同上脚本化 runner | 失败后 `state=="terminal"`；新 `prompt` 走完并再次到 terminal；非 compaction 的 user 消息序列 == `["hello-original-goal","second-turn"]`（隐藏 opener 未污染消息面） |
| 7 | `test_summarize_failure_does_not_block_rewind` | C3 与 rewind 共享路径不污染 | 同上 | 失败后 `rewind(before_seq=首条 user 消息)` 返回 `200`、`removed_events>0`，**未被** `EUREKA_REWIND_BUSY` 误拒；状态非 busy |

复用既有装置：`FakeEventPort` + `Pool(manage_processes=False)` + `AepController` + `ExecConfig.from_env`，fixture 风格与 `session/test_compaction.py` 一致（未另造平行装置）。

## 三、实际断言口径（引 `session/execution.py` 行号）

| 口径 | 实现位置 | 实测语义 |
|---|---|---|
| 模型失败 → 503 | `execution.py:4744-4747`（`except (ModelBlockedError, ModelCallError)` → `ExecutionError("EUREKA_NOT_READY", …, status=503)`） | ✅ 与文档一致；`details.reason` = 模型码 |
| 取消 → 503 | `execution.py:4740-4743` | 未单测（既有 `test_compaction.py::test_summarize_after_interrupted_terminal_uses_fresh_cancel` 已覆盖成功侧） |
| 空摘要 → 503 | `execution.py:4748-4751`（`summary = str(getattr(response,"text","") or "").strip()`；`if not summary`） | ✅ 空串与仅空白同族，`details.reason=="empty_summary"` |
| 成功落账顺序 | `execution.py:4767-4797`（opener → `_append_status_locked(_BUSY)` → `session.compaction` → `_terminate_locked(completed)`） | ✅ 既有 `test_compaction.py` 已钉死 |
| **失败收口** | `execution.py:4798-4806`（`except … if opened and sess.state != _TERMINAL: _terminate_locked(sess,"failed", error_code=_catalog_code_for_failure(...))`） | ⚠️ **只在 `opened=True`（opener 已落账）后才落 `terminal(failed)`**；见 §四-2 |
| failed 必带非空 error_code | `execution.py:4578-4579`（兜底补 `SAFETY_ERROR_CODE_RESOURCE`） | ✅ 用例 2 断言 `error_code ∈ TERMINAL_ERROR_CODES` |
| HTTP 503 落地 | `http_api.py:1089-1093`（`/session/:sid/summarize` → `service.summarize`）；`http_api.py:1195-1198`（`_send_json(exc.status, exc.to_body())`） | ✅ `ExecutionError.status=503` 即 HTTP 503 + 错误信封 |

## 四、发现的产品-文档差异（2 条，交主线程裁决）

### 差异 1：「失败必落 terminal(failed)」仅对 opener 之后的失败成立（口径级）

- 文档表述：`.trae/documents/20261210_模块i_压缩对话summarize修复.md:72`、`:126`、`:170` 均写「**失败必落 terminal(failed)** 再抛」。
- 实测：**模型调用失败 / 空摘要发生在 opener 之前**（`execution.py:4723-4751`），此时 `opened=False`，走 `except ExecutionError: raise`（`:4738-4739`），**不写任何事件**；会话保留**上一 run** 的 `session.terminal reason=completed`。用例 1 / 3-5 已按实际语义断言（terminal 条数不变、`terminal_reason=="completed"`）。
- 判定：**非功能缺陷**。理由：能进入该分支的会话必有历史（无历史在 `:4718-4719` 就 200 no-op 返回），有历史 ⇒ 至少跑过一次 prompt ⇒ 状态为 `terminal`；`busy` 在 `:4709-4712` 已 409 拒绝。故文档主张的不变式「不留 idle/busy 无 terminal」**在实践中成立**，只是「failed」这一具体 reason 不出现。
- 建议（不改码，供主线程决定）：把文档口径改为「**开 run 后的失败必落 terminal(failed)；开 run 前的失败直接 503，既有 terminal 保持不变**」。若主线程认为 pre-opener 失败也应改写成 `terminal(failed)`（语义更严格），属产品行为变更，需另立决策——本叶未动产品代码。
- 标注：`实现与文档不符（口径级）` / 无红。

### 差异 2：任务书引述的「未闭合项 ④」在该变更档现行版本中不存在

- 任务书引述：变更档「未闭合/残余」④ =「失败路径（模型失败 / 空摘要 → 503 + terminal(failed)）代码正确但缺专测」。
- 实测：该档 `### 残余与边界`（`:192-195`）现行只有 2 条：① summarize 用局部 cancel 后不被会话 interrupt 打断；② live 生效需重启桥+核。全仓 `*summarize*` 变更档仅此 1 份（`glob` 完整扫描，`state=FOUND`、`path_complete=true`）。
- 判定：任务书引述与档内现行文本**不一致**（可能来自另一份摘要/上下文）。不影响本交付——所描述的失败路径已被 `test_summarize_failure.py` 覆盖。
- 标注：`当前不可判定`（引述来源不明）/ 无红。

## 五、敏感性取证（红先证等价；`sensitivity_probe.py` 运行结果原文）

不改产品码，用运行时变异注入「缺陷版行为」，验证测试断言确实变红：

```
[M3 差分] 非空摘要 → HTTP 200/True; 仅空白 → 抛错=True ('EUREKA_NOT_READY', 503) {'reason': 'empty_summary'}; compaction 1->1

=== 敏感性结果 ===
C1-b | opener 后失败不写 terminal(failed) -> DETECTED(red): AssertionError: 末事件=session.status
C3 | 失败后残留 busy -> DETECTED(red): AssertionError: 残留 busy
C2 | 同一路径仅改摘要文本（差分对照） -> CONTROL-OK: 两路分叉
```

读法：
- **M1**：把失败收口 `_terminate_locked` 置空（模拟「失败未落账」缺陷）→ 用例 2 的断言立刻红（末事件变成 `session.status`）。
- **M2**：失败后强制 `sess.state="busy"`（模拟「残留 busy」缺陷）→ 用例 6/7 断言立刻红。
- **M3**：同一代码路径、同一 fixture，**只改摘要文本**（`"OK-SUMMARY"` vs `"   \n\t "`）→ 200 与 503 分叉，且 compaction 条数 1→1（未被空白摘要新增）——证明空摘要判据真实生效，而非「这条路径本来就不写事件」。

## 六、「未修改产品代码」取证（sha256 + mtime 前后一致）

| 文件 | sha256（全值） | mtime（epoch s） | size | 前 → 后 |
|---|---|---|---|---|
| `modules/模块i_EurekaProkaryon/session/execution.py` | `84fe360d07a5587fa40743eb2ce612f2caca92a5d4471b601ff7d1d77dd26ab1` | `1796872939.862` | 289597 | 一致（未变） |
| `modules/模块i_EurekaProkaryon/session/router.py` | `41572d4b6fdecbdfae0bfb6b8202a74d9c51b91092b28b23e029092ebde87d8d` | `1796839912.103` | 150568 | 一致（未变） |
| `modules/模块i_EurekaProkaryon/session/http_api.py` | `c14292cded42141f7cd74fb4596fba22c21026edd7ca921a3c3c8ed707a57d47` | `1796841525.336` | 94664 | 一致（未变） |

（取证方式：任务开始时与全部跑测结束后各取一次 `sha256 + mtime + size`；三次比对全等。区间内本叶仅写入 `session/test_summarize_failure.py` 与 `test_reports/summarize_failure_tests_20261210/**`。）

未触碰（明示）：`modules/模块0_核适配层/u0_kernel_adapter.py`、`cherry-studio-v1.9/**`、`public/**`、`.eureka/**`；未重启/停止任何进程（核 23336、桥 8770 等未触碰）；未跑 electron-vite / cargo build / 全量 pytest。

## 七、pytest 原始输出（摘要）

单独跑新增文件：

```
.......                                                                  [100%]
7 passed in 1.04s
```

新增 + 既有压缩回归：

```
..............                                                           [100%]
14 passed in 1.73s
```

命令（经 Python 直调，未绕安全层）：

```
D:\miniconda3\python.exe -m pytest modules/模块i_EurekaProkaryon/session/test_summarize_failure.py -q --no-header -p no:cacheprovider
D:\miniconda3\python.exe -m pytest modules/模块i_EurekaProkaryon/session/test_summarize_failure.py modules/模块i_EurekaProkaryon/session/test_compaction.py -q --no-header -p no:cacheprovider
```

耗时 1.04s / 1.73s，均远低于 120s 单命令上限，无超时缩减。

## 八、未闭合项 / 建议

1. **失败路径的 reason 口径**（差异 1）：需主线程决定是否把文档改为「开 run 后」限定，或要求 pre-opener 失败也写 `terminal(failed)`（后者属产品行为变更，需另立决策 + 变更档）。
2. **`ModelCancelled` → 503 分支**（`execution.py:4740-4743`）仍无**失败侧**专测（既有用例只覆盖「stale cancel 不该触发取消」的成功侧）。本叶未覆盖（任务书未要求），建议后续补 1 例。
3. **busy 409 与「opener 前中断」的竞态**未单测（`summarize` 在锁内校验 busy、锁外调模型、再回锁二次校验 `:4758-4761`）——属并发时序域，建议归 M2-popper-sword-coding 域设计对抗用例，不在本叶闭合范围。
4. 本报告结论为叶级自证（自测 + 变异探针），**不宣称独立复核**；如需独立证据源，建议交 GN-004 按需观察。
