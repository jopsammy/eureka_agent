# f29 WP5 · 场景穷举矩阵期望表（24 格，无空格）

> 日期：2026-11-02 · 执行者：f29 WP2+WP5 离线执行者（GL-S5-W1-PLAN 委派）
> 性质：**期望表（设计 + 契约层）**，不是执行记录。本轮不开 dev、不触核/桥、不做真实配置切换。
> 契约：`.eureka/config/settings.schema.json`（1.0.0）；优先级 = **项目级 > 全局级 > 内置默认**，且**按文件整体生效**（不做逐键混合）。
> 轴值映射：范围 `project|global` = `settings.scope`；迁移 `migrated|compat` = `settings.migration.mode`；屏蔽/双投影/兼容 `mask|dual_projection|compat` = `settings.mask.mode`。
> 图例：**可运行** = 有确定输入与可机判期望（执行窗口逐格跑）；**N/A** = 该组合在语义上不可成立，理由必填。
> 三值：矩阵期望表 = `已闭合`（24 格无空格）；场景实际运行 = `当前不可判定`（V2b 未冻结 + 本轮禁 dev）。

## 一、24 格矩阵

| 格 | `.eureka` | 迁移 | 范围 | 屏蔽/双投影/兼容 | 判定 | 可运行期望 / N/A 理由 |
|---|---|---|---|---|---|---|
| 01 | 有 | migrated | project | mask | 可运行 | 项目级文件整体生效；`migration.mode=migrated` + `migrated_pairs` 非空 + `mask.mode=mask` → 原 `.trae/**`/`.opencode/**` 不进上下文（加载清单不含源），源文件仍可读（只屏蔽加载、不物理删除） |
| 02 | 有 | migrated | project | dual_projection | 可运行 | 项目级生效；eureka 为真相源，源配置以只读投影存在（加载清单标记投影、不作为独立加载源） |
| 03 | 有 | migrated | project | compat | 可运行 | 项目级生效；`mask.mode=compat` → 两套都加载（无屏蔽）；上下文 token 应高于同格 01 |
| 04 | 有 | migrated | global | mask | 可运行 | 无项目级 settings → 全局级文件整体生效；其余期望同格 01（mask 行为不随层变化） |
| 05 | 有 | migrated | global | dual_projection | 可运行 | 无项目级 settings → 全局级生效；其余期望同格 02 |
| 06 | 有 | migrated | global | compat | 可运行 | 无项目级 settings → 全局级生效；其余期望同格 03 |
| 07 | 有 | compat | project | compat | 可运行 | 项目级生效；`migration.mode=compat` + `mask.mode=compat` → 直接兼容原配置（无屏蔽），eureka 不接管加载面 |
| 08 | 有 | compat | global | compat | 可运行 | 无项目级 settings → 全局级 compat 生效；其余期望同格 07 |
| 09 | 有 | compat | project | mask | N/A | N/A — 理由：不迁移则 `migrated_pairs` 为空，无迁移产物可供屏蔽对照（schema `allOf` 亦拒绝 `mask≠compat` + `migration≠migrated`） |
| 10 | 有 | compat | project | dual_projection | N/A | N/A — 理由：无迁移产物，不存在可投影的 eureka 真相源（schema 同上拒绝） |
| 11 | 有 | compat | global | mask | N/A | N/A — 理由：同格 09，层不影响语义 |
| 12 | 有 | compat | global | dual_projection | N/A | N/A — 理由：同格 10，层不影响语义 |
| 13 | 无 | init→migrated | project | mask | 可运行 | 顺序固定：先 init（六对标物骨架齐 + 项目级 settings 落盘）→ 再迁移 → 再 mask；`eureka.initialized=true` 后才允许写 mask 结果 |
| 14 | 无 | init→migrated | project | dual_projection | 可运行 | 同格 13 顺序；init 后 eureka 真相源 + 源只读投影 |
| 15 | 无 | init→migrated | project | compat | 可运行 | 同格 13 顺序；init 后仍 `mask.mode=compat`（迁移完成但两者都加载） |
| 16 | 无 | init→migrated | global | mask | 可运行 | init 只建骨架、不落项目级 settings；由全局级提供 mask 配置；其余期望同格 13 |
| 17 | 无 | init→migrated | global | dual_projection | 可运行 | 同格 16；其余期望同格 14 |
| 18 | 无 | init→migrated | global | compat | 可运行 | 同格 16；其余期望同格 15 |
| 19 | 无 | init→compat | project | compat | 可运行 | init 后落项目级 `migration.mode=compat` + `mask.mode=compat` → 直接加载原配置（无屏蔽） |
| 20 | 无 | init→compat | global | compat | 可运行 | init 后不落项目级 settings，全局级 compat 生效；其余期望同格 19 |
| 21 | 无 | compat | project | mask | N/A | N/A — 理由：未初始化且未迁移，无 `.eureka` 产物、无迁移产物，无可屏蔽面 |
| 22 | 无 | compat | project | dual_projection | N/A | N/A — 理由：未初始化且未迁移，不存在 eureka 真相源可投影 |
| 23 | 无 | compat | global | mask | N/A | N/A — 理由：同格 21，层不影响语义 |
| 24 | 无 | compat | global | dual_projection | N/A | N/A — 理由：同格 22，层不影响语义 |

## 二、计数与闭合口径

| 项 | 值 |
|---|---|
| 总格数 | 24 |
| 可运行格 | 16（01–08、13–20） |
| N/A 格 | 8（09–12、21–24，理由均非空） |
| 空格（留空 / 未判定） | **0** |
| 轴覆盖 | `.eureka` 2 × 迁移 2 × 范围 2 × 屏蔽三态 3 = 24 |

## 三、优先级与一致性

- **优先级**：项目级文件存在 → 整体采用项目级；否则全局级存在 → 整体采用全局级；否则内置默认（schema `default`）。**不逐键混合**（避免出现「项目级 mask + 全局级 migration」的跨字段矛盾）。
- **契约一致性**：`mask.mode ∈ {mask,dual_projection}` 要求 `migration.mode=migrated`；`migration.mode=migrated` 要求 `migrated_pairs` 非空；`anchor_hotload.mode ∈ {conservative,full}` 要求 `anchors` 非空（schema `allOf` 机判）。
- **治理档位**：本契约**不含**治理档位字段（归 f26 / U7），仅保留只读对齐位；见 §四 负向断言。
- **最小打搅**：项目级存在即静默生效，不再请示；仅首次 init / 首次迁移请求人工决策。

## 四、机判断言（通道 A，详见 `wp5_channelA.json`）

1. schema 正反例双通过双拒绝（合法样例通过；缺键/坏枚举/越界键/跨字段矛盾均拒绝）。
2. 本表 24 行、空格数 = 0、可运行 16 / N/A 8、轴覆盖完全。
3. 优先级：项目 > 全局 > 默认（整文件），并断言不逐键混合。
4. 负向：settings schema 与样例中不存在治理档位属性（结构断言，不靠自由文本）。

## 五、通道 B（未执行）

- 状态：**`当前不可判定`**。需 V2b 语义冻结 + dev 实例 + 真实开关切换与加载清单/token 观测；本轮明确不启 dev、不触共享核/桥。


---

## 六、通道 B 执行更新（2026-11-02，append-only；不改上方原文）

> 状态更新：**16 可运行格 + 8 N/A 格已在 dev-21 逐格实跑 = PASS**（证据 `test_reports/f29/w2/wp5_channelB_{01_08,13_20,09_12_21_24}.json`）。
> - 16 格：UI 开关 → settings.json 落盘 → U0 u0_eureka_settings.resolve() 断言生效层/迁移/屏蔽/清单/token。
> - 8 N/A 格：UI 拒绝（status=rejected）+ 零落盘 + 解析器回退默认。
> - 器械自检 + 红先证两跑见 wp5_machinery_*.json / wp5_redgreen_*.json。
> - **诚实边界**：13–20 的迁移产物为夹具预置；加载清单为 E6 决策投影，**核侧 mask（WP4/FC4）未实现**。
> - 三值：矩阵执行面 = 已闭合（矩阵语义已由人类 S4 批准）；FC5 = **未闭合**（剩余 = WP4 核侧真实 mask / V2b 整体冻结的 WP4 面）。
