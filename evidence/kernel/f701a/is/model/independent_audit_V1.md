# F701-a-IS · IS-1 独立审阅报告（V1 / producer≠verifier）

> 审阅叶：V1（只读独立审阅）。**不是**闭合证据、**不是** GN-004、**不是** V4 裁决。

## 0. 范围与方法

| 项 | 内容 |
|---|---|
| 角色 | 独立审阅叶（上级显式指定；非主线程）——已完成 G0 `zero-mask-meta-discipline-ritual` 召回（点名 → 按上级指定角色执行 leaf 参考），并按 popper-sword 骨架 + `popper-sword-coding` 的「审查场景分流」执行：**被声明对象不是对端，对端是作出声明的一方**；本审只核声明与证据是否自洽，不做机制探针。 |
| 模式 | **read-only**：未运行任何测试 / 探针 / 构建 / 类型检查；未修改任何既有文件；未复算键值。 |
| 允许写 | 仅本文件 `test_reports/f701a/is/model/independent_audit_V1.md`。 |
| 已只读核对的证据源 | 模型三件（`object_model.md` / `keys_spec.md` / `criteria.md`）、桩 `src/__tests__/isObjectModel.test.ts`、只读代码 `domain/structureState.ts`、`view/r13PanelMemo.ts`、`view/ClusterTreeCanvas.tsx:406-477`、`view/preTerminationOverlay.ts`、`domain/clusterTree.ts:176-189`+`domain/state.ts:60`、`view/ClusterTreeArchive.tsx`、`view/ClusterTreeIso.tsx`、`__tests__/clusterTree.test.ts:200-217`、`spec.md §三/§四`、既有证据产物 `runs/20261115_is_p0_stub_r2/{f40/…, vitest_*_{green,red}.json, summary_is_p0.json}`（**只读解析，未重跑**）。 |
| 方法说明 | 判据是否「恒真」的判定基于：桩源码 + `IS_IMPL=bad` 的**既有 red 报告原文**（失败点行号/消息）。未重跑，故 red/green 结论只作「既有证据是否支持声明」的判断，不作独立复现。 |

## 1. 总体结论（三值）

**`有阻断`**

- 模型自述 `未闭合`（`object_model.md:7,112`）与事实相符，但其自述边界（非产品证据、未冻结）并无越级主张——**这部分通过**。
- 但存在 **6 个 H 级阻断根因**（去重计数：`D-7` 与 `E-3` 同根、`C-1` 与 `B-3/B-4` 同根）：其中 2 条会让「按模型实现」直接产生与产品**双真相**（bucket / 单一写主），2 条使「键 ↔ 版本」语义不自洽，1 条使唯一承重的转义判据**恒真**，1 条使红先证覆盖不足一半。
- 计数（去重后）：**H=6 / M=21 / L=2**。
- 因存在 H，**不构成 `可呈审`**。

## 2. 发现表

> 等级：H = 阻断（不修则不得进 V4 冻结 / 不得作为判据）；M = 需改（会造成实现或证据口径漂移）；L = 建议改。

### A. 对象总表（8 类）

| id | 等级 | 位置 | 现象 | 证据 | 影响 | 建议 |
|---|---|---|---|---|---|---|
| A-1 | H | `object_model.md:24` vs `object_model.md:79` vs `spec.md:96/155` | Edge 的 `owner（唯一写主）` 写 `Canvas`，但同一行 `版本` 写 `edgeGeomV = structV(parent)+structV(child)`（`structV` 由 host 写），§5.1 与 spec §4.5.1 又明确「Node/Edge 身份与版本由 host VM builder 写；Canvas 只写视觉派生」。owner 列与单一写主纪律**直接互斥** | `object_model.md:24`（owner=Canvas、版本=structV 派生）、`object_model.md:79`（host 写身份/版本）、`spec.md:96`、`spec.md:155` | J-IS-9（单一写主）在对象表里无法落地；IS-2/IS-3 无法判定「谁递增 edgeGeomV」 | owner 列改为「身份/几何版本 = host VM builder；视觉派生（dim/fresh/flow）= Canvas」，并把 edgeGeomV 标为**派生谓词**而非计数器 |
| A-2 | M | `object_model.md:25` | Label 的 `labelPlacementV` 组成含 camera（Canvas 写）与 selection（Panel 写），owner 却是 LabelLayer —— 版本不由 owner 写 | `object_model.md:25`；`keys_spec.md:29`（K-7 含 cam/sel） | placement 版本责任主体缺失；跨层写登记规则（§5.6）无落点 | 明确「LabelLayer 只持有缓存与键计算；输入版本由 Canvas/Panel 提供」并登记为跨层依赖 |
| A-3 | M | `object_model.md:27` | Animation 的 owner 写 `Canvas/动画层`（两个主体），且 `animV`「可选、不进 VM」，`keys_spec` 给递增条件但无键函数/桩 | `object_model.md:27,54`；`keys_spec.md:54`；`criteria.md:67`（自述 `animV` 未建桩） | 「唯一写主」被并列主体破坏；animV 无身份/键，IS-5 最小终态停止动画无判据 | 单一写主改为「rAF 调度器（Canvas 内唯一持有者）」，并显式登记 animV 为 P1 未决项 |
| A-4 | M | `object_model.md:23` vs `object_model.md:75` | Node「可独立提交 = 是（节点子树）」与 §4 矩阵「结构变更（add/remove/reparent/order）= 否」冲突：同一行的「节点子树」包含结构 | `object_model.md:23,75` | 提交矩阵口径不闭合，易被 IS-2 误读为「子树可独立提交」 | Node 行改为「状态/显示 = 是；结构 = 否」，与矩阵同形 |
| A-5 | M | `object_model.md:26` | Camera 的 `key` 列写「单例（Canvas）」——不是键；真实 `camera.id`（`fit`/`focus:a`）在 K-9 中参与递增判定却未在 key 列声明 | `object_model.md:26`；`keys_spec.md:31`（K-9 判 `id` 变化） | 键位表不完整，P1 实现可能只比 k/tx/ty | key 列写 `camera.id`（+ 单例约束单列） |
| A-6 | M | `object_model.md:29` vs `keys_spec.md:33` | Terminal 身份允许 `nodeId + terminalId/requestId`，但 K-11 只认 `terminalId`（非空字符串）；带 requestId 无 terminalId 的终止按表是合法身份，按 K-11 永不递增 | `object_model.md:29`；`keys_spec.md:33`；`isObjectModel.test.ts:352-361` | 终止最小终态可能「静默不发生」（fail-closed 的反例：静默永久不生效） | 明确 `requestId` 的归一规则（或声明不支持），并加一条「requestId-only」判据 |
| A-7 | M | `spec.md:114` vs `spec.md:84` | 主 spec §4.2 的 `labelPlacementKeyOf`「不覆盖」列写「`node.state`（bucket 除外）」——语义上等于**允许** bucket 进 placement 键；与 FC-IS-4.a「不含 node.state」、`keys_spec` K-7、M-5 直接相反 | `spec.md:114`；`spec.md:84`；`keys_spec.md:29`；`isObjectModel.test.ts:442-448` | 若实现者按主 spec 执行，C-2 会变成「规格允许」，M-5 反被判违规 | 删除「（bucket 除外）」，改为「不覆盖：`node.state`（含 bucket，bucket 只走 K-8）」 |
| A-8 | L | `object_model.md:29`（Terminal 生命周期） | Terminal 行把「pending（非终态 overlay）」并入 Terminal 生命周期，而 overlay 是 `preTerminationOverlay` store 的独立对象（D-IS-5 自己承认） | `object_model.md:29,96`；`preTerminationOverlay.ts:8-11,25,103-111` | 对象边界模糊，易把 overlay entry 当 Terminal 状态 | 拆成「Terminal（host）」与「PreTerminationOverlay（view）」两行 |

### B. 12 键 / KINV 与规格—桩一致性

| id | 等级 | 位置 | 现象 | 证据 | 影响 | 建议 |
|---|---|---|---|---|---|---|
| B-1 | H | `keys_spec.md:24,44,45` | K-2（`stateKey`）含 `displayName` 但不含 `arbitration/incarnation`；而同文件 §2 定义 `stateV` 递增条件含 `arbitration/incarnation`、`displayV` 才是 `displayName/role`。**键与版本不同态**：K-2 ≠ stateV，且 K-2 混入了 displayV 的域 | `keys_spec.md:24`（K-2 组成）、`:44`（stateV 含 arbitration/incarnation）、`:45`（displayV）、`:49`（labelPlacementV） | IS-2 以「键」分类脏集合时，arbitration/incarnation 变化不产生 state 脏、displayName 变化却产生 state 脏 → 分类错位；这正是 M-13 暴露的矛盾 | 二选一：(a) 把 arbitration/incarnation/displayName 拆成独立键（stateKey/displayKey 各归其位）；(b) 明说 `stateV` 是与 K-2 不同的量并给映射表。禁止维持两义 |
| B-2 | H | `keys_spec.md:67` vs `isObjectModel.test.ts:590-596` | KINV-8 要求「同 nodeId 不同 incarnation **必须**使 `structV` 或 `stateV` 递增」，但桩证明结构键**相同**、状态键**相同**，只有 `clusterTreeValueEqual` 为 false。KINV-8 被自己的参考桩否证 | `keys_spec.md:67`；`isObjectModel.test.ts:590,593,596` | 身份不变式与实现相反；若按 KINV-8 实现则 M-13 必红；若按 M-13 实现则 KINV-8 假 | 把 KINV-8 改为「incarnation 变化必须使**节点值比较**为 false（不要求键变）」，或新增 incarnation 专属键并同步 M-13 |
| B-3 | H | `isObjectModel.test.ts:479-481` + red 报告 | M-7 的 **K-1 半段恒真**：`('a;b','c')` 与 `('a','b;c')` 在**不转义**下键也不相等（`o=a;b,c` vs `o=a,b;c`、节点段也不同）。既有 red 报告的失败点在 `:495`（边断言 `expected 'a|b|c|M0,0|branch=A|dur=1' not to be 同串`），`\:481` 在 bad 下通过 | `isObjectModel.test.ts:479-481,495`；`runs/20261115_is_p0_stub_r2/vitest_isObjectModel.test_red.json`（M-7 失败栈 `at …:495:41`） | **G-1 对 K-1 没有任何判据支撑**；M-7 对结构键转义无区分力，属形似覆盖 | 构造真正的 K-1 碰撞对（例：`id='a', parentId='b|1'` vs `id='a|b', parentId='1'` 同 depth/children），并单独拆成「K-1 转义」与「K-5 转义」两条判据 |
| B-4 | H | `criteria.md:31-38` vs `vitest_…_red.json` | 红先证只覆盖 **6/13**（M-2/M-5/M-7/M-8/M-9/M-10）。M-1/3/4/6/11/12/13 在 `bad` 下同样通过（red 报告：13 条中 7 passed / 6 failed）——即 7 条判据**未证明能红**，而 `criteria.md:6,40` 以「判据可红」统称 | `criteria.md:6,31-40`；`runs/…/vitest_isObjectModel.test_red.json`（passed 7 / failed 6，逐条 title 可核） | 违反 AGENTS §4.13「新增/修改判据必须红先证」；7 条判据可能是恒真或与实现脱节而无人知 | 为 M-3/M-4/M-6/M-11/M-12 各加一个「坏实现」分支（如 structuralKey 忽略 depth、stateKey 混入 depth、placement 忽略 cap、statsKey 漏桶、edge 两键混用），并落两跑制 |
| B-5 | M | `object_model.md:92` vs `keys_spec.md:11` vs `isObjectModel.test.ts:31-39` | 转义集合三处不一致：G-1 与桩含 `=`；D-IS-1 的对策集合 `%25/%3B/%7C/%2C` **缺 `%3D`**；D-IS-1 又把现有分隔符 `.` 列为需转义，但集合里没有 `%2E` | `object_model.md:92`；`keys_spec.md:11`；`isObjectModel.test.ts:35-39`；`structureState.ts:25`（children `join('.')`） | P1 修 D-IS-1 时按登记表实现会漏 `=` 与 `.`，留下碰撞 | 以 G-1 为唯一正本，D-IS-1 改为引用 G-1 |
| B-6 | M | `object_model.md:93`（D-IS-2「本模型同口径」）vs `isObjectModel.test.ts:113,120` | K-1 与产品 `structuralKeyOf` **不是同口径**：K-1 新增 `r=/n=/o=` 前缀与 order digest，且把 children 分隔符从 `.` 改为 `,`。这两处实质变更未登记 | `object_model.md:93`；`isObjectModel.test.ts:113,120`；`structureState.ts:17,25` | 「差异登记」漏项；P1 若误按「同口径」直接替换会改变布局键的稳定性类别 | 登记 D-IS-7「K-1 分隔符 `.`→`,` + 前缀 + order digest」，并说明兼容影响 |
| B-7 | M | `keys_spec.md:13` vs `keys_spec.md:23` | G-3 要求「`null`/`undefined` 统一写 `∅`」，K-1 却写 `<esc(parentId ?? '')>`（空串）——空串与 null 同键 | `keys_spec.md:13,23`；`isObjectModel.test.ts:120` | 规格内部互斥；若 parentId 可为 `''`（根/畸形输入）则与 null 不可分 | 二选一定稿（建议 K-1 用 `∅`），并在 G-3 加「哨兵本身须转义」 |
| B-8 | M | `keys_spec.md:12` vs `keys_spec.md:27,29` + `isObjectModel.test.ts:224,263` | G-2 的 num2 清单为 `x/y/dx/dy/width/height/k/tx/ty`，但 K-5 用 `num2(duration)`（清单无 duration）、K-7 对 `safeRight` 用 `num2`（K-7 公式写 `safe=<safeRight>` 裸值、G-2 清单亦无） | `keys_spec.md:12,27,29`；`isObjectModel.test.ts:224,263` | 「逐条一致」不成立；P1 实现者按 G-2 会漏 duration 或被 safeRight 反例打回 | G-2 清单补 `duration`，或把 K-5/K-7 改为引用字段级规则；桩与规格二选一同步 |
| B-9 | M | `criteria.md:65` vs `isObjectModel.test.ts:183`（全文件无调用） | 覆盖表声称「键函数 K-1..K-13 全」，但 **K-4 `displayKeyOf` 定义后从未被任何断言调用**（死桩，`tsc` 因未开 `noUnusedLocals` 不报） | `criteria.md:65`；`isObjectModel.test.ts:183`（grep 仅定义处命中）；`modules/模块12_集群树可视化/tsconfig.json`（无 `noUnusedLocals`） | 覆盖声明失实；K-4 在 P1 可任意实现而全绿 | 补 K-4 判据（role/displayName 必变、state 必不变），或把覆盖表改为实际清单 |
| B-10 | M | `keys_spec.md:64,70,71` vs 桩 | KINV 覆盖缺口：KINV-5（K-8 逐分量）无判据；KINV-12（乱序同键）无判据；KINV-11（所有键纯净）只测 K-1/K-2；KINV-6 的 `fresh/from/to/branch/duration` 分量未测 | `keys_spec.md:64,65,70,71`；`isObjectModel.test.ts:507-509`（唯一 K-8 断言）、`:562-582`（M-12 只变异 bucket/d/…） | 4 条不变式「写了但无人守」；排序稳定性（KINV-12）恰是 placement 键的关键前提 | 每条补最小变异用例；KINV-12 用 `memberIds` 乱序同键钉 |
| B-11 | M | `keys_spec.md:32` | K-10 的 `focusSets` 在桩里是**调用方传入的字符串**（`isObjectModel.test.ts:323`），规格未定义它是集合还是已 digest、由谁排序、空集如何表示 | `keys_spec.md:32`；`isObjectModel.test.ts:320,323` | `selectionV` 的确定性未定；不同调用方产生不同 digest → 版本抖动 | 规格补 `focusSets` 规范化规则（排序/join/空集哨兵），并入 KINV |
| B-12 | M | `keys_spec.md:19` vs `:23-35`；`keys_spec.md:91`；`isObjectModel.test.ts:16` | 计数自相矛盾：标题「12 键」但表列 K-1..K-13（13 条）；尾段与桩头注写「12 键 + 12 不变式 + 7 反例」，实际 = 13 键 / 12 KINV / 13 判据 | `keys_spec.md:19,23-35,91`；`isObjectModel.test.ts:16` | 交接与台账口径错位，后续引用必漂 | 统一为「13 键（K-1..K-13）/ 12 不变式（KINV-1..12）/ 7 反例 / 13 判据」 |

### C. M-1..M-13 判据质量

| id | 等级 | 位置 | 现象 | 证据 | 影响 | 建议 |
|---|---|---|---|---|---|---|
| C-1 | H（合并） | 见 B-3 / B-4 | 判据集合存在「恒真半段」（M-7 K-1 半）与「7 条无法证红」——**与 B-3/B-4 同根，不重复计数** | 同上 | 判据表不可整体信为「可红」 | 同 B-3/B-4 |
| C-2 | M | `isObjectModel.test.ts:507-509` | M-8 第二断言 `expect(labelStateKeyOf(...)).toContain('running')` **恒真**（该键恒含 bucket，与 num2/转义/实现无关），是凑数断言 | `isObjectModel.test.ts:507-509`；`isObjectModel.test.ts:287-289` | 虚假覆盖；读者会以为 K-8 已被测 | 删除或替换为真正的 K-8 变异断言（属 B-10） |
| C-3 | M | `isObjectModel.test.ts:557-559` | M-11 的「6 桶和 = total」断言的是**构造的字面量**（`s1` 手写 total=4），不是被测函数的派生结果 —— 只证 fixture 自洽 | `isObjectModel.test.ts:553-559` | 恒真式自检，不构成产品/桩判据 | 让 stats 由「节点集合派生函数」产出后再校验恒等式（否则删） |
| C-4 | M | `isObjectModel.test.ts:555` | M-11 标题「statsKey 值键与节点顺序无关」是**空洞**：`statsKey(stats: ClusterStats)` 签名里没有节点/顺序，天然无关 | `isObjectModel.test.ts:370,555`；`keys_spec.md:34` | 声明了不存在的覆盖 | 标题改为「statsKey 仅值敏感」，或改为「stats 相同而节点顺序不同 → 键相同」的真用例 |
| C-5 | M | `isObjectModel.test.ts:584-598` | M-13 是**反向钉**而非缺陷探测：它要求 `stateKey` **必须不**覆盖 incarnation/arbitration；若 P1 实现更完整的 stateKey（覆盖 incarnation），M-13 会红。且该条无 RED（bad 下同样通过） | `isObjectModel.test.ts:593-594`；`vitest_…_red.json`（M-13 passed） | P1「合理增强」会被判违规；同时 C-3 反例仍无 RED | 显式标注为「符合性测试（pin 不覆盖清单）」而非缺陷判据；C-3 另设坏实现并跑两跑制 |
| C-6 | L | `isObjectModel.test.ts:409-410` | M-1 的「环引用不抛」恒真：`structuralKeyOf` 只看 `children` 列表不递归，任何 `children` 配置都不会抛 | `isObjectModel.test.ts:409-410`；`isObjectModel.test.ts:118-121` | 无信息量 | 改为「`vm.nodes` 自引用/环 → 仍返回字符串且不爆栈」，或删 |
| C-7 | M | `criteria.md:59` vs `summary_is_p0.json` | 器械自检①「`numTotalTests=13`（>0）证明用例确实执行」：13 只是 `isObjectModel` 单文件数，全案 green 用例 **44** 条（13/13/6/6/6）；③「每 run `wall_actual≈1.7s`」与实测 **2.13–3.10s** 不符；`run_id=…_6104` 未落入任何机读字段（`result.json` 无 `run_id`） | `criteria.md:53,59`；`runs/20261115_is_p0_stub_r2/summary_is_p0.json`（`runs[*].wall_actual_s`、`tests` 5 项）；`f40/is_p0_stub/result.json`（`started_at=07:37:30`、`wall_actual=25.08`、无 `run_id`） | 器械自检的可复算性被打折；「非空跑」只对 1/5 文件成立 | 改为「5 文件逐文件 numTotalTests = 13/13/6/6/6，合计 44」；wall 写实测区间；`run_id` 落进 `result.json` |

### D. 差异登记 D-IS-1..6 与只读代码事实

| id | 等级 | 位置 | 结论 | 证据 |
|---|---|---|---|---|
| D-1 | — | `object_model.md:92` / `structureState.ts:15-29` | **一致**：`structuralKeyOf` 用 `rootId`/`order.length`/`id|parent|depth|children.join('.')` 拼 `;`，无转义 | `structureState.ts:17,25,28` |
| D-2 | — | `object_model.md:93` / `structureState.ts:17-18` | **事实一致**（无显式 order digest、逐 id 迭代）；但「本模型同口径」不实 → 见 B-6 | `structureState.ts:17-18`；`isObjectModel.test.ts:113` |
| D-3 | — | `object_model.md:94` / `structureState.ts:32-44` / `r13PanelMemo.ts:125-131` | **一致**：`stateKeyOf` 覆盖 `state/terminated/displayName`；`r13PanelPropsEqual` 走 structural → state → `clusterTreeValueEqual` 安全网 | `structureState.ts:41`；`r13PanelMemo.ts:128-130` |
| D-4 | — | `object_model.md:95` / `ClusterTreeCanvas.tsx:406-471` | **一致**：`isoNodePropsEqual` 为手写字段白名单，且注释明写「新增消费字段时必须同步本比较器」 | `ClusterTreeCanvas.tsx:414-416` |
| D-5 | — | `object_model.md:96` / `preTerminationOverlay.ts:25,103-111` | **一致**：overlay 为显式非终态（TTL 15s、`shouldShowPreTerminating` 门、真实终态优先） | `preTerminationOverlay.ts:25,107-110` |
| D-6 | — | `object_model.md:97` / `ClusterTreeArchive.tsx:28,39-46` / `ClusterTreeIso.tsx:298,581` | **一致**：`CLUSTER_ISO_MAX_NODES=160`；`>160` → `fallback-large`；`windowLimit=24`；`LargeBanner` 显式 omitted 计数 | `ClusterTreeArchive.tsx:28,39-40,46`；`ClusterTreeIso.tsx:298,581` |
| D-7 | H | 缺项（D 表无此条） | **差异登记不完整**：产品单一口径 `bucketOfState('spawning') = 'running'`，而模型/桩写 `spawning → requested`，且模型把该表标为「冻结」 | `object_model.md:33`；`isObjectModel.test.ts:44-45`；`domain/clusterTree.ts:179-189`；`domain/state.ts:60`；`__tests__/clusterTree.test.ts:200-214`（`['spawning','running']` 期望 `'running'`） |

> D-7 是本轮最严重的一条：模型若按此冻结算，stats/标签/HUD 的桶与产品**系统性错分**（spawning 节点在产品算 running、在模型算 requested），且 `keys_spec` K-8/K-12、M-11 全部建立在该错表上 → 双真相（IS-AP8）。

### E. 越界主张检查

| id | 等级 | 位置 | 现象 | 判定 / 替换措辞 |
|---|---|---|---|---|
| E-1 | M | `criteria.md:6` | 「状态：桩级 `PASS`（规格自洽 + **判据可红**）」——「判据可红」被泛化到全部 13 条，实际 6/13 | 中（口径越界，非闭合主张）。替换：「桩级：规格自洽 + **6/13 判据已证可红**；其余 7 条仅正向通过、尚不可红」 |
| E-2 | M | `criteria.md:65-66` | 「键函数 K-1..K-13 全」+「反例 C-1/C-2/C-4/C-5/C-6/C-7（C-3 由 M-13 正向覆盖）」——K-4 零断言；C-3 未红（与 `keys_spec.md:85`「以上反例必须能 RED」冲突） | 中。替换：写明逐键覆盖矩阵，并把 C-3 标 `未证红` |
| E-3 | H（同根计入 D-7） | `object_model.md:33` | 「bucket 映射（9 态 → 6 桶，**冻结**）」——冻结了一个与产品单一口径相反的表（D-7） | 阻断级（冻结性主张 + 事实错）。替换：「bucket 映射：**待核对**——现表与产品 `bucketOfState` 的 `spawning` 归属不一致（D-IS-7），V4 前必须裁决」 |
| E-4 | — | `object_model.md:3,7,16,112`；`criteria.md:71` | 未出现「增量已证明 / FC-IS-1 已 PASS / 对象模型已冻结」等越级表述；反向边界声明完整 | **通过**（这几处措辞可作范式保留） |

### F. 盲区（P0 最易被误当证据的点）+ 补强建议（不现在实现）

| id | 盲区 | 为什么会被误当证据 | 补强建议（P1 前，另案） |
|---|---|---|---|
| F-1 | **桩自证**：M-1..M-13 断言的是同一文件内的参考实现；产品的 `structuralKeyOf/stateKeyOf` 从未参与任何断言 | 「13 条全绿」看起来像「键函数已验证」，但 D-IS-1（产品无转义）本身就没被任何用例覆盖；绿只证明「规格可被忠实实现一次」 | 加一条**产品 vs 桩差分对照**（同输入跑两实现，输出差异清单；不要求相等，要求差异被显式登记）。至少让 D-IS-1/2 有**产品侧 RED** |
| F-2 | **num2 掩盖真实抖动**：`num2 = round(n*100)/100` 使 <0.005 的**真实**变化不可见；相机 k 以 0.001 步进时，`1.001→1.004` 全部归一为 `1`，`cameraV` 不递增；pan 0.004px/帧同理 | M-8 把「量化取舍」写成「浮点尾差」，读起来像纯收益；若 P1 用 `cameraV` 门控 transform，慢速 zoom/pan 会被**静默冻结** | 加 0.004 / 0.005 / 0.006 三档边界用例 + 「连续 10×0.001 累计」用例；V4 记录「最小可见相机变化 = 0.01 是否为设计」，并把「长时间小步累计必须至少 bump 一次」写成窗口化不变量 |
| F-3 | **转义/复合键**：G-1 缺 `:`；K-7 的 `names=<id>:<displayName>`、`pts=<id>:num2...` 用未转义 `:` 作 id↔值分隔；且 K-7 内嵌 K-1（K-1 自身用 `;` 作分隔，K-7 也用 `;`） | 当前不碰撞**只是靠 `mem=`/`S=` 段冗余**（同一 id 集必在同键内重复出现），不是设计保证；P1 一旦精简键或去掉冗余段即暴露。M-7 又只测 `; | , = %` | 复合键改用不冲突分隔符或加长度前缀（`S<len>:<K-1>`）；把「复合键可无歧义切分」写成可机检不变量；G-1 补 `:` |

## 3. 无法判定项

| 项 | 状态 | 原因 |
|---|---|---|
| green/red 结果的**独立复现** | `当前不可判定` | 本轮 read-only、未跑测试（用户明确要求）。所有红/绿结论仅来自既有 `vitest_*.json` / `result.json` 原文，属「证据是否支持声明」的判断，非独立复跑 |
| `tsc --noEmit rc=0`（桩类型洁净） | `当前不可判定` | 未执行；且已确认 `tsconfig` 未开 `noUnusedLocals`，故「类型洁净」不蕴含「无死桩」 |
| 产品运行期键行为（状态-only 不重建 VM 等） | `当前不可判定` | P0 无产品码、未接产品（模型自述 `未证明`，本审认同） |
| K-11 前置字段 `integrity/source` 的契约源头 | `当前不可判定` | `isTerminalFirst.test.ts:6` 称取自 TX spec §4.8.4，本轮未只读核对 TX spec；主 spec §4.1 Terminal 字段不含 `integrity/terminalId`（见 A-6/B-1 同族问题） |
| N 档位 / SLO / 预算参数 | 不在本审范围 | V4 未冻结；`criteria.md` 亦声明不作通过判据 |
| `bucketOfState` 是否**本就应**排除根主会话（Stats「不含根主会话」） | `当前不可判定` | 未核对 `buildClusterTree` 的 stats 派生上下文；不影响 D-7 的 spawning 判定 |

## 4. 结论声明

**本审阅不构成 FC-IS-1 闭合，不替代 GN-004，不替代 V4 人类裁决。**

- 事实层面已通过、可保留作范式的部分：`object_model.md` 的三值自述与反闭合边界（`object_model.md:3,7,16,112`）、D-IS-1..6 的代码事实核对（D-1..D-6 全部成立）、`keys_spec` 的 G-1/G-2/G-4/G-5/G-6 与桩的基本一致（除 B-5/B-8 所列三处）。
- 进入 V4 前必须先解决：**D-7（bucket spawning 双真相）、A-1（owner 与单一写主互斥）、B-1（键↔版本不同态）、B-2（KINV-8 被桩否证）、B-3（K-1 转义无判据）、B-4（红先证 6/13）**。其余 M/L 可按 V4 议程排序处理。
- 交接：本报告 = 独立审阅叶产出；`task_id` 由拉起方从 task 工具结果捕获并登记（本报告不自报 ID）。
