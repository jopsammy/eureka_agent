# F37 旧扁平契约清理（flat_removal_20261103）

> 执行叶：S5 W1 · 公共契约清理（无 dev、无 git 提交）。
> 人类授权（2026-11-03）：**删除根级扁平 `public/schema/governance_event_log.schema.json`（1.0.0）**；`public/` 删除的唯一授权写者为 **Geass**。
> 总判：**删除完成；post 复验全绿**（`verification_post.json.pass = true`）。

---

## 一、删除前快照（pre）

| 项 | 值 |
|---|---|
| 旧扁平路径 | `public/schema/governance_event_log.schema.json` |
| 旧文件 sha256 | `8492736fb1cdc57d115d98232cdb3521a36ff50b15612dfeb49d0eb2a665ce8d` |
| 旧文件字节 | `2851` |
| 新权威路径 | `public/schema/governance_event_log/governance_event_log.schema.json` |
| 新文件 sha256 | `1b9dfcdfad7ad9e3e89570f7f61f25599bc251348be62d532f814a7121577223` |
| 新文件字节 | `4962` |
| manifest（删前） | generation `232`、`schema_sha=sha256:1b9dfcdf…`、`validate_manifest.ok=true` |

- 机器快照：`pre_snapshot.json`
- 全仓文件名扫描（含新路径文件名，供对照）：`grep_references_pre.txt`
- 精确旧扁平路径扫描（排除 data/证据/归档）：见下表与 `flat_refs_after_fix.txt`（清理后）

**删除前旧扁平路径引用分类（精确 `schema/governance_event_log.schema.json`）**

| 类别 | 位置 | 处理 |
|---|---|---|
| public 旧文件自身 | `public/schema/governance_event_log.schema.json:3`（`$id`） | 随文件删除 |
| 运行时 docstring | `modules/模块1_治理事件日志/u1_governance_ledger.py:7,72` | 已改为家族子目录 |
| 工具 docstring | `tools/ledger_audit.py:6` | 已改为家族子目录 |
| public docstring | `public/interface_stub/U1_governance_ledger.pyi:10` | **未改（public 文件，Geass 本批仅授权删除+CHANGELOG）** → 残余 |
| 测试字面量（公共路径） | `test_u0_governance_submission.py` / `test_a3.py` / `test_madoka_orchestrator.py` / `test_u4.py` / `test_s3b_e2e.py` | 已改为家族子目录 |
| 测试字面量（sandbox 路径） | `test_u0_governance_consumer.py:975`、`test_u0_governance_submission.py:450`、`test_a3.py:313` | **保留**（指向 sandbox 副本，非本次删除对象） |
| 历史/规划文档 | `.trae/specs/**` 共 14 处 | **保留**（非代码/配置，无运行时影响；历史/规划锚点） |

> 结论：删除前**无运行时/工具以旧扁平路径为加载面**。U1 两处 `_SCHEMA_PATH` 与 `tools/ledger_audit.py` 早已指向家族子目录（2026-11-03 P3b 批）。

---

## 二、Geass 执行（删除 + CHANGELOG）

| 项 | 结果 |
|---|---|
| task_id | `ses_e60bb0ff9ffeZIVl4vJ9SUAZ6v` |
| 删除 | 成功；删前复核 sha256 `8492736f…` / 2851 B 一致；`exists_now=False` |
| CHANGELOG | 在头部说明后、CH-HSG-1 条目前**纯追加**移除条目（6 行） |
| CHANGELOG 改后 | sha256 `e692fd9914faaf16469ab09aca77a2e058165fb3ced5c05ff65552d94277c197` / 57344 B / 247 行 |
| 既有条目零改动自证 | 剔除新增 6 行后 sha256 = `fa78cf3a813788a0478671ad2921fb102e8967ba4c688964467546cd4e711c36` = 改前原文件 |
| 改动的 public 文件 | 仅 2 项：删除旧扁平 1 项 + `public/schema/CHANGELOG.md` 1 项 |
| 其它 public 文件 | 未触碰（1.1.0 sha/字节不变；`U1_governance_ledger.pyi` 未写） |

原始返回摘要：`geass_return.md`。

---

## 三、删除后复验（post）

来源：`verification_post.json`（`pass=true`）、`post_h14_recheck.log`、`post_ref_fix_tests.log`。

| # | 检查 | 结果 |
|---|---|---|
| 1 | 旧扁平文件不存在 | `old_exists=false` |
| 2 | 新权威 1.1.0 不变 | sha256 `1b9dfcdf…` / 4962 B |
| 3 | manifest `schema_sha` = 1.1.0 sha | `true` |
| 4 | `validate_manifest.ok` | `true`（errors=[]） |
| 5 | manifest 对账 | generation `232`；`committed_bytes=5144964` = ledger bytes；rows 10,338 |
| 6 | B7 `_integrity_gate` | `("ok","")` |
| 7 | U1 strict | records 10,338；`strict=true`；`schema_drift=false`；manifest/current schema sha 均 `1b9dfcdf…`；`lines_valid=lines_total=10338`；`bad_lines=0`；`read_integrity_ok=true` |
| 8 | H-14 recheck | `verdict=PASS`；44/44；H-01=0；H-02=0；coverage 44/44；drift=0；伪 SUPPORTED=[]；伪造 authority=[]；fold A/B `equal=true` |
| 9 | CHANGELOG 既有条目 | 纯追加（`prior_entries_unchanged=true`） |
| 10 | 受影响测试 | 222 passed（5 个测试文件，2.86s） |

---

## 四、非 public 陈旧引用清理（可修则修）

| 文件 | 变更 | 行数 |
|---|---|---|
| `modules/模块1_治理事件日志/u1_governance_ledger.py` | docstring 旧扁平路径 → 家族子目录 | 2 |
| `tools/ledger_audit.py` | docstring 旧扁平路径 → 家族子目录 | 1 |
| `modules/模块0_核适配层/test_u0_governance_submission.py` | 公共扁平字面量 → 家族子目录 | 3 |
| `modules/模块3_控制面闸门/test_a3.py` | 公共扁平字面量 → 家族子目录 | 3 |
| `modules/模块3_控制面闸门/test_madoka_orchestrator.py` | 公共扁平字面量 → 家族子目录 | 2 |
| `modules/模块4_契约与校验器/test_u4.py` | 公共扁平字面量 → 家族子目录 | 5 |
| `modules/模块5_独立评测调度/test_s3b_e2e.py` | 公共扁平字面量 → 家族子目录 | 1 |

- 回归：`python -m pytest modules/模块0_核适配层/test_u0_governance_submission.py modules/模块3_控制面闸门/test_a3.py modules/模块3_控制面闸门/test_madoka_orchestrator.py modules/模块4_契约与校验器/test_u4.py modules/模块5_独立评测调度/test_s3b_e2e.py -q` → **222 passed**。
- 未触碰 cherry / 核 / 桥；未 git 提交；无自起常驻进程。

---

## 五、残余引用与需人类动作

1. **`public/interface_stub/U1_governance_ledger.pyi:10`**：docstring 仍写旧扁平路径。属 public 文件，本批 Geass 授权仅限「删除旧文件 + 追加 CHANGELOG」；建议人类追加授权后由 Geass 做单行 PATCH（或接受为历史注释）。
2. **`.trae/specs/**` 历史/规划文档**（14 处，如 `S阶段缝接表.md`、`工程目录拓扑.md`、`s1-activation/spec.md`）：仍提及旧扁平路径。非代码/配置、无运行时影响；是否刷新属文档 owner 决策（本叶未改）。
3. **sandbox 测试字面量**（3 处）：指向 `sandbox/public/schema/governance_event_log.schema.json`（sandbox 副本仍存在，2912 B），非本次删除对象，保留。
4. **F37 最终闭合**仍待 H-14f 人类审阅；本次清理**不宣称 F37 闭合**。

---

## 六、回滚

| 范围 | 动作 |
|---|---|
| 旧扁平文件 | 用 sha 精确匹配的证据副本复原到 `public/schema/governance_event_log.schema.json`（sha `8492736f…` / 2851 B）；已验证 4 份副本匹配：`test_reports/f21/r10/w10_2/red_env/...`、`test_reports/f21/r10/w10_5/red_env/...`、`test_reports/f21/r10/w8_bridge/red_env/...`、`test_reports/f31/vb-a/a04/fixtures/fake_public_missing_u0/schema/...` |
| CHANGELOG | 删除新增的「移除旧扁平」6 行块（剔除后 sha 应回到 `fa78cf3a…`） |
| 非 public 引用 | 按 `fix_refs.py` 反向替换（或从改前快照恢复） |
| manifest/账本 | 本次未改；无需回滚 |

---

## 七、产物清单

```
flat_removal_20261103/
├── README.md                     # 本文件
├── pre_snapshot.json             # 删前 sha/字节 + 全仓文件名扫描
├── grep_references_pre.txt       # 删前扫描原始命中（含新路径文件名，供对照）
├── grep_references_post.txt      # 删后扫描原始命中（同上口径）
├── post_snapshot.json            # 删后 sha/字节 + 扫描计数
├── flat_refs_after_fix.txt       # 精确旧扁平路径残留（分类核对）
├── verification_post.json        # 复验机器判据（pass=true）
├── post_h14_recheck.log          # H-14 recheck 原始输出
├── post_ref_fix_tests.log        # 受影响测试回归输出（222 passed）
├── geass_return.md               # Geass 返回摘要
├── scan_refs.py                  # 引用扫描工具（只读）
├── fix_refs.py                   # 非 public 字面量替换工具
├── verify_post.py                # 复验工具
└── find_rollback_copy.py         # 回滚副本 sha 校验工具
```
