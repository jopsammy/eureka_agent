> **⚠️ SUPERSEDED（2026-11-20 V2）**：本文件是 V1 启动前复核，其 provider「默认降级」
> 基线已被 `GROUP_CONTRACT_V2.md` **作废**（现行 = 默认 fail-closed）。现行复核见
> `INDEPENDENT_REVIEW_V2.md`；原文保留仅作历史回溯。

# start_dev 无痛启动 — REVIEW（启动前独立复核）

> 目的：在动手前逐条复核主线程给出的 8 条「已发现事实」，区分「确认 / 修正 / 不可判定」，
> 并冻结组级语义基线。复核方式 = 读 `start_dev.py` / `STARTUP.md` / `serve.py` /
> `bridge_guardian.py`，并实测当前端口与 provider 前提。**不改代码。**

## A. 逐条复核

| # | 主线程事实 | 复核结论 | 证据 |
|---|---|---|---|
| 1 | 末尾 `dev.wait()` 前台无限阻塞 | **确认** | `start_dev.py:1391-1393`（现文件行） |
| 2 | dev stdout/stderr 走 PIPE + tee，断管道风险 | **确认** | `start_dev.py:1320-1325`、`tee()` 882-892 |
| 3 | 无 detach/foreground/status/json；无幂等；默认 cleanup 可能清同端口 dev | **确认** | argparse 1074-1090；`cleanup()` 175-187；调用 1241 |
| 4 | 启动异常/中断无统一 finally | **确认** | 无 try/finally；仅 KeyboardInterrupt 包住 `dev.wait()` 1391-1394 |
| 5 | `wait_port*` 每 0.5s 调 netstat 子进程 | **确认** | 190-213（`port_owner` 148-164） |
| 6 | HSG 8779 不在编排内 | **确认** | 全文件无 `8779` / `serve.py` 引用；`serve.py:500-515` 支持 `--port/--bridge-url` |
| 7 | 8779 桥口不随实例（默认 8781） | **确认（且当前实际桥 8770）** | `serve.py:68` 默认 8781；当前 8779 `/api/hsg/snapshot` 200；主线程说明其 bridge=8770 |
| 8 | 当前实例端口/进程 | **确认** | 实测：5232=5160、9392=22648、23392=22648、8770=23188、23336=10508、8779=11108 |

## B. 复核中发现的新事实（影响方案）

1. **provider apiKey 当前为空**：`read_provider_config()` 抛
   `ProviderConfigError: Cherry-deepseek.options.apiKey 缺失/为空`。默认 prokaryon 路径
   会在 preflight 直接 exit 2，dev 不会启动。
   ⇒ 功能验证必须用 `--legacy-kernel`（不读 provider）；默认 prokaryon 路径只能验证
   「父快速返回 + 显式失败 + 无孤儿」，并标 `BLOCKED(provider_apiKey_absent)`。
2. **`bridge_guardian.py` 在工程根**（不是模块0 目录）；`SharedBridgeSupervisor`
   提供 `owned_bridge` / `request_stop()` / `terminate_owned_bridge()`，只终止自有桥。
   ⇒ 清理可安全复用，不碰 attach 的共享桥。
3. **offset 71 已登记并 RELEASED**（R17 W16）：5244/9404/23404/23405/8782 当前空闲；
   `runtime_ports_dev-71.json` 为陈旧（bridge 8782），attach 8770 后会刷新。
4. **F40 适配器按 `Popen` 子树采样 RSS**：重载 dev（electron ~1.4GB）会触发
   `resource_rss_high`。历史已有「DUT-detached topology / DUT outside adapter case tree」先例。
   ⇒ 重载 DUT 用「detached 启动，探针立即退出」分离；观测用轻量探针；如实记录资源。
5. **8779 现有 summary 200，`/api/hsg/snapshot` 200**（bridge 可达）。attach 路径可实测。

## C. 组级结论（冻结）

- 采用「默认 detached + 状态文件 + 幂等 + 显式清理」方案；`--foreground` 保留旧行为。
- 默认不再自动清场（这是本次要修的误杀点）；`--force/--replace` 才清，且只按本实例
  PID 树 / 端口 owner。
- HSG 使用 `actual_bridge_port`；8779 已健康且桥语义一致则 attach；spawn 用
  `EUREKA_HSG_PORT`（默认 8779）以便测试不碰 11108。
- 核永不清理（含 owned）；沿用 F701 策略。

## D. 未闭合 / 残余

- ~~provider apiKey 空：默认 prokaryon 端到端功能验证 `BLOCKED`（非本变更引入）。~~
  **第二轮更新（2026-11-20）**：该口径作废。实测 `apiKey` 字段存在但 len=0；默认 prokaryon
  已改为**降级启动**（WARN + provider.status=absent + state.degraded），dev/UI 起来、模型
  不可用；仅 `--require-provider` fail-loud。功能验证改用**默认 no-key 路径（offset 72）**，
  不再以 `--legacy-kernel` 代替。
- 双父并发启动无跨进程锁：残余，child 端口检查会 fail-loud（不静默）。
- HSG 8779 归属识别：无唯一身份端点；shared 桥（base 8770）按语义允许 attach，
  非 base 桥要求全局 hsg 记录匹配，否则 WARN 不杀不伪造。

## E. 第二轮复核新增事实（2026-11-20）

1. **provider**：`provider.Cherry-deepseek.options.apiKey` 存在、类型 str、`len=0`；
   `baseURL` 非空（27 字符）。→ 属于“凭据未绑定”，应按缺省降级处理，而不是“配置损坏”。
2. **默认命令实测**（offset 72，未加 `--legacy-kernel`）：旧代码 1.6s 失败
   `shared bridge kernel mismatch`；根因 = `probe_shared_bridge` 在 per-instance sidecar
   缺席时构造的 attach 载荷不含 `kernelBaseUrl`，prokaryon 核一致性检查误 fail-closed。
   修复 = 读桥 `/healthz` 的 `data.kernelBaseUrl` 作为实际身份（不重启桥）。
3. **status**：dev-59 无 state 文件（启动器早于本功能），默认 `--status` 按 tag=dev-default
   报 absent 是**正确行为**；但需要 offset 通道：`EUREKA_SPECTRUM_OFFSET=59` 只读回退
   `runtime_ports_dev-59.json`（pid 22648 存活）→ healthy。陈旧 dev-default runtime_ports
   （pid 27360 已死）不复活。
4. **offset 72**：vite 5245 / cdp 9405 / api 23405,23406 预检 FREE；已登记 OFFSET_REGISTRY；
   测试后停止释放。

## F. 第二轮组级结论

- 默认 no-key = **degraded（不是 failed）**：父 22s 返回、dev/UI 端口就绪、HSG summary 200、
  核复用 23336、无 key 注入；满足“无痛启动”的启动可用性，但**模型能力明确不可用**。
- `--require-provider` = 需要模型可用时的显式阻断路径。
- status = 按 offset 寻址 + runtime_ports 只读回退；默认 absent 不代表“没有 dev”。
- 证据以 `final2_set*`（40 case）为准；旧 `final_set7` 作废。
