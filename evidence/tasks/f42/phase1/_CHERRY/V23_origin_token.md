# V23 · GUI 一键拉起 TUI 起源令牌改对（`--surface-origin human:gui`）

- 日期：2026-11-26
- 角色：f42 cherry 叶（单闭合）
- 人类裁决：GUI 里「人点按钮拉起」= **人类起源**，TUI 应判 `root`（root_gui，TUI 自身内裁决）；
  经命令/信号拉起 = 机器起源 = `spawned`（`--surface-parent`）；agent 完全模拟人类点击不在防护范围。
- 模块16 侧（另一支实现，参数口径已定）：`--surface-origin human:gui` → root_gui；
  `--surface-parent <id>` → spawned（**优先级高于人类令牌**）；终端直起无令牌 → root。

## 1. 改动面（仅 2 文件；均在 8 文件授权内）

### 1.1 `src/main/services/EurekaTuiLauncher.ts`

参数构造（核心）：

```diff
-/** spawned 令牌前缀：`--surface-parent gui:<tag>` 使拉起实例恒 spawned、无裁决。 */
-export const TUI_SURFACE_PARENT_PREFIX = 'gui:'
+/** 人类起源令牌：`--surface-origin human:gui` 使拉起实例判为 root（root_gui，TUI 内可裁决）。 */
+export const TUI_SURFACE_ORIGIN = 'human:gui'

-export function buildTuiArgs(bridgeUrl: string, surfaceParent: string): string[] {
-  return ['--surface-parent', surfaceParent, '--bridge', bridgeUrl]
+export function buildTuiArgs(bridgeUrl: string): string[] {
+  return ['--surface-origin', TUI_SURFACE_ORIGIN, '--bridge', bridgeUrl]
 }
```

配套同源改动：
- 返回类型 `EurekaTuiSpawnPreview` / `EurekaTuiSpawnResult`：`surfaceParent: string` → `surfaceOrigin: string`。
- `private surfaceParent()` → `private surfaceOrigin()`（返回 `TUI_SURFACE_ORIGIN`）。
- `preview()` / `spawn()`：均改调 `buildTuiArgs(url)`（**单参**），返回 `surfaceOrigin`。
- env 消毒键新增 `EUREKA_SURFACE_ORIGIN`（防父 surface 起源串染）；`EUREKA_SURFACE_PARENT` 照旧消毒。
- 移除已无用的 `private tag()` 与 `instanceTag` import（`EurekaTuiLauncherDeps.instanceTag` 字段保留，测试注入不报错）。
- 日志文案：`TUI 已拉起（spawned · 无裁决通道）` → `TUI 已拉起（人类起源 · 可裁决 / GUI 拉起）`。

### 1.2 `src/renderer/src/pages/agents/components/LaunchTuiButton.tsx`

- 文案常量 `SPAWNED_NOTE = 'spawned · 无裁决通道'` → `ORIGIN_NOTE = '人类起源 · 可裁决（GUI 拉起）'`（全部引用同步）。
- 二次确认说明段改为：「人类起源（human:gui）：module16 判为 root，可对话/观测，并在 TUI 自身内裁决（普通 question 框；不新增 TUI→GUI 组件）」。
- 类型 `surfaceParent` → `surfaceOrigin`（与 launcher 返回一致，非写死 spawned 标记）。

> preview/spawn 一致性：二者均由同一 `buildTuiArgs(url)` 产出，单测断言 `preview.args === spawn.args`（逐字）防漂移。

## 2. 定向测试（`vitest.f42cherry.config.mts` / `vitest.f42red.config.mts`）

GREEN（`run_f42_tests.py green`）：

```
✓ protocolClient.f42.test.ts     (7 tests)
✓ idePanelHost.reveal.f42.test.ts (7 tests)
✓ eurekaTuiLauncher.f42.test.ts  (8 tests)
Test Files  3 passed (3)
     Tests  22 passed (22)
```

新增/更新断言（launcher 8 tests）：
- ① args 严格等于 `['--surface-origin','human:gui','--bridge', url]`；含 `--surface-origin` / `human:gui`；**不含** `--surface-parent`；`res.surfaceOrigin === 'human:gui'`。
- ⑤ `preview.args` 与 `spawn().args` **逐字相同**（`toEqual` + 展开数组双断言）；`preview.surfaceOrigin === spawned.surfaceOrigin === 'human:gui'`。
- ④ env 消毒含 `EUREKA_SURFACE_ORIGIN`（新增）+ `EUREKA_SURFACE_PARENT`。
- ② kill 仅按自身 pid（未跟踪 pid no-op；二次 kill no-op）。
- ③ IPC 三通道拼写与 preload 一致。
- fail-loud：二进制缺席 / 桥不可解析。

RED 红先证（`run_f42_tests.py red`，**必须失败**）：

```
× V23 counterfactual: buildTuiArgs still uses --surface-parent gui:<tag> (old broken origin) → must fail
    expected [ '--surface-origin', …(3) ] to deeply equal [ '--surface-parent', …(3) ]
× spawn arg order is the WRONG one (expects --bridge first) → must fail
× env sanitize is NOT applied (expects offset retained) → must fail
× reveal without path is accepted (expects non-null) → must fail
× E1 counterfactual: dev double-registers (expects 2 calls) → must fail
× E5 counterfactual: spawn opts.detached === true (old DETACHED_PROCESS) → must fail
Test Files  1 failed (1)
     Tests  6 failed (6)
```

- 结论：反事实「仍用 `--surface-parent gui:<tag>`」实测 `FAIL`（received `--surface-origin`），证明 GREEN 正面断言非恒真。
- 两跑日志：`green_run.log` / `red_run.log`（同目录）。

## 3. 重建与产物 grep

- 命令：`python run_build_11.py`（env `EUREKA_SPECTRUM_OFFSET=11`，`windowsHide`=CREATE_NO_WINDOW，deadline 300s）。
- 结果：`BUILD timed_out=False rc=0 elapsed=13.5s`（日志 `build_11.log`）。
- `out-offset-11` 新产物命中：
  - `main/index.js`：`const TUI_SURFACE_ORIGIN = "human:gui";`（L528410）+ `"--surface-origin",`（L528452）。
  - `renderer/assets/index-dT0ZGQkB.js`：`var ORIGIN_NOTE = "人类起源 · 可裁决（GUI 拉起）";`（L138244）。
- 反向：`--surface-parent` 在 `main`/`renderer` 构建产物中 **0 命中**（源码注释说明保留，编译期剥离）；
  旧文案 `spawned · 无裁决通道` 在 renderer 产物 **0 命中**。

## 4. 与模块16 的参数对齐结论

- 本叶发送：`['--surface-origin','human:gui','--bridge', <url>]`，与人类裁决口径一致：
  - `--surface-origin human:gui` → 模块16 应判 root_gui；
  - `--bridge <url>` 为模块16 真实 CLI（`src/app.rs` `parse_bridge_url`），保持真名（非任务文本的 `--bridge-url`）；
  - 机器起源路径（P2.3 `spawn_tui` 工具）走 `--surface-parent <id>` → spawned，**不属本轮**，本 launcher 不发该令牌。
- `--surface-parent` 优先级高于人类令牌——由模块16 侧实现裁决；本叶只保证「绝不误发 `--surface-parent`」。

## 5. 诚实边界

- **模块16 侧尚未实现** `--surface-origin`（本轮只读核对 `decision/mode.rs` / `surface/protocol.rs`，均无该令牌）。
  故本叶仅保证「GUI 侧发对令牌」；端到端 root_gui 判定须待模块16 支线落地后由装置方复测（**不重启 GUI/桥/核**）。
- 未跑全量测试；但已跑定向 typecheck：`node` PASS(rc=0,errors=0,9.6s) + `web` PASS(rc=0,errors=0,22.7s)（`run_typecheck.py`，日志 `typecheck_node.log`/`typecheck_web.log`）。以 electron-vite build（rc=0）+ 定向 vitest + 定向 typecheck 为证据。
- 未做真实 TUI 进程拉起（需共享装置，由另一支恢复复测）；本叶验证止于：参数构造、preview/spawn 一致性、kill 精确 pid、构建产物含新令牌。
- `EurekaTuiLauncherDeps.instanceTag` 字段保留但已无运行时读取（向后兼容测试注入），非死代码风险点。
