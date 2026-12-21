# F21 R10 M4-C 收口批 · handover（dev-300 留活 + 三案+B2b 验收点 + 契约阻断项）

- 批次：F21 R10 M4 批收口（M4-A / M4-S / M4-B2 统一重建 + 重启 + 通道 B 活验 + 回填）
- 本批 subagent 自视 ID：`ses_ee38a6476ffeYnHffrtjF5ldeP`（经本地 opencode 服务 `GET 127.0.0.1:34142/session` 按标题 "M4-C: 收口重建+活验+回填" 定位；主线程以 task 工具结果为真相源）
- 上游：M4-A = `ses_ee3d61cd1ffeyQIKKoH62kd6jt`（live = `ses_ee3ca6f8affeo6Dgzm6q0a8F50`）；M4-S = `ses_ee3b02d91ffe1r124UUxumqdCr`；M4-B2 = `ses_ee39ed77affektkxCkNk2p6PTL`
- 变更档：`.trae/documents/20261009_模块8_M4收口.md`（模块8-20261009-03）
- 证据包：`test_reports/f21/r10/m4_c/`（live×4 / dist 快照+SHA+对比 / regression / frames / scripts / env_snaps / kill+ready）

## 一、dev-300 实例（**留活供人类复验**）

- 拉起方式：`EUREKA_SPECTRUM_OFFSET=300` + `python start_dev.py --no-kill`（隐藏窗启动器 `m4_c/scripts/m4c_spawn_dev300.py`）
- 端口：vite **5473** / CDP **9633** / API **23633**；attach 共享桥 **8770** + 共享核 **4096**（F20 面，零触碰；owner 全程恒定 15720 / 16552）
- PID 树（root = start_dev **8148**，2026-10-09 01:07 起）：

```
8148  python  start_dev.py --no-kill (root)
 15296 conhost
 19748 node    npm-cli.js run dev
  28396 conhost
  26476 cmd     npm run generate:openapi && dotenv electron-vite dev
   26652 node    dotenv-cli electron-vite dev
    11676 cmd     electron-vite dev
     21956 node    electron-vite.js dev          ← vite (5473)；esbuild 23888
      22316 electron  out-offset-300\main\index.js  ← 主进程 (CDP 9633 / API 23633)
       4164/18068/11492/24960 electron  ← renderer/GPU/utility
```

- 就绪标记：端口全链路就绪 +20.5s；渲染层可交互 +38.7s（`test_reports/start_dev_dev-300.log`）；`runtime_ports_dev-300.json` asOf=2026-10-08T17:07:55Z pid=22316
- 停止方式（如需要）：按**本树 PID / 本实例端口 owner** 受控终止（**禁进程名清场**；**禁碰 8770/4096**）；参考 `m4_c/scripts/m4c_kill_dev300.py`（含双安全门）

## 二、三案验收点（人类复验路径）

### 2.1 M4-A diff 全屏最大化（回归）
- 路径：任意会话 → 打开 IDE 面板 → 「会话改动」→ 点 diff 头部右侧最大化钮（⤢）
- 预期：diff 区独占面板内容区（编辑器/终端/资源树让位；编辑器/终端保挂载不丢缓冲），再点还原全布局回场
- 本批实测：属性迁移 + 高度 99→319 + 树卸载 + 幂等往返；`live_m4c_a.json` G×7 绿 + 红先证 5/5

### 2.2 M4-S 缺快照预判 + 清单降噪
- 路径 A（夹具会话，推荐）：当前 UI 已停在夹具 `session_1791467741469_w3q1p4xjo` 附近——「会话改动」标题应为「可对比 2 / 共 2」，首条 modify.md 自动出 diff
- 路径 B（人类原会话）：清单标题「可对比 X / 共 Y」；可对比条目在前；无快照条目（pnpm-lock/log 类）**置灰**（hover 提示「无基线快照（仅可打开当前版本）」）；自动打开 = 排序后首个可对比条目；全无快照时内联提示 + toast
- 本批实测：夹具 2/2 + 人类 13/6（缺快照置灰实见）；排序不变量 + 标题/raw 数字对账；`live_m4c_s.json` G×4 绿 + 红先证 5/5

### 2.3 M4-B2 人类终端（重点）
- 路径：打开 IDE 面板 → 终端区头部「+」→ 新 tab「人终端 N」（人终端组置顶）→ 直接键击/运行命令（真 PTY 回显）→ tab 内 × 关闭 = 杀进程（幂等）；面板收起/重开 = 内容重放恢复
- 本批实测：+→tab+1（ht-* 新 powershell ppid=本实例 electron）；注入 `echo M4B2_LIVE_m4c7f2a` → DOM 含 marker；B2b 执行证据（marker ≥2 + 拆分串输出）；第二终端互不串流；关闭零残留；`live_m4c_b2.json` G×5 绿 + 红先证 4/4；`live_m4c_b2b.json` G×3 绿 + 红先证 1/1

### 2.4 组合回归 / dist（本批判据）
- module8 37 files/288 绿；cherry idepanel 28 files/307 绿；双 typecheck 0（`regression/`）
- dist **26 件**；`index.js` = `BECDF8CCFA5801C8013B4211A7FABD97D8EBDEA28F0011C9EF34A4B34C0EC21A`；两跑幂等零漂移；新面标记全在场 + timeline/follow 零残留（`dist_snap_*.json` + `dist/dist_compare.json`）

## 三、环境登记（本批复核）

- F20 面全程零扰动：5173/9333/8770/4096 owner 全程恒定（3308/21040/15720/16552）——四跑 live 前后逐口一致
- 旧 dev-300 树（root 9372，16 进程）已按 PID 树叶→根受控关闭；重启树 root 8148（16 进程）
- 资源：批内 avail ≥6.1GB 门内；收尾 avail ≈ 7.0GB（+探测进程已全收）
- 零测试残留：无孤儿 powershell/conhost（psutil 复核 0）；探针全 close

## 四、残余与新发现

1. **契约落定子项 = 待 Geass 落盘（阻断项）**：`public/schema/ide_panel/ipc.schema.json` 未含 `terminal-spawn` / `diffable` / `TERMINAL_GONE`；`F21:M4:contract-minor-01` 治理查询 = awaiting_human（2026-10-09 00:38 v2）；落盘后需补 `idePanelContract.test.ts` 正负例。**GN-004 对 M4 批 + s0601 适配结论独立审查 = 主线程拉起（subagent 不得自拉）**。
2. i18n 新键未补资源（内联 defaultValue）：M4-A 2 键 + M4-S 3 键 + M4-B2 4 键——建议后续批补 zh-cn/en-us。
3. B2 主跑 marker 首现=回显面（count=1）不构成执行终证 ⇒ B2b 补强（marker≥2 + 拆分串连续输出）——配方建议沉淀族手册（craft 候选）。
4. 人类原会话改动数 19（13/6）vs M3-C 期观测 93——实测口径差异（磁盘态不同），未追因登记。
5. `AttachConsole failed` 辅助进程报错为 Stage 1/7b 已登记 ambient（conpty 关闭语义，数据流无痕）。
6. 会话列表同题分叉（`ses_ee3d9a…` / `ses_ee3d9f07…`）为早期波次登记观察，未入本批消费面。
