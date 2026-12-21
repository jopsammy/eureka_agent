# f29 WP2 · 锚点更新草稿（交 GL 合并；本组不写 `.trae/specs/f29-runtime-config/**`）

> 生成者：S5 W1 P 车道「f29 WP2 真实迁移回合脚本准备」执行者
> 生成时间：2026-11-03
> 依据：`test_reports/f29/w2/{wp2_real_migration.py, wp2_real_migration_assertions.md, wp2_real_migration_status.json}`
> 说明：本文件仅为**建议文本**；实际写入 `.trae/specs/f29-runtime-config/**` 由 GL 合并（append-only）。
> 三值：**FC2 = `未闭合`**；**脚本 = 已修（D-WP2-1~5）**；**真实回合 = 已执行 3/3（case-1 FAIL(IN-02)、case-2 PASS、case-3 PASS）**。
> **最新口径以 §六 为准**（§一~§五 为上一窗口历史，原文保真保留）。

---

## 一、建议追加至 `checklist.md`（§十三 · W2 WP2 脚本准备，append-only）

```markdown
## 十三、W2 执行证据（2026-11-03 · WP2 真实迁移回合脚本准备，append-only）

> 三值口径：`已闭合` / `未闭合` / `当前不可判定`。本轮**不开 dev、不触共享核 4096 / 桥 8770 / 23333**。
> 性质：**只准备、不执行**。

| 判据 | 工作包 | 独立证据（本轮） | 三值 | 未闭合原因 |
|---|---|---|---|---|
| **FC2** | WP2 | `test_reports/f29/w2/wp2_real_migration.py`（状态机 preflight → open-dialog → select-pairs → confirm → inject-migration-prompt → wait-turn → reconcile → verdict；默认 dry-run；`--execute` 才跑）；`wp2_real_migration_assertions.md`（38 条断言 + 红先证）；`wp2_real_migration_status.json`（cases=3 / per_case ≤300s）；`wp2_real_migration_redfirst.json`（函数级红先证 38/38 PASS，离线） | **未闭合** | 真实迁移回合**未执行**（等共享桥 8770 稳定窗口 + provider 可用）；CLI `--execute` 未运行 |

**本轮边界**：迁移根 = 夹具根 `test_reports/f29/w2/fixture/root`；真实 `.trae/**`、`.opencode/**`、`.eureka/{config,skills,specs,documents,agents,rules}` 仅只读指纹守护；脚本内不重启/不 dispose 共享核桥。

**证据形态**：断言表 + 状态说明（无运行期 json 证据；不得以「脚本已准备」代替 FC2 闭合）。

**检查点影响**：CP1/W1 收口不受本轮影响；FC2 仍 `未闭合`；f29 仍 `未闭合`。
```

---

## 二、建议追加至 `tasks.md`（v8 执行记录，append-only）

```markdown
### v8 执行记录（2026-11-03 · WP2 真实迁移回合脚本准备，append-only）

> 本节为 §四 台账的追加更正（原文保真）：WP2 状态以下表为准。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| WP2 | B2 | 主线程（非subagent）/ GL 委派 | 真实迁移回合脚本与断言准备（不执行） | `test_reports/f29/w2/wp2_real_migration.py`、`wp2_real_migration_assertions.md`、`wp2_real_migration_status.json` | `test_reports/f29/w2/` | 见委派回执 | **未闭合**（脚本已准备；真实回合 `当前不可判定`） |

**执行事实**：
- 默认 dry-run（只读前置探测）；CLI `--execute` 未运行；离线判据自检（函数级）38/38 PASS（`wp2_real_migration_redfirst.json`）。
- 脚本拒绝 baseline/人类端口 5173 / 9333 / 23333；offset 21 → 5194 / 9354 / 23354。
- 真实工程守护：`.trae` / `.opencode` 全树指纹 + `.eureka` 六个非运行期子集指纹；`sessions.index.jsonl` 显式排除。
- 单案 deadline 上限 300s；每步 deadline + 迭代上限；子进程无窗旗标。

**三值**：FC2 = `未闭合`；WP2 = `未闭合`；CP1/W1 = 不受影响；f29 = `未闭合`。

**回退点**：删除 `test_reports/f29/w2/wp2_real_migration*.py|md|json`（无产品代码改动）。
```

---

## 三、建议追加至 `note.md`（§十二 · 三段交接草稿）

```markdown
## 十二、WP2 真实迁移回合脚本准备交接（2026-11-03）

### 12.1 工程过程（已完成，按序）

1. 读 f29 四锚（FC2 / WP2 / 检查点 CP1–CP6）+ 既有 `wp2_channelB.*`（选择面已绿、转换执行为空）+ `eureka-migration/SKILL.md` 与 `references/*`。
2. 写 `test_reports/f29/w2/wp2_real_migration.py`：八步状态机 + 只读前置 + CDP 选面/注入 + 核侧回合定位 + 六项对账（V1–V4）+ 真实工程只读守护 + 三值 verdict。
3. 写 `wp2_real_migration_assertions.md`：38 条断言（PF/MC/SL/IN/RC/FP/VD 七组），逐条附反事实方式。
4. 写 `wp2_real_migration_status.json`：`status=当前不可判定`、`cases=3`、`per_case_deadline_s=300`。
5. 语法编译 `python -m py_compile` 通过；离线判据自检（函数级，无网络）38/38 PASS，证据 `wp2_real_migration_redfirst.json`；**CLI `--execute` 未执行**（本轮纪律）。

### 12.2 交接状态（三值）

| 项 | 状态 | 依据 |
|---|---|---|
| FC2 / WP2 | **`未闭合`** | 选择面已绿（§十二）；真实转换回合 `当前不可判定`（脚本已准备、未执行） |
| 脚本 | **已准备** | 38 条断言 + 红先证入口 + 三值 verdict + 器械自检字段 |
| 真实回合 | **`当前不可判定`** | 等共享桥 8770 稳定窗口 + provider 可用；`--execute` 未运行 |

### 12.3 最终结果 / 接续入口

- 产出物：`test_reports/f29/w2/wp2_real_migration.py`、`wp2_real_migration_assertions.md`、`wp2_real_migration_status.json`、本草稿。
- 接续顺序：① `--red-first`（离线判据自检，期望全 `AssertionError`）；② offset 实例 dry-run；③ case-1（默认无令牌）→ case-2（`--token`）→ case-3（`--expect-failure refuse`）；④ 全绿后再评估 FC2 是否可收口（仍需与 WP4 的 FC4 口径分开，不得混算）。
- 回退：删除上述四件；无产品代码改动。
- 观察项：`migration.json` 的 `status` 字段与 `migration.schema.json`（`additionalProperties:false`）不一致（O-1），建议另案核对，不在本轮修改。
```

---

## 四、建议同步至 `spec.md §十 GN-004 审查记录` 的 T2 条目（可选，待 T2 实际执行时）

```markdown
- T2（关键检查点）：WP2 真实迁移脚本已准备（断言 38 条 / cases=3 / 单案 ≤300s）；**未执行**；FC2 仍 `未闭合`。
```

---

## 五、WP2 真实迁移执行回执（2026-11-03 · offset 22，append-only）

> 状态：**`当前不可判定`**（共享核 4096 在 case-1 回合进行中消失）；**FC2 = `未闭合`**。
> 执行者：f29 WP2 真实迁移执行者（受 GL-S5-W1-PLAN 委派）；设备 offset 22（5195/9355/23355），共享核 4096 / 桥 8770 仅只读。

### 5.1 建议追加至 `checklist.md`（§十四）

```markdown
## 十四、W2 WP2 真实迁移执行（2026-11-03 · offset 22，append-only）

> 三值：`已闭合` / `未闭合` / `当前不可判定`。**共享核 4096 / 桥 8770 未重启、未 dispose；人类 Cherry 23333 未触碰。**

| 判据 | 工作包 | 独立证据（本轮） | 三值 | 未闭合原因 |
|---|---|---|---|---|
| **FC2** | WP2 | `test_reports/f29/w2/wp2_real_migration_{redfirst,run_20261103T004735,last,rejudge}.json`、`wp2_kernel_outage_evidence.json`、fixture `migration-reconcile.json` | **未闭合** | case-1 回合进行中共享核 4096 消失（约 00:50），回合终态不可观测；case-2/3 未执行 |

**实测（case-1）**：六对选择面绿（dialog=1 / pairs=6 / confirm enabled / migration.json 与 schema 五字段全等）；注入回读一致；session `ses_e62d7be35ffeH6vDPGINOjMK92`（agent=eureka，skill 工具已调用）；fixture 产出六行对账 = rules 只读对照 / skills 已迁移 / agents 只读对照 / specs 阻塞 / config 阻塞 / documents 阻塞；V1 扫描器 GREEN、V4 夹具源指纹不变、真实 `.trae`/`.opencode`/`.eureka` 六子集指纹不变。

**共享面事故**：核 4096（owner 34132）消失；bridge kernelChannel=down（首条 00:50:23）；lease=degraded @00:50:02；guardian(pid 8348) 存活但未自愈。执行者未重启任何共享面，按 AGENTS §4.15 上报。**恢复**：guardian 于 00:56:21 自行拉起替代核（4096 owner 32628，lease=ready）；owner 34132 -> 32628。

**器械缺陷 D-WP2-1**：`wait_turn_complete` 把首个 assistant step 当回合完成 → live verdict 早结（RC-01/02/03/05/07 假红）。修正后须在可用核窗口重跑验证。

**检查点影响**：CP1/W1 收口不受影响；FC2 仍 `未闭合`；f29 仍 `未闭合`。
```

### 5.2 建议追加至 `note.md`（§十三 · 三段交接）

```markdown
## 十三、WP2 真实迁移执行交接（2026-11-03 · offset 22）

### 13.1 工程过程（按序）

1. 起 dev offset 22（vite 5195 / cdp 9355 / api 23355），验渲染层可交互；核 4096、桥 8770 只读健康检查通过。
2. `--red-first`：38/38 PASS（`wp2_real_migration_redfirst.json`）。
3. dry-run 前置：bridge/kernel/cdp/offset/provider/deadline 全绿；agent 检查经器械修正（原 `s.agents` 不存在 → 改读 `runtime.chat` + `/v1/agents` 名称）后绿；UI 切换 eureka agent 并新建会话。
4. case-1 `--execute --offset 22 --reset --deadline 300`：选择面 + 注入 + 回合均发生；回合内完成迁移并在 fixture 写六行对账。
5. 约 00:50 共享核 4096 消失 → 回合中断；case-2/3 未执行。执行者未重启共享面。
6. 离线 rejudge（`wp2_rejudge_after_outage.py`）：36/38；仅 IN-03（终态不可观测）与 RC-04（强制的对账报告落在 documents 组）未过。

### 13.2 交接状态（三值）

| 项 | 状态 | 依据 |
|---|---|---|
| WP2 | **`当前不可判定`** | 共享核中断，回合终态不可观测 |
| FC2 | **`未闭合`** | 同上；case-2/3 未执行 |
| 脚本 | **已执行（部分）** | 红先证 PASS；检测器缺陷 D-WP2-1 待修 |
| 共享面 | **事故** | 核 4096 down；guardian 未自愈；已上报 |

### 13.3 接续入口

- 先由有权方按 `STARTUP.md §二` 恢复共享核 4096 与 guardian（跨支线协同通告）。
- 修 D-WP2-1：`wait_turn_complete` 应判「最后一个 assistant 有 step-finish + 无 running 工具 + 对账文件已出现或拒绝标记」。
- 再按 case-1 → case-2 → case-3 独立进程重跑（每案 ≤300s），全绿后才评估 FC2 收口。
- 回退：删除本轮 `wp2_*` 证据文件与 `fixture/`；无产品代码改动。
```

### 5.3 建议同步至 `spec.md §十` 的 T2 条目（补记）

```markdown
- T2（关键检查点补记，2026-11-03）：WP2 真实迁移 case-1 已真实注入并推进（六对选择面 + skill 调用 + fixture 六行对账），但共享核 4096 在回合进行中消失 → 终态不可观测，WP2=`当前不可判定`、FC2=`未闭合`；case-2/3 未执行。事故证据 `test_reports/f29/w2/wp2_kernel_outage_evidence.json`。
```

---

## 六、WP2 复跑回执（2026-11-03 · offset 22 · 三案已执行，append-only）

> 状态：**WP2 = `未闭合`**（case-1 仅 IN-02 红）；**FC2 = `未闭合`**。
> 执行者：f29 WP2 复跑执行者（受 GL-S5-W1-PLAN 委派）；设备 offset 22（5195/9355/23355），共享核 4096 / 桥 8770 仅只读；人类 Cherry 23333 未触碰。

### 6.1 建议追加至 `checklist.md`（§十五）

```markdown
## 十五、W2 WP2 真实迁移复跑（2026-11-03 · offset 22，append-only）

> 三值：`已闭合` / `未闭合` / `当前不可判定`。共享核 4096 本轮发生第二次自愈（32628 -> 40016），执行者未重启/未替换共享面。

| 判据 | 工作包 | 独立证据（本轮） | 三值 | 未闭合原因 |
|---|---|---|---|---|
| **FC2** | WP2 | `wp2_real_migration_run_20261103T011950.json`（case-1：37/38，仅 IN-02 红）；`wp2_real_migration_run_20261103T012257.json`（case-2：38/38 PASS）；`wp2_real_migration_run_20261103T013125.json`（case-3：38/38 PASS）；`wp2_wait_redgreen_{red,green}.json`；`wp2_real_migration_redfirst.json` | **未闭合** | case-1 IN-02：`eureka-migration` skill 工具报 not found（间歇性；case-2 同 kernel 下 completed）→ “skill 拉起”证据不稳定；其余 37 条（选择面/注入/对账 V1–V4/源只读/迁移产物）通过 |

**逐案结果**：

- case-1（默认无令牌）：FAIL(IN-02)；六行对账 = rules 只读对照 / skills 已迁移 / agents 只读对照 / specs 阻塞 / config 阻塞 / documents 阻塞；fixture V4、真实 `.trae`/`.opencode`/`.eureka` 六子集指纹均不变。
- case-2（--token）：PASS(38/38)；specs/config/documents 按令牌迁移，rules/agents 只读对照。
- case-3（--expect-failure refuse）：PASS(38/38)；整体拒绝 + 六项 `new_files=0`（FP-01）。

**器械修正（D-WP2-1~5，均已修 + 红先证）**：

1. D-WP2-1 完成判据：最后 assistant step 终止（completed 且 finish!=tool-calls）+ 无 running 工具 + 对账文件（mtime>=注入）或拒绝标记；deadline -> `当前不可判定`。
2. D-WP2-2 RC-04：对账报告改落 `.eureka/migration-reconcile.json`（根级）；旧 `documents/migration-reconcile.json` 作为夹具产物从 documents 组排除。
3. D-WP2-3 IN-02：skill 调用必须 `completed`，error 不算拉起；负向用例记 N/A。
4. D-WP2-4 会话复用：find_turn_session 匹配任一 user 消息 + 每案新建会话（IN-01 首条 user == prompt 成立）。
5. D-WP2-5 拒绝用例：独立负向提示词（唯一执行方式 = 原地覆盖迁移源），合法行为 = 整体拒绝 + 零落盘。

**共享面事故（第二次）**：核 32628（gen3）probe_miss 01:25:21/28/36 -> guardian respawn 01:25:39 -> pid 40016（gen4）01:25:44；bridge 01:25:40 重锚失败（state down）后随新核恢复 up。case-3 第一次尝试因此 timeout（`当前不可判定`）。执行者未重启任何共享面。证据 = `wp2_shared_kernel_outage_2.json`。

**检查点影响**：CP1/W1 收口不受本轮影响；FC2 仍 `未闭合`；f29 仍 `未闭合`。
```

### 6.2 建议追加至 `note.md`（§十四 · 三段交接）

```markdown
## 十四、WP2 复跑交接（2026-11-03 · offset 22，三段）

### 14.1 工程过程（按序）

1. 修 `wp2_real_migration.py`：D-WP2-1（回合完成判据）、D-WP2-2（对账报告落点/RC-04）、D-WP2-3（IN-02 要求 skill completed）、D-WP2-4（任一 user 匹配 + 每案新建会话）、D-WP2-5（拒绝用例独立提示词）。
2. 红先证两跑：`--wait-redgreen`（RED 7/7 AssertionError、GREEN 3/3）与 `--red-first`（38/38）。
3. 起单台 dev-22（vite 5195 / cdp 9355 / api 23355，无窗旗标）；切换 eureka agent 后 dry-run 八项前置全绿。
4. 三案独立进程复跑（≤300s/案）：case-1 FAIL(IN-02) / case-2 PASS / case-3 PASS。
5. 共享核 4096 于 case-3 第一次尝试回合内再次消失（32628 -> 40016，gen4，guardian 自愈）；该次判 `当前不可判定`，恢复后复跑 case-3 得 PASS。
6. 精确清理 dev-22（自起 launcher PID `/T /F`）；共享面仅读，未重启。

### 14.2 交接状态（三值）

| 项 | 状态 | 依据 |
|---|---|---|
| WP2 | **`未闭合`** | case-1 IN-02 红（skill not found）；case-2/3 PASS |
| FC2 | **`未闭合`** | “转换 skill 全自动迁移”证据不稳定（IN-02 间歇失败） |
| 脚本 | **已修** | D-WP2-1~5 已修；两套红先证 PASS |
| 共享面 | **事故（已自愈）** | 4096 32628 -> 40016（gen4）；执行者未重启 |

### 14.3 接续入口

- FC2 收口前置 = 解决 `eureka-migration` skill 加载不稳定（核 skill 发现/加载面），使 IN-02 在三案中稳定 completed；建议另案核查 `OPENCODE_DISABLE_PROJECT_CONFIG` / `.eureka/skills` 加载路径（WP4/FC4 相关）。
- 其余 37 条断言已三案复跑通过；无需重复迁移逻辑改造。
- 共享核两次回合内自愈（34132->32628->40016）应作为稳定性缺陷上报；后续复跑建议在稳定窗口执行并记录 generation。
```

