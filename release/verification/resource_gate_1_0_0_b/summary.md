# resource_gate_1_0_0_b 验证证据（2026-12-19）

人类裁决：可用内存 <3072MB 保持阻断；3072–6143MB 允许启动并显式提醒；≥6144MB 正常。作用于 EurekaRuntimeManager（dev/打包共用）。

## 执行命令与结果

1) 主进程测试（cwd = `D:\eureka_agent\cherry-studio-v1.9`，经 Python subprocess 调 node）：
`node node_modules/vitest/vitest.mjs run src/main/services/__tests__/EurekaRuntimeManager.test.ts --project main --reporter=basic`
结果：1 file / 30 tests passed（RC=0），原始输出见 `main_test.out.txt`。

2) 渲染层测试（cwd 同上）：
`node node_modules/vitest/vitest.mjs run src/renderer/src/components/Eureka/__tests__/PrewarmIndicator.test.tsx src/renderer/src/components/Eureka/__tests__/prewarmLamp.test.ts src/renderer/src/hooks/__tests__/useEurekaEngage.resourceWarning.test.tsx src/renderer/src/hooks/__tests__/useRuntimeStatus.warning.test.tsx --project renderer`
结果：4 files / 32 tests passed（RC=0），原始输出见 `renderer_tests.out.txt`。

## 覆盖要点

- `<3072`（1024）→ blocked(`resource_gate`)，不触 provider，无 warning。
- `=3072` → 允许（prewarmed/ready），带 `warning.code=resource_tight`、`warnBelowMb=6144`、`blockBelowMb=3072`；快照/事件保留 warning。
- `=4096`（3073–6143）→ 允许并带 warning；`totalMemoryMb=null` 时字段省略。
- `≥6144` → ready 且 `warning` 字段不存在，无 warn 日志。
- `null` / `NaN` 不可测量 → blocked(`resource_gate_unmeasurable`) fail-closed。
- failed 后 retry 新 operation、内存恢复 → 新快照无 warning（清理成立）。
- PrewarmIndicator：有 warning 显示 `data-prewarm-warning="1"` 区域（标题+原文/回退文案）；无 warning 不出现；旧 blocked/degraded/prewarmed 灯语义未回归。
- useEurekaEngage：ready+warning → `window.toast.warning` 文案含「系统内存偏紧 / 规模化推进可能受限」，仍成功返回 agent；无 warning 不弹；toast 缺失/抛错安全降级。
- useRuntimeStatus：warning message/avail 变化触发快照更新。
- i18n JSON 解析通过，zh-cn/en-us/zh-tw 均含 `eureka.prewarm.warning.*` 与 `eureka.runtime.resource_tight`（无占位文案）。

## 残余

- 未运行 electron-vite build / electron-builder / 重启 dev；未修改 staging/out/dist（由后续 build 叶统一刷新）。
- 未触碰 `public/**`、`.eureka/rules/**`、根 `AGENTS.md`、`current-note.md`。
