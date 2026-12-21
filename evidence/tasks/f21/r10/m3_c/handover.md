# F21 R10 M3-C 收口批 · handover（dev-300 留活 + 三修验收点 + 残余）

- 批次：F21 R10 追加三修批收口（M3-A 搜索性能 / M3-B 时间线下线+diff 重造 / M3-C 收口）
- 本批 subagent：ses_ee43f671dffevoAcyLv6ueR22u（自证：本地 opencode 服务 `GET 127.0.0.1:34142/session` 最新会话标题 "M3-C: 收口重建+活验+回填 (@general subagent)"）
- 上游：M3-A = ses_ee453f2f4ffeS2GL4k2931Vt8b；M3-B = ses_ee453dae7ffeHT3hFtQU7AvmCQ
- 变更档：`.trae/documents/20261008_模块8_M3三修收口.md`（模块8-20261008-06）
- 证据包：`test_reports/f21/r10/m3_c/`（live_search.json / live_timeline_diff.json / dist_snap_*.json / frames/ / scripts/）

## 一、dev-300 实例（**留活供人类复验**）

- 拉起方式：`EUREKA_SPECTRUM_OFFSET=300` + `python start_dev.py --no-kill`（隐藏窗启动器 `m3_c/scripts/m3c_spawn_dev300.py`）
- 端口：vite **5473** / CDP **9633** / API **23633**；attach 共享桥 **8770** + 共享核 **4096**（零触碰）
- PID 树（root = start_dev **9372**，2026-10-08 22:0x 复核）：

```
9372  python  start_dev.py --no-kill
 25100 node    npm-cli.js run dev
  8032 cmd     npm run generate:openapi && dotenv electron-vite dev
   4176 node    dotenv-cli electron-vite dev
    8800 cmd     electron-vite dev
     19004 node    electron-vite.js dev          ← vite (5473)；esbuild 23812
      15728 electron  out-offset-300\main\index.js  ← 主进程 (CDP 9633 / API 23633)
       21312/25424/14176/25556/26376/7784 electron  ← renderer/GPU/utility
```

- 就绪标记：端口全链路就绪 +24.4s；渲染层可交互 +29.5s（`test_reports/start_dev_dev-300.log`）
- 运行时事实：`test_reports/runtime_ports_dev-300.json`（instanceTag=dev-300、spectrumOffset=300）
- 登记：`test_reports/instances/OFFSET_REGISTRY.md`（300 行 ×3：M1 领用 / M1 释放追认 / M3-C 再次领用）
- 停止方式（如需要）：按**本树 PID / 本实例端口 owner** 受控终止（**禁进程名清场**；**禁碰 8770/4096**）

## 二、三修验收点（人类复验路径）

### 2.1 搜索（M3-A）
- 路径：`#/agents` → 打开 IDE 面板 → 搜索框输入 `probe_note`（普通速度）或 `sea`（快速连打）
- 预期：输入全程无卡顿；结果 ≤5.4s 内到场（probe_note 因 5s 预算截断显示 truncated）；`sea` 约 1s 内出 200 条；多次改搜后无孤儿 rg（资源监视器可见 rg.exe 回 0）
- 本批实测：普通档 5419ms / 快速档 810ms；逐键 max 20.7ms；rg settle 归零 0.08s（`live_search.json`）

### 2.2 时间线（M3-B）
- 路径：打开 IDE 面板任意会话
- 预期：面板内**无时间线区**、**无 FollowSelect**；状态条仅在治理信号/awaiting/watcher 降级帧在场时显示（琥珀色条），不再有任何时间线痕迹
- 本批实测：`ide-panel-timeline`/`ide-panel-follow-select` 零命中；timeline 相关零报错（`live_timeline_diff.json`）

### 2.3 diff（M3-B）
- 路径 A（受控样例，推荐）：当前 UI 已停在夹具会话 `session_1791467741469_w3q1p4xjo`（M3C-DIFF-215541）——面板「会话改动」清单含 `modify.md`(modified)/`zadded.md`(added)，diff 视图已自动打开首条并已定位首处差异
- 路径 B（人类原会话）：点「会话改动」→ 清单出现即**自动打开首条 diff**（无需点条目）；统计头 `+a −b · k 处差异` + 上/下一处导航（i/k）；变动位置轨（overview ruler）在场
- 已知数据面限制：人类原会话 `session_1791384509147_cz3gifr8p` 的 93 条改动中 82 条无内容快照（>256KB/二进制/预算），点击这些条目会提示「基线内容未捕获（旧基线或大文件），仅打开当前版本」——呈现面属已知；**生成基线的前提 = 发首轮 prompt**（captureBaseline 于 beforeFirstPrompt）
- 本批实测：自动打开 0.57s（零条目点击）；`+2−2·2 处差异`；lineDelete 可见 2 / lineInsert 可见 1；导航 1/2→2/2→1/2（`live_timeline_diff.json` + `frames/m3c_diff_final.png`）

### 2.4 组合回归 / dist
- module8 33 files / 251 tests 绿；cherry idepanel 27 files / 291 tests 绿（首跑并发窗 2 红 = `idePanelBridge` 时序 flake，已对照归因）；双 typecheck 0
- dist 25 件；`index.js` = `E85981805718FC4C8FC23E12B80D60681B30F0A2E2200E32CBECF1FF668059C6`；`ide-panel-timeline` 零残留；两跑幂等零漂移

## 三、环境登记（本批复核）

- **看护闸 6344 已退**（进程已不在）——本批登记：**不再武装**（零窗验收以源侧无窗旗标纪律 + §4.13 停看护生拍为准）
- SI-20000（端口 28770）已退出
- F20 面全程零扰动：5173/9333 OPEN、8770（owner pid 15720，独立桥）/4096（owner pid 24360）owner 恒定未变
- 本批结束时刻 avail ≈ 12.2GB（全程 ≥6GB 资源门内）

## 四、残余与新发现

1. **基线覆盖噪声/截断（数据面）**：82/93 缺快照 + 2000 上限截断 ⇒ 建议后续批：批量 stat/hasBaseline 端点（点击前预判）+ 枚举优先级（噪声目录名扩展/深度权重）
2. **recovered 帧常驻**：状态条最新帧含「已恢复」不自动消退（TTL 需主进程帧级，非本批）
3. **store 孤儿字段**：`timelineCollapsed` 无 UI 消费者（数据面最小动保留）
4. **跨面板同 root 后发取消先发**：M3-A 取舍（避免双份全树扫描）
5. **idePanelBridge 时序 flake**：并发负载下小概率红（隔离 3 跑 + 单独全目录全绿）；建议后续批改等待条件轮询
6. **左前序会话**：`session_1791467713089_6ckook9h3`（构造失败留痕，无夹具 manifest）——无害，可忽略/删除
7. **`_EXTENSION_OPENCODE_PORT` 自证法**：本批自身 ID 由本地 opencode 服务只读会话列表定位（`GET 127.0.0.1:34142/session`）——已登记为子代理自视 ID 的可用路径（主线程仍以 task 工具结果为真相源）
