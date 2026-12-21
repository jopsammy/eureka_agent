# V-URSL-3 混合传输 · 独立复核叶 SUMMARY

- 复核对象：`modules/模块3_控制面闸门/undo_semantics/transport.py`（+ `dto.py::to_execution_request` / `orchestrator.py` / `test_undo_semantics_transport.py`）
- 角色：read-only verifier（仅写本 leaf 目录）
- 生成时间：2026-11-05
- 结论口径：**仅本叶范围**；**不宣称 URSL / P2b / V-URSL-3 整体闭合**。

## 一、逐项四值表

| # | 复核项 | 四值 | 关键证据 |
|---|---|---|---|
| 1 | 统一信封 `ExecutionRequest{plan, request_intent_key, undo_key, receipt_id}` 必填；缺一即拒；raw UndoIntent / 未编译 plan / 错误 v 必须拒 | **PASS** | attack A1/A2×4/A2b×3/A3/A4×3/A5×3/A6；raw intent 与错误 v 均 `TransportError`。观察项 A8/A9（见 F-03） |
| 2 | in-process / HTTP / IPC 对同一 request 返回等值 result；HTTP `/healthz`、`/undo/execute` 实际服务；IPC 实际收帧 | **PASS** | attack B1/B2/B3/B4；self_check `http_healthz.ok=true`、`http/ipc_equals_inprocess=true`、IPC `executor_called=true` |
| 3 | 传输层只搬运：不编译 intent、不改写 plan/keys、不新增/丢字段；result 原样返回（除 JSON 往返） | **PASS** | attack B1b/B3b/B4b（executor 收到的请求 == JSON 往返原请求）；B5（result 字段集合无增删）；C2（transport 源码无编译器调用） |
| 4 | 边界：module3 transport 不 import `cui.*`；F38 不 import `undo_semantics` | **PASS** | attack C1/C2/C3（子进程实测 `CUI_LOADED=False`）；`check_imports --json` = cycle 0 / adapter_to_core 0 / host_leak 0 / core_io 0；cui 源码 grep `undo_semantics` = 0 |
| 5 | 契约：编译 plan 对 `public/schema/undo/undo_plan.schema.json` 校验（只读） | **PASS** | attack D1：`Draft7Validator` errors=[]；public 文件未改动 |
| 6 | 攻击：malformed JSON / 缺 receipt_id / 超长帧（>32MB 声明）/ 未知字段 / 错误 path / server stop 后连接；记录拒绝方式与是否泄漏堆栈/挂死 | **PASS**（含 finding F-01/F-02） | attack E1(404)/E2(400)/E3(400)/E4(400)/E6(结构化 error)/E7(见 F-01)/E8/E9；A7/A8/A9 观察项；全程无挂死 |
| 7 | 资源/清理：HTTP/IPC server 在 with 退出后端口关闭，无残留线程/进程 | **PASS** | attack F1/F1b、F2/F2b（connect 失败 + 端口可重新 bind）、F3（无 `ursl-*` 残留线程）、F4；self_check `ports_released=true` |

## 二、缺陷 / 发现

### F-01（低）IPC 超长声明帧：连接线程未捕获异常，未回结构化错误帧
- 复现：原始 socket 发送 4 字节长度头 `32*1024*1024+1`（不发送体）。
- 观测：`IpcTransportServer._handle_connection` 中 `_recv_frame()` 在内部 `try/except` **之外**调用；`TransportError("IPC frame too large")` 直接抛到连接线程 → `threading.excepthook` 捕获到 `thread=ursl-ipc-conn exc=TransportError`；客户端收到连接关闭（空），**服务端不发送 error 帧**。若未安装 excepthook，该 traceback 会打印到服务端 stderr。
- 影响：无挂死、无客户端堆栈泄漏；但拒绝方式不优雅（无结构化错误、服务端 stderr 噪声）。
- 对照：HTTP 侧同类声明 >32MB 返回 400（attack E4），行为正确。
- 证据：`attack_result.json` → `E7`。

### F-02（低）IPC 客户端在 server 停止/拒连时抛出原生 OSError，而非 `TransportError`
- 复现：`IpcPlanTransport.execute()` 在 server `stop()` 后调用。
- 观测：抛出 `TimeoutError`（本机 loopback 对已关闭端口表现为超时而非 RST）；HTTP 侧同场景被包装为 `TransportError("HTTP transport error: ...")`。
- 影响：客户端异常类型不统一，上层若只 catch `TransportError` 会漏接 IPC 拒连。
- 证据：`attack_result.json` → `E8`（HTTP）/`E9`（IPC）。

### F-03（中 / 需口径澄清）transport 只做最小结构校验，不做完整 plan schema 校验
- 观测 A8：版本正确但缺 `request_id`/`reversible`/`capability_id` 等必填字段的**残缺 plan 会被接受并转交 executor**。
- 观测 A9：plan 含未知字段（schema `additionalProperties:false` 本应拒绝）也被接受。
- 判读：这与 transport「只搬运、不编译」的定位一致，且完整 schema 校验在编译器/测试侧（D1 已证编译产物合法）。但复核项 1 的字面「未编译 plan 必须拒」只能靠 `v`/`legs`/`target` 形状识别，**手工构造的残缺 plan 不会被 transport 拦截**。建议由 spec 明确：plan 全量 schema 校验归属（编译期 vs 传输边界）。
- 证据：`attack_result.json` → `A8`、`A9`。

### F-04（信息 / 锚点同步缺口）note.md 未回灌 2026-11-05「V-URSL-3 = C 混合」人类裁决
- 观测：`.trae/specs/ursl-undo-semantics/note.md`（620 行）仍写「V-URSL-3 传输架构 = 延后」；全文无「C 混合」裁决记录。该裁决仅见于 `.trae/documents/20261105_模块0_URSLP2b映射与混合传输.md`（「混合传输（V-URSL-3 = C）」）。
- 影响：复核要求引用的「note 人类裁决回灌」在 note 中不可查，跨断面接续存在歧义。
- 证据：对 note.md 的 UTF-8 全文检索 `mixed=False`；`C 混合=False`。

### O-01（观察，非缺陷）未知顶层信封字段被原样携带
- `ExecutionRequest.from_mapping` 允许未知顶层字段并 verbatim 传递（符合 transport docstring：可选 envelope 字段不解释）。证据：attack A7。

## 三、器械自检与红先证

- `self_check.json`：`self_check_ok=true`
  - HTTP `/healthz` 实测 200 + `{"status":"ok","transport":"http"}`
  - IPC 回帧实测（`ipc_equals_inprocess=true`，executor 实际被调用）
  - targeted 测试收集数 = **11 > 0**，运行 11 passed / 0 failed
  - import boundary `cycle=0 / adapter_to_core=0 / host_leak=0 / core_io=0`
  - with 退出后 HTTP/IPC 端口均可重新 bind（已释放）
- `red_first.json`：9/9 判据 `RED=反事实 AssertionError` 且 `GREEN=正向通过`，`all_red_then_green=true`（判据非恒真）。

## 四、复算命令（详见 `commands.txt`）

```powershell
python -m pytest modules/模块3_控制面闸门/test_undo_semantics_transport.py -q
python modules/模块14_崔判官系统/cui/tools/check_imports.py --json
python test_reports/ursl/p2b_20261105/leaf_v2_transport/attack_transport.py
python test_reports/ursl/p2b_20261105/leaf_v2_transport/self_check.py
python test_reports/ursl/p2b_20261105/leaf_v2_transport/red_first.py
```

实测：11 passed（exit 0）；import boundary 0/0/0/0（exit 0）；attack 46/46（exit 0）；self_check_ok=true（exit 0）；red_first 9/9（exit 0）。

## 五、产物清单（本 leaf 目录）

- `SUMMARY.md`（本文件）
- `commands.txt`
- `self_check.json` / `self_check.py`
- `red_first.json` / `red_first.py`
- `attack_transport.py` / `attack_stdout.txt` / `attack_result.json`
- `pytest_targeted.txt` / `check_imports_raw.txt`

## 六、写边界声明

- **未修改**任何生产代码、测试、public 契约或锚点（含 `current-note.md`、spec 四锚、note）。
- **未启动** dev（无 electron/vite/核/桥）。
- **未执行**任何 git 操作。
- **未自报** `task_id`。
- 唯一写入目录 = `test_reports/ursl/p2b_20261105/leaf_v2_transport/**`。
- **不宣称** URSL / P2b / V-URSL-3 整体闭合；本叶仅给出上述 7 项四值与发现。

---

# 复审轮 2（2026-11-05，主线程修复 F-01/F-02/F-03 后）

> read-only 重跑；仅写本 leaf 目录。针对主线程修复逐项复核，并回归「合法 Undo/Recovery plan 不被误拒」。

## R2-A. 实测计数（本轮）

| 项 | 结果 |
|---|---|
| targeted（`test_undo_semantics_transport.py`） | **13 collected / 13 passed / 0 failed**（exit 0）；新增 `test_incomplete_plan_is_rejected`、`test_unknown_plan_field_is_rejected` |
| 对抗探针 `attack_transport.py` | **49/49 PASS**（exit 0） |
| 器械自检 `self_check.py` | **self_check_ok=true**（exit 0） |
| 红先证 `red_first.py` | **14/14 non_tautological**，`all_red_then_green=true`（exit 0） |
| 兄弟回归（9 个 undo_semantics 测试文件） | **173 passed / 12 skipped / 0 failed**（exit 0） |
| import boundary | cycle 0 / adapter_to_core 0 / host_leak 0 / core_io 0（exit 0） |

## R2-B. 逐项四值（本轮复核后仍成立）

| # | 复核项 | 四值 | 本轮补充证据 |
|---|---|---|---|
| 1 | 统一信封必填 / 缺一即拒 / raw intent / 未编译 plan / 错误 v | **PASS** | A1–A6 保持；**新增 A8/A9 现已拒绝**；A10 合法 UndoPlan accepted；A11 合法 RecoveryPlan（含 `recovery`）accepted；A12 recovery 未知字段拒绝 |
| 2 | 三 transport 等值；healthz/execute 实际服务；IPC 实际收帧 | **PASS** | B1–B4 保持；self_check healthz=200 `ok`、http/ipc equals in-process |
| 3 | 只搬运：不编译、不改写、不增删、result 原样 | **PASS** | B1b/B3b/B4b、B5、C2 保持 |
| 4 | 边界：module3 不 import `cui.*`；F38 不 import `undo_semantics` | **PASS** | C1–C3 + import boundary 四零保持 |
| 5 | 编译 plan 对 public `undo_plan.schema.json` | **PASS** | D1 errors=[] 保持 |
| 6 | 攻击（含超长帧/stop 后连接） | **PASS** | **E7 现回结构化 error 帧且无未捕获异常**；**E8/E9 现均为 `TransportError`**；E1–E6 保持 |
| 7 | 资源/清理 | **PASS** | F1/F1b、F2/F2b、F3、F4 保持 |

## R2-C. F-01 / F-02 / F-03 / F-04 / O-01 闭合状态

| 编号 | 状态 | 复核结论与证据 |
|---|---|---|
| **F-01**（IPC 超长帧未捕获异常/无 error 帧） | **FIXED** | `_handle_connection` 已把 `_recv_frame` 纳入 try，`_send_frame` 失败吞 `OSError`。实测：发 4 字节头 `32MB+1` → 客户端收到 `{"status":"error","error":"IPC frame too large",...}`，`threading.excepthook` 未捕获任何异常。证据 `attack_result.json#E7`、`self_check.json#fix_regression`。 |
| **F-02**（IPC stop 后抛原生 OSError） | **FIXED** | `IpcPlanTransport.execute` 将 `OSError/TimeoutError` 包装为 `TransportError`。实测 IPC stop 后异常类型 = `TransportError`（与 HTTP 对齐）。证据 `#E9`、`self_check.json#fix_regression.ipc_stop_exception_type`。 |
| **F-03**（残缺 plan / 未知 plan 字段被转发） | **FIXED** | `from_mapping` 现校验 13 个必填字段、拒绝未知 plan 字段、recovery plan 额外允许 `recovery`。实测：残缺 plan → `TransportError: plan 缺字段 [...]`；未知字段 → `TransportError: plan 含未知字段 [...]`；合法 UndoPlan/RecoveryPlan 均 accepted。证据 `#A8/#A9/#A10/#A11/#A12`、targeted 新增两测、`red_first#R10–R12`。 |
| **F-04**（note 未回灌 C 混合裁决） | **REMAINS**（owner = 主线程，非传输缺陷） | 本轮复核时 `note.md` 仍为 620 行且写「V-URSL-3 = 延后」，无「C 混合」；裁决仅见 `.trae/documents/20261105_模块0_URSLP2b映射与混合传输.md`。主线程称将追加，本叶未改锚点。 |
| **O-01**（未知顶层信封字段 verbatim 携带） | **ACCEPT-RISK**（判定：可接受） | 顶层未知字段不影响 `plan`/键校验，executor 只消费已知键；transport「只搬运」定位下 verbatim 携带符合设计。残余风险：若未来 executor 对未知顶层键有副作用需再裁。证据 `#A7`。 |

## R2-D. 新发现（非阻断）

- **F-05（低 / 可维护性）**：`_PLAN_REQUIRED` 是 `public/schema/undo/undo_plan.schema.json#required` 的手工副本（13 键）。当前一致，但 schema 未来 MINOR 新增必填字段时，编译产物会多出该字段而被 transport 的「未知字段」规则误拒。建议加一条契约守卫测试：`set(_PLAN_REQUIRED) == schema["required"]`，或由 schema 派生。
  - 证据：`transport.py:48-64` 与 `undo_plan.schema.json:9-23` 对照；本轮 `D1` 只证编译产物合法，未钉两份 required 集合相等。
- **F-06（信息 / 设计内）**：transport 仍不校验嵌套语义（`target.reason`、`legs` 元素类型、枚举值等），仅做 13 顶层键 + `legs` 键名 + `target.seq/root/coverage` 存在性。与主线程声明「不做语义编译/不校验语义值」一致；如需更强边界，应走完整 JSON Schema 校验（可能引入对 recover plan 的 schema 差异处理）。
  - 证据：`transport.py:145-154`；`attack` A8/A9 仅覆盖顶层键。

## R2-E. 本轮复算命令

见 `commands.txt`（第 1–6 项）。关键：targeted 13 passed；attack 49/49；self_check ok；red_first 14/14；siblings 173 passed/12 skipped；import boundary 0/0/0/0。

## R2-F. 声明（本轮）

未修改生产/public/锚点；未起 dev；未执行 git；未自报 `task_id`；唯一写入 = 本 leaf 目录。**不宣称** URSL / P2b / V-URSL-3 整体闭合。
