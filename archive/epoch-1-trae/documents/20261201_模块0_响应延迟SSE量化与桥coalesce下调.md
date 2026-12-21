---
timestamp: "2026-12-01 00:00:00"
issue_id: "模块0-20261201-01"
status: "修复中"
related_files:
  - "D:/eureka_agent/modules/模块0_核适配层/kernel_guardian.py"
  - "D:/eureka_agent/modules/模块0_核适配层/u0_bridge_standalone.py"
  - "D:/eureka_agent/modules/模块i_EurekaProkaryon/session/http_api.py"
  - "D:/eureka_agent/modules/模块i_EurekaProkaryon/session/router.py"
  - "D:/eureka_agent/modules/模块0_核适配层/u0_capacity_params.py"
  - "D:/eureka_agent/modules/模块0_核适配层/u0_http_bridge.py"
  - "D:/eureka_agent/test_reports/perf_resp_20261130/wave2/leafC/leafC_probe.py"
affected_modules: ["模块0", "模块i_EurekaProkaryon"]
---

# 响应延迟调优——核 SSE 交付量化下调 + 桥写合并（coalesce）下调

> 叶：Leaf-C（P1a-6 核 SSE 量化下调 + P1a-7 桥 coalesce 下调）。**只做隔离验证，不重启共享栈**（共享重启由 lead 批量执行）。
> 元纪律 Zero/lelouch 已召回；本文件为 rules-6 变更档（先写后改）。

## 第一章：问题分析

### 问题现象
- delta 端到端流式已开（Wave-1 P0），但每一帧从「服务端 appended_at_ms」到「客户端 SSE 收到」之间存在**固定量化延迟**，来源三处叠加：
  1. 核 SSE 轮询：`http_api.py:267` `EUREKA_SSE_POLL_MS` 默认 50ms（空闲轮询 `EUREKA_SSE_IDLE_POLL_MS` 500ms）；
  2. 核 router 全局合并：`router.py:271` `EUREKA_ROUTER_GLOBAL_COALESCE_TTL_MS` 默认 50ms、`:275` `EUREKA_ROUTER_GLOBAL_REFRESH_MS` 默认 50ms（`_global_active_interval_s`），child 发现 `EUREKA_ROUTER_DISCOVERY_INTERVAL_S` 默认 0.5s（`:243`）；
  3. 桥写合并泵：`u0_capacity_params.py:119` `EUREKA_BRIDGE_COALESCE_FLUSH_MS` 默认 20ms（每 20ms 批量 sendall 一次）。
- 三者叠加使「帧附加时刻 → 客户端可见」多出 ~50–75ms 量级（Wave-1 基线记录「桥交付 ≈45ms」）。
- 这些都是**调度量化**，不改变模型 TTFT，也不影响正确性；可通过 env 下调收紧，属低风险时延优化。

### 影响范围
- 仅影响 SSE 事件交付节拍（流式首字/增量可见延迟、子会话发现时延）。
- 不影响：模型调用、事件内容、落账、token 统计、治理/规则/skill 加载、终止语义。

### 根因分析
- 量化延迟 = `SSE 轮询周期 + router 合并 TTL/刷新周期 + 桥 coalesce 批刷周期` 的多级串联。
- 每个周期是「最坏一个周期、平均半个周期」的量化拉长；将 50→20、20→10 可将尾部量化压低约一半。
- **P1a-7 桥发前 GET**（`u0_http_bridge.py:7122 await fetch_session_state`）：用于 send 前捕获本 run 起点 `run_start_seq`（BP-4 / R15 语义：**send 前必须有 run 作用域起点**，否则 await send 期间到达的新 run 事件会被归到上一 run，旧 run 吞新 run）。评估结论：**不能安全移除**——它是 run 作用域正确性的前置条件，移除/缓存会导致新 run 事件串到旧 run（假闭合风险）。禁止为降 ~17ms 冒语义风险；本档**不改**该处（仅保留评估证据）。

## 第二章：修复方案

### 方案描述
- **核侧（P1a-6，add-only env 注入）**：在 `kernel_guardian.py` `ProkaryonBackendStrategy.prepare_env`（`:1356`）的 `env.update({...})` 中追加下调后的核 env：
  - `EUREKA_SSE_POLL_MS=20`
  - `EUREKA_ROUTER_GLOBAL_COALESCE_TTL_MS=20`
  - `EUREKA_ROUTER_GLOBAL_REFRESH_MS=20`
  - `EUREKA_ROUTER_DISCOVERY_INTERVAL_S=0.15`
  每行带注释与回滚说明（删行即旧默认）。
- **桥侧（P1a-7 coalesce，add-only env 注入）**：共享桥 pid 39292 的父进程 = `u0_bridge_standalone`（guard），桥子进程 env 由 `u0_bridge_standalone.run_guard`（`:1372`）的 `child_env` 决定。在该处 `child_env.setdefault("EUREKA_BRIDGE_COALESCE_FLUSH_MS", "10")`——`--env` 显式给定优先，未给则注入下调默认；`setdefault` 保证隔离测试可覆盖。
- **共享桥重启方式（由 lead 批量执行，本叶不重启）**：
  ```
  # 停独立桥看护 + 其桥（精确单 PID，不树杀）
  D:\miniconda3\python.exe -m 模块0_核适配层.u0_bridge_standalone --stop
  # 重新拉起（沿用现有共享桥参数；新代码 setdefault 注入 coalesce=10）
  D:\miniconda3\python.exe -m 模块0_核适配层.u0_bridge_standalone --port 8770 \
    --env EUREKA_KERNEL_BASE_URL=http://127.0.0.1:23336
  ```
  （若只想临时验证、不改代码默认，亦可直接 `--env EUREKA_BRIDGE_COALESCE_FLUSH_MS=10` 追加到重启命令；持久默认以代码 setdefault 为准。）

### 替代方案
- 直接改产品常量默认（`http_api.py` / `router.py` / `u0_capacity_params.py` 缺省值）——**否决**：env 注入更易回滚（删行/置旧值即恢复），且不动产品缺省语义与既有默认基线。
- 移除桥发前 GET——**否决**：破坏 run_start_seq 作用域正确性（见第一章根因分析）。

### 风险评估
- 下调轮询/合并周期 → 更频繁系统调用与上游拉取：隔离实测须监控核/桥 RSS（≤1GB）与 CPU 无尖峰；若退化则回退保守值。
- `EUREKA_ROUTER_DISCOVERY_INTERVAL_S` 0.5→0.15 增加 shard GET 频率（child 发现更快，负载略升）：仅影响子会话可见，不改变单回合帧正确性；实测纳入 RSS/CPU 观测。
- 桥 coalesce 20→10：批刷更勤，单次 sendall 变小，CPU/系统调用略升；实测纳入观测。

## 第三章：实现步骤

- [x] 1. `kernel_guardian.py` `ProkaryonBackendStrategy.prepare_env` env.update 追加 4 行核 env + `EUREKA_DELTA_FLUSH_MS=20`（group lead 2026-12-01 批准启用，非注释）。
- [x] 2. `u0_bridge_standalone.py` `run_guard` child_env 构造处追加 `setdefault("EUREKA_BRIDGE_COALESCE_FLUSH_MS","10")`。
- [x] 3. 隔离探针 `test_reports/perf_resp_20261130/wave2/leafC/leafC_probe.py`：起隔离核(23350)+隔离桥(8781→23350)，同回合并发采集「核直连」与「桥」SSE，逐帧记 `recv_epoch_ms − appended_at_ms`；代码级 deadline、无窗、每 run 独立 workdir、精确 PID 树清理。
- [x] 4. RED（旧默认 50/50/50/0.5 + 桥 20）vs GREEN（含 +`EUREKA_DELTA_FLUSH_MS` 有效面）跑 n≥5；记录 p50/p95、帧完整性、token 一致、RSS、CPU。
- [x] 5. P1a-5 缓存核对：确认 `prompt_assembly.py` 缓存默认开；隔离核 prompt_tokens=47127 + system 含 rules/skills + 命中省时 37.5ms。
- [x] 6. 回填实际结果（本档 + `wave2/leafC/SUMMARY.md`），待交独立验证叶复核。

## 第四章：预期效果

### 验证方式
- 隔离 RED→GREEN 同口径逐帧交付量化（核直连 + 桥），n≥5；目标 GREEN p50 落到 20–30ms 量级（RED 基线 ~45–75ms）。
- 正确性不回归：GREEN 下 started/delta/ended 齐全、无丢帧（SSE 收到帧数 ≈ DB 事件数）、message.assistant usage 与 DB 一致、RSS≤1GB、无 CPU 尖峰。

### 回退方案（单步）
- 核：删除 `kernel_guardian.py prepare_env` 中新增的 4 行 env → `u0_kernel_standalone --restart`（或注入同名「旧默认值」env 覆盖）。
- 桥：删除 `u0_bridge_standalone.run_guard` 的 `setdefault(...)` 一行 → `u0_bridge_standalone --stop` 后按原参数重启（回落 `u0_capacity_params` 默认 20ms；亦可 `--env EUREKA_BRIDGE_COALESCE_FLUSH_MS=20`）。

### 实际结果（隔离实测，2026-12-01；共享未重启）
> 完整数据表/原始 JSON/探针 → `test_reports/perf_resp_20261130/wave2/leafC/SUMMARY.md`。量化=客户端 SSE recv_ms − 帧 appended_at_ms。

- **RED**（默认 50/50/50/0.5 + 桥 20 + delta flush 120）：核 p50/p95 = **151.6/246.4**、桥 = **206.8/461.3**。
- **GREEN-suggested**（20/20/20/0.15 + 桥 10，**flush 仍 120**）：核 **142.1/428.6**、桥 **165.7/747.6** → **任务旋钮≈无收益**。
- **GREEN + `EUREKA_DELTA_FLUSH_MS=20`**：核 **41.7/2393**、桥 **76.1/2708**；逐回合 p50 核 36–47、桥 65–84 → **主导杠杆是 delta flush**，非 poll/coalesce。
- 正确性：6/6 terminal、6/6 streaming、usage 一致、桥帧数≈DB（差≤2）、prompt_tokens=47127、RSS 核~37.5MB/桥~62.7MB（≪1GB）。
- 根因：会话级 SSE 走 `fetch_events(session_id=...)`，**不经** router 全局合并；主量化=`EUREKA_DELTA_FLUSH_MS`(默认 120)。
- P1a-7 发前 GET：**不改**（run_start_seq R15 语义必需；见 SUMMARY §4）。
- P1a-5：缓存默认开，冷 42.52ms→热 5.02ms（省 37.5ms、命中 0 读盘），rules+skills 仍装配。
- **推荐**：安全集（已改入代码，收益有限）+ 有效集 `EUREKA_DELTA_FLUSH_MS=20`（**group lead 2026-12-01 批准并启用**，env 可逆；属 P0 流式微调）。目标「≤20–30ms」桥侧 p50 未完全达到（桥比核多 ~30–35ms）。
- **激活与验收（2026-12-01 共享重启后）**：guardian 37420→8352 重启；活体核 env 实测含 5 键（SSE_POLL=20/ROUTER_*=20/DISCOVERY=0.15/DELTA_FLUSH=20）+ DELTA_SINK=1 + KEY；`/api/health` ok&ready；post-restart 长答 4/4 completed + 18 delta/轮 + prompt_tokens=47127；工具回合 completed + tool.call/result=1（P0 回归 PASS）。桥 coalesce=10 仅下次桥重启生效（本波共享桥 39292 未重启，25.9h 稳定）。独立验证叶（`wave2/leafV/`）：V1–V6 全 PASS；修正 Leaf-T「tool.result 725ms=GUI 等 turn2」外推不成立（写侧 73–95ms，属核直连 replay 读路径 artifact；GUI-live UNDECIDABLE）。
- 状态：**已完成**（共享核重启 + 独立验证叶 PASS；残余 = 桥 coalesce 未在共享生效 + 共享核 pre-existing idle-flap（自 2026-11-21）非本波引入 + GUI-live 交付量化 UNDECIDABLE）。
