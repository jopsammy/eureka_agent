# 叶 W3 报告 —— guardian 泄漏修复（全隔离 offset 冷启 guard 写 root / `--stop` 清不到）

> 作者：叶 W3（guardian 泄漏修复，独立闭合单元）。上级：prewarm 加速组中层语义层。
> 日期：2026-12-04。组级基线：`.trae/documents/20261204_模块0_prewarm暖机加速.md` §6.1/§6.3/§6.4/§6.5。
> 本叶**不声称**通道 B / MDLT / 人类活测通过；仅提供通道 A 单测 + 全隔离 offset 真实 live 证据。

## 一、根因（已核实源码）

- `KernelRuntimeProvider.ts::buildColdStartArgs`（原 484–499）冷启 argv 只传
  `--backend/--port/--truth-db/--provider-contract/--model-ref`，**从不传 `--guard-path`/`--lease`**。
- `u0_kernel_standalone.launch_detached` 以 `sanitize_guard_env(os.environ)` 拉起 guard 子进程，
  该函数剔除 `kg.INSTANCE_ENV_KEYS`（含 `EUREKA_KERNEL_STANDALONE_GUARD_PATH` /
  `EUREKA_KERNEL_LEASE_PATH`）；`_forward_args` 也只在 `args.guard_path/args.lease` 显式存在时才转发。
- 结果：guard 子进程回退 `kg.DEFAULT_GUARD_PATH` = **root** `test_reports/kernel_standalone_guard.json`（lease 同理落 root）。
- `start_dev --stop` 的 `_full_isolation_guard_stops` 读**实例**路径
  `test_reports/instances/<tag>/kernel/kernel_standalone_guard.json`（不存在）→ 清不到 →
  guardian 存活并 respawn 核；下一轮 prewarm 的 `kernel` 步骤退化为 ~14ms attach（污染测量）。

## 二、修法：方案 (a)（组合中的最小可验证项；未采用 (b)）

- **选定 (a)**：`buildColdStartArgs` 定向冷启（有显式 base，prewarm 全隔离路径即此分支）显式下发
  `--guard-path <this.guardRecordPath>` 与 `--lease <leasePath>`（`leasePath` = `resolveLeasePath(env)`）。
  均与 provider 自身 `guardRecordPath` / `defaultStopOwned`（`disposeOwned`→`--stop`）同源。
- **未采用 (b)（start_dev full 清理兜底回收 root 记录）**：(a) 已使 guard **不再写 root**，
  root 记录不再被私有实例占用，无残留需要兜底回收；(b) 需在 root 记录里按 offset/canonicalPort
  反推归属，存在跨支线误回收风险（与 §4.15 纪律相悖）。故不加 (b)，保持改动最小。
- **未改 `disposeOwned` 主体**：其 expected/current 比对依赖 `--guard-path`（`defaultStopOwned`
  读同一 env `EUREKA_KERNEL_STANDALONE_GUARD_PATH`）与 `readGuardPid`（读 `this.guardRecordPath`）。
  二者与冷启 argv 现已同源，无需改主体。

### 改动位置

- `cherry-studio-v1.9/src/main/services/KernelRuntimeProvider.ts`
  - `coldStart()` 调用点（约 394）：`buildColdStartArgs(env, leasePath, target)`。
  - `buildColdStartArgs()`（约 492–510）：新增 `leasePath` 参数；target 分支追加
    `--guard-path this.guardRecordPath` / `--lease leasePath`；`!target` 分支仍保持最小 argv（向后兼容）。
- `cherry-studio-v1.9/src/main/services/__tests__/KernelRuntimeProvider.test.ts`
  - 新增 describe「W3 guardian 泄漏修复（--guard-path/--lease 同源）」2 个用例。

## 三、红先证（两跑制）

| 阶段 | 文件 | 结果 |
|---|---|---|
| RED（旧实现，临时还原 `buildColdStartArgs` 后跑终版测试） | `01_red_new_test_pre_fix.txt` | 2 failed / 10 skipped，`expected -1 to be greater than or equal to 0`（`args.indexOf('--guard-path') === -1`） |
| GREEN（修复后跑终版测试） | `02_green_new_test_post_fix.txt` | 2 passed / 10 skipped，RC=0 |
| 回归（整文件全部用例） | `03_regression_full_file.txt` | 12 passed，RC=0 |
| typecheck（`tsgo --noEmit -p tsconfig.node.json`） | `04_typecheck_node.txt` | `KernelRuntimeProvider.ts` **零错误**；仅 2 个**预先存在、与本改动无关**的错误（`idepanel/traceAggregator.ts`、`blackbox/__tests__/export.test.ts`） |

> RED 的产生方式：先写入测试在修复前跑得 RED（早期版本因全局 `node:fs/os` mock 报 tmpdir，
> 已改为不依赖真实 FS 的纯 argv/注入式用例）；随后临时还原修复、跑终版测试取得上述 RED，
> 再恢复修复跑 GREEN/回归。修复源文件哈希：`72598AD202FD65B8C620BF75E2B9D625`（MD5）。

## 四、全隔离 offset live 证据（脚本：`leafW3_live.py`）

- offset **236**（避开 1~10；沿用既有 `out-offset-236` 构建面），`EUREKA_ISOLATION=full`、
  `EUREKA_LAZY_RUNTIME=1`、`EUREKA_PREWARM=1`、`EUREKA_TARGET=chatbox`。
- 共享核 23336（root guardian pid **25568**）全程未被触碰；未重启/未杀共享核/桥。
- 原始行：`live_rows.jsonl`；事件快照：`live_ev/runtime_round{1,2}.jsonl`；stdout：`live_ev/parent_round{1,2}.txt`。
- 构建确认：dev 模式重建后 `out-offset-236/main/index.js:717845` 含
  `if (this.guardRecordPath) args.push("--guard-path", this.guardRecordPath)`——live 确由修复代码驱动。

| 判据 | round1 | round2 |
|---|---|---|
| kernel 步骤 status / duration | ok / **7377ms（真冷启，非 attach）** | ok / **7453ms（下一轮再次真冷启）** |
| bridge / 总 prewarm | ok 5082ms / 7403ms | ok 5032ms / 7473ms |
| 实例 guard 文件写入 | `instances/dev-236/kernel/kernel_standalone_guard.json`，pid 35316 | 同路径，pid 21928 |
| root guard pid（前/运行后/stop 后） | 25568 / 25568 / 25568（**未被私有实例占用**） | 25568 / 25568 / 25568 |
| `start_dev --stop` rc | 0 | 0 |
| stop 后 30s 轮询 kernel 端口重开 | `[]`（**无 respawn**），open_now=False | `[]`（**无 respawn**），open_now=False |
| stop 后本实例残留进程 | `[]` | `[]` |

- 运行后复核：私有端口（vite/cdp/api/kernel/bridge/hsg of offset236）全 Free；shared kernel 23336 仍 open；
  root guardian 25568 仍 alive；无 dev-236 残留进程。
- live 总墙：21:08:08 → 21:11:06 ≈ 178s（单次运行 < 300s 上限；脚本内 hard deadline 280s）。

## 五、残差与风险

1. **既有 root 记录**：`test_reports/kernel_standalone_guard.json` 当前由**共享** root guardian
   （pid 25568）合法持有；本修复不清理它（也不应清理）。历史被私有实例写入的 root 脏记录若存在，
   属一次性环境残渣，不在代码修复范围；如确需清理须人工确认 root guardian 归属后再处置。
2. **无租约（no-target）冷启分支**：`buildColdStartArgs` 的 `!target` 分支保持最小 argv 未加
   `--guard-path/--lease`（沿用文档既定「无显式 base 保持最小 argv」语义）。default 后端（prokaryon）
   全隔离 prewarm 走 target 分支（`EUREKA_KERNEL_BASE_URL` 注入），本泄漏路径已覆盖；
   若未来出现「无显式 base 的全隔离冷启」路径，需评估是否同样透传（当前不存在该路径）。
3. `deps.guardRecordPath` 仅测试注入用；生产未覆盖，`defaultStopOwned` 与冷启 argv 同源成立。
4. 本叶**不声称**通道 B / MDLT / 人类活测通过。live 仅覆盖「guard 路径 + stop 无 respawn + 下轮真冷启」，
   未覆盖多轮并发/资源门 OOM 等（属组级/独立验证叶关注）。

## 六、回退

- 还原 `KernelRuntimeProvider.ts`：`coldStart` 调用点改回 `buildColdStartArgs(env, target)`；
  `buildColdStartArgs` 去掉 `leasePath` 参数与末尾两条 `args.push`；删除测试文件新增 describe。
- 单函数级、独立可回滚。
