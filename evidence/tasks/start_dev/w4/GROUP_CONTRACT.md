# start_dev 无痛启动 — 组级契约（w4）

> 中层 = start_dev 无痛启动 group lead。本契约冻结组级基线；叶按此消费；中层负责整合/验收/
> 残差，不自闭合；独立验收另派叶。

## 1. 组级交付物

| 交付物 | 落点 | 消费者 |
|---|---|---|
| start_dev 编排改造 | `start_dev.py` | 人类启动 / agent 命令启动 / 测试探针 |
| 启动说明 | `STARTUP.md` | 人类 / agent |
| 变更档 | `.trae/documents/20261120_模块0_start_dev无痛启动与HSG托管.md` | 审查 / 回滚 |
| 证据与报告 | `test_reports/start_dev/w4/{REVIEW.md,REPORT.md,evidence/**}` | 主线程 / 独立验收叶 |

## 2. 语义基线（冻结）

1. 默认 detached；`--foreground` 旧行为；`--json` 机器可读；`--status` 只读；`--stop` 精确停。
2. 父→子：`DETACHED_PROCESS|CREATE_NEW_PROCESS_GROUP`；stdout/stderr 文件；stdin DEVNULL；
   **禁 PIPE**；父 ≤120s（step/stall 30s）健康后退出。
3. state：`test_reports/instances/<tag>/start_dev_state.json`，含
   `pid/child_pid/parent_pid/status/ports/bridge/kernel/hsg/logs`；原子写 + 心跳。
4. 幂等：健康即 `already_running`（不杀）；占用非健康 = 显式 fail；仅 `--force/--replace`
   可按本实例 PID/端口 owner 清理。禁止按名杀。
5. 清理：异常/中断 finally 精确清理 dev / 自有桥 / 自有 HSG；永不杀核；不杀共享桥与他实例 HSG。
6. 端口热路径：纯 socket；owner 仅冷路径。
7. HSG：`--port 8779 --bridge-url http://127.0.0.1:<actual_bridge_port>`；已健康且语义一致
   → attach；失败 WARN + 状态可见，dev 可继续。`EUREKA_HSG_PORT` 仅诊断覆盖。
8. 既有 `--self-iteration/--no-kill/--scope/--kernel-backend/--legacy-kernel/--require-kernel`
   语义不倒退；不动 bridge/kernel 安全红线。

## 3. 基线事实（复核后的现状）

- dev-59：vite 5232 / cdp 9392 / api 23392 / kernel 23336(pid 10508) / bridge 8770(pid 23188)；
  HSG 8779(pid 11108, bridge 8770) 由主线程临时启动。**测试不得触碰。**
- provider `Cherry-deepseek.options.apiKey` 当前为空（2026-11-20 实测 len=0）。
  **第二轮契约变更（权威）**：默认 prokaryon 遇 provider absent **不再 fail-loud**——
  `WARN + provider.status=absent + state.status=degraded`，dev/UI 继续；不注入空 key/
  不继承外层 key/不伪造模型可用；显式 `--require-provider` 才 fail-loud；配置 malformed /
  条目缺失 / baseURL 非法 / provider 契约缺失仍 fail-loud。功能验证应使用**默认 no-key
  降级路径**（offset 72）；`--legacy-kernel` 仅作对照。旧口径「默认 fail-loud + 仅 legacy 验证」
  由本节作废（原文保留于上行供回溯）。
- offset 71 已登记且 RELEASED：vite 5244 / cdp 9404 / api 23404,23405 / bridge 8770(shared)；
  HSG 默认 8779 attach；HSG spawn 验证用 `EUREKA_HSG_PORT=8789`（仅测试）。
- offset 72（第二轮领用）：vite 5245 / cdp 9405 / api 23405,23406；用途 = 默认 no-key
  detached 验证；测试后 `--stop` 释放。

## 4. 验收

- 静态 + --help + --status + detached/duplicate/stop/HSG/异常清理 全绿（经 F40）。
- 当前 dev-59 / 8770 / 23336 / Cherry 前后 owner 不变（证据逐项）。
- 红先证四类（detach/duplicate/cleanup/HSG）。
- 独立验收叶盲复核（不自签）。

## 5. 失败回退

- 任一步失败 → 只清理 offset 71 自起 PID 树 + 自有 HSG(8789)；不重启共享面。
- 代码回滚点：本变更前 `start_dev.py` 快照；证据目录保留 partial。

## 6. 窗口

- 单 case ≤120s，整轮 ≤300s（F40）；重载 dev 启动以 DUT 脱离 case 树的方式观测，探针轻量。

## 7. 第二轮冻结条款（2026-11-20，权威）

1. **provider absent 默认降级**：`apiKey` 缺失/为空 → `ProviderCredentialAbsent` →
   `WARN + state.status=degraded + provider.status=absent`，继续起 dev/UI；不注入空 key /
   不继承外层 key / 不伪造模型可用；`--require-provider` 才 fail-loud。
2. **冷启无 key**：仍尝试起核；失败则 `WARN + kernel.status=failed`，dev/UI 仍尽量启动；
   不伪造核健康。当前环境实测走复用已健康核 23336。
3. **status / offset**：`--status` 按 `EUREKA_SPECTRUM_OFFSET` 寻址；无 state 时仅对
   **pid 仍存活**的实例只读回退 `runtime_ports_<tag>.json`；dev-default absent 是正确行为。
4. **attach 身份**：`probe_shared_bridge` 用 `/healthz` 的实际 `kernelBaseUrl` 核对桥目标核，
   sidecar 缺席不再导致 prokaryon 误 fail-closed；不重启共享桥。
5. 验收证据以 `evidence/final2_set*/`（40 case）为准；`final_set7_prokaryon_precondition`
   已 `SUPERSEDED`。
