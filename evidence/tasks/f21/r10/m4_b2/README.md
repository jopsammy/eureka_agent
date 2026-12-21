# F21 M4-B2 证据包（人类终端实现：批 A cherry + 批 B 模块8）

- 变更档：`.trae/documents/20261009_模块8_人类终端实现.md`（模块8-20261009-02；含 s0601 适配节）
- 承接：`.trae/documents/20261008_模块8_人类终端立案与可行性.md`（Stage 1）+ `test_reports/f21/r10/m4_b_term/`（探针证据）
- 契约：MINOR 提案（提交号 `F21:M4:contract-minor-01`；**public/ 由 Geass 落盘——本批零 public/ 写入**）
- 纪律：红先证两跑（受控回摆）、器械自检、不重建 dist / 不重启实例（M4-C 统一）、subprocess 无窗旗标 0x08000000、资源护栏

## 文件索引

| 文件 | 内容 |
|------|------|
| `install.txt` / `install_attempt2.txt` / `install_rebuild.txt` | 依赖安装三跑记录（首跑中断不采信说明 / 成功跑 rc0 / rebuild 生成 Windows 二进制） |
| `red_swing_mod8_logic.txt` | RED（受控回摆）：module8 logic **9F/2P**（11） |
| `red_swing_mod8_ui.txt` | RED（受控回摆）：module8 ui **7F/0P**（7） |
| `red_swing_cherry_service.txt` | RED（受控回摆）：cherry service **12F/0P**（12；终版文件重跑） |
| `green_mod8_logic.txt` | GREEN：module8 logic **11/11** |
| `green_mod8_ui.txt` | GREEN：module8 ui **7/7** |
| `green_cherry_service.txt` | GREEN：cherry service **12/12**（终版） |
| `regression_mod8_full.txt` | 回归：module8 全量 **37 files / 288 tests 全绿**（基线 35/270 → +2 文件 +18 用例） |
| `regression_cherry_idepanel.txt` | 回归：cherry idepanel 全目录 **28 files / 307 tests 全绿**（基线 27/295 → +1 文件 +12 用例；终版重跑） |
| `typecheck_cherry_node.txt` | cherry `tsgo --noEmit -p tsconfig.node.json` **rc 0**（首个跑出 3 错→修复→复跑 rc0，见变更档 §5.3） |
| `typecheck_mod8.txt` | module8 `tsc --noEmit` **rc 0** |
| `electron_probe/` | Electron 运行时首验（7b）：脚本 + runner + 运行日志（verdict=PASS；中文 round-trip 过；AttachConsole 行为对照） |
| `swingsnap/` | 受控回摆快照（实施后终版三文件 + SHA256 表；off 恢复验证逐字节一致） |
| `scripts/` | swing 控制器 / mock 补齐 / 指纹归档 / 契约联动机械核对脚本 |
| `contract_linkage_check.json` | 机械核对：依赖/白名单/externalize/asarUnpack/lockfile/GONE 码 = 全过；契约三 schema 未落盘（=待 Geass） |
| `fingerprints.json` | 本批全部触碰文件（32 项）SHA256 + 体积 |
| `fingerprints.json` 配套：`swingsnap/sha256_before_swing.json` | 回摆基线 SHA256（off 后 VERIFY PASS） |

## 红先证口径（两跑制 + 受控回摆）

- **RED**：`scripts/swing_ctl.py on` 将新功能面回摆为禁用（spawn 抛错 / write·resize 空转 / kill 恒 false /
  human 桶动作 no-op / organize human=null / + 按钮 spawn no-op / close-kill 摘除 / 渲染分支 false）——
  同一测试文件跑出大量红（上方数字），证明判据具区分力、非恒真；
- **GREEN**：`swing_ctl.py off` 从快照**字节级恢复**（VERIFY PASS，SHA256 与快照表逐位一致）后复跑全绿；
- 回摆仅改实现面、不改测试面；恢复验证 = 逐文件 SHA256 比对。

## Electron 首验（7b）结论摘要

- electron=41.2.1 abi=145 node=24.14.1 chrome=146；**N-API 免 rebuild 直接加载**（Stage 1 推论的运行时实锤）；
- spawn 66ms → ASCII + 中文双 marker 全命中、`replacementChar=false`（chcp 65001 + OutputEncoding 注入在 Electron 同样有效）；
- kill：shell 1791ms 死亡、无残留、exitEvent code=-1073741510（ConPTY 关闭语义）——无可见窗、零 BrowserWindow；
- **AttachConsole 行为对照**：Electron 环境同样出现（stderr：`conpty_console_list_agent.js` 子进程
  `Error: AttachConsole failed` 崩溃；数据流无痕）——与 Stage 1 纯 Node 观测一致；shell 本体 kill 不受影响
  （级联降级 = console 关闭语义）。M4-C 复核（缓释选项：不处理 / useConptyDll 试验）。
