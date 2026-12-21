# GN-004 独立核验 · F701-a-IS · 第二轮（R8 器械补齐 + IS-6 live）

- 审查时间：2026-11-15（本轮）
- 审查类型：轻量复审（T2 口径；只审本轮 delta；独立读原文，不采信执行者摘要）
- 审查对象：`F701-a-IS` 执行者（IS lead）本轮（2026-11-15 19:02–19:06）变更
- **结论：警示放行（CAUTION-PASS）——HARD 0 / SOFT 3 / INFO 6**
- 声明：**本审查不替代人类 V4 裁决与最终验收**；不声称 IS-6 完成/通过、不声称 SLO 达标、不声称增量收益已证明。本审查不自批。

---

## 1. 范围与方法

**范围（只审本轮 delta；不重审上一轮 §十三）**：

1. `modules/模块12_集群树可视化/src/__tests__/isNodeEdgeIncremental.test.tsx` 新增用例 `RF-R8`（L204–240）
2. `test_reports/f701a/is/n_slo/IS6_STATUS.md`（81 行）
3. `test_reports/f701a/is/n_slo/mb_live_reference.json`（155 行）
4. 锚点 append：`.eureka/specs/F701-a/subs/F701-a-IS/checklist.md` §十四（L465–503）与 `tasks.md` §十四（L405–456）
5. 设备凭证：`n_slo/dev/dev53_boot.json`、`n_slo/dev/preflight_dev53.json`、`n_slo/dev/cleanup_52.json`、`n_slo/_dry.json`、`instances/OFFSET_REGISTRY.md` 末两行
6. 本轮视图测试证据：`model/runs/20261115_is_p1_view_r5/summary_is_p0.json` + `vitest_isNodeEdgeIncremental.test_{green,red}.json`
7. 写面：全仓 mtime 抽样（模块12 产品 src、`src/index*`、cherry 源码、`public/**`、`.eureka/.anchors/**`、`current-note.md`、MB 装置与证据域）

**方法**：

- 逐份独立读原文（含测试源码、脚本源码、JSON 原始字段、日志原文）；
- **独立复算**：从 `mb/n_scan/live/n_scan_live_N{10,20,50,100,160,200}.json` 的原始 `samples[]` 重算 fps/commit/long-task/rendered/path，与 `mb_live_reference.json` 对照；
- **独立校验**：dev-52 DB 当前行数与 SHA256（只读 sqlite + 文件哈希）对照装置 backup；产品上限常量在源码中定位；
- **mtime 取证**：判定本轮写面与「未触碰」路径；
- **未复跑测试**（见 §6）。

---

## 2. 独立读取实体（实体证据）

| # | 实体 | 读取要点 |
|---|---|---|
| R1 | `src/__tests__/isNodeEdgeIncremental.test.tsx` | 全文 317 行；RF-R8 L204–240；文件头 L13；R1–R10 metrics L292–299 |
| R2 | `n_slo/IS6_STATUS.md` | 全文 81 行 |
| R3 | `n_slo/mb_live_reference.json` | 全文 155 行 |
| R4 | `.eureka/specs/.../checklist.md` §十四 | L465–503（含 L475 React 值 diff 登记） |
| R5 | `.eureka/specs/.../tasks.md` §十三/§十四 | L343–456（L395「jsdom 无 MutationObserver」；L418/L452 GN-004 未拉起） |
| R6 | `n_slo/dev/dev53_boot.json` | `cdp_json_version.reachable=true/status=200/ms=15.1`；`api_http.reachable=true/status=200/ms=59.7`；`logs.stdout=test_reports/f701a/mb/dev/dev53_stdout.log` |
| R7 | `n_slo/preflight_dev53.json` | 7 项全 `ok:true`（含 cdp version 200、`/health` 200、resource avail 10324MB、shared 只读） |
| R8 | `n_slo/_dry.json` | `status=UNDECIDABLE(wall_exceeded)`；`instrument_self_check.cdp_connected.ok=true`（ws 目标 + page_url 5226）；`rendered_nodes_measured.ok=false`；`reload_evidence.reload_ok=false / timeOrigin_after=null`；`seed.before.sessions_total=8430 → after=10`；`db_path=.../dev-52/userData/Data/agents.db` |
| R9 | `n_slo/dev/cleanup_52.json` | `offset=53`；`ports_expected={vite:5226,cdp:9386,api:23386}`；`ports_still_listening={}`；`shared_owners_unchanged=true`；`status=PASS` |
| R10 | `n_slo/dev/dev_up_53.py` / `dev_down_53.py` | L171–172（logs 路径硬编码 `mb/dev/...`）；L118/121/123（`cleanup_52.json`、`5225/9385/23385`、`mb/dev/cleanup_52.json`） |
| R11 | `_dry.json` 引用的 MB 装置 | `mb/n_scan/live/seed_sessions.py:47` `DB_PATH = .../instances/dev-52/userData/Data/agents.db`（设计上只写 dev-52） |
| R12 | 产品上限常量 | `cherry-studio-v1.9/src/renderer/src/hooks/agents/useChildSessions.ts:30` `MAX_SUBTREE_NODES = 64`（另有 `R3TruncationOrphan.r3.test.ts:66` 断言为 64） |
| R13 | `summary_is_p0.json` + vitest JSON | green 7/7 PASS；red 2 passed（N-5、RF-R8）/5 failed（RF-N1..N4 + R1–R10 metrics）；`expected_red` 仅列 RF-N1..N4 |
| R14 | `instances/OFFSET_REGISTRY.md` 末两行 | 53 `IN USE`（19:02）+ 53 `RELEASED`（19:04:14），RELEASED 文案含 `5225/9385/23385`、`evidence test_reports/f701a/mb/dev/cleanup_52.json` |
| R15 | `n_slo/dev/dev53_stdout.log` | 39490 行；末行 19:04:13 正常 INFO；19:03/19:04 未见 ERROR/崩溃行 |
| R16 | dev-52 DB（只读 sqlite + sha256） | `sessions_total=8430`、`empty_ids=1`、`db_sha256=6b9d9676…` = 装置 backup sha（**bit-exact 还原**） |
| R17 | mtime 抽样 | 产品 src 最新 18:10:54（早于本轮 19:02）；`src/index.ts` 10-26；`current-note.md` 17:00；`public/**` 11-14；cherry 源码无 >18:20 变更；`mb/n_scan/live/**` 最新 18:30、`mb/dev/**` 最新 18:56；`.anchors/**` 最新 15:03 |

---

## 3. 必核项逐条判读

### A. R8 诚实性 —— **通过（含 2 条 INFO）**

| 子项 | 判读 | 证据 |
|---|---|---|
| MutationObserver 只读、不进生产路径 | **成立** | observer 仅存在于测试（L209–210/L237 `disconnect`）；本轮产品 src 无 mtime >18:10 的写（R17） |
| 证明「观测发生」 | **成立** | `expect(records.length).toBeGreaterThan(0)`（L227）；green 运行通过 |
| 证明「上界」 | **成立（但上界不可复算）** | `records.length ≤ 12`（L231）通过；实际条数未落证据（I-01） |
| 证明「受影响节点集」 | **成立** | `stateAttrMutations===1`（L228）+ `[...nodeIds]===['child_a']`（L229）通过 |
| 反事实「0 条时断言 >0 必失败」 | **成立但为恒真式** | L234–239：先 `takeRecords()` 丢弃残留、再同值重渲染得 `none.length===0`（L238 通过），随后 `expect(()=>expect(0).toBeGreaterThan(0)).toThrow()`（L239 通过）。该式在 0 值上必抛，只能证明「0>0 会抛」，不能证明「观测管线损坏时主判据能红」；真正守卫是 L227 的 `>0`（I-02） |
| 是否把「DOM mutation」冒充「全量重建必红」 | **没有（已如实登记）** | checklist §14.1 L475：「React 按值 diff ⇒ 全量重建也不会产生大量 DOM mutation；因此『全量重建必超上界』的反事实不成立，该反事实由 render 计数（RF-N1/R9）承担」。red 臂 RF-R8 亦通过（R13），与登记一致；`summary` 的 `expected_red` 不含 RF-R8（未冒充红先证） |
| 真实浏览器 DOM 上界 | **如实标未证明** | §14.1 L476「真实浏览器 DOM mutation 仍 `未证明`（需 IS-6 装置）」 |

> 结论：A 项的核心诚实性成立。**但同一文件内仍留有与该新用例矛盾的旧断言**（S-03）。

### B. IS-6 判定诚实性 —— **通过（N/SLO 未越级；参照数据经独立复算）**

| 子项 | 判读 | 证据 |
|---|---|---|
| N=10/20/50 是否写成实测/通过 | **没有；均 `undecidable(device_rejected_cross_instance_write)`** | IS6_STATUS L23–25；理由为「无合规 live 装置；现成装置仅 7 样本（<21）」 |
| N≥100 是否给 `rendered_capped_at_65` 证据 | **给出且可独立佐证** | IS6_STATUS L26–28、§3 L45–47（rendered 65）；产品常量 `MAX_SUBTREE_NODES=64`（R12）+ root ⇒ 65 |
| FPS 是否标 `display_refresh_coupling` | **是** | IS6_STATUS L30；`undecidable(display_refresh_coupling)`，110.48–118.76Hz |
| 状态-only / 终止 | **均 `undecidable`** | L32（`no_state_only_injection_surface`）、L34（`no_confirmed_terminal`） |
| 「性能达标 / N=200 已测 / fallback 已验」等越级表述 | **未发现** | L53–58 专列「不允许说」；全文无此类断言 |
| 参照数据真实性（`mb_live_reference.json`） | **逐档对回原始 samples，全部一致** | 独立复算：N10 118.42/118.76、N100 110.74/112.02、N200 110.48/111.17；long_task 总 1/6/12/14/14/14；commit p50/p95 全档一致；rendered 10/20/50/65/65/65；path 全 `true` |

> 一个口径提示（非越级）：表头 `rendered_nodes（实测参照）` 属 MB/dev-52 参照，§3 已明确「不是本支线证据」，可接受。

### C. 装置事故处置 —— **通过（还原为 bit-exact；未触碰共享面）**

| 子项 | 判读 | 证据 |
|---|---|---|
| 是否如实登记「装置写 dev-52 DB」 | **是** | IS6_STATUS L17、L75；`_dry.json`：`db_path` 指向 dev-52、`sessions_total 8430→10`；装置源码 `seed_sessions.py:47` 硬编码 dev-52（R11） |
| 是否还原（8430） | **是，且 bit-exact** | 只读核验：当前 `sessions_total=8430`、`empty_ids=1`、DB SHA256 = backup SHA256 = `6b9d96760a16b372ea60b0f94948187b80d40a9a2d290aa359d6924647fbd69f`（R16） |
| 是否未修改 MB 装置文件 | **是** | `mb/n_scan/live/seed_sessions.py` 18:16:18、`run_n_scan_live.py` 18:17:59（均早于本轮）；`mb/dev/**` 最新 18:56（R17） |
| 是否未触碰共享核/桥/23333 | **是** | `dev53_boot.json` shared_before/after 完全一致（4096:13844 / 8770:13364 / 23333:27940）；`cleanup_52.json` `shared_owners_unchanged=true`；只读 GET `/healthz`、`/global/health` |
| `OFFSET_REGISTRY` 是否有 53 IN USE / RELEASED | **有**，但 **RELEASED 行内容错误** | 见 S-02（端口写成 dev-52 的 5225/9385/23385；证据路径写成 `mb/dev/cleanup_52.json`） |

### D. 三值 / 残余 —— **通过**

| 项 | 判读 | 证据 |
|---|---|---|
| IS-6 = `当前不可判定` | **是** | tasks §14.5 L442；checklist §14.3 L498；IS6_STATUS §2 逐档 `undecidable`。（IS6_STATUS 首句用「未完成」表述，属措辞差异，非三值翻转） |
| IS 子支线 = `未闭合` | **是** | tasks §14.5 L444 |
| 显式登记「GN-004 复审未完成」 | **是，未冒充已审** | tasks §14.2 L418「待回填（本轮预算耗尽，未拉起）」；§14.6 L452「GN-004 复审未拉起（预算耗尽）——下一次接续必须先做」 |
| 其他残余 | 已登记 | tasks §14.6（合规装置、N≥100 截断、FPS 耦合、状态-only/terminal 缺面） |

### E. 写面 —— **通过（无越权写；2 条登记缺失见 INFO）**

| 检查 | 判读 | 证据 |
|---|---|---|
| `test_reports/f701a/is/**` | 本轮的写入面 | 目录内 19:02–19:05 新增大量证据文件 |
| `src/__tests__/is*.test.tsx` | 仅 `isNodeEdgeIncremental.test.tsx`（19:04:20） | 其余 is*.test 均 18:12 及更早 |
| `subs/*` append | 是（草案区） | `.eureka/specs/F701-a/subs/F701-a-IS/checklist.md` 19:05:31、`tasks.md` 19:05:38 |
| `OFFSET_REGISTRY.md` append | 是 | 53 IN USE / RELEASED 两行 |
| `cherry/**` 源码 | **无** | cherry 源码无 >18:20 变更（`out-offset-53/**` 为 dev 启动构建产物，19:02:14–15，非源码） |
| `public/**` | **无** | 最新 2026-11-14 |
| `.eureka/.anchors/**` | **无** | 最新 15:03（固定副本未被改写） |
| `current-note.md` | **无** | 17:00 |
| `src/index*` / 其他产品 src | **无** | `index.ts` 10-26；产品 src 最新 18:10:54 |

> 注：审查请求第 4 项把 append 位置写成 `.anchors/.../checklist.md §十四`，**与实际不符**——实际写入在草案 `.eureka/specs/**`（符合 rules-1 §4.3 J8「规划态只写草案、Homura 负责固定」）。`.anchors` 未被写，**不构成越权**（I-05）。

---

## 4. 发现表（HARD / SOFT / INFO）

**HARD：0**

### SOFT（3 条；需在移交前更正，送达人类）

| # | 发现 | 条件映射 | 证据 | 要求 |
|---|---|---|---|---|
| **S-01** | **设备状态误诊**：把「live 测量未完成」写成「CDP 不可用 / `:9386/json/version`、`:23386/` HTTP 超时 / TCP 假就绪」，并与自身留存的器械证据矛盾；无任何 TimeoutError 原始留痕。该错误扩散到 IS6_STATUS 首句 L3、§1 L14、§6 L74；checklist §14.2 L487；tasks §14.3 L427 | HC-1 / EC-3 / SC-3 | ① `dev53_boot.json` 19:02:31：cdp 200/15.1ms、api 200/59.7ms；② `preflight_dev53.json` 19:02:34：cdp version 200（39.6ms）、`/health` 200，7 项全 PASS；③ `_dry.json` 19:03:12：`cdp_connected.ok=true`（拿到 ws 页面目标 + `page_url=5226`）；④ `dev53_stdout.log` 至 19:04:13 仍正常 INFO 输出（39490 行），19:03/19:04 无 ERROR；⑤ 真实失败是 `status=UNDECIDABLE(wall_exceeded)` + `rendered_nodes=null` + `reload_ok=false`；⑥ IS6_STATUS §5 建议「装置前置门须加 /json/version 与 /health 双健康检查」，但 MB 装置脚本**已有**（`run_n_scan_live.py:480` cdp `/json/version`、`:483` `/health`），IS 的 preflight 亦已含且 PASS ⇒ 该建议与事实不符 | 更正为「/json/version 与 /health 在 19:02:34 均 200；dry-run 于 19:03:12 wall_exceeded、reload 未观测；此后健康状态无留痕 ⇒ `当前不可判定`」，或补原始超时证据（命令+时间戳+输出）。若确认存在真实超时，须同时给出「boot PASS 之后何时失效」的时间线 |
| **S-02** | **IS 自有装置脚本从 dev-52 复制遗留硬编码**，导致协调记录与证据指针错误：<br>① `dev_down_53.py:118` 写 `cleanup_52.json`（应为 `cleanup_53`）；<br>② `:121` 写 `5225/9385/23385`（实为 5226/9386/23386）；<br>③ `:123` 写 `evidence test_reports/f701a/mb/dev/cleanup_52.json`（实为 `is/n_slo/dev/cleanup_52.json`；`mb/dev` 下是 MB 的文件）；<br>④ `dev_up_53.py:171–172` 写 `logs → mb/dev/dev53_stdout.log`（该文件不存在，实为 `is/n_slo/dev/dev53_stdout.log`）；<br>⑤ IS6_STATUS L15 引用不存在的 `dev/dev53_cleanup.json` | HC-3 / EC-3 | 上述 file:line；`OFFSET_REGISTRY.md` 末行实际内容；`cleanup_52.json` 实际内容（`offset=53`、ports 5226/9386/23386、`ports_still_listening={}`）；`mb/dev` 无 dev53 日志 | 修复脚本（自家文件）并 **append 一条更正行**（append-only，不改旧行）：53 实际端口 5226/9386/23386、证据 `is/n_slo/dev/cleanup_52.json`；同步修正 IS6_STATUS 与 tasks §14.3 的指针 |
| **S-03** | **R8 元数据自相矛盾**：同一文件中 RF-R8 已成功使用 jsdom 的 `MutationObserver`，但旧断言仍称其不可用：<br>① 测试头 L13「`domMutations` 不在 jsdom 观测」；<br>② R1–R10 metrics L292–297 `R8.status='partial'`、`domMutations=null`、note「MutationObserver 计数在 jsdom **不可用** → 未证明」；<br>③ `view_probe/r1r10_good.json`（本轮 19:04:42 **重新生成**）继续携带同一错误 note；<br>④ tasks §13.6 L395「R8 `domMutations` 未证明 / jsdom 无 MutationObserver」 | HC-1 / EC-3 / SC-3 | 上述 file:line；`vitest` 环境为 `jsdom@26.1.0`（`vitest.config.ts: environment:'jsdom'`）且 RF-R8 通过 | 统一口径为「jsdom MutationObserver **可用**（测试窗口）；**真实浏览器/Profiler 上界**仍未证明」；同步 R1–R10 metrics note 与 §13.6 的残余表述（append 更正，不改历史） |

### INFO（6 条）

| # | 观察 | 说明 |
|---|---|---|
| **I-01** | RF-R8 上界 `≤12` 无标定依据 | L230 只给构成（节点属性 + 2 条 rail 状态/class），未记录实际 records 数与分解，无法复算「12 从何而来」；建议在证据 JSON 落 `records.length` 实际值。另：该上界在 BAD 臂同样通过（符合 §14.1 对 React 值 diff 的登记），故它只作「写入在界」观测，不作增量判据——口径正确 |
| **I-02** | 案内「红先证」为恒真式 | L239 `expect(()=>expect(0).toBeGreaterThan(0)).toThrow()` 在 0 值上必然成立；它不证明「观测管线损坏时主判据能红」。真正守卫是 L227 的 `records.length>0`。建议标为「器械自检（仅 0 例）」；若要增强，加负控（对未 `observe` 的容器断言 0）或落实际 records 数 |
| **I-03** | 参照数据分位口径未注明 | `mb_live_reference.json` 的 p95 实为最近秩（=样本 max）。**数据本身经独立复算全部一致**（见 §3-B），仅口径未写明，建议加 `quantile_method` 字段 |
| **I-04** | 写面声明不完整 | IS6_STATUS §6 L77 只列 `test_reports/f701a/is/** + OFFSET_REGISTRY + subs/*`，遗漏本轮实际修改的 `src/__tests__/isNodeEdgeIncremental.test.tsx`；另 dev 启动在 `cherry-studio-v1.9/out-offset-53/**` 生成构建产物（19:02:14–15，非源码，建议注明「非源码」） |
| **I-05** | 审查请求路径与实际不符 | 请求第 4 项指向 `.anchors/...§十四`；实际 append 在 `.eureka/specs/...` 草案（19:05:31/38），`.anchors` 固定副本 15:03 起未变。属**请求路径陈旧**，非执行者违规；建议移交时统一为「草案 + Homura 固定」两段式表述 |
| **I-06** | red 臂台账口径 | `summary_is_p0.json` red 臂 `failed=5`，但 `expected_red` 仅 4（RF-N1..N4）；多出的 R1–R10 metrics 测试为合法断言红，却未被列为 expected/unexpected。建议统一口径（expected 或 explicit extra），避免复核者误读 |

---

## 5. 结论

- **警示放行（CAUTION-PASS）**：HARD 0；硬性红线（假闭合 / 绕过预定义闭合信号 / 缺失强制结构）未触发。
- 未触发 SOFT_BLOCK（SB-A 方向漂移 / SB-B 假闭合证据 / SB-C 批量模板化均不成立）：任务方向未偏离；IS-6 未被宣称通过；无批量模板化确认。
- 本轮**没有**把未完成项写成通过：IS-6 / 状态-only / 终止 / FPS / N≥100 全部落在三值或 `undecidable`；GN-004 未完成已显式登记。
- 但 **S-01 是证据完整性问题**：一句「CDP 不可用/TCP 假就绪」与自身 boot/preflight/dry-run/日志四处证据矛盾，且无原始错误留痕；虽未抬升结论为「通过」，但会误导 PL/MB 去追不存在的设备缺陷。**应在移交人类前更正，并送达人类知悉。**

---

## 6. 未独立验证项（不得伪装已证）

1. **未复跑测试**：RF-R8 与其余用例的绿/红仅基于执行者产出的 `vitest` JSON 与 `summary_is_p0.json`（F40 run r5）；本轮未由本审查独立执行 vitest。RF-R8 的**实际 records 条数**未知（仅知 ≤12）。
2. **19:02:34–19:04:14 之间是否发生真实 HTTP 超时**：无留痕，`当前不可判定`（这正是 S-01 的核心）。日志显示该时段进程仍正常输出，但不能据此排除主线程短时阻塞。
3. **dry-run 的写库动作时序**：仅能从 `_dry.json` 的 before/after 与 DB bit-exact 还原推断，未独立重放该装置。
4. **MB 装置在 dev-52 正常路径下的行为**：未独立验证（只读其源码与产物），不在本轮范围。
5. **`avail 14368.6MB`（领用前）**：无独立 artifact（preflight 记录的 19:02:34 avail 为 10324.0MB；两者时点不同，资源门均通过）。
6. **上一轮 §十三 SOFT 处置的复核**：本审查为轻量 delta 复审，未重审上一轮 SOFT 的落实质量（上一轮结论 HARD 0 / SOFT 8 / INFO 6，见 `gn004_is_p1_view_review.md`）。

---

## 7. 后续动作（交 IS lead / PL）

1. **必做（移交前）**：按 S-01 更正设备状态表述（或补原始超时证据）；按 S-02 追加 `OFFSET_REGISTRY` 更正行并修 `dev_up_53.py` / `dev_down_53.py` 的 52 残留；按 S-03 统一 R8 元数据口径。
2. **建议**：落 RF-R8 实际 records 数与分位/上界推导（I-01/I-02/I-03）；补全写面声明（I-04）。
3. **不得**：以本审查替代 V4 人类裁决；不得把 R8 测试窗口结果写成「真实浏览器 DOM 上界已证明」；不得把 IS-6 写成完成/通过。
4. 下一次接续仍须先做 **GN-004 复审**（tasks §14.6 L452 已登记）。

---

> 本报告遵循六字段协议：审查对象（§1）、读取实体（§2）、核心证据（§3–§4）、结论等级（§5）、未独立验证项（§6）、后续动作（§7）。审查自身可被复核：按 §2 读同一批实体应复现 §3–§4 的结论。
