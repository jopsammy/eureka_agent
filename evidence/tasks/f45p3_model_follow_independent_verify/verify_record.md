# 独立验证记录：prompt 换 provider 跟随 / 回合内冻结

- 角色：独立验证叶（对抗性；不采信实现叶测试）
- 日期：2026-12-10
- 人类唯一判据（逐字）：「在agent运行回合期间是同一provider，但在再次人类输入并改变provider后，应该跟着改变」
- 验证文件：`modules/模块i_EurekaProkaryon/session/test_verify_model_follow_adv.py`（新增；仅验证，不改 execution.py）
- execution.py MD5（验证期间不变）：`edcea1e9cdbff7945993c0268c9b2bf8`
- 验证文件 MD5：`0ae4c4710f118650050a44d9ddb6af9e`

## 一、结论（四值，不压扁）

| 场景 | 判定 | 关键证据 |
|---|---|---|
| A 终态(completed)→新 prompt 换 provider | PASS | 本轮 resolve=新 provider/model；`sess.model` 更新 |
| B 终态(interrupted)→同上 | PASS | interrupt 202/terminal_reason=interrupted；下回合 resolve=B |
| C 终态(failed)→同上 | PASS | terminal_reason=failed+error_code=model_auth_error；下回合 resolve=B/completed |
| D 终态 bind(B)→不带 model prompt→用 B；durable/读面可见 B | PASS | 内存 frame 立即 B；prompt 后 durable model.selected=B；重建后读面 B |
| E1 重建(模拟重启)→prompt 带新 provider→跟随 | PASS | 重建后 resolve=C，`sess.model`=C |
| E2 终态 bind(B)→重建→**不带 model** prompt | **FAIL vs 理想（R-1 确认）** | 重建 model 回退旧 A；prompt 实际用旧 A（见 §三） |
| F 终态→带新 model prompt ×24 压力 | PASS | 0 EUREKA_SESSION_TERMINAL；seq 连续 0..N；每 run 恰 1 terminal；opener<model.selected<terminal 稳定 |
| G busy 冻结 + 同 provider 排队 | PASS | 改 provider=409 且绑定不半更新；同 provider=202 入队，排队回合仍用当前绑定 |
| H 非终态(idle) prompt 带 model 变更 | PASS | 生效；事件顺序 = model.selected 先于 opener（原语义） |
| I 事件/投影一致性 + 幂等 | PASS | 真实 ReadModelProjector 首投影全 applied、rm_terminal 生成、水位到 max；重放全 skipped（幂等、无重复）；重放 model=C |
| J 回归子集 | PASS | 见 §二 |
| 红先证 | PASS | 旧顺序对关闭 run 直接 append 绑定事件 → EUREKA_SESSION_TERMINAL；当前路径绿 |
| execution.py 未改 | PASS | 进程内/外部 MD5 均 = `edcea1e9...`（无持久改动需还原） |

## 二、回归（J）执行结果

- `session/test_execution_agent_bind.py` + `test_prompt_model_follow.py` + `test_run_revival.py` + `test_history_terminal_normalization.py`：**34 passed**
- `模块0/test_f45_p3_bridge_agent.py` + `模块0/test_u0_http_bridge.py`：**107 passed**（需 `NO_PROXY=127.0.0.1,localhost`；见 §四环境说明）
- 本验证文件：**12 passed**

## 三、R-1 影响面评估（不美化）

R-1 = 终态 `bind_agent(model B)` 的 durable 落账被延到**下次 prompt 的 opener 之后**（`deferred_binding_events`，纯内存暂存）。影响：

1. **进程重启即丢失**：终态 bind 后若进程重启，重建从 durable 读回 → 回退出生/旧 model（实测 A），且暂存丢失；
2. **下回合不带 model 的 prompt 用旧值**：E2 实测 resolve=(pa,ma) 而非 B；
3. **不影响**：终态 bind 后**同进程内**下回合（D 绿）；终态下回合**带 model**（A/B/C/E1 绿）——因为请求体新 model 会重新写内存与 durable。
4. 语义对比：修复前终态 bind 会**直接** EUREKA_SESSION_TERMINAL（bind 失败）；现为「同进程可用、跨重启回退」——是 deferred 方案引入的已知残余，非核心跟随路径回归。

两个方案（供人类裁决，本验证不选 B、不实施）：
- **A = 现状（deferred 暂存）**：不改事件面契约；代价 = R-1（重启丢失 + 跨重启不带 model 回退）。
- **B = 放宽 event store 关闭态限制**：允许 terminal 后追加 **session 级绑定事件**（session.agent.bound / session.model.selected），使终态 bind 立即 durable；代价 = 削弱「closed ⇒ 仅接受新 run opener」不变式，属事件面契约语义变更，需走 s0601/契约评审，且要评估 readmodel/投影/重放与 fencing 的连带影响。

## 四、附带发现（非本修复缺陷，供主线程知悉）

1. **测试双契约缺陷**：`session/fake_event_port.py::FakeEventPort.release` 形参缺 `shard_id`，与 `event_port.py::EventPort.release(*, session_id, executor_id, shard_id, fencing_token)` 抽象签名不一致 → 生产 `_release_lease_on_terminal_locked` 传 `shard_id` 时静默 TypeError、终态 lease 释放失败（仅测试双下发生）。
   - 现象：终态后 lease 仍 `active`，导致「重启/adopt」路径在单测中 EUREKA_LEASE_HELD。
   - 本验证用契约一致子类 `_ContractEventPort` 规避，**未改生产代码、未改该测试双**。
2. **环境（非代码）**：本机 `httpx` 默认 `trust_env=True` 会把 127.0.0.1 请求走系统代理 → `/healthz` 返回 502 空体。设 `NO_PROXY=127.0.0.1,localhost` 后 `test_u0_http_bridge.py` 5 个 healthz 用例全绿（107 passed）。与 model-follow 修复无关。

## 五、直接回答两句

1. **回合内 provider 是否被冻结？** 是。busy 下改 provider → 409 且绑定不半更新；同 provider 的 busy prompt 入队且排队回合沿用当前绑定（G）。
2. **新回合换 provider 是否跟随？** 是（completed/interrupted/failed 终态、bind+不带 model、重建后带新 provider 均跟随）；**唯一例外 = R-1**：终态 bind 后跨重启且下回合不带 model 会回退旧值（E2）。
