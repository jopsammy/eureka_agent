---
timestamp: "2026-09-21 18:42:00"
issue_id: "模块0-20260921-08"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块0_核适配层/u0_http_bridge.py"
  - "d:/eureka_agent/modules/模块0_核适配层/test_u0_blackbox.py"
affected_modules: ["模块0", "模块1", "模块2", "模块3", "模块6"]
---

# touch_unit 跨进程 HTTP 化（D 区 U1-U6 恒 not_instrumented 根治）

## 第一章：问题分析

### 问题现象

blackbox D 区修复 N2 形状错配后 U0 正常亮（ACTIVE/IDLE），但 U1-U6 恒 `not_instrumented`——五模块埋点（批 1 施工，进程内实证 touched_units=['U2','U3']）在实机永远不上报。

### 根因分析

`touch_unit`（u0_http_bridge.py:633）是**进程内内存自报制**：直写本进程 `_unit_last_seen` dict。而 N2 探针只读 **BRG 桥接进程**的该注册表。python 模块1/2/3/6 的治理活动（写账本/检测检查点/裁决/发布信号）发生在**其他进程**——它们 `from 模块0_核适配层.u0_http_bridge import touch_unit` 导入的是**本进程的模块副本**，touch 写进本进程内存，BRG 永远看不到。跨进程断链，属结构性缺陷而非埋点缺位。

### 人类裁决（2026-09-21）

AskUserQuestion 裁决"立项修复（推荐）"：touch_unit 改走 HTTP 上报 BRG（本地回环、失败静默不阻断业务），五模块埋点调用点零改动。

## 第二章：修复方案

### 方案描述

1. **BRG 侧新增端点**：`POST /api/blackbox/units/touch`，body `{"unitId": "..."}`；校验 unitId 非空 + 契约枚举（复用 `_blackbox_unit_id_enum`）；写 `_unit_last_seen`；`_send_success({"touched": unitId})`。错误路径与既有端点一致（400/500 + `_error_payload`）。
2. **touch_unit() 双路径**：
   - 本进程写内存保留（BRG 进程内调用者（U0 dispatch）零开销快路径）；
   - **PID 守卫**：若 `os.getpid()` == BRG server 进程 PID（server 启动时记录模块级 `_BRIDGE_PID`），跳过 HTTP（防自请求死锁——单线程 HTTPServer 处理请求中 POST 自己会挂起）；
   - 否则 fire-and-forget：`threading.Thread(daemon=True)` 内 `urllib.request` POST `http://127.0.0.1:8770/api/blackbox/units/touch`，超时 300ms，任何异常静默 pass（黑盒不进业务关键路径纪律，fail-open 仅影响观测面）。
3. **调用点零改动**：五模块埋点（模块1:153/模块2:273/模块3:237/模块6:694/模块0:881）签名与行为不变。
4. 测试：`test_u0_blackbox.py` 新增——①路由表含新端点（POST）②POST touch U1 后 GET units 报告 U1（跨进程路径模拟：经 HTTP 而非直调）③非法 unitId 400 ④**TestRouteFreeze 17 条既有路由逐字冻结不受影响**（新增行非修改行）。

### 替代方案与否决理由

- 调用点各改 HTTP：五处重复、改动面大、遗漏风险；否决。
- touch_unit 只走 HTTP 不留内存路径：BRG 进程内 U0 高频 dispatch 每次起线程+回环请求，纯浪费；否决。

### 风险评估

- 每 touch 起一个 daemon 线程：touch 频率为治理活动级（低频），可接受；
- BRG 未启动时 POST 失败静默：观测面缺失但不阻断业务（与现 fail-open 语义一致）；
- `requests` 不可用/引入依赖风险：用标准库 `urllib.request`。

## 第三章：实现步骤

- [x] 步骤 1：test_u0_blackbox.py 新增三用例（先红：4 失败——路由数 21≠22 / 路由行缺失 / POST 404 / 非法 unitId 404≠400）
- [x] 步骤 2：u0_http_bridge.py——路由表新增 + `_handle_blackbox_units_touch` + `_BRIDGE_PID` 记录（create_bridge_server）+ touch_unit 双路径（转绿；事实澄清：BRG 为 ThreadingHTTPServer 有界版，PID 守卫防的是无谓回环+连接耗尽而非整锁死，代码注释准确）
- [x] 步骤 3：模块0 全量 **229 passed** + 黑盒专项 17 OK（14 既有 + 3 新增，TestRouteFreeze 17 条冻结逐字零改动、touch 行作 _NEW_ROUTES 第 5 条注明裁决依据）+ 模块1/2/3/6 回归 **13/149/299/62** 全绿（五调用点零改动 Grep 实证）
- [x] 步骤 4：重启 dev 实机验证——**主线程已执行（19:0x）**：D 区 **U0=IDLE、U1=IDLE、U2=IDLE**（三单元真实活动经 daemon thread HTTP POST 到达 BRG 注册表，跨进程链路实机贯通）；U3 本轮无裁决活动、U6 无信号发布，诚实 UNKNOWN；探针 `bb_verify_batch3_20260921.py`

## 第四章：预期效果

- 验证方式：实机跑会话产生裁决/账本写入 → CDP 探针看 moduleMatrix U1（或 U2/U3）非 not_instrumented 且带 lastActivityAtMs；
- 回滚方案：还原 u0_http_bridge.py 两处改动（路由行 + touch_unit 体 + _BRIDGE_PID 三行），测试同步回退。

## 六、最终结果（三段交接，主线程 2026-09-21 19:1x 回填）

**工程过程**：归因（touch_unit 进程内内存自报制 × 治理活动跨进程 = 结构性断链）→ 人类裁决立项 → subagent 施工（先红 4 失败 → 双路径+端点转绿）→ 主线程 dev 重启实机复验（U0/U1/U2 三亮）→ GN-004 批 3 审查（与档A合并审查）。

**交接状态**：全部 4 步骤**已闭合**；GN-004 = 警示放行无 SOFT_BLOCK（`20260921_模块0_GN004批3审查.md`，rubric C/D 全过：两侧 ValueError 校验保留、URL 环境变量解析、fire-and-forget 与"黑盒不进关键路径"纪律一致、冻结路由零改动）。

**最终结果与验证结论**：模块0 229 passed + 四模块回归全绿；实机 D 区 U0/U1/U2=IDLE（lastActivityAtMs 经 HTTP 上报，T_idle 10s 后诚实 IDLE）；调用点零改动（五处埋点签名行为不变）。**已知限制**：daemon thread fire-and-forget 失败静默（BRG 未启动期 touch 丢失，观测面缺口不阻断业务——fail-open 语义已在档 §二登记）；touch 频率极低（治理活动级），线程开销可忽略。

## 五、Subagent 台账（rules-0 §四-11）

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|
| 归因+裁决 | — | 主线程（非subagent） | 本档 §一 | 主线程 | 本档 | — | 已完成 |
| 施工批 | P1 | general_purpose_task | 端点+双路径+测试 | 缺失（Task 工具未返回可引用 agent id；2026-09-21 18:5x，描述"touch_unit HTTP 化施工"） | 本档 §三 | 现状 | 已完成 |
| 实机复验 | — | 主线程（非subagent） | D 区三亮证据 | 主线程 | 本档 §六 | 复跑探针 | 已完成 |
| GN-004 审查 | — | GN-004 | 20260921_模块0_GN004批3审查.md | 缺失（GN-004 subagent；报告落盘可溯源） | .trae/documents/20260921_模块0_GN004批3审查.md | 施工前 | 已完成（警示放行） |
