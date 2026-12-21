# f42 · MDLT recipe 回填与 TUI 手法增强证据（recipe_fill）

- 日期：2026-11-26（第二断面）
- 角色：f42 MDLT recipe 维护叶（单闭合叶级）
- 人类授权（逐字要领）：「直接授权。tui 的 MDLT 是一个关键的登记，必须充分考虑手法，**实践过后没问题后再对 MDLT 关于 tui 部分手法进行增强**。」
- 依据：`test_reports/f42/phase1/_LIVE/{METHODS.md,RESULTS.md,RECIPE_INPUT.md,DEVICE_STATE.md}` + `_LIVE/evidence/**`（S4 起源矩阵、S5 拉起、S6 树、R3 OS 深链、L1 后端口、d5/d6 修复）。
- 纪律：只回填**已实测跑通**的步骤；未跑通保持 `未验证`/`BLOCKED` 并写明原因；不改 SKILL 骨架、不改 `rules-MDLT`、不重排既有 runbook 章节；不写 `public/**`/`.eureka/**`/`modules/**`/cherry/`current-note.md`；不 git；不打印密钥。

---

## 一、逐 recipe 回填 / 升版表

| recipe_id | 回填字段（P1 已实测步骤） | 依据证据 | 升版 | 未验证子项（保持不绿） |
|---|---|---|---|---|
| f42_p11 | 真实桥 8770 + deepseek-flash，ConPTY 起 TUI；TUI 自发 prompt「OK42」或外部 POST 造回合；strip ANSI 屏含 `OK42`+lines 增长；自检=桥 prompt 200（id 在 `data.id`）+屏含新文本 | `d6_prompt.json`(assert OK42, PASS)、`b1_tui_stream.json`(lines_max=14) | **0.1.0→1.0.0** | P2 tool/thinking 帧环未单独取证 |
| f42_p12 | ConPTY 键入 `你好`+Enter；strip 后屏含连续 CJK 且 `FFFD=0`；快照子串断言 | `b2_cjk_input.json`(PASS) | **0.1.0→1.0.0** | 长历史(≥100行)/虚拟滚动/follow 未单独活测 |
| f42_p13_input | `/help`+Enter→模态含 `/quit` `/retarget`；`/retarget http://127.0.0.1:9`+Enter→模态「已切换桥目标（旧桥任务保留）」；响应性 `/retarget`(28键)到模态 ≤3s（3次中位） | `d2fix_retarget_{1,2,3}.json`(3/3 PASS, ≤3s)、`b2_help_30s`/`b2_cjk_input` | **0.1.0→1.0.0** | IME 组合输入、bracketed paste、档位/权限五态显示未单独活测 |
| f42_p14_decision | 模式矩阵 6 行（无令牌=ROOT / human:gui=ROOT(GUI) / `--surface-parent x`=SPAWNED / 两者同给=SPAWNED父胜 / 管道=SPAWNED / machine:tool=SPAWNED）+ 三负向（argv/pipe/backport rejection） | `S4_origin_matrix.json`、`S4_row5_piped_stdin.json`、`L1_backport.json`(reject log) | **0.1.0→1.0.0** | `root 真实 permission→提交` = **BLOCKED(上游无 permission 生产者)**（L4） |
| f42_p15_surface | spawned TUI `--surface-parent <id> --surface-id=` + `EUREKA_SURFACE_LISTEN_FILE`/`EUREKA_SURFACE_REJECT_FILE`；observe→state{spawned}；navigate 无回帧；decision.allow→unknown class；decision.permission→forbidden decision class；payload permission→forbidden reserved | `L1_backport.json`(127.0.0.1:1577)、`d3_probe.json`(127.0.0.1:2361) | **0.1.0→1.0.0** | —（public 契约落位待 s0601+[V5]，与判据独立） |
| f42_p16_retarget | 建真实会话→键入 `/retarget http://127.0.0.1:9`→模态「已切换桥目标（旧桥任务保留）」；旧会话事后 `/api/session/{sid}/message` 200 | `b5_retarget.json`(PASS) | **0.1.0→1.0.0** | 新桥重连后续流待补；旧 SSE 流未断残差须如实记 observed_residual |
| f42_p17 | 先起 TUI→桥建父→核建子(parentID)→后端口 `surface.observe` `payload.cluster>=2` + 屏含子 title + `/help` 无 tree/write/control | `R4_tree.json`(cluster=2)、`S6_stdout.txt` | **0.1.0→1.0.0** | —（判据用数值 cluster，不用扁平屏文） |
| f42_p18 | handler 含 app 路径 + `--user-data-dir=<实例 userData>`；构造 `eurekaagent://reveal?...`；**`os.startfile`（ShellExecute）** 触发；断言 protocol-data n=1 + DOM 新文件名 pre=false→final=true + electron main=1 | `R3_os_shellexecute.json`(verdict_B=PASS) | **0.1.0→1.0.0** | `cmd /c start` 本环境挂起不作判据（非产品失败） |
| f42_p19_multi | `previewSpawn`→`spawn`→存活≥5s(10/10)→cmdline 含 `--surface-origin human:gui`+`--bridge` 不含 `--surface-parent`→`kill({pid})` pid 消失 | `S5_spawn_gui.json`(PASS) | **0.1.0→1.0.0** | 多标签 U3 未定；spawned 无裁决按键级=UNDECIDABLE；root_gui 后端口 N/A(by design) |
| f42_p21–p25 | 未回填（Phase 2 gated） | — | **保持 0.1.0** | `BLOCKED(Phase 2 入口门)`；不写实 |

> 升版口径：`1.0.0` = 该 recipe 的**核心路径已实践验证可复算**（人类授权原话）；**不等于**全证据链正式 MDLT PASS，未验证子项见上表最右列与各 manifest/recipes.yaml `notes`。p21–p25 不得升版。

---

## 二、runbook TUI 手法增强（只追加）

- 落点：`.opencode/skills/mdlt-machinery/references/runbook.md`。
- 位置：**追加于文末**（原末行「各 recipe 差异段 / render_correctness_three_layer」之后）；新节标题 `## TUI / 终端面活测手法（f42，2026-11-26 实践验证）` 位于**第 287 行**。
- 行数：runbook 由 286 逻辑行 → **301 逻辑行**（新增 15 行：1 标题 + 1 引言 + 10 手法/陷阱 + 空行）。
- 内容（仅已实测）：① ConPTY(pywinpty) 真控制台（`windowsHide`/`CREATE_NO_WINDOW` 不能替代，raw mode os error 6）② 管道 stdin ⇒ spawned 且 crossterm 挂住（非启动失败）③ 后端口证据用 `EUREKA_SURFACE_LISTEN_FILE`/`EUREKA_SURFACE_REJECT_FILE` 胜过屏读 ④ `--surface-parent` 空格形态（等号形历史坑已修）⑤ OS 深链用 ShellExecute（`os.startfile`/`rundll32`），`cmd /c start` 挂起不作判据 ⑥ dev 多开 handler 必带 `--user-data-dir=<实例 userData>` ⑦ DOM 残留 → 新文件名 + pre=false→final=true ⑧ `/api/event` durable 回放 → 用增量 ⑨ 树用例先起 TUI 再建会话 + 数值 `payload.cluster>=N` ⑩ 器械自检模板。
- **未改**：SKILL.md 方法论骨架、`rules-MDLT.md`、runbook 既有章节（未重排/未改写）。

---

## 三、结构闸门复跑

- 脚本：`python test_reports/f42/phase1/_GROUP/_gate_check.py`（真实调用 `validate_mdlt_manifest`）。
- 结果：**14 / 14 `ok==true`，`all_ok==true`，逐条 `problems==[]`，退出码 0**；机读结果覆写 `test_reports/f42/phase1/_GROUP/recipe_gate_check.json`。
- 版本一致性：p11–p19 manifest `version=1.0.0` == recipes.yaml `1.0.0`；p21–p25 `0.1.0` == `0.1.0`（无 mismatch）。
- 闸门只验结构，**不判**判据语义/阈值/结论；`ok==true` ≠ recipe 已验证/通过。

---

## 四、sha256（主资产）

| 文件 | 改前 | 改后 |
|---|---|---|
| `references/recipes.yaml` | `2F27D5E8636E0A1E654CE459501FD7F9AF751AC28A8BC5C91480353674C62199`（79485B） | `7DBB625D6819F96DE271E97CBC54A5C6D66D9F9C22F636F66EDAB3A95EEF1B60`（81324B） |
| `references/runbook.md` | `8D1A025E5DB8425CD5454E563FD85E38B7E015BBF41FA7385A94F242EC27B438`（22890B） | `F0A046CDE33DE4F7D08116C8BE92964467EC69D87C6F90906DFA12A9685F8D19`（26107B） |

manifest 改后 sha256（改前未逐文件记录；回填内容见各 manifest 头部「验证状态」段）：

| manifest | sha256 |
|---|---|
| f42_p11.md | `0ECC8D4BA16DDED22C4812B69ED7798220299340B53DB0975AF38EF9F5FAE485` |
| f42_p12.md | `12E12F95C057BAF0F7EF3EB0D42C5ACAD00BC19C3992D7CD0C1185291982D6E2` |
| f42_p13_input.md | `2010C53D22FA0CC766705F4FEF7E62DB46A06750016E520CDD5CBB3A124DC43D` |
| f42_p14_decision.md | `6E5800A3F6E53AF7ED740C9F41E6D03FD632D7E31F602A01ECC590D4614A7B67` |
| f42_p15_surface.md | `F302AF4D6DAB72E31A5F56B02952772CCAA18B9E02627CFA6BAC2FE2AE837117` |
| f42_p16_retarget.md | `40E4B85ACA7A32F740138582FAB88FC3BAD327D0754BD88D361551D72B0C0A08` |
| f42_p17.md | `F97094EACC68F846C1A4184592B0D1BFCE718043FE38A15C71EC56428C9E4759` |
| f42_p18.md | `32AFD0B3AEAEA4BF3A1B60BBA1C3124BE2CFE8D3ADAB5C8439F5E85514BD3DE1` |
| f42_p19_multi.md | `4D68606B47C4CC833B38B816093C04E22241878E280DF99FF5C021A55C16B09B` |

---

## 五、改动面（写白名单内）

| 路径 | 动作 |
|---|---|
| `references/manifests/f42_p11.md`…`f42_p19_multi.md`（9 个） | 回填 `<TBD>` + 头部验证状态 + version→1.0.0 |
| `references/recipes.yaml` | 9 条 f42 条目 version/last_verified/status/notes + 区块注释 |
| `references/runbook.md` | **仅追加** TUI 手法节（第 287 行起，15 行） |
| `.trae/documents/20261126_模块0_f42MDLTrecipes登记.md` | 追加「回填与手法增强」节 |
| `test_reports/f42/phase1/_GROUP/recipe_fill.md` | 本文件 |
| `test_reports/f42/phase1/_GROUP/recipe_gate_check.json` | 闸门复跑覆写 |

未写：`public/**`、`.eureka/**`、`modules/**`、`cherry-studio-v1.9/**`、`current-note.md`、`_LIVE/**`（只读）、`f42_p21.md`–`f42_p25.md`（保持 0.1.0/BLOCKED）；未 git。

---

## 六、诚实边界

1. **升版 ≠ 全绿**：p11–p19 升 1.0.0 仅表示「核心路径已实践验证」，各 recipe 的未验证子项（见 §一最右列 / manifest 头部 / recipes.yaml notes）保持不绿。
2. **p14 仍含 BLOCKED 子项**：`root 真实 permission→提交` 因上游（prokaryon）无 permission/question 生产路径而 BLOCKED，不是 recipe 手法失败。
3. **p21–p25 未动**：Phase 2 入口门未开，保持 `BLOCKED(Phase 2 入口门)` + `0.1.0`。
4. **未验证子项未补**：tool/thinking 帧、长历史/虚拟滚动/follow、IME/粘贴、多标签 U3、旧 SSE 残差、新桥重连续流——均如实保留为未验证。
5. **非正式 MDLT 证据链**：本轮「实践」= `_LIVE` 通道 B 手工探针；**未**经 `test_entry_adapter.py` 产出 run-scoped `preflight/result/red_first/time_wall` 全套，故 recipe 未据此宣称正式 MDLT PASS。
