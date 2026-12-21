# f24 包圆攻坚批 · GN-004 声明同步 E3 + W4 测试同步结果（gn004_sync_result）

> 执行者：f24 包圆攻坚批 W4+P3 执行者（模块5 声明面/测试面）
> 日期：2026-10-19
> 授权：人类已授权写面；变更档 = `.trae/documents/20261018_模块5_GN004声明E3同步.md`（本批回填见该档 §五）
> 纪律：只改 3+1 文件（GN-004_config.json + 三测试文件）；未动 runtime 核配置 / a3_declaration / public/** / 其他模块；未调用 question / GN-004；单次命令 ≤5min；无窗。
> 改前快照：`test_reports/f24/close_gap/presnap/`（本批 3 文件与 MANIFEST 逐字相符；`test_s3b_e2e.py` presnap 无快照，改前哈希另记，见 §1）

## 0. 交接状态（三段）

- **工程过程**：改前基线采红（7F/102P）→ W4 三测试文件按 E3 更新 → 红侧复采（更新后测试 × 旧 config：**11F/104P**，预期反事实）→ P3 同步 `GN-004_config.json` → 全绿复跑（**115P**）→ 红先证（反事实 R1~R5 全部如期红 + 正向 G1~G5 全过）→ f24 验证器复采（实测口径登记）→ 案卷落盘。
- **交接状态**：P3 = 已闭合（本批落盘）；W4 = 已闭合（本批落盘）；验证器口径 = 未闭合（登记，见 §3-3 / §6-1，属收口/A-08 批）。
- **最终结果**：模块5 `pytest modules/模块5_独立评测调度 -q` **115 passed / 0 failed**；验证器实测 **checks 23 / failed 3**（2 项既有 runtime 细则 + 1 项 P3 消解后 finding 翻红，逐项归因见 §3-3）。

## 1. 文件与指纹（SHA256）

| 文件 | 改前 | 改后（final） |
|---|---|---|
| `modules/模块5_独立评测调度/agent_config/GN-004/GN-004_config.json` | `9d5fc81f936006d21a084fcc73af415fbdf19300824c045bb032a0221c1aee36` | `045030db23afcda68622c809e0ba2ad31be30c1e877f22825002f7a8b21d9c91` |
| `modules/模块5_独立评测调度/test_gn004_config.py` | `b2c814200b37b015ba30e80e99c4affb85cc9d08bf200fe58e5e55ce74ce414d` | `64fc023e4ee1828a1c75fca3b442fa6b96223af85a193956b800be6c5e9d4a66` |
| `modules/模块5_独立评测调度/test_gn004_permissions.py` | `cf2f60b7f702083a9204e20421570c9efe091c63981faca4ac7993689acacc59` | `d93c58eff2f5a8229a51ba8c7c028eedcb2dfd2ef38aa48c06d813266365c0a9` |
| `modules/模块5_独立评测调度/test_s3b_e2e.py` | `9bc2d866831ddcb8c04fc77c4a2769e93e0916b92ed6c81beccb7fd6e0029053`（presnap 无快照，本批改前记录） | `410a4aa753731302fda66fbd4be35c5aa004545cfc151199bd4f45edcd0e5ffa` |

复算：`Get-FileHash -LiteralPath <file> -Algorithm SHA256`。
只读参照（确认未触碰）：`a3_declaration.py` = `cfec5dc810661ba28f3682d628adf0f7f7a151f2cd588c3f8b5e1f91299de8cf`；`OpenCodeKernelManager.ts` = `e930c5dbff6ed7b869d18bf44d708adb9c5bebae847aafd2a2c8a1ff5d11dd8e`。

## 2. 变更前后 diff 摘要

### P3 · `GN-004_config.json`（5 条 permissions → 12 条；findLast「越靠后越胜」口径）

```diff
 permissions:
 -  { write, "*",       deny }        # E3 删除：write * deny 兜底（平齐化）
 -  { delete, "*",      deny }        # E3 删除：delete * 全 deny
    { read, "*",        allow }       # 保留（前置）
    { write, "sandbox/**", allow }    # 保留（前置）
    { run, "*",         allow }       # 保留（前置）
 +  { write,  "sandbox/public/**", deny }   # E3 红线三条（deny 收尾压 allow）
 +  { write,  "public/**",         deny }
 +  { write,  ".anchors/**",       deny }
 +  { run,    "sandbox/public/**", deny }   # run 红线三条
 +  { run,    "public/**",         deny }
 +  { run,    ".anchors/**",       deny }
 +  { delete, "sandbox/public/**", deny }   # delete 红线三条（受保护路径而非全 deny）
 +  { delete, "public/**",         deny }
 +  { delete, ".anchors/**",       deny }
```

- 条目顺序 = task 指定序：read `*` allow → write sandbox/** allow → run `*` allow → write 三条 deny → run 三条 deny → delete 三条 deny（allow 在前、deny 收尾；sandbox/** allow 在前、sandbox/public/** deny 在后——deny 压宽域 allow）。
- `model` / `prompt_ref` / `tools` 未动；AgentConfig schema 合法（action ∈ {read,write,delete,run,*}；effect ∈ allow/deny）。
- 依据：E3 四落点之声明层口径（`a3_declaration.py:100-126`）+ 台账 §五 W4/P3 变更集。

### W4 · `test_gn004_config.py`

- 模块 docstring (b)/(d)：三族旧口径 → E3 口径。
- `TestGn004ConfigPermissions`：`test_write_target_output_deny` → `test_write_protected_paths_deny`（红线三条 + `write *` 不存在）；新增 `test_delete_protected_paths_deny`（受保护路径而非全 deny）、`test_run_protected_paths_deny`；顺序断言 `write * deny 先于 sandbox allow` → **`sandbox/** allow 先于 sandbox/public/** deny`**。
- `TestKernelAgentEntry.test_kernel_permission_three_families`：读 `**` → 读 `*`；写 `** deny` 兜底断言 → 无 `*`/`**` + sandbox allow + 红线三条 deny（write/edit 双键族）；bash `**` → `*` allow + 红线三条 deny；`delete == 'deny'` → delete 为受保护路径 deny dict。
- `TestKernelRuntimeLastMatchSemantics`：`test_catchall_deny_precedes_sandbox_allow` → `test_no_catchall_deny_in_write_edit`（兜底已删）；`test_runtime_semantics_non_sandbox_write_deny` → `test_runtime_semantics_protected_write_deny`（public/.anchors 相对/绝对四形态 deny）+ `test_runtime_semantics_non_protected_write_default`（非保护路径 None = 默认口径）；sandbox 写 allow 断言保持。**只断言 runtime 配置真实保证的项**——sandbox/public 写 deny 的核侧键序细则未纳入本类（见 §6-1）。

### W4 · `test_gn004_permissions.py`

- 探针 A：`write_modules/write_arbitrary/write_star_present/delete_denied/sandbox_exception_order`（旧兜底语义）→ `write_sandbox_public_denied` / `write_anchors_denied` / `write_non_protected_passthrough` / `no_write_star_deny` / `delete_protected_denied` / `sandbox_allow_before_protected_deny`。
- 探针 B：`test_run_protected_denied` 新增；`sandbox_write_not_denied_by_star` → `..._by_protected_denies`（E3 形态；断言强度不变：allow 且非 deny）。
- 探针 C/D（Geass/Homura）**未改**（回归面）。
- `TestKernelGn004PermissionInjection`（TS fallback 对账）：`test_read_and_bash_allow` 的 `bash:{'**':'allow'}` → 实际 E3 形 `bash:{'*':'allow','public/**':'deny','.anchors/**':'deny','sandbox/public/**':'deny'}`（O-CP2-2 已对齐）；read/write/edit/delete fallback 形断言保持并注明「S3b 窗口期兜底，生产由 existingAgents 编译收敛」（见 §6-3）。
- `TestDeclarationLayerCrossCheck`：`test_gn004_write_star_deny_read_star_allow` → `test_gn004_read_run_allow_and_sandbox_write_allow`（`write * deny` 断言反转为「不得存在」）；顺序测试 → `test_gn004_protected_redlines_declared`（GN-004 run 红线三条 + `*` 兜底组写红线三条在案）。

### W4 · `test_s3b_e2e.py`

- `TestNoMechanicalBehavior`：新增 `_strip_python_comments_and_docstrings`（ast 定位 docstring 行区间 + tokenize 剔 COMMENT；首行 `pass` 占位保语法），两扫描测试改为**剥离注释/docstring 后**扫描；**token 清单与本义不变**（未删 `escalat`、未白名单、未放宽）；新增 `test_strip_helper_removes_comments_and_docstrings_only`（器械自检：只去注释/docstring、不碰代码 token）。
- `TestThreeFamilyBoundary.test_gn004_write_produced_output_deny` → `test_gn004_write_protected_output_deny`（受保护三路径 deny + delete 受保护 deny；原 `modules/` deny、`delete x.txt` deny 为旧兜底语义，E3 已废止）。

## 3. 复跑结果（数字）

1. **改前基线**（`_w4_pre_baseline.txt`）：`7 failed, 102 passed in 1.24s`（与台账 L1-a-8 的 7F 逐项一致：config×3 / permissions×3 / s3b×1）。
2. **红侧复采**（W4 更新后测试 × 旧 config；`_w4_red_first.txt`）：`11 failed, 104 passed in 1.49s` —— 11F 全为 config 绑定的 E3 新判据对旧 config 的反事实（预期方向），无基建错误。
3. **全绿复跑**（P3 后；`_w4_green.txt`）：`115 passed in 0.86s`（109 基线 + 本批净增 6 用例）。
4. **f24 验证器**（`_w4_verifier_post.txt`）：**实测 `checks 23 failed 3`**（v2 脚本，非 30 项）：
   - `FAIL runtime_write_sandbox_public_deny` / `FAIL runtime_bash_public_deny` = **改前即红的既有 2 项**（`gn004_current_result.txt` 2026-10-18 22:08 已载 `checks 23 failed 2` 同两项；A 侧审计 `channelA/known_diffs.md §4.3-1` 已裁定「以文件实测为准；A-08 复核这 2 项 runtime 细则」）。均属 runtime 核配置口径（本批禁改），与 P3/W4 无关。
   - `FAIL finding_module_config_still_stale_write_star_deny` = **P3 消解后的预期翻红**（该行前提为「module5 仍为旧声明」；P3 落地后前提失效。验证器文件不在本批写面，归收口/A-08 批更新判据）。
   - 其余 20 项 PASS（含 `finding_module_config_has_sandbox_allow`、旧断言反证 6/6）。

## 4. 红先证记录（两跑制 + 反事实探针）

| 用例 | RED（反事实，期望 AssertionError） | RED 实测 | GREEN（真值） | GREEN 实测 | 判定 |
|---|---|---|---|---|---|
| R1 | 把 sandbox allow 断言写反（`write sandbox/verify.py == deny`） | AssertionError ✅ | `== allow` | 通过 ✅ | 非恒真 |
| R2 | 旧 `write * deny` 兜底断言 | AssertionError ✅ | 不存在 | 通过 ✅ | 非恒真 |
| R3 | 旧「非 sandbox 皆拒」（`notes/x.md == deny`） | AssertionError ✅ | `is None` | 通过 ✅ | 非恒真 |
| R4 | 剥离前 consumer 源码断言无 `escalat`（证明 strip 必要性） | AssertionError ✅ | 剥离后无 | 通过 ✅ | 非恒真 |
| R5 | runtime sandbox 写反写为 deny | AssertionError ✅ | `== allow` | 通过 ✅ | 非恒真 |

- 脚本：`test_reports/f24/close_gap/_w4_redfirst.py`（含器械自检：permissions=12 / runtime GN-004 载入 / consumer 字节数）；输出 `_w4_redfirst.txt`，`VERDICT: RED-FIRST PASS`，EXIT=0。
- 测试级两跑：红跑（§3-2：11F，全部为对旧 config 的反事实）→ 绿跑（§3-3：115P）。

## 5. 复算命令总表

```powershell
# 改前基线（期望 7 failed / 102 passed）
python -X utf8 -m pytest modules/模块5_独立评测调度 -q

# 红侧（更新后测试 × 旧 config，期望 11 failed / 104 passed）
python -X utf8 test_reports/f24/close_gap/_w4_recapture_red.py   # 自动：presnap 旧 config → 跑 → 恢复新 config → 校验哈希

# 全绿（期望 115 passed）
python -X utf8 -m pytest modules/模块5_独立评测调度 -q

# 红先证（期望 VERDICT: RED-FIRST PASS，EXIT=0）
python -X utf8 test_reports/f24/close_gap/_w4_redfirst.py

# f24 验证器（实测 checks 23 / failed 3，归因见 §3-3）
python -X utf8 test_reports/f24/close_gap/verify_gn004_current.py

# 哈希复算
Get-FileHash -LiteralPath "modules\模块5_独立评测调度\agent_config\GN-004\GN-004_config.json" -Algorithm SHA256   # 045030db…
Get-FileHash -LiteralPath "modules\模块5_独立评测调度\test_gn004_config.py" -Algorithm SHA256                     # 64fc023e…
Get-FileHash -LiteralPath "modules\模块5_独立评测调度\test_gn004_permissions.py" -Algorithm SHA256               # d93c58ef…
Get-FileHash -LiteralPath "modules\模块5_独立评测调度\test_s3b_e2e.py" -Algorithm SHA256                        # 410a4aa7…
```

## 6. 未闭合项 / 边界（登记，不掩盖）

1. **runtime 2 项细则（不属本批写面）**：`runtime_write_sandbox_public_deny`（运行时 `sandbox/** allow` 键位在 `sandbox/public/** deny` 之后 → 核 findLast 下 sandbox/public 写 = allow，即周期内 GN-004 核侧写 sandbox 草稿区未被 deny）与 `runtime_bash_public_deny`（bash 前缀锚定不对称，E3 档 §五-6 已标定；A3 词法拦截为主防线）——归 **A-08 复核**（known_diffs §4.3-1 已预登记）；修复须动 runtime 核配置/编译器（本批禁区）。
2. **A3 声明层同角落观察（新增登记）**：`a3_declaration` 具体组优先语义下，`GN-004 write sandbox/public/**` 单独求值 = **allow**（具体组 `sandbox/** allow` 命中即裁决、`*` 兜底组不参与）——与核侧 said 角落行为一致、与 E3 红线文案（「sandbox/public/** 非 Geass 写+删 deny」）不一致。证据：`_w4_a3_observe.py`（只读）。建议归 A-08 / 人类裁决（或 s0601 口径澄清），本批不动。
3. **TS fallback 观察项（GN-004 CP-F20-2）**：`OpenCodeKernelManager.ts` 的 GN-004 fallback 中 read/write/edit/delete 仍 S3b 形（bash 键 O-CP2-2 已对齐 E3）——生产形态由 Madoka 编译收敛（`existingAgents` 覆盖），fallback 仅窗口期兜底；不在 W4 写面，测试按实际形状对账并注明。
4. **「验证器 30/30」为台账旧文案**：实测 v2 脚本为 23 checks（`gn004_current_result.txt` 同载）；本批按实测口径记录，后续引用请以 §3-4 为准。

## 7. 产物与证据清单

| 产物 | 路径 |
|---|---|
| 本结果档 | `test_reports/f24/close_gap/gn004_sync_result.md` |
| 改前基线 / 红跑 / 绿跑 | `_w4_pre_baseline.txt` / `_w4_red_first.txt` / `_w4_green.txt` |
| 红先证脚本/输出 | `_w4_redfirst.py` / `_w4_redfirst.txt` |
| 红侧复采脚本（含 config 恢复校验） | `_w4_recapture_red.py`（新配置副本 `_w4_gn004_config_new.json`） |
| 验证器复采输出 | `_w4_verifier_post.txt` |
| 诊断脚本（只读） | `_w4_prehash.py` / `_w4_compile_probe.py` / `_w4_dbg_eval.py` / `_w4_a3_observe.py` / `_w4_ts_block.py` / `_w4_ts_block2.py` / `_w4_global_probe.py` |
| 改前快照 | `test_reports/f24/close_gap/presnap/` + `MANIFEST.txt` |
