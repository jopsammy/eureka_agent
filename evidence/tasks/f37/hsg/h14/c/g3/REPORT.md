# H-14c · g3 文档生成与机械核验报告

> **组**：g3（8 篇）· **scope**：`f37/homura-s-gun` · **叶**：H-14c / g3（文档生成）
> **生成器**：`test_reports/f37/hsg/h14/c/tools/gen_documents.py`（只读，未修改）
> **写面**：`test_reports/f37/hsg/h14/documents/<g3 8 slug>.md` + `test_reports/f37/hsg/h14/c/g3/**`
> **三值状态**：**已闭合**（两校验器 PASS + 自检绿 + 红先证成立）

---

## 一、工程过程（已完成什么，按序）

1. **只读输入核对**：读 `c/assignments.json`（g3 = 8 slug，含 `f24-beta-final-freeze` 这一 deferred）、`c/tools/gen_documents.py`、`h01/draft/anchor.schema.json`；确认 `h14/a/inventory.json`、`h14/b/classification.json`、`h01/tools/check_h01.py`、`modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py` 均存在。
2. **生成**（建目录后单次执行）：
   `python gen_documents.py --group g3 --manifest .../c/g3/gen_result.json` → `count=8`，exit 0。
   - 生成器自报：`kind_counts = {closure:5, evidence:2, deferred:1}`，`family_counts = {state:6, craft:1, structural:1}`，`authority_kind_counts = {human:6, gn004:2}`，`support_counts = {supported:6, asserted:2}`。
3. **机械核验 · H-01**：`python h01/tools/check_h01.py --files <8 绝对路径> --json-out c/g3/h01.json` → `verdict=PASS`，8 文件 `violations=0`，exit 0（elapsed 0.336s）。
4. **机械核验 · H-02**：`python modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py <8 绝对路径> --timeout 60 --json-out c/g3/h02.json` → `verdict=PASS`，`files=8 claims=8 violations=0 block=0 hash_recomputations=24`，exit 0（wall 106.63ms）。
5. **器械自检**：`python c/g3/selfcheck_run.py` → `selfcheck.json`，`all_ok=true`，exit 0。
6. **红先证（两跑）**：`python c/g3/red_first_run.py` → `red_first.json`，RED 成立 + GREEN 成立，exit 0。
7. **本报告**：`REPORT.md`。

**未做的事（按指令回避）**：未改生成器；未为 4 个空目录建任何文档；未触碰 `.trae/**`、`.eureka/**`、`.anchors/**`、`public/**`、`modules/**`、其它组目录；无 dev / live / 共享核桥 / git / 网络 / 可见窗；全部命令单次 ≤5min。

---

## 二、交接状态（此刻在哪）

| 项 | 状态 |
|---|---|
| g3 生成（8/8） | 已闭合 |
| H-01 机械核验 | 已闭合（PASS，0 violations） |
| H-02 机械核验 | 已闭合（PASS，0 violations） |
| 器械自检 | 已闭合（8 docs / 8 blocks / 8 claims / 24 evidence 全绿） |
| 红先证两跑 | 已闭合（RED `H01-BODYHASH` exit 1；GREEN exit 0） |
| 未闭合项 | 无（g3 范围内） |

**接续入口**：g3 无残余。lead 可直接按 `c/g3/gen_result.json` 汇总 g3 计数；如需复跑，重跑 §一 第 2~6 步即可（生成器与两校验器均为幂等只读输入）。

---

## 三、最终结果（验证结论与产出物清单）

### 3.1 产出文档（8 个绝对路径）

1. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\f20-abort-and-subagent-tooling.md`
2. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\f21-ide-workbench.md`
3. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\f22-cross-branch-coordination.md`
4. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\f23-ac-paradigm-migration.md`
5. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\f24-beta-final-freeze.md`
6. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\f24-dual-channel-suite.md`
7. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\f25-eureka-planning-system.md`
8. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\f26-mode-switch-system.md`

### 3.2 计数（8/8；deferred 单独计）

| 指标 | 值 |
|---|---|
| docs | **8** |
| ` ```anchor ` 块总数 | **8**（每篇恰好 1） |
| claims 总数 | **8**（每篇 1） |
| body_hash 不符 | **0**（8/8 与自算逐篇相等） |
| evidence ref 检查数 | **24**（每篇 3 条，全部存在且 hash 相符） |
| evidence 失败 | **0** |
| **deferred（单独计）** | **1** — `f24-beta-final-freeze`（`kind=deferred`，`claim_type=evidence`，`status=unverified`，`authority.kind=human`/`supported`） |

**逐篇声明面（来自 `gen_result.json`）**

| slug | kind | claim_type | family | status | authority | support | body_hash |
|---|---|---|---|---|---|---|---|
| f20-abort-and-subagent-tooling | closure | closure | state | closed | human | supported | `sha256:d9d1a5fc25aba…` |
| f21-ide-workbench | closure | closure | state | closed | human | supported | `sha256:ebe4294a45ee2…` |
| f22-cross-branch-coordination | closure | closure | craft | closed | human | supported | `sha256:2fca16d999c35…` |
| f23-ac-paradigm-migration | closure | closure | structural | closed | human | supported | `sha256:61ebf813ab7cc…` |
| f24-dual-channel-suite | closure | closure | state | closed | human | supported | `sha256:b8f040c4ab8e8…` |
| f25-eureka-planning-system | evidence | evidence | state | declared | gn004 | asserted | `sha256:396e023a4d0f0…` |
| f26-mode-switch-system | evidence | evidence | state | declared | gn004 | asserted | `sha256:20e9d0e57b4c6…` |
| **f24-beta-final-freeze** | **deferred** | evidence | state | **unverified** | human | supported | `sha256:7dfb4d8a505be…` |

完整 64 位 body_hash 见 `h01.json`。

### 3.3 两校验器结论

| 校验器 | verdict | files | claims | violations | 备注 |
|---|---|---|---|---|---|
| `check_h01.py`（H-01） | **PASS** | 8 | — | **0**（8/8 文件 `rules=[]`） | `elapsed_s=0.336`，exit 0 |
| `anchor_validate.py`（H-02，L-01..L-08） | **PASS** | 8 | 8 | **0** | `block=0 warn=0 hash_recomputations=24 registry names=30 schema self_check=PASS`，exit 0 |

### 3.4 器械自检（`selfcheck.json`）

| 自检项 | 结果 |
|---|---|
| 8 篇全部存在 | ✅ 8/8 |
| 每篇恰好 1 个 ` ```anchor ` 块 | ✅ 8/8（观测动作确实发生：命中数 8 > 0，非"0 命中报绿"） |
| `claims` 长度 = 1 | ✅ 8/8 |
| `body_hash` 与自算「剔除块后正文 sha256（LF）」逐篇相等 | ✅ 8/8（mismatch=0） |
| evidence ref 文件存在且 hash 正确 | ✅ 24/24（failures=0） |
| `f24-beta-final-freeze.status == unverified`（未被写成 closed） | ✅ `f24_beta_status_unverified=true` |
| `all_ok` | **true**（exit 0） |

### 3.5 红先证（两跑，`red_first.json`）

- **方法**：复制 `f20-abort-and-subagent-tooling.md` → `c/g3/tmp/red_first_copy.md`；**仅在副本正文（anchor 块之前）插入一行**，anchor 块本身未改。
- **RED（反事实）**：`python check_h01.py --files tmp/red_first_copy.md` → `violations=1 rules=['H01-BODYHASH']`，**exit 1** → 符合期望。
- **GREEN（正向）**：`python check_h01.py --files documents/f20-…md`（原文件未动）→ `violations=0 rules=[]`，**exit 0** → 符合期望。
- **结论**：`H01-BODYHASH` 判据**非恒真**（有区分力），红先证成立。

### 3.6 异常清单

| # | 项 | 性质 | 处置 |
|---|---|---|---|
| A-1 | PowerShell 控制台打印中文 JSON 显示为乱码（`�оݷǺ���`） | 仅控制台代码页显示问题，UTF-8 文件内容正确（已 Read 复核） | 记观察，不修 |
| A-2 | `h02.json` 中 `registry.path` 显示为 `modules/ģ��13_…` | 校验器自身在 GBK 控制台下对 path 的显示编码瑕疵；registry 实际加载成功（`names=30`，`verdict=PASS`） | 记观察，不属 g3 缺陷、不改校验器 |
| A-3 | `f24-beta-final-freeze` 为 `claim_type=evidence` + `status=unverified` | **预期**（deferred 文档，指令明示勿"修正"） | 保持原样，已加专项自检守门 |
| A-4 | 4 个空目录（`f23-rules-reconciliation` / `f24-ac-skill-alignment` / `f25-prompt-methodology-unify` / `f26-s-cluster-generalization`） | 不在 assignments 清单内 | **未生成任何文档**（符合指令） |
| A-5 | `documents/` 目录内共存其它组已写文件（g1/g2/g4） | 并行叶正常产物 | 只读避让，未触碰 |

**无产品红、无流程红**；以上均为观察项。

---

## 四、复算命令（可独立复跑）

```text
python "test_reports/f37/hsg/h14/c/tools/gen_documents.py" --group g3 --manifest "test_reports/f37/hsg/h14/c/g3/gen_result.json"
python "test_reports/f37/hsg/h01/tools/check_h01.py" --files <8 绝对路径> --json-out "test_reports/f37/hsg/h14/c/g3/h01.json"
python "modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py" <8 绝对路径> --timeout 60 --json-out "test_reports/f37/hsg/h14/c/g3/h02.json"
python "test_reports/f37/hsg/h14/c/g3/selfcheck_run.py"
python "test_reports/f37/hsg/h14/c/g3/red_first_run.py"
```

## 五、g3 产物清单

| 文件 | 性质 |
|---|---|
| `c/g3/gen_result.json` | 生成器清单（8 行，含 kind/status/authority/body_hash/evidence） |
| `c/g3/h01.json` | H-01 机械核验输出（PASS） |
| `c/g3/h02.json` | H-02 机械核验输出（PASS） |
| `c/g3/selfcheck.json` | 器械自检（all_ok=true，deferred_count=1） |
| `c/g3/red_first.json` | 红先证两跑（RED `H01-BODYHASH` / GREEN 0 violations） |
| `c/g3/selfcheck_run.py` | 自检脚本（只读 8 篇 + gen_result.json） |
| `c/g3/red_first_run.py` | 红先证脚本（写 `c/g3/tmp/`，不改原文件） |
| `c/g3/tmp/red_first_copy.md` | 红先证副本（唯一被改动的文件，位于允许写面内） |
