---
timestamp: "2026-11-05 09:56:00"
issue_id: "模块0-20261105-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/scripts/sort.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/scripts/check-i18n.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/i18n/locales/zh-cn.json"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/i18n/locales/en-us.json"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/i18n/locales/zh-tw.json"
  - "d:/eureka_agent/test_reports/f28/w1/c7c8_20261104/i18n_canonical_projection_20261105.md"
  - "d:/eureka_agent/test_reports/f28/w1/c7c8_20261104/i18n_canonicalization_20261105.json"
affected_modules: ["f28", "cherry-toolchain"]
---

# i18n canonical projection（D1）

## 第一章：问题分析

### 问题现象

`cherry-studio-v1.9` 的 `i18n:check` 长期 exit 1：报「主模板文件 zh-cn.json 的键值未按字典序排序」。唯一红点 = `message.subagent` 顶层对象中 `cancelled` 排在 `anchorPath` 之前；zh-cn / en-us / zh-tw 各 1 处。

### 影响范围

- 阻断 f28 C8「双通道全绿」的 i18n 子项；
- 任何车道在该对象内新增合法 key，都可能制造全局红（跨区段不变量 vs 按区段切分写面的结构矛盾）；
- 回退/缓存证据缺少稳定的 `content_oid` 口径。

### 根因分析

1. 检查器 `isSortedI18N` 把「规范字节」与「手写顺序」混同：只有尺子，没有 canonical 生产者；
2. 检查器只判红，不提供 `--fix` / 写回路径；
3. `checkDuplicateKeys` 在 `JSON.parse` 之后遍历对象，而解析已静默合并重复键，实际永远不会发现重复键。

## 第二章：修复方案

- **D1 canonical projection**：新增 `canonicalizeLocale(parsed) -> bytes` 作为唯一规范生产者；`i18n:check` 改为「原文 === canonical(parse)」，保留结构（缺键/多键）检查。
- **canonical form v1**：键按 `lexicalSort`（UTF-16 code unit）；2 空格缩进；LF；末尾恰好一个 `\n`；非 ASCII 不转义；拒绝 null / boolean / float / 非安全整数；重复键直接失败。
- **修复路径**：`pnpm i18n:check --fix`（仅规范化键序/格式，不做结构 sync）；`i18n:sync` 仍负责结构同步。
- **重复键**：在原文上做轻量结构扫描（区分 key 位置与字符串值），不依赖 `JSON.parse`。
- **一次性规范化**：仅 3 locale 的 `message.subagent` 换序，值零变更。

### 替代方案与否决理由

| 方案 | 否决理由 |
|---|---|
| 仅应用 `message_subagent_sort.patch` | 只修实例；同类红会随任意车道插入复发 |
| 改 `isSortedI18N` 为集合等价（C） | 放弃确定性字节 / diff 纪律，与 F38 canonical 方向冲突 |
| base-order 语义分组（D2） | 一次性大 diff，需重新定义 base 权威顺序，不适合本轮 |

### 风险评估

- 一次性规范化会改变 `content_oid`（预期）；已用值哈希证明语义零变更。
- `--fix` 写回仅显式命令触发，CI 默认只检查不写回。
- 非 `public/` 契约，**不需要 s0601**。

## 第三章：实现步骤

- [x] `scripts/sort.ts`：导出 `lexicalSort`；新增 `sortJsonKeys` / `assertLocaleValue` / `canonicalizeLocale` / `findDuplicateKeys`（`sortedObjectByKeys` 行为不变）
- [x] `scripts/check-i18n.ts`：canonical 字节比较 + 原文重复键 + `--fix`/`--write`/`--dir`/`--base` + 直接运行守卫
- [x] 证据域 verifier：`test_reports/f28/w1/c7c8_20261104/verify_canonicalizer_20261105.ts`（canonicalizer/checker 24 断言 + 红先证）
- [x] 一次性规范化：`pnpm i18n:check --fix` → 3 locale 写入 canonical 字节
- [x] 验证：`i18n:check` 绿；`i18n_analysis` 复算 0 乱序；`vitest scripts/__tests__/sort.test.ts` 9/9；`typecheck:node` 无 scripts 新错

## 第四章：预期效果

### 验证方式

- `pnpm run i18n:check` → `i18n 检查已通过`（exit 0）；
- `i18n_canonicalization_20261105.json`：`value_identical=true`、`canonical_bytes_equal=true`、`no_unsorted_after=true`（3/3）；
- verifier：24 passed / 0 failed（RED 乱序必红、GREEN `--fix` 必绿、幂等、结构、重复键）；
- 既有 `sort.test.ts` 9/9 通过（后向兼容）。

### 回滚方案

- 回滚脚本：恢复 `sort.ts` / `check-i18n.ts` 改前版本；locale 用 `i18n_pre_20261105.json` 记录的 `content_oid` 对应字节恢复（或还原到 pre 快照）。
- 回滚后 `i18n:check` 会回到红（预期），不影响运行时。

## 残余

1. 仓库内单测（`scripts/__tests__/check-i18n.test.ts`、`sort.test.ts` 扩写）不在 J 组列名内，本轮以证据域 verifier 承载；纳入 `pnpm test:scripts` 需额外授权。
2. `locale canonical form v1` 尚未登记到 `.trae/specs` / rules-3 邻域（D4 建议；本轮写面不含该路径）。
3. D2（base-order 语义分组）未做。
4. 只闭合 f28 C8 的 i18n 子项，不宣称 f28 整支闭合。
