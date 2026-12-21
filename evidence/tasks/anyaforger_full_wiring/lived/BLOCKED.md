# 通道 B（MDLT 隔离活测）· BLOCKED 登记（V1 独立验证叶）

- 结论：**`BLOCKED(资源门/环境)`**（不是 PASS；不伪造产品绿）
- 时间：2026-12-15 22:40+（Asia/Shanghai）
- 判定依据（rules-MDLT §一/§三 + AGENTS §4.15/§4.16 + mdlt-machinery）：
  1. **资源门**：现场只读实测 `avail=8382.1MB`、`load_pct=70%`（`runs/` 采集；多 opencode 子会话/活栈并存）。按 AGENTS §4.15 预算：单 dev 实例 ≈2.6GB、**启动峰值 ≈2.9GB**；spawn 期间可用内存投影 ≈ `8382 - 2900 = 5482MB < 6144MB` 硬门 → 不满足 spawn 前资源门（且目标 8192MB）；不满足硬门不得 spawn、不叠加新负载。
  2. **活栈在跑（人类 GUI/共享核桥不可动）**：只读进程快照发现 `start_dev.py --target chatbox --renderer prebuilt --foreground`(pid 36932)、`kernel_guardian`(33664，port 23336)、`u0_http_bridge`(44772)、`f34_eureka_guard_standalone`(20012/44248) 等；按 AGENTS §4.15/§4.16 不得重启/杀/触碰活栈与共享核/桥；隔离实例新旧栈共存需独立 offset 登记与完整隔离窗口，本时点未获分配。
  3. **隔离前置未具备**：`OFFSET_REGISTRY.md` 仅见历史已释放/占用槽（0/300 等），无本 V1 已领用未占用的隔离 offset 段；完整隔离还需独立 userData、临时 truth DB、独立端口（vite/cdp/api/kernel/bridge）与独立证据目录；`runtime_ports.json` 当前仅 `{"ports":{"api":23333}}`。
  4. **recipe/registry 缺口**：`recipe_id=anyaforger_full_wiring_live@v1` 未注册于 `.opencode/skills/mdlt-machinery/references/recipes.yaml`（检索 `anyaforger`=False）；`references/manifests/` 无对应 manifest；按 mdlt-machinery「未注册或版本不符 → 拒绝执行」，正式执行需先经 skill owner 注册 recipe + manifest（V1 写面不允许改 `.opencode/skills/**`，仅落 job 目录草案 `lived/manifest.md`）。
  5. **时间/配额**：真实 provider 绑定（固定 `deepseek-flash`，密钥只读）+ 隔离实例启动（~80s）+ 多场景 P1/P2 需 >5min 窗口与人类/主线程授权；本时点不在可用窗口内。
- 证据：`lived/manifest.md`（manifest 字段草案）；只读快照与 `avail_mb=8382.1/load=70%` 见本文件记录与 `verify.md` §通道 B；未启动任何实例、未注入、未触碰活栈。

## 供人类/主线程的活测清单（资源/窗口满足后按 MDLT 执行）

> 前置（P0，任一不过 ⇒ BLOCKED，不注入）：① 登记并领取独立 offset；② 独立 userData + 临时 truth DB + 独立端口；③ 空闲内存：spawn 前 ≥8192MB 目标、spawn 后全程 ≥6144MB；本进程 RSS ≤1024MB；④ 真实核+桥健康 `/healthz` 200，agent/model 绑定 `deepseek-flash`；⑤ 不得触碰当前活栈（pid/端口 owner 先核对）。

1. **`/state` canonical 四轴**：创建会话 → 注入一轮 prompt → 读 `/state`：含 `lifecycle/liveness/suspend_kind/transport/terminal_resumable/run_id/resumable` 且 `axes` 存在（1.4.0 字段集）；live 与 durable 重读同形；`/session/status` 与桥 `/api/session` 列表/单会话带同轴。
2. **question awaiting**：注入触发 `AskUserQuestion`（或治理 question 挂起）的提示词 → `/state` 应为 `lifecycle=running, liveness=suspended, suspend_kind=question`（或等价 canonical），watchdog 不判 busy-max、不 abort；reply 后恢复。
3. **interrupted(resumable=true) 自动续跑**：制造瞬态/可续中断（如安全阀/回收/模拟 529 瞬态）→ 终态记录 `interrupted` 且 `terminal_resumable=true`（或 null legacy 保真，不得被压 false）→ 自动 `enqueue_resume`/P3 续跑出新 run，事件账本有 `session.terminal`（interrupted, resumable=true）与后续 run 起点；`/state.run_id` 更新为新 `rs<seq>`。
4. **reclaim 可续（lease_expired 非死亡）**：构造租约过期场景 → 先观察 `fence` 不写终态（无独立死亡证据）；显式独立死亡证据/显式 reclaim 路径才 `interrupted(resumable=true)`+续跑；确认读面 `/state` `/session` `/session/status` 不触发 reclaim 副作用。
5. **bridge health-miss 不杀**：隔离实例下让桥 `/healthz` 连续失败/超时但进程仍活（或阻断探针）→ `bridge_guardian` 只发 `owned_unhealthy_observed`/升级，**不 terminate 桥**（terminate_calls=0）；再精确 kill 自有桥进程（独立死亡证据）→ 才按预算重启并恢复。
6. **f34e 无 terminate**：rootStrict/静默窗/传输波动场景 → f34e 只升级/`awaiting_human_arbitration`，`terminate_calls=0`；heartbeat `terminatePolicy.root_strict_connected_terminate=refused_retired`；`/healthz.f34_guard` 正常。
7. **Cherry 主进程 watchdog**：question 挂起/中断可续/`lease_expired` 三种状态下 Cherry 不 fail-close/abort 核；`interrupted(resumable=false)` 才 reject；`awaiting-human` 不累计 busy-max。
8. **读面无 reclaim 副作用**：反复 `GET /state`、`GET /session`、`GET /session/status`（不带显式 reclaim）前后事件账本/终态无新增 `session.terminal`/无 resume 入队；`EUREKA_RECLAIM_ON_READ` 未设时成立。
9. **/healthz comm 诚实**：未接真实采样的通道显示 `unknown`（不得伪造 slow/healthy/disconnected_confirmed）；不得覆盖已注册真实采样；顶层 `kernelChannel` 与 comm 块无词表矛盾。
10. **UI 展示（形态类）**：注入/模拟 canonical 载荷 → 运行条/会话状态显示 `suspended`（等待种类）/`stalled`/可续三态/等待人类；legacy 兼容投影不构成判死源；模块12/黑盒仅观察不判死。
11. **父接口**：父会话 `task` 子代运行时 `task_status` 返回含四轴/StateEnvelope 语义；子代终局（closed/failed/dead 区分）与 `await_child_outcome` 超时 `unknown` 不压成 failed。
12. **清理**：按适配器记录的自起 PID 树精确停止；按 PID/端口 owner 核对；不触碰共享核/桥/人类 Cherry；落 run-scoped 证据（P0–P3 + selfcheck）。
