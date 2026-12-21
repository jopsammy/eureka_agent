# f31 D3-A · MDLT 新实例 provider seed 数据来源三案对比（S1 / S2 / S3）

> **锚位**：f31 静态语义层叶子 D3-A。依据 = `plan_mdlt_provider_fix.md` §一/§二/§三/§四 A 档/§五 + `d3_settings_api_mdlt.md` §五 + `live_probe_20261019.md`。
> **性质**：只读静态对比 + 方案推荐 + 可机判判据设计；**不落产品代码、不启停实例、不碰核/桥/共享面、不读取任何凭据值**。
> **密钥纪律**：本档只出现键名、路径、在场性与计数；不出现任何凭据、密钥、令牌的实际值。所有涉及 `apiKey` 的描述均为键名或在场性。
> **结论先行**：S1 单独不可用（父渲染层 store 当前 `withKey=0`）；**推荐 S2 全局配置作为 seed 数据源**（读取 provider 段并在受控脚本内组装为产品同构 seed）；S3 为次优备选（需先证明 keyless provider + env 通道能穿过 Cherry 同步与核 provider 解析）。

## 〇、三段交接

| 段 | 内容 |
|---|---|
| (1) 工程过程 | ① 读四份必读材料与两份只读脚本；② 抽取三案的事实边界（来源、key 可获得性、落盘面、同构度）；③ 对照产品 seed 通道（`EurekaInstanceLauncher` / `ConfigSeedService`）与核 provider 解析面（`OpenCodeKernelManager` / `provider.ts`）；④ 形成推荐、风险表、判据、五步前置序列与红先证设计；⑤ 落盘本档；⑥ 运行文档结构断言 `d3a_assert.py` 的 GREEN / RED 两跑。 |
| (2) 交接状态 | **本叶静态对比 = 已完成并落盘**；**运行期验证 = 未执行**（本叶不启停实例）；**GN-004 = 未发起**（按本叶硬纪律不嵌套子代理，由批次层审查）；**执行批 = 未开始**。 |
| (3) 最终结果 | 三案对比表（§一）、单选推荐 S2 与 5 条理由（§二）、R1~R6 风险表（§三）、V1~V9 可机判判据（§四）、五步前置序列（§五）、U1~U8 未闭合项（§六）、器械自检与红先证设计（§七）。 |

## 一、三案对比

> 事实口径：S1 的 `61 / 1 / 0` 与 S2 的「provider 1 条、带 apiKey、models 3 条」来自 `live_probe_20261019.md:11-12`；本叶不重新读取凭据，不重跑 CDP。S3 的「当前未持有 provider key env」来自 `plan_mdlt_provider_fix.md:68`（本进程 `EUREKA_*` 0 键）与核侧 env 解析条件（`opencode/packages/opencode/src/provider/provider.ts:1523-1533`）。

| 项 | S1 渲染层元数据 | S2 全局配置 | S3 环境变量 |
|---|---|---|---|
| 1. 数据来源与获取方式 | 运行中父实例 CDP `http://127.0.0.1:9333/json/list` → `Runtime.evaluate` 读 `window.store.getState().llm`；白名单键 = `providers` / `defaultModel` / `quickModel` / `translateModel` / `topicNamingModel` / `quickAssistantId` / `settings`（`seed_instance.py:58-74`） | 文件 `%USERPROFILE%\.config\opencode\opencode.json`（即 `~/.config/opencode/opencode.json`）；只读键名 = `provider.Cherry-deepseek.options.apiKey`、`provider.Cherry-deepseek.options.baseURL`、`provider.Cherry-deepseek.models`、`provider.Cherry-deepseek.name`、`provider.Cherry-deepseek.npm`、`model`；不转写值 | seed 文件 `<inst>/userData/eureka_config_seed.json` 仅含 keyless provider 元数据；运行期由进程环境注入 key（建议键名 `EUREKA_MDLT_PROVIDER_KEY`，仅键名示例）；核侧要求 provider 配置的 `env` 数组指向该键（`opencode/packages/opencode/src/provider/provider.ts:1523-1533`） |
| 2. key 可获得性 | **当前不可用**：父实例 store `total=61 / enabled=1 / withKey=0`，唯一启用项为 `cherryin`（`live_probe_20261019.md:11`） | **当前可用**：全局 config 存在 provider（键名 `Cherry-deepseek`）且带 apiKey，models 3 条（`live_probe_20261019.md:12`）；本叶未读取值 | **当前未持有**：既有证据未显示 provider key env 已注入；需执行者运行期提供。即使注入，Cherry 同步面先以 `isSyncableProvider` 过滤空 key（`OpenCodeKernelManager.ts:138-142`），keyless provider 不会进入同步 |
| 3. seed 文件是否含凭据（落盘面） | **不含**（当前 withKey=0）；若未来 store 出现 key，则随 seed 落盘 | **含**：受控脚本读取全局 `options.apiKey` 后直接写入 seed；产品首启读后即删（`EurekaInstanceLauncher.ts:894-907`），但首启失败/崩溃时文件可能残留 | **不含**：seed 仅 keyless 元数据；key 只在进程环境与核运行期内存中，不落 seed 文件 |
| 4. 与产品既有 seed 通道同构度 | **高**：直接复用 `buildSeedPayload` 的 7 字段白名单（`ConfigSeedService.ts:19-27,38-46`），payload 结构与产品导出侧一致 | **中**：全局核 config 的 provider 片段需映射为 Cherry `Provider` 形状（`id/type/name/apiKey/apiHost/models/enabled`，`cherry-studio-v1.9/src/renderer/src/types/provider.ts:103-113`），再走同一 seed 文件与白名单导入；非密钥 llm 字段需以 `llm.ts` 初始形态补齐（`llm.ts:56-104`） | **低**：keyless provider 不走产品导出侧语义；Cherry 同步要求非空 key（`OpenCodeKernelManager.ts:138-142`），且核 env 解析要求 config `provider.env`（`opencode/packages/opencode/src/provider/provider.ts:1523-1533`），现有 `buildKernelProviderConfig` 不写 `env`（`OpenCodeKernelManager.ts:108-134`） |
| 5. 优点 | 零凭据落盘；与产品 seed 结构最接近；实现面最小；可复用既有 `seed_instance.py --from-cdp` | **唯一当前带 key 的来源**；单文件读取、可确定性映射；无需改 `start_dev.py` / `OpenCodeKernelManager.ts`；seed 仍走产品导入即删路径；失败为 fail-safe | 凭据不落盘；seed 体积最小；若通道打通，安全面优于 S2；可与设置面板 key 录入共用同一把 key |
| 6. 缺点 | **单独不可用**：无 key 的 seed 对 MDLT 注入无效；若误用 keyless seed，会得到「可启动但 provider 不可用」的假就绪 | 凭据复制到 test_reports 下的 seed 文件；全局 config 形状与 Cherry Provider 有差异，需映射；首次同步可能写共享核全局 config | 当前未证明可用：Cherry 同步过滤空 key；核 env 通道要求 config `provider.env`；需要产品/脚本改动；key 在进程环境中可被同机进程读取 |
| 7. 风险 | 假绿风险：keyless seed 通过结构校验但 `enabledWithKey=0`；若判据只看文件存在会误判 ready | R1 凭据落盘；R2 形状漂移；R3 全局 key 过期/失效；R4 共享全局 config 写入；R5 seed 导入时序；R6 错实例/清场残留 | R1 环境变量泄漏面；R2 keyless provider 被同步过滤；R3 核不认 env；R4 需要产品码改动；R5 与共享核/桥的窗口冲突；R6 回退成本 |
| 8. 需要的闸门 | 若新增/复用探针脚本：rules-6 变更档；若与 f24/f30 共用脚本或写面：G-f31-3；无凭据落盘，不需要凭据专项授权；G-f31-1/2/4 不触发；craft = 若手册固化时触发 | **人类显式授权 = 必需**（读取全局 key 并写入含凭据 seed 的落盘面）；**rules-6 变更档 = 必需**（新增/修改 seed 脚本）；G-f31-3 = 条件触发（首次同步可能写共享核全局 config，或复用他支线脚本/写面）；G-f31-2 = 不触发（不改产品继承策略）；G-f31-4 = 不触发（不碰 public/、modules、cherry）；craft = 若把手法固化进手册时触发 | **人类显式授权 = 必需**（env 注入 key）；**rules-6 变更档 = 必需**（产品/脚本改动）；G-f31-2 = 触发（新增 env 通道属策略选择）；G-f31-3 = 条件触发（共享核/桥窗口）；G-f31-4 = 仅在触及受保护资产时触发；craft = 手册固化时触发 |
| 9. 可机判验证判据 | `withKey>=1`（当前=0，直接红）；seed 结构 `schemaVersion=1` + `providers` 数组非空 + `enabledWithKey>=1`；seed 消费后文件不存在；store 计数 `enabled>=1 && withKey>=1` | 全局 config `provider` 键数=1、目标键 `Cherry-deepseek` 存在、`hasApiKey=true`、`models` 键数=3；seed 结构 V1；路径 V2；消费 V3；store V4；agent model V5；日志 V6；核 config V7；注入 V8；密钥卫生 V9 | seed `enabledWithKey=0`（设计如此）；子进程 env 键存在且非空（只记计数）；核 config 目标 provider 的 `env` 数组包含该键名；同步后核 `/config` provider 可解析；日志 `No syncable providers`=0 |
| 10. 失败回退 | 直接回退到 S2；若仍无 key，改走设置面板真实录入路径（G-SET-API），不得宣称 provider ready | 删除 seed，按无 seed 全新引导重起；改走 S1 元数据 + 设置面板人工录入；若已写共享全局 config，先核对再按协同窗口回退 | 回退到 S2；若已改产品码，按 rules-6 变更档逐项回退；不得保留半成品 env 通道 |

## 二、推荐方案

**推荐方案：S2**（全局配置作为 provider seed 数据源；单选）。

采纳形态（明确边界）：

1. **只读来源 = 全局核 config 的 provider 段**：目标键 `provider.Cherry-deepseek`；读取 `options.apiKey`、`options.baseURL`、`models`、`name`、`npm` 与顶层 `model`。全程只在受控 seed 脚本内存中使用，不打印、不写日志。
2. **映射为 Cherry Provider**：全局键 `Cherry-deepseek` 去掉 `Cherry-` 前缀 → seed provider `id=deepseek`；`npm` 反推 `type`（`@ai-sdk/anthropic`→`anthropic`，`@ai-sdk/openai`→`openai-response`，其余→`openai`）；`options.baseURL`→`apiHost`；`options.apiKey`→`apiKey`；`models` 的键→`models[].id`，`name` 保序；`enabled=true`。
3. **补齐非密钥 llm 字段**：`defaultModel` 由顶层 `model` 拆成 `provider/model` 后构造 `Model`；`quickModel` / `translateModel` / `topicNamingModel` 复用同一 `Model`；`quickAssistantId=''`；`settings` 取 `llm.ts` 初始形态（`llm.ts:74-103`）。这样 seed 结构与 `ConfigSeedService` 的 7 字段白名单完全同构（`ConfigSeedService.ts:19-27`）。
4. **写入与消费仍走产品通道**：写 `<root>/test_reports/instances/dev-<N>/userData/eureka_config_seed.json`，先于 spawn；产品首启读后即删（`EurekaInstanceLauncher.ts:453-467,754-770,894-907`）。不新增产品继承入口，不改 `start_dev.py`，不碰共享核/桥。

理由（引用证据）：

- **R1 唯一当前带 key 的来源**：`live_probe_20261019.md:11-12` 实测父 store `61/1/0`（withKey=0），全局 config 的 `Cherry-deepseek` 带 apiKey 且 models 3 条；`live_probe_20261019.md:19` 明确「A1 从父 store seed 路径不足以产出可用 seed」。S2 是当前唯一同时具备 provider 元数据与 key 的来源。
- **R2 不改产品码即可复用既有 seed 通道**：seed 文件名/路径/结构校验/读后即删在产品侧已存在（`EurekaInstanceLauncher.ts:453-467,471-477,754-770,894-907`；`ConfigSeedService.ts:19-27,38-46,66-74`）；本方案只新增/修改 `test_reports` 下的受控脚本，符合 `plan_mdlt_provider_fix.md:123` 的 A1 最小修复边界。
- **R3 映射可确定性对齐核侧 provider key**：`buildKernelProviderConfig` 以 `Cherry-${provider.id}` 生成核侧键（`OpenCodeKernelManager.ts:108-110`）；把全局 `Cherry-deepseek` 映射为 `id=deepseek` 后，核侧仍生成 `Cherry-deepseek`，与现有全局段同名，便于幂等与对账；模型名可从 `models` 键直接取得，避免 `model.split(':')` 的空 modelId 问题（`EurekaAgentService.ts:1275-1278`）；若全局段已存在且 key/models 一致，`syncKernelProvider` 走 `already synced`（`EurekaAgentService.ts:1316-1321`），不写共享全局 config。
- **R4 爆炸半径最小**：仅写 `test_reports/instances/<tag>/userData` 下的 seed；不改 `start_dev.py`、不改 `OpenCodeKernelManager.ts`、不重启共享核/桥，因此不触发 G-f31-2/G-f31-4；与 `plan_mdlt_provider_fix.md:127` 的 A 档「零产品写面」一致。
- **R5 失败为 fail-safe**：seed 结构非法会被主进程拒绝落盘（`EurekaInstanceLauncher.ts:471-477,767-769`）；已落盘但损坏/版本不符时读后即删并回到全新引导（`EurekaInstanceLauncher.ts:900-907`；`ConfigSeedService.ts:49-55`），不会把错误配置长期注入实例。

**次优备选：S3（keyless 元数据 seed + env key）**。触发条件（任一）：

- 人类明确禁止把 key 复制到 `test_reports` 下的 seed 文件；或
- S2 的全局 provider 无法映射为 Cherry Provider（形状/类型/模型不兼容）；或
- 先完成并验证 keyless 通道：Cherry 同步不再以空 key 过滤，且核 config 的 `provider.env` 能指向注入键（当前 `isSyncableProvider` 与 `buildKernelProviderConfig` 均不满足，见 `OpenCodeKernelManager.ts:108-142`；核 env 解析见 `opencode/packages/opencode/src/provider/provider.ts:1523-1533`）。

**S1 不作为独立推荐**：当前 `withKey=0`，单独产出的 seed 对 MDLT 注入无效；仅可作为「非密钥 llm 元数据」的补充来源，不构成独立 seed 数据源。

## 三、风险表（R1~R6）

| ID | 风险 | 触发条件 | 缓解 | 残留 |
|---|---|---|---|---|
| R1 | 凭据复制到 seed 文件后落盘 | S2 脚本把全局 `options.apiKey` 写入 `eureka_config_seed.json`；首启失败/崩溃时文件未删除 | 受控脚本不打印、不写日志；seed 只写目标实例 userData；写后校验路径与 ACL；首启后断言文件不存在；失败即按实例清理 | 进程在「写入后、删除前」崩溃时可能残留；需执行批收尾扫描并删除 |
| R2 | 全局 config 形状漂移导致映射失败 | `npm` 出现新值、`models` 为空、`options.baseURL` 缺失、provider 键不是 `Cherry-*` | 映射前做键名/类型白名单校验；`models` 为空或必填键缺失即中止；seed 落盘前跑结构断言 | 新 provider 形状需扩展映射；未覆盖形状一律 fail-closed |
| R3 | 全局 key 过期/失效导致会话 401 | 全局 config 的 apiKey 已轮换或 provider 端点不可用 | 预检只检查「存在/非空/模型数」，不读取值；首回合注入前做 provider 断言；失败即停，不重试写盘 | key 有效性只能由真实调用证明；预检不能替代端到端 |
| R4 | 首次同步写共享核全局 config，影响他支线 | seed 的 provider id/apiKey/models 与全局现有 `Cherry-deepseek` 不一致，`syncKernelProvider` 走写盘分支（`EurekaAgentService.ts:1314-1337`） | 映射目标与现有键同名；写前只读比对 `providerKey/models` 结构（不比较/不打印 key 值）；若需新增/改键，先走 G-f31-3 协同窗口 | 共享全局 config 的写入不可完全本地化；他支线在飞会话可能受 provider 变更影响 |
| R5 | seed 导入时序/覆盖导致 store 未更新 | seed 写入晚于 spawn；渲染层 rehydrate 覆盖；`initConfigSeedImport` 未执行 | 严格先写 seed 再 spawn（产品通道本就如此）；首启后断言 seed 已消费、store 计数达标；不达标即停 | 启动窗口内仍可能被用户操作/异常启动打断；以文件与日志双判据兜底 |
| R6 | 错实例/清场残留 | offset 与 tag 不一致、userData 路径算错、实例未按 PID 清理 | 用 `instanceSeedPath` 同构公式算路径；领用 `OFFSET_REGISTRY`；只按本实例 PID/端口清场；收尾断言 seed 文件不存在 | 人工误操作仍需流程复核；错误实例可能短暂占用资源 |

## 四、可机判验证判据（V1~V9）

> 总原则：每条均为等值/计数/结构判据；禁止开放描述。执行批单轮 ≤5min，脚本内建 deadline，输出只含计数与键名。

- **V1 seed 结构**：`schemaVersion == 1`；`llm.providers` 为数组且 `len >= 1`；`llm.providers` 中 `enabled == true` 且 `apiKey` 非空的条数 `>= 1`；输出 `providersTotal / enabled / enabledWithKey` 三个计数，不输出 key 值。
- **V2 seed 路径**：实际路径字符串 `== <root>/test_reports/instances/dev-<N>/userData/eureka_config_seed.json`（与 `instanceSeedPath` 同构，`EurekaInstanceLauncher.ts:461-467`）。
- **V3 seed 消费**：首启后 `Test-Path <seed>` 为 `False`；或日志 `配置 seed 已导入` 计数 `>= 1`（`EurekaInstanceLauncher.ts:894-907`）。
- **V4 store 计数**：CDP 读 `window.store.getState().llm`，`providersTotal >= 1`、`enabled >= 1`、`enabledWithKey >= 1`；`enabledIds` 包含目标 `deepseek`（或映射后的目标 id）。
- **V5 agent 模型**：`<inst>/userData/Data/agents.db` 中 `agents.type='eureka'` 的 `model` 非空；按 `:` 拆分后 `providerId` 与 `modelId` 均非空；`modelId == deepseek-flash`（或全局 config 的实际目标模型名）。
- **V6 日志计数**：首回合后当前启动窗口 `No syncable providers for opencode kernel` 计数 `== 0`；`Eureka session has no bound model` 计数 `== 0`；`kernel provider (already )?synced` 计数 `>= 1`。
- **V7 核配置**：`GET http://127.0.0.1:<kernel>/config` 的 `provider` 键集合包含 `Cherry-deepseek`；`provider['Cherry-deepseek'].models` 键集合包含目标 `modelId`；顶层 `model` 可解析为 `Cherry-deepseek/<modelId>`。
- **V8 端到端**：CDP 注入带 marker 的 prompt（原生 setter + `input` + `Enter`）后，核 user part 含 marker、回合 done、assistant 文本长度 `> 0`；不把 user echo 误判为 assistant。
- **V9 密钥卫生**：seed 是唯一含 key 的临时文件；stdout / 启动日志 / 探针输出中凭据形态正则计数 `== 0`；首启成功后 seed 文件不存在；若首启失败，收尾删除计数 `== 1`。

## 五、五步前置序列

| # | 步骤 | 动作 | 机判点 | 失败处理 |
|---|---|---|---|---|
| 1 | seed | 受控脚本从 S2 全局 config 读取 provider 段并映射；写 `<inst>/userData/eureka_config_seed.json`；全程不打印 key | V1 + V2；写前 `providersTotal>=1`、`enabledWithKey>=1`；写后文件存在 | 中止启动；删除半成品 seed；不进入下一步 |
| 2 | launch | `EUREKA_SPECTRUM_OFFSET=N` 直起 offset 实例；无窗；单实例；按时限等待 | `runtime_ports_dev-<N>.json` 存在；vite/cdp/api 期望口 LISTENING；无第二实例 | 受控停止本实例；保留日志；不进入下一步 |
| 3 | onboard | 等渲染层初始化；确认 onboarding 门已闭合（seed 带 `onboardingCompleted=true`） | V3 + V4；`textarea`/主 UI 锚点命中 `>0`；store 计数达标 | 停止本实例；判定 seed 未消费或 store 未就绪 |
| 4 | provider 断言 | 检查 agent model、日志、核 `/config` | V5 + V6 + V7；三项全过才继续 | 停止本实例；不得注入 prompt；登记失败原因 |
| 5 | 注入 | CDP 原生 setter + `input` + `Enter` 注入 marker prompt | V8；marker 命中、回合 done、assistant 文本非空 | 标记 NOT_READY；不宣称 provider 可用；按 §三 回退 |

> 执行批纪律：五步在同一 §4.16 时限内；脚本内建 deadline；实例按 offset 领用/释放；收尾只按本实例 PID/端口；共享核/桥不动。

## 六、未闭合项

| # | 未闭合项 | 性质 | 处置入口 |
|---|---|---|---|
| U1 | 运行期 RED / GREEN 两跑未在本叶执行 | 本叶不启停实例 | 执行批按 §七 设计执行；运行期回执另存 `runtime_red.txt` / `runtime_green.txt` |
| U2 | GN-004 未发起 | 本叶硬纪律不嵌套子代理 | 由批次层/拉起方发起独立审查；本叶不宣称闭合 |
| U3 | S2 → Cherry Provider 映射未落代码/未跑通 | 设计已给出，执行未做 | 执行批在 `test_reports/f31/provider/` 或 `test_reports/f31/static_lead/d3a/` 落受控脚本并跑 V1 |
| U4 | seed 导入后 eureka agent 的 model 是否必然非空未证明 | 依赖 seed 导入与 agent 初始化顺序 | 执行批用 V5 机判；失败则回到设置面板/模型绑定路径 |
| U5 | 含凭据 seed 的落盘授权未取得 | 人类授权面 | 执行前显式请示；未授权不得执行 S2 |
| U6 | 首次同步是否写共享核全局 config 未实测 | 共享面 | 执行前只读比对目标键；如需写，走 G-f31-3 协同窗口 |
| U7 | 本叶 `task_id` 不可自取 | 台账 | 由拉起方从 `task` 工具结果回填 `tasks.md` |
| U8 | S3 的 env 通道可用性未证明 | 备选方案的前置 | 仅在触发 S3 时补证：Cherry 同步是否接受空 key、核 config 是否写 `provider.env` |

## 七、器械自检与红先证设计

### 7.1 本叶已执行的器械自检（文档结构断言）

- 断言脚本：`test_reports/f31/static_lead/d3a/d3a_assert.py`；只读本档，不联网、不读凭据、deadline ≤240s。
- GREEN：本档通过「八节齐备 / 三案齐备 / 推荐唯一 / 判据 ≥5 / 风险 = 6 / 步骤 = 5 / 禁词 = 0 / 凭据形态 = 0」检查。
- RED：内存副本删除 S3 全部字样，期望断言失败（非零退出；证明判据能红，不是恒真）。
- 回执：`green.txt` / `red.txt` 与本档同目录。

| 自检项 | 取法 | 结果 |
|---|---|---|
| 文档存在性 | `Test-Path` 本档 | PASS（文件存在） |
| 八节齐备 | `## 〇` ~ `## 七` 逐节命中 | PASS（SECTIONS=8） |
| 三案齐备 | `S1` / `S2` / `S3` 各至少 1 处 | PASS（CASES=S1:8,S2:18,S3:12） |
| 推荐唯一 | `推荐方案：**Sx**` 命中数 `== 1` | PASS（RECOMMENDATIONS=1） |
| 判据数量 | `- **Vn` 行数 `>= 5` | PASS（CRITERIA=9） |
| 风险数量 | `| Rn |` 行数 `== 6` | PASS（RISKS=6） |
| 五步数量 | `| n |` 行数 `== 5` | PASS（STEPS=5） |
| 禁词 | 任务书指定两禁词计数 `== 0` | PASS（BANNED=0） |
| 凭据形态 | 凭据前缀长串计数 `== 0` | PASS（CRED=0） |
| RED 区分力 | 删 S3 后期望断言失败 | PASS（RED_FAILS=1，case S3 missing） |

### 7.2 运行期红先证设计（执行批执行，本叶未执行）

- **RED（反事实）**：故意不写 seed，直接起新 offset 实例并注入 prompt。期望复现两条指纹：
  - `No syncable providers for opencode kernel` 计数 `>= 1`；
  - `Eureka session has no bound model` 计数 `>= 1`；
  - 可附加：`agents.model` 为空或不可解析。
  - 若两条指纹均未出现，判「RED 不成立」——说明当前实例仍有其他 provider 残留，不得用该实例做 GREEN 对照。
- **GREEN（正向）**：按 §五 五步先写 S2 seed，再起同 offset/同口径新实例；同一日志窗口内两条指纹计数 `== 0`，且 V1~V8 全过、V9 密钥卫生通过。
- **两跑制记录**：RED / GREEN 各留一份输出（命令、时间、offset、实例 tag、计数）；RED 必须是「期望失败」而不是产品失败；GREEN 必须是「判据全过」而不是仅「进程起来了」。
- **器械自检**：RED/GREEN 前先证明观测动作发生——CDP 目标页 `querySelector` 命中 `>0`；注入内容在核侧可检索；实例 PID/端口 owner 与预期一致；日志文件 mtime 在本次启动窗口内。
