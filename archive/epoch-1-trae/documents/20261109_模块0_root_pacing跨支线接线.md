---
timestamp: "2026-11-09 12:45:00"
issue_id: "模块0-20261109-06"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块0_核适配层/u0_http_bridge.py"
  - "d:/eureka_agent/modules/模块0_核适配层/f34_eureka_guard.py"
  - "d:/eureka_agent/modules/模块0_核适配层/test_u0_http_bridge.py"
  - "d:/eureka_agent/modules/模块0_核适配层/test_f34_eureka_guard.py"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/soundscape/adapters.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/soundscape/__tests__/adapters.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/soundscape/__tests__/catalog.test.ts"
affected_modules: ["模块0", "模块15"]
---

# 模块0 · root_pacing 跨支线接线（F35）

> 性质：F35 `root_pacing`（主线程起搏）触发链的代码级接线。**代码完成 + 测试 PASS；生产未生效（需重启共享桥/guard）**。人类授权跨支线最小方案。

## 第一章：问题分析

- **问题现象**：F35 `root_pacing` 音已设计/入目录，但渲染层无可观测的 root 自动起搏事件，无法触发。
- **根因**：F34-E `root_repacing_*` 仅写 `test_reports/f34/f34e/events.jsonl`；渲染层无该事件源。
- **影响**：`root_pacing` 无法发声；其余音景不受影响。

## 第二章：方案

- 复用既有 U6 投递链（`u6_signal.v2.published` → 主进程 `eureka-u6-signal` → `u6Signal` store），最小加法式：
  1. 桥新增 `POST /api/u6/signal`（白名单 `notification + payload.kind='root_pacing'`；`X-Eureka-Mode-Token`）。
  2. F34 guard 在 `root_repacing_result(delivered=true)` 发布无 `content` 的 notification。
  3. 渲染层适配器识别 `payload.kind==='root_pacing'` → `emit('root_pacing')`。
- **替代方案**：新增主进程文件监听 guard 事件 / 改集群树输入 → 否决：更大写面、跨模块、风险更高。
- **风险**：触碰共享桥（需协同窗口）；U6 无 content 若被下游拒绝会导致信号丢失（已核实下游不拒）；桥白名单可加固。

## 第三章：实现步骤

- [x] 桥新增加法路由 + 白名单 + token 校验（不改既有路由）。
- [x] guard 新增 `publish_signal` / `_publish_root_pacing_signal`，仅 delivered 发布。
- [x] 渲染层 `notificationIds` 差分 + `kind==='root_pacing'` 触发。
- [x] 测试：桥 7 新用例 + 79 回归；guard 4 新用例 + 2 回归；vitest 47/47。
- [x] 协同锚点 + 四锚 append + current-note 对齐。
- [x] 生产部署：共享桥 8770 已重启（PID 22904 → 8400）；F34-E guard 已常驻（PID 25800，保守配置）。

## 第四章：验证与结果

- 独立复核全 PASS；写面合规；共享桥/核/23333 未重启。
- **生产未生效**：运行中桥为旧代码（起 11:15:46 < 编辑 12:20:30），无运行中 f34 guard。
- 回滚：删除新路由/handler 与 guard 发布调用、渲染层 root_pacing 分支 + 测试；不触及其他行为。

## 附：部署与残余

- 已在人类批准窗口完成：**桥 8770 → PID 8400**（新路由 403/400/200；既有路由/核健康正常）；**F34-E guard → PID 25800**（保守 window=900000 / root strict / SSE read 120s；0 动作、会话数 100、重启后 0 新增 blind）。
- **真实起搏+发音未人为诱发**（避免在共享核制造卡死/终止他路会话）；桥/guard/渲染层三段代码路径经独立 V1/V2 验证。
- 桥白名单加固（阻止持令牌注入 content）为非阻断后续项。
- **F35 未全局闭合**。
