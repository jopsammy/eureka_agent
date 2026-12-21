# G-6a 批次2（SD）证据报告：6a-5 asar 投毒族 + OV-1 真机 fork + seq-gap 发射点

> 执行者：parallel-sub-agent（SD）；日期：2026-09-12；上下文：Electron 41.2.1
> （cherry-studio-v1.9/node_modules/electron，仅用其二进制，cherry 仓零改动）。
> 编排器：`modules/模块9_IDE监视宿主/scripts/runElectronProbes.py`（P-A2：electron.exe
> 经 Python subprocess 拉起）。探针：`scripts/electron/{probeMain.cjs, redChild.cjs}`。

## 一、Task 6a-5 asar 投毒族——先红后绿均闭合

### 红锚（无防护形态，两轮复现 + 一轮形态勘察）

无防护形态 = 裸订阅（零 ignore）+ 初扫逐路径 statSync 无兜底（F7 chokidar 扫描期崩溃同形）。

- `red_electron.log`（主红锚，bogus.asar 非法归档**文件**形态）：
  - 缺陷栈原文：`RED_STAT_THROW message=Invalid package D:\…\poison\bogus.asar`
    + 栈帧 `redChild.cjs:36` + 原生层 `archive.cc:215 Failed to parse header size from …\bogus.asar`；
  - 日志行：`CHILD_SUBSCRIBED` → 原生解析失败 → throw → `RED_CHILD_EXIT code=1`；
  - 状态快照：`spawned=true walkDone=false`（初扫中段死亡）+ `RED_PARENT_ALIVE`
    （主进程存活 = utilityProcess 隔离证据）；
  - 判据预定义：`code≠0 + Invalid package 证据 + walkDone=false` → `RED_RESULT reproduced=true`。
- 取证工艺修正（首轮实测教训）：Windows 管道异步写 + Electron 对 minified node_init
  源行打印截断 → uncaught 错误行尾部丢失；改为子侧 `fs.writeSync(2,·)` 同步落原文后
  rethrow（catch 仅取证不吸收，致死语义零变更）。
- `red_dironly_electron.log`（形态勘察，**目录形态 foo.asar**——F7 精确同形）：
  `WALK_STAT_OK …\foo.asar` + `WALK_DONE_NO_CRASH`——Electron 41.2.1 utilityProcess
  上下文下**目录形态 .asar 的 stat 不抛**（原生 splitPath 对目录段不判 asar）。
  与 F7 主进程现场（目录形态即 Invalid package）存在进程类型/版本行为差——见 §五 不可判定项。

### 绿（模块9 真身 dist/host/watcherHost.cjs 经 utilityProcess.fork）

`green_electron.log`：

| 断言 | 结果 |
|------|------|
| ①零 uncaught | `childAlive=true uncaughtInStderr=false`，监视投毒树全程存活 |
| ②自检 stat 在案 | `SELF_CHECK ok=true scanMs=9~11 readyMs≈360`（green1/green2 两轮） |
| ③强制崩溃恢复可见 | `GREEN_KILL_CONFIRMED exitLatencyMs=14 processAliveAfterExit=false`（真 kill 手法3 + signal-0 第二证据源）→ `GREEN_RECOVERY_VISIBLE`（重拉 fork → 自检 ok → 心跳/SUB_ACTIVE 恢复）→ 优雅 shutdown exit 0 |
| 正向控制 | seed-fingerprint×5 → 改写 v2 → `frames=5 normalFrames=5`（watcher 真实监视） |
| ignore 有效性 | `asarFrames=0`（.asar 路径零帧） |
| 防护面直达探针 | `seed(bogus.asar)` → 原生 `archive.cc` 解析失败 + `[watcherHost] seed-fingerprint 承接失败：Error: Invalid package …bogus.asar`（fail-visible 吸收，`absorbedInvalidPackage=1`，ack 照回，零 uncaught） |
| 契约合规 | `decodeOk=13 decodeFail=0`（全部子→主消息过 host_protocol@1.1.0 decode） |

运行期 .asar 段注入（foo.asar/inner.txt 改写 + inner_new.txt 新建 + bogus.asar 改写）
由编排器在 `SUB_ACTIVE`（心跳 watchedRoots 账面含目标 root = 订阅真实生效的结构性
确认）后经 Python 无补丁侧执行；引擎投递实证见 `diag_asar_events`（DIAG_EVENT 五行，
含 foo.asar/inner.txt update、inner_diag.txt create、bogus.asar update）。

## 二、OV-1 真机 Electron fork 端到端——绿

`e2e_electron.log`（生产缺省路径 = UtilityProcessHost 子进程侧真身 watcherHost.cjs）：

- fork → `SELF_CHECK ok=true scanMs=7~8 readyMs≈370` → config(500ms 心跳) →
  watch-roots ack → 心跳 watchedRoots 账面确认订阅生效；
- seed×2 → 真实写入（update×2 + delete×1）→ `batches=1 frames=2 seqs=[0]
  seqContinuous=true sawE2eFile=true heartbeats=4 hbWatchedRootsOk=true`；
- **契约校验**：`decodeOk=10 decodeFail=0`（全部消息经模块9 dist decode 真身过
  host_protocol@1.1.0）；帧样本原文在案（change 帧携 content+MD5 hash，unlink 帧
  零 content/hash——契约条件约束成立）；
- 优雅关停：shutdown → ack → `exitCode=0`。`E2E_RESULT pass=true`。

## 三、子→主 seq-gap 发射点核查——已补（授权内）

核查结论：schema 1.1.0 已有 seq-gap 型（`SeqGapPayload`，16 型之一）；cherry 侧
watcherHostClient 已真消费（收到即 resync）；**模块9 子侧发射点缺失**（G-5 设计档
§2.1 H4 已设计「溢出时上报 seq-gap(cause='buffer-overflow')」但收口时未落地）。
按 tasks.md L72 授权补实现 + 测试：

- 实现：[hostRuntime.ts](file:///d:/eureka_agent/modules/模块9_IDE监视宿主/src/host/hostRuntime.ts)
  `reportEngineFault`：engine-overflow → fault-report 之后追加 seq-gap 发射
  （expected/actual 口径逐字执行 G-5 设计档 §2.3：`expectedSeq=max(0,lastFrameSeq)`、
  `actualSeq=max(0,lastFrameSeq+1)`、cause='buffer-overflow'；不依赖 pipeline 装配；
  callback-exception 不发）。
- 测试：`src/host/__tests__/stress/seqGapEmission.6a5.test.ts`（5 项）。
- 先红后绿：`red_seqgap_vitest.log`（3 failed/2 passed，发射点缺失实证）→
  `green_seqgap_vitest.log`（5/5 passed）。
- 零劣化复跑：`green_seqgap_regression2.log`（hostRuntime + hostRuntime.pipeline +
  faultInjectionOverflow + frameOutlet/entryLineCount 静态断言 + protocol.contract =
  **6 文件 67/67 passed**）；typecheck 零错 + build 绿（dist 已含发射点）。

## 四、新建/修改文件清单

新建（模块9 内）：
- `scripts/electron/probeMain.cjs`（三模式 Electron 主进程探针）
- `scripts/electron/redChild.cjs`（红锚无防护子进程）
- `scripts/electron/diagAsarEvents.cjs` + `scripts/diagAsarEvents.py`（引擎 .asar 事件投递诊断）
- `scripts/diagDirAsar.py`（目录形态 .asar 红跑诊断）
- `scripts/runElectronProbes.py`（编排器）
- `src/host/__tests__/stress/seqGapEmission.6a5.test.ts`（seq-gap 发射点测试 5 项）

修改：
- `src/host/hostRuntime.ts`（seq-gap 发射点，G-6a 承接授权内）
- `src/host/__tests__/stress/probes/hostProbe.ts`（一处 typecheck 修复：`process.send`
  可选类型 bind 调用——**批次1 遗留编译错误，跨批次最小修复，语义不变**，见 §六）

证据（本目录）：red_electron.log / red_dironly_electron.log / green_electron.log /
e2e_electron.log / red_seqgap_vitest.log / green_seqgap_vitest.log /
green_seqgap_regression.log（首轮）/ green_seqgap_regression2.log / trees/（投毒树与
e2e 树现场）。

## 五、当前不可判定项（如实登记）

1. **目录形态 .asar 行为差**：F7 现场（主进程，2026-09-06）目录形态 foo.asar 即抛
   Invalid package；本批 Electron 41.2.1 **utilityProcess** 下目录形态 stat 不抛
   （red_dironly WALK_DONE_NO_CRASH），仅非法归档**文件**形态必抛。进程类型差异
   （main vs utility）或调用路径差异所致——未进一步分离变量，判为当前不可判定。
   建议主线程登记：若 cherry 主进程上下文仍有目录形态风险，S1/S2 防护（ignore
   `**/*.asar` + error 兜底）在 UtilityProcessHost 架构下由子进程隔离+承接层吸收
   双保险覆盖，本批绿证据即其端到端实证。
2. **dir-only 红跑尾的 ENOENT uncaught**：run 至 ~55s 时 foo.asar/inner.txt 出现
   非本探针发起的 delete 事件 → 裸 stat 抛 ENOENT → uncaught 死亡。删除源未定位
   （疑似外部清理/并发任务干扰；当时段有批次2 并行任务与 30min soak 在跑）。
   附带上限结论：无防护逐事件 stat 形态对删除竞态同样致命（ENOENT 亦可 uncaught）。
3. green kill 的 exit 事件码为 `code=0 signal=undefined`（Windows utilityProcess.kill
   形态信号面无 SIGKILL 语义）；死亡真实性由 signal-0 第二证据源承担
   （processAliveAfterExit=false），不依赖 exit code。

## 六、偏差与缺陷登记

1. **批次1 遗留 typecheck 错误**：`stress/probes/hostProbe.ts:46` `process.send`
   可选类型直调 → 批次2 进场时 typecheck 红。已最小修复（bind 后调用）并复验零错。
   请主线程在批次1 收口时对账此文件已被本批触碰。
2. **hostRuntime.pipeline.test.ts 首轮单 fail**（H1 用例 `getReloadCount` 断言）：
   并发 6 文件跑时复现一次，隔离复跑 7/7 绿，复批量复跑 67/67 绿。该用例用固定
   sleep(40/80)（G-5 遗留概率性等待），在后台 soak + 并行套件负载下存在抖动面——
   登记观察项，未改（不属本批授权范围）。
3. 探针自身首轮 bug 两处（已修并在探针头注留痕）：waitQuiet 误计心跳致永不停静；
   正向控制未 seed（E2.1 电平触发语义下首事件仅建基线不出帧）。
4. PowerShell 管道下终端中文回显乱码（GBK 控制台），tee 落盘文件为 UTF-8 原文无损。

## 七、复跑口径

```bash
cd d:\eureka_agent\modules\模块9_IDE监视宿主
python scripts/runElectronProbes.py            # red→green→e2e 三模式（约 9s）
python scripts/runElectronProbes.py red        # 单模式
python scripts/diagAsarEvents.py               # 引擎 .asar 事件投递诊断
python scripts/diagDirAsar.py                  # 目录形态 .asar 红跑诊断
python launcher.py pnpm vitest run src/host/__tests__/stress/seqGapEmission.6a5.test.ts
```
