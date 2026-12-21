# f43 P3b 报告 · Track S：人类 bat 预构建/preview 壳

> 执行：f43 Track S 中层组 lead（主线程内联；未造假 agent id）。
> 依据：`EXECUTION_GUIDE.md` §7/§9/§10；P0b `test_reports/f43/p0b/P0B_REPORT.md`；变更档 `.trae/documents/20261203_模块0_f43TrackS预构建壳.md`。
> 三值：**未闭合**（代码与计划已落；真实 live 启动 / Step 1 测量待 dev-307 结束后执行；本波不跑重建）。

## 一、入口选择（bat / start_dev）

| 面 | 落点 | 行为 |
|---|---|---|
| 人类 bat | `启动Eureka座签活测.bat`（GBK） | 默认 `EUREKA_TARGET=chatbox` + `EUREKA_RENDERER=prebuilt`；启动行显式传 `--target %EUREKA_TARGET% --renderer %EUREKA_RENDERER%`。原 `--check/--status/--stop/--no-pause` 不变。 |
| start_dev | `start_dev.py` `resolve_renderer` / `--renderer {dev,prebuilt}` / env `EUREKA_RENDERER` | 优先级 `--renderer` > `EUREKA_RENDERER` > 默认 `dev`。非法值 → 退出码 2。 |
| 默认不变 | `renderer` 缺省 = `dev` | dev/agent 现有命令（`start_dev.py`、`--target eureka/full`）保持 `electron-vite dev` + HMR。 |
| full/eureka 保护 | `_startup_and_wait` | 若 `--target full/eureka` 且 `renderer=prebuilt` → WARN 并强制 `dev`（HMR 保留），不静默改语义。 |
| prebuilt 仅 chatbox | `_startup_chatbox(renderer='prebuilt')` | `electron-vite preview --skipBuild` 读已构建 `out/`（offset 0）/`out-offset-N/`（offset N）；不触发 build。 |

## 二、prebuilt 启动与就绪

- 进程：`node electron-vite.js preview --skipBuild`（`--skipBuild` 防启动时全量构建）。offset 经 `EUREKA_SPECTRUM_OFFSET` 让 `electron.vite.config.ts` 的 `ELECTRON_ENTRY` 指向 `out-offset-N/main/index.js`；offset 0 走 package.json `main=./out/main/index.js`。
- 就绪：**仍以真实首屏探针为准**（`module-top` stdout 通道 或 CDP 旁路），命中后写 `runtime.chatbox_ready` 并 `renderer_interactive ok`。**不以窗口出现/动画完成冒充 ready**。
- startup_ui **零改动**：prebuilt 复用同一套真实 bringup 阶段（`dev_spawn` ok / `vite` skip / `renderer_interactive` ok / run terminal ok），演出只消费真实事件；详细 P4 动画顺延留待 P4。
- `vite` 阶段如实 `skip`（prebuilt 无 dev server）；CDP 观测新增 `allow_file=True` 接受 `file://…/out/renderer/index.html` 目标（dev 仍只认 `127.0.0.1`）。
- chatbox 健康判据按 renderer 区分：`dev` 看 `vite` 口；`prebuilt` 看 `cdp` 口（同一「监听口 owner ∈ child 进程树」truth）。端口预检 prebuilt 排除 `vite`，避免旧 vite 占用误判 fatal。

## 三、staleness 诚实（不拿旧 UI 冒充新 UI）

- 产物必需：`<out>/main/index.js`、`preload/index.js`、`renderer/index.html` 缺任一 → `error_code=prebuilt_missing` **拒绝启动**。
- 陈旧判定：`renderer 源最新 mtime`（`src/renderer` + `electron.vite.config.ts` + `package.json` + alias 模块 dist/src（模块8/10/12/13）+ 模块15 音景资产；排除 node_modules/.git/测试文件）> `out/renderer/index.html` mtime + 2s 容差 → `prebuilt_stale`。
- 策略 `EUREKA_PREBUILT_STALENESS`：`block`（默认，拒绝）/ `warn`（大声 WARN 后放行，旧 UI 风险自负）/ `off`（只跳过陈旧判定，仍要求产物存在）。
- **当前实测（2026-12-03，未重建）**：`out/renderer/index.html=2026-11-26 01:09:08`，renderer 源最新 `src/renderer/.../CustomAgentsSettings/hooks.ts=2026-12-03 03:28:25`，**旧 ≈613156s（≈7.10 天）→ 默认 block 会拒绝，符合「不拿旧 UI 冒充新 UI」**。

## 四、构建何时可跑

- 本波**不跑重建**（dev-307 在飞，避免抢占资源/污染其构建面）。
- dev-307 结束后、Step 1 测量前，在 `cherry-studio-v1.9` 执行 `electron-vite build`（等价 `pnpm build`，含 typecheck）刷新 `out/`（offset 实例为 `out-offset-N/`）；随后 `EUREKA_PREBUILT_STALENESS=block` 应转 `fresh`。构建为 P5 前置，不在本波。

## 五、Step 1 测量计划（dev-307 结束后）

- 口径同 §9：**launcher → `chatbox_ready`**；样本 **n≥21** 初筛（失败单列，不混均值）；器械 = `test_reports/_harness/test_entry_adapter.py`；run-scoped 证据；单案 ≤120s / 整轮 ≤300s；资源门 `avail≥6144MB`。
- 对照：`prebuilt chatbox` vs `dev chatbox`（P0b 基线 p50 95.2s / p95 105.7s，n=9）同口径；分层 cold/warm/weak。
- 复用探针：`test_reports/f43/p0/test_f43_chatbox_step1.py`（加 `--renderer prebuilt` 或 `EUREKA_RENDERER=prebuilt`）。判据：PASS=进程存活+`chatbox_ready` 事件+`kernel/bridge` 空+外部共享核/桥前后存活。
- 预期：prebuilt 消除 Vite 首屏按需转译（P0b 最大瓶颈 ~62–73s），但电子/主进程成本仍在；**未测前不写任何数字结论**。

## 六、实现自检（非通道 A/B 正式证据）

| 项 | 命令 | 结果 |
|---|---|---|
| 语法 | `python -m py_compile start_dev.py` | OK |
| CLI | `python start_dev.py --help` | 含 `--target {chatbox,eureka,full}` / `--renderer {dev,prebuilt}` |
| staleness 红先证 | `python test_reports/f43/p3b/test_prebuilt_staleness.py` | **PASS**：RED=missing/stale(block)，GREEN=fresh/warn/off，renderer 默认 dev；**集成失败路径** `_run_chatbox_prebuilt`（合成旧包、不 spawn）→ rc=1 / `prebuilt_unavailable` / runtime 收口 `prebuilt_stale`；真实 out=stale(≈7.10d) |
| bat 编码 | GBK 解码回读 | 新 env 行与启动行完整，无乱码 |

> `test_prebuilt_staleness.py` 为 L1 开发自检 + 未来永久回归资产；**正式复跑须经适配器**。

## 七、剩余风险

1. **真实 prebuilt live 未跑**：本波未重建，`block` 会拒绝当前旧包——真实启动/`chatbox_ready`/CDP file:// 旁路，待构建后验证（当前不可判定）。
2. **main/preload 新鲜度未纳入 staleness**（只按任务口径看 renderer 源）：若 main 源旧于 `out/main`，prebuilt 可能仍不一致；属 P1/P3 写面，建议构建前一并校验或全量 build。
3. **`--check` 未评估 prebuilt staleness**：launch 时会拒绝并给可执行提示；`--check` 仍只做 provider 预检。
4. **prebuilt 不触发 build 的边界**：`--skipBuild` 依赖既有 `out/`；缺失/路径不符（offset 目录）已由产物检查拒绝。
5. **shared 核/桥**：chatbox 不 eager 起核/桥；本改动不杀共享资源。dev-307 未触碰。

## 八、证据 / 路径

- 代码：`start_dev.py`（resolve_renderer / evaluate_prebuilt_bundle / _run_chatbox_prebuilt / CDP allow_file / chatbox 健康判据）；`启动Eureka座签活测.bat`。
- 变更档：`.trae/documents/20261203_模块0_f43TrackS预构建壳.md`。
- 红先证结果：`test_reports/f43/p3b/prebuilt_staleness_result.json`；脚本 `test_reports/f43/p3b/test_prebuilt_staleness.py`。
- 前序：`test_reports/f43/p0b/P0B_REPORT.md`；`EXECUTION_GUIDE.md` §7/§9/§10。
