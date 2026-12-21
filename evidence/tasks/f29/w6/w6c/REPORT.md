# f29 追加波 · W6-C 交付报告（渲染层：工程仓检测接线 + 初始化对话框/演出 + 强制初始化按钮）

- 日期：2026-12-02
- 范围：`cherry-studio-v1.9/src/renderer/src/**`（仅渲染层）+ 本证据目录
- 元纪律：已按强制召回块逐节点召回 `G0-zero-mask-meta-discipline-ritual`（Zero / lelouch）；拓扑判定 = 单闭合内联（MadokaSwitch 为共享写面，拆叶会产生同文件写冲突；核心逻辑已抽纯控制器，验证外置为独立测试文件）。
- task_id：缺失 / 当前不可判定（本回合由人类直接派发工作包，未出现 `task` 工具返回结果）。

## 一、改了什么（文件清单 + 关键行）

### 新增

| 文件 | 作用 | 关键行 |
|---|---|---|
| `src/renderer/src/hooks/agents/eurekaProjectInitCore.ts` | 框架无关纯逻辑：契约类型、`decideInitPrompt`、工程根解析、初始化控制器（状态机 + 演出时序 + 决策记忆 + 取消/清理） | `createEurekaProjectInitController` L183；`decideInitPrompt`；EUREKA 契约类型 `EurekaProjectApi` |
| `src/renderer/src/hooks/agents/useEurekaProjectInit.ts` | React 接线：`useActiveSession().session.accessible_paths[0]` → 回落 `defaultRoot()`；enabled/root 触发 `updateContext` | `useEurekaProjectInit` L84；controller L99 |
| `src/renderer/src/components/Eureka/EurekaProjectInitDialog.tsx` | 初始化确认框（portal→body）：标题/说明/工程根/六对标物/不再提醒/三按钮 | `data-eureka-init-dialog` L181；anchors 见文件头 |
| `src/renderer/src/components/Eureka/EurekaProjectInitPerformance.tsx` | 独立初始化演出：scanning→lighting→assembling→done / error；纯 CSS keyframes；reduced-motion 降级 | `data-eureka-init-performance` L180；`data-eureka-init-phase` |
| `src/renderer/src/components/Eureka/EurekaForceInitButton.tsx` | 强制初始化小图标按钮（lucide `RotateCcw`）+ tooltip | `data-eureka-force-init` L50；`onClick={() => onForceInit()}` |

### 修改

| 文件 | 改动 | 关键行 |
|---|---|---|
| `src/renderer/src/components/Eureka/MadokaSwitch.tsx` | 接线 `useEurekaProjectInit({ enabled })`；`EurekaToggle` 右侧同一行渲染 force 按钮（rail/tab 共用）；对话框/演出受 `enabled` 守卫（chatbox 不弹） | hook L56；force L78；dialog L88；performance L102 |
| `src/renderer/src/components/Eureka/__tests__/madokaMount.wp6.test.ts` | 同步基线行号漂移：原硬编码第 74 行（实际第 72 行）；改为语义定位（仍断言 side rail 挂载 + 正确导入），语义保留 | `mountLine` 断言 |
| `src/renderer/src/components/Eureka/__tests__/madokaSwitch.wp6.test.ts` | 为新接线补 `vi.mock('.../useEurekaProjectInit')`，切断 useActiveSession→store/SWR 重链；纯函数/静态断言不变 | mock 块 |

### 新增测试

| 文件 | 覆盖 |
|---|---|
| `__tests__/eurekaProjectInitCore.test.ts` | T0 红先证 + T1 纯判据 + T2 两触发时机 + T3 弹窗判定 + T4 approve（演出最短时长/记忆）+ T5 decline + T6 force |
| `__tests__/eurekaProjectInitStatic.test.ts` | MadokaSwitch 接线/chatbox 守卫/force 同位置；Dialog 全部机判锚；Performance 相位与 reduced-motion；Force 按钮锚/tooltip/无新依赖 |

## 二、语义要点（与冻结契约对齐）

- `probe(root)` → `exists` 不弹；`degraded`（timeout/permission）→ `state=error`、不弹、不算缺失；`missing && getDecision() !== 'agent-only'` → `state=missing, open=true`。
- `approveInit()` → `init(root,{force:false})` → 成功后 `setDecision(root,'initialized')`；演出至少 `totalMs=1600ms` 才 `done`。
- `declineInit({remember})` → remember 才 `setDecision(root,'agent-only')`；无论是否 remember 均关闭（`declined`）。
- `forceInit()` → `init(root,{force:true})`，即使 `.eureka` 已存在也调用。
- 挂载/门控：仅在 eureka 启用时探测/挂载弹窗与演出；chatbox 不弹。对话框/演出均 portal 到 `document.body`。
- 兼容：`window.api.eurekaProject` 缺席时（W6-B 未落地/非 Electron）按不可判定处理，不伪造通过。

## 三、怎么验证（证据文件同目录）

| 证据 | 结果 |
|---|---|
| `green_run.txt` | **6 files / 74 tests passed**（新 2 文件 + madokaMount/madokaSwitch/toggleTier/madokaCore） |
| `red_first.txt` | `W6C_RED_FIRST=1` → T0 **按预期失败**（`expected 'noop' to be 'prompt'`），证明判据非恒真；GREEN 侧通过 |
| `eslint_targeted.txt` | 本次改动/新增文件 eslint **EXIT_CODE=0**（已 `--fix` 排序 import） |
| `typecheck_web.txt` | 本次新增/修改文件 **无错误**；仅剩 4 条**既有**无关错误（见残余） |
| `eureka_dir_run.txt` | Eureka 测试目录 **99 passed / 2 failed**；2 条均为既有无关红（见残余） |
| `baseline_static.txt` | 改动前基线：madokaMount 行号漂移 + madokaStatic version 断言红（证明非本次引入） |

执行方式：经 Python `subprocess` 调 `pnpm.cmd vitest run --project renderer ...`（规避本机 PS 直调 node 限制）。

## 四、残余（既有、非 W6-C 引入）

1. `madokaStatic.test.ts` 断言 `store/index.ts` 含 `version: 210`，实际已推进到 `version: 212`（f35 引入）——**未改**（不属 W6-C，避免掩盖）。
2. `madokaManifest.wp7.test.ts` T1：`impl-anchor-not-found` ×3（`bridge-checkpoint-prompt` / `eureka-system-prompt` / `empty-model-exemption`）——manifest 指向的 prompt 锚点漂移，**未改**。
3. `typecheck:web` 4 条既有错误：`src/main/services/idepanel/traceAggregator.ts` tool 枚举、`SemGuiEurekaMigrationDialog.f702`/`SemGuiSidebar.f702`/`SemGuiInputbarTools.f702` 测试类型——**均非本次文件**。
4. W6-B 未落地时 `window.api.eurekaProject` 缺席 → 初始化面按不可判定静默（预期 fail-safe，待 W6-B 接线后生效）。

## 五、回退点

- 新文件均为独立新增，回退 = 删除 5 个新文件 + 2 个新测试；
- `MadokaSwitch.tsx` 回退到本报告 commit 前版本即可恢复原开关行为（原逻辑未改，仅追加接线）；
- 测试侧两处同步（madokaMount 语义定位、madokaSwitch 的 hook mock）可单独回退，不影响产品码。

## 六、边界确认

未触碰 W6-A（核/桥）、W6-B（主进程/preload）、`public/`、`.trae/rules/`、`AGENTS.md`、`current-note.md`、f29 四锚、`vitest.config.ts`。
