# dev-14 环境修复与 live-ready 验证（W1-β R9 · Env 单 WP 叶）

- 采集时间：2026-10-27 14:30–15:05（本地）
- 实例：`dev-14`（offset 14：vite 5187 / CDP 9347 / API 23347）
- 范围：单 WP、无组级契约；**未改产品代码、未改锚点**；共享核 4096 / 共享桥 8770 / baseline（5173/9333/23333）全程未动
- 机器证据（JSON）：`test_reports/f27/r9/t3t5/env_dev14.json`；launcher PID：`test_reports/f27/r9/t3t5/dev14_launcher_pid.json`
- 启动日志：`test_reports/f27/r9/t3t5/dev14_launcher_stdout.log`（start_dev 侧 `test_reports/start_dev_dev-14.log`）

## 一、资源门（启动前）

| 项 | 实测 | 门槛 | 判定 |
|---|---|---|---|
| 空闲内存 | 11,618 MB | ≥6144（目标 8192） | 通过 |
| 5187 / 9347 / 23347 | 三口 FREE | 必须空闲 | 通过 |
| 5173 / 9333 / 23333 / 4096 / 8770 | 均在监听（baseline + 共享面） | **不动** | 已知，遵约束 |

## 二、配置比对与根因（脱敏；密钥只记存在性）

| 文件 | baseline（`%APPDATA%\EurekaAgentDev`） | dev-14（`test_reports/instances/dev-14/userData`） |
|---|---|---|
| `config.json` | keys = clientId / enableDataCollection / gitBashPath / gitBashPathSource（173B） | keys = clientId / enableDataCollection（86B） |
| `config.json` 内 apiKey | **不存在** | **不存在** |
| `api-server-config-cache.json` | port 23333 + apiKey（存在，非空） | 修复前被覆盖为 23333 + baseline 同款 key |
| localStorage `persist:cherry-studio.settings.apiServer` | port 23333 + baseline key | 修复前 **port 23333 + baseline key** |

**结论（与任务假设的差异，按实证修正）**：`config.json` 并不承载 apiKey（两侧都没有），鉴权 key 的真实落点是
`api-server-config-cache.json` + 渲染层 redux `settings.apiServer`（`useAgentClient` 用后者拼 `Authorization: Bearer`，
`src/renderer/src/hooks/agents/useAgentClient.ts:12`）。

**11:45 `GET /agents 403` 根因（实证）**：
1. dev-14 的 `settings.apiServer.port` 是 baseline 的 23333（上一轮 `sync_provider_config.py` 整体搬运了 baseline 的 `settings` 键）；
2. 实例首启 23333 被 baseline 占用 → API Server 顺延到 **23334**（日志 `API server started on fallback port (configured port in use)`，14:37:54）；
3. 运行期主进程又在 08:32 以另一把 key 重启过一次 API Server，渲染层内存里仍是旧 key → 鉴权失败 → 403（`auth.ts:26` / `auth.ts:39` 分支）。

⇒ 只补 `config.json` 的 apiKey **无效**（该键不存在，也不会被读）；必须让 **实例自己的端口谱口 + 实例自己的 key** 同时落到
`api-server-config-cache.json` 与渲染层 `settings.apiServer`，二者一致。

## 三、执行动作（全部为 dev-14 自身写面，baseline 只读）

1. 生成实例独占 key（`cs-sk-<uuid4>`，值不落报告，仅存临时文件），写 dev-14 `api-server-config-cache.json`：`{enabled:true, port:23347, host:127.0.0.1, apiKey:<present>}`。
2. 经 CDP(9347) 把同一组值写回 dev-14 `localStorage['persist:cherry-studio'].settings.apiServer`（未搬运 baseline 私货键）。
3. 精确按自起 PID 清掉上一轮 dev-14 树（9 进程，叶子→根；vite 1888 / electron 7712 在树内；baseline 28224/28036、核 13552、桥 8896 **不在树内**）。
4. 标准方式重启：`EUREKA_SPECTRUM_OFFSET=14 PYTHONPATH=<root>/modules python start_dev.py --no-kill`（DETACHED + 无窗，不新增可见控制台）。
5. `PATCH /v1/agents/agent_1793060750249_ow4i9gbg6 {"model":"deepseek:deepseek-flash"}`，按 baseline 同 provider/model 绑定 eureka 会话模型。

## 四、验证（全绿）

| 判据 | 证据 | 结果 |
|---|---|---|
| 5187/9347/23347 LISTENING 且 owner ∈ 本次自起树 | 5187←pid 6076(node)；9347/23347←pid 31556(electron)；均在 launcher 23992 子树 | ✅ |
| 监听 owner 枚举去重（IPv4/IPv6 全量） | 三口本机均 `127.0.0.1` 单条 LISTEN，无第二 owner；无 `::` 分叉 | ✅ |
| CDP 9347 可连、页面可读 | `/json/list` → `type=page url=http://127.0.0.1:5187/#/agents title=Eureka Agent`（ws=true） | ✅ |
| `GET /v1/agents` 不再 403 | 无凭证=**401**（缺凭证分支）；错 key=**403**（拒绝分支）；正确 key=**200** | ✅ |
| eureka agent 可见 | 3 条：`cherry-assistant-default` / `cherry-claw-default` / `agent_1793060750249_ow4i9gbg6 (name=eureka, type=eureka)` | ✅ |
| 模型/Provider 已绑定 | `/v1/models` = deepseek:deepseek-v4-flash / v4-pro / deepseek-flash；eureka `model=deepseek:deepseek-flash`（PATCH 后由空串变为已绑定，与 baseline 同款） | ✅ |
| 渲染层真实可用（非仅 API 直连） | 页面内 `fetch('/v1/agents')` 用 localStorage 的 port+key → **status 200 / count 3**；页面文本含 `eureka` 与 `Eureka Assistant` | ✅ |
| UI 无 403 | 14:51:58 起 app 日志中 4xx 仅 8 条，**全部为本次探针**（14:53:46 错路径 404×2；14:56:14、15:04:06 的 401/403 负向探针；/v1/providers、/v1/settings 404）；无 UI 侧 403 | ✅ |
| `runtime_ports_dev-14.json` 与实际一致 | `{bridge:8770, vite:5187, cdp:9347, api:23347, kernel:4096}`，`instanceTag=dev-14`、`spectrumOffset=14`、`pid=31556`（在树内）、`source=lease` | ✅ |
| 未触碰 baseline / 共享面 | 5173←28224、9333/23333←28036、4096←13552、8770←8896，**均不在本树**；全程未停/未重启 | ✅ |

## 五、器具自检（观测动作确实发生）

- **负向探针（区分力，非恒真）**：`/v1/agents` 无凭证 → 401、错 key → 403、正确 key → 200；三者同时成立 ⇒ 判据有区分力，非恒真。
- **端口判据**：以 `psutil.net_connections('tcp')` 全量枚举（含 IPv4/IPv6），按 `(pid → addrs 去重)` 聚合，未用 `Select -First 1`。
- **归属判据**：owner PID 先与 launcher 子树求交，再与 baseline/共享面 owner 求差 ⇒ 有归属区分力。
- **页面判据**：CDP `/json/list` 命中 `type=page` 且 `url` 以 vite 口开头（5187），锚点存在才做 DOM 断言。
- **密钥处理**：脚本内生成、写盘/写 storage 均不回显值；报告与 stdout 仅出现 `<len=42 present=True prefix=cs-sk->`。

## 六、当前留活状态（交 R9 lead）

| 项 | 值 |
|---|---|
| start_dev launcher PID | **23992**（`python start_dev.py --no-kill`，DETACHED 无窗） |
| 子树 PID（9） | 23992, 6076, 29168, 20248, 31556, 21080, 32432, 13492, 24752 |
| vite 5187 owner | **6076** (node.exe) |
| CDP 9347 owner | **31556** (electron.exe) |
| API 23347 owner | **31556** (electron.exe，实际监听口 = 谱口，无顺延) |
| API key | 存在（len 42，`cs-sk-` 前缀）；落点 = dev-14 `api-server-config-cache.json` + localStorage `settings.apiServer` |
| eureka agent | `agent_1793060750249_ow4i9gbg6`，`model=deepseek:deepseek-flash` |
| 共享核 / 桥 | 4096=pid 13552、8770=pid 8896（未动） |
| baseline | 5173=28224、9333/23333=28036（未动） |

## 七、未闭合项（三值）

1. **模型实际推理调用**：本次只验证「provider/model 已绑定 + 模型列表可解析」，**未发真实 prompt**（避免占用模型配额与污染会话面）→ **未闭合（可判定：绑定层绿；推理层未测）**。R9 lead 首轮 live 时以真实回合补证。
2. **实例与 baseline 共用共享核 4096** → eureka 会话在核侧仍落共享库，符合浅隔离设定；若 live 需要核侧隔离 → 属 SI 私面，超出本 WP → **不需处理（设计内）**。
3. `OFFSET_REGISTRY.md` 未追加本次重新领用/留活行（任务要求不动锚点；该表属 `test_reports` 证据域计划面）→ **当前不可判定（移交 lead 决定是否补登）**。

## 八、是否可交 R9 lead 跑 live

**可以。** 三口 LISTENING 且 owner = 自起树、CDP 可连、`/v1/agents` 200 且 eureka 可见、eureka 模型已按 baseline 绑定、渲染层自取 key 亦 200、runtime_ports 一致、baseline/共享面零触碰。

提示：实例留活未清；若 R9 lead 改端口谱或重启，请按 **launcher 23992 子树 / 本实例三口 owner** 精确终止（禁按名树杀，禁动 4096/8770）。
