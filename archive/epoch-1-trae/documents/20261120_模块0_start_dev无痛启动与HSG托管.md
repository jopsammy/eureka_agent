---
timestamp: "2026-11-20 03:40:00"
issue_id: "模块0-20261120-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/start_dev.py"
  - "d:/eureka_agent/STARTUP.md"
  - "d:/eureka_agent/test_reports/start_dev/w4/REVIEW.md"
  - "d:/eureka_agent/test_reports/start_dev/w4/GROUP_CONTRACT.md"
  - "d:/eureka_agent/test_reports/start_dev/w4/REPORT.md"
affected_modules: ["模块0"]
---

# start_dev 无痛启动与 HSG 星轨托管

## 第一章：问题分析

### 问题现象

1. **命令不返回（P0）**：`start_dev.py` 末尾 `dev.wait()` 为前台无限阻塞。agent 用命令运行器
   启动时，父进程永不返回，命令超时/会话呆滞；人类桌面终端则长期占用一个窗口。
2. **PIPE 断流风险**：dev 的 stdout/stderr 走 `subprocess.PIPE` + tee 线程。父进程退出 /
   管道断裂时，子进程可能 EPIPE 或写阻塞，形成半死实例。
3. **无幂等/无状态入口**：无 `--detach/--foreground/--status/--stop/--json`；重复启动不知道
   已有健康实例，默认 `cleanup` 会按本实例端口整树终止——同端口现有 dev 被误杀。
4. **异常无统一清理**：启动期异常 / KeyboardInterrupt 没有统一 `finally`；已 spawn 的
   dev / 自有桥 / HSG 可能残留。
5. **端口等待热路径开销**：`wait_port` / `wait_port_any` 每 0.5s 调 `port_owner`（每次一个
   netstat 子进程），慢且与「热路径零子进程」的既有修复原则相悖。
6. **HSG 8779 不在编排内**：`serve.py` 8779 从未由 start_dev 启动；`HsgEntry` summary 失效，
   点击只弹「星轨页未启动」。
7. **8779 桥口不随实例**：HSG 默认 `--bridge-url http://127.0.0.1:8781`（旧固定口）；当前实例
   实际桥是 8770（dev-59），必须用 `actual_bridge_port`。
8. **provider 凭据缺失 = 整个启动失败**（2026-11-20 主线程复核）：`Cherry-deepseek.options.apiKey`
   为空时默认 prokaryon 在 preflight fail-loud，`python start_dev.py` 启不来 dev。对“无痛启动”
   而言这是错误的默认——缺模型凭据应降级（dev/UI 起来、模型不可用），而不是拦住启动。
9. **status 缺少实例寻址契约**：`--status` 只读本 tag 的 state；现有 dev-59 无 state 文件时
   报 absent，易被误读为“没有 dev”。

### 影响范围

- 模块0 启动编排；所有依赖 `python start_dev.py` 的 agent/人类启动入口；HSG 星轨 UI 可用性。
- 不影响核 / 桥 / Cherry 的运行时契约；不改 `public/`、`.anchors/`、H14、f37 四锚。

### 根因分析

- 设计期把 start_dev 当作「人类前台调试器」，没有区分「前台长驻」与「agent 命令需返回」。
- 幂等判定缺失：只按端口占用/清场处理，没有实例状态（pid/ports/status）这一层。
- HSG 是后来接入的独立 `serve.py`，未纳入 start_dev 编排。
- provider 被建模为“启动前置硬条件”，而未区分「配置损坏」与「凭据未绑定」。

## 第二章：修复方案

### 方案描述

1. **默认 detached 启动**：父进程以 `DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP`
   重启自身为 child（内部 foreground），stdout/stderr 重定向到实例目录文件、stdin=DEVNULL，
   **禁用 PIPE**；父等待就绪（≤120s，步进/停滞 30s）后打印 JSON/人类摘要并退出。
   `--foreground` 保留旧前台调试行为。
2. **实例状态文件**：`test_reports/instances/<tag>/start_dev_state.json`，含
   `pid/child_pid/parent_pid/status/ports/bridge/kernel/hsg/provider/logs`，原子写 + 心跳；
   父进程最终摘要另落同目录 `start_dev_parent_result.json`（含 elapsedMs/health）。
3. **幂等**：同 tag 已有健康实例 → `already_running`（退出 0，不起新、不清场、不杀）。
   进程存活但非健康 → 显式 `unhealthy` 保留现场（不起第二个同 tag child）；端口占用但无
   健康实例 → 显式 fail 保留现场；`--force` / `--replace` 才允许按本实例 PID/端口 owner 清理。
4. **统一清理**：`run_foreground` 以 `try/finally` 持有运行时注册表；异常/中断/失败按本实例
   记录的 PID 树精确清理 dev、自有桥、自有 HSG；**永不杀核**（含本脚本自起的 prokaryon 核，
   沿用既有策略）；不杀 attach 的共享桥/他实例 HSG。
5. **端口等待热路径**改纯 socket `port_listening`；owner 仅用于清理/诊断。
6. **HSG 托管**：桥就绪后以 `serve.py --port 8779 --bridge-url http://127.0.0.1:<actual_bridge_port>`
   启动；8779 已健康且桥语义一致 → attach 不重复；HSG 失败 → WARN + 状态可见，dev 可继续。
   支持 `EUREKA_HSG_PORT` 诊断覆盖（默认 8779）。
7. **`--status` / `--stop`**：只读状态 / 精确停止本实例 PID 树与自有桥/HSG。`--status` 按
   `EUREKA_SPECTRUM_OFFSET` 寻址；无 state 时对**仍存活**实例只读回退 `runtime_ports_<tag>.json`
   （陈旧投影不复活）。
8. **provider 缺失默认降级**：`apiKey` 缺失/为空 → `ProviderCredentialAbsent`；默认 WARN +
   `provider.status=absent` + `state.status=degraded`，继续起 dev/UI；**不注入空 key / 不继承
   外层 key / 不伪造模型可用**。显式 `--require-provider` 才 fail-loud。配置 malformed /
   条目缺失 / `baseURL` 非法 / provider 契约缺失仍 fail-loud。冷启无 key：仍尝试起核；
   若核失败则 WARN + `kernel.status=failed`，dev/UI 仍尽量启动（不伪造核健康）。
9. **attach 身份用实际健康载荷**：`probe_shared_bridge` 读 `/healthz` 的 `data.kernelBaseUrl`
   核对桥目标核，修复“per-instance sidecar 缺席 → 无法核对 → prokaryon 误 fail-closed”。

### 替代方案与否决理由

- **只加 `--detach` 而不改默认**：不满足「agent 默认启动不卡死」的目标，否决。
- **默认仍自动清场**：正是本次要修的误杀来源；改为显式 `--force/--replace`，否决默认清场。
- **父进程也长期存活并当 supervisor**：与 agent 命令返回目标冲突；改为 child 内守护线程
  （桥 supervisor 原本就在进程内），父只做就绪握手。
- **HSG 继续固定 8781**：与当前实例桥口不一致，星轨数据错源，否决。
- **provider 缺失继续 fail-fast**：与“无痛启动”目标冲突，否决；改为默认降级 + 显式
  `--require-provider` 阻断。

### 风险评估

- 默认行为由「端口占用即清场」改为「显式 fail」——**行为变更**，已在 STARTUP.md 说明；
  老用户可用 `--force` 恢复清场。
- provider absent 默认降级后，模型不可用是**预期降级**（state/UI 可见），不是静默成功；
  需要可调用模型的验收应使用 `--require-provider`。
- Detached 子进程与现有 `py_compile`/测试入口兼容；F40 采样其 case 树，重载 dev 可能触发
  `resource_rss_high`，测试以「DUT 脱离 case 树 + 轻量观测探针」执行并如实记录。
- 重复启动竞态（两父同时 spawn）未做跨进程锁，保留为残余（child 端口检查/存活非健康判定
  会令其显式失败，不静默）。

## 第三章：实现步骤

- [x] 1. `start_dev.py`：新增 detached/status/stop/json/force/replace/require-provider 参数与入口分发。
- [x] 2. `start_dev.py`：新增实例状态（原子写 + 心跳）、父结果文件、HSG 全局记录。
- [x] 3. `start_dev.py`：`wait_port`/`wait_port_any` 改 socket，支持 dev 早退中止。
- [x] 4. `start_dev.py`：把原启动主体改为 `_startup_and_wait(args, state)`，注册运行时资源；
      `run_foreground` 统一 `try/finally` 精确清理。
- [x] 5. `start_dev.py`：桥就绪后托管 HSG（attach / spawn，使用 actual_bridge_port）。
- [x] 6. `start_dev.py`：provider 缺失默认降级 + `--require-provider`；status runtime_ports 回退。
- [x] 7. `start_dev.py`：attach 用 `/healthz` 实际 kernelBaseUrl 核对桥目标核。
- [x] 8. `STARTUP.md`：detached 默认、status/offset、provider 降级、HSG 与行为变更说明。
- [x] 9. `test_reports/start_dev/w4/**`：契约、探针、证据、报告。

## 第四章：预期效果

### 验证方式

- 静态：`python -m py_compile start_dev.py`、`--help`、`--status --json`（只读）。
- **默认 no-key detached（offset 72，无 `--legacy-kernel`）**：
  父进程返回；state=`degraded`、`provider.status=absent`、`credential_present=false`；
  dev vite/api/bridge 起来；8779 `/api/summary` 200；child/dev env 无 `DEEPSEEK_API_KEY`、
  有 `EUREKA_PROVIDER_ABSENT=1`；kernel 复用 23336（或如实 failed）；重复启动
  `already_running`；`--stop` 只清 offset 72。
- `--require-provider`：显式 fail-loud（非零、无 dev、无孤儿）。
- `--status` offset 契约：`EUREKA_SPECTRUM_OFFSET=59` → tag=dev-59 / offset=59 /
  source=runtime_ports / healthy；默认 dev-default → absent；只读不改文件。
- 红先证：provider-absent degraded、`--require-provider` fail、detached 默认、duplicate、
  stop、HSG、cleanup 均先反事实后正向。
- 全部正式执行经 F40 `test_entry_adapter.py`；证据落
  `test_reports/start_dev/w4/evidence/final_set*/**`（含 `CODE_HASH.txt`）。

### 回滚方案

- 回滚 `start_dev.py` 到本变更前快照
  `test_reports/start_dev/w4/start_dev.py.pre_change`
  （sha256 `6c675e9539673dd0a6a86c18801dddfb7c2f89fcbf1ca50127a18ea3cb5d8fe5`），
  删除新增 state/parent_result/hsg 诊断件；
- STARTUP.md 恢复原「一键启动」段；HSG 恢复为外部手动启动。

### 结果

**已完成（2026-11-20，第二轮 provider 补完）**：最终 `start_dev.py` sha256 见
`test_reports/start_dev/w4/evidence/CODE_HASH.txt`（每个 final_set 均带同值副本）。

- **默认 no-key detached 真实结果 = `degraded`（非 failed）**：父进程 ~22s 返回；
  state `provider.status=absent / credential_present=false`；dev vite/api/bridge LISTEN；
  HSG 8779 summary 200；kernel 复用 23336(10508, reused=true)；child/dev env 无 key
  （`EUREKA_PROVIDER_ABSENT=1`）。该结果证明默认命令可起 dev/UI，但**模型不可用**。
- `--require-provider`：显式失败（非零、无 dev、无孤儿）。
- `--status` offset 契约：dev-59 可见（source=runtime_ports），dev-default absent；只读。
- 全量 F40 证据与计数见 `test_reports/start_dev/w4/REPORT.md`；当前 dev-59 / 共享桥 /
  核 / HSG 11108 全程 owner 不变。
- 冷启无 key 的核行为：启动器尝试起核；若失败则 `WARN` + `kernel.status=failed`，
  dev/UI 仍尽量启动（不伪造）。本环境实测走**复用已健康核**路径。
