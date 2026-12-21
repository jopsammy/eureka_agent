# f34 C-f34-3 GN-004 CAUTION-PASS 后回修处置单（DISPOSITION）

> 触发：GN-004 结论 = **警示放行（无 SOFT_BLOCK）**；C-f34-3 终签前处理 P1/P2。
> 本批性质：**只做回修，不改产品语义**；未写 `public/`、未起 dev、未碰共享面、未 git。
> 日期：2026-11-04（回修批）

## 一、总览

| 类别 | 数量 | 状态 |
|---|---|---|
| P1（三路措辞精确化） | 1 | 已修 |
| P2 文档修复 | 1 | 已修 |
| P2 证据补全 | 4 | 已修（其中 2 项为预存在错误如实登记） |
| P2 登记（本批不改） | 5 | 登记 |
| 待人类 | 3 | 待人类 |

**三值：C-f34-3 = 未闭合；CP-f34-2 = 未闭合；CP-f34-final = 未闭合。** 本批不宣称闭合。

## 二、P1（已修）

### P1-3 三路措辞精确化 — 已修

落点：

- 变更档 `.trae/documents/20261104_模块0_f34根会话语义特殊处理.md` §2.4「P1-3 口径（2026-11-04 回修，精确定义）」+ §5.3。
- `.trae/specs/f34-subagent-hang-guard/spec.md` §十二.1「三路同帧精确定义」。
- `.trae/specs/f34-subagent-hang-guard/checklist.md` §十三「三路同帧精确定义（P1-3）」及证据表行。

精确口径：

- root「三路同帧」= **1 个 frameId + ②③ 两份 guard 投影**，**不是三个独立本源**。
- ① `result.terminal.frameId` = `RootTerminalRecord.frameId`（唯一记录本源）。
- ② `cancelReason.terminal.frameId` = guard 仲裁事件 `cancelReason.terminal`，对同一记录的投影。
- ③ `kernelSessionTerminal.terminal.frameId` = guard **再次调用** `/session/:id/terminate` 取得核 session-level 回应后，附着的同一记录投影；核端点原生只返回 `cancelReason`（`reason=hung` / `source=arbiter`，端点硬编码），**无 native terminal / 无 frameId**，故 `nativeTerminalPresent=false`、`terminalOrigin=guard_projection_attached`。
- ④ 父会话 task part = **N/A**（root 无父、strict 无 in-flight part；未伪造）。

## 三、P2（已修）

| 项 | 处置 | 证据 |
|---|---|---|
| 变更档 §5.1 转义吞字（`\a`/`\b`/`\t`/`\f`/`\v` 及换行截断） | 已修复为可读原文；仅复原字符，不改语义；控制字符扫描 0 残留 | 变更档 §5.1~§5.5；`spec/checklist/tasks/note` 同批清理 |
| pytest 全量日志（4 文件 91 例） | 已补 | `pytest_f34_guard.log`（exit=0 / 91 passed / 57.96s） |
| typecheck:web 日志 | 已补；**exit=2，2 个预存在错误**（非本批写面） | `typecheck_web.log`：`R2C1DetailSafe.r2c1.test.tsx(17,10/28) TS2305`（`ISO_DEPTH_FACTOR`/`ISO_SLOT_FACTOR` 未导出；文件 mtime 2026-10-25） |
| typecheck:node 日志 | 已补；**exit=2，1 个预存在错误**（非本批写面） | `typecheck_node.log`：`EurekaAgentService.R9BusContract.test.ts(140,26) TS18046`（文件 mtime 2026-10-27；本批未修改） |
| 契约正/反样例 + M13 回归 | 已补日志 | `contract_check.log`（7/7 ok） |

## 四、P2（登记，本批不改）

1. **同不变量双实现**：`assertGuardRootArbitration`（`EurekaAgentService.ts:3690`）与 `isGuardRootArbitration`（`EurekaAgentService.ts:5846`）各自实现同一四条件判定。建议后续收敛为单一 helper；本批不改（避免产品语义变更）。风险：两处漂移。
2. **`scope` 语义分离**：结果信封 `scope=subtree`（请求遍历面）vs `record.scope=root`（记录身份面）；不同维度，非冲突。证据：`live/result.json` → `mainActionResult.scope=subtree`、`mainActionResult.record.scope=root`。
3. **F34E token 信任边界**：`driver=guard` 只能经 `F34EMainActionServer` `/terminate` body 设置；服务端强制 `Authorization: Bearer <token>`（`timingSafeEqual`）且 loopback。**生产权限要求**：token 与 sidecar 文件须同用户可读、禁止暴露给渲染层/其他进程。
4. **`cause` enum 超集**：`RootTerminalRecord.cause` 类型/schema 为 `'arbitrated' | 'hung' | 'timeout'`，但根路径只产出 `arbitrated`；`hung`/`timeout` 未产出，登记为超集（保留扩展位或后续收紧）。
5. **human root FORBIDDEN 仅单测**：`EurekaAgentService.rootTerminal.test.ts` 覆盖 human 自控 root → FORBIDDEN；live dev-41 只走 guard 路径，**未 live 验证 human root**。登记为证据边界。

## 五、待人类

| # | 事项 | 说明 |
|---|---|---|
| 1 | `public/schema/subagent/root_terminal_record.schema.json` 落位 + `ClusterTerminateResult.record` oneOf 扩展 | Geass s0601 MINOR（本批未写 public/） |
| 2 | typecheck 预存在错误是否接受不在本批修复 | 闸门包第 5 问；涉及 `R9BusContract.test.ts` / `R2C1DetailSafe.r2c1.test.tsx`，本批未修改 |
| 3 | C-f34-3 / CP-f34-2 / CP-f34-final 终签 | GN-004 警示放行 + 本批回修后，仍待人类 [V]；T1/T8 未在本批重跑 |

## 六、边界声明

- 未修改 `public/`（契约仍 awaiting_human）。
- 未修改 `EurekaAgentService.R9BusContract.test.ts` / `R2C1DetailSafe.r2c1.test.tsx`。
- 未改产品语义；未起 dev；未碰共享核/桥/人类 Cherry；未 git。
- 本叶不自报 task_id（由拉起方登记）。
