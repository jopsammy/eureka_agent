# f31 密钥/凭据落盘面排查（G-SET-API / D3-B 披露登记衍生项）

> **锚位**：f31 架构审计 · 安全面只读排查（2026-10-20）。**不修改任何产品代码 / 不改日志 / 不删文件**；只读扫描 + 报告。
> **触发**：D3（G-SET-API MDLT）披露登记 —— `start_dev_dev-12.log:307` 曾含 `cs-sk-…`（子代理就地脱敏，属越授权写面，已登记）。人类关注：**密钥明文不得落盘 / 打印 / 入库**。
> **打码纪律**：本文件及 note 中所有密钥一律只留前缀（`sk-75c8…` / `sk-gnbA…` / `cs-sk-…`）；**未写入任何完整密钥**，也未在命令输出中打印完整密钥。
> **扫描资源纪律**：全部扫描为流式单发、内建 deadline（≤5min/轮），无无界循环（§4.16）。

---

## 一、结论摘要

**确认存在下表所列真实密钥落盘面（另含 1 类用户级凭据存储）；占位符已排除。**

| 级别 | 落盘面 | 量级（本次实测） | 性质 |
|---|---|---|---|
| **P0** | 仓库内明文 provider 密钥（`deepseekapi*.md` / evidence 快照 / 实例与自迭代 `opencode.json`） | `sk-75c8…` 13 文件；`sk-gnbA…` 5 文件 | 外部可用、可计费 |
| **P0** | 核 sqlite（`opencode.db`）`part` 表 | **完整 token**：`sk-75c8…` **137** 行 / **68** 会话；`sk-gnbA…` **33** 行 / **12** 会话；`cs-sk-…` **17** 行 / **12** 会话（`cs-sk` 前缀共 126 行 / 29 会话） | **入库**（聊天/工具输出持久化） |
| **P0** | 核日志 `~/.local/share/opencode/log/opencode.log` | **14** 行含完整 `sk-…`（`permission evaluated` 记录 bash 命令原文） | 明文日志 |
| **P0** | 全局核配置 `~/.config/opencode/opencode.json` | 1 个 `apiKey = sk-75c8…`（与 auth.json 中 deepseek key **同值**，sha256 已比对） | 明文配置 |
| **P1** | Cherry 启动日志（`start_dev*.log` / `app.*.log`） | **1,183 行 / 743 文件** 含 `cs-sk-…` | 明文日志（本地 API server token） |
| **P1** | `api-server-config-cache.json` 磁盘缓存 | **49** 文件含 `cs-sk-…` | 明文缓存 |
| **P1** | 用户级凭据存储 `~/.local/share/opencode/auth.json` | 4 条 provider 凭据（2 条匹配 `sk-` 前缀） | 设计内存储（应限权） |
| 信息 | 占位符 / demo / 测试桩 | 5 文件（`sk-*-demo*`、`sk-test-1`、`cs-sk-000…`/`cs-sk-rea…`） | 非真密钥 |

**关键口径更正**：已登记描述「`start_dev` 把 API key 打进日志」**不准确**。`start_dev.py` 只是 **tee 子进程 stdout**（`start_dev.py:398-400`），**生成者 = Cherry 主进程启动日志**（`cherry-studio-v1.9/src/main/index.ts:303-304` 打印整个 config 对象，其中含 `apiKey`）。同一条日志同时写入 `app.*.log`（JSON 形态）与 stdout（inspect 形态），故两类日志都有。

**未发生**：本次排查没有写入任何密钥、没有修改产品文件、没有删除日志；`start_dev_dev-12.log:307` 已由前序子代理改为 `***REDACTED***`，本次扫描 **不再命中**（作为脱敏正控）。

---

## 二、扫描面与覆盖

| # | 面 | 方法 | 覆盖量 | 真密钥命中 |
|---|---|---|---|---|
| 1 | `test_reports/**/*.log` | 字节流精确正则 `(?<![A-Za-z0-9_-])(?:cs-)?sk-[A-Za-z0-9_-]{8,}` | 7,883 files / 13,612.7 MB | **1,183 行 / 743 文件** |
| 2 | `test_reports/runtime_ports*.json` | 同上 | 1,506 files | **0** |
| 3 | `test_reports/instances/**` + `.eureka-self-iteration/**` 具名配置 | `api-server-config-cache.json` / `opencode.json` / `auth.json` / `config.json` | 230 files | **65 文件**（49 cache + 16 opencode.json） |
| 4 | instances Electron 缓存 / LevelDB / IndexedDB | 字节精确正则 | **121,986 files** | **0**（1,634 文件曾命中 `sk-` 子串，均为 `task-`/`disk-`/二进制误报） |
| 5 | `modules/**`（代码 + `data/*.jsonl` + 证据） | 关键词 + 精确正则 | 338 files | **0 真密钥**（8 处 demo 占位符） |
| 6 | 仓库（排除 `opencode/`、`cherry-studio-v1.9/`、`test_reports/`） | 精确正则 | 68,253 files | **56 文件**（分类见 §三-D） |
| 7 | 核 sqlite | SQL `LIKE` 计数 + `part` 类型统计 | `opencode.db` 12GB / `opencode-dev.db` 632MB / `opencode-local.db` | 见 §三-C |
| 8 | 核日志 | 字节流精确正则 | `opencode.log` 230MB | **14 行** |
| 9 | 进程命令行 | `Win32_Process.CommandLine` 正则 | 当前全部进程 | **0**（`Feishu.exe` 为参数误报；`powershell.exe` 为扫描器自匹配） |
| 10 | 用户配置 / 凭据库 | 结构读取 + 打码 | `auth.json` / 全局 `opencode.json` / CherryStudio `config.json` | 4 + 1（见 §三-E） |

**未覆盖 / 边界**：`instances/**` 的 14GB 非配置数据（Cookies / GPUCache / 大二进制 Cache）未逐字节全扫；只扫了 Cache/Code Cache/Local Storage/Session Storage/IndexedDB（121,986 files）。`start_dev_latest.log`（2GB）已完整流扫 `sk-`/`Bearer`/`password`/`secret`，未覆盖云厂商 AK/SK、JWT 等其他形态。未做任何网络请求验证密钥有效性。

---

## 三、命中清单（全部打码）

### A. Cherry 启动日志 → `cs-sk-…`（P1，1,183 行 / 743 文件）

**两种形态，同一来源**：

1. **stdout/inspect 形态**（`start_dev.py` tee 落盘）：
```
test_reports/start_dev_latest.log:154      apiKey: 'cs-sk-…'
test_reports/start_dev_latest.log:5630     apiKey: 'cs-sk-…'
test_reports/dev_restart_f16.log:107       apiKey: 'cs-sk-…'
test_reports/e57_dev_run.log:147           apiKey: 'cs-sk-…'
```
2. **app JSON 形态**（Cherry 自身日志文件）：
```
test_reports/instances/dev-240/userData/logs/app.2026-10-08.log:101
  {"apiKey":"cs-sk-…","enabled":true,...,"message":"API server config:",...}
test_reports/f17_userdata/logs/app.2026-10-05.log:824
  {"apiKey":"cs-sk-…","enabled":false,...}
```

**分布**：`start_dev*.log` 398 行 / 237 文件；`app.*.log` 338 行 / 62 文件；其他 dev/launcher/stdout 日志 447 行 / 444 文件。

**来源函数**：`cherry-studio-v1.9/src/main/index.ts:303-304`
```ts
const config = await apiServerService.getCurrentConfig()
logger.info('API server config:', config)   // ← config.apiKey 明文进日志
```
`start_dev.py:398-400` 仅转发子进程 stdout（**载体，不是生成者**）。

---

### B. `api-server-config-cache.json` → `cs-sk-…`（P1，49 文件）

```
test_reports/instances/dev-12/userData/api-server-config-cache.json:1
  {"enabled":true,"port":23345,"host":"127.0.0.1","apiKey":"cs-sk-…"}
test_reports/e51_userdata/api-server-config-cache.json:1
  {"enabled":true,"port":23334,...,"apiKey":"cs-sk-…"}
```

**来源函数**：`cherry-studio-v1.9/src/main/apiServer/config.ts`
- `:95-97` `generateApiKey()` → `cs-sk-${uuidv4()}`
- `:50-52` `diskCachePath()` → `app.getPath('userData')/api-server-config-cache.json`
- `:72-78` `writeDiskCache()` → `fs.writeFileSync(... JSON.stringify(cfg))`（**含 apiKey 明文**）

---

### C. 核 sqlite 入库（P0，`part` 表）

测量时间：2026-10-20（本会话进行中；**计数会随扫描会话增长**）。

> 口径：「前缀出现」= `LIKE '%sk-xxx%'`（含打码后仍保留的前缀提及）；**「完整 token」= 正则匹配到长度 ≥24 的完整值**（打码串 `sk-75c8…` 不计入）。

| 库 | `cs-sk-…`（前缀 / 完整） | `sk-75c8…`（前缀 / 完整） | `sk-gnbA…`（前缀 / 完整） |
|---|---|---|---|
| `~/.local/share/opencode/opencode.db`（12GB） | 126 行·29 会话 / **17 行·12 会话** | 212 行 / **137 行·68 会话** | 62 行 / **33 行·12 会话** |
| `~/.local/share/opencode/opencode-dev.db`（632MB） | 0 / 0 | 4 行 / **4 行·4 会话** | 0 / 0 |
| `~/.local/share/opencode/opencode-local.db` | 0 / 0 | 0 / 0 | 0 / 0 |

- **本次扫描会话自身**：若干 `cs-sk` 前缀条目（本会话全部输出均经打码；但扫描动作本身会被 `part` 记录）。
- **既有完整密钥**（排除本会话后仍成立）：`cs-sk` **17 part / 12 会话**；provider key `sk-75c8…` **137 part / 68 会话**、`sk-gnbA…` **33 part / 12 会话**。样例会话（仅标题）：`F17 Task5 R1 全量复测`、`F21 通道B-B2`、`F20 活测`、`GN-004 F21 交付前审查`、`f30 D3 B1`、`f31 D3 MDLT`。
- **计数为动态值**：活核持续写入/更新 `part`，复算会得到不同数值；判据应取「同一时刻 SQL 计数」，本报告以 2026-10-20 测量值为准。
- **来源类型**：`tool`（`bash` / `read` / `grep` / `write` / `edit`）与 `reasoning` / `text`。典型路径 = 代理读取日志/配置文件，或把 key 内联进 bash 命令 → 工具输入/输出原样入库。
- **旁证**：`sk-75c8…` 204 行 ≈ 该 provider key 被反复读取/引用；与 §三-D 的仓库明文文件同源。

> 说明：本条只报**计数与类型**，未导出任何 `part.data` 原文。

---

### D. 仓库内明文（P0 / 信息）

**D-1 provider 密钥 `sk-75c8…`（13 文件）**
```
deepseekapi.md:2
.eureka-self-iteration/self-iteration-20000/opencode.json:7
.eureka-self-iteration/self-iteration-20100/opencode.json:7
.trae/documents/archive/assets/config/20260923_H5_嵌套启用_改前快照/opencode.json:8
.trae/documents/f13-infra-sweep/evidence/T9D_kernel_config_probe.json:211
.trae/documents/f13-infra-sweep/evidence/B4/_recon/recon.json:9402
.trae/documents/f14-session-abstraction/evidence/SB0/raw_kernel_config.json:1
.trae/specs/f20-abort-and-subagent-tooling/evidence/e3_batch2_L2_config_raw.json:330
.trae/specs/f20-abort-and-subagent-tooling/evidence/opencode.json.bak-f20:9
（另含 4 个 ide_panel baseline 快照副本，均为 deepseekapi*.md 的快照）
```

**D-2 provider 密钥 `sk-gnbA…`（5 文件）**
```
deepseekapi-oc.md:2（+ 4 个 ide_panel baseline 快照副本）
```
> 判定依据 = 完整密钥格式 + 位于人类指定凭据载体（`deepseekapi*.md`）；未与 `auth.json` 比对（该 key 不在 auth 库内），有效性未做网络验证。

**D-3 Cherry API server token `cs-sk-…`（33 文件，repo 扫描）**
```
evidence/T9N/e31/apikey_restore.json:8
evidence/T9N/e31/fix_apikey.py:2,13
evidence/T9N/e31/channel_b/diag_persist.json:9
evidence/T9N/e34/green_matrix.json:53,59,65,71
evidence/T9N/e34/red2_result.json:8,14
.trae/documents/f13-infra-sweep/evidence/B7/d_b7a_fix/ob17_logtail/app.2026-09-24.log.full.bak:34995,42160
.trae/documents/f14-session-abstraction/evidence/SB4b/o1/api_send.py:13
.trae/documents/f14-session-abstraction/evidence/SB7+/e51/e51b_live_raw/t12_evidence.json:54,119
（其余为同类证据快照 / 日志副本）
```

**D-4 具名实例配置（16 文件）**
```
test_reports/instances/dev-{12,100,200,300,400}/opencode.json:7
.eureka-self-iteration/self-iteration-{20000,20100}/opencode.json:7（+ opencode-config/opencode/opencode.json）
test_reports/f19_live/e9r3_o3_tmpcfg/opencode/opencode.json:9
test_reports/f21/r1{7,8}/.../xdg-config/opencode/opencode.json:8
```

**D-5 占位符（信息，无需处置）**
```
modules/模块3_控制面闸门/provider_mapper.py:370,372,374        sk-ant-demo / sk-openai-demo / sk-custom-demo
modules/模块3_控制面闸门/test_provider_mapper.py:33,40,47,103,159  sk-*-demo-key
eureka规划前置思考与资料/frameworks/bmad-method/.../test_eval_common.py:20,41  sk-test-1
.trae/documents/f13-infra-sweep/evidence/T9C/a5_reg_main_full.txt:696,919   cs-sk-000… / cs-sk-rea…
```

> **授权例外**：`deepseekapi.md` / `deepseekapi-oc.md` 是 f31 A-06 已登记、人类 2026-10-19 明示的**凭据载体**（用于 MDLT）。本次不改动、不判定删除；仅登记其「明文 + 多处快照复制」的暴露面，处置由人类裁决。

---

### E. 用户级凭据存储 / 全局配置

```
~/.local/share/opencode/auth.json
  /deepseek/key                = sk-75c8…      （与全局 opencode.json 同值，sha256 比对一致）
  /kimi-code-plan-cn/key       = sk-kimi…
  /opencode-go/key             = oc_sk_…
  /zhipuai-coding-plan/key     = 0b272e…（非 sk- 前缀，结构读取）
~/.config/opencode/opencode.json:9
  "apiKey": "sk-75c8…"   ← 与 auth.json deepseek 同值
```

**来源函数**：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:1263-1337`（`syncKernelProvider`）——为保证核可解析 provider，把 `provider.apiKey` **明文**写入全局 `opencode.json`（`:1330-1337`）。

---

## 四、根因（sink 清单）

| # | sink | 位置 | 行为 |
|---|---|---|---|
| S1 | Cherry 启动日志 | `cherry-studio-v1.9/src/main/index.ts:303-304` | `logger.info('API server config:', config)` 打印整个含 `apiKey` 的对象（同时进 stdout 与 app 日志） |
| S2 | Cherry API key 磁盘缓存 | `cherry-studio-v1.9/src/main/apiServer/config.ts:50-78, 95-97` | 生成 `cs-sk-${uuid}` 并 `JSON.stringify` 明文写入 userData |
| S3 | 核配置明文写入 | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:1330-1337` | `provider.options.apiKey` 明文写入 `~/.config/opencode/opencode.json` |
| S4 | provider 映射器明文 env | `modules/模块3_控制面闸门/provider_mapper.py:193-196, 200-204` | provider entry 用 `{env:VAR}`（好），但 `config.env[VAR] = 明文 apiKey` 并落盘 |
| S5 | 核 permission 日志 | `opencode/packages/opencode/src/permission/index.ts:74` | `Effect.logInfo("evaluated", { permission, pattern, action })` 记录 bash 命令原文（含内联 key） |
| S6 | 日志载体 | `start_dev.py:398-400` | tee 子进程 stdout → `test_reports/start_dev_*.log`（放大器，非生成者） |

**正例对照**：`cherry-studio-v1.9/src/main/services/CodeToolsService.ts:351-356` 用 `{env:OPENCODE_API_KEY_*}` 引用，不把 key 写进 provider entry（但若 env map 落盘仍需检查）。`MCPService.ts:81` 已有 `SENSITIVE_KEYS` 打码清单，可作为统一脱敏工具的复用点。

---

## 五、修复建议（按优先级；本次不改码）

| 优先级 | 建议 | 责任面 |
|---|---|---|
| **P0-1** | **轮换** `deepseekapi*.md` 与全局配置中的 provider key；在轮换前视同已泄露。 | 人类 / 运维 |
| **P0-2** | Cherry 启动日志改为**结构化白名单**：只打 `enabled/port/host`，`apiKey` 固定输出 `<redacted>`（或复用 `SENSITIVE_KEYS`）。 | Cherry 主进程（S1） |
| **P0-3** | 核 `permission/index.ts:74` 对 `pattern` 做脱敏（只记 hash/长度/前 3 字符）——**核为基线零改动，须人类裁决后实施**。 | 核（S5） |
| **P0-4** | 测试/agent 禁止把 key 内联进 bash 命令（改用 env / 临时凭据文件，或 `{env:...}` 引用）；测试 harness 增加命令级 secret 拦截。 | 测试装置 / 编排 |
| **P0-5** | 仓库清理：`deepseekapi*.md` 移出工程根或加入 `.gitignore`（**当前 git 0 commits，尚未进入历史**）；evidence 中的真实 key 替换为打码 fixture；`.eureka-self-iteration/` 已 ignore，但磁盘仍明文。 | 工程卫生 |
| **P1-1** | `api-server-config-cache.json` 不落 `apiKey`（加载时重生成/读 store），或至少限 ACL（仅当前用户）+ 启动日志脱敏。 | Cherry（S2） |
| **P1-2** | `syncKernelProvider` 改为写 `{env:...}` 引用或读 auth store，不在 `opencode.json` 复制明文 key。 | Cherry（S3） |
| **P1-3** | `provider_mapper.py` 的 `config.env` 不写明文（改由启动器注入进程 env / 系统钥匙串）。 | 模块3（S4） |
| **P1-4** | 历史日志/证据（13.6GB logs + evidence 副本）做一次性清理/打码；建立运行后 secret 扫描钩子。 | 证据域 |
| **P2** | `auth.json` 保持设计内存储，但检查 ACL；文档明确「不得复制到仓库」。 | 运维 |

---

## 六、未决项 / 已知边界

1. **密钥有效性未验证**：未调用任何外部 API（避免产生费用/副作用）；「真密钥」判定基于格式 + 与 `auth.json` 同值 + 上下文，不基于可用性测试。
2. **`opencode.db` 计数动态**：本次为 2026-10-20 会话中测量；本会话自身也写入若干 `cs-sk` 前缀 part（全部输出已打码，但扫描动作本身会被记录）。复算会得到不同数值，应以「同一时刻 SQL 计数」为准。
3. **`instances/**` 未全量逐字节**：已覆盖全部具名配置 + 121,986 个缓存/LevelDB 文件（0 命中）；剩余 Cookies/GPUCache 等二进制未扫。
4. **其他密钥形态未覆盖**：云 AK/SK、JWT、Base64 编码密钥、私钥文件（`.pem`/`.key`）不在本次正则范围。
5. **`Feishu.exe` 命令行**：正则命中但其可见参数无密钥，判为误报；未发现任何存活进程命令行携带密钥。
6. **git 历史**：`git log` = `your current branch 'main' does not have any commits yet`，当前无提交历史可泄露（但 untracked 文件已在磁盘）。
7. **前序越授权写面**：`start_dev_dev-12.log:307` 的就地脱敏为前序子代理行为，本次未重复；其余 1,183 行未脱敏。

---

## 七、器械自检与复算

**器械自检（观测动作确实发生）**：
- 正控：`test_reports/start_dev_latest.log:154` 必须命中 → 实测命中（`apiKey: 'cs-sk-…'`）。
- 负控：`test_reports/runtime_ports*.json` 1,506 文件 → 0 命中。
- 脱敏负控：`test_reports/start_dev_dev-12.log:307` 已被前序改为 `***REDACTED***` → 本次不再命中。
- 假阳性控制：`instances` 缓存中 1,634 文件命中 `sk-` 子串，精确边界正则后 **0** 命中（证明 `task-`/`disk-` 误报已被排除）。
- 输出打码：报告生成脚本对所有 `sk-` / `apiKey:` 值统一替换为前缀 + `…`；本文件人工复核无完整 token。

**复算命令（只读）**：
```powershell
# 1) 日志精确命中（流式，带 deadline；输出已打码）
python %TEMP%\opencode\scan_sk_bytes.py <list.json> <out.json>

# 2) 核 DB 计数（仅计数，不取原文）
python -c "import sqlite3,os;c=sqlite3.connect(os.path.expanduser('~/.local/share/opencode/opencode.db'));print(c.execute(\"select count(*) from part where data like '%cs-sk-%'\").fetchone())"

# 3) 核日志
Select-String -Path "$env:USERPROFILE\.local\share\opencode\log\opencode.log" -Pattern 'sk-[A-Za-z0-9_-]{8,}' | Measure-Object

# 4) 仓库明文（排除参考仓 / test_reports）
python %TEMP%\opencode\scan_repo_sk.py
```

> 扫描脚本位于 `%TEMP%\opencode\`（临时目录，不进仓库）。所有脚本内建文件大小上限 / deadline；无长驻进程。

---

## 八、落点与后续

- 本报告 = f31 ledger 新建件；note 追加 = `note.md` 修订记录 v23 + §⑩。
- tasks 台账 = `tasks.md §四` 追加一行（本子代理 `task_id` 无法自取，按 rules-7 记「当前不可判定，由拉起方回填」）。
- **建议后续动作（需人类裁决）**：P0-1 轮换 → P0-2/P0-3 修 sink → P0-4/P0-5 清测试与仓库 → 重跑本扫描作为闭合证据。
