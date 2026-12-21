# f28 WP1 · 机制层能力语义与幂等（C2 叶）

- **批次**：`20261104_模块0_f28全量补干净.md`（人类 2026-11-03 裁「f28 不签收，全部补干净」）
- **叶**：C2（机制层能力语义 / 运行时幂等机制侧）
- **时间**：2026-11-04（首版；同日 C6 回填后收口复跑）
- **写面**：`modules/模块3_控制面闸门/`（新增文件 + 测试）、`.trae/specs/f28-capability-fusion/`（append-only）、`test_reports/f28/wp1_mechanism/`
- **未触碰**：`public/`、`opencode/`、cherry、模块0；未 git；未起 dev；未碰共享核 4096 / 桥 8770。

## 一、三值结论（C2 最终）

| 判据 | 三值 | 本轮达成 | 残余 |
|---|---|---|---|
| **C2 机制层能力语义** | **已闭合（机制侧）** | `capability_semantics.py`：12/12 能力逐项 `eureka_semantic` + `idempotency` + `key_source`；`SEMANTIC_VERSION` / `semantics_for` / `all_capabilities` / `validate_semantics`；纯函数、无 IO、无状态；**不 import 模块0** | 语义文本口径待组级 T3 / 人类确认；改动按 `SEMANTIC_VERSION` 升版 |
| **C2 幂等（机制侧判据）** | **已闭合（机制侧）** | 同输入两次同键；创意型不同 requestID 不同键；缺 target/requestID 稳定 `ValueError`（fail-closed）；键来源委托 `capability_keys.idempotency_key` | — |
| **C2 运行时重复触发 live** | **达成（C6 新码承接）** | 私有桥 28770（当前码）PASS：fork 同 key 同 child / 删除后新 child（liveness+tombstone）/ compact 同边界仅 1 条 compaction / revert 同 target 一致；8770 生产复跑正式 `BLOCKED(resource)`（compact 200 / fork 同 child 仅附带观测） | 8770 部署面仍旧码（tombstone/compact 边界键未部署）→ 归 **C6 部署面** |
| **C2 整体** | **未闭合（机制侧达成；运行时 live 由 C6 新码承接，8770 部署面未生效）** | 三面合并 | 按 GN-004 S2 统一口径；f28 整体闭合仍待组级 / GN-004 / 人类裁定；本叶不代签收 |

> **口径边界（如实登记）**：8770 pid 23848 启动于 14:23:42，早于本批 C6 改动（14:35/14:41），故 8770 只验证既有行为（fork 账本去重 + compact 200），**不验证** tombstone / compact 内容边界键。C2 的运行时判据以「当前工作区代码 + 私有桥 28770」为准；部署面残余归 C6。

## 二、通道 A（绿跑）

```powershell
python -m pytest modules/模块3_控制面闸门/test_capability_semantics.py -q
python -m pytest modules/模块3_控制面闸门 -q
```

- 语义测试：**26 passed, 2 skipped**（2 skipped = 红先证用例，正常绿跑跳过）。
- 模块3 全包回归：**379 passed, 4 skipped**。
- 证据：`pytest_green.txt`（含 2026-11-01 键派生旧证据 + 2026-11-04 首版 + C2 收口复跑 + 模块3 全包回归追加段）。

覆盖点：

1. 12/12 覆盖、无缺失/无多余；顺序与 `capability_keys.CAPABILITIES` 一致。
2. 分类快照 + `creative` ⟺ `CREATIVE_CAPABILITIES`、`requires_target` ⟺ `_TARGET_REQUIRED`。
3. `key_source` 唯一 = `模块3_控制面闸门.capability_keys.idempotency_key`。
4. 测试内交叉核对桥层 `CAPABILITY_ROUTES` 能力集合相等、`local` ⟺ 无核路由（生产不跨模块）。
5. **C6 实现核对**：`replay` 类 == `REPLAYABLE_CAPABILITIES − CREATIVE_CAPABILITIES` == `{compact}`；`revert` 为 `convergent` 且 ∉ 回放集合；`creative` == `{fork, branch, regenerate}`。
6. 重复触发幂等（机制侧）：同输入同键、创意型 requestID 区分、缺参稳定报错。
7. `validate_semantics` 的区分力：缺失/多余/错分类/错 target 标志/错 key_source 均 `AssertionError`。

## 三、红先证（两跑制 RED）

```powershell
$env:F28_SEMANTICS_RED="1"; python -m pytest modules/模块3_控制面闸门/test_capability_semantics.py -q -k red_first; Remove-Item Env:F28_SEMANTICS_RED
```

- 结果：**2 failed**（`AssertionError`），26 deselected（首版为 24 deselected）。
- 证据：`pytest_red_first.txt`（两段：首版 + C2 收口复跑）。
- 被反证判据：`validate_semantics` 对「语义缺失（删 export）」与「分类错误（fork → natural）」必须判红；红跑中故意断言「坏语义也能通过」，期望 `AssertionError` → 两跑同时成立，证明判据非恒真。

## 四、语义 ↔ 矩阵 / 桥层 / C6 一致性结论

| 核对面 | 结论 | 证据 |
|---|---|---|
| 能力集合 ↔ `capability_keys.CAPABILITIES` | **相等（12/12）** | `test_exactly_twelve_no_missing_no_extra` |
| `creative` ↔ `CREATIVE_CAPABILITIES` | **完全一致**（fork/branch/regenerate） | `test_creative_matches_capability_keys` |
| `requires_target` ↔ `_TARGET_REQUIRED` | **完全一致**（8 项） | `test_requires_target_matches_capability_keys` |
| 能力集合 ↔ 桥层 `CAPABILITY_ROUTES` | **相等**（测试交叉核对，生产不 import 模块0） | `test_capability_set_equals_bridge_routes` |
| `local` ↔ 桥层无核路由 | **完全一致**（唯一 local = export） | `test_local_capability_iff_no_kernel_route` / `test_export_is_the_only_local` |
| `replay` ↔ C6 `REPLAYABLE_CAPABILITIES` | **一致**：`replay == REPLAYABLE − CREATIVE == {compact}` | `test_replay_matches_c6_ledger` |
| `revert` ↔ C6 非回放 + 核语义收敛 | **一致**：`convergent` 且 ∉ `REPLAYABLE` | `test_revert_is_not_replayed_but_convergent` |
| 幂等键来源 | 唯一委托 `capability_keys.idempotency_key`（逐能力等值） | `test_derive_key_delegates_to_capability_keys` |

> **本次收口改动**：`compact` 分类由 `convergent` → **`replay`**（对齐 C6 内容边界键 + `dedupe=True` 的账本回放实现），语义文本同步写明「排除 compaction 消息的稳定指纹」。其余 11 项分类不变。

## 五、运行时幂等证据链接

- 文件：`runtime_idempotency_link.md`
- 状态：**已接 C6（2026-11-04）**。
- 逐能力证据：
  - **revert**：28770 → 同 target 两次 `revert.messageID` 一致；`unrevert` 后 `null`（`wp5_idempotency/live_28770.json`）。
  - **compact**：28770 → 同边界两次 `[200,200]`、compaction `0→1→1`、边界指纹不变；8770 → compact 200 `{"data": true}`（C3，`prod_8770_20261104/c3_compact.json`）。
  - **fork**：28770 → 同 key 同 child、删后新 child（liveness/tombstone）；8770 → 同 key 同 child + 账本行 0→1（`c6_fork_same_key.json`）。

## 六、交付文件

| 文件 | 性质 |
|---|---|
| `modules/模块3_控制面闸门/capability_semantics.py` | 新增（能力语义 + 幂等策略 + 校验；纯函数） |
| `modules/模块3_控制面闸门/test_capability_semantics.py` | 新增（26 绿 / 2 红先证；含 C6 核对） |
| `.trae/specs/f28-capability-fusion/note.md §二十三/§二十四` | append-only 令牌释放 + C2 收口 |
| `.trae/specs/f28-capability-fusion/tasks.md` | 台账行 `f28-c2-20261104` + `f28-c2-close-20261104` |
| `test_reports/f28/wp1_mechanism/pytest_green.txt` | 绿跑追加段 |
| `test_reports/f28/wp1_mechanism/pytest_red_first.txt` | 红先证证据（首版 + 收口复跑） |
| `test_reports/f28/wp1_mechanism/runtime_idempotency_link.md` | C6 运行时证据（已接 C6） |

## 七、残余 / 闸门包

1. **8770 部署面仍旧码**（无 tombstone / 无 compact 内容边界键）：归 **C6 部署面**残余；C2 判据以当前工作区代码 + 私有桥 28770 为准。部署生效需下一次 8770 受控重启（非本叶权限）。
2. **语义文本口径**：`eureka_semantic` 为机制层定义；若组级 T3 / 人类要求改写，按 `SEMANTIC_VERSION` 升版。
3. **跨进程 in-flight**：C6 已登记（单进程锁，多进程并发残余），不属 C2 机制语义面。
4. **无闸门包**（本叶无争议项；未调用 question）。
