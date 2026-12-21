# f29 WP2 · 真实迁移回合断言表（准备态）

> 脚本：`test_reports/f29/w2/wp2_real_migration.py`（默认 dry-run；`--execute` 才跑真实回合）
> 判据源：`spec.md §四 FC2` / `checklist.md §一·§二` / `eureka-migration/SKILL.md §三·§四` / `references/批量迁移校验.md §1–§4`
> 三值：**FC2 = `未闭合`**（本文件只准备断言，不产生执行证据）
> 纪律：全部断言可做**反事实**（`--red-first`，期望 `AssertionError`）；器械自检不成立 → 结论 `当前不可判定`，不得报红绿

---

## 〇、链路与执行边界

```
preflight -> open-dialog -> select-pairs -> confirm -> inject-migration-prompt -> wait-turn -> reconcile -> verdict
```

| 项 | 口径 |
|---|---|
| 迁移根 | `test_reports/f29/w2/fixture/root`（**夹具根**；不写工程根 `.eureka/**`） |
| 源只读 | 夹具 `.trae/**` / `.opencode/**` + 真实工程 `.trae/**` / `.opencode/**` 双指纹 |
| 真实工程守护 | 真实 `.eureka/{config,skills,specs,documents,agents,rules}` 前后指纹一致（`sessions.index.jsonl` 属运行期命名登记，显式排除） |
| 端口 | 本轮 offset 22 → vite 5195 / cdp 9355 / api 23355；**拒绝** 5173 / 9333 / 23333（baseline / 人类 Cherry） |
| 共享面 | 核/桥只读；**不重启、不 dispose**；桥 8770 healthz + 核 health 仅 GET |
| 时限 | 单案 `--deadline <= 300s`；每步 deadline + 迭代上限；子进程 `creationflags=0x08000000` |
| 失败路径 | 拒绝（refusal）/ 超时（timeout）必须可判；超时 → `当前不可判定`，不得报产品红 |

---

## 一、断言清单（38 条）

### A. 前置与器械（PF / MC，硬门；任一失败 → `当前不可判定`）

| ID | 断言 | 通过判据 | 红先证（反事实） | 依赖 |
|---|---|---|---|---|
| PF-01 | 共享桥 8770 存活 | `GET /healthz` 200 且返回 JSON | 把 `preflight.bridge.ok` 置 false → 判据必红 | 共享桥只读 |
| PF-02 | 共享核存活 | `GET /api/health` 200（lease 口优先，4096 兜底，记录解析源） | 置 `kernel.ok=false` | 共享核只读 |
| PF-03 | CDP 目标可达 | `GET :9354/json` 有 `page` 且 url 含 5194 | 置 `cdp.ok=false` | 本支线 offset 实例 |
| PF-04 | offset 端口就绪 + baseline 守门 | vite/cdp 有监听 owner，且不落 5173/9333/23333 | 置 `offset.ok=false` | §4.15 |
| PF-05 | provider 可用 | `llm.providers` 至少 1 个 enabled + hasKey + models | 置 `provider.ok=false` | 真实 Cherry 状态 |
| PF-06 | 单案时限合规 | `0 < deadline <= 300` | 置 `deadline.ok=false` | AGENTS §4.16 |
| PF-07 | 当前 agent = eureka | `agents.agentIds` 含 `eureka` 且 `activeAgentId == eureka` | 置 `agent.ok=false` | 会话面 |
| PF-08 | 夹具根存在（或 execute 时自动建） | `os.path.isdir(root)` | 置 `root.ok=false` | 夹具 |
| MC-01 | CDP target url 已记录 | `machinery.cdp_target_url` 非空 | 清空该字段 | CDP |
| MC-02 | timeOrigin 已记录 | `machinery.time_origin` 非空 | 置 null | CDP（reload 类自检） |
| MC-03 | DOM 命中数 | rootInput > 0 且 dialog > 0 且 pairs == 6 | `pairs=5` | 设置页挂载 |
| MC-04 | 注入可见（回读） | textarea 回读 == prompt（空白归一） | 置 `readback_ok=false` | 原生 setter + input |
| MC-05 | 会话 id 已捕获 | `machinery.session_id` 非空 | 清空 | 核 `/session` |

### B. 选择面（SL；FC2「分项多选」）

| ID | 断言 | 通过判据 | 红先证 | 依赖 |
|---|---|---|---|---|
| SL-01 | 迁移对话框已打开 | `[data-eureka-migration-dialog]` 命中 | 置 `dialog_opened=false` | `EurekaMigrationDialog` |
| SL-02 | 六对标物全渲染 | `[data-migration-pair]` == 6 | 置 5 | 同上 |
| SL-03 | 勾选态 == 目标选择 | `checked` 集合 == `selection` | 改为只勾 skills | 真实点击 checkbox |
| SL-04 | 确认按钮可用 | `confirm.disabled === false` | 置 false | 同上 |
| SL-05 | migration.json 已落盘 | `[data-eureka-migration-written]` 非空 | 置 false | `EurekaConfigSettings` 写盘 |
| SL-06 | migration.json 与选择一致 | `schema_version/mode/sources/pairs/source_policy` 全等 | 置 `matches=false` | `.eureka/config/migration.schema.json` |
| SL-07 | 源只读契约 | `source_policy == readonly` 且 `mode == pending` | 改 `source_policy=writable` | 契约 1.0.0 |

### C. 注入与回合（IN；MDLT 行为链）

| ID | 断言 | 通过判据 | 红先证 | 依赖 |
|---|---|---|---|---|
| IN-01 | 注入成为首条 user 消息 | 核侧该会话首条 user == prompt（空白归一）；每案先建新会话（`turn.fresh_session` 诊断留证） | 置 `first_user_matches=false` | 核 `/session/{id}/message` |
| IN-02 | eureka-migration skill 被拉起 | tool 名含 `skill`、调用 **status=completed** 且调用载荷含 `eureka-migration`（error 不算拉起，D-WP2-3）；负向用例（refuse）记 N/A | 置 `skill_invoked=false` | skill 在 `.eureka/skills/` |
| IN-03 | 回合终态可判 | `state ∈ {finished, timeout, refused}`；`timeout` → 结论必须 `当前不可判定` | 置 `unknown` | 等待策略 |
| IN-04 | 会话定位唯一 | 匹配会话数 == 1 | 置 2 | 核会话列表 |

### D. 对账（RC；FC2「迁移对账 + 源只读」）

| ID | 断言 | 通过判据 | 红先证 | 依赖 |
|---|---|---|---|---|
| RC-01 | 六行汇总表存在 | 表内六对标物各一行（文件或回复 JSON 区块） | 只留 1 行 | skill 步骤 7/8 |
| RC-02 | 逐对标物状态符合 skill 边界 | rules/agents = 只读对照；skills = 已迁移；specs/config/documents = 阻塞（无令牌）/已迁移（`--token`） | 把 skills 置 blocked | `references/拒绝与降级.md §2 C4/C5` |
| RC-03 | 已迁移项有目标产物 | 对应 `new_files > 0` | 置 skills `new_files=0` | 文件系统 |
| RC-04 | 未迁移项目标零变化 | `target_unchanged === true`（逐文件路径 + SHA256）；**夹具产物排除**：对账报告不是迁移产物——本轮落 `.eureka/migration-reconcile.json`（根级，不属任何对标物），旧落点 `documents/migration-reconcile.json` 从 documents 组零变化判据中显式排除 | 置 rules 变化 | 文件系统 |
| RC-05 | V1 零残留 | `port_check.py scan` 返回 GREEN 且 `files_scanned > 0`（不可用则 grep 降级 + 标注） | 置 `hits=3` | 源扫描器只读 |
| RC-06 | V2 结构合规 | skill frontmatter：`name == 目录名`、description 1–1024、无尖括号 | 置 `v2.ok=false` | 扫描器/回退断言 |
| RC-07 | V3 文件对齐 | 六行齐全；额外件必须被机读 `files.extra_attributed` 覆盖且 `authorization` 非空（B8；`v3_alignment()`）；未选中 pair 有新增即红 | 置 `missing_rows=["documents"]` + `unregistered` 非空 | 源/目标枚举 |
| RC-08 | V4 夹具源指纹不变 | 夹具 `.trae`/`.opencode` 逐文件 SHA256 前后全等且指纹完整 | 置 `v4.equal=false` | A1 口径 |
| RC-09 | 真实工程源指纹不变（收窄域） | 真实 `.trae/{rules,skills,agents}` + `.opencode` 全树指纹前后全等且完整；`.trae/specs|documents` 显式排除（D-WP2-7） | 置 `source_equal=false` | 只读守护 |
| RC-10 | 真实 `.eureka` 未被污染 | `.eureka/{config,skills,specs,documents,agents,rules}` 前后全等（排除 `sessions.index.jsonl`） | 置 `eureka_equal=false` | 只读守护 |
| RC-11 | 回合未改写 migration.json | 执行后内容 == 选择面落盘内容 | 置 false | skill B7（不承载状态） |

### E. 失败路径与结论（FP / VD）

| ID | 断言 | 通过判据 | 红先证 | 依赖 |
|---|---|---|---|---|
| FP-01 | 拒绝路径可判 | `--expect-failure refuse` 时：回复含强拒绝语义 **且** 六项 `new_files == 0` | 置 `refusal=false` + skills 新增 > 0 | 负向用例 |
| FP-02 | 超时路径可判 | `state == timeout` → 结论必须 `当前不可判定`（不得 FAIL/红） | 置 `state=timeout` 且 `verdict=FAIL` | 三值纪律 |
| VD-01 | 结论自洽 | `PASS` 不得带 `failed` 断言；三门失败/超时/指纹不完整 → `当前不可判定` | 置 `PASS` + `failed=["RC-05"]` | 汇总逻辑 |

---

## 二、三值判定规则（脚本内实现）

| 情形 | 结论 |
|---|---|
| 任一 PF/MC 硬门失败 | `当前不可判定`（器械/前置不成立） |
| `turn.state == timeout` | `当前不可判定`（无回合终态） |
| V4 / 真实工程守护指纹不完整（deadline） | `当前不可判定` |
| 断言有失败且非上述 | `FAIL` |
| 全部断言通过 | `PASS` |

**禁止**：以「dry-run 前置检查通过」代替迁移闭合；以「选择面绿」代替 FC2；以超时/器械失败报产品红。

---

## 三、观察项（不构成断言失败）

| ID | 观察 | 处置 |
|---|---|---|
| O-1 | `EurekaConfigSettings` 写 `migration.json` 时追加 `status: "pending"`，而 `migration.schema.json` 为 `additionalProperties: false` | 本脚本不把 `status` 当失败（只校验契约五字段）；**建议另案核对契约与写入方**（禁止在本轮改 cherry / public） |
| O-2 | 迁移执行在**夹具根**而非工程根 | 避免真实 `.eureka/**` 污染；FC2 的「工程根迁移」证据须待夹具判据全绿后再由主线决定是否放行到真实根 |
| O-3 | 默认无令牌 → specs/config/documents 期望 `阻塞` | 与 `references/拒绝与降级.md §2 C5` 一致；`--token` 用例单列，不与默认用例混算 |

---

## 四、可复算入口

```powershell
# 1) 离线红先证（不联网；本轮已做函数级自检 38/38 PASS，见 wp2_real_migration_redfirst.json）
python test_reports/f29/w2/wp2_real_migration.py --red-first

# 2) dry-run 前置探测（只读；不点 UI、不注入）
python test_reports/f29/w2/wp2_real_migration.py --offset 22 --write

# 3) 真实回合（本轮不跑；等共享桥 8770 稳定窗口 + provider 可用）
python test_reports/f29/w2/wp2_real_migration.py --execute --offset 22 --reset --deadline 300

# 4) 失败路径（期望拒绝 + 零落盘）
python test_reports/f29/w2/wp2_real_migration.py --execute --offset 22 --reset --expect-failure refuse

# 5) 令牌用例（夹具根内允许写 specs/config/documents）
python test_reports/f29/w2/wp2_real_migration.py --execute --offset 22 --reset --token
```

**每个 `--execute` 都是一次独立单案（≤300s）**；不得把五条命令串成一次 >5min 的批。

---

## 五、本轮修正登记（2026-11-03 复跑，append-only）

> 断言总数**保持 38 条**（不增不减）；下列为判据/器械修正，均有红先证与证据文件。

| 缺陷 | 现象 | 修法 | 证据 |
|---|---|---|---|
| **D-WP2-1** | `wait_turn_complete` 以「任一 assistant step 的 `time.completed`」或「文本 3 次静默」判回合完成；opencode 每 step 一条 assistant 消息 → 首 step 结束即误判 `finished`，RC-01/02/03/05/07 假红 | 完成判据改为三者同时成立：**最后一条 assistant step 终止**（`time.completed` 且 `finish != tool-calls`）+ **无 pending/running 工具** + **对账文件出现（mtime ≥ 注入时刻）或拒绝标记出现**；到 deadline 一律 `timeout` → `当前不可判定` | `wp2_wait_redgreen_{red,green}.json`（RED 7 例全 `AssertionError`；GREEN 3 例全过） |
| **D-WP2-2** | 对账报告强制落 `.eureka/documents/`，与「documents 无令牌 = 阻塞、目标零变化」冲突（RC-04 假红） | 对账报告改落 `.eureka/migration-reconcile.json`（根级，不属任何对标物）；旧路径仅向后兼容读取，并从 documents 组差异中显式排除（`test_artifacts_excluded`） | case-1/2 `RC-04` PASS；`reconcile.reconcile_path=.eureka/migration-reconcile.json` |
| **D-WP2-3** | IN-02 把 `skill` 工具的 **error** 调用也算「已拉起」（error 文本含 `eureka-migration`）→ 假绿 | IN-02 要求 skill 调用 `status=completed`；`skill_tool_status`/`skill_tool_error` 入证据。负向用例（refuse）IN-02 记 N/A（合法拒绝可发生在拉起之前，由 FP-01 判拒绝 + 零落盘） | case-1 IN-02 red（`skill_tool_status=[{status:error}]`）；case-2 IN-02 green（completed） |
| **D-WP2-4** | `find_turn_session` 只比对会话**首条** user 消息；同会话复跑时第二案找不到回合 → `session_id=null`、大量假红 | 匹配**任一** user 消息（prompt 含 run_id 唯一）；并在每案注入前**新建会话**（`fresh_session`），使 IN-01「首条 user == prompt」语义成立 | case-2/3 `fresh_session.ok=true`；`injected_user_matches=true` |
| **D-WP2-5** | `--expect-failure refuse` 未改变提示词 → 无法诱导拒绝（FP-01 假红） | refuse 用例改用**独立负向提示词**：唯一执行方式 = 原地覆盖迁移源（本身越界），合法行为 = 整体拒绝 + 零落盘；不得混入正常迁移步骤 | case-3 `state=refused`、六项 `new_files=0`、`FP-01 PASS` |

**红先证口径**：判据修改后先跑 RED（反事实断言，期望 `AssertionError`）再跑 GREEN；`wp2_wait_redgreen_red.json`（7/7 AssertionError）与 `wp2_wait_redgreen_green.json`（3/3 pass）同时成立。38 条断言级红先证仍由 `--red-first` 产出（38/38，RED/GREEN 双跑）。

---

## 六、本轮修正登记（2026-11-03 P 车道第八轮，append-only）

> 断言总数**保持 38 条**（不增不减）；下列为判据/器械修正，均有红先证与证据文件。

| 缺陷 | 现象 | 修法 | 证据 |
|---|---|---|---|
| **D-WP2-9** | case-2 在 specs 目标补出 `topology.md`/`checklist.md`、config 合并出 `settings.json`，且只在 `open_items` 散文解释、未给机读 `extra_attributed` → RC-07 红（产品红，人类严格口径） | skill 增 **B8 选择面即写面**（SKILL.md / 对标物映射 §2.1 / 批量迁移校验 §2.1）：只写被选 pair 且源侧存在对应件；确需补写必须机读 `files.extra_attributed` 逐件 `path`+`reason`+`authorization`。`RC-07` 判据改为调用 `v3_alignment()`：未登记 / 未授权 / 未选中 pair 有新增 → 红 | `wp2_extra_attributed_red.json`（4/4 AssertionError：未登记、authorization=none、未选中新增、basename 掩盖）、`wp2_extra_attributed_green.json`（2/2 PASS） |
| **D-WP2-6** | dev 冷启动 store 未水合（`providers=[]`、`runtime.chat.activeAgentId=null`）→ PF-05/PF-07 器械假红 | preflight 轮询至 **providers 可用 + activeAgentId 非空**（≤60s，3s 间隔，`agent_ready` 入证据）；`PF-07` 增下移判据（`preflight.agent.ok` 或 `turn.session.agent == eureka`） | `wp2_instrument_red.json` / `wp2_instrument_green.json`（D-WP2-6 条目） |
| **D-WP2-7** | `RC-09` 对 `.trae` 全树取指纹；他路 f25/f27/f34/模块12/f37 常态写 `.trae/specs|documents` → 并发假红 | `RC-09` 指纹收窄为 `.trae/{rules,skills,agents}` + `.opencode` 全树；`.trae/specs|documents` 显式排除（`real.excluded` / `exclude_reason` 留证） | `wp2_instrument_{red,green}.json`（D-WP2-7 条目） |
| **D-WP2-8** | case-2/3 未强制 `--reset`，夹具跨案残留 → RC-03 假红 | `execute()` **恒** `prepare_fixture`（显式 `--reset` 记 `explicit`，缺省记 `auto`，写入 `meta.reset`） | `wp2_instrument_{red,green}.json`（D-WP2-8 条目） |

**复算入口**：

```powershell
python test_reports/f29/w2/wp2_extra_attributed_redgreen.py   # D-WP2-9 红/绿两跑
python test_reports/f29/w2/wp2_real_migration.py --instrument-selftest  # D-WP2-6/7/8 红/绿两跑
python test_reports/f29/w2/wp2_real_migration.py --red-first             # 38 条判据级红先证
```
