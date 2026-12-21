# F701 / R13.5 — 叶 P3 报告：cherry 主进程不再触碰旧核 4096（prokaryon 后端）

> 角色：叶 P3（单闭合）。纪律：popper-sword 骨架 → popper-sword-coding → G0(lelouch) 已逐字召回。
> 时间墙：单命令 ≤300s / 总 ≤20min（实际全部命令 7.5s + 3.4s + 4.0s，远低于墙）。
> 未改 U0 / prokaryon / public/ / `r12_equiv3` / 23333 / 4096 / 8770；未重启共享核/桥；未 git。

## 0. 实况前置核查（重要移交项，非本叶写面）

用 `psutil` 只读实采 dev-51 在场进程环境（2026-11-13 09:14 前后）：

| 进程 | PID | 关键 env |
|---|---|---|
| cherry dev `node.exe`（vite，5224） | 16712 | `EUREKA_KERNEL_BASE_URL=http://127.0.0.1:4096`；**无 `EUREKA_KERNEL_BACKEND`**；`EUREKA_SPECTRUM_OFFSET=51`；`EUREKA_BRIDGE_PORT=8771` |
| cherry dev `electron.exe`（9384） | 40260 | 同上（无 `EUREKA_KERNEL_BACKEND`，base=4096） |
| bridge `python.exe`（8771） | 41592 | `EUREKA_KERNEL_BACKEND=prokaryon`；`EUREKA_KERNEL_BASE_URL=http://127.0.0.1:23336`；`EUREKA_BRIDGE_BIND_MODE=strict` |

⇒ **代码门已就绪但实况不会自动生效**：prokaryon env 只注入到了 bridge，未注入到 cherry dev 进程树；
且 cherry dev 的 `EUREKA_KERNEL_BASE_URL` 现为 **4096**（旧核）。因此：

1. 必须在启动器/launcher 层把 `EUREKA_KERNEL_BACKEND=prokaryon` 与
   `EUREKA_KERNEL_BASE_URL=http://127.0.0.1:23336` 一并注入 **cherry dev 进程**（当前不在本叶写面，
   属 launch wiring / A0 复跑前置）；
2. 若只注入 backend 而不改 base，本门会以 4096 作为 prokaryon base 返回（`skipped=true` 日志会显式
   打出 baseUrl，可被审计），下游 `KERNEL_MIRROR_BASE_URL`（`EurekaAgentService.ts:8770`）仍指向 4096
   ——这是另一条待闭口径，需 lead 决定是否统一由 spring 注入点收敛。

## 1. 改动文件 / 行数 / file:line

| 文件 | 行数 | 说明 |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts` | 970 → **1051**（+81 净增；5 行改写 = 类型/签名） | 后端门 + helper + 返回面 |
| `cherry-studio-v1.9/src/main/services/__tests__/OpenCodeKernelManager.r13_5.test.ts` | **新增 206 行** | 5 用例（含红先证） |
| `test_reports/f34/r13_5/wiring_fix/p3/run_{vitest,typecheck,typecheck_clean}_r13_5_p3.py` | 新增 | F40 适配器唯一入口运行脚本 |

关键落点（file:line）：

- `OpenCodeKernelManager.ts:224` `export type KernelBackend = 'opencode' | 'prokaryon'`
- `OpenCodeKernelManager.ts:227` `resolveKernelBackend()`（`trim().toLowerCase() === 'prokaryon'`）
- `OpenCodeKernelManager.ts:232` `resolveProkaryonKernelBaseUrl()`（trim + 去尾 `/`；空 = 缺失）
- `OpenCodeKernelManager.ts:240` `export interface KernelReadyResult`（add-only）
- `OpenCodeKernelManager.ts:301` `inFlightReady: Promise<KernelReadyResult> | null`
- `OpenCodeKernelManager.ts:332` `ensureReady(): Promise<KernelReadyResult>`
- `OpenCodeKernelManager.ts:346-351` `ensureReadyInternal` 首行 prokaryon 门
- `OpenCodeKernelManager.ts:384-408` `skipForProkaryonBackend(stage)`（fail-closed + info 日志）
- `OpenCodeKernelManager.ts:661-664` `ensureRunning` 防御性门
- `OpenCodeKernelManager.ts:736-739` `restart` 防御性门

**调用点适配**：`EurekaAgentService.ts:1242 await openCodeKernelManager.ensureReady()` 只 await、不消费返回
形状；`src/main/ipc.ts:698` 同。故**无需改动**（返回面 add-only，opencode 路径形状逐字不变）。

## 2. 门控条件与返回形状

**门控**（与 U0 `u0_kernel_adapter.kernel_backend()` 同口径）：

```
(process.env.EUREKA_KERNEL_BACKEND ?? '').trim().toLowerCase() === 'prokaryon'
```

命中时：**不 spawn / 不 attach / 不探测 `/api/health`（含 4096）/ 不 syncAllProviders（旧核全局 config）/
不 madoka 编译 / 不 reload**。`EUREKA_KERNEL_BACKEND` 缺省、`opencode`、未知值 → 原路径逐字执行。

**返回形状**：

```ts
// prokaryon
{ restarted: false, providers: 0, backend: 'prokaryon', baseUrl: '<EUREKA_KERNEL_BASE_URL>', skipped: true }
// opencode（缺省）——与改前完全相同，不新增字段
{ restarted: <bool>, providers: <number> }
```

**设备性防御**：`EUREKA_KERNEL_BASE_URL` 缺失 / 空白 → `throw new Error('kernel backend=prokaryon 需要显式
EUREKA_KERNEL_BASE_URL（fail-closed：不得回落旧核 4096）…')`，并 `logger.error(...)`；**不回落 4096**。

## 3. 日志原文样例

info（prokaryon 门控命中，`stage` ∈ `ensureReady|ensureRunning|restart`）：

```
kernel backend=prokaryon — skip opencode kernel spawn/attach/health probe (旧核 4096 不在路径) { backend: 'prokaryon', baseUrl: 'http://127.0.0.1:23336', skipped: true, stage: 'ensureReady' }
```

error（缺 base，fail-closed）：

```
kernel backend=prokaryon 缺少显式 EUREKA_KERNEL_BASE_URL（fail-closed：不回落 4096） { backend: 'prokaryon', baseUrl: '', skipped: true, stage: 'ensureReady' }
```

（以上由测试 `loggerService.info` spy 断言 `entry[1]` `toMatchObject({backend,baseUrl,skipped:true})` 覆盖。）

## 4. 红先证 + 测试 / RC

**缺陷锚（红侧真实波形）**：`test_reports/f34/r11/harness/dev51_r11_stdout.log:1070210`
`[OpenCodeKernelManager] shared kernel healthy — attached (attach-only; no spawn/kill) { port: 4096 }`
（bridge backend=prokaryon→23336；新会话在 23336=200、4096=404）。

**红先证（变因对照/消融，非纸面）**：同一 env（`EUREKA_KERNEL_BASE_URL=http://127.0.0.1:23336`）**摘掉
backend 门**（≈改前实现）→ 实测产生 `GET http://127.0.0.1:4096/api/health` 探测 + `execFileSync`（madoka
编译）1 次；对「零探测」的反事实期望 `expect(() => expect(preUrls).toEqual([])).toThrow()` 必须抛
`AssertionError`。随后同 env + 显式 `backend=prokaryon` → 零探测、零 sync、零 spawn（绿侧）。

**测试结果**（vitest 3.2.4 / main project，单文件）：

```
Test Files  1 passed (1)
     Tests  5 passed (5)
  Duration  1.14s
```

5 用例：① prokaryon 零 spawn/attach/探测 + 显式句柄 + info 日志（trim/大小写不敏感 + `resolveKernelPort`
注入即炸的器械自检）；② `ensureRunning` 直调防御性门；③ 缺 base（含空白）fail-closed；④ backend 缺省
原路径（`syncAllProviders` 1 次 + 4096 health 探测 + `toEqual({restarted:false,providers:0})` 形状不变）；
⑤ 红先证变因对照。

**证据**：`test_reports/f34/r13_5/wiring_fix/p3/evidence_final/`（最终态复跑：summary.json `counts={PASS:2}`；
vitest `stdout.log` 5/5、typecheck `stdout.log` rc=0）；`evidence_rerun2/` 为同命令首次全量运行
（vitest `resources.json` 1287.9MB / typecheck 1487.4MB，均在 1536 上限内）。

**既有核管家回归**（逐文件单跑，避免多文件进程树 RSS 超限）：

| 用例文件 | 结果 | 证据 |
|---|---|---|
| `OpenCodeKernelManager.u4b.test.ts` | PASS 19/19（ensureReady / ensureRunning / restart 的 attach-only 语义全绿） | `evidence_regress_u4b/` |
| `OpenCodeKernelManager.test.ts` | PASS 2/2 | `evidence_regress_base/` |
| `OpenCodeKernelManager.r92b.test.ts` | PASS | `evidence_regress_r92b/` |
| `OpenCodeKernelManager.siConfig.test.ts` | PASS | `evidence_regress_siConfig/` |
| `OpenCodeKernelManager.providersReadFailure.test.ts` | BLOCKED(resource_rss_high，两次；非产品红) | `evidence_regress_providers*/` |

> 6 文件合并跑（`--script-arg OpenCodeKernelManager`）进程树 RSS 1560.9MB > 1536 上限 → BLOCKED(resource)
> （`evidence_kernel_regression*/`）；故拆为逐文件单跑。`providersReadFailure` 与本次改动无交集
> （只测 provider 读取失败面），资源受限未取得绿证，如实登记 BLOCKED，不写成 PASS。


## 5. typecheck:node 结果与基线错误

- 官方命令等价（经适配器）：`node <cherry>/node_modules/@typescript/native-preview/bin/tsgo.js --noEmit -p
  tsconfig.node.json --composite false` → **rc=0，零诊断**（STDOUT/STDERR 皆空，elapsed 2.2–3.4s）。
- 基线错误 `EurekaAgentService.R9BusContract.test.ts:140`（TS18046 `service.invoke`）：当前文件该行内容
  已发生变化（现为 `const chunk = …`，`service.invoke` 在 ~L144 且类型正常），**该基线错误在当前代码不存在**；
  本次 rc=0 ⇒ **未新增错误**且基线为空。
- 干净全量复核（`--tsBuildInfoFile` 指向新文件，强制全程序检查）：进程树 RSS ~1.55GB 超适配器
  `--rss-limit-mb 1536` 上限 → **BLOCKED(resource_rss_high)**（两次一致，`avail` 13.7GB 充足、非产品红）。
  按 AGENTS §4.13 例外条款不得再提高上限，故以官方增量命令结果为准；增量 run 已刷新
  `.tsbuildinfo/tsconfig.node.tsbuildinfo`（mtime = 运行时刻）且含新测试文件名 ⇒ 新文件确被纳入程序。

## 6. 风险

1. **opencode 默认路径逐字不变**：门控不命中时执行序列与改前一致；`KernelReadyResult` 为 add-only，
   既有 `OpenCodeKernelManager.u4b.test.ts:331` 的 `toEqual({restarted:false,providers:1})` 仍精确通过；
   新增用例 ④ 以 `toEqual({restarted:false,providers:0})` + `not.toHaveProperty('backend')` 钉住形状。
2. **prokaryon 下跳过 provider 同步**：provider/model 由 prokaryon 侧 `EUREKA_KERNEL_DEFAULT_MODEL` 承载
   （U0 P2 已实现）；旧核 `~/.config/opencode/opencode.json` 不再被 prokaryon 模式改写。
3. **`onReady` 监听者仍收一次通知**：门控放在 single-flight 内部（非入口），DK-1 回填/委派再武装在
   prokaryon 下照常触发；回填源 `KERNEL_MIRROR_BASE_URL` = `EUREKA_KERNEL_BASE_URL`（同源）。
4. **fail-closed 抛错面**：缺 `EUREKA_KERNEL_BASE_URL` 时 `runInvocation` 以 error 终态失败（带可行动
   文案），不会静默挂起或回落 4096——属预期失败关闭，不是降级。
5. **未覆盖**：`EUREKA_KERNEL_BACKEND=prokaryon` 的端到端 dev 复跑（属 A0-wiring 复跑范围），本叶仅
   交付单测 + typecheck；现场日志验证待 A0 复跑确认。
6. **实况前置缺口（见 §0，阻断现场绿证）**：cherry dev 进程树当前无 `EUREKA_KERNEL_BACKEND`、且 base=4096。
   本叶代码门只能在「launcher 向 cherry dev 注入 prokaryon env」后生效；在此之前，live 日志仍会出现
   `attached … { port: 4096 }`，**不得把本叶单测绿证当作现场闭合**。
