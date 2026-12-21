# f33 · batch_2 —— B2 删除批（G1~G5）+ B4 对账收口 记录

> 日期：2026-10-19｜授权：人类 2026-10-18 裁决「切掉」+ 2026-10-19 批准「B2~B4 删除批（G1~G5）」
> 纪律：破坏性动作已授权 + 快照先行 + 先列后删 + 逐组复核 + 登记；防卡三原则（切分 / 单发短命令）
> 协同：G-f31-3 协同通告已发 → [20261019_模块0_f33技能清收协同通告.md](file:///d:/eureka_agent/.trae/documents/20261019_模块0_f33技能清收协同通告.md)
> 变更档（rules-6）：[20261019_模块0_技能面切净.md](file:///d:/eureka_agent/.trae/documents/20261019_模块0_技能面切净.md)（已完成）

## 一、前置（快照 / 回退锚）

| 项 | 内容 |
|---|---|
| HEAD 复核 | `da22fb797343fd3760e5dd2d467eda9bf0017632`（tag v1.9.13）✓ |
| 批前状态 | `before_status.txt`（.claude/.agents/.github/CLAUDE.md/.gitignore = 洁净；package.json = 既有 M；scripts 有他线在产 2 M + 5 ??） |
| 删除目标清单 | `pre_delete_manifest_md5.txt`：**98 件**（G1 95 + G2 3）逐件 MD5 |
| 编辑件快照 | `snapshot/`：6 文件字节级副本（package.json / ci.yml / CLAUDE.md / prepare-release.yml / pull_request_template.md / .gitignore） |
| 回退锚纪要 | 删除件（HEAD-洁净）→ 逐路径 `git restore -- <精确路径>`；编辑件 → snapshot 回拷；**禁整树 checkout**（防误还原在产 D 面） |

## 二、执行结果（逐组）

| 组 | 对象 | 动作 | 结果 | 复核 |
|---|---|---|---|---|
| G1a | `.claude/skills/`（10 件） | 删除 | ✅ 移除；空壳 `.claude` 同批清理 | `exists_after=False`；git D=10 |
| G1b | `.agents/skills/`（85 件） | 删除 | ✅ 移除；空壳 `.agents` 同批清理 | `exists_after=False`；git D=85 |
| G2 | `scripts/skills-{sync,check,common}.ts`（3 件） | 删除 | ✅ 逐个 LiteralPath 删除 | `exists_after=False` ×3；`skills-*` 残留 = 0 |
| G3 | `package.json` | 编辑 | ✅ 删 `skills:sync`/`skills:check` 两行 + `ci:basic-check` 链尾去 `&& pnpm skills:check` | JSON 有效性解析通过；键检查 False/False |
| G4 | `ci.yml` / `CLAUDE.md` / `prepare-release.yml` / PR 模板 | 编辑 | ✅ Skills Check 步骤删；两处 fallback 句改写；L40 死路径行删；L57 链接改为 `code-review` skill 文本 | 见 §三 差异复核 |
| G5 | `.gitignore` | 编辑 | ✅ 删镜像白名单 2 行 | 见 §三 |

**G1+G2 合计 D = 98**（`.agents` 85 + `.claude` 10 + scripts 3）。

## 三、复核（B4 对账 · 机器判据）

| # | 判据 | 结果 | 证据 |
|---|------|------|------|
| 1 | 当前 D 集 == 目标 98 件清单（集合相等） | **True**（intended=98 / scoped=98 / extra=[] / missing=[]） | [verify_dset_output.txt](verify_dset_output.txt)（[verify_dset.py](verify_dset.py)） |
| 2 | 目标域残留检索（`skills:sync\|skills:check\|.agents/skills\|.claude/skills\|public-skills`，范围：6 编辑件 + scripts + .github + 根配置文件） | **0 命中** | [rescan_output.txt](rescan_output.txt)（[rescan_after.py](rescan_after.py)） |
| 3 | 判据「能红」自证（对 pre-edit 快照同跑扫描） | 快照 package.json 命中 3 行（49/50/80）→ 判据非恒真 ✓ | [rescan_output.txt](rescan_output.txt) 尾部 |
| 4 | 编辑件差异 == 预期（snapshot ↔ 现状） | package.json -4+1※ / ci.yml -3 / CLAUDE.md -2+2 / prepare-release.yml -2 / PR 模板 -1+1 / .gitignore -2（※含并发外部 1 行，见 §五） | [diff_vs_snapshot.txt](diff_vs_snapshot.txt) |
| 5 | M 集合 == 预期 | 6 件（package.json 既有 M + 5 件新 M） | [after_status.txt](after_status.txt) |
| 6 | 未触碰面 | scripts 在产 2 M + 5 ?? 保持原样（零操作）；`ci:basic-check` 不再含 skills | 同上 + 键检查 |

## 四、回退纪要（复核）

```powershell
# 删除件（逐路径；禁整树 checkout）
git -C D:\eureka_agent\cherry-studio-v1.9 restore -- .agents/skills .claude/skills `
  scripts/skills-sync.ts scripts/skills-check.ts scripts/skills-common.ts
# 编辑件（package.json 为在产 M 件，不可 git-restore）
Copy-Item D:\eureka_agent\test_reports\f33\batch_2\snapshot\<file> <cherry path> -Force
```

## 五、并发观察（外部写入，非本批操作；须主线程/相关线对账）

批前置采样（`before_status.txt`，约 13:0x）与执行后对比，发现 **2 处非本批的外部变更出现在同一窗口**：

| 对象 | 现象 | 归属旁证 | 本批态度 |
|---|---|---|---|
| `scripts/cloudflare-worker.js` | 采样后出现 `D`（删除） | **f30 note L64 ⑥**：「`cloudflare-worker.js` / npm `publish` script / releaseInfo 块 收尾裁决」 | **零触碰、零干预**（非本批对象） |
| `package.json` `"publish"` 行 | snapshot 后消失（-1 行） | 同上（f30 收尾裁决项 ⑥ 之「npm publish script」） | 同批 `diff_vs_snapshot.txt` 已隔离标注 |

- **现状**：两者变更与本人批量编辑**并存**（未观察到丢失更新）；本批对 package.json 的读-改-写完成于自身窗口，最终文件同时含两侧改动。
- **风险提示（呈主线程）**：同窗口存在他线在产写 `package.json`/`scripts/**` —— G-f31-3 通告发前的「无活跃冲突面」口径与实测存在**时间窗偏差**；建议：①主线程与 f30 对账其收尾项（cloudflare / publish / releaseInfo）终态；②后续对 cherry 树的批共享同一写面时，先查 `git status` 实时面再动手（本批已按此纪律执行）。
- 已复核：本批编辑件（ci.yml / CLAUDE.md / prepare-release.yml / PR 模板 / .gitignore）无外部变更混入（snapshot 差异 = 仅本批预期行）。
- **交叉登记（GN-004 J3 补录）**：同一时间窗 **f31 T6-A 正在删除 `cherry-studio/`（v2 副本）全工作树**（实测 `git status` 7631 条；案卷 `.trae/specs/f31-architecture-audit/ledger/exec_t6_cherry_route.md`，人类已裁 A 案、可逆 `git checkout -- .`）——本 §五 原登记覆盖范围仅 v1.9 目标域（域内诚实完整）；跨面交叉事实以本补录与 [closeout.md](file:///d:/eureka_agent/test_reports/f33/closeout.md) §五 呈主线程对账；D1（v2 副本技能面）客体现状已随之变化（重述见 closeout）。

## 六、G6 登记（不执行）

- `resources/skills`（19）+ `cherry-assistant/.claude`（5）：**登记不执行**（2026-10-19 人类指令：独立批另议）；落点：tasks.md T-B4 行 / checklist B4 节 / [04_cut_list.md §G6](file:///d:/eureka_agent/test_reports/f33/04_cut_list.md)。

## 七、范围外 D 面（既有在产，非本批）

全仓工作树另有 **43 条范围外 D**（既有面，本批零操作）：claudecode 运行时 15（S1）+ skills runtime/UI 21（近似归类；GN-004 复算口径 24——差异不改总数 43；S1）+ 品牌面 3（f30）+ 其他 4（含 cloudflare-worker.js = f30 收尾项）。对账覆盖归 f31 C02-011 / 相关支线。

## 八、文件索引（本目录）

`before_status.txt` / `after_status.txt` / `pre_delete_manifest_md5.txt` / `delete_log.txt` / `verify_dset.py|_output.txt` / `rescan_after.py` / `rescan_output.txt` / `apply_edits.py` / `peek_targets.py` / `diff_vs_snapshot.txt` / `snapshot/`（6 件）。
