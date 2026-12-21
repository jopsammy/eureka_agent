# E3 批 2-A 红先证（两跑制）证据档

> 2026-10-05 F20 E3 全平齐 L1 执行——AGENTS.md §4.13「红先证全案强制」两跑制：
> **RED = 新/改判据对未修改代码跑红（证明判据有区分力）+ GREEN = 声明层/编译器
> 改完后同套测试跑绿（证明产品行为对齐矩阵）**。原始输出全文 =
> `e3_batch2_red_run_raw.txt`（RED）与变更档 §六 L1 命令输出（GREEN）。

## 一、RED 跑（改测试、未改代码）

**复算命令**（cwd = `d:/eureka_agent`）：

```
python -m pytest modules/模块3_控制面闸门/test_a3.py modules/模块3_控制面闸门/test_madoka_compiler.py modules/模块3_控制面闸门/test_s3a_e2e_gates.py -q
```

**结果**：`17 failed, 126 passed`（无 collection error、无测试基建错误，全部失败均为
产品行为断言不符 = 判据对未修改代码有区分力）。

**17 红逐条归因**（判据 → 未修改代码上的实际行为 → 对应待改代码点）：

| # | 红用例 | 失败形态 | 指向的待改代码点 |
|---|--------|---------|-----------------|
| 1 | test_a3 TestDefaultDeclarations.test_gn004_write_passthrough_allowed | `deny != allow`（GN-004 write AGENTS.md 被拦） | a3_declaration.py `GN-004 write * deny` |
| 2 | test_a3 TestDefaultDeclarations.test_three_builtin_boundaries_real_intercept | `deny != allow`（GN-004 write 一般路径被拦） | 同上 |
| 3 | test_a3 TestE3FullAlignment.test_declaration_count_26 | `14 != 26` | a3_declaration.py 声明清单 |
| 4 | test_a3 TestE3FullAlignment.test_geass_run_public_allowed_and_anchors_denied | `deny != allow` | 新增 Geass run 属主例外 2 条 |
| 5 | test_a3 TestE3FullAlignment.test_homura_run_anchors_allowed_and_public_denied | `deny != allow` | 新增 Homura run 属主例外 2 条 |
| 6 | test_a3 TestE3FullAlignment.test_gn004_run_sandbox_allowed_and_protected_denied | `allow != deny`（GN-004 run public 未拦） | 新增 GN-004 run deny 3 条 |
| 7 | test_a3 TestE3FullAlignment.test_delete_redlines | `allow != deny`（delete 无声明） | 新增 delete 红线 6 条 |
| 8 | test_a3 TestE3FullAlignment.test_run_sandbox_broad_deny_narrowed | `deny != allow` | 删 `* run sandbox/** deny` |
| 9 | test_madoka_compiler TestCompiledStructure.test_agents_include_governance_and_primary | `general not found` | madoka_compiler.py extra_agents 默认值 |
| 10 | test_madoka_compiler TestWriteMonopoly.test_gn004_write_aligned_no_catchall_deny | `'*' unexpectedly found` | a3_declaration.py `GN-004 write * deny` |
| 11 | test_madoka_compiler TestE3FullAlignmentCompiled.test_six_agent_sections_and_general_explore_redlines | `general not found` | madoka_compiler.py extra_agents 默认值 |
| 12 | test_madoka_compiler TestE3FullAlignmentCompiled.test_no_bare_catchall_deny_in_compiled | `GN-004.write * deny` | a3_declaration.py `GN-004 write * deny` |
| 13 | test_madoka_compiler TestE3FullAlignmentCompiled.test_run_sandbox_broad_deny_narrowed_in_compiled | `'sandbox/**' unexpectedly found` | a3_declaration.py `* run sandbox/** deny` |
| 14 | test_madoka_compiler TestE3FullAlignmentCompiled.test_delete_redlines_compiled | `KeyError: 'delete'` | a3_declaration.py delete 红线 6 条 |
| 15 | test_madoka_compiler TestE3FullAlignmentCompiled.test_run_owner_exception_key_order | `'*' is not in list`（Geass.bash 无 allow catch-all） | 新增 run 属主例外声明 |
| 16 | test_madoka_compiler TestE3FullAlignmentCompiled.test_findlast_effective_semantics | `'deny' != None`（eureka.bash sandbox/run.py 被拦） | a3_declaration.py `* run sandbox/** deny` |
| 17 | test_s3a_e2e_gates TestGate6MadokaCompile.test_ruleset_isomorphic_with_declaration | `'*' unexpectedly found` | a3_declaration.py `GN-004 write * deny` |

**RED 侧反事实交叉验证**（判据非恒真、非恒假的补充证据）：

- 126 条绿（未改动的既有用例）继续通过 ⇒ 新判据未误伤既有行为面；
- 17 红全部落在「矩阵新格 vs 旧声明」差异点上，无一例因判据写法本身报错（无
  AttributeError/TypeError/SyntaxError，断言失败形态均为值不符或键不存在）⇒
  判据语法与求值路径有效；
- `test_findlast_effective_semantics` 的红落在**收窄格**（`sandbox/**` 宽拦截仍在），
  而判据中「GN-004 bash sandbox verify → allow」一格在旧代码上恰为绿（旧 `* run
  sandbox/** deny` + 声明层双条化使 `sandbox/** allow` 属主例外压过）⇒ 同一判据
  文件内红绿并存，证明判据逐格有区分力、非全恒红。

**附带实锤（红跑输出额外暴露、记入报告的声明层-核侧不对称新面）**：旧编译产物
`GN-004.bash = {public/** deny, .anchors/** deny, sandbox/** deny, sandbox/public/** deny,
* allow}`——`* allow` 排末位（声明层双条化属主例外规则的副产物），按核 findLast
「末条命中者胜」，旧编译产物下 **GN-004 核侧 bash 碰 public/ 实际为 allow**（声明层
U3 侧为 deny）。即 GN-004 的 run 红线此前在核侧从未真正生效——本次 E3 全平齐的
键序设计（catch-all 在前、deny 例外收尾）同时修复此潜伏缺口。

## 二、GREEN 跑（声明层 26 条 + 编译器 extra_agents/键序裁决改完后）

**复算命令**（同 RED，cwd = `d:/eureka_agent`）：

```
python -m pytest modules/模块3_控制面闸门/test_a3.py modules/模块3_控制面闸门/test_madoka_compiler.py modules/模块3_控制面闸门/test_s3a_e2e_gates.py -q
```

**结果**：`143 passed in 1.04s`——RED 侧 17 红全部转绿，126 绿零回归。

**改动点**（与 17 红一一对应）：

- `a3_declaration.py`：DEFAULT_DECLARATIONS 14 → 26 条（删 `GN-004 write * deny`、
  `* run sandbox/** deny`；新增 run 属主例外 8 条 + delete 红线 6 条；注释块与
  历史沿革同步）。
- `madoka_compiler.py`：`compile_ruleset`/`merge_into_opencode` 的 extra_agents
  默认值 `("eureka",)` → `("eureka", "general", "explore")`；**移除 merge 路径的
  `_order_catchall_first`（连 `_CATCHALL_PATTERNS`）**——原「统一 catch-all 提前」
  对「allow catch-all + deny 例外」属主例外组有破坏性且不可逆（重排破坏 merge
  幂等），键序唯一裁决收口于编译器分组插入顺序（兜底组在前 → 具体组在后 →
  同键具体弹起重插后移）。编译产物目标键序实锤：Geass.bash =
  `[public/** deny, sandbox/public/** deny, * allow, .anchors/** deny]`；Homura.bash =
  `[.anchors/** deny, * allow, public/** deny, sandbox/public/** deny]`；GN-004.bash =
  `[* allow, public/** deny, .anchors/** deny, sandbox/public/** deny]`；GN-004.write
  无 `*` 键（兜底 deny 三键展开在前、sandbox allow 三键展开在后）。

## 三、全量回归

```
python -m pytest modules/模块3_控制面闸门/ -q
```

**结果**：`326 passed in 2.29s`（基线 314 → +12，全部为本次 E3 新增/重写用例）。
