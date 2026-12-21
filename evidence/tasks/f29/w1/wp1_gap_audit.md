# f29 WP1 gap audit（先审计后写码）

> 日期：2026-11-01 · 执行者：f29-WP1（受 GL-S5-W1-PLAN 委派）
> 性质：**只读审计**（grep / Read），本文件落盘前未写任何代码。
> 三值：**未闭合**（审计结论已完成；WP1 闭合受挂点缺口阻断至 `当前不可判定`）。
> 依据：`AGENTS.md` §4.1.1 / §4.2.1（逐文件列名）/ §4.10 / §4.13；`f29 spec.md §四 FC1`；`tasks.md §三`；`20261101_模块0_W0_PLAN_f25A批与f29独立面设计.md` §2.2.2；`20261101_模块0_S5W1_P车道执行.md` §2.2/§2.3。

---

## 一、审计问题与结论速览

| # | 问题 | 结论 |
|---|---|---|
| Q1 | renderer 侧是否已有现成文件系统能力（`window.api` / IPC）可 `stat`/`access` 顶层目录？ | **有**（`window.api.file.get` / `.mkdir` / `.write`，均为既有 preload 通道，证据见 §二） |
| Q2 | `EurekaProbeButton.tsx` 是否有**已授权**挂点宿主？ | **无**（§4.2.1 D 组只列两个新建文件，不含任何宿主；证据见 §三） |
| Q3 | 是否必须新建 main 进程探测文件？ | **不必**（既定设计文档里的 `src/main/services/eureka/eurekaProbe.ts` **不在** §4.2.1 D 组列名内 → 不得新建；改用可注入 fs 适配器的纯函数，见 §四） |

---

## 二、Q1：renderer 侧既有 fs 能力（逐条 file:line 证据）

### 2.1 能力面（preload 暴露 → 主进程 handler → 实现）

| 能力 | renderer 调用面 | 类型声明 | 主进程 handler | 实现 |
|---|---|---|---|---|
| 读取条目元数据（存在性 + stat） | `cherry-studio-v1.9/src/preload/index.ts:282` — `get: (filePath: string): Promise<FileMetadata \| null>` | `src/preload/preload.d.ts:9` — `api: WindowApiType`（`index.ts:1198` = `typeof api`） | `src/main/ipc.ts:740` — `ipcMain.handle(IpcChannel.File_Get, fileManager.getFile...)` | `src/main/services/FileStorage.ts:335-354` |
| 建目录（recursive） | `src/preload/index.ts:284` — `mkdir: (dirPath: string)` | 同上 | `src/main/ipc.ts:743` | `FileStorage.ts:629-638`（`fs.promises.mkdir(dirPath,{recursive:true})`，无沙箱根） |
| 写文件（任意绝对路径） | `src/preload/index.ts:285` — `write: (filePath: string, data)` | 同上 | `src/main/ipc.ts:744` | `FileStorage.ts:606-612`（`fs.promises.writeFile(filePath, data)`） |

- `contextBridge.exposeInMainWorld('api', api)` → `src/preload/index.ts:1189`（`const api` 定义于 `:153`）。
- **renderer 既有使用先例**（证明该通道在生产代码中可用、非新造）：
  - `src/renderer/src/pages/translate/TranslatePage.tsx:680` / `:687` — `await window.api.file.get(tempFilePath)` / `(filePath)`；
  - `src/renderer/src/utils/input.ts:20` / `:47` — `window.api.file.get(filePath)`（批量 map）。

### 2.2 语义取证（决定 fail-closed 是否可成立）

`FileStorage.getFile`（`FileStorage.ts:335-354`）：

```
335: public getFile = async (_, filePath) => {
336:   if (!fs.existsSync(filePath)) { return null }
340:   const stats = fs.statSync(filePath)
341:   const fileType = await this.getFileType(filePath)
343:   return { ...created_at/size/ext/type... }
```

判读：

1. **缺失**（ENOENT）→ `null`；
2. **存在**（含目录：`statSync` 对目录同样成功）→ 返回元数据对象；
3. **权限异常**：`existsSync` 对 EACCES 返回 `false`（会先落到 `null` 分支）；若 `statSync` 抛错 → IPC `invoke` **reject** → renderer 侧可捕获 → 可判 `degraded:'permission'`；
4. **注意（重要限制）**：`existsSync` 对「父目录不可达（EACCES）」与「不存在（ENOENT）」**同返回 false**，故单次 `get()` 的 `null` **不足以单独断言 ENOENT**。→ 探测核心须以「工程根可达 + `.eureka` 为 null」的**双层证据**才判 `exists=false`，否则 fail-closed 记 `degraded`（见 §四）。

---

## 三、Q2：挂点审计（结论 = 无已授权宿主）

### 3.1 §4.2.1 D 组列名（f29 唯一写面）

`AGENTS.md §4.2.1` D 组（f29）：`EurekaProbeButton.tsx`（新）、`useEurekaProbe.ts`（新）、`EurekaMigrationDialog.tsx`（新）、`EurekaConfigSettings.tsx`（新）、`useTopic.ts`、`sessionNaming.ts`（新）。

→ **全部为新建或与探测无关的文件；不含任何「已被挂载的宿主文件」**。

### 3.2 现存 eureka 入口的真实挂载面（均非 f29 可写）

| 宿主文件 | 挂载内容 | 归属（§4.2.1） | f29 可写？ |
|---|---|---|---|
| `src/renderer/src/components/app/Sidebar.tsx:37,74` | `MadokaSwitch variant="rail"` | C 组明示 **f26 不写 Sidebar**；f29 亦未列名 | 否 |
| `src/renderer/src/components/Tab/TabContainer.tsx:5,240` | `MadokaSwitch variant="tab"` | **G 组 = f25** | 否 |
| `src/renderer/src/components/Eureka/EurekaQuickStartButton.tsx` | 已退役垫片（`:14/:15` re-export `MadokaSwitch`，**:11 注释自述「当前无生产引用」**） | f26 / f30（P 车道 §2.2 明示「归 f26/f30」） | 否 |
| `src/renderer/src/pages/agents/AgentNavbar.tsx` | 集成叶 token | **A 组 = 集成叶** | 否 |

补充取证：`components/Eureka/__tests__/madokaStatic.test.ts:38-40` 断言 TabContainer **不得**再引用 `EurekaQuickStartButton`、只允许 `MadokaSwitch`。即「把 probe 挂到旧按钮垫片上」这条路径本身已被 f30 的静态测试封死。

### 3.3 结论

- `EurekaProbeButton.tsx` 落地后**没有任何已授权文件 import 它** ⇒ 真实 dev 实例 DOM 中**不可能**出现该按钮。
- 因此通道 B 的第一环判据（「按钮存在，`querySelector` 命中 > 0」）在本写面内**不可达成**。
- 依委派书 §2 第 2 条与 §4 第 7 条：**不得写未列名文件**，通道 B 判 `当前不可判定`，并返回闸门包（§六）。

---

## 四、Q3：探测核心必须设计为「可注入 fs 适配器」的纯函数

因 §三 结论 + 「不得新建未授权 main 进程文件」，探测核心落位如下：

- 落位：`src/renderer/src/hooks/agents/useEurekaProbe.ts`（D 组列名内，唯一新增逻辑文件）；`EurekaProbeButton.tsx` 仅做 UI 装配。
- 形态：`probeEureka(root, { timeoutMs, fs, now })` 为**纯函数**（不直接触碰 `window`），默认适配器 `createWindowApiFsAdapter()` 才连 `window.api.file.get`。
- 收益：通道 A 可在 node 环境用假适配器做**确定性**过饱和断言（含 timeout / permission 两负例）；将来若改为 IPC/main 侧实现，仅替换适配器。

**附加缺口（登记，不在本 WP 写面内）**：

| # | 缺口 | 影响 | 处置 |
|---|---|---|---|
| G-1 | renderer 侧**无「工程根解析」通道**（本 WP 未发现 `window.api` 暴露项目 root） | `probeEureka(root)` 的 `root` 只能由宿主传入 | 本 WP 以 **必填 prop** `root` 承接；实际根注入归 W2 集成叶 |
| G-2 | `file.get` 无法区分 ENOENT 与父目录 EACCES（§2.2-4） | 单点 `null` 不能直接判缺失 | 探测采用「根可达性 + `.eureka` 双层」证据；不可判定即 `degraded`（fail-closed） |
| G-3 | 无挂点（§三） | 通道 B 不可达成 | 返回闸门包（§六） |

---

## 五、写前闸门（s0401-safe-file-writing 判定记录）

> 已按 `AGENTS.md §4.7` 口径在本轮**实际调用** `s0401-safe-file-writing` Skill 后再落盘。

| 目标路径 | 场景归类 | 判定 | 依据 |
|---|---|---|---|
| `.eureka/config/.gitkeep` + `.eureka/{schema,interface_stub,config_template,pre_generated_mock,global_mock,dependencies,test_cases}/.gitkeep` | 受控白名单（产品侧配置骨架） | **ALLOWED**（轻量判定：路径命中 §4.1.1 白名单 + 仅目录/占位文件） | §4.1.1 表 |
| `cherry-studio-v1.9/src/renderer/src/components/Eureka/EurekaProbeButton.tsx`（新） | cherry 受控定向写面 | **ALLOWED** | §4.2.1 D 组列名 |
| `cherry-studio-v1.9/src/renderer/src/hooks/agents/useEurekaProbe.ts`（新） | 同上 | **ALLOWED** | §4.2.1 D 组列名 |
| `test_reports/f29/w1/**`、`test_reports/instances/**` | 证据域 | **ALLOWED** | 证据域惯例 |
| `.trae/specs/f29-runtime-config/{tasks,checklist,note}.md` | 工程交接锚点 | **ALLOWED**（append-only + 三段交接 + 三值校验） | rules-5 / rules-6 |

- **未触碰**：`public/`、`modules/`、`opencode/`、`.trae/rules/`、`AGENTS.md`、`.eureka/specs/**`、`.eureka/documents/**`、`.eureka/skills/**`、`.eureka/.anchors/**`、`.eureka/archive/**`、`sessions.index.jsonl`、以及 §4.2.1 D 组未列名的任何 cherry 文件。
- **未创建** `.eureka/specs/`、`.eureka/documents/`（f25 并行在建，避免双写；委派书 §3 明示）。

---

## 六、闸门包（返回上级）

- **问题**：`EurekaProbeButton` 无已授权挂点宿主；通道 B 第一环不可达成 ⇒ WP1/FC1 只能到 `当前不可判定`。
- **选项**：
  - **A** 由人类补列一个挂点文件（最小候选：`src/renderer/src/components/app/Sidebar.tsx` 或 `TabContainer.tsx`），f29 在该文件内只加一行挂载；
  - **B** 由 f26 在其 `MadokaSwitch` 装配件内预留插槽（如 `slotAfter` / `children`），f29 只交片段不写 f26 文件；
  - **C** 后置到 W2 集成叶（由集成叶统一挂 `EurekaProbeButton`），WP1 本轮只交付探测核心 + hook + 骨架 + 通道 A 证据。
- **当前建议**：**C 或 B**（A 会重开 §4.2.1 列名，成本最高；B 与 f26 的「挂点归属」一致）。
