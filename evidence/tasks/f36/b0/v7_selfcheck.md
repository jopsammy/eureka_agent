# f36 B0 · v7 呈裁前观察项 O-1~O-14 处置与自检（2026-10-20）

> **性质**：设计批**自检记录**（证据域），**不是 GN-004 审查结论，不构成闭合，也不构成呈裁通过**。
> **范围**：只改 `D:\eureka_agent\.trae\specs\f36-kernel-independence\**` + `D:\eureka_agent\test_reports\f36\b0\**` + 两份 `20261020_模块0_f36*.md`（状态/口径/出处）。
> **纪律核对**：未修改任何产品代码；未触 `public/**`；未构建；未重启核/桥；未 commit。
> **编号说明**：本表 O-1~O-14 为 **v7 批编号**；与 `ledger/B0_design.md` §〇 v2 中的 O-1~O-8（审查 T1 观察项）**互不指代**。

---

## 一、逐条处置表（O-1~O-14）

| # | 级别 | 观察项（摘要） | v7 处置 | 落点 | 状态 |
|---|---|---|---|---|---|
| **O-1** | 呈裁前必补 | 静态 grep 用**字面串** `range(base, base+scan_limit)`，源码实为带空格形态 ⇒ 改前改后都 0（恒真） | 判据改正则 **`range\(\s*base\s*,\s*base\s*\+\s*scan_limit`**；补 `scan_limit` / `base_fallback` / `SOURCE=scan` **三 token 零命中**（大小写不敏感）；红先证改「**改前必须命中 1**」 | `checklist.md` A-10e / §五；`ledger/B0_design.md` §4.6.1 / §9.4 OB-1；`topology.md` X-6；`spec.md` §四 项 2；`tasks.md` W8；`ledger/D15` §2.7 | ✅ 文本收口（实现/机测未做） |
| **O-2** | 呈裁前必补 | 「契约先行」两说（D15 硬约束 5 vs B2 顺序把 W4 排最后） | 写死**两段式**：**W2 冻结 lease 字段集（临时契约，`leaseSchemaRev`）→ W8 联调 → W4 仅公共落位（不前移）**；W4 未落位不得阻断 W8；临时/正式契约不一致 ⇒ 阻断 | `ledger/D15` §2.7 硬约束 5；`tasks.md` §三 W2/W4 + §五；`topology.md` §三 W4 / §五 / 阶段图；`spec.md` §四 项 8；`B0_design.md` §12.1 项 7 | ✅ 文本收口 |
| **O-3** | 呈裁前必补 | `tasks.md` §一 台账缺两个客观存在的 `task_id`；§七 把 D15 并入复审写「未落盘」、v6 修补归因「主线程 / 本叶」 | ①§一 增两行逐字登记：`ses_ea875bdc9ffecpe222IFHwZKMb`（D15 并入复审，GN-004）、`ses_ea86fd2a3ffegjRPGlgoHRqTRR`（v6 修补，general）；②§七 回填 GN-004 ID、**删除「未落盘」**；③§七 v6 行归因改该 `general`；④v7 本批 `task_id` 由拉起方捕获回填（叶不自报 ≠ 不存在） | `tasks.md` §一 / §七；`note.md` ⑨ | ✅ 文本收口 |
| **O-4** | B2 前必补 | 破坏性用例协同窗口清单不全 | 判据 = **是否停/杀/占用共享核 4096**；清单扩至 **A-15 / A-16 / A-22 / B-10 / B-12**；另登记 B-05（单杀核）与 A-17（真实核执行时） | `checklist.md` §五；`tasks.md` §三 / §五；`topology.md` X-5；`spec.md` §四 纪律；`B0_design.md` §9.3 | ✅ 文本收口（执行待 B2/B3） |
| **O-5** | B2 前必补 | 所有权谓词不可操作；「环境指纹不可得」无判定规则 | 新增 **§4.9**：三字段**字段级跨进程取法**（`psutil.Process(pid).exe()` / 出生证 `test_reports/kernel_birth/<pid>.json` / `create_time`）+ **R1~R5 判定序** + **12 行三态判定矩阵**（决定性否决 → 非本工程；正向需 F1+ 且第二字段正向；全不可得 ⇒ fail-closed） | `B0_design.md` §4.9；`ledger/D15` §2.3/§2.4/§2.7；`checklist.md` §五 / A-19；`spec.md` C-f36-10；`tasks.md` W2；`topology.md` W2 | ✅ 文本收口（实现/机测未做） |
| **O-6** | B2 前必补 | 回退语义两说（「顺序 +1」vs「升序首个空闲」） | 统一为「**升序首个空闲**」（4096→4115），删除「顺序 +1」另一义（保留作废引文）；A-16 红先证改「**跳过首个空闲口**」 | `ledger/D15` §2.2/§2.3/§2.6/§2.7；`B0_design.md` §4.4/§十 D15/§十一；`checklist.md` C-f36-7 / A-16 / §五；`spec.md` C-f36-7 / §六；`topology.md` X-8；`tasks.md` §八 | ✅ 文本收口 |
| **O-7** | 可并入 | 退避两说（指数退避 vs `0/2/5/10/30`） | 统一 **`[0,2,5,10,30]` 严格序列**（不指数、不重算）；桥的指数退避标注为「既有行为，仅作参照」 | `B0_design.md` §八 / §4.4 / §9.1 A-20；`ledger/D15` §四；`checklist.md` A-20 | ✅ 文本收口 |
| **O-8** | B2 前必补 | 持有效 lease 期间不检测区间第二核（I4/C-f36-10 缺口） | 新增**周期区间归属扫描**（每 12 poll ≈60s，**单次 `netstat -ano`**，单轮 deadline ≤1s）作为**独立检测路径**；「本工程核」⇒ `multi_kernel_anomaly`（不杀/不收-养/不改 lease）；A-19 增**可达分支 d** | `B0_design.md` §4.9.4 / §4.4 / §9.1 A-19；`ledger/D15` §2.3/§2.6/§2.7；`checklist.md` A-19 / C-f36-10 / §五；`spec.md` C-f36-10；`tasks.md` W2 | ✅ 文本收口（实现/机测未做） |
| **O-9** | 可并入 | 未定义字段名 `lease.kernelPort` | 统一 **`lease.actualPort`**（B-01 判据 + 红先证同步） | `checklist.md` B-01；`B0_design.md` §9.2 B-01 | ✅ |
| **O-10** | 可并入 | 审查轮次命名歧义（「T3 已过」可被误读） | 「D15 并入复审」标 **（非 T3）**；**审查 T3 = 本次交付前审查**；全锚统一并声明**不得以「T3 已过」指代 D15 并入复审**（轮次正本 = `topology.md` §八） | `topology.md` §八；`checklist.md` CP-f36-1 / §五 / §七；`tasks.md` §〇/§一/§三/§五/§七/§八；`spec.md` 状态行；`note.md` ②/⑤/⑨；`ledger/D15` §2.2；`B0_design.md` 头部 / §12 | ✅ |
| **O-11** | 可并入 | A-10c 双出口（`null` ↔「当前不可判定」）可当跳过 | 收敛**唯一出口**：`ports.kernel` = `lease.actualPort`，或 lease 不可用 ⇒ **`null` + WARN**（确定输出）；「当前不可判定」**仅限器械自检失败**且须留证 | `checklist.md` A-10；`B0_design.md` §9.1 A-10 / §4.6 | ✅ |
| **O-12** | 可并入 | 裁定出处缺失 | 补 **父会话 `ses_eaae0f021ffeYw72rAoR0ixxWJ`** + **2026-10-20 02:50 / 03:10 / 03:40** | `B0_design.md` 头部 / §15；`note.md` ①/⑨/裁定回执；`ledger/D15` 依据行；`topology.md` §依据；两份 `20261020_模块0_f36*.md` | ✅ |
| **O-13** | 可并入 | note 缺 EC-7 判定依据 | note ④ 增：**W-1/W-6（及 O-5 操作化）属 D15 细化、不改变 D15 语义** ⇒ EC-7 判为 **L1 常规进度**，不触发新 L3；仅当细化改变语义才须重新呈裁 | `note.md` ④ | ✅ |
| **O-14** | 可并入 | A-21 证据力未说明；runbook 缺 `PYTHONPATH`；`bridge_guardian.py` 自由度未界定 | ①A-21 补「静态=**弱证据**（只证明文本无禁止形）/ 动态=**承重证据**」；②runbook 补 **`PYTHONPATH=D:\eureka_agent\modules`（`cwd=D:\eureka_agent`）** + `import 模块0_核适配层, bridge_guardian` 前置自检；③**`bridge_guardian.py` 只读复用、不得修改**，语义变更走 **X-7** | `checklist.md` A-21 / §五；`B0_design.md` §4.2 / §4.8 / §12.1 项 6；`tasks.md` W2；`spec.md` §四 项 3；`topology.md` X-7 | ✅ 文本收口（runbook 改动待 W8） |

---

## 二、O-1 红先证（两跑，实测；**改前侧已落，改后侧待 B2 实现**）

> 纪律：静态判据若「改前 / 改后都 0」即恒真，不得采纳。下表为**改前（现状代码）实测**，命令可复算；改后侧在 B2 改动后同一命令须为 0。

| 项 | 命令（PowerShell，只读） | 实测 | 改后期望 |
|---|---|---|---|
| 正则判据（RED 侧） | `Select-String -Path start_dev.py -Pattern 'range\(\s*base\s*,\s*base\s*\+\s*scan_limit'` | **1**（`start_dev.py:357`：`for cand in range(base, base + scan_limit):`） | **0** |
| 旧字面串（证明旧判据恒真） | `... -Pattern 'range\(base, base\+scan_limit'` | **0** | 0（无区分力，**不得作为判据**） |
| token `scan_limit`（大小写不敏感） | `... -Pattern 'scan_limit'` | **5** | **0** |
| token `base_fallback` | `... -Pattern 'base_fallback'` | **4** | **0** |
| token `SOURCE=scan`（大小写不敏感，含源码 `source=scan` 日志） | `... -Pattern 'SOURCE=scan'` | **1** | **0** |

> **器械自检结论**：观测动作确实发生（正则命中 1 且定位到具体行号）⇒ 该判据**非恒真**，可用于两跑制。
> **诚实边界**：本批为设计-only，**未改 `start_dev.py`**，故「改后 0」一栏为**待验证目标**，不是已达成事实。

---

## 三、四锚映射复核（未变更，逐字一致）

| 判据 | spec.md §三 | checklist.md §一 | topology.md §二 | B0 §十一 | 一致 |
|---|---|---|---|---|---|
| C-f36-1 | W2/W3/W5 | W2/W3/W5 | W2/W3/W5 | W2/W3/W5 | ✅ |
| C-f36-2 | W2/W4/W5 | W2/W4/W5 | W2/W4/W5 | W2/W4/W5 | ✅ |
| C-f36-3 | W3/W4/W6/W8 | W3/W4/W6/W8 | W3/W4/W6/W8 | W3/W4/W6/W8 | ✅ |
| C-f36-4 | W1/W7 | W1/W7 | W1/W7 | W1/W7 | ✅ |
| C-f36-5 | W5/W6 | W5/W6 | W5/W6 | W5/W6 | ✅ |
| C-f36-6 | W2/W8/W5 | W2/W8/W5 | W2/W8/W5 | W2/W8/W5 | ✅ |
| C-f36-7 | W2/W8/W5 | W2/W8/W5 | W2/W8/W5 | W2/W8/W5 | ✅ |
| C-f36-8 | W2/W4/W5 | W2/W4/W5 | W2/W4/W5 | W2/W4/W5 | ✅ |
| C-f36-9 | W8/W5 | W8/W5 | W8/W5 | W8/W5 | ✅ |
| C-f36-10 | W2/W5 | W2/W5 | W2/W5 | W2/W5 | ✅ |

- **反向覆盖**：W1→C-f36-4；W2→1/2/6/7/8/10；W3→1/3；W4→2/3/8；W5→1/2/5/6~10；W6→3/5；W8→3/6~9；W7→4（与 `d15_merge_selfcheck.md` §二一致）。
- **v7 影响面**：O-5/O-8 挂在 C-f36-10（W2/W5）、O-6 挂 C-f36-7、O-1 挂 C-f36-3（W8）——**均未新增/迁移 WP 映射**，故四锚一致性不变。

---

## 四、批号与命名自检（grep）

> 范围：`.trae/specs/f36-kernel-independence/**`（四锚 + 2 ledger）**+ 两份 20261020 f36 变更档**。**不含本自检文件自身**（本文件提到旧字段名/旧措辞属元描述，不计入命中）。只读 grep；未改产品代码。

| 检查项 | 期望 | 实测 | 结论 |
|---|---|---|---|
| 七件锚点头部批号 = **v7** | 7/7 | spec / topology / tasks / checklist / note / B0 / D15（D15 为「已确认 + v7 修订」） | ✅ |
| 正则判据文本 `range\(\s*base...` | 出现于 A-10e / X-6 / §4.6.1 / §9.4 / D15 §2.7 / spec §四 / tasks W8 | 12 处 | ✅ |
| `lease.kernelPort`（未定义字段） | 仅 O-9 观察项**作废引文** 1 处 | 1（`B0_design.md` §〇 v7 O-9 行） | ✅ |
| 「顺序 +1」（已废语义） | 仅作废引文 | 4（checklist §五、B0 O-6 / §4.4 注、D15 v7 修订行） | ✅（均为引文） |
| 「固定有序」（旧措辞） | 0 | 0 | ✅ |
| 「审查 T3 复审」（歧义写法） | 仅 O-10 观察项引文 1 处 | 1（`B0_design.md` §〇 v7 O-10 行） | ✅（引文） |
| 「D15 并入复审（非 T3）」 | ≥7（各锚 + 变更档） | 24 处含「非 T3」 | ✅ |
| `A-15/A-16/A-22/B-10/B-12` 窗口清单 | ≥5 处 | 10（8 + 2 空格变体） | ✅ |
| `A-19d` | ≥5 | 8 | ✅ |
| `三态判定矩阵` | ≥3 | 4 | ✅ |
| `kernel_birth`（出生证） | ≥5 | 8 | ✅ |
| `leaseSchemaRev` | ≥5 | 10 | ✅ |
| 父会话 `ses_eaae0f021ffeYw72rAoR0ixxWJ` | ≥5 | 12 | ✅ |
| `ses_ea875bdc9ffecpe222IFHwZKMb` | ≥4 | 12 | ✅ |
| `ses_ea86fd2a3ffegjRPGlgoHRqTRR` | ≥4 | 11 | ✅ |
| 「升序首个空闲」 | ≥10 | 32 | ✅ |
| 「临时契约」/「不前移」 | ≥5 / ≥5 | 13 / 17 | ✅ |
| `\\s`（双反斜杠，转义错误） | 0 | 0 | ✅ |

---

## 五、残余与未闭合（显式，非沉默）

1. **本批是设计/文本批**：O-1~O-14 全部为**判据与措辞收口**；**没有任何运行期证据**。
2. **O-1 的「改后 0」未达成**：`start_dev.py` 尚未改动（B2 才改）；本批只固定判据与红先证方向。
3. **O-2 的 W4 公共落位未执行**：`kernel_sidecar.schema.json` 未创建（需 s0601 + Geass + 人类；本批禁触 `public/**`）。
4. **O-5/O-8 的实现与机测未做**：出生证写入、三态矩阵、周期二核扫描、A-19d 均待 W2/B3；**周期扫描的检出延迟（≤2 周期 ≈120s）是已知限制**，不得表述为「即时发现」。
5. **O-4 的窗口执行未做**：A-15/A-16/A-22/B-10/B-12 的窗口取得在 B2/B3 执行。
6. **O-14 的 runbook 改动未做**：`STARTUP.md` 属 W8 写面，本批不触；仅固定要求（`PYTHONPATH` + import 自检）。
7. **审查 T3（本次交付前审查）未做**；**C-f36-1 人类批准未取得** ⇒ **支线未闭合**。

---

## 六、结论

- **「呈裁前必补」O-1 / O-2 / O-3 是否满足**：**文本层面已满足**（判据可执行且红先证方向已钉死 / 契约顺序写死为两段式并消除 W4 前移歧义 / 两个 `task_id` 逐字登记且 §七 归因更正、删除「未落盘」）。
- **不构成**：审查通过、呈裁通过、支线闭合。须待 **审查 T3（本次交付前审查）** 与 **人类批准 C-f36-1**，且 B2~B4 的实现与双通道证据完成后才可能闭合。

*文件：`test_reports/f36/b0/v7_selfcheck.md`｜2026-10-20 v7（O-1~O-14 处置 + O-1 两跑红先证 + 四锚映射复核 + grep 自检）*
