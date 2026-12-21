# 部署计划（V7 修订）— 一次性部署窗口 · 不执行重启

- 断面：2026-12-05（V7 修订，按末端 verifier 要求重写）
- 性质：**计划文档**。不执行任何重启；不改产品代码；不写 `public/`/共享 DB。部署与最终验收归主线程 / 人类。
- 三值口径：已落盘 / 待部署 / 待验证。
- 角色：中层语义层 / group lead（文档整合）。

## 0. 前置事实（部署前必读）

- 共享栈当前（只读基线）：核 23336=pid37500、桥 8770=pid27576、HSG 8779=pid39180；外部 dev 栈 `start_dev` pid3004 / electron pid23732 在跑（**其可能管理核/桥生命周期**）。
- 所有修复均**已落盘待部署**，无 schema 迁移（DB 兼容）。
- **不自行重启**；本计划只给条件、顺序、复算、回退。

## 1. 修复总表（统一：修复→文件→需重启进程→回退→复算→健康→失败回退点）

| ID | 修复 | 代码文件 | 需重启的进程 | 回退开关/命令 | 部署后复算命令 | 健康检查 | 失败回退点 |
|---|---|---|---|---|---|---|---|
| **D1** | 读模型增量投影（`iter_unprojected`/`max_rowid`/流式单事务） | `readmodel/projector.py`、`readmodel/test_ld1_incremental.py` | **核** | `EUREKA_READMODEL_FULL_REBUILD=1`；还原 `wave1/L-D1/projector.py.orig` | 1M cold catch_up（<120s、峰值 RSS<400MB、applied=1,001,000）；100k cold；空摊<5ms；增量1k | `/healthz` 200；`/session?limit=1` 200 | 还原 orig + 重启核；回退读模型 |
| **D2** | healthz O(1) 计数缓存 | `event/gateway.py`、`event/store.py` | **核** | 保留 `count_events()` 权威；还原 `wave1/L-FixP/orig/*.orig` | 99k `/healthz` p50<5ms；cache==独立 COUNT（append/terminal/dedupe） | `/healthz` counters 形状 | 还原 orig + 重启核 |
| **D3** | `_readmodel_catch_up` 账本签名门 | `session/router.py` | **核** | `EUREKA_ROUTER_READMODEL=0`；还原 `wave1/L-FixP/orig/router.py.orig` | 99k `/session?limit=1` warm p95<100ms；账本不变 catch_up=0；+1 事件→1 次 | list/status 200；busy/idle 形状 | 还原 orig + 重启核 |
| **L-KM**（D-LKM-1） | prompts 热缓存有界 512 | `session/execution.py`、`session/config.py` | **核** | `EUREKA_PROMPT_CACHE_MAX=0`；还原 `wave1/L-KM/orig/*.orig` | prompts cap=512；cap=0 旧行为；会话功能正常 | 会话 prompt 正常 | 还原 orig + 重启核 |
| **L-MSG**（D-LKM-2） | 消息有界热窗口 512 + durable 分页回读 | `session/execution.py`、`session/config.py`、`test_lmsg_message_hot_window.py` | **核** | `EUREKA_SESSION_MESSAGES_HOT_MAX=0`；还原 `wave1/L-MSG/.orig` | get_history 完整（10000 条）；常驻消息有界；prompt 逐字节等价；cap=0 回退 | `/message` 历史可读 | 还原 orig + 重启核 |
| **D-LR-1** | 终态暂存、内容先冲刷（修 assistant 直播 ordering loss） | `u0_http_bridge.py::_stream_events` | **桥** | 无运行时开关；还原 `wave3/L-DLR/u0_http_bridge.py.orig` 或 `git apply -R` | 20+ 回合直播回显 ratio 1.0；渲染 vs DB 计数一致；`DROPPED(settled)=0` | `/healthz` 200；SSE 正常 | 还原 orig + 重启桥 |
| **L-BM-bridge** | `_message_cache` 过期即删+上限512 | `u0_http_bridge.py` | **桥** | 还原 `wave1/L-BM/*.orig` | `_message_cache`≤512；过期键被删 | `/healthz` 200 | 还原 orig + 重启桥 |
| **L-BM-aep** | `_released_tokens`256/`_migrations`1024/`_scale_events`512 | `aep/controller.py`、`aep/pool.py` | **核（AEP pool/controller 在核进程；shard worker 由核重拉）** | 还原 `wave1/L-BM/*.orig` | 容器≤上限；total 单调；counters 不变 | 核 `/healthz` 200；shard 正常 | 还原 orig + 重启核 |
| **L-BM-forest** | `forest.ts audit` 上限 1000 | `模块12_集群树可视化/src/domain/forest.ts` | **模块12 dist 重建 + Cherry 重载** | 还原 `wave1/L-BM/*.orig` + 重建/回退 dist | audit≤1000；clear→0 | 集群树渲染正常 | 回退 dist + Cherry 重载 |
| **C1-U1m** | manifest 同进程并发安全（RLock+唯一 tmp） | `模块1_治理事件日志/u1_ledger_manifest.py` | **写账本进程下次加载生效（核/桥/治理进程按实际导入；不单独重启）** | 还原 `wave1/L-C1/*.orig` | 并发 manifest 无损坏（RED 4 错→GREEN 0 错）；47 passed | 账本写入成功 | 还原 orig |
| **C2-F34** | not_found 不落审计（防 JSONL 无界） | `modules/模块0_核适配层/time_wall_grant.py`、`modules/模块i_EurekaProkaryon/session/builtin_tools.py` | **核**（`builtin_tools` 在核执行面导入 `time_wall_grant`） | 还原 `wave3/L-C2/orig/time_wall_grant.py.orig` | `time_wall_grants.jsonl` 不再因无 grant 增长；expired/already_consumed 仍记；110 passed | bash 工具正常 | 还原 orig + 重启核 |

> **更正（vs 旧版 §2）**：旧版「仅核」不完整。**桥**需重启（D-LR-1、L-BM-bridge）、**模块12 dist + Cherry 重载**（L-BM-forest）、**AEP 在核进程**（L-BM-aep）。本表为准。

## 2. PACK-HR（发布闸门，未修，阻断打包）

| 项 | 内容 |
|---|---|
| 缺口 | `cherry-studio-v1.9/.../before-pack.js:172-183` `RUNTIME_MODULES` 缺 `模块5_独立评测调度`；`u0_http_bridge.py:11166` 在 `run_bridge()` **裸导入** `模块5_独立评测调度`。 |
| 后果 | 打包产物启动桥时 `ModuleNotFoundError` → **桥崩、app 不可用**。 |
| 修复（待授权） | 在 `RUNTIME_MODULES` 加 `'模块5_独立评测调度'`（属 F44-E 打包批 / cherry 受控写面）。 |
| 闸门规则 | **PACK-HR 未修并通过打包冒烟前，不得产出/发布安装包**。本战役不改（等授权）。 |

## 3. 部署后复算（完整清单）

1. **D1**：1M cold catch_up（<120s / RSS<400MB / applied=1,001,000）；100k cold；空摊<5ms；追加 1k 只 apply 1k。
2. **D2**：99k `/healthz` p50<5ms；cache==独立 COUNT。
3. **D3**：99k `/session?limit=1` warm p95<100ms；账本不变 catch_up=0。
4. **L-KM**：prompts cap=512；cap=0 回退。
5. **L-MSG**：10000 条 get_history 完整；常驻消息有界；prompt 逐字节等价；cap=0 回退。
6. **D-LR-1**：≥20 回合 assistant 直播 ratio 1.0；渲染 vs DB 计数一致；`DROPPED(settled)=0`；100+ 回合（分段）不退化。
7. **L-BM**：桥 `_message_cache`≤512；AEP 容器≤上限且 total 单调；forest audit≤1000。
8. **C1-U1m**：并发 manifest 无损坏（单测 47 passed）。
9. **C2-F34**：`time_wall_grants.jsonl` 无 not_found 增长（110 passed）。
10. **回归**：`pytest readmodel/test_readmodel.py session/test_session_status_scale.py session/test_healthz_counters.py session/test_execution.py session/test_lmsg_message_hot_window.py modules/模块0_核适配层/test_u0_http_bridge.py modules/模块0_核适配层/test_f37_terminal_fallback.py`（>300 用例，分片跑）。

## 4. 部署顺序 · 执行责任 · 停机预期

| 步 | 动作 | 执行者 | 停机预期 |
|---|---|---|---|
| 0 | 备份当前核/桥进程与日志；记录 owner PID | 人类/Cherry | 0 |
| 1 | 停 Cherry（或让其受控重启栈）→ 停桥 → 停核（按 PID 树精确，勿按名） | 人类 / Cherry / `start_dev` | 桥 ~秒级；核 ~秒级 |
| 2 | 启动核（加载 D1/D2/D3/L-KM/L-MSG/L-BM-aep/C2-F34） | 人类 / `start_dev` | 核就绪 ~10–30s（首次冷投影可能更久） |
| 3 | 启动桥（加载 D-LR-1/L-BM-bridge） | 人类 / `start_dev` | 桥就绪 ~秒级 |
| 4 | 重建模块12 dist + 重载 Cherry（forest） | 人类 / 构建脚本 | 重建分钟级 |
| 5 | 按 §3 复算 + §5 验收 | 人类 + 独立 verifier | — |
| 6 | C1-U1m：下次写账本进程加载（无需专门重启） | 自动 | 0 |

- **总停机预期**：核+桥重启 ~30–60s（不含 dist 重建）；dist 重建另计。
- **协调**：外部 `start_dev`(pid3004) 可能管理与重启核/桥——**必须与外部栈协同**，由其 `--replace` 或统一窗口执行；本战役不单方重启（§4.15 N-A）。

## 4g. Wave 5 治理硬化（U1 / U3 / U5p）— 已落盘（独立 verifier PASS）

| ID | 修复 | 代码文件 | 需重启进程 | 回退开关 | 部署后复算 | 验收判据 |
|---|---|---|---|---|---|---|
| **U1** | 共享账本跨进程锁（msvcrt/fcntl，append+manifest 同临界区，有界等待 10s，超时显式错误） | `模块1_治理事件日志/u1_governance_ledger.py` | 写账本进程下次加载（核/桥/治理，按实际导入） | `EUREKA_LEDGER_SHARED_WRITE=0`（旧行为）；`EUREKA_LEDGER_LOCK_WAIT_S` | 6 进程×150 → 丢行=0、manifest 一致；锁超时显式错误；崩溃无死锁 | 无丢行/无死锁/超时显式 |
| **U3** | 终态双上限(7d/2000)+durable 回退读；awaiting TTL(24h) 标记不自动拒绝；`_durable_tail` 增量尾读 | `模块3_控制面闸门/submission_store.py` | 控制面闸门进程（核/治理） | `EUREKA_SUBMISSION_RETENTION=0` / `EUREKA_AWAITING_HUMAN_TTL_S=0` / `EUREKA_DURABLE_TAIL_INCREMENTAL=0` | 3000→2000；淘汰后 durable 可读；TTL 标记且仍可 decide；尾读 ratio≈1 | 有界/不自动拒绝/增量 |
| **U5p** | 终态 LRU+TTL(2000/24h)；周期清理接入既有 60s reconciler（无新定时器）；tombstone 不复活 | `模块0_核适配层/u0_subagent_state.py`、`u0_http_bridge.py` | **桥**（周期看护） | `EUREKA_SUBAGENT_EVICTION=0` | 2050→2000；周期 swept；tombstone=unknown/archived 非 requested；非终态保留 | 有界/清理生效/不复活 |

- **独立 verifier**：全 PASS；写面完整性 PASS（仅声明文件，`public/` 窗口内 0 改动）；回归 52 passed。
- **残差**：U5p 集群树 UI「已归档」标签需改 `模块12`（本波写面外，follow-up；后端 tombstone=既有 `unknown` 枚举，不阻塞）。
- **装置卫生**：`test_u1_shared_write.py` import 时向 `sys.modules` 注入 `模块0_核适配层` 桩，**同进程合并跑会导致 U0 套件 ModuleNotFoundError（显示为 CJK mojibake）**；必须**按模块分进程**跑（`52 passed`）。
- 本波**未重启共享栈**；U1/U3/U5p 于下一次协调部署窗口一并生效。

## 5. 失败回退点与回滚命令

| 级别 | 触发 | 动作 |
|---|---|---|
| 单修复回退 | 某复算项 FAIL | 还原该修复 `.orig`（见 §1）→ 重启对应进程 → 复算 |
| 整体回退 | 核/桥启动失败或大面积异常 | 停新栈 → 还原全部 `.orig` → 启动旧栈 → 健康检查 |
| 读模型降级 | D1/D3 异常 | `EUREKA_READMODEL_FULL_REBUILD=1` 或 `EUREKA_ROUTER_READMODEL=0`（降级内存路径，非读模型） |
| 消息/缓存降级 | L-KM/L-MSG 异常 | `EUREKA_PROMPT_CACHE_MAX=0`、`EUREKA_SESSION_MESSAGES_HOT_MAX=0` |
| 发布阻断 | PACK-HR 未修 | 停止打包，不发布 |

- 验收判据（部署后）：§3 全项通过 + `/healthz` 200 + `/session/status` busy/idle 形状不变 + 无孤儿 + 无新崩溃/假死。

## 6. verifier 不一致项与限制登记（不掩盖）

1. **PACK-HR**：发布阻断，未修（等授权）。见 §2。
2. **旧版 §2「仅核」矛盾**：已在本 V7 §1 更正（桥 / dist+Cherry / AEP 在核）。
3. **旧版 §3 复算项缺失**：已补全 D-LKM-2 历史完整性、D-LR-1 直播回显、1M catch_up、C1 并发、C2 JSONL（本 §3）。
4. **C1 多进程共享账本限制**：`u1_governance_ledger._append` **无进程锁**；6 进程同写会丢行（win32 追加非原子）。**支持拓扑 = 每实例独立账本单写者**（`start_dev.py:3539`）；**共享账本多进程写入不支持**（设计级，需人类裁决后加文件锁）。
5. **L-R2 资源违规事实**：Wave 3 L-R2 前端全栈 turn 段 **avail 瞬态下探 5643.3MB < 6144MB 硬门**（未崩溃，已登记为违规观察项）。**后续不得在低资源窗口重复全栈 soak**：spawn 前 avail≥8192、运行期监控、跌破 6144 立即停手落 partial。
6. **设计级未决（未修）**：U3 submission 无保留期 / awaiting_human 无超时；U5p 子会话无淘汰；U1 多进程（见 4）。需人类裁决后立项。
7. **覆盖未满**：L-R2 Monaco 未物化、治理卡/三族未触发（UNDECIDABLE）；D1 1M cold 88.3s（内存已降，一次性成本）。

## 7. 边界声明

- 本文件仅计划；**未执行重启**、未改产品代码、未写 `public/`/共享 DB。
- 部署与最终验收归主线程 / 人类；PACK-HR / 共享重启 / U3/U5p/U1 设计级待授权。
