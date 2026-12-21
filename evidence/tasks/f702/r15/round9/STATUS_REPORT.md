# R16 clean arm · STATUS (SUCCESS n=24, 4×≤6)

## A. prereg 先于采样：是（round9/r16/prereg.json，写于首次 --cases 前）
## B. 每实例例数 + 干净臂 n/p50/p95/max
- inst1=6, inst2=6, inst3=6, inst4=6（均 ≤6 ✓，独立 fresh kernel DB sessions=0，串行）
- **n_valid=24**；post_idle **p50=34.5 / p95=67.1 / max=70.0 / min=8.0 ms**（全<100）
## C. A-1/A-2 分臂计数
- A-1: needle>0 24/24、live frame 24/24、canonical>0 24/24、dom>0 24/24、durable_but_no_live=[] → 送达 100%
- A-2: branch=fresh-confirm 24/24；age min33/max84；n≥1200=0；expired=0 → PASS
- A-3: p95=67.1 ≤100 → PASS（clean arm n=24）
## D. 风暴臂：PENDING（本轮预算内未跑；需同一实例预置≥100会话后≤6例，单独 storm/）
## E. HTML: round9/r16/REPORT.html；RESULT: round9/r16/RESULT.json
## F. 端口/白名单
- 每实例起/停各 cleanup；收尾 5237/9397/23397/8782/23334 FREE；**8772(6184)/23333(10524)/23336/8770/4096 未动**（ps_before/after 证）
- 残留：运行期 kernel_guardian 会在实例间 respawn 23334，已在每实例 stop 段按 python.exe(guardian/server.py-23334) 精确 kill（非按名全局）；未碰外来进程。
## G. 局限
- ports 复用 offset64（串行，非并发）；dev-64 userData 共享（clean 以 fresh kernel DB=sessions0 为准）；未跑 storm 臂；seq/attr 未分落盘；无 GN-004 独立复核。
