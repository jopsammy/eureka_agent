# F702 面-A · 1-01c 桥运行时冻结 + 1-01e 收口准备 + 模块12 协同登记

> run：`test_reports/f702/pkg/20261125T_faceA_101c/` · 叶（1-01c 主任务）
> 执行门已 OPEN（人类 2026-11-25 签收 R15 program-level）；不重启共享核/桥；不宣称 1-01 闭合。

## 三值速览

| 项 | 三值 |
|---|---|
| 运行时冻结自足（无系统 python，/healthz 200） | **PASS** |
| SSE `/api/event` 可连 | **BLOCKED(kernel_absent)**（核 4096 未运行） |
| 1-01c 总判 | **未闭合**（运行时已证；SSE 需核 + 干净机未做） |
| 1-01e | **BLOCKED(cert_human_external)**（证书未提供；校验脚本已跑出 `cert env ready=False`） |

## 产出
```
20261125T_faceA_101c/
├── 1-01c/freeze_result.md              # 冻结实施结论（embeddable 3.13.5）
├── 1-01c/payload_manifest.json         # 产物清单 + embed_zip/python.exe sha + pip 版本
├── 1-01c/payload_sha256sums.txt        # 598 文件逐文件 sha256
├── 1-01e/cert_ready_checks.ps1         # 证书到位一键校验（已跑：cert env ready=False / BLOCKED）
├── 1-01e/human_cert_checklist.md       # 人类需提供 3 项（C1/C2+C3/C5）
├── COORDINATION_notice_module12_ts6133.md  # 跨线协同：模块12 阻塞 PKG 规范门
├── payload/python-embed/               # 冻结运行时（embeddable python + 随包 site-packages 依赖）
├── tools/{build_freeze.py, run_bridge_probe.py}
└── evidence/{pip_install.log, dep_smoke.txt, bridge_run.log, bridge_probe.result.json, cert_ready_run.stdout.txt, ...}
```

## 关键实测
- `/healthz` = **200**，`version=EurekaU0Bridge/1.0`，`python_on_path=false`（无系统 python）。
- 冻结产物：`python.exe` sha `5341746f…c9a2ed`；embed zip sha `7d2650fd…0fb6d9`；payload 598 文件 / 40,948,085 B。
- SSE = 500 `KernelConnectionError`（核 `127.0.0.1:4096` 未运行，`probe_error` 连接被拒）→ `BLOCKED(kernel_absent)`。
- 清理：探针按 PID 树精确清理（含 B7 worker 子进程）；独立端口 18771 + 独立 sidecar，未碰 dev 桥。

## 未闭合项
1. SSE 绿侧需核在场（1-01b 起核 / 1-01g 干净机）。
2. 真正干净机（全新 OS/profile）未做（1-01g）。
3. 模块树/public 未打进 payload（模块树打包 = 1-01b/extraResources 域）；本测仅证运行时自足。
4. 规范构建门红：模块12 TS6133（已发协同通告，归 W1-β/f27）。
5. 签名证书 C1/C2/C3 + C5 待人类提供。
