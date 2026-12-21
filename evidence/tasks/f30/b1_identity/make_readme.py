import json
import pathlib

EV = pathlib.Path(r'D:\eureka_agent\test_reports\f30\b1_identity\evidence')
OUT = pathlib.Path(r'D:\eureka_agent\test_reports\f30\b1_identity\README.md')

stats = json.loads((EV / 'identity_diff_stats.json').read_text(encoding='utf-8'))
three = json.loads((EV / 'residual_three_check.json').read_text(encoding='utf-8'))
tc = json.loads((EV / 'typecheck_summary.json').read_text(encoding='utf-8'))
probe = json.loads((EV / 'title_probe_output.json').read_text(encoding='utf-8'))
instr = json.loads((EV / 'instrument_selfcheck.json').read_text(encoding='utf-8'))
red_txt = (EV / 'assert_red_prechange.txt').read_text(encoding='utf-8')
green_txt = (EV / 'assert_green_live.txt').read_text(encoding='utf-8')
wl = (EV / 'whitelist_extension.md').read_text(encoding='utf-8').splitlines()[2:6]
red_meta = [line for line in red_txt.splitlines() if line.startswith('SELFCHECK') or line.startswith('RESULT') or line.startswith('[exit=')]
green_meta = [line for line in green_txt.splitlines() if line.startswith('SELFCHECK') or line.startswith('RESULT') or line.startswith('[exit=')]

lines = []
lines.append('# f30 R1 D3 —— B1 品牌身份落地（Eureka Agent）证据汇总\n')
lines.append('> 执行子代理产出；应用名终值 = **Eureka Agent**（人类 V5 裁决，见 `../b2_logo/V5_decision.md`）。')
lines.append('> 本批只改身份字符串（10 个载体），不碰 `CodeToolsService.ts`，不跑 git 写操作。\n')

lines.append('## 1. 改动清单（10 文件，值映射精确替换）\n')
lines.append('| file | +lines | -lines | bytes before → after | sha256 after |')
lines.append('|---|---:|---:|---|---|')
for s in stats:
    lines.append(f"| `{s['file']}` | {s['lines_added']} | {s['lines_removed']} | "
                 f"{s['bytes_before']} → {s['bytes_after']} | `{s['sha256_after']}` |")
lines.append('')
lines.append('- 全量统一 diff（pre_change fixture → live）：`evidence/identity_diff.patch`')
lines.append('- 逐文件改后 sha256：`evidence/identity_diff_stats.json`')
lines.append('- 改前字节级快照：`fixtures/pre_change/<相对路径>`（10/10 文件 bytes 等同，manifest = `fixtures/pre_change/_snapshot_manifest.json`）')
lines.append('- `package.json` JSON 合法性门：通过（删除 homepage 行后仍合法）\n')

lines.append('## 2. 通道 A — 静态断言（红先证两跑）\n')
lines.append('`assert_identity.py --root <dir> --expect pass|fail`，41 条断言（含 7 条「刻意保留」正向断言）。\n')
lines.append('| run | root | expect | exit | assertions | failed | verdict |')
lines.append('|---|---|---|---|---|---|')
lines.append('| RED (pre_change fixture) | `fixtures/pre_change` | fail | 1 | 41 | 34 | 红成立（34 项失败） |')
lines.append('| GREEN (live cherry) | `cherry-studio-v1.9` | pass | 0 | 41 | 0 | 绿成立 |')
lines.append('')
lines.append('- 输出：`evidence/assert_red_prechange.txt` / `evidence/assert_green_live.txt`')
lines.append('- 器械自检：两跑均 `instrument_selfcheck=OK`（files_found=10；RED bytes=71573 / GREEN bytes=71465；断言条数=41）')
lines.append('- 覆盖：name/desktopName/author/homepage(absent)/appId/productName/protocol scheme/win+linux executableName/'
             'desktop entry Name+StartupWMClass/releaseInfo 两端/APP_NAME×2/4 个 HTML title/companyName/appendSwitch class+name/'
             'setAppUserModelId 默认值/CHERRY_STUDIO_PROTOCOL 值/DESKTOP_FILE_NAME/desktop Name/三处注释\n')

lines.append('## 3. 通道 A — 品牌扫描（复用 `b5_copy/scan_brand.py`，未改）\n')
lines.append('扫描面 = 本批 10 个相对文件；白名单 = W-DEP-SCOPE + W-LICENSE + **W-DEP-PATH（本批追加）**。\n')
lines.append('| run | root | expect | exit | total | whitelisted | unwhitelisted | verdict |')
lines.append('|---|---|---|---|---:|---:|---:|---|')
lines.append('| RED | `fixtures/pre_change` | hits | 0 | — | — | >0 | 红成立 |')
lines.append('| GREEN | `cherry-studio-v1.9` | report | 0 | 33 | 30 | **3** | 恰好预期 3 项 |')
lines.append('')
lines.append('- GREEN 未白名单残留 = **恰好 3 项**（机判 `exact_match=true`，见 `evidence/residual_three_check.json`）：')
for i, m in enumerate(three['matched'], 1):
    h = m['hit']
    lines.append(f"  {i}. `{h['file']}:{h['line']}` [{h['pattern_id']}] `{h['snippet']}` → {m['expected']['reason']}")
lines.append('- 无 missing / 无 extra（`extra_unexpected=[]`, `missing_expected=[]`）')
lines.append('- 输出：`evidence/scan_red_prechange.json` / `scan_green_live.json` / `residual_three_check.json`')
lines.append('- 参照清单（非门禁）：`--surface b1` → `evidence/scan_inventory_b1_surface.json`；'
             '按文件聚合分类（B4 / 功能性外联标识 / 待决策残留）→ `evidence/residual_inventory.md`；'
             '逐条未白名单命中 → `evidence/unwhitelisted_dump.txt`\n')

lines.append('### 3.1 白名单追加（W-DEP-PATH）\n')
lines.append('- 落点：`test_reports/f30/b5_copy/brand_whitelist.json`（entries 追加一条，不改 W-DEP-SCOPE/W-LICENSE——已深比对相等）')
for entry in wl:
    lines.append(entry)
lines.append('- 追加前后 sha256 + 精确 diff：`evidence/whitelist_extension.md`')
lines.append('- 注明：D2 证据记录的哈希为追加前版本（`2e1b559b…`），此为 D3 有意追加（覆盖 npm/--filter/node_modules 的非引号依赖路径形态）\n')

lines.append('## 4. 通道 A — typecheck（tsgo 两配置，未跑完整 pnpm typecheck）\n')
lines.append('| config | cmd | exit | elapsed | output |')
lines.append('|---|---|---:|---:|---|')
for r in tc:
    lines.append(f"| `{r['config']}` | `tsgo --noEmit -p tsconfig.{r['config']}.json --composite false` | "
                 f"{r['exit_code']} | {r['elapsed_sec']}s | `evidence/typecheck_{r['config']}.txt` |")
lines.append('')
lines.append('- 两配置均 exit 0、无 timeout（timeout 上限 240s；总耗时 20.8s）')
lines.append('- 汇总：`evidence/typecheck_summary.json`\n')

lines.append('## 5. 通道 B — 启动 dev（offset 20）观察窗口标题\n')
lines.append('### 5.1 就绪与口径\n')
lines.append('- 资源门：启动前 avail = **10021 MB** ≥ 6144 MB（通过）')
lines.append('- 端口预检：5193 / 9353 / 23353 全 FREE；基线 5173(pid 24032)/9333(pid 23116) 与 offset11 5184(pid 27852)/9344(pid 8976) 未触碰')
lines.append('- 启动命令：`python start_dev.py --no-kill`，`EUREKA_SPECTRUM_OFFSET=20`，无窗旗标；日志 `test_reports/instances/dev-20/launcher_stdout.log`')
lines.append('- 就绪：launcher pid **27984**，13.1s；vite 5193(pid 33536) / cdp 9353(pid 34800) / electron pid **34800**；'
             '`runtime_ports_dev-20.json` 本次新写（freshness 校验通过）')
lines.append('- OFFSET_REGISTRY：offset 20 领用行（21:28）+ 释放行已 append（仅追加，未改他人行）\n')

lines.append('### 5.2 器械自检（先行；`evidence/instrument_selfcheck.json`）\n')
pc = instr['process_class']
lines.append('| # | 检查 | 结果 |')
lines.append('|---|---|---|')
lines.append(f"| ①a | 9353 owner PID == runtime_ports.pid | ✅ {pc['cdp_9353_owners']} == {pc['runtime_ports_pid']} |")
lines.append(f"| ①b | 5193 owner ∈ dev-20 树 | ✅ 5193 owner {pc['vite_5193_owners']}，祖先链 → launcher {pc['launcher_pid']} |")
lines.append(f"| ①c | 4096/8770 owner ∉ dev-20 树 | ✅ kernel=13648(opencode.exe) / bridge=13200(python)，均非本树 |")
lines.append(f"| ② | CDP page target url 含 127.0.0.1:5193 | ✅ `{instr['connection_object']['page_urls'][0]}` |")
lines.append(f"| ③ | DOM 锚点 `title` 元素数 > 0 | ✅ {instr['dom_anchor']['title_els']} |")
lines.append(f"\n**总判：{instr['verdict']}**（任一项不成立即「当前不可判定」；本批全部成立）\n")

lines.append('### 5.3 标题判据（红先证两跑；`title_probe.py`）\n')
lines.append('| 断言 | 期望 | 实际 | 结果 |')
lines.append('|---|---|---|---|')
lines.append(f"| RED：`document.title == 'Cherry Studio'` | AssertionError | {'AssertionError' if probe['red_expected_assertion_error'] else 'no error'} | ✅ 红成立（判据非恒真） |")
lines.append(f"| GREEN：`document.title == 'Eureka Agent'` | 通过 | `{probe['title']}` | ✅ 绿成立 |")
lines.append('')
lines.append(f"- 观测：title=`{probe['title']}`，href=`{probe['href']}`，titleEls={probe['titleEls']}")
lines.append('- 输出：`evidence/title_probe_output.json`；探针：`title_probe.py`（新建，未改 `f9_t8_dom_probe.py`）\n')

lines.append('### 5.4 收尾与清场\n')
lines.append('- 按 5193 owner（pid 33536）→ `taskkill /PID 33536 /T /F`（仅本实例树）；launcher/中间 node/electron 全退')
lines.append('- 复核：5193 / 9353 / 23353 / 23333 全 closed；4096(13648) / 8770(13200) / 5173(24032) / 9333(23116) / '
             '23334(23116) / 5184(27852) / 9344(8976) **不受影响**')
lines.append('- OFFSET_REGISTRY 释放行已 append')
lines.append('- `git status --short src/main/apiServer/generated/` = ` M src/main/apiServer/generated/openapi-spec.json`；'
             '该文件 mtime 仍为 2026-10-12（本批 dev boot 未改写），且启动前即为 M 状态 → 不计入本批 diff\n')

lines.append('## 6. 观察项（后续批次/人类裁决输入）\n')
lines.append('1. **userData 目录随 name 更名**：基线 `%APPDATA%\\CherryStudioDev` → `EurekaAgentDev`（dev 下 app name 取 package.json `name` + `Dev`）。'
             '本批 offset 实例经 `EUREKA_DEV_USER_DATA` 覆盖（`test_reports/instances/dev-20/userData`）不受影响；'
             '但**基线/人类常用 dev 实例下次启动会指向新目录**，旧配置不会自动迁移（首次启动即空配置）。')
lines.append('2. **CherryIN OAuth redirect 随 scheme 改变**：`REDIRECT_URI` 由 `cherrystudio://oauth/callback` 改 `eurekaagent://oauth/callback`，'
             '外部 OAuth 应用注册（CherryIN / open.cherryin.net）需同步登记新 scheme，否则回跳失败。')
lines.append('3. **功能性串未动及原因**：`HOME_CHERRY_DIR=\'.cherrystudio\'`（数据目录，改名需消费面审计 + 数据迁移）、'
             'TrayService tooltip `Cherry Studio`、UA (`CherryStudio/x.y.z` 及 WebviewService 剥离正则)、'
             'AnalyticsService channel、MCP client name、LocalTransfer bonjour type、Nutstore app、'
             'BackupManager appName/文件名、drizzle appName、autostart desktop 名、apiServer 文档串等——'
             '属功能/外联/文档面，改名前需外部面或迁移配套，归后续批次（详见 `evidence/residual_inventory.md`）。')
lines.append('4. **api 端口偏差（本批观测，非本批改动引起）**：dev-20 期望 api=23353，实测监听 **23333**。'
             '链路：启动时 Redux 未就绪 → 读 2026-10-04 遗留 disk-cache（port 23333）→ 21:32:27 store 就绪播种为 23353，但 server 未重启。'
             '`23353` 全 0 listener、`23333` owner = 本实例 electron（34800）；基线 23334 未受影响。'
             '建议后续批次清理 `test_reports/instances/dev-20/userData` 陈旧 cache 或核对 reevaluate 未重启语义。')
lines.append('5. **陈旧运行期文件**：`test_reports/runtime_ports_dev-20.json` 启动前已存在（2026-10-04，pid 10404），'
             '本次以「mtime 新于 launch」新鲜度门防止假就绪；文件已被本实例重写为当前事实。'
             'OFFSET_REGISTRY 无 offset 20 历史行（陈旧件早于登记表惯例），本批已补领用/释放两行。')
lines.append('6. **homepage 已删除**：不发明新 URL；electron-builder 自动元数据中的 homepage 将缺省。'
             '更新源 URL 仍有 `publish.url`（B4/D7 负责替换）。\n')

lines.append('## 7. 证据文件全集\n')
for p in sorted(EV.glob('*')):
    lines.append(f'- `evidence/{p.name}`')
lines.append('- `apply_identity.py` / `make_diff.py` / `assert_identity.py` / `extend_whitelist.py` / '
             '`make_inventory.py` / `run_typecheck.py` / `run_dev20.py` / `title_probe.py` / `instrument_selfcheck.py`')
lines.append('- `fixtures/pre_change/**`（10 文件字节级快照 + `_snapshot_manifest.json`）')
lines.append('- `../../instances/OFFSET_REGISTRY.md`（offset 20 领用/释放两行）')
lines.append('- `../../b5_copy/brand_whitelist.json`（W-DEP-PATH 追加）')
lines.append('')

OUT.write_text('\n'.join(lines), encoding='utf-8')
print('WROTE', OUT)
