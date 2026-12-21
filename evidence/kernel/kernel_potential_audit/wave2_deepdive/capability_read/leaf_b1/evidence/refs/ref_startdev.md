---
timestamp: "2026-11-17 08:52:24"
issue_id: "模块0-20261117-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/start_dev.py"
  - "d:/eureka_agent/test_reports/startup_prokaryon_default/test_start_dev_kernel_backend.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/contracts/provider_contract.json"
  - "d:/eureka_agent/STARTUP.md"
affected_modules: ["模块0"]
---

# 模块0 · start_dev 默认新核（prokaryon）与旧核参数开关

## 第一章：问题分析

### 1.1 问题现象

`start_dev.py`（946 行）当前在 shared 模式下经 `resolve_live_shared_kernel_port()`（L459-497）解析
openCode 共享核口（lease 唯一权威 → canonical 4096 单次探测 → absent），并注入
`EUREKA_KERNEL_PORT/BASE_URL`；`main()` 先 `probe_kernel_guard()` + `evaluate_kernel_startup()`
再起桥/起 dev。也就是说：**默认启动链仍指向旧核（opencode, 4096）**，新核
（`modules/模块i_EurekaProkaryon/session/server.py`，`GET /healthz` 200）需要人工另行拉起并手工
注入 env，且 `runtime_ports.ports.kernel` 在 prokaryon 后端下会被 electron 主进程写成 `null`
（`cherry-studio-v1.9/src/main/apiServer/portSpectrum.ts:740-771`：shared 的 kernel 只写 lease 投影，
lease 缺失 ⇒ null）。

### 1.2 影响范围

- 启动编排面（`start_dev.py`）：默认核后端选择、核口解析、guard/lease 探测、清场清单、env 注入。
- 新核进程生命周期（仅本脚本自起的 prokaryon 进程）。
- 诊断面：`runtime_ports_<tag>.json` 的 `ports.kernel` 与新增侧车 `prokaryon_kernel_<tag>.json`。
- 文档面：`STARTUP.md`（GBK 编码）启动命令与参数说明。

### 1.3 根因分析

1. 启动器只有旧核路径：shared 分支无条件走 lease/canonical，prokaryon 后端仅在
   `EUREKA_KERNEL_BACKEND=prokaryon` 且外部已注入 base 时才被动的「不覆盖」（L606-609），
   没有任何自起/复用/健康等待/provider 注入逻辑。
2. prokaryon 建会话要求 `model` 必填（dev-51 实证），而 cherry `createKernelSession` 不传 model
   ⇒ 必须注入 `EUREKA_KERNEL_DEFAULT_MODEL=deepseek:deepseek-flash`（`模块0_核适配层/u0_kernel_adapter.py`
   读取；仅 prokaryon 生效）。
3. prokaryon 分片模型 `aep/shard_worker.py::build_runner` 依赖
   `EUREKA_MODEL_RUNNER / EUREKA_PROVIDER_CONTRACT / EUREKA_MODEL_REF / F701_MODEL_STREAM` 与
   `DEEPSEEK_API_KEY`；`aep/pool.py::_worker_environment()` 以 `dict(os.environ)` 为基底
   ⇒ 只要注入到新核进程 env，分片自动继承。
4. `aep/pool.py::PoolConfig.from_env` 默认 `mode=adaptive / min=1 / max=8 / target=16 / avail_floor=6144`
   ⇒ 启动器**不得**注入 `AEP_MODE/AEP_TARGET/AEP_MIN/AEP_MAX` 等改变默认的变量（含继承污染）。

## 第二章：修复方案

### 2.1 方案描述

- 新增 `--kernel-backend {prokaryon,opencode}`（缺省 `prokaryon`）与别名 `--legacy-kernel`
  （等价 `--kernel-backend opencode`）。两者冲突（显式 prokaryon + legacy）→ fail-loud；
  未显式给 `--kernel-backend` 时 legacy 生效。
- prokaryon 路径（缺省）：
  - 核口 `EUREKA_PROKARYON_PORT` 优先，默认 `23336`，强校验 `1..65535`；
  - 口已健康（`GET /healthz` 200）⇒ 复用（`reused=true`，`owned=false`，记录实际 owner pid）；
  - 口空闲 ⇒ 本脚本 hidden 无窗自起 `session/server.py`（cwd=模块根，`--db <稳定 truth DB>`，
    stdout/stderr 合流落明确日志文件）；
  - 口被占但 `/healthz` 非 200 ⇒ fail-loud（不劫持/不复用）；
  - 注入 `EUREKA_KERNEL_BACKEND=prokaryon` / `BASE_URL` / `PORT` / `EUREKA_KERNEL_DEFAULT_MODEL`，
    以及 provider 契约相关 env（key 只从 `~/.config/opencode/opencode.json` 读取，**不落盘、不打印**）；
  - 跳过 lease/canonical/guard 探测；核口不进清场名单；正常退出不杀新核，仅失败路径按本次自起
    PID 精确清理（`taskkill /PID <pid> /T /F`）；
  - 有界等待 `/healthz` 200（整轮 ≤90s、单步 ≤30s、stall 30s 无进展早停）；
  - `runtime_ports.ports.kernel` 以合并写 + 原子替换刷新为实际新核口（失败 WARN 不阻断）。
- opencode 路径（`--kernel-backend opencode` / `--legacy-kernel`）：逐字保持现状语义
  （lease/canonical 4096、guard 探测/告警、`--require-kernel`、端口谱与清场清单、XDG/SI），
  并显式注入 `EUREKA_KERNEL_BACKEND=opencode` 以剔除上一次 prokaryon 继承值。

### 2.2 替代方案与否决理由

- 「让 cherry 写 runtime_ports.kernel=实际新核口」：需改 cherry 本体，超出本叶写面
  （§4.2.1 逐文件授权），否决。
- 「伪造 kernel lease（写 `kernel_instance.json`）」：lease 是旧核 guardian 的租约真相源，
  伪造会让旧核路径/guard 误判，属跨语义污染，否决。
- 「继续要求人工另起新核」：与人类指令「默认 prokaryon」直接冲突，否决。

### 2.3 风险评估

- 风险：新核自起失败（provider 契约/truth DB/端口）会阻塞 dev 启动。
  缓解：fail-loud + 明确错误 + 只清本次自起 PID；不复活已健康核。
- 风险：`runtime_ports.ports.kernel` 被 electron 覆盖回 null。
  缓解：在 dev/API 就绪后合并写刷新，并同步落侧车；失败仅 WARN（诊断面降级）。
- 风险：GBK 编码的 `STARTUP.md` 写坏。
  缓解：以 GBK 读写并逐字校验（改后自检解码 + 关键行检索）。

## 第三章：实现步骤

- [x] 1. `start_dev.py`：新增异常类型、常量、纯函数（后端解析 / 新核口解析 / provider 读取 /
  路径解析 / env 构造 / 端口合并写）。
- [x] 2. `start_dev.py`：`build_instance_env()` 扩展参数（`kernel_backend` / `prokaryon_port` /
  `prokaryon_env`），prokaryon 分支跳过 lease 解析并注入 env，opencode 分支逐字保持。
- [x] 3. `start_dev.py`：新增 `ensure_prokaryon_kernel()`（复用/自起/有界等待/失败精确清理/侧车）
  与 `refresh_runtime_ports_kernel()`。
- [x] 4. `start_dev.py::main()`：接入参数解析、后端分支、跳过 guard/lease、日志行、核口日志、
  runtime_ports 刷新。
- [x] 5. 新增 `modules/模块i_EurekaProkaryon/contracts/provider_contract.json`（base_url 同源配置，
  `api_key_env=DEEPSEEK_API_KEY`，仅映射 `deepseek-v4-flash -> deepseek-flash`）。
- [x] 6. 新增 `test_reports/startup_prokaryon_default/test_start_dev_kernel_backend.py`（纯函数单测，
  先红后绿）。
- [x] 7. 更新 `STARTUP.md`（实际编码为 **UTF-8**，见结果段偏差更正）。

## 第四章：预期效果

### 4.1 验证方式

- 通道 A（机械化）：`pytest test_reports/startup_prokaryon_default/test_start_dev_kernel_backend.py`，
  经 F40 唯一入口适配器执行，先红（AssertionError，功能缺失可归因）后绿；证据落
  `test_reports/startup_prokaryon_default/<stamp>/`。
- 通道 B（机械活测）：由独立冒烟叶执行（本叶不代跑 live dev），核对侧车
  `test_reports/logs/prokaryon_kernel_<tag>.json` 与 `runtime_ports.ports.kernel`。

### 4.2 回滚方案

回退 `start_dev.py` 与新增文件至改动前快照即可；旧核路径不受影响，可用
`python start_dev.py --legacy-kernel` 立即回到 4096 语义。

---

## 结果段（2026-11-17 实现与验证）

### 一、实际改动（文件 + 区段）

| 文件 | 区段 | 改动 |
|---|---|---|
| `start_dev.py` | 头部 docstring（L1-24） | 用法补 `--kernel-backend` / `--legacy-kernel`，prokaryon 默认落点说明 |
| `start_dev.py` | L62-107 | 新增 `KERNEL_BACKENDS` / `PROKARYON_*` 常量、AEP 覆盖键黑名单、`KernelArgError` / `ProviderConfigError` / `ProkaryonStartError` |
| `start_dev.py` | L261-351 | 新增 `refresh_runtime_ports_kernel()`（合并写 + 原子替换，只动 `ports.kernel/asOf`） |
| `start_dev.py` | L575-836 | 新增纯函数与核生命周期：`resolve_kernel_backend` / `resolve_prokaryon_port` / `read_provider_config` / `resolve_prokaryon_paths` / `build_prokaryon_kernel_env` / `prokaryon_health_ok` / `write_prokaryon_sidecar` / `_kill_pid_tree` / `_spawn_prokaryon_server` / `ensure_prokaryon_kernel` |
| `start_dev.py` | L881-964 | `build_instance_env()` 增加 `kernel_backend/prokaryon_port/prokaryon_env`；prokaryon 跳过 lease，opencode 逐字保持并显式 `EUREKA_KERNEL_BACKEND=opencode` |
| `start_dev.py` | L1067-1165 | `main()` 参数解析、后端前置（provider/契约/落点）、prokaryon 自起/复用、跳过 guard/lease、日志行 |
| `start_dev.py` | 清场段 / 就绪段 | 新核口不进清场名单；prokaryon 就绪日志；`runtime_ports.ports.kernel` 刷新 |
| `modules/模块i_EurekaProkaryon/contracts/provider_contract.json` | 新建 | `Cherry-deepseek` + `api_key_env=DEEPSEEK_API_KEY` + 仅 `deepseek-v4-flash -> deepseek-flash` |
| `test_reports/startup_prokaryon_default/test_start_dev_kernel_backend.py` | 新建 | 24 个纯函数单测（代码级 30s/120s 墙 + 资源断言） |
| `STARTUP.md` | §一 / §二 / §五 | prokaryon 默认说明、参数与前缀、落点/侧车/清场纪律、端口表 |

### 二、默认 / 旧核行为差异

| 维度 | 默认 `prokaryon` | `--kernel-backend opencode` / `--legacy-kernel` |
|---|---|---|
| 核口 | `EUREKA_PROKARYON_PORT` > **23336** | lease → canonical 4096（D15，逐字不变） |
| 核生命周期 | 已健康复用；空闲 hidden 自起；口占非健康 fail-loud | 只探测 guard/lease，不自起（D11=A） |
| guard/lease | **不调用** `probe_kernel_guard` / `evaluate_kernel_startup` / `resolve_live_shared_kernel_port` | 全量保留 |
| 健康判据 | `GET /healthz` 2xx（≤90s，stall 30s 早停） | `GET /api/health` 200（`_kernel_port_alive`） |
| 清场 | 核口不在名单；正常退出不杀核；失败仅清自起 PID | 核口不在名单（原语义） |
| 注入 | `EUREKA_KERNEL_BACKEND=prokaryon` + base/port + `EUREKA_KERNEL_DEFAULT_MODEL` + model runner/provider 契约/truth DB | 原端口谱 env；显式 `EUREKA_KERNEL_BACKEND=opencode` |
| runtime_ports | dev 就绪后刷新 `ports.kernel` 为实际口 | 保持 electron/lease 投影语义 |

### 三、纯函数接口签名（供冒烟叶 / 主线程核对）

```python
resolve_kernel_backend(explicit, legacy_flag) -> 'prokaryon' | 'opencode'   # 冲突/非法 → KernelArgError
resolve_prokaryon_port(env=None) -> int                                     # 1..65535，非法 → KernelArgError
read_provider_config(path=None) -> {'api_key': str, 'base_url': str}        # 错误 → ProviderConfigError（不含 key）
resolve_prokaryon_paths(tag, env=None) -> {truth_db, log_dir, log_path, sidecar_path, contract_path, model_ref}
build_prokaryon_kernel_env(base_env, port, truth_db, provider, contract_path, model_ref) -> dict
prokaryon_health_ok(port, timeout_s=3.0) -> bool
write_prokaryon_sidecar(path, payload) -> None
ensure_prokaryon_kernel(env, port, truth_db, log_path, sidecar_path, log_fn=None,
                        deadline_s=90.0, stall_s=30.0, poll_s=0.5, **injectable_deps) -> sidecar payload
refresh_runtime_ports_kernel(rp_path, kernel_port, log_fn=None) -> None
build_instance_env(self_iteration, kernel_backend='opencode', prokaryon_port=None, prokaryon_env=None)
```

### 四、provider key 读取方式（不泄露）

- 只从 `~/.config/opencode/opencode.json` 读 `provider.Cherry-deepseek.options.{apiKey,baseURL}`；
- key 仅写入子进程 env `DEEPSEEK_API_KEY`；日志/侧车/错误信息**不出现 key 明文**，
  只输出 `provider_credential_present=true|false`（单测用伪 key 断言错误串不含 key）。

### 五、新核侧车（冒烟叶核对 / 精确清理入口）

- 默认 tag = `dev-default`：`test_reports/logs/prokaryon_kernel_dev-default.json`
- 内核日志：`test_reports/logs/prokaryon_kernel_dev-default.log`
- 字段：`{pid, port, base_url, truth_db, log_path, owned, reused, startedAt}`
- 覆盖：`EUREKA_PROKARYON_LOG_DIR`（目录）/ `EUREKA_PROKARYON_SIDECAR`（侧车路径）
- 清理：`owned=true` 时只按该 `pid` 精确清理（`taskkill /PID <pid> /T /F`）；`reused=true` 绝不清场。

### 六、测试结果（通道 A，经 F40 唯一入口适配器）

| 轮次 | 证据目录 | 适配器状态 | 结果 |
|---|---|---|---|
| RED（实现前） | `test_reports/startup_prokaryon_default/20261117_0858_red/01_python` | FAIL（rc=1） | 24 failed，全部 `AssertionError: start_dev.<fn> 未实现`（可归因缺功能） |
| GREEN（中间轮） | `test_reports/startup_prokaryon_default/20261117_0905_green/01_python` | PASS（rc=0） | `24 passed in 0.35s` |
| GREEN（最终代码） | `test_reports/startup_prokaryon_default/20261117_0918_green_final/01_python` | PASS（rc=0） | `24 passed in 0.34s`（含共享桥目标核一致性守卫） |

- 墙：case 120s / whole 300s（委派 `time_wall` 授权，`--approved-overrun --approval-ref`）/ step 30s / stall 30s；
  实测 `wall_actual` = 1.14s（red）/ 1.569s（green final），`wall_violation=false`。
- 资源：用例 autouse 夹具断言 `avail≥6144MB`、本进程 `RSS<1GB`（实测 avail≈13.6GB）。
- 证据五件：适配器 `result.json`/`time_wall.json`/`preflight.json`/`cmd.json`/`stdout.log`/`stderr.log`/
  `progress.txt`/`resources.json`/`orphans.json` + 本批补 `red_first.json`/`selfcheck.json`/`defects.json`。
- 器械自检：`selfcheck.json`（collected=24 / executed=24）；判据两跑具区分力（D-T1 未命中）。
- 额外诊断（非证据）：`--kernel-backend prokaryon --legacy-kernel` → rc=2；`EUREKA_PROKARYON_PORT=0` → rc=2；
  provider 契约经 `ModelRunner.from_provider_contract` 解析为 `provider=Cherry-deepseek / model=deepseek-flash /
  base=https://api.deepseek.com/v1`。
- **live 证据（通道 B，独立冒烟叶经 F40 唯一入口）**：证据根 `test_reports/startup_prokaryon_default/20261117_091113/`；
  适配器 `setup` PASS **16.633s** / `probe` PASS **34.203s**；整轮 **50.877s**；`wall_violation=false`；
  探针 `probe/result.json` `verdict=PASS`（7 环全 PASS，明细见 §八）。
  **DUT RSS 口径**：DUT（start_dev + electron，实测 ~2992.5MB）按 **AGENTS §4.16「适用范围：被测对象（DUT）的场景工作负载不在资源护栏限内」**
  前置 detached 于适配器 case 树之外；case 树 RSS 仅 38–61MB，故 1024MB 门自然通过，**未提高任何上限**
  （工艺沉淀 = 手册 B-109）。

### 七、偏差与更正（证据勘察优先于预设）

1. **`STARTUP.md` 实为 UTF-8（不是 GBK）**：按 UTF-8 严格解码成功（17407 chars / 294 lines）、按 GBK 解码失败。
   本轮按真实编码（UTF-8）读写并自检（改后 339 lines、`\ufffd`=0、`23336`×4 / `prokaryon`×12），避免按 GBK 写坏。
2. **electron 侧 `runtime_ports.ports.kernel` 在 prokaryon 下确证为 `null`**：`portSpectrum.ts:740-771`
   的 shared kernel 只投影 lease；故在本脚本内新增合并写刷新（未改 cherry）。
3. **`bridge_guardian.py` 位于工程根**（非 `modules/模块0_核适配层/`）：`make_spawn_fn(cmd, cwd, env=env)`
   透传 env，桥子进程继承 `EUREKA_KERNEL_BACKEND/BASE_URL`（未改桥文件）。
4. **新增 fail-closed 守卫（prokaryon + attach 既有共享桥）**：若 8770 已有健康桥但 sidecar
   `kernelBaseUrl` 与本实例 prokaryon base 不一致（例如桥仍指向旧核 4096），attach 会让 dev 的核调用
   落到错误核 ⇒ 启动器 fail-loud（不劫持他人桥；指引先停桥或改用 `--legacy-kernel`）。该守卫在主流程
   （非纯函数），本批无单测覆盖，已在 `defects.json` 的 residual 登记，待 live 冒烟/后续通道 A 补测。

### 八、未闭合项 / live 冒烟闭合说明

**live 冒烟：已 PASS**（独立冒烟叶经 F40 唯一入口适配器，证据根
`test_reports/startup_prokaryon_default/20261117_091113/`）。
**本任务范围内 live 已 PASS；全局闭合由人类 / GN-004 承接，本档不宣称全局闭合。**

- 适配器 `summary`：`setup` PASS **16.633s** / `probe` PASS **34.203s**；整轮 **50.877s**；
  `wall_violation=false`（未超墙）。
- 探针 `probe/result.json`：`verdict=PASS`，7 环全 PASS：
  - **a** 新核 `GET /healthz` 200；`pool.mode=adaptive`、`initial_n=7`、
    `last_action=scale_down(7→1)`、`capacity=16`、`max_shards=8`（AEP adaptive 资源门确实工作）；
  - **b** 侧车 `test_reports/logs/prokaryon_kernel_dev-59.json`：port=**23336** / owned=**true** /
    pid=**29052** / truth_db=`modules/模块i_EurekaProkaryon/data/truth_eureka.db`；
  - **c** `test_reports/runtime_ports_dev-59.json`：`ports.kernel=23336`
    （vite 5232 / cdp 9392 / api 23392 / bridge 8770）；
  - **d** 桥双源 `kernelBaseUrl` 均 `http://127.0.0.1:23336`；
    `kernel_backend={backend:prokaryon, source:explicit, strict:true, default_model:deepseek:deepseek-flash}`；
  - **e** dev 三端口 5232/9392/23392 全 LISTENING；
  - **f** 4096 全程 **8 次采样全 FREE**（未回落旧核）；
  - **g** `key_leak=false`（13 文件 / 107,579 字节）。
- 清理：`taskkill /PID 29052 /T /F` + `/PID 33508 /T /F`（精确 PID，未按名/未按端口）；
  5232/9392/23392/23336/8770 全 FREE、4096 仍 FREE、23333 未触碰、`residue=[]`。

**残余（保留，需后续处置/裁决）**：

1. `--kernel-backend prokaryon` + 既有 **legacy 共享桥**（sidecar `kernelBaseUrl` ≠ 本实例 prokaryon base）时
   fail-loud 属**设计**（不劫持他人桥）——需人类在「桥端口分离 / 停旧桥 / 用 `--legacy-kernel`」中裁决。
2. 后续 fail-loud 路径（如上述桥不匹配）**不会清理**本次自起的新核（仅**核启动失败**路径按 PID 清理）；
   需人工按侧车 `pid` 精确清理（正常退出保留核为设计语义）。
3. 共享桥目标核一致性守卫仍**无单测覆盖**（位于 `main()` 主流程、非纯函数），待后续通道 A 补测。
4. `EUREKA_TRUTH_DB` 默认落模块 `data/`（全实例共享）；多实例并行时若同端口冲突会先撞口（fail-loud），
   如需 per-instance truth DB 可经 env 覆盖（未在本批改变默认）。

### 九、经验教训

- 前置事实（编码/路径）必须实证：`STARTUP.md`「GBK」与 `bridge_guardian` 路径两处预设均被现场证据推翻，
  按实际事实执行才避免写坏文档 / 找错文件。
- 「诊断面投影」不能当权威：`runtime_ports.kernel` 在 prokaryon 下天然为 null，启动器需显式刷新，
  否则冒烟/消费方会把「看不到核口」误读为「核未起」。
- 纯函数化（口解析 / provider 读取 / env 构造 / 端口合并写 / 核生命周期注入依赖）使 24 条用例可在
  0.4s 内完成先红后绿，且不 spawn 进程/不联网，符合通道 A 的「最低层钉一次」纪律。

### 十、补充修复：治理 subagent 在 prokaryon 下缺省 model 注入（2026-11-17）

**现象**：dev-58（prokaryon 23336）下治理链拉起 subagent 时，核返回
`400 EUREKA_BAD_REQUEST "model 缺失或类型错"（details.field=model）`。

**根因（file:line）**：

- `modules/模块0_核适配层/u0_kernel_adapter.py:1828-1833`（改前）：`spawn_subagent()` 仅在
  `config["model"]` 非空（str→`{"id":…}` / dict→原样）时放 `payload["model"]`；治理 spawn 配置不带 model。
- `modules/模块0_核适配层/u0_governance_consumer.py:1169-1180`（`_spawn_geass`；`_spawn_homura` /
  `_spawn_gn004` 同构）：只传 `{"id": <族名>}`，注释明说「不显式传 model」。
- prokaryon `session/execution.py create_session` 要求 `model` 必填（provider/model_id）。

**修复（最小语义，file:line）**：`u0_kernel_adapter.py:1834-1845` 新增
`elif _is_strict_backend():` 分支——`config["model"]` 缺失/空/非法类型时取既有
`_default_kernel_model()`（L225-240，读 `EUREKA_KERNEL_DEFAULT_MODEL`）：
非 None → `payload["model"] = {"provider":…, "model_id":…}`，并打一条 `logger.debug`
（仅 `backend/model_injected/model` 字段，不含 key）；None → **不注入**（保留核 400 透传，不伪造）。
显式 model（str/dict）优先且逐字不变；opencode 路径逐字不变；未改请求路径/错误工厂/
`AgentHandle` 语义/`governance_consumer` spawn 配置；未新增 env 名。

**红绿证据（经 F40 唯一入口适配器）**：

- RED：`test_reports/startup_prokaryon_default/20261117_0930/geass_model_fix/red/01_python`
  → adapter FAIL（rc=1）；`13 collected, 2 failed, 11 passed`；失败断言原文
  `AssertionError: prokaryon 缺省 model 时应注入 …；实际 payload={'agent': 'Geass'}`（缺 model，
  归因 = 改前仅透传 agent；非测试自身缺陷）。
- GREEN：`.../geass_model_fix/green/01_python` → PASS（rc=0）；`13 passed in 1.85s`；
  wall_actual=3.099s（<120s）、`wall_violation=false`。
- 回归无损（同批经 F40）：`.../geass_model_fix/regression/01_python` →
  `test_u0_spawn_default_model.py` + `test_u0_kernel_backend_r13_5.py` 合计 **35 passed**，PASS（rc=0，26.25s）。
- payload 实际形态：
  - prokaryon 缺省 → `{"agent":"Geass","model":{"provider":"deepseek","model_id":"deepseek-flash"}}`
  - prokaryon 无默认 env → `{"agent":"Geass"}`（不伪造）
  - opencode（缺省/显式）→ `{"agent":"GN-004"}`（不注入）
  - 显式 str → `{"agent":"Geass","model":{"id":"a/b"}}`；显式 dict 原样透传。

**桥精确重启记录（旧 → 新；证据 `test_reports/startup_prokaryon_default/20261117_0930/bridge_restart/`）**：

- 旧桥 pid **30180**（sidecar pid 同步）；其子进程 = `[34720 conhost, 23180 b7_worker, 33784 conhost]`
  ⇒ 有子进程 → **不用 /T**，只 `taskkill /PID 30180 /F`（09:54:14，rc=0）。
- 时间线：09:54:16 owner=None → 09:54:20 supervisor `probe_miss=1` → 09:54:27 `probe_miss=2` →
  09:54:37 本叶 stall(20s) 触发**手动兜底**（detached/hidden）→ **新桥 pid 35696**（09:54:37.48）→
  09:54:38 `/healthz` 200 + sidecar pid 同步 + `kernelBaseUrl=http://127.0.0.1:23336` →
  09:54:38 supervisor `lock_confirm_healthy reason=watch pid=35696`（**收养**手动桥，未产生第二桥）。
- 旧 b7_worker 23180 随父进程退出（无孤儿，`orphanCleanup=[]`）；新 b7_worker 26796（09:54:38）。
- 结构证据（「已加载修复」）：新桥 createTime **09:54:37.48 > u0_kernel_adapter.py mtime 09:52:48.96**；
  同一解释器 `D:\miniconda3\python.exe -m 模块0_核适配层.u0_http_bridge`；`/healthz` 返回
  `kernel_backend={backend:prokaryon, source:explicit, strict:true, state:up, default_model:deepseek:deepseek-flash}`、
  `kernelChannel=up`、`kernelBaseUrl=http://127.0.0.1:23336`（`post_verify.json`）。
- dev-58 栈完整：start_dev **27208** / 新核 **29576@23336** / vite **20952@5231** / electron
  **7436@9391+23391**；8770 owner=**35696**；**4096 FREE**；**23333 未触碰**。

**残余**：

- 无 `EUREKA_KERNEL_DEFAULT_MODEL` 时仍透传核 400（设计：不伪造）；功能级 E2E 由主线程重提契约验证。
- supervisor 自身重起延迟 ≈21s（probe 3s × miss 3）> 本轮 stall 20s ⇒ 本次由**手动兜底先行、supervisor 收养**；
  属调度时序（最终单实例健康），非缺陷。
- 本叶未创建任何 Geass/治理会话做探针（功能级 E2E 归主线程）。
- 偏差记录：任务书假设「桥是单进程」——实测旧桥 30180 **有** `b7_worker`(23180) 子进程 ⇒ 按指令
  **不用 /T**，只 `taskkill /PID 30180 /F`；旧子进程随父退出（`orphanCleanup=[]`），无孤儿。

**工艺阅读记录（本轮两次；时间 + 行号 + 结论）**：

- **第一次（09:51–09:52）**：手册 L1582-1752（§B-85~B-94）、L1894-1968（§B-101~B-108）；
  `AGENTS.md` §4.13（MDLT v2 前置门/四值/代码级时间墙/唯一入口）、§4.16（资源护栏/DUT 例外/≤5min）。
  结论：本叶采用通道 A 单测 + 运维式桥重启；测试一律经 F40；红先证 + 证据五件齐备。
- **第二次（09:57，实现与桥重启后复核）**：手册 L1649-1752（B-90 三层墙 / B-91 stall·三值·资源 /
  B-92 委派 `time_wall` / B-93 D-T1~D-T5 / B-94 证据五件）、L1941-1968（B-106 adapter rc 不转写产品红 /
  B-108 同 run）；`AGENTS.md` §4.13 v46/v47 与 §4.16。结论：证据五件已落、实测墙 3.099s/26.25s 未超、
  桥重启按 PID 精确清理、adapter FAIL 仅指 RED 功能性缺失而非产品红。

### 十一、补充修复：prokaryon parentID 兼容（Cherry session id 不发）（2026-11-17）

**现象**：治理 subagent 派发越过 model 400 后，prokaryon 仍 400 `parentID 格式非法`。
实测（bridge log 10:15:05）：`POST http://127.0.0.1:23336/session` → **400**，
`details.field=parentID`，`session_id=ses_k5333rlxrnkcrmjb2y3f664b`；`GN-004 启动失败`。
另：retry1（10:09:36 批准）在 10:14:07 桥重起时被标 `recovery_required` + `execution_failed`（重起语义）。

**根因（file:line）**：

- `modules/模块0_核适配层/u0_kernel_adapter.py:1846-1848`（改前）：`parent_id = config.get("parentID")`
  只要非空 str 就 `payload["parentID"] = parent_id`。
- `modules/模块0_核适配层/u0_governance_consumer.py:1169-1180`（`_spawn_geass`；`_spawn_homura` /
  `_spawn_gn004` 同构）：把 governance event 的 **Cherry session id（`session_...`）** 作为 parentID 传入。
- prokaryon 契约：`modules/模块i_EurekaProkaryon/session/execution.py:319-329` 校验
  `SESSION_RE`，其定义在 `session/ids.py:9` = **`^ses_[a-z0-9]{20,32}$`**（仅小写+数字）。
  ⇒ 不仅 `session_` 非法，**旧 opencode 式 `ses_`（含大写，如 `ses_e18fd0690ffeS4ELh6us3M0Qsk`）同样非法**
  （本轮 live 实测推翻「`ses_` 前缀即合法」的初始假设）。

**修复（最小语义，file:line）**：`u0_kernel_adapter.py:1846-1867` parentID 分支：

- `_is_strict_backend()`（prokaryon）且 parentID **不满足契约形状**（`ses_` + 20–32 位 `[a-z0-9]`）
  → **不发送** parentID；记 `logger.debug`（仅 `backend/parent_omitted=true/parent_prefix`，不含完整 id、不含 key）。
- prokaryon 且合法 kernel id → 原样发送。
- opencode → **逐字保留现状**（任何非空 str 都发送，不裁剪）；非 str / 空 → 不发。
- 未改请求路径/错误工厂/`AgentHandle`；未改 `_spawn_geass` 的 Cherry 归属与事件
  （本地 `registerChildSession` 仍按 Cherry parent 锚定）。
- **residual**：prokaryon 侧该治理子会话暂为根（内核树少一层）；Cherry 左栏归属不受影响。

**红绿证据（F40 唯一入口）**：

- RED-1（`session_...` 应省略）`…/20261117_1012/parentid_fix/red/01_python`：21 collected，**2 failed / 19 passed**；
  断言原文 `AssertionError: prokaryon 下 Cherry session id（session_...）不得作为 parentID 发送；
  实际 payload={'agent': 'Geass', 'parentID': 'session_abc123'}`。
- GREEN-1 `…/parentid_fix/green/01_python`：`21 passed`（rc=0）。
- **RED-2（契约形状：旧式 `ses_` 大写 id 应省略）** `…/parentid_fix/red2/01_python`：22 collected，**1 failed / 21 passed**；
  断言原文 `AssertionError: … 实际 payload={'agent': 'Geass', 'parentID': 'ses_e18fd0690ffeS4ELh6us3M0Qsk'}`。
- GREEN-2（最终代码）`…/parentid_fix/green2/01_python`：**22 passed in 1.81s**（rc=0）。
- 回归 `…/parentid_fix/regression2/01_python`：`test_u0_spawn_parentid_compat.py`（22）+
  `test_u0_spawn_default_model.py`（13）+ `test_u0_kernel_backend_r13_5.py`（22）= **57 passed**（26.27s）。

**桥精确重启（严格 supervisor-only；两次；无手动兜底）**：

1. **30492 → 6740**（generation 2，`reason=watch`）：10:13:41 `taskkill /PID 30492 /F`（未 /T）+
   子 `b7_worker` PID 35436 精确 /F（rc=128，已随父退出）；10:13:45 probe_miss#1 → 10:13:52 #2 →
   10:14:05 sidecar_stale_cleared → 10:14:07 respawn_ok（probe 0.507s）；**27.24s**；`/healthz` 200 +
   sidecar 6740 + kernelBaseUrl 23336。证据 `…/bridge_restart/restart.json`。
2. **6740 → 29648**（generation 3，`reason=watch`，加载契约形状修复）：10:17:15 probe_miss#1 → 10:17:22 #2 →
   10:17:35 sidecar_stale_cleared → 10:17:37 respawn_ok（probe 0.509s）；**26.30s**；same 判据 PASS。
   证据 `…/bridge_restart2/restart.json`。两轮均未手动起桥（adapter PASS，case 墙 120s 未超）。

**ledger 探针**（`…/ledger_probe/ledger_probe.json`、`…/ledger_probe2/ledger_probe.json`）：

- 探针 1（`startup-prokaryon-default-20261117-retry2`，10:15:05）：dev-58 账本新增
  `accepted → question_asked → human_approved`；**全局账本 mtime/size 不变**（2199359B / 07:44:41）。
  该轮 dispatch 因当时 parentID 判定过宽 **400 失败**（见上「现象」，已由 RED-2/修复修正）。
- 探针 2（`startup-prokaryon-default-20261117-retry2-fix`，10:17:51，修复后）：
  `accepted(10:17:51.616) → question_asked → human_approved → dispatch_started(10:17:51.687) →
  execution_started(10:17:51.709)`；bridge log：`POST /session` **201 Created**，
  child `ses_af65eb4tlexf5kwobc235x6z`，`prompt_async` 204，`GN-004 已启动…model=默认`；
  **全局账本仍不变**（2199359B / 07:44:41）⇒ ledger 归属 = dev-58 实证。
- 说明：探针 2 的 GN-004 独立验证随后 **`execution_succeeded`（10:18:06.005）** —— 端到端 live 成功
  （model 缺省注入 + parentID 省略双修复同时生效）；探针 1 的 retry2 在桥重起时被标
  `recovery_required`(10:17:37) + `execution_failed`(10:17:37)（重起语义，见残余）。

**dev-58 栈完整性（PERSIST，未清理）**：start_dev **27368** / 新核 **13040@23336** /
vite **26288@5231** / electron **29228@9391+23391** / 桥 **29648@8770**；**4096 FREE**；
**23333 未触碰**；`/healthz` 200（kernelChannel=up、kernel backend=prokaryon、b7 running）。

**残余**：

- prokaryon 侧治理子会话暂为根（内核树少一层；Cherry 左栏归属仍由本地 registry 承担）。
- 桥重起会把 in-flight 提交标 `recovery_required` + `execution_failed`（retry1 实证）——如需严格不丢，
  应等 in-flight 终态再重起（运维口径，非本修复范围）。
- 契约 retry3 由主线程提交；本叶未提交/批准任何契约。

**工艺阅读记录（本轮两次）**：

- **第一次（10:11–10:12，实现前）**：手册 L1582-1622（B-85~B-89）、L1894-1968（B-101~B-108）；
  `AGENTS.md` §4.13/§4.16。结论：通道 A 单测 + F40；桥重起按 supervisor-only；ledger 探针须对照全局账本。
- **第二次（10:18，重启与探针后）**：手册 L1649-1752（B-90/91/92/93/94）、L1941-1968（B-106/B-108）；
  `AGENTS.md` §4.13 v46/v47、§4.16。结论：证据五件齐、三次 adapter 运行墙未超（3.1s/3.1s/26.3s）、
  rc→FAIL 仅指 RED 功能缺失；supervisor 重起窗口（≈26s）由 90s/60s 判据覆盖。

---

## 三段交接

### (1) 工程过程

1. 强制加载 `G0-zero-mask-meta-discipline-ritual` / `popper-sword` / `popper-sword-coding`；
   两次阅读手册 §B-85~B-94、§B-101~§B-108 与 AGENTS §4.13/§4.16（第一次 08:5x 全段通读；
   第二次在实现后复核 stall/四值/证据五件/唯一入口纪律）。
2. 取证：`start_dev.py`、prokaryon `server.py`/`http_api.py`/`pool.py`/`shard_worker.py`、
   `u0_kernel_adapter.py`、`portSpectrum.ts`、`bridge_guardian.py`、`runtime_ports.py`、provider 配置（只读布尔）。
3. 写变更档 → 写测试（RED 24 failed）→ 实现 → GREEN（24 passed）→ 更新 `STARTUP.md` 与本档。

### (2) 交接状态

- 本叶实现：**已闭合**（纯函数/单测/文档/契约/env 注入）。
- live 冒烟：**已 PASS**（独立冒烟叶经 F40 唯一入口；证据根 `test_reports/startup_prokaryon_default/20261117_091113/`）。
- 全局闭合：**未宣称为全局闭合**——本任务范围内 live 已 PASS，全局闭合由人类 / GN-004 承接。

### (3) 最终结果

- 通道 A：24/24 GREEN（RED→GREEN 两跑证据落 `test_reports/startup_prokaryon_default/{20261117_0858_red,20261117_0905_green}`）。
- 通道 B：live 冒烟 PASS（`20261117_091113`；setup 16.633s / probe 34.203s / 整轮 50.877s / `wall_violation=false`；
  7 环 a~g 全 PASS；DUT RSS ~2992.5MB 按 §4.16 DUT 例外移出 case 树，case 树 38–61MB 过门）。
- 默认 `python start_dev.py` = prokaryon（23336 自起/复用）；`--legacy-kernel` = 旧核 4096 逐字语义。
- 变更档 / STARTUP / provider 契约 / 测试 / 侧车落点均已就位；残余见 §八（桥不匹配裁决 / fail-loud 不清核 / 守卫无单测）。

---

## 强制阅读记录（两次，显式）

- **第一次**（2026-11-17 08:5x，实现前）：`10_机器活测与对账手册.md` 行 1560-1966 全段（B-85~B-94、B-95~B-99、
  B-100、B-101~B-108）；`AGENTS.md` §4.13（MDLT v2 前置门/回读/止损/四值/代码级时间墙/唯一入口）、
  §4.16（资源护栏/单次 ≤5min/代码级墙）。用途：确定本叶只用通道 A（纯函数单测）、不代跑 live；
  识别 `time_wall` 五要素与 F40 唯一入口。
- **第二次**（2026-11-17 09:0x，实现与 GREEN 后复核）：重读 B-90（三层墙）、B-91（stall/三值/资源断言）、
  B-92（委派 `time_wall`）、B-93（D-T1~D-T5）、B-94（证据五件）、B-95/B-96/B-106（唯一入口/六值/rc 映射）、
  B-108（同 run）；`AGENTS.md` §4.13 v46/v47（模型 ID 纪律、适配器证据契约、清理边界）与 §4.16（≤5min/资源门）。
  用途：核对证据五件齐全、adapter rc→FAIL 不转写产品红；当时绿证标注「未含 live」，后续由独立冒烟叶
  经同一唯一入口补 PASS（证据根 `20261117_091113`），已回填 §六/§八/三段交接（不再写成「未含 live」）。

