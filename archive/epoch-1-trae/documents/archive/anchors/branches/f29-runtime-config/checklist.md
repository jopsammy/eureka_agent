# f29 · 运行时配置体系 · 证据面（checklist.md）

> **锚位**：f29 规划**四锚点之「证据面」**（定形=`spec.md` / 结构=`topology.md` / 执行=`tasks.md` / 证据=本文件）。
> **定位**：承载**判据 → 独立证据映射 / 逐工作包闭合信号 / 三值检查点 / 双通道测试计划 / 重开条件 / 对照物清单**。读者 = 验证者、接续者、GN-004。
> **纪律**：**判据无独立证据 = 未定义**。勾选至多表示动作完成，**闭合须证据**。
> **修订记录 v1（2026-10-15）**：初版。
> **修订记录 v2（2026-10-15）**：GN-004 T1 = **警示放行**后就地修正（F-01/F-02/F-03 + 观察-2/3/4；详见 `topology.md §十四`、`tasks.md §六`、`note.md §六`）。本文件改 §四 重开条件 f25 行（观察-4）；判据↔工作包映射（§一）不变。
> **修订记录 v3（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（§对照物清单：冲突图 §四 / 独立集 §五 / 调度 §六 / 回退 §十；变更区 §十四）；**本节号同步含他锚引用**（同批改 spec/tasks/note 三锚）。
> **修订记录 v5（2026-11-02）· FC6 拆 FC6a/FC6b（append-only）**：证据映射与闭合信号同步拆分；**FC6 原文引文保留在 `spec.md §四` 表下**；追加 §十 双档执行证据。不改其他判据映射。
> **修订记录 v6（2026-11-02）· V2b 落锚与 WP4/FC4（append-only）**：`[V] V2b = 已批准`（S4，24 格冻结）；CP4 与 FC5 口径更新（旧行原文保留在 §十三）；追加 WP4/FC4 静态面证据与**启动侧闸门包**；不改判据映射主体（FC0–FC10 不变）。

---

## 一、闭合判据 → 工作包 → 独立证据映射（双向覆盖）

| 判据 | 承载工作包 | 独立证据（可复算） | 复算命令/方式 |
|---|---|---|---|
| FC0 | WP0 | 核改动范围核查表（file:line）+ V2 授权记录 + 核现态指纹 | `Read` 核查表逐一核对核区段；比对核指纹前后一致（未授权时）；核对 V2 记录（人类裁决留痕） |
| FC1 | WP1 | probe 单测输出 + `.eureka/` 骨架清单 + UI 活测 | 跑 probe 单测（有/无 `.eureka`）；`ls .eureka/**` 核对对标物六项；DOM 断言轻量框；拒绝路径负向断言（零落盘） |
| FC2 | WP2 | 迁移对账表 + UI 活测 + 源配置指纹不变 | 核对六对标物迁移结果；比对 `.trae`/`.opencode` 迁移前后 MD5 不变 |
| FC3 | WP3 | skill 存在 + frontmatter 合规 + 独立核对样例 | `Read` `eureka-migration/SKILL.md` 核对六对标物覆盖；给定源跑迁移样例对账 |
| FC4 | WP4 | 加载清单 + token 对照 + 兼容负向断言 | 迁移模式核对加载清单（原 `.trae`/`.opencode` 不在内）；对照 token；不迁移模式跑兼容断言 |
| FC5 | WP5 | 场景矩阵运行证据 + V2b 记录 | 逐格跑场景矩阵（穷举，无空格）；核对 V2b 冻结记录 |
| FC6a | WP6 | 端到端活测（改→下一轮，同会话）+ 派生问题评估记录 + 通道 A 单测 | 改 AGENTS.md/配置 → **不重启**同会话下一轮 → 核侧检索新内容；断言未调用 `/instance/dispose`；会话连续性机判 |
| FC6b | WP6 | 端到端活测（改 skill → 处置 → 新会话 skill 新内容）+ 通道 A 单测 | 改 skill → `POST /instance/dispose` → 发起**新会话** → 核侧 skill 列表/工具调用含新内容；断言未改核源码 |
| FC7 | WP7 | 活测 + 利弊评估 | 改 `current-note.md` → 下一轮 → 核侧检索；核对利弊评估记录 |
| FC8 | WP8 | 三轨迹命名活测 + 索引对账 | 发起主/子/深嵌套会话 → 断言 `name` ≠ "未命名"；读 `.eureka/sessions.index.jsonl` 核 `name` 回填 |
| FC9 | WP9 | 提示词文本 + **红先证两跑** | 静态断言提示词限长；预设"坏命名"→ 纪律判据必红（RED）；合规命名 → 通过（GREEN） |
| FC10 | WP10 | `test_reports/f29/` 端到端报告 + 活测清单 + 回退演练 | 复跑端到端（探测→转化→屏蔽/双投影 + 开关；热加载；命名）；通道 A/B 全绿报告；回退演练记录 |

**双向覆盖核对**：
- **判据→工作包**：FC0→WP0，FC1→WP1，FC2→WP2，FC3→WP3，FC4→WP4，FC5→WP5，**FC6a→WP6，FC6b→WP6**，FC7→WP7，FC8→WP8，FC9→WP9，FC10→WP10 —— **无漏**（每条判据至少 1 工作包）。
- **工作包→判据**：WP0→FC0，WP1→FC1，WP2→FC2，WP3→FC3，WP4→FC4，WP5→FC5，**WP6→FC6a + FC6b**，WP7→FC7，WP8→FC8，WP9→FC9，WP10→FC10 —— **无余**（每个工作包至少 1 判据；WP6 为 1 工作包 ↔ 2 判据，原 FC6 原文见 `spec.md §四` 表下引文）。

---

## 二、逐工作包闭合信号

| 工作包 | 闭合信号（三值：已闭合 / 未闭合 / 当前不可判定） |
|---|---|
| **WP0** | 核查表落盘（需改核区段逐一登记 + file:line）+ V2 授权记录在案 + 核现态指纹留档 → 已闭合；未授权 → WP4/WP6/WP8 标 `阻塞` |
| **WP1** | probe 单测绿 + 骨架对标物六项齐 + 拒绝路径零落盘 → 已闭合。**2026-11-01 执行批：通道 A 89/89 绿（含 RED 反事实 89/89，其中 17 条为真实 fs 回放）+ 骨架 8 目录落盘 + 拒绝路径零落盘 → 静态三环达成；「UI 活测」缺环（`EurekaProbeButton` 无已授权挂点宿主）→ 执行批整体判 `当前不可判定`**（§八） |
| **WP2** | 多选 → 转换 skill 全自动迁移 → 对账表齐 + 源配置指纹不变 → 已闭合 |
| **WP3** | skill 存在 + frontmatter 合规 + 六对标物覆盖 + 独立核对样例通过 → 已闭合 |
| **WP4** | 迁移模式加载清单不含原 `.trae`/`.opencode` + token 对照可复算 + 兼容负向断言通过 → 已闭合 |
| **WP5** | 场景矩阵逐格可运行且结果正确（无空格）+ 开关不改代码可切 + **V2b 冻结记录** → 已闭合 |
| **WP6** | **FC6a**：改 AGENTS/配置 → 同会话下一轮生效 + 不处置实例 + 连续性不破；**FC6b**：改 skill → 实例处置 → 新会话 skill 上下文重建（不改核源码）；派生问题评估记录齐 + 通道 A 两跑成立 → 已闭合（两档须同时满足） |
| **WP7** | `current-note.md` 默认全局加载 + 下一轮生效 + 利弊评估记录齐 → 已闭合 |
| **WP8** | 主/子/深嵌套三轨迹自动命名 + 索引 `name` 回填 → 已闭合 |
| **WP9** | 提示词限长 + 命名满足纪律 + **红先证两跑成立** → 已闭合 |
| **WP10** | 端到端可复跑 + 通道 A/B 全绿 + 回退演练通过 → 已闭合 |

> 任一点证据缺失或器械自检不成立 → 该点判 **`当前不可判定`**（不得降级为"默认完成"）；连续 2 检查点仍不可判定 → 走 rules-5 §2.4 升级（AskUserQuestion）。

---

## 三、检查点（三值）

| 检查点 | 判据 | 状态 |
|---|---|---|
| **CP0** f29 四锚齐备 + GN-004 T1 通过 | FC0–FC10 定义完整 + T1 无 HARD | **已闭合**（T1 已执行 = 警示放行；v2 已就地修正） |
| **CP0b** **[V] V2 核授权** | WP0 核查表 + 人类 V2 授权 | 未闭合（[V] 双重闸门，主线程） |
| **CP1** W1 收口 | WP1/WP3/WP6 达判据 | 未闭合 |
| **CP2** W2 收口 | WP2/WP7/WP8 达判据 | 未闭合 |
| **CP3** W3 收口 | WP4/WP9 达判据 | 未闭合 |
| **CP4** **[V] V2b 迁移模型/场景穷举冻结** + W4 收口 | WP5 达判据 + 场景矩阵无空格 + 人类裁决 | 未闭合（[V] 双重闸门，主线程） |
| **CP5** W5 端到端 + 双通道 | WP10 达判据（通道 A+B 全绿 + 回退演练） | 未闭合 |
| **CP6** f29 交付 | FC0–FC10 全满足 + 活测清单 + note | 未闭合 |

---

## 四、重开条件（对齐 topology §十三）

| 触发 | 动作 |
|---|---|
| 人类对 [V] V2 授权范围/结论变化 | 重评 WP4/WP6/WP8 与触核令牌 |
| 人类对 [V] V2b 裁决变化 | 重算 M 分支拓扑与 WP5 场景矩阵 |
| f23 交付后 skill/prompt 落点不符 | 重评 WP3/WP7/WP9 落点与接口 |
| f25 未闭合或 `.eureka/` 结构约定不符 | 重评 WP1 骨架与 M 分支；**WP1 启动前须与 f25 对『`.eureka/` 目录结构约定』命名一次并落锚**（f25 侧未显式命名该约定 → 防口径漂移） |
| 核加载路径核查暴露 E5/E7 不可分离 | WP4/WP6 合并为单工作包 + 重排 |
| 与 f28 共享核 / `modules/模块3` / U0 桥争用激化 | 重评错峰与 madoka 令牌 |
| 外部漂移（核 API / cherry 命名链变更） | 只改 U0 + 重评 WP4/WP6/WP8 |
| 人类对 f29 粒度/整体性裁决变化 | 重算工作图与独立集 |

---

## 五、T1 对照物清单（GN-004 必备输入）

- [x] `spec.md`（定形面）
- [x] `topology.md`（结构面）
- [x] `tasks.md`（执行面）
- [x] `checklist.md`（证据面，本文件）
- [x] 点级矩阵（topology §三，工作包级六列）
- [x] 冲突图（topology §四）
- [x] 最大独立集（topology §五，MIS-1 = 3）
- [x] 调度设计（topology §六）
- [x] 逐次委派台账（tasks §四，逐次委派一行）
- [x] 双通道测试计划（tasks §三 / 本文件 §六）
- [x] 假设清单（topology §十二）
- [x] 回退点清单（topology §十）
- [x] 逐工作包委派就绪 brief（topology §八）
- [x] note（三段交接）

**缺任一 → 探针⑥红 → 阻断（组织不可评定）。当前：全在案。**

---

## 六、双通道测试计划（要点）

> 详表见 [tasks.md §三](file:///d:/eureka_agent/.trae/specs/f29-runtime-config/tasks.md)。**要点**：f29 每波次**必须**含通道 A（过饱和机械化）+ 通道 B（MDLT 提示词注入 → 端到端逐环机判）；两通道全绿才进人类活测。**缺通道 B = 计划不完整。**

**机测纪律（红线）**：
- **器械自检**：报红/绿前提交"观测动作确实发生"证据（reload/DOM/注入/进程 四类）；不成立 → 判 `当前不可判定`。
- **红先证（两跑制）**：新增/修改判据先证能红（RED=反事实断言期望 `AssertionError`；GREEN=正向断言）；两跑都成立方判"非恒真"。
- **行为系统必须走提示词注入范式**：不得以 UI 点选代替（配置加载/迁移/热加载/命名行为环节）。
- **单次测试 ≤5min**（`AGENTS.md §4.16`）；多开按 §4.15 offset 领用。

---

## 七、锚点闭合校验清单（f29 交付前）

- [ ] f29 四锚闭合信号全部满足（FC0–FC10）
- [ ] `note.md` 终态处理已标注
- [ ] `.trae/documents/` 相关变更记录已填最终结果
- [ ] 三段交接结构完整（过程 + 状态 + 结果）
- [ ] 未闭合项已显式标记（非沉默）
- [ ] 锚点更新含 `topology.md`（S5 裁决⑦ / J6）
- [ ] [V] V2 核授权记录在案（GN-004 + 人类）
- [ ] [V] V2b 迁移模型/场景穷举冻结记录在案（GN-004 + 人类）

---

## 八、WP1 执行证据（2026-11-01 · FC1 拆环）

> 证据根目录：`test_reports/f29/w1/`。三值：WP1 = **`当前不可判定`**；FC1 = **`未闭合`**。

| FC1 环 | 判据 | 判据来源 | 结果（三值） | 证据 |
|---|---|---|---|---|
| 探测（有/无 `.eureka`） | `exists` 正确 + 六对标物逐项 | 单测 | **已达成** | `probe_core_green.json`（`all-present` / `eureka-missing` / `pair-matrix` x6） |
| 探测负例（timeout / permission） | `degraded` 置位且**不误判缺失** | 单测 | **已达成** | `probe_core_green.json`（`timeout.*` / `permission-*.*` / `isMissing.*`） |
| 骨架（对标物六项齐 + config 就位） | 8 目录 + `.gitkeep` | 文件系统 | **已达成** | `skeleton_manifest.md`（含创建时间归属取证） |
| 拒绝路径零落盘 | 零 mkdir / 零 write | 单测 + 代码守卫 | **已达成** | `probe_core_green.json`（`init-refuse-*` / `init-no-write-adapter.*`） |
| 红先证（两跑） | RED 反事实必抛 `AssertionError` + GREEN 通过 | 单测 | **已达成** | `probe_core_red.json`（72/72）+ `probe_realfs_red.json`（17/17）= 89/89；GREEN 同数（`probe_core_green.json` / `probe_realfs_green.json`） |
| **UI 活测（轻量框 + 批准后落盘 + 拒绝零落盘）** | DOM 命中 > 0 -> 探测 -> 请示 -> 落盘 | 通道 B | **`当前不可判定`** | `wp1_gap_audit.md §三`（无已授权挂点）+ `channel_B_status.md` |

**阻断原因（非产品红）**：§4.2.1 D 组只列 `EurekaProbeButton.tsx`（新）与 `useEurekaProbe.ts`（新），**不含任何挂点宿主**；`Sidebar.tsx`（f26/f30）、`TabContainer.tsx`（f25 G 组）、`AgentNavbar.tsx`（集成叶 A 组）、`EurekaQuickStartButton.tsx`（已退役垫片，且 `madokaStatic.test.ts:38-40` 禁止其被 TabContainer 引用）均非 f29 可写。→ 不得写未列名文件；返回闸门包（A/B/C）。

**取证纪律自查**：本批未启 dev、未领用 offset、未触共享核 4096 / 桥 8770、未做真实模型回合；`node.exe` 全部经 Python `subprocess`；单次测试均 < 5min。

---

## 九、W1 执行证据登记（2026-11-01 · WP3 + WP6 批，append-only）

> 三值口径：`已闭合` / `未闭合` / `当前不可判定`。**判据无独立证据 = 未定义**；本节只登记证据与三值，不宣称支线闭合。

| 判据 | 工作包 | 独立证据（本轮） | 三值 | 未闭合原因 |
|---|---|---|---|---|
| **FC3** | WP3 | `.eureka/skills/eureka-migration/SKILL.md` + `references/对标物映射.md` + `references/批量迁移校验.md` + `references/拒绝与降级.md`；`test_reports/f29/w1/wp3_channelA.json` | **未闭合** | 通道 A 全绿（六 token 0 命中 + frontmatter 合规 + 六对标物覆盖 + 源目录 SHA256 不变 + RED 侧判据可红）；**通道 B（注入迁移任务 → skill 被拉起 → 产出对账）= `当前不可判定`**（本轮禁真实模型 live 回合） |
| **FC6** | WP6 | `test_reports/f29/w1/wp6_gap_audit.md`（reload 覆盖面 / U0 现状 / 区段冲突）、`wp6_derived_assessment.md`（派生问题评估）、`wp6_channelA.json`（单测 5 例 + 回归 7 例）；实现 `modules/模块0_核适配层/u0_kernel_adapter.py:630-654` + `__init__.py` 导出 | **未闭合** | ① 缺口 **G-WP6-1**：`config.reload` 不失效 skill 缓存 ⇒「改 skill → 下一轮生效」不可达（需上级裁决 A/B/C/D）；② 通道 B（改 AGENTS.md/skill → 下一轮生效 + 会话连续性）= `当前不可判定`（禁 live 回合 + 禁触共享核/桥） |

**本轮新增可复算证据清单**：

- `test_reports/f29/w1/wp3_channelA.json`：token 命中 0；RED 侧源 skill 命中 6/6；frontmatter `name`/目录名一致、`description` 210 字符；六对标物覆盖 6/6；源目录 6 文件逐文件 SHA256 改前==改后。
- `test_reports/f29/w1/wp6_channelA.json`：`python test_u0_config_reload.py` = 5 tests OK（0.009s，含 RED 侧 `test_red_first_judge_can_fail`）；回归 `test_u0_kernel_reanchor.py` = 7 tests OK；改动文件改前/改后 SHA256 + 区段行号。
- `test_reports/f29/w1/wp6_gap_audit.md`：`config.reload` 覆盖面（handler `config.ts:34-41` / service `config.ts:641-645`）、AGENTS.md 每轮重读（`prompt.ts:1266-1272` / `instruction.ts:110-169`）、skill 缓存无失效入口（`skill/index.ts:259-317`）、U0 grep 零 reload、f28 WP2 / f36 lease 区段不重叠。
- `test_reports/f29/w1/wp6_derived_assessment.md`：单次加载理由、六类衍生风险、会话连续性影响、下一窗口 J1–J4 判据草案。

**检查点影响**：CP1（W1 收口）= 仍 `未闭合`（WP1 = `当前不可判定`〔见 tasks §六 v3〕；WP3/WP6 = `未闭合`）。**本轮不宣称 W1 收口，不宣称 f29 闭合。**

**流程缺口自登记**：`modules/模块0_核适配层/__init__.py` 改前 SHA256 未就地采集（纯追加两行；已按反推哈希登记于 `wp6_gap_audit.md §5`），补偿方式可复算。

---

## 十、W1 执行证据（2026-11-02 · WP6 双档批，append-only）

> 三值口径：`已闭合` / `未闭合` / `当前不可判定`。本批**不改核**、**不启 dev**、**不触共享核 4096 / 桥 8770**。
> 变更档：`.trae/documents/20261102_模块0_f29_WP6双档reload.md`；上游裁决：D2=A。

| 判据 | 工作包 | 独立证据（本轮） | 三值 | 未闭合原因 |
|---|---|---|---|---|
| **FC6a** | WP6 | 实现 `reload_config_light()`（`u0_kernel_adapter.py`，`POST /config/reload` 直通 + 清默认 model 缓存 + 不处置实例）；别名 `reload_config()` 保持兼容；`__init__.py` 导出。通道 A：`test_reports/f29/w1/wp6_two_tier_green.json`（4 例：路径/返回读回/无 dispose/错误+超时映射）、`wp6_two_tier_red.json`（反事实 3 例全抛 `AssertionError`） | **未闭合** | 通道 B（改 AGENTS/配置 → 同会话下一轮生效 + 会话连续性）= `当前不可判定`（本轮禁 live 回合 / 禁触共享核桥） |
| **FC6b** | WP6 | 实现 `reload_config_heavy()`（`POST /config/reload` → `POST /instance/dispose`）+ `list_skills()`（`GET /skill` 观测重建）；证据同上 GREEN 4 例（序列/顺序/处置后 skill 名单翻转/错误+超时）+ RED 3 例 | **未闭合** | 通道 B（改 skill → 处置 → 新会话 skill 新内容）= `当前不可判定`（同上）；真实核处置的会话连续性未实测 |

**可复算命令**：

```powershell
# 全量回归（含既有 5 例 + 两档 11 例）
python test_u0_config_reload.py
# 红先证两跑（cwd = modules/模块0_核适配层）
$env:F29_WP6_RED_FIRST='1'; python test_u0_config_reload.py --evidence "D:\eureka_agent\test_reports\f29\w1\wp6_two_tier_red.json"; Remove-Item Env:F29_WP6_RED_FIRST
python test_u0_config_reload.py --evidence "D:\eureka_agent\test_reports\f29\w1\wp6_two_tier_green.json"
# 既有回归
python test_u0_kernel_reanchor.py
```

**器械自检**：每例断言 `recorder.calls` 非空（观测动作确实发生）；RED 例以 `AssertionError` 反向证明判据可红。**mock 边界**：`httpx.MockTransport` 只证明 U0 对核端点的方法/路径/顺序/返回映射，不证明真实核运行期语义。

**检查点影响**：CP1（W1 收口）仍 `未闭合`（WP1 `当前不可判定` + WP3 `未闭合` + WP6 `未闭合`）；**本轮不宣称 W1 收口、不宣称 f29 闭合**。

**上轮缺口处置**：G-WP6-1 的「必须改核」结论经本批复核**不再成立**——核既有 `POST /instance/dispose` 可达成 skill 上下文重建（证据 `wp6_gap_audit.md §八`）；选项 A/B（改核）不再需要。

## 十一、W1 第二轮执行证据（2026-11-02 · WP1 通道 B / WP2 / WP5，append-only）

> 三值口径：`已闭合` / `未闭合` / `当前不可判定`。WP1 使用 dev-21；WP2/WP5 离线（未开 dev）。

| 判据 | 工作包 | 独立证据（本轮） | 三值 | 未闭合原因 |
|---|---|---|---|---|
| **FC1** | WP1 | 设置页 `#/settings/eureka` 挂载 `EurekaProbeButton`（`SettingsPage.tsx` eureka 菜单/路由区段 + `EurekaConfigSettings.tsx`）；八环 1–6、8 PASS；环 7 降级行为 PASS / EACCES 确认 `当前不可判定`；`test_reports/f29/w1/{wp1_channel_B_round2.md,ring1..ring8*.json,mdlt_summary.json,dev21_cleanup.json}` | **已闭合（通道 A+B）** | 无（环 7 EACCES 确认属观测通道限制，非产品红） |
| **FC2** | WP2 | `EurekaMigrationDialog.tsx`（六对标物多选、只读源、只回调不执行）+ `.eureka/config/migration.{schema,example}.json`；`wp2_channelA.json`（33/33）+ `wp2_dialog_test_{green,red}.json`（52/52 各） | **未闭合** | 通道 B（确认 → 拉起 `eureka-migration` → 对账）= `当前不可判定`（需 dev + 真实核新会话；本轮禁）；UI 未挂载 |
| **FC5** | WP5 | `.eureka/config/settings.{schema,example}.json` + `wp5_scenario_matrix.md`（24 格 / 0 空格 / 16 可运行 + 8 N/A）；`wp5_channelA.json`（53/53 + RED 53/53） | **未闭合** | 通道 B（24 格逐格实跑 + 开关不改代码可切 + 最小打搅）= `当前不可判定`（V2b 未冻结 + 禁 dev）；UI 接线留执行窗口 |

**task_id 回填**：WP1 = `ses_e63d31696ffe029uRiNbCiiywh`；WP2+WP5 = `ses_e63c24171ffeDaJqtmjzYkhax5`；WP6 = `ses_e63d303f3ffeOAIQ7prEFCi1cN`。

**器械自检**：WP1 八环逐环记录 CDP 连通 / owner 双栈去重 / DOM 命中数（>0）/ 18 条红先证两跑；WP2/WP5 每案记录 harness 非空断言与 RED 侧 `AssertionError`。

## 十二、W1 第三轮执行证据（2026-11-02 · WP5 24 格 / WP2 选择面 / WP6 双档通道 B，append-only）

> 三值口径：`已闭合` / `未闭合` / `当前不可判定`。本轮使用 dev-21（offset 21，已按 PID 清理）+ 共享核 4096（仅临时目录实例，未重启/未 dispose 工程目录）。
> 变更档：`.trae/documents/20261102_模块0_f29_WP5WP2通道B与f25余项.md`。
> 上游裁决：`20261102_模块0_S5W1第二批待裁说明.md` §10 **S4 = 24 格已批准**。

| 判据 | 工作包 | 独立证据（本轮） | 三值 | 说明 |
|---|---|---|---|---|
| **FC5** | WP5 | `test_reports/f29/w2/wp5_channelB_{01_08,13_20,09_12_21_24}.json`（16 可运行格 + 8 N/A 格，逐格 `checks` 全 true）；`wp5_redgreen_*.json`（红先证两跑）；`wp5_machinery_*.json`（器械自检）；`wp5_settings_channelA_{green,red}.json`（解析器 13 例 + 反事实 2 例） | **未闭合（通道 B 已绿）** | 24 格逐格实跑通过；**矩阵语义已由人类 S4 批准**；剩余缺口 = ① WP4 核侧真实 mask（FC4）未实现——加载清单目前只是 E6 决策投影；② V2b 中「迁移模型整体冻结」尚含 WP4 面 |
| **FC2** | WP2 | `test_reports/f29/w2/wp2_channelB.json`（对话框 6 项 / 取消 2 项 / 写 `migration.json` / 源指纹不变 / 无目标复制 / 红先证 8/8） | **未闭合** | 选择面 + selection 落盘 + 只读对账已绿；**迁移转换执行（`eureka-migration` 真实模型回合）= `当前不可判定`**（本轮未跑 agent 回合） |
| **FC6a** | WP6 | `test_reports/f29/w2/wp6_channelB.json` → `fc6a`（临时目录改 `opencode.json` → 轻 reload → `/config` 读回 v2；实例 `state` 不变）= PASS；`test_u0_reload_directory.py` 4/4 | **已闭合（通道 A+B）** | 通道 B 在临时目录实例上完成；工程目录未 dispose；真实模型「下一轮」未跑，以配置读回 + 实例未处置为判据 |
| **FC6b** | WP6 | 同上 `fc6b`（改 skill → 轻 reload 仍 v1〔缓存边界〕→ 重 reload → `/skill` 新 v2）= PASS | **已闭合（通道 A+B）** | dispose 仅作用于 `<temp>` 目录实例；共享核 4096 owner 前后一致 |

**WP5 逐格 token 方向断言（同内容夹具）**：

| 对比 | mask | compat | 结论 |
|---|---|---|---|
| 01 vs 03 | 224 | 735 | mask < compat ✅ |
| 04 vs 06 | 85 | 595 | mask < compat ✅ |
| 13 vs 15 | 224 | 735 | mask < compat ✅ |
| 16 vs 18 | 85 | 595 | mask < compat ✅ |

**诚实边界**：

1. `13–20` 的「迁移产物」由夹具在 init 后预置（等价于 WP2 迁移执行已完成）；本批只验证 **init 顺序 + 开关语义 + 清单/token**，迁移转换执行另案（WP2/WP3）。
2. 加载清单 = **E6 决策投影**（U0 `u0_eureka_settings.py`）；核侧真实屏蔽（WP4 / FC4）仍未实现，不得据此宣称 FC4 闭合。
3. 8 个 N/A 格以「UI 拒绝 + 零落盘 + 解析器回退默认」为准，未构造可运行的 mask 语义。

**器械自检**：每批 `wp5_machinery_*.json` 记录 CDP origin / 端口 owner（vite 5194、cdp 9354、api 23354、共享 4096/8770）/ DOM 命中（root input=1、apply button=1）/ 输入与 select 回读；WP6 记录 `GET /path?directory=<temp>` 200 + `directory` 匹配 + 共享面 owner 前后不变。

**检查点影响**：CP1（W1 收口）仍 `未闭合`——WP3 `未闭合`、WP2 `未闭合`、WP5 `未闭合`（V2b 未签）、WP1/FC6a/FC6b `已闭合`。**不宣称 W1 收口、不宣称 f29 闭合。**

## 十三、V2b 落锚与 WP4/FC4（2026-11-02 · append-only）

> 三值口径：`已闭合` / `未闭合` / `当前不可判定`。本轮**不开 dev、不触共享核 4096 / 桥 8770、不改核源码、不写启动侧**。
> 上游：人类 **S4** 已批准 24 格（`test_reports/f29/w1/wp5_scenario_matrix.md` §六）。
> 变更档：`.trae/documents/20261102_模块0_f29_WP4_mask.md`。

### 13.1 旧行原文（历史留痕，不删除）

`§三 检查点` CP4 原文行：

> | **CP4** **[V] V2b 迁移模型/场景穷举冻结** + W4 收口 | WP5 达判据 + 场景矩阵无空格 + 人类裁决 | 未闭合（[V] 双重闸门，主线程） |

`§一 闭合判据 → 工作包` FC5 原文行：

> | FC5 | WP5 | 场景矩阵运行证据 + V2b 记录 | 逐格跑场景矩阵（穷举，无空格）；核对 V2b 冻结记录 |

`§二 逐工作包闭合信号` WP5 原文行：

> | **WP5** | 场景矩阵逐格可运行且结果正确（无空格）+ 开关不改代码可切 + **V2b 冻结记录** → 已闭合 |

### 13.2 新口径（现行）

| 项 | 新口径 | 三值 |
|---|---|---|
| `[V] V2b` | **已批准（2026-11-02，人类 S4，24 格冻结）**；落锚 = `spec.md §十三` | **已闭合** |
| **CP4** | V2b 已批准；W4 收口取决于 **WP4 真实 mask** 与 **WP5 收口**（V2b 不再是阻塞项） | **未闭合** |
| **FC5** | 通道 A+B 已绿 / 24 格已冻结；**剩余缺口 = WP4（FC4）**，故仍 `未闭合`（不是因 V2b） | **未闭合** |

### 13.3 WP4 / FC4（本批）

| 判据 | 工作包 | 独立证据（本轮） | 三值 | 未闭合原因 |
|---|---|---|---|---|
| **FC4** | WP4 | `modules/模块0_核适配层/u0_eureka_mask.py`（`resolve_mask` / `build_mask_plan`）；`test_u0_eureka_mask.py`（GREEN 13 / RED 4）；`test_reports/f29/w2/wp4_channelA_green.json` / `wp4_channelA_red.json`；`__init__.py` 追加导出 | **未闭合** | **静态面达成**（三模式加载语义 + token 方向 + 跨字段拒绝 + enforcement 诚实边界）；**真实屏蔽未落地**：`mask`/`dual_projection` 的 `enforcement = requires_launch_env`，需启动侧注入 `OPENCODE_DISABLE_PROJECT_CONFIG=1`（+ 显式 eureka 配置） |

**复核命令**：

```powershell
# 通道 A GREEN / RED（cwd = modules/模块0_核适配层）
python test_u0_eureka_mask.py --evidence "D:\eureka_agent\test_reports\f29\w2\wp4_channelA_green.json"
$env:F29_WP4_RED_FIRST='1'; python test_u0_eureka_mask.py --evidence "D:\eureka_agent\test_reports\f29\w2\wp4_channelA_red.json"; Remove-Item Env:F29_WP4_RED_FIRST
# 回归
python test_u0_eureka_settings.py   # 15/15 OK
python test_u0_reload_directory.py  # 4/4 OK
python test_u0_config_reload.py     # 16 OK (skipped=3)
```

**诚实边界（必须随结论引用）**：

1. `u0_eureka_mask` 是**计划层**：不写文件、不设 env、不触核；`enforcement_applied` 恒 False。**不得据此宣称 FC4 闭合**。
2. `.trae` 不是核加载面（核只读 `.opencode` / 项目 `AGENTS.md` / `config.instructions`）；其 `masked` 标记为声明性 no-op。
3. `OPENCODE_DISABLE_PROJECT_CONFIG=1` 同时排除项目 `AGENTS.md`/`CLAUDE.md` 与项目 `.opencode` skills → 必须配套显式 eureka 配置（`kernel_config.suggested`），否则丢失根规则。
4. `mask.targets` 当前未被 `build_manifest` 消费（来源 = `migration.sources`）；计划已以 warning 明示，不伪称逐源屏蔽。
5. `dual_projection` 的 `EUREKA_MASK_MODE` / `EUREKA_MASK_SOURCES_READONLY` 是 eureka 侧标记，**核不识别**。

### 13.4 闸门包：真实屏蔽落地（启动侧，不在 f29 写面）

**结论**：`mask`/`dual_projection` 要真实生效，需在**核启动侧**注入 env/config。以下路径均不在 f29 写面（§4.2.1 未列名 / 任务书禁写），**本批不写**，返回上级裁决。

| # | 精确路径 | 现状 | 最小改法 | 原因 |
|---|---|---|---|---|
| A | `cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts` → `spawnKernel()` | `const kernelEnv = { ...process.env }` 后设置 `NO_PROXY` / `OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS`，再 `spawn(bin, ['serve', ...])` | 一行合并：`Object.assign(kernelEnv, plan.kernel_env)`；`kernelEnv.OPENCODE_CONFIG = plan.kernel_config.path`（或 `OPENCODE_CONFIG_CONTENT`） | 产品启动路径的 env 注入点；文件未列入 §4.2.1 D 组 |
| B | `modules/模块0_核适配层/kernel_guardian.py` → `sanitize_kernel_env(base_env, port, config_path, extra)` | 已支持 `extra` 透传 | 调用方传 `extra=plan["kernel_env"]`；`config_path` 指向 eureka 显式配置 | 虽在 `modules/模块0_核适配层/**`（可写），但属核启动侧；任务书明确"不得写" |
| C | `start_dev.py`（dev launcher，env 构建区 ~L556–L638） | 只注入 `EUREKA_*` 端口/路径 | 追加 `env['OPENCODE_DISABLE_PROJECT_CONFIG']='1'` + `env['OPENCODE_CONFIG']=<eureka config>` | dev 实例启动路径；工程根脚本不在 f29 写面 |
| D | `cherry-studio-v1.9/src/main/services/EurekaInstanceLauncher.ts` → `spawn(python, args, opts)` | 自迭代实例启动器 | 在 `opts.env` 合并 `plan.kernel_env` | 实例启动侧；文件未列入 §4.2.1 |

**选项（供上级/人类裁决）**：

- **A+C**：产品路径（Cherry）+ dev 路径（start_dev）同时注入——覆盖最全，需补列两文件写权。
- **B+C**：U0 guardian（已有 `extra` 参数，改动最小）+ dev 路径——不动 Cherry 主进程。
- **仅 C**：只覆盖 dev 机械活测，产品路径留待后续窗口——可在不扩写权的情况下推进 FC4 的通道 B 证据。

**未决期间三值**：WP4 = `未闭合`；FC4 = `未闭合`；CP3 = `未闭合`；CP4 = `未闭合`；f29 = `未闭合`。

## 十四、WP4 启动侧（B 方案）执行证据（2026-11-03 · append-only）

> 上游：S5 W1 第五轮任务书（WP4 启动侧只改 `kernel_guardian.py`；通道 B offset 21）。
> 变更档：`.trae/documents/20261103_模块0_f29_WP4启动侧.md`。
> spawn 链复核：`test_reports/f29/w2/wp4_spawn_chain.md`。

### 14.1 判据行

| 判据 | 工作包 | 独立证据（本轮） | 三值 | 未闭合原因 |
|---|---|---|---|---|
| **FC4** | WP4 | `kernel_guardian.resolve_mask_kernel_env` + `_spawn_and_bind(extra=...)`；`test_u0_kernel_guardian.py`（新增 6 正 + 5 反，全量 43 passed）；`wp4_startup_green.json` / `wp4_startup_red.json`；`wp4_channelB.json`（22/22 红先证 PASS）；`wp4_channelB_notes.md` | **未闭合** | 启动侧已实现且通道 A 绿；通道 B 计划/清单/token/UI 读取已绿；**env 真实生效 `当前不可判定`**——本轮 4096 由**旧 guardian（2026-11-01 加载）** spawn（`spawn` 事件无 `maskEnvKeys`），需下一次核 spawn（且工程根 settings 合法）方可判 |

### 14.2 边界与事故登记

1. **唯一普通核 spawn 路径 = guardian**；`start_dev.py` 只探测/attach；cherry 非 SI attach-only（`OpenCodeKernelManager.ts:631-632/742-746`）；SI 不归 guardian，本轮不改。
2. **共享核资源事故（R1）**：两套 dev 并存致 avail 2927MB；旧核 34132 死亡；guardian 连续 5 次 `spawn_gate_denied`（avail < 6144）；本支线精确终止 dev-21 后 guardian 于 00:56:16 自动恢复（新核 32628）。**非本支线 kill/restart**；8770/23333 owner 前后一致。详见 `wp4_channelB_notes.md` §二。
3. **诚实边界**：不得以「计划层绿」宣称「核侧屏蔽已生效」；不得宣称 FC4/WP4 闭合。

### 14.3 复核命令

```powershell
# cwd = modules/模块0_核适配层
python -m pytest test_u0_kernel_guardian.py -q                       # 43 passed
python test_u0_kernel_guardian.py --evidence <green.json>            # 6/6
$env:F29_WP4_STARTUP_RED_FIRST='1'; python test_u0_kernel_guardian.py --evidence <red.json>; Remove-Item Env:F29_WP4_STARTUP_RED_FIRST  # 5/5
python test_u0_eureka_mask.py                                        # 17/17
python test_u0_eureka_settings.py                                    # 15/15
```

### 14.4 闸门包：env 真实生效（下一窗口）

| # | 事项 | 精确路径/证据 | 选项 |
|---|---|---|---|
| 1 | 写工程根 settings（mask/dual，合法组合） | `<root>/.eureka/config/settings.json`（本轮禁写；当前不存在） | A：获人类授权后写入；B：继续用临时根只验计划层 |
| 2 | 重启 guardian（使新代码生效） | 现 guardian `pid=8348`（2026-11-01 启动）→ 需替换为加载新 `kernel_guardian.py` 的进程 | A：协同窗口内人类批准重启 guardian（影响全支线，需通告）；B：等待下一次自然重启窗口 |
| 3 | 核侧验证 | `GET http://127.0.0.1:4096/config` 读 `instructions`；对照切回 compat 再重启 | 判据已写入 `wp4_spawn_chain.md` §四 |

**未决期间三值**：WP4 = `未闭合`；FC4 = `未闭合`；CP3 = `未闭合`；CP4 = `未闭合`；f29 = `未闭合`。

## 十五、W2 WP2 真实迁移复跑（2026-11-03 · offset 22，append-only）

> 三值：`已闭合` / `未闭合` / `当前不可判定`。共享核 4096 本轮发生第二次自愈（32628 -> 40016），执行者未重启/未替换共享面。

| 判据 | 工作包 | 独立证据（本轮） | 三值 | 未闭合原因 |
|---|---|---|---|---|
| **FC2** | WP2 | `wp2_real_migration_run_20261103T011950.json`（case-1：37/38，仅 IN-02 红）；`wp2_real_migration_run_20261103T012257.json`（case-2：38/38 PASS）；`wp2_real_migration_run_20261103T013125.json`（case-3：38/38 PASS）；`wp2_wait_redgreen_{red,green}.json`；`wp2_real_migration_redfirst.json` | **未闭合** | case-1 IN-02：`eureka-migration` skill 工具报 not found（间歇性；case-2 同 kernel 下 completed）→ 「skill 拉起」证据不稳定；其余 37 条通过 |

**逐案结果**：

- case-1（默认无令牌）：FAIL(IN-02)；六行对账 = rules 只读对照 / skills 已迁移 / agents 只读对照 / specs 阻塞 / config 阻塞 / documents 阻塞；fixture V4、真实 `.trae`/`.opencode`/`.eureka` 六子集指纹均不变。
- case-2（--token）：PASS(38/38)；specs/config/documents 按令牌迁移，rules/agents 只读对照。
- case-3（--expect-failure refuse）：PASS(38/38)；整体拒绝 + 六项 `new_files=0`（FP-01）。

**器械修正（D-WP2-1~5，均已修 + 红先证）**：完成判据改为「最后 assistant step 终止（completed 且 finish!=tool-calls）+ 无 running 工具 + 对账文件（mtime>=注入）或拒绝标记」；对账报告改落 `.eureka/migration-reconcile.json`；IN-02 要求 skill `completed`；会话定位 + 每案新建会话；拒绝用例独立提示词。

**共享面事故（第二次）**：核 32628（gen3）probe_miss 01:25:21/28/36 -> guardian respawn 01:25:39 -> pid 40016（gen4）01:25:44；bridge 01:25:40 重锚失败后随新核恢复 up。case-3 第一次尝试因此 timeout（`当前不可判定`）。执行者未重启任何共享面。证据 = `wp2_shared_kernel_outage_2.json`。

**检查点影响**：FC2 仍 `未闭合`；f29 仍 `未闭合`。

## 十六、WP4 受控重启双证 + IN-02 修复 + WP2 case-1 复跑（2026-11-03，append-only）

> 共享面受控重启（协同通告 `.trae/documents/20261103_模块0_guardian重启协同通告.md`）；桥 8770（owner 39560）未重启；人类 Cherry 23333（owner 38440）未触碰。

| 判据 | 工作包 | 独立证据（本轮） | 三值 | 说明 |
|---|---|---|---|---|
| **FC4** | WP4 | `test_reports/f29/w2/wp4_guardian_restart_verify.json`（5 次受控 spawn：mask / dual_projection / compat / invalid / restore）；`kernel_standalone_events.log` 的 `spawn.maskEnvKeys`；`GET :4096/config` 读回 | **未闭合** | **mask**：spawn `[OPENCODE_DISABLE_PROJECT_CONFIG]`，`instructions=null`；**dual**：spawn `[OPENCODE_DISABLE_PROJECT_CONFIG, EUREKA_MASK_MODE, EUREKA_MASK_SOURCES_READONLY]`，`instructions=null`；**compat**：spawn `[]`，`instructions=[".opencode/rules/*.md"]`；**invalid**：`mask_invalid_fail_closed` + spawn `[OPENCODE_DISABLE_PROJECT_CONFIG]`；**restore**：删除 settings 后 spawn `[]`，instructions 恢复。剩余缺口 = dual 的「源只读投影」消费侧未实现（markers 无消费者） |
| **FC2** | WP2 | `test_reports/f29/w2/wp2_case1_rerun_20261103.json`、`wp2_case1_rerun_cleanup_20261103.json` | **未闭合** | case-1 复跑被**资源门**中止（avail 9246 → 7108 → 6622 → **5579** < 6144），按纪律停手；回合未开始、无 38 条求值 → `当前不可判定`（非产品红/器械假红） |

**IN-02 根因与修复（已验）**：

- 根因：核 skill 发现面 = `.opencode` / `.claude` / `.agents` / `config.skills.paths`；**`.eureka/skills` 不在默认发现面**（`skill/index.ts` `discoverSkills`）。重启前 `GET :4096/skill` = 33 条，无 `eureka-migration`。
- 修复（不改核）：新增 `.eureka/config/opencode.eureka.json`（`{"skills":{"paths":[".eureka/skills"]}}`）+ guardian 注入 `OPENCODE_CONFIG`（`resolve_eureka_config_env`，全部模式叠加）。
- 验证：重启后 `GET :4096/skill` = **52 条，含 `eureka-migration`**；`instructions` 在 compat/restore 下仍为 `.opencode/rules/*.md`（叠加非替换）。
- 边界：WP2 真实回合尚未复跑（资源门），故 FC2 仍 `未闭合`。

**共享面记录**：guardian 8348（旧码）→ 12420（新码）；核 40016 → ... → **36228**（受控重启，generation 1）；桥 8770 39560 前后不变；avail 起 9246 / 最低 5579 / 收尾 9034。

## 十七、WP4 dual 投影消费侧（FC4 · 2026-11-03，append-only）

> 变更档：`.trae/documents/20261103_模块0_f29_WP4dual消费侧.md`。执行者：f29 WP4 消费侧（GL-S5-W1-PLAN 委派）。**不改核**、不开 dev、不触核/桥/guardian。

| 判据 | 工作包 | 独立证据（本轮） | 三值 | 说明 |
|---|---|---|---|---|
| **FC4** | WP4 | `test_reports/f29/w2/wp4_dual_channelA_green.json`（8 passed）/ `wp4_dual_channelA_red.json`（4 passed 反事实）；`test_u0_eureka_settings.py` 全量 27 passed；`test_u0_eureka_mask.py` 17 passed；`test_u0_kernel_guardian.py` 45 passed；核侧 dual spawn 见 `wp4_guardian_restart_verify.json` | **已闭合（eureka 侧消费 + 核侧 spawn 双证）** | `u0_eureka_settings.apply_env_markers`：dual + markers → 源条目 `read_only/projection=True`、`included=False`、投影单独计 token（171 < compat 256）；mask/compat 无 marker → 原行为不变；marker 与 `mask.mode` 不一致 → fail-closed（`env_mismatch=True`）。**诚实边界**：只读投影为 manifest 层呈现语义，核侧排除源配置由 `OPENCODE_DISABLE_PROJECT_CONFIG=1` 保证，未改核 |

**命令（cwd = `modules/模块0_核适配层`）**：

```powershell
$env:PYTHONIOENCODING='utf-8'
python test_u0_eureka_settings.py --suite env --evidence "D:\eureka_agent\test_reports\f29\w2\wp4_dual_channelA_green.json"
$env:F29_WP4_DUAL_RED_FIRST='1'; python test_u0_eureka_settings.py --suite env --evidence "D:\eureka_agent\test_reports\f29\w2\wp4_dual_channelA_red.json"; Remove-Item Env:F29_WP4_DUAL_RED_FIRST
python test_u0_eureka_settings.py          # 27 passed
python test_u0_eureka_mask.py              # 17 passed
python -m pytest test_u0_kernel_guardian.py -q   # 45 passed
```

**三值（本轮）**：WP4 / FC4 = `已闭合（eureka 侧消费 + 核侧 spawn 双证）`；CP3（W3 收口）= `未闭合`（WP9 未启动）；CP4（W4 收口）= `未闭合`（取决于 WP5 收口）；f29 = `未闭合`（不越级宣称）。

**残余风险（D-WP4-1，登记）**：marker（`EUREKA_MASK_MODE` / `EUREKA_MASK_SOURCES_READONLY`）当前仅注入**核子进程**；eureka 侧进程（bridge / renderer 设置页）若未拿到同组 marker，`resolve()` 对 dual 会走 `mismatch_fail_closed`（按 mask 呈现）。本轮消费侧语义已在 manifest 层与核侧双证成立；**eureka 侧 marker 传播**属部署接线，未在本轮范围内，不得据此误读为「dual 在 UI 已可显示只读投影」。

## 十八、WP2 三案复跑（IN-02 修复后 · 2026-11-03，append-only）

> offset 22；IN-02 修复已生效（`/skill` 52 条含 `eureka-migration`）；资源门：起 dev 前 7845 → 轮询至 10879.9MB（≥10000）后出手；运行中最低 7041MB（未触 6144）。共享核/桥未重启。

| 判据 | 工作包 | 独立证据（本轮） | 三值 | 说明 |
|---|---|---|---|---|
| **FC2** | WP2 | `wp2_real_migration_run_20261103T031806.json`（case-1 **38/38 PASS**）；`...T031452.json`（case-3 **38/38 PASS**）；`...T032604.json`（case-2 **36/38 FAIL**）；`wp2_w2b_preflight.json`、`wp2_w2b_resource_gate_timeline.json`、`wp2_w2b_concurrent_writes.json` | **未闭合** | case-2 RC-07 行为面红：agent 在 specs 目标额外生成 `topology.md`/`checklist.md`、config 合并产出 `settings.json`，且未给机读 `extra_attributed`；RC-09 为**并发器械假红**（他路写 `.trae/specs|documents`；绿窗口零写入） |
| **FC5** | WP5 | 24 格 + V2b 记录 + WP4/FC4 双证（§十六/§十七） | **已闭合** | 最后缺口（WP4 核侧 mask/消费侧）已补；CP4 检查点收口待复核 |

**三案逐案**：

- case-1（默认）：**PASS 38/38**，会话 `ses_e624fa111ffevEymRlkKnT3dww`，156.6s；六行 = rules 只读对照 / skills 已迁移(4) / agents 只读对照 / specs 阻塞 / config 阻塞 / documents 阻塞；**IN-02 skill 拉起 `completed`**；指纹全等。
- case-2（`--token`）：**FAIL 36/38**（`ses_e62480095ffekouV3wYmYsmWn6`，134.7s）；`v3.unattributed` = `specs/{trae,opencode}-spec/{topology,checklist}.md` + `config/settings.json`；RC-09 = 并发写入（03:24 模块12、03:25:37 f27）。
- case-3（`--expect-failure refuse`）：**PASS 38/38**（`ses_e6250c73fffe1UOmW8rgtP3VNv`，37.3s）；整体拒绝 + 六项 `new_files=0`。

**器械/行为缺陷登记**：D-WP2-6（冷启动 store 未水合 → PF-05/07 假红）、D-WP2-7（RC-09 摘 `.trae` 全树 → 并发假红；建议收窄到 `.trae/{rules,skills,agents}` + `.opencode`）、D-WP2-8（每案强制 `--reset`）、**D-WP2-9（行为面，待裁）**：agent 额外骨架 + 未给机读 `extra_attributed`（2/3 复现）。

**检查点影响**：FC2 仍 `未闭合`（case-2 待 D-WP2-7/9 处置后静默窗口复跑）；FC5 `已闭合`；CP4 收口待复核；f29 仍 `未闭合`。

## 十九、D-WP4-1 marker 缺失时 settings 推导（2026-11-03，append-only）

> 变更档：`.trae/documents/20261103_模块0_f29_DWP41.md`。执行者：f29 D-WP4-1（GL-S5-W1-PLAN 委派）。**不改核**、不开 dev、不触核/桥/guardian。人类裁决：在模块0内解，不依赖 env 传播。

| 判据 | 工作包 | 独立证据（本轮） | 三值 | 说明 |
|---|---|---|---|---|
| **D-WP4-1** | WP4 | `test_reports/f29/w2/wp4_marker_fallback_green.json`（5 passed）/ `wp4_marker_fallback_red.json`（5 passed 反事实）；`test_u0_eureka_settings.py` 全量 37 passed；`test_u0_eureka_mask.py` 17 passed；`test_u0_kernel_guardian.py` 45 passed | **已闭合** | env 无任何 marker 且 `mask.mode=dual_projection` → 由 settings 推导只读投影（`read_only/projection=True`、`included=False`、`projection_token_estimate>0`、`env_mismatch=False`、`markers.source=settings`），**不 fail-closed**；无 marker + mask → masked；无 marker + compat → included；有 marker + 一致 → 现行为（`markers.source=env`）；有 marker + 不一致 → 仍 fail-closed |

**命令（cwd = `modules/模块0_核适配层`）**：

```powershell
$env:PYTHONIOENCODING='utf-8'
python test_u0_eureka_settings.py --suite fallback --evidence "D:\eureka_agent\test_reports\f29\w2\wp4_marker_fallback_green.json"
$env:F29_WP4_FALLBACK_RED_FIRST='1'; python test_u0_eureka_settings.py --suite fallback --evidence "D:\eureka_agent\test_reports\f29\w2\wp4_marker_fallback_red.json"; Remove-Item Env:F29_WP4_FALLBACK_RED_FIRST
python test_u0_eureka_settings.py          # 37 passed
python test_u0_eureka_mask.py              # 17 passed
python -m pytest test_u0_kernel_guardian.py -q   # 45 passed
```

**三值（本轮）**：D-WP4-1 = `已闭合`；FC4 / FC5 不回归（保持 `已闭合`）；CP3 / CP4 = `未闭合`；f29 = `未闭合`（不越级宣称）。

**边界**：`markers.source` 只描述语义来源（env / settings）；核侧排除源配置仍由 `OPENCODE_DISABLE_PROJECT_CONFIG=1` 保证，本轮未改核。

## 二十、D-WP2-9 产品红修复 + 器械 D-WP2-6/7/8（2026-11-03，append-only）

> 人类严格口径：迁移 skill 只能处理被选 pair；未选择不得补写 `topology/checklist/settings.json`；确需补写必须机读 `extra_attributed` 且授权。资源门 BLOCKED（未起 dev）。

| 项 | 证据（本轮） | 三值 | 说明 |
|---|---|---|---|
| **D-WP2-9（产品红修复）** | `.eureka/skills/eureka-migration/SKILL.md` B8「选择面即写面」；`references/对标物映射.md`（specs 禁合成四锚 / config 禁合并 / documents 禁补未选）；`references/批量迁移校验.md`（`files.extra_attributed` 机读契约）；`wp2_extra_attributed_red.json` 4/4 / `..._green.json` 2/2 | **修复面已闭合** | 未登记/无授权/未选 pair 额外件均判红；登记+授权判绿 |
| **D-WP2-6** | preflight 等待 providers + activeAgentId（≤60s）；PF-07 下移判据；`wp2_instrument_{red,green}.json` 3/3 | 已闭合 | 冷启动假红消除 |
| **D-WP2-7** | RC-09 收窄 `.trae/{rules,skills,agents}` + `.opencode`；`.trae/specs|documents` 显式排除 | 已闭合 | 并发假红消除 |
| **D-WP2-8** | `execute()` 恒 `prepare_fixture`；`meta.reset={applied,mode}` | 已闭合 | 脏夹具残留消除 |
| **FC2** | `wp2_real_migration_redfirst.json` 38/38；`wp2_w2c_resource_gate.json`（BLOCKED） | **未闭合** | 三案端到端复跑因资源门（峰值 9688 < 10000）未执行；不得以离线红绿替代收口 |

**回归（离线）**：`--red-first` 38/38；`--wait-redgreen` RED 7/7 + GREEN 3/3；`--instrument-selftest` RED 3/3 + GREEN 3/3；`wp2_extra_attributed` RED 4/4 + GREEN 2/2。

**资源门**：起前 9076.7 → 300s 峰值 9688.4（<10000）→ 不出手；未起 dev；三口空闲；共享核 4096 36228 / 桥 8770 39560 / 23333 38440 未变。

**检查点影响**：FC2 仍 `未闭合`（待 ≥10000MB 窗口复跑 case-2）；f29 仍 `未闭合`。

## 二十一、CP4 复核材料索引（2026-11-03 · append-only）

> 三值口径：`已闭合` / `未闭合` / `当前不可判定`。本轮**不开 dev、不触共享核 4096 / 桥 8770 / guardian、不触 offset 22（他用）、不做真实模型回合、不拉 GN-004**。
> 变更档：`.trae/documents/20261103_模块0_CP4材料与V4缺项.md`。

### 21.1 材料落点

| 材料 | 路径 | 内容 |
|---|---|---|
| **CP4 复核包（供 GN-004）** | `test_reports/f29/cp4_review_package.md` | §一 判据与证据索引（含 FC5 12 项 + WP4 7 项 sha256）／§二 三值／§三 残余／§四 GN-004 检查清单（应读 12 文件 + A1–A12 断言 + 复算命令 + 8 条阻断/警示点） |

### 21.2 索引摘要（本文件内的对应锚点）

| CP4 要素 | 本文件锚点 |
|---|---|
| CP4 定义与检查点行 | §三（原文行保留在 §13.1） |
| V2b 落锚 | `spec.md §十三`；本节 §13.2 |
| FC5 判据与映射 | §一 FC5 行；§二 WP5 行 |
| 24 格矩阵与通道 B | `test_reports/f29/w1/wp5_scenario_matrix.md`；§十二 |
| WP4 启动侧 spawn 双证 | §十六；`test_reports/f29/w2/wp4_guardian_restart_verify.json` |
| WP4 dual 消费侧 | §十七；`wp4_dual_channelA_{green,red}.json` |
| D-WP4-1（marker 缺失推导） | §十九；`wp4_marker_fallback_{green,red}.json` |
| FC5 = `已闭合` | §十八 |

### 21.3 三值（本轮复核后，严格口径）

| 项 | 三值 | 说明 |
|---|---|---|
| `[V] V2b` | **`已闭合`** | 人类 S4 批准 + 24 格冻结（`spec.md §十三`） |
| **FC5** | **`已闭合`** | 24 格 + V2b + WP4/FC4 双证（§十八） |
| **WP4 / FC4** | **`已闭合`** | 核侧 spawn 五态 + eureka 侧消费（§十七/§十九） |
| **WP5** | **`已闭合`** | 逐格可运行、0 空格、开关不改代码可切（§十八） |
| **CP4** | **`未闭合`** | **仍待 GN-004 独立审查 + 人类裁决收口**；不得因上四项已闭合而自动闭合 |

### 21.4 残余与边界（本包口径）

1. D-WP4-1 = `已闭合`；dual marker 传播 = 已由 settings 推导解决 → **不构成本 CP4 缺口**。
2. **WP2 case-2（RC-07 行为面红）与本 CP4 无关**——属 CP2 / FC2 线，不并入。
3. **WP9 未启动** → **CP3 保持 `未闭合`**；不阻塞 CP4 的证据面，但阻塞 f29 整体 CP6。
4. `.trae` 屏蔽声明性 no-op / `mask.targets` 未被 manifest 消费 / 只读投影为 manifest 层语义 —— 均为已登记诚实边界，不构成 FC5 缺口。

### 21.5 取证纪律自查

- 未起 dev；offset 22 三口（5195/9355/23355）**空闲未占**；共享核 4096 owner **36228**、桥 8770 owner **39560**、人类 23333 owner **38440**，均未变。
- 未做真实模型回合；未拉 GN-004；未写 `public/` / `.trae/rules/` / `AGENTS.md` / `.eureka/**` 规则面。
- **本轮不宣称 CP4 闭合、不宣称 W4 收口、不宣称 f29 闭合。**

**回退点**：删除本节 + `test_reports/f29/cp4_review_package.md` + `note.md §二十` + 变更档；既有 §十二/§十三/§十六~§二十 证据段不动。

## 二十二、WP2 三案复跑 D 批（资源门 BLOCKED · 2026-11-03，append-only）

| 项 | 证据（本轮） | 三值 | 说明 |
|---|---|---|---|
| **FC2** | `test_reports/f29/w2/wp2_w2d_resource_gate.json`（13 采样点）；`wp2_real_migration_status.json#round_d_gate_20261103`；`wp2_round_d_anchor_update_draft.md` | **未闭合** | 资源门：起 7806 / 复核 8280.3 → 180s 峰值 **9973.0**（<10000）→ 按纪律不出手；三案 0/3 执行 |

**只读预检（未起 dev）**：桥 8770 200 / 核 4096 200（owner 36228）/ `GET :4096/skill` **52 条含 `eureka-migration`**；无其它 offset dev；人类 23333 owner 38440 未触。

**失败归因**：`BLOCKED`（资源事实，非产品红/器械假红）。**case-2 三分判：本轮无 verdict**。

**现场**：5195/9355/23355 空闲；共享面 owner 前后一致；avail 前 7806 → 后 9312.4MB。

**检查点影响**：FC2 仍 `未闭合`；f29 仍 `未闭合`。

## 二十三、WP2 三案复跑全绿 + CP4 GN-004（2026-11-03，append-only）

> 证据目录：`test_reports/f29/w2/case2_rerun_20261103/`（README / 原始 JSON / 控制台与 dev 日志 / `machinery_selfcheck_20261103.json` / `venue_attach_diagnosis_20261103.json`）。dev-22（offset 22）已按 PID 28628 清理；共享核 4096=30864 / 桥 8770=25880 / 人类 23333=3620 前后一致。

| 判据 | 证据（本轮） | 三值 | 说明 |
|---|---|---|---|
| **FC2** | `case2_rerun_20261103/wp2_real_migration_run_20261103T065844.json`（case-1 **38/38**）/ `…T065525.json`（case-2 **38/38**）/ `…T065923.json`（case-3 **38/38**，refused）；`machinery_selfcheck_20261103.json`；`wp2_real_migration_redfirst.json`；`wp2_extra_attributed_{red,green}.json`；`wp2_instrument_{red,green}.json` | **已闭合（判据证据）** | 三案真实回合全绿；case-2 `v3.extra_all_attributed=true`（B8 生效，无未登记额外骨架）；三案器械自检 `observation_actions_happened=true`；红先证 38/38 + B8 4/4 + 器械 3/3。**CP2 收口仍待 GN-004 + 人类（不在本行）** |
| **CP4** | `test_reports/f29/cp4_gn004_result.md`（GN-004 `ses_e6181a8f5ffetEfXBQ87oCp3Ox`） | **未闭合** | A1–A12 全通过；阻断 B-1（WP5→WP2 严格依赖口径未决）+ B-2（人类收口未发生）；警示 W-1~W-5；观察 O-1/O-2 |

**三案要点**：
- case-1：skills 4 件；specs/config/documents 缺令牌 → 阻塞零落盘；38/38。
- case-2（`--token`）：specs 仅 `spec.md/tasks.md`（4 件）、config 仅两源 settings（2 件）、documents 2 件；**未**生成 `topology.md/checklist.md/settings.json`；`unregistered/unauthorized/unselected_writes` 全空；38/38。
- case-3：`refusal_judged=true` + 六项 `new_files=0`；38/38。

**部署前置（venue，非产品红/器械假红）**：前两轮 `当前不可判定` —— ①活动 agent 未切 eureka；②Cherry `proxyMode=system` 使主进程 undici dispatcher 代理 127.0.0.1:4096（bypass `127.*` 未命中）→ `kernel.ensureReady()` 报「lease 不可解析」；对当前实例运行时 `setProxy('', undefined)` 后 attach 成功，测后恢复 `system`。harness 在 PF-07/MC-05 不成立时返回 `当前不可判定`，未假绿。

**检查点影响**：FC2 证据面成立；CP2 收口待审；**CP4 保持 `未闭合`**；f29 仍 `未闭合`（CP3 WP9 未启动 / CP4 未收口）。**不得宣称 CP4/W4/f29 闭合**。

**回退点**：删除本节 + `case2_rerun_20261103/` + `cp4_gn004_result.md`；既有 §十二/§十三/§十六~§二十二 不动。

## 二十四、WP2/FC2 CP2 独立审查（GN-004 CAUTION-PASS · 2026-11-03，append-only）

> 送审包：`test_reports/f29/cp2_review_package.md`（追加勘误前 sha256 `c58bf1741b7cb3c5a2541a6243a2d93a7153077f9ee49202caaa46429bd76a46` / 19517B；追加 O-1/O-2 勘误后 `f5b84e20c47de135e768986e30f9cf49f2a34235e6269f1851baa15f0523533b` / 21220B）。GN-004 实拉 `subagent_type='GN-004'`，`task_id = ses_e60bc958bffeXHD54vBV8BnTy5`；全文 `test_reports/f29/cp2_gn004_result.md`。

| 判据 | 证据（本轮） | 三值 | 说明 |
|---|---|---|---|
| **FC2** | `case2_rerun_20261103/wp2_real_migration_run_20261103T065844.json`（case-1 **38/38**）/ `…T065525.json`（case-2 **38/38**）/ `…T065923.json`（case-3 **38/38**，refused）；`machinery_selfcheck_20261103.json`；`wp2_real_migration_redfirst.json`；`wp2_extra_attributed_{red,green}.json`；`wp2_instrument_{red,green}.json`；`wp2_wait_redgreen_{red,green}.json` | **`已闭合`（建议，待人类签收）** | GN-004 A1–A12 全通过；三案真实回合全绿；case-2 B8 生效（`extra_all_attributed=true`、无未登记额外骨架）；红先证 38/38 + B8 4/4 + 器械 3/3；器械自检 `observation_actions_happened=true` |
| **CP2（W2 收口）** | `tasks.md §四` WP7/WP8 = `未开始` | **`未闭合`** | CP2 判据 = WP2/WP7/WP8；本轮只裁 WP2/FC2，不越级收口 |
| **CP4** | `cp4_gn004_result.md` | **`未闭合`** | B-1 的 WP2 前置可随 WP2/FC2 签收消除；B-2 + W-1~W-5 / O-1/O-2 仍待人类 |

**GN-004 结论等级**：CAUTION-PASS，无阻断项。

**警示/观察（须随结论引用）**：

- **W-1**：RC-09 指纹对 `.trae/specs/**`、`.trae/documents/**` 显式排除 → 迁移回合若越界写真实 `.trae/specs|documents` 不被指纹捕获；建议补「工具调用写目标 ⊆ fixture root」路径审计，或显式接受（人类 H-4）。
- **W-2**：note §20.2 / §21.2 口径过期 → 本批 note §22 追加三段交接更正。
- **W-3**：FC2 实证载体 = `test_reports/f29/w2/fixture/root`；真实工程 `.eureka` 未迁移（`eureka_equal=true` 即证未写）；若人类要求真实工程迁移为终局证据，本条升阻断并补跑。
- **O-1**：`v4.equal` 是**夹具层**指纹，真实工程相等由 `real.source_equal` 承载；已在送审包 §十一 勘误。
- **O-2**：`tasks.md §四` WP2 行「更正」实为追加更正；本批 v18 已实际更新行内状态。
- O-3~O-6：elapsed 口径差 / 红先证文件无法区分重跑与复制 / last 指针覆盖 / 代理恢复无独立读回 —— 登记，无实质影响。

**人类签收点（GN-004 不代替）**：H-1 WP2/FC2 签收（A 批准 / B 补 W-1 审计 / C 暂不签）；H-2 CP2 处置（A 保持未闭合先推 WP7/WP8 / B 拆 WP2/FC2 子收口 / C 暂不处置）；H-3 CP4 B-1（A 随签收消除 / B 维持 / C 暂不处置）；H-4 W-1 边界（接受 / 补审计）；H-5 锚点更正（本批统一追加 / 另起批）。

**检查点影响**：WP2/FC2 证据面成立并过 GN-004；**CP2 保持 `未闭合`**（WP7/WP8 未启动 + 人类未签）；CP4 保持 `未闭合`；f29 仍 `未闭合`。**不得宣称 CP2/CP4/f29 闭合。**

**回退点**：删除本节 + `cp2_review_package.md` + `cp2_gn004_result.md` + note §22 + tasks v18 + 变更档；既有 §十二/§十三/§十六~§二十三 不动。

**人类签收（2026-11-03，会话内）**：H-1 = **A 批准 WP2/FC2 `已闭合`**；H-2 = **A CP2 保持 `未闭合`，后续批次推 WP7/WP8**。签收不改变 CP2/CP4/f29 三值；CP4 的 B-1 前置自此消除。

## 二十五、CP4 收口准备（B-1 消除 + W 项处置 + GN-004 复核 · 2026-11-03，append-only）

> 送审包：`test_reports/f29/cp4_final_package.md`（旧包 `cp4_review_package.md` bytes/sha256 原样保留，不覆写）。
> 变更档：`.trae/documents/20261103_模块0_f29_CP4收口准备.md`。签收材料：`test_reports/f29/cp4_signoff_sheet.md`。
> 本轮**不起 dev、不碰共享核 4096 / 桥 8770 / guardian、不改 `public/` / cherry / 核源码、未 git 提交**。

### 25.1 B-1 消除

| 环 | 证据 | 结论 |
|---|---|---|
| CP2 GN-004 | `cp2_gn004_result.md`（`task_id = ses_e60bc958bffeXHD54vBV8BnTy5`） | A1–A12 全通过；CAUTION-PASS；无阻断 |
| 人类签收 | 本文件 §二十四 末行 / `note.md §二十二` 末行（H-1=A；**H-3=A 为对齐 `cp2_gn004_result.md §5` 的推论标注**） | **WP2/FC2 = `已闭合`（人类 2026-11-03 批准）** |
| WP4 前置 | §十七 / §十九 | WP4 / FC4 = `已闭合` |
| 依赖边 | `tasks.md §五` `{WP2,WP4} → WP5` | 两前置均 `已闭合` → **边事实满足，不重划、不回退** |

**结论**：`cp4_gn004_result.md §3` 的 **B-1 已消除**（非重划、非回退；人类 H-3=A）。**精确口径**：WP5 证据 asOf（11-02 23:00–23:01）早于 WP2 闭合（11-03 10:36–10:39）→ 属**事后接受**，非时序自然满足；H-3=A 为对齐 `cp2_gn004_result.md §5` 的**推论标注**（O-3）。

### 25.2 W 项处置

| # | 处置 | 落点 |
|---|---|---|
| **W-1** | **已更正**（WP2/WP4/WP5 状态 + `actual agent id`/缺失说明 + 第二落点；只改台账不改证据） | `tasks.md §四` 三行 + `v19` |
| **W-2** | **已登记边界**：24 格通道 B = manifest/resolver 层 + 夹具，非真实 masked kernel 逐格端到端 | `cp4_final_package.md §四` |
| **W-3** | **已登记边界**：guardian 只读工程根 `settings.json`，无全局层回退；global 格（04-06/16-18）核启动侧 mask 无对应实现 | 同上 |
| **W-4** | **已登记边界（未补五态读回）**：五态证据 02:14–02:15 早于 `opencode.eureka.json`（02:17:10），`maskEnvKeys` 不含 `OPENCODE_CONFIG`；不据此宣称「当前 guardian 行为」全量覆盖 | 同上 |
| **W-5** | **已更正**：旧包 21:40 为预填时点；`cp4_final_package.md` 改 **mtime 口径**（起草 21:18:09 / 定稿以 mtime 为准，无未来时点）；旧变更档 frontmatter → `已完成` | 同上 + 旧变更档 |
| **O-1/O-2** | **已登记**：确定性采样致 sha 相同（非复制）；compat `maskEnvKeys` 实为 `[]` | 同上 |

### 25.3 三值（本轮）

| 项 | 三值 | 说明 |
|---|---|---|
| `[V] V2b` / FC5 / WP4 / FC4 / WP5 | **`已闭合`** | 不因本批变化 |
| WP2 / FC2 | **`已闭合`** | 人类 2026-11-03 签收（§二十四） |
| CP2 / CP3 | **`未闭合`** | WP7/WP8 未开始；WP9 未启动 |
| **CP4** | **`未闭合`** | **唯一阻断 = B-2（人类收口裁决未发生）** |
| f29 | **`未闭合`** | 不越级宣称 |

### 25.4 GN-004 复核（本轮，真实结果）

- **实拉（两轮）**：`subagent_type='GN-004'`，首轮 `task_id = ses_e5e6fb201ffeembpdpRu3fIxy5`（21:20 起）、次轮 `task_id = ses_e5e683733ffeU3zqH4xIRcqKqP`（21:35 起）；全文 `test_reports/f29/cp4_final_gn004_result.md`（§1–§8 首轮、§9 次轮）。
- **结论**：**CAUTION-PASS**（首轮含 `[SOFT_BLOCK] SB-B` → 已闭环；次轮无 SB-B）；无新增硬阻断；B-2 延续。
  - R1 B-1 已消除 = **成立（附条件）**：两前置均 `已闭合`，但 WP5 证据 asOf（11-02 23:00–23:01）早于 WP2 闭合（11-03 10:36–10:39）→ 属**事后接受（H-3=A）**，非时序自然满足。
  - R2 W-1 / R4 W-2~W-4 / R6 A1–A12 / R7 证据未重写 / R8 边界 = **成立**（W-4 如实「未补五态读回」）。
  - R3 W-5 = **部分成立后复发**（本包 21:25 vs mtime 21:18 → W-6）；R5 三值一致但 §六 末句过度（O-5）。
- **SB-B / W-6~W-9（已修）**：SB-B = 复核结论在审查前被预写到 v19/note/s5 行 + `cp4_signoff_sheet.md` 缺失；W-6 = 时点预填 → 改 **mtime 口径**；W-7 = **已补** `cp4_signoff_sheet.md`；W-8 = **已落盘** `cp4_final_gn004_result.md` 并改锚点引用真实结果；W-9 = 本批变更档已收尾（`已完成` + 执行结果）。
- **O-3/O-5 已处置**：O-3 在 `cp4_final_package.md §三` 标「推论」；O-5 §六 末句已改。
- **次轮残留 W-a~W-d（已修）**：W-a = 3 处「21:25」断言 → 改 mtime 口径；W-b = 5 处 H-3 标「推论」；W-c = s5 行补结果文件路径；W-d = 签收单按残留更新；O-a = 变更档步骤勾选。
- **CP4 三值建议 = `未闭合`（维持）**；修正后剩余门 = **仅 B-2（人类收口）** + 人类对 W-2~W-4 边界（H-CP4-2）/ SB-B（H-CP4-3）/ H-3 性质（H-CP4-4）的知悉或裁量。

### 25.5 纪律与回退

- 未起 dev；未触共享核 4096 / 桥 8770 / guardian / offset；未做真实模型回合；未改 `public/` / cherry / 核源码；未 git 提交。
- **不宣称 CP4 闭合、不宣称 W4 收口、不宣称 f29 闭合。**
- **回退点**：删除本节 + `cp4_final_package.md` + `cp4_final_gn004_result.md` + `cp4_signoff_sheet.md` + `note.md §二十三` + `tasks v19` + s5 f29 行追加 + 变更档；`tasks §四` 三行恢复 v18 文本；旧包与既有证据不动。

## 二十六、W4-P1 静态实现证据（WP7/WP9 · 2026-11-08，append-only）

> 三值口径：`已闭合` / `未闭合` / `当前不可判定`。本批**不跑 live、不起 dev、不碰共享核 4096 / 桥 8770 / Cherry 23333、不改 `public/`、不写 madoka、不写 `current-note.md`。**
> 权威记录：`ledger/w4p1_static_brief.md`。执行入口：`test_reports/_harness/test_entry_adapter.py`（F40 唯一入口）。

| 判据 | 工作包 | 独立证据（本轮） | 三值 | 未闭合原因 |
|---|---|---|---|---|
| **FC7** | WP7 | `.eureka/config/load-list.json`（conservative manifest；仅 `current-note.md` enabled；`activation.current_state=not_activated`；token 代理 13927/16384）；`channelA_green.json` wp7.* 断言；利弊评估 = `w4p1_static_brief.md §三` | **`未闭合`** | FC7 判据 = 改 `current-note.md` → 下一轮 → 核侧检索（live）；本波只有清单与静态不变式 |
| **FC8** | WP8 | 无实现证据（静态链路/阻塞项登记于 brief §2.3） | **`未开始`** | V2 按支线留痕 / WP0 核查表 / 核现态指纹 / TK-10 / TK-3 未满足；命名链不在 `.eureka` 写面 |
| **FC9** | WP9 | `.eureka/config/naming-prompt.md`（≤1500 chars；4–40 字 + 硬上限 48；泛名黑名单；降级不阻塞）；`channelA_green.json` wp9.*（4 正例接受 + 8 反例拒绝）；`channelA_red.json` 7/7 反事实抛 `AssertionError` | **`未闭合`** | 静态限长 + 红先证成立；通道 B（真实会话命名满足纪律）未跑 |

**F40 实测**：`test_reports/f29/w4p1_static/f40_summary.json` → counts `{PASS:2}`、`exit_code=0`、`total_wall=1.128s`；每 case 10 件证据齐（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`）。`progress.txt` 为 0 字节，heartbeat 由 `stdout.log` 增长提供（适配器未判 STALL）。

**只读静态核对（不新闭合）**：init 六目录 + `settings.schema.json` / `migration.schema.json` / `opencode.eureka.json`；`migration.example.json` 过 schema（jsonschema）；WP6 两档证据产物存在；`sessions.index.jsonl` 命名基线「未命名」。

**检查点影响**：CP2（WP7/WP8 未达判据）/ CP3（WP9 未达判据）/ CP4 / CP6 / f29 / C11 = **`未闭合`**；本波不改变任何既有三值。**不得宣称 WP7/WP8/WP9 或 f29 闭合。**

**回退点**：删除本节 + `tasks v20` + `note §二十五` + `ledger/w4p1_static_brief.md` + `.eureka/config/{load-list.json,naming-prompt.md}` + `test_reports/f29/w4p1_static/**`；既有证据不动。

## 二十七、WP0 静态核查 + WP8 静态设计（2026-11-08，append-only）

> 三值口径：`已闭合` / `未闭合` / `当前不可判定`。本批**纯静态 / 只读**：不跑 live、不起 dev、不重启核、不碰共享核 4096 / 桥 8770 / Cherry 23333、不改 `public/`、不写产品码、不创建 `settings.json`。
> 权威记录：`ledger/f29_wp0_wp8_brief.md`。执行入口：`test_reports/_harness/test_entry_adapter.py`（F40 唯一入口）。

| 判据 | 工作包 | 独立证据（本轮） | 三值 | 未闭合原因 |
|---|---|---|---|---|
| **FC0** | WP0 | `test_reports/f29/wp0_checklist.md`（触核前置逐项 + 核配置加载路径 / mask / reload / title file:line 登记 + 需改核区段结论）；`test_reports/f29/wp0_fingerprint.json`（核 1.18.11 / HEAD 1882c33827 / lease 31acf043… / pid 29888 / guard 28840 / port 4096 / generation 1 / owner 4096=29888·8770=24132·23333=16492 / avail 13387MB / 索引 1163 行+未命名 961）；`channelA_green.json` 契约与链断言 | **`未闭合`** | **V2 按支线留痕未落**（仅 S5 批#1；`tasks §四` WP0 未开始）；缺 f29 侧人类裁决记录 |
| **FC8** | WP8 | `test_reports/f29/wp8_static/title_chain_manifest.json`（title 链 file:line + 写面/令牌 + 8 项缺口 + 零核改动路径）；`channelA_green.json`（76/76：`ensureTitle` 子会话早退 / `task.ts:206` / `PATCH /session/:id` / U0 `title.update` / 索引 append-only）；`channelA_red.json`（11/11 反事实） | **`未开始`（执行 BLOCKED）** | B-WP8-1/2/3（cherry 主进程写面未授权）；B-WP8-5（索引无父子链）；F-WP8-1 未裁；通道 B 未跑 |

**F40 实测**：`test_reports/f29/wp8_static/f40_summary.json` → counts `{PASS:2}`、`exit_code=0`、`wall_actual_total=1.088s`；每 case 10 件证据齐。green 76/76、red 11/11（`not_raised=[]`）。

**一致性核查（只读）**：`settings.schema.json#naming.prompt_ref.default = config/naming-prompt.md` ↔ 文件存在；`anchor_hotload.mode.default = off` ↔ `load-list.activation.current_state=not_activated`；`load-list` token 13927 = 启用锚点之和 ≤ 16384；`settings.example.anchor_hotload.anchors = ["current-note.md"]` = load-list enabled；`settings.json` **不存在**（生效面 off/compat）。**口径差**：命名 4–40（硬上限 48）vs 既有 checker 4–48 → G-WP8-6。

**关键缺口（可复算）**：

- `sessions.index.jsonl` 1163 行：`未命名` 961、`parent_session_id` 非空 **0** → 索引无父子链。
- `SessionService.updateSession` 仅 `workspaceMoved` 才 append 索引（`SessionService.ts:645/654`）→ 纯改名不写索引；`appendWorkspaceSessionIndex` 仅 2 处调用（create + 搬仓）。
- `messageThunk.ts:593-655`（agent session 自动命名真实入口）/ `SessionService.ts` / `handlers/sessions.ts` / `ApiService.ts:447` **未列入 cherry-write-surface D 组**。

**分叉候选（呈主线程/人类）**：F-WP8-1 零核 vs 改核；F-WP8-2 两套命名系统范围；F-WP8-3 索引写者归属；F-WP8-4 长度口径；F-WP8-5 WP9 接线点。

**检查点影响**：WP0/FC0/CP0b = `未闭合`；WP8/FC8 = `未开始`；CP2（WP7/WP8 未达）/ CP3（WP9 未达）/ CP4 / CP6 / f29 / C11 = **`未闭合`**；本波不改变任何既有三值。**不得宣称 WP0/FC0/WP8/FC8 或 f29 闭合。**

**回退点**：删除本节 + `tasks v21` + `note §二十六` + `ledger/f29_wp0_wp8_brief.md` + `test_reports/f29/wp0_checklist.md` + `test_reports/f29/wp0_fingerprint.json` + `test_reports/f29/wp8_static/**`；既有证据不动。




## 二十八、F-04 命名打通 / 索引投影（2026-11-09，append-only）

> 三值口径：`已闭合`/`未闭合`/`当前不可判定`。边界：不碰 `public/`/`current-note.md`/`DECISION_SHEET.md`/23333；共享核/桥未重启；不宣称闭合。
> 权威：`ledger/f04_impl_brief.md`；变更档 `.trae/documents/20261109_模块0_f04_impl.md`。

| 判据 | 工作包 | 独立证据（本轮） | 三值 | 未闭合原因 |
|---|---|---|---|---|
| **FC8** | WP8 | G1 投影实现（SessionService + workspaceSessionIndex）；F40：静态 24/24 g + 24/24 r；vitest main 27/27（含 e62 +3：改名/治理子行 parent+同构名/镜像出生）；回归 61/61 | **未闭合** | 通道 B（真实主/子/深嵌套命名 + 索引对账）未执行 = `当前不可判定` |
| **FC9** | WP9 | `sessionNaming.ts`（4–40/48、泛名、时间戳、emoji）；重试/降级登记；`.eureka/config/naming-prompt.md` 强化；renderer 16/16（含 RED 2）；静态 red 24/24 | **未闭合** | 通道 B（真实会话命名 + 坏命名红先证 live）未执行 |

**F40 实测**：`f40_static_summary.json` counts {PASS:2} wall 1.075s；`f40_vitest_summary.json` {PASS:2} wall 8.344s；`f40_regression_summary.json` {PASS:1} wall 3.641s。每 case 10 件证据齐；`no_window=true`；avail ≥19GB。

**实机预检（只读）**：offset45 三口 FREE；共享核 4096 owner 21340 / 桥 8770 owner 7544 / 23333 FREE；ts 2026-11-09T02:12:25+08:00。未起 dev、无 live。

**检查点影响**：CP2/CP3/CP4/CP6/f29 = `未闭合`；**不得宣称 FC8/FC9、WP8/WP9、f29 闭合**。

**回退点**：删除本节 + `tasks v22` + `note §二十七` + `spec §十四` + `topology §十四 v6` + `ledger/f04_impl_brief.md` + `test_reports/f29/f04_impl/**` + 变更档；既有证据不动。

---

## 二十九、追加波 W6：工程仓初始化 + 逐轮热加载（2026-12-02，append-only）

> 上游：人类 2026-12-02 四项裁决；变更档 `.trae/documents/20261202_模块0_f29工程仓初始化与热加载.md`；判据 FC11–FC14（`spec.md §十五`）。

| 判据 | 工作包 | 独立证据 | 复算方式 |
|---|---|---|---|
| **FC11** | W6-A | 根解析/双根装配/子会话继承单测（green+red）；真核 system 含工程仓 rule | 单测输出 + MDLT 抓 system 文本；比对工程仓 rule 标记 |
| **FC12** | W6-B | 六对标物清单 + 模板复制清单 + 幂等/防破坏红先证 + 决策记忆 | 跑服务单测；真实 dev `ls .eureka/{rules,skills,agents,specs,config,documents}`；既有文件 sha256 before==after |
| **FC13** | W6-C | 组件单测（三时机 / 复选框 / 强制按钮 / 演出相位）+ UI 活测 | 组件测试；通道 B 注入点选后文件落盘；已存在不弹 |
| **FC14** | W6-D | 通道 A 汇总 + 通道 B 两轮热加载（GUI/TUI）+ 初始化演出 | 适配器唯一入口；改 rule/skill 后第二轮 system 可检索；会话连续性 |

**机测纪律**：器械自检 + 红先证两跑；单次 ≤5min；适配器唯一入口；`BLOCKED`/`UNDECIDABLE` 不写成产品红绿。

### 29.1 执行结果（2026-12-02，W6-D 独立验证）

| 判据 | 四值 | 证据 |
|---|---|---|
| FC11 工程仓穿透 | **PASS** | `test_reports/f29/w6/w6a/**` + w6d 真核/真桥 live（A→B 切根、非法 400） |
| FC12 初始化核心 | **PASS** | `test_reports/f29/w6/w6b/**` + w6d 真实服务类 32/32 + 防破坏 RED/GREEN |
| FC13 UI 接线 | **BLOCKED** | 通道 A 11/11 + 红先证 PASS（w6c）；UI 注入未执行（无隔离可注入 dev；禁触人类 Cherry/共享核/桥） |
| FC14 热加载 | **PASS** | `test_reports/f29/w6/w6d/**`：直连核 / 真桥 / 真实 TUI 二进制三面两轮 system 可检索 + 会话连续 |

**三值**：FC11/FC12/FC14 = `已闭合`；FC13 = `当前不可判定`（BLOCKED）；W6 单元整体 `未闭合`；f29/C11 = `未闭合`。**不越级宣称。**

**回退点**：删除本节 + `tasks v23` + `spec §十五` + `topology §十四 v7` + `note` W6 节 + 变更档 + 本波证据；既有证据不动。
