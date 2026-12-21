# RESULT — MDLT RUN_20261116T080226Z (dev-58)

## 0. 一句话结论

**BLOCKED(model_unavailable)**：dev-58 已就绪（5231/9391/23391 + 真实 UI + 桥/核健康），但真实 UI 的模型选择器**没有 `deepseek-flash`**（只有 `deepseek-v4-flash` / `deepseek-v4-pro`）；按授权「不得用 `deepseek-v4-flash` 冒充」，**未注入**。另：offset 58 实例为他支线（gn004_semantics）在用（co-tenant），本 run 仅串行借用、未改动其任何状态。

## 1. 四值判据

| 项 | 值 |
|---|---|
| verdict | **BLOCKED** |
| blocked_code | `model_unavailable` |
| 不是产品红/绿 | 本 run 未对产品行为作任何 PASS/FAIL 判定 |
| 器械自检 | PASS（`evidence/gate_redfirst.json`.selfcheck 5/5） |
| 红先证 | PASS（同上 .red 3/3 均 `AssertionError(expected)`） |
| 时间墙 | case 60/90s、stall 30s、适配器 watchdog；实际各 case ≤4.7s；无超墙 |
| 清理 | 未起 dev / 未起核 / 未起桥 / 未起浏览器进程残留（适配器 orphans=[]）；仅只读 CDP attach |

## 2. 逐环结果

| 环 | 目标 | 实际 | 判定 |
|---|---|---|---|
| 启动 | `start_dev.py --no-kill` + offset 58 | 实例已于 15:35 存在（同 offset 端口/标签/lease 一致），未新起（避免双 dev；avail 门 + co-tenancy） | REUSE OK |
| 端口 | 5231 / 9391 / 23391 | LISTEN owner 12740 / 22388 / 22388；runtime_ports 与 renderer/getStatus 三源一致 | PASS |
| CDP | 9391 | `json/version` OK（Chrome/146, Electron 41.2.1）；页面 `#/agents` 可 attach | PASS |
| 桥 | 8770 | healthz：kernelChannel=up、rejected=0、sseWriteFailures=0 | PASS（未重启） |
| 核 | 4096 | `/api/health` = healthy；`/config` 200；`/provider` 200 | PASS（未重启） |
| eureka | Madoka 开 + `#/agents` | renderer store `settings.madokaEnabled=true`、hash=`#/agents` | PASS |
| 模型 | `deepseek-flash` | 真实 UI picker = `deepseek-v4-flash` / `deepseek-v4-pro`；store 全扫 `deepseek-flash` = 0 命中；绑定 = `deepseek:deepseek-v4-flash` | **BLOCKED** |
| UI 输入口 | textarea>0 + send enabled | textareas=2、可见按钮 39（含启用发送按钮） | PASS |
| 注入 | 受控最小 prompt | **未执行**（模型门阻断） | N/A |
| 事件流/会话/UI 呈现 | — | 未观测（未注入） | N/A |

## 3. 证据清单（`mdlt/RUN_20261116T080226Z/evidence/`）

| 文件 | 内容 |
|---|---|
| `model_picker_recon.json` | 真实 UI 模型选择器 dump：items=`deepseek-v4-flash`/`deepseek-v4-pro`；enabled_providers；`any_model_named_deepseek_flash=[]`；`/v1/agents` 绑定 |
| `provider_store_recon.json` | renderer 全 provider store 扫描（仅 deep 相关子集；辅助证据） |
| `preflight_facts.json` | 资源、5 端口 owner/PID、runtime_ports_dev-58、kernel health/`/config`/provider 子集、bridge healthz counters、registry 尾行、co-tenant 最近 run 列表 |
| `gate_redfirst.json` | 器械自检 + GREEN 5/5 + RED 3/3（红先证） |
| `adapter_recon_summary.json` | 只读 recon 的适配器 summary（PASS） |
| `../adapter_recon*`、`../adapter_facts` | 每次执行的 F40 适配器完整证据（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans） |

## 4. 为什么没有换 offset 新起 dev（备查）

- 资源门：当前 dev-58 栈 ≈4.0GB，avail ≈9.4GB；再起一套 dev 启动峰值 ~2.9GB → avail 将跌破 6144MB 硬门（且违反「单支线最多 1 套重实例」）。
- 且他支线正在使用 dev-58；换 offset 还须重建 provider/模型配置（实例级 userData），收益低、风险高。
- 故在授权 offset 内串行借用既有实例是唯一合规路径；模型门不满足时按指令返回闸门包。

## 5. 闸门包（需人类裁决）

**可选模型实测清单（真实 UI）**：`deepseek-v4-flash`、`deepseek-v4-pro`（provider 深度求索）。目标 `deepseek-flash` 不在 UI 列表；但内核 `GET /provider` 的内置注册表 `deepseek`（source=api, hasKey=true）含 `deepseek-flash`（kernel config 未启用该 provider）。

| 选项 | 内容 | 代价 / 风险 |
|---|---|---|
| A | 授权「模型口径豁免」：本轮以 `deepseek-v4-flash` 作为测试模型，并书面豁免「不得冒充」条款 | 最快；但违反当前指令原文，须人类明确写出豁免 |
| B | 授权把 eureka agent 绑定到内核 provider `deepseek` / `deepseek-flash`（配置级改动，非 UI 选择） | 触碰共享核 config（全支线共享）→ 需跨支线协同 + 可能重启共享核；超出本 run 只读授权 |
| C | 先在 Cherry 服务商设置中新增/启用 `deepseek-flash` 模型 ID，并确认内核 `Cherry-deepseek` 可达该模型 | 属配置变更；`Cherry-deepseek` 当前模型表无该 ID，可能 404/模型不存在 |
| D | 暂缓 MDLT，等 `deepseek-flash` 被正式接入真实 UI 后再跑 | 无风险；进度延后 |

## 6. 三段交接

**(1) 工程过程**
1. 读 `STARTUP.md` / `AGENTS §4.13/§4.15/§4.16` / `OFFSET_REGISTRY.md` / `runtime_ports_dev-58.json`。
2. 资源与端口核查 → 发现 dev-58 已存在且为 gn004_semantics 支线 co-tenant；确认无第二套 dev。
3. 只读 recon ×3（store provider 列表 / 模型选择器 dump）×2 修正脚本语法与点击目标；经 F40 适配器执行。
4. 采集 `preflight_facts.json`；编写 `verify_gate.py` 做器械自检 + 红先证（3 条反事实断言）。
5. 判定 BLOCKED(model_unavailable)，未注入、未改模型绑定。

**(2) 交接状态**
- 状态：**BLOCKED（未闭合）**，等待人类在 §5 选项中裁决。
- 未闭合项：① 模型 `deepseek-flash` 不可经真实 UI 选择；② dev-58 为他支线 co-tenant（并发租户）；③ 该实例渲染层存在 `session_list_failed`（本 run 未判红/绿）。
- 已闭合项：启动/端口/CDP/桥/核/eureka/UI 输入口就绪性核查与证据落盘。

**(3) 最终结果**
- 产物：`mdlt/RUN_20261116T080226Z/{READINESS.md,RESULT.md,evidence/**,adapter_*/**,recon_*.py,collect_evidence.py,verify_gate.py}`；`OFFSET_REGISTRY.md` 领用/释放行。
- 验证结论：模型门 BLOCKED；其余就绪环 PASS；器械自检/红先证 PASS；无进程/端口残留。
