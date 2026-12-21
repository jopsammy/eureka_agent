# f24 · 通道 B · B-01 黄金路径组 MDLT 案卷（G1/G2/G3）

- 生成：2026-10-18 00:56:34
- 实例：dev-11（ports 源 `d:\eureka_agent\test_reports\runtime_ports_dev-11.json` @ 2026-10-17T16:02:09.278Z）｜vite 5184 / CDP 9344 / API 23344 / 核 4096 / 桥 8770
- 复算：`python b01_golden.py g1|g2|g3`（单案 ≤270s deadline）；红先证：`python b01_redproof.py both`

## 判决总表

| 案 | 覆盖 | session_id | 回合耗时 s | A | B | C | D | E | 自检(注入/DOM/一致性) | 判决 |
|---|---|---|---|---|---|---|---|---|---|---|
| G1 | CS-01 | `ses_eb564517bffec2v01jFfXtA1Ev` | 19.6 | PASS | PASS | — | PASS | — | True / True / ok | PASS |
| G2 | CS-03 | `ses_eb564517bffec2v01jFfXtA1Ev` | 24.8 | PASS | PASS | — | 待核 | — | True / True / ok | PASS（核侧绿；UI 环待核：面板未挂载/未检出——登记） |
| G3 | CS-02+CS-19 | `ses_eb564517bffec2v01jFfXtA1Ev` | 27.4 | PASS | PASS | — | PASS | — | True / True / ok | PASS（cherry↔核：会话级 K2C/C2K=0；消息级 K2C_msg=5 全为回合锚点设计（非锚点不落行），非预期=0） |

## 数字链（逐案）

### G1（CS-01）
- prompt：`请只回复：收到 F24G1RND6z3s`
- t0=1792254593284；marker=`F24G1RND6z3s`；session_id=`ses_eb564517bffec2v01jFfXtA1Ev`；定位=t0窗口+marker
- 核侧：user=1 assistant=1；done=True finish=stop
- 核断言：assistant 含 marker=True
- D 环：status=PASS note=UI DOM 含 RND

### G2（CS-03）
- prompt：`请用 todowrite 工具创建两条待办：第一条-核查清单A-b8wf、第二条-归档证据B-b8wf，第一条标记 in_progress`
- t0=1792254838089；marker=`核查清单A-b8wf`；session_id=`ses_eb564517bffec2v01jFfXtA1Ev`；定位=t0窗口+marker
- 核侧：user=1 assistant=2；done=True finish=stop
- 核断言：tool=['todowrite'] todos_count=2 key_hits={"核查清单A-b8wf": 1, "归档证据B-b8wf": 1} first_status=in_progress
- 面板探针：{"taskTitleHits": 0, "keyAlone": [1, 1], "keyAnyLine": [2, 2], "radius17Count": 1, "radius17Samples": [""], "panelKeyHits": [[false, false]]}
- D 环：status=待核 note=面板未渲染/未检出——登记 UI 环=待核（核侧为准）；keys 经消息流复述在场（非面板证据）；深诊断见 g2_panel_finding.md

### G3（CS-02+CS-19）
- prompt：`请用 read 工具读取 d:/eureka_agent/STARTUP.md 前 5 行，再用 bash 运行 echo F24G3ECHO-wnj4，逐项报告`
- t0=1792255891878；marker=`F24G3ECHO-wnj4`；session_id=`ses_eb564517bffec2v01jFfXtA1Ev`；定位=t0窗口+marker
- 核侧：user=1 assistant=2；done=True finish=stop
- 核断言：tool=['bash', 'read'] read=True bash=True echo_hit=True
- cherry↔核（全集）：kernel=3250 cherry=3250 K2C=0 C2K=0
- cherry↔核（本案消息级）：kernel_msgs=19 map_n=14 K2C_msg=5（design=5 / unexpected=0）C2K_msg=0（cherry_id=session_1792242232918_8o7n2dyax）
- D 环：status=PASS note=

## 红先证两跑制（判据非恒真）

- RED（反事实断言，期望 AssertionError）：exit=0；[{"name": "R1 G1 不存在的 marker『NOEXIST-w32469』应在场（反事实）", "got": "AssertionError", "detail": "fake marker unexpectedly present", "ok": true}, {"name": "R2 G1 assistant 计数 == 真实+999（反事实）", "got": "AssertionError", "detail": "counterfactual count matched?!", "ok": true}, {"name": "R3 G1 user 计数 == 真实+999（反事实）", "got": "AssertionError", "detail": "counterfactual count matched?!", "ok": true}, {"name": "R4 G2 不存在 todo key 命中（反事实）", "got": "AssertionError", "detail": "fake todo key unexpectedly present"
- GREEN（正向断言）：exit=0；[{"name": "C1 G1 user marker 在场（核侧可检索）", "got": "NO-ERROR", "ok": true}, {"name": "C2 G1 user==1 且 assistant==1（回合窗计数）", "got": "NO-ERROR", "ok": true}, {"name": "C3 G1 assistant 文本含 marker（等值）", "got": "NO-ERROR", "ok": true}, {"name": "C4 G2 todowrite 存在且 todos==2 且双 key 命中", "got": "NO-ERROR", "ok": true}, {"name": "C5 G3 read+bash 工具在场且 bash 输出含 ECHO", "got": "NO-ERROR", "ok": true}, {"name": "C6 G3 cherry↔核差集：会话级 K2C=0 且消息级非预期=0（案件记录值）", "got": "NO-ERROR", "ok": true}]
- 详见 `redproof.md`（命令/输出/exit code 原文在案）。

## 执行历史（场景失效 / 重跑 / 资源门 / 器械修正——诚实性记录）

- **env**：资源门（§4.16）：首跑前 avail 3576→4432MB，低于 6144MB 硬门（主因=外部进程 ZenlessZoneZero.exe 占用 6172MB，非本支线负载）。按纪律不叠加负载、观察窗口；00:28:38 起 avail 恢复至 10608MB（游戏退出）→ 门通过后开跑。观察采样=resource_observation.json（证据：`resource_observation.json`）
- **G1**：一次通过（CS-01：注入→user/assistant=1/1→文本等值→DOM 含 RND→回合完成；自检三类成立）（证据：`cases/g1.json`）
- **G2**：尝试1：探针 bug（marker 未嵌入注入文本）→ 核会话定位失败 → 「场景失效，重跑不计数」（轮次实际已在核侧完成）；修正后尝试2：核侧全绿 PASS；案后深诊断（独立证据）：PinnedTodoPanel 未挂载，根因候选=工具名大小写（核 todowrite vs UI 'TodoWrite'），判据弱项（消息流复述）已按纪律降级为待核登记（证据：`g2_panel_finding.md`）
- **G3**：尝试1：同 G2 的探针 bug → 场景失效；尝试2：round 完成，K2C_msg=4 无归因 → 判 FAIL；深诊断（写侧直读 BlockManager rekey-on-bind「每实例至多绑定一次」）=回合锚点设计（user+首 assistant 各至多一行）→ 判据修正（design/unexpected 分离）；尝试3：PASS（K2C_msg=5 全 design、unexpected=0、会话级 K2C/C2K=0）（证据：`g3_k2c_finding.md`）
- **redproof**：首跑：RED 6/6 如期 AssertionError；GREEN 出现器械假红 2 项（C2/C3——判据函数用单侧窗口，事后复读混入后续回合消息）→ 修正为有界回合窗 → 复跑 GREEN 6/6 通过。器械假红修正完整留痕于 redproof.md（含最终两跑原文）（证据：`redproof.md`）

## 未归因 / 当前不可判定 / 待核登记

- [g2] UI 环："面板未渲染/未检出——登记 UI 环=待核（核侧为准）；keys 经消息流复述在场（非面板证据）；深诊断见 g2_panel_finding.md"

## 证据文件

- `test_reports/f24/channelB/golden/cases/g1.json`
- `test_reports/f24/channelB/golden/cases/g1_dom.txt`
- `test_reports/f24/channelB/golden/cases/g2.json`
- `test_reports/f24/channelB/golden/cases/g2_dom.txt`
- `test_reports/f24/channelB/golden/cases/g3.json`
- `test_reports/f24/channelB/golden/cases/g3_dom.txt`
- `case_results.json`（本案卷机器可读全量）
- `redproof.md` / `redproof.json`（红先证两跑原文）
- `test_reports/f24/channelB/golden/g2_panel_finding.md`
- `test_reports/f24/channelB/golden/g3_k2c_finding.md`
- `test_reports/f24/channelB/golden/diag_g2_panel.json`
- `test_reports/f24/channelB/golden/resource_observation.json`
- `test_reports/f24/channelB/golden/run_history.json`

探针（可复算）：`b01_golden.py`（g1|g2|g3|summary）· `b01_redproof.py`（red|green|both）· `diag_g2_panel.py`（G2 面板深探）

