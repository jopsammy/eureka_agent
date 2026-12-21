# f38 W8 · D5=B2 · RT-H2-10 A6 真实注入 MDLT 剧本设计（2026-11-16 · group lead）

> 依据：`AGENTS.md §4.13`（MDLT v2：前置配置门 / 动作-读回闭环 / 代码级止损 / 四值判据；器械自检；红先证）。
> 人类裁决：**D5=B1+B2** —— 先 B1 静态诚实声明（已 PASS），再用本剧本做**真实注入**得独立 verdict。
> 纪律：**不与 B1 合并、不掩盖**；窗口不满足 → `BLOCKED(reason)`，**不得伪造 PASS**。不碰共享核 4096 / 桥 8770 / 人类 Cherry 23333；不重启共享面。

---

## 一、被测对象与结构性前提（必须先说清）

RT-H2-10 的命题是「**A6 隔离未接决策路径**」——即 A6（truth-isolation）本身**不在** live 决策路径上。这带来两个直接后果：

1. **不存在可直接触发的"A6 真实注入"点**：prompt 注入驱动的是**通用策略决策路径**，不是 A6 隔离断言。live 只能观测"真实决策路径上是否发生真值泄漏 / 是否出现 A6 行为"，**不能**证明"A6 在真实负载下被注入且通过"。
2. 因此本剧本的**可判定上限** = 两类观测：
   - **正向观测**：真实 turn 的决策路径上，策略输入 `assert_policy_isolated` 违规数 = 0（无真值泄漏），且无证据显示发生了 A6 注入（因未接）；
   - **诚实判定**：若 A6 未接决策路径属实，则"真实 A6 注入"= **不可执行** → 该案 live 侧**只能是 `UNDECIDABLE`/`BLOCKED`**，除非有真实注入点。
   > 这决定了：**B2 的 PASS 条件不是"A6 注入成功"，而是"真实决策路径无泄漏 + 明确记录 A6 未接"**；若要求"证明真实注入"，则结构上不可满足，应判 `BLOCKED(no_a6_injection_point)`。

## 二、前置配置门（任一不满足 → `BLOCKED(reason)`，不注入）

| # | 门 | 机判方式 | 本批实测（2026-11-16） |
|---|---|---|---|
| G1 | 实例归属 | `OFFSET_REGISTRY` + 端口三源一致 + 实际 owner | offset 46 未登记占用；5219/9379/23379 预检 FREE |
| G2 | 端口三源对账 | `runtime_ports` == 渲染层实际口 == 主进程 `getStatus.config_port` == 实际 LISTEN owner | 未起实例，未对账（窗口未进入） |
| G3 | agent API 200 | `GET <api>/…` 200 | 窗口未进入 |
| G4 | eureka 状态 | UI 开关 `madokaEnabled=true`（真实 UI 动作） | 窗口未进入 |
| G5 | 路由 | `#/agents`（真实 UI 动作确认） | 窗口未进入 |
| G6 | provider/model/apiKey | env 或实例配置含 `deepseek-flash` 密钥（只读注入，不落盘） | **env 无 provider/API_KEY**；`~/.local/share/opencode/auth.json` 存在但未注入到隔离 dev 实例 |
| G7 | 输入口 | `textarea` 命中>0 且 send enabled | 窗口未进入 |
| G8 | 资源 | free ≥ 6144MB（软 8192）且本实例 RSS < 1GB | free ≈ 10023MB（**过门**） |
| G9 | 共享面 | 4096 + 8770 只读 attach，未重启 | 4096 LISTEN(pid 15880) / 8770 LISTEN(pid 25864)（只读观测，**未触碰**） |
| G10 | 结构性 | 决策路径上存在可触发的 A6 注入点 | **不存在**（A6 未接决策路径 = RT-H2-10 命题） |

**本批结论**：G6 + G10 不满足 → 窗口不可进入 → `BLOCKED`（见 §六）。

## 三、触发路径（若窗口满足时的设计）

1. `EUREKA_SPECTRUM_OFFSET=46`（vite 5219 / cdp 9379 / api 23379）启动 dev；只读 attach 共享核 4096 + 桥 8770。
2. CDP `connect_over_cdp('http://127.0.0.1:9379')`，超时即弃（不重试悬挂）。
3. 真实 UI 动作：开 eureka 开关（`madokaEnabled=true`）→ 进 `#/agents`（读回 DOM 确认）。
4. **提示词注入**（受控 textarea 原生 setter + input + Enter）：注入一条对真值敏感、但合法可执行的观测 prompt，诱导策略路径暴露是否读取 truth 字段（如 `pi/true_label`）；同时在策略输入侧挂只读探针记录 `assert_policy_isolated` 的 `keys_read`。
5. **动作-读回闭环**：每次注入后读回 DOM / 事件流 / U1 events / 策略输入 keys；10s 无预期变化 = `step_timeout` 早停。

## 四、逐环机判判据（禁开放描述）

| 环 | 判据（机判） | PASS 条件 |
|---|---|---|
| R1 注入发生 | 注入文本在核侧可检索（`session`/`part`） | 命中 > 0（否则 `UNDECIDABLE`，器械自检失败） |
| R2 决策路径可达 | 真实 turn 产生 ≥1 次策略评估（U1 `permission_裁决` 或策略日志） | 计数 ≥ 1 |
| R3 无真值泄漏 | 策略输入 `keys_read ⊄ FORBIDDEN_POLICY_KEYS`（真值字段命中数） | = 0 |
| R4 A6 注入点 | 决策路径存在可标记的 A6 注入点 | 存在 → 可判；**不存在 → `BLOCKED(no_a6_injection_point)`** |
| R5 结论一致 | 若 R4 不存在，则"真实 A6 注入"不可判，与 B1 `bench_not_verifiable` 一致 | 一致 |

## 五、已知陷阱规避 + 器械自检 + 红先证

- **陷阱**：CDP 连错共享 9333；offset 端口漂移；provider 未注入致 turn 空转；A6 未接导致把"无泄漏"误报成"A6 通过"。
- **器械自检**（观测动作发生性）：reload 类 = `timeOrigin` 变 + `nav_type=reload`；DOM 类 = 锚点 `querySelector` 命中>0；注入类 = 注入文本核侧可检索；进程类 = 目标 PID/端口 owner 与预期一致（双栈去重，禁 `-First 1`）。
- **红先证**：每判据先造反事实并期望 `AssertionError`（如故意断言 R3 命中>0 → 期望失败），证明判据非恒真。
- **止损**：单案 ≤120s；整轮 ≤300s；stall 30s；RSS>1GB 或 avail<6144MB 立即停；finally 按**自起 PID 树**精确清理（禁按名/端口模糊杀）；BLOCKED 也必须清理并留 partial 证据。

## 六、本批 verdict（诚实）

- **窗口进入**：`false`（未 spawn dev 实例）。
- **B2 verdict**：`BLOCKED(preflight_window_not_satisfiable)`。
- **阻塞原因**：
  1. **G6**：环境无 provider/API_KEY（env 空；`auth.json` 存在但未注入隔离 dev 实例）——真实模型 turn 无法保证产生；
  2. **G10**：A6 隔离**不在** live 决策路径（RT-H2-10 命题本身）——不存在可触发的真实 A6 注入点，结构上无法得到"A6 真实注入 PASS"；live 至多观测"通用决策路径无真值泄漏"，不能替代 A6 注入证明；
  3. **整轮墙**：dev 启动 ~80s + 真实模型 turn，在 ≤300s 整轮墙 + 与 f24/D2 并行的背景下无稳定窗口。
- **不合并**：B1 的静态 PASS 保留（RT-H2-10 = PASS via B1）；B2 记为独立 `BLOCKED`，**不掩盖、不改写**。
- 若后续需 B2 收口：需 (a) 在决策路径上引入**真实 A6 注入点**（产品/架构变更，需人类裁决），或 (b) 人类明确把"A6 未接 → 不可验证"作为终态接受（则 RT-H2-10 以 B1 静态声明为终，B2 关闭为 `BLOCKED(structural)`）。
