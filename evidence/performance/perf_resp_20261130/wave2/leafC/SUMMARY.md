# Leaf-C SUMMARY — P1a-6 核 SSE 量化 + P1a-7 桥 coalesce（隔离验证，未重启共享）

> 角色：叶（general）。元纪律 Zero/lelouch 已召回。本叶只做隔离验证与最小 env 注入改动，
> **未重启共享核/桥**（共享重启由 lead 批量执行）。自建探针/数字请独立验证叶盲复算。

## 0. 结论速览（最重要）
- **任务假设不成立**：`EUREKA_SSE_POLL_MS` / `EUREKA_ROUTER_GLOBAL_*` / 桥 `COALESCE_FLUSH_MS`
  对**会话级 SSE** 的交付量化影响**可忽略**（RED 152ms → GREEN-suggested 142ms）。
  - 原因①：会话级 SSE 走 `service.fetch_events(session_id=...)`（`http_api.py:1095`），
    **不经过** router 全局合并（`EUREKA_ROUTER_GLOBAL_*` 只对**跨聚合**无 `session_id` 流生效）。
  - 原因②：真正的主量化来自 **delta 写合并周期** `EUREKA_DELTA_FLUSH_MS`（`execution.py:130` 默认 120ms）。
- **实测主导杠杆 = `EUREKA_DELTA_FLUSH_MS`**（120→20）：核交付 p50 **152→~42ms**、桥 **207→~76ms**；
  delta 行数无明显放大（受模型 chunk 节拍 ~125ms 支配）。属 P0 流式微调，**需人类/lead 裁决**后才可
  落共享（已在 `kernel_guardian.py` 注入点留注释行，默认未启用）。
- P1a-7 桥发前 GET：**不改**（run 作用域语义必需）。
- P1a-5 缓存：**默认开且生效**，命中省 37.5ms、0 读盘，rules+skills 仍装配（prompt_tokens 47127）。

## 1. 代码改动（add-only、env 可回退）
| 文件 | 位置 | 改动 | 回滚 |
|---|---|---|---|
| `modules/模块0_核适配层/kernel_guardian.py` | `ProkaryonBackendStrategy.prepare_env` env.update | 注入 `EUREKA_SSE_POLL_MS=20` / `EUREKA_ROUTER_GLOBAL_COALESCE_TTL_MS=20` / `EUREKA_ROUTER_GLOBAL_REFRESH_MS=20` / `EUREKA_ROUTER_DISCOVERY_INTERVAL_S=0.15`（+ 注释掉的 `EUREKA_DELTA_FLUSH_MS=20` 待裁决） | 删这几行并重启核（回落 http_api.py:267 / router.py:271/275/243 / execution.py:130 缺省） |
| `modules/模块0_核适配层/u0_bridge_standalone.py` | `run_guard` child_env（:1372 后） | `child_env.setdefault("EUREKA_BRIDGE_COALESCE_FLUSH_MS","10")` | 删该行；`--env` 显式优先 |

### 共享桥重启方式（lead 批量执行；本叶已核实当前共享桥父进程=独立看护）
```
# 共享桥 pid 39292 的父进程 = u0_bridge_standalone（guard pid 40180, --port 8770 --env EUREKA_KERNEL_BASE_URL=http://127.0.0.1:23336）
# 停看护+其桥（精确单 PID，不树杀）→ 重起（新代码 setdefault 注入 coalesce=10）
D:\miniconda3\python.exe -m 模块0_核适配层.u0_bridge_standalone --stop
D:\miniconda3\python.exe -m 模块0_核适配层.u0_bridge_standalone --port 8770 --env EUREKA_KERNEL_BASE_URL=http://127.0.0.1:23336
```
（核重启：`u0_kernel_standalone --restart --port 23336 --backend prokaryon --truth-db ... --provider-contract ... --model-ref Cherry-deepseek/deepseek-v4-flash`；若批准 flush 杠杆，先取消 `kernel_guardian.py` 注释行。）

## 2. 隔离 RED→GREEN 实测（量化=客户端 SSE recv_ms − 帧 appended_at_ms；同机）
隔离核 23350 + 隔离桥 8781→23350，prompt 经桥发送，同回合并发采集「核直连 SSE」与「桥 SSE」。
每 run n=6（诊断 n=2/4），代码级 deadline，无窗，按自身 PID 树精确清理。

| run | 核灰env | 桥coalesce | delta flush | 核交付 p50/p95 (n) | 桥交付 p50/p95 (n) | 备注 |
|---|---|---|---|---|---|---|
| **RED**（red.json） | 默认(50/50/50/0.5) | 20 | 120(默认) | **151.6 / 246.4** (118) | **206.8 / 461.3** (116) | 基线 |
| GREEN-suggested（green.json） | 20/20/20/0.15 | 10 | 120 | 142.1 / 428.6 (120) | 165.7 / 747.6 (120) | **任务旋钮≈无收益** |
| **GREEN+flush20**（gflush20.json） | 20/20/20/0.15 | 10 | **20** | **41.7 / 2393** (124) | **76.1 / 2708** (123) | 主导杠杆；逐turn p50 核36–47、桥65–84 |
| GREEN+flush40（gflush40.json） | 20/20/20/0.15 | 10 | 40 | 64.2 / 592.7 (88) | 86.6 / 888.0 (87) | 折中 |
| 诊断 dbase（仅核直连，n=2） | 默认 | 20 | 120 | 135.6 | 197.3 | 复核 |
| 诊断 dflush（n=2） | 默认 | 20 | 20 | 56.6 | 90.2 | 证 flush 因果 |

- p95 巨大尾部（2.4–2.7s，个别 turn 单帧 17s）来自**偶发模型/上游停顿**（单帧 appended 后迟迟收不到），
  与旋钮无关；p50 稳定。turn6(gflush20)/t5 有一次模型流中断（DB 与桥一致缺 `text.ended`，非桥侧丢帧）。

## 3. 正确性 / 背压（GREEN+flush20）
- 6/6 terminal；6/6 streaming（started/delta/ended 齐全）；bridge `message.assistant.usage` 与 DB 一致。
- 无系统性丢帧：桥收到帧数 ≈ DB 事件数（差 ≤2，为 post-send 过滤/去重边界）。
- prompt_tokens **47127**、cache.read **46976**（每条 turn 一致）→ system 含 `.eureka/rules`+skills。
- RSS：核 max ~37.5MB、桥 max ~62.7MB（≪1GB）。CPU 单点采样 ~0（采样法粗，未见尖峰迹象；avail 全程 ~8.0–9.0GB 稳定）。
- `EUREKA_DELTA_FLUSH_MS` 120→20 的 delta 行数无明显放大（red ~19–21 vs flush20 ~22 行/轮；受模型 chunk 节拍支配）。

## 4. P1a-7 桥发前 GET：**不改**
- `u0_http_bridge.py:7118-7135`：send 前 `await fetch_session_state` 捕获 `run_start_seq` 并
  `_bp4_run_start_seq_record`（BP-4 / R15：**send 前必须有 run 作用域起点**，否则 await send 期间到达的
  新 run 事件会被归到上一 run——旧 run 吞新 run，假闭合）。移除/缓存会破坏 run 作用域正确性；
  且该 GET 在 send **前**、不计入帧交付量化。**为降 ~17ms 冒语义风险：不做。**
- 桥 coalesce 下调（20→10）已落地注入点（见 §1）；对会话级交付有 ~10ms 级贡献（残余为主）。

## 5. P1a-5 装配缓存（核对，默认开）
- `prompt_assembly.py` `_cache_enabled()` 默认 **True**（`EUREKA_PROMPT_ASSEMBLY_CACHE` 缺省开）。
- 冷 42.52ms / 热 **5.02ms** → 命中**省 37.5ms**；命中 `_read_text` 调用 **0**（冷 11）；输出逐字节相等。
- system 文本 88037 字符，含 `Instructions from:`（rules）与 `<available_skills>`（skills）。
- 隔离核实测 prompt_tokens **47127**、cache.read 46976 → rules+skills 确实进入 system。

## 6. 推荐最终 env（待 lead/人类裁决后按需合并 + 一次重启生效）
- **安全集（本批已改入代码，低风险、收益有限、对跨聚合/子会话发现有益）**：
  `EUREKA_SSE_POLL_MS=20` · `EUREKA_ROUTER_GLOBAL_COALESCE_TTL_MS=20` · `EUREKA_ROUTER_GLOBAL_REFRESH_MS=20` · `EUREKA_ROUTER_DISCOVERY_INTERVAL_S=0.15` · 桥 `EUREKA_BRIDGE_COALESCE_FLUSH_MS=10`。
- **有效集（强烈建议，但属 P0 流式语义 + 需人类批准）**：在安全集基础上加 `EUREKA_DELTA_FLUSH_MS=20`
  （激进，核 p50 ~42 / 桥 ~76）或 `40`（折中，核 ~64 / 桥 ~87）。
- **目标物**：任务预期「≤20–30ms」在**桥侧 p50 未完全达到**（桥比核多 ~30–35ms）；核侧用 flush20 可达 ~42ms，
  更低需 flush~10 + 更小桥 coalesce（未测，系统调用上升，需另行评估）。按 p50 交付诚实口径：
  安全集≈无改善；+flush20 后核/桥 p50 分别 ~42/76ms（相对 RED 152/207 显著下降）。

## 7. 回滚（单步）
- 核：删除 `kernel_guardian.py prepare_env` 新增 4 行（及如启用的 flush 行）→ `u0_kernel_standalone --restart`。
- 桥：删除 `u0_bridge_standalone.run_guard` 的 `setdefault(...)` 一行 → `--stop` 后原参数重启（或 `--env EUREKA_BRIDGE_COALESCE_FLUSH_MS=20`）。

## 8. 未做 / 未决
- 共享核/桥**未重启**（未在本叶落地）；共享核 pid 期间由守卫健康抖动 31548→29292（pre-existing，**非本叶**；桥 39292 未动、仍 up）。
- p95 长尾（模型/上游偶发停顿）与个别回合模型流中断未深挖（属模型侧，非交付旋钮）。
- 未测 flush10 / SSE_POLL10 / 更快组合；dpoll(SSE_POLL=1) 因并行 sidecar 撞车未完成（已改每-run 独立 workdir，非必需）。
- 独立验证叶盲复算：待拉起。

## 9. 证据路径（本目录）
`leafC_probe.py`（探针）· `red.json` / `green.json` / `gflush20.json` / `gflush40.json` / `dbase.json` / `dflush.json`（原始）· `cache_check.py/.json` · `_report.py` / `_inspect.py` / `_correctness.py`（分析）· `*.log`（kernel/bridge stdout/stderr）。
