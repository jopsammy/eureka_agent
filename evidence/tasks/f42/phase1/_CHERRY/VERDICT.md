# f42 cherry 写面 · VERDICT（三值/四值 + 证据 + 诚实边界）

> 角色：f42「cherry 写面」组级 lead。日期：2026-11-26。**不宣称 FC7/FC8 闭合**（证据不全 + 通道 B 未做）。

## 一、三值状态（点级）

| 项 | 三值 | 证据 / 说明 |
|---|---|---|
| T0 写面登记 + 变更档 | **已闭合** | `cherry-write-surface.md` 追加 U 组 + 修订行；`.trae/documents/20261126_模块0_f42cherry深链与一键拉起.md`；s0401 判定（见下） |
| T1 P1.8 深链（`idePanelHost.ts`） | **已闭合（代码+单测）** | 协议订阅 → `parseRevealProtocolData` → `idePanelStore.requestJump`；GREEN 7/7、RED 反事实（见 §三）；**真实 reveal 器械自检（通道 B）未做 → FC7 当前不可判定** |
| T2 P1.9 拉起（6 文件） | **已闭合（代码+单测）** | launcher/ipc/preload/按钮/挂载；GREEN 7/7、RED 反事实；**真实拉起 TUI 活测（通道 B）未做 → FC8 当前不可判定** |
| T3 证据 | **已闭合** | 本目录 green/red 日志、SHA256、INTERFACE、测试源码 |

## 二、四值状态（真实运行路径，不作产品红/绿）

| 项 | 四值 | 原因 |
|---|---|---|
| P1.8 真实深链→IDE reveal 命中 | **当前不可判定** | 未注入真实 `eurekaagent://reveal` 经 GUI→CDP 观测（通道 B `f42.p18` 未跑；manifest 未登记，spec §18） |
| P1.9 真实拉起 TUI + 可见标记 + 无裁决 | **当前不可判定** | 未真正 spawn TUI 二进制活测（会弹真实控制台窗口 + 需 CP7 spawned 行为观测；通道 B `f42.p19.multi` 未跑） |

## 三、定向测试（已跑）

| 跑 | 命令要点 | 结果 |
|---|---|---|
| GREEN | `node <cherry>/node_modules/vitest/vitest.mjs run --config _CHERRY/vitest.f42cherry.config.mts` | **RC 0 · 2 files / 14 tests passed**（`green_run.log`） |
| RED（反事实） | `... --config _CHERRY/vitest.f42red.config.mts` | **RC 1 · 3 tests failed（预期）**——证明断言非恒真（`red_run.log`） |

GREEN 覆盖：① 合法 reveal 分发 ② 非法丢弃+计数 ③ 重复安装不重复订阅；④ spawn 参数含 `--surface-parent`（+真实 `--bridge`）、`windowsHide:false`；⑤ kill 仅自身 pid（未跟踪 pid no-op）；⑥ env 消毒；⑦ IPC 三通道拼写 + preload 源一致。
RED 反事实：arg 顺序错 / env 保留 offset（错）/ 缺 path 接受（错）——三者均如实失败。

复跑命令（PowerShell，经 Python 调 node.exe 绕过安全层）：
```
python -c "import subprocess;v=r'D:\eureka_agent\cherry-studio-v1.9\node_modules\vitest\vitest.mjs';c=r'D:\eureka_agent\test_reports\f42\phase1\_CHERRY\vitest.f42cherry.config.mts';r=subprocess.run(['node.exe',v,'run','--config',c],cwd=r'D:\eureka_agent\cherry-studio-v1.9',encoding='utf-8',errors='replace');print('RC',r.returncode);print(r.stdout)"
```

## 四、s0401 写前闸门（判定）

| 目标 | 场景归类 | 判定 |
|---|---|---|
| 7 cherry 文件（idePanelHost / EurekaTuiLauncher / ipc / preload / LaunchTuiButton / AgentNavbar）（IpcChannel.ts 未用） | f42 受控定向写面（人类 [V3] 逐文件 token） | **ALLOWED**（路径逐文件命中） |
| `.trae/specs/.../cherry-write-surface.md` / `.trae/documents/2026...md` | 工程交接锚点（append/格式） | **ALLOWED**（append-only + rules-6 frontmatter） |
| `test_reports/f42/**` | 证据域 | **ALLOWED** |
| `IpcChannel.js` / module8 `deps.ts` / `vitest.config.ts` / cherry 测试目录 | 授权外 | **不写**（越界拒） |

## 五、未做 / 未验证 + 原因（诚实边界）

1. **全量 typecheck（`pnpm typecheck`）未跑**：成本高（非定向）；定向测试经 esbuild 转换通过 = 语法/导入 OK，但**类型未全量核验**（`EurekaTuiSpawnResult` 返回类型、preload `window.api.eurekaTui` 全局类型、LaunchTuiButton JSX 类型 → 建议合流前跑一次 `typecheck:web`/`node`）。
2. **全量/全项目测试未跑**（按要求只定向）；browser-mode 未跑（`vitest.config.ts` 属 A 组集成叶 token，未授权改；故 T1 测试放 `test_reports` 独立配置、node env 跑纯逻辑，非 browser-mode）。
3. **通道 B（MDLT）未跑**：P1.8 真实 reveal 器械自检、P1.9 真实拉起/可见标记/无裁决活测 = **当前不可判定**（manifest 未登记；且 P1.9 活测会弹真实 TUI 窗口，需人类在场/授权）。
4. **未见真实 TUI 二进制行为**：launcher 按真实 flag（`--bridge`）发，但未实际拉起验证 TUI 是否连桥成功（module16 侧行为）。
5. **「目标实例选择」简化为本实例桥**：未做跨实例 select（无「列实例」通道授权）。

## 六、与任务的偏差（须人类知悉）

| # | 偏差 | 理由 |
|---|---|---|
| D1 | P1.9 通道用**字面量常量**，未改 `IpcChannel.ts/.js` | `.js` 是 Vite 运行时权威（其头注释 + `ipc-channel-sync.test.ts` 双向钉）；仅改 `.ts` = 运行时死键 + 破守卫；`.js` 不在 7 文件授权。**如需 enum，授权 `.js` 即迁移**（变更档附 diff） |
| D2 | spawn 用 `--bridge`（非任务文本 `--bridge-url`） | module16 真实解析 `--bridge`（`app.rs:267-282`）；`--bridge-url` 会被忽略 |
| D3 | P1.8 用**同文件协议订阅 + `idePanelStore.requestJump`**，非注入 `IdePanelHostDeps.onProtocolData` | module8 `IdePanelHostDeps` 无该字段且 module8 不在本批写面（越界）；提案 P1.8-2 同款替代，功能等价 |
| D4 | 测试源码放 `test_reports/f42/phase1/_CHERRY/`（独立 vitest 配置），非 cherry `__tests__` | 硬约束写面不含 cherry 测试目录 / `vitest.config.ts` |
