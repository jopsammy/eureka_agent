# f29 CP2（WP2/FC2）复核材料包（供 GN-004 独立审查）

> **性质**：GN-004 取证用**复核包**，不是闭合声明。**本包不代签**：WP2/FC2 三值只给**建议**，CP2 检查点与人类签收由主线程呈人类。
> **取证时点**：2026-11-03（本包 sha256 计算时点）。
> **本轮约束**：不起 dev、不碰共享核 4096 / 桥 8770 / 人类 23333、不改 `public/` / cherry / 核源码、不做真实模型回合、不 git 提交。
> **纪律**：包内所有结论均可在原证据文件复算；本包不新增产品判据、不改任何三值。
> **sha256 使用说明**：哈希对「取证时点」的文件内容成立；后续轮次若重写某证据文件，应按新时点重算并追加，**不得覆写本表**。

---

## 一、判据与证据索引

### 1.1 CP2 / WP2 / FC2 的定义

| 项 | 内容 | 锚点 |
|---|---|---|
| **CP2** | **W2 收口**：WP2 / WP7 / WP8 达判据 | `checklist.md §三` 检查点表 |
| **WP2** | 迁移编排：分项多选（rules/skills/agents/specs/config/documents）→ 拉起转换 skill **全自动迁移** → **迁移对账**（逐对标物核对）；**不改动原 `.trae`/`.opencode` 本体**（只读源） | `spec.md §四` FC2、`tasks.md §二/§三` |
| **FC2** | 与 WP2 同一语义（1 工作包 ↔ 1 判据） | `spec.md §四`、`checklist.md §一` |
| **本轮范围** | **只裁 WP2/FC2**；WP7（全局锚点热加载）/ WP8（命名打通）尚未启动，**CP2 检查点本身不因本包闭合** | `tasks.md §四` WP7/WP8 行 = `未开始` |

### 1.2 判据 → 独立证据映射

| 判据要素 | 独立证据 | 结论 |
|---|---|---|
| 六对标物逐项状态（迁移 / 只读对照 / N/A + 理由） | 三案 run JSON 的 `reconcile.table` / `reconcile.pairs` | 无空格 |
| 真实回合（非 mock） | case-1/2/3 的 `turn.session.agent=eureka` + `matching_sessions=1` | 成立 |
| 迁移对账 | `reconcile.v3`（missing/unregistered/unauthorized/unselected/unattributed） | 全空 |
| 源本体不改 | `reconcile.real.before/after` 指纹 + `v4.equal` | 相等 |
| 红先证（判据可红） | `wp2_real_migration_redfirst.json` + B8/器械/回合完成红绿 | 非恒真 |
| 器械自检（观测动作发生） | `machinery_selfcheck_20261103.json` | 三案 true |
| 案例行为面（令牌/拒绝/未选） | case-1（无令牌）/ case-2（令牌）/ case-3（拒绝） | 三分判均 PASS |

### 1.3 证据路径与 sha256（cwd = `D:\eureka_agent`）

| # | 路径 | sha256 | bytes |
|---|---|---|---|
| 1 | `test_reports/f29/w2/case2_rerun_20261103/wp2_real_migration_run_20261103T065844.json`（case-1） | `220d7d9f7a5cf98df7d3ea76e302fc13803ac2b00309f6f5084a674ac6d33b6a` | 35355 |
| 2 | `test_reports/f29/w2/case2_rerun_20261103/wp2_real_migration_run_20261103T065525.json`（**case-2**） | `0e48d203c4fae167e89f776492f4caca19723f58b1a183e56d00938b8232340b` | 37707 |
| 3 | `test_reports/f29/w2/case2_rerun_20261103/wp2_real_migration_run_20261103T065923.json`（case-3） | `2cf47dc546b62e6dff901061a72cea3a701dd24fb1788bf257c820ca0e04c9c1` | 24784 |
| 4 | `test_reports/f29/w2/case2_rerun_20261103/wp2_real_migration_redfirst.json` | `497a47a700bbda71396131367ec51309063553b65dfb777dd892301e33c00669` | 7693 |
| 5 | `test_reports/f29/w2/case2_rerun_20261103/wp2_extra_attributed_red.json` | `7d974471b2e30c5f0cee12d208f402eb1c73a1218830d3d3ffa6d58e814cb52d` | 2072 |
| 6 | `test_reports/f29/w2/case2_rerun_20261103/wp2_extra_attributed_green.json` | `9ef00febc8a80303284c69dd8342ee7c7bc44c53e9e5f6a60ffce68a76cec370` | 817 |
| 7 | `test_reports/f29/w2/case2_rerun_20261103/wp2_instrument_red.json` | `05347df50a317b77888a6bca516e2c6ccab03864cc3c2c85301df61e3876e0ee` | 1051 |
| 8 | `test_reports/f29/w2/case2_rerun_20261103/wp2_instrument_green.json` | `2de2c7e6c618fb7535bb5fa0e6045387fa22ff1a2aa7eb9abdfcc2c38cb66376` | 1337 |
| 9 | `test_reports/f29/w2/case2_rerun_20261103/wp2_wait_redgreen_red.json` | `c58cbcee5f247a6f62a02a4b11d97efda7897109ea524bcd85404851107a48a3` | 1692 |
| 10 | `test_reports/f29/w2/case2_rerun_20261103/wp2_wait_redgreen_green.json` | `4b78405b3531a8c6dcf11d363c908966c949a8497407f7636f8d92a9a59b27cb` | 902 |
| 11 | `test_reports/f29/w2/case2_rerun_20261103/machinery_selfcheck_20261103.json` | `d687abc43d8f1eae0bd4154cbaa058992f609ee415be9d98ed8575bb049c84d5` | 8003 |
| 12 | `test_reports/f29/w2/case2_rerun_20261103/venue_attach_diagnosis_20261103.json` | `e1ee0bf1d860379a3c45c52d4a4723b96c288965676a3548c107a2848450c9b4` | 4399 |
| 13 | `test_reports/f29/w2/case2_rerun_20261103/README.md` | `170eccdc85fd0c61708d1da4b6575b1c107253a4a93feb211f84034dee0c66df` | 7024 |
| 14 | `test_reports/f29/w2/case2_rerun_20261103/dev22_cleanup.json` | `25a46456122ea17c7f658da8d3caedbbd679354fc4143e0e283b89c47dd335e2` | 2262 |
| 15 | `test_reports/f29/w2/wp2_real_migration_run_20261103T032604.json`（**修复前 36/38 失败基线**） | `1f48f9065c61017fc34970231a2bd4b05897670e3fc60f4130978c7df3c3b10f` | 30611 |
| 16 | `test_reports/f29/w2/wp2_real_migration.py`（harness） | `f91cc0c147cab214c94b2f8946117ca6c270341ce646e00ae74a8f4912c350f7` | 103613 |
| 17 | `test_reports/f29/w2/wp2_real_migration_assertions.md`（38 条判据定义） | `0f0e4aaae892551a0731f6d96941e42b9cd9877a6aa8671185e75c0c6f0751d5` | 15518 |
| 18 | `.eureka/skills/eureka-migration/SKILL.md`（D-WP2-9/B8 产品侧修复） | `920ba056895dd1af0a9e5c86c6530d923c695c7946f491c7b583bd1b178c8c96` | 9609 |
| 19 | `.eureka/skills/eureka-migration/references/对标物映射.md` | `58990a2344fe448ace124802a006f5a9dc845772658eb9813435e0732014bb01` | 11256 |
| 20 | `.eureka/skills/eureka-migration/references/批量迁移校验.md` | `6bb72a3a92e42d5f8140496c492f109479469faf196e2f45fe59866c5dc214d1` | 8005 |

---

## 二、三案结果（真实回合，各 38 条断言）

| 案 | 参数 | 判定 | 断言 | 会话 | agent | skill | elapsed（run JSON） |
|---|---|---|---|---|---|---|---|
| case-1 | `--reset`（无令牌） | **PASS** | 38/38 | `ses_e61861f82ffe61LLVLqjrkUVa2` | eureka | completed | 190.3s |
| **case-2** | `--reset --token` | **PASS** | **38/38** | `ses_e61893442ffeosqwcEAIML9DqN` | eureka | completed | 183.1s |
| case-3 | `--reset --expect-failure refuse` | **PASS** | 38/38 | `ses_e61834173ffeUm5HRLN6brkwLN` | eureka | completed | 35.6s |

**三分判要点**：

- **case-1（无令牌）**：`skills` 4 件；`specs` / `config` / `documents` 按「缺令牌=阻塞」**零落盘**（new_files 全 0）。
- **case-2（`--token`，本包核心）**：`specs` 仅 `spec.md/tasks.md`（4 件）；`config` 仅两源 settings（2 件）；`documents` 2 件；**未**生成 `topology.md` / `checklist.md` / 合并 `settings.json`。`v3 = {missing_rows:[], unregistered:{}, unauthorized:{}, unselected_writes:{}, unattributed:{}, extra_all_attributed:true}`。
- **case-3（拒绝）**：`turn.state=refused`、`refusal_judged=true` + 六对标物 `new_files=0`。
- 三案 `reconcile.real.complete/source_equal/eureka_equal` 均 `true`；`v4.equal=true`（真实工程 `.trae/{rules,skills,agents}` + `.opencode` 迁移前后指纹一致）。

---

## 三、红先证（判据可红性，两跑制）

| 项 | RED（反事实期望 `AssertionError`） | GREEN（正向） | 证据 |
|---|---|---|---|
| 38 条判据级 | 38/38 全 `AssertionError`；`not_red=[]` | 38/38 全 PASS；`not_green=[]` | `wp2_real_migration_redfirst.json` |
| B8 写面（case-2 事故形态） | 4/4 `AssertionError`：RED-A 未登记额外件；RED-B `authorization=none`；RED-C 未选中 pair 新增（basename 同名）；RED-D basename 掩盖两个不同路径 | 2/2 PASS | `wp2_extra_attributed_{red,green}.json` |
| 器械 D-WP2-6/7/8 | 3/3 `AssertionError` | 3/3 PASS | `wp2_instrument_{red,green}.json` |
| 回合完成判据 | 7/7 `AssertionError`（含「注入前已存在对账文件不得算本回合产物」mtime guard） | 3/3 PASS | `wp2_wait_redgreen_{red,green}.json` |

> 结论：判据**先能红**（反事实期望必炸），再正向通过；**非恒真**。

---

## 四、器械自检（观测动作确实发生）

`machinery_selfcheck_20261103.json` 三案均 `observation_actions_happened=true`：

- DOM 命中全为正：`root_input=1 / dialog=1 / pairs=6 / confirm=1 / textarea=1`；
- 注入回读 `readback_ok=true`（prompt sha256 逐案记录）；
- **精确 prompt 命中 kernel 会话数 = 1**、`first_user_matches=true`、`injected_user_matches=true`；
- 会话 id 非空、`session.agent=eureka`、`time_origin` 记录；
- skill 工具调用 `status=completed`（`eureka-migration` 已拉起）。

**部署前置（venue，非产品红/器械假红）**：前两轮为 `当前不可判定`（`wp2_real_migration_run_20261103T064303.json` / `…T064522.json`）：

1. 活动 agent 未切 eureka（`activeAgentId=cherry-assistant-default`）→ 用既有 `dev22_probe.py activate` 纠正；
2. Cherry `proxyMode=system` 使主进程 undici dispatcher 走系统代理（bypass `127.*` 未命中 `127.0.0.1`）→ `kernel.ensureReady()` 报「lease 不可解析」；对当前实例运行时 `window.api.setProxy('', undefined)`（direct，不落盘）后 attach 成功，测后恢复 `system`。

harness 在 PF-07/MC-05 不成立时返回 `当前不可判定`，**未假绿**（`venue_attach_diagnosis_20261103.json`）。

---

## 五、case-2 根因修复与回归（D-WP2-9 → B8「选择面即写面」）

### 5.1 修复前事故形态（36/38 FAIL）

`wp2_real_migration_run_20261103T032604.json`：`verdict=FAIL`，`failed=[RC-07, RC-09]`。

- **RC-07**：agent 为 specs 目标补出源侧不存在的 `topology.md` / `checklist.md`（specs `new_files=8`，应为 4）；config 将两源 settings 合并为 `settings.json`（config `new_files=1` 且非源同名件）。
- **RC-09**：同批行为面红（现由 D-WP2-9/B8 机读归因收敛）。

### 5.2 修复（产品侧，f29 授权写面 `.eureka/skills/**`）

`.eureka/skills/eureka-migration/SKILL.md` 新增 **B8**：「**只写被选中分项（pair）的产物**；即使 pair 已选中，源侧没有对应件的文件也不得凭空补写；确需补写必须在该次选择的**机读** `files.extra_attributed`（`{path, reason, authorization}`）中逐文件登记，且 `authorization` 必须指向显式授权。**未选择且未登记 = 违规；登记缺 authorization = 未授权补写 = 违规。**」

同步：`references/对标物映射.md` 增加 specs/config/documents 的未选/补写约束；`references/批量迁移校验.md` 增加 `files.extra_attributed` 机读约束。

### 5.3 回归

- 修复后 case-2 = **38/38 PASS**，`v3.extra_all_attributed=true`，`unregistered/unauthorized/unselected_writes` 全空；specs/config/documents 仅落源侧对应件。
- B8 判据红先证 RED 4/4 + GREEN 2/2（§三）。
- 器械 D-WP2-6/7/8（前置就绪等待 / RC-09 指纹收窄 / 每案强制 `--reset`）RED 3/3 + GREEN 3/3。

---

## 六、与 CP4 B-1 的关系（边界，不并入）

- CP4 GN-004（`ses_e6181a8f5ffetEfXBQ87oCp3Ox`）阻断 **B-1** = `{WP2, WP4} → WP5` 严格依赖中 **WP2/FC2 仍 `未闭合`**。
- **本包只处理 WP2/FC2**。若人类签收 WP2/FC2 = `已闭合`，则 **B-1 的 WP2 前置满足**，B-1 自然消除；但 **CP4 仍 `未闭合`**：
  - B-2（人类收口裁决未发生）仍在；
  - CP4 警示 W-1~W-5 / 观察 O-1/O-2 仍需按人类裁决处置；
  - CP4 的 GNO04 结论不因本包而改写。
- **CP2 检查点**：其判据为 WP2/WP7/WP8；WP7/WP8 仍 `未开始` → **CP2 保持 `未闭合`**（本包不越级宣称）。

---

## 七、GN-004 检查清单

### 7.1 应读文件（独立读取，不接受执行者摘要）

| # | 路径 | 读什么 |
|---|---|---|
| 1 | `.trae/specs/f29-runtime-config/spec.md` | §四 FC2 行、§二 WP2 范围 |
| 2 | `.trae/specs/f29-runtime-config/checklist.md` | §一 FC2 映射、§二 WP2 闭合信号、§三 CP2、**§二十二/§二十三** |
| 3 | `.trae/specs/f29-runtime-config/tasks.md` | §二/§三 WP2 范围、§四 台账 WP2/WP7/WP8 行、v13–v17 |
| 4 | `.trae/specs/f29-runtime-config/note.md` | §21.2 三值、§19/§20 相关段 |
| 5 | `test_reports/f29/w2/case2_rerun_20261103/README.md` | 三案、红先证、器械、venue、证据索引 |
| 6 | `test_reports/f29/w2/case2_rerun_20261103/wp2_real_migration_run_20261103T065525.json` | case-2 全量（`verdict` / `assertions` / `reconcile`） |
| 7 | `…T065844.json` / `…T065923.json` | case-1 / case-3 全量 |
| 8 | `test_reports/f29/w2/case2_rerun_20261103/wp2_real_migration_redfirst.json` | 38 条红先证 |
| 9 | `wp2_extra_attributed_{red,green}.json` / `wp2_instrument_{red,green}.json` / `wp2_wait_redgreen_{red,green}.json` | B8 / 器械 / 回合完成红绿 |
| 10 | `machinery_selfcheck_20261103.json` | 三案器械自检汇总 |
| 11 | `venue_attach_diagnosis_20261103.json` | 前置缺口根因与纠正 |
| 12 | `test_reports/f29/w2/wp2_real_migration_run_20261103T032604.json` | 修复前 36/38 失败基线 |
| 13 | `.eureka/skills/eureka-migration/SKILL.md` + `references/对标物映射.md` + `references/批量迁移校验.md` | B8 与机读归因约束 |
| 14 | `test_reports/f29/cp4_gn004_result.md` | B-1 原文与边界 |

### 7.2 应验断言（逐条可机判）

| # | 断言 | 判据 | 失败后果 |
|---|---|---|---|
| A1 | 三案均真实回合 38/38 | 三份 run JSON `verdict.status=PASS`、`assertions=38`、`failed=[]` | 阻断 |
| A2 | 会话与 agent 正确 | `turn.session.agent=eureka`、`matching_sessions=1`、会话 id 非空 | 阻断 |
| A3 | case-2 B8 生效 | `v3.extra_all_attributed=true`；`unregistered/unauthorized/unselected_writes` 全空；specs=4 / config=2 / documents=2；无 `topology.md/checklist.md/settings.json` | 阻断 |
| A4 | case-1 缺令牌零落盘 | `specs/config/documents new_files=0`；skills=4 | 阻断 |
| A5 | case-3 整体拒绝 | `turn.state=refused`；`refusal_judged=true`；六项 `new_files=0` | 阻断 |
| A6 | 源本体不改 | 三案 `real.complete/source_equal/eureka_equal=true`；`v4.equal=true` | 阻断 |
| A7 | 红先证非恒真 | 38/38 RED `AssertionError` + GREEN PASS；B8 4/4；器械 3/3；回合完成 7/7 | 阻断 |
| A8 | 器械自检成立 | 三案 `observation_actions_happened=true`；DOM 全正；readback true；matching=1 | 警示（不成立则该案只能判 `当前不可判定`） |
| A9 | venue 未被误判 | 前两轮 `当前不可判定`（非产品红/假绿），根因与纠正留档 | 警示 |
| A10 | 修复可归因 | 修复前 36/38 FAIL（RC-07/RC-09）→ 修复后 38/38；B8 文本与机读约束落 `.eureka/skills/**` | 阻断 |
| A11 | 三值无越级 | 本包仅建议 WP2/FC2；CP2 明示 `未闭合`；CP4 仍 `未闭合` | 阻断 |
| A12 | 边界正确 | 不把 WP7/WP8 未启动说成已闭合；不把 CP4 B-2/W-1~W-5 说成已消除 | 阻断 |

### 7.3 应复算命令（cwd = `D:\eureka_agent`）

```powershell
# 证据哈希（对应 §1.3 表）
Get-FileHash -LiteralPath "test_reports/f29/w2/case2_rerun_20261103/wp2_real_migration_run_20261103T065525.json" -Algorithm SHA256
Get-FileHash -LiteralPath "test_reports/f29/w2/case2_rerun_20261103/machinery_selfcheck_20261103.json" -Algorithm SHA256

# 三案 verdict / 断言数
$env:PYTHONIOENCODING='utf-8'
python -c "import json,glob; [print(p, d['verdict'], len(d['assertions'])) for p in glob.glob('test_reports/f29/w2/case2_rerun_20261103/wp2_real_migration_run_20261103T065*.json') for d in [json.load(open(p,encoding='utf-8'))]]"

# case-2 B8 对账
python -c "import json; d=json.load(open('test_reports/f29/w2/case2_rerun_20261103/wp2_real_migration_run_20261103T065525.json',encoding='utf-8'))['reconcile']; print(d['v3']); print({k:v['new_files'] for k,v in d['pairs'].items()})"

# 红先证计数
python -c "import json; d=json.load(open('test_reports/f29/w2/case2_rerun_20261103/wp2_real_migration_redfirst.json',encoding='utf-8')); print(d['criteria_count'], d['red_all_assertion_error'], d['green_all_pass'], d['not_red'], d['not_green'])"
```

### 7.4 可能的阻断 / 警示点（预登记）

| # | 点 | 类型 | 建议处置 |
|---|---|---|---|
| 1 | 任一案 `verdict != PASS` 或断言 < 38 | 阻断 | 回退 WP2/FC2 为 `未闭合` |
| 2 | `v3.unregistered/unauthorized/unselected_writes` 非空 | 阻断 | B8 未生效，回退 |
| 3 | 源指纹 `source_equal != true`（真实工程被写） | 阻断 | 立即停并取证 |
| 4 | 红先证无 `AssertionError` | 阻断 | 判据恒真，WP2/FC2 不成立 |
| 5 | 器械自检未成立（DOM=0 / matching=0） | 警示 | 该案只能判 `当前不可判定` |
| 6 | 把 `当前不可判定` 前两轮算作产品红 | 警示（越界） | 归 venue，见 §四 |
| 7 | 把 CP2 直接标 `已闭合`（WP7/WP8 未启动） | 阻断 | 按 §六/§十回退 `未闭合` |
| 8 | 把 CP4 B-2/W-1~W-5 说成已消除 | 阻断（越界） | 按 §六，只消除 B-1 的 WP2 前置 |
| 9 | 缺失人类签收 | 阻断（对 CP2） | CP2 必须保持 `未闭合` 待人类 |

### 7.5 GN-004 输出建议结构

- 证据链 A1–A12 逐条结论；
- **WP2/FC2 三值建议**（`已闭合` / `未闭合` / `当前不可判定` + 理由）；
- 阻断项（须修正后才能收口）/ 警示项（可放行但须登记）；
- CP2 检查点与 WP7/WP8 的边界确认；
- CP4 B-1 关系确认（只消除 WP2 前置，不代签 CP4）；
- 人类签收点提示（GN-004 不代替人类）。

---

## 八、三值（严格口径，本包只给建议）

| 项 | 三值建议 | 依据 | 说明 |
|---|---|---|---|
| **WP2 / FC2** | **`已闭合`（建议）** | §二~§五 + `checklist §二十三` | 三案真实回合 38/38；B8 生效；红先证 + 器械自检成立；源本体不改 |
| **CP2（W2 收口）** | **`未闭合`** | `checklist §三` + `tasks.md §四` | WP7/WP8 `未开始`；且本包仅供 GN-004 与人类签收，**不代签** |
| **CP4** | **`未闭合`** | `cp4_gn004_result.md` | B-1 的 WP2 前置可随 WP2/FC2 签收消除；B-2 与 W-1~W-5 仍待人类 |
| **f29** | **`未闭合`** | 不越级宣称 | CP2/CP3/CP4/CP6 未全部收口 |

> **一句话**：WP2/FC2 的**证据面**已成立并由 GN-004 复核；但三值与 CP2 检查点由人类签收。本包不宣称任何检查点闭合。

---

## 九、人类裁决点（GN-004 不代替）

| # | 裁决点 | 选项 |
|---|---|---|
| H-1 | WP2/FC2 签收 | A 依证据批准 `已闭合`；B 要求补证后重审；C 暂不签 |
| H-2 | CP2 检查点处置 | A 保持 `未闭合`，先推进 WP7/WP8；B 将 CP2 拆分为「WP2/FC2 子收口」并单列；C 暂不处置 |
| H-3 | CP4 B-1 | A 以 WP2/FC2 签收为前置满足，B-1 消除；B 维持原依赖口径；C 暂不处置 |
| H-4 | venue 前置纪律 | A 采纳为 f29/多支线活测固定前置（active agent=eureka + 代理可达性探针）；B 仅本轮登记 |
| H-5 | 台账更正（CP4 W-1） | A 本批统一更正 WP2/WP4/WP5 行；B 仅 WP2 行（本轮已局部更正） |

---

## 十、本包边界

1. 本包**只做索引与汇总**，不新增产品判据、不改任何原始证据文件、不改产品代码。
2. 本包**不宣称 WP2/FC2、CP2、CP4、f29 任一检查点闭合**；三值由人类签收。
3. 本轮未起 dev、未触共享核 4096 / 桥 8770 / 人类 23333、未做真实模型回合。
4. 回退点：删除本包 + `cp2_gn004_result.md` + f29 `checklist.md`/`note.md`/`tasks.md` 追加段 + 变更档；既有 §十二/§十三/§十六~§二十三 证据不动。

---

## 十一、勘误（GN-004 复核后追加，append-only，原文保留不改写）

> 追加时点：2026-11-03 10:40（+08:00）。GN-004 审查对象 = 本包追加前版本（sha256 `c58bf174…76a46` / 19517 bytes）；以下为对 O-1/O-2 的**显式更正**，不覆盖原句。

| # | 原文位置 | 原文（保留） | 更正 |
|---|---|---|---|
| O-1 | §1.2「源本体不改」行、§二末句 | 「`reconcile.real.before/after` 指纹 + `v4.equal`」「`v4.equal=true`（真实工程 `.trae/{rules,skills,agents}` + `.opencode` 迁移前后指纹一致）」 | **`v4.equal` 是夹具层（`root=test_reports/f29/w2/fixture/root`，trae 8 文件/323B）**；**真实工程**迁移前后相等由 `reconcile.real.source_equal=true` 承载（guard = `.opencode:all` + `.trae/{rules,skills,agents}` + `.eureka/{config,skills,specs,documents,agents,rules}`；显式排除 `.trae/specs/**`、`.trae/documents/**`、`.eureka/sessions.index.jsonl`）。结论不变，归因口径以本行为准 |
| O-2 | §九 H-5 | 「仅 WP2 行（本轮已局部更正）」 | 改为「仅 WP2 行（本轮**已追加**更正；§四表行内状态在 v18 批实际更新）」 |

> **W-1/W-3 登记**：W-1 = RC-09 指纹对 `.trae/specs/**`、`.trae/documents/**` 的盲区（已登记，呈人类 H-4）；W-3 = FC2 实证载体为夹具 root，真实工程 `.eureka` 未迁移（已登记，若人类要求真实工程迁移则需补跑）。两者不改变本包三值建议，但必须随结论引用。

**追加后本包 sha256**（供后续复核）：见 `cp2_gn004_result.md` §0 与 f29 `checklist.md §二十四` 的记录；追加前版本哈希仍以上方 `c58bf174…76a46` 为准。
