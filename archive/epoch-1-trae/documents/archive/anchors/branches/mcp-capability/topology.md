# MCP 客户端能力 · topology

> 结构面：工作图 / 冲突图 / 独立集 / 委派 / 调度 / 回退。与 `spec.md` 同读。

## 1. 工作图（WBS）

```
任务根（主线程：Lelouch / Zero）
├─ W0 规划与授权（主线程）
│   ├─ 四锚 + 变更档
│   └─ cherry-write-surface AS 行（逐文件授权登记）
├─ W1 内核 MCP 能力（叶 K，general）
│   ├─ K1 配置 + 客户端 + hub（mcp_config.py / mcp_client.py / mcp_hub.py）
│   ├─ K2 内核接入（server.py / pool env / execution tool 注入 / builtin_tools dispatch）
│   ├─ K3 内核 API（http_api /api/mcp*）
│   ├─ K4 桥代理（u0_http_bridge.py _MCP_ROUTES）
│   └─ K5 内核测试（pytest + fake stdio/HTTP MCP server）
├─ W2 前端管理面（叶 F，general）
│   ├─ F1 主进程桥客户端 + IPC（EurekaMcpService.ts / ipc.ts）
│   ├─ F2 preload 命名空间（eurekaMcp）
│   ├─ F3 设置页区块（EurekaConfigSettings.tsx）
│   ├─ F4 i18n（三语 settings.eureka.mcp.*）
│   └─ F5 测试（renderer logic + main service）
├─ W3 集成与活测（叶 V，general；K/F 完成后）
│   ├─ V1 端到端 MDLT：真实内核 + 桥 + fake MCP server
│   ├─ V2 UI 活测：设置页增删改/开关/测试/保存
│   └─ V3 证据与缺陷回修（回派 K/F）
└─ W4 独立观察与收口（主线程 + GN-004）
    ├─ G1 GN-004 独立观察（governance_submit）
    ├─ G2 current-note 全局锚点同步
    └─ G3 四锚/变更档终态
```

## 2. 冲突图（写面）

| 区域 | 写者 | 冲突 |
|---|---|---|
| `modules/模块i_EurekaProkaryon/session/*`（mcp_* / server / execution / builtin_tools / http_api）+ `aep/pool.py` + `contracts/mcp_config.schema.json` + `session/test_mcp_*` | K | 与 F/V 无重叠；K 内串行 |
| `modules/模块0_核适配层/u0_http_bridge.py` + 桥测试 | K | 与 K2/K3 同属 K，串行 |
| `cherry-studio-v1.9/src/main/services/EurekaMcpService.ts`（新）、`src/main/ipc.ts`、`src/preload/index.ts`、`R/pages/settings/EurekaConfigSettings.tsx`、i18n 三语、对应测试 | F | 与 K 无重叠；F 内串行（ipc/preload 同文件） |
| `.trae/specs/mcp-capability/**`、`.trae/documents/20261210_*`、`cherry-write-surface.md` | 主线程 | 主线程单写 |
| `test_reports/**`（V 的证据目录） | V | 与 K/F 测试目录隔离 |

## 3. 独立集与调度

- **Wave 1（并行）**：K 与 F。二者只通过 `spec.md §4` 的 API 契约耦合；不在同一文件写。
- **Wave 2（串行）**：V 依赖 K/F 完成。V 只读 + 跑测试 + 写入自身证据目录；发现缺陷回派 K/F（不改产品代码）。
- **Wave 3**：GN-004 独立观察 + 主线程收口（G2/四锚/变更档）。GN-004 只观察，不闭合。

资源纪律：K/F 单叶并行；不额外开浏览器/实例；MDLT 按 §4.16 单案 ≤120s、整轮 ≤300s，必要时拆多轮。

## 4. 委派契约（摘要）

### 叶 K（内核 MCP 能力）

- 角色/边界：叶；负责 K1–K5；不写 cherry、不写 `public/`、不改 `.trae/**`（除自身测试报告）。
- 交付物：可运行的核内 MCP 客户端 + `/api/mcp*` + 桥代理 + 测试；变更档所需证据（命令/输出/路径）。
- 消费者：叶 F（API 契约）、叶 V（端到端）、主线程（验收）。
- 验收：A1–A6、A9、A10 的核侧部分；pytest 全绿。
- 失败回退：K1 失败 → 回闸门包（接口/依赖/错误）；K2/K3/K4 可独立回退，不影响已落 K1。
- 拓扑依赖：先 K1→K2→K3→K4；测试随各步。
- 成本窗口：单叶长任务；不得无界循环；MCP 子进程必须有超时/回收。

### 叶 F（前端管理面）

- 角色/边界：叶；只写 AS 行列名 cherry 文件；不改核/桥/`public/`；不新建路由。
- 交付物：`EurekaMcpService.ts`、ipc/preload 接线、`EurekaConfigSettings.tsx` MCP 区块、三语 key、测试。
- 消费者：叶 V（UI 活测）、主线程（验收）。
- 验收：A7；渲染逻辑测试 + 主进程服务测试；类型检查。
- 失败回退：若 API 契约不一致 → 回闸门包（附契约差异），不自行改核侧。
- 拓扑依赖：与 K 并行；以 `spec §4.3/4.4` 为契约。
- 成本窗口：不启动 dev 实例；不写 `vitest.config.ts`（A 组 token）。

### 叶 V（集成与活测）

- 角色/边界：叶；只读产品代码 + 写 `test_reports/mcp/**` 证据；不改产品代码。
- 交付物：MDLT 案卷（recipe/manifest/run-scoped 证据）、缺陷清单（回派 K/F）、最终四值归并。
- 验收：A8/A9/A10 端到端；证据可复算。
- 失败回退：BLOCKED/UNDECIDABLE 显式登记，不伪造 PASS；缺陷回派 K/F 后续跑。

## 5. 回退点

| 回退点 | 触发 | 动作 |
|---|---|---|
| R0 | 规划/授权不一致 | 停手，回主线程请示 |
| R1 | K1 客户端不可用（SDK 缺失/协议失败） | 保留配置/hub 骨架，能力降级为明确 `mcp_sdk_missing`；不阻塞内核 |
| R2 | K3/K4 API/桥失败 | 回退到无 `/api/mcp` 路由；UI 显示不可用；内核其它功能不变 |
| R3 | F 写面超界/契约漂移 | 回闸门包；不改核侧迁就 |
| R4 | 活测发现阻塞缺陷 | 回派 K/F；V 不收口；主线程不宣称闭环 |
