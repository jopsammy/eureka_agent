# W5-C5 · f26 C5 全能力门控 live 叶 · 执行 brief（23 项矩阵 / chatbox 不可达证据 / 残余 / 清理）

> **角色**：W5-C5（f26 C5 全能力门控 live 叶）。
> **窗口**：offset 45 / dev-45（vite 5218 / cdp 9378 / api 23378）；共享核 4096(pid 9892) / 共享桥 8770(pid 24132) / 人类 Cherry 23333(pid 16492) **只读 attach，未重启/未暂停/未替换**。
> **边界（已遵守）**：未碰 23333；未重启 4096/8770；未改 `public/` / `current-note` / 用户 `DECISION_SHEET`；未直改 store/localStorage（所有启闭/选择/注入均经真实 UI）；未按名杀（清理按自起 launcher 3652 PID 树 + 本实例端口 owner）；产品码改动 = **0**。
> **四锚已读（重入闸门）**：2026-11-08 逐份读原文——`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`；另读 `ledger/{w4m1c_c5_brief,w4m1b_wp7_brief,w4m1_impl_brief,w5l1_live_brief,w5l1b_live_brief}.md`、`f35-ux-soundscape/ledger/debug_renderer_crash.md`、`AGENTS §4.13`（MDLT v2）、`test_reports/_harness/README.md`（F40）。
> **非声明**：本 brief **不宣称** C5 / f26 / C1–C9 / 坐签① 闭合；23/23 只写“**证据成立、未签收**”；SI 核配置 9 项共享 BLOCKED 与 4 项设计豁免如实单列。

> 🔴 **人类裁决回写（2026-11-08，本 brief 头部追加）**：人类对 SD-02 二次裁决 = **A（功能关闭即可）**。**9 项核配置 BLOCKED 状态改为 `ACCEPTED-RESIDUAL（人类 A）`**——保留共享核配置、per-instance 门控 + 路由/API 拒绝 = 功能关闭；共享核 `/config` 中的 `agent.eureka` + 三族 + permission 面**登记为人类已接受的架构残余**，不作缺陷、不作闭合扣分项。**不宣称核内部彻底关闭**（原 BLOCKED 系「共享核跨实例，无法单方剥离」，非用户可达）。证据测量原文（`test_reports/f26/w5_c5/matrix.*`）保持 BLOCKED 不变，仅状态口径按本裁决回写。

---

## 〇、首屏结论

| 项 | 结论 |
|---|---|
| **eureka 态 23 项可达** | **23/23 证据成立**（真实 UI 注入回合 + kernel /config + DOM 清单 + 桥计数 + agents.db 镜像 + 进程 cwd） |
| **chatbox 态 eureka 特有面不可达** | **行为层 10/10 PASS**（UI/路由/API 门/事件轨迹）；**核配置层 9 项 `ACCEPTED-RESIDUAL（人类 A）`**（原 BLOCKED 跨实例安全：W4-M1c SI 投影仅自迭代实例剥离；现登记为人类已接受架构残余）；**设计豁免 4 项 N/A**（非 eureka 能力门） |
| **普通 chat 仍可用** | **PASS**：真实 UI 注入 → assistant `W5C5-CHAT-…-OK`（deepseek/deepseek-flash，status=success，无 provider error） |
| **产品缺陷** | **未发现；产品码改动 = 0**。API 直投 eureka agent 在主进程被 `MadokaInactiveError{capability=eureka-agent-routing, code=madoka_inactive}` 拒绝；`/agents` 被路由守卫重定向 `#/` |
| **启动稳定性** | **0 renderer crash / 0 Redux timeout**（launcher log 424,841B） |
| **清理** | **PASS**：5218/9378/23378 全 closed；共享面 owner 前后不变；offset 45 已释放 |
| **签收** | **未签收**（C5/f26 仍开；SI 核配置 + 自迭代藏钮 UI 残余见 §五） |

---

## 一、装置、前置与启动（offset 45）

- **登记**：`test_reports/instances/OFFSET_REGISTRY.md` append 领用行（07:16）+ 释放行（07:23），保留不删。
- **启动**：`launch_dev45c5.py`（`EUREKA_SPECTRUM_OFFSET=45` + `start_dev.py --no-kill`，DETACHED|CREATE_NO_WINDOW）；launcher pid=**3652**；vite owner **35808**(electron-vite) / electron **36512**(9378+23378)；启动前 avail **10,926MB**；共享面均在。
- **preflight（F40；`adapter_preflight5`，PASS，2.652s）**：
  - 实例归属 `runtime_ports_dev-45.json` instanceTag=dev-45 / offset=45；
  - 端口三源 all_equal=23378（runtime_ports / renderer `apiServerActualPort` / 主进程 `getStatus.config.port` / 实际 LISTEN owner 36512）；
  - agent API `/health`=200、`/v1/agents`=200（3 agents）；`/api/health`=404（设计如此）；
  - eureka 已开（`data-madoka-state=eureka`，真 UI 态；sage）；
  - 路由 `#/agents`；kernel `agent.eureka` prompt_len=2917；renderer deepseek provider `enabled/hasKey/models` OK；
  - 输入口：textarea=3、主输入存在、无错误 toast；资源 free 8,878MB、probe RSS 39.2MB（dev-45 树 RSS 1,634.8MB 另记）。

---

## 二、eureka 态：23 项逐项可达（证据成立）

**真实回合（`adapter_eureka3`，PASS，6.340s）**：eureka /agents 选中 `⭐️⭐️eureka` agent → `.inputbar textarea` 原生 setter 注入 nonce=`W5C5-EUREKA-1794093666` → Enter → kernel session `ses_e4c0bdbfdffeuyjCAsP2EZdz52` 新增 **user part** + **assistant part `W5C5-EUREKA-1794093666-OK`**；bridge accepted **+4**、readCoalesceLeaders +12。

**kernel /config（只读事实）**：agent 键 = general/explore/**eureka**/**GN-004**/**Geass**/**Homura**/三族 prompt 投影；prompt_len = eureka **2917** / GN-004 **4724** / Geass **2505** / Homura **7194**；agent.eureka.permission deny 计数 = edit 12 / bash 12 / write 12 / delete 12（public/.anchors/sandbox 受保护路径）；kernel cwd=`D:\eureka_agent`。

**DOM 清单（eureka /agents）**：modeTool=1(tier=sage) / instanceBadge=1 / spawn-instance-button=1 / cluster-tree-trigger=1 / ide-panel-toggle=1 / width-stage=1 / plan-entry=1 / align-entry=1 / `[data-u6-global-mount=on]`=1 / topicPosition=**left** / agentSidePanel=1 / agentRow=1。

> 逐项矩阵见 **`matrix.md` / `matrix.json`**（23 行，eureka 态全 **PASS**；chatbox 态逐项证据）。红先证：eureka_turn_kernel_trace / kernel_three_families / ide_panel_toggle_present / cluster_tree_trigger_present / instance_badge_present 五条反事实均 `red_first_ok=true`（判据非恒真）。

---

## 三、chatbox 态：eureka 特有面不可达（行为层 10/10 PASS）

**真实切换（`adapter_chatbox3`，PASS，33.634s）**：eureka → 真实 UI 拨到 chatbox（`data-madoka-state=chatbox`, `madokaEnabled=false`，hash `#/`）。

| 证据面 | 实测 |
|---|---|
| **路由守卫** | `location.hash='#/agents'` → 3s 后仍 **`#/`**（`resolveGuardRedirect(false,'/agents')='/'`） |
| **UI 面全 0** | modeTool=0 / instanceBadge=0 / spawn-button=0 / cluster-tree-trigger=0 / cluster-tree-panel=0 / ide-panel-toggle=0 / width-stage=0 / plan-entry=0 / align-entry=0 / agentRow=0 / agentSidePanel=0；`[data-u6-global-mount=off]`=1 |
| **普通 chat 仍可用** | 真实 UI 注入 nonce=`W5C5-CHAT-1794093732` → 新 assistant 消息 `…W5C5-CHAT-1794093732-OK`（deepseek/deepseek-flash, status=success, 无 error） |
| **chat 回合无 eureka 轨迹** | nonce-scoped：U1=0 / submission=0 / kernel eureka part=0；eureka session delta=0；agents.db eureka 会话数不变 |
| **API 直投 eureka（主进程门）** | `POST /v1/agents/<eureka>/sessions/<sid>/messages` → SSE `internal_error / stream_creation_failed`；`kernel_trace=false`；主进程日志：`MadokaInactiveError{capability:"eureka-agent-routing", code:"madoka_inactive"}`（`userData/logs/app-error.2026-11-08.log` 与 `app.2026-11-08.3.log` 同刻） |
| **核配置层（9 项）** | 共享核 `/config` **仍含** agent.eureka / 三族 / prompts / eureka permission 产物（`kernel_config_retains_eureka=true`）→ 原按 W4-M1c 分类为 **BLOCKED（跨实例安全）**，**2026-11-08 人类裁决 A 后改为 `ACCEPTED-RESIDUAL（人类 A）`**（架构残余，接受；非缺陷）；其“不可达”由路由/UI 门保证。**不宣称核内部彻底关闭** |
| **设计豁免 4 项** | cwd 仍 `D:\eureka_agent`；topicPosition 仍 `left`；共享桥 pid 24132 不变；A3 为全局 public/ 安全边界——均非 eureka 能力门 |

**回切验证（`adapter_restore`，PASS，6.847s）**：真实 UI 拨回 eureka → `madoka=eureka`、`#/agents`、modeTool=1、u6MountOn=1、instanceBadge=1、clusterTree=1、spawnBtn=1（eureka 面恢复）。

---

## 四、案件 / 证据（全部经 F40 唯一入口）

| 运行 | evidence-dir | 结果 | wall |
|---|---|---|---|
| preflight（最终） | `test_reports/f26/w5_c5/adapter_preflight5` | **PASS** | 2.652s |
| eureka 23 项可达 | `test_reports/f26/w5_c5/adapter_eureka3` | **PASS** | 6.340s |
| chatbox 不可达 + chat 可用 + API 门 | `test_reports/f26/w5_c5/adapter_chatbox3` | **PASS** | 33.634s |
| eureka 回切 | `test_reports/f26/w5_c5/adapter_restore` | **PASS** | 6.847s |
| 失败/作废尝试（诚实留痕） | `adapter_preflight`（STALL 30.5s）、`adapter_preflight2`（D-T2 IIFE，BLOCKED）、`adapter_preflight3`（脚本语法）、`adapter_preflight4`（resource 5806MB）、`adapter_eureka`（GBK stdout）、`adapter_eureka2`（判据过早 break）、`adapter_chatbox`（progress kwarg）、`adapter_chatbox2`（resource 6002MB） | 见下 §五 D-T | — |

- **适配器参数**：`case=120s / whole=300s / step=30s / stall=30s`；`--approved-overrun --approval-ref W5-C5-f26-live-20261108`；`--rss-limit-mb` 默认 1024（probe RSS < 50MB）。
- **红先证**：eureka 5 条 + chatbox 5 条反事实断言全部 `red_first_ok=true`（判据非恒真）。
- **器械自检**：DOM 锚点 madokaSwitch=1、agentRow=1、textarea 可见、注入值长度>0、kernel DB 可读、owner 三点前后一致。
- **未改**：产品码 / `public/` / `current-note` / `DECISION_SHEET`；未 git 提交；未写 f28 token。

---

## 五、测试缺陷（D-T）与残余（不写成产品红）

### 5.1 D-T（器械/环境，均已修并重跑）

| 类型 | 现象 | 处置 |
|---|---|---|
| **D-T2 器械** | `Runtime.evaluate` 传未调用 arrow function（`() => ({...})`）→ 返回 `{}`/`null`，误报 port_mismatch / route `{}` / input `{}` | 改 IIFE `(() => …)()`；preflight 重跑 PASS |
| **D-T2 器械** | `progress(phase, **kw)` 参数名与 `phase=` kwarg 冲突 → TypeError | 形参改名 `name` |
| **D-T2 器械** | cp936 stdout 遇 ⭐ 字符 `UnicodeEncodeError` | `sys.stdout/stderr.reconfigure(encoding='utf-8')` |
| **D-T1 oracle** | eureka 回合在 **user part** 即 break → 早判无 assistant；DOM `nonce-OK` 会命中提示词回显（假阳） | 改等 **assistant part `nonce-OK`**；DOM 不参与回复判据 |
| **D-T3/D-T4 资源** | 两次 avail 瞬态 <6144（5806 / 6002MB；系统 MemCompression 波动）→ F40 `BLOCKED(resource)` | 未放宽资源门；等待 avail 回升（9711MB）后重跑；非产品红 |
| **D-T4 时序** | 首轮 preflight 无 progress heartbeat → STALL 30s | 各步骤加 `PROGRESS` heartbeat；重跑 PASS |

### 5.2 残余（显式三值）

| # | 残余 | 三值 |
|---|---|---|
| R1 | **C5「关=一切 eureka 特有面不可达」**：行为层证据成立，但 **SI 核配置 9 项（#3/5/6/7/8/17/18/19/20）在共享核仍存在** | **`ACCEPTED-RESIDUAL（人类 A）`**（原 BLOCKED 共享核跨实例；2026-11-08 人类裁决 A = 功能关闭即可，核内部配置残余接受）；**不宣称核内部彻底关闭** |
| R2 | **#29/#30 SelfIterationTrigger 藏钮** 需打开 blackbox 面板才可见；本窗未开面板 | **未直接观测**（以 dev-only spawn 入口 + 静态 spawn 门为证据） |
| R3 | **#26 u6-signal-part**：U6 全局 mount on/off 已观测；part 级发射本窗无 U6 事件 | **PASS(mount) / part 未触发** |
| R4 | **#1/#2 回合复用既有 kernel session**（非新建） | **登记**（按 session 内 user/assistant part 判定 routing） |
| R5 | **C5 / f26 / 坐签①** | **未签收（本叶只交证据）** |
| R6 | 自迭代藏钮、SI 核配置、真实“关=纯 chatbox”全清单闭环 | 仍开，留给主线程/GN-004 复核 |

---

## 六、清理与共享面

- `cleanup_c5.py`：按自起 **launcher 3652 PID 树 `/T /F`** + 本实例端口 owner（cmdline 守卫 `start_dev.py` / `electron-vite` / `electron`；**未按名杀**）。
- 结果（`cleanup.json`）：`verdict=PASS`；**5218/9378/23378 全 closed**；共享面 owner **前后不变**——4096=**9892** / 8770=**24132** / 23333=**16492**。
- `OFFSET_REGISTRY.md` 已 append 释放行；无孤儿实例（端口 0 LISTEN）。

---

## 七、三段交接 + wall

- **(1) 工程过程**：读四锚 + 8 份 ledger + MDLT v2 + F40 README → 登记 offset 45 → 起 dev-45 → preflight（含 kernel/DOM/bridge/agents.db 基线）→ eureka 23 项真实注入与只读取证 → 真实切换 chatbox + 普通 chat 注入 + API 主进程门 + DOM 全 0 → 回切 eureka → 精确清理 + 释放登记 → 矩阵聚合 → 本 brief。
- **(2) 交接状态**：**证据成立、未签收**。eureka 23/23 PASS；chatbox 行为层 10/10 PASS + 9 `ACCEPTED-RESIDUAL(核配置, 人类 A)` + 4 N/A(豁免)；FAIL 0；C5/f26 未闭合（人类 A 不改变此状态）。
- **(3) 最终结果**：`test_reports/f26/w5_c5/**`（脚本 + 4 个 PASS 次证据 + 8 个失败/作废尝试 + `matrix.json/md` + `preflight.json` + `baseline.json` + `cleanup.json`）；产品码改动 **0**；`public/current-note/DECISION_SHEET` 零改动。
- **wall**：F40 最终 PASS 四案合计 **49.5s**（2.652+6.340+33.634+6.847）；含失败/作废尝试累计 **≈105.7s**；启动 + 清理另计（启动 ~90s、清理秒级）。单案 ≤120s、整轮 ≤300s、stall 30s（均代码级墙）；无 >5min 单轮、无无界循环、无按名杀、无共享面重启。

---

## 八、F40 复算入口

```text
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f26/w5_c5/preflight_c5.py \
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 \
  --approved-overrun --approval-ref W5-C5-f26-live-20261108 \
  --evidence-dir test_reports/f26/w5_c5/adapter_preflight5

python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f26/w5_c5/probe_eureka_surface.py \
  ... --evidence-dir test_reports/f26/w5_c5/adapter_eureka3

python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f26/w5_c5/probe_chatbox_surface.py \
  ... --evidence-dir test_reports/f26/w5_c5/adapter_chatbox3

python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f26/w5_c5/probe_restore_eureka.py \
  ... --evidence-dir test_reports/f26/w5_c5/adapter_restore
```

> 复算前置：dev-45 起在（`launch_dev45c5.py`，如已释放需先重领 offset 45）；共享核 4096 / 桥 8770 / 人类 Cherry 23333 只读 attach；跑前 avail ≥6144MB。
