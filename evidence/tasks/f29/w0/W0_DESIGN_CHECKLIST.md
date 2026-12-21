# f29 独立面 · W0 设计清单（W0-PLAN）

> 日期：2026-11-01 · 性质：**设计层清单**，非执行记录。未写 `.eureka/**`、未触核。
> 主文档：`.trae/documents/20261101_模块0_W0_PLAN_f25A批与f29独立面设计.md` §2.2
> 载波证据：`test_reports/f29/w0/probe_evidence_20261101.md`
> 三值：**未闭合**（设计层完成；执行待 V2 / V2b / 命名冻结）。

## 一、五项设计总表

| 项 | 接口面 | 数据面 | 配置面 | 闭合判据 | 门 | 依赖 f25？ |
|---|---|---|---|---|---|---|
| **WP3（E4）** | 被 WP2 按名拉起；输出迁移对账清单 | 不写数据（对账清单为文本） | 无 | FC3 | 命名冻结 | **否**（f23 已闭） |
| **E1（WP1a）** | `probeEureka(root,{timeoutMs=300}) -> EurekaProbeResult` | 结果一次性、不落盘 | 无 | FC1(probe) | 无 | **否** |
| **E6（WP5）** | settings 读写 + 三态开关 | `config/settings.json` | 项目级 > 全局级 > 默认 | FC5（24 格）+ V2b | V2b（执行）/ 无（设计） | **否**（设计） |
| **E9（WP8）** | `nameSession({sessionId,parentId,depth,kind})`；U0 title 直通 | append-only `config/naming.jsonl`（**不直改** index） | `settings.naming` | FC8 | V2（若 WP0 判 no-touch 则记不适用） | **否** |
| **E10（WP9）** | 被 WP8 命名链消费 | 提示词文本 | `config/naming-prompt.md` | FC9 + 红先证 | 落盘待 WP8 | **否** |

## 二、E1 探测核心（关键设计约束）

- `EurekaProbeResult = { root, exists, pairs{rules,skills,agents,specs,config,documents}, legacy{trae,opencode}, elapsedMs, timedOut, degraded? }`。
- **fail-closed**：`exists=false` 只能来自确定 ENOENT；`timeout` / `permission` → `degraded`，**不得**当作「缺失」（否则误触发 init）。
- 只 `stat`/`access` 顶层目录；不递归、不读内容；单次 ≤300ms。
- 跨 IPC 的 schema 归属 = **开放项**（`AGENTS.md §4.12` 倾向 `public/schema`，但 f29 J4 声明走 s0601 + [V]）→ W1 先 TS 类型，不写 public。
- **WP1 拆分**：WP1a（探测，无 f25 依赖，W1 早启）/ WP1b（init 骨架，依赖 V4 六标约定）。

## 三、E6 场景穷举矩阵（24 格，N/A 必须带理由）

轴：`.eureka` 有/无 × 迁移/不迁移 × 全局/项目级 × 屏蔽/双投影/兼容。

| `.eureka` | 迁移 | 范围 | 屏蔽/双投影/兼容 | 判定 |
|---|---|---|---|---|
| 有 | 迁移 | 项目级 | 屏蔽 | 待填（可运行 + 期望） |
| 有 | 迁移 | 项目级 | 双投影 | 待填 |
| 有 | 迁移 | 项目级 | 兼容 | 待填 |
| 有 | 迁移 | 全局 | 屏蔽 | 待填 |
| 有 | 迁移 | 全局 | 双投影 | 待填 |
| 有 | 迁移 | 全局 | 兼容 | 待填 |
| 有 | 不迁移 | 项目级 | 兼容 | 待填 |
| 有 | 不迁移 | 全局 | 兼容 | 待填 |
| 有 | 不迁移 | 项目级 | 屏蔽 | **N/A**：无迁移产物 |
| 有 | 不迁移 | 项目级 | 双投影 | **N/A**：无迁移产物 |
| 有 | 不迁移 | 全局 | 屏蔽 | **N/A**：无迁移产物 |
| 有 | 不迁移 | 全局 | 双投影 | **N/A**：无迁移产物 |
| 无 | init→迁移 | 项目级 | 屏蔽/双投影/兼容 | 待填（3 格） |
| 无 | init→迁移 | 全局 | 屏蔽/双投影/兼容 | 待填（3 格） |
| 无 | init→不迁移 | 项目级 | 兼容 | 待填 |
| 无 | init→不迁移 | 全局 | 兼容 | 待填 |
| 无 | — | 项目级/全局 | 屏蔽/双投影 | **N/A**：未初始化（4 格） |

> 合计：待填 16 格 + N/A 8 格 = 24，**无空格**。执行期（WP5）逐格机判。
> 档位（贤者/指挥/疯狂）**不入 settings.json**；E6 仅只读对齐 f26/U7 契约。

## 四、E9 命名链（数据面纪律）

- **禁止** f29 直接改写 `.eureka/sessions.index.jsonl`（1039 行、单写者 = f14 会话登记层）。
- E9 产出 `config/naming.jsonl`（append-only：`{id,name,source,model,parent_id,depth,ts}`），由登记层消费回填 `name`。
- 命名**不得阻塞会话创建**；失败降级「未命名」+ 事件登记。
- 核侧预期 `no-touch`（`session.update` 已有 title）；缺口 = **U0 title 直通** + 子/深嵌套覆盖。

## 五、V2 scope 边界（设计层）

| WP | 预期归属 | 依据 | 待 WP0 回答 |
|---|---|---|---|
| WP4（mask） | **`modify`（唯一稳定触核项）** | 无既有载波 | 核加载面插入点 / 区段隔离 |
| WP6（reload） | **条件性** | `config.reload` 已存在（F4 载波） | 是否覆盖 AGENTS.md/skill；U0 是否已暴露 |
| WP8（title） | **预期 `no-touch`** | `session.update` 支持 title | U0 直通缺失；title 是否被下游覆盖 |
| WP1/3/5/9 | **不适用** | 纯 fs / 文本 / cherry | — |

> D3=A：「WP0 判不触核则对应 scope 自动记不适用」。**静态阅读 ≠ 运行期成立**，最终以 WP0 核查 + WP6 活测为准。

## 六、可 W1 早启 / 需门

| 可早启（W1） | 需门 |
|---|---|
| WP3（命名冻结后）、WP1a（E1）、E9 非核段、E10 草案 | WP1b（V4）、WP2（V4 后）、WP4（V2）、WP5 执行（V2b）、WP6/WP7（V2 + WP0）、WP8 核段（V2 或 no-touch 结论） |

## 七、不宣称项

- 不宣称 WP3/E1/E6/E9/E10 任何一项闭合；不宣称 V2 已签发；不宣称 f29「不触核」。
