# 1.0.0-h X6 打包 skill 更新证据

- 角色：X6 打包 skill 维护叶（general 新会话续接 `ses_d6c3a9dcffferlufsCa3lpyJ1K`）
- 约束：仅写 `.opencode/skills/X6-eureka-packaging-intent/SKILL.md`、`.trae/documents/20261215_模块0_打包意图skill.md` 与本证据目录；未运行构建/测试/打包/安装；未改源码/current-note。
- 召回：G0-zero-mask-meta-discipline-ritual（Zero/lelouch）已在节点显式加载。

## 变更落点

| 文件 | 变更 |
|---|---|
| `.opencode/skills/X6-eureka-packaging-intent/SKILL.md` | §1 新增 I-25；§2 新增 A39；§3 追加 2026-12-20 23:05 实况条；§4.4 新增 item 19；§5 新增 P-53；§6.2 追加 changelog 行；压缩 6 个旧空行（旧事实零删改） |
| `.trae/documents/20261215_模块0_打包意图skill.md` | 追加 2026-12-20 23:05 维护记录（旧变更档未删） |

## 自证

- SKILL.md 行数：**497**（≤500；LF 计数）。
- 自证 grep 检查项：`1.0.0-h` / `auxiliary` / `self-iteration` / `target-diagnostics` / `app-error-digest` / `579` / `7za`。
- 结果：七项均命中（见下表）。

| 检查串 | SKILL.md 命中次数 |
|---|---:|
| `1.0.0-h` | 13 |
| `auxiliary` | 15 |
| `self-iteration` | 24 |
| `target-diagnostics` | 6 |
| `app-error-digest` | 6 |
| `579` | 6 |
| `7za` | 42 |

## 1.0.0-h 事实摘要

- 产物：`dist/Eureka-Agent-1.0.0-h-x64-setup.exe` 806,544,409B / mtime 2026-12-20T23:05:16 / sha256 `d666eed778d67ed7c773237d07e05fe5a0f6eddf83f5b24be0a9fce4d5d61ec2`；旧 g 归档 `release_1_0_0_h/dist_1.0.0-g_archive`。
- 三个修复：
  - ① 打包 HSG/CUI cwd `aux`（Windows 保留设备名）→ `auxiliary`，解除 spawn `ENOENT`。
  - ② 打包深隔离 `self-iteration` 多开支持：独占 kernel=23336+offset/bridge=8770+offset/api=23333+offset/hsg=8779+offset、child userData `<parent>/instances/self-iteration-N`、child envMap/anchors/XDG/seed、provider 留空由 bootstrap copy、awaitReady 接受 SI tag、slot 检 23336 核口、防工程根空目录。
  - ③ blackbox 导出新增 `target-diagnostics.json`（manifest vs disk/aux vs auxiliary/HSG CUI/端口）+ `app-error-digest.json`（近 3 app log×4MB 错误指纹，能带更早 ENOENT）+ README 两段。
- 打包教训：attempt1 仅 7za `Can't allocate required memory!` exit 8（232.55s）→ 半成品归档 `dist_failed_attempt1_7za_memory`，重试一次性 rc0/346.45s（总 579s）；preflight 332/0/0；不要因 memory 7za 错判源码失败；重试后核对旧归档与最终包 sha。
- 独立验证：main 121 passed / blackbox 145 / renderer-browser 30；报告 `release_1_0_0_h/final_verify/REPORT.md`。
- FINDINGS F1–F6：F1 打包 SI 缺 F34 guard、F2 fresh SI 首屏可能 chatbox、F3 manifest `.gitkeep` 漂移 20/784 vs 19/773、F4 SI 槽未检 HSG 口、F5 digest 3×4MB+2s 限制、F6 env 过滤大小写；目标机安装/首启/多开实机未验。
