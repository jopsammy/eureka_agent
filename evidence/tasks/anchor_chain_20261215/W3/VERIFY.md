---
timestamp: "2026-12-15 15:50:00"
role: "W3 独立验证叶（外置独立核对）"
scope: "只读验证 + 仅写 test_reports/anchor_chain_20261215/W3/**"
independence: "不采信实施者自述；所有结论来自真实临时工程仓执行、独立 validator/producer/pytest 输出与改前快照比对"
---

# W3 独立验证报告：锚点全链路修复（force-init → freeze/renew → 星座缓存 → HSG 信号跟仓）

> 本叶未修改任何产品代码/规则/模板（`modules/**`、`.eureka/**`、`.opencode/**`、`public/**`、`cherry-studio-v1.9/**` 均未写）。
> 临时工程仓保留在 `test_reports/anchor_chain_20261215/W3/fixture/exp-bay`（主 fixture P）与 `exp-bay-nonok`（非 OK 反例 P2）；证据原始 JSON/日志在 `test_reports/anchor_chain_20261215/W3/evidence/`。
> 复算脚本在 `test_reports/anchor_chain_20261215/W3/scripts/`（可逐条重跑）。

## 总结判定

| 项 | 内容 | 判定 |
|---|---|---|
| 1 | 模板下发 / force-init 模拟 | **CONFIRMED** |
| 2 | 真实任务 freeze（media-modules 草稿副本） | **CONFIRMED** |
| 3 | 星座 producer v3 与 serve 缓存失效 | **CONFIRMED** |
| 4 | HSG 信号卡 / 声明头按工程仓注入 | **CONFIRMED**（含 1 项 CAUTION 观察） |
| 5 | app 仓库回归 pytest | **CONFIRMED（附注）**：根目录命令 1 setup error（既有测试路径假设）；模块目录 23 passed |
| 6 | 静态 / 一致性审查 | **6.1–6.4 CONFIRMED；6.5 FAILED（CAUTION：Homura prompt supersedes 语义自相矛盾）** |
| 7 | 最终判定 | **建议有条件放行人工实验舱活测**（无 P0/P1；2 项 CAUTION + 1 项低风险 harness 观察） |

无 P0/P1 缺陷。主要发现：**Homura prompt §4/§9「禁止 supersedes=self」与 §10.3 / renew 工具「supersedes=<旧 claim id>」及 validator L-06 同 id 链语义自相矛盾**（功能链不受影响，validator PASS，但提示词文本会误导 Homura）；另 HSG repo leaves 未携带 header 的 authority/scope 注册信息，导致合法冻结件在信号卡中保守判为 `critical authority_insufficient + scope:unregistered`（W1-B 变更档已声明 authority 恒 {} 的保守取向，但 scope:unregistered 与本仓 scopes.yaml 已注册事实不一致）。

---

## 1. 模板下发 / force-init 模拟 — CONFIRMED

**方法**：按 `EurekaProjectInitService` 语义在全新 fixture P 复制 `.eureka/{rules,skills,agents}` 递归树（跳过 `settings.json` / `__pycache__` / `.pyc/.pyo`），并建 `specs/config/documents/.gitkeep`；实测哈希与文本。

**证据**：`evidence/verify_01_init.json`；脚本 `scripts/verify_01_init.py`。

| 检查 | 结果 |
|---|---|
| P 文件总数 | 127（含 `.eureka/agents/Homura/` 3 件：prompt.md、tools/anchor_freeze.py、tools/anchor_header.schema.json） |
| `P/.eureka/agents/Homura/tools/anchor_freeze.py` 存在且 == canonical | 是，sha256 `AE6A44C381D9358B8CB367B6D920C025D018E8A9F289B6F973E5BE5582335846`（81703B） |
| `anchor_header.schema.json` == `public/schema/anchor/anchor_header.schema.json` | 是，sha256 `70303AF298A258DEDACE859544D927C01636FAD3E04B17E31A396104FC46F293`（10740B）；模板副本同 sha |
| 四份 Homura prompt 同文 | 是：`.eureka` / `.opencode` / `modules/模块2_状态投影引擎/agent_config/Homura/Homura_prompt.md` / P，另 `.opencode/skills/trae-to-opencode-migration/references/agents/Homura/prompt.md` 也同 sha `27F8EEF34CDEAC6B3DFE481D407DA42A55B6DF7E5E5102459EF03095F5C4DFCF`（8711B） |
| prompt 含操作卡 | 含 `anchor_freeze.py freeze`、`anchor_freeze.py renew`、`.eureka/specs/_draft-archive/`（`P/.eureka/agents/Homura/prompt.md:102,120,112`） |
| P 的 `rules-1/2/5.md` 含 2026-12-15 口径/归档/renew 段 | 全部命中（详见证据 JSON；三侧 `.eureka`/`.opencode`/P 均核） |
| `copyTemplateTree` 递归复制子目录 | 代码证据：`cherry-studio-v1.9/src/main/services/EurekaProjectInitService.ts:112`（`TEMPLATE_PAIRS=['rules','skills','agents']`）、`:424-442`（agents 走模板复制 → `copyTemplateTree`）、`:471`（函数定义）、`:500-507`（`entry.isDirectory()` 递归自调）、`:514-519`（仅跳过 `.pyc/.pyo`）、`:523-530`（force 覆盖/复制文件） |

**备注**：`modules/模块13_Homura-s-gun锚点契约/tools/` 下只有 `anchor_freeze.py` 与 `tests/`，没有 `anchor_header.schema.json`；schema 的 canonical 实际在 `public/schema/anchor/`（任务清单口径 1 即按 public schema 对照），模板副本与 public 逐字节一致。

---

## 2. 真实任务 freeze（media-modules 草稿副本） — CONFIRMED

**源**：`D:\视频与音乐产出模块\.eureka\specs\media-modules\`（只读复制；23 文件：5 文档 + 18 个 `research/*.md`，含大文件）。**P 内执行**（无 `modules/模块13`、无 `public/`、无 `--validator`）：

```
python .eureka/agents/Homura/tools/anchor_freeze.py freeze --task media-modules --approval-ref "human [V] W3 verification"
```

**证据**：`evidence/verify_02_freeze.json`、`evidence/verify_02_validator.json`；脚本 `scripts/verify_02_freeze.py`。

| 检查 | 结果 |
|---|---|
| freeze 退出码 | 0 |
| 草稿源未被改动 | 23 文件 sha256 before == after：**是** |
| 整树复制到 `P/.eureka/.anchors/specs/media-modules/` | 23 个任务文件 + `FREEZE.json`（共 24 文件）；清单与草稿一一对应，含全部 `research/**` |
| 非 5 件文件（research 等）字节一致 | 全部 byte 一致 |
| 5 件（spec/topology/tasks/checklist/note） | 每件 header 数 = 1、claims = 1；位置索引 = 2（H1 后空行后，validator AH-POSITION PASS）；`claim_scope=media-modules`、`claim0_claim_type=evidence`、`status=declared`、`asserted_status=未闭合`、`generation=1`、`supersedes=null`、`authority.kind=human` |
| body_hash 正确 | 5 件全部：剔除 header 后正文 == 原草稿（LF 归一），重算 sha256 == `claims[0].body_hash`（`sha256:<hex>` 去除前缀比对一致） |
| `P/.eureka/specs/media-modules/` 已不存在 | 是（`specs_original_gone=true`） |
| `P/.eureka/specs/_draft-archive/media-modules/` | 23 文件，文件集合与草稿一致、逐字节一致（含 research） |
| `scopes.yaml` | 创建于 `P/.eureka/.anchors/scopes.yaml`，`scopes:` 含 `scope: "media-modules"`（active，allowed_path_prefixes 固定区 + 归档区） |
| `README.md` | 创建且含 `media-modules` 登记 |
| `FREEZE.json` 字段 | 顶层：`freeze_id/task/kind/frozen_at_local/actor/authority/source_root/archive_root/target_root/scope/scope_registry/files[]/validation/archived_drafts/history/state_after_freeze`。`body_hash`、`file_sha256` 在 `files[]` 每条内（逐 doc）；`approval_ref` 在 `authority.approval_ref`（值=`human [V] W3 verification`）；`archive_root` 顶层；`validation` 顶层；`archived_drafts` 为 23 个归档路径数组。5 件 `file_sha256` 与当前文件实算全部相等；`body_hash` 与 header 一致；`original_draft_sha256` 与原草稿一致（`files` 5/5 true） |
| 写后自校验 | `validation.result=PASS`；`validation.validator={executed:false,path:null,reason:"no validator available"}`（P 独立仓无 validator，符合设计；jsonschema 用同目录副本） |
| **独立真实 validator** | 命令：`python modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py <P 5 件> --registry <P>/.eureka/.anchors/scopes.yaml --repo-root <P> --json-out evidence/verify_02_validator.json --quiet` → **exit 0 / verdict PASS / summary.block=0 / files=5 / claims=5 / hash_recomputations=5 / ah_carrier.header=5** |

**备注**：`FREEZE.json` 的 `body_hash/file_sha256/approval_ref` 非顶层扁平字段，而是分别位于 `files[]` 与 `authority.approval_ref`；语义齐全。

---

## 3. 星座 producer 与缓存失效 — CONFIRMED

**证据**：`evidence/snap1.json`、`evidence/verify_03_constellation.json`、临时缓存 `evidence/cache_repos_w3/`（monkeypatch `serve.REPO_CACHE_DIR` 至此，不触碰真实 `ui/data/repos`）；脚本 `scripts/verify_03_constellation.py`。

### 3.1 producer（独立运行）
```
python modules/模块13_Homura-s-gun锚点契约/ui/real_snapshot.py --repo-root <P> --out <evidence>/snap1.json --quiet
```
- exit 0；schema `hsg-real-snapshot/v3`；`scope=repo:exp-bay`；`source=repo`；`document_root=repo`
- `counts = {documents: 5, claims: 5, by_status: {declared: 5}, by_corpus: {eureka: 5, anchors: 0}}`；`members` 长度 5
- `lens = {global: 5, unclosed: 5, archive: 0, rings: {closed: 0, open: 5, unknown: 0}, archive_band: 0}`（合理：5 个 declared/未闭合 evidence，open=5）
- claim ids = `media-modules.doc.{checklist,note,spec,tasks,topology}`（含 media-modules claim id）
- 5 个 member 全部 `carrier=header`、`position_ok=true`（无无头副本；5 件均有头），generation 均 1

### 3.2 serve 缓存失效（不手工 refresh）
- import `ui/serve.py`，monkeypatch `REPO_CACHE_DIR` 到 W3 临时目录；包装 `_run_repo_producer` 计数。
- 首次 `ensure_repo_snapshot(P)`：producer 调用 1 次；生成缓存 `a306b80b05bd9eae.json` + sidecar `a306b80b05bd9eae.fp.json`；`note_generation=1`；fp=`479e66fa...299a89`（file_count=24, truncated=false）。
- 无变更再次 `ensure_repo_snapshot(P)`：producer 调用仍 = 1（缓存命中）。
- 执行真实 `anchor_freeze.py renew --task media-modules --status declared --asserted-status "未闭合" --approval-ref "W3 renew test" --doc note`：rc 0；note header generation 1→2，`supersedes="media-modules.doc.note"`。
- 再次 `ensure_repo_snapshot(P)`（**不手工 refresh**）：producer 调用 1→2（**自动重算**）；返回 `members_changed=true`；缓存内 `note_generation=2`；fp=`3b84daf2...b18da`（已变化）。
- 真实 `ui/data/repos` 目录：文件列表 + size + mtime_ns + sha256 前后完全相等（`real_repos_untouched=true`；无新增/改动）。

---

## 4. HSG 信号卡 / 声明头按工程仓注入 — CONFIRMED（含 CAUTION 观察）

**证据**：`evidence/verify_04_hsg.json`、`evidence/verify_04_prompt_P.txt`、`evidence/verify_04_prompt_P2_nonok.txt`；脚本 `scripts/verify_04_hsg.py`。
**环境**：`sys.path` 注入 `modules/`，`import 模块0_核适配层.u0_hsg_signal`；`configure(reset=True, enabled=True, push_fn=None, publisher=None, leaf_provider=lambda: ())`；无网络。

### 4.1 P（真实冻结 media-modules）
- `prepare_prompt("w3-session","hello",repo_root=str(P))`：
  - 返回文本 15 行；含 `[HSG 声明头 · 自动注入]`（`u0_hsg_signal.py:344`），声明头为 `repo_fs` 源：`docs=5 claims=5 shown=3 remainder=2`；可见行含 `media-modules | media-modules.doc.spec | 未闭合 | human | cdcf47865f53 | .eureka/.anchors/specs/media-modules/spec.md`
  - 同时注入 1 张信号卡（`injected_count=1`，boundary=`session_resume`，ok=false，status=`attention`，total_leaves=5，line_count=1；item key `media-modules::evidence`，critical=true，condition=`authority_insufficient`，同时命中 `scope:unregistered`）
  - `errors=[]`；session→repo 记录为 P 绝对路径
- 第二次 `prepare_prompt("w3-session","again",repo_root=str(P))`：`text2=="again"`、`injected2==[]`（header + card 去重均生效）
- `push_boundary("session_start","w3-session")`：`ok=false, status=attention, total_leaves=5, items_len=1`；`push_boundary("pre_closure","w3-session")` 同（`total_leaves=5`）。**leaves 来自 P（5）而非 eureka_agent 的 135**；另以 P2（多 1 个锚点）对照得 `total_leaves=6`，确证跟仓。

### 4.2 P2（非 OK 反例，P 的临时副本 + 第二个 task `w3-nonok`）
- 在 `W3/fixture/exp-bay-nonok/.eureka/.anchors/specs/w3-nonok/spec.md` 写入 `claim_type=closure`、`authority.kind=none` 的声明（不改 P、不改真实仓）。
- `prepare_prompt("w3-nonok-session","hello",repo_root=str(P2))`：文本含 `[HSG 信号卡` 与声明头；`injected_count=1`，`total_leaves=6`，`ok=false`，items 含 `media-modules::evidence`（critical）与 `w3-nonok::closure`（critical，condition 含 `claim_type:closure-unsettled`/`authority_insufficient`）；二次调用去重（`again`，injected=[]）。

### 4.3 bridge 纯函数
`u0_http_bridge.py:714-740`（`_extract_meta_repo_root` / `_resolve_prompt_repo`）实测：
- location.directory 优先：`{"directory": P}` + `{"metadata":{"workspace_root":"D:/other"}}` → P 路径；
- metadata.workspace_root → `D:/proj/meta`；嵌套 `data.info.repo_root` → `D:/proj/inner`；`info.workspaceRoot` → `D:/proj/camel`；坏 location 回退 metadata；空/None → `""`；`metadata.workspace_root` 嵌套 → `D:/proj/meta2`。

**CAUTION 观察（非清单 FAIL）**：P 的 header 明确含 `authority.kind=human`，P 的 `scopes.yaml` 也注册了 `media-modules`，但 repo leaves 构造 `_anchor_rows_from_docs`（`u0_hsg_signal.py:890-939`）不携带 authority、不过本仓 scopes registry，导致 fold 对所有 evidence/closure 文档保守判 `critical`（`authority_insufficient` + `scope:unregistered`）并每次会话首 prompt 注入 attention 卡。该取向已在 W1-B 变更档残差声明（authority 恒 `{}`），但与「合法 human authority / 已注册 scope」事实不一致，可能造成噪声；建议后续把 header `authority` 与 repo scopes.yaml 纳入 repo leaves（或明确设计口径为「repo 模式永远保守提示」）。

---

## 5. app 仓库回归 pytest — CONFIRMED（附注 1 项既有 harness 路径假设）

证据输出：`evidence/pytest_anchor_freeze.txt`、`evidence/pytest_hsg.txt`、`evidence/pytest_hsg_moduledir.txt`、`evidence/pytest_cache_invalidation.txt`。

| 命令 | 结果 |
|---|---|
| `python -m pytest "modules/模块13_Homura-s-gun锚点契约/tools/tests/test_anchor_freeze.py" -q` | **14 passed**，exit 0（16.38s） |
| `python -m pytest modules/模块0_核适配层/test_u0_hsg_signal.py modules/模块0_核适配层/test_u0_hsg_signal_repo.py -q`（根目录，清单原命令） | **22 passed, 1 error**；setup error：`ModuleNotFoundError: No module named 'test_u0_http_bridge'`（`test_u0_hsg_signal.py:216`，预存测试类 `setUpClass` 直接 `import test_u0_http_bridge`） |
| 同上，在 `workdir=modules/模块0_核适配层` 执行 `python -m pytest test_u0_hsg_signal.py test_u0_hsg_signal_repo.py -q` | **23 passed**，exit 0（5.06s） |
| `python -m pytest "modules/模块13_Homura-s-gun锚点契约/ui/tests/test_repo_cache_invalidation.py" -q` | **8 passed**，exit 0（0.77s） |

**归因**：`modules/模块0_核适配层/test_u0_hsg_signal.py` 文件 mtime 为 2026-11-04（非本次改动），其桥集成测试依赖把模块目录加入 `sys.path`（实现者变更档即注明从模块目录运行）；本次 W1-B 新增 `test_u0_hsg_signal_repo.py` 11 用例全部通过。属**既有测试运行方式（cwd）敏感性**，非本次功能回归；建议将该测试的 import 改为基于 `__file__` 的 path 注入或在模块目录运行。

---

## 6. 静态 / 一致性审查

证据：`evidence/verify_06_audit.json`、`evidence/diffs/*.diff`、`evidence/verify_06_renew_tool_out.json`、`evidence/verify_06_validator_after_renew.json`；脚本 `scripts/verify_06_audit.py`。

### 6.1 D 的规则/提示词追加与改前快照 diff — CONFIRMED
改前快照 `.trae/documents/archive/assets/anchor_chain_20261215/` 共 10 文件；逐文件 unified diff 落 `evidence/diffs/`：

| 文件 | removed | added | 结论 |
|---|---:|---:|---|
| `.eureka/rules/rules-1.md` / `rules-2.md` / `rules-5.md` | 0 / 0 / 0 | 1 / 2 / 2 | add-only，原语义保留 |
| `.opencode/rules/rules-1.md` / `rules-2.md` / `rules-5.md` | 0 / 0 / 0 | 1 / 6 / 2 | add-only；`.opencode` 侧原有内容无删除（rules-2 追加独立 §1.3 最小同步段，未动既有章） |
| 4 份 Homura prompt（`.eureka`、`.opencode`、migration ref、module2） | 1/1/1/1 | 45/45/45/45 | 仅 §8 第 1 条按设计改写（旧：固定/写入均调 `anchor_validate` → 新：四锚固定走 `anchor_freeze.py` 内建校验，`--validator` 可选；运行态锚点仍守 `anchor_validate`），并追加 §10 操作卡；同文 sha 全等 |

`.opencode` 侧特有内容未丢（规则 removed=0；prompt 唯一 removed 行为新旧口径替换行，非独有章节）。

### 6.2 sha / 副本一致性 — CONFIRMED
- `anchor_freeze.py` canonical == 模板副本：`AE6A44C3...2335846`（byte equal 亦验 true）
- schema 模板 == `public/schema/anchor/anchor_header.schema.json`：`70303AF2...6F293`
- 5 份 prompt 同 sha：`27F8EEF3...C4DFCF`
- `ui/serve.py` = `0F96CF9F...3FA4832`（与 W2-C 档一致）；`ui/real_snapshot.py` = `713E3F62...E0DA406`（与档基线一致，未被本次改动）
- `test_anchor_freeze.py` = `5E2ADEA1...A0D5BF`、`test_repo_cache_invalidation.py` = `FCFB0772...EF8E4851`（与档一致）

### 6.3 越界文件核对 — CONFIRMED（附环境说明）
- 快照 10 文件全部命中 W2-D 授权/续接批范围；模板新增 `anchor_freeze.py` + `anchor_header.schema.json` 命中授权。
- `public/schema/anchor/*` mtime 为 2026-11-12/19，今日未改（本次链路未触碰 public 契约）。
- 说明：全产品目录 mtime=今日扫描共 6310 文件，其中绝大多数为并发活性进程/其他支线写入（如 `cherry-studio-v1.9/out*` 3064×2、`modules/模块0_核适配层` B7/F34 运行数据与别的任务、`public/schema/terminal/*` 等），**不能归因本链路**；本链路允许清单内 19 个文件全部有 mtime 记录且与变更档一致。结论：无本链路越界写入证据。

### 6.4 新工程仓独立性与可选 --validator — CONFIRMED
- P 内 `P_has_modules=false`、`P_has_public=false`；`python .eureka/agents/Homura/tools/anchor_freeze.py --version` → `anchor_freeze 1.0.0`（exit 0）；freeze 阶段不传 `--validator` 成功（`validation.validator.executed=false, reason="no validator available"`）。
- 可选 `--validator` 从 app 路径：在 P 执行
  `python .eureka/agents/Homura/tools/anchor_freeze.py renew --task media-modules --status declared --asserted-status "未闭合" --approval-ref "W3 optional validator renew test" --doc note --validator D:\eureka_agent\modules\模块13_Homura-s-gun锚点契约\validators\anchor_validate.py`
  → rc 0；`history[-1].validation.validator.executed=true`、`returncode=0`、`verdict=PASS`、`summary.block=0`、`path` 指向 app validator；`history` 共 3 条。
  （注意：顶层 `validation` 保留 freeze 结果；renew 的 validator 结果写在 `history[-1].validation`，非刷新顶层 —— 结构如此，非失败。）
- renew 后独立 validator 5 件：exit 0 / PASS / block=0 / files=5 / claims=5。

### 6.5 Homura prompt §9/§4 与 §10.3/renew 的 supersedes 语义 — **FAILED（CAUTION）**
- prompt 自相矛盾点：
  - `.eureka/agents/Homura/prompt.md:42`（§4）：“`supersedes`：修正必须新 `generation` + `supersedes=<旧 claim id>`；首代写 `null`；`supersedes=自身 id` 视为 no-op，禁止。”
  - 同文件 `:87`（§9）禁止项含 `supersedes=self`。
  - 同文件 `:123`（§10.3）：“以新 generation + `supersedes=<旧 claim id>` 重声明”。
- 实际工具/validator 语义：claim id 跨 generation 不变（renew 衍化同一 claim lineage），`anchor_freeze.py:1761-1764` 设 `new_claim["supersedes"]=old_id`（与 `new_claim["id"]` 字面相同）；validator L-06 同 id 链 `anchor_validate.py:2005-2015` 要求 `cur_claim.supersedes == cid`（否则违规）。
- 实测：P 的 note 经 renew 后 header `id="media-modules.doc.note"`, `generation=4`, `supersedes="media-modules.doc.note"`；独立 validator exit 0 / PASS / block=0。注：单文档只含新代时 validator L-06 对目标不在校验集仅记 note（`notes`: `supersedes target 'media-modules.doc.note' not present in validation set; not judged`，`anchor_validate.py:1929-1939`），PASS 不代表跨代目标被独立判定；但同代链规则原文明确要求 `supersedes == cid`。
- **判定**：提示词把「旧 claim id」与「自身 id」视作互斥，但稳定 claim id 下二者字面同一 → **prompt 自相矛盾（FAIL/CAUTION）**。功能链实际按 validator/tool 语义工作，不阻断执行，但会误导 Homura 执行者。
- **建议（不自行改）**：改写 §4 line 42 与 §9 line 87 为「禁止同 generation 自引用（未升 generation / 指向同代实例）；generation+1 时必须 `supersedes=<同 claim id 的上一代>`（与 validator L-06 / renew 一致）」，消除与 §10.3 文本冲突。

---

## 7. 最终判定与残差

### 7.1 缺陷清单（按严重度）
| 级别 | 项 | 说明 / 可复现 |
|---|---|---|
| P2 · CAUTION（文档/口径） | Homura prompt §4/§9 `supersedes=self` 禁止 vs §10.3/renew/validator 同 id 链 | 见 6.5；复现：对 fixture P 执行 renew 后读 note header：`id==supersedes=="media-modules.doc.note"`，generation=4，validator PASS block=0；prompt:42/87/123 文本矛盾 |
| P3 · CAUTION（行为噪声/口径） | HSG repo leaves 丢失 header authority 且不读 repo scope registry → 合法冻结件恒判 `critical authority_insufficient` + `scope:unregistered` | 见 4.3 观察；P 首 prompt 注入 attention 卡；`u0_hsg_signal.py:890-939` 仅映射必填字段不含 authority；修复需产品决策（W1-B 已声明保守取向但 scope 文案与注册事实不符） |
| P3 · 观察（既有测试 harness） | 根 cwd 执行 `pytest modules/模块0_核适配层/test_u0_hsg_signal.py ...` setup error `ModuleNotFoundError: test_u0_http_bridge` | 见 §5；`test_u0_hsg_signal.py:216`（mtime 2026-11-04）；模块目录运行 23 passed |
| P4 · 文档措辞 | 控制总控/变更档称 schema canonical 在 module tools，但 module tools 下无 schema（canonical 实际为 public schema，模板副本一致） | 见 §1 备注；不影响哈希一致性 |

### 7.2 残差 / 未闭合
- 未在真实 `D:\视频与音乐产出模块` 上执行 freeze/renew（按只读约束未写该真实仓）；验证用其草稿完整副本（23 文件含 research/大文件），源哈希前后未变。
- 未做长时/多会话 UI 端到端（本叶为无网络/无可见窗命令级验证）；星座 HTML 渲染未测，producer + serve API 语义已实测。
- 未验证 `renew --status closed` 在本 W3 fixture 上的独立 validator（W1-A 自测覆盖，且清单未要求）；本轮 renew 用 declared。
- 未验证外部真实内核/桥在线注入（bridge 纯函数解析已实测；`prepare_prompt` 用模块 API 实测）。
- 全局 mtime 扫描受并发活跃进程/其他支线写入污染，无法作为归属证据；以改前快照 + 授权清单 + 定向哈希为据。

### 7.3 是否建议放行人工实验舱活测
**建议：放行（有条件/附注）**。
- 端到端机械链全绿：force-init 模板复制 → 独立工程仓 freeze（机械头/归档/scope/FREEZE）→ 独立 validator PASS → 星座 producer v3（5/5/5）→ renew 后缓存自动失效重算（1→2 次 producer、gen 1→2）→ HSG 按工程仓注入声明头/信号卡且去重；无 P0/P1。
- 放行前/并行建议处理：① 修 Homura prompt 的 supersedes 文本矛盾（6.5，避免人工活测中 Homura 被自身提示词误导）；② 确认 HSG repo leaves 是否应纳入 authority/repo scope registry（否则每次会话首 prompt 都会出现 attention 卡噪声）；③ 修/约定 `test_u0_hsg_signal.py` 的运行目录或 import 路径。

### 7.4 独立复算结论（简要）
以全新 fixture P 真实复跑：模板下发与哈希一致；media-modules 真实草稿 freeze 产出 5 个合法单 header/单 claim、body_hash 与草稿一致、research 全量归档、validator 独立 PASS（block=0）；producer v3 产出 5 documents/5 claims/5 members 且全为 header carrier；renew 后 serve 缓存无需刷新即重算并反映新 generation；HSG 声明头含 media-modules claim 行、卡片 leaves=5（P2=6，非 app 135）、二次去重；回归 pytest（freeze 14、cache 8、HSG 模块目录 23）全绿；唯一确认缺陷为 prompt supersedes 文本自相矛盾（功能链不受影响）及 HSG repo leaves 保守判 critical 的口径/噪声观察。

---

## 附：证据索引
- 脚本：`scripts/verify_01_init.py`、`verify_02_freeze.py`、`verify_03_constellation.py`、`verify_04_hsg.py`、`verify_06_audit.py`
- 主证据：`evidence/verify_01_init.json`（1a3117f87064fbc2…）、`verify_02_freeze.json`（df1d146d721d4eac…）、`verify_02_validator.json`（e3712b283d33b4af…）、`verify_03_constellation.json`（8ea56d1880f410f6…）、`snap1.json`（8d85538839cc16a5…）、`verify_04_hsg.json`（f61c6cf5e6730263…）、`verify_06_audit.json`（35645e38930e7981…）、`verify_06_validator_after_renew.json`（456ddfff4a24bb95…）
- pytest 日志：`evidence/pytest_anchor_freeze.txt`（14 passed）、`pytest_cache_invalidation.txt`（8 passed）、`pytest_hsg.txt`（根目录 22 passed,1 error）、`pytest_hsg_moduledir.txt`（模块目录 23 passed）
- fixture：`fixture/exp-bay/`（主）、`fixture/exp-bay-nonok/`（非 OK 反例）
- diff：`evidence/diffs/*.diff`

---

# 复验轮（Round 2）— 2026-12-15 16:0x

> 角色：W3 独立验证叶续接（仍不改产品代码；新写仅在 `test_reports/anchor_chain_20261215/W3/**`）。
> 方法：全部真实命令复跑，不采信实施者自述；使用**全新 fixture** `fixture/exp-bay-r2`（P2）与 `fixture/exp-bay-r2-nonok`（P3），不复用前轮 P。
> 脚本：`scripts/verify_round2_core.py`；原始证据：`evidence/verify_round2_*.json` / `round2_parallel*` / `round2_pytest_*` / `round2_test_*`。

## 前轮问题状态更新

| 前轮问题 | 状态 | 复验证据 |
|---|---|---|
| P2 · Homura prompt `supersedes=self` 文本矛盾 | **CLOSED** | 四份 prompt 8951B、sha256 全等 `C92DE9DE2375D7025C9DBC995FFDAC62032A11FF1E23ECB9B4CE3E33501516F3`；无 `supersedes=self` / `supersedes=自身 id`；line42/87 改为「同 generation 自引用禁止；同一 claim id 跨 generation 续代合法（validator L-06 接受；由 `anchor_freeze.py renew` 执行）」；§10 renew 语义保留（line120/123） |
| P3 · HSG repo leaves 丢 authority/evidence/valid_until + push 未传 repo registry | **CLOSED** | 健康 P2：`prepare_prompt` 只注声明头、**不注信号卡**；`push_boundary("session_start")` → `ok=true / status=nominal / total_leaves=5 / items=[]`、`lines=["OK | boundary=session_start ..."]`；5 leaves 全 `authority.kind=human`、`evidence_len=1`、`valid_until` 非空；无 `unregistered` / `authority_insufficient` 项。非 OK P3：仍注入信号卡，item condition=`authority_insufficient`，无 `unregistered` 误报 |
| P3 · 既有测试 root-cwd 敏感性（观察） | **仍为观察项（非阻塞）** | 本轮按清单 workdir `modules/模块0_核适配层` 跑 27 passed；`test_u0_hsg_signal.py` 未改（mtime 2026-11-04）。未把该观察当 F1/F2 缺陷 |
| P4 · schema canonical 措辞 | 未变（措辞级，不影响） | schema 模板 sha `70303AF2...6F293` == public；P2 复制后实测一致 |

## 复验逐项判定（1–6）

### R2-1 四份 prompt sha 与文本 — CONFIRMED
- 路径 4 份（`.eureka/agents/Homura/prompt.md`、`.opencode/agents/Homura/prompt.md`、`modules/模块2_状态投影引擎/agent_config/Homura/Homura_prompt.md`、`.opencode/skills/trae-to-opencode-migration/references/agents/Homura/prompt.md`）：均 **8951 bytes**、sha256 **`C92DE9DE2375D7025C9DBC995FFDAC62032A11FF1E23ECB9B4CE3E33501516F3`**，全等且等于声明值。
- grep：`supersedes=self`、`supersedes=自身 id`/`自身id` 四份均 **False**；`续代合法` 均 True；`anchor_freeze.py renew` 均 True；`supersedes=<旧 claim id>` 均 True（§10 renew 保留）。
- 关键行（`.eureka/.../prompt.md`）：`:42` 同 generation 自引用禁止 + 跨 generation 合法；`:87` 禁止项同步改写；`:123` renew 语义保留。
- 证据：`evidence/verify_round2_init.json`（`audit.prompt_checks`）。

### R2-2 全新 P2 force-init 模拟 — CONFIRMED
- 新建 `fixture/exp-bay-r2`（复制 `.eureka/{rules,skills,agents}` 递归模板，建 `specs/config/documents/.gitkeep`）：127 文件；Homura 目录 3 件（prompt、tools/anchor_freeze.py、tools/anchor_header.schema.json）。
- `P2/.eureka/agents/Homura/prompt.md` sha = 新 sha `C92DE9DE...16F3`（与声明相等）。
- `P2/.eureka/agents/Homura/tools/anchor_freeze.py` = `AE6A44C381D9358B8CB367B6D920C025D018E8A9F289B6F973E5BE5582335846`（== canonical `modules/模块13.../tools/anchor_freeze.py`）。
- `P2/.eureka/agents/Homura/tools/anchor_header.schema.json` = `70303AF298A258DEDACE859544D927C01636FAD3E04B17E31A396104FC46F293`（== `public/schema/anchor/anchor_header.schema.json`）。
- P2 `rules-1/2/5.md` 均含 2026-12-15 固定/归档/renew 段（逐关键词 true）。
- 证据：`evidence/verify_round2_init.json`。

### R2-3 真实 media-modules freeze / validator / producer / 缓存失效（新 fixture 复跑） — CONFIRMED
- 源 `D:\视频与音乐产出模块\.eureka\specs\media-modules`（23 文件，只读复制；源前后 sha 未变）。
- `freeze`（cwd=P2、不传 `--validator`）：exit 0；固定区 24 文件（23 任务文件 + `FREEZE.json`）；`_draft-archive/media-modules` 23 文件与源逐字节一致；原 `P2/.eureka/specs/media-modules` 不存在；5 件 header=1/claims=1、scope=`media-modules`、`claim_type=evidence`、`status=declared`、`asserted_status=未闭合`、generation=1、supersedes=null、authority.kind=human；剔除 header 后正文 == 源草稿（LF）、body_hash 重算一致；`scopes.yaml` 已建且含 media-modules；`README.md` 已建。
- 独立 validator（app 路径，`--registry P2 scopes.yaml --repo-root P2`）：exit 0 / verdict `PASS` / block=0 / files=5 / claims=5 / hash_recomputations=5 / carrier header=5。
- producer（`--repo-root P2 --out evidence/verify_round2_snap.json`）：exit 0；schema `hsg-real-snapshot/v3`；counts `{documents: 5, claims: 5, by_status: {declared: 5}}`；members=5；lens `{global: 5, unclosed: 5, archive: 0, rings: {closed: 0, open: 5, unknown: 0}}`；members 全 `carrier=header`/`position_ok=true`；ids 5 个 media-modules claim。
- serve 缓存（monkeypatch `REPO_CACHE_DIR` → `evidence/cache_repos_w3r2`）：首次 `ensure_repo_snapshot(P2)` producer 1 次（缓存 `ac0e05af71018271.json` + `.fp.json`，fp `3d2e2a93...`）；无变更再次 ensure 仍 1 次；执行 renew note（exit 0；note generation 1→2、supersedes=`media-modules.doc.note`）；再次 ensure **不手工 refresh** → producer 1→2、`members_changed=true`、`note_generation=2`、`fp_changed=true`；真实 `ui/data/repos` 前后文件/size/mtime/sha 完全一致（未触碰）。
- 证据：`evidence/verify_round2_freeze.json`、`evidence/verify_round2_validator.json`、`evidence/verify_round2_constellation.json`、`evidence/verify_round2_snap.json`。

### R2-4 HSG 健康/非 OK/去重/helper/push 冒烟 — CONFIRMED（核心闭合）
- 健康 P2（5 件权威/证据/valid_until 齐全、本地 registry 注册）：
  - `hsg._repo_leaves(P2)`：5 leaves；全部 `authority.kind=human`（`actor=human`）、`evidence_len=1`、`valid_until` 非空、`claim` 含 14 字段（`claim_keys` 含 authority/evidence/valid_until 等）。
  - `configure(enabled=True, reset=True)`；`prepare_prompt("w3r-session","hello",repo_root=P2)`：输出 8 行，含 `[HSG 声明头 · 自动注入]` 与 media-modules claim 行（如 `media-modules | media-modules.doc.spec | 未闭合 | human | cdcf47865f53 | .eureka/.anchors/specs/media-modules/spec.md`），**不含 `[HSG 信号卡`**，`injected=[]`；`errors=[]`。全文见 `evidence/verify_round2_prompt_P2.txt`。
  - `push_boundary("session_start","w3r-session")`：`ok=true / status=nominal / total_leaves=5 / items=[]`；`lines=["OK | boundary=session_start | status=nominal | clusters=1 leaves=5 | I=intact V=unknown C=complete S=open(1)"]`；`mentions_unregistered=false`；无 critical item（注：卡字典含数值计数字段 `authority_insufficient: 0`，非 item/condition，items 为空）。`pre_closure` 同样 `ok=true/status=nominal/total_leaves=5/items=[]`。
  - 第二次 `prepare_prompt("w3r-session","again",repo_root=P2)`：返回 `"again"`、`injected=[]`（dedup）。
- 非 OK P3（P2 副本 + `.eureka/.anchors/specs/w3r-nonok/spec.md`，scope=`media-modules` 已注册、`claim_type=closure`、`status=declared`、`authority.kind=none`）：
  - `prepare_prompt("w3r-nonok-session","hello",repo_root=P3)`：输出含 `[HSG 声明头 · 自动注入]` 与 `[HSG 信号卡`（injected=1）；card `ok=false/status=attention/total_leaves=6/line_count=2`；item `key=media-modules::closure`、scope=media-modules、condition=`authority_insufficient`（meaning 同时含 `claim_type:closure-unsettled` 与 `authority:insufficient`）；**无 `unregistered` 文本/误报**；二次调用 dedup（`"again"`, injected=[]）。
  - 全文：`evidence/verify_round2_prompt_P3_nonok.txt`。
- bridge helpers：`_resolve_prompt_repo` location 优先、metadata.workspace_root、嵌套 data.info.repo_root、workspaceRoot、空/None 全部符合（`evidence/verify_round2_hsg.json` → `bridge`）。
- `signal_api.push` 冒烟：
  - 签名：`(boundary, leaves=None, *, constellation=None, card=None, delta=(), budget=8, at=None, log=None, registry=None)`（`registry` add-only 默认 None）。
  - `push("session_start", leaves=())` → `ok=true/status=nominal/total_leaves=0/items=[]`（默认参数不破坏）。
  - `push("session_start", leaves=5 leaves, registry=P2 scopes.yaml)` → `ok=true/status=nominal/total_leaves=5/items=[]`。
  - `push("session_start", leaves=5 leaves)`（不传 registry）→ `ok=false/status=attention/items=1 condition=unregistered_scope`（默认 legacy 语义保留，未污染默认行为）。
  - 旧 monkeypatch `push_fn(boundary, leaves, *, at=None)`（无 registry 参数）→ 正常调用无异常（调用记录 `leaves=5`，card ok）；新 `push_fn(..., registry=None)` → 收到 `registry=<P2>/.eureka/.anchors/scopes.yaml`。
- 证据：`evidence/verify_round2_hsg.json`。

### R2-5 回归测试与相关既有测试 — CONFIRMED
| 命令 | 结果 |
|---|---|
| `python -m pytest "modules/模块13_Homura-s-gun锚点契约/tools/tests/test_anchor_freeze.py" -q` | **14 passed**，exit 0（15.62s） |
| `workdir=modules/模块0_核适配层`：`python -m pytest test_u0_hsg_signal.py test_u0_hsg_signal_repo.py -q` | **27 passed**，exit 0（7.71s） |
| `python -m pytest "modules/模块13_Homura-s-gun锚点契约/ui/tests/test_repo_cache_invalidation.py" -q` | **8 passed**，exit 0（0.76s） |
| `python -m py_compile u0_hsg_signal.py signal_api/push.py test_u0_hsg_signal_repo.py` | exit 0（COMPILE_OK） |
| 既有相关：`python test_reports/f37/hsg/full_authorization/w1/test_w1_integration.py --mode green --evidence evidence/round2_test_w1_integration.json` | **GREEN_OK 11/11**，exit 0（wall 0.074s；0.074s own） |
| 既有相关：`workdir=modules/模块14_崔判官系统`：`python test_f37_w1_leaf_cui.py --mode green` | **32 tests OK，MODE=green RESULT=PASS**，exit 0 |
- 输出：`evidence/round2_pytest_anchor_freeze.txt`、`round2_pytest_hsg_moduledir.txt`、`round2_pytest_cache_invalidation.txt`、`round2_py_compile.txt`、`round2_test_w1_integration.log/.json`、`round2_test_leaf_cui.log`。
- 说明：`test_reports/f37/hsg/h09/tools/run_h09.py` 为重型 harness 且会写其自身 H09 evidence 目录（超出本叶 W3 写面），本轮未直接执行；以 `py_compile` + 直接 push 冒烟（默认/registry/legacy）+ 上述既有测试覆盖。既有 `test_f702_yellow_bridge_semantics` 的无关旧失败（`test_brg011_checkpoint...`）本轮未跑，不归本次改动。

### R2-6 修复面审计 — CONFIRMED
- 声明 sha 实测全等：`u0_hsg_signal.py` = `1E73C330A6335C6969F9A215509388881B960C7F8050A0FD802F500236BEBBF8`；`signal_api/push.py` = `75A65023DECCB3FCA9027F641DD858440B55DFB69DB5626E836F0D2C91231C63`；`test_u0_hsg_signal_repo.py` = `33F8C2E3263B3A5352F937AC91FE830879F5BFB317487FFC29F33411DC0EC96C`；四份 prompt = `C92D...16F3`；`u0_http_bridge.py` 与复验前一致（`6E1BC35F...C979A9A`，本轮未改）。
- 修复面 mtime/文件列表（cutoff 2026-12-15T15:50:00）：预期 7 文件全部出现：4 份 prompt（15:51:49–55）、`u0_hsg_signal.py`（15:52:19）、`signal_api/push.py`（15:52:21）、`test_u0_hsg_signal_repo.py`（15:53:03）；变更档 15:54:38（W1-B 档 15:54:55）。
- 越界核对：`.eureka` 除 `.eureka/agents/Homura/prompt.md` 外**无其他改动**（`eureka_other_changed=[]`）；`.eureka/.anchors/**` 无改动（`eureka_anchors_changed=[]`）；`public/` 无 cutoff 后改动；`cherry-studio-v1.9` 与 `u0_bridge_standalone.py` 的 cutoff 后改动为其他并发工作线（非 F1/F2 声明文件，不能归因本修复）。`anchor_freeze.py`/`serve.py` mtime 早于 cutoff 未变。
- add-only 兼容：`push.py:285` 新 keyword `registry` 默认 None；旧 `push_fn` 无该参数时 `push_boundary` 走旧 calls；新 `push_fn` 收到 repo registry 路径（见 R2-4）。
- 证据：`evidence/verify_round2_init.json`（`audit`）。

## 最终判定（Round 2 后）
| 项 | 判定 |
|---|---|
| 1 prompt sha/文本 | **CONFIRMED**（P2 CLOSED） |
| 2 P2 force-init 模板 | **CONFIRMED** |
| 3 freeze/validator/producer/缓存失效 | **CONFIRMED** |
| 4 HSG 健康/非 OK/去重/helper | **CONFIRMED**（P3 CLOSED） |
| 5 回归 + 相关既有测试 | **CONFIRMED** |
| 6 修复面与兼容审计 | **CONFIRMED** |

**新增缺陷**：无（前轮 P2/P3 CAUTION 均 CLOSED；无 P0/P1/P2/P3 新缺陷）。
**残余（非阻塞）**：
- H09 重型 harness 未在本叶直接执行（写面边界），以直接 push 冒烟 + `test_w1_integration`/`test_f37_w1_leaf_cui` 覆盖；如需最强证据可由有权限方补跑 H09。
- 既有 root-cwd pytest harness 路径敏感性仍在（`test_u0_hsg_signal.py:216`）；按模块目录运行 27 passed，非本次改动。
- 真实 `D:\视频与音乐产出模块` 未直接写入（用其 23 文件草稿副本验证）；未做 UI 长时渲染/真实内核在线注入。

**最终放行建议：建议放行——可直接进入人工实验舱活测**。两项 CAUTION 已真实复验关闭，机械链/信号卡/缓存/回归全绿，无阻塞项；残余仅为非阻塞的测试覆盖方式与真实环境活测边界。
