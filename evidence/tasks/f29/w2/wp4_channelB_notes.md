# f29 WP4 通道 B 说明（offset 21）· 含共享核资源事故登记

> 日期：2026-11-03 · 执行者：f29 WP4（GL-S5-W1-PLAN 委派）
> 终态证据：`wp4_channelB.json`（verdict=PASS，22/22 红先证）。
> 诚实边界：env 真实生效 = `当前不可判定`（共享核未按新代码 spawn）。

## 一、两轮执行摘要

| 轮 | 时间 | dev-21 | 结果 | 说明 |
|---|---|---|---|---|
| R1 | 00:44–00:52 | 起 → 采证 → 清 | 部分 | 共享核 4096（pid 34132）在 R1 期间死亡；UI mask 读因 React 状态时序出现一步滞后；offline 三态全绿 |
| R2 | 00:57–00:59 | 起 → 采证 → 清 | **PASS** | 4096 已由 guardian 自动恢复（pid 32628）；22 条判据 RED=AssertionError / GREEN=PASS |

## 二、R1 共享核死亡（资源事故，必须先登记）

- 现象：00:47:32 起 `probe_miss`（miss=1，随后重置）；00:50:02 起连续 miss；`GET :4096/api/health` 连接拒绝；旧核 pid **34132 已死**（`Get-Process` 确认）。
- 归因（可复算证据）：
  - 死亡前系统可用内存：dev-21 起后 **availMB 2927 → 4070**（`wp4_dev21_prestate.json` 记录启动前 9526；启动后实测低于 §4.16 硬门 6144）。
  - guardian 事件：`spawn_gate_denied availMB=3684/4643/4514/4240/4436 requiredMB=6144`（attempt 1–5），全部被资源护栏拒绝 → 不是「重启被拦」，而是**旧核先死、护栏拒绝立即补起**。
  - 无 `kernel exited` 显式事件（guardian 只观测 `/api/health`）；`kernel_stderr.log` 尾部为 `MaxListenersExceededWarning` 堆栈，未见 OOM 明确断言。
- 处置（未越权）：**立即精确终止本支线 dev-21（PID 30628 / 树）**，不触碰 4096/8770/23333；内存回升后 guardian 于 **00:56:16** 自动 `respawn_ok`，新核 **pid 32628**，`state=ready`、`/api/health` 200。
- 结论与红线：
  1. **本支线未主动 kill/restart 共享核**；无 `taskkill` 命中 34132/32628/39560/38440（清理仅按本实例 PID 树）。
  2. 事故触发条件 = **两套 dev + 多个 agent 会话并存时的内存压力**；符合 §4.16「avail < 6144 即停手不叠加」的既有风险模型。R1 已被及时止损。
  3. **共享核 owner 前后不一致由 guardian 自动恢复造成**（34132 → 32628），不是本支线重启；此差异必须在三值与报告中如实登记。
- R2 复跑前置：avail 12505MB（≥6144），boot 后 10018MB（≥6144）；R2 期间 4096 owner 恒为 32628。

## 三、三态结果（R2，终态证据）

| 模式 | loads 语义 | context_paths 含源 | masked_paths | projection_paths | token | kernel_env |
|---|---|---|---|---|---|---|
| mask | 源全 masked / 不 included | 否 | 12 | 0 | 139 | `OPENCODE_DISABLE_PROJECT_CONFIG=1` |
| dual_projection | 源全 projection / 不 included | 否 | 0 | 12 | 142 | 同上 + `EUREKA_MASK_MODE=dual_projection` + `EUREKA_MASK_SOURCES_READONLY=1` |
| compat | 源全 included | 是 | 0 | 0 | 624 | `{}` |

- 设置页只读读取（不点 Apply）：三态 `effMask` 分别 = `mask` / `dual_projection` / `compat`，`effSource=project`；均来自 `test_reports/instances/f29-wp4/wp4-*` 临时根。
- 器械自检：CDP target `http://127.0.0.1:5194/#/settings/eureka`、origin 5194、owner 双栈去重（5194=8928 / 9354=39556 / 23354=39556 / 4096=32628 / 8770=39560 / 23333=38440）、DOM 命中 rootInputs=1 / effectiveNodes=1。
- 红先证：22 条判据两跑制全部成立（RED=AssertionError、GREEN=PASS）。

## 四、env 真实生效：`当前不可判定`

1. 共享核 4096 本轮**未按新代码 spawn**：当前 guardian 进程 **8348 于 2026-11-01 启动**（旧代码），其 `spawn` 事件无 `maskEnvKeys` 字段（见 `kernel_standalone_events.log` 00:56:11 `spawn`）——直接证明新增注入边未参与本次核 spawn。
2. 工程根 `.eureka/config/settings.json` **不存在**（本轮禁写），默认 = compat。即使新 guardian 立即 spawn，`kernel_env` 也应为 `{}`。
3. 因此本轮只能判「计划层 + guardian 透传（单测）+ UI 读取」；**不得写成「核侧屏蔽已生效」**。
4. 下一窗口验法见 `wp4_spawn_chain.md` §四。

## 五、清理

- R1 launcher 30628 / R2 launcher 8928：`taskkill /PID <本实例> /T /F` 精确终止，无按名清场。
- 三口：5194 / 9354 / 23354 **closed**（两轮均验）。
- 共享面：8770 owner 39560、人类 Cherry 23333 owner 38440 前后一致；4096 owner 由 guardian 自动恢复为 32628（事故登记，见 §二）。
- free：R1 启动前 9526MB → R1 清后 12509MB；R2 启动前 12505MB → R2 清后 12226MB。
