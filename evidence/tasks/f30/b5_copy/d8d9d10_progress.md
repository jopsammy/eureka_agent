# f30 收尾批 D8→D9→D10 进度台账（append-only）

> 子代理：f30 收尾批「i18n 令牌链（D8→D9→D10）」执行者（单写者独占 i18n）。
> 顺序：D8 → D9 → D10。证据落 `test_reports/f30/b5_copy/{d8,d9,d10}/`。
> 快照：`d9/pre_change/`（24 文件 + `SNAPSHOT_MANIFEST.txt` sha256 前 16）。
> 扫描器/白名单：`../scan_brand.py` + `../brand_whitelist.json`（**不改**）。

- 2026-10-19 [预-0] 侦察：读 f30 四锚（spec/tasks/checklist/note）+ D7 在产面（b4_updater 快照/assert）+ D5b 产物。
- 2026-10-19 [预-1] **先红基线**：`scan_brand.py --surface b5` → `d9/red_baseline.json` = **493 hits / 57 whitelisted / 436 unwhitelisted（93 文件）**；按模式 name=332 / hq=84 / domain=20 / author=0（unwhitelisted）。
- 2026-10-19 [预-2] 全量命中清单 → `d9/full_inventory.txt`（逐项处置底稿）。
- 2026-10-19 [预-3] i18n 基线（改前）：
  - `i18n:check` = **RED（历史失败，分账）**：①3 主 locale 排序违例（D5b 顶层 `eureka` 键 + 历史 `agent.*` 键位）；②zh-tw 缺 10 键（历史）。证据 → `d9/baseline_i18n_check.txt`。
  - `i18n:hardcoded:strict` = **RED（历史失败，分账）**：236 处硬编码中文（Renderer 82 / Main 154）。证据 → `d9/baseline_i18n_hardcoded.txt`。
- 2026-10-19 [预-4] 快照 24 文件（`d9/pre_change/`）+ manifest；`d9/snapshot_pre_change.py`。
- 2026-10-19 [预-5] 关键裁决（本批内）：
  - `ovms.description`（含 `%USERPROFILE%\.cherrystudio\ovms` 功能路径）= **保留 → 残余分类**（HOME_CHERRY_DIR 为 U12 刻意保留项；改文案须先改功能目录）。
  - LAN 传输 4 键（3 主 + translate content）= **中性化**（peer/移动端指 Cherry 移动端产品，eureka 无对应物；改中性「设备」表述，不发明品牌）。
  - About 页 7 链区（docs/releases/website/feedback/enterprise/contact/careers）+ 标题 GitHub 链 + Avatar/Tag 点击链 = **移除整条目**（cherry 域外链；无 eureka 自有站可指，不得发明 URL）。
  - D10：`agent.sidebar_title`→「Eureka」（顶栏 tab 标题面，与 D5b `eureka.madoka.*` 短 token 一致）；`common.agent_one`→「Eureka Agent」（状态条标题/名称占位面，产品全名）。
  - `button.update_available`/`update.*`/`settings.about.checkUpdate.*` 等仍被引用 = 保留 + 记录；`settings.about.checkingUpdate` + `message.upgrade.success.*` = 死键 → 删。
  - About 页更新区（检查更新/自动更新/测试计划）结构性移除不在本批写面（禁改逻辑结构）→ **闸门项**（C-U 渲染侧残余，见收口报告⑥）。
- 2026-10-19 [D8-1] 开始执行（i18n 脚本化编辑）。
- 2026-10-19 [D8-2] D8 完成：更新文案死键删除 4 key × 12 文件（`settings.about.checkingUpdate` + `message.upgrade.success.*`）；存活键（`button.update_available`/`update.*`/`settings.about.checkUpdate.*` 等）逐键核查后保留 + 记录（无 cherry 内容；“删不掉”均因仍被引用）。**闸门项 A** 成立（About 页更新区仍挂载）。证据 → `d8/summary.md` + `d8/i18n_usage_audit.py`。
- 2026-10-19 [D9-1] i18n 编辑执行（`apply_i18n_edits.py`，--dry 预跑 → 实跑）：**292 ops / 12 文件**（A 93 · B 24 · C 24 · D 43 · E 108）；格式 byte 级保持（ensure_ascii=False/indent=2/尾换行）。i18n 区扫描 172→12（余 = ovms 功能路径×12）。
- 2026-10-19 [D9-2] 组件清理 14 文件：AboutSettings（7 链区 + 3 链点移除/置空 + 孤儿导入清理）· WelcomePage（标识符/alt）· SelectionAssistantSettings（FAQ 按钮）· Notion/S3/Siyuan（帮助链置空、tooltip 保留）· BuiltinMCPServerList（去 `<a>`）· InstallNpxUv/ImportAssistantPresetPopup（帮助按钮移除）· NewApiPage（fallback 置空）· SelectionActionSearchModal（样例词）· utils/export + ObsidianExportDialog（source 归属）· store/mcp（reference 行）。
- 2026-10-19 [D9-3] 收口扫描：**436 → 244 unwhitelisted**（closed 192 = i18n 160 + 组件 32；whitelisted 57 不变）；残余逐项分类 15 类 → `d9/residual_inventory.md`。
- 2026-10-19 [D9-4] 通道 A 收口：`typecheck:web` **RC0**；`i18n:check` 改后 = 同因历史失败（排序 + zh-tw 缺键 10，前后违例集合逐条一致，`sort_audit.py`/`parity_audit.py`）；`i18n:hardcoded:strict` 改后 = 236（与基线同集合，diff 0/0）。分账见 `d9/closeout_summary.md §3`。
- 2026-10-19 [D10-1] D10 完成：`agent.sidebar_title`→「Eureka」/ `common.agent_one`→「Eureka Agent」（3 主 + 9 translate = 24 实例）；使用面理由与前后值表 → `d10/summary.md`。
- 2026-10-19 [收口] 证据齐：`d8/summary.md` · `d9/{closeout_summary.md,residual_inventory.md,closing_scan.json,post_change_manifest.txt}` · `d10/summary.md`；闸门包 A–E 见 closeout §6。**本批停止点：D8→D9→D10 全链完成；不做 dev（通道 B DOM 归后续合并 dev 批）。**

（后续条目随批追加。）
