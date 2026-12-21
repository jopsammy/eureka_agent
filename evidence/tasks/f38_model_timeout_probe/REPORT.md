# F38 模型调用瞬态超时（`model_timeout`）事故复现 / 取证报告

- 取证时间：2026-12-07 17:30–17:50（本机）
- 角色：叶（独立事故复现/取证，波普尔之剑 coding 域）；未修改任何产品代码/测试/文档
- 证据目录：`D:\eureka_agent\test_reports\f38_model_timeout_probe\`
- 状态：`未闭合`——三条证据链已落地并给出三值结论；其中「21s 与 Windows TCP 超时一致」受本机网络环境限制，标「推断」。

---

## 0. 结论速览（三值，详见 §8）

| # | 命题 | 判定 |
|---|------|------|
| ① | 事故时点代码对「零输出瞬态模型失败」无重试 | **已证实**（冻结副本行为 + 真值库时序双重证据）。注意：取证期间工作树已被**并行修复叶**改动并新增重试，此刻工作树已不再等价于事故版本（见 §2） |
| ② | 事故根因是单连接瞬态传输失败（而非 provider 全局不可用） | **推断**。「provider 全局不可用」已被同窗口另一会话成功**证伪**；「单连接、响应头之前失败」证据充分；但「TCP 连接阶段 vs 等待响应头阶段」**当前不可判定** |
| ③ | 21.06s 与 Windows TCP 连接超时一致 | **推断**。「21.06s 不是应用配置的总时限（默认 60s，且 start_dev/当前环境均未设置 `F701_MODEL_TIMEOUT_S`）」**已证实**；「等于 Windows SYN 重试 3+6+12≈21s」**推断**（本机透明代理使黑洞地址立即“连通”，无法实测标定，见 §6） |

---

## 1. 事故现场与代码锚点

失败会话：`ses_5k3arfba3ujii2sir75nvzax`；真值库：`modules/模块i_EurekaProkaryon/data/truth_eureka.db`（只读 `mode=ro`）。

模型调用唯一入口与失败映射（事故时点版本）：

- `modules/模块i_EurekaProkaryon/session/execution.py:2475` — turn 循环内 `response, stream_state = self._model_chat(...)`；无重试。
- `execution.py:2067-2070` — `except ModelCallError as exc: self._fail_model(sess, exc.code, http_status=..., latency_ms=..., ttft_ms=...)`；异常直接收敛为终态，不重入。
- `execution.py:3295-3312` — `_fail_model` 写 `session.terminal(failed)`；`error_details` 仅含 `http_status`/`latency_ms`，`ttft_ms` 为 `None` 时不写。
- `execution.py:2614` — `_model_chat`，简单路径 `return runner.chat(...), None`。
- `model_runner.py:704-738` — `_chat_stream`：`status = 0`；`urlopen(request, timeout=self.timeout_s)` 返回后才 `status = int(response.status)`。
- `model_runner.py:855-870` — `TimeoutError` / `URLError(reason=TimeoutError)` → `ModelCallError("model_timeout", ..., http_status=status or None, ...)`；响应头之前失败 ⇒ `status=0` ⇒ `http_status=None`。
- `model_runner.py:43` — `DEFAULT_TIMEOUT_S = 60.0`；`ENV_TIMEOUT_S = "F701_MODEL_TIMEOUT_S"`；`start_dev.py` 只设 `F701_MODEL_STREAM='1'`（`start_dev.py:2283`），未设超时。

---

## 2. 【必须披露】取证期间工作树被并行修复叶改动

- 取证开始时读取的 `session/execution.py`：**208238 bytes / 3989 行**；`_model_chat`=2614、`_fail_model`=3295、`shutdown`=3977。
- 取证进行中该文件变为：**214217 bytes / mtime 2026-12-07 17:34:23**，新增 `_chat_with_retry` / `EUREKA_MODEL_RETRY_ATTEMPTS`（`grep` 命中 `execution.py:2843` 起）；`__pycache__/execution.cpython-313.pyc` 于 17:34:27 重编译（`src_size=214217`）。
- 即：**事故时点版本已不在工作树**，是并行修复叶（A）在共享写面上改动造成。本次取证不评估该修复。
- 处理：链2 改用**只读冻结副本**——2026-12-05 IDE 基线快照：
  `test_reports/instances/dev-343/userData/ide_panel/baselines/session_1796441261100_vj0dkdt68.snap/D/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py`
  - size = **208238**（与取证开始时一致），LF = **3989**（与开始时 `read` 总行数一致），
  - 锚点行号完全一致：`_run_turn`=2039 / `_start_lease_heartbeat`=2210 / `_ensure_turn_terminal`=2315 / `_model_chat`=2614 / `_append_assistant`=3105 / `_fail_model`=3295 / `shutdown`=3977，
  - 不含 `_chat_with_retry`（脚本断言 `has_chat_with_retry=false`），
  - sha256 = `A2D75E65AFA7C22368A3DA4554C7DF9EC1C9717DFC3B32D61B4E4B75F16D6287`（脚本磁盘钉死前 16 位）。
- **严格性边界**：改前文件未被哈希，故不能作逐字节同一性断言；可核对的是「同 size（208238）+ 同 LF（3989）+ 7 个关键函数行号逐一相同 + 不含重试代码」。据此认定该快照即事故时点模块的等价副本，并在下文所有链2 结论中显式以此为准。
- 同快照 `model_runner.py` 与当前文件 sha256 完全一致（`21955AA1…`），故链1 不受影响。

> 结论口径：§8-① 的「当前代码」一律指**事故时点版本**（上述冻结副本）。若把「当前代码」理解为**此刻工作树**，则该命题已不成立（已有重试；对照实测见 §4.3）。

---

## 3. 证据链 1：模型层黑盒复现（进程内假 provider）

脚本：`chain1_fake_provider.py`（`http.server` 绑定 127.0.0.1 随机端口；读完请求后**永不写响应头**；`finally` 关闭；120s 代码级 deadline）。

命令：

```
python D:\eureka_agent\test_reports\f38_model_timeout_probe\chain1_fake_provider.py
```

原始输出（`chain1_output.json`）：

```json
{
  "python": "3.13.5",
  "port": 10964,
  "timeout_s": 2.0,
  "wall_ms": 2048,
  "outcome": "ModelCallError",
  "code": "model_timeout",
  "http_status": null,
  "latency_ms": 2048,
  "ttft_ms": null,
  "assert_ok": true
}
```

断言：`code=="model_timeout"`；`http_status is None`；`latency_ms≈2000（±300，实测 2048）`；`ttft_ms is None`。
**exit code = 0（PASS）**。证明事故错误签名可被**确定性结构性复现**（非 sleep 撞概率）。

---

## 4. 证据链 2：执行层「无重试」红证据

### 4.1 构造口径（与官方测试同构）

- 事件面 `FakeEventPort`、`AepController`、`Pool(fixed, min_shards=1, max_shards=1, manage_processes=False)`、`ExecConfig.from_env(...)` 与 `session/test_a1_model.py::_make_runtime` 完全同口径；直接调用 `ExecutionService.create_session/prompt`。
- runner 桩：第 1 次 `chat` 抛 `ModelCallError("model_timeout", http_status=None, latency_ms=21060, ttft_ms=None)`；第 2 次返回合法 `ModelResponse(text="ok")`。
- 为何仍能证明「当前代码不会重试」：该桩的第 2 次可成功，若执行面存在任何重试（同 turn 内再次 `_model_chat`），必然被计数并走到 `completed`；实测 `service_runner_calls=1` 且 `terminal=failed`，说明失败在 `_run_turn` 即收敛（`execution.py:2067-2070`），没有回到 `_run_turn_model_inner` 的循环。
- 脚本对冻结副本做来源断言：`execution__file` 指向快照、`has_chat_with_retry=false`、sha256 前 16 位匹配。

### 4.2 事故时点代码（冻结副本）——红

命令：

```
python D:\eureka_agent\test_reports\f38_model_timeout_probe\chain2_no_retry_frozen.py
```

原始输出摘要（`chain2_frozen_output.json`）：

```json
{
  "execution_bytes": 208238,
  "execution_lines": 3989,
  "execution_sha256_16": "A2D75E65AFA7C223",
  "has_chat_with_retry": false,
  "create_status": 201,
  "prompt_status": 202,
  "terminal": {"reason": "failed", "error_code": "model_timeout",
               "error_details": {"http_status": null, "latency_ms": 21060}},
  "service_runner_calls": 1,
  "runner_calls_after_forced_second": 2,
  "counters": {"model_failures_total": 1},
  "forbidden_event_types": [],
  "assert_ok": true
}
event_types: ['session.created', 'message.user', 'session.status', 'session.terminal']
```

红证据：**service 只调用 runner 1 次**；第 2 次（手动强制）才成功；终态 `failed(model_timeout)`；`http_status=null`；`latency_ms=21060`；无 `message.assistant` / `part.*`。
**exit code = 0（红成立）**。

### 4.3 对照：同一探针跑在**当前工作树**（仅证明探针有鉴别力，不作事故结论）

命令：

```
python D:\eureka_agent\test_reports\f38_model_timeout_probe\chain2_control_current_tree.py
```

摘要（`chain2_current_tree_output.json`）：`service_calls=2`、`terminal.reason=completed`、`control_retry_observed=true`，exit code = 0。说明同一探针在有重试的代码上会得到相反波形（不会恒红）。

---

## 5. 证据链 3：真值库现场独立核对（只读 `mode=ro`）

脚本：`chain3_sql.py` → 原文 `chain3_sql.txt`（逐条 SQL + 结果）。关键摘录：

```sql
SELECT seq, type, appended_at_ms, data FROM event
 WHERE aggregate_id='ses_5k3arfba3ujii2sir75nvzax' ORDER BY seq;
-- seq 17 tool.result  t=17:08:25.546
-- seq 18 tool.result  t=17:08:25.550   (AGENTS.md 读取结果)
-- seq 19 session.terminal t=17:08:46.624

SELECT COUNT(*) FROM event WHERE aggregate_id='ses_5k3arfba3ujii2sir75nvzax'
  AND seq>18 AND (type LIKE 'part.%' OR type='message.assistant');
-- => 0

-- 相邻两条：
最后一个 tool.result   t=2026-12-07 17:08:25.550
session.terminal      t=2026-12-07 17:08:46.624
两者差 = 21074 ms
terminal.cause='model_timeout' error_code='model_timeout'
error_details={"http_status": null, "latency_ms": 21060}
```

第一次调用（成功）侧证据：`seq=14 message.assistant`，`http_status=200, latency_ms=4073, ttft_ms=884, chunks=465, prompt_tokens=47380`；`seq=3..13` 为 reasoning started/9×delta/ended。

同窗口另一会话 `ses_fxrzxhimry5rx47kgtihbmc2`（同一 provider `deepseek` / 模型 `deepseek-flash`）：

```sql
SELECT seq,type,appended_at_ms FROM event WHERE aggregate_id='ses_fxrzxhimry5rx47kgtihbmc2'
  AND appended_at_ms BETWEEN 1796634505550 AND 1796634526624 AND (type LIKE 'part.%' OR type='message.assistant');
-- 42 行；含 17:08:28.565 part.reasoning.started、17:08:31.935 / 17:08:33.131 message.assistant(http_status=200) 等
-- rm_terminal: reason='completed'，t=17:08:40.101
```

结论：失败会话从「最后一个工具结果」到终态 **21.074s 内零事件、零 reasoning/text 增量**；同一时段另一会话对同一 provider 连续多次 200 成功。

执行命令 `python ...\chain3_sql.py`，**exit code = 0**（只读查询脚本；`chain3_sql.txt` 为完整 SQL 与结果原文）。

---

## 6. 证据链 4：瞬态 vs 全局 / 21.06s

1. **provider 全局不可用 ⇒ 已证伪**：同窗口 `ses_fxrz…` 对同一 provider/模型多次成功（见 §5）。失败是**单会话/单连接**级。
2. **发生在响应头之前 ⇒ 已证实（由证据组合）**：零 `part.*`、零 `message.assistant`（即零 chunk），`http_status=null`、`ttft_ms` 缺省（`_fail_model` 仅在非 None 时写 ttft）。代码上 `http_status=null` 只可能来自 `status=0`，即 `urlopen` 未拿到响应。
3. **TCP 连接阶段 vs 等待响应头阶段 ⇒ 当前不可判定**：真值库与黑盒签名都不能区分这两者（两者都在 `urlopen` 内、`status=0`、零字节）。
4. **21.06s 不是应用总时限 ⇒ 已证实**：`DEFAULT_TIMEOUT_S=60.0`，`start_dev.py` 未设 `F701_MODEL_TIMEOUT_S`，当前 shell 环境亦未设；且流式路径的“总时长”判定只在主循环（`lines.get` 超时）里，`urlopen` 未返回时根本到不了该分支。
5. **与 Windows TCP 超时一致 ⇒ 推断**：数值 21.06s ≈ Windows SYN 重试 3s+6s+12s。**本机实测受阻**：`chain4_tcp_connect_timeout.py` 对 `192.0.2.1:443` / `198.51.100.1:443` 均 **21ms/15ms 即“CONNECTED”**（环境存在透明代理，接受任意出站连接），无法在本机标定真实黑洞连接超时（`chain4_tcp_connect_output.json`）。故该条只能推断，不写成已证实。

执行命令 `python ...\chain4_tcp_connect_timeout.py`，**exit code = 0**（探测脚本本身成功；结论是“本机无法标定”）。

---

## 7. 红归因锚三件套

```yaml
red_attribution_anchor:
  defect_stack:
    - "model_runner.py:704-738  status=0; urlopen(request, timeout=...) 成功返回后才赋 status"
    - "model_runner.py:855-870  响应头前 TimeoutError/URLError(timeout) -> ModelCallError(code='model_timeout', http_status=status or None)"
    - "execution.py:2475  每轮仅调用一次 _model_chat"
    - "execution.py:2067-2070  ModelCallError 直接 _fail_model（无重试/无回环）"
    - "execution.py:3295-3312  _fail_model -> session.terminal(failed, error_code, error_details={http_status,latency_ms})"
  log_line:
    - "event seq=19 type=session.terminal t=2026-12-07 17:08:46.624 data.cause='model_timeout' data.error_code='model_timeout' data.error_details={\"http_status\":null,\"latency_ms\":21060}"
  state_snapshot:
    - "注入前/失败前：seq=18 tool.result t=17:08:25.550（两个工具均 ok）；此前 seq=14 assistant http_status=200 latency=4073"
    - "窗口结束：seq=19 terminal t=17:08:46.624；seq 19 之前无任何 part.* / message.assistant（二次调用零输出）"
    - "同窗口对照：ses_fxrz… 于 17:08:28.565 起持续 reasoning.delta，17:08:31.935/33.131 assistant(http 200)，terminal=completed@17:08:40.101"
  attribution_argument:
    - "红的触发路径 = execution.py:2475 的单次 _model_chat 在 model_runner.py:738 的 urlopen 阶段失败（status=0）后由 2067-2070 直接收敛；冻结副本行为（1 次调用、failed/model_timeout）与真值库时序（21074ms、零中间事件）互相独立且一致，排除测试自身缺陷解释。"
```

---

## 8. 三值结论（逐条）

**① 「当前代码对零输出瞬态模型失败无重试」= 已证实（针对事故时点版本）**
- 行为证据：§4.2 冻结副本，service 调用 runner 恰 1 次，终态 `failed(model_timeout)`，而桩的第 2 次可成功。
- 现场证据：§5，最后一次工具结果到终态 21.074s，期间零事件、零增量；与“单次尝试 21.06s”一致。
- 限定：此刻工作树已被并行修复叶新增 `_chat_with_retry`（§2），已不是事故版本；对此刻工作树的同一探针实测为 `completed`、2 次调用（§4.3）。**该修复不在本叶评估范围。**

**② 「事故根因是单连接瞬态传输失败（而非 provider 全局不可用）」= 推断**
- 「provider 全局不可用」= **已证伪**（同窗口另一会话同 provider 多次 200）。
- 「响应头之前、单连接失败」= 证据充分（零 chunk、`http_status=null`、`ttft_ms` 缺省）。
- 「TCP 连接阶段 vs 等待响应头阶段」= **当前不可判定**（不可由现有证据区分）。故整体判「推断」。

**③ 「21.06s 与 Windows TCP 连接超时一致」= 推断**
- 「不是应用配置的 60s 总时限」= 已证实（默认 60s、未配置、流式总时限分支在 urlopen 之后才可达）。
- 「≈ Windows SYN 重试 21s」= 数值吻合，但本机因透明代理无法实测标定 → 推断。

---

## 9. 实际读取的文件与行号（事故时点版本；行号与冻结副本一致）

- `modules/模块i_EurekaProkaryon/session/execution.py`：1-120（概览）、1062-1111、1184-1263、1474-1702、2010-2129、2400-2679、2680-2859、3270-3389；`grep` 命中 `_model_chat`/`_fail_model`/`ModelCallError` 全表。
- `modules/模块i_EurekaProkaryon/session/model_runner.py`：1-60、60-239、330-449、500-679、689-902。
- `modules/模块i_EurekaProkaryon/session/test_a1_model.py`：1-120、120-279、280-339。
- `modules/模块i_EurekaProkaryon/session/test_f701a_lease_heartbeat.py`：100-259（`_BlockingRunner` 等桩风格）。
- `modules/模块i_EurekaProkaryon/session/fake_event_port.py`：255-324。
- `modules/模块i_EurekaProkaryon/session/config.py`、`contracts/provider_contract.json`、`.eureka/config/settings.json`、`start_dev.py`（`F701_MODEL_STREAM` / 环境构造相关 grep）。

## 10. 合规声明

- 只读：真值库全程 `mode=ro`，未写库；未改任何产品代码/测试/文档。
- 写入仅限本证据目录 `test_reports/f38_model_timeout_probe/**`。
- 所有脚本带代码级 deadline（60–120s）与 `finally` 清理；假 provider 只用 `127.0.0.1` 随机端口并关闭；未 spawn dev/electron/浏览器，未触碰共享核/桥，未读写/落盘 API Key。
- **已加载 skill**：`G0-zero-mask-meta-discipline-ritual`（lelouch / Zero，已按其叶角色参考执行）与 `popper-sword-coding`（按六步：定标尺→布探针→证据勘察→结构性注入→先红+归因锚→收口，只交红不交绿）。

## 附：证据文件清单

```
chain1_fake_provider.py / chain1_output.json
chain2_no_retry_frozen.py / chain2_frozen_output.json
chain2_control_current_tree.py / chain2_current_tree_output.json   （对照，非事故结论）
chain3_sql.py / chain3_sql.txt
chain4_tcp_connect_timeout.py / chain4_tcp_connect_output.json
db_probe.py / db_probe_output.json / db_analyze.py / db_analyze.txt / schema_probe.py
```
