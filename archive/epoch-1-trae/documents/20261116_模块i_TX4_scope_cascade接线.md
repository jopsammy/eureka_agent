---
timestamp: "2026-11-16 16:05:00"
issue_id: "模块i-20261116-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/router.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/event/terminal_txn.py"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_kernel_adapter.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_tx4_scope_static.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_tx4_scope_wire.py"
  - "d:/eureka_agent/modules/模块0_核适配层/test_u0_terminal_adapter.py"
affected_modules: ["模块i", "模块0"]
---

# TX-4：scope/cascade 接入 durable 终止受理面

> 组级契约：`20261116_模块0_F701a_W8组级接口与写面清单.md` §15.2（M2 已定）。
> 本批 = **受理面接线**（resolve + durable snapshot + 返回 `resolved_targets`），**不是实际子会话终止执行**；`受理 ≠ 终止`。

## 第一章：问题分析

### 问题现象

- `POST /session/{id}/terminate` 由 TX-4A 落 durable 受理，但 `session/router.py` 对
  `scope.kind != node` 一律 400 `TX_INVALID_SCOPE`（router.py:528-541），
  `subtree` / `set` / `cascade` 未接线。
- `TerminalTxnControlStore.request` 无论 scope 如何都返回写死的 `resolved_targets=[session_id]`
  （terminal_txn.py:1004），未落 `resolved_targets` / `scope_digest` / `tree_version`。
- 适配层 `request_termination` 本地对 `kind != node` 直接 `TX_INVALID_SCOPE`（adapter:3918-3923），
  不发送完整 `scope/cascade`。
- 已有 `resolve_scope` / `validate_cascade` 纯函数（terminal_txn.py:1169/1107）静态可复算，但**未接入路由**。

### 影响范围

- 终止受理面（模块 i router + durable 控制面 store + 模块0 adapter）。
- 不影响 `public/**`、cherry、模块12、`.eureka/**`、current-note。

### 根因分析

- 能力边界停留在 TX-4A「仅 node」；纯函数已就绪，缺 router 树构建 + store 持久化 + adapter 透传三段。
- 幂等回放若在 resolve 之后做，树变化会令既有事务回放重新解析而失败 ⇒ 必须**先查 idempotency 再 resolve**。

## 第二章：修复方案

### 方案描述

1. **Router**：由 `_meta` 构建 `tree`（`nodes[sid]={parent,parent_id,tree_id,state}`，`tree_id` 固定，
   `tree_version` 用 router 内单调计数，拓扑指纹变化才递增，不读 wall-clock）；去掉 `kind=node` 硬拒；
   把 `tree` 传给 store。非回放由 store 调 `resolve_scope` 解析；`TX_NOT_FOUND`/`TX_PERMISSION_DENIED`/
   `TX_INVALID_SCOPE` 经既有 `_txn_error_payload` 透传（404/403/400）。响应 `resolved_targets` /
   `targets_total` / `scope_digest` / `tree_version` 取自 resolution，不写死 `[session_id]`。
2. **Store**：`TerminalTxnControlStore.request(..., tree=None, actor_scope=None)`；**先查 idempotency**
   （同 key 同载荷直接回放既有落库 targets，不重新解析；异载荷 → `TX_IDEMPOTENCY_MISMATCH`），
   再 `resolve_scope`；新事务写 `resolved_targets_json` / `scope_digest` / `tree_version`
   （内部 sqlite additive migration：`ALTER TABLE ... ADD COLUMN`）。`_view` 从落库读；
   旧行缺列兼容：仅 `scope.kind=node` 旧行回退 `[session_id]`，其余保持 `None`（不伪装成新解析）。
   `validate_cascade` 判据不放松。`tree=None` 时仅允许 node（旧调用兼容），subtree/set 显式
   `TX_INVALID_SCOPE`（不得以空树静默窄化）。
3. **Adapter**：去掉本地 node-only 硬拒；保留 `expected_fencing_token` / `expected_state_seq`
   fail-closed；发送完整 `scope/cascade`；仍校验 durable `transaction_id`、`code`、`state=accepted`、
   `durable!=false`；响应若含 `resolved_targets` 只做形状/自洽校验（list[str] + 数量匹配），
   缺失不据此拒绝（兼容旧核）但记 `targets_present=false`。

### 替代方案

- 在 router 内直接重写 resolve（否决：与纯函数双源，易漂移）。
- 用 wall-clock 作 `tree_version`（否决：不可复算、幂等不稳）。

### 风险评估

- 旧测试 `test_tx4_scope_static.py` / `test_u0_terminal_adapter.py` 中「subtree/set 必须被拒、不得到达核」
  的断言钉住的是本批**正在解除的能力边界**，属缺陷修复的必然连带（Guardrail ⑥），改为正向受理断言。
- 迁移只做 additive 列，旧库/旧行仍可读；不触碰 public schema。

## 第三章：实现步骤

- [x] 1. 写本变更档（先写再改代码）。
- [x] 2. `event/terminal_txn.py`：DDL 增列 + additive migration；`_view` 兼容读；`ControlStore.request(tree/actor_scope)` 先幂等后 resolve、落库三列。
- [x] 3. `session/router.py`：树构建 + 单调 `tree_version`；去 node 硬拒；传 tree；响应取 resolution。
- [x] 4. `u0_kernel_adapter.py`：去 node-only 拒；透传 scope/cascade；`resolved_targets` 形状/自洽校验 + `targets_present`。
- [x] 5. 新增 `test_tx4_scope_wire.py`（router/store/adapter 红先证 + 绿）；更新旧测试钉死的边界断言。
- [x] 6. 经 F40 唯一入口跑红/绿 + module i 全量 + adapter 回归。

## 第四章：预期效果

### 验证方式

- RED（接线前）：`subtree` / `set` terminate → 400；store 不落 targets；adapter 本地拒。
- GREEN（接线后）：`subtree`/`set` → 202 + 正确 `resolved_targets`/`targets_total`/`scope_digest`/`tree_version`；
  非法 kind/跨树/未知 target/超 256 → 400 结构化；node 回归不变；同 `request_id` 改树后回放仍原 targets；
  store 旧行兼容；adapter 缺 `transaction_id`/`durable=false`/`state!=accepted` 仍 fail-closed。
- 回归：module i 全量 + adapter 终止测试；F40；case ≤120 / whole ≤300 / step 30 / stall 30。

### 回滚方案

- **无改前字节快照**（本仓 `git status` 全为 untracked，无法取改前 blob）。回退 = 按本档 file:line 反向撤销
  router/store/adapter 三段接线并删除新增测试；**不伪造改前字节**。
- 接线前 RED 可信性由**三源互证**（非改前快照）：① 旧 adapter 文案
  `当前核仅支持 scope.kind=node ... 拒绝静默窄化为 node`；② store 旧签名的
  `TypeError: TerminalTxnControlStore.request() got an unexpected keyword argument 'tree'`；
  ③ router `subtree/set → 400 TX_INVALID_SCOPE`。三者均留存于
  `test_reports/f701a/tx/tx4_wire_w15_20261116/red_pre_fix/`。
- 修复后（当前）产品文件 sha256（可复算夹具）：
  - `session/router.py` = `1ec6cdbc9a22fa53ae285e1885c2e7c1ad0ec1abf85baecd791ccc692f036b95`
  - `event/terminal_txn.py` = `4eb8f8c63af9159542edddffc5378702586383d9090e9b381c96b7232cfad8e6`
  - `u0_kernel_adapter.py` = `3515f59f5841aa1f74291696988bae424a05b1683df99e28e17e7917103dcd3c`

## 结果

### 实现落点（file:line）

- `modules/模块i_EurekaProkaryon/session/router.py:222` `discover_shard_sessions(force, strict)`
  （F2 有界翻页）；`:501` `_tree_snapshot`（固定 `tree_id` + 单调 `tree_version`）；`:557` `terminate`；
  `:640` F1 `find_existing` 回放探测先于发现；`:662` 新 subtree/set 强制发现；`:693` 传 tree 给 store；
  `:704-726` 响应取 `resolved_targets/targets_total/scope_digest/tree_version`。
- `modules/模块i_EurekaProkaryon/event/terminal_txn.py:92-103` additive 列 + 迁移；
  `:270` `_view` 兼容读（仅旧 node 行回退 `[session_id]`）；`:919` `find_existing`（F1 只读探测）；
  `:932` `ControlStore.request(tree/actor_scope)`；`:1082` `_resolve_targets`（`tree=None` 仅 node）。
- `modules/模块0_核适配层/u0_kernel_adapter.py:3900` `request_termination`：去 node-only 拒；
  `:3989` `state` 必须显式 `accepted`（S2）；`:3999-4039` `resolved_targets` 形状/自洽校验 + `targets_present`。

### 红先证（接线前，F40）

- 用例 `test_tx4_scope_wire.py`；F40 `20261116T145045Z_10212`（case TX4-WIRE-RED）= **FAIL 0/10**。
- 失败即缺陷证据：subtree/set `status=400 TX_INVALID_SCOPE`；node 202 但无 `resolved_targets`；
  store 无新列（`KeyError: live`）；adapter subtree 被本地 `TX_INVALID_SCOPE` 拒、未发 HTTP。
- 证据：`test_reports/f701a/tx/tx4_wire_w15_20261116/red_pre_fix/tx4_wire_result.json`、
  `.../red_case/TX4-WIRE-RED/**`。

### 接线后绿（F40）

- 同用例 F40 `20261116T145617Z_20780`（TX4-WIRE-GREEN）= **PASS 1/1 用例，断言 10/10**（wall 1.607s）。
- adapter 终止回归 `test_u0_terminal_adapter.py`：F40 `20261116T150015Z_1508` **PASS**；
  RED **30/30** + GREEN **33/33**。
- module i `test_tx4_scope_static.py`：F40 `20261116T150106Z_30804` **PASS**
  （RED/GREEN 全过；路由分类 `WIRED(acceptance_surface)`）。
- module i 全量：F40 `20261116T150328Z_5692` **PASS，351 passed（60.25s）**。
- `test_u0.py`：F40 `20261116T150439Z_28848` **PASS，77 passed + 14 subtests**。
- terminal 相关 adapter：`test_u0_terminal_mapping.py` + `test_u0_terminal_consumer_contract.py`
  F40 `20261116T150450Z_14840` **PASS，14 passed**。

### 复核整改（TX4-REVIEW：S1 / S2 / S3）

#### S1（树快照新鲜度 / 强制发现）— 已关闭

- 实现：`session/router.py:218` `discover_shard_sessions(force, strict)`；`terminate` 在 subtree/set
  解析前强制发现（`force=True, strict=True`），发现失败/分片不可达 → `TX_UNAVAILABLE`；
  `node` 走轻路径（不做强制发现）。
- 红先证（受控消融：仅本轮临时添加 `RED-ABLATION` 标记，跑后已删除并复原 sha）：
  F40 `20261116T151734Z_29788` = **FAIL**；失败项 = `s1_fresh_tree_forced`（targets=`[root]`，
  漏新 shard child）、`s1_discovery_failure_unavailable`（期望 503，实得 202）。
- 绿：F40 `20261116T151758Z_20952` = **PASS 13/13**；fresh targets 含 `ses_w15_shard_child`；
  发现失败 = 503 `TX_UNAVAILABLE` 且 `targets=None`；node 轻路径仍 202。
- 证据：`.../red_s1s2_pre_fix/`、`.../red_s1s2_case/`、`.../green_s1s2_after_fix/`、`.../green_s1s2_case/`。
- **S1/S2 后回归复跑**：adapter `20261116T151902Z_28288` PASS（RED 30/30 + GREEN 33/33）；
  module i `20261116T151906Z_33968` **PASS，351 passed（56.08s）**；
  `test_u0.py` `20261116T152032Z_31684` **PASS，77 passed + 14 subtests**；
  terminal 相关 `20261116T152033Z_35000` **PASS，14 passed**；全部 `orphans=[]`。
- **最终口径复跑**（strict 隐含 force 的最后一处收紧后）：wire green `20261116T152120Z_27652`
  PASS 13/13；module i `20261116T152125Z_29396` **PASS，351 passed（54.54s）**。

#### S2（state 不得默认 accepted）— 已关闭

- 实现：`u0_kernel_adapter.py:3989` `accepted_state = state_field`，必须显式 `=="accepted"`；
  缺失/其他 → `TX_UNAVAILABLE`。
- 红先证：同一消融 run → `adapter_state_required` FAIL（缺 `state` 时返回 `TX_ACCEPTED`）。
- 绿：`state_missing` → `TX_UNAVAILABLE`；`state_confirmed` / `state_terminal` → fail-closed
  （`TX_UNAVAILABLE` / `TX_CONFLICT_TERMINAL_CONFIRMED`）。
- 注：confirmed/terminal 在 S2 之前已被 conflict 守卫显式失败；本项关闭的是「缺失 → 默认 accepted」的字面放宽。

#### S3（文档诚实）— 已关闭

- 已删除「保留改前字节快照」措辞；改为**三源互证**（旧 adapter 文案 / `TypeError: ... unexpected
  keyword argument 'tree'` / router `400 TX_INVALID_SCOPE`），并登记修复后 sha；明确无改前字节（untracked）。
- `test_tx4_scope_wire.py` 在 red 后确有编辑（import 修正 + cycle fixture），**不声称当前字节即 red 字节**；
  red 事实以 `red_pre_fix/tx4_wire_result.json` 为准。

#### F1（幂等回放先于发现）— 已关闭

- 实现：`session/router.py:640` 先 `store.find_existing(session_id, request_id)`（store 只读，
  `terminal_txn.py:919`）；命中 → **跳过 discovery** 并以 `tree=None` 调 `store.request` 回放/异载荷冲突；
  未命中且 subtree/set → `:662` 强制发现 strict。校验顺序：schema/body/scope/cascade/reason/unsupported
  → 既有事务探测 → 新事务才发现 → resolve。
- 红先证（旧顺序：先发现后幂等）：F40 `20261116T153235Z_14864` = **FAIL 13/15**；
  `f1_replay_before_discovery` 失败（已受理 subtree 回放遇 listing 失败 → 503）。
- 绿：F40 `20261116T153509Z_27188` = **PASS 15/15**；seed 202 [root,child] → replay **200
  `TX_IDEMPOTENT_REPLAY` 原 targets** → new 503 `TX_UNAVAILABLE`。
- 证据：`.../red_f1f2_pre_fix/`、`.../red_f1f2_case/`、`.../green_f1f2_after_fix/`、`.../green_f1f2_case/`。

#### F2（strict 发现有界翻页，不静默截断）— 已关闭

- 实现：`session/router.py:222` 按 `next_cursor` 翻页（`limit=200`，≤ `_DISCOVERY_MAX_PAGES=50`）；
  strict 超页仍有 cursor → `TX_UNAVAILABLE`；`_meta` 合并去重；非 strict 同界 break（仅轻路径）。
- 红先证：同一 run → `f2_strict_pagination_bounded` 失败（第一页 200 + cursor，child 在第二页 → 旧路径
  targets=[root]，漏 child）。
- 绿：paged targets=[root, `ses_w15_f2_child`]；endless cursor → 503 `TX_UNAVAILABLE` 且 targets=None。

#### F4（非法请求先付 N 次 GET）— 已顺手关闭

- 校验（含 unsupported/reason）全部前移到探测之前；非法请求不触发任何 discovery GET。

#### F1/F2 后回归复跑（F40）

- wire（15 项）：`20261116T153509Z_27188` PASS 15/15；最终口径 `20261116T153848Z_33116` PASS 15/15；
  红：`20261116T153235Z_14864` FAIL 13/15。
- module i 全量：`20261116T153849Z_30380` **PASS，351 passed（54.67s）**。
- adapter 终止：`20261116T153850Z_23256` PASS（RED 30/30 + GREEN 33/33）。
- `test_u0.py`：`20261116T153851Z_28608` PASS（77 + 14 subtests）。
- terminal 相关：`20261116T153853Z_26872` PASS（14）。全部 `orphans=[]`。

#### 复核 INFO / 残余登记（不扩写产品）

- **I1** `actor_scope`：`ControlStore.request` 已接受参数但 router 无调用方（治理权限接线属后续）→ INFO。
- **I3** `tree_version`：进程内单调计数，重启归零；跨进程稳定版本属后续 → INFO。
- **I7** 旧非 node 行 `resolved_targets=null`：经 adapter 形状校验 fail-closed（不伪造）；
  已由 wire `store_legacy_and_explicit_scope` + S2 覆盖；运行期可达性 = INFO。
- **I5** 常量双源：模块 i `SET_MAX_TARGETS=256` 与 adapter `1..256` 字面 → INFO（本批未合并，避免跨模块常量耦合）。

### 测试资产变更说明（Guardrail ⑥：必要连带，非放宽）

- `test_terminal_route.py::test_router_accepts_non_node_scope_and_rejects_unsupported_fields`、
  `test_tx4_scope_static.py` 路由段、`test_u0_terminal_adapter.py::non_node`：
  旧断言钉死「subtree/set 必须被拒且不得到达核」——正是本批解除的能力边界；改为正向受理断言。
  未放宽任何 fail-closed 断言（unsupported/非法结构/缺 durable 证据仍全量保留）。

### 触碰禁止写面

- 否。仅改 router / terminal_txn / adapter + 对应测试 + 本档 + `test_reports/f701a/tx/tx4_wire_w15_20261116/**`。
- 未写 `public/**`（复查 `public/schema/terminal/__pycache__` 不存在）、未写 cherry/模块12/`.eureka/**`/current-note；
  未启动 dev、未重启共享核/桥、未跑 live、未按名杀。

### 残余（未自闭合）

- **实际子会话终止执行未接线**：本批只做受理面（resolve + durable snapshot + 返回 targets）；
  `受理 ≠ 终止`，不写 `session.terminal`、不改子会话 `state`。
- `children_first` 运行时排序 / 父确认屏障运行期执行未接线（纯函数 `assert_parent_confirmable` 已在）。
- 迟到子继承 `inherit_and_block_parent_confirm` 运行期未实现（仅判据存在）。
- `expected_fencing_token` / `expected_state_seq` 仍显式 `TX_INVALID_SCOPE`。
- `tree_version` 仅跟踪拓扑（`session_id->parent_id`），不含运行期 state；如需 state 敏感版本需另立语义。

