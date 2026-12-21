# Tasks（F7 支线 watcher 极致优化 v2 版）

> 过程规划真相源 = v3 §三 + 增强A §A3。本版针对人类四条审查意见重写：①三轨串并行模型显式化 ②活测与 S4.5 合流 ③基线/评判方法论显式（见 spec「性能评判方法论」「不及预期分级请示线」）④压测电池扩为六族。
> 每个 Task 闭合判据预定义（rules-0 §四-8 预定义闭合信号）。[V] = 价值判断节点，双重闸门（GN-004 + AskUserQuestion）。

## 〇、串并行总策略（三轨模型）

```
轨B（测量线）  G-1a B-1 基线 ──────────────────────┐(产出喂 G-3a 分账/G-6b 红绿)
轨A（主线）    G-0 → G-1b → G-2 → G-3a → G-4 → G-5 → G-6a → G-6b → G-7a → G-7b
轨C（旁路线）        └──── G-3b RC-3（G-0 后任意时刻插入第三槽）──────┘(汇入 G-6a 前置)
```

- **并行上限**：全局 ≤3 = 轨A 当前任务 + 轨B + 轨C；单批 [P] ≤2（rules-0 §四-4）。
- **轨B 无依赖**：纯测量（sandbox 仓外），**批准即可即刻启动**，当前四进程停机窗口为最佳测量时机（v3 §十-8）；失败无回退（重跑即可）。
- **轨C 无依赖**：gateState.ts 与 watcher 零共享状态（旁路是其证据），G-0 后任意时刻可插入第三并行槽；独立回退（git 文件级）。
- **轨A 严格串行**：接口先冻结（G-0）再并行展开；每步失败回退锚点见各 Task 行。
- **跨轨汇入点**：G-6a 启动硬条件 = 轨A 至 G-5 绿 + 轨C 绿；G-6b 红绿总表硬条件 = 轨B 基线已落盘（否则无分母，禁止开工）。

## G-0 接口冻结（轨A 起点，串行）

- [x] Task 0.1: s0601 契约冻结——`public/schema/ide_panel/host_protocol.schema.json` 草案 → rules-3 §五 测试套件（校验/签名匹配/默认值填充）+ CHANGELOG 登记「ide_panel 族新增契约文件，自 1.0.0 起冻结」 **[V0.5]** ✅已闭合（2026-09-11：51/51 全绿 + GN-004 CAUTION-PASS + 人类批准冻结，含 6 项契约层补充获授权）
  - 闭合判据：契约文件存在 + rubric 全过 + GN-004 审查通过 + 人类批准留痕
- [x] Task 0.2: 模块9 骨架——目录 + vite/vitest/typecheck 构建链 + shared/ 五件（protocol/ignoreRules/pathNorm/clocks/fingerprint+debouncer+perfProbe）+ FsEventFrame 直接投影 public/schema/ide_panel（不转引模块8）✅（构建链三命令绿 + 契约投影先红后绿 + GN-004 变异注入实证）
- [x] Task 0.3: s0301 生成模块9 AGENTS.md + `工程目录拓扑.md` 新增模块9 行 + 依赖 DAG 更新 + 依赖方向静态断言就位✅（拓扑 v3 五处修订 + AGENTS.md 四强制部分 + depDag 断言先红后绿 + GN-004 独立复现）
  - G-0 出口 GN-004 审查：CAUTION-PASS（8/8 keypoints 独立实证）；OV-1 拓扑行数/OV-2 AGENTS.md §二补齐/OV-3 骑缝样本/OV-4 debouncer 适配债务登记——已全部修入（66/66 复跑绿）

## G-1a B-1 基线探针（轨B，无依赖，可即刻启动）[P]

- [x] Task 1a: 建 `sandbox/f7_baseline_probe/`（隔离 package.json 仅 @parcel/watcher@2.5.6 + Python launcher 绕 node.exe 拦截 P-A2）→ 四配置 C0/C1/C2/C3 × 五项测量 M-a~M-e × 双树（真实树只监视零写入 + 合成树风暴区）→ JSONL + 四配置对照总表落 `test_reports/f7_baseline_<ts>/` ✅已闭合（2026-09-11：八项测量全跑完 + `test_reports/f7_baseline_20260911/` 91 项复算 PASS + GN-004 出口 CAUTION-PASS）
  - 闭合判据：四配置对照表落盘 + 增强A §A1.4 预估表每条被实测替换或证伪 + 100 路径 stat-only 成本实测（喂 G-5 复验标定）
  - **级 3 触发点**：实测与预估阶级不符 → 立即 L3 请示（spec「不及预期分级请示线」）——**级 3 已触发并闭合**：C3 风暴收帧 110.4% 证伪「每文件合并」预估 → L3 AskUserQuestion 拉起 → 人类取消请示卡并明示「测完不用请示，直接推进」→ δ 选型维持 + 增强A §A1.4 实测回填段留痕（含语义修正：合并由 pipeline 防抖层承担）
  - 执行路径实录：两次 subagent 直跑因测量总长（40-60min）超 subagent 寿命被掐断（原始 JSONL 零损失）→ 人类裁决「重开 subagent 巧妙续跑」→ 第三次 subagent 改搭**可续跑编排器**（`run_remaining.py`，完成标记 SKIP 续跑）+ 后台 long_running_process 独立跑完八项 → 第四次 subagent 汇总对账落盘（91 项 verify PASS）
  - 关键数字：M-a 挂载 real C0 永不就绪（1800s abort，证伪并升级定性为慢性内存膨胀 crawl）/ C1 159.5s / C2 2.5ms / C3 15.9ms；M-e 风暴收帧 synth C0 20.6× / C1 19.5× / C2 丢帧 32% / C3 1.10×；风暴 loop p99 C3 31.26ms vs C0 199.49ms；stat-only 100 路径 4.2-8.2ms（喂 G-5 标定）

## G-1b B0 打包奠基（轨A，依赖 G-0）[P 与 1a 并行] [V1]

- [x] Task 1b: cherry externalize + 模块9 host bundle asarUnpack/extraResources + electron.vite 第二入口 + #250 长路径/CJK fuzz + glob 语义等价对拍 + backend:'windows' 钉死 + Watchman 用例 + pnpm 可选包处置 + 故意不配 asarUnpack 的反向红锚构建（证风险真实）✅已闭合（2026-09-11：模块9 72/72 绿 + 构建断言 12+5 项 PASS + 对拍 18 样本零差异 + 反向红锚在案 + GN-004 V1 CAUTION-PASS + **人类 V1 三裁**）
  - 闭合判据：dev/生产双形态 smoke 绿 + fuzz 报告落盘 + 反向红锚记录在案 + #250 若复现则 no-glob 退路知情确认留痕（V1 裁决）
  - **V1 裁决留痕**：#250 复现（0xC0000409，上游 issue open 零响应核实）→ 人类批准 **no-glob + `\\?\` 前缀消缺（路线 a）+ ignorePaths 混合过滤进 G-3a 设计**；②第二入口落模块9 vite 构建链确认；③P-5 设计档修订授权。证据：变更文档 `20260911_模块0_F7G1b打包奠基.md` + `test_reports/f7_g1b_20260911/` + 归因实验 `sandbox/f7_baseline_probe/g1b/longpath_probe_report.json`

## G-2 薄切片端到端 seam（轨A，依赖 G-1b）

- [x] Task 2: 模块9 host 薄入口（≤100 行静态断言）+ cherry client facade + hostLifecycle + watchdog + kill 子进程恢复实测 + kill 主进程孤儿化实测 + 看门狗失效注入 ✅已闭合（2026-09-11：三探针真进程全 PASS——kill 子进程恢复 2149ms / kill 主进程子进程 519ms 自退零孤儿 / 看门狗判挂 7874ms∈标定窗；模块9 86 + cherry 192（170 零劣化）+ 入口 53 行断言；GN-004 G-2 出口 CAUTION-PASS 亲造第三轮时间线复现；先红抓出 Electron MessageEvent `{data,ports}` 不对称真缺陷已修复入库）
  - 闭合判据：三类 kill 注入实测全绿 + 心跳对账日志可验证 + 入口行数断言绿；回退锚点 = G-0 冻结态
  - GN-004 观察项：SB-B 文档状态机三段矛盾（主线程已回填第五章+三段交接对齐）；OV-3 口述 526ms 与在案 519ms 偏差（以在案为准）；建议 G-6a 起先红轮 tee 落盘 + 补 noteHealthy 正向复位断言

## G-3a 引擎层（轨A，依赖 G-2）[P 与 3b 并行，零共享文件]

- [x] Task 3a: engine/ 三实现 + 引擎自检回路（scanMs 日志）+ pipeline/ 搬迁（fileViewGuard+expectWrite / interestRevalidator 构造注入 / frameEmitter t0/t3）+ utilityProcess asar 自检 + 2MB 大帧封送 + **探针重跑 C2/C3 列与 C0 并排（收益分账：C1−C0 配置修复、C3−C1 引擎阶级）** + **V1 裁决三项硬要求** ✅已闭合（2026-09-11：模块9 **134 项全绿**（86 既有零劣化+48 新增）+ typecheck/build 绿；V1 三项断言全落点——no-glob 配置键面断言 / `\\?\` 入引擎前缀+出引擎剥前缀契约测试 / ignorePaths 长路径三臂前置实证（红臂 0xC0000409 复现、前缀臂 408 字符过滤有效零崩溃、plain 臂过滤失效→条目必须带前缀）；S-B7 回调收编 + N-1 resubscribe+fault-report + N-13 退出序断言绿；
  分账对照段落盘 `test_reports/f7_g3a_20260911/g3a_table.md`：配置修复收益 C1−C0 与引擎阶级收益 C3'−C1 分开记账（real 挂载 159.5s→26.2ms ≈6085×、风暴 loop p99 218.63→32.13ms、收帧 19.5×→1.17×、RSS 505.7→8.3MB）；主线程独立复跑三命令取证 + 数字溯源抽核 JSONL 一致）
  - 闭合判据：双引擎行为断言双跑绿 + asar 自检绿 + 大帧绿 + 分账对照段落盘 + V1 三项断言绿；回退锚点 = G-2
  - 偏差登记（变更文档第三章补 7 项显式在案）：pipeline 三件骨架未接帧通路（G-5 接线）/ N-1 即时全量复验属 G-5 / G-2 探针复跑须显式 `WATCHER_HOST_ENGINE=stub` / C2' 温和帧系统性迟到同形承袭（防线=G-5 复验地板）

## G-3b RC-3 门控修复（轨C，无依赖，G-0 后可提前插入）[P]

- [x] Task 3b: gateState.ts 终态单调性备忘 + Promise.all + 1s 超时 + TTL + poison 三腿消灭 + 桥死 mock + 2.05s 延迟注入的机械化红锚（52 会话串行 >50s 复刻）→ 修后 ≤1.5s ✅已闭合（2026-09-11：31/31 passed——rc3 15 用例 + 既有 gateState 16 用例回归无损；四格表落盘变更文档 `20260911_模块0_RC3门控止血修复.md`：桥死 107019ms→1003ms / 桥活 795ms→first 14ms second 0ms）
  - 闭合判据：桥活/桥死 × 修复前/后四格表落盘 + 52 终态备忘命中零网络查询断言 + 单测绿；独立回退（git 文件级）
  - 执行注记：subagent 代码+测试落盘后结果未返回、文档缺失 → 主线程验盘接管，亲自复跑测试取证 + 补写变更文档（教训固化：派发硬约束须含「结束前真实写盘并自检」）

## G-4 主进程接线迁移（轨A，依赖 G-3a）

- [x] Task 4-pre **契约补口**（G-4 前置，s0601 MINOR）：`host_protocol` 1.0.0→1.1.0（+`seed-fingerprint`/`expect-write` 两条主→子消息，纯新增向后兼容）
  ✅已闭合（2026-09-11）：G-4 前置勘察发现 V0.5 冻结的 14 型遗漏 v1 设计本列的 seed/expectWrite 通道 → 跨进程形态无法实现 I2 `expectWrite` 与 `InterestRevalidator` 兴趣集（R1-R4 零收窄红线）→ **人类授权「补契约再开工」**
  → 契约 + CHANGELOG + Python 契约套件（**56 passed**）+ protocol.ts 投影（`PROTOCOL_VERSION='1.1.0'`/16 型）+ hostRuntime 承接（`HostPipelineOps` 注入 + 缺省 WARN 不静默）
  + vitest 契约套件（模块9 **138 项全绿**=134 零劣化+4 新增）+ 模块9 AGENTS.md/工程目录拓扑锚点同步 + cherry 消费方冒烟 **83 passed**；**GN-004 契约补口审查 CAUTION-PASS 零阻断**（K1-K8 独立实证 + 三数字对账一致 + 先红后绿；OV-1~OV-4 已修，OV-5「工作区非 git 仓库→回退锚点表述不可执行」已改表述并提请人类裁定）；变更文档 `20260911_模块0_F7协议补口.md`）
  - 闭合判据：契约差异纯新增（既有 14 型/字段/错误码枚举零变更）+ 投影逐字一致 + rules-3 §五 rubric 全过 + GN-004 无硬阻断；回退锚点 = 1.0.0 态（文件级人工重建）
- [x] Task 4: idePanelIpc 瘦身（watcher 三件套 → 单一 WatcherHost 成员）+ InProcessHost + 既有 155 项复跑零劣化 + 双形态契约套件双跑
  ✅已闭合（2026-09-11）：I2 双形态落盘——`watcherHost.ts`(接口+工厂)/`inProcessHost.ts`/`utilityProcessHost.ts`；watcherHostClient +seed/expectWrite send；idePanelIpc 三件套→单 host 成员 + guard 测试兼容 getter + onFrameEmitted 订阅面；
  idePanelWiring 去 monkey-patch。**cherry idepanel 15 files / 202 tests passed**（既有 14 files 192 项逐项数字不变 = 零劣化 + 新增双形态套件 10 项）；
  `idePanelContract.test.ts` **61 项且该文件未编辑**（IPC 面契约零变更）；模块9 **18 files / 138 tests passed** + typecheck 零错 + build 绿（零改动无外溢）；
  GetDiagnostics 7 文件零诊断。**注**：spec 行「155 项」为 F7 前原始资产口径，G-4 入口实测基线已随 G-2(+22)/G-3b(+15) 升至 192；
  变更文档 `20260911_模块0_F7G4主进程接线迁移.md`。**GN-004 G-4 出口审查 = 警示放行 CAUTION-PASS 零阻断**（K1-K8 独立实证：逐文件零劣化数字链 / `idePanelContract.test.ts` mtime 停 09-03 零编辑 + 61 全绿 / 双形态 `defineContractSuite` 同函数双跑 + 假 fork 真 decode+encode / public 与模块9 本轮零改动），
  OV-1（saveFile 未走 I2 → 已修）/OV-2（utility log 静默 → 已修）/OV-3（类型级 import client 内部 → 已修）修复后主线程复跑 202 全绿）
  - 闭合判据：155 项全绿 + 双形态套件绿；回退锚点 = G-2 ✅（实测口径：G-4 入口基线已随 G-2(+22)/G-3b(+15) 升为 192，核对以 192 既有 + 10 新增 = 202 为准）
  - G-5 承接（本轮显式登记）：`HostPipelineOps` 真实实现（guard+revalidator 装配 / engine→debouncer→guard→emitter 全链）+ 生产切 `UtilityProcessHost`（跨进程 seed/expectWrite 真实承接 + stateMirror/frameReconciler）+ OV-4 Debouncer 签名适配 + 「I2 面已无 `guard` 测试兼容 getter 生产依赖」复核

## G-5 复验与对账接线（轨A，依赖 G-4）

- [x] Task 5: InterestRevalidator 接线 + seq 对账/gap/resync + 指纹镜像 + recover 重放 + D-1 断流差分 ✅已闭合（2026-09-11：模块9 **21 files/158 tests**（既有 18 文件 138 项逐项零劣化 + 20 新增）+ typecheck 零错 + build 绿；
  cherry **18 files/219 tests**（既有 15 文件 202 项逐项零劣化 + 17 新增）；**D-1 红绿两态在案**（红 900ms 陈旧 / 绿 222–228ms 收敛；生产口径 T=5000 真跑 5016–5027ms）；**D3 生产缺省切 UtilityProcessHost**（kill-switch WATCHER_HOST_CLIENT=inprocess）；**GN-004 G-5 出口 = 警示放行 CAUTION-PASS 零阻断**（K1-K9 独立实证；OV-1 生产路径遮掩维持登记→G-6a/G-7b、OV-2 工厂缺省断言已补、OV-3 recover 收窄维持登记、OV-4 文档改区间、OV-5 无需动作；
  主线程另修 HostPipelineOps 重复定义）；
  变更文档 20260911_模块0_F7G5复验对账接线.md；
  逐项实证原文 → [archive/anchors/spec/03_F7G5台账原文.md](file:///d:/eureka_agent/.trae/documents/archive/anchors/spec/03_F7G5台账原文.md)）
  - 闭合判据：D-1 红绿两态均在案 + 断流注入复验兜住实测；回退锚点 = G-4 ✅（实测口径：模块9 158 = 138 既有零劣化 + 20 新增；cherry 219 = 202 既有零劣化 + 17 新增）
  - G-6a 承接（本轮显式登记）：**真机 Electron `utilityProcess.fork` 生产缺省路径端到端验证**（OV-1）+ D-6a 镜像成本实测（真实大仓占空比）+ OV-4 Debouncer 适配（inProcessHost）+ 子→主 `seq-gap` 发射点

## G-6a 压测电池（轨A+轨C 汇入，依赖 G-5 + G-3b）

六族压测，每族先红后绿（红锚 = 现状/无防护形态先跑出反例，绿 = 修后断言）：

- [x] Task 6a-1 **风暴族**：①10k 写入风暴（合成树，消化时间 + 期间 M3 直方图 + 收帧比）②1k rename 风暴（成对事件，收帧比≤2 的合理性实测）③30min 持续 churn 浸泡（soak：M2 CPU 漂移 + M6 RSS 漂移 + 句柄泄漏观察）✅已闭合（2026-09-12：红=裸引擎直发 ratioUniq=5.01 / rename 非原子 ratioRenames=2；绿=全链 ratio=1 精确 + M5 三件套达标；**soak 30min 主线程后台真跑**：359 采样 + summary，RSS 53.2→58.8MB 六桶均值平稳无单调泄漏、CPU 首末 1.34→1.28 无漂移、eventsRaw==eventsPass==15243 零丢失、overflow/resubscribe/churnErrors 全 0；OS 级句柄维持 G-1a「无 handle.exe 当前不可判定」登记；证据 storm/ + soak/）
- [x] Task 6a-2 **病态树族**：深嵌套 >50 层 / CJK 长路径（#250 运行时形态复测）/ 万级平铺单目录 /（若平台支持）符号链接环——逐形态断言零崩溃零失控 + **V1 追加：长路径事件可达性断言（≥260 UTF-16 字符路径在 `\\?\` 前缀下事件必达）+ 真实树构建期忽略目录风暴实测** ✅已闭合（2026-09-12：红=v1_longpath_red armA 退出码 3221226505（#250 崩溃形态复现）/armB Invalid handle 0 事件；绿=前缀臂事件必达；P1-P4 + R1 七 JSON 在案；pathological/；**OV-A 登记**：R1 真实树 waitQuiet 20s 窗口并发全量跑下可 fail，隔离复跑 7 passed|1 skipped 绿——时序敏感负载噪声，与 H1 同档）
- [x] Task 6a-3 **故障注入族**：kill 子进程 / kill 主进程孤儿化 / 看门狗失效 / 事件流断流（杀引擎）/ **溢出注入（N-1 重订阅实测，含 fs.watch 溢出形态）** / 2MB 大帧 / 高频小帧洪泛 ✅已闭合（2026-09-12：七注入点红绿双臂全在案——kill 子 28ms 可判定/假死对照红/parentPort close 自退 0ms/孤儿化 SIGKILL 归因限制标注、看门狗失效红+复位绿、断流红 900ms 零帧 vs 绿 222-228ms 收敛、**溢出重订阅实测**（subs 更换=true + 重订阅后真帧到达 + fs.watch F-2 filename=null 形态）、2MB 大帧分红 A 直读/红 B 分片缺位 vs 绿分片、万级小帧洪泛红 10000 直通 vs 绿收帧；fault_injection/；
  **SB-B 登记**：engineBlackout_run_final.txt 为失败残留日志（并发抖动 1 failed），非当前态——GN-004 亲跑全量 2/2 绿，人类裁决「已知悉，修正后继续」，证据卫生标注 `_STALE_NOTE.md`）
- [x] Task 6a-4 **并发干扰族**：风暴期间面板开闭 50 次（watchRoots IPC 往返延迟分布，p95<50ms）+ 风暴期间门控求值（M7 不劣化）✅已闭合（2026-09-12：红=chokidar as-is 生产红本尊风暴期往返 p95 335.2ms 劣化 33.39×/门控 p95 167.66ms 劣化 4.71×；绿=全链真子进程风暴期 p95 0.77ms（余量 65×）/门控 p95 42.39ms 比率 1.20 与 rc3 四格表互证一致；**D1 红臂设计变更**（parcel 裸引擎首跑证伪形不成洪泛→改取 chokidar 红本尊，论证在测试头注 L25-43）；concurrency/REPORT.md）
- [x] Task 6a-5 **asar 投毒族**（Electron 上下文）：监视树投毒 foo.asar 复刻 F7 uncaught 栈（现状先红）+ 修后零 uncaught + 子进程自检 stat + 强制崩溃恢复可见 ✅已闭合（2026-09-12：红=真 Electron utilityProcess 上下文裸订阅投毒树复现 `Invalid package` + 原生层 archive.cc:215 + code=1 walkDone=false + RED_PARENT_ALIVE 两轮；绿=dist 真身 fork 零 uncaught + SELF_CHECK ok scanMs=9 + 真 kill signal-0 双证据 + 重拉恢复可见；**不可判定登记**：目录形态 .asar 在 Electron 41.2.1 utilityProcess 下不抛（与 F7 主进程现场行为差，变量未分离）；asar/REPORT.md）
- [x] Task 6a-6 **门控族**：桥死 mock + 2.05s 延迟 + 52 终态并发（与 G-3b 四格表互证，端到端形态）✅已闭合（2026-09-12：红=真 HTTP 桥悬挂串行 3010ms 不 settle/桥慢串行 1922ms vs 并发 314ms；绿=52 非终态并发求值 1032ms ≤1.5s fail-closed 与 G-3b 1003ms 同量级互证 + 连接拒绝 43ms 快速失败；gating/）
  - 闭合判据：六族全部有红有绿 + 每族证据落 `test_reports/f7_stress_<ts>/`；回退锚点 = G-5 ✅（证据落 `test_reports/f7_stress_20260912/` 八子目录；**G-6a 承接项全收口**：OV-1 真机 Electron fork 端到端绿（decodeOk=10/0）+ D-6a 镜像成本实测（真实大仓 38871 文件 3.27s/全树 30s 占空比 10.9-11.3%→「全树镜像+30s」证伪，兴趣集标定成立）+ OV-4 Debouncer 适配（idePanelBridge 换 @watcher-host，cherry 219 零劣化）+ 子→主 seq-gap 发射点已补（schema 已有该型，hostRuntime.reportEngineFault 先红 3 failed→绿 5/5+67/67）；**GN-004 出口 CAUTION-PASS + SB-B 人类裁定已知悉**）

## G-6b 红绿对照总表（轨A，依赖 G-6a + 轨B）[V2]

- [x] Task 6b: 同一探针重跑 + B-1 基线 vs B6 实测七指标并排红绿总表 + G0-G5 断言集全绿 + 黄档清单（级 1）/ 杠杆序执行记录（级 2，若触发）
  ✅已闭合（2026-09-12）：**B6 主进程侧探针**（Electron Browser + `utilityProcess.fork(dist/host/watcherHost.cjs)` 真身，注入器独立进程）两档实测 → `test_reports/f7_b6_20260912/`（B6_real/B6_synth JSONL + verify_b6.py 逐条重算 + `red_green_table.md/.json` 七指标红绿并排）；
  七指标机械判档 **6 绿 + M7 黄（桥活 p95 71.44/76.61ms 超 50ms 绿线 → 级 1 黄档清单 1 项 + 阈值覆盖缺口登记）**；
  收益分账两段未混同（C1−C0 / C3′−C1）；
  G0 门槛五项机械前奏全达成（主进程风暴 loop p99 36.04ms / 主进程 CPU 0.23% vs utility 19.04% / 零 uncaught 零 fault / 挂载 ms 级 / 收帧比 1.03）；
  **R1 直接证据**：风暴期出帧去重路径 2000/2000 = 无文件静默丢失；G0-G5 断言集全绿（模块9 32 files/203+2skip + typecheck/build 零错 + cherry 18 files/219）；
  探针三处仪器缺陷（风暴 0 帧/digest 空转、real 档自注入、M4 突发伪影）跑中发现并修正；
  变更文档 `20260912_模块0_F7G6b红绿对照总表.md`）
  - 闭合判据：红绿总表存在且**每指标有红数字与绿数字**（不接受只有绿）✅（七指标逐格有红有绿，红列全部溯源 B-1/G-3b/G-6a-6 在案证据）+ 级 1/2/3 处置记录齐 ✅（级 1 = M7 黄档 1 项 + 缺口登记；级 2 未触发；级 3 = G-1a 已闭合 + B6 无新增）
    + 人类 V2 裁决留痕 ✅（**2026-09-12 人类 V2 批准 G-6b 通过**；M7 黄档经白话解释后人类裁决 = **「先深挖为什么慢」** → **深挖已完成**（证据 `test_reports/f7_b6_20260912/m7_probe/REPORT.md` + `m7Probe.cjs` 6 臂 + `B6_real_gateearly.jsonl`）：**结论 = M7 桥活不存在结构性慢**（典型 15–35ms，其中 ~12ms 为 52 并发挤一个 loop 的服务器排队地板）；
    71-77ms = **高方差尾部单点抽样**（同代码同机器相隔半小时 p95 摆动 46.69 ↔ 71.44，≈1.5–2×）+ **n=15 使「p95」退化为 max**；
    已逐一证伪 Electron 环境 / 门控臂代码本身 / 冷连接 / 运行上下文累积（同运行内 early p50 31.19 vs late 30.14）。**定档最终裁定（人类，2026-09-12）= 「严格单轮 p50 判」→ M7 维持黄档**：
    先批准**口径修订**（桥活判定改用 p50，p95 尾部单列、n≥100 才参与判定；回填增强A §A2.1），落地后如实报告官方 real 轮 p50 = 50.21ms **微超 0.21ms**
    （并更正先前「p50 全在绿线内」的不准确表述）→ 人类据此裁定维持黄档、50.21 点值与尾部如实登记；
    **两处 spec 待补项登记**（① 阈值表 M7 黄/红波段仅覆盖桥挂起/桥死，未覆盖桥活 ∈ (50ms,1.5s)；② n=15 使 p95=max 无分辨力））

## G-7a 机械回归（轨A，依赖 G-6b）

- [ ] Task 7a: 四套件 + 模块8/模块9 零劣化 + s0402 三重闸门（单测→E2E→Mock 回归，不可跳关）+ 五类对抗用例入库 + app.log 全时段无 ≥1000ms durationMs 尖刺扫描断言
  - 闭合判据：全绿 + 日志扫描输出在案
  - **暂停（2026-09-12 人类指示）→ 恢复（2026-09-13 人类指示「推进 F7」+ AskUserQuestion 确认「恢复 G-7a」）**。
  - **执行结果（2026-09-13）——3/4 子项闭合，第 4 子项口径待裁决**：
    - ① 四套件+模块8/9 **全绿零劣化**：modules 874+14sub / main 1200+8skip（+69=F7 idepanel 新增，0 failed）/ renderer 3145+25skip（+14/+2=F 系列）/ browser 82（+16=F 系列）/ 模块8 52 / 模块9 32 files/203+2skip。证据 `test_reports/f7_g7a_20260913/{suites,suites_vitest,suites_postfix}.log`。
    - **先红（本任务核心产出）**：integration 冷启动失败 → 定位为 **F7 真实缺陷**（`idePanelIpc` 单例模块求值期即 `utilityProcess.fork()`，早于 `app.whenReady()`）→ 主进程 load 崩溃、API 23334 不监听。已修复（host 惰性化）：integration 11+1 → **12 passed**（= 基线）。变更文档 `20260913_模块0_修复watcher宿主早于appReady创建.md`。
    - ② s0402 三重闸门（适用部分）**已闭合**：Test1 模块9 203+2skip + cherry 定向 219 / Test2 renderer 3145+25skip / Test3 browser 82；证据 `test_reports/frontend_gate_G7a_20260913/`（四固定文件齐备）。
    - ③ 五类对抗用例**入库确认**（v2 §九-2 定义）：风暴 `storm.6a1` / asar `engineBehavior`+`parcelEngineAdapter` / 杀进程 `faultInjectionProcess` / 门控桥死 `gatingBridgeDead` / 语义守望 D-3 `ignoreRules.parity`+`storm.6a1` rename——均在模块9 套件且本轮全绿。
    - ④ app.log 尖刺扫描：**工具 + 全量基线在案**（`scan_applog.py` + `applog_scan.json`）；**人类口径裁定（2026-09-13）= 口径维持原意「任何操作都不应有卡顿感」**，**不**收窄为「仅面板开启时段」——「不卡顿」记为**未证伪**（非已闭合/非已证伪），**后续持续记挂**；若已知某类高延迟记录一定致卡手感则应**同时改进**，否则待人类活测反馈再议。
   - **结论**：本行**暂不勾选**——①②③ 与缺陷修复已闭合；④ 按人类裁定登记为「未证伪的持续观察项」。详情变更文档 `20260913_模块0_F7G7a机械回归.md`。
   - **附：测试资产盲点已闭合**——`FATAL_PATTERNS` 补入 `App threw an error during load` + `cannot be created before app is ready`（人类 2026-09-13 批准），变更文档 `20260913_模块0_dev冷启动致命模式补项.md`；integration 复跑 12 passed。

## G-7b 联合活测窗口（轨A，依赖 G-7a；与 S4.5 T16/T17/T18 合流）[V3]

> **启动前现状（2026-09-14 01:40，历史记录）**：**阻塞已解除，窗口当时未启动**。此前阻塞项 = renderer OOM 崩溃（2026-09-13 测试项 #2 段 1 触发，曾致 dev 全链退出）——已于 2026-09-14 定位并修复：根因 = React 19 **dev** 构建组件级性能埋点 `performance.measure` 无界累积（仅**展开 IDE 面板**即 ~345 条/s ⇒ 5 分钟内 `reason:oom`；生产构建无此埋点），修复 = A（dev-only 有界缓冲守卫）+ C（面板重子树 memo 化 + 回调稳定化），红绿对照与回归见 [变更文档](file:///d:/eureka_agent/.trae/documents/20260914_模块0_OOM消融测量方法修复.md) §7。**该修复不改变本 Task 的闭合判据与顺序**；段 1 重测须在本修复后的 dev 上跑。人类 2026-09-13 指示「先对齐现状 + 汇报、暂不启动」→ **已于 2026-09-14 02:11 启动（见台账 G-7b 行：段1/段2/段3 完成 + R2 修 D-1/D-2 + GN-004 CAUTION-PASS）**。

- [ ] Task 7b: 四进程按 STARTUP.md 恢复 → 单窗口顺序：**①T16 残余四观察项清零（「先于五条」仅约束与 F7 五条的相对序，逐项对账口径以 S4.5 checklist L148 为准**）→ ②F7 验收五条编入 T17 场③、场①②④ 兼作全局卡顿探针 → ③T17 四场坐签 → 合并闭合登记（T16 闭合 → T17 闭合 → T18 收口吸收 F7 锚点闭合：变更文档状态机/拓扑终态/缝接表 v5 登记模块9——**缝接表修订随 T18 提请人类授权**）
  - 闭合判据：spec「联合活测合流」Scenario 逐条满足 + 人类 V3 批准留痕 + 任何一场卡顿感即记 F7-G0 活体反例并触发级 2 请示线
  - **执行现状（2026-09-14 13:3x，人类裁定后）**：R3 环境重启 + OV-1 补修复验通过（记录档 §十）→ **人类裁定「暂当 F7 完毕，桩留着，待观察项记未证伪即可，回归 S4.5 继续下一步活测」+ V4 维持现状**（记录档 §十一）。**F7 五条中 1/2/4/5 已证；第 3 条「治理链路照常」= 唯一遗留显著项，且正是 T17 场① 内容**（不另起 F7 动作）。**T17 四场坐签 = 未闭合**（不自裁定免签），场① 即刻启动；V3 待四场完成。

## 后续（本 spec 外，登记不断链）

- [x] V4 裁决项：QUIESCED 降级态升格面板常驻可视（模块8 触点，做则走 s0402）——待人类裁决回填；V3 前须闭合 **(2026-10-05 对齐：下方 2026-09-14 裁决「维持现状（不改）」已自记「本项闭合」，补勾以消未勾失真)**
  - **裁决（2026-09-14）= 维持现状（不改）**：不升格为面板常驻状态条/角标；D-1 已交付的「面板时间线显式降级条目」即最终形态。留痕 → [G-7b 记录档 §十一](file:///d:/eureka_agent/.trae/documents/20260914_模块0_F7G7b联合活测记录.md)。**本项闭合**。
- [ ] T18 正式收口（联合活测完成后按 S4.5 spec 既定路径推进）

# Task Dependencies

- 轨A：G-0 → G-1b → G-2 → G-3a → G-4 → G-5 → G-6a → G-6b → G-7a → G-7b（严格串行）
- 轨B：G-1a 无依赖（v3 §三 原口径 + 增强A §A4「B-1 建议先行」）；产出硬喂 G-3a（分账）与 G-6b（红绿分母）
- 轨C：G-3b 无依赖；G-0 后任意时刻插入第三并行槽；汇入 G-6a 前置条件
- G-6a 硬条件 = G-5 绿 + G-3b 绿；G-6b 硬条件 = G-6a 绿 + G-1a 基线落盘

# GN-004 审查要点表（逐检查点 keypoints——每个闸门审什么，显式钉死）

| 检查点 | 时机 | GN-004 keypoints（审查焦点，非泛泛合规） |
|--------|------|------------------------------------------|
| V0.5 | Task 0.1 后 | host_protocol schema 的 rules-3 §五 rubric 全过；版本化登记（1.0.0 起 + CHANGELOG 措辞）；模块9 protocol.ts 投影一致性测试存在且先红后绿；既有 ide_panel schema diff 为空 |
| G-0 出口 | Task 0.3 后 | shared/ 五件零 Electron 依赖静态断言；依赖 DAG 断言可执行且先红后绿；拓扑/AGENTS.md 落盘与 v3 §2.9 一致 |
| G-1a 出口 | Task 1a 后 | 四配置对照表真实性（JSONL 原始数据可复算，非誊抄）；§A1.4 预估逐条对账（替换/证伪有标注）；是否触发级 3（若触发查 L3 请示留痕） |
| V1 | Task 1b 后 | 双形态 smoke 证据；#250 fuzz 报告与判定逻辑；反向红锚（不配 asarUnpack 构建失败）在案；backend 钉死断言存在 |
| G-2 出口 | Task 2 后 | 三类 kill 注入的**时间线证据链**（非自述）；入口 ≤100 行实测；心跳对账日志采样 |
| G-4 出口 | Task 4 后 | 155 项零劣化（前后数字链）；双形态契约套件同组断言双跑记录；idePanelIpc 瘦身后 IPC 面契约零变更 |
| G-6a 出口 | Task 6a 后 | 六族压测**每族红锚存在性**（先红证据，防只跑绿）；soak 30min 漂移曲线；溢出重订阅实测记录 ——**已执行（2026-09-12）CAUTION-PASS**：K1-K8 独立实证（六族红锚逐族原文核验+亲跑复现 #250 / soak 360 行亲算平稳 / 溢出重订阅三证据 / D1 论证成立附 OV-C / 镜像兴趣集无扩面 / seq-gap 先红后绿时序对账 / cherry 219+模块9 亲跑对账 / asar 三件套齐）；**SB-B（engineBlackout 残留矛盾日志未登记）人类裁定「已知悉，修正后继续」**；观察项 OV-A~OV-G 落 note |
| V2 | Task 6b 后 | 红绿总表逐格核对（七指标 × 红/绿数字均可溯源到 JSONL）；收益分账正确性（C1−C0 与 C3−C1 未混同）；**G-3a 分账段与 G-5 D-1 红绿两态溯源抽核（GN-004 观察项 OV-1 落法：机制核心证据不后置到 V2 才首见——G-3a/G-5 出口时主线程先行自查留痕，V2 复核）**；级 1 黄档清单与级 2 杠杆序执行记录；G0 量化是否达「机械轨道抽屉」门槛 ——**已执行（2026-09-12）CAUTION-PASS**（明细见下注〔V2 检查点〕）|
| G-7a 出口 | Task 7a 后 | 四套件零劣化；s0402 三重闸门顺序证据（无跳关）；日志尖刺扫描输出 |
| V3 | Task 7b 后 | 联合活测记录（T16 四项清零证据 + F7 五条 + 四场坐签）；卡顿反例登记（若有）与请示线触发记录；rules-6 §六 文档完整性；锚点闭合清单（spec §九 口径）逐项 |
| 各 [V] 节点 | — | AskUserQuestion 调用记录存在（不得以 GN-004 通过绕过人类裁决） |

> **〔V2 检查点·已执行明细（2026-09-12 CAUTION-PASS）〕**（自「检查点」表 V2 行外移为注，逐字保留；原行内「——」/「**」为格式标记）：
> 已执行（2026-09-12）CAUTION-PASS：K1-K11 独立实证（亲跑 python 复算 `B6_{real,synth}.jsonl` 绿列逐字一致 + 红列逐格对 `baseline_table.json` 一致 / 判定列确由 `verify_b6.py` `grade_all()` 派生 / 收益分账三段未混同 / G-3a 分账 + G-5 D-1 抽核通过 /
> emitMirrorNow 兴趣集无扩面 / OV-F seq-gap 零基线口径属实且已登记待裁决 / 级 1 M7 一项 / G0 五项门槛均有 JSONL 支撑 / G0-G5 断言集与声明逐项一致 + GN-004 亲跑 `idePanelBridge.test.ts` 6/6 判「非掩盖真实回归」 / mtime 证 public 零触碰 + 生产源码零改动 / 台账无伪造标识）；
> **SOFT_BLOCK SB-B（M4 文本两树 100/100 vs synth 99/100）→ 人类裁定「已知悉，修正后继续」→ 修正已执行**；观察项 OV-1~OV-6 如实登记；**人类 V2 批准 G-6b 通过**（G0 机械前奏达标，「机械轨道抽屉」手感终审留 V3）。

# Subagent 执行台账（rules-0 §四-11）

> 填写口径：subagent_type 列取三枚举值（parallel-sub-agent / general_purpose_task / GN-004）；主线程内联执行的任务该列填 `—`，并在 actual agent id 列注明「主线程（非subagent）」。

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---------|-------|---------------|---------|-----------------|---------|-----------|------|
| G-0 Task0.1 | — | parallel-sub-agent | host_protocol.schema.json + 契约测试套件 | 缺失（Task 工具返回未含 agent 标识；2026-09-11 一次拉起即完成） | 本 tasks.md + .trae/documents/ | 无（纯新增） | 已完成 |
| G-0 Task0.2 | — | parallel-sub-agent | 模块9 骨架 + shared/ 五件 | 缺失（工具未返回 ID；2026-09-11 一次拉起完成，66/66） | 同上 | 无 | 已完成 |
| G-0 Task0.3 | — | — | 模块9 AGENTS.md + 拓扑修订 + depDag 断言 | 主线程（非subagent） | 工程目录拓扑.md | 无 | 已完成 |
| G-1a | 轨B | parallel-sub-agent ×4（lineage 见下行注） | B-1 四配置基线对照表 + JSONL | 缺失（工具未返回 ID；四次拉起：①②直跑被寿命掐断但 JSONL 零损失落盘 ③搭编排器+后台拉起即返回 ④汇总对账落盘，retry_count=3，failure_reason=subagent 寿命 < 测量总长） | test_reports/f7_baseline_20260911/ + 增强A 档回填 | 无（纯测量） | 已完成 |
| G-1b | 轨A | parallel-sub-agent（+调研 subagent ×2：#250 外部搜索 / 丢帧归因实验） | 打包链 + fuzz 报告 + 反向红锚 | 缺失（工具未返回 ID；施工一次拉起完成；V1 裁决前两路调研各一次拉起） | .trae/documents/20260911_模块0_F7G1b打包奠基.md + test_reports/f7_g1b_20260911/ | V1 裁决点 | 已完成（V1 三裁落痕） |
| G-2 | — | parallel-sub-agent（施工）+ 主线程（文档回填） | seam 三件套 + kill 实测时间线 | 缺失（工具未返回 ID；一次拉起完成） | .trae/documents/20260911_模块0_F7G2薄切片seam.md + test_reports/f7_g2_20260911/ | G-0 冻结态 | 已完成 |
| G-3a | 轨A | parallel-sub-agent | engine/ + pipeline/ + 收益分账对照段 | 缺失（Task 工具返回未含 agent 标识；2026-09-11 一次拉起完成，含证据真实落盘+文档自检回填） | .trae/documents/20260911_模块0_F7G3a引擎层.md + test_reports/f7_g3a_20260911/ | G-2 seam 态 | 已完成（主线程复跑三命令独立取证） |
| G-3b | 轨C | parallel-sub-agent（代码+测试）+ 主线程（验证+文档） | gateState 修复 + 四格表 | 缺失（工具未返回 ID；一次拉起，gateState.ts 修复 + gateState.rc3.test.ts 落盘；变更文档与测试实证由主线程完成） | .trae/documents/20260911_模块0_RC3门控止血修复.md | git 文件级 | 已完成 |
| G-4 Task4-pre | — | — | 契约补口 host_protocol 1.1.0（契约+CHANGELOG+两套契约测试+投影+承接+锚点） | 主线程（非subagent）；审查由 GN-004 subagent 承担 | .trae/documents/20260911_模块0_F7协议补口.md | 1.0.0 态（文件级人工重建） | 已完成 |
| G-4 | 轨A | parallel-sub-agent | idePanelIpc 瘦身 + 192 项零劣化 + 双形态契约套件 | 缺失（Task 工具未返回 ID；2026-09-11 一次拉起完成） | .trae/documents/20260911_模块0_F7G4主进程接线迁移.md | G-2 | 已完成（GN-004 出口 CAUTION-PASS 零阻断；OV-1~OV-3 已修 + 主线程复跑 202 全绿） |
| G-5 | 轨A | parallel-sub-agent | 复验/对账/镜像接线 + D-1 红绿 | 缺失（Task 工具未返回 ID；2026-09-11 一次拉起完成） | .trae/documents/20260911_模块0_F7G5复验对账接线.md | G-4 | 已完成（GN-004 加强出口审查 CAUTION-PASS 零阻断；OV-2/OV-4 已修 + 主线程修重复定义 + 复跑模块9 158 全绿） |
| G-6a | 批次1×2 + 批次2×2 + 承接×1 | parallel-sub-agent ×5 + 主线程（soak 30min 后台 + 复验 + 锚点收口） | 六族压测证据包 | 缺失（Task 工具不返回 agent 标识；五次拉起各一次完成——批次1 SA 风暴+病态树/SB 故障注入+门控（产出经磁盘实证，返回报告因网络中断丢失）、批次2 SC 并发干扰/SD asar+OV-1+seq-gap、承接 OV-4+D-6a；soak 由主线程后台跑——G-1a 先例） | test_reports/f7_stress_20260912/ + .trae/documents/20260912_模块0_F7G6a压测电池.md | G-5 | 已完成（GN-004 出口 CAUTION-PASS；SB-B 人类裁定已知悉修正后继续——修正=_STALE_NOTE 标注+偏差补登记） |
| G-6b | — | — | 红绿对照总表 + B6 主进程侧探针 + G0-G5 断言集复跑 | 主线程（非subagent）；审查由 GN-004 subagent 承担 | test_reports/f7_b6_20260912/（red_green_table.md/.json + B6_{real,synth}.jsonl + verify_b6.py）+ .trae/documents/20260912_模块0_F7G6b红绿对照总表.md | G-5 | 已完成（明细见下注〔执行台账·G-6b〕） |
| G-7a | — | 主线程（非subagent） | 回归总对账 + 三重闸门记录 + 先红缺陷修复 | 主线程（非subagent） | .trae/documents/20260913_模块0_F7G7a机械回归.md + 20260913_模块0_修复watcher宿主早于appReady创建.md + test_reports/f7_g7a_20260913/ + test_reports/frontend_gate_G7a_20260913/ | v2 原样 | 3/4 子项闭合（四套件+模块8/9 零劣化 ✅ / s0402 三重闸门 ✅ / 五类对抗用例入库 ✅ / app.log 尖刺扫描=工具+基线在案，**人类裁定口径维持原意「任何操作不应有卡顿感」、「不卡顿」= 未证伪、持续记挂**）；**先红发现并修复 F7 真实缺陷**（watcher 宿主早于 app ready 创建 → 主进程 load 崩溃），integration 11+1 → **12 passed**；按人类批准补入 `FATAL_PATTERNS`（integration 12 passed）。**暂停令已于 2026-09-13 由人类解除；G-7b 暂不启动（人类指示先对齐现状+汇报）** |
| G-7b | — | — | 联合活测（人类主导，主线程陪同记录） | 主线程（非subagent） | 全锚点 | — | 进行中（2026-09-14 02:11 启动；**段1 机械轨道抽屉/全局丝滑 重测通过**——面板展开 + watcher 在位 @02:11:27 + 提示词 @02:11:38 + 四步任务全成（`sandbox/f7_live_r2/`）+ 无 `reason:oom` + Crashpad 无新增 dump；**段2 风暴体感 ✅**（10,000 文件，内存 626→峰值 1361→回收 −512.6→856.8 平台，UI 零 ≥1s 尖刺）；**段3 降级可见性 ✅**——首轮暴露结构性缺口 D-1，经三层补齐后 R2 真机兑现（kill 宿主 → 面板时间线「watcher 子进程不可用，自动恢复中」→「watcher 已恢复」）；另修 D-2 面板编辑永久锁（按 `error.code` 分流 + OV-1 补修，状态条 `编辑已锁定` → `人类可编辑`）；**GN-004 = CAUTION-PASS（无 SOFT_BLOCK）**；下一步 = T16 残余四观察项显式归零 → T17 四场坐签 → T18 收口。**（2026-09-14 13:3x 追加）R3 环境重启 + OV-1 补修两态复验通过；人类裁定「暂当 F7 完毕（桩留着）+ V4 维持现状 + 回归 S4.5 继续活测」；F7 五条仅第 3 条「治理链路照常」待证（= T17 场① 内容）；T17 四场未坐签 ⇒ V3 未闭合，场① 即刻启动。详见记录档 §十/§十一**） |
| 各检查点 | — | GN-004 | 按 keypoints 表逐点审查结论 | 缺失（工具未返回 ID） | note 审查记录区 | — | 已完成 11 项（V0.5 / G-0 出口 / G-1a 出口 / V1 / G-2 出口 / 契约补口 / G-4 出口 / G-5 加强审查 / G-6a 出口 / G-6b 出口 / **G-7a 出口（两轮：第一轮阻断→修正→第二轮警示放行 CAUTION-PASS）**）；**逐点结论与观察项明细见 keypoints 表（本文件「检查点」表）+ 各变更文档 §GN-004；台账原文（1,280 字符）→** [archive/anchors/spec/02_F7_GN004台账原文.md](file:///d:/eureka_agent/.trae/documents/archive/anchors/spec/02_F7_GN004台账原文.md)；余 G-7b(V3) 待启动 |

> **〔执行台账·G-6b 行「状态」单元格明细〕**（自台账 G-6b 行外移为注，逐字保留）：
> 已完成（**GN-004 V2 出口审查 = CAUTION-PASS**：K1-K11 独立实证（亲跑 python 复算 JSONL / 亲跑 `idePanelBridge.test.ts` 6/6 / mtime 扫描证 public 零触碰 + 生产源码零改动 / 判定列派生化有代码实证 / 台账无伪造标识）；
> **SOFT_BLOCK SB-B → 人类裁定「已知悉，修正后继续」→ 修正已执行**；观察项 OV-1~OV-6 落本档；**人类 V2 批准 G-6b 通过**；
> M7 黄档已完成定向深挖（结论=非结构性慢）并经人类最终裁定「严格单轮 p50 判」→ **维持黄档**（口径修订生效、两处 spec 待补项登记）→ **G-6b 全闭合**）

> ⚠️ **回退锚点口径修正（2026-09-11 实测）**：本工作区**非 git 仓库**（`git rev-parse` → fatal，无 `.git`）。上表「git 文件级」类回退锚点表述**不可执行**，实际回退一律按 **文件级人工重建**（新建文件删除即回退；修改文件按对应变更文档「现状原状」章节重建）。该系统性发现 = GN-004 契约补口审查 OV-5，待人类裁定备份机制。
