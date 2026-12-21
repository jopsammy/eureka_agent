# f24 · 通道 B · B-04 受限登记（F-10 / F-11）

> 生成：2026-10-18T17:27:57｜本条为**登记制**：不执行、不报红/绿（AGENTS §4.15；runbook B-04 §2.4 安全边界）。

## B04-F10 —— kill 共享桥 8770 → guardian 自愈闭环

- **判定**：当前不可判定（不执行、不报红/绿）
- **原因**：共享面纪律（AGENTS §4.15 + runbook §2.4 安全边界）：共享桥 8770（pid 由运行期 owner 实测）为全机共享资源，不可单方杀、不可单方重启；重启=影响全部支线，须 cross-branch-coordination + 人类 ack。
- **替代覆盖路径**：
  - A-06 L5 私有面等价注入（test_reports/f24/channelA/L5/summary.md：私有核 + 进程内私有桥，覆盖杀核/重连/超时/崩溃窗口；L5-c 共享面登记）
  - f13 B6 案51（杀桥 8770 恢复）历史实证案卷（.trae/documents/f13-infra-sweep/evidence/B6/case51_*）
  - f13_t9h_b1_run.py（桥 guardian 自愈）历史案卷 test_reports/f13_t9h_b1_raw.json / f13_t9h_b1_result.json
- **复算命令**：`python -c "import urllib.request,json;print(json.load(urllib.request.urlopen('http://127.0.0.1:8770/healthz'))['data']['pid'])"  # 只读复核共享桥在跑`

## B04-F11 —— 回合中杀核 4096 → 规程复起

- **判定**：当前不可判定（不执行、不报红/绿）
- **原因**：共享面纪律（AGENTS §4.15 + runbook §2.4 安全边界）：共享核 4096 为全机共享资源，不可单方杀、不可单方重启；本窗口为 attach 共享核形态，无自起私有栈，探针（f13_b6a_case50 等）硬编码共享面。
- **替代覆盖路径**：
  - A-06 L5-a（私有核硬杀→重锚自愈 ×2；含 reanchor 越面证据 1815→4096）与 L5-b（杀核后失败关闭/重连/崩溃窗口），test_reports/f24/channelA/L5/summary.md §四-1/4-3
  - f13 B6 案50（杀核恢复）/案50-54 案卷（.trae/documents/f13-infra-sweep/evidence/B6/case50_* ~ case54_*）
  - f13_b8_d1 K2C 幂等对账（本批以 F3 同口径实现）
- **复算命令**：`python -c "import urllib.request,json;print(json.load(urllib.request.urlopen('http://127.0.0.1:4096/api/health')))"  # 只读复核共享核在跑`

