# F17-U1 STATUS（检查点 · 中断韧性唯一进度接口）

> 轮次：R4 Batch A（U-1 归因轮）——闭合 G1/G3 缺口（渲染侧事件计数）+ 判定「流式粒度塌缩」归因 + 定位「饱和动画翻涌」驱动元素。
> 唯一进度源 = 本文件 + `_analyze_out.json` / `_offline_out.json`；第二落点 = `.trae/documents/20261006_模块0_F17_U1计数探针与归因.md`（进行中）。

## 〇、四问自检（spec §2.3）

1. **未知量**：①「流式粒度塌缩」的聚合位（桥/传输 flush vs 渲染批处理）；②渲染层侧事件到达/应用计数（G1/G3）；③100-120fps 饱和翻涌的驱动元素。
2. **观测面**：既有数据离线（R1/R2 envelope+burst 复算）+ 自管实例 live（monitor：SSE fetch 旁路计帧 / store dispatch 包装 / DOM MutationObserver / getAnimations 采样）+ F16 送显帧（R3 基座 run_arm tracing）。
3. **判据**：见 `f17_u1_analyze.py` `classify_round`（到达对账 C1 / 应用聚合 C2 / 动画驱动 C3）+ 器械自检 S1~S7；三值显式。
4. **若不可判定缺什么**：live 塌缩轮（本批 U1 未捕获 → A7 补跑）；若 A7 亦无 → 维持「机制已证、极值形态离线归属」口径，缺 = {塌缩轮 live 样本}。

## 一、I7 共享栈零触碰（对照 `_i7_shared_pids.json`；明细 `i7_checks.log`）

| 时点 | 5173 | 9333 | 8770 | 23334 | 4096 | 判定 |
|---|---|---|---|---|---|---|
| pre (U1 前) | 21044 | 28180 | 28036 | 28180 | 20568 | GREEN |
| mid (U1 中) | 21044 | 28180 | 28036 | 28180 | 20568 | GREEN |
| post (U1 后) | 21044 | 28180 | 28036 | 28180 | 20568 | GREEN |
| post_A7 (A7 后) | 21044 | 28180 | 28036 | 28180 | 20568 | GREEN |

- 另：8771（他支线，25476）全程未触碰、未占用；自管桥口实测空闲后选 **8775**。
- 诚实登记：A7 期未单独做「跑中」检查（U1 已三点齐）；A7 为端点快照（post@02:26 → post_A7@02:39）均 GREEN，i7_checks.log 全量在案。

## 二、自有进程清单（只允许 kill 自己启动的进程；收尾全部回收）

| 用途 | pid | 状态 |
|---|---|---|
| U1 自管桥（8775） | 22960 | 已回收（taskkill，口已释放） |
| U1 dev 实例（node/npm 宿主） | 27512（electron 31792 / vite 5174 / kernel 4097 / api 23335） | 已回收（全部口复验 free） |
| U1 monitor | 14496 | 已停止（stop 文件） |
| A7 自管桥（8775） | 2216 | 已回收（seq stop_bridge，口 free） |
| A7 dev 实例 | 29792 | 已回收（5174/9334/4097/23335 复验 free） |
| A7 monitor | 2876 | 已停止（monitor_A7.stop） |
| seq_U1 / seq_A7 编排 | 6068 / 5196 | 均已退出 |

- U1 收尾复验（02:26）+ A7 收尾复验（02:39）：5174 / 9334 / 4097 / 23335 / 8775 全 free；I7 post 均 GREEN。

## 三、器械勘误与关键发现（本轮为准）

1. **GUI 文本真通道勘误（重大）**：`window.api.agentSessionStream.onChunk`（SessionStreamBus IPC）**不含 GUI 会话文本 delta**——`SessionMessageService` 以 `publishToBus=false` 创建服务（防双渲染，`EurekaAgentService.ts:854-867`），文本经 **HTTP SSE** 返渲染层（`messages.ts` handler → 渲染 `messageThunk.ts:413 fetch → createSSEReadableStream`）。bus 监听只见 relay 面（raw/complete/U6）——**U1 前半段（r1~r4）因此无文本到达计数**；r5 结尾热补 `fetch→tee` 旁路后 r5/r6 全覆盖。**monitor v4 已内置该拦截**（A7 全程覆盖）。
2. **envelope byType 逐类计数封顶 512**（B1/B3/B5/U1 多 stage 恒 512）：per-round 差分口径在长 run 后失真——离线用 timeline burst ×N（未封顶）替代（双源实证 A5-r1 生成 ×57 == envelope tx 57）。
3. **子会话流不进主 SSE（口径差异）**：GES tap 含全部会话；SSE 仅主会话。r5（计划委派）/r6（**模型自发委派**，tree.json 实证 depth=1 子节点 @455.7s）的 思考 差额 = 子会话 reasoning。文本逐段仍精确对齐（149/149、34/34）。
4. **U-1b 应用侧签名（U1 r5/r6）**：最大 burst 内 `updateOneBlock` 派发率 6.0~6.2/s（≈1/150ms 节流界，`messageThunk.ts:526-539` lodash throttle(150)+rAF），到达率 12.7~14.6/s ⇒ **渲染批处理（throttle-bound）实测成立**。
5. **U-1c 动画驱动（U1 饱和窗内样本数）**：① `react-spinners-BeatLoader-beat`（dur≈875ms，291 样本）；② `animation-rotate`（svg spinner，750ms，62）；③ antSpinMove（1000ms，16）；④ 若干 React 短过渡（dur 120-1200ms，iter=None/1）。饱和窗 4 段（页时钟）：[160967,201467] / [333467,348467] / [396967,416467] / [444467,473467]。
6. **U-1a 离线结论（已闭合）**：8/8 塌缩轮 = 「downstream-of-GES」（GES 侧逐条到达成立；聚合位在 GES 之后）——RED/GREEN 双绿；B3-r8 为封顶轮（timeline 口径补）。
7. **U1 无塌缩轮**（frames 被饱和动画抬高）；A7（A 臂 6 正常轮）补「塌缩观测轮」。

## 四、首轮 live 结果速览（U1，2026-10-06 02:14-02:25）

- rc=0 · 6/6 轮 · I7[1/1/1/1] · raf 120Hz 健康；帧量 r1..r6 = 282/553/5586/4841/2791/3638（r3-r6 饱和）。
- 到达计数（SSE，r5/r6）：text 34/183、reasoning 20/14；GES（timeline）gen 70/184、think 251/129。
- 应用计数（r5/r6）：updateOneBlock 50/98（burst 内 14/70）；DOM 变更 84/313；总 dispatch（全 action）931。
- 器械自检：S1 hooks 全真（arr/sse/disp/mut 四面）· S2 record 路径注入 +1 ✓ · S3/S4/S5 非零 ✓ · S6 饱和窗动画样本 99 ✓ · S7 两源 ≤ 且文本近精确 ✓。

## 七、A7 终版结果（2026-10-06 02:32-02:39，A 臂 6 正常轮；**U-1 live 定谳轮**）

- rc=0 · 6/6 轮 · I7[1/1/1/1] · raf 120Hz；帧量 r1..r6 = 232/481/284/667/933/754。
- **到达=GES 逐轮精确相等（G3 闭环）**：68/68、74/74、69/69、75/75、89/89、73/73（SSE 渲染侧 vs envelope/GES 逐条）。
- **塌缩 live 实证 = r1**：68 deltas 于 **423ms**（到达率 160.6/s）→ `updateOneBlock` 派发 **2** → burst 内帧 **3**（fpd **0.044**，与 A5-r1 极值 0.02 同数量级）⇒ 分类 **renderer-batching（throttle-bounded dispatch; arrival-fine@renderer）**。
- **全 6 轮 throttle-bound**：r2~r6 到达率 13.6~14.4/s、派发率 6.41~6.56/s（≈1/150ms 界，`messageThunk.ts:526-539` lodash throttle(150)+rAF）。
- G1 应用率（updDisp/arrivals）：r1 2/68=0.03（极值）· r2-r6 0.45~0.59。
- 红先证：A7 GREEN 6/6 · RED 3/3 拒绝 · U1 GREEN 6/6 · 离线 GREEN 5/5 + RED。
- 饱和窗 3 段（页时钟）：[158218,161718] / [182218,188218] / [209218,213718]；窗内动画样本 14（BeatLoader 42 样本主导）。
- 产物：`_analyze_out_A7.json` / `_analyze_summary_A7.md` / `run_A7.json` / `pack_A7_*` / `monitor_A7.jsonl`。

## 八、终态未闭合项（诚实边界）

| # | 项 | 状态 |
|---|---|---|
| ① | 塌缩轮 live 样本 | **已闭合**（A7-r1，fpd 0.044） |
| ② | `animation-rotate`(750ms) svg 的组件级精确归属 | **当前不可判定**（class 哈希未对照；候选 = LoadingIcon/SvgSpinners180Ring 消费点：GenericTools.tsx:137-142 / ToolApprovalActions.tsx:68 / ToolPermissionRequestCard.tsx:47）——不影响 F1 靶点（选择器级已给） |
| ③ | CDP `Animation` 域未启用（备径） | 登记（getAnimations 采样已足） |
| ④ | envelope byType 512 封顶（黑盒侧） | 登记（timeline 未封顶口径替代；长 run 差分口径失效） |
| ⑤ | U1 r1-r4 渲染侧到达缺失（bus 勘误期） | A7 全 6 轮补足；U1 以 r5/r6 参与对账 |

## 九、接续入口（R4 实施前置已清）

1. U-1 三问皆有结论：塌缩归因 = **渲染批处理**（throttle-bound，live 双 run + 离线 8/8）；G1/G3 = **闭合**（探针 + 精确对账）；动画驱动 = **BeatLoader 主导 + 三候选清单**（见第二落点文档 §四）。
2. R4 K-c 设计校准点（呈主线程，非阻断）：F2 触发宜挂 `throttledBlockUpdate` 路径（当前 150ms 时间节流即塌缩机制；「每 5 deltas 或 500ms 提交」按 delta 计数触发可覆盖 160/s 突发）；F1 降频首选靶点 = PlaceholderBlock/BeatLoader。
3. 后续（R4）：`messageThunk.ts` F17 先写 → s0402 三重闸门 → 消融回红（X1/X2 pre-fix 红证据已备）。
- 2026-10-06 02:38:57 [seq] run A7 完成 rc=0 I7[1/1/1/1] rounds=6/6 raf=True anomalies=0
- 2026-10-06 02:39:33 [seq] 序列完毕：{'A7': 0}
