# leafC · D7（f34_hang_guard 是否纳入新核/新桥看护体系）+ D8（OS 层自启方案）

> 角色：叶（只读分析 + 单份产出）。唯一写入 = 本文件。
> 时间：2026-11-21 12:2x（本机时区）。全程**未改代码/文档/public/cherry，未启停或 kill 任何进程，未做任何注册/系统变更**。
> 允许的观测手段：只读文件读取、只读 HTTP GET（本机 23336）、`python -c "from f34_hang_guard import resolve_endpoint"`（纯文件解析 + 无副作用）、以及两个 launcher 的 `--status`（自述"只读、不启停"，实测不产生进程）。
> 证据分级：`【已证实】`= file:line 或实测输出；`【推断】`= 有据未直接验证；`【当前不可判定】`= 观测未发生。

---

## §0 结论摘要

1. **D7 归类 = 涉及架构取舍（不是 env/启动项）**。端点不可达这一层今天**已被 W1/W3 修好**（lease 已就绪、`actualPort=23336`，f34 的 `resolve_endpoint` 实测解析成功）；但 f34 对 prokaryon **仍不可用**，卡点是**核 API 面缺口 + 终止语义断层**，必须选路线（改产品核 compat 面 / 改 f34 adapter / 暂不启用），并含"是否允许自动终止会话、是否由启动链自动拉起仲裁进程"两条价值判断。→ **只出方案呈裁，不硬接**。
2. **D8 = 只出方案，本波不执行**。计划任务（当前用户登录触发）跑**轻量单发检查器**；检查器**复用现有 `--status` JSON 探针 + launcher 自带单实例门**（均已实测可用），死则拉起对应 standalone，不做常驻轮询。回退 = 一条 `Unregister-ScheduledTask`。

---

## §1 D7｜f34 是否纳入新核/新桥看护体系

### 1.1 f34 是什么对象（不是核/桥复活）

| 事实 | 证据 |
|---|---|
| 本体 = **本工程侧 subagent「无响应」仲裁**（`OBJ-HANG`），独立看护进程，不依赖 dev/cherry | `modules/模块0_核适配层/f34_hang_guard.py:2`（docstring「subagent 无响应仲裁（外部看护进程）」）、`:6-7` |
| 判据 = busy / known / 窗口 / deepest，动作 = **终止会话子树** | `f34_hang_guard.py:11-21`（判据逐字）、`:23-24`（`POST /session/:id/terminate`，P1 仅接受 `mode:"subtree"`） |
| **不重启核**；"起搏（重启/恢复）不在 F34-D 范围" | `f34_hang_guard.py:26-27`；动作实现 `:672-682`（`terminate()` 发 terminate，不做 spawn） |
| 与 G2 报告口径一致 | `test_reports/guardian_audit/G2_report.md:85,99`（「独立进程（但只管会话挂起）」；「重启 = terminate 会话——不重启核」） |

⇒ f34 是**会话面仲裁对象**（`OBJ-HANG`），与本次新核/新桥看护体系的两个对象（`OBJ-KERNEL-PROKARYON` / `OBJ-BRIDGE`）**不是同一类**。把它"纳入看护体系"实际是两件独立的事：①**端点/API 可达性**（技术）②**由谁、在什么条件下自动终止会话**（价值/架构）。

### 1.2 为什么此前"未启用 / 对 23336 不可达"——今天已部分变化

**(a) f34 支持 `--lease`，且按 `lease.actualPort` 解析【已证实】**

- `f34_hang_guard.py:2464` `--lease`（默认 `DEFAULT_LEASE_PATH`，`:74` = `modules/模块0_核适配层/data/logs/kernel_instance.json`）；
- `:509-523` `lease_base_url()`：**`actualPort` 为运行期唯一权威**，`kernelBaseUrl` 仅兜底；`:526-559` `resolve_endpoint()`：lease 优先，缺失/无效才单次探 canonical 4096（`CANONICAL_PORT=4096`，`:84`）。
- 注意：f34 **没有** `EUREKA_KERNEL_LEASE_PATH` 之类 env 覆盖（全文件仅 `ENV_SUBAGENT_LIMITS_PATH`，`:190`），隔离实例只能靠 `--lease` 参数。

**(b) 新核 guardian 现在已写 `kernel_instance.json` lease【已证实，与 G2 报告（11-20）已不同】**

- 文件 `modules/模块0_核适配层/data/logs/kernel_instance.json`：`kind=kernel_lease`、`state=ready`、`pid=kernelPid=33908`、**`actualPort=23336`**、`kernelHost=127.0.0.1`、`kernelBaseUrl=http://127.0.0.1:23336`、`canonicalPort=23336`；旁路 TTL `kernel_instance.json.ttl.json`（`leaseId` 同、`guardPid=9864`、`generation=2`、`ttlMs=30000`，`renewedAtMs` 持续递增）。
- 运行态：`kernel_guardian`（PID 9864）以 `--backend prokaryon --port 23336 --truth-db …truth_eureka.db --provider-contract … --model-ref Cherry-deepseek/deepseek-v4-flash` 在跑；核 33908 是它的子进程（`Get-CimInstance` cmdline 实测）。
- 与 G2 对照：G2 §2.3 记「lease 文件缺失、23336 无独立 guardian」（11-20 22:1x），**已被 11-20 23:30 的 W1/W2/W3 落地取代**（`.trae/documents/20261120_模块0_新核新桥看护机制落地.md:113-146`；`current-note.md:22`）。

**(c) 只读实测：f34 现在能解析到新核端点【已证实】**

```
python -c "import f34_hang_guard as g; e=g.resolve_endpoint(g.Config()); print(...)"
→ BASE http://127.0.0.1:23336  SOURCE lease  PORT 23336  LEASE 26ecf677-…
```
（仅读 lease 文件，未启 detector、未 `--run-foreground`，无网络探测发生——因 lease 命中即返回。）

**(d) 但 f34 对 prokaryon **仍不可用**——卡点已从"端点不可达"变成"API 面缺口 + 语义断层"【已证实】**

1. **f34 需要、prokaryon 没有的读端点**（实测 404 + 代码面确认）：
   - `GET /permission` → **404**；`GET /question` → **404**；`GET /session/{id}/children` → **404**。
   - f34 用量：`f34_hang_guard.py:12`（`awaiting_human := GET /permission ∪ GET /question`）、`:662-670`（`pending_permissions/pending_questions`）、`:646-651`（`children`）、`:1603-1624`（终止前 `verify_children`，树源不可达即 **fail-closed**）。
   - prokaryon 侧：`modules/模块i_EurekaProkaryon/session/http_api.py:21-31` 路由正则表**无** `children` / `GET permission` / `GET question`；`:360` 注释逐字「opencode 兼容别名：permission/question **reply** 在 prokaryon 无实现」（即只有 reply 形，且仅 reply 两族在 compat 面有限支持；**没有列表读**）。全仓 `permission.asked` / `question.asked` 事件名 **0 命中**（无法用事件流替代轮询）。
2. **`terminate` 语义不同、f34 的载荷会被直接拒**：
   - f34 发 `{"mode":"subtree","reason":"hung","silenceMs":N}`（`f34_hang_guard.py:672-680`）；
   - prokaryon 要求 durable V2：`schema_version` 必须 `1.x`、必须带 `scope`/`cascade`/`request_id`、`reason ∈ {user_cancel,system}`（`modules/模块i_EurekaProkaryon/session/router.py:735-747,762-785`）⇒ f34 现载荷会得 `415 TX_SCHEMA_UNSUPPORTED`（缺 `schema_version`）/`400 TX_INVALID_SCOPE`（`reason=hung` 非法）。
   - 且 prokaryon 的 `terminate` 语义是「**受理 ≠ 终止**」（`router.py:717-730`：只写 durable accepted，异步 worker 执行），而 f34 期望「同步 receipt + `GET /session/status` 回读确认 idle」（`f34_hang_guard.py:23-24`）——**终态确认责任需重新定义**。
3. **默认启用面为零**【已证实】：`Select-String -Path start_dev.py -Pattern "f34|hang_guard"` → **0 命中**；`STARTUP.md` 亦 0 命中。即令端点通了，仍需决定"谁拉起仲裁进程"（现状=纯人工）。

### 1.3 归类：**涉及架构取舍**（否证"只需 env/启动项"）

三条独立理由，任一成立即可否证"env 级"：

1. **缺口在代码/契约面，不在配置面**：缺 3 个读端点 + 1 个写端点语义适配，f34 侧也没有可绕过开关（无 `--no-verify-children` 等 CLI；`verify_children=True` 是 `Config` 默认，`f34_hang_guard.py:319`）。加 env 或改启动项**一步也走不通**。
2. **契约归属需要裁决**：若走"核侧补 compat 读端点"，那是**产品核行为扩展**（`compat/proposed_schemas/prokaryon/http_api.schema.json` 面），涉及兼容面契约登记与 GN/s0601 路径；若走"f34 侧适配"，则需重定义 awaiting_human 信号来源（当前无任何可用源）。两条路都是路径级取舍。
3. **价值判断不可外包给"启动项"**：自动 `terminate` **会真实丢弃用户/子代理会话上下文**（核侧不可逆），"是否允许在新核上自动终止""root 会话终止策略""是否由 start_dev/guardian 自动拉起仲裁进程"属 §4.11 奠基性决策，必须人类裁决（G2 §4.5 同类分叉清单并列）。

### 1.4 方案选项（**只呈裁，本叶不执行**）

| 选项 | 内容 | 影响 / 代价 | 需人类裁决点 |
|---|---|---|---|
| **A｜f34 侧适配 prokaryon** | f34 增 backend adapter：树用自维护注册表（`f34_hang_guard.py:1218-1223` 已从 `/session` 的 `parent_id` 建树）替代 `/children`；`awaiting_human` 改由 prokaryon 侧信号源（**当前不存在**，需先补一个只读源）；`terminate` 改发 V2 载荷并按 accepted→轮询 `state=terminal` 确认 | 不动产品核；但"awaiting"无源 = 仍要加读端点或事件，工程量被低估；终态确认需新循环（受 §4.16 时间墙约束） | 是否接受"无 awaiting 源"退化判据；是否允许 f34 新增轮询 |
| **B｜核侧补 opencode 兼容读端点 + terminate 兼容旧形** | prokaryon `http_api.py` 增 `GET /permission`、`GET /question`、`GET /session/{id}/children`；`terminate` 接受 `{mode:"subtree",reason,silenceMs}` 映射到 V2（reason→system、scope→subtree、生成 request_id） | f34 零改动即可复用；代价 = **产品核新增行为与契约面**（compat schema / 兼容承诺），需登记与契约流程；风险 = 兼容层长期负债 | 兼容面契约是否入册（s0601 路径）；`reason:"hung"` 是否合规映射；受理≠终止的对外语义是否允许 |
| **C｜暂不纳入（新核上不自动终止）** | f34 只服务 opencode 后端；新核仅保留"挂起可观测告警"（只读探测+事件，不 terminate） | 成本最低、零风险；缺口 = 新核挂起无自动仲裁（`OBJ-HANG` 在 23336 上继续空缺，与 G2 §3 P1-2 同态） | 是否接受该缺口保留到后续波次 |
| D（不推荐） | 把 f34 仅"纳入拉起体系"（只拉起不修语义） | 会进入每 tick fail-closed 的**空转进程**（`undecidable` 刷日志），制造"看似有看护"假覆盖 | 不建议列入选项 |

> 明确结论行：**`涉及架构取舍 → 只出方案呈裁（A/B/C）`**；本叶**不硬接、不改代码、不启进程**。

### 1.5 checkpoint：只读证明（已完成）

- `resolve_endpoint(Config())` → `BASE=http://127.0.0.1:23336 SOURCE=lease`（§1.2c）⇒ 端点层**已可解析**（历史 P1-2 的"lease 缺失 → 不可达"前提**失效**，需在收口时更正口径）。
- `GET /permission` `/question` `/session/probe_x/children` → 全 **404** ⇒ 仲裁层**仍不可用**。
- 结论：**"不可达"要拆成两层报告**——端点可达（已修）、API 面不可用（未修）；否则会把一个架构问题误记为"启动项没配"。

---

## §2 D8｜OS 层自启（方案，本波不执行）

> 对齐依据：G2 §4.4「两级兜底」：①随栈 ensure（已落地：`start_dev.ensure_kernel_guardian:1101` / `ensure_bridge_standalone:1668`）；②OS 层兜底 = **计划任务跑轻量单发检查（非常驻轮询）**。V-5 = 人类裁决"是否引入 OS 层自启"（`G2_report.md:222`）。本方案待 V-5 裁决后再执行。

### 2.1 注册项设计

| 项 | 取值 |
|---|---|
| 任务名 | `EurekaGuardian_OnLogon`（带 `_shared` 语义；full 隔离实例**不**由本任务管） |
| 触发器 | **AtLogOn，当前用户**，延迟 1 分钟（PT1M）。**不建 AtStartup**（AtStartup 默认 SYSTEM/会话 0，见 2.3） |
| 动作 | `<python.exe> D:\eureka_agent\modules\模块0_核适配层\u0_guard_oneshot.py --shared --json`（该脚本**待裁决后新建**；本波不建） |
| 工作目录 | `D:\eureka_agent`（保证 `模块0_核适配层` 可导入、相对落点一致） |
| 设置 | 隐藏窗口、`StartWhenAvailable`、**无重复触发**（单发）、`ExecutionTimeLimit=PT2M`、允许电池运行、不并行多实例（`MultipleInstances=IgnoreNew`） |
| 主体 | 当前用户，`LogonType=Interactive`，`RunLevel=Limited` |

### 2.2 检查器行为（单发、有界、幂等）

1. **资源门**：系统 `avail < 6144MB` → 直接跳过（exit 30，不拉起；AGENTS §4.16）。
2. **核守护**：`u0_kernel_standalone.py --status`（**实测可用**，RC 恒 0，读 JSON）→ 判 `guard.alive && state=="ready" && freshness=="fresh"`；不满足才 `u0_kernel_standalone.py --backend prokaryon --port 23336 --truth-db … --provider-contract … --model-ref …` 拉起。
3. **桥守护**：`u0_bridge_standalone.py --status` → 判 `guard.alive && bridge.healthy`；不满足才拉起（`--port 8770 --guard-path test_reports/bridge_standalone_guard.json …`）。
4. **保守禁重启**：若端口已监听但 healthz 失败（"口活 HTTP 死"）→ **不重启、不 kill**（对齐 G2 V-6 保守口径），仅落事件 + 告警等人类/协同。
5. 退出码约定：0=健康或已拉起；3=已在跑（幂等复用，直接当成功）；30=资源门跳过；≥10=失败（落证据）。
6. 证据：run-scoped `test_reports/guard_oneshot/<yyyyMMdd_HHmmss>/`（status JSON + 动作 + 退出码）；禁止固定文件名覆盖。

### 2.3 权限（最小权限）

- **当前用户 + 登录触发**：guardian 拉起的是**本用户会话**里的共享核/桥；若用 SYSTEM，将落在**会话 0**，与桌面 Cherry/Electron/CDP 不通（且 userData/日志路径不同源）；同时避免存密码（`-LogonType S4U` 不可用于交互）。
- 不要求管理员；**不注册 HKLM/服务**；不写入系统目录。

### 2.4 单实例门（禁止并发起第二套）

- 探测与拉起**只走既有门**：guard record（`test_reports/kernel_standalone_guard.json` / `bridge_standalone_guard.json`）+ `u0_kernel_standalone` 内部 `launch_lock`（启动锁，`u0_kernel_standalone.py:189-193`）与 guard pidfile 存活判定。
- `--status` 显示已 `alive && ready` ⇒ **绝不拉起**；拉起返回 `already_running`（RC=3）视为成功。
- 共享核/桥是**全机唯一**（`AGENTS §4.15`）；full 模式实例的 guardian 走独立 lease/guard 路径，**本任务不得触碰**（检查器只认默认 shared 路径，不扫描 4097+/2334x）。
- **禁止按进程名清理**；任何 kill 只允许精确单 PID（本任务默认不做 kill）。

### 2.5 与 AGENTS §4.15 的协调

- **资源门**：详见 2.2-1；拉起前串行（先核后桥），不并发。
- **跨支线通告**：首次注册 = 改变全机故障恢复行为，须先发协同通告（`cross-branch-coordination`）并取得避让窗口；注册本身不重启任何运行中进程。
- **不得重启共享核/桥而不通告**：检查器仅在"完全不存在"时拉起；对"存在但病态"一律不动作（交人类/协同）。
- **禁按名杀**：检查器不实现任何 taskkill/Stop-Process 逻辑。

### 2.6 回退 / 撤销（生产步骤）

1. `Unregister-ScheduledTask -TaskName "EurekaGuardian_OnLogon" -Confirm:$false`（或 `schtasks /Delete /TN EurekaGuardian_OnLogon /F`）。
2. 校验：`Get-ScheduledTask -TaskName EurekaGuardian_OnLogon` → 不存在。
3. 删除 `u0_guard_oneshot.py`（若已建）；保留 `test_reports/guard_oneshot/**` 作为历史证据（append-only，不删）。
4. 运行中的 guardian/核/桥**不需要**因撤销而停止（它们本就该常驻）；若确需停，按既有 `--stop` 精确单 PID，不树杀。

### 2.7 未决 / 风险（须在裁决时一并定）

| # | 项 | 说明 |
|---|---|---|
| O-1 | **桥 sidecar 是实例级路径** | 现网 bridge guard 以 `instances/dev-78/logs/bridge_instance.json` 为 sidecar（cmdline 实测）；机器级单发检查器**没有**"该用哪个实例"的确定答案 → 需裁决"共享桥是否有 machine-scoped sidecar"或"取最新 dev-N"。**这是 D8 落地前的硬缺口**。 |
| O-2 | 守卫 PPID 仍是 start_dev | `current-note.md:22` 残余项：整树被杀会带走 guardian；OS 层任务正是该场景的兜底（不解决 PPID，只补"宿主重启/整树死亡"）。 |
| O-3 | HSG 8779 不在范围 | 两类守护记录只覆盖核/桥；HSG 无裁决（G2 §2.2 OBJ-HSG 行），本方案不扩。 |
| O-4 | full 多开模式 | 每实例独立 guardian；OS 任务只保 shared 基线，full 实例由各自 start_dev 负责（不得跨实例代拉起）。 |
| O-5 | V-5 未裁 | 是否引入 OS 自启本身待人类裁决（G2 §4.5）；本方案不含执行。 |

### 2.8 明确声明

**本波未执行任何注册 / 系统变更 / 计划任务创建 / 脚本新建。** 仅完成"可照做的方案"。

---

## §3 复算命令清单（只读）

```powershell
# D7-1 f34 端点解析（无副作用）
cd D:\eureka_agent\modules\模块0_核适配层; python -c "import f34_hang_guard as g; e=g.resolve_endpoint(g.Config()); print(e.base_url,e.source,e.actual_port)"
# D7-2 API 面缺口
foreach ($p in @('/permission','/question','/session/probe_x/children')) { try { Invoke-WebRequest ("http://127.0.0.1:23336"+$p) -UseBasicParsing } catch { $_.Exception.Response.StatusCode.value__ } }
# D7-3 lease 元字段
python -c "import json,io;d=json.load(io.open('modules/模块0_核适配层/data/logs/kernel_instance.json',encoding='utf-8'));print({k:d[k] for k in ('kind','state','actualPort','kernelPid','guardPid')})"
# D7-4 默认启用面
Select-String -Path start_dev.py -Pattern "f34|hang_guard"   # 0 命中
# D8 探针可用性（只读、不启进程）
python "modules/模块0_核适配层/u0_kernel_standalone.py" --status
python "modules/模块0_核适配层/u0_bridge_standalone.py" --status
```

## §4 残余 / 不可判定

- `f34` 的 `--status` 不存在（只有 `--check-freshness`，`f34_hang_guard.py:2499-2500`）；`f34_hang_guard_standalone.py:120-140` 的 `--status` 只判 pidfile+heartbeat，**不判核可达**。⇒ 若将来纳入，状态口径需单独定义。
- "是否已有历史 f34 在新核上跑过"【当前不可判定】：`test_reports/f34/**` 历史证据未逐条核对（超出本叶范围）。
- G2 报告 §3 P1-2 的"对 23336 不可达"表述**已部分过时**（端点层已修）；建议收口时按 §1.5 拆两层口径更正，避免误导后续波次。
