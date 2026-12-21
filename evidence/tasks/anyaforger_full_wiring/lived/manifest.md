# anyaforger_full_wiring_live · manifest（V1 job 目录草案）

```yaml
recipe_id: anyaforger_full_wiring_live
version: v1
applies_to: "Eureka Agent dev 隔离实例（真实核 + 桥 + Cherry/模块0 守护链路；anyaforger-full-wiring 通道 B）"
phases:
  P0:
    name: preflight
    criteria:
      - "隔离实例身份：独立 EUREKA_SPECTRUM_OFFSET（OFFSET_REGISTRY 已登记）、独立 userData、临时 truth DB、独立端口；不触活栈"
      - "端口三源对账（--ports / runtime_ports / 实际监听 owner 一致）"
      - "agent API / 路由 / provider-model 绑定（mdlt_lib.ensure_provider_binding；模型固定 deepseek-flash，密钥只读不落盘）"
      - "输入口可用（CDP 或核 HTTP prompt；不采用核 API 直连冒充 MDLT）"
      - "资源门：avail >= 6144MB（目标 8192MB）；spawn 峰值 ~2.9GB 计；本进程 RSS <= 1024MB"
    artifacts: ["preflight.json", "resources.json", "ports_owner.json"]
    fail_classification: "任一不满足 -> BLOCKED(<reason>)，不得注入"
  P1:
    name: drive
    criteria:
      - "提示词注入驱动真实链路；动作后立即读回 /state、/session/status、/api/session、/healthz、事件账本、进程/端口 owner"
      - "无预期变化即早停；单案 <=120s / 单步 <=30s；禁固定长等待"
    artifacts: ["inject.json", "readbacks/*.json", "progress.txt"]
  P2:
    name: judge
    criteria:
      - "逐环判据：/state 含 canonical axes（生命周期/活跃/等待/传输/三态）；live 与 durable 同形"
      - "question awaiting：liveness=suspended + suspend_kind=question，不误杀"
      - "interrupted(resumable=true)：终态记录+自动续跑；resumable=null/null 保真；false 永久"
      - "reclaim 可续：lease_expired 仅 fence，不判死；独立死亡证据才 reclaim；enqueue_resume/P3 续跑"
      - "bridge health-miss 不杀自有桥；仅独立死亡证据（进程退出/sidecar 死）才重启"
      - "f34e 无 terminate（terminate_calls=0；rootStrict 只升级/等待人类）"
      - "读面只观察：/state、/session、/session/status 无 reclaim/终态副作用"
      - "comm /healthz 诚实 unknown 不覆盖真实采样；桥列表/status 带 canonical 轴"
      - "器械自检：注入可检索、reload timeOrigin 变化、DOM 锚命中>0、PID/端口 owner 一致"
    artifacts: ["judge.json", "selfcheck.json", "evidence/*"]
    fail_classification: "自检不成立/观测未发生 -> UNDECIDABLE；逐环不满足 -> FAIL；全满足 -> PASS"
  P3:
    name: closeout
    criteria:
      - "四值归并（PASS/FAIL/BLOCKED/UNDECIDABLE）；run-scoped 唯一证据目录"
      - "按适配器记录的 PID 树精确清理自有实例；禁按名/端口模糊杀；不触共享核/桥/活栈"
      - "残差登记"
    artifacts: ["result.json", "phases.jsonl", "time_wall.json", "cleanup.json"]
evidence:
  - "test_reports/anyaforger_full_wiring/lived/BLOCKED.md"
  - "test_reports/anyaforger_full_wiring/lived/manifest.md"
  - "test_reports/anyaforger_full_wiring/verify.md"
```

> 注：当前 registry `.opencode/skills/mdlt-machinery/references/recipes.yaml` 中**无** `anyaforger_full_wiring_live`（检索 `anyaforger` = False）；按 mdlt-machinery 规则「未注册或版本不符 → 拒绝执行」。V1 不在本次写面内新增 registry/manifest 正本（写边界仅 `test_reports/anyaforger_full_wiring/**`），故 manifest 仅落 job 目录，实际执行登记 **BLOCKED**（见 `BLOCKED.md`）。
