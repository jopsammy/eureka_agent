# E-ENV2 · dev-14 重启后冷启动 runbook 与预检脚本（W1-β R9 · E-ENV 单 WP 叶）

- 采集/编写时间：2026-10-27 23:40 – 2026-10-28 00:10（本地）
- 机器状态：2026-10-27 22:04:45 已重启；本次全程**未启动** dev / 核 / 桥
- 实例：`dev-14`（offset 14：vite 5187 / CDP 9347 / API 23347）
- 范围：单 WP、无组级契约；**未改产品代码 / 锚点 / baseline / 其他实例**
- 产出：
  - 脚本：`test_reports/f27/r9/t3t5/dev14_up.py`
  - 预检 JSON：`test_reports/f27/r9/t3t5/dev14_up_check.json`
  - 运行记录（`--start` 时生成）：`test_reports/f27/r9/t3t5/dev14_up_run.json`
  - 启动日志（`--start` 时生成）：`test_reports/f27/r9/t3t5/dev14_up_stdout.log`
  - 核/桥 launcher 日志：`dev14_kernel_launcher.log` / `dev14_bridge_launcher.log`

> **硬约束遵守**：代码冻结前不启动 dev（避免 HMR 污染）；未动 baseline 5173/9333/23333；
> 未动共享面当前状态（4096/8770 仍为空）；无可见窗辅助进程；`--start` 总预算 240s
> （< AGENTS §4.16 的 5min 上限）。

---

## 一、`--check` 结论（只读预检）

**判定：`READY_WITH_WARNINGS` · `live_ready = true` · 0 个 BLOCK。**
退出码 `2` = “可启动但有预期陈旧件告警”（`0`=READY / `2`=READY_WITH_WARNINGS / `1`=BLOCKED）。

| 项 | 实测 | 门槛/期望 | 结论 |
|---|---|---|---|
| 空闲内存 | **11,844 MB**（本次 00:06；五次采样 12,293 / 12,126 / 10,964 / 11,181 / 11,844） | ≥6144（目标 8192） | ✅ |
| 5173 / 9333 / 23333 | FREE | baseline（不动） | ✅ 未触碰 |
| 5187 / 9347 / 23347 | FREE | 必须空闲 | ✅ |
| 4096 / 8770 | FREE | 冷启动允许（共享面） | ✅ |
| `api-server-config-cache.json` | `port=23347 · host=127.0.0.1 · enabled=true · key len=42 · prefix=cs-sk- · sha256_16=c492bec74432606e` | 23347 + 实例 key | ✅ |
| `config.json` | keys = `clientId / enableDataCollection`（与 env WP 一致；该文件不承载 apiKey） | 无 requirement | ✅ |
| localStorage `settings.apiServer` | `port=23347 · host=127.0.0.1 · enabled=true · keyLen=42 · keySha16=c492bec74432606e` | 与 cache 完全一致 | ✅（副本读，见 §六-1） |
| eureka agent | `agent_1793060750249_ow4i9gbg6`，`type=eureka`，`model=deepseek:deepseek-flash`（agents.db 共 3 条） | 存在 + model 非空 | ✅ |
| 共享核 config | `~/.config/opencode/opencode.json`：`eureka` 存在（mode=all，有 prompt）；provider `Cherry-deepseek` 含 `deepseek-flash / v4-flash / v4-pro`；top `Cherry-deepseek/deepseek-flash`；sha256 `fa4262b6…` | eureka + model | ✅ |
| 共享核 4096 运行态 | 未监听；lease(pid 13552)/guard(pid 12860) 均为**重启前残留**（dead, freshness=blind） | 冷启动 | ⚠️ 预期陈旧 |
| 共享桥 8770 运行态 | 未监听；standalone guard(pid 25456) 与两侧 sidecar(pid 8896) 均为**重启前残留**（dead） | 冷启动 | ⚠️ 预期陈旧 |
| `runtime_ports_dev-14.json` | 端口投影正确（8770/5187/9347/23347/4096），但 `pid=31852` 已死、`asOf=12:49:34Z` 为旧世代 | 启动后由 electron 重写 | ⚠️ 预期陈旧 |

**`--check` 原文输出（2026-10-28 00:06:26，冻结前采样；此后 `dev14_up_check.json` 被 01:03:35 的 pre-start 复跑覆盖，结论同为 READY_WITH_WARNINGS，差异仅 4096/8770 已由首轮冷启动拉起）**

```text
=== dev-14 冷启动预检（--check，只读） ===
时间: 2026-10-28T00:06:26   offset=14  tag=dev-14
资源: avail=11844MB / total=28356MB (hard≥6144=PASS, soft≥8192=PASS)
端口（八口全量 owner 去重）:
   5173 FREE             [baseline (do-not-touch)]
   5187 FREE             [dev-14 vite (expect FREE)]
   9333 FREE             [baseline (do-not-touch)]
   9347 FREE             [dev-14 cdp (expect FREE)]
  23333 FREE             [baseline (do-not-touch)]
  23347 FREE             [dev-14 api (expect FREE)]
   4096 FREE             [shared kernel (cold start allowed)]
   8770 FREE             [shared bridge (cold start allowed)]
实例配置:
  config.json keys = ['clientId', 'enableDataCollection']
  api-server-cache port=23347 host=127.0.0.1 enabled=True key={'present': True, 'len': 42, 'prefix': 'cs-sk-', 'sha256_16': 'c492bec74432606e'}
  localStorage apiServer port=23347 host=127.0.0.1 enabled=True keyLen=42 keySha16=c492bec74432606e
  localStorage ↔ cache: port_match=True key_match=True
eureka agent: id=agent_1793060750249_ow4i9gbg6 model=deepseek:deepseek-flash (agents=3)
kernel config: hash=fa4262b6b7dc93e1 eureka=True models={'Cherry-deepseek': ['deepseek-flash', 'deepseek-v4-flash', 'deepseek-v4-pro']} top=Cherry-deepseek/deepseek-flash
共享核 4096: listening=False healthy=False lease_pid=13552 guard_alive=False freshness=blind
共享桥 8770: listening=False healthy=False bridge_pid=None standalone_guard_alive=False
runtime_ports 投影: matches=True ports={'bridge': 8770, 'vite': 5187, 'cdp': 9347, 'api': 23347, 'kernel': 4096}
判定: READY_WITH_WARNINGS  live_ready=True
  [WARN ] stale kernel lease/guard pidfile from pre-restart generation
  [WARN ] stale bridge standalone guard pidfile
  [WARN ] stale dev-14 bridge sidecar (will be corrected on attach)
  [WARN ] stale shared bridge sidecar (will be corrected by standalone supervisor)
  [WARN ] runtime_ports projection ports match but pid is dead (stale generation)
JSON: test_reports\f27\r9\t3t5\dev14_up_check.json
```

**冻结后复跑（01:03:35）**：仍为 `READY_WITH_WARNINGS`；4096=8256 / 8770=27100 已健康（首轮冷启动产物），
其余检查一致；见 §九。

**缺失项：无**（无 BLOCK）。告警全是重启后**陈旧 PID 文件/投影**，启动链路会自愈：
kernel guardian 清理陈旧 lease/guard 并冷启核；`start_dev`/standalone bridge supervisor 清理陈旧 sidecar；
electron 启动后重写 `runtime_ports_dev-14.json`；本脚本在必要时补写投影。

---

## 二、冷启动顺序与“核/桥是冷启动还是 attach”

### 2.1 结论（先写清）

| 共享面 | 谁拉起 | `start_dev` 会不会自动拉起 | 本次策略 |
|---|---|---|---|
| **核 4096** | `python -m 模块0_核适配层.u0_kernel_standalone`（独立 kernel guardian，f36 D15/D11=A） | **不会**（`start_dev` 只探测 guard/lease/health，不 spawn、不 kill 核） | 4096 健康则 attach；否则**冷启动**（不是重启） |
| **桥 8770** | 默认 `python -m 模块0_核适配层.u0_bridge_standalone`（独立桥看护，AGENTS §4.15 方案 b）；回退 = `start_dev` 自身 | **会**：shared 模式下若 8770 空闲，`start_dev` 在实例树内起桥（`SharedBridgeSupervisor`）；若 8770 已健康则 attach | 默认**独立冷启动**，随后 `start_dev` attach；`--bridge-in-tree` 可回退为树内起桥 |

- 冷启动 ≠ 重启：当前 4096/8770 均为 FREE（重启后空场），不存在可“重启”的活进程；陈旧 lease/guard/sidecar 由各自的 writer 在启动时清理。
- **baseline 全程不动**：本脚本从不启动 5173/9333/23333，也不按进程名清场；`start_dev` 用 `--no-kill`。
- 端口真相：vite=5173+14=5187 / cdp=9333+14=9347 / api=23333+14=23347；核/桥为全机共享，不随 offset 偏移。

### 2.2 实际执行顺序（脚本内建）

1. **资源/端口/配置预检**（同 `--check`；有 BLOCK 即拒绝启动）。
2. **核**：租约或 4096 健康 → attach；4096 被占但非健康 → 拒绝（不抢核）；有活 guard 但核未健康 → 等其自愈；否则 `u0_kernel_standalone` 冷启动，等 `lease.state=ready ∧ kernel pid 活 ∧ /api/health=200 ∧ guard fresh ∧ 端口 owner == lease.pid`。
3. **桥**：8770 健康 → attach；被占但非健康 → 拒绝（不抢桥）；有活 standalone guard 但桥未健康 → 等其自愈；否则 `u0_bridge_standalone` 冷启动（独立常驻），等 `guard pid 活 ∧ /healthz=200 ∧ 端口 owner == healthz.pid`。
4. **dev-14**：`EUREKA_SPECTRUM_OFFSET=14 python start_dev.py --no-kill`（DETACHED + 无窗；`start_dev` 对共享桥只 attach，不重复起）。
5. **就绪判定**：5187/9347/23347 LISTEN **且** owner ∈ 本次 launcher 子树；若 API 顺延到 23348 → **fail-fast**（cache/localStorage 会不匹配）。
6. **API 验收**：`/v1/agents` 无凭证=401、错 key=403、正确 key=200；eureka agent 存在且 model 非空；`/v1/models` 200 且含 `deepseek:deepseek-flash`。
7. **渲染层验收（CDP 9347）**：页面 `http://127.0.0.1:5187`；localStorage `settings.apiServer` 的 port + key SHA-256 与 `api-server-config-cache.json` 一致；页面内 `fetch('http://127.0.0.1:<localStorage.port>/v1/agents')` = 200 且 count ≥1。
8. **收尾记录**：核/桥最终健康复查；确保 `runtime_ports_dev-14.json` 为本次 electron 写入（pid 对得上；缺失/陈旧则补写）；写 `dev14_up_run.json`（launcher/各口 owner/kernel/bridge/agents/models/判定）。

---

## 三、一键脚本用法

```powershell
# 0) 现在（代码冻结前）：只读预检，安全
python d:\eureka_agent\test_reports\f27\r9\t3t5\dev14_up.py --check

# 1) 代码冻结后（主线程/我执行）：冷启动
python d:\eureka_agent\test_reports\f27\r9\t3t5\dev14_up.py --start --freeze-ack

#    回退：让 start_dev 在实例树内起桥（不启独立桥看护）
python d:\eureka_agent\test_reports\f27\r9\t3t5\dev14_up.py --start --freeze-ack --bridge-in-tree

#    失败时保留实例树便于诊断（默认会精确清理自起树）
python d:\eureka_agent\test_reports\f27\r9\t3t5\dev14_up.py --start --freeze-ack --keep-on-failure

# 2) 收尾：只停 dev-14 实例树（不碰 4096/8770/baseline）
python d:\eureka_agent\test_reports\f27\r9\t3t5\dev14_up.py --stop
```

- `--check` 的“只读”指**不启动任何进程、不改实例/共享面状态**；它只写本目录的
  `dev14_up_check.json`，并把 LevelDB 复制到临时目录后读副本（读完即删）。
- 离线 localStorage 读取依赖 `.trae/tmp_leveldb/node_modules/classic-level`；若该依赖缺失，
  `--check` 会把 localStorage 标为 **当前不可判定**（不伪造绿），`--start` 仍会在 CDP 阶段实测。
- `--start` **必须**带 `--freeze-ack`：防止代码冻结前误启动 dev（HMR 污染门）。
- `--budget` 默认 240s；所有等待均带 deadline，无无界循环。
- 所有子进程 `DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW`；唯一短命辅助进程是
  localStorage 副本读取的 node（`CREATE_NO_WINDOW`，读副本、秒退）。
- 密钥只输出 `len / prefix / sha256_16`，不打印明文。

退出码：`--check` = `0` READY / `2` READY_WITH_WARNINGS / `1` BLOCKED；`--start` = `0` 成功 / `1` 失败（已清理） / `2` 未确认冻结（未执行任何启动）。

---

## 四、预期端口 / PID 与验证口径（`--start` 成功后）

端口（运行期以 `runtime_ports_dev-14.json` + 实际监听 owner 为准）：

| 端口 | 期望 owner | 校验 |
|---|---|---|
| 5187 | node.exe（vite） | LISTEN；owner ∈ launcher 子树 |
| 9347 | electron.exe（CDP） | LISTEN；owner ∈ launcher 子树；`/json/list` 页面 url 以 `http://127.0.0.1:5187` 开头 |
| 23347 | electron.exe（API） | LISTEN；owner ∈ launcher 子树；**不得顺延到 23348** |
| 4096 | opencode.exe | `/api/health`=200；端口 owner == `kernel_instance.json.pid`；guard pid 活且 freshness=fresh |
| 8770 | python.exe（桥） | `/healthz`=200；端口 owner == healthz.pid；sidecar 由桥/看护重写 |

PID 记录：`dev14_up_run.json` 含 `launcher{pid,create_time}`、`listeners`、`owners`（每口 pid/name/create_time）、
`kernel{kernel_pid,guard_pid,port}`、`bridge{bridge_pid,guard_pid}`。**不按名称识别，只按自起 PID/端口 owner 归属**。

`/v1/agents` 验证方法（脚本内自动执行，也可手验）：

```python
# 无凭证 → 期望 401；错误 key → 期望 403；正确 key → 期望 200（密钥只入内存，不回显）
import json, urllib.request as u
key = json.load(open(r"d:\eureka_agent\test_reports\instances\dev-14\userData\api-server-config-cache.json", encoding="utf-8"))["apiKey"]
def code(path, token=None):
    h = {"Authorization": "Bearer " + (token if token is not None else key)} if token is not False else {}
    try:
        return u.urlopen(u.Request("http://127.0.0.1:23347" + path, headers=h), timeout=10).status
    except u.HTTPError as e:
        return e.code
print("noauth", code("/v1/agents", False), "wrong", code("/v1/agents", "cs-sk-REDACTED"),
      "right", code("/v1/agents"), "models", code("/v1/models"))
```

模型列表应含 `deepseek:deepseek-flash`（完整响应体与计数见 `dev14_up_run.json` 的 `api.models` / `renderer` 段）。

脚本额外断言 eureka agent：`id=agent_1793060750249_ow4i9gbg6`、`type=eureka`、`model=deepseek:deepseek-flash`
（若空则 PATCH 该 agent 的 model 后再读回；这是实例配置收敛，不改产品代码）。

---

## 五、失败回退（精确、不按名、不碰共享面）

1. `--start` 期间任一断言失败（端口/归属/API/渲染层/核桥健康）→ 脚本进入清理：
   - 只终止**本次 launcher 子树**（`psutil` 后代；按 create_time 校验，防 PID 复用）；若 launcher 已死，
     只终止启动时快照的 5187/9347/23347 owner（同样校验 create_time）。
   - 不按进程名杀、不 `taskkill /T` 他路、不碰 baseline（5173/9333/23333）。
   - 共享核/桥若由本脚本冷启动则**保留**（共享基础设施，避免误伤后续 attach 实例）；
     `dev14_up_run.json` 会记录其 PID 并标记 `protected_left_running`。
2. 共享面如需停止（**影响全部支线，须先按 AGENTS §4.15 协同**）：
   ```powershell
   $env:PYTHONPATH='d:\eureka_agent\modules'
   python -m 模块0_核适配层.u0_bridge_standalone --stop   # 仅停独立桥看护 + 其桥（精确 PID）
   python -m 模块0_核适配层.u0_kernel_standalone --stop   # 停 kernel guardian + 其核（精确 PID）
   ```
3. 启动失败诊断入口：`dev14_up_run.json`（`error` / `cleanup` / 各阶段对象）、
   `dev14_up_stdout.log`、`test_reports/start_dev_dev-14.log`、`dev14_kernel_launcher.log`、
   `dev14_bridge_launcher.log`、`test_reports/kernel_stdout.log` / `kernel_stderr.log`。

---

## 六、风险与已知问题

1. **【重要 · 已披露】离线读 localStorage 的写副作用（本次已发生，脚本已修）**
   - 本轮最初为离线核对 `settings.apiServer`，用 `classic-level` 以 `readOnly:true` **直接打开实例 LevelDB**；
     实测即便 readOnly 仍触发了标准 compaction：旧 `000011/13/16/18.ldb + 000019.log` → 新 `000023.ldb + 000025.log`，
     `CURRENT/MANIFEST/LOG` 于 **23:12:45 / 23:13:26** 更新。**这不是产品代码/锚点/baseline 变更**，但确实是
     dev-14 自身 localStorage DB 的一次写盘。
   - 事后完整性核验：23 个顶层 key 全在（`assistants/settings/llm/…/_persist`，missing=[]、extra=[]）；
     `settings.apiServer.port=23347`、key len=42、`sha256_16=c492bec74432606e`，与 `api-server-config-cache.json`
     **完全一致**，且与 baseline key 不同（baseline port=23333）。⇒ 内容未丢失/未漂移。
   - **交付脚本已改为“先复制 LevelDB 目录，再读副本”**；后续 `--check` 实跑后实例目录文件 mtime 未再变化。
     教训：**不要对活实例 LevelDB 直开（即使 readOnly）**。
2. **HMR 污染门**：`--start` 需 `--freeze-ack`；未确认冻结时脚本直接退出（exit 2），不启动任何东西。
3. **共享面单实例/协同**：4096/8770 为全机共享。当前无他路进程（八口全空），冷启动合法；若启动前出现其他支线，
   先按 `cross-branch-coordination`（AGENTS §4.15）取得窗口，再执行 `--start`。
4. **API 顺延风险**：23347 被占会让 API 顺延到 23348，而 cache/localStorage 仍指 23347 → UI 鉴权/寻址失败。
   脚本在 `wait_ports` 内检测到“23348 监听而 23347 未监听”会**立即失败**，不做“看起来起来了”的假绿。
5. **陈旧件是预期**：kernel lease/guard、bridge standalone guard、两侧 sidecar、runtime_ports 的旧 pid 均为
   重启前世代；`--check` 将其列为 WARN 而非 BLOCK，由启动链路自愈。若自愈失败，按 §五 诊断。
6. **密钥面**：共享核 config 含 provider apiKey；脚本只读哈希/模型名，不打印任何密钥；`--check` JSON 亦只含
   `len/prefix/sha256_16`。
7. **`--start` 已实跑（2026-10-28 01:03，冻结后）**：第一次尝试出现 `/v1/models` 早于 renderer Redux store 就绪的
   **器械时序假红**（非产品红），已修正就绪门并受控重试；第二次 READY。完整记录见 §九。
8. **`OFFSET_REGISTRY.md` 未改**：属证据域计划面；本 WP 按“不动锚点”约束不追加。`--start` 的
   `dev14_up_run.json` 是本次运行期事实面；如需登记，由主线程在启动后 append（不删旧行）。

---

## 七、交接

> **代码冻结后主线程已授权执行 `--start`（2026-10-28 01:03）——结果见 §九。以下为收尾/后续口径。**

主线程需要做的：
1. 确认 G-GATE 已冻结产品代码（HMR 门）。
2. 让我先跑一次 `--check` 复核（预期 `READY_WITH_WARNINGS / live_ready=true`）；若出现 BLOCK，把
   `dev14_up_check.json` 发我。
3. 授权后执行：
   `python d:\eureka_agent\test_reports\f27\r9\t3t5\dev14_up.py --start --freeze-ack`
4. 成功即返回本实例 `launcher_pid / 三口 owner / kernel+bridge pid / eureka model / models /
   runtime_ports written_by`；失败则把 `dev14_up_run.json` 与 `dev14_up_stdout.log` 尾部发我，我按 §五 归因。
5. live 结束后：`--stop` 只停 dev-14 树；共享核/桥按 §五-2 另行协同处置。

---

## 八、三值状态与 task_id

| 项 | 状态 |
|---|---|
| `--check` 预检 | **已闭合**（冻结后复跑 READY_WITH_WARNINGS；0 BLOCK；live_ready=true） |
| `dev14_up.py` | **已交付**；`--check` + `--start` 均实跑通过（start 见 §九） |
| `--start` 冷启动 / dev-14 live-ready | **已闭合**（2026-10-28 01:04:11 READY；§九） |
| 共享核/桥 | **已冷启动并健康**：4096=8256（guard 38732）/ 8770=27100（guard 35144） |
| baseline / 其他实例 | **未触碰**（5173/9333/23333 全程 FREE；无其他 dev） |
| 子代理 task_id | 无（本 WP 未创建子代理） |

---

## 九、R9 冷启动实跑记录（2026-10-28 01:03–01:05）

### 9.1 第一次尝试（00:59:22）——器械时序假红（非产品红）

- 结果：`FAIL`，停在 `/v1/models`：`status=200` 但 `ids=[]`。
- 主进程日志（`dev14_up_stdout.log` / app log）01:00:10：
  `[ReduxService] Timeout waiting for Redux store to be ready`
  → `[ApiServerUtils] Failed to get providers from Redux store`
  → `[ModelsService] Error getting models` → `No models available from providers`。
- 同轮其余项已正确：`/v1/agents` 无凭证 401 / 错 key 403 / 正确 key 200；eureka agent 已在且 model 非空；
  5187/9347/23347 owner ∈ 自起树。
- 处置：按自起 launcher 树精确清理 9 PID（5187/9347/23347 全部释放）；**共享核/桥保留**（共享面，未强杀）。
- 分类：**`harness_timing_false_red`**——`/v1/models` 经 main 进程读 renderer Redux（`state.llm.providers`），
  冷启动早期 store 未就绪；验证时机早于「渲染层可交互」（约 +32–36s）。**不是产品红**。
- 修正：① 增加 `渲染层可交互 / module-top` 就绪门（按启动前 `start_dev_dev-14.log` 的 **offset** 读取，
  避免旧日志命中）；② `/v1/models` 有界重试（60s）。
- 证据：`dev14_up_run_fail1.json`（首轮 run JSON）+ `dev14_up_stdout.log`（首轮尾部）。

### 9.2 第二次尝试（01:03:35）——READY

| 项 | 值 |
|---|---|
| 结果 | **READY**（started 01:03:35 / finished 01:04:11） |
| launcher | **35760**（`start_dev.py --no-kill`，offset 14，DETACHED 无窗） |
| 自起树 | 10 PID（launcher 子树） |
| vite 5187 | **29908** node.exe（owner ∈ 树） |
| CDP 9347 | **30412** electron.exe（owner ∈ 树） |
| API 23347 | **30412** electron.exe（实际口=谱口，无顺延） |
| 共享核 4096 | **8256** opencode.exe（guard **38732**，lease fresh；attach 自首轮冷启动） |
| 共享桥 8770 | **27100** python.exe（standalone guard **35144**；attach 自首轮冷启动） |
| 页面 | **http://127.0.0.1:5187/#/agents**，title=`Eureka Agent`，`readyState=complete`，body 含 `Eureka` |
| `/v1/agents` | 无凭证 **401** / 错 key **403** / 正确 key **200**（count=3） |
| eureka agent | `agent_1793060750249_ow4i9gbg6`，`type=eureka`，`model=deepseek:deepseek-flash` |
| `/v1/models` | 200：`deepseek:deepseek-v4-flash / v4-pro / deepseek-flash`（has_target=true，attempts=1） |
| 渲染层自取 key | localStorage key sha16 `c492bec74432606e` = cache；页面内 `fetch(/v1/agents)` **200 / count=3** |
| runtime_ports | `{bridge:8770,vite:5187,cdp:9347,api:23347,kernel:4096}`；`pid=30412`、`source=lease`、electron 写 |
| baseline | 5173/9333/23333 全程 **FREE**（未启动/未触碰） |

**Bundle 指纹与 timeOrigin**（`prelive_gate_after_start.json`，01:04:50）：

| 项 | 值 |
|---|---|
| gate verdict | **observed**（reason=ok；`hmr=false`；`fingerprint_stable=true`） |
| bundle fingerprint | **`eda2b672a757985980110724af5fa781ec7f5ae1ba556c32b9c075e893d4f7df`** |
| basis | `resource_js+document_scripts(stable_query,sizes)`（entries=200 / scripts=6） |
| resource diff | added 0 / removed 0 / hmr_urls_added 0 |
| timeOrigin | **1793120627922.8 ms** = `2026-10-28T01:03:47.922800+08:00`（UTC `2026-10-27T17:03:47.9228Z`） |
| navType | `navigate`（非 reload；与 runtime_ports asOf 17:03:47.683Z 对齐） |
| self-check | cdp_connected=true；r9_anchor_hits=3；bundle_entries=200 |
| 注 | gate 的 `hmrUrls` 含常驻 `/@vite/client`；`hmr=false` 指观测窗口内无 `?t=` / hot-update 增量 |

**冻结点哈希核验（r6 世代，历史；r9 终态见 §十一）**：

| 文件 | SHA-256 |
|---|---|
| `AgentSessionMessages.tsx` | `30F4C0B38E0E10743EE129D993B43D7EEE1A03001E94BF3C3D3C04D02315B437` |
| `EurekaAgentService.ts` | `4FF6D3EDF1DD5233EFEC3A5C2E8CF3E984256DC7E1D1682A2EA5B8D9A82851E1` |
| `ClusterTreeTrigger.tsx` | `DB225C31FCC2F68CBDF23F19AF48DEBC05932834BA401A3CCAFC7A9AC0E157BB` |
| `useClusterIntentBridge.ts` | `FFD6EAA30264B33C3CD01847A42616BB8F2D48D74D0DC13954C68DEF14C0CA2C` |

**证据路径**：

- `dev14_up_run.json`（成功态；含 `frozen` / `bundle` / `time_origin` / `api` / `renderer` / `handoff_l_live`）
- `dev14_up_run_fail1.json`（首轮时序假红）
- `dev14_up_stdout.log`（两轮 launcher stdout，追加）
- `prelive_gate_after_start.json`（bundle 指纹 + timeOrigin + HMR）
- `dev14_up_check.json`（冻结后复跑预检）
- `test_reports/runtime_ports_dev-14.json`、`test_reports/start_dev_dev-14.log`
- 核/桥：`dev14_kernel_launcher.log`、`dev14_bridge_launcher.log`、`test_reports/kernel_instance.json`、`test_reports/bridge_standalone_guard.json`

### 9.3 交 L-LIVE

**可以交给 L-LIVE。** 条件/边界：

1. E-ENV **未跑任何 live 用例、未发送 prompt**；V2a/V2b/V3/V4 全部由 L-LIVE 执行。
2. 冻结源哈希全匹配；`prelive_gate` = `observed` / `hmr=false` / fingerprint 稳定。
3. 首轮失败仅为器械时序假红（Redux store 未就绪），已在 §9.1 归因；不影响产品判定。
4. 若 L-LIVE 前任何产品文件再变 / 页面 reload，需重跑 `prelive_gate`（bundle 指纹会变）。
5. dev-14 保留运行；共享核/桥保留（4096/8770）；baseline 未启动。
6. 后续：L-LIVE 已执行；因 V3 产品候选缺口短暂解冻，dev-14 已于 2026-10-28 03:33 受控停止（见 §十）；r7 通过后重开。

---

## 十、收尾：只停 dev-14（2026-10-28 03:33）

> 触发：L-LIVE 发现 V3 产品候选缺口（`usage_total=0`、resumed child 不在当前树），需短暂解冻修代码；
> 停 dev-14 以避免产品代码修改触发 **HMR 污染**。

| 项 | 实测 |
|---|---|
| 命令 | `python test_reports/f27/r9/t3t5/dev14_up.py --stop` |
| 停止时刻 | **2026-10-28T03:33:37** |
| 方式 | 按上次 run 的 launcher **35760** 子树（create_time 校验）精确终止 10 PID；非按名、非树杀他路 |
| 5187 / 9347 / 23347 | **全部 CLOSED**（`listening=false`） |
| 5173 / 9333 / 23333 | FREE（baseline 未启动/未触碰） |
| 共享核 4096 | **PID 8256 存活**，`/api/health=200`，lease ready，guard **38732** fresh |
| 共享桥 8770 | **PID 27100 存活**，`/healthz=200`，standalone guard **35144** 存活 |
| 资源 | avail **14,393MB** |
| 证据 | **`dev14_up_stop.json`**（含 killed/protected/ports_after/kernel_after/bridge_after/verdict） |

- 停止后 `--check` 复跑（03:33:56）：**READY_WITH_WARNINGS / live_ready=true**；唯一 WARN 是
  `runtime_ports` 的旧 pid（30412 已停，属预期）；4096/8770 健康、dev-14 三口 FREE、配置未变。
- 说明：桥 standalone guard 35144 由首轮冷启动、第二轮 attach；它不在 start_dev 树内，
  未受 `--stop` 影响（`dev14_up_stop.json.shared_untouched` 已登记）。
- 下一步：**r7 通过后**由主线程 resume 执行
  `python test_reports/f27/r9/t3t5/dev14_up.py --start --freeze-ack`；
  `--check` 可随时复跑。dev-14 当前**不运行**；共享核/桥保持健康，baseline 保持空。

---

## 十一、r9 终态（G2-FIX）重启记录（2026-10-28 19:31）

> 触发：G2-FIX 完成并冻结（**G-T2b r9 = CAUTION-PASS**，代码门通过）。用 r9 终态代码重启 dev-14；
> 共享核 4096（8256）/ 桥 8770（27100）**直接 attach，未重启**。

### 11.1 预检（19:26 / 19:31）

| 项 | 实测 |
|---|---|
| dev-14 三口 | 5187 / 9347 / 23347 **FREE** |
| 5173 / 9333 | **FREE**（dev baseline 未启动） |
| **23333** | **LISTEN：生产/测试版 `Cherry Studio.exe`（pid 4776，`D:\Cherry测试服\Cherry Studio`）**——**不是 dev baseline**（5173/9333 空），未触碰，不影响 dev-14（API 23347） |
| 4096 / 8770 | LISTEN + 健康（8256 / 27100） |
| avail | 13,504 / 13,700MB（≥6144） |
| `--check` | READY_WITH_WARNINGS；唯一 WARN 为 `runtime_ports` 旧 pid（上代 30412，已停） |

### 11.2 启动（19:31:14 → 19:32:04 READY）

| 项 | 值 |
|---|---|
| launcher | **5332**（`start_dev.py --no-kill`，offset 14，DETACHED 无窗） |
| vite 5187 | **8468** node.exe（owner ∈ 树） |
| CDP 9347 / API 23347 | **24060** electron.exe（owner ∈ 树；API 实际口=谱口） |
| 共享核 4096 | **8256** opencode.exe（guard **38732**，fresh；**attach，未重启**） |
| 共享桥 8770 | **27100** python.exe（standalone guard **35144**；**attach，未重启**）——**19:35 后 hung；见 11.6** |
| 页面 | **http://127.0.0.1:5187/#/agents**（title `Eureka Agent`，readyState `complete`，body 含 `Eureka`） |
| `/v1/agents` | 无凭证 **401** / 错 key **403** / 正确 key **200**（count=3） |
| eureka | `agent_1793060750249_ow4i9gbg6`，`type=eureka`，`model=deepseek:deepseek-flash` |
| `/v1/models` | 200：`deepseek:deepseek-v4-flash / v4-pro / deepseek-flash`（has_target=true） |
| 渲染层自取 key | localStorage sha16 `c492bec74432606e` = cache；页面内 `fetch(/v1/agents)` **200 / count=3** |
| runtime_ports | `{bridge:8770,vite:5187,cdp:9347,api:23347,kernel:4096}`；`pid=24060`、`source=lease`（electron 写） |
| 资源 | start 前 avail 13,700MB；三口/共享面全部按预期 |

### 11.3 r9 源码哈希集（从当前文件复算；11 个变更前缀全匹配）

| 文件 | SHA-256 | 变更 |
|---|---|---|
| `useClusterUsageInstances` | `6B365303BD4E270DAB8AC34B6B63392F3ECE238C4AB55C5162330858FD8161A7` | G2-FIX |
| `useChildSessions` | `E99C81B2B9A66E9AB6E9DC6EF5D9156DC2C1884E7F10D4FD69323D058448440F` | G2-FIX |
| `ClusterTreeTrigger` | `137A6DFBF22B4DA4E8CD562353EEE3EFBF90B5ACCE9504E948647B100D77EE75` | G2-FIX |
| `EurekaAgentService` | `3E14F7144685A1A01BCE6562D510EB46AAEBE1B3BC7CC7039104A2E4E32F3431` | G2-FIX |
| `usageInstances` (module12) | `6FFE4736B13CCC4C854762098370AAEDA5F67626362CB7D62E948E80511BE482` | G2-FIX |
| `archiveGrouping` (module12) | `EBEEF2F94534BEC54C9AFDE0C6F5A49DB78C51509ACEB53205CC634190926190` | G2-FIX |
| `ClusterTreeCanvas` (module12) | `A06182C82F94CC452AF35C58CBAADE08F6E22A4FBB6BB71589F6D156CA8185A0` | G2-FIX |
| `ClusterTreePanel` (module12) | `5009CEEE195FAA6D107907D3C4D1FFFE52D4646A06F11FED5228C99EC8F4FA75` | G2-FIX |
| `ClusterTreeIso` (module12) | `D0978A2FDF4AC013AC15AD074823517112C268D93B14501522C7669EA48A5656` | G2-FIX |
| `ClusterTreeArchive` (module12) | `BBE8388CAFD867895AC3B0DC0D134C0F42900EF0C806F65B10EBF17ADA9D867B` | G2-FIX |
| `view/index` (module12) | `310A7190658EC28812671127629B6898E398F432E212276E6ACA203B95F2563F` | G2-FIX |
| `AgentSessionMessages` | `30F4C0B38E0E10743EE129D993B43D7EEE1A03001E94BF3C3D3C04D02315B437` | 未变 |
| `useClusterIntentBridge` | `FFD6EAA30264B33C3CD01847A42616BB8F2D48D74D0DC13954C68DEF14C0CA2C` | 未变 |
| `useRootTurnMeta` | `DC2884DCD85ECE06D2E576DE01566C4534BBE8D24F402AEBDE0FD1DEA2398EB3` | 未变 |
| `turnArchive` (module12 domain) | `074C412D54016168582357ADE207E0235192535812BA9299C1A6E58440F9F785` | 未变 |
| `turnArchive` (cherry shim) | `40EB6F9B18B7908EE70D8DA4874B2A144BA90F9A6152CBD7B1F48B1600B5B49D` | 未变 |
| cherry shims（Canvas/Panel/Iso/Archive） | `A749693D…` / `763F5FED…` / `761114A6…` / `92AE664C…` | 未变（re-export） |

- 说明：cherry 侧 `ClusterTreeCanvas/Panel/Iso/Archive` 是 **re-export shim**；真实实现位于 module12
  `src/view/*`（vite alias `@eureka/cluster-tree → modules/模块12_集群树可视化/src/index.ts`，源码直供，dev 不需 dist 构建）。
- 脚本已内建 `R9_SOURCE_FILES` + `collect_source_hashes()`：每次 `--start` 都会从当前文件复算并写入
  `source_hashes`（`changed_prefix_all_match=true`），不再沿用 r6 的 4 个旧哈希。

### 11.4 Bundle / timeOrigin（`prelive_gate_after_start_r9.json`，19:32:31）

| 项 | 值 |
|---|---|
| gate | **observed**（reason=ok；`hmr=false`；`fingerprint_stable=true`） |
| bundle fingerprint | **`d0bd480c11847e3e2f62716590faf495c956d5b157e8b224c313bc5da375bc5e`** |
| basis | `resource_js+document_scripts(stable_query,sizes)`（entries=200 / scripts=6） |
| resource diff | added 0 / removed 0 / hmr_urls_added 0 |
| timeOrigin | **1793187089575.3 ms** = `2026-10-28T19:31:29.575300+08:00` |
| navType | `navigate`（与 runtime_ports asOf 11:31:29Z 对齐） |
| self-check | cdp_connected=true；r9_anchor_hits=3；bundle_entries=200 |

### 11.5 证据与交 L2-LIVE

- 证据：**`dev14_up_run_r9.json`**（含 `source_hashes` / `bundle` / `time_origin` / `api` / `renderer` / `shared_attached` / `env_deviation` / `handoff_l2_live`）、
  `prelive_gate_after_start_r9.json`、`dev14_up_check.json`、`dev14_up_stdout.log`、
  `test_reports/runtime_ports_dev-14.json`、`test_reports/start_dev_dev-14.log`。
- **暂不可交给 L2-LIVE**：dev-14 本体全绿并保留运行，但共享桥 8770 在启动后 hung（见 11.6）；
  E-ENV **未跑 live 用例、未发 prompt**；共享核/桥**未手动重启**；生产版 23333 未触碰。
  若 L2-LIVE 前产品文件再变或页面 reload，需重跑 `prelive_gate`（bundle 指纹会变）。

### 11.6 共享桥 8770 事后异常（19:35–19:38，未手动处置，待人类裁决）

> 启动时（19:31–19:32）8770 健康并 attach；**约 3 分钟后**出现「端口活 / HTTP 死」。

| 项 | 实测 |
|---|---|
| 桥进程 | **27100** python.exe：alive、**CPU ~99.9%**、**136 线程**、RSS 88.6MB |
| 端口 | 8770 仍 LISTEN（27100 持有）；`/healthz` **timeout / connection refused**（5s 探测） |
| 服务端 socket | **248** 个：**243 CLOSE_WAIT** + 5 ESTABLISHED |
| 客户端归因 | **dev-14 electron 24060：232 个 FIN_WAIT2 + 4 ESTABLISHED**；guard 35144：6；launcher 5332：5 |
| guard 35144 | alive（CPU 0%，4 线程）；事件：`respawn gen4 pid=28164`（19:35:58，**已死**）→ `detect_occupied_no_health`（consec 20→23）→ `lock_confirm_occupied`（19:36:56 / 19:37:20） |
| sidecar | 共享/实例 `bridge_instance.json` 均**缺失**（消费者失明） |
| 核 4096 | **8256 健康**（`/api/health=200`），未受影响 |
| dev-14 | 5187/9347/23347 仍 LISTEN；`/v1/agents` 401/403/200；eureka/model、`/v1/models`、页面均正常（API 23347 不经桥） |
| baseline | 5173/9333 FREE；23333 仍为生产 Cherry Studio（4776），未触碰 |

**判读**：这不是“启动失败”，而是**共享桥的连接泄漏/忙死**：dev-14 renderer 在启动期打开约 222+ 条到 8770 的连接
（客户端已 FIN_WAIT2），桥端堆积 243 CLOSE_WAIT、线程数 136、CPU 打满，`/healthz` 无法响应；standalone guard
的 respawn 因旧桥仍占 8770 而走 `skipped_occupied`，**无法自愈**。E-ENV **未杀 27100、未手动重启共享面**。

**待人类裁决（三选一）**：

| 选项 | 动作 | 影响/风险 |
|---|---|---|
| **A（最小、需授权）** | 仅精确终止 hung 桥 **27100**（单 PID，不 `/T`、不按名）；保留 guard 35144，等其自动 respawn | 会短暂中断 8770（所有 attach 客户端）；客户端连接泄漏可能复现，需复验 |
| **B（推荐，若按冻结纪律）** | 不重启共享面；**L2-LIVE 暂缓**，把桥端 CLOSE_WAIT/忙死 + renderer 连接风暴作为**新缺陷**立案（U0 桥/渲染层） | 需要解冻/热修；但不掩盖问题 |
| **C（不推荐）** | `u0_bridge_standalone --stop` 再起（会停 guard+桥，影响全部客户端） | 波及面最大；需跨支线协同 |

**后续（2026-10-28 20:00–20:04）**：人类授权按 **A（最小）** 执行——单 PID 终止 27100 + guard 自动 respawn **32028** + 重启 dev-14；60s 观察无复现。详见 §十二。

**事故时状态（历史）**：dev-14 保留运行；4096 健康；8770 hung；L2-LIVE blocked。证据：
`bridge8770_incident_r9.json`、`dev14_up_run_r9.json.post_start_incident`、`test_reports/bridge_stderr.log`、
`test_reports/bridge_guardian_events.log`。

---

## 十二、共享桥 8770 受控恢复（2026-10-28 20:00–20:04）

> 依据人类授权「按运行态事故做**一次**受控恢复」。完整记录 → **`bridge8770_recovery_r9.md`**。

| 步骤 | 时刻 | 结果 |
|---|---|---|
| 停 dev-14 | 20:00:39 | launcher 5332 子树精确停止；5187/9347/23347 CLOSED；核 4096 保留 |
| 停后桥态 | 20:00:56 | 桥 27100 仍 **99.9% CPU / 133 线程 / 136 CLOSE_WAIT**；healthz timeout（客户端已退，服务端未回收） |
| 单 PID 终止 | 20:01:20 | **仅 kill 27100**（不 `/T`、不按名）；guard 35144 保留 |
| guard 自动 respawn | 20:01:27 | **新桥 32028**；healthz 200；~7s |
| 新桥初验 | 20:01:52 | CPU 0%、9–11 线程、仅 TIME_WAIT、共享 sidecar 已写 |
| 重启 dev-14 | 20:02:15 → 20:02:48 | **READY**；launcher **15772**、vite **32568**、CDP/API **23596**；attach 核 8256 / 桥 32028 |
| 60s 观察 | 20:02:48–20:04:40 | **storm=false**：CPU 0–7.8%、线程 10–21、**CLOSE_WAIT 0**、healthz 1–28ms、`/v1/agents` 2–44ms、dev14→8770 稳定 2 ESTABLISHED |

- **是否复现**：60s 内**未复现**。事故前 dev-14 electron 24060 曾有 232 FIN_WAIT2 + 4 EST；恢复后同 r9 代码稳定 2 EST（t=5 短暂 11）。
- **根因线索**：桥端 CLOSE_WAIT 全属 27100，客户端退出后仍残留 136 → **桥 handler 未在 peer FIN 后关闭 socket（服务端泄漏/忙死）**；guard 的 `skipped_occupied` 不杀“自有但占口”的 hung 桥 → 无法自愈。生产版 23333（4776）对 8770 **0 连接**，排除诱因。r9 renderer 启动风暴是**候选但未证实**（重启后未复现）。
- **恢复后 dev-14**：`/v1/agents` 401/403/200；eureka `agent_1793060750249_ow4i9gbg6` + `deepseek:deepseek-flash`；`/v1/models` 3 个；页面 `http://127.0.0.1:5187/#/agents`；`runtime_ports` pid=23596、source=lease；**r9 源哈希 11/11 匹配**。
- **bundle/timeOrigin（本次恢复跑）**：`prelive_gate_after_recovery_r9.json` → **observed / hmr=false / stable**；fingerprint **`75bd4eb25ea9a4e2f30d049e9f392a255c0f13786e9de19463f2584303758cae`**；timeOrigin `1793188945039.2` = `2026-10-28T20:02:25.039+08:00`。（与事故前 `d0bd480c…` 不同＝Vite dep cache/query 变化；源码哈希未变。）
- **证据**：`bridge8770_incident_r9.json`、`bridge8770_post_stop_r9.json`、`bridge8770_respawn_r9.json`、`bridge8770_recovery_r9.json`、`bridge8770_observation_r9.json`、`dev14_up_run_r9_recovery.json`、`prelive_gate_after_recovery_r9.json`、`bridge8770_recovery_r9.md`。
- **交 L2-LIVE**：**可以**（dev-14 保留运行；未跑 live/prompt）。L2-LIVE 首轮需同时监控 8770 healthz / CLOSE_WAIT / CPU；若复发，立即 `--stop` 并返回闸门包，不循环杀桥。建议另立缺陷：桥 handler CLOSE_WAIT 泄漏 + guard `skipped_occupied` 无法自愈。
- **后续（20:22）**：L2-LIVE V1 后桥 32028 在 0 客户端下 CPU 自旋（~90–99%），`bridge.log`≈699MB 持续输出 checkpoint/U1 行；已按人类指令**停止桥与 guard**（不重启），详见 **§十三**。L2-LIVE 中断、待独立诊断。

---

## 十三、共享桥 32028 CPU 自旋：停止与现场保留（2026-10-28 20:22–20:25）

> 触发：L2-LIVE V1 后，共享桥 **32028** 在 **0 客户端**下 CPU 自旋（~90–99%），healthz 200、CLOSE_WAIT≤2；
> `bridge.log`≈**699MB** 持续输出 checkpoint/U1 对账行；dev-14 已停。
> 指令：**停止桥与 guard** 阻止资源/日志增长并保留现场；**不重启**。

### 13.1 停前现场

| 项 | 实测 |
|---|---|
| 桥 32028 | python.exe；**CPU 96.8–98.8%**；**7 线程**；RSS **79.6MB**；StartTime 20:01:26；`u0_http_bridge` |
| guard 35144 | python.exe；CPU 0%；4 线程；RSS 13.0MB；StartTime 00:59:34；`u0_bridge_standalone` |
| 8770 | LISTEN owner **32028** |
| `/healthz` | **200**；`bridgeCounters`: accepted=544 / rejected=0 / queueDepth=0 / workerBusy=1 / sseClientChecks=14 / sseClientCheckSkipped=644 / keepaliveRequests=1809 / readCoalesceLeaders=216 |
| `bridge.log` | **699,475,144 B**，mtime 20:23:56；tail 特征 = checkpoint/U1 对账行（约每 11s） |
| tail 200 行 | **`test_reports/f27/r9/t3t5/bridge_spin_tail.txt`**（原样另存） |
| guard events | 最后 **20:01:27 respawn_ok pid=32028 / sidecar_ok**；其后无新事件；tail 50 行 → `bridge_guardian_events_spin_tail.txt` |
| 4096 / 23333 | **8256** opencode 健康；**4776** 生产版（未动） |
| dev-14 / baseline | 5187/9347/23347 FREE；5173/9333 FREE |

### 13.2 停止执行（单次、单 PID）

| # | 动作 | 结果 |
|---|---|---|
| 1 | 20:24:01 `kill(32028)`（不 `/T`、不按名） | dead（2s 后确认） |
| 2 | +0.4s `kill(35144)`（不 `/T`、不按名） | dead（2s 后确认） |
| 3 | 有界一次 respawn 扫描 | **未发现新 bridge/guard**；guard **未 respawn** |
| 4 | 5s / 10s 后复核 | 8770 **CLOSED**；`bridge.log` **零增长**；conhost 10276 随桥退出 |

> **器械误杀披露**：第 3 步扫描最初按 cmdline 子串匹配，误杀了**运行本停止脚本的 PowerShell 包装进程 15760**
>（其 cmdline 含脚本文本中的 `u0_http_bridge`/`u0_bridge_standalone` 字样）。它是**我们自己的辅助 shell**，
> 非 bridge/guard/产品/共享/基线进程；Python 停止脚本完整执行并写出证据。后续扫描已收紧为
> `name=python.exe` + `-m 模块0_核适配层.u0_http_bridge|u0_bridge_standalone`，复核为空。属本 WP 器械缺陷。

### 13.3 停后复核（20:25:00）

| 项 | 停后 |
|---|---|
| 32028 / 35144 | **dead / dead** |
| 8770 | **CLOSED / no owner** |
| 新 bridge/guard | **无**（收紧匹配扫描为空；guard 未 respawn） |
| `bridge.log` | **699,475,144 B，mtime 20:23:56，10s growth=0**（未删/未截断） |
| 系统 CPU | **36.2%**（由 54.5% 回落；剩余为其他宿主/MCP） |
| 4096 / 23333 | **8256 健康 / 4776 未动** |
| 5173/9333/5187/9347/23347 | **FREE** |
| avail | 8,512MB |

### 13.4 根因线索（只记录，不修复）

1. **0 客户端仍自旋** + counters 很低（accepted 544、queueDepth 0、workerBusy 1）⇒ 指向**后台线程/循环**
   （checkpoint/U1 对账或日志轮询），非请求负载。
2. `bridge.log` tail 只有 `checkpoint` / `U1 对账` / `锚点三方对账` 行，约每 11s 一批；699MB 历史累积。
3. guard 20:01:27 respawn_ok 后无事件；不监控 CPU 自旋；停止 guard 后**未再 respawn**。
4. 本次 CLOSE_WAIT≤2，与 19:35 的连接泄漏事故不同；更像是**桥内部循环**。
5. 未证实与 V1 写入的 checkpoint/U1 账本、或 699MB 日志滚动/handler 的关联 → 交独立诊断。

### 13.5 状态与交接

- **8770 桥 CLOSED、guard 35144 dead（未重启）**；核 4096（8256）保留健康；生产版 23333（4776）未动；
  baseline 与 dev-14 三口 FREE。
- **可以交给独立诊断**：桥/guard 已停、日志与现场冻结（699MB 原样 + tail 200 行）；无重启、无删除/截断、
  无 baseline/生产版触碰。
- **限制**：桥停 → 治理/历史/桥依赖链路离线；L2-LIVE **不可继续**，直到诊断与后续恢复。**不要自行重启**。

### 13.6 证据

`bridge8770_spin_pre_r9.json`、`bridge8770_spin_stop_r9.json`、`bridge8770_spin_post_r9.json`、
`bridge_spin_tail.txt`、`modules/模块0_核适配层/data/logs/bridge.log`（699,475,144 B，未删/未截断）、
`test_reports/bridge_guardian_events.log`、`bridge_guardian_events_spin_tail.txt`、`bridge8770_spin_stop_r9.md`。

