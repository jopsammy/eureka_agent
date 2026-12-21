# FC13 独立验证报告 · f29 追加波 W6-D（FC13 UI 接线与时机）

- **验证叶**：FC13 独立验证叶（非实现者；不信任实现者 REPORT，仅作对照）
- **时间**：2026-12-02 13:49–13:52
- **规则召回**：本任务开始已显式召回 `G0-zero-mask-meta-discipline-ritual`（别名 Zero / lelouch）；角色 = 叶（FC13 独立验证），独立读源码 + 独立复跑测试，逐项四值。
- **硬边界遵守**：未修改任何产品代码（`cherry-studio-v1.9/src/**` / `modules/**` / `public/**` / `.trae/**` / `.eureka/**`）；仅写本目录与系统临时目录；未起 dev、未重启 23336/8770、未杀他路进程、未触碰人类 Cherry。
- **判据来源**：`.trae/specs/f29-runtime-config/spec.md:303`（FC13）、`checklist.md:725`、变更档 `.trae/documents/20261202_模块0_f29工程仓初始化与热加载.md`。

## 一、环境与器械自检

| 项 | 值 |
|---|---|
| 系统 avail | 13000–16000 MB（> 6144 硬门） |
| node | `C:\Program Files\nodejs\node.exe` 存在 |
| vitest | `cherry-studio-v1.9/node_modules/vitest/vitest.mjs` 存在 |
| 执行方式 | Python `subprocess.call(...)` 调 node（本机安全层约束） |
| 测试入口 | 直接 vitest（**非** §4.13 MDLT 适配器；本组为通道 A 组件单测，不主张 MDLT 证据） |

## 二、独立复跑结果（通道 A）

复算命令（baseline rerun，输出 → `vitest_rerun.txt`）：

```
python -c "import subprocess,sys; f=open(r'D:\eureka_agent\test_reports\f29\w6\w6d\fc13\vitest_rerun.txt','wb'); rc=subprocess.call([r'C:\Program Files\nodejs\node.exe', r'node_modules\vitest\vitest.mjs','run','--project','renderer','src/renderer/src/components/Eureka/__tests__/eurekaProjectInitCore.test.ts','src/renderer/src/components/Eureka/__tests__/eurekaProjectInitStatic.test.ts','--reporter=verbose'], cwd=r'D:\eureka_agent\cherry-studio-v1.9', timeout=280, stdout=f, stderr=subprocess.STDOUT); f.close(); print('RC='+str(rc)); sys.exit(rc)"
```

| 跑次 | 环境变量 | RC | 结果 | 证据 |
|---|---|---|---|---|
| baseline rerun | — | 0 | 2 files / 29 tests **全部 passed**，Duration 3.57s | `fc13/vitest_rerun.txt` |
| 红先证 run | `W6C_RED_FIRST=1`（env 合并 os.environ） | 1 | 1 failed / 28 passed；失败 = **T0** `expected 'prompt'` vs `'noop'`（反事实被拒，判据非恒真） | `fc13/red_first_rerun.txt` |
| green rerun | `W6C_RED_FIRST` 移除 | 0 | 2 files / 29 tests **全部 passed**，Duration 3.11s | `fc13/green_rerun.txt` |

**红先证结论**：`eurekaProjectInitCore.test.ts:265` 的 T0 在 `W6C_RED_FIRST=1` 下按预期失败、默认下通过 → **PASS**（判据可红可绿，非恒真）。

## 三、代码审计逐项（读实现 + 真实 import/接线）

> 核心逻辑 = `cherry-studio-v1.9/src/renderer/src/hooks/agents/eurekaProjectInitCore.ts`（下称 core）；
> 接线 = `.../hooks/agents/useEurekaProjectInit.ts`（下称 hook）；
> 装配 = `.../components/Eureka/MadokaSwitch.tsx`（下称 switch）。
> 已核对真实 import：`switch:9` 从 `@renderer/hooks/agents/useEurekaProjectInit` 导入；`hook:30-31` 从 core 导入；`switch:15-17` 导入 Force/Dialog/Performance。

| # | 验证目标 | 判定 | 证据（file:line） |
|---|---|---|---|
| 1 | off→on 触发 probe | **PASS** | `core:383` `turnedOn = previous?.enabled !== true`；`core:385-387` 判定后 `runProbe`；`hook:132-134` effect 调 `updateContext({enabled, root})`；test `core.test.ts:121-131`（off 不探、on 探 1 次） |
| 2 | root（accessible_paths[0]）变化触发 probe | **PASS** | `core:123-125` `resolveProjectRootFromSession` 取 `accessible_paths[0]`；`core:384` `rootChanged`；`core:387` `runProbe`；`hook:87,129,132-134`（sessionRoot→resolvedRoot→updateContext）；`useActiveSession.ts:8`→`useSession` 返回 `{session}`；test `core.test.ts:133-144`（换 root 再探 1 次，同上下文不重复） |
| 3 | exists 不弹 | **PASS** | `core:117` `if (probe.exists) return 'noop'`；`core:289` 置 `ready/open:false`；test `core.test.ts:155-161` |
| 4 | missing 且无 `agent-only` → 弹 | **PASS** | `core:119` 返回 `'prompt'`；`core:285-287` 置 `missing/open:true`；test `core.test.ts:163-169` |
| 5 | missing 且已记忆 `agent-only` → 不弹 | **PASS** | `core:118` `if (decision === 'agent-only') return 'noop'`；`core:289`；test `core.test.ts:171-177` |
| 6 | degraded（timeout/permission）→ 不弹 | **PASS** | `core:116` `if (probe.degraded) return 'degraded'`；`core:275-283` 置 `error/open:false`（明确不当 missing）；test `core.test.ts:179-188`（timeout）；`core.test.ts:107-108`（timeout+permission 纯判据） |
| 7 | 勾选“不再提醒”+选否 → 写 `agent-only` | **PASS** | Dialog `:215-223` 复选框 state `remember`；`:226` `onDecline({remember})`；switch `:97-99` 转发 `declineInit(options)`；`core:398-409`（`remember` 为真 → `setDecision(root,'agent-only')`）；test `core.test.ts:226-234` |
| 8 | 不勾 + 选否 → 不写 | **PASS** | `core:398-406` 写决策仅在 `remember && root && api` 内；test `core.test.ts:236-244`（`setDecision` 未调用） |
| 9 | 右侧强制初始化按钮 → `init({force:true})`（即使 `.eureka` 已存在） | **PASS** | 按钮 `EurekaForceInitButton.tsx:45-56`（`onClick={() => onForceInit()}`）；switch `:77-84` 仅在 enabled 时渲染、`:79-81` 调 `projectInit.forceInit()`；`core:411-425` `forceInit` → `runInit(root,true)`，**无 exists 跳过**；`core:352` `api.init(root,{force})`；挂点 `Sidebar.tsx:72`（rail）与 `TabContainer.tsx:287`（tab）→ 两挂点各一；test `core.test.ts:247-261`（exists 仍调 force:true） |
| 10 | 演出相位 scanning/lighting/assembling/done/error + reduced-motion 降级 | **PASS** | `core:331` scanning；`core:337-340` lighting；`core:341-344` assembling；`core:302` done；`core:310` error；组件 `EurekaProjectInitPerformance.tsx:169-210` 相位→视觉映射，`:87-92` `@media (prefers-reduced-motion: reduce)` 静态降级，`:170` `usePrefersReducedMotion()`；`usePrefersReducedMotion.ts:11-27`；test `core.test.ts:202-221`（scanning→lighting→assembling→done、最短时长）、`静态测试:109-122`（相位+reduced-motion 分支） |
| 11 | chatbox（eureka 关闭）不弹 | **PASS** | switch `:56` `useEurekaProjectInit({enabled})`、`:86-107` Dialog/Performance 仅在 `enabled` 时挂载；`core:377-380` `enabled=false` 早退（不探、不弹）；test `core.test.ts:121-131`（off 不探）+ `静态测试:52-60` |

**逐项四值汇总**：11/11 项 **PASS**（基于源码与组件单测的通道 A 证据）。

## 四、UI 活测（通道 B / CDP）可行性判定 → `BLOCKED`

只读可行性判定（证据 `fc13/ui_feasibility.txt`）：

- `avail` ≈ 14.3 GB（资源门满足）。
- CDP 端口 9333–9343：**无监听** → 无可注入的 dev 实例。
- vite 端口 5173–5183：**无监听** → 无本仓 dev 实例。
- 端口 23333 owner = **Cherry Studio pid 22768**（人类实例，禁止触碰）；8770 owner = python（共享桥，禁止触碰）。
- 结论：**不存在可安全使用的 dev 实例**；自起新 dev 会占用共享面（桥 8770 / 核）并需 offset 领用登记与 MDLT recipe manifest，按纪律不得擅自启动会干扰他人的实例。

故 FC13 的「通道 B：UI 注入点选后文件落盘」未执行 → **`BLOCKED`**，不把单测当 UI live。FC13 整体：**通道 A PASS，通道 B BLOCKED**，因此**不得宣称 FC13 已闭合**。

## 五、残余 / 观察（不阻断通道 A，登记留痕）

1. **通道 B 未覆盖**：UI 注入 + 真实落盘 + 真实初始化演出未在此叶验证（`BLOCKED`，理由同上）。需在有可注入 dev 实例时按 MDLT 适配器补跑。
2. 组件静态测试基于源码文本断言（`eurekaProjectInitStatic.test.ts`），非真实 React 渲染；但核心行为已由 jsdom 纯逻辑运行态覆盖（core.test.ts），符合 §4.8 纯逻辑口径。
3. 强制按钮的 `forceInit` 依赖 `snapshot.root`；未解析时回落 `api.defaultRoot()`（`core:412-423`），本叶未在真实环境验证 `defaultRoot` 返回值。
4. Dialog 文案为硬编码中文字面量（无 i18n key），不属 FC13 判据，仅登记。

## 六、复算命令清单

- baseline：见 §二第一条命令（输出 `vitest_rerun.txt`）。
- 红先证：同命令 + `env['W6C_RED_FIRST']='1'`（输出 `red_first_rerun.txt`）。
- green：同命令移除该 env（输出 `green_rerun.txt`）。
- UI 可行性：见 `ui_feasibility.txt`（Get-NetTCPConnection 只读）。

## 七、证据文件

| 文件 | 内容 |
|---|---|
| `fc13/vitest_rerun.txt` | baseline 2 files/29 tests passed, RC=0 |
| `fc13/red_first_rerun.txt` | RED_FIRST=1 → T0 failed (expected prompt vs noop), RC=1 |
| `fc13/green_rerun.txt` | green 2 files/29 tests passed, RC=0 |
| `fc13/ui_feasibility.txt` | 端口/资源只读判定 → BLOCKED |

## 八、结论

- **通道 A（组件单测）**：11/11 目标 **PASS**，含红先证两跑成立。
- **通道 B（UI 活测）**：`BLOCKED`（无可注入 dev 实例 + 禁触人类 Cherry / 共享桥）。
- **FC13**：**未闭合**（通道 A 绿、通道 B 未执行 = 当前不可判定；不越级宣称闭合）。
