# Test3 Mock 回归清单 — F7 G-7a（s0402 适用部分）

> 口径承 T15 先例（本工程 UI 载体 = cherry renderer + 模块8 IDE 面板，非 Streamlit）。
> 触发任务：F7 G-7a 机械回归（2026-09-13，人类批准恢复）；含本日修复
> `20260913_模块0_修复watcher宿主早于appReady创建.md` 后的后置态。

## 一、Mock / 替身面

| # | Mock / 替身 | 落点 | 本轮是否被消费 | 判据 |
|---|-------------|------|---------------|------|
| 1 | `@logger` alias 替身（主进程） | `cherry vitest.config.ts` main project `resolve.alias` → `tests/__mocks__/LoggerService.ts` | 是（Test1 cherry targeted 219 passed） | 真实 `LoggerService` 不加载、无 `vi.mock` 依赖；替代 AGENTS.md §4.9 |
| 2 | `window.electron` / IPC 桩（renderer-browser） | `tests/renderer.browser.setup.ts` + 各测试内 `vi.mock('@renderer/...')` alias 形 | 是（Test3 browser 82 passed） | mock 导出面完整；`vi.mock` 用 `@renderer/...` alias 形（AGENTS.md §4.8 三行为差异） |
| 3 | 模块8 dist 消费（vite alias `@ide-panel`） | cherry `electron.vite.config` renderer alias → `modules/模块8_IDE协同面/dist` | 是（IdePanel/IdePanelBatch3/E7 等 browser 用例真渲染） | dist 产物真实加载；react/react-dom externalize 对齐 cherry（防双实例） |
| 4 | `@watcher-host` 消费（模块9 shared 投影） | cherry 主进程 `watcherHost.ts`/`watcherHostClient.ts` import `@watcher-host` | 是（Test1 cherry targeted 覆盖 idePanelIpc/watcher client） | 模块9↔模块8 零依赖边；公共契约（frames/host_protocol schema）为唯一交汇 |
| 5 | `WATCHER_HOST_CLIENT=inprocess` kill-switch | `cherry vitest.config.ts` main project `test.env` | 是（Test1 cherry targeted） | 单测无 `utilityProcess` → 钉进程内形态；生产真身由 integration/G-7b 真机验证 |
| 6 | 无 Mock 需求项 | — | — | 本轮无新增需 Mock 的外部依赖 |

## 二、结论

- Mock 面 **6 项核对**：5 项被消费且判据成立，1 项显式登记为「无需求」（非缺失）。
- 无「用等价证据替代固定证据文件」情形（s0402 fallback 禁项未触发）。
- 注意：本项（Test3）**结构性覆盖不到** 生产缺省 `UtilityProcessHost` 真机路径——该路径由
  `tests/integration` 真机冷启动 + 后续 G-7b 联合活测承担（单测环境无 `utilityProcess`）。
