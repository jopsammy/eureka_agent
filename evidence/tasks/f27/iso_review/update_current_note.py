from pathlib import Path
p = Path(r'D:\eureka_agent\current-note.md')
s = p.read_text(encoding='utf-8')
marker = s.find('\n---\n', 4)
if marker < 0:
    raise SystemExit('frontmatter end not found')
pos = marker + len('\n---\n')
update = """

> **W1-β 续推（2026-10-21 21:45）**：人类第二轮裁决已落：f27 图例改为 **Eukaryon D1 等轴测**（极简/克制/同画风/高密度；solver core + 空间/图例传信息），呼吸 **active**，F6 **C1-strict**，F3/F4 行内确认条保留，C-1 严格判定，C-2-B 主进程动作桥。**F34-E 真实子链 MDLT = 通过（T1/T2）**（真实 eureka + task 子代理 + bash sleep 300；15s 窗口判 hung，子终止 idle，父 task part 收到 cancelReason；`test_reports/f34/f34e/live/verify.json` ok=true）。**C-2-B 通道 A = 实现并绿**（主进程 loopback action server + guard 优先/降级；8 TS + 17 Python；`main_action/`）。**f27 等轴测产品组件 = 落地并绿**（`clusterIso.ts` + `ClusterTreeIso.tsx`；21 browser tests；380px 截图 `test_reports/f27/iso_review/screenshots/product_iso_380_final.png`）。**仍未闭合**：f27 通道 B/380px dev 实机、WP-E 接入、呼吸动效优化、F34 根起搏真实路径、主进程优先真实链、GN-004 T2/T3、B6。模型凭据当前已通（真实 eureka 返回 EUREKA-4096；此前 401 = 瞬时/端点波动）。

"""
p.write_text(s[:pos] + update + s[pos:], encoding='utf-8')
print('inserted at', pos)
