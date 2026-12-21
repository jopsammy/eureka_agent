# F21 R17 lane K 证据汇总：核镜像回填分页（K1）+ 出生事件窗口缺口自愈（K2）+ 登记面已更新信号（K3）

> 执行 = 2026-10-11 23:2x~24:0x；变更档 = `.trae/documents/20261011_模块8_R17核镜像回填分页与缺口自愈.md`；全链路 node 经 Python subprocess（无窗旗标；vitest 单跑 ≤290s / tsgo ≤290s；§4.16）。
> **不启动 dev / 核 / 桥**；live（63 例 / 全量 626 例 K2C→0）留收口批；**opencode/ 零改动**（只读研究其路由源码 + 只调其 HTTP API）。

## 一、文件与指纹

| 文件 | 改前 SHA256 | 改后 SHA256 | 快照 |
|---|---|---|---|
| `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` | `BFBE4A8C…F188C7F6` | `062D618991E3D692928B99C12E2886664420B8D71CB4FE97CE8ACCAF7078B4E7` | `snapshots_before/` / `snapshots_after/` |
| `…/services/__tests__/EurekaAgentService.kernelMirrorR17.test.ts`（新增，15 例） | — | `8939428AA54D40327718E1F540109F575C1F1D3DED94468564B4ACCEB6C9036D` | —（随代码同批提交） |

改前 SHA256 与 R15BC 报告改后值一致（`BFBE4A8C…`）= 本批父状态核对通过。

## 二、核 API 分页结论（只读研究，opencode/ 零改动）

- 旧路由 `GET /session`（`opencode/packages/opencode/src/server/routes/instance/httpapi/groups/session.ts` `ListQuery` + `packages/opencode/src/session/session.ts` `listByProject`）：参数 `start`（`time_updated >=` 时间下界，**非 offset**）/`roots`/`search`/`limit`（默认 **100**）。排序 `time_updated DESC`。**无 offset / 无 cursor ⇒ 结构性不可翻页**（`start` 只向「更新」方向推）。
- v2 路由 `GET /api/session`（`packages/protocol/src/groups/session.ts` `session.list` + `packages/server/src/handlers/session.ts`）：**keyset cursor 分页**（`limit` + 不透明 `cursor.next`，响应 `{data, cursor}`；核心排序键 `time_created`，`packages/core/src/session.ts:268-303`）；`git log` 实查该路由在核参考仓 HEAD（2026-08-02）即存在，早于 dev 核构建（`version=0.0.0-dev-202609241655`）；`serverRoutes` 无条件挂载。
- **选型**：K1 主路 = v2 cursor 循环；降级 = 旧路由单发 `?limit=3000`（旧核兜底，显式 limit 绝不落回默认 100）。
- **连带护栏（热扫轻量源）**：共享源三消费方中，「委派热扫」为 1s 节拍——若复用全量分页源，单拍将从 1 GET（K1 前）放大至 ≤60 GET（~15 GET/2927 条）。新增 `listKernelSessionsHotFromKernel`（**仅 1 请求** v2 首屏，newest-first；v2 不可用 ⇒ 旧路由单发 limit=200）+ `DelegationBackfillDeps.listKernelSessionsHot`（热扫优先、缺省回退旧行为）+ 生产接线——保持与 K1 前同阶请求成本（§4.16 / §5.5）。冷启动/重连/核就绪差集回填仍用全量源（低频触发）。

## 三、红先证两跑（popper-sword；RED=预修代码 + 最终测试文件）

- **RED（终版）**（`out/red_v3_kernelMirrorR17_final15.txt`）：**15 failed / 0 passed**。红锚逐例独立：`listKernelSessionsFromKernel / listKernelSessionsHotFromKernel / runKernelMirrorGapHealOnce / onKernelMirrorRegistryUpdated / getKernelMirrorRegistryStatus` 未导出（`expected 'undefined' to be 'function'` ×15）。前版（13 例）RED 存档 `out/red_v2_kernelMirrorR17_finaltestfile.txt`；脚手架期首版 `out/red_kernelMirrorR17_prefix.txt`。
- **GREEN（终版）**（`out/green_v3_hotsrc_kernelMirrorR17.txt`）：**15 passed / 0 failed**（K1 a~h / K2 a~e / K3 a~b；护栏含：分页全量、页上限截断、deadline、旧核降级、中段失败 fail-closed 零写入、热扫轻量源单请求+接线优先、退避窗零网络、单飞、stop 停表、无新增不发信号）。

## 四、回归 A/B（BEFORE = 快照换入跑；环境退化与本批无关，A/B 对称）

| 套件 | BEFORE | AFTER | 失败集差 |
|---|---|---|---|
| `EurekaAgentService.kernelMirror.test.ts`（既有 8 例） | 5F/3P（:79/:104/:123/:137/:188） | 5F/3P（同锚） | **0** |
| `EurekaAgentService.kernelMirrorRetry.test.ts`（4 例） | 3F/1P（:94/:133/:175） | 3F/1P（:133/:175 + 首例超时/断言变体——冷导入竞态同集） | **0（test-id 级）** |
| `EurekaAgentService.r15bc.test.ts`（15 例，单独跑） | 15P/0F | 15P/0F | **0** |

- **前置环境退化（非本批因果）**：`vi.mock('../SessionService')` 在本环境被 rolldown 旁路（R15BC 报告已登记「sessionService 映射 mock 旁路」）⇒ 既有 kernelMirror 族 5+3 例在改前即败（waitFor 登记调用）；本批新用例改经**同注册表实例覆写**注入登记替身（报告 §附录-1），不受旁路影响。
- 冷导入竞态：多套件同进程先后跑时首例可能触 20s 默认超时（AFTER 联跑一次 r15bc 首例超时）；单独跑复现恒绿（`out/reg_after_r15bc_only.txt`），属环境噪声。

## 五、typecheck（tsgo node 侧）

- 首跑：仅本批测试文件 2 处笔误（`Parameter`→`Parameters`）→ 修复。
- 中间跑：曾见 3 处错误全部属 D5 lane 并行在飞文件（`channels/__tests__/sessionStreamIpc.r17d5.test.ts` 引用尚未落位的 `IpcChannel.AgentSession_ListChanged`）——跨 lane 污染，0 处指向本 lane 文件；未触碰（§4.15）。
- **终跑**（`out/tsgo_node.txt`）：**exit=0 全绿**（全项目 0 错误；D5 侧在飞态已由其自行收敛）。

## 六、缺口量化（只读磁盘实证，收口批判据基）

- 核库 `~/.local/share/opencode/opencode-dev.db`：会话 **2927**（project=global 2918 / 另一 project 9；roots=1595）。
- cherry 登记簿（`CherryStudioDev/Data/agents.db`）：kernel id **2415**，与核交集 **2301** ⇒ **K2C = 626 例**（08-14 起逐日，含 10-04 的 63 例）；C2K = 114（幽灵/已删口径）。
- 收口批验收 = 冷启动回填 + 心跳自愈后 K2C→0（63 例含于全量 626）；本 lane 不启动 dev。

## 七、K3 接口（D5 对接已实证在飞）

- 主进侧：`onKernelMirrorRegistryUpdated(listener)`（事件；仅 created>0 触发）+ `getKernelMirrorRegistryStatus()`（`revision` 单调递增可查状态）；载荷 `KernelMirrorRegistryUpdate{revision,updatedAtMs,source:'reconcile'|'heal',listed,created,skipped,failed,truncated}`。
- D5 侧观测：`sessionStreamIpc.r17d5.test.ts` 已引用 `AgentSession_ListChanged`（其 IPC 通道落位中；中间态曾致跨 lane tsgo 3 错，终跑已由其收敛至全绿）——**互不改文件**，按变更档 §2.3 对接。

## 八、证据清单

`out/`：`red_v3_*`（RED 终版，15 例）/`green_v3_hotsrc_*`（GREEN 终版，15 例）/`red_v2_*`+`green_final*`（13 例前版）/`red_kernelMirrorR17_prefix.txt`（首版）/`reg_before_*`×3（BEFORE）/`reg_after_*`×3（AFTER）/`tsgo_node.txt`（终跑 exit=0）/`EurekaAgentService.ts.fixed`（回切件，与 snapshots_after 同哈希）。脚本：`run_vitest_r17k.py` / `run_tsgo_r17k.py`。快照：`snapshots_before/`（+sha256）/`snapshots_after/`（+sha256）。

## 九、残余与未闭合（如实登记）

1. **通道 B（MDLT live）未跑**：不启动 dev/核/桥（§4.16 + 本 lane 约束）；live 复验（63/626 K2C→0 + 首轮补登 `listed≈2927` 观测 + heal 心跳日志）留收口批。
2. 本批对旧核（无 v2 路由）仅能降级大 limit 单发（>3000 会话时截断，warn 留痕）；当前核库 2927 在上限内。
3. D5 IPC 通道（`AgentSession_ListChanged`）落位状态属 D5 lane（终跑 tsgo 全绿 = 其已收敛）。
4. 提交/合流：代码 + 变更档 + 测试 + 证据已就绪，**未自行提交**（合流批统一处理）。

## 附录-1：测试注入旁路替代（模板留痕）

本环境 `vi.mock('../SessionService')` 可能被 rolldown 旁路 ⇒ 新测试 `loadModule()` 内在 `vi.resetModules()` 后追加：
```ts
const svc = await import('../SessionService')
;(svc.sessionService as unknown as { registerKernelMirrorSession: unknown }).registerKernelMirrorSession =
  hoisted.registerKernelMirrorSession
```
（mock 命中时覆写 mock 对象；旁路时覆写真实单例——EurekaAgentService 调用点属晚绑定，两路同效。）
