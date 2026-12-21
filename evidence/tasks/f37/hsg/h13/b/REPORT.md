# f37 · W6 / H-13b · Cherry 薄挂点（叶级证据）

> **叶**：H-13b（Cherry 薄挂点，消费 H-13a `@eureka/hsg-ui` dist + H-13c 真实快照）。
> **性质**：叶级证据，不宣称 W6 / F37 闭合；未启动/重启/kill dev、未跑产品 live、未碰共享核/桥/b7/public/.anchors、未提交 git、未弹可见窗。
> **状态**：薄挂点 + alias + 旧入口移除 + 目标测试 **PASS**；`typecheck:web` 被 **f27 他支线 untracked 测试**阻断（本叶未改动他支线）。
> **task_id**：当前不可判定（本叶未收到 `task` 工具返回的真实 `task_id`，按 rules-7 不臆造；由 GL-0 捕获后回填）。

## 一、交付摘要

| 项 | 落点 | 结果 |
|---|---|---|
| 薄包装 | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/HsgEntry.tsx`（新增） | 读 `settings.madokaEnabled` → 交给库 `HsgEntry`；`[data-hsg-trigger]`/`[data-hsg-overlay]` 均由库负责 |
| 宿主辅助 | `.../components/hsgHost.ts`（新增） | body 级 portal host（refcount 生命周期）+ 局部 error boundary（墓碑只葬送自身）+ `HsgPortal` |
| 常驻挂载 | `.../pages/agents/AgentNavbar.tsx` | 全局右侧 HStack `<HsgEntry />`（不依赖 activeAgent/session） |
| 旧入口移除 | `.../AgentChatNavbar/AgentContent.tsx` | 移除 `data-eureka="hsg-constellation-trigger"` / `Aperture` / `window.open(8779)`；保留其余 |
| alias | `electron.vite.config.ts` / `tsconfig.web.json` / `vitest.config.ts` | `@eureka/hsg-ui` → 模块13 `ui/dist/index.js`；types → `ui/dist/index.d.ts`；vitest 两项目同步 |
| 测试 | `__tests__/HsgEntry.h13b.test.tsx` / `HsgAlias.h13b.test.ts` | 真实 Chromium；**12 passed** |

### 设计要点

- **薄包装不碰模块13 src**：`HsgEntry.tsx` 只 `import { HsgEntry as HsgUiEntry } from '@eureka/hsg-ui'` + `useAppSelector`；
- **门控在组件内**：`madokaEnabled !== true` 时库返回 `null`，顶栏零残留；
- **错误不炸主聊天**：`HsgHost` 用局部 class error boundary 包住库入口，墓碑经 `HsgPortal` 落到 `document.body`（`data-hsg-host-guard="tombstone"`，重试/关闭）；
- **portal host 生命周期**：`[data-hsg-host]` 惰性创建、refcount 归零移除；模块加载期不触碰 DOM；
- **`.ts` 写面约束**：`hsgHost.ts` 按写面保持 `.ts`，因此不使用 JSX，等价以 `createElement` 构造（首次 `.ts` + JSX 被 vite:react-swc 拒绝，已修正）。

## 二、挂载点 / 旧入口移除

- `AgentNavbar.tsx:24`：`import HsgEntry from './components/HsgEntry'`；`AgentNavbar.tsx:105`：`<HsgEntry />`（在 `InstanceBadge` 与 `ClusterTreeEntry` 之间）。
- `AgentContent.tsx`：旧 `[data-eureka="hsg-constellation-trigger"]`、`Aperture` import、`window.open('http://127.0.0.1:8779/'…)` 全部消失（源码 grep 四 token 均为 false）；`OpenExternalAppButton` / `Tools` / 其余保留。
- 详见 `diff_old_entry_removal.txt`。

## 三、alias diff

- renderer alias：`'@eureka/hsg-ui': resolve('../modules/模块13_Homura-s-gun锚点契约/ui/dist/index.js')`
- tsconfig paths：`"@eureka/hsg-ui": ["../modules/模块13_Homura-s-gun锚点契约/ui/dist/index.d.ts"]`
- vitest：renderer / renderer-browser 两处 alias 显式同步；renderer-browser include 追加两条测试。
- 详见 `diff_alias.txt`；`selfcheck.json.alias_lines` 为改后文件实际行。

## 四、测试命令与结果

| 命令 | 结果 |
|---|---|
| `python run_pnpm.py exec vitest run --project renderer-browser <HsgEntry.h13b.test.tsx> <HsgAlias.h13b.test.ts>` | **rc=0；2 files / 12 tests passed**（`vitest.h13b.log`） |
| `python run_pnpm.py exec vitest run --project renderer <AgentContent.hsg.test.tsx>`（改前 RED） | rc=1；**2 failed** `expected null not to be null`（`red_first_old_entry.txt`，旧入口已移除的红先证） |
| 同上（改后守卫） | **rc=0；3 passed**（`old_entry_removed.test.log`） |
| `python run_pnpm.py run typecheck:web` | **rc=2，但本叶文件 0 error**；仅 f27 他支线 untracked `R2C1DetailSafe.r2c1.test.tsx` 缺 `ISO_DEPTH_FACTOR`/`ISO_SLOT_FACTOR` 两处（`typecheck_web.log`）；**未改动他支线** |

浏览器测试覆盖：

1. `madokaEnabled=true` → `[data-hsg-trigger]` 出现（无 agent/session 上下文 = 全局入口）；
2. `madokaEnabled=false` → 不存在；
3. 点击 trigger → 应用内 `[data-hsg-overlay]` 出现，`window.open` **未被调用**；
4. Esc 关闭 → overlay 消失 + 焦点归还 trigger；
5. `[data-hsg-close]` 关闭 → overlay 消失 + 焦点归还 trigger；
6. 自检：trigger 可聚焦 → 点击 → overlay 出现 → 初始焦点在关闭钮 → Esc 后焦点回 trigger（观测动作发生性）；
7. alias 真正解析到 dist（`HSG_OVERLAY_Z === 2100`、`typeof HsgEntry === 'function'`）；
8. 三处 alias 配置存在且不含 `ui/react/src`；新挂点无 `data-insp-path`；`AgentNavbar` 挂载、`AgentContent` 旧入口移除。

> **未执行**：完整 `renderer-browser` 全套（仅目标文件）；真实 dev 实例 / 产品 live / CDP 活测（任务边界禁止）；alias 变更后的 dev 重启由主线程执行。

## 五、入口可见依据

- **编译/解析层**：`@eureka/hsg-ui` 在真实 Chromium 测试中成功 import，`HSG_OVERLAY_Z=2100`，说明 alias 命中 H-13a `dist/index.js` 而非源码；
- **渲染层**：真实 Chromium 渲染 `HsgEntry` 后 `[data-hsg-trigger]` 在 DOM 中，点击后 `[data-hsg-overlay]` 在应用 DOM 中出现（非系统浏览器）；
- **门控层**：`madokaEnabled=false` 时 DOM 无 trigger；
- **全局性**：`HsgEntry` 无 activeAgent/activeSession 依赖；`AgentNavbar` 无条件挂载 `<HsgEntry />`，不再以 `activeAgent.type === 'eureka'` 限定。

## 六、自检与证据

- `selfcheck.json`：`ok=true`（12 passed / 旧入口 4 token 均 false / 挂载真 / alias 行真 / 本叶 typecheck 0 error）；附全部改动文件与 H-13a dist、H-13c 快照 SHA256。
- 红先证：`red_first_old_entry.txt`（旧入口移除前测试 RED）；新测试内含反事实断言（“反向期望必须抛错”）。
- 器械自检：`HsgEntry.h13b.test.tsx` 的“自检”用例证明点击/overlay/焦点动作确实发生。

## 七、未闭合 / 风险

1. **task_id 缺位**：本叶未从 `task` 工具返回捕获真实 `task_id`，须 GL-0 捕获后回填 `tasks.md` + 第二落点。
2. **typecheck:web 非全绿**：仅因 f27 他支线 untracked 测试（`R2C1DetailSafe.r2c1.test.tsx`）缺导出；本叶文件无 error，未越界修改。
3. **未跑真实 dev/live**：alias 变更后需主线程重启 dev；入口的实机观感（顶栏间距、overlay 全屏层级、portal 墓碑）待 H-13d / 人类活测。
4. **portal 墓碑未在真实崩溃路径活测**：仅组件级错误边界结构落位，真实崩溃注入未做（任务边界）。
5. **模块13 `node_modules` 为 junction 至模块12**（H-13a 登记）：依赖清理会影响 rebuild，但本叶只消费已构建 dist，不影响本次结果。
6. **写面连带**：为保持套件绿，改造了旧测试 `AgentContent.hsg.test.tsx`（旧入口移除的必要连带；已留 RED→GREEN 证据）。

## 八、证据索引

- `test_reports/f37/hsg/h13/b/REPORT.md`（本文件）
- `.../b/vitest.h13b.log`（12 passed）
- `.../b/old_entry_removed.test.log`（3 passed）
- `.../b/red_first_old_entry.txt`（旧入口 RED 先证）
- `.../b/typecheck_web.log`（本叶 0 error；外支线 2 error）
- `.../b/diff_alias.txt`
- `.../b/diff_old_entry_removal.txt`
- `.../b/selfcheck.json`
- `.../b/make_evidence.py`
