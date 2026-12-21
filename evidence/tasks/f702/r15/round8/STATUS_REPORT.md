# round8 · STATUS_REPORT (A0 n>=21 SUCCESS)

## A. 残留核清理（上一步）
- 上轮残留：guardian 7788 (kernel_guardian --port 23334) + kernel 26900 → **kill 7788 /T** → 23334 FREE（已证）。grandparent 13988 未触发。
- 本轮收尾后又出现 23334=5808 **external guardian respawn** → 按纪律**停手记录**（不扩匹配），留残上报。

## B. A0 n>=21（主任务）—— **PASS**
- 本批 28 attempts / **22 valid**（c01-c21 + c27/c28；c04-dup/c22-c26 为 evidence-exists/transient invalid）。
- **post_idle p50=29.0 / p95=55.8 / max=62.0 / min=11.0 ms**（全 <100）。
- **starvation(=wait-50) p50=-21 / p95=+4.8**（fresh-confirm 不走 50ms 难饿死拍）。
- **branch_dist: fresh-confirm 22/22**；**age min21/max85/n>=1200=0**。
- 汇总法：逐案 frames.jsonl + case.json（**禁用 --aggregate**，已证 E14 state 污染）。脚本 ound8/mine.py → ound8/RESULT.json。

## C. 从同批导出 A-1 / A-2
- **A-1（送达）**：needle>0 **22/22**、live F20 terminal frame **22/22**、canonical>0 **22/22**、dom_hits>0 **22/22**、durable_but_no_live=[] ⇒ "durable 有 / live 送达" **本批全部消除**。
- **A-2（解锁非 age>=1200）**：branch=fresh-confirm 22/22、age max 85ms、n>=1200=0、expired=0 ⇒ **PASS（本批）**。

## D. A1（instrument OFF）
- **PENDING**：F02R9B=0 后无 confirm_poll → post_idle 不可算（c30 needle=2/frame 在、confirm_poll=0）。A1 需 event-loop-lag 探针（design §1.1），非 post_idle。

## E. 收口
- RESULT.json / STATUS_REPORT.md / CLOSURE_DRAFT.md 均已落。
- **R16 未达**：本批单实例、无 clean/storm 分臂、非 <=6/instance、无 HTML ⇒ R16 候选未闭合。

## 端口 owner（前→后）
- 5237/9397/23397 dev、8782 我的桥：起 → **FREE**；23334 核：本轮起(24224)→respawn 5808（external guardian，留残）；**8772/6184 外来未动**；23333(10524)/23336/8770/4096 未动。

## 元纪律
- 白名单精确 kill（pids_whitelist.json / pids_whitelist_final.json：2724,10264,24224,25532,25764,27844,29224 等，均我 spawn + 端口 owner）；零正则；ps_before/after；8772/6184 与共享面零触碰（已证）。单案 <=120s（~66s）。
