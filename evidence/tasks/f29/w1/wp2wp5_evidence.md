# f29 WP2 + WP5 离线批 · 证据与三值

> 日期：2026-11-02 · 执行者：f29 WP2+WP5 离线执行者（GL-S5-W1-PLAN 委派）
> 范围红线：**未开 dev、未触核/桥、未做真实回合、未执行真实迁移、未执行真实配置切换**。
> 三值：**WP2 = `未闭合`**（通道 A 绿；通道 B `当前不可判定`）· **WP5 = `未闭合`**（通道 A 绿；通道 B `当前不可判定`）· **FC2/FC5 = `未闭合`**。

## 一、被测对象指纹（SHA256）

| 对象 | 路径 | SHA256 |
|---|---|---|
| 迁移对话框（新） | `cherry-studio-v1.9/src/renderer/src/components/Eureka/EurekaMigrationDialog.tsx` | `140e136d530271f14a70c14e37b62b8bcb6ab8ced5fa86194fdec4c380a957b3` |
| 迁移选择 schema | `.eureka/config/migration.schema.json` | `d185971166fc0e1ec21dddef60e386de4670c366c1a29ee6ddd1669b41c0ffe6` |
| 迁移选择样例 | `.eureka/config/migration.example.json` | `7f1ae56090f3b6c28dd5e6575b6ebf3b9e84750d7eb2e8906179bfb3b689c87f` |
| 设置 schema | `.eureka/config/settings.schema.json` | `0f7457453afc0f5674bfdc970b5e92183f9ed232c78bca36f89e493e86c1c8e5` |
| 设置样例 | `.eureka/config/settings.example.json` | `4baa80ab7a21b60cceed315539ca86f842b53bf5cce6431e6a97e8ac67471488` |
| 24 格矩阵 | `test_reports/f29/w1/wp5_scenario_matrix.md` | `3fcd4066edded2ae401d90ab15e0bb504bb7c6a2246c9c4106c32c59152be277` |

- 未写真实运行态：`.eureka/config/settings.json` 与 `.eureka/config/migration.json` **均不存在**（通道 A 负向断言之一）。

## 二、WP2（FC2）通道 A

| 项 | 结果 | 证据 |
|---|---|---|
| 汇总判定 | **33/33 绿**；RED 反事实 **33/33 抛 `AssertionError`** | `wp2_channelA.json` / `wp2_channelA_red.json` |
| schema 正例 | 全六项样例通过；子集样例（1 项）通过 | 同上 `valid.*` |
| schema 反例 | 10/10 拒绝（缺 `schema_version` / 版本越界 / `mode=executed` / 空 `pairs` / 未知对标物 `hooks` / 重复项 / 未知源 `vscode` / 空 `sources` / `source_policy=writable` / 越界键） | 同上 `invalid.*` |
| 枚举覆盖 | `definitions.pair.enum` = 六对标物且顺序与组件导出一致；`sources` = `trae|opencode`；`mode` = 仅 `pending`；`source_policy` 恒 `readonly` | 同上 + 组件测试 `schema.*` |
| 组件纯函数 | 52 项：多选增删/规范序/幂等/去重；空集不可确认；选择负载只含 `schema_version/mode/sources/pairs/source_policy`；未知项过滤；空源拒绝 | `wp2_dialog_test_green.json`（52/52） |
| 组件边界 | 源码无 `node:fs` / `writeFile` / `mkdir` / `child_process` / `exec` / `spawn` / `ipcRenderer` / `window.api` / `fetch(`；`onConfirm(` 仅 1 处调用、`onCancel?.(` 仅 1 处；确认按钮空选禁用；只读提示在位 | 同上 `src.*` |
| 红先证（两跑） | GREEN 52/52 通过；RED 52/52 反事实抛 `AssertionError`（判据非恒真） | `wp2_dialog_test_{green,red}.json` |
| **源只读** | `.trae`（4856 文件）与 `.opencode`（3882 文件）树指纹 **before == after**（含逐文件 SHA256） | `wp2_channelA.json` `source_fingerprints` |

### 2.1 通道 B 状态

- **`当前不可判定`**。FC2 的「迁移对账 + 拉起 `eureka-migration` 全自动迁移」需要 dev 实例 + 真实核新会话（VB-2）；本轮显式禁止。组件本轮**不执行迁移**（无 model、无写源），只输出结构化选择。
- 下一窗口触发路径：确认选择 → `onConfirm(selection)` → 写入 `.eureka/config/migration.json`（运行态，WP2 写）→ 按名拉起 `eureka-migration` → 六对标物逐项对账 → 复核源指纹不变。

### 2.2 环境干扰自登记（器械自检诚实记录）

- 首次运行（约 20:40:2x）出现 `source.trae-unchanged = false`；同一时刻 `.trae/specs/f25-*` 锚点 mtime 为 20:40:0x–20:40:15（疑似并行支线写入）。**本批进程对 `.trae/**` / `.opencode/**` 无任何写调用**（源码边界断言 + 只读实现）。
- 复跑（20:40:47 之后）两次均 `before == after`，故判为**外部并发写**干扰，非本批越界。结论以复跑证据为准；该格观测在首次运行中不成立 → 按 §4.13 只记「曾不可判定」，不记产品红。

## 三、WP5（FC5）通道 A

| 项 | 结果 | 证据 |
|---|---|---|
| 汇总判定 | **53/53 绿**；RED 反事实 **53/53 抛 `AssertionError`** | `wp5_channelA.json` / `wp5_channelA_red.json` |
| schema 正例 | 项目级样例、默认文档、全局 compat 文档全部通过 | 同上 `valid.*` |
| schema 反例 | 15/15 拒绝（缺版本 / `scope=workspace` / 类型错 / 未知迁移态 / 未知对标物 / 重复对标物 / `mask` 无迁移伴生 / `migrated` 空 `migrated_pairs` / 保守热加载空锚点 / 未知锚点模式 / 未知源 / 缺 `prompt_ref` / 类型错 / 越界 `governance` 键 / 越界顶层键） | 同上 `invalid.*` |
| 矩阵 | 24 行；列 7；空格 **0**；可运行 **16** / N/A **8**（N/A 全带理由）；四轴=2×2×2×3 且 **组合为完整笛卡尔积、无重复** | 同上 `matrix.*` |
| 优先级 | `project > global > default`（整文件生效）；断言不逐键混合（项目级 `naming`/`mask` 整体胜出） | 同上 `priority.*` |
| 治理档位负向 | schema 无 `governance`/`tier`/`governance_mode`/`madoka_tier` 属性；枚举无 `sage`/`frenzy`/`madman`/`贤者`/`疯狂`/`指挥`；样例亦无 | 同上 `negative.*` |
| 跨契约一致 | `settings.definitions.pair.enum == migration.definitions.pair.enum == 六对标物` | 同上 |

### 3.1 通道 B 状态

- **`当前不可判定`**。FC5 要求场景矩阵 24 格**逐格真实运行** + 开关不改代码可切 + 最小打搅负向断言，且 **V2b 语义冻结**为前提；本轮 V2b 未冻结、禁 dev/真实切换。矩阵已给出逐格「可运行期望」，执行窗口可逐格机判（加载清单 / token / settings 解析结果）。

## 四、L0 静态片（本批新增文件）

- `typecheck:web`（`node tsgo.js --noEmit -p tsconfig.web.json --composite false`，cwd cherry，经 Python subprocess）：**RC=2，2 条均为他支线既有红**（`R2C1DetailSafe.r2c1.test.tsx` 引 `clusterIso` 未导出成员），**本批文件 0 错误**。日志 `typecheck_web_wp2wp5.log`。
- `oxlint` 本批组件：**0 warnings / 0 errors**。

## 五、器械自检（观测动作确实发生）

| 自检项 | 证据 |
|---|---|
| 文件确实读取 | 组件 >2000 字符、schema >500 字符、矩阵 >2000 字符（`obs.*`） |
| 子进程确实运行 | `dialog_runs.green/red.returncode = 0`，且计数 52/52、52/52 |
| 矩阵确实解析 | `matrix.row-count-24`、ids 01–24、7 列（非空跑） |
| 判据非恒真 | 两套 RED 全量反事实抛 `AssertionError`（33/33、53/53） |
| 只读确证 | `.trae`/`.opencode` 树指纹 before==after（复跑） |

## 六、未闭合 / 阻塞

1. **通道 B ×2**（WP2 迁移实跑、WP5 场景实跑）→ `当前不可判定`；非产品红。
2. **V2b 未冻结** → WP5 执行窗口前置门未开。
3. **UI 接线未做**：`EurekaMigrationDialog` / settings 开关未挂载（挂点归 WP5 执行窗口 / 集成叶；本轮写面不含 `EurekaConfigSettings.tsx` 与 `SettingsPage.tsx`）。
4. **迁移运行态未写**：`migration.json` / `settings.json` 属执行态，本轮只交契约与样例。
