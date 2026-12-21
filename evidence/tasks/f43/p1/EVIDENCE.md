# f43 P1 证据汇总（run-scoped 手工记录）

> 本波为通道 A（主进程机械化单测）本机执行；正式执行入口纪律 §4.13 适用于真实系统活测（P2/P3）。
> 工具链约束：本机 PowerShell 直调 node.exe 被拦截，以下命令一律经 Python subprocess 调 node.exe。

## 1. GREEN（全量 15/15）

命令：
```
python -c "import subprocess; subprocess.run(['node','node_modules/vitest/vitest.mjs','run','--project','main',
 'src/main/services/__tests__/EurekaRuntimeManager.test.ts',
 'src/main/services/__tests__/EurekaRuntimeManager.ipcContract.test.ts'],
 cwd=r'D:\eureka_agent\cherry-studio-v1.9')"
```
结果：
```
✓ src/main/services/__tests__/EurekaRuntimeManager.ipcContract.test.ts (4 tests)
✓ src/main/services/__tests__/EurekaRuntimeManager.test.ts (11 tests)
Test Files 2 passed (2)
     Tests 15 passed (15)
```

覆盖：
- 默认回滚 `EUREKA_LAZY_RUNTIME=0` → blocked(lazy_runtime_disabled)，零 provider 调用、零事件；
- 资源门 avail<6144 → blocked(resource_gate)，零 provider 调用；
- 单飞：prewarm+click 合并同一 operationId、每步只跑一次、最终 ready；
- 幂等：ready 后重复 ensure 不触 provider、operationId 不变；
- configFingerprint 变化：新 operation + 旧 owned disposeOwned 被调；
- 不假绿：prewarm degraded / step failed / provider_not_implemented blocked / governance 缺 firstPromptAccepted → 均不 ready；
- 取消：AbortSignal → cancelled，disposeOwned 不调用（不杀 owned）；
- 事件：seq 从 1 连续、schema/run_id 恒定、terminal 唯一且末尾；
- IPC：main 常量 == preload 源码字面量、handler 注册幂等且 3 通道、默认关闭 ensure 信封 blocked。

## 2. RED 先证 A（资源门）

变异：`if (avail < this.resourceGateMb)` → `if (false && avail < this.resourceGateMb)`
命令加 `-t 资源门`
结果：`expected 'prewarmed' to be 'blocked'`（RED）。还原后重新绿。

## 3. RED 先证 B（governance 硬化）

变异：`if (name === 'governance' && ...)` → `if (false && name === 'governance' && ...)`
命令加 `-t "governance 缺 firstPromptAccepted"`
结果：`expected 'ready' not to be 'ready'`（RED）。还原后全量 15/15 GREEN。

## 4. 类型检查

命令：
```
python -c "import subprocess; subprocess.run(['node',
 'node_modules/@typescript/native-preview/bin/tsgo.js','--noEmit','-p','tsconfig.node.json','--composite','false'],
 cwd=r'D:\eureka_agent\cherry-studio-v1.9')"
```
结果：新增/修改文件无错误；仅 `src/main/services/idepanel/traceAggregator.ts(308,11): TS2322`（既有、与 P1 无关）。
