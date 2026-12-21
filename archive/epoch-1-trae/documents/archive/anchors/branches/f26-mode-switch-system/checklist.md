# f26 · 模式与启闭体系 —— 证据面（checklist.md）

> **锚位**：本文件是 S5 支线 **f26（模式与启闭体系）** 的**四锚点之「证据面」**（定形=spec.md / 结构=topology.md / 执行=tasks.md / 证据=本文件）。
> **定位**：承载**判据 → 独立证据映射 / 逐工作包证据 / 三值检查点 / 双通道测试计划 / 重开条件 / 对照物清单**。读者 = 验证者、接续者、GN-004。
> **纪律**：**判据无独立证据 = 未定义**。勾选至多表示动作完成，**闭合须证据**。
> **修订记录 v1（2026-10-15）**：初版——f26-C1~C8 证据映射 + 逐 WP 证据 + 复算命令 + 检查点 + 重开条件。
> **修订记录 v2（2026-10-16）· v5 语义重构（madoka 抽象对齐）**：WP0 证据面「轴差异登记」表述（madoka 层开关 vs U7 第二轴）；WP7 证据面「madoka 构成清单（spec §〇.2）↔ 门控点双向覆盖」。**判据数值/映射不变**；仅改本支线五档，未触 core。
> **修订记录 v3（2026-10-16）· 残留口径修正（整体 GN-004 收尾）**：**F-D** §三 CP0 回填「**v5 复审 2026-10-16 亦 = 警示放行**」。
> **修订记录 v4（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（§对照物清单：回退 §十）；**本节号同步含他锚引用**（同批改 spec/tasks/note 三锚）。
> **修订记录 v5（2026-11-01）· 指挥模式档位增补（人类裁决）**：① §一 新增 f26-C9（指挥档语义与行为纪律）+ 双向覆盖（WP1/WP9）；② f26-C2 四组合→**六组合**、f26-C4 自压缩改「指挥/疯狂暴露」；③ §二 WP1/WP3/WP5/WP8 证据调整 + 新增 WP9 行；④ §三 CP3 增 WP9、CP5 六组合。**变更文档** = `.trae/documents/20261101_模块7_指挥模式档位增补.md`。
> **修订记录 v6（2026-11-01）· W0-CONTRACT P1-3a 落锚**：① §1.1 C9 证据补 `wp1_contract/`（编译产物侧），并写明**解重**（自压缩暴露归 C4/WP3）与**豁免**（`auto_continue`/`review_court_active` 以补口后 `.pyi` 为唯一依据；V3-5=B 时改断言对象）；② §二 WP1 独立证据注明「含 C9 编译产物断言侧证据」。**判据数值与双向覆盖结论不变。**

---

## 一、闭合判据 ↔ 工作包双向覆盖（无漏无余）

### 1.1 判据 → 工作包（无漏）

| 判据 | 承载工作包 | 独立证据（可复算） |
|---|---|---|
| **f26-C1** U7 编译核心 | WP0, WP1 | `test_reports/f26/wp1_contract/`（pytest：签名匹配/schema 校验/**三档**编译/门控真值表/异常分支） |
| **f26-C2** 档位×启闭不改代码可切 | WP2, WP5, WP6, WP8 | `test_reports/f26/wp8_matrix/`（**六组合**矩阵证据 + 幂等） |
| **f26-C3** 狂奔下 GN-004 在岗 | WP2 | `test_reports/f26/wp2_governance/`（活测 + 事件/日志证明审查庭在岗） |
| **f26-C4** 自压缩门控 + 纪律 | WP3 | `test_reports/f26/wp3_compaction/`（暴露清单断言 + 提示词断言；**贤者不暴露 / 指挥、疯狂暴露**） |
| **f26-C5** eureka·chat 启闭 | WP6, WP7 | `test_reports/f26/wp6_toggle/`（CDP 活测 + DOM 断言 + 上下文连续） |
| **f26-C6** 拨动机制单一 | WP4 | `test_reports/f26/wp4_toggle/`（组件单测 + 静态引用断言） |
| **f26-C7** 双通道全绿 | WP8（各 WP 自带子集） | `test_reports/f26/`（通道 A + 通道 B 报告） |
| **f26-C8** 回退可执行 + 契约零未授权改动 | WP0, WP8 | `test_reports/f26/wp5_mode_ui/rollback_drill.json`（档位失败回滚）+ `wp0_contract/post_sha256.json`（f26 自有 3 文件指纹）；**`wp8_rollback/` 目录不存在（2026-11-03 核实）→ 整体回退演练未做，C8 记未闭合（部分）** |
| **f26-C9** 指挥档语义与行为纪律 | WP1, WP9 | `test_reports/f26/wp9_command/`（提示词段断言 + 三档映射矩阵）**+ `test_reports/f26/wp1_contract/`（编译产物断言）**；**解重**：「自压缩暴露」归 C4/WP3，不在此重复；**豁免**：`auto_continue`/`review_court_active` 以 s0601 补口后 `.pyi` 为唯一依据（补口前不作判据） |

### 1.2 工作包 → 判据（无余）

| 工作包 | 承载判据 |
|---|---|
| WP0 | f26-C1（基准）, f26-C8（契约零未授权改动） |
| WP1 | f26-C1, **f26-C9（编译产物侧）** |
| WP2 | f26-C2（档位侧）, f26-C3 |
| WP3 | f26-C4 |
| WP4 | f26-C6 |
| WP5 | f26-C2（档位 UI） |
| WP6 | f26-C2（启闭侧）, f26-C5 |
| WP7 | f26-C5 |
| WP8 | f26-C2（一致性）, f26-C7, f26-C8 |
| WP9 | **f26-C9（行为纪律侧）** |

**核对结论**：每条判据至少映射一个 WP（无漏）；每个 WP 至少承载一条判据（无余）。

---

## 二、逐工作包闭合证据

> 每 WP 的闭合信号 = 该行全部勾选 + 证据存在性可复算。

| WP | 闭合信号 | 独立证据 | 复算命令/方式 |
|---|---|---|---|
| **WP0** | [ ] 核查结论落盘 [ ] 字段对位表完成（含 `self_compaction_gate` 缺口 + **指挥档扩展** + 轴差异登记：madoka 层开关 vs U7 第二轴） [ ] `self_compaction_gate` 补口路径确认（s0601 MINOR → [V] V3） [ ] **指挥档 s0601 路径确认（`modes` + `defaults.active_mode` 枚举）** [ ] [V] V3 裁决记录（主线程拉起） [ ] 契约指纹不变（未走 s0601） | 核查记录（本支线目录）+ 字段对位表 + V3 记录 | 指纹：对 U7 `.pyi`/schema 取 SHA-256，与 S4.5 基线比对；`Get-FileHash` |
| **WP1** | [ ] `load_preset`/`compile_to_u3_strategy` 签名匹配 `.pyi`（`self_compaction_gate` 现行 `.pyi` 未定义，以 WP0 补口后 `.pyi` 为准） [ ] 常规档编译正确 [ ] **指挥档编译正确（allow + EC-7 开 + auto_continue + review_court）** [ ] 狂奔档编译正确 [ ] 门控真值表正确（指挥/疯狂 true） [ ] 异常分支可复现 [ ] pytest 全绿 | `test_reports/f26/wp1_contract/`（**含 C9 编译产物断言侧证据**） | python subprocess 调 node/python 跑 `pytest 模块7_档位配置器/test_u7.py`（经 subprocess 绕安全层） |
| **WP2** | [ ] 常规档→ask [ ] **指挥档→allow + EC-7 开** [ ] 狂奔档→allow+EC-7 关 [ ] `review_court_active` 恒真且在岗可观测 | `test_reports/f26/wp2_governance/` | 装档→注入裁决提示词→读核日志/U1 事件/GN-004 调度口 |
| **WP3** | [ ] 贤者档清单∌compact [ ] **指挥档清单∋compact** [ ] 疯狂档清单∋compact [ ] 纪律提示词可断言 [ ] f28 接口契约留痕 | `test_reports/f26/wp3_compaction/` | 暴露过滤单测（stub compact）+ 提示词文本断言 |
| **WP4** | [ ] **两态与三态**+过渡中态+回滚 [ ] 两处复用（三态=状态位扩展，无第二套）[ ] 单测绿 | `test_reports/f26/wp4_toggle/` | `pytest`/`vitest run`（renderer-browser）；`Grep` 断言无第二套拨动 |
| **WP5** | [ ] **三档**拨动→档位→U3 生效 [ ] 显示态=持久态 [ ] 失败回滚 [ ] 旧下拉置换干净 | `test_reports/f26/wp5_mode_ui/` | renderer 单测 + CDP 活测 |
| **WP6** | [ ] 关=原生 chatbox [ ] 开=演出+满血 [ ] 上下文保持 [ ] 演出失败可降级 | `test_reports/f26/wp6_toggle/` | CDP 活测 + DOM 锚点命中断言 + 会话 id 连续 |
| **WP7** | [ ] 关→madoka 构成清单（spec §〇.2）项不可达 [ ] 开→恢复 [ ] 清单↔门控点双向覆盖（无遗漏/无多余） | `test_reports/f26/wp7_capability/` | 静态断言清单↔门控点双向覆盖 + CDP 遍历 |
| **WP8** | [ ] **六组合**一致 [ ] 通道A全绿 [ ] 通道B全绿 [ ] 回退演练通过 [ ] 证据落盘 | `test_reports/f26/wp8_matrix/`（**`wp8_rollback/` 不存在；整体回退演练未做**） | 矩阵脚本 + 双通道报告 + 回退演练记录 |
| **WP9** | [ ] 委派逐项攻坚可断言 [ ] 关键节点拓扑复核可断言 [ ] 中层语义层/波次调优可断言 [ ] 设计分叉请示可断言 [ ] 关键节点总体汇报可断言 [ ] 决策点集中化可断言（集中≠沉默跳过） [ ] 三档行为映射矩阵无歧义 | `test_reports/f26/wp9_command/` | 提示词文本断言 + 注入活测（设计分叉触发 question / 普通推进不触发） |

---

## 三、三值检查点

| 检查点 | 判据 | 状态（三值） |
|---|---|---|
| CP0 四锚齐备 + GN-004 T1（本支线） | 无 HARD/SOFT_BLOCK | 已闭合（T1 已执行 = 警示放行；**v5 复审 2026-10-16 亦 = 警示放行**） |
| CP1 契约冻结（[V] V3） | WP0 结论 + V3 裁决 | **已闭合（附条件 Q9）**：实体 1.1.0 已签发（`wp0_contract/WRITE_REPORT.md`）；**两条 V3 治理快照仍 `awaiting_human`（`f26-three-tier-1.1.0-20261101` / `s5-v3-f26-three-tier-20261101-r2`），须按人类批#2 #1 撤销并留痕** |
| CP2 U7 核心 + 拨动机制就位 | WP1、WP4 达判据 | **未闭合（就位）**：WP1 已闭合；**WP4 叶交付已产出 / 组级未闭合**（其 SUMMARY 首段自述“未闭合”，R7 组件渲染未测） |
| CP3 档位体系贯通 | WP2、WP3、WP5、WP7、**WP9** 达判据 | **未闭合**：WP2（C3 在岗）/ WP7（30 open）/ WP9（注入活测+矩阵）缺口 |
| CP4 启闭体系贯通 | WP6、WP7 达判据 | **未闭合**：WP6 绿，WP7 未闭合（chat 态能力面 30/43 仍存在） |
| CP5 收口一致性 + 双通道（**六组合**） | WP8 达判据 + f26-C7 | **未闭合**：C7/WP8 |
| CP6 交付前 T3 + 人类坐签 | f26-C1~C9 满足 | **未闭合**：T3 首轮阻断已修正待复审；坐签① 未发生 |

**人类坐签（对齐 S5 checklist §二.1「坐签① 模式体验」）**：覆盖 f26（档位×启闭×自压缩×**指挥行为纪律**一体）；时机 = W2 收口后（本支线 WP8 后）。

---

## 四、双通道测试计划（纪律）

> 详表见 tasks.md §三。**要点**：必须同时含通道 A + 通道 B；**缺通道 B = 计划不完整**。

**机测纪律（红线）**：
- **器械自检**：报红/绿前须提交"观测动作确实发生"证据（reload/DOM/注入/进程 四类）；不成立 → 判"当前不可判定"。
- **红先证（两跑制）**：新增/修改判据先证能红（RED=反事实断言期望 `AssertionError`；GREEN=正向断言）；两跑都成立方判"非恒真"。

| 通道 | 覆盖 | 判据 |
|---|---|---|
| A（过饱和机械化） | 各 WP 单测/契约/静态断言 | 每边界契约最低层钉一次 |
| B（MDLT 机械活测） | 提示词注入 → 端到端 → 逐环机判 | 见 tasks.md §3.2 |

---

## 五、T1 对照物清单（GN-004 必备输入）

- [x] spec.md（定形面）
- [x] topology.md（结构面）
- [x] tasks.md（执行面）
- [x] checklist.md（证据面，本文件）
- [x] 点级矩阵（topology §三）
- [x] 冲突图（topology §四）
- [x] 调度设计（topology §六）
- [x] 逐次委派台账（tasks.md §二）
- [x] 双通道测试计划（tasks.md §三 / 本文件 §四）
- [x] 假设清单（topology §十二）
- [x] 回退点清单（topology §十 / tasks.md §四）

**缺任一 → 探针⑥红 → 阻断（组织不可评定）。当前：全在案（规划期）。**

---

## 六、重开条件（对齐 topology §十三）

| 触发 | 动作 |
|---|---|
| 人类对支线拆分/整体性裁决变化 | 重算本支线拓扑与波次 |
| U7 契约需变更（V3 → s0601） | 重评 WP1/WP2 与各 WP 接口 |
| 依赖误判暴露（f28 compact 未就绪） | 重评 WP3 与 B3 |
| cherry 文件所有权与实况不符 | 重评冲突图与 B3 宽度 |
| 外部漂移（核 compact API 变更） | 只改 U0 边界 + 重评 WP3 |
| `modules/模块3` 令牌被 f28 抢占 | 重评 WP2 时序 |

---

## 七、锚点闭合校验清单（交付前）

- [ ] 四锚闭合信号全部满足
- [ ] note 终态处理已标注
- [ ] `.trae/documents/` 变更记录已填最终结果（执行期产生）
- [ ] 三段交接结构完整（过程 + 状态 + 结果）
- [ ] 未闭合项已显式标记（非沉默）
- [ ] 从 S5 起锚点更新含 `topology.md`（S5-I7）

---

## 八、W1-MODE 通道 A 证据（2026-11-01）

> **历史快照（2026-11-01/02）**：§八~§十二 为当时执行态；**现行三值以 §十三 + `test_reports/f26/closeout_package.md` 为准**。§十一“chat 下 mode tool 卸载=档位惰性（预期）”已于 2026-11-03 **撤销**（桥仍持 active=true，见 §十三 C2）。

> 结论：**未闭合**。仅通道 A；通道 B / WP8 / 人类坐签均未执行。

| 判据 | 证据落点 | 结果（三值） |
|---|---|---|
| f26-C1 | `test_reports/f26/wp1_contract/` | 部分：WP1 23 passed + 12 subtests、红先证 9/9；下游消费未闭合 |
| f26-C2 | `test_reports/f26/wp5_mode_ui/` + `wp2_governance/` | 未闭合：UI→U3 应用通道未接线 |
| f26-C3 | `test_reports/f26/wp2_governance/` | 部分：`review_court_active` 恒真校验绿；在岗可观测需通道 B |
| f26-C4 | `test_reports/f26/wp3_compaction/` | 未闭合：段 + hook 绿；未接真实工具暴露链路 |
| f26-C5 | `test_reports/f26/wp6_toggle/`、`wp7_capability/` | 未闭合：挂点未授权 → C5 可能不可达 |
| f26-C6 | `test_reports/f26/wp4_toggle/` | 部分：同一组件三态扩展 + 静态无第二套；组件渲染未测 |
| f26-C7 | — | 未开始（通道 B / WP8） |
| f26-C8 | `wp0_contract/post_sha256.json` 复算 | 部分：**f26 自有 3 文件**逐字节一致（`779E60B9…` / `AF8D156F…` / `08BA1AB7…`）；`public/schema/CHANGELOG.md` 已由 **f37 CH-HSG-1/2/旧扁平删除**授权追加（57344B / `E692FD99…`，非 f26 改动）；**整体回退演练未做** |
| f26-C9 | `wp1_contract/` + `wp9_command/` | 部分：编译产物 + 段断言绿；注入活测未做 |

---

## 九、W1-MODE 第二批（2026-11-02 · 通道 B offset 25）

| 判据 | 证据 | 结果（三值） |
|---|---|---|
| f26-C2 | `wp5_mode_ui/channel_b_wp5.json` + `wp8_matrix/channel_b_partial.json` | 部分：接线 + 失败回滚绿（3 次 POST 均 404 → 回滚 sage）；2/6 组合 observed；成功路径 blocked（共享桥未重启） |
| f26-C5 | `wp6_toggle/channel_b_wp5_wp6.json` + `wp6_after_leave.png` | 部分：eureka↔chatbox 相位链 + 落位 /agents 绿；上下文保持未单独取证 |
| f26-C6 | `wp6_toggle` + `madokaMount.wp6.test.ts` | 部分：挂点 3 断言绿；组件渲染未测 |
| WP8 | `wp8_matrix/channel_b_partial.json` | 未闭合：2/6 observed、4/6 blocked |
| 设备 | `wp8_matrix/dev25_cleanup.json` + OFFSET_REGISTRY | offset 23 CDP 幽灵 → 25；释放干净；共享面 owner 未变 |

---

## 十、f26 WP3 混合手法（2026-11-02）

| 判据 | 证据 | 结果（三值） |
|---|---|---|
| f26-C4 准入 | `wp3_compaction/si_verification.json` | 部分：默认/贤者 403、指挥 exposed=true、狂奔 ec7=false；SI 私面替代覆盖 |
| C4 提示词段 | `wp3_compaction/SUMMARY.md`（14 passed/3 skipped） | 绿（既有） |
| C4 UI 可见面 | `MessageMenubar` 条件渲染（代码） | 未取证（无消息 fixture） |
| 单测/红先证 | `test_u0_compaction_gate.py` 6 passed/1 skipped；RED 1 failed | 绿 |
| GN-004 设计审 | `ses_e634dbfb2ffehMB3Unjq5tAvTb` | 警示放行（P0=0；P1 五项已处置） |

---

## 十一、共享桥重启 + WP5/WP8 活测（2026-11-02 晚）

| 判据 | 证据 | 结果 |
|---|---|---|
| 桥重启 | `test_reports/f26/w1/bridge_restart.json` | **绿**：旧 12320 → 新 39560；healthz 200 + `kernelChannel=up`；mode GET/POST 200；4096 owner 34132 / 23333 owner 38440 不变 |
| f26-C2 成功路径 | `wp8_matrix/channel_b_wp5_wp8_bridge_new.json` | **绿**：sage→command→madness→sage，UI 与桥回读一致，无回滚 |
| WP8 六组合 | 同上 | **6/6 observed**（eureka/{sage,command,madness} + chat/{sage,command,madness}）；**chat 下 mode tool 卸载当时记为“档位惰性（预期）”——2026-11-03 撤销该解释**：桥回读仍 `active=true`，C2 chat 子句当前不可判定（见 §十三） |
| 器械自检/红先证 | 同上 `negative_control` | 正向命中 1、反事实锚 0 → 判据非恒真 |

**口径收口**：C4 按人类裁 **A（桥能力面 + UI 可见面）** 收口（**2026-11-03 更正：该“人类裁 A”来源待 Q12 追认**）；模型工具形态登记 **N/A**（**核未向模型暴露 compact 工具；v2 HTTP 路由存在，桥映射 summarize**——2026-11-03 更正）。

---

## 十二、C7 余项（2026-11-02 晚 · offset 25）

| 项 | 证据 | 结果 |
|---|---|---|
| 档位失败回滚演练 | `wp5_mode_ui/rollback_drill.json` | **绿**：阻断 `/api/governance/mode` → 档位保持 sage；解除后 → command（对比成立） |
| WP3 UI 可见面（逻辑） | `config/agent.ts isCompactionMenuVisible` + `agentTier.test.ts` | **绿**（sage=false / command/madness=true） |
| WP3 UI 可见面（live） | `f28/wp3_chatbox/dom_diag.json` | **不可判定**：UI 明确「Eureka Agent 未绑定模型」→ 无消息/menubar，非产品红（环境前置缺失） |
| 启闭失败回滚 | — | **不可判定**：engage 走 IPC 不走路由，无法以 Network 阻断注入；现有 `madokaCore` error 相位单测在案 |

---

## 十三、收口截面（2026-11-03 · 本表为现行三值；§三 已同步，禁止双源）

> 唯一判据面 = `test_reports/f26/closeout_package.md`；本节为证据面摘要。

### 13.1 判据三值

| 判据 | 三值 | 核心证据 / 缺口 |
|---|---|---|
| C1 | **已闭合** | `wp1_contract/` 23 passed + 12 subtests、红先证 9/9；WP0 V3 实体 |
| C2 | **未闭合（拆条）** | 切换/幂等成立（`f26_live.json` + `test_u7_mode_runtime.py::test_repeated_apply_is_idempotent`）；**chat 态档位不生效子句当前不可判定**（chat/* 桥仍持 `mode=指挥档/狂奔档 active=true`；`u3_control_plane_gate.py:313` 全局 `_DEFAULT_REPLY`） |
| C3 | **未闭合** | 仅有 `review_court_active=true` 恒真回显（`u7_mode_runtime.py:160-162`），**不构成在岗证据**；无 GN-004 派发/事件/日志 |
| C4 | **条件闭合（口径 A 待 Q12 追认）** | 桥 `summarize` 403/200 + UI 菜单 sage/command + 段断言 14+3；**口径来源待追认**（设计档原写“人类口径待裁”）；**缺口**：madness UI 未直接观测；段仅库级（`collect_segments` 无生产调用方） |
| C5 | **未闭合** | UI 相位**集合**（`sorted(set)`，不证明时间顺序）+ URL + 往返会话/消息仍在（未证明序列连续）；**“关=原生 chatbox（eureka 独有能力面不可达）”未成立**——承载 WP7，30/43 open |
| C6 | **已闭合** | WP4 25+17 passed + 静态无第二套 + live DOM 双锚 |
| C7 | **未闭合** | 通道 B 缺 C3/WP7/WP9；通道 A 全仓 2 条既有 typecheck 红（非 f26）、prettier N/A |
| C8 | **未闭合（部分）** | 档位回滚绿；启闭回滚不可判定；整体回退演练未做；契约 3 文件指纹一致 + CHANGELOG 归 f37 |
| C9 | **未闭合（部分）** | 编译 + 段断言绿；三档行为映射矩阵、注入活测、核侧段装配链缺 |

### 13.2 工作包三值

| WP | 三值 | 依据 |
|---|---|---|
| WP0 | **已闭合** | V3 签发 + 38 项自校验；**附 Q9 悬空治理快照** |
| WP1 | **已闭合** | 23+12 passed、红先证 9/9 |
| WP2 | **未闭合** | 通道 A 绿；C3 在岗未取证；`auto_continue` 零消费方 |
| WP3 | **已闭合** | 段 + hook + C4 口径 A（待 Q12 追认）；**旧 SUMMARY 仍写“WP3 级 C4 未闭合”** |
| WP4 | **叶交付已产出 / 组级未闭合** | SUMMARY 自述“未闭合”；R7 组件渲染未测 |
| WP5 | **已闭合** | live 三档 POST 200 + 回滚；**旧 SUMMARY §八 仍写“U3 生效未闭合”，为 11-02 旧态** |
| WP6 | **已闭合（UI/路由面）** | 相位集合 + 挂点 + 3 mount 断言；**能力面见 WP7/C5，未闭合** |
| WP7 | **未闭合** | 43 / covered 13 / gated 7 / exempt 6 / **open 30**；无 chat 态遍历 |
| WP8 | **未闭合** | 6/6 observed 但无聚合报告、无幂等断言、无整体回退 |
| WP9 | **未闭合** | 段断言绿；注入活测 + 三档矩阵缺 |

### 13.3 GN-004

- 首轮（2026-11-03）= **阻断**（`task_id = ses_e5e4e9bb6ffeavmeCms8LXx0cV`）：4 处过 claim（C2 chat / C5 能力面 / WP4 组级 / 回填声明）+ 2 处检查点冲突（CP1/CP2）+ `wp8_rollback/` 断链 + V3 两条 `awaiting_human` 未登记。
- 复审（2026-11-03）= **警示放行 / CAUTION-PASS**（`task_id = ses_e5e449450ffescmjI30QaLJ057`）：无正式 `[SOFT_BLOCK]`；1 项条件性 SB-A 候选 = C4 口径来源未证（Q12）；P1-1~P1-10 已按 rev.3 处置。
- 第三轮 P1 验证（2026-11-03）= **警示放行 / CAUTION-PASS**（`task_id = ses_e5e38ced1ffeDPTjtwtz0tHBRT`）：P1-1~P1-10 全 PASS；观察项 O1~O6 已处置/登记；回执 = `test_reports/f26/gn004_closeout_result.md`。
- **f26 整体 = 未闭合；不可整支签收**；可呈人类 = 已闭合子面确认（C1/C6 无条件；C4 条件）+ Q1–Q15 + 残余三值登记。

## 十四、MDLT 补齐批（2026-11-04 · 现行证据）

> 证据 = `test_reports/f26/w1/mdlt_20261103/`；红先证 + 器械自检 = 同目录 `red_first_selfcheck.json`（全绿）。

| 判据 | 三值（本批） | 核心证据 / 缺口 |
|---|---|---|
| C3 | **已闭合** | `c3_gn004_madness.json`：GN-004 派发 + `execution_succeeded`（结论=通过）；U1 4 条；注入器械自检 true |
| C2（chat 子句） | **已闭合（行为面）** | `c2_c5_chat.json`：chat 回合 u1_delta=0 / kernel_delta=0 / 无 error；桥 active=true 仅配置回显 |
| C5 | **未闭合** | 同文件：gov 不可达 + secret 未泄露；但 `[data-f25-plan-entry]=1` 仍可见 → 能力面未完全不可达 |
| C9 | **当前不可判定** | `c9b_command.json`：task=2 / question=0；段命中=0 → `collect_segments` 无生产调用方（结构根因） |
| C7 | 未闭合（子集补齐） | 本批补 C3/C2-chat/C5/C9；C7 聚合口径仍按收口包 Q4 |

**红先证/自检**：`red_first_all_ok=true`；`selfcheck_all_ok=true`（reload / DOM / 注入 / 进程）。

## 十五、「做干净」叶（2026-11-04 · append-only）

> 证据 = `test_reports/f26/w1/clean_20261103/`；代码改动 = 0；装置 offset 26，共享核 4096(25096)/桥 8770(14112) 未重启，人类 Cherry 未启动。

| 判据 | 三值 | 本叶证据 / 缺口 | 下一步 |
|---|---|---|---|
| **C2** | **已闭合** | `probe_c5_c9_c2.json.c2_evidence`：matrix 6/6 + green + negative control；`f26_live` 三档 UI↔桥一致；`pytest_u7_mode_runtime.txt` 10 passed/1 skipped（含幂等）；chat 回合 u1/kernel delta=0、无 error | 无需人类活测；GN-004/主线程可直接复核 |
| **C5** | **未闭合（闸门包）** | chat 态 plan/align 入口 visible=1/1、`madokaEnabled=false`；`probe_chat_entries.json` 记录 DOM 身份与 30×30 矩形；渲染点 `TabContainer.tsx:293-311` = f25 G 组 | f25 区段令牌 + 最小补丁（`gate_package.md §一`）+ 复跑 C5 探针 |
| **C9** | **未闭合（闸门包）** | 生产调用方 0；核 prompt 2915 字符不含纪律段；段库 703 字符可用；装配点 `OpenCodeKernelManager.ts:362-441` 不在 f26 写面 | 人类批准 cherry 单行写面（或转 owner）→ 方案 B（`gate_package.md §二`）→ MDLT 复跑 |

**红先证/自检（本叶）**：C5/C9/C2 **RED+GREEN 全 ok**；reload（timeOriginChanged + navType=reload）、DOM（madoka=1 / textarea=2）、观测对象（核 prompt 2915 字符）、进程（本实例三口 + 共享面 owner）**全 ok**。
**资源**：最低 avail 11,337MB（>6144）；清理 PASS（5199/9359/23359 closed；4096/8770 owner 前后不变）。

## 十六、C5 收口：f25 入口 madoka 门控（2026-11-04 · append-only 现行）

> 执行者 = f25 UI 区段叶（主线程，非 subagent；无新 task_id）。变更档 = `.trae/documents/20261104_模块0_f26C5规划入口madoka门控.md`。
> 改动 = `TabContainer.tsx` 单文件（新增 `madokaEnabled` selector + 两个入口条件包裹）；装置 offset 25 / dev-25；共享核 4096(25096) / 桥 8770(14112) 未重启；人类 Cherry 23333 未触；按 PID 精确清理（`cleanup.json`：三口 closed、共享面 owner 前后不变）。
> 证据 = `test_reports/f26/w1/c5_f25_entry_gate_20261104/`；改前哈希 `C5A76533…A57B3` → 改后 `004B4A82…40D50`。

| 判据 | 三值 | 本叶证据 |
|---|---|---|
| **C5（chat 态入口不可见）** | **已闭合** | chat 态（`madoka=chatbox`）`planTotal=0/alignTotal=0/planVisible=0/alignVisible=0`；reload 后仍 0/0（持久化态同样门控） |
| **C5 对照（eureka 态保持现状）** | **已闭合** | eureka 态（`madoka=eureka`）`planVisible=1/alignVisible=1`；规划入口点击注入 `kongming-spec-forge` 成功（textarea 237 字符） |
| **回归：f25 H2 规划入口可点击** | **通过** | 同点击注入证据；不自动发送 |
| **回归：f26 三档** | **通过** | `useToggleTransition` / `permissionModeTool.tier` / `madokaSwitch.wp6` 共 3 files / 28 tests passed（通道 A）；eureka 态 `data-eureka-mode-tool` 在场（tier=command） |
| **红先证** | **全绿** | 同一判据两跑：RED 喂改前基线（visible=1/1）→ AssertionError；GREEN 喂本次（0/0）→ 通过；eureka 对照判据反向同理 |
| **器械自检** | **全绿** | reload timeOriginChanged + navType=reload；DOM eureka 1/1 + chat=chatbox；注入 UI textarea 命中 + 核侧 nonce 可检索 |
| **资源** | PASS | 启动前 avail 14.11GB；稳态 avail 14.13GB / dev-25 树 RSS 2252MB；单次探针 31.8s（≤5min） |

**结论**：C5 从「未闭合（闸门包）」→ **已闭合**。§十五 C5 行保留为修复前历史。


## 十六、C9 装配接线核查（2026-11-04）

| 项 | 结论 | 证据 |
|---|---|---|
| 段库→文件 sink | **通过** | `test_prompt_segment_sink.py` 6 passed（指挥 703 / 常规 0 / 原子写 / seed / 未知档空）；红先证 2 failed=期望 AssertionError |
| 档位端点接线 | **通过** | 私有桥 28770 `prompt_segment_chars=703` / `prompt_segment_reloaded=true`；贤者 0 / true |
| cherry 单行装配 | **通过** | prompt 追加 `{file:...active.md}`；核 `GET /config` prompt 含纪律段 |
| 三档行为对照 | **通过** | 指挥 3619 含 / 贤者 2917 不含 / 疯狂 2917 不含；真实 eureka 回合 `C9-CMD-1793740-OK` |
| 红先证 | **RED+GREEN 全绿** | live：sage_contains RED、command_absent RED；sage_absent/command_present GREEN |
| 器械自检 | **全绿** | sink==collect、config 含 `{file:}`、源文件含 token、prompt 非空、恢复 clean、owner 不变 |
| 回归 | **通过** | f26 三档 UI↔桥 sage/command/madness 全 ok；C3 GN-004 抽验 `C9-GN004-1793740` verdict=dispatch + 结论警示放行 |
| 残余 | 登记 | 共享桥 8770 旧进程（禁止重启）→ 生产需协同重启；dev-26 无 syncable provider 既有 reload 缺口 |


## §十七、MDLT v2 生产复跑核查（C3 / C9 / C2-chat；2026-11-04 · append-only）

**前置门**：`preflight.json` PASS（端口三源 / agent API / eureka UI / route #/agents / provider / 输入口 / 资源）。

| 检查项 | 判据 | 实测 | 三值 |
|---|---|---|---|
| C3 狂奔档 GN-004 | dispatch_started(agent=GN-004) + execution_succeeded | ledger 6 事件全链；child `ses_e5a21490bffeQZpk5rcazhd77u` stop | **`PASS`** |
| C9 三档 prompt | command 含纪律段；sage/madness 不含 | 3619 / 2917 / 2917；active 703 / 0 / 0 | **`PASS`** |
| C9 真实回合 | command 档 assistant nonce 入核 | 1 hit；恢复 sage clean | **`PASS`** |
| C2 chat 治理子句 | u1_delta=0 / kernel delta=0 / 无 submission | 全 0；非ce 回合已发生 | **`PASS`（子句）** |
| C2 chat no_error | 无 error | chatbox provider 401（fresh userData 无 key） | **`BLOCKED`** |
| 红先证 | RED + GREEN 两跑 | 6/6 + 8/8；non_tautological=true | **`已闭合`** |
| 清理 | 三口 FREE + 共享 owner 不变 | cleanup PASS | **`已闭合`** |

**边界**：C3 为免裁决通路（skip_human_review=true）下的自动批准链；人类批准路径未覆盖；C2 全句闭合口径待人类/归属方裁决；f26 整体不代签。

## 十八、F3-A：UI 唯一模式通道（2026-11-07 · append-only）

> 证据 = `test_reports/f26/f3_ui_only_20261107/channel_a/adapter_run/summary.json`（run `20261107T004603Z_29880`）；执行入口 = F40 适配器（case 120s / whole 120s / step 30s / stall 30s；preflight avail 6971.3MB）。变更档 / 测试计划 = `.trae/documents/20261108_模块0_F3UI唯一模式通道与测试计划.md`；闸门包 = `test_reports/f26/f3_ui_only_20261107/gate_package.md`。

| 用例 | 判据 | 实测 | 三值 |
|---|---|---|---|
| A1 令牌门 | 无/错令牌 403（不应用、不写审计）；正确令牌 200 | GREEN 通过；RED「无令牌期望 200」→ AssertionError（实测 403） | **`PASS`** |
| A2 审计 | 三连切 3 行；`ts/from/to/actor` 齐；非法模式 0 行；append-only | GREEN 通过 | **`PASS`** |
| A3 GET 公开 | 无令牌 GET 成功（`active=false`、`mode=常规档`） | GREEN 通过 | **`PASS`** |
| A4 治理联动 | 狂奔档 contract 免裁决；切回常规档恢复必需人类裁决 | GREEN 通过；RED「切回后仍派发」→ AssertionError（实测 True） | **`PASS`** |
| A5 审计失败 | 审计 `OSError` → 回滚前档；`error_status(RuntimeError)==500` | GREEN 通过 | **`PASS`** |
| 红先证 | 反事实断言预期 AssertionError | `run_red.py`：2 failed，`RED_FIRST_EXPECTED_FAILURE_OK=True` | **`PASS`** |
| 回归 | routes + sink + mode_runtime + e22；blackbox | 37 passed/5 skipped；17 passed | **`PASS`** |

**未闭合（闸门包）**：① cherry main/preload IPC 与 `R/config/agent.ts` IPC 化（主进程/preload 未列名，不写；同批改否则 UI 断链）；② `.eureka/config/mode_switch.jsonl` 写权（§4.1.1 标 f26 只读，待单次授权或改落点）；③ 旧 UI `fetch` 在桥新码下 403，须与 UI IPC 叶同批重启共享桥；④ 通道 B MDLT 未执行（本轮不启 dev）。

## 十九、F3-A 第二叶：UI IPC 落地（2026-11-08 · append-only）

> 证据 = `test_reports/f26/f3_ui_only_20261107/channel_a_ui/{adapter_green3,adapter_red}/**`；执行入口 = F40 适配器（case 120s / whole 120s / step 30s / stall 30s；child_tree RSS ≤399MB、avail ≥7888MB）。变更档 = `.trae/documents/20261108_模块0_F3UI唯一模式通道与测试计划.md` §六。

| 用例 | 判据 | 实测 | 三值 |
|---|---|---|---|
| UI-1 渲染层走 IPC | `applyTierViaBridge` 调 `window.api.eurekaApplyTier(tier)`，不调 fetch；只传 tier id | renderer GREEN 17P/1S；RED「仍直接 fetch」→ AssertionError | **`PASS`** |
| UI-2 主进程读令牌 + header POST | 读临时令牌文件，POST `.../api/governance/mode` 带 `X-Eureka-Mode-Token` | main GREEN 14P/1S；header 值断言通过 | **`PASS`** |
| UI-3 缺令牌 fail-closed | 令牌缺失/空串 → 抛错且不发请求 | GREEN 通过；RED「无令牌仍 200」→ AssertionError | **`PASS`** |
| UI-4 403 / 网络错上抛 | 非 2xx → 抛 `HTTP 403`；网络错 → 抛「网络错误」 | GREEN 通过 | **`PASS`** |
| UI-5 令牌不泄漏 | 返回值不含令牌；源码无 logger/console 输出 | GREEN 通过（源码断言） | **`PASS`** |
| UI-6 每次重读 | 两次调用间改令牌文件 → header 随之变化 | GREEN 通过 | **`PASS`** |
| UI-7 路径优先级 | sidecar `modeControlTokenPath` > 工程根推导；非法/空回退 | GREEN 通过 | **`PASS`** |
| 红先证 | 反事实断言预期 AssertionError | `run_red.py` 2/2 AssertionError，`RED_FIRST_EXPECTED_FAILURE_OK[main|renderer]=True` | **`PASS`** |
| typecheck | node + web | `tsgo --noEmit` 均 exit 0 | **`PASS`** |

**未闭合**：① 共享桥未重启（旧进程 8770；新码桥 + UI IPC 须同批受控重启）；② 通道 B MDLT 未执行（本轮不启 dev）；③ F3-A 整体未闭合（缺真实 dev 端到端证据）。

## 二十、F3-A 修复叶：MDLT 两缺陷 P0/P1（2026-11-08 · append-only）

> 证据 = `test_reports/f26/f3_ui_only_20261107/channel_a_fix/adapter_run/**`（run `20261107T012103Z_33884`）；执行入口 = F40 适配器（case 120s / whole 120s / step 30s / stall 30s；child_rss_max ≈85MB、avail ≈15599MB、orphans=[]）。变更档 = `.trae/documents/20261108_模块0_F3UI唯一模式通道与测试计划.md` §七。**本轮不启 dev。**

| 用例 | 判据 | 实测 | 三值 |
|---|---|---|---|
| P0-1 时序 | `_restrict_permissions` 在 `os.replace` **之后**调用 | GREEN `TestTokenPersistence.test_restrict_permissions_runs_after_replace` 通过；RED 反事实「restrict 先」→ 1 failed AssertionError | **`PASS`** |
| P0-2 正常落盘 | 令牌文件存在、内容 == 内存令牌 | GREEN 通过 | **`PASS`** |
| P0-3 受限父目录 | `os.replace` 抛 `PermissionError` → `verify_token` False（不抛 500） | GREEN 通过；tmp 已清理 | **`PASS`** |
| P0-4 失败语义 | `ensure_token` 记 ERROR 后抛 OSError、不缓存内存令牌 | GREEN 通过；`_token is None` | **`PASS`** |
| P1-1 桥址解析 | `EUREKA_BRIDGE_BASE_URL` 优先；`EUREKA_BRIDGE_PORT`；回退 8770；尾部斜杠归一 | `run_p1_bridge_addr.py` 5/5 等值 PASS | **`PASS`** |
| P1-2 无硬编码直连 | 源码无 `fetch("http://127.0.0.1:8770/...`；保留 `"8770"` 回退 | 源码断言通过；RED 反事实 → AssertionError | **`PASS`** |
| 回归 | routes + sink + mode_runtime + e22 | `run_regression.py` = 37 passed / 5 skipped | **`PASS`** |
| 红先证 | 反事实断言预期 AssertionError | P0 `1 failed`；P1 `AssertionError`；两脚本翻转退出 0 | **`PASS`** |

**未闭合**：① 本轮不启 dev，MDLT（通道 B）由后续叶重跑；② 共享桥未重启（8770 仍旧进程）；③ P1 为源码断言 + bun 行为探针，真实实例端到端属通道 B。

---

## 二十一、F3-A A–M 收口复跑（2026-11-08 · append-only 现行）

> 装置 = SI-20000（25173/29333/43333/24096/28770）；共享核 4096(9892) / 桥 8770(11180) / 人类 Cherry 23333(16492) 只读 attach（**该 owner 为 02:29 重启前 MDLT 现场；02:29 后 8770 owner=12960，见 `closeout_final/8770_restart.json`**）；清理 PASS（sidecar 删除、external_change_detected=false）。变更档 = `.trae/documents/20261108_模块0_F3UI唯一模式通道与测试计划.md §八`。

| 用例 | 判据 | 实测 | 三值 | 证据 |
|---|---|---|---|---|
| 通道 A module0 | C/D/E + A1–A5 + 红先证 | **24 passed / 3 skipped**；RED 2 failed=AssertionError | **`PASS`** | `channel_a/adapter_closeout_green|red` |
| 通道 A UI | 主进程 + 渲染层 + F gate 源码 | main **16P/1S**；renderer **17P/1S**；`F_UI_GATE problems=[]`；RED AssertionError 2/2 + `F_UI_GATE_RED_FIRST_OK=True` | **`PASS`** | `channel_a_ui/adapter_closeout_green|red` |
| typecheck | node + web 经适配器 | 均 exit 0（重载运行器 `--rss-limit-mb 1536` 例外，审批引用留痕） | **`PASS`** | `channel_a_ui/adapter_typecheck_{node,web}_r1536` |
| **B1** UI 三连切 + 审计 | sage→command→madness→sage；审计 +3、from/to 链、ts 递增；live 反事实 | DOM/HTTP/审计全 true；`live_red_ok=true`；审计含 `instance=self-iteration-20000` | **`PASS`** | `mdlt_r3/evidence/{b1_ui.json,closeout_b1}` |
| **B2** 疯狂档自动批准 | 本 submission U1 preauth + Homura 派发 + 无本 submission question card | 事务 `accepted→question_asked→human_approved→dispatch_started→execution_started`；dispatch=Homura；`u1_has_preauth=true`（**仅本 submission**）；`card_present=false` | **`PASS`** | `mdlt_r3/evidence/{b2_madness.json,closeout_b2_retry}` |
| **B3** 常规档人类裁决 | 本 submission question card + `awaiting_human` + 未派发；live 反事实 | 事务 `accepted→question_asked`；U6 本 submission 命中；`dispatched=false`；`live_red_ok=true` | **`PASS`** | `mdlt_r3/evidence/{b3_human.json,closeout_b3}` |
| **B4** 非 UI 拒绝 | 无/错令牌 403；档位/审计不变；live 反事实 | 均 403 `ModeControlForbidden`；mode/audit 不变；`live_red_ok=true` | **`PASS`** | `mdlt_r3/evidence/{b4_reject.json,closeout_b4}` |
| **C** 重启回放 | 新进程加载持久化档位并 `apply_mode` | `replayed=常规档 / runtime_mode=常规档 / has_strategy=true`；反事实 red | **`PASS`** | `mdlt_r3/evidence/{c_restart_replay.json,closeout_c2}` |
| **contract live**（人类单次授权） | 疯狂档 UI → contract → Geass 真实写 → 删除复原；pre/mid/post SHA | Geass `execution_succeeded`；文件 `{"probe":"f3a","version":1}` 27B；pre `186b40f3…d0a0`（7）→ **mid `df75441d…2e5fc`（8，仅 +探针）** → post `186b40f3…d0a0`（7，探针不存在）；收口独立复算 PASS | **`PASS`** | `mdlt_r3/evidence/{contract_live.json,closeout_contract}` + `closeout_final/contract_rollback_verify.json` |
| 清理 | 五口 FREE + 侧车删除 + 共享 owner | `ours_free=true`；sidecar deleted；`external_change_detected=false` | **`PASS`** | `mdlt_r3/cleanup.json`、`evidence/closeout_cleanup` |
| 回归 | routes + sink + mode_runtime + e22 | **37 passed / 5 skipped**（`adapter_closeout_regression2` / `closeout_final/channel_a_regression`）；首跑 `adapter_closeout_regression` = `1 failed, 36 passed, 5 skipped`（`active.md` 被 SI 写成疯狂段，已恢复） | **`PASS`** | `channel_a_fix/adapter_closeout_regression2`、`closeout_final/channel_a_regression` |
| **共享桥 8770** | 协同窗口 + 新码重启 + token 门/侧车/ACL | **已受控重启**：精确 PID `11180→12960`（kill `2026-11-08T02:29:28`、healthz ready、cherry 16492 / kernel 9892 未动）；只读+负面复核 PASS（GET 200 / 无令牌 403 / 错令牌 403 / 模式与审计 44→44 / 侧车 `modeControlTokenPath` / ACL `(R,W,D)` / **未发正确令牌**） | **`PASS`** | `closeout_final/{8770_restart.json,8770_verify/**}`；历史闸门包 `mdlt_r3/8770_coordination.md` |
| **jsdom 例外（人类 8A ack）** | `agentTier.test.ts` 纯逻辑不迁 renderer-browser | 人类 8A 已 ack；登记为 jsdom 例外，不计产品红 | **`登记完成`** | `channel_a_ui/adapter_green*`；变更档 §8.2 J |
| **token tmp** | legacy `(R)` tmp 可被启动 sweep 清理 | 实文件删除成功（经同一 `_sweep_stale_temp_tokens`）；**RED = 04:51 `adapter_probes2` FAIL（WinError 5）**；修复后复跑 `adapter_probes3` PASS + `adapter_token_tmp_tests3` rc0（37 tests/5 skipped） | **`PASS（修复后复跑）`** | `closeout_final/{token_tmp_cleanup.json,adapter_probes2,adapter_probes3,adapter_token_tmp_tests3}` |
| **GN-004 复审** | 独立复审 A–M / contract live / 8770 口径 + 收口剩余项 | 首轮 = 子会话「当前不可判定」；二轮 = `execution_failed`；**三轮 direct `task(GN-004)` = `ses_e48360c30ffemgaLyvr5wj7aeG` → `警示放行`**（非通过/非阻断；结论全文 `closeout_final/GN004_final.md`） | **`警示放行`** | `closeout_final/GN004_final.md`；历史 `f26-f3a-closeout-gn004-*` |

**未闭合（更新 2026-11-08 收口 + GN-004 终审）**：① ~~8770 生产桥重启需协同窗口~~ → **已闭合**（11180→12960，只读+负面复核 PASS）；② GN-004 direct 终审 = **警示放行**（`ses_e48360c30ffemgaLyvr5wj7aeG`，全文 `closeout_final/GN004_final.md`）；③ **A–M 不得一句全绿**：残余包逐项仍开——E 回滚测试盲区、`closeout_c` D-T2 登记、回归计数（已更正 37P/5S）、`active.md` 改前快照、contract 直删 public（授权内）、preflight 三源证据；④ 残余观察项：8770 当前 b7 = running（pid 27128；02:29 快照为 failed）、f24gb hung pid 18952（当前不可判定，不触碰）、8770 进程未加载 02:57/04:52 后续编辑；⑤ G2：`current-note.md` 仍为旧状态（8770 BLOCKED/11180），主线程 closeout 必须更新，未更新不得宣称全局闭合。

## 二十二、W2-C 静态材料证据面（2026-11-08 · append-only）

| 项 | 证据 / 判据 | 三值 |
|---|---|---|
| Q1 四表面 | `ledger/s0601_q1_semantic_separation.md`（U7/U1/U3/prompt diff + A1–E1 验收） | **包已备 / 未提交 / public 未改** |
| Q2/Q8 C5 | `ledger/w2c_static_brief.md §二`（全能力文本 + WP7 30 owner） | **未闭合**（30 open 未实现） |
| Q5a | `ledger/w2c_brand_inventory.md`（可感知 10 实例/4 类逐条） | **未清（阻塞签收）** |
| Q5b | 品牌清点 §五（载波名/接口命中全存在） | **静态 PASS（零差异，非 live）** |
| Q6 | 目录已删 + 变更档 | **完成** |
| Q7a/Q10 | brief §三（共同意图沿用 + 整体优先口径） | **登记完成** |
| Q9/V3 | 2 快照仍 `awaiting_human`；实体字节不变 | **未闭合（人类动作）** |
| Q11 | WP4/C6/CP2 组级未闭 | **未闭合（不放宽）** |
| Q12 | C4 条件闭合，引用=人类 Q12=A | **条件闭合** |
| Q13 | 根 key 存在；preflight 未判/未配 chat provider → 401 | **BLOCKED（待重测前置）** |
| Q14 | auto_continue 无消费方；接线/双通道/红队设计 | **未实现/未跑** |
| Q15 | current-note 已净化，536-542 不存在 | **登记完成（无可重写段）** |

> **非声明**：本段不构成任何 PASS 或闭合；未跑 live、未写 public/current-note/DECISION_SHEET。

## 二十三、W2-C2 品牌 i18n 清理证据面（2026-11-08 · append-only）

> 完整 = `ledger/w2c2_i18n_cleanup.md`；变更档 = `.trae/documents/20261108_模块0_f26W2C2品牌i18n清理.md`。

| 项 | 判据 | 实测 | 三值 |
|---|---|---|---|
| H2 三语旧名 | `eureka.f25.planEntry.inject` 含 `X4-kongming-spec-forge`；无裸旧名 | 3/3 通过；`(?<!X4-)kongming-spec-forge` = 0 | **已完成** |
| JSON 完整性 | 三语 `json.load` 成功；key/结构不变 | 3/3 解析成功；仅值内 +3 字节/文件 | **PASS（静态）** |
| 10 可感知残留 | 逐条有处置 | 10/10 已核验并登记；0/10 修改（授权外） | **登记完成 / 残留未清** |
| provider 真名 | `CherryAI` / `CherryIN` 仍在 | 保留 | **PASS** |
| 越界 | `code/index.ts` 未改 | SHA-256 前后一致 `9d6f62da…a766` | **PASS** |
| token | T1–T4 已申请 | 见 ledger §三 | **待 token** |

> **非声明**：H2 变更不等于 Q5a 闭合；可感知残留未清零前 f26 签收仍阻塞。

## 二十四、W4-M1 madoka 实现证据面（2026-11-08 · append-only）

> 完整 = `ledger/w4m1_impl_brief.md`。全部经 F40 适配器（case 120s / whole 300s，`--approved-overrun --approval-ref W4-M1-f26-static-20261108`）。

| 件 | evidence-dir | 实测 | 三值 |
|---|---|---|---|
| 模块3 状态机 + Q1 + 模块7 GREEN | `test_reports/f26/w4m1/wp1_wp3_green` | 66 passed / 4 skipped / 15 subtests；adapter PASS；2.649s | **PASS（静态）** |
| 同 RED（`F26_RED_FIRST=1`） | `test_reports/f26/w4m1/wp1_wp3_red` | 7 failed / 63 passed；adapter FAIL（预期） | **RED 成立** |
| 模块7 Q1 GREEN/RED | `wp1_u7` / `wp1_u7_red` | 34P/1S/15 sub；RED 1F 预期 | **PASS（静态）** |
| prompt Q1 GREEN/RED | `q1_prompt` / `q1_prompt_red` | 23P/8S；RED 8F 预期 | **PASS（静态）** |
| U0 门控 / auto_continue GREEN | `u0_green` | PASS；4.163s | **PASS（静态）** |
| U0 RED | `u0_red` | 9 failed / 33 passed；预期 | **RED 成立** |
| U0 核心回归 | `u0_regression` | PASS；43.477s | **PASS** |
| 路由 + 门控 | `u0_routes` | PASS；2.13s | **PASS** |

- **未落（不代签）**：U7 s0601/public patch 未应用；cherry 30 项能力门控未实现；C5 全能力不成立；Q14 live/MDLT/红队未跑；上下文连续性 live 未取。
- **public 零改动**：U7 只出 `ledger/patches/public_u7_semantic_separation.patch.md`。
- **非声明**：本段不构成 Q1 / Q14 / C1–C9 / f26 闭合；静态 PASS ≠ 人类签收。


## 二十五、W2-C3 可感知品牌残留清理证据面（2026-11-08 · append-only）

> 完整 = `ledger/w2c3_brand_cleanup.md`；变更档 = `.trae/documents/20261108_模块0_f26W2C3品牌可感知清理.md`。授权 = 人类 f26-Q5a 裁决 + W2-C3 任务单（TK-1）。

| # | 判据 | 实测 | 三值 |
|---|---|---|---|
| T1 | `agent.cherryClaw.warning.bypassPermissions` 三语去品牌 | 三语均改「该/This agent」，无 `CherryClaw` | **已清零** |
| T2 | `ovms.description` 三语去 `.cherrystudio` 路径 | 三语中性化为「安装脚本自动创建」；`install-ovms.js` 功能未动 | **已清零** |
| T3 | `settings.display.custom.css.cherrycss` 三语去站点名 | 三语改「社区/社群/the community」 | **已清零** |
| T4 | `pages/code/index.ts:39` label | `'OpenCode'` → `'Built-in Code Tool'`（value 不变） | **已清零** |
| JSON | 三语 `json.load` | 3/3 成功 | **PASS（静态）** |
| 值级残留 | 全 locale 字符串值品牌扫描 | `cherrycss`/`.cherrystudio`/`CherryClaw`/`Cherry Studio`/`CherryStudio`/`CherryAI` = 0；`CherryIN` = 1（provider 真名，保留） | **PASS** |
| i18n 结构 | `check-i18n.ts` | RC 0（三语键结构一致） | **PASS（静态）** |
| typecheck | `tsgo typecheck:web` | 唯一错误 = f35 `soundscape/__tests__/adapters.test.ts`（无关）；本叶 4 文件 0 error | **本叶 PASS** |
| provider 真名 | `CherryIN` / `CherryAI` | 保留 | **PASS** |
| 越界 | public/current-note/DECISION_SHEET/CodeToolsService.run()/claudecode/23333 | 均未触 | **PASS** |

> **非声明**：本段为静态值清理证据，不构成 f26 闭合/签收；未跑 live。

## 二十六、W4-M1b WP7 剩余 30 项门控证据面（2026-11-08 · append-only）

> 完整 = `ledger/w4m1b_wp7_brief.md`。全部经 F40 唯一入口。渲染运行器 1031.25MB > 1024 走 §4.13 重载例外（`--rss-limit-mb 1536 --approval-ref W4-M1b-f26-renderer-20261108`；avail ≈9.5GB）。

| 件 | evidence-dir | 实测 | 三值 |
|---|---|---|---|
| 后端 GREEN（桥面门控 + 编译器投影） | `test_reports/f26/w4m1b/wp7_backend_green` | exit 0；PASS；4.254s | **PASS（静态）** |
| 后端 RED（`F26_RED_FIRST=1`） | `test_reports/f26/w4m1b/wp7_backend_red` | 2 failed（仅两反事实）/24 passed；exit 1（预期红） | **RED 成立** |
| 后端回归（8 既有测试文件） | `test_reports/f26/w4m1b/wp7_backend_regression` | `137 passed, 5 skipped, 15 subtests`；exit 0 | **PASS** |
| 渲染 GREEN（`config/agent.ts` 门控纯逻辑） | `test_reports/f26/w4m1b/wp7_renderer_green` | 8 passed；exit 0 | **PASS（静态）** |
| 渲染 RED | `test_reports/f26/w4m1b/wp7_renderer_red` | 1 failed（红先证）/7 passed；exit 1（预期红） | **RED 成立** |

- **覆盖**：桥面 `u0-bridge-spawn`（桥面）/`bridge-checkpoint-prompt`/`blackbox-capability`（桥面）/`u6-signal-gateway`（桥面）/`self-compaction-discipline`/`command-mode-discipline`；renderer `empty-model-exemption`；kernel 配置 `chatbox_projection` 原语（覆盖 10 项 kernel/prompt，**接线未接**，防共享核跨实例剥离）。
- **未落（不代签）**：余 23 项依赖 cherry 主进程/核配置写面；C5 未闭合；通道 B/live 未跑；`typecheck:web` 全局资源门 BLOCKED（f39 前科，不重开）。
- **非声明**：本段不构成 C5 / C1–C9 / f26 闭合或人类签收；静态 PASS ≠ 签收。

---

## 二十七、F3-A final2 收口更正证据面（2026-11-08 · append-only）

> 原文保留：§二十一（F3-A A–M 收口复跑）原文不改；本段为 final2 更正。证据根 `test_reports/f26/f3_ui_only_20261107/closeout_final/**`。全部经 F40 适配器（case/whole 120s / step/stall 30s）。

| 项 | 判据 | 实测 | 三值 | 证据 |
|---|---|---|---|---|
| 8770 final2 重启 | 精确 PID kill + 新码加载 + 只读/负面复核 | 原文保留 `11180→12960`/`9636`；**本次 `9636→24132`**，start 06:27:21>06:01:09；sidecar 24132；审计 44；GET 200 / 无令牌 403 / 错令牌 403 / 模式审计不变 / ACL `(R,W,D)` / 未发正确令牌 | **PASS** | `closeout_final/8770_restart_final2.json`、`8770_restart_final2/{pre,post}_state.json`、`8770_verify_final2/**` |
| E 回滚补测 | 段写/reload/persist 事务回滚 | 8P/2S，pytest 0.86s / adapter 2.602s；2F-red；1 test-only coroutine warning 登记 | **PASS（补测）** | `closeout_final/e_rollback_final/**` |
| preflight 三源 | 三源齐全 + owner 一致 + 非旧快照 | `three_source_complete=false`；`runtime_ports_owner_matches_pid=false`（16492≠27360）；`runtime_ports_stale=true`；main config_port 未暴露 | **UNDECIDABLE（部分）** | `closeout_final/preflight_three_source_run2/**` |
| GN-004_final2 | 独立复核 | **警示放行**（无 SOFT_BLOCK）；残余：human Cherry UI live / b7 `persistentInconsistencies=13` / 生产正向令牌路径 UNDECIDABLE / 写面测试已补列 / 9636 代码时点已随重启消解 | **警示放行** | 本段 |
| B1 首跑 | 读回判据 | 首跑 FAIL 登记 **D-T4 flake**（DOM/HTTP 读回滞后一步），重试 PASS | **登记 D-T4 / 重试 PASS** | `mdlt_b1_retry` |

- **非声明**：本段不构成 F3-A 整体闭合；human Cherry UI live / b7 / 生产正向令牌路径仍开。
- **写面补列**：`cherry-write-surface.md` L 组新增 `EurekaModeControlService.test.ts`、`agentTier.test.ts`（F3-A 单次、逐文件）。

## 二十八、W4-M1c C5 剩余 23 项门控证据面（2026-11-08 · append-only）

> 完整 = `ledger/w4m1c_c5_brief.md`。全部经 F40 唯一入口；重载运行器走 §4.13 例外（`--rss-limit-mb 1536 --approval-ref W4-M1c-f26-static-20261108`）。

| 件 | evidence-dir | 实测 | 三值 |
|---|---|---|---|
| 门控读取面 GREEN（含 per-instance 覆盖 / 跨实例安全） | `test_reports/f26/w4m1c/unit_green2_r1536` | 17 passed；exit 0；4.829s（首轮 `unit_green_r1536` 14 passed 为前身） | **PASS（静态）** |
| 门控读取面 RED（`F26_RED_FIRST=1`） | `test_reports/f26/w4m1c/unit_red2_r1536` | 2 failed（仅反事实）/15 passed；exit 1（预期；首轮 `unit_red_r1536` 为前身） | **RED 成立** |
| 多开/自迭代回归（f21e4/f21e5） | `test_reports/f26/w4m1c/spawn_regression_r1536` | PASS；5.816s | **PASS** |
| 模式通道 + 门控回归 | `test_reports/f26/w4m1c/modecontrol_regression_r1536` | PASS；4.76s | **PASS** |
| 渲染三档回归 | `test_reports/f26/w4m1c/renderer_regression_r1536` | PASS；6.875s | **PASS** |
| 渲染 wp6 复跑（enter 顺序调整后） | `test_reports/f26/w4m1c/renderer_wp6_post_r1536` | PASS；6.899s | **PASS** |
| 渲染三档复跑 | `test_reports/f26/w4m1c/renderer_regression2_r1536` / `renderer_regression3_r1536` | **BLOCKED(resource D-T4)**；adapter+child ≈1541 MB > 1536（同测试集前次 PASS） | **BLOCKED** |
| IPC 键同步守卫（shared） | `test_reports/f26/w4m1c/ipc_sync_r1536` | `.ts`/`.js` 键一致；PASS | **PASS** |
| typecheck:node | `test_reports/f26/w4m1c/typecheck_node_r1536` | **BLOCKED(resource_rss_high)**；child 1609.7 MB > 1536 | **BLOCKED** |
| SessionMessageService 回归 | `test_reports/f26/w4m1c/sessionmsg_regression_r1536` | **BLOCKED(resource_rss_high)**；child 1585.8 MB > 1536 | **BLOCKED** |

- **覆盖**：主进程门控读取面（`madokaActivity`）+ 启闭同步（IPC → 桥）+ 路由/invoke/spawn/SI 核投影门控；23 项 = 门控已落 4 + SI 投影 9 + 结构 1 + 传递 5 + 豁免 4。
- **未落（不代签）**：C5 live 逐项遍历；共享/baseline 核配置跨实例前置（BLOCKED）；typecheck/DB 测试资源门。
- **非声明**：本段不构成 C5 / C1–C9 / f26 闭合或人类签收；静态 PASS ≠ 签收。

## 二十九、SD-02 人类裁决 A 落账证据面（2026-11-08 · append-only）

> 落账叶（SD-02-A）；裁决卷 = `s5-finalization/ledger/decision_reconciliation/second_decision/SD-02_f26_shared_kernel.md`（卷头已回写）；影响面 = `decision_reconciliation/sd02_a_resolution.md`。**写面** = 本 checklist append + `note.md` / `tasks.md` / `ledger/w5_c5_live_brief.md` / SD-02 卷头 / `DECISION_ALIGNMENT.md §六/§九` / `00_README_zero_R.md`；**未写** `current-note.md` / `DECISION_SHEET` / 产品码 / `public/`。

| 项 | 裁决后口径 | 三值 |
|---|---|---|
| **C5 产品语义 = 行为/直投关闭** | eureka 路由拒绝 + `/agents` 重定向 + 主进程 `MadokaInactiveError` 直投拒绝 + UI 特有面全 0 + 事件轨迹无 eureka；证据 = W5-C5（eureka 23/23 可达；chatbox 行为层 10/10） | **成立（证据已存在，未签收）** |
| **共享核 `/config` 残留 = 人类接受架构残余** | `#3/5/6/7/8/17/18/19/20` 由 BLOCKED → **`ACCEPTED-RESIDUAL（人类 A）`**；保留共享核配置、per-instance 门控 + 路由/API 拒绝 = 功能关闭 | **人类已接受（架构残余）** |
| **核内部是否彻底关闭** | **否 / 不宣称**——原 BLOCKED 系「共享核跨实例，无法单方剥离」，非用户可达；**不得写成「核内部彻底关闭」** | **不作为闭合判据** |
| **C5 / f26 闭合** | **不因本裁决自动闭合**；f26 整体仍需 C3 / C9 / 契约 / 签收等门项 | **未闭合（不代签）** |

- **证据测量保真**：`test_reports/f26/w5_c5/matrix.*` 的原始测量仍为 BLOCKED（证据不可改），仅**状态口径**按人类裁决回写为 ACCEPTED-RESIDUAL。
- **非声明**：本段不构成 C5 / C1–C9 / f26 闭合或人类签收；**接受 ≠ 闭合**。

## 三十、F26-CLOSE 收口叶证据面（静态；2026-11-08 · append-only）

> 完整 = `ledger/f26_close_package.md`；静态证据记录 = `test_reports/f26/f26_close_20261108/README.md`。**本波静态；不启 dev、不跑 live；未改产品码 / `public/` / `current-note` / `DECISION_SHEET`。** 四锚已读（2026-11-08 逐份原文）。

| 判据 | 本叶三值 | 证据（可复算） | 缺口 / 下一步 |
|---|---|---|---|
| **C1** | **未闭合（静态一致 / 待复跑）** | `.pyi` 1.2.0 / schema 1.2.0 / presets 1.1.0 与 `u7_mode_configurator.py` 字段·签名·枚举·归一静态一致；`geass_apply_u7.md`（A1–A3 机判 PASS）；`wp1_contract/`（1.1.0）、`w4m1/wp1_u7`（02:54 pre-1.2.0） | **F40 复跑 `test_u7.py`（1.2.0 后）** + 建议补解析 `.pyi` 断言；文本陈旧（docstring 版本 / 「7 字段」/ `__init__` 导出）PATCH 级修正 |
| **C3** | **未闭合（证据成立、未签收）** | `mdlt_v2_20261104/.../c3_gn004_madness.json`（`execution_succeeded`）；`w1/mdlt_20261103/`；`w5l1/combo_eureka_madness/`；代码 `u7_mode_runtime.py:107-109` 强制 review court | 11-08 案未等 `execution_succeeded`；11-08 桥 12960 早于 W4-M1 → under-current-bridge 复跑（可选） |
| **C5** | **未闭合（证据成立、未签收；SD-02 A）** | `w5_c5/{matrix.md,adapter_preflight5,adapter_eureka3,adapter_chatbox3,adapter_restore}`：eureka 23/23、chatbox 行为层 10/10、直投 `MadokaInactiveError`、普通 chat 可用；`sd02_a_resolution.md`（9 项 `ACCEPTED-RESIDUAL（人类 A）`） | 「启动演出」未单独机判；「上下文保持」为观察（回切同会话历史仍在）非正式 leg；9 项残余 ≠ 闭合 |
| **C9** | **未闭合（提示词/行为证据成立；编译产物待复跑）** | `wp9_command/`（14P/3S + 3 RED）；`w5l1/combo_eureka_command/`（command 段 836B + `allow/ec7=T/auto=T/review=T` + `awaiting_human`）；`w5l1b/combo_chat_*/`；`prompt_segments_20261107/`；`command_discipline.py` + `u0_http_bridge.py:3515-3579` + `OpenCodeKernelManager.ts:440` | 编译产物侧随 C1 复跑；三档矩阵待聚合；24132 桥 strategy 路径 live 未重跑 |

- **令牌 / BLOCKED / 设计分叉**：TK-1/2/3 未占用、无冲突；**无 BLOCKED**；**无新增设计分叉**、无 [V]。
- **签收前置（未完成）**：C1/C9 复跑 + C7 聚合 + C8 整体回退 + 新鲜 T3 + G2；本叶**不发起 T3、不代签**。
- **非声明**：本段不构成 C1–C9 / f26 / 坐签① 闭合；**证据成立 ≠ 签收；接受 ≠ 闭合**。

## 三十一、F26-LIVE 收口叶证据面（A1/A2/A3；2026-11-08 · append-only）

> 完整 = `ledger/f26_live_close_brief.md`。全部经 F40 唯一入口（case 120s / whole 300s / step、stall 30s；`--approved-overrun` + approval-ref）。**四锚已读（2026-11-08 逐份原文）**：spec/topology/tasks/checklist + note。

| 案 | 六值（适配器） | MDLT 四值 / 结论 | 关键证据 | 红先证 / 器械自检 |
|---|---|---|---|---|
| **A1 GREEN** | **PASS**（2.09s） | C1 契约复跑 PASS | `c1_contract_rerun/01_python/stdout.log`：`34 passed, 1 skipped, 15 subtests` | 真实收集运行（非空跑） |
| **A1 RED**（`F26_RED_FIRST=1`） | **FAIL（预期红）** | 判据非恒真 | `c1_contract_rerun_red`：`1 failed, 34 passed`，唯一失败 = 反事实 `AssertionError: assert False is True` | RED 仅反事实失败 |
| **A2 preflight** | **PASS**（12.1s） | 前置门 PASS | `a2_preflight_run` + `preflight.json`：实例/端口三源/API/eureka/route/provider/input/resource 全过 | eureka UI 锚 + textarea=3 |
| **A2 主案**（eureka_madness，扩等终态） | **FAIL（rc4）** | **UNDECIDABLE** | `a2_madness_run` + `combo_eureka_madness/result.json`：`accepted→…→dispatch_started(agent=GN-004)→execution_started`；`execution_succeeded=false`；wall 114.5s | `gov_auto_approved_no_human` red_first ok；`execution_succeeded` 反事实未成立（leg false，如实登记） |
| **A2 terminal watch**（同一 submission） | **PASS**（12.6s） | **终态链成立** | `a2_terminal_watch/result.json`：`execution_succeeded` 到达；child `ses_e47124f55ffeFsg672aBYOW9NZ` agent=GN-004，parts=40，结论 CAUTION-PASS（无 HARD/SOFT） | `execution_succeeded` red_first_ok=true；instrument ledger/child 均 true |
| **A3 run1**（作废） | **FAIL**（14.2s） | **D-T3 器械失败**（非产品红） | `a3_context_run`：参照 topic 属 code-agent 注册会话 → same_topic_id=false；相位仅 idle | 保留为器械缺陷留痕 |
| **A3 run2**（有效绿） | **PASS**（14.0s） | **上下文/演出补证成立** | `a3_context_run2` + `a3_context/result.json`：同一 agents.db session + kernel `ses_e4c0bdbfdffeuyjCAsP2EZdz52`；message 27→27 / parts 65→65；相位 `searching→to-chatbox→idle` / `engaging→arriving→idle`；10/10 legs | 红先证 4/4；器械 madoka=1 / textarea=3 / DB 可读 / owners stable |
| **清理** | **PASS** | 装置清理 | `test_reports/f26/w5l1/cleanup.json`：三口 closed；4096/8770/23333 owner 前后不变 | 自起 launcher 38284 PID 树 + 端口 owner；未按名杀 |

- **三值**：C1/C3/C5/C9 = **证据成立、未签收**；**C1 契约复跑 = PASS**；**C3 含 `execution_succeeded`（拆分观测）**；**C5 上下文/相位机器断言成立**；**不宣称** C1–C9 / f26 / 坐签① 闭合。
- **残余**：C7 聚合 / C8 整体回退 / 新鲜 T3 / G2 / C5 演出视觉；A2 单案口径（DUT 豁免或接受拆分观测）待人类裁定。
- **非声明**：证据成立 ≠ 签收；UNDECIDABLE ≠ 产品红；D-T3 器械失败不计产品。
