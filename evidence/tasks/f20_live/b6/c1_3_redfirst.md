# C1-3 停链压缩（task 类第一停短路）—— 红先证两跑制 + 回归证据（F20 B6-2c）

> **变更档**：`.trae/documents/20261007_模块0_F20B6C1停链压缩.md`
> **权威依据**：`test_reports/f20_live/b6/b6_2_0_sideeffect_overlap.md`（6.2.0）+ 协同 MD §4.1 C1-3 / §5.3 / §6.3。
> **纪律**：本轮零进程操作；写面 = `EurekaAgentService.ts` + 新测试文件 + 证据文件；未碰 `public/`、`opencode/`、`modules/`、渲染层、F19 文件、`.trae/specs/`。
> **证据时间**：2026-10-07 03:03~03:07（本机）。

---

## 一、两跑制总表（RED = 反向先证 / GREEN = 正向；新增判据全部先红后绿）

**复算命令**（经 python subprocess → pnpm.cmd，器械纪律）：

```powershell
cd D:\eureka_agent
# RED（先红，新测试对未改代码）
python -X utf8 test_reports/f20_live/b6/c1_3_run_vitest.py red EurekaAgentService.c13ShortCircuit --project main src/main/services/agents/services/__tests__/EurekaAgentService.c13ShortCircuit.test.ts
# GREEN（实施后）
python -X utf8 test_reports/f20_live/b6/c1_3_run_vitest.py green EurekaAgentService.c13ShortCircuit --project main src/main/services/agents/services/__tests__/EurekaAgentService.c13ShortCircuit.test.ts
# 受面套件（timing / e1e2 / actorGate / f19e2 / c13）
python -X utf8 test_reports/f20_live/b6/c1_3_run_vitest.py affected --project main <五文件>
# 目录全量回归（services/__tests__/）
python -X utf8 test_reports/f20_live/b6/c1_3_run_vitest.py regression --project main src/main/services/agents/services/__tests__/
# tsgo node
python -X utf8 test_reports/f20_live/b6/c1_3_run_tsgo.py
# tsgo 器械负控（证明 tsgo 确实对本批文件求值）
python -X utf8 test_reports/f20_live/b6/c1_3_tsgo_negcontrol.py
```

| 案 | 判据（断言） | RED 跑（改前，`c1_3_red.log`） | GREEN 跑（改后，`c1_3_green.log`） |
|---|---|---|---|
| **T-1** task 类短路核心 | `governanceInterrupts == []` ∧ 会话流恰 1 ∧ failed/human_aborted ∧ status 查询==1 ∧ busy≥2 | **FAIL**（`expected [ Array(1) ] to deeply equal []`——治理首停实发 = 红锚） | **PASS** |
| **T-2** delegation-child 镜像形态 | 同上（标记形态二） | **FAIL**（同红锚） | **PASS** |
| **T-3** 治理来源 veto | 治理首停==1 ∧ 零预检桥查询 ∧ 会话流==0 ∧ failed/human_aborted | PASS（护栏同态） | **PASS** |
| **T-4** 桥反查不可达回退 | 治理首停==1 ∧ 会话流==1 ∧ failed/human_aborted | PASS（护栏同态） | **PASS** |
| **T-5** 形状不符（无 ok 标志）回退 | 治理首停==1 ∧ failed/human_aborted | PASS（护栏同态） | **PASS** |
| **T-6** 开关关闭回退 | `EUREKA_STOP_TASK_SHORTCIRCUIT=off` ⇒ 治理首停==1 ∧ 会话流==1 ∧ failed | PASS（护栏同态） | **PASS** |
| **T-7** 单发重试成功 | 会话流中断恰 2 ∧ failed/human_aborted ∧ 治理==0 | **FAIL**（`expected 1 to be 2`——修前无短路亦无重试） | **PASS** |
| **T-8** 重试耗尽失败关闭 | 会话流中断恰 2 ∧ final=unknown ∧ busy≥1 | **FAIL**（`expected 1 to be 2`） | **PASS** |

**两跑结果**：RED = 4 failed / 4 passed（8 案）→ GREEN = 8/8 全绿。**新增判据全部经「能红」证明**（T-1/T-2/T-7/T-8 具明确红锚），T-3~T-6 为护栏不变式（红绿同态 = 证明回退面未被新路径污染）。

## 二、器械自检（观测动作发生性，§4.13）

- **路由器计数**：T-1 断言 `governanceStatusFetches === 1`（预检桥查询确实发生）且 `busyFetches >= 2`（对账 + 确认轮询确实发生）；T-8 断言 `busyFetches >= 1`——全部判据非「未观测即判定」。
- **未匹配 URL 抛错**（路由器兜底 `unexpected fetch in test`）——防静默假绿；RED 跑证明该兜底未误伤（8 案均可执行到判据面）。
- **tsgo 负控**（`c1_3_tsgo_node_negcontrol.txt`）：向 `EurekaAgentService.ts` 尾注注入 `const __c13_tsgo_probe: number = 'not-a-number'` → tsgo exit=2 且错误行命中本文件（`EurekaAgentService.ts(4622,7): TS2322`）⇒ 器械确实对本批文件求值；恢复原字节（sha256 前后一致 `b5232cfc…`）→ 复跑 exit=0。

## 三、受面套件 + 目录全量回归（改后）

| 套件 | 结果 | 日志 |
|---|---|---|
| c13（新）| 8/8 | `c1_3_green.log` |
| timing | 32/32（**T-13 计数未变 = 10**——预检在 kind 腿否决，零额外桥查询） | `c1_3_affected.log` |
| e1e2 | 8/8（未改动；C-1 经 kind-unknown 弃权走回退面，断言原样成立） | 同上 |
| actorGate | 16/16（未改动） | 同上 |
| f19e2 | 9/9（未改动） | 同上 |
| **目录全量**（services/__tests__/） | **30 文件通过 / 269 通过 + 1 红 = 已登记基线红**（见下）；共 31 文件 / 270 用例 | `c1_3_regression.log` |

**唯一红归因（基线既有，非本批因果，不越界修）**：`SessionMessageService.e1e2abort.test.ts`「cancelled 事件路径」`expected undefined to be truthy`。
- **时序硬证**：`.trae/documents/20261007_模块0_R8多开自迭代体验与资源优化.md`（本机 mtime 2026-10-07 **02:30**，先于本批改码 03:04 ~34 分钟）已登记「2 红 = providersReadFailure + `SessionMessageService.e1e2abort`（基线红，并行在飞域）」——**红先于本批存在**。
- 单跑复现（`c1_3_solo_e1e2abort.log`，非全量负载 flake）；
- 该文件 `vi.mock('../EurekaAgentService')` 整体替身（F17R5 test-seam 双锚定因，详见 `.trae/documents/20261006_模块0_F17R5B1终态合成修复.md` §六 L138-145）⇒ 本批代码在该案不参与判定，因果不可能；
- 既有登记链：F19R2 §5.4（首见，判定「器械/共享 harness 在飞域红」）+ F19R4（「先于本批」）+ R8（2026-10-07 02:30，基线红）——三份独立批次档同款登记。
- 基线对照：本批前目录为 30 文件 / 262 用例（269−8+1 = 262），本批新增 1 文件 8 用例、**零新增红**。

## 四、产物指纹（2026-10-07 03:07 本机）

| 文件 | 行数 | SHA256（前 16） |
|---|---|---|
| `EurekaAgentService.ts`（改后） | 4620（+106） | `b5232cfc1e34cf69…` |
| `__tests__/EurekaAgentService.c13ShortCircuit.test.ts`（新） | 342 | `94c397ff591edae1…` |

## 五、通道 B 衔接（不在本批范围，交主线程 6.2.7）

- 短路点主日志锚（通道 B 器械自检/机判用）：`F20 C1-3 stop short-circuit (task-class child, governance first stop skipped)`（info 一行，含 childSessionId/kernelSessionId）。
- 协同 MD §5.3 C1-3 案：RED = 旧 3.4s 样本断言 ≤1.8s 期望 AssertionError；GREEN = 实测停链 ≤1.8s；器械自检 = 主日志 P1 行在场——**实机数字待受控重启后由主线程采集**（本批零进程操作）。
- 6.2.0 §八 J1 口径重钉提示：改后主停场景每子核侧 cancel 预期从 ≥3 降为 ≥2（host 会话流 1 + 核内传播 ≥1；task 子视图节点停可为 1）。

## 六、未闭合项 / 残余风险（显式登记）

1. **预检腿①（kind 标记）依赖登记路径**：镜像先登记的 task 子会话配置为 `delegation-child`（已映射为 'task'）；task 工具拉起的治理三族（GN-004/Geass/Homura 命名）镜像判为 `governance-child` ⇒ 弃权回退（安全侧，仅少一次短路机会）。重启后预重启子会话标记仍在（DB 持久）✓。
2. **桥「反查失败」与「无记录」同形**（6.2.0 未闭合项④）：本批以「腿①结构性正向」承重，桥 `ok===false` 仅佐证；残余面 = 标记缺失 ∧ 桥查询异常双罕见叠加时可能误短路（后果 = 跳过治理 settle，物理停止仍由会话流端点完成）——按 6.2.0 §6.3-4 备案（异步方案）保留切换口。
3. **实机停链数字**（≤1.8s 目标）与 MB 判据：属主线程受控重启后通道 B。
4. **e1e2abort 基线红**：不属本批（三档登记 + 模块替身因果排除）；维持报告不修。
