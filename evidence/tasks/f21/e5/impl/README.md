# F21 E5 实施证据索引（impl/）

> 任务：F21 支线 E5（自迭代模式按钮 · E61 产品内入口 = **Blackbox 面板藏式暗红按钮**，批P3，串行于 E4 后）。
> 变更档 = `.trae/documents/20261005_模块0_E5自迭代藏式入口.md`。日期：2026-10-05。
> 纪律：popper-sword-coding（红先证两跑 / 器械自检 / mock spawn 不真拉进程）。

## 红先证两跑（红先证全案强制）

| 跑 | 文件 | 结果 | 归因 |
|---|---|---|---|
| RED #1（实现前） | `red_main.txt` | exit=1，14 failed / 2 passed：`computeSelfIterationPorts is not a function` 等导出面缺席 + E4 占位抛错（"mode='self-iteration' 由 E5（F21 批P3）填充"）+ IPC 信封 false | 分支未填充（产品红） |
| RED #1（实现前） | `red_ui.txt` | exit=1，`Failed to resolve import "../SelfIterationTrigger"` | 藏钮组件缺席（产品红） |
| RED #2（反事实判据） | `red_counterfactual.txt` | exit=1，**7/7 用例如期 `AssertionError`**（R1 args 少 `--no-kill` / R2 tag 缺 offset 段 / R3 桥钉 base / R4a 槽位落 100 档 / R4b 槽位落 offset=0 / R5 消毒缺 `EUREKA_SPECTRUM_OFFSET`〔父 "0" 劫持〕/ R6 suffix env 未注入） | 判据非恒真（区分力证明；临时文件跑毕即删） |
| GREEN（终态） | `green_main.txt` | exit=0：**E5 套件 16/16 + E4 套件 22/22（38/38）** | — |
| GREEN（终态） | `green_ui.txt` | exit=0：**E5 UI 9/9（真实 Chromium）**；判别格 + 定位几何（478px/328px）+ hover 梗 + 确认流程 + 饶它一命零调用 + 失败不静默 + 门控三态 + getInfo 降级 | — |

## 回归（regression.txt）

- E4 UI 套件 **6/6** ✓（renderer-browser）。
- shared 套件 **141/141** ✓（首跑 exit=0xC0000005 = teardown 期瞬态崩、用例已全绿；复跑 exit=0 全绿——基建瞬态与产品缺陷分离登记）。
- typecheck:node **exit=0** ✓。
- typecheck:web exit=2：**15 条错误全数外部**——F19 在写面（create.f19e4 ×8 等）+ E1 遗留（idePanelHost.ts ×1，E4 批同源已登记）；**本批文件面零错误**。

## 过程中的器械缺陷登记（与产品缺陷分离，均已修在测试/组件侧）

1. main 测试 describe 标题内嵌单引号致字符串提前终止（SyntaxError）→ 改双引号（首跑 red_main 为该基建错，修复后重跑才得真产品红——已覆盖 red_main.txt）。
2. `occupySiSlots([0])` 期望算错（+200 应为 +100）→ 修正（槽 0 占 → 槽 1=20100）。
3. runtime_ports.py 契约正则漏匹配 `int(si.get(...))` 右括号 → 修正正则。
4. UI 断言「c2.innerHTML 为空」写错（容器内含 PanelStub 兄弟）→ 改断言按钮缺席。
5. antd Modal 关闭后 DOM 残留（display:none 不卸载）→ **组件侧**补 `destroyOnHidden`（E4 Popover 同款先例，产品行为修正非测试放水）。

## self-iteration spawn 最终形状

```
python start_dev.py --self-iteration --no-kill
  cwd   = <工程根>（getProjectRoot()，env EUREKA_PROJECT_ROOT 优先）
  env   = {...process.env（继承）
           - 全族消毒 25 键（INSTANCE_STATE_ENV_KEYS，EurekaInstanceLauncher.ts:272）：
             EUREKA_SPECTRUM_OFFSET / EUREKA_INSTANCE_TAG / EUREKA_SELF_ITERATION /
             EUREKA_SELF_ITERATION_SUFFIX(陈值) / EUREKA_{VITE,CDP,API,KERNEL,BRIDGE}_PORT /
             EUREKA_KERNEL_BASE_URL / EUREKA_BRIDGE_HOST / EUREKA_BRIDGE_BASE_URL /
             EUREKA_LEDGER_PATH / EUREKA_SUBMISSION_LEDGER_PATH / EUREKA_BRIDGE_LOG_DIR /
             EUREKA_BRIDGE_STDERR_PATH / EUREKA_BRIDGE_GUARDIAN_EVENTS / EUREKA_KERNEL_CONFIG_PATH /
             EUREKA_DEV_USER_DATA / EUREKA_BRIDGE_SIDECAR_PATH / EUREKA_RUNTIME_PORTS_FILE /
             XDG_{DATA,CACHE,CONFIG,STATE}_HOME
           + EUREKA_PROJECT_ROOT=<工程根>
           + EUREKA_SELF_ITERATION_SUFFIX=<i>（i∈{0..19}；子进程 flag→env→_rp.offset() 自推 20000+100i）}
  opts  = { windowsHide: true, detached: true, stdio: 'ignore' } + unref()（句柄留存 + exit/error 落日志）
```

flag 实读契约：`--self-iteration` = `start_dev.py:328-329`（argparse）；内部自设
`EUREKA_SELF_ITERATION=1` = `:240-241`（先于 `:242` offset 计算）；offset env 优先 +
`20000+suffix*100` 推导 = `test_reports/lib/runtime_ports.py:54-68/:61-67`；per-service 口
env 优先 = `runtime_ports.py:132-142`（消毒必要性原文，均有 TS 实读断言在档）。

## 槽位选取算法（一句话）

单次 netstat LISTEN 快照上，取候选 N∈{20000, 20100, …, 20000+19·100}（20 档，谱
self_iteration.offset + scan_limit 口径）中使 **五口**（vite/cdp/api/kernel/bridge = base+N，
桥独占也避让）全空闲的最小 N；全占 fail-loud（`EUREKA_SPAWN_NO_FREE_OFFSET`）；
**结构性 ≥20000 ⇒ 永非 offset=0**（0 档清场面含 23333 红线，候选起点 + 结果显式校验双保险）。

## 改动文件清单（file:line，行号为终态）

新增：
- `cherry-studio-v1.9/src/renderer/src/pages/agents/components/SelfIterationTrigger.tsx`（217 行；测量 :58 / 组件 :66 / 暗红钮 :153 / tooltip :175-185 / Modal :186-216）
- `cherry-studio-v1.9/src/main/services/__tests__/EurekaInstanceLauncher.f21e5.test.ts`（16 用例）
- `cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/SelfIterationTrigger.f21e5.test.tsx`（9 用例）

填充（E4 预留位，regular 路径零改动）：
- `cherry-studio-v1.9/src/main/services/EurekaInstanceLauncher.ts`（379→512 行；computeSelfIterationPorts :220 / selectSelfIterationOffset :239 / INSTANCE_STATE_ENV_KEYS :272 / buildSelfIterationSpawnEnv :306 / previewSpawn :389 / spawnInstance :410 / self-iteration args :421；`bridgeShared` 类型拓宽 `true`→`boolean`；占位 assertModeImplemented 移除）

触点（最小追加式）：
- `src/renderer/src/pages/agents/blackboxHost.ts:44`（import）+ `:297`（面板 wrapper 兄弟挂载；f9 add-only 纪律，带登记注释）
- `vitest.config.ts:168-169`（renderer-browser include +1，E4/F18 同款先例）
- `src/main/services/__tests__/EurekaInstanceLauncher.f21e4.test.ts`（3 条占位断言按 E4 预留路径升级 :235-245/:262-272/:340-352 同区域；新断言强于占位断言，E4 其余 19 条零改动）

**零新 IPC**：`IpcChannel.ts` / `ipc.ts` / `preload/index.ts` 零改动（preload `spawnInstance(mode)` 参数位 E4 已留）。

## 零副作用声明

全程未真 spawn 任何进程（测试 DI mock spawnChild）；23333 与在跑 dev 实例未触碰；任何路径未
触发 offset=0 清场；`public/**` 零触碰；模块8/模块10 零文件改动、模块8 dist 未重建；E4 面
（AgentNavbar/SpawnInstanceButton）零改动；F18/F19/F20 在写文件未触。
