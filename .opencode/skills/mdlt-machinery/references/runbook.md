# MDLT Runbook v1.4.1
> K=37（冻结口径见 §主题映射；复算：python evidence/f41/runbook/coverage_mdlt_topics.py）
> **Manifest 落点**：实际 case 的 manifest 一律取 `references/manifests/<recipe_id>.md`（每 recipe 一份净 manifest 块；实况见 `references/manifests/` 目录）。下方 YAML 块**仅作模板示例**（`gov_skill_visibility`），**不再作为所有 recipe 的通用 manifest**——用它会令 `recipe_hit` 恒指向该 recipe。

```yaml
manifest:
  recipe_id: "gov_skill_visibility"
  version: "1.0.0"
  applies_to: "验证 agent 能否经真实 UI 注入拉起治理子代理，并在其会话内加载指定 skill（技能可见性 / 子代理能力面验收）"
  phases:
    P0:
      steps:
        - "目标身份三问：kernel_instance.json 的 pid/actualPort == LISTEN owner == bridge_instance.json.kernelBaseUrl 端口（B-101）"
        - "端口四源对账：runtime_ports_<tag>.json / 渲染层 apiServerActualPort / 主进程 getStatus.config.port / 实际 LISTEN owner（B-88）"
        - "GET /health 与 /v1/agents（带 x-api-key）；/api/health 404 属设计内，仅记录"
        - "读 settings.madokaEnabled 与 route；未开则真实 UI 点击 [data-madoka-switch] span[role=switch] 后回读"
        - "provider/model：apiKey present + eureka agent 存在 + agent.model 非空（B-103）；offset 新 userData 先 provider bootstrap（B-104）"
        - "输入口：可见 textarea>0、send enabled>0、无 error toast；记录 free_mb 与 probe_rss_mb"
        - "逐项 check 落 preflight.json；任一项不过即 BLOCKED 且不注入"
      evidence: ["preflight.json", "selfcheck.json", "cmd.json", "progress.txt", "resources.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.verdict == \"PASS\" 且 checks 中 target_identity / port_reconcile / agent_api / route_agents / provider_model_input / resource 六键全为 true"
        - "port_reconcile：runtime_ports_api == renderer_apiServerActualPort == main_getStatus_port == actual_listen_port 且 actual_listen_owners 非空"
        - "agent_api：/health.status == 200 且 /v1/agents.status == 200"
        - "route_agents：route.hash 包含 \"/agents\" 且 settings.madokaEnabled == true"
        - "provider_model_input：apiKey_present == true 且 len(eureka_agents) >= 1 且 all(a.model 非空) 且 textareas_visible > 0 且 send_buttons_enabled > 0 且 toast_error == []"
        - "resource：free_mb >= 6144 且 probe_rss_mb < 1024"
    P1:
      steps:
        - "bring_to_front 前置窗口；导航 #/agents 并清理 ant-modal 遮挡"
        - "UI 新建会话（『添加会话』）后定位可见输入框"
        - "原生 setter + input 事件写入含唯一 needle 的 prompt，派发 Enter；回读 textarea == prompt（F21-B-72）"
        - "每个 UI 动作后立即读回 DOM/store/DB；10s 内无预期变化记 step_timeout 并早停（B-86）"
        - "按窗口等待子会话：user<=15s / tool<=45s / assistant<=90s；stall 30s 零进展即 STALL（B-3）"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl"]
      pass_criteria:
        - "step inject：{found:true, readback:true}"
        - "step_timeout 计数 == 0"
        - "核 DB needle 命中的 user part 数 >= 1"
        - "progress.txt 行数 >= 3 且每行含时间戳与 elapsed"
    P2:
      steps:
        - "器械自检：观测动作发生性至少一类成立（注入回读 / DOM 锚点命中>0 / 核侧可检索 / 端口 owner 一致）"
        - "逐环记录：注入环 -> 委派环 -> 工具面环，各环 checks 值落盘"
        - "委派环：核 DB session.parent_id == 父会话；目标 subagent_type 各 >= 1"
        - "工具面环：子会话 part.data 中 tool==skill 且 state.input.name == 目标名 且 state.status == completed（B-107）"
        - "红对照：同 agent 传不存在 skill 名，期望 status==error 且文本含 not found"
        - "窗口化：未终态或无观测 -> UNDECIDABLE，不写产品红绿（B-89）"
        - "红先证两跑：RED 期望 AssertionError + GREEN 通过，落 red_first.json"
      evidence: ["result.json", "selfcheck.json", "red_first.json"]
      pass_criteria:
        - "selfcheck.json.ok == true 且观测动作发生性至少 1 类为 true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "注入环：checks.inject_readback == true 且 checks.kernel_user_needle == true"
        - "委派环：len(children) == 3 且 agent 集合 == {GN-004, Geass, Homura}"
        - "工具面环：三子会话 skill_name 与期望名逐字相等 且 status == \"completed\""
        - "红对照：control 结果 status == \"error\" 且该 skill 名不在 registry"
        - "red_first.json：RED 条数 >= 1 且每条 error_type == \"AssertionError\"；GREEN 条数 >= 1 且全 ok == true"
    P3:
      steps:
        - "三方对账：核 /health、Cherry 登记簿 agents.db sessions、会话环计数按同一口径比对"
        - "确认证据目录 run-scoped 唯一（<evidence-dir>/<case-id>/），同 run 内无覆盖"
        - "写代码级墙实际值：step/case/whole/stall/actual_elapsed/overrun/approved_exception"
        - "精确清理：按本实例 PID / 端口 owner 终止；不按名、不树杀他路、不碰共享核与桥（B-87）"
        - "落 orphans.json / resources.json 收尾读数并写回账本"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json：step_s <= 30 且 case_s <= 120 且 whole_s <= 300 且 stall_s == 30 且 actual_elapsed <= case_s（overrun==true 时 approved_exception 非空）"
        - "orphans.json.orphans == []"
        - "resources.json 末次读数：free_mb >= 6144 且 probe_rss_mb < 1024"
        - "phases.jsonl 含 P0/P1/P2/P3 四行且每行 t1 >= t0"
        - "清理后本实例端口 owner 为空 或 owner PID 属于本实例记录集"
  evidence:
    result.json: {phase: "P2", purpose: "脚本四值 verdict / reason / checks"}
    time_wall.json: {phase: "P3", purpose: "代码级墙实际值与超墙登记"}
    preflight.json: {phase: "P0", purpose: "前置门六项机判与 verdict"}
    cmd.json: {phase: "P0", purpose: "适配器实际命令与 rc（不作四值）"}
    stdout.log: {phase: "P1", purpose: "脚本标准输出"}
    stderr.log: {phase: "P1", purpose: "脚本错误输出"}
    progress.txt: {phase: "P1", purpose: "心跳与逐动作进度"}
    resources.json: {phase: "P3", purpose: "RSS / avail 读数序列"}
    orphans.json: {phase: "P3", purpose: "清理后孤儿清单"}
    phases.jsonl: {phase: "P3", purpose: "P0–P3 阶段账本（append-only）"}
    selfcheck.json: {phase: "P2", purpose: "器械自检（观测动作发生性）"}
    red_first.json: {phase: "P2", purpose: "红先证 RED / GREEN 两跑"}
```

> **模板示例结束**。其他 recipe 的净 manifest 见 `references/manifests/` 目录（每 recipe 一份；本模板等价于 `gov_skill_visibility.md`）。

## 通用约束

- **单写者**：本文件由 G-B lead 持有（WP-1.2 叶受委派执笔）；变更须 lead 发布新版本；run 期只读，执行者不得就地改判据。
- **预制件落点**：本文件（做法）／`references/recipes.yaml`（注册表）／`scripts/mdlt_lib.py`（`resolve_target_identity` / `bootstrap_provider` / `run_preflight`）／`tests/_harness/test_entry_adapter.py`（唯一入口）。
- **run 期只读**：`recipes.yaml` 与 `manifest_contract.md` 在 run 期只读；改判据必须出新版本。
- **证据 run-scoped 唯一**：一律 `<evidence-dir>/<case-id>/`；禁固定文件名跨 run 覆盖（B-105）。
- **唯一入口**：正式执行 / 复跑 / 取证经 `tests/_harness/test_entry_adapter.py`（B-95）；DUT 置于 case 树外 detached（B-109）。
- **同 run**：前置门与注入同一 run（B-108）；前置门不单独直跑当证据。
- **代码级墙（三层 + 资源）**：单案 ≤120s、整轮 ≤300s、单步 ≤30s、stall 30s；RSS <1GB、avail ≥6144MB；finally 精确清理（B-90 / B-1）。
- **锁预算**：CDP 锁等待 < 外层 deadline − 15s 前置开销（F18-B-5）。
- **委派**：测试委派契约必须带 `time_wall` 六项，缺字段即委派无效（B-92）。
- **漂移处置**：器械上游漂移 = 就地修器械 + 复跑，不转写产品红绿（B-100）。
- **内存纾困**：`avail<6144MB` 可调 WinMemoryCleaner（默认关闭、非阻断、退出码不可信）（B-110）。
- **禁令**：`needle>0` 判绿；核 API 直连当 MDLT（B-102）；`rc` 当四值（B-106）；固定长等待；按进程名 / 端口模糊杀；超时写成空值 / `False` / `PASS`。
- **工艺引用**：正文只以 `B-xxx` / `Fxx-B-xx` 引用手册，不复制条目正文；判定值语义见 `rules-MDLT.md`（本文件不重写）。

## 闸门默认（hard）

- **正式执行默认**：MDLT 正式执行一律经 `.opencode/skills/mdlt-machinery/scripts/mdlt_runner.py`（唯一正本；`evidence/f41/adoption/mdlt_runner.py` 为转发壳）（缺省 `--mdlt-gate hard`，并按 `--recipe` 自动解析 `--manifest references/manifests/<recipe_id>.md`）。此处只写指针，不复制运行器实现。
- **适配器裸调默认 `off`**：属 F41 兼容行为（等价旧路径），**不得作为正式证据链默认**；以裸调产物充当正式 MDLT 证据 = 无效。
- **显式降档**：确需 `off` / `warn` 时须显式 `--allow-gate-override <reason>`（运行器拒绝静默降档），并在案卷记明原因。
- 闸门只验结构（`manifest / recipe / phases / 唯一证据目录`）；`BLOCKED` 不是产品红绿（四值语义见 `rules-MDLT.md`）。

## 多实例与隔离档（加速手法）

> 命令与口径正本 = `.trae/documents/20261120_模块0_多开实例MDLT使用指南.md`；本节只给判据与闸门，不复制命令全文。

### 两档定义与判据

| 档 | `EUREKA_ISOLATION` | 隔离面 | 可否按实例归因 |
|---|---|---|---|
| `shared`（默认） | 不设 / `shared` | 仅 vite `5173+N` / CDP `9333+N` / api `23333+N` | **否**（核 23336 / 桥 8770 / HSG 8779 / truth DB **全机共享**） |
| `full` | `full` | 六口 + 每实例独立核/桥/HSG/DB（核 `23336+N`、桥 `8770+N`、HSG `8779+N`） | **是**（会话互不串） |

- **硬规则**：需要**按实例归因**（会话互不串、并行非劣配对测量）→ **必须 `full`**；`shared` 产物**不得**声称按实例归因。

### 选择决策

- 单实例验证 / 只并行开 UI / 渲染层冒烟 → `shared`（零额外 env）；并行配对测量 / 按实例对账 / 要「A 的会话不出现在 B」→ `full`。
- 混用：同一轮对比的两臂必须**同档**；`shared` 只可与他路 `shared` 共用共享面；不得用 `shared` + `full` 混批做按实例归因。

### 六口族与跨模式碰撞

- 六口 = `5173+N` / `9333+N` / `23333+N` / `23336+N` / `8770+N` / `8779+N`（CDP/api 实际口以投影为准，可 free_scan 顺延）。
- 选 `N` 前六口实测空闲；**跨模式**：他路 `shared` 的 api `23333+M` 可与 `full` 的核 `23336+N` 同口（`N = M+3`）→ 按**已知 offset 的 12 口**（六口 × 两档）全测。
- 领用 / 释放按 `OFFSET_REGISTRY.md` append；`EUREKA_INSTANCE_TAG` 必须等于 `dev-<N>`。

### 预算与台数

- `full` ≈3.7GB/台（dev 2.6 + 核 1.0 + 桥 0.06 + HSG 0.1）；`shared` 第二台起 ≈2.6GB/台（首台需自起共享面时按 3.7GB）。
- `台数 = floor((avail − 6144) / 单台预算)`；`avail ≥ 6144MB` 硬门；**串行启动**（单台启动峰值 ≈2.9GB），逐台 `--status` 就绪再起下一台。

### 寻址纪律

- 只读本实例 `runtime/runtime_ports_dev-N.json`（`ports.*`）与 `start_dev_state.json.hsg`；**禁连 baseline 5173 / 9333 / 23333**。
- `full` 核 = `23336+N`、桥 = `8770+N`；`shared` 的 `ports.kernel/bridge` 是共享面，**不属本实例**。

### 归因自检（硬闸门，`full` 必做）

1. A（`N`）`POST /session` 取会话 id；2. B（`N'`）`GET /session` 列表**不含**该 id。
- 含 ⇒ `full` 未生效 → **停手**：`BLOCKED(session_bleed)`，不得继续测量、不得当绿。

### 收尾与禁止项

- 带与启动相同的三 env 执行 `start_dev.py --stop --json`；共享面 owner 前后一致；本实例投影已删；`OFFSET_REGISTRY.md` 追加释放行（原行保留）；停后核对 23336 / 8770 / 8779 owner 未变。
- **禁止**：停生产 23336 / 8770 / 8779；按进程名 / 端口模糊杀；用 `shared` 产物冒充按实例归因；用 `--allow-no-provider` 实例作正式证据。

## P0 · preflight

### 通过条件

- manifest `phases.P0.pass_criteria` 全部成立；六项 check 名逐字为 `target_identity` / `port_reconcile` / `agent_api` / `route_agents` / `provider_model_input` / `resource`；前置门即第一步、先验配置后注入（B-85）。
- `target_identity`：被测核 pid / actualPort / listen owner / bridge kernelBaseUrl 端口四方一致（B-101）。
- `port_reconcile`：投影/驱动/owner 可得源等值且必需源 listen owner 非空；`runtime_ports*.json` 的 null 字段记 `source_missing`、**不单独判失配**（改用可得投影 + 驱动侧 `apiServerActualPort`/`getStatus` + LISTEN owner，仅**明确冲突**才 fail）（B-88）。
- `agent_api`：`/health`==200 且 `/v1/agents`==200；`/v1/agents` 必须带 `x-api-key`（驱动侧注入，lib 不读密钥文件）；401/403 → `BLOCKED(agent_api_unauthorized)`，key 不可得 → `BLOCKED(agent_api_key_missing)`；`/api/health` 404 不计失败。
- `route_agents`：`madokaEnabled==true` 且 route 含 `/agents`，均经真实 UI 动作取得。
- `provider_model_input`：**三级真绑定判定**（`detail.binding` 可机读）——L1 seed `userData/eureka_config_seed.json`（`seed_present` / `providers_count` / `provider_hit`）→ L2 运行期 `/v1/agents` 的 eureka `agent.model` 非空（`agent_model_bound` / `model_id`）→ L3 `probe`（缺省 `not_probed`）。`ok` **只由 `agent_model_bound` + 输入口决定**；provider 文件 `modelid` 仅作 `fallback_used` 标注，**不得据此判过**（B-103 升级）。
  - `blocked_code` 语义：`seed_missing`（无 seed 且未绑定）/ `provider_absent`（seed 无目标 provider）/ `agent_unbound`（有 provider 但 agent.model 空 = UI 弹「未绑定模型」）/ `probe_failed`（探活失败）；每项必附 `remediation`（一句可执行修复动作）。
  - 开跑前自检：`mdlt_lib.ensure_provider_binding(instance)`；runner 独立模式 `--ensure-binding --offset N [--binding-probe PATH]`（无需 `--script/--recipe`）→ 打印 JSON 并按 **exit 0=已绑定 / 2=未绑定(`blocked_code`) / 3=参数错** 退出；**ok 以 L2 运行期 `agent.model` 为准**（seed 已被首启消费但 L2 成立 → `action=bound_via_runtime`，不得报 `seed_missing`）。
- `resource`：`free_mb>=6144` 且 `probe_rss_mb<1024`。

### 失败分类

- 前置任一项不成立 → `BLOCKED(<reason>)`，不注入、不判产品红绿。
- 器械自身报错（连不上 CDP / prewarm 失败 / 读不到页面）→ `UNDECIDABLE`，先修器械。
- 前置全过但观测从未发生 → `UNDECIDABLE`（不得记 `PASS`）。
- 仅当前置通过且观测发生后才允许进入 P1；超时仍是 `UNDECIDABLE`，不是 `FAIL`。

### 产物路径

`preflight.json` / `selfcheck.json` / `cmd.json` / `progress.txt` / `resources.json` / `phases.jsonl`（相对 `<evidence-dir>/<case-id>/`）。

## P1 · drive

### 通过条件

- 注入步 `{found:true, readback:true}`；注入配方按 F21-B-72（bring_to_front → JS focus 回退 → 键盘注入 → 回读）。
- 每动作即刻读回（DOM/store/DB），`step_timeout` 计数 == 0（B-86）。
- 核 DB needle 命中 user part ≥1（硬终判不在 DOM）。
- 窗口内预期变化出现：user ≤15s / tool ≤45s / assistant ≤90s；30s 零进展判 STALL。
- 进度行持续输出（时间戳 + elapsed），无静默长跑。

### 失败分类

- 动作后 10s 无预期变化 → 记 `step_timeout` 并早停；结论按观测是否发生归 `FAIL` 或 `UNDECIDABLE`。
- 30s 无可观测进展 → 过程态 `STALL`，最终归 `UNDECIDABLE`（证据齐全时可按实际归 `FAIL`）。
- 注入未发生（readback==false）→ `UNDECIDABLE`（器械/输入面问题，不写产品红）。
- 目标回合存在但子会话缺失 → 留待 P2 判，不在 P1 直接下结论。

### 产物路径

`progress.txt` / `stdout.log` / `stderr.log` / `phases.jsonl`（相对 `<evidence-dir>/<case-id>/`）。

## P2 · judge

### 通过条件

- 器械自检成立：观测动作发生性 ≥1 类（注入回读 / DOM 锚点 / 核侧检索 / 进程 owner）（B-89）。
- 逐环全满足：注入环、委派环、工具面环，各环 checks 均为 true 或计数达标（B-107）。
- 工具面按核侧 `tool==skill` 的 `state.input.name` / `state.status` 判，不采信自述。
- 渲染正确性类：核 DB → store → DOM 三层断言全过，含顺序 / 完整性 / 无重复 / 尾部（F21-B-77）。
- 反事实判据先红后绿：`red_first.json` RED 抛 `AssertionError`、GREEN 通过，缺一不得判绿。
- 四值判定按 `rules-MDLT.md`；本条只给归值口径。

### 失败分类

- 观测未发生 / 器械自检不成立 → `UNDECIDABLE`。
- 器械自检成立且某环判据不满足 → `FAIL`（须带环名与实测值）。
- 前置已过但核心观测被窗口 / 虚拟化 / 未终态截断 → `UNDECIDABLE` 或 `NOT_RENDERED` 记录，不计缺陷。
- 适配器 `rc` 与脚本四值冲突 → 以 `result.json` 为准并并列记录（B-106）。
- 判据自指 / 无切割参数即通过 → 先红先证，禁止假绿（F21-B-84）。
- `needle>0`、UI 点选、核 API 旁证均不得作为本阶段绿证（B-86 / B-102）。

### 产物路径

`result.json` / `selfcheck.json` / `red_first.json`（相对 `<evidence-dir>/<case-id>/`）。

## P3 · closeout

### 通过条件

- 代码级墙实际值齐备且未超墙：`case_s<=120` / `whole_s<=300` / `stall_s==30` / `actual_elapsed<=case_s`；超墙必须有 `approved_exception` 与人类授权引用（B-87）。
- 三方对账完成：核 /health、Cherry 登记簿、会话环计数同口径一致或逐条归因。
- 证据目录 run-scoped 唯一，无跨 run 覆盖（B-105）。
- 精确清理完成：`orphans.json.orphans == []`；共享核 / 桥 / 他人实例 owner 前后不变（B-97）。
- `phases.jsonl` 四阶段齐且 `t1>=t0`；账本写回。

### 失败分类

- 超墙未获批 → 事件级 `P0` 事故：停手、落 partial、上报；不得改写成 `FAIL`。
- 清理后 owner 仍被本实例占用 → 器械未收口，该轮 `UNDECIDABLE`。
- 证据缺失（如无 `time_wall.json` / `red_first.json`）→ 不得 `PASS`。
- 对账差分无法归因 → `UNDECIDABLE`（禁止以自述或容差掩盖）。
- 迁移 / 失效条件变化（selectors / schema / 端口语义）→ 修器械后复跑，不翻转既有结论（B-99 / B-100）。

### 产物路径

`time_wall.json` / `orphans.json` / `resources.json` / `phases.jsonl` / `result.json`（相对 `<evidence-dir>/<case-id>/`）。

## 主题映射

- 冻结口径：取 `10_机器活测与对账手册.md` 条目级标题（行首 `### ` / `#### `），标题或正文命中冻结 token 集任一即计入分母——`MDLT` / `preflight` / `watchdog` / `stall` / `deadline` / `time_wall` / `机械活测` / `前置门` / `四值` / `时间墙`（ASCII 按词边界、大小写不敏感；中文按子串）。
- 冻结值 **K = 37**（2026-11-20 实测）；复算 = `python evidence/f41/runbook/coverage_mdlt_topics.py`；逐条机读映射见 `coverage.json`。
- 未映射项：**0**（目标即 0；若新增条目未映射，`coverage.json.unmapped[]` 必须逐条写理由）。
- 边界：`B-93`（测试缺陷五类）、`B-5`（探针复用）不含冻结 token，不计入 K，但仍按 ID 引用（P2 / 通用约束）。

| 主阶段 | 条目（逐条 ID） |
|---|---|
| P0 | `B-1` `B-7` `F18-B-5` `F21-B-37` `B-85` `B-88` `B-90` `B-92` `B-95` `B-96` `B-101` `B-102` `B-103` `B-104` `B-105` `B-108` `B-109` `B-110` |
| P1 | `B-3` `F21-B-72` `B-86` |
| P2 | `E52-6` `F16-E5-1` `F21-B-77` `F21-B-80` `F21-B-81` `F21-B-84` `B-89` `B-91` `B-106` `B-107` |
| P3 | `B-87` `B-94` `B-97` `B-98` `B-99` `B-100` |

- 通用类条目的主阶段记 P0（run 起点建墙 / 立规），正文阶段节内已标注其跨阶段适用（`B-1` / `B-92` / `B-95` / `B-96` / `B-102` / `B-110`）。

## 版本与变更

- **版本单点** = 本文件第一行 `# MDLT Runbook vX.Y.Z`；适配器 / 账本 / 覆盖率脚本一律读该行，不自带常量。
- **推进规则（细化）**：
  - `PATCH` = 文案 / 路径 / 指针修正，不改任何判据与义务；
  - `MINOR` = **新增强制性义务或失败码**（例：`x-api-key` 强制、`agent_api_unauthorized` / `agent_api_key_missing`）、新增 recipe、新增 manifest 落点；
  - `MAJOR` = **改动已有判据的阈值 / 语义**、阶段结构变更、四值归并规则变更（例：把 `source_missing` 从「容忍」改为「失配」）。
- **两套版本相互独立**：`runbook` 版本 = 操作正本修订号；`recipe` 的 `version` = 单条 recipe 契约版本（须与 `recipes.yaml` 及 `references/manifests/<recipe_id>.md` **逐字一致**）。**不要求** runbook 与 recipe 同主次版本，也不得为对齐而改任一侧。
- **单写者**：G-B lead；变更经 `.trae/documents/` 变更档 + `evidence/f41/lib/CHANGELOG.md` 留痕。
- **不为对齐而改判据**：一致性要求只约束版本与 id，不得为迁就注册表放宽 `pass_criteria`。

## 各 recipe 差异段

### render_correctness_three_layer（1.0.0）

- `applies_to`：以核真值为标准尺的会话渲染正确性（主会话视图 / 子会话下钻）。
- 差异仅在 P2：三层证据 = L0 核 sqlite（`ORDER BY rowid`，`data.time.completed` 存在且 `finish ∈ {stop,length,tool-calls,content-filter}`）/ L1 `window.store.getState()` / L2 DOM（`#messages` → `[id^="message-"]:not([id^="message-group-"])` → `.message-content-container > .block-wrapper`）。
- 六族断言 = A1 完整性 / A2 顺序 / A3 正确性 / A4 无重复 / A5 二重渲染 / A6 尾部阶段；FAIL 项须带差分归因（缺失层 = 核 / store / DOM）。
- 陷阱：`message-group-<askId>` 同以 `message-` 开头，必须过滤；ant-collapse 懒渲染、列表虚拟化按窗口化处理。
- 红先证 = C0 对照 PASS + R1~R5/R6b RED + R6a 对照 PASS + 真实 DOM 截断红证。
- 余三阶段与 `gov_skill_visibility` 共用（manifest 结构、P0 六项、P3 四件套）。

## TUI / 终端面活测手法（f42，2026-11-26 实践验证）

> 适用：被测对象为 Rust/终端 TUI（crossterm/ratatui）时的机器活测。来源 = f42 Phase1 `dev-11` 实跑（`evidence/f42/phase1/_LIVE/METHODS.md` + `RESULTS.md`）。本节**只收已实测可复算**的手法与陷阱；未验证项不写入。判据语义仍以 `rules-MDLT.md` 为准。

1. **ConPTY（pywinpty）驱动真控制台**：`winpty.PTY(cols, rows, backend=winpty.Backend.ConPTY)` 起被测 TUI，可读屏 + 注入按键 + 取 exit code。`windowsHide` / `CREATE_NO_WINDOW` / `DETACHED_PROCESS` 不能替代——它们不带真 console，crossterm `enable_raw_mode` 会报「句柄无效 (os error 6)」退出；无窗要求由 ConPTY 满足（不弹窗）。
2. **管道 stdin ⇒ 按设计 spawned 且 crossterm 会挂住，不是「启动失败」**：crossterm 0.29 直开 `CONIN$/CONOUT$`，`type nul | exe` 不报 raw 失败而是挂住；此类用例须内建超时 + 按 PID 精确杀。真正「无控制台」负向用 `DETACHED_PROCESS`（预期 raw 失败）。
3. **后端口证据优先用文件而非屏读**：子 TUI 设 `EUREKA_SURFACE_LISTEN_FILE`（app 写 `listen_addr`，轮询即得 `127.0.0.1:<ephemeral>`）与 `EUREKA_SURFACE_REJECT_FILE`（拒绝原因逐行落盘：unknown class / forbidden decision / reserved payload key）；两者比 strip 屏文更稳。
4. **`--surface-parent` 必须空格形态**：`--surface-parent <id>`（`SurfaceMode::detect` 只认精确 token）；`--surface-parent=<id>` 历史会误判 root（旧坑现已修为亦判 spawned，但登记/复算仍用空格形态对齐）。父地址存在才有后端口，可读 `surface.state.payload.{surface_mode,origin,cluster}`。
5. **OS 深链用 ShellExecute，不用 `cmd /c start`**：本环境 `cmd /c start "" "<url>"` 会 0 帧且挂起（不是产品失败，不作判据）；改用 `os.startfile(url)` / `rundll32 url.dll,FileProtocolHandler` / PowerShell `Start-Process <url>`。
6. **dev 多开深链：handler 必须带 `--user-data-dir=<实例 userData>`**：单实例锁按 userData 匹配，只传 env 不匹配锁；handler 缺 app 路径或 userData → OS 唤起不加入运行实例。判 BLOCKED/FAIL 前先读 `HKCU\Software\Classes\<scheme>\shell\open\command`。
7. **DOM 残留坑**：上一轮深链会把 IDE 面板留在打开态；断言必须用**新文件名**且 `pre=false → final=true`，不能把「已打开」当本次跳转证据。
8. **`/api/event` durable 回放 ⇒ 初始 transcript 可能非空**：断言用**增量**（新文本 / `lines` 增长 / 计数 +1），不要假设 `lines=0` 或首屏为空。
9. **树用例：先起 TUI 再建会话**（`session.created` 不回放历史）；父经桥 `POST /api/session`、子经核 `POST /session {parentID,...}`；判据用**数值** `surface.state.payload.cluster>=N`，不靠扁平 `cluster:N` 屏文（ratatui 差分重绘会把数字拆开）。
10. **器械自检模板**：注入类查桥侧 `POST /prompt` 200（session id 在 `data.id`）+ 屏含新文本；UI 类查屏锚点命中 / `lines=` 增长；进程类查 `PTY.pid` 与 owner 一致 + exit code；后端口类查 listen/reject 文件字节。
