# C8 i18n 红归属与待应用补丁

> 命令：`python run_pnpm.py run i18n:check`（cwd 由 helper 固定为 `cherry-studio-v1.9`）
> 原始输出：`i18n_check.txt`；机械分析：`i18n_analysis.json`；补丁：`message_subagent_sort.patch`（**未应用**）

## 一、结论

| 项 | 结论 |
|---|---|
| 全局 `i18n:check` | **红 / exit 1**，报「主模板文件 zh-cn.json 的键值未按字典序排序」 |
| 红点定位 | `message.subagent` 顶层对象，`cancelled` 错位在 `anchorPath` 之前（3 个 locale 各 1 处，且**只有这 1 处**） |
| f28 自身键序 | **绿**。`messageMenubar.eureka`（index 0 = sorted index 0）；`chat.topics.eureka`（index 5 = sorted index 5）；父对象均 `parent_sorted=true` |
| 归属 | **f8 遗留 delegation UI**（f25 note §9.4 d10，`.trae/specs/f25-eureka-planning-system/note.md:198`：「`message.subagent` … 属 f8 车道同一路径未排序」） |
| 是否可直接改 | **否**。AGENTS §4.2.1 H 组只允许 f28 在 `messageMenubar.*` / `topics.*` 区段追加；`message.subagent` 不在 f28 写面 |
| 补丁状态 | 已产出 `message_subagent_sort.patch`，`git apply --check` **exit 0**（可干净应用），但**未应用** |

## 二、机械分析证据（`i18n_analysis.json`）

每个 locale 的 `unsorted_object_count = 1`，唯一对象 = `message.subagent`：

```
actual : ["cancelled","anchorPath","childSession","decision","done",...]
sorted : ["anchorPath","cancelled","childSession","decision","done",...]
```

即唯一问题是 `cancelled` 与 `anchorPath` 的先后。其余嵌套对象全部有序；跨文件结构（`zh-cn` 为模板）无缺键/多键。

## 三、补丁内容与零值变更证明

- 改动：仅重排 3 个 locale 的 `message.subagent` 键序；每文件 diff 为 2 行（+1/-1）。
- 零值变更：`gen_patch.py` 对每个文件断言 `json.dumps(pre, sort_keys=True) == json.dumps(post, sort_keys=True)` → **true**（3/3）。
- 应用后模拟（`i18n_after_patch_simulation.json`，复刻 `scripts/sort.ts` 的 `lexicalSort` + `check-i18n.ts` 的 `isSortedI18N` / 结构检查）：
  - `sorted_before=false` → `sorted_after_mechanical_sort=true`（3/3）
  - `structure_vs_zhcn_after_sort=[]`（3/3）
  - `value_identical_after_sort=true`（3/3）
- 说明：未运行真实 `i18n:check` 的「应用后」态——因为应用会写 cherry 文件，超出本叶写面；以上为**等价逻辑的静态模拟**，不冒充真实运行绿证。

## 四、归属路由（闸门包，三选）

| 选项 | 动作 | 含义 |
|---|---|---|
| **A** | 授权 f28 机械排序（应用本补丁） | 一次性、零值变更、3 文件 2 行/文件；需人类显式授权越过 §4.2.1 区段限制 |
| **B** | 转 f8 / W1-β 所有者 | 由 `message.subagent` 归属方按其节奏修复；f28 仅保留补丁与证据 |
| **C** | 登记残余 | 不修，C8 i18n 全局红作为已知残余保留，f28 不签收 |

> 本叶**不调用 question**；以上为返回给上层的闸门包文本。

## 五、第二轮复核（2026-11-04，C6/C45 并行叶完成后）

- 重跑命令：`python run_pnpm.py run i18n:check` → 原始输出 `i18n_check_rerun.txt`，**exit 1，红点不变**。
- 机械重定位：`i18n_analysis.json`（重跑覆盖）→ 3 个 locale **各仍只有 1 个**乱序对象 = **`message.subagent`**；f28 键 `messageMenubar.eureka` / `chat.topics.eureka` **found=true，parent_sorted=true**。
- 结论：**唯一红仍是他车道 f8 `message.subagent`**；本批 C6/C45 改动未引入新 i18n 红；补丁 `message_subagent_sort.patch` **仍未应用**（`git apply --check` 仍 exit 0）。
- **第三次确认（GN-004 T3 修正轮）**：再次重跑 `i18n:check` → 仍 exit 1；`i18n_analysis.json` 仍为 3 locale 各仅 `message.subagent`，f28 两键 `parent_sorted=true`。结论不变。

## 六、D1 canonical projection 收口（2026-11-05）

- 人类 2026-11-05 授权 J 组工具/测试面后，按 D1 落地 canonicalizer + 检查器 + 一次性规范化：`i18n:check` **红 → 绿**（exit 0）。
- 3 locale 的 `message.subagent` 键序由工具规范化（每文件 2 行 diff），**值零变更**（`sha256_value_sorted` pre=post，`content_oid` 变化为预期）。
- 机械化单测/红先证 24/24 通过；`i18n_analysis` 复算 `unsorted_object_count=0`。
- 详细证据 → `i18n_canonical_projection_20261105.md`；零值证明 → `i18n_canonicalization_20261105.json`。
- **`message_subagent_sort.patch` 未被应用**，已被 `pnpm i18n:check --fix` 等价取代；保留为历史证据。
- 本收口只覆盖 C8 的 i18n 子项，**不宣称 f28 整支闭合**。

