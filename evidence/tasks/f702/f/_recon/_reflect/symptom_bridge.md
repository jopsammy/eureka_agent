# symptom_bridge — 「桥永不在线」默认启动路径根因调查（只读）

> 调查者：叶（桥启动路径调查叶）· 2026-11-28
> 约束：只读诊断；未起 dev / 未改产品代码 / 未动 public、.eureka、四锚、全局 ledger。
> 唯一写文件 = 本文件；离线只读探针脚本落在系统临时目录（不落仓）。
> 判定值口径：`PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE`（不压扁）。本报告为诊断，不下产品红绿。

---

## 〇、一句话根因（DECIDED）

`start_dev` 的**默认**桥路径把本实例 env 交给 `u0_bridge_standalone`，而 `sanitize_launcher_env` **把两个账本键（`EUREKA_SUBMISSION_LEDGER_PATH` / `EUREKA_LEDGER_PATH`）连同 `EUREKA_INSTANCE_TAG` 一起剥掉、却没有注入任何替代落点**；桥子进程于是回落到**全局** `modules/模块3_控制面闸门/data/submission_events.jsonl`，而该全局账本在 2026-11-27 00:45:54 起带有**同一 submission 的重复 `sequence=6`**（`recovery_required` + `execution_succeeded` 双写），当日旧版严格加载器在 `_apply` 抛 `SubmissionStoreError` → 异常穿透 `run_bridge` → 桥进程退出 → `/healthz` 永不就绪 → `bridge_healthz_timeout`。`EUREKA_LEGACY_BRIDGE_GUARD=1` 之所以能绕：它走栈内 `SharedBridgeSupervisor`，桥继承**完整实例 env**（含 per-instance 账本），因此既不读全局坏账本、也恢复了实例隔离。

**关键修正（对 FACE_E_SUMMARY 的精确化）**：坏账本不是「序列断（gap）」而是「**重复 seq（duplicate sequence）**」——该 submission 共 7 条事件，第 6 条 seq 出现两次（L4279 `recovery_required` @00:45:54；L4303 `execution_succeeded` @00:52:13）。严格加载器按**文件顺序**回放时在第二条 seq=6 处判定 `expected 7 observed 6`。

---

## 一、默认路径 vs LEGACY_GUARD 路径差异表（每行 file:line + 行为）

| # | 环节 | 默认（standalone-attach） | LEGACY_GUARD（栈内 supervisor） | 证据 |
|---|---|---|---|---|
| 1 | 分支选择 | `start_dev.py:4199-4200` 读 `--legacy-bridge-guard`/env；否 → `start_dev.py:4204-4240` | `start_dev.py:4241-4280` | `start_dev.py:4197-4280` |
| 2 | 实例 env 构造 | `build_instance_env` 对 offset≠0 注入 `EUREKA_LEDGER_PATH` / `EUREKA_SUBMISSION_LEDGER_PATH` / `EUREKA_INSTANCE_TAG`（`start_dev.py:2396-2404`），随后 `os.environ.update(env)`（`start_dev.py:4066`） | 同左（env 已含 per-instance 账本） | `start_dev.py:2387-2404, 4066` |
| 3 | 拉起入口 | `ensure_bridge_standalone(env,…)`（`start_dev.py:2210`）→ `ubridge.launch_detached(... env_extra={KERNEL_BACKEND, KERNEL_BASE_URL})`（`start_dev.py:2221-2231`） | 直接 `bridge_guardian.make_spawn_fn(cmd=[python,-m,u0_http_bridge], env=env)`（`start_dev.py:4268-4274`） | 同左 |
| 4 | env 消毒 | `launch_detached` → `sanitize_launcher_env(os.environ)`（`u0_bridge_standalone.py:495`）；`INSTANCE_ENV_KEYS`（`u0_bridge_standalone.py:98-118`）逐键 `pop`（`:346-347`）；只保留 `EUREKA_KERNEL_BACKEND`/`EUREKA_KERNEL_BASE_URL`（`:92-95,344,348`） | 无消毒（`env=env` 原样） | `u0_bridge_standalone.py:337-351` |
| 5 | guard→桥 env | `run_guard` 再走 `sanitize_bridge_env(os.environ, port)`（`:1324`），**只回注** sidecar（`:1336-1337`）、log_dir（`:1338-1339`）、kernel 寻址（`:1326-1334`）；**账本键不回注** | 无二次消毒 | `u0_bridge_standalone.py:1300-1345` |
| 6 | 桥的 submission 账本落点 | 回落 `os.environ.get("EUREKA_SUBMISSION_LEDGER_PATH") or <模块3>/data/submission_events.jsonl`（`submission_store.py:23-25`）→ **全局** | per-instance（如 `test_reports/instances/dev-17/submission_events.jsonl`） | 离线探针实测（§三.4） |
| 7 | 桥的 U1 事件账本落点 | `EUREKA_LEDGER_PATH` 被剥 → 全局 events（实测回放 10235 / 10323 条） | per-instance（实测回放 0 条） | `instances/dev-17/bridge_stderr.log` 三段启动日志 |
| 8 | 桥进程归属 | sidecar 写入 `instanceTag=dev-default`、`spectrumOffset=0`、`runtimePortsFile=""`（`instances/dev-82/bridge/bridge_instance.json`） | `instanceTag=dev-17` 等正确值 | 同左（11-27 23:30 dev-82） |
| 9 | 失败语义 | 桥死 → guard `spawn_failed` → `start_dev` 30s 后 `bridge_healthz_timeout` fail-loud（**不回落**） | 桥死 → supervisor 互斥重起（继承实例 env） | `start_dev.py:2246-2255`；`instances/dev-17/logs/bridge_standalone_stdout.log` |
| 10 | 隔离语义（full） | 破坏：full 隔离实例的桥仍读写全局账本 | 保持：每实例账本 | `EUREKA_ISOLATION=full`（`start_dev.py:2303-2308`）与默认分支无联动 |

> 注：`kernel_guardian.py:145-174` 有一份同源 `INSTANCE_ENV_KEYS`（也含两个账本键），用于核子进程 env 消毒；核不 import `submission_store`（全仓仅 `u0_governance_consumer` 使用），故此处无同型故障，但属**同源清单双份**、改一处易漏改另一处。

---

## 二、崩溃链（剥离 env → 默认路径 → 全局坏账本 → 崩点）

```
[start_dev dev-17, EUREKA_ISOLATION=full, offset=17]
  build_instance_env: EUREKA_SUBMISSION_LEDGER_PATH=...\instances\dev-17\submission_events.jsonl   (start_dev.py:2401)
  os.environ.update(env)                                                                          (start_dev.py:4066)
  bridge_mode=shared 且非 legacy → ensure_bridge_standalone(env,...)                              (start_dev.py:4210)
    launch_detached → sanitize_launcher_env(os.environ)                                           (u0_bridge_standalone.py:495)
        pop EUREKA_SUBMISSION_LEDGER_PATH / EUREKA_LEDGER_PATH / EUREKA_INSTANCE_TAG ...          (:346-347)
        （无任何账本替代注入口）
    guard 进程以消毒后 env 启动；run_guard → sanitize_bridge_env(os.environ, 8787)                (:1324)
        回注 sidecar/log_dir/kernel，账本仍缺失                                                    (:1336-1339)
    make_spawn_fn(env=child_env) → python -m 模块0_核适配层.u0_http_bridge                       (:1343-1345)
      [桥子进程]
      u0_http_bridge.main → run_bridge → governance_settle_recovery()                            (u0_http_bridge.py:9761/9962)
        u0_governance_consumer.settle_recovery_required_submissions → _submission_store()
          SubmissionStore()  # events_path=None → 全局 submission_events.jsonl                    (submission_store.py:23-25,82)
            _load() → strict 旧路径 → 按文件顺序 _apply
              L4303 seq=6 但 version=6 ⇒ seq != version+1
              raise SubmissionStoreError("事件序列不连续: gn004-prokaryon-lease-heartbeat-20261127-01")  (submission_store.py:520-522 现文；旧文 :254/:293)
      ⇒ 异常穿透 run_bridge ⇒ 进程退出（exit 非 0）
    guard supervisor.spawn_initial() = spawn_failed ⇒ "桥首启失败（spawn_failed）——fail-loud 退出"
  start_dev 30s 轮询 /healthz 无应答 ⇒ reason=bridge_healthz_timeout ⇒ state.fail ⇒ return 1
```

**实测时间线（dev-17，2026-11-27）**：
- 12:19:49 boot#1 → 12:20:14 guard 拉起(guardPid=20960) → 12:20:39 guard `spawn_failed` → 12:20:45 `bridge_healthz_timeout`。
- 12:21:32 boot#2 → 12:21:58 guard 拉起 → 12:22:28 `bridge_healthz_timeout`。
- 12:24:08 boot#3 **带 legacy guard** → 12:24:29 `bridge-guard=legacy-stack` → 12:24:43 `respawn_ok` / sidecar 就绪 → 后续 `bridge /healthz 就绪`。

桥 stderr 原文（boot#1/#2 各一份完整 traceback）：
```
File "...\u0_http_bridge.py", line 9761, in run_bridge
    settled = governance_settle_recovery()
File "...\u0_governance_consumer.py", line 1642, in settle_recovery_required_submissions
    store = _submission_store()
File "...\submission_store.py", line 254, in _load
    self._apply(json.loads(line))
File "...\submission_store.py", line 293, in _apply
    raise SubmissionStoreError("事件序列不连续: %s" ...)
模块3_控制面闸门.submission_store.SubmissionStoreError: 事件序列不连续: gn004-prokaryon-lease-heartbeat-20261127-01
```
> 该 traceback 的行号（`_submission_store`@1615、`_load`@254、`_apply`@293）与**当日 18:01 前**的代码版本一致；当前文件已改为 fail-soft/tolerant（见 §四.3）。

**坏账本证据（只读复算）**：
- 快照 `modules/模块3_控制面闸门/data/submission_events.jsonl.bak_20261127_pre_repair`：4334 行 / 971 submissions，**唯一**缺陷 = `gn004-prokaryon-lease-heartbeat-20261127-01` 的 `seq=6` 出现两次（L4279 `recovery_required` @00:45:54、L4303 `execution_succeeded` @00:52:13）；seq 真缺口 0、坏 JSON 0。
- 快照 `..._post_repair`（4333 行）：只删除了 L4279 的 `recovery_required`，保留 `execution_succeeded`（7G-1 人工修复，2026-11-27 17:58:24）。
- 当前账本 `submission_events.jsonl`：4382 行 / 987 submissions，0 重复 seq / 0 缺口（已净）。

---

## 三、「设计合理 / 缺陷在哪」判定

### 3.1 剥离 INSTANCE_ENV_KEYS 本身 = 合理设计（DECIDED）

目标（`u0_bridge_standalone.py:14-28` 模块 docstring）是「桥脱离任一 start_dev 栈独立看护」：从某实例 shell 拉起时，不能把该实例的偏移族带进共享桥。剥离本身正确，且 `sanitize_launcher_env` 的注释明确只保留核目标键。

### 3.2 缺陷 = 「剥了却没有替代来源」（DECIDED）

判据是「同一消毒函数里，**哪些实例键有回注、哪些没有**」：

| 实例键 | 剥离处 | 是否有回注 | 回注处 |
|---|---|---|---|
| `EUREKA_BRIDGE_SIDECAR_PATH` | `:346-347` | ✅ | `:1336-1337`（`--sidecar`） |
| `EUREKA_BRIDGE_LOG_DIR` | `:346-347` | ✅ | `:1338-1339`（`--log-dir`） |
| `EUREKA_BRIDGE_STDERR_PATH` | `:346-347` | ✅ | `stderr_target`（`--stderr`，`:1340`） |
| `EUREKA_BRIDGE_GUARDIAN_EVENTS` | `:346-347` | ✅ | `resolve_events_path`（`--events`，`:1341`） |
| `EUREKA_KERNEL_BACKEND/BASE_URL` | 保留清单 | ✅ | `:344/348` + `--env`（`start_dev.py:2221-2224`） |
| **`EUREKA_SUBMISSION_LEDGER_PATH`** | `:346-347` | ❌ **无** | — |
| **`EUREKA_LEDGER_PATH`** | `:346-347` | ❌ **无** | — |
| **`EUREKA_INSTANCE_TAG`** | `:346-347` | ❌ **无** | — |

即：sidecar / 日志 / 事件 / 核寻址都「剥后注入」，唯独两个账本与实例名「剥后放空」→ 桥按模块级缺省回落。

### 3.3 这一缺陷有两层后果（DECIDED）

1. **可用性耦联（当天致命）**：全局账本一坏，所有默认路径的桥启动即死。桥是核心会话/SSE 的唯一通路，把「治理账本健康」耦合进「桥可用」= 单点放大（违反 F42 7G-2 判据「核心会话/SSE 应照常」）。
2. **隔离泄漏（长期静默）**：`EUREKA_ISOLATION=full` 的实例本该「own kernel/bridge/hsg/truth DB」，但默认路径下其桥仍读写**全局** submission/U1 账本。实证：boot#1/#2 回放 10235 条全局 U1 事件、legacy boot 回放 0 条；`dev-82` 桥 sidecar 自称 `instanceTag=dev-default / spectrumOffset=0`。

### 3.4 更深的根因：全局账本**跨进程并发写**无锁（DECIDED，修 D3 未修 D2）

重复 seq 不是随机损坏，是**两个写入者各自持有独立内存投影**对同一文件做 read-modify-write：
- `SubmissionStore._lock = threading.RLock()`（`submission_store.py:85`）——**仅进程内**；
- 全文件无 `fcntl`/`msvcrt`/文件锁（全模块 grep 无命中）；
- 多个桥进程（dev-default 8770 + 被剥 env 的 offset/full 桥）各自 `SubmissionStore()` 独立加载 → 各自算 `sequence = version+1` → 向同一 append-only 文件写同 seq。

duplicate 的两条事件（`recovery_required` expected_version=5 @00:45:54 与 `execution_succeeded` @00:52:13）正符合「两个进程/两个重启窗口各自 version=5」的双写形态。F42 修复文档也点名「两个写入者（两个桥进程/重启窗口）」，但其修复只让**读**变 tolerant（`_load_tolerant`），明确把 `_append` 的并发碰撞列为「会碰撞但不会再崩」的**已知残余**——即 D2 未修。

> 结论：D1（env 剥而无替代）是**触发器**，D2（跨进程无锁）是**坏账本成因**，D3（严格加载 + fail-fast）是**放大器**。7G-2 只修了 D3。

---

## 四、单测为什么「假绿」（具体测试 + mock 了什么）

| 测试 | 断言了什么 | 为什么抓不到 |
|---|---|---|
| `modules/模块0_核适配层/test_u0_bridge_standalone.py:105-148`（S1 `test_s1_strips_instance_family_and_forces_shared_addressing`） | 构造 base env 含 `EUREKA_SUBMISSION_LEDGER_PATH="C:/x/subs.jsonl"`（L119），然后 **`for key in INSTANCE_ENV_KEYS: self.assertNotIn(key, env)`（L130-133）** | **把缺陷断言成期望行为**：要求「被剥掉」即为绿；从未断言「桥最终解析到哪个账本」，也无「必须回注独立路径」的反向断言。 |
| 同文件 S1 `test_s1_extra_reinject_allowed...`（L150-164） | `extra` 可回注 `EUREKA_LEDGER_PATH`（L155/162） | 证明「回注通道存在」，却**不要求生产路径使用它**；生产 `env_extra` 只传 kernel 两键（`start_dev.py:2221-2224`）。 |
| 同文件 S5（L360-385，真实 guard + 真实桥） | 拉起真 guard，但**显式** `--env EUREKA_LEDGER_PATH=<tmp>`、`--env EUREKA_SUBMISSION_LEDGER_PATH=<tmp>/subs.jsonl`（L380-381） | 测试自己把账本指到临时干净文件 → **生产默认回落（无 --env）从未被覆盖**；桥永远读不到全局账本。 |
| `test_u0_bridge_standalone_detach.py:14-17`（L5 判据） | docstring 明写「剔 INSTANCE_ENV_KEYS；保留 KERNEL_BACKEND/BASE_URL」；实现 L5 用例同样只验剔除 | 判据本身不含「账本落点解析」维度；且全部 spawn 用 `_Recorder`/`popen_factory`（L69-87、L108-120）**假的 Popen**，从不启动真桥。 |
| `tests/test_start_dev_guardian_ensure.py:124-149`（`TestEnsureBridgeStandalone`） | 两个用例均 `mock.patch.object(ubridge,'launch_detached',...)`，且传入 env 只有 `{'EUREKA_KERNEL_BACKEND': ...}`（L133/146） | 只验「already_running / timeout」两条控制流；**种子 env 里根本没有账本键**，也不检查下游账本。 |
| `modules/模块3_控制面闸门/test_submission_store_robustness.py:82-110`（7G-2 随修新增） | 直接构造 duplicate-seq fixture：`strict=True` 抛错（RED）、默认 tolerant 折叠为 `execution_succeeded@v6`（GREEN） | 覆盖的是 **D3**（store 层容错），与 launcher env 组合**无关**；不启动桥、不涉全局账本、不涉 D1/D2。 |

**假绿机制一句话**：三层测试各验一段，但「**生产 env 组合下桥解析到哪个账本**」这一交叉命题无人认领——S1 把剥离当正确、S5 用 `--env` 把账本替换掉、ensure 测试只 mock 控制流、robustness 测试只测 store 自身。

---

## 五、LEGACY_GUARD 使用频次量化

> 方法：`Select-String` 直扫 `test_reports/**/start_dev*.log*`（**非 rg**）区分两种标记——`bridge-guard=standalone-attach`（默认路径）vs `bridge-guard=legacy-stack`（回退）。注意：默认分支日志里**也含**「回退开关 …EUREKA_LEGACY_BRIDGE_GUARD=1」字样（`start_dev.py:4208-4209`），故不能用裸字符串计数。

### 5.1 启动日志层

| 指标 | 数值 |
|---|---|
| `start_dev*.log*` 文件数 | 39 |
| 含桥启动分支行的文件数 | 25 |
| **legacy-stack 启动行** | **19**（分布 14 个文件） |
| standalone-attach 启动行 | 277（其中 dev-70.log + .log.1 占 156 行，是重启/attach 反复，非独立验证） |
| 剔除 dev-70 后的 standalone-attach 行 | 121 |

**19 条 legacy-stack 全部落在 2026-11-27（00:57:35 → 17:49:55）**，最早一条 00:57 恰在坏账本事件 00:45:54 之后 11 分钟；11-27 之前无任何 legacy-stack 记录。

### 5.2 实例登记簿层（`test_reports/instances/OFFSET_REGISTRY.md`）

| 指标 | 数值 |
|---|---|
| 登记簿总行 | 817 |
| 行内**显式**出现 `EUREKA_LEGACY_BRIDGE_GUARD` | 7（其中 6 行为「使用/回退」，1 行 `dev-82` 明确「未设，走 standalone-attach」） |
| 含 legacy-guard / legacy-stack 措辞的行 | 16 |
| 含 standalone 措辞的行 | 6 |

代表性登记（原文摘）：
- L745 dev-15：`residual: global submission ledger gap (isolated via EUREKA_SUBMISSION_LEDGER_PATH)` —— 最早把账本缺陷识别为**残留**。
- L770 dev-18：`（EUREKA_LEGACY_BRIDGE_GUARD=1，wave-2 已知的 ledger 损坏继续…未修…）`。
- L764/L766/L775/L783/L789/L793/L797/L802/L804：dev-23/24/25/56/62/63/68/76/80 均标 `legacy-guard bridge` 或 `dedicated immutable bridge (legacy-bridge-guard fallback)`。
- L812 dev-82：`EUREKA_LEGACY_BRIDGE_GUARD 未设（走 standalone-attach）` + 通道 B `PASS`。

### 5.3 口径结论（DECIDED，含一条重要反转）

- **不是**「默认路径几乎从不被验证」：11-21 ~ 11-26 的 dev-11/13/30/64/90/92/96 等大量启动走的就是 standalone-attach，且当时全局账本干净 → 默认路径能用（**缺陷潜伏**）。
- **而是**「默认路径对全局账本零容错」：11-27 00:45 坏账本出现后，默认路径**当日 100% 失败**（dev-16/17/18/21/23/24/25/56/62/63/68/76/80 逐一回退），于是人工改为全量带 guard。
- **dev-82 是修复后的唯一默认路径成功样本**，但成立条件是**双前置**：(a) 17:58 人工删掉 L4279 修好全局账本；(b) 18:01 落地 7G-2 fail-soft。二者缺一即不可复现。
- 待核（UNDECIDABLE 子点）：dev-82 桥自己的账本落点无直接日志（`instances/dev-82/bridge_stderr.log` 停留在 11-21、`bridge/` 下无 stderr）——只能由 §三.1 的 env 解析实测 + 该窗口无治理写（全局账本末条停在 22:59）推断「仍指全局」，无直证。

---

## 六、离线只读复算证据（不启动桥、不触碰账本写入）

探针（临时目录 `C:\Users\jopsa\AppData\Local\Temp\opencode\probe_ledger_default.py`，只 import 常量、不 open 账本）：
```
[parent] per-instance submission ledger = D:\eureka_agent\test_reports\instances\dev-82\submission_events.jsonl
[parent] key still in sanitized launcher env?  False
[child] resolved default submission ledger = D:\eureka_agent\modules\模块3_控制面闸门\data\submission_events.jsonl
```
即：`sanitize_launcher_env` 后子进程解析出的 submission 账本 = **全局路径**（决定性的 D1 直证）。
另：只读解析 pre_repair 快照得到「1 处 duplicate seq、0 gap」（见 §二）。

---

## 七、修复方向建议（只给方向，不实施）

1. **补回注（D1，最小改动面）**：`ensure_bridge_standalone` 在 `env_extra` 里按隔离语义注入账本落点，或让 `sanitize_launcher_env`/`sanitize_bridge_env` 对两个账本键「剥后必注」——与 sidecar/log_dir 的既有回注纪律一致。
   - `EUREKA_ISOLATION=full` / self-iteration / 独占桥口：注 **per-instance** 账本。
   - 共享桥（base 口多开）：注**显式共享账本**并文档化其「共享作用域」语义，禁止依赖模块级全局缺省（缺省即隐式共享，是事故温床）。
2. **断耦联（D3 收尾）**：即使账本不可用，桥 `/healthz` 应照常 200 + `governance.degraded=true`（7G-2 已做读侧 fail-soft，需补「启动期不因治理账本失败而影响桥就绪」的显式判据）。
3. **治根（D2）**：`SubmissionStore` 增**跨进程写锁**（Windows `msvcrt.locking`/`portalocker` 或专门 lock 文件）或收敛为**单写者**（只允许一个桥/一个守护做治理写，其余只读）；否则 duplicate seq 会持续产生（现在只是不再崩）。
4. **落点自检（防回归的硬闸门）**：guard 拉起桥后，读 `/healthz.governance.eventsPath` 与「期望账本」比对，不等即 fail-loud——这是能直接抓住本类缺陷的探针，比单测断言强。
5. **测试反转（补假绿）**：
   - 把 S1 的 `assertNotIn(EUREKA_SUBMISSION_LEDGER_PATH)` 改为「剥离后必须有替代解析 = 期望账本」；
   - 新增 start_dev 接缝集成测：只传生产 `env_extra`（kernel 两键），断言桥 healthz.governance.eventsPath == 实例账本；
   - 新增 red-first：全局账本坏（duplicate seq）时**桥仍就绪**且 governance.degraded（D3 回归）+「隔离实例绝不写全局账本」（D1 回归）。
6. **隐患登记**：`kernel_guardian.py:145` 与 `u0_bridge_standalone.py:98` 双份同源清单应抽单点，防未来「改一漏一」。

---

## 八、是否需要补 live

**建议：需要，但只需极小、串行、可撤销的一次「落点自检探针」，不需要跑 dev。**

理由：
- 静态已能 DECIDED 的：D1 的存在（env 解析实测）、D3 的历史崩点（traceback + 账本快照）、频次（日志/登记簿）。
- 仍 UNDECIDABLE 的：**修复后**（7G-2 + 手工修账本）默认路径下桥的真实 `healthz.governance.eventsPath` 与 `degraded` 状态——dev-82 无该桥自身日志，无法直证。
- 探针最小形态（≤30s，不启 vite/electron，RSS 极小，不触碰共享核）：起 `u0_bridge_standalone` 于**临时口 + 临时账本**，用**生产 env_extra（仅 kernel 两键）**，父进程 env 带 per-instance 账本键；就绪后 `GET /healthz` 读 `governance.eventsPath` 是否 == 全局默认、`degraded` 是否 true。**须由中层串行排期**（口/offset 登记），且**不得**让探针在全局账本旁的 repair log 上留写（或显式只读断言）。
- 不建议让本叶现在起 dev 复现「默认路径崩」：崩点已被 7G-2 消除，复现需人为回滚代码或注入坏账本，属产品面/沙箱面工作，且会动全局账本（只读约束外）。

---

## 九、三段交接

- **(1) 工程过程**：读 `start_dev.py` 桥分支（4197-4280）/`ensure_bridge_standalone`（2202-2255）/`build_instance_env`（2387-2404,4066）/`u0_bridge_standalone.py` 消毒链（98-159,337-351,495,1300-1345）/`submission_store.py`（23-25,82,85,282-290,452-482,520-527）/`u0_governance_consumer.py`（1633-1687）→ 读 dev-17 三段 boot 日志 + 桥 stderr traceback → 只读解析 pre/post_repair 账本快照定位 duplicate seq → 读 7G-2 变更档确认「修了 D3、留了 D2」→ 读 S1/S5/detach/ensure/robustness 测试定位假绿 → `Select-String` 量化 39 个 start_dev 日志 + 817 行登记簿 → 离线探针复算 sanitized env 的账本解析。
- **(2) 交接状态**：本叶闭合 = 诊断报告落盘（本文件）；**未闭合项**：① dev-82 桥自身账本落点的直证（UNDECIDABLE，需 §八 探针）；② D1/D2 修复（产品面，属中层下一轮，本叶不实施）；③ `kernel_guardian` 双份清单的抽取（登记项，未处理）。
- **(3) 最终结果**：一句话根因 + 10 行差异表 + 崩溃链 + D1/D2/D3 分解 + 5 条假绿机制 + 频次量化（19 legacy 启动行全在 11-27；登记簿 6 用 1 明示不用）+ 6 条修复方向 + live 建议；证据均可只读复算（路径见各节）。**不做产品红绿判定；不越级宣称闭合。**
