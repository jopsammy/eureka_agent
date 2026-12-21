# R15 W1-E14 · incidents

> 本文件只登记本叶执行中出现的事件与归因；**不把测试侧缺陷写成产品红/绿**。

## I-1 隔离核首启 not-ready：model ref 与 provider 名不匹配（测试装置缺陷，已修）

- 现象：`run_e14.py --start-kernel` 首次 `kernel_start_failed … EUREKA_SHARD_DOWN: 分片 shard-1 就绪协议非法`；`kernel-data/logs/kernel_e14.log` 只有
  `[exec] listening http://127.0.0.1:23334 shards=0 state=not-ready(EUREKA_SHARD_DOWN: …)`。
- 探针（`instrument/diag_worker.json`）：以真实 inline gateway 单独拉起 `aep.shard_worker`，first stdout 为空，stderr 尾部：
  `ProviderContractError: provider_contract_provider_missing: provider 契约中不存在 provider：deepseek`。
- 归因：本叶把 `EUREKA_MODEL_REF` 误设为 `deepseek:deepseek-flash`（该值是 `EUREKA_KERNEL_DEFAULT_MODEL`，不是 provider contract 的 ref）；
  contract 内 provider 名为 `Cherry-deepseek`。`start_dev.py` 的既有口径是
  `EUREKA_MODEL_REF=Cherry-deepseek/deepseek-v4-flash` + `EUREKA_KERNEL_DEFAULT_MODEL=deepseek:deepseek-flash`。
- 处置：`kernel_launcher_e14.py` 改为 `SD.PROKARYON_DEFAULT_MODEL_REF`（复用 start_dev 既有注入机制；key 仅进 env，不打印/不落盘）。
- 性质：**测试装置缺陷（D-T2）**，不是产品缺陷；未改产品代码。

## I-2 独立桥首启失败：必须 `-m` 包上下文（测试装置缺陷，已修）

- 现象：`python u0_bridge_standalone.py` 直接脚本启动 → `ImportError: attempted relative import with no known parent package`
  （`u0_kernel_adapter` 内部相对导入 `from .exceptions import …`）。
- 处置：改为 `python -m 模块0_核适配层.u0_bridge_standalone`（cwd=`modules`，PYTHONPATH 含 `modules`）。
- 性质：测试装置/启动方式缺陷（D-T2），非产品。

## I-3 桥 kernel_backend 落下 `opencode` / `default_model=null`（测试装置配置缺陷，已修）

- 现象：桥 8772 READY，但 `/healthz.kernel_backend={backend:opencode, base_url:23334, source:canonical, default_model:null}`；
  前置门要求 `prokaryon` + `deepseek:deepseek-flash`。
- 处置：`--env EUREKA_KERNEL_BACKEND=prokaryon` + `--env EUREKA_KERNEL_DEFAULT_MODEL=deepseek:deepseek-flash` 后重起本叶自有桥（guard/bridge 精确 PID）。
- 性质：测试装置配置缺陷（D-T2/D-T3），非产品。

## I-4 无效案 32/53（测试侧，未计判据）

- `ui_anchor_zero_no_render_defect_claim` ×9、`sample_wall` 55s ×6 + 53.9s ×1、`route_mismatch` ×4、`child_cherry_map_missing` ×3、空 reason（无 status）×9。
- F40 侧：`BLOCKED(resource_avail_low)` ×6、`STALL` ×3（c12/c15/c40，adapter 30s 无 heartbeat）、其余 PASS。
- 处置：如实标 invalid，不写成产品红/绿；valid 21 用于 A-2/A-3。

## I-5 资源门触发（未越权注入）

- campaign 期间系统 avail 最低 **5829MB**（<6144）；run 前置门与 F40 均 `BLOCKED(resource_avail_low)`，**未注入**。
- 处置：等待外部内存释放后重试；未压过资源门，未 >5min。

## I-6 原生泵 churn（产品观察，仅登记，不作 A-2/A-3 归因）

- `terminalNativeUnavailable=3678`、`terminalPumpReconnects=5753`、`sseWriteDrops=522`；`terminalPumpGaveUp=0`、
  `terminalHistoricalSuppressed=0`、`terminalPumpCursorModes.last-event-id=1867`（E6/E10 cursor 已避免全量回放）。
- 该 churn 影响「终止清 busy 到达时间」（帧后 +0.2s…+8.1s），但 **未进入 post_idle 关键路径**（见 README §3.2）。
- 未在本叶修产品；列入残余（README §7 U-3）。

## I-7 采样 TIME_OUT（样本级，非产品红）

- 6 例 `sample_wall_55s` / 1 例 53.9s：探针内部 sample wall 到点，`child_kernel` 为空；UI/路由/注入前置仍 PASS。
- 3 例 adapter `STALL`（c12/c15/c40）：30s 无 heartbeat，case wall 75–77s；F40 记为 STALL，不写产品红/绿。
