# H-14b · 分类与可映射性 · 证据报告（W0-F37）

> **性质**：只读分类 + 草案。**不生成正式 claim、不宣称任何 task / H-14 / F37 / G-3 闭合。**
> **写面**：仅 `test_reports/f37/hsg/h14/b/**`。未写 `public/`、`cherry-studio-v1.9/`、`modules/`；未启 dev；未触碰共享核/桥；未弹可见窗。

---

## 一、三段交接

### (1) 工程过程

1. 读 f37 `topology.md` §十二/§十四、`tasks.md` §十七、`checklist.md` C-HSG-1~21，以及 H-14a 产物（`inventory.json` / `INVENTORY.md` / `REPORT.md`）。
2. 按 H-14a `mapping_feasibility` 把 48 task 收敛为 44 文档（30 closure + 13 evidence + 1 deferred），4 个空目录不生成文档。
3. 按 `task_family_candidate` 归类 family（state 36 / craft 5 / structural 3）。
4. 按 H-14a B-2 口径分离 authority 与 support_label：`gn004` 单侧一律 `asserted`，`none` 一律 `none`。
5. 机械核验池：44 条 slug 唯一；kind/family/support/authority 计数与 H-14a 统计逐项相等（见 §三）。
6. 读 f37 §五/§六/§九 与 H-01 draft schema、H-04 scopes、H-09 signal 样本、`public/schema/ide_panel/host_protocol.schema.json`，起草 CH-HSG-2。
7. 计算三族双落点 sha256/bytes/lines/mtime，核对 f23 的「双落点 MD5 全等」是否仍成立。

### (2) 交接状态

- **H-14b 分类交付：已闭合（本 task 产出边界内）**。
- **H-14 整体：未闭合**；H-14c/d/e/f **未启动**；**F37 未最终闭合**；**G-3 未闭合**。
- CH-HSG-2：**草案**（未走 s0601 / Geass / 人类，未写 public）。
- 三值：文档生成 = 未开始；校验 = 当前不可判定；人类签收 = 未发生。

### (3) 最终结果

- 44 文档矩阵：30 closure / 13 evidence / 1 deferred；family = state 36 / craft 5 / structural 3。
- authority = human+gn004 22 / human 13 / gn004 8 / none 1；support = supported 35 / asserted 8 / none 1。
- W1-F37 可完成性：**42 可完成 / 2 条件可完成**（f8、popper-sword）；**0 项因 UI 或资源被硬阻**。
- CH-HSG-2：6 文件草案 + 版本/校验/与 host_protocol 关系已给出；**未落 public**。
- G-3：**2 drift（Geass / Homura）+ 1 in_sync（GN-004）+ 3 config 单点 + 1 ghost**。
- CP6b：0/6 当前可判绿；6/6 有明确补齐路径；2 项终判依赖 CH-HSG-2。

---

## 二、方法（可复算）

### 2.1 分类守恒

- 48 = 44 文档 + 4 空目录（f23-rules-reconciliation / f24-ac-skill-alignment / f25-prompt-methodology-unify / f26-s-cluster-generalization）。
- 44 = closure 30 + evidence 13 + deferred 1（f24-beta-final-freeze）。
- family 守恒：state 36 + craft 5 + structural 3 = 44。
- authority 守恒：22 + 13 + 8 + 1 = 44。
- support 守恒：35 + 8 + 1 = 44；其中 asserted 8 = H-14a `authority_raw=gn004` 全集。

### 2.2 authority / support 分离

| authority_raw | 允许 support_label | 本批量 |
|---|---|---|
| human+gn004 | supported | 22 |
| human | supported | 13（含 deferred 1） |
| gn004 | **asserted（不得 supported）** | 8 |
| none | **none** | 1（f35；4 空目录不生成文档） |

> 机器绿 / 测试数字 / checklist 打勾未计入 supported（沿用 H-14a 口径）。

### 2.3 四锚缺口画像

- `full4`：15 + `full4_placeholder` 1（f24-beta）。
- `no_topology`：26。
- `no_topology_tasks_checklist`：1（f10）。
- `no_topology_checklist`：1（f35）。
- 全局缺口：topology 32 / checklist 6 / tasks 5 / spec 4。

---

## 三、机械核验记录

| 检查 | 结果 |
|---|---|
| `classification.json` 可解析 | 通过（UTF-8） |
| documents 条数 | 44 |
| kind 计数 | closure 30 / evidence 13 / deferred 1 |
| family 计数 | state 36 / craft 5 / structural 3 |
| support 计数 | supported 35 / asserted 8 / none 1 |
| authority 计数 | human+gn004 22 / human 13 / gn004 8 / none 1 |
| slug 唯一 | 44/44 |
| asserted 集合 = gn004 集合 | 是（f8 / popper-sword / unfreeze / f25 / f26 / f27 / f28 / f29） |
| `g3_drift_register.json` 可解析 | 通过；pairs 3 / drift 2 / in_sync 1 |

---

## 四、产物

| 文件 | 内容 |
|---|---|
| `b/classification.json` | 44 文档矩阵（kind/family/claim_type/authority/support/gap/blockers/W1） + 子任务 SYS/UI 拆分 + 排除清单 + 风险 |
| `b/g3_drift_register.json` | 三族双落点 sha256 对账 + config 单点 + ghost + 对账方式 |
| `b/REPORT.md` | 本文件 |
| `.trae/documents/20261101_模块0_W0_F37_H14b与CH草案.md` | 主交付（六节 + 三段交接 + 风险） |

---

## 五、未闭合 / 风险（显式）

1. 44 文档实际生成（H-14c）未开始；本报告只给矩阵与可行性。
2. H-14d 的「0 violations」终判须对 `public/` 契约；CH-HSG-2 未落前只能用 H-01 draft，结论不得等同 CP6b 终判。
3. f8 状态三处不一致未消解；H-14b 只登记，不改写。
4. 7 条冷藏桩（f16–f22）权威取 archive；现行 spec 桩不得当权威。
5. 空目录是否计入覆盖须人类裁（H-14a B-6）；本批按「不计入 44」处理。
6. G-3 漂移归因为 mtime + f37 写面记录的推断，尚无写入侧逐条日志；G-3 闭环前须补对账。

**声明**：本报告不构成 H-14 闭合、F37 闭合、G-3 闭合或任何 task 的重新裁定。
