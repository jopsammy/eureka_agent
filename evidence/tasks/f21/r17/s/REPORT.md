# F21 R17 · lane S 报告 —— 发送入口修复：`captureBaseline` 异步化（解除首次发送阻塞）

- **任务**：R17 S「发送入口修复——captureBaseline 异步化（解除首次发送阻塞）」
- **发端**：D3 lane 定位（`test_reports/f21/r17/d3/REPORT.md`）：首发送 6.2s 中 **5094ms（92.7%）= captureBaseline** 被 `sendKernelPrompt` 前同步 await；人类已批「发送入口问题定位批开」+「按你顺序和意思走」。
- **执行时间**：2026-10-11 夜
- **一句话结论**：选型 = **fire-and-forget + 单飞 + 有限状态（pending/ready/failed）+ 轮快照就绪门 + 失败负缓存**（最稳——最小语义面：捕获本体/幂等/产物全不变，仅解耦发送等待；备选「降噪/增量/两阶段」均因破坏 diff 素材完整性或改动过深被否，见变更档 §2.4）。实施后新测试 6/6、sessionBaseline 全族 32/32、批 A/B 与批 B/A 失败集差 **0**、typecheck:node exit=0。
- **模式**：只改 main 面（sessionBaseline/EurekaAgentService 相关区）；未启动任何 dev/核/桥（live 复测留收口批）。

---

## 一、变更内容

| 文件 | 变更 | 改后 SHA256 |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/idepanel/sessionBaseline.ts` | 新增异步调度器（`ensureBaselineCaptured` / `getBaselineCaptureState` / `resetBaselineCaptureRecords` + 失败退避 env `EUREKA_BASELINE_CAPTURE_RETRY_MS` 默认 60s）；`idePanelBaselineWiring` handler 重写（基线 fire-and-forget + 轮快照就绪门）；D3 插桩（`EUREKA_PERF_TRACE=1` 门控，默认关） | `E927533D06FB729E61283629D7505A3689BC4F44741C29E079FB521BFF6E33A6` |
| `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` | L984-998 区（仅此区，避开 K lane :3xxx/:4xxx/:5xxx 区与 R15BC 区）：注释登记新语义 + D3 最小插桩（`beforeHookMs`/`sendPromptMs`，默认关） | `913E61D05ABC511758D0D4D07156C15EC4EB14156200FB9BF36F6378411CBCC5` |
| 新测试 `__tests__/sessionBaseline.r17s.test.ts` | 6 用例（a 异步不阻塞 / b 单飞 / c 幂等复用 / d 失败负缓存+过窗+不伪造 / e 轮快照就绪门 / f 插桩门控） | `A28782E17E61A05B80C8138A5A9AE3B0728F7B9CC47340C978D9C1A694C59DF4` |
| 连带更新 4 处既有测试（§四） | `sessionBaseline.test.ts`（C15B5138…）、`sessionBaseline.r14d.test.ts`（55DF0422…）、`idePanelIpc.test.ts`（96EC599E…）、`idePanelIpc.r11gc2.test.ts`（68BC6E51…） | 见 §末 SHA256 清单 |

改前快照（四文件 + SHA256）= `snapshots_before/`；改后快照（7 文件）= `snapshots_after/`。

## 二、红先证（三跑制，全实证）

| 跑 | 手段 | 结果（证据文件） |
|---|---|---|
| **RED-1** | 新测试文件对**改前代码**实跑 | **6 failed / 6**：a/b/c/d = 新导出缺失（`expected 'undefined' to be 'function'`）；e = 行为红（轮1 轮快照执行 → probe 被 rotate 删除）；f = 行为红（开启后 perf 行 0 条）。`out/red1_r17s.txt` |
| **RED-2b** | 逆向编辑：wiring 临改同步版（`await captureBaseline + captureRoundSnapshot`，保留调度器 API）实跑 | **2 failed / 4 passed**：a = `hook 未等待捕获（fire-and-forget）: expected false to be true`；e = `轮1（基线未就绪）轮快照跳过——probe 未被 rotate 删除: expected false to be true`；b/c/d/f 绿（区分力精准）。**还原 bit-exact**（`E927533D…` 逐位核对）。`out/red2b_r17s_reverse_wiring.txt` |
| **RED-3** | 逆向编辑：插桩门控临改无条件（`return true`）实跑 | **1 failed**：`默认关：零 perf 行: expected 2 to be +0`（f1 判据能红）。**还原 bit-exact**。`out/red3_r17s_reverse_instr.txt` |

> 红性覆盖登记（诚实边界）：a/e/f1/f2 的**行为断言**已由 RED-1/2b/3 实跑红；b/c/d 的行为断言（严格相等/时间戳不变）红性为构造性（否定条件平凡可达——如无单飞则 `p2!==p1` 必红），未单独逆向实跑（同 R14D/K 先例），其在 RED-1 中经新导出缺失全红。

## 三、GREEN 与回归

- **GREEN**：实施后 6/6（`out/green1_r17s.txt`）；逆向还原后终跑 6/6（`out/green_final_r17s.txt`）；sessionBaseline 全族 4 文件 **32/32**（`out/green2_family_after.txt`）。
- **批 A**（saveAllOrder + timing + idePanelIpc×2 + sessionBaseline.test/r13a/r14d = 92 例）：
  - AFTER（`out/regA_after_core_v3.txt`）= **26F/66P**；BEFORE（换入改前源文件；`out/regA_before_core.txt`）= **26F/66P** ⇒ **失败集差 0**（`diff_failures.py` 输出 ONLY-IN-AFTER=0 / ONLY-IN-BEFORE=0）。
  - 26F 全为**前置环境退化**（非本批因果，双跑对称）：「invoke 族 full-flow 退化」timing **24F/8P**（与 R15BC §附登记数字逐位一致）+ saveAllOrder **2F**（prompt 未达——invoke 链前置挂起，改前同红）。
- **批 B**（kernelMirror×3 + r15bc + f19e2 + actorGate = 67 例）：
  - AFTER（`out/regB_after.txt`）= **14F/53P**；BEFORE（`out/regB_before.txt`）= **14F/53P** ⇒ **失败集差 0**（同脚本输出双 0）。
- **typecheck:node**：`tsgo --noEmit -p tsconfig.node.json` **exit=0 全绿**（`out/tsgo_node.txt`）。
- **flaky 排查实证**：`idePanelIpc.r11gc2` 「TTL 兜底」用例在批跑时序下红——单跑 ×4 = 3 绿 1 红 ⇒ 判为**既有毫秒竞速脆弱**（命中判定 `Date.now()-computedAt <= ttl`，TTL=0 的「恒过期」在 unlink 亚毫秒时同毫秒命中）；加 5ms 跨毫秒隔断后单文件 ×2 = 5/5、批 A 全绿（`out/flaky_probe_r11gc2_run1/2.txt`、`out/flaky_c_run1..4.txt`、`out/solid_r11gc2_run1/2.txt`）。

## 四、连带更新与 Guardrail 论证

| # | 文件/位置 | 更新 | 论证 |
|---|---|---|---|
| 1 | `sessionBaseline.test.ts` E18 时序用例 | 「invoke 前基线已在盘」→「捕获即时启动（异步）——等待后台完成后基线在盘」（经 `ensureBaselineCaptured` 可选访问：改前代码走 skip——**A/B 双侧恒绿**） | 该用例原语义「await 后基线必在盘」正是本批人类授权**替换**的旧语义（D3 方向）；新断言保留端到端闭合（wiring 生效 + 基线可读）+ 「捕获即时启动」由 r17s-a 独家钉死（含红先证） |
| 2 | `sessionBaseline.r14d.test.ts` 接线用例 | 轮1 后经 `ensureBaselineCaptured` 等捕获完成（可选访问——双侧恒绿） | 同上；轮2 的轮快照恢复断言不变 |
| 3 | `idePanelIpc.test.ts` sessionDiff 用例 + `idePanelIpc.r11gc2.test.ts` `captureBaselineFor` helper | runBeforeFirstPrompt 后等待捕获完成（可选访问——双侧恒绿） | 两处均经生产同路径（wiring + hooks）建基线后立即取 diff——异步化后原「同步已落盘」假设失效；更新为「等后台完成」保持用例本意（真实建基线后 diff） |
| 4 | `idePanelIpc.r11gc2.test.ts`「TTL 兜底」用例 | 加 5ms 跨毫秒隔断（注释登记） | 见 §三 flaky 实证；判据语义不变（TTL=0 → 真值重算），仅消除毫秒边界竞速（该脆性被本批扰动时序暴露；BEFORE 亦通过加固版） |

## 五、降级语义确认（任务书第 2 点）

基线未就绪时全部走**既有降级面（渲染层零改动）**——已逐点读码核对（变更档 §2.2）：

1. 基线未就绪点「会话改动」：`sessionDiff` → `BaselineNotFoundError` → IPC `NOT_FOUND` → 渲染层 `message.info(diffNoBaseline)`（IdePanel.tsx:777）。
2. 轮快照缺（首轮跳过/窄窗）：`openDiffEntry` 三级级联（轮快照 → added 停 diff 提示 → 基线快照 → 既有回退），`pickAutoOpenEntry` 同步降级——R14D/W4/M4-S 语义全保留。
3. `baselineId`/IPC 形状**零变化**（零契约，不发起 s0601）。
4. 首轮轮快照跳过的**零损失论证**：首轮基线即轮起点（脏集空——R14D 构造性论证）；rarest 窄窗（捕获未完成即发第二条）与 app 重启后第一轮为有界降级（下轮恢复，r17s-e 钉「跨轮恢复」）。

## 六、插桩与收口批 live 复测指引

- 插桩（默认关，`EUREKA_PERF_TRACE=1` 开启；主进程 bundle 不热加载——**需重启 dev 生效**）：
  - `session baseline perf trace`：`{totalMs, loopMs, fingerprintMs, snapWriteMs, sortMs, manifestWriteMs, fileCount, snapshotBytes}`；
  - `session round snapshot perf trace`：`{totalMs, dirtyCount, capturedCount, capturedBytes}`；
  - `Eureka invoke perf trace`：`{beforeHookMs, sendPromptMs}`。
- **收口批复测（目标：首次发送 ≤1.5s）**：R16 n4 同款探针（CDP 打开新会话 → 原生 setter 注入 + Enter）；抓 t0 → 核 user msg 落库时间差；预期 = 前置 ~0.7s + hook 毫秒级 + 尾链 ~0.3s（基线 perf 行应**晚于** `Eureka prompt submitted` 到达 = 后台完成的可观测证据）。
- 另建议观察：首轮轮快照跳过 debug 行（`round snapshot skipped: baseline capture not ready`）与次轮轮快照恢复（`session round snapshot captured`）。

## 七、残余 / 边界声明

1. **首改动漏计窄窗**（变更档 §2.3）：捕获与首轮 agent 动作并发——若 agent 在捕获完成前改动某文件且该文件尚未被枚举读数，基线可能记「改后」值（少报，非伪造）。风险低（LLM 首 token+工具调用 ≫ 捕获前 700ms 窗），登记；收口批可据 `EUREKA_PERF_TRACE` 计时核验实际并发程度。
2. app 重启后老会话第一轮：幂等快路径（读清单 ~10ms）在途期间 state=pending → 该轮轮快照跳过（下轮恢复）——有界降级，登记。
3. 通道 B（MDLT live）未跑（本 lane 不启动 dev/核/桥）——留收口批（§六）。
4. `timing 24F + saveAllOrder 2F` 等前置环境退化为**改前即有**（A/B 双跑对称），归环境退化族（R14A/R15BC/K 已登记同款），非本批因果。
5. b/c/d 行为断言未单独逆向实跑（红性构造性，见 §二注）。

## 八、证据索引（`test_reports/f21/r17/s/`）

- `REPORT.md`（本文件）
- `snapshots_before/`（4 源/测试文件 + .sha256）、`snapshots_after/`（7 文件 after 快照）
- `out/`：`red1_r17s.txt` / `red2b_r17s_reverse_wiring.txt` / `red3_r17s_reverse_instr.txt` / `green1_r17s.txt` / `green_final_r17s.txt` / `green2_family_after.txt` / `regA_after_core*.txt` / `regA_before_core.txt` / `regB_after.txt` / `regB_before.txt` / `flaky_*` / `solid_r11gc2_run*.txt` / `tsgo_node.txt` / `SHA256_FINAL.txt`
- `scripts/`：`run_vitest_r17s.py` / `run_tsgo_r17s.py` / `diff_failures.py`（复算用）

**SHA256_FINAL**（改后盘上实测，`out/SHA256_FINAL.txt`）：

```
913E61D05ABC511758D0D4D07156C15EC4EB14156200FB9BF36F6378411CBCC5  EurekaAgentService.ts
68BC6E5138CB93727EE02C6E6A68303D6055D1135302B782A2D12E8BCB2941FC  idePanelIpc.r11gc2.test.ts
96EC599EDCC55D6EB14C7BC215E8D0BDF227BE0E63534404E944A30736EFA4FC  idePanelIpc.test.ts
A28782E17E61A05B80C8138A5A9AE3B0728F7B9CC47340C978D9C1A694C59DF4  sessionBaseline.r17s.test.ts
55DF04220CADEB049FBB0F7C95E3B8226112483F0C78A3305E79F6B75395EE40  sessionBaseline.r14d.test.ts
C15B5138BFF69D80931215A5D9D6C1BD3A1E0A5A95785EADE0CE204C88F8992F  sessionBaseline.test.ts
E927533D06FB729E61283629D7505A3689BC4F44741C29E079FB521BFF6E33A6  sessionBaseline.ts
```
