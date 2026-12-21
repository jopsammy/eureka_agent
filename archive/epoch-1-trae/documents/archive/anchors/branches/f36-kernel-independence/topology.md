# f36 · 核独立看护 · 结构面（topology.md）

> **W1-β 重排覆盖（2026-10-23）**：W6 集成/W7 收口并入**串行 infra train**，与 f34 final、f27 MDLT 共享核/桥窗口错峰；共享面重启/替换必须先协同通告。见 [W1-β 波次重排](file:///d:/eureka_agent/.trae/documents/20261023_模块0_V10.3冻结与W1β波次重排.md)。

> **锚位**：f36 四锚之「结构面」（定形 = `spec.md` / 结构 = 本文件 / 执行 = `tasks.md` / 证据 = `checklist.md` / 设计 = `ledger/B0_design.md`）。
> **依据**：`ledger/B0_design.md` v6（只读勘察 + 机制设计 + 两次阻断修正 + D15 并入 + W-1~W-9 修补）+ `ledger/D15_canonical_lease_ports.md`（**D15 已确认；v6 修订**）+ 人类 2026-10-19 立项、2026-10-20 W1-β 内核列车裁定 / 最小集裁定 / **D15 确认**（父会话 `ses_eaae0f021ffeYw72rAoR0ixxWJ`，02:50 / 03:10 / 03:40）、GN-004 审查 T1/T2 阻断（有界）+ **D15 并入复审（非 T3）**警示放行（W-1~W-9，`ses_ea875bdc9ffecpe222IFHwZKMb`）+ v7 呈裁前 O-1~O-14。
> **批号**：**v7**（与 `spec.md` / `tasks.md` / `checklist.md` / `note.md` / `ledger/B0_design.md` / `ledger/D15_canonical_lease_ports.md` 同批号；v5 = D15 确认并入批，v6 = D15 观察项修补批，v7 = 呈裁前观察项 O-1~O-14 文本补丁批）。
> **生命周期**：基线（少变）；实现期若有结构变更，追加修订记录。
> **v2（2026-10-20 第一次阻断修正）**：新增 **W8 端口解析单源化**（F1/F2）；WP↔判据映射统一（O-5）；新增冲突 X-6（端口声明面）；委派补 D14 裁定。
> **v3（2026-10-20 第二次阻断修正）**：W8 写面补 **`start_dev.py` 端口解析降级（N-1）**；新增 **B2-0 前置 RED**（N-2，B2 首步阻断门，非 WP）；批号统一 v3（N-8）。
> **v4（2026-10-20，人类裁定）**：D1/D4/D5/D8/D9 确认；D2/D14 不批准 → D15（**v5 已确认**）；cherry 三文件授权。
> **v5（2026-10-20，D15 确认并入）**：W8 改为 **D15 消费面**（`portSpectrum` / `port_spectrum` / `start_dev` / `manager` / **bridge/U0 消费方**）；W2 增 **lease 写方**；新增冲突 **X-7（桥共享面）** / **X-8（canonical 声明与回退）**；独立集与依赖边按 lease 写方 → 消费方重排；批号统一 v5。
> **v6（2026-10-20，D15 观察项修补）**：W2 增 **全候选区间 4096→4115 归属探测/收养（含回退口，W-1）**；W8 写面/回退补 **`resolveSharedKernelPort()` 残留消费方 + 两个测试文件（W-2）**；W5 计数 **A 21→22 / B 11→12**（A-22/B-12，W-1）；X-6 补残留函数；命名口径（窗口/契约/锁/审查轮次）见 §八。
> **v7（2026-10-20，呈裁前 O-1~O-14）**：X-6 判据改**正则** + 三 token 零命中 + 红先证「改前命中 1」（O-1）；W4 明确**仅公共落位、不前移**（O-2）；X-5 窗口清单扩至 A-15/A-16/A-22/B-10/B-12（O-4）；W2 补**谓词操作化**（§4.9）/ **周期二核检测**（O-8）/ 升序首个空闲（O-6）/ 严格退避序列（O-7）；X-7 补 **`bridge_guardian.py` 只读复用**（O-14）；§八 审查轮次命名（O-10）。

---

## 一、工作图

```text
f36（共享核独立看护 · 基建支线 · W1-β）
├── W1 设计与审查        ：B0 设计 → GN-004（审查 T1 / 审查 T2 / D15 并入复审（非 T3）→ 审查 T3（本次交付前））→ 人类裁定 D1/D4/D5/D8/D9 + **D15（已确认）**
├── W2 看护本体          ：u0_kernel_standalone.py + kernel_guardian.py + **lease 唯一写方** + guard heartbeat + lock/events
├── W3 启动链改造        ：OpenCodeKernelManager（attach-only + reload）+ start_dev（探测/不注入 per-instance config）
├── W4 运行时契约        ：**kernel lease schema（`public/schema/kernel/kernel_sidecar`）** / 发现链 / freshness
├── W5 双通道测试        ：通道 A（22 项）+ 通道 B（12 项），GREEN + 复验（RED 前移至 B2-0）
├── W6 集成与兼容        ：GUI ensureReady / U0 桥 / F4 reload / start_dev
├── W8 D15 端口消费面    ：portSpectrum(lease 优先，含 `resolveSharedKernelPort` 处置) / port_spectrum(canonical-first) / **start_dev 单源消费** / manager 动态 lease / **bridge+U0 消费方** / STARTUP（v2 新增；v3 补 N-1；**v5 改 D15；v6 补 W-1/W-2**）
└── W7 收口              ：锚点登记 + 加入 W1-β + 变更档/回滚点
```

> **W8 为何独立成包**：D4（baseline attach-only）在当前写面**不可实现**（baseline 走 free_scan ⇒ 4097）。D15 要求端口解析必须**先**转为「canonical 优先 + lease 唯一权威 + 消费方不扫描」，W3 的 attach-only 才有意义；把 W8 塞进 W3 会让「启动链改造」同时承担「端口真相源重构」，冲突面不可分。
> **W2 ↔ W8 分工**：**W2 是 lease 的唯一写方/持有方**（canonical 探测、所有权谓词（§4.9 操作化）、**升序首个空闲回退（O-6）**、陈旧回收、**周期二核检测（O-8）**、42 次有界）；**W8 是 lease 的消费方与声明面**（所有消费方只读 lease，不扫描、不自行计算）。

---

## 二、工作包（点级）

| WP | 内容 | 写面 | 依赖 | 闭合判据 |
|---|---|---|---|---|
| **W1** | B0 设计 + 四锚 + GN-004 + 人类裁定 | `f36/**` | — | C-f36-4（设计面；**不承载**运行期判据） |
| **W2** | 独立 guard：pidfile + 跨进程锁 + healthz + **lease 唯一写方（+ 冻结临时字段集，O-2）** + **出生证 `test_reports/kernel_birth/<pid>.json`（O-5）** + guard heartbeat + 有界 respawn（42，严格 `[0,2,5,10,30]`，O-7）+ **全候选区间归属探测/收养（含回退口，W-1；谓词操作化 §4.9）** + **升序首个空闲回退（O-6）** + **有效 lease 下周期二核检测（O-8）** + 事件 | `modules/模块0_核适配层/**`（新增）+ `test_reports/f36/**` | W1 | C-f36-1 / C-f36-2 / **C-f36-6~8/C-f36-10** |
| **W3** | manager attach-only；start_dev 探测；shared config 单源 | `cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts` + `start_dev.py` | W1 + **W2（lease）** + **W8** + D8/D5 裁定 | C-f36-1/C-f36-3 |
| **W4** | 发现链（lease 优先）+ freshness（asOf 唯一源）+ **lease 契约仅公共落位（s0601；不前移，O-2）** | `模块0` / `public/schema/kernel/**`（D9=B，走 s0601） | W1 + **W2（lease）** + **W8** + D3/D9 裁定 | C-f36-2/C-f36-3/C-f36-8 |
| **W5** | 通道 A（22）+ 通道 B（12，含 B-09/B-10/B-11/B-12）；每案红先证 + 器械自检 | `test_reports/f36/**` | W2/W3/W4/**W8** | C-f36-1/C-f36-2/C-f36-5/**C-f36-6~10** |
| **W6** | GUI/桥/start_dev/F4 集成兼容 | 同 W3 + 测试 | W2/W3/W4/**W8** | C-f36-3/C-f36-5 |
| **W8** | **D15 端口消费面**：`portSpectrum` lease 优先（baseline+offset 同入口，**含 `resolveSharedKernelPort()` 删除或 lease 优先，W-2**）+ `buildRuntimePorts` lease 投影 + `port_spectrum.json` **canonical-first/fallback** 声明 + **`start_dev.resolve_live_shared_kernel_port()` 单源消费（N-1）** + `OpenCodeKernelManager` 动态 lease + **bridge/U0 消费方（lease 优先、不扫描）** + STARTUP runbook | `cherry-studio-v1.9/src/main/apiServer/portSpectrum.ts`（**兼改 `__tests__/portSpectrum.r8c.test.ts` / `__tests__/OpenCodeKernelManager.u4b.test.ts`**）+ `port_spectrum.json` + `STARTUP.md` + `OpenCodeKernelManager.ts` + **`start_dev.py`** + **`modules/模块0_核适配层/u0_http_bridge.py` / `u0_bridge_standalone.py` / `u0_kernel_adapter.py`** | W1 + **W2（lease 写方）** + D15 已确认 | C-f36-3 / **C-f36-6~9**（兼 C-f36-1 前置） |
| **W7** | 锚点登记 + 变更档 + 回滚快照 + W1-β 登记 | `f36/**` + `.trae/documents/**` | W2~W6/**W8** | C-f36-4 |

---

## 三、点级矩阵（依赖 / 写面 / 判据 / 回退）

| WP | 严格依赖 | 可并行 | 写面冲突 | 闭合判据 | 失败回退 |
|---|---|---|---|---|---|
| W1 | — | — | 无 | C-f36-4（设计面，**不承载**运行期判据） | 本件 + note |
| W2 | W1 | W3/W8 声明面可在 D8/D15 就绪后并行 | 无（新文件；bridge env 面除外） | C-f36-2 / C-f36-1 / **C-f36-6~8/C-f36-10** | 停 guard，恢复人工拉起核 |
| W3 | W1 + D8 + **W2（lease）** + **W8** | 与 W2 并行（不同文件） | Cherry 主进程 / start_dev | C-f36-1 / C-f36-3 | 代码快照回滚 |
| W4 | W1 + D3/D9 + **W2（lease 字段集已冻结）** + **W8** | **仅公共落位（s0601），不前移（O-2）**：W4 排在 W2/W8 之后；字段集变更须递增 `leaseSchemaRev` | `public/schema/kernel/**`（D9=B） | C-f36-2 / C-f36-3 / C-f36-8 | s0601 CHANGELOG 回退 |
| W5 | W2/W3/W4/**W8** | 部分 A 可先行（guard 单测） | `test_reports/f36/**` | C-f36-1/C-f36-2/C-f36-5/**C-f36-6~10** | 回退对应 WP |
| W6 | W2/W3/W4/**W8** | 与 W5 交错 | 同 W3 | C-f36-3 / C-f36-5 | 回退 W3 |
| **W8** | W1 + **W2（lease 写方）** + D15 已确认 | 声明面 / `start_dev` / `portSpectrum` 可与 W2 并行；**联调需 W2** | 端口声明面 / Cherry 主进程 / `start_dev.py` / **bridge+U0（共享面）** | C-f36-3 / **C-f36-6~9** | 快照回滚 `portSpectrum.ts`（含 `resolveSharedKernelPort`）/ `port_spectrum.json` / `start_dev.py` / `OpenCodeKernelManager.ts` / `u0_http_bridge.py` / `u0_bridge_standalone.py` / `u0_kernel_adapter.py` / **两个既有测试文件** |
| W7 | W2~W6/**W8** | — | `f36/**` | C-f36-4 | 锚点 diff 回退 |

---

## 四、冲突图（写面相交）

| # | 冲突 | 说明 | 处置 |
|---|---|---|---|
| **X-1** | W2/W3/W4 均触「共享核面」 | 核进程/启动链/发现链是同一共享面 | **串行**：W2 骨架 → W3 attach-only → W4 契约；共享核重启走协同 |
| **X-2** | W3 与 f31（F4）同触 `OpenCodeKernelManager` | W1-β 内核列车规定 f31 在前；f36 等其部署窗 | **严格串行**（f31 F4 → f36） |
| **X-3** | W3 与 f34（若并行）同触 `模块0` / 主进程 | f34 复用独立进程/新鲜度范式 | W1-β 内核列车串行；f34 在 f36 后 |
| **X-4** | W4 若走 `public/schema/` | 触碰受保护契约面 | 必须 s0601 + Geass + 人类（D9=B） |
| **X-5** | W5 与任何 dev 实例共用共享核/桥 | 测试会停/杀实例；A-12/B-02/B-03 的 RED **语义 = 杀共享核**；A-15/A-16/A-22/B-10/B-12 会**占用 / 杀 guard / 删 lease** | offset 领用 + 协同通告；**判据 = 是否停/杀/占用共享核 4096**：A-12/B-02/B-03 + **A-15/A-16/A-22/B-10/B-12** + B-05 均需协同窗口（O-2 / O-4）；A-17 以真实核执行时同样纳入 |
| **X-6** | **W8 与 W3/W4 同触「核口真相源」**（v2 新增；v3 扩面；**v5 改 D15；v6 补残留消费方**） | `port_spectrum.json` 是端口唯一声明面（**canonical-first + fallback policy**）；`portSpectrum.ts`（含**残留 `resolveSharedKernelPort()`**）/ `OpenCodeKernelManager.ts` / `start_dev.py` 都是**消费方**，必须只读 lease；任何一处保留「自算/扫描/无健康校验读 runtime_ports」都会重新制造第二真相源 | **W8 先行**（声明面 + 消费方一次性切到 lease），W3/W4 只消费；禁止任何消费方出现端口段枚举（**正则 `range\(\s*base\s*,\s*base\s*\+\s*scan_limit`；`scan_limit` / `base_fallback` / `SOURCE=scan` 三 token 零命中**）/ runtime_ports 反向覆盖 / **`resolveSharedKernelPort` 无健康校验直读**；**静态判据红先证 = 改前必须命中 1（`start_dev.py:357`）→ 改后 0**（O-1）；**lease 唯一写方 = W2** |
| **X-7** | **W8 与共享桥面**（v5 新增；v7 补复用边界） | bridge/U0 消费方（`u0_http_bridge.py` / `u0_bridge_standalone.py` / `u0_kernel_adapter.py`）属共享面，改动会影响**所有支线**的桥→核寻址；桥有独立 owner 与协同纪律（episode A/B）。**`bridge_guardian.py`（根级）由 guard 只读复用（`import`），不得修改**（O-14） | **必须 `cross-branch-coordination`**：先通告（涉争面 = 共享桥 8770 / 核寻址），取得 ack 与窗口；**不得单方改桥**；**`bridge_guardian.py` 的任何语义变更 ⇒ 走本 X-7 + 独立变更档**；回退 = 恢复 env 注入 + 旧解析（快照） |
| **X-8** | **canonical 声明与回退语义**（v5 新增） | `port_spectrum.json` 的 `canonical:4096` 是**首选声明**，不是「占用即失败」；回退只允许 guardian 在「非核占用」时按 4096→4115 **升序取首个空闲口**执行（O-6）；若消费方把 canonical 当硬固定口，会在回退时失败（C-f36-7 反例） | 声明面必须同时表达 **canonical + fallback policy**；消费方只读 lease，**不得**把 `canonical` 当唯一口；回归测试 A-16/B-10 钉死 |

---

## 五、独立集与调度

```text
阶段 1（设计）      : W1（含 v5 D15 并入 + v6 W-1~W-9 修补）
阶段 2（实现串行）  : B2-0（前置 RED，阻断门）→ W2（lease 写方/契约）→ W8（D15 消费面）→ W3 → W4
阶段 3（测试/集成） : W5（A 先行）∥ W6（依赖 W2~W4/W8）
阶段 4（收口）      : W7
```

- **独立集**：W1 独立；W8 的声明面 / `start_dev` / `portSpectrum` 与 W2 可并行（不同文件）；**W8 消费方联调必须等 W2 lease 写方**；W3 与 W2 在 D8 + W8 落地后**可并行**（不同文件），但共享核行为验证必须串行；W5 的 A-01~A-06/A-10/A-11/A-20 可在 W2 完成后先行（A-10a/A-10b/A-10c/A-10e/A-15~A-19 依赖 W2+W8）。
- **前置阻断门（v3/N-2）**：**B2-0（旧路径 RED 采集）先于 W2/W8/W3/W4 的任何写面改动**；B2-0 证据未落盘 ⇒ B2 不得改码（`checklist.md` CP-f36-2a）。B2-0 不依赖 f31 F4 部署窗。
- **不可并行**：W3（manager/start_dev）与 f31 F4 部署；W4 的 `public/schema` 与任何 public 变更；**W8 的桥消费方改动与桥 owner 的并行改动**（须协同窗口）。
- **依赖硬边**：**W2 → W8 → W3/W4**（lease 写方先于消费方；消费方先于 attach-only 实现）；**契约两段式（O-2）**：**W2 冻结字段集（临时契约）→ W8 联调 → W4 仅公共落位（D9=B，不前移）**；**W8 声明面 → W3**（禁止第二份端口常量语义）。
- **调度原则**：一次只有一个支线改内核/启动链（W1-β 内核列车）；测试多开按 §4.15 offset + 登记；单案 ≤5min；桥面改动走协同。

---

## 六、委派

| 角色 | 任务 | 备注 |
|---|---|---|
| 主线程 / B0 叶 + `general` 子代理 | 只读勘察 + 设计 + 四锚 + **v5 D15 并入（`ses_ea88e82f5ffeDfdiNbjGXjukrj`）+ v6 W-1~W-9 修补（`ses_ea86fd2a3ffegjRPGlgoHRqTRR`）+ v7 O-1~O-14 修补** | task_id 由拉起方回填（O-3） |
| `general` | B2 实现（B2-0 RED 采集 → **W2 lease 写方** → W8/W3/W4 分包） | 每包独立上下文；写面不重叠；**B2-0 未落盘不得改码**；**W2 lease 未就绪不得声称消费面可验** |
| `GN-004` | **D15 并入复审（非 T3）已做**；B1 **审查 T3（本次交付前审查）** + B3 测试审查 + B4 收口审查 | 独立读取四锚 + note + D15 ledger + documents |
| 人类 | D1/D4/D5/D8/D9 **已确认**；**D15 已确认**；**cherry 参考资产改动授权**已批准；C-f36-1 最终批准 | [V] 双闸门 |
| 桥 owner / 并行支线 | W8 桥消费方改动协同（ack + 窗口） | `cross-branch-coordination`（X-7） |

---

## 七、失败回退

| 层级 | 回退点 |
|---|---|
| 设计 | 本文件 + `ledger/B0_design.md` + `ledger/D15_canonical_lease_ports.md` + `note.md` |
| 实现 | 改前快照（`OpenCodeKernelManager.ts` / `portSpectrum.ts` / `port_spectrum.json` / `start_dev.py` / `STARTUP.md` / `u0_http_bridge.py` / `u0_bridge_standalone.py` / `u0_kernel_adapter.py` / **`portSpectrum.r8c.test.ts` / `OpenCodeKernelManager.u4b.test.ts`**）+ 新增文件删除 |
| 契约 | s0601 CHANGELOG / 版本回退（D9=B 的 `kernel_sidecar.schema.json`） |
| 运行 | 停 guard → 按 STARTUP 手动拉起核（恢复旧路径）；**lease 失效时消费方只探测 canonical 一次，不扫描** |

---

## 八、命名与证据口径（v6/W-8 统一）

| 项 | 统一口径 |
|---|---|
| 协同窗口证据 | **`test_reports/f36/pre/window.md`**（唯一路径；不再分散到 `a/A-12_window.md` / `b/B-02_window.md` / `b/B-03_window.md`） |
| 契约名 / 运行时文件 | **契约 `kernel_sidecar`**（schema = `public/schema/kernel/kernel_sidecar.schema.json`）；**运行时 lease 文件 = `kernel_instance.json`**，`kind:"kernel_lease"`。文档中「sidecar」指该 lease 文件，不指 schema。 |
| 锁名 | **`test_reports/kernel_shared.lock`**（不带固定 4096；口段由 lease/canonical 表达） |
| 审查轮次 | **「审查 T1 / 审查 T2 / 审查 T3」** = GN-004 独立审查轮次；**不是**宪法触发类型 T1/T2/T3。**轮次口径（v7/O-10，正本）**：审查 T1 = B0 首轮（一审阻断 → 二审〔= 审查 T2〕阻断 → 三审警示放行）；**「D15 并入复审（非 T3）」= 中间复审轮**（对 v5 D15 并入面，警示放行，W-1~W-9 来源，`ses_ea875bdc9ffecpe222IFHwZKMb`）；**审查 T3 = 本次交付前（呈裁前）审查**（对 v7 全量交付，待做）。**不得以「T3 已过」指代 D15 并入复审。** |
| 列车 | **「W1-β 内核列车」**（旧称「W1-β 内核列车」仅在历史引文中保留并加引号） |

---

*文件：`topology.md`｜2026-10-20 v7（呈裁前 O-1~O-14：正则判据 / 契约两段式 / 窗口扩面 / 谓词操作化与周期二核检测 / 升序首个空闲 / 轮次命名）｜依据 `ledger/B0_design.md` v7 + `ledger/D15_canonical_lease_ports.md`（v7）*

> **v1 原文保真**：WP 表为 W1~W7，无 W8；冲突图止于 X-5；委派表人类裁定集为 D1/D2/D4/D5/D8/D9。

> **v2 原文保真**：W8 写面为 `portSpectrum.ts` + `port_spectrum.json` + `STARTUP.md` + `OpenCodeKernelManager.ts`；阶段 2 为「W8 → W2 → W3 → W4」，无 B2-0 阻断门；委派 general = 「W2/W3/W4 分包」。

> **v3/v4 原文保真**：W8 写面补 `start_dev.py`（N-1）；阶段 2 为「B2-0 → W8 → W2 → W3 → W4」；人类裁定集含 D2/D14（v4 起 D2/D14 不批准 → D15 待确认）。

---

## 九、2026-11-01 追认后的门位与回退（append-only）

> 依据：人类批#2 裁决 #4 + `.trae/documents/20261101_模块0_f36_T3P0-2追认.md`；与 `checklist.md §十二` / `tasks.md`「2026-11-01 …追认登记」逐字同源。
> **性质**：本节只重排**门位（判据由谁裁）**，不动 §二 的 WP 职责，也不动 §五 的独立集。

### 9.1 判据门位（追认后）

| 判据 | 追认前门位 | **追认后门位（本节起为准）** |
|---|---|---|
| `C-f36-6` | `b10_b12_full`（B-10 canonical 分支） | **W6 合规窗口新证据**（`b10_b12_full` = 辅助，不得单独判闭合） |
| `C-f36-7` | `b10_b12_full`（B-10 回退分支） | **W6 合规窗口新证据**（须含 **4098 分支**；`b10_b12_full` = 辅助） |
| `C-f36-8` | `c3c`（阈值 3）+ `b10_b12_full` adopt | **W6 合规窗口新证据**（须含 **`ours_unhealthy` 真机分支** + adopt；`c3c` 保留为通道 A 语义证据） |
| `C-f36-10` | `b10_b12_full` 核数=1 + `c2_dual` | **W6 合规窗口新证据**（须含 **A-19d 真机**：有效 lease 下二核 → ≤2 周期 `multi_kernel_anomaly`；lease 不变、不收养、不杀） |
| `C-f36-9` | `b11_strict` | **不变**（不在追认范围；P1-4 判据级超范围另案） |
| `C-f36-1/2/3/5` | `pre/**` + `b*/**` + A 组 | **不变**（但 W6 live 端到端未做，仍为未闭合） |

- **门位成立要件（缺一即该新证据不得采纳）**：① 窗口记录条目（含起止，落 `test_reports/f36/pre/window.md` 或 W6 指定记录）；② `cross-branch-coordination` 通告 + 他路 ack；③ 逐案器械自检 + 红先证两跑；④ 单轮 ≤5min；⑤ 复原核对（核 4096 / 桥 8770 owner）。
- **辅助证据的合法用法**：旁证 / 回归对照 / 与本批只读复核事实（桥 owner 14816 未变、核复原 4096）交叉引用；**禁止**单独判闭合、禁止替代 W6 live。

### 9.2 委派门位（W6 窗口）

- W6 窗口执行归 **`general`（W6 执行叶）**，其拉起方 = W0/GL 组级 lead 或主线程（以实际派发为准）；`actual agent id` 由**拉起方**从 `task` 工具结果捕获回填（本支线不自报）。
- W6 前置门（与 `test_reports/f36/w1/W6_MIN_WINDOW_PLAN.md §一` 同源）：B7 稳定门结论或明确豁免 / 共享核桥 owner 与版本确认 / offset 实例非 baseline / B-04 补齐 / 单轮 ≤5min / 器械自检 + 红先证。
- **跨支线互斥**：同窗只允许一方持有共享面（核 4096 / guard）——须与 f27 R9（依赖 B7 桥稳定）、f34 T2/T3（同窗 live）**错峰**，不得并行占用。桥 8770 本窗口**只观测不重启**；若必须重启 ⇒ 走 X-7 独立协同。

### 9.3 回退点（本批）

| 层级 | 回退点 |
|---|---|
| 锚点 | 删除 `checklist.md §十二` / 本节 / `spec.md` 追认句 / `note.md` 追认段 / `tasks.md` 追认节（各以「2026-11-01 …追认」标题成块）；其余原锚点未被改写 |
| 证据 | 删除 `test_reports/f36/w1/**`（本批新增，无资损） |
| 证据等级 | 若人类撤销追认 ⇒ `b10_b12_full` 回到「可采纳性未定」，`C-f36-6/7/8/10` 立即回到「须带窗口复跑」（与现状三值同为未闭合，差别仅在辅助证据可用性） |
| 运行 | 无（本批零共享面动作、零产品代码改动） |
