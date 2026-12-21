# F20 修复批 Wave 3 —— 红绿对照并排表（离线全量验收）

> 生成：2026-10-12（Wave 3 离线验收 subagent）。方法 = popper-sword-coding 收口验证（红绿并排 + 器械自检）。
> 改前 RED 证据源 = `../m/RED_d4runningstate_before_fix.txt`、`../r/red_run1|2|3.txt`、`../t/red_d4fastswitch_A3A6.txt`、`../t/red_d4canAbort_A4.txt`（Wave 1/2 留证，跑于产品修复落盘前）。
> 改后 GREEN 证据源 = 本目录 `G1|G2|G3|G4|G4b`（本次复跑，见各 .txt 原始输出；跑批器 `run_w3.py`，node.exe 经 Python subprocess、无窗 0x08000000、单跑 deadline 290s）。
> 判定列口径：RED=改前 FAIL；GREEN=本次 PASS；反事实锚状态 = 判据非恒真证明（翻转断言必炸 / idle·反事实案的行为对照）。

## Track M（main 项目 · D1 busy probe 接线 + D2-main getSessionRunningState）

套件：`src/main/services/agents/services/__tests__/EurekaAgentService.d4runningstate.test.ts`
改前汇总：**8 failed / 5 passed（13）**；改后汇总（G1）：**13 passed（13），rc=0**。

| # | 锚 | 改前结果（RED 证据） | 改后结果（GREEN 证据） | 反事实锚状态 |
|---|---|---|---|---|
| M1 | M1 终局：busy（lastTurnInFlight=true）⇒ 尾回合 assistant=processing + 块级零触发 | RED：`expected 'success' to be 'processing'`（:140） | GREEN（G1） | E2/E3 idle·unknown 案钉「不假 busy」分支 |
| M2 | E1 红→绿：busy 表含该核会话 ⇒ ok + 尾 processing + running=true + busy fetch ≥1 | RED：`expected 0 to be greater than or equal to 1`（:214，改前零 busy fetch） | GREEN（G1） | E4 probe 零调用钉死（confirmed-empty ⇒ fetch 恒 0） |
| M3 | E2 idle：busy 表空 ⇒ 尾 success + running=false | RED：`expected undefined to be false`（:231） | GREEN（G1） | —（与 E1 构成 busy/idle 对照对） |
| M4 | E3 fail-open：busy 端点不可达（probe=unknown）⇒ 尾维持 success + running=false（不假 busy） | RED：`expected undefined to be false`（:246） | GREEN（G1） | 与 E1 构成「可达/不可达」对照（失败关闭语义） |
| M5 | S1 红→绿：busy ⇒ { running:true, kernelSessionId, source }（修复前导出缺席） | RED：导出缺席 TypeError | GREEN（G1） | S3 no-mapping 零 fetch |
| M6 | S2 idle：busy 表不含 ⇒ { running:false, kernelSessionId } | RED：`mod.getSessionRu…` TypeError（导出缺席） | GREEN（G1） | — |
| M7 | S3 no-mapping：无映射 ⇒ { running:false, source:'no-mapping' }，零 fetch | RED：TypeError（导出缺席） | GREEN（G1） | 零 fetch 计数 = 不查表钉死 |
| M8 | S4 unknown：busy 端点不可达 ⇒ { running:false, source:'unknown' }（不假 busy） | RED：TypeError（导出缺席） | GREEN（G1） | 与 S1 构成 fail-open 对照 |

注：G1 STDERR 中 `[portSpectrum] bridge sidecar 缺席/未就绪 → 回退谱期望口（显式 WARN）` = 离线环境预期遥测（显式 WARN 非静默），不计红。

## Track R（renderer jsdom 项目 · D2 信封消费 + D3 清除守卫 + 同签名跳过守卫）

套件：`src/renderer/src/store/thunk/__tests__/messageThunk.f20rt.test.ts`
改前汇总（red_run3，10 例形态）：**6 failed / 4 passed**；中间形态（red_run1：7/10 failed；red_run2：10/10 failed——含两跑反事实证）。
改后汇总（G2，**定稿 8 例形态**）：**8 passed（8），rc=0**。
形态变迁说明：改前 10 例中的 `RED-D2r-a【mount 单发语义】`在修复定稿时**移至组件层承接**（产品实现将 mount 单发 busy 回放内联于 `AgentSessionMessages.tsx` mount effect，`messageThunk.ts:1940-1943` 块注登记），thunk 套件定稿 8 例。

| # | 锚 | 改前结果（RED 证据） | 改后结果（GREEN 证据） | 反事实锚状态 |
|---|---|---|---|---|
| R1 | RED-D3-1 缺陷复现：核 busy + 活跃消息 + 卸载 complete() ⇒ 守卫窗口内 loading 保持 true | RED（red_run1/2/3 三跑同红；改前 :3208 无条件清） | GREEN（G2） | RED-D3-3 idle 反事实（complete 后照常清，翻转必炸）GREEN |
| R2 | RED-D3-2 漏斗防漏：finishTopicLoading 路径（sendMessage finally）同场景不清 | RED（改前 :127 无条件清） | GREEN（G2） | 同 D3-3 |
| R3 | RED-D3-4 fail-open：探针不可达 ⇒ 立即清 + degraded 日志在场 | RED（改前无 degraded 留痕） | GREEN（G2） | E3 侧（M 轨）同语义钉死 |
| R4 | RED-SG stale processing 收敛：processing→success 同 id ⇒ 必须 REPLACE | RED（改前同签名跳过） | GREEN（G2） | SG-回归护栏：两侧皆终态时同签名仍跳过（非恒真）GREEN |
| R5 | RED-D2r-b 信封透传：GetHistory running=true ⇒ 消费置 loading + guard 复位 + finally 守卫持有 | RED（改前信封无 running 消费） | GREEN（G2） | RED-D2r-b-反事实（信封无 running ⇒ finally 照常清）GREEN |
| R6 | RED-D2r-a mount 单发语义（getKernelRunningState running=true ⇒ loading 置真 + guard 复位） | RED（red_run1/2/3；改前原语缺席） | **移组件层承接**：A3 案 GREEN（G3；`getKernelRunningStateCalls>0` 仪器证产品调用发生） | A3-反事实（idle ⇒ 锚不在场）GREEN |

## Track T（renderer-browser 项目 · D4 快速切换信号丢失 A3/A6/A4）

改前汇总：d4fastswitch **2 failed / 1 passed（3）** + d4canAbort **1 failed / 3 passed（4）**。
改后汇总：d4fastswitch **3 passed（3）rc=0**（G3）；d4canAbort **1 failed / 3 passed（4）rc=1**（G4 + G4b 稳定复现，见下）。

| # | 锚 | 改前结果（RED 证据） | 改后结果（本次证据） | 反事实锚状态 |
|---|---|---|---|---|
| T1 | A3 核心案·改前红：在飞回合切走被洗写 → 切回（busy 仍在跑）⇒ ≤2s 工作锚在场 | RED：`[data-agent-working="true"] expected null not to be null`（red_d4fastswitch :450） | **GREEN**（G3，3/3） | A3-反事实（busy=idle + 无在飞 ⇒ 锚不在场，翻转必炸）在场且改前已绿（红锚日志 `[D4FS 红锚] A3-反事实翻转` 留证） |
| T2 | A6 post-D1 契约对照·改前红：busy ⇒ fetch 返 processing ⇒ REPLACE 尊重 processing + loading 不被 fail-open 清 | RED：`expected 'success' to be 'processing'`（red_d4fastswitch :488） | **GREEN**（G3） | 与 A3 同 fixture 族（洗写快照 = 反事实输入面） |
| T3 | A4-F1 洗写+busy·改前红锚：洗写态投影 false → busy 恢复写落 store ⇒ ≤2s 停止键回位 | RED：`data-loading expected 'false' to be 'true'`（red_d4canAbort :363） | **仍红（稳定复现 2/2：G4 与 G4b 同签名）** —— 判定 = **残余项② 预登记分支触发**（见下「A4-F1 红归因锚」），非本批产品修复回归 | A4-F3 idle 反事实 GREEN；A4-F2 翻转锚在场（`[D4AB 红锚]` 日志留证） |
| T4 | A4-F2 processing+busy 对照（非红锚，改前已绿） | GREEN（red 证据内 ✓） | GREEN（G4/G4b） | 本身为 A4-F1 的 busy 对照锚 |
| T5 | A4-F3 idle 反事实（非红锚） | GREEN（red 证据内 ✓） | GREEN（G4/G4b） | 判据非恒真证明本体 |
| T6 | A4-F4 双条件钉定 canAbort 两分量各钉一次（非红锚） | GREEN（red 证据内 ✓） | GREEN（G4/G4b） | 双分量 = 非合取恒真证明 |

## A4-F1 红归因锚（三件套 + 归因论证）

```yaml
red_attribution_anchor:
  defect_stack:
    - "G4/G4b 失败输出：AssertionError: 洗写+busy：恢复写落后停止键必须回位（true）: expected 'false' to be 'true'（AgentSessionInputbar.d4canAbort.test.tsx:363 waitFor，2s/100ms 共 20 拍走满）"
    - "产品侧定位：D2 mount 单发恢复写实现于 AgentSessionMessages.tsx:216-234（mount effect 内 consumeKernelRunningState → setTopicLoading(true)）——恢复写仅挂 Messages 挂载链"
    - "测试侧断言面：AgentSessionInputbar.d4canAbort.test.tsx:329 仅渲染 <AgentSessionInputbar>（独立渲染面，不挂载 Messages ⇒ 恢复写在本测试 store 内永不发生）"
  log_line:
    - "无 degraded/异常日志（恢复链根本未启动）；mocks.getKernelRunningStateCalls 恒 0（产品 Inputbar 路径无 D2 探针——与测试头注「本套件不以此计数判红」一致）"
  state_snapshot:
    - "洗写终态（washLikePreFix）：loadingByTopic[TOPIC_A]=false + [user success, assistant success]（I7 自检：初始投影 false = 真桥读真 store，观测面接真）"
    - "2s 窗结束时：DOM data-loading=\"false\" 不变（G4 与 G4b 两次运行逐字一致——确定性红）"
  attribution_argument:
    - "红的触发路径 = D2 恢复写落点（Messages mount 链）与 A4-F1 断言面（独立 Inputbar 渲染）错配；测试资产头注（:23-25）与变更档《20261012_模块8_F20RT测试资产批.md》残余项② 已预登记此分支：「若 M/R 将 D2 恢复仅挂 Messages 挂载链，独立 Inputbar 渲染面等不到恢复 ⇒ A4-F1 Wave 3 仍红 ⇒ 按恢复落点改写断言面（不留假绿）」。同链 A3/A6（Messages 面）全绿 + M/R 轨全绿，共同排除「本批产品修复未生效」的解释。"
  处置:
    - "按残余项② 预登记口径：A4-F1 维持红、不改写断言面（本验收批写面仅限 w3 证据目录，无权改测试资产/产品码）；升级回主线程 → 修复批决策（改断言面 或 将 D2 恢复升为 store 级写），不留假绿。"
```

器械自检（§4.13，观测动作发生性）：G4/G4b DOM 锚 `data-testid="inputbar-core"` 命中（属性值被实读）；I7 初始投影断言通过（真桥读真 store 证观测面接真）；F2/F3 翻转锚日志在场（`[D4AB 红锚]`）；复跑 2/2 同签名（确定性）。⇒ 红成立且可归因，非器械假红。
