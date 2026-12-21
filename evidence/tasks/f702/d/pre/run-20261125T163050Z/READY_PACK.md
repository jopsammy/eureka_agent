# F702 面-B · ④主进程消费支线 · D 车道就绪包（READY_PACK）

> 角色：叶（只读取证）。**本包不改任何产品文件**。所有结论为静态可判；未做行为验证（无 PASS 声明）。
> run = `20261125T163050Z`；文件 = `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`(EAS,10143 行) + `OpenCodeKernelManager.ts`(OCM,1051 行)。

## 0. 六点总览（三值）

| 点 | 判据 | 三值 | 一句话 |
|---|---|---|---|
| **D5** | TYPE_MAPPERS 三态 + idle 后 GetHistory + 无重复渲染 | 映射/历史 `已具备`；重复渲染 `当前不可判定` | G20 映射层已就位、可能**零代码改动**；端到端被 A3 阻塞；重复渲染需 live |
| **D1** | 无 4096 暗路 + 空值 fail-closed + ≥5 点统一 + 计数器 | `存在差距` | EAS:9697 仍静默回落 4096；≥5 点已统一；缺计数器；OCM 已达标 |
| **D2** | 无 1 req/s + 200 行→增量 | `存在差距` | 仍 1000ms setInterval；首屏轻量化已做，无 since/增量 |
| **D3** | 证据源改 /state + 失败关闭 | `存在差距` | 仍重放 `/message`；失败关闭已保留；硬依赖 A2 `/state` |
| **D4** | 1200ms 语义澄清（仅文档） | `已具备` | 4267-4270 已文档「有效期非等待」+取值来源；1820ms 未出现（如需为 doc 补注） |
| **C5** | fresh 显式消费 + 500ms 保留 | 主进程 `已具备`；桥侧 `当前不可判定` | `?fresh=1` 显式消费、500ms 缓存未删（fresh 旁路）；桥侧待核 |

## 1. 施工顺序（建议，供 leader 裁定）

**给定：T-cherry-main 单写者串行（同文件），原序 D5→D1→D2→D3→D4→C5。**

按「可开工性」而非「编号」重排建议：

1. **D1**（独立，最高风险暗路，先关）——EAS:9697 fail-closed + 计数器；不依赖 A2/A3。
2. **D2**（独立）——1Hz 节拍换事件驱动 + 保留低频安全扫；不依赖 A2/A3。
3. **D4**（doc-only，可与上并行/穿插）——补 1820ms 说明，不改值。
4. **D3**（**暂缓至 A2 交付 `/state`**）——证据源切 canonical；A2 未就绪前强改会把 watchdog 打成持续 unreachable。
5. **D5**（**verify-only，待 A3**）——映射已在位；A3 未落地前端到端不可验；**若无新需求勿增代码**（避免与 relay 双发抑制冲突）。
6. **C5**（**verify-only，主进程侧无改**；桥侧随 A4）——最后收口。

> 若 leader 坚持「D5 P0 首位」：其价值是 G20/ F1 门，但**当前真实瓶颈 = A2→A3**；D5 先做也只能停在「静态已具备」。建议**先 D1/D2（可立即闭合）**，把 D3/D5 挂 A2/A3 到齐再动，吞吐最优。

## 2. 每点最小 diff 描述

- **D1**：EAS:9697 `?? 'http://127.0.0.1:4096'` → `requireKernelMirrorBaseUrl()`（env 空则抛）；新增解析计数器 + `__get...ForTest`。不动 5 消费点（8195/9806/9864/9902/9912）；不动 4105。
- **D2**：EAS:9559 `setInterval(tick,1000)` → 事件触发（`session.created`/processKernelEvent）；保留 `tick` 作低频安全扫（≥5s 或 reconnect/ready）。`listKernelSessionsHotFromKernel` 复用为首屏/兜底。
- **D3**：EAS:1879 `requestJson('/api/session/:id/message')` → 桥 `/state` canonical（TX4 terminal）；四态返回 + 1738-1767 失败关闭分支逐字保留。
- **D4**：无代码改（可选：4267-4270 注释补 1820ms 一行）。
- **D5**：代码可能无需改；验证脚本在 A3 后跑（H1/H2 + 重复块=0）。
- **C5**：主进程无需改；桥侧（A4）确认 fresh bypass + 500ms 保留。

## 3. 验证脚本设计（写者后继；本次未执行行为验证）

- **D1**：L0 单测——unset `EUREKA_KERNEL_BASE_URL` → `listKernelSessionsFromKernel()` reject 且**无**对 4096 的连接；set → 命中；计数器 +1。红先证：改前 unset 时成功命中 4096（反事实 AssertionError）。
- **D2**：SI——活跃 turn 稳态 10s，核 `/api/session` 请求数 改前≈10 → 改后≈0；注入新子会话事件 → 登记 ≤2s。红先证两跑。
- **D3**：SI——看门狗触发断言命中 `/state`（非 `/message`）；注入 canonical terminal → completed；桥 down → 重试 3 次 reject。
- **D4**：文档审查（无行为）。
- **D5**：live（A3 后）H1/H2 时序 + assistant 块计数 + 重复块=0（S2）。
- **C5**：静态断言 `?fresh=1` 仅停止确认路径；live E5R 停止确认出现 fresh、非停止不出现。

> 全部正式执行须经 `test_reports/_harness/test_entry_adapter.py`（§4.13 唯一入口）；单案 ≤120s、整轮 ≤300s。

## 4. 风险清单

| # | 风险 | 影响点 | 缓解 |
|---|---|---|---|
| R1 | 删 4096 默认 → 某启动路径未注入 `EUREKA_KERNEL_BASE_URL` 则被打挂 | D1 | 改前确认 baseline/offset/SI 全注入（`EurekaInstanceLauncher.ts:394` 消毒键 + start_dev build_instance_env） |
| R2 | D3 强切 /state 语义（无逐消息 finish）误判中途步 | D3 | 等 A2 canonical terminal；保留末条消息兜底并存 |
| R3 | D2 纯删轮询 → F19 R4c 投递淤塞 ~11.6s 回归 | D2 | 保留低频安全扫，不裸事件 |
| R4 | D5 主动补历史 → 与 relay 双发抑制（1782）冲突 → 重复渲染 | D5 | D5 先 verify-only，不新增代码 |
| R5 | 同文件串行被破坏（并发写 EAS） | 全部 | 严格 T-cherry-main 单写者；C5 最后 |
| R6 | 旧行号漂移误伤冻结区 | 写面边界 | 见 §5 |

## 5. 与 R15 冻结区段的边界（重要）

- 任务书给出的冻结行号「mirror `3970-4200`、stop 确认/120ms 缓存 `≈8850`」**与现文件不符**（行号已漂移）。按现文件 `grep -n` 实测：
  - **busy mirror 主体**：声明 4284，push 化块 4243-4294，seed/snapshot 4527-4566。
  - **停止确认 fresh / 120ms TTL**：probe 4573-4641，bounded fresh 4644-4765，TTL 旁路 4942-4946，stopGovernanceChild 6524+。
- ⇒ **冻结区应按现文件重定位**：写者动 D1–D4/C5 前，先 `grep -n` 复核 mirror（4243-4540）、stop-fresh（4573-4765/6500+）、120ms TTL（4942-4946）三段，**不得凭旧行号改**。
- **D 车道的改动点均在这些冻结区之外**：D1=9697；D2=9527/9559；D3=1873-1913；D4=4267-4274（仅注释）；C5=4874-4888（读数选项，非 mirror 主体）。**不得触碰 4243-4294 / 4527-4765 / 4856+ / 6500+ 的 mirror 与 stop 逻辑。**

## 6. 写面/依赖冲突（给 leader）

1. **D5 → A3 真阻塞（行为层）**：`session.next.text.*` 由桥 A3 从 durable `part.text` 产出；A3 未实现（面拓扑 9.1，仅 `DELTA_EVENT_TYPES`）。D5 的 TYPE_MAPPERS 已能识别，但端到端无事件可消费。⇒ D5 代码可标「已具备」，**行为闭合并未发生**。
2. **D3 → A2 真阻塞**：canonical `/state` 由 A2 交付；未到前 D3 证据源无法切换。
3. **C5 ↔ D1–D4 同文件冲突**：均写 EAS，单写者串行，C5 必须最后；**C5 桥侧（`u0_http_bridge.py`）属 A4/bridge 车道**，接口耦合（fresh=1），须 A4+C5 联合验证，不可只 EAS 单侧闭合。
4. **D 车道整体不在 [P] 组**：与面拓扑一致（T-cherry-main 串行车道）；本轮 Pre 取证与 A2 写并发仅为「只读 vs 写」，无写面相交（face-tasks §八-5）。

## 7. 复算入口

- 全部 file:line 来源：`_extract.py` → `_extract.out.txt`（见 `commands.txt §A`）。
- 逐点证据：`d1.md` / `d2.md` / `d3.md` / `d4.md` / `d5.md` / `c5.md`。
