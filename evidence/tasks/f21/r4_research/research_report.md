# F21 R4 调研报告：多开浅隔离实例的配置迁移（provider/key 为何不能直接跟过去）

> 调研型（popper-sword-coding 步骤③证据勘察纪律：file:line 取证、零产品改动、未重启/未 spawn）。
> 发端：人类活测反馈原话——「多实例浅隔离的时候，为什么配置（尤其是供应商、key等）不能直接迁移到新的多开实例上？现在每次一点开又是新的『cherry引导』，provider全没有」。
> 日期：2026-10-06 · 执行：F21 R4 调研 subagent · 状态：调研+方案（待人类裁决迁移范围）

---

## 一、现状取证：为什么新实例「什么都没有」

### 1.1 因果链（全链 file:line）

```
用户在基线实例 UI 点「多开」
  → EurekaInstanceLauncher.spawnInstance()                          [EurekaInstanceLauncher.ts:416-475]
      只注入 2 个 env：EUREKA_SPECTRUM_OFFSET + EUREKA_PROJECT_ROOT  [:220-221 / :318-321]
      （并消毒掉父实例的 EUREKA_DEV_USER_DATA 等 25 键               [:278-304]）
  → 子进程 python start_dev.py --no-kill
  → build_instance_env(): offset≠0 ⇒ base_dir = <工程根>/test_reports/instances/dev-<N>   [start_dev.py:293-294]
      env['EUREKA_DEV_USER_DATA'] = base_dir/userData               [start_dev.py:303]
      （仅 makedirs，不预置任何内容                                   [start_dev.py:304]）
  → cherry 主进程 config.ts:  app.setPath('userData', resolveDataRoot('user_data', …))    [config.ts:7-17]
      user_data 谱：env EUREKA_DEV_USER_DATA 优先，default '<userData>Dev'                 [port_spectrum.json:56]
  ⇒ 新实例的 userData = 全新空目录 ⇒ localStorage 空 ⇒ Redux rehydrate 得 initialState
  ⇒ useOnboardingState(): localStorage['onboarding-completed'] !== 'true' ⇒ OnboardingPage 重现
                                                                        [useOnboardingState.ts:3-7 → Router.tsx:78-79]
  ⇒ llm slice = initialState.providers = 内置系统 provider 清单（无任何用户 key）          [llm.ts:67-104]
```

**一句话：这不是 bug，是 E60 浅隔离的正设**——userData 被声明为 per_instance（port_spectrum.json:15-16：`per_instance: ["userData","vite","cdp","api"]`），新实例 = 全新数据根，一切从零；只是「从零」的具体体验（引导页重现 + provider 全无）对人类构成了摩擦。

### 1.2 provider/key/模型配置的确切存储位置与形态

| 层 | 位置 | 形态 |
|---|---|---|
| Redux slice | `store/llm.ts:56-104` | `LlmState.providers: Provider[]`（每个 provider 携带 `apiKey`/`apiHost`/`models`/`enabled`）+ `settings`（vertexai `serviceAccount.privateKey`、awsBedrock `accessKeyId/secretAccessKey/apiKey`、cherryIn `accessToken/refreshToken`）+ 默认模型四件（defaultModel/quickModel/translateModel/topicNamingModel） |
| 持久化 | `store/index.ts:89-101` | redux-persist，key=`cherry-studio`，version=209，storage=`redux-persist/lib/storage`（即 **localStorage**，index.ts:22） |
| 物理落点 | `<userData>/Local Storage/leveldb/` | **Chromium leveldb 二进制**（非明文 JSON 文件；非跨实例可直接读写的格式） |
| onboarding 标志 | `useOnboardingState.ts:3-7` | localStorage 独立键 `onboarding-completed === 'true'`（同一 leveldb） |

其余设置（settings/websearch/translate/mcp 等全部 slice）同一 localStorage 主键下；消息库在 `<userData>/IndexedDB`（Dexie）；eureka 会话登记簿在 `<userData>/Data/agents.db`（`main/utils/index.ts:53-54`：`Data` 目录挂 userData 下，**随 userData 走 per-instance**）。

### 1.3 磁盘实证（2026-10-06）

| 目录 | 内容 |
|---|---|
| `C:\Users\jopsa\AppData\Roaming\CherryStudioDev` | 基线 dev userData（default `<userData>Dev`）；leveldb 512,907 B / 9 files；`Data/` 含 agents.db、cherrystudio.sqlite 等 |
| `D:\eureka_agent\test_reports\instances\{dev-10,20,30,40,100}\userData` | 5 个多开实例数据根；dev-100 leveldb 219,647 B / 5 files（首启后初始态写入；无用户 provider） |

即：**每个多开实例都从空 userData 冷启**，人类每次都要重走引导 + 重配 provider，痛点实锤。

### 1.4 迁移通道的既有资产（可复用面）

- **launcher spawn 面**：`EurekaInstanceLauncher.spawnInstance` 已有 preview→确认→spawn 完整 IPC 链（`EurekaInstanceLauncher.ts:477-500`，preload 暴露 `preload/index.ts:30`），spawn 前可插「播种」步骤；spawn env 构造为纯函数（可测）。
- **备份通道**：`BackupService.backup()/restore()`（`BackupService.ts:65-145`）= 主进程直接拷 IndexedDB/LocalStorage 目录成 zip / 全量恢复+重启。**全量、非选择性、含消息库**——直接复用会把基线会话数据也镜像进新实例，与浅隔离意图冲突（见选项 C）。
- **redux flush**：`store/index.ts:160-164` 已有 `handleSaveData()`（persistor.flush）——若走目录拷贝路线可先冲刷。

---

## 二、方案设计

### 方案 A：spawn 前整目录拷贝（launcher 在 spawn 前，把基线 userData 的 `Local Storage/` 拷入新实例 userData）

- **迁移什么**：`Local Storage/`（= 全部 Redux 设置 + onboarding 标志，**不可选择子集**——leveldb 是单库）。可选再拷 `Data/`（会话簿，**建议不拷**）。
- **迁移时机**：`spawnInstance` 内、`spawnFn` 调用前（先拷后 spawn，零时序竞态；start_dev.py:304 只 makedirs 不清场，已拷内容存活；electron 首启打开 leveldb 即得旧态）。
- **安全考量**：同机同用户目录间拷贝，key 明文本就在基线 leveldb，不新增泄露面；但**运行中 leveldb 快照一致性无保证**（MANIFEST/WAL 半写风险，低概率；后果 = 新实例 rehydrate 失败回落初始态，App 仍可起——fail-safe 但体验倒退）。
- **改动面**：小（launcher 主进程 ~40-80 行 + 拷贝白名单常量；无渲染层/preload 改动）。
- **与 E60 张力**：中——拷的是「全部设置」，无法只给 provider；且把基线引导完成态、全部设置镜像 = 两个实例设置起点相同但之后各自漂移（可接受，但仍是一次性复制非共享）。

### 方案 B：JSON seed 单向播种（父实例导出白名单切片 → seed 文件 → 新实例首启导入后自删）【推荐】

- **迁移什么**：**白名单精确可控**——默认建议 = `llm` slice 全量（providers+各 key+默认模型四件）+ `onboarding-completed` 标志；人类可选扩展（如 websearch/translate 的 key）；**绝不迁**：`u6Adjudication`（治理裁决态）、`Data/`（会话登记簿）、`backup` slice（webdav/s3 凭据——跨实例共享备份目标有互相覆盖备份风险）、一切瞬态。
- **迁移时机**：父实例多开确认弹层加「携带供应商配置（推荐勾选）」→ 父渲染层 `store.getState()` 序列化白名单切片 → 经 IPC 写 seed JSON（落新实例 userData 或 instances 目录）→ 才调 spawn IPC；新实例 `init.ts`（或 onboarding 页加「从基线导入」按钮）检测 seed → 校验版本 → dispatch `updateProviders` 等导入 → **删除 seed（一次性）**。失败路径 = 回落现引导流程（fail-safe）。
- **安全考量**：seed 是明文 JSON 含 key——**落点必须避开工程目录长期驻留**（`test_reports/` 会被打包/上传扫到）：用后即删 + 优先落实例 userData 内；每次 spawn 是否默认勾选由人类裁决。同机同用户边界与 A 相同（不新增攻击面）。
- **改动面**：中（父渲染层导出 ~30-50 行 + 弹层勾选项；launcher 透传 seed 路径 ~10 行；新实例导入 ~40-60 行；preload/IPC 1 条。合计 ~100-150 行，跨三层）。
- **与 E60 张力**：**最小**——单向、一次性、白名单复制初始内容，不共享目录不共享写入路径；E60 的 no_crosstalk 三判据（寻址不串/观测不串/副作用可归因，port_spectrum.json:26-30）均不涉初始内容，只需在 no_crosstalk 定义档补登记「seed 播种例外」。

### 方案 C：复用既有备份通道（spawn 前 backup 基线 → 新实例首启 restore）

- **迁移什么**：全量（IndexedDB 消息库 + LocalStorage 全部 + Data）。
- **迁移时机**：spawn 前打 zip，新实例首启解包（或引导用户手动 restore）。
- **安全考量**：同 A；额外 = 备份 zip 若落工程目录同 B 的驻留风险。
- **改动面**：几乎零新代码（调既有 `window.api.backup.*`）。
- **与 E60 张力**：**最大**——把基线会话库（IndexedDB 消息、agents.db 会话簿）整体镜像进新实例，浅隔离「per-instance 会话/登记簿」名存实亡；且 restore 语义是重启替换，不适配首启流程。**仅列为完整性，不推荐**。

### 方案 D（对照基线）：不迁移，维持现状

即人类抱怨的现状。仅作对照，不展开。

---

## 三、推荐与裁决点

### 推荐：方案 B（JSON seed 单向播种）

理由：① 零二进制快照风险（不碰运行中 leveldb，对比 A）；② 迁移范围白名单精确可勾选、导入前可审计（对比 A/C 的全量不可选）；③ 时机零竞态 + 失败回落现流程（fail-safe）；④ 与 E60 per_instance 声明张力最小，且 seed 语义（单向一次性复制）可在 no_crosstalk 定义档显式登记为例外；⑤ self-iteration 谱系（`.eureka-self-iteration/<tag>/`）同构可复用（本期范围外，扩展点登记）。

### 需人类裁决点清单

| # | 裁决点 | 选项与建议 |
|---|---|---|
| 1 | **迁移范围** | 甲：仅 `llm` slice（providers+keys+默认模型）+ onboarding 标志【建议默认】；乙：+ websearch/translate 等 key 类设置；丙：全部设置（含备份凭据——**不建议**，跨实例备份互踩） |
| 2 | **onboarding 标志是否随迁** | 随迁 = 新实例直接进主界面（provider 已就位）【建议】；不随迁 = 仍出引导页但可一键跳过（引导页可改造成「从基线导入」入口） |
| 3 | **每次 spawn 是否默认勾选携带配置** | 默认勾【建议，摩擦最小】/ 默认不勾（每次显式确认 key 复制） |
| 4 | **seed 落点与生命周期** | 实例 userData 内 + 导入即删【建议】；或 instances 目录 + 即删；是否需再加密（同机场景建议不必） |
| 5 | **E60 no_crosstalk 定义档补登记** | 批准在 `no_crosstalk_definition.md` 登记「seed = 显式单向一次性复制，非共享态」例外条款 |
| 6 | **是否覆盖 self-iteration 谱系** | 本期仅 regular 多开【建议】；self-iteration 后续同构复用 |

---

## 附：证据锚点索引

| 事实 | file:line |
|---|---|
| redux-persist localStorage（key=cherry-studio v209） | cherry `src/renderer/src/store/index.ts:22,89-101` |
| providers/keys 结构 | cherry `src/renderer/src/store/llm.ts:25-104` |
| onboarding 判定 | cherry `src/renderer/src/hooks/useOnboardingState.ts:3-7`；`Router.tsx:78-79` |
| userData 重定向 | cherry `src/main/config.ts:7-17`；`port_spectrum.json:56` |
| 实例数据根推导 | `start_dev.py:252-304`（:293-294 base_dir、:303 EUREKA_DEV_USER_DATA） |
| E60 边界声明 | `port_spectrum.json:14-30`（per_instance 含 userData） |
| launcher spawn 面 | cherry `src/main/services/EurekaInstanceLauncher.ts:213-223,416-475`（env 消毒 :278-304） |
| 备份通道 | cherry `src/renderer/src/services/BackupService.ts:65-145` |
| Data 目录随 userData | cherry `src/main/utils/index.ts:53-54` |
| 磁盘实证 | `%APPDATA%\CherryStudioDev`（基线 512KB leveldb）vs `test_reports/instances/dev-{10,20,30,40,100}/userData`（2026-10-06 查证） |
