# wave-4B 红队对抗报告（R1/R2/R4/R5/R6）

> 角色：核鲁棒性根修 wave-4B 验证叶（红队对抗 + MDLT 案卷/预检）。
> 纪律：只读探针 / 单测 / 预检；**未重启 / 未 kill / 未构建 / 未跑整机 live**。
> 生成日：2026-12-10。证据目录：`test_reports/wave4_redteam_20261210/`。

## 一、结论速览

| 不变量 | 红队是否打穿 | 依据（见下） |
|---|---|---|
| **R1** 终态 failed 必带合法 error_code（append/terminal 两处 + `_terminal_cause` fail-closed） | **否（未打穿）** | 3 类攻击全被拒；移除强制变体 RED 证明非恒真 |
| **R2** 有码失败绝不谎称「检查 API Key」；缺码→MISSING | **否** | model_http_500 非 null 不含 API Key；`describe('')==MISSING`；`TX_WEIRD` 含原码 |
| **R4** stderr 分级 + gateState fail-closed（行为不变） | **否** | Traceback→error、INFO 不进 warn、文件写流保留；3×不可达仍 available:false |
| **R5** 无订阅者丢帧非静默（drop-record + 告警） | **否** | 无订阅→record+alert；有订阅→投递且零 drop |
| **R6** `compute_build` 纯函数 stale 双向；`augment_healthz` add-only | **否** | stale 双向可证真/证假；既有同名键不被覆盖 |
| **R3** | **不可判定** | 本叶任务未给出 R3 的不变量定义/判据（未虚构、未代判） |

**综合判定：R1/R2/R4/R5/R6 不变量在本轮对抗用例下均未被红队打穿（现实现全绿），且每条均有可证伪/红先证依据（非恒真）。R3 未指派判据 → 不可判定。**

## 二、红队用例集与路径

### Python（pytest）

- `test_reports/wave4_redteam_20261210/test_r1_redteam.py` — R1（14 条，含参数化）
- `test_reports/wave4_redteam_20261210/test_r6_redteam.py` — R6（15 条，含参数化）
- `test_reports/wave4_redteam_20261210/red_first_r1_demo.py` — R1 红先证两跑（RED/GREEN 对照）
- 证据：`pytest_redteam_plus_regression.txt`（41 passed，含 wave-1/3 既有回归）、`red_first_r1.out.txt`

运行：`python -m pytest test_reports/wave4_redteam_20261210/test_r1_redteam.py test_reports/wave4_redteam_20261210/test_r6_redteam.py -q`

### TypeScript（vitest, main project）

- `cherry-studio-v1.9/src/main/services/agents/services/__tests__/kernelCredentialErrors.redteam.wave4b.test.ts` — R2（8 条）
- `cherry-studio-v1.9/src/main/services/__tests__/BridgeProcessManager.redteam.wave4b.test.ts` — R4 stderr 分级（6 条）
- `cherry-studio-v1.9/src/main/services/agents/services/channels/__tests__/SessionStreamBus.redteam.wave4b.test.ts` — R5（4 条）
- `cherry-studio-v1.9/src/main/services/idepanel/__tests__/gateState.redteam.wave4b.test.ts` — R4 gateState fail-closed（3 条）
- 证据：`vitest_redteam_plus_regression.txt`（41 passed = 21 红队 + 20 既有回归）

运行：`python run_pnpm.py test:main <上述 4 文件>`

## 三、逐类 RED / GREEN 与非恒真性依据

### R1（终态 error_code 契约）

攻击集（`test_r1_redteam.py`，GREEN 现实现）：
- 直写 `append(session.terminal{reason:failed,error_code:null})` → `EUREKA_BAD_REQUEST`（拒）；
- `failed + TOOL_ROUND_LIMIT`（非 `TX_*/model_*`）→ 拒；
- `reason=completed` 却带 error_code → 拒（双向钉死）；
- `model_http_500` / `model_timeout` / `TX_*` 合法码 → 放行，cause 取真实码；
- `terminal()` failed 缺码 → 拒；`_terminal_cause('failed',None,None)` → `ValueError`。

**RED→GREEN（红先证 · 移除强制等价变体）**—`red_first_r1.out.txt`：
- GREEN（现实现）：3 类非法攻击 **全部 REJECTED**（`real_all_rejected=true`）；
- RED（`mock` 移除唯一强制点 `_assert_terminal_error_code_contract` + 恢复 `run_failed` 兜底 = 修复前等价变体）：同样载荷 **全部 ACCEPTED**（failed+null 落库、cause=run_failed）；
- `non_tautology_proven=true` —— 证明「被拒」断言能红，非恒真。

### R2（跨层文案不发明）

- `mapKernelTerminalFailure('model_http_500')` 非 null、含 `500`、**不含 `API Key`**；
- `describeKernelTerminalFailure(undefined/null/'')` = `MISSING_KERNEL_ERROR_CODE_MESSAGE`；
- `describeKernelTerminalFailure('TX_WEIRD')` 含原码；
- 8 个合法码（model_*/TX_*）不抛、非 null、含原码。
- **非恒真性**：`legacyMapper`（只认 credential_missing，其余 null）对 `model_http_500` 返回 null（=旧行为/红），现实现非 null（绿）。

### R4（stderr 分级 + gateState fail-closed）

- 裸 `Traceback`（无 `[ERROR]` 前缀）→ error（真错误不被降噪埋）；含 INFO+Traceback 同 chunk → error 胜出；
- 纯 `[INFO]` 不进 warn/error，进 debug；`[WARNING]` → warn；
- **证据不丢**：`vi.spyOn(fs,'createWriteStream')` 断言 INFO 行仍写入文件写流（分级与落盘正交）；
- gateState：连续 3 次同因不可达 → 每次 `available:false`（fail-closed 不退化为 fail-open），同因 warn 仅 1 次、后续 debug；不同 cause 各 warn；恢复→`available:true`（非粘性）。
- **非恒真性**：`legacyForward` 把 INFO 无条件 warn（=修复前/红），现实现 INFO 不进 warn（绿）。

### R5（无订阅者丢帧非静默）

- 无订阅者 publish → drop-record（计数/序号/末类型）+ `onDrop` 告警（≥2 次）；`takeDropRecord` 消费式读清；
- 有订阅者 publish → 正常投递、`peekDropRecord` 为 null、零告警；
- 跨会话隔离：A 无订阅丢帧不污染 B。
- **非恒真性**：裸 `EventEmitter` 无监听 emit → 观测面拿不到任何证据（observed 恒 0 = 静默/红），bus 场景产出可证据（绿）。

### R6（激活/版本握手）

- `compute_build(loaded=[100], current=[200])` → `stale=True`；反向 → `False`；相等 → `False`；多模块取 max；
- 空输入 / mtime 0 / 缺 mtime 键 → 不崩、stale 合理；
- `augment_healthz`：缺键时注入 contract_version/contracts/build；**既有同名键不被覆盖**（含已有 contract_version/contracts/build）；非 dict 原样返回。
- **非恒真性**：纯函数注入法——`stale` 双向（100<200 真 / 200>100 假）本身可证真证假；`stale` 恒 False 变异体对 (100,200) 返回 False，现实现返回 True。

## 四、回归

- pytest（红队 29 + wave-1 `test_failed_terminal_error_code.py` 8 + wave-3 `test_activation_handshake.py` 4）→ **41 passed**。
- vitest（红队 21 + 既有 `kernelCredentialErrors.test.ts` / `BridgeProcessManager.stderrLevel.test.ts` / `SessionStreamBus.r15.test.ts` / `gateState.failClosedLogThrottle.test.ts` 共 20）→ **41 passed，EXIT_CODE=0**。

## 五、边界与未解

- 未运行完整 `tsgo` project typecheck（需 pnpm workspace build，与「不构建」边界冲突）；vitest 成功 transform/执行相关源码，语法/导入有效，类型级完整校验标注 **未运行（推断）**。
- R3 无判据 → 不可判定（未虚构）。
- live 端到端（真实失败注入 → 真实渲染文案）属 MDLT P1–P3，当前运行栈为旧码，**BLOCKED**（见 `test_reports/wave4_mdlt_20261210/README.md`）。
