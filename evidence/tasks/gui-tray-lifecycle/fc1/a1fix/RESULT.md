# f48 A1 健康感知修复 + 重验（live）— 结果

- 日期：2026-12-04（+08:00）
- 角色：f48「A1 健康感知修复 + 重验」叶（末级执行节点；**不越级宣称 f48 闭合**）
- 权威锚点（只读）：`.eureka/.anchors/specs/f48-gui-tray-lifecycle/`（FC1 / A1 brief / J6）
- 写面：`cherry-studio-v1.9/src/main/services/EurekaBackendHealthService.ts` + 其 `__tests__`
  （`EurekaLifecycleBootstrap.ts` 无需改动：`resolveHandles` 注入签名不变）
- 三值：**A1 本叶（base URL 回退修复 + 单测 + live getHealth 重验）= 已闭合**；
  **FC1 整体 = 未闭合**（A2 托盘消费与完整 FC1 MDLT 不在本叶范围）

## 一、根因确认

上轮 live smoke（`test_reports/gui-tray-lifecycle/live/`，dev-320 full isolation）：
kernel/bridge/HSG/api 真实 `/healthz` 全 200，但 CDP `window.eureka.getHealth()` =
`gray / kernelReachable=false / bridgeReachable=false`。

根因（已确认）：`EurekaBackendHealthService` 的 `resolveHandles` 只接
`EurekaRuntimeManager.resolvedUrl()`（= `status().handles`）。start_dev 启动的实例里 runtime
manager 可能 idle/attach，`handles` 为空；服务无 env / runtime_ports / sidecar 回退 → 解析不到
baseUrl → 两个后端都判不可达 → gray。**这不是 mode 的问题**：本轮回读 `describe().mode=true`；
上轮 `mode=false` 时 `bootstrapped=true / health=gray / tray.enabled=true` 亦证明 health 已启动，
gray 由 baseUrl 解析失败造成，非模式开关禁用健康事件。

## 二、修复点（`EurekaBackendHealthService.ts`）

base URL 按优先级解析（kernel / bridge **各自独立**）：

1. `EurekaRuntimeManager.handles`（注入 `resolveHandles()`）；
2. env `EUREKA_KERNEL_BASE_URL` / `EUREKA_BRIDGE_BASE_URL`；
3. 运行期事实面：`runtime_ports_<tag>.json`（`ports.kernel` / `ports.bridge`，路径经
   portSpectrum `resolveRuntimePortsPath()`，含 `EUREKA_RUNTIME_PORTS_FILE`）→ bridge sidecar
   (`resolveBridgeActualBase()`) → 端口谱期望口（`resolveInstanceKernelPort` / `resolveServicePort('bridge')`，
   **仅最后回退**；prokaryon 不猜期望口，须由 env / runtime_ports 提供实际口）；
4. 全缺失 → 该后端 `unreachable`（探针 false；**绝不默认 200**）。

探针语义不变：任一 `/healthz` 2xx → `orange`；二者皆不可达 / 超时 / 异常 → `gray`；仅变化发事件。
导出纯函数 `resolveBackendBaseUrls()` 供可复算单测；baseUrl 归一化（trim + 去尾斜杠），数字端口
`runtime_ports` → `http://127.0.0.1:<port>`。

## 三、单测（通道 A，红先证两跑）

- **RED**（修复前）：新增反事实用例「handles 空 + env 给定 + healthz 200 → 期望 orange」→
  `vitest rc=1`，`expected 'gray' to be 'orange'`（`a1fix/RED.log`）。
- **GREEN**（修复后）：`vitest rc=0`，**23 passed (23)**（`a1fix/GREEN.log`）。
  覆盖：env 回退、runtime_ports 同实例 tag、bridge sidecar、双不可达→gray、全缺失→gray（不 fetch）、
  `resolveBackendBaseUrls` 五级优先级（handles→env→runtime_ports/sidecar→expected→缺失）+ 归一化。
- 关联回归：`EurekaLifecycleBootstrap.test.ts` / `.w41.test.ts` / `index.c4.test.ts` 全绿
  （`a1fix/related-tests.log`）。
- 类型检查：两文件隔离 `tsgo rc=0`（`a1fix/typecheck.isolated.log`）；全项目 `typecheck:node` 仅 2 个
  既有无关错误（`blackbox/__tests__/export.test.ts` 版本字面量、`idepanel/traceAggregator.ts` 联合类型），
  A1 文件 0 错误（`a1fix/typecheck.project.log`）。

## 四、live 重验（新隔离实例，offset 321）

- 模式：`--self-iteration` + `EUREKA_ISOLATION=full` + `EUREKA_SPECTRUM_OFFSET=321` +
  `EUREKA_TEST_HOOKS=1` + `EUREKA_PREBUILT_STALENESS=warn` + `--allow-no-provider`；avail 14592MB ≥ 6144。
- spawn（`spawn.json`）：`status=ready`，tag=dev-321，elapsedMs=28789；ports vite 5494 / cdp 9654 /
  api 23654(→23655) / **kernel 23657** / **bridge 9091** / hsg 9100；owner 全 owned（非共享面）。
- 真实健康（`health_matrix.json`）：kernel `/healthz` 200、bridge `/healthz` 200、hsg `/api/summary` 200、
  api `/health` 200。
- **CDP `window.eureka.getHealth()`（`cdp_gethealth.json`，本实例 cdp 9654；t0 与 +3.2s 两次一致）**：
  ```json
  { "state": "orange",
    "snapshot": { "state": "orange", "kernelReachable": true, "bridgeReachable": true, "checkedAt": 1796388449253 } }
  ```
  `describe()`：`mode=true, bootstrapped=true, health="orange", tray.enabled=true, instanceTag="dev-321"`。
  → 与 healthz 200/200 一致，**上轮 gray 误判已消除**。
- 彻底退出（`stop.json`）：`start_dev --self-iteration --stop`，`status=stopped`、`ports_released=true`；
  killed start_dev child 18428 / dev 33208 / bridge 26816 / hsg 10124；guard_stops kernel/bridge rc0；
  `health_after` 全 false。
- 零残留（`after_snapshot.json`）：7 口 5494/9654/23654/23655/23657/9091/9100 全 FREE；记录 PID
  18428/33208/26816/10124/9316 全 dead；orphans = **[]**；`runtime_ports_self-iteration-321.json` absent；
  **共享端口 23333/23336/8770/8779 前后均 FREE（未被触碰）**；avail 14592 → 17460MB。
  `OFFSET_REGISTRY.md`：321 领用行 IN USE → **RELEASED**（append-only）。

## 五、证据清单（`test_reports/gui-tray-lifecycle/fc1/a1fix/`）

`RED.log` / `GREEN.log` / `related-tests.log` / `typecheck.isolated.log` / `typecheck.project.log` /
`pre_snapshot.json` / `spawn.json` / `health_matrix.json` / `cdp_gethealth.json` / `cdp_gethealth.cjs` /
`stop.json` / `after_snapshot.json` / 本 `RESULT.md` / `result.json`（+ spawn/stop/cdp stderr 存档）。

## 六、残余 / 未闭合（显式）

1. **FC1 整体未闭合**：本叶只证「主进程 health 状态 → orange 且与 healthz 一致」；A2 托盘图标消费、
   切后端前后图标资源名取证等 FC1 MDLT 全链不在本叶范围。
2. **mode=false 场景**：本轮回读 `mode=true`；上轮 `mode=false` 时 health 已启动（非健康被禁用）。
   若「app ready 时 madoka 关闭（mode=false）→ bootstrap 跳过 → 后续 UI 切到 eureka 不再重启 health/tray」
   属 C4/生命周期再 bootstrap 域，本叶未改（写面仅 A1）；作为观察登记，交主线程/W4 决定是否追加批。
3. 本叶直接执行，**未收到 task 工具返回的 `task_id`**（不可判定；如需台账由拉起方回填）。
