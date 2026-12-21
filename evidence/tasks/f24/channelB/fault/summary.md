# f24 · 通道 B · B-04（叶工作包）：故障/破坏组 MDLT——F1 断连/重连 · F2 重放/幂等 · F3 三方对账

> **锚位**：f24 Route B · 叶工作包 **B-04**（CS-18 + 故障注入 + 幂等三方对账；本批 = 可安全代表案）｜产物落点 = `test_reports/f24/channelB/fault/`
> **日期**：2026-10-18T17:27:57（本机 +08:00）｜**实例**：dev-11（offset 11，vite **5184** / CDP **9344** / API **23344**；共享核 **4096** attach；共享桥 **8770** attach，均未操作）
> **纪律**：AGENTS.md §4.13（器械自检 + 红先证）/ §4.14（三方对账 D1 终态口径）/ §4.15/§4.16（共享面禁杀 + 资源护栏：单案 ≤300s、avail≥6144MB、无窗）
> **写面**：只写 `test_reports/f24/channelB/fault/**`；未改 f13 探针/产品代码/配置/`public/**`/`.trae/rules/**`/`AGENTS.md`/`modules/**`；未调用 question/GN-004；未重启/杀死共享核 4096、共享桥 8770、dev-11；未按名清场。

---

## 一、结论（三值）

| 案 | 判定 | 关键锚点 |
|---|---|---|
| **F1** 客户端断连/重连（CDP 观测端断连 ~20s） | **green** | session=`ses_eb564517bffec2v01jFfXtA1Ev` elapsed=45.3s |
| **F2** 重放/幂等（Page.reload ×2，间隔 ≥5s） | **green** | session=`ses_eb564517bffec2v01jFfXtA1Ev` elapsed=36.7s |
| **F3** 三方对账（核 DB ∪ agents.db ∪ 会话环） | **green** | session=`ses_eb564517bffec2v01jFfXtA1Ev` elapsed=11.6s |
| **F-10/F-11（杀共享核/桥）** | **当前不可判定（登记制）** | 见 `restricted_f10_f11.md` |

---

## 二、逐案数字链

### F1（客户端断连/重连（CDP 观测端断连 ~20s））
- marker=`FD1-f24b04-r1-1792315331-30176`；t0=1792315331670；session=`ses_eb564517bffec2v01jFfXtA1Ev`（{'hit': 'user_text', 'created': 1792315333115, 'agent': 'eureka', 'title': '确认收到 f24-smoke-1792253077'}）
- 断连窗：20.0s（1792315332431→1792315352432）；重连：target 5184=True；kernel_readable=True；registered=True
- 核：user=1 asst=2 marker_hits=1 tools=['bash'] bash_out_has_marker=True final_text_has_marker=True done=True
- reload#1：timeOrigin 1792307863445→1792315358668.1（changed=True；nav_type=reload）DOM markerTotal=6 msgNodes=5
- rings={"A": "green", "B": "green", "C": "green", "D": "green", "E": "—", "C_note": "本组 C 环=三方对账见下（F3）；本环记录：重连后核可读 + agents.db 登记在场"}；judge={"SC_inject_marker_kernel": true, "SC_dom_textarea": true, "SC_reconnect_target_5184": true, "SC_proc_owners_stable": true, "A_marker_and_flow": true, "B_done_and_toolchain": true, "C_readable_after_reconnect": true, "D_reload_and_dom": true}

### F2（重放/幂等（Page.reload ×2，间隔 ≥5s））
- reload#2：timeOrigin 1792315358668.1→1792315434515.6（changed=True；nav_type=reload；间隔=—）DOM markerTotal=6 msgNodes=5
- reload#3：timeOrigin 1792315434515.6→1792315448296.9（changed=True；nav_type=reload；间隔=13.8s）DOM markerTotal=6 msgNodes=5
- 核消息数 66→66（stable=True）；map_n 50→50（stable=True）
- 消息级差集：kernel_n=66 map_n=50 K2C_msg=16（design=16 / unexpected=0）C2K=0
- rings={"A": "green", "B": "green", "C": "green", "D": "green", "E": "—"}；judge={"SC_reload1_happened": true, "SC_reload2_happened": true, "SC_proc_owners_stable": true, "SC_dom_marker": true, "B_kernel_n_stable": true, "B_state_ok": true, "C_k2c_unexpected_zero": true, "C_c2k_msg_zero": true, "C_map_stable": true, "D_dom_no_growth": true}

### F3（三方对账（核 DB ∪ agents.db ∪ 会话环））
- 核腿：http_n=66 / sqlite_n=66（eq=True）parts=159；last=assistant
- Cherry 腿：registered=True（session_1792242232918_8o7n2dyax）；db_total=3269→3269 valid=3269；session_messages_n=0
- 环腿：CDP totalCount=3269 has_target=True；disk=ring_1792315466342.json has_target=True (omitted=3239)
- 消息级：kernel_n=66 map_n=50 K2C design/unexpected=16/0 C2K=0
- 会话级全量：kernel=3270 cherry=3269 K2C=1 C2K=0；target_in_both=True；未归因=0
  - K2C 残留归因：`ses_eb1ac5729ffesNFYo5vtdzHUh1` class=近 2min 新建（登记窗口内）（age=24.2s）
  - 身份复核：`ses_eb1ac5729ffesNFYo5vtdzHUh1` agent=f23test title=父级委派需求判定（E6b-S0A） → 并发他线（f23 支线 f23test agent）会话，非本批 B-04 产物；本批核会话=ses_eb564517bffec2v01jFfXtA1Ev（eureka，已登记，三腿一致）。该会话的登记状态属 f23 支线测试域（可能为直连核 API 的测试会话，不经 cherry 登记）。保留原自动分类，本字段为身份复核附加。
- rings={"A": "green", "B": "green", "C": "green", "D": "green", "E": "—"}；judge={"SC_ring_readable": true, "K_http_eq_sqlite": true, "K_target_registered": true, "K_ring_has_target": true, "K_ring_total_eq_db": true, "M_unexpected_zero": true, "M_c2k_msg_zero": true, "S_target_in_both": true, "A_residuals_attributed": true}

---

## 三、受限登记（F-10/F-11）

- **B04-F10（kill 共享桥 8770）**：当前不可判定（不执行）——共享面禁单方杀/重启。替代覆盖：A-06 L5 私有面 + f13 B6 案51 + T9H B1。
- **B04-F11（杀共享核 4096）**：当前不可判定（不执行）——同上。替代覆盖：A-06 L5-a/L5-b（私有核硬杀→重锚）+ f13 B6 案50-54。
- 全文（含原因/复算命令）→ `restricted_f10_f11.md`。

---

## 四、其余路径登记（本批未执行 / 后续追加批）

- **B04-F01** 停止语义 L1 级联（f20_live/wave/w1_l1_cascade.py） —— 本批未执行（后续追加批）
- **B04-F02** 停止语义 L2 失败关闭（w2_l2_failclose.py） —— 本批未执行（后续追加批）
- **B04-F03** 治理停止 / 重做（w4_l3_govstop.py / w4b_l3b_redo.py） —— 本批未执行（后续追加批）
- **B04-F04** 任务停止 / 终端短路（w3_l4_taskstop.py / w4c_terminal_shortcircuit.py） —— 本批未执行（后续追加批）
- **B04-F05** 中止持久化（w5_l5_abortpersist.py） —— 本批未执行（后续追加批）
- **B04-F06** SSE 观察（w8_sse_watch.py） —— 本批未执行（后续追加批）；F1 覆盖客户端观测端断连/重连一侧，SSE 波形口径专属案留追加批
- **B04-F07** IDE 呈现 / CS-18 类案族（f13_b6_case38~44 / b6c_case45~49） —— 本批未执行（后续追加批）
- **B04-F08** 自管桥 8775 kill 注入（f17_r3_run_arm.py） —— 本批未执行（后续追加批；需先起自管私有桥 8775）
- **B04-F09** 双实例端到端 + killB（sb8_l3_e2e/e2e_probe.py） —— 本批未执行（后续追加批；需自起双实例，读头确认自管）
- **B04-F12** 桥 backlog 饱和 / 客户端分型（w10_5 scripts 三件） —— 本批未执行（后续追加批；受 §4.15 压测护栏）
- **B04-F13** 桥生命周期受控场景（u4b_batch1/batch1_controller.py） —— 本批未执行（后续追加批；安全边界待核）
- **B04-F15** 断链降级（f13_b6_case40.py） —— 本批未执行（后续追加批）；F1 重连后可读/呈现为其客户端侧近邻语义
- **B04-F16** 修复复验回归（f13_d4b_regress.py） —— 本批未执行（后续追加批）
- **B04-F14** 幂等三方对账（f13_b8_d1_k2c_probe.py 族） —— 由本案 F3 承载（同口径三通道对账：核 ∪ agents.db ∪ 环）

---

## 五、器械自检与红先证

- **F1** 自检：{"inject": {"kind": "注入类", "ok": true, "evidence": "kernel /session/ses_eb564517bffec2v01jFfXtA1Ev/message 含 marker（1 条 user 命中）"}, "dom": {"kind": "DOM 类", "ok": true, "selector": "textarea", "hit_count": 2}, "reconnect": {"kind": "重连类", "ok": true, "detail": "CDP 目标仍为 5184 page（id=DCA057EC5B63241A6226C5ABC09A82A3）"}, "process": {"kind": "进程类", "ok": true, "owners_pre": {"4096": [10568], "9344": [22840], "23344": [22840], "8770": [17344], "5184": [23216]}, "owners_post": {"4096": [10568], "9344": [22840], "23344": [22840], "8770": [17344], "5184": [23216]}}, "proc_stable": true}
- **F2** 自检：{"reload1": {"kind": "reload 类", "ok": true, "nav_type": "reload"}, "reload2": {"kind": "reload 类", "ok": true, "nav_type": "reload"}, "dom": {"kind": "DOM 类", "ok": true, "selector": "[class*=message message-]/marker", "hit_count": 6}, "process": {"kind": "进程类", "ok": true, "owners_pre": {"4096": [10568], "9344": [22840], "23344": [22840], "8770": [17344], "5184": [23216]}, "owners_post": {"4096": [10568], "9344": [22840], "23344": [22840], "8770": [17344], "5184": [23216]}}, "proc_stable": true}
- **F3** 自检：{"process": {"kind": "进程类", "ok": true, "owners_pre": {"4096": [10568], "9344": [22840], "23344": [22840], "8770": [17344], "5184": [23216]}, "owners_post": {"4096": [10568], "9344": [22840], "23344": [22840], "8770": [17344], "5184": [23216]}}, "proc_stable": true, "ring": {"kind": "环可读类", "ok": true, "cdp_ok": true, "disk_ok": true}}
- 红先证 RED：{"mode": "red", "ts": "2026-10-18T17:27:14", "judges": {"F1": {"SC_inject_marker_kernel": true, "SC_dom_textarea": true, "SC_reconnect_target_5184": true, "SC_proc_owners_stable": true, "A_marker_and_flow": true, "B_done_and_toolchain": true, "C_readable_after_reconnect": true, "D_reload_and_dom": true}, "F2": {"SC_reload1_happened": true, "SC_reload2_happened": true, "SC_proc_owners_stable": true, "SC_dom_marker": true, "B_kernel_n_stable": true, "B_state_ok": true, "C_k2c_unexpected_zero": tru
- 红先证 GREEN：{"mode": "green", "ts": "2026-10-18T17:27:14", "judges": {"F1": {"SC_inject_marker_kernel": true, "SC_dom_textarea": true, "SC_reconnect_target_5184": true, "SC_proc_owners_stable": true, "A_marker_and_flow": true, "B_done_and_toolchain": true, "C_readable_after_reconnect": true, "D_reload_and_dom": true}, "F2": {"SC_reload1_happened": true, "SC_reload2_happened": true, "SC_proc_owners_stable": true, "SC_dom_marker": true, "B_kernel_n_stable": true, "B_state_ok": true, "C_k2c_unexpected_zero": t

---

## 六、未归因 / 当前不可判定

- 无

---

## 七、产物清单与复算命令

```powershell
python -X utf8 test_reports/f24/channelB/fault/b04_fault.py f1
python -X utf8 test_reports/f24/channelB/fault/b04_fault.py f2
python -X utf8 test_reports/f24/channelB/fault/b04_fault.py f3
python -X utf8 test_reports/f24/channelB/fault/b04_redproof.py red
python -X utf8 test_reports/f24/channelB/fault/b04_redproof.py green
python -X utf8 test_reports/f24/channelB/fault/b04_fault.py summary
```

- `b04_fault.py`（主案三件 + summary）· `b04_redproof.py`（两跑制）· `case_results.json` · `evidence/F1.json|F2.json|F3.json` · `evidence/redproof.json` · `restricted_f10_f11.md` · 本文件。

