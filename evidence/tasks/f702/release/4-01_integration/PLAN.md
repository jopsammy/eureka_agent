# F702 · 面-E · 4-01 集成回归 · PLAN（骨架 + 可先跑子集）

> **owner**：面-E 4-01 集成回归叶（叶角色；消费者 = 面-E leader / 主线程 G2）。
> **性质**：跨面集成回归**骨架** + **可先跑子集**（不依赖残差 live 全绿的离线单元/契约/集成切片）。**full 4-01 双通道 DEFERRED(gate)**，待残差 live 绿 + 四值冻结后再跑。
> **写面**：本目录 `test_reports/f702/release/4-01_integration/**`（= face-spec 指定证据落点 `test_reports/f702/release/**`）。**不写产品、不改他面证据、不碰 `residual/**` / `livebackfill/**`**。
> **强制召回**：执行前已显式加载 `G0-zero-mask-meta-discipline-ritual`（叶角色元纪律）与 `mdlt-machinery`（§4.13 MDLT 必载）。
> **元纪律自检（叶）**：本任务 = 单一闭合（建骨架 + 跑离线子集），无多支线共享基线/共享写面 → 保持叶，不建层；自建产物（本 PLAN + 子集结果）由面-E leader / GN-004 / 人类独立复核，自审不算。

---

## 一、任务与边界

| 项 | 内容 |
|---|---|
| 交付物 | ① 本 `PLAN.md`（回归面枚举 + 可先跑子集定义 + full 门槛）；② `<run-ts>/` run-scoped 证据（子集执行 + 逐案四值 + 器械自检/资源读数）；③ `<run-ts>/SUBSET_SUMMARY.md` 收口 |
| 消费者 | 面-E leader（整合入 FC13 证据）/ 主线程 G2 / 人类复核 |
| 验收 | 子集经 §4.13 唯一入口执行、四值不压扁、证据 run-scoped 可复算；full 4-01 gate 显式 DEFERRED；不改产品 |
| 禁写 | 产品码（core/cherry/renderer/public）；他面证据；共享核/桥/他人实例 |
| 装置 | 纯离线：pytest / vitest renderer-browser headless / cargo test。**不跑 dev、不连端口、不起 electron dev** |
| 资源 | 单案 ≤120s、整轮 ≤300s、`avail≥6144MB`；renderer-browser 走 §4.16 **2048MB 永久例外**（记录实际 RSS + 审批引用）；其余 RSS ≤1024MB |
| 唯一入口 | `test_reports/_harness/test_entry_adapter.py`；直跑 pytest/vitest/cargo 不构成证据（本目录脚本仅作适配器 `--script` 的被驱动件） |
| key 纪律 | 不读取/打印/落盘 provider key；无 live provider 调用 |

---

## 二、4-01 回归面枚举（应回归套件清单）

> 口径：4-01 = 跨面合集回归（非单点补测）。face = 面-A/B/C/D/E；channel = A（过饱和机测）/ B（MDLT 活测）。`子集` = 本轮可先跑（离线、不依赖残差 live 绿）；`DEFERRED` = 需 live/长时/构建/人类窗口。

### A · 门/预检面

| suite | channel | runner / 目标 | live? | 本轮 | 说明 |
|---|---|---|---|---|---|
| A1 三层契约 | A | pytest `tests/contract/**` | 否 | **子集** | blackbox / ide_panel host_protocol 契约 schema |
| A2 构建/打包门 | A | `npm run build:unpack` / `typecheck:node,web,aicore` | 否 | DEFERRED(重/构建) | 1-01a 已单独取证；全量构建 >5min 不属本轮 |
| A3 运行时冻结/桥 SSE | A/B | `pkg/…/bridge_probe` + live 核 | 是 | DEFERRED(live) | 1-01c SSE 依赖核 |
| A4 门锚/契约冻结校验 | A | `anchor_validate` / F701-a sha 形式校验 | 否（治理读） | DEFERRED(治理面) | 归 Homura/门；非面-E 写面 |

### B · 核心面（执行与事件链）

| suite | channel | runner / 目标 | live? | 本轮 | 说明 |
|---|---|---|---|---|---|
| B1 U1 事件日志 | A | pytest `模块1_治理事件日志` | 否 | **子集** | 13 条件/append-only/manifest/read-side |
| B2 U2 状态投影 | A | pytest `模块2_状态投影引擎` | 否 | **子集** | 锚点闸门/b2/b3b5/b8b7/plan-landed |
| B3 U0 核适配/桥（离线切片） | A | pytest `模块0` 指定 10 文件 | 否 | **子集** | 桥容量/错误/终端映射/run-scope/compaction/eureka-mask |
| B4 U0 全量 | A | pytest `模块0`（1784 tests） | 否 | DEFERRED(>120s 需分片) | 本轮实测超时，需按域分片后跑 |
| B5 prokaryon session/aep | A | pytest `模块i_EurekaProkaryon`（581 tests） | 部分 | DEFERRED(>120s/端口) | 探索实测 >120s，且含桥/进程级，需分片 + 装置隔离 |
| B6 live 回填 l1–l5 | B | MDLT live | 是 | DEFERRED(live) | 归面-B live；4-01 复用其结果 |
| B7 事件/SSE 契约 | A | `event_envelope` 1.1.0 / `sse_error_frame` 1.0.0 schema 校验 | 否 | 部分并 A1 | 契约 schema 由 A1 覆盖 |

### C · 能力面（能力/子代理/信号）

| suite | channel | runner / 目标 | live? | 本轮 | 说明 |
|---|---|---|---|---|---|
| C1 U3 控制面闸门 | A | pytest `模块3_控制面闸门`（629 tests） | 否 | **子集** | a3/capability/geass/madoka/submission/undo |
| C2 U6 人机信号网关 | A | pytest `模块6_人机信号网关` | 否 | **子集** | EC-6/EC-7 信号 |
| C3 U7 档位配置器 | A | pytest `模块7_档位配置器` | 否 | **子集** | ruleset/preset 编译 |
| C4 能力定向全栈 | A/B | `_fs_harness/verify_all.py` + probe_b* + 真核/真模型 | 是 | DEFERRED(live) | 面-C B2/B4/B5/B6/B7 live |
| C5 U5p subagent 治理域 | A | 无独立 pytest | 否 | N/A | 无 collected 测试 |
| C6 module12 集群树(3-03) | A/B | renderer/vitest + live | 部分 | DEFERRED(3-03 归属待澄) | 3-03 与面-D RB 错峰 |

### D · 渲染面

| suite | channel | runner / 目标 | live? | 本轮 | 说明 |
|---|---|---|---|---|---|
| D1 renderer-browser 绿色子集 | A | vitest `--project renderer-browser` | 否 | **子集** | useChildSessions(D7) + subagentTerminal.serialization |
| D2 renderer-browser 终态帧时序 | A | vitest `--project renderer-browser` | 否 | **子集(红发现)** | subagentTerminal.test.ts（P5 deferred 组） |
| D3 D6/D8 纯逻辑 | A | vitest `--project renderer`(jsdom) | 否 | DEFERRED(jsdom 例外须逐案记 RSS) | canonicalTerminal.d6 / turnConvergenceSentinel（不在 renderer-browser include） |
| D4 全量 renderer-browser | A | vitest 全 project | 否 | DEFERRED(重/>120s) | 需分片 + 失败截图抑制/清理 |
| D5 GUI 逐按钮真机审计 | A/B | CDP 驱动真 dev | 是 | DEFERRED(live) | 归 face-E 续；需富状态装置 |

### E · 面-E 测量 / 黄金基线

| suite | channel | runner / 目标 | live? | 本轮 | 说明 |
|---|---|---|---|---|---|
| E1 F1 S2 H1/H2 测量 | B | MDLT live dev-16 | 是 | DEFERRED(live gate) | 残差 live 未全绿 |
| E2 F2 八段计时分解 | B | MDLT live | 是 | DEFERRED(live gate) | 待 5 段器械 |
| E3 F4 Baseline v1 | B | MDLT live n=31 | 是 | DEFERRED(live gate) | prereg 未冻结 |
| E4 F5 桥内排队 | B | RO-BR 只读旁路 | 是 | DEFERRED(live/R15 冻结) | 无 profile → UNDECIDABLE |
| E5 黄金基线·TUI | A | cargo test `模块16_TUI终端面` | 否 | **子集** | 318 tests 离线黄金基线 |
| E6 黄金基线·核/桥 | A/B | R18 / F701-a / 核真值 | 是/长 | DEFERRED(live/长) | 复用 R18/F701-a 既有结论 |
| E7 黄金基线·GUI | A | = D1/D2 renderer-browser | 否 | **子集** | 渲染层黄金路径 |
| E8 黄金基线·桥离线 | A | ⊆ B3 | 否 | **子集** | 桥单元/契约 |

---

## 三、可先跑子集（本轮执行定义）

> **定义**：不依赖残差 live 全绿、无需 dev/端口/electron dev 的 **通道 A 离线切片**。四值诚实：红就是红，不凑绿；`BLOCKED/UNDECIDABLE` 不写 PASS。
> **执行**：每案经 `test_entry_adapter.py` 单独 invocation（干净归因），wrapper 只作被驱动件。

| case_id | 面 | 目标 | RSS 门 | 预设 |
|---|---|---|---|---|
| `A-contract` | A | `tests/contract/**` | 1024 | — |
| `B-core-u1` | B | `模块1` pytest | 1024 | — |
| `B-core-u2` | B | `模块2` pytest | 1024 | — |
| `B-core-u0bridge` | B | `模块0` 指定 10 文件 | 1024 | — |
| `C-capability-u3` | C | `模块3` pytest | 1024 | — |
| `C-signal-u6` | C | `模块6` pytest | 1024 | — |
| `C-tier-u7` | C | `模块7` pytest | 1024 | — |
| `D-render-green` | D | renderer-browser：useChildSessions + subagentTerminal.serialization | **2048 例外** | — |
| `D-render-red` | D | renderer-browser：subagentTerminal.test.ts | **2048 例外** | 预期红发现→归因面-D |
| `E-tui-golden` | E | `模块16` cargo test | 1024 | — |

- 结果落 `<run-ts>/SUBSET_RESULT.json`（机器）+ `<run-ts>/SUBSET_SUMMARY.md`（人读）；逐案目录 `<run-ts>/<case_id>/`（适配器证据：preflight/time_wall/result/summary + `suite/` 原始日志与 `case_result.json`）。
- **红发现处理**：红案不阻断骨架，按「回到未绿面」登记归因（§八），由对应面 owner 处置；不得以此宣称 full 4-01 绿。

---

## 四、full 4-01 门槛（DEFERRED）

> **结论：`full 4-01 = DEFERRED(gate)`**。现在只跑「可先跑子集」；full 跨面双通道需下列全部满足后才可跑。

1. **上游冻结**：面-A/B/C/D 面级闭合或显式 accepted residual；面-E 测量（F1–F5）与残差进入可回归态（无未归因红）。任一未满足 → `BLOCKED(dependency)`。
2. **双通道齐备**（§4.13）：通道 A 过饱和全量 + 通道 B MDLT 跨面黄金路径；两通道全绿方可进人类活测。
3. **残差 live 绿**：R18 child p95 尾部 / B_bridge 残差收敛；MDLT 8 项、G20/H1/H2 渲染缺口等归因闭合。
4. **四值冻结**：PASS/FAIL/BLOCKED/UNDECIDABLE 不压扁；`BLOCKED/UNDECIDABLE` 逐条归因。
5. **装置**：SI 腿避测量 DEV-SI 独占窗（串行/错峰）；DEV-CLEAN 独立不并入；按自身 PID 树清理。
6. **入口/证据**：仍经唯一入口；run-scoped 唯一目录；判定 owner ≠ 实现者。

---

## 五、跨面接口对齐（face-spec §四 · 防缺消费/缺提供）

| 接口 | 提供者 | 消费者 | 版本/冻结 | 本轮子集覆盖 |
|---|---|---|---|---|
| 测量证据（H1/H2/H4/Baseline/桥排队） | 面-E | 主线程 G2 / 人类 | run-scoped | **未覆盖**（live DEFERRED） |
| 残差登记（含 F35 accepted residual） | 面-E | 主线程 / 人类 | 原值保留 | **未覆盖**（非本骨架） |
| 发行包（签名/干净机/AV） | 面-E | 人类座签 | sha256 | **未覆盖**（4-02 DEFERRED） |
| 座签记录 | 面-E | 主线程 G2 终点 | 座签记录 | **未覆盖**（4-03 DEFERRED） |
| 跨面机测绿（本骨架产出） | 面-E(4-01) | 面-E leader | 四值 + 证据 | **本子集产出**（通道 A 离线切片） |

> 说明：本骨架只产「跨面通道 A 离线切片结果」；其余四接口属 F1/F2/F4/F5 与残差/发行，本轮不上，登记为 DEFERRED，待 gate 开。

---

## 六、执行 / 证据契约

- **唯一入口**：`test_reports/_harness/test_entry_adapter.py`（§4.13）。wrapper（`scripts/run_pytest.py` / `run_vitest.py` / `run_cargo.py`）只被执行，**不作 oracle**；判定语义在 wrapper 的逐案计数 + §P2 归因。
- **代码级时间墙**：wrapper 内 `Popen + communicate(timeout) + 自身 PID 树精确 kill`（`taskkill /T /PID`，禁按名/端口）；adapter 为第二层（case 120s / whole 300s / step 30s / stall 30s），wrapper 墙（105s）先于 adapter 墙触发以便落 partial 证据。
- **无可见窗**：`CREATE_NO_WINDOW`（§4.15 观感红线）。
- **写内重定向（不改产品）**：pytest `PYTHONDONTWRITEBYTECODE=1 + PYTHONPYCACHEPREFIX=<evidence>/suite/pycache + -p no:cacheprovider`；cargo 仅写 `target/`（构建缓存）；vitest 仅写 `node_modules/.vite` 缓存。**失败截图**（vitest browser）由 driver 事后清理并登记（`subagentTerminal.test.ts` 截图为本次任务新建，非既有资产）。
- **RSS**：renderer-browser 2048 例外（§4.16，记录实际 RSS + 审批引用 `F702-E-4-01-subset-20261127`）；其余 1024。`avail≥6144MB`。
- **key 纪律**：无 provider 调用；不读取/打印/落盘 key。
- **清理**：只清本驱动自起的 PID 树；不碰共享核/桥、他人实例、人类 Cherry。

---

## 七、红线自检（执行期不可越）

1. 四值不压扁；`BLOCKED/UNDECIDABLE` 不写 PASS/0；`TIMEOUT/STALL` 过程态归四值之一。
2. 双通道闸门：full 未双通道全绿不得进人类活测（本轮 full DEFERRED）。
3. 判定 owner ≠ 实现者；本骨架自检结果需 leader/GN-004/人类独立复核。
4. 残差原值保留，不宣称技术全绿；F35 accepted residual 不夹带。
5. 装置按自身 PID 树清理；不按名/端口模糊杀。
6. 不改产品；红发现只登记归因，不在本骨架「就地修绿」。

---

## 八、失败回退（回到未绿面）

- 红案 → 定位失败所在面（A/B/C/D/E）→ 面 owner 回自身闭合流程 → 面级重闭 → 重进 4-01（不得只回归失败用例）。
- 未归因红 → 该案 `FAIL`，不得降级为「已知项」。
- `BLOCKED`（前置/资源/实例不满足）→ 登记原因，不伪造路径。

---

## 九、三段交接（强制）

- **(1) 工程过程**：读面-E 四锚（`05-acceptance-release/{face-spec,topology,tasks,checklist}`）+ A–D 审计 + `release_calendar.md`（4-01 设计）→ 枚举回归面 → 建 wrapper/driver 骨架 → 经唯一入口跑离线子集 → 收口。
- **(2) 交接状态**：骨架 **已产出**；可先跑子集 **本轮已执行**（权威轮 `run-20261127T111230Z/SUBSET_SUMMARY.md`：7 PASS / 3 FAIL / 0 BLOCKED / 0 UNDECIDABLE；首跑 `run-20261127T110553Z` 已取代，见其 `SUPERSEDED.md`）；**full 4-01 = `DEFERRED(gate)`**（残差 live 未全绿 + 四值未冻结）。
- **(3) 最终结果**：回归面清单在案；子集逐案四值落 `<run-ts>/SUBSET_RESULT.json`；红发现归因登记（回到未绿面）；不改产品。

---

## 十、变更区（append-only）

> v0（2026-11-27）：首版骨架——A/B/C/D/E 回归面枚举 + 可先跑子集（10 案，通道 A 离线）+ full 4-01 DEFERRED(gate) + 跨面接口对齐 + 证据/墙/RSS 契约 + 红线 + 回退。
