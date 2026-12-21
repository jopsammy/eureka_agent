# f28 C8 / URSL P3.1 —— i18n canonical projection（D1）证据

> 日期：2026-11-05
> 写面：J 组（`cherry-studio-v1.9/scripts/check-i18n.ts`、`scripts/sort.ts`、3 locale 一次性规范化）＋ f28 C8 证据/变更档
> 结论：D1 已落地；`i18n:check` 由红转绿；3 locale 值零变更（值哈希前后相等）。

## 一、改动

| 文件 | 改动 |
|---|---|
| `cherry-studio-v1.9/scripts/sort.ts` | 导出 `lexicalSort`；新增 `sortJsonKeys`、`assertLocaleValue`、`canonicalizeLocale`、`findDuplicateKeys`；`sortedObjectByKeys` 行为不变 |
| `cherry-studio-v1.9/scripts/check-i18n.ts` | 检查器改为「原文 === canonical(parse)」；保留结构（缺键/多键）检查；新增原文级重复键检查；新增 `--fix` / `--write`、`--dir`、`--base`；`main()` 加直接运行守卫（可被测试导入） |
| `zh-cn.json` / `en-us.json` / `zh-tw.json` | 一次性 canonical 规范化：仅 `message.subagent` 的 `cancelled`/`anchorPath` 换序（每文件 2 行 diff） |

**locale canonical form v1**（开发侧约定，非 `public/` 契约）：键按 UTF-16 code unit 字典序（`lexicalSort`）；2 空格缩进、LF、末尾恰好一个 `\n`；非 ASCII 不转义；禁止 null / boolean / float / 非安全整数；重复键直接失败。

## 二、一次性规范化零值证明

数据源：`i18n_canonicalization_20261105.json`（由 `canonicalization_proof_20261105.py` 生成，pre 快照 = `i18n_pre_20261105.json`）。

| locale | content_oid (pre) | content_oid (post) | value sha256 (sorted, pre=post) | 值零变更 | canonical 字节 | 规范后乱序对象 |
|---|---|---|---|---|---|---|
| zh-cn.json | `e79e06e0…0865` | `ee21e0b5…c1be` | `dfe39300…f462` | ✅ true | ✅ true | 0 |
| en-us.json | `9f01d89f…feec` | `65a38f3b…a46a` | `2b28c121…0810` | ✅ true | ✅ true | 0 |
| zh-tw.json | `7031d517…7781` | `6582bacd…be16` | `88d3911b…de24` | ✅ true | ✅ true | 0 |

判读：
- `content_oid` 必须变化（键序改变字节），值哈希必须不变（`json.dumps(..., sort_keys=True)` 口径）——3/3 满足。
- 字节数不变（230417 / 240605 / 232870）——仅换序，无增删。
- `unsorted_paths_before = ["message.subagent"]` → `unsorted_paths_after = []`——唯一乱序对象被消除。
- canonical 字节 == 文件原文 3/3——文件此后可由 serializer 直接生成。

## 三、验证结果

| 项 | 命令 | 结果 | 证据 |
|---|---|---|---|
| 规范化前 `i18n:check` | `python run_pnpm.py run i18n:check` | **红 / exit 1**（主模板未按字典序） | 既有 `i18n_check.txt`；本轮复跑确认 |
| 一次性规范化 | `pnpm i18n:check --fix` | exit 0；规范化 3 文件 | 终端输出（本轮） |
| 规范化后 `i18n:check` | `pnpm run i18n:check` | **绿 / exit 0**（`i18n 检查已通过`） | `i18n_check_after_canonical_20261105.txt` |
| `i18n_analysis` 复算 | `analyze_i18n.py`（输出改名） | 3 locale `unsorted_object_count = 0`；f28 两键 `parent_sorted=true` | `i18n_analysis_after_20261105.json` |
| canonicalizer/checker 单测 | `pnpm exec tsx …/verify_canonicalizer_20261105.ts` | 24 passed / 0 failed | `verify_pre_fix_20261105.txt` / `verify_post_fix_20261105.txt` |
| 既有 sort 单测回归 | `pnpm exec vitest run --project scripts scripts/__tests__/sort.test.ts` | 9 passed | `vitest_scripts_sort_20261105.txt` |
| scripts 类型面 | `pnpm run typecheck:node` | 与基线相同：仅 1 条 pre-existing `EurekaAgentService.R9BusContract.test.ts` 错误；**无 scripts 新错** | `typecheck_node_after_20261105.txt` |

> **scripts 类型面补充（2026-11-05 T2 回修）**：`scripts/tsconfig.cli.json(7,5): error TS5102`（`Option 'baseUrl' has been removed`）为本批 canonical 工作**之前即存在**的配置项，与 i18n canonicalization 无关；证据 `typecheck_scripts_20261105.txt`（仅此 1 条，EXIT_CODE=2）。`typecheck:node` 的 scripts 面另无新错。

## 四、红先证 / 器械自检

`verify_canonicalizer_20261105.ts` 内建两跑制：

| 判据 | RED（必须失败） | GREEN（必须通过） |
|---|---|---|
| checker 乱序 | 临时目录乱序 fixture → `ok=false`，`fixed=[]`（不写回） | `fix=true` → `ok=true`，两文件写入 canonical |
| canonical 字节 | 乱序原文 ≠ `canonicalizeLocale(parse)`（pre 态 `diff_lines=2`） | 修复后 `raw === canonical`（`diff_lines=0`） |
| 幂等 | — | 再检查 `ok=true` 且 `fixed=[]`；`canonicalize(parse(canonical)) === canonical` |
| 结构 | 缺键 → `缺少属性`；多键 → `多余属性` | 结构一致 → `ok=true` |
| 重复键 | `{"a":1,"a":2}` → 报 `a`；字符串内伪 key 不误报 | 无重复 → `[]` |

器械自检（观测动作确实发生）：
- 真实 locale dry scan 显示 pre 态 `diff_lines=2`（证明读到了真实文件且确有差异），post 态 `diff_lines=0`（证明 --fix 确实写入了）。
- `content_oid` 前后不同（证明确实改了字节）；值哈希相同（证明确实没改语义）。
- 检查器分别对临时 fixture 与真实目录运行，均产生可区分的红/绿。

## 五、残余 / 未越界声明

1. **仓库内单测未新增**：`scripts/__tests__/check-i18n.test.ts` 与 `sort.test.ts` 扩写不在 J 组列名内，本轮测试以证据域可执行 verifier（`verify_canonicalizer_20261105.ts`）承载；如需纳入 `pnpm test:scripts`，需人类授权该测试路径。
2. **`message_subagent_sort.patch` 已被 `--fix` 取代**（同为零值变更换序）；补丁未应用，保留作历史证据。
3. **`locale canonical form v1` 尚未登记到 `.trae/specs` / rules-3 邻域**（D4 建议项；本轮写面不含该路径）。
4. **D2（base-order 语义分组）未做**：本轮严格 D1 字母序。
5. **未改** `package.json`、其他 scripts、其他 cherry 文件、`public/`、dev/共享面；未 git 操作。
6. **不宣称 f28 整支闭合**——本文件只闭合 C8 的 i18n canonical 子项。
