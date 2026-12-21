# D1 完整性 / 写面 / 冻结区段证据

## 1. sha256 前后（`p0/sha256_pre.txt` / `p4/sha256_post.txt`）
| 文件 | PRE | POST | 结论 |
|---|---|---|---|
| EAS `EurekaAgentService.ts` | `DF742BAF…1365BA` | `97E902B5…B1E9CE` | 按设计改动 |
| OCM `OpenCodeKernelManager.ts` | `0E9AE5CC…04EE8` | `0E9AE5CC…04EE8` | **未改动（哈希一致）** |

## 2. 原文件精确重建（强证）
- 对**改后** EAS 施加 8 处逆变换（resolver 块→旧 const 行；5 消费点 baseUrl→KERNEL_MIRROR_BASE_URL；2 处注释回退），
  生成 `EurekaAgentService.reconstructed_original.ts`（已删除，不留在产品树）。
- `reconstruct_original.py` 输出：`RECON_SHA256 == PRE_SHA256 == DF742BAF…1365BA`，`MATCH=True`。
- ⇒ 证明改动**恰好**为本叶声明的 8 处逆操作的镜像；无其它隐式改动。

## 3. R15 冻结区段未触碰（`verify_frozen.py`）
- diff hunk（orig→cur）：唯一改动点 orig 行 ∈ {8194,8195, 9253, 9522, 9697, 9806, 9837, 9864, 9901,9902, 9912}，**全部 ≥8194**。
- 冻结区段（orig 坐标）逐段**原文逐字仍存在于当前文件**：
  - `mirror-body` 4243-4540 → present=True
  - `stop-fresh-probe` 4573-4641 → present=True
  - `stop-fresh-bounded` 4644-4765 → present=True
  - `120ms-TTL` 4942-4946 → present=True
  - `stopGovernanceChild-head` 6500-7000 → present=True
- 且 4946→8193 之间**零 diff hunk**（stopGovernanceChild 全段覆盖）。`RESULT_FROZEN_INTACT=True`。
- 注：D1 改点 8194/9253/9522/9697/9806/9837/9864/9901/9902/9912 **均在冻结区段之外**。

## 4. 本叶写入文件清单（仅以下，`modules/**` 与参考仓源码未写）
产品（cherry-studio-v1.9，T-cherry-main 写权）：
- `src/main/services/agents/services/EurekaAgentService.ts`（resolver + 5 点统一 + 计数器 + 2 注释）
- `tests/main.setup.ts`（**测试夹具**：未设 env 时提供 `http://127.0.0.1:4096`；非产品默认；见下 §5）
- `src/main/services/agents/services/__tests__/EurekaAgentService.d1KernelBaseUrl.test.ts`（新增单测）
证据（test_reports）：
- `test_reports/f702/d/d1/run-20261125T172608Z/**`（p0/p1/p2/p3/p4、脚本、日志）

**未写**：`OpenCodeKernelManager.ts`（哈希证未改）、`modules/**`（无任何写操作）、`public/**`、`.eureka/**`、
EAS 冻结区段（§3）、`session/*.py` 等 T-exec 面。

## 5. `tests/main.setup.ts` 夹具说明（为什么 + 边界）
- 背景：既有主进程测试以 `127.0.0.1:4096` 的 fetch mock 验证核镜像读面/stop 级联 kernel 腿，从不显式设
  `EUREKA_KERNEL_BASE_URL`（旧代码默认 4096）。D1 后 env 变为必需，这些测试会因 resolver 抛错而红（已实证 5 文件/17 用例）。
- 处理：在共享主进程 setup 显式设测试基准基址（env 未设/空时）——**测试夹具，不是产品默认**；产品代码路径无 4096 回落（§1/§2 已证）。
- 不影响 fail-closed 验证：`EurekaAgentService.d1KernelBaseUrl.test` 自行 `delete`/`set` env 后 `vi.resetModules` 重求值，s2/s3/s5 仍严格验证 fail-closed（GREEN 7/7）。
- 回归：`p3/regression_final.txt` 16 文件 / 191 tests 全 PASS。

## 6. 副作用审计
- 仅动 EAS 8194/9253/9522/9697/9806/9837/9864/9901-9902/9912 区段（全部 >8000，冻结区外）。
- 无新增固定 sleep；无新增 `setInterval`/轮询。
- 未触 `OpenCodeKernelManager.ts` 的 lease/canonical 探测逻辑（文件哈希不变）。

## 7. 静态 lint（oxlint，`p4/oxlint_raw.txt`）
- 命令：`python run_pnpm.py exec oxlint <EAS> <单测> <tests/main.setup.ts>`。
- 结果：仅 4 处告警/错误行 **7370 / 8201 / 10046 / 10084**——均为 EAS **既有**代码，**不在本叶新增/改动行内**
  （`MY_LINES_FLAGGED: NONE`）；新增单测与 setup.ts 无告警。
- 注：`typecheck:node`（tsgo 全 node 项目）属重载，按 §4.16 时间/资源纪律未在本叶执行；改动为简单类型安全代码
  （global `URL`/`trim`/`replace`/显式 `string` 返回），已由 vitest transform + 191 回归用例覆盖编译/运行。
