# F21 R4-B 实施证据索引（impl/）

> 任务：F21 R4-B 多开配置 JSON seed 单向播种（人类裁决方案 B + 弹层勾选默认勾）。
> 变更档 = `.trae/documents/20261006_模块0_多开配置seed迁移.md`。日期：2026-10-06。
> 纪律：popper-sword-coding（红先证两跑 / 器械自检 / mock spawn 不真拉进程 / 全程禁真 spawn 禁重启）。

## 红先证两跑（红先证全案强制）

| 跑 | 文件 | 结果 | 归因 |
|---|---|---|---|
| RED #1（实现前） | `red_main.txt` | exit=1，17/17 败（新导出面缺席：readConfigSeedOnce not a function 等） | 产品 seed 导入/落盘面缺席 |
| RED #1（实现前） | `red_renderer.txt` | exit=1，Failed to resolve '../ConfigSeedService' | 渲染层 seed 服务缺席 |
| RED #1（实现前） | `red_ui.txt` | exit=1，3/3 败（勾选框锚点零命中） | 弹层勾选框缺席 |
| RED #1（实现前） | `red_e4_conn.txt` | exit=1，1 败 \| 5 过（仅 seed 断言败） | e4 连带断言精确红（其余旧用例绿=连带面收敛） |
| RED #2（反事实判据） | `red_counterfactual.txt` | 8/8 全 AssertionError（main 4 + renderer 2 + browser 2，临时文件跑毕即删） | 判据非恒真（区分力证明） |
| GREEN（终态） | `green_main.txt` | 17/17 passed（exit=0） | — |
| GREEN（终态） | `green_renderer.txt` | 7/7 passed（exit=0） | — |
| GREEN（终态） | `green_ui.txt` | 3/3 passed（真实 Chromium；exit=0） | — |
| GREEN（终态） | `green_e4_conn.txt` | 6/6 passed（e4 全套含连带更新断言；exit=0） | — |

复算命令（node 经 Python subprocess，本机安全层约束）：

```
node node_modules\vitest\vitest.mjs run --project main src/main/services/__tests__/EurekaInstanceLauncher.f21r4b.test.ts
node node_modules\vitest\vitest.mjs run --project renderer src/renderer/src/services/__tests__/ConfigSeedService.f21r4b.test.ts
node node_modules\vitest\vitest.mjs run --project renderer-browser src/renderer/src/pages/agents/components/__tests__/SpawnInstanceButton.f21r4b.test.tsx
node node_modules\vitest\vitest.mjs run --project renderer-browser src/renderer/src/pages/agents/components/__tests__/SpawnInstanceButton.f21e4.test.tsx
```

## 回归（既有套件无损）

| 套件 | 文件 | 结果 |
|---|---|---|
| launcher E4 既有（main） | `regression_launcher_e4.txt` | 25/25 passed（exit=0） |
| launcher E5 既有（main） | `regression_launcher_e5.txt` | 16/16 passed（exit=0） |
| SelfIterationTrigger E5 既有（browser） | `regression_selfiter_e5.txt` | 10/10 passed（exit=0；组件零触碰，spawn 单参调用不受签名扩展影响） |
| typecheck node + web | `typecheck.txt` | 双 exit=0（含 preload/IPC 契约面类型） |

## 安全边界确认

- **key 仅同机父→子单向**：全链路 = 渲染层 IPC（contextBridge）→ 主进程本地文件写 → 新实例本地读；零网络面（无 fetch/net/axios）。
- **seed 即删**：主进程 `readConfigSeedOnce` 读到即删（absent/imported/discarded 三态均无残留）；落 per_instance userData 域，不落工程目录。
- **白名单结构性排除 backup 凭据**：`green_renderer.txt` 断言 webdav/s3 凭据与主题/治理态/websearch key 零出现（红线用例）。

## 数据流（导出 → 落盘 → 导入 → 即删）

```
父实例弹层勾选（默认勾，data-eureka="spawn-carry-seed"）
  → buildSeedPayload(store 快照经 window.store)   [ConfigSeedService.ts 白名单 7 字段+onboarding]
  → spawnInstance('regular', seed) IPC             [preload +seed 可选参数，向后兼容]
  → 主进程 spawn 前 writeSeed                       [instanceSeedPath → <新userData>/eureka_config_seed.json]
  → 新实例首启 init.ts initConfigSeedImport         [readSeed IPC ∥ rehydrate；await bootstrapped 后应用]
  → applySeedToStore：守卫→白名单重拾→importLlmSeed→onboarding 置位→SEED_IMPORTED_EVENT
  → 主进程读后即删（无论成败）                       [readConfigSeedOnce 单向一次性]
```

## 实施中发现并修复的器械/环境问题（非产品缺陷）

1. main 测试期望路径硬编码 `/` 分隔符——外部化 node:path 不经 vi.mock 拦截（Windows 真身反斜杠）；
   修 = 期望经 `path.join` 构造（e4 套件同款规避）。
2. 测试文件缺名导入（SEED_IMPORTED_EVENT 从未导出它的模块导入）在 rolldown 互操作下静默变
   undefined → 事件监听挂错；修 = 从 useOnboardingState 正确导入。
3. **TDZ 环复燃**：组件静态引 store/index 或 ConfigSeedService 静态引 llm.ts，均经
   config/models/vision.ts → AssistantService 进入已知环（AGENTS §4.8）；修 = 组件经
   `window.store`（启动即挂全局）取快照 + ConfigSeedService 对 llm.ts 改 type-only +
   动态 import（生产侧切断，零测试侧大面 mock）。
4. vi.hoisted 嵌套于 vi.stubGlobal 参数位被提升变换撕裂（SyntaxError）；修 = 平铺 stubGlobal。

## 零副作用声明

全程未真 spawn 任何进程（DI mock spawnChild/seedOps）；未重启 dev；未触 CDP（通道 A 承载）；
`public/**` 零触碰；SpawnInstanceButton 的 Popover JSX（R1-A zIndex 面，:141 附近）零触碰；
临时反事实/scratch 文件跑毕即删。
