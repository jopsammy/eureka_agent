# checklist.md · media-modules 证据面（判据→独立证据 / 闭合信号 / 硬闸门 / 待核）

```anchor-header
{
  "schema": "anchor-header/v1",
  "scope": "media-modules",
  "claims": [
    {
      "id": "media-modules.doc.checklist",
      "subject": {
        "kind": "document",
        "id": ".eureka/.anchors/specs/media-modules/checklist.md"
      },
      "claim_type": "evidence",
      "asserted_status": "未闭合",
      "asserted_by": {
        "kind": "agent",
        "actor": "Homura"
      },
      "asserted_at": "2026-12-15T15:36:36+08:00",
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:f44d1770675b8377b7ce066d065da828d253241521b22e4107856596cfcaf6c6",
      "evidence": [
        {
          "kind": "file",
          "ref": ".eureka/specs/_draft-archive/media-modules/checklist.md",
          "hash": "sha256:f44d1770675b8377b7ce066d065da828d253241521b22e4107856596cfcaf6c6"
        }
      ],
      "authority": {
        "kind": "human",
        "actor": "human",
        "decided_at": "2026-12-15T15:36:36+08:00"
      },
      "valid_until": {
        "dependency": "sha256:f44d1770675b8377b7ce066d065da828d253241521b22e4107856596cfcaf6c6"
      },
      "provenance": "declared"
    }
  ]
}
```
> **状态**：四锚草案 **draft-4**（2026-12-15；draft-1 → R1 → draft-2 → R2 → draft-3 → **R3（0 HARD）→ 人类 [V] 裁决落盘（四锚批准；F-3=不装；U-8=B；U-10=确认 4070；F-1/F-2 待再裁）→ 待 Homura 固定**）｜**三值状态**：`未闭合`（全部判据当前 `未闭合（无证据）`）
> **读者**：验证者、接续者｜**纪律**：判据无独立证据 = 未定义；勾选只表示动作完成，闭合须证据；结论只用三值（`已闭合` / `未闭合` / `当前不可判定`）。

---

## 〇、三段交接（证据面）

| 段 | 内容 |
|---|---|
| (1) 工程过程 | P-0：从 `spec.md C1–C10 + G2` 生成「判据 → 证据形态 → 证据落点 → 复算命令」映射；逐点闭合信号（N1–N18）；硬闸门 / 停手 / 重开 / 待核清单；**R1 修正**：C1/C2/C3/C5/C9/G2 复算命令全部改为 schema 冻结 + 集合相等断言（H-2/S-4/S-7），对照物增 DECISIONS.md 与 brief 两份、硬闸门增 G-1b/G-9 |
| (2) 交接状态 | 证据面 **未闭合**：所有判据 `未闭合（无证据）`（尚未执行）；待核清单 11 条 open（T-6 已关闭 → **有效 open 10 条**）；GN-004 R3 = **警示放行（0 HARD）**；**人类 [V] = 批准（2026-12-15）** → **待 Homura 固定**（G-4） |
| (3) 最终结果 | 10 条判据 + G2 全挂独立证据与复算命令（其中 C9 = 13 项断言、C3 = 五子句 5 项断言 + 27 键集合相等、C2 sha256 全量复算）；逐点闭合信号 18 条；**硬闸门 10 条**（`**G-` 行：G-1, G-1b, G-2, G-3, G-4, G-5, G-6, G-7, G-8, G-9；R2 S2-1 计数更正：旧写「11 条」为误计数）；停手条件 8 条；待核 11 条（owner 已定）；对照物 9 条 + 缺口 1 |

---

## 一、闭合判据 → 独立证据映射（每条挂「证据形态 + 落点 + 复算命令」）

| 判据 | 证据形态（独立于自述） | 证据落点 | 复算命令 / 方式 | 当前三值 |
|---|---|---|---|---|
| **C1** 环境基线 | ①preflight JSON（schema `media-preflight/1`：pagefile/avail/disk/caches + `pagefile_raw`）②引擎证据（schema `media-engine/1`：`cmdline` 为 **argv 数组**、`/system_stats` 快照、`browser_spawned_by_engine`）③留痕文档 ④`Win32_PageFileUsage` 原样输出 | `out/evidence/N2_preflight.json` · `out/evidence/N3_engine.json` · `.eureka/documents/20261215_模块0_页面文件与缓存盘前置.md` | `python -c "import json;a=json.load(open('out/evidence/N2_preflight.json'));b=json.load(open('out/evidence/N3_engine.json'));A=b['cmdline'];print(a['schema']=='media-preflight/1' and b['schema']=='media-engine/1', a['pagefile_drive']=='D:' and a['pagefile_max_mb']>=32768 and a['avail_mb']>=6144 and a['d_free_gb']>=144 and a['caches_on_d'] is True, '--disable-auto-launch' in A and '--reserve-vram' in A and A[A.index('--reserve-vram')+1]=='1', all(k in A for k in ['--models-directory','--output-directory','--input-directory','--user-directory','--temp-directory','--extra-model-paths-config']), b['browser_spawned_by_engine'] is False, bool(b['system_stats']['system']['comfyui_version']))"` → `True` × 6；`powershell -NoProfile -Command "Get-CimInstance Win32_PageFileUsage \| Select Name,AllocatedBaseSize,CurrentUsage"` 与 `pagefile_raw` 一致 | 未闭合（无证据） |
| **C2** 资产台账 | ①`MANIFEST.json`（schema `media-models-manifest/1`；42 条；含 bytes/sha256/domain）②`DOWNLOADS.json`（schema `media-models-downloads/1`；含 bytes/sha256/source_url/license）③磁盘遍历字节 ④`N4_src_before.json`（schema `media-src-snapshot/1`：`{path,bytes,mtime_ns}`）→ 源未变比对 | `assets/models/MANIFEST.json` · `assets/models/DOWNLOADS.json` · `out/evidence/N4_manifest.json` · `out/evidence/N5_downloads.json` · `out/evidence/N4_src_before.json` | `python -c "import json,os,hashlib;S=lambda f:hashlib.sha256(open(f['path'],'rb').read()).hexdigest();m=json.load(open('assets/models/MANIFEST.json'));d=json.load(open('assets/models/DOWNLOADS.json'));print(m['schema']=='media-models-manifest/1', len(m['files'])==42, sum(f['bytes'] for f in m['files'])==25861543697, d['schema']=='media-models-downloads/1', all(os.path.getsize(f['path'])==f['bytes'] and S(f)==f['sha256'] for f in d['files']), all(S(f)==f['sha256'] and f['domain'] for f in m['files']))"` → `True` × 6（**R2 S2-3：sha256 由「长度 == 64」改**全量复算**：MANIFEST 42 条 + DOWNLOADS 全条逐条 `sha256(file)==记录`**）；源未变：`python -c "import json,os;p=json.load(open('out/evidence/N4_src_before.json'));print(p['schema']=='media-src-snapshot/1', len(p['files'])==42, all(os.path.getsize(f['path'])==f['bytes'] and os.stat(f['path']).st_mtime_ns==f['mtime_ns'] for f in p['files']))"` → `True True True` | 未闭合（无证据） |
| **C3** CLI 契约同形（**五子句，R2 P2-3 逐子句断言**） | ①三份 `--dry-run --json` 样本（image/video/music）②unittest C 组结果 ③**C3a** 键集集合相等（`spec.md §6.8` 冻结 27 键）④**C3b** `--json` 恰一行 ⑤**C3c** `--quiet` 只打印产物路径 ⑥**C3d** dry-run 假 client 调用计数 0 ⑦**C3e** 失败 stdout 为空 | `out/evidence/N9_image_dryrun.json` / `N10_video_dryrun.json` / `N11_music_dryrun.json` · `out/evidence/N12_unittest.txt` | **CLI 级**：`python -c "import json,subprocess;E=sorted(['api_code','capability','command','cost','device','dry_run','elapsed_s','endpoint','error','failures','family','files','gpu_seconds','http_status','job_dir','model','ok','partial','preset','raw_keys','retries','status','task','task_id','tier','usage','vram_peak_mb']);C=[['python','adapters/image.py','generate','--engine','sdxl_illustrious','--dry-run','--json'],['python','adapters/video.py','generate','--tier','balanced','--dry-run','--json'],['python','adapters/music.py','generate','--tier','balanced','--dry-run','--json']];R=[subprocess.run(a,capture_output=True,text=True) for a in C];Q=[subprocess.run(['python','adapters/image.py','generate','--engine','sdxl_illustrious','--quiet','--dry-run'],capture_output=True,text=True),subprocess.run(['python','adapters/video.py','generate','--tier','balanced','--quiet','--dry-run'],capture_output=True,text=True),subprocess.run(['python','adapters/music.py','generate','--tier','balanced','--quiet','--dry-run'],capture_output=True,text=True)];B=[subprocess.run(['python','adapters/image.py','generate','--engine','x_bad'],capture_output=True,text=True)];print(len(E)==27, all(r.returncode==0 and sorted(json.loads(r.stdout.splitlines()[0]))==E for r in R), all(len(r.stdout.strip().splitlines())==1 for r in R), all(q.returncode==0 and len(q.stdout.strip().splitlines())==1 and q.stdout.strip().startswith('dry-run ') and '{' not in q.stdout for q in Q), all(b.returncode!=0 and b.stdout=='' for b in B))"` → `True True True True True`（**C3a / 三模块 rc=0+键集 / C3b 单行 / C3c quiet 单行且无 JSON / C3e 失败空**）；**假后端级（C3c 实锤 + C3d）**：unittest C 组 3 例——`generate --quiet` 的 `stdout.splitlines() == [f["path"] ...]`（只产物路径）、`generate --json` `len(splitlines())==1`、`--dry-run` 假 client 调用计数 == 0 | 未闭合（无证据） |
| **C4** 参数引擎校验 | ①unittest A 组逐例（非法 → rc=2 + stderr 理由行）②`--params-file` / `--extra-json` 深合并用例 | `out/evidence/N12_unittest.txt` | `python -m unittest discover -s tests -v` 全绿；逐例断言 `returncode==2 and 'LOCAL_BAD_PARAM' in stderr` | 未闭合（无证据） |
| **C5** GPU 锁 + job 台账 | ①unittest F 组（并发第二 queued / stale 回收 / deadline rc=5 保留 task_id）②`jobs/<id>/job.json` 台账快照（schema `media-job/1`，**含 `task_id` 字段**，与目录名相等） | `out/evidence/N8_jobs_selftest.txt` · `jobs/*/job.json` · `out/evidence/N12_unittest.txt` | `python -c "import json,glob,os;X=glob.glob('jobs/*/job.json');J=[json.load(open(x)) for x in X];print(len(J)>=1, all(j['schema']=='media-job/1' and j['task_id']==os.path.basename(os.path.dirname(x)) and j['state'][-1]['state'] in ('succeeded','failed','cancelled','queued','running') for j,x in zip(J,X)))"` → `True True`；unittest F 组 | 未闭合（无证据） |
| **C6** 通道 A 全绿 | `python -m unittest discover -s tests -v` 完整输出（含 `Ran N tests` 与 `OK`） | `out/evidence/N12_unittest.txt` | `python -m unittest discover -s tests -v 2>&1` → 末行 `OK` 且 `Ran N tests` 中 N ≥ 30；8 组前缀（A–H）各 ≥3 | 未闭合（无证据） |
| **C7** 通道 B 冒烟 | ①产物文件（非 0 字节）②ffprobe JSON ③PNG IHDR 尺寸解析 ④sha256 复算 ⑤`reconcile.json` ⑥`docs/04_smoke_evidence.md` 填实 | `out/smoke/{image,video,music}/**` · `out/evidence/N14_*` / `N15_*` / `N16_*` · `out/evidence/reconcile.json` · `docs/04_smoke_evidence.md` | `python scripts/reconcile_smoke.py --json`（全绿）；`ffprobe -v error -show_entries stream=codec_type,nb_frames,r_frame_rate,duration,sample_rate,channels -of json <视频/音频>`；PNG 尺寸：`python -c "import struct;b=open('<png>','rb').read(24);print(struct.unpack('>II',b[16:24]))"`；sha256：`python -c "import hashlib;print(hashlib.sha256(open('<f>','rb').read()).hexdigest())"` | 未闭合（无证据） |
| **C8** 文档 + README 可调度 | ①8 份 docs 存在 ②README `^## `=10 ③示例命令 dry-run 全通过 ④04 证据文档四段齐 | `docs/*.md` · `README.md` · `out/evidence/N13_docs_check.txt` | `python scripts/check_readme_examples.py`（rc=0）；`python -c "import re;print(len(re.findall(r'^## ',open('README.md',encoding='utf-8').read(),re.M)))"` → 10；`python -c "import os;print([p for p in ['docs/00_shared.md','docs/00_image_spec.md','docs/00_video_spec.md','docs/00_music_spec.md','docs/01_image_adapter.md','docs/02_video_adapter.md','docs/03_music_adapter.md','docs/04_smoke_evidence.md'] if not os.path.exists(p)])"` → `[]` | 未闭合（无证据） |
| **C9** 合规红线落地（**可复算断言，R1 S-7 改**） | ①`docs/compliance.json`（schema `media-compliance/1`，`obligations[]`）②`scripts/check_compliance.py --json` rc=0 ③README 含合规横幅（与 `core.COMPLIANCE_BANNER` 同源）④`checklist §五 T-1` 在案 | `docs/compliance.json` · `README.md` · `docs/00_shared.md` · `scripts/check_compliance.py` · `out/evidence/N13_docs_check.txt` · 本文件 §五 | `python scripts/check_compliance.py --json` rc=0；逐项断言：`python -c "import json,re;c=json.load(open('docs/compliance.json'));o={x['id']:x for x in c['obligations']};t=open('README.md',encoding='utf-8').read();ck=open('.eureka/specs/media-modules/checklist.md',encoding='utf-8').read();print(c['schema']=='media-compliance/1', set(o)=={'H3-LICENSE','MUSIC3-LICENSE','ZIMAGE-APACHE','SEEDVR2-APACHE','FLASHVSR-APACHE','SDXL-LEGACY-PENDING'}, o['H3-LICENSE']['excluded_regions']==['US','EU','UK','KR'], o['H3-LICENSE']['ui_display_string']=='MiniMax H3', o['H3-LICENSE']['prohibit_train_other_models'] is True, o['MUSIC3-LICENSE']['ui_display_string']=='MiniMax-Music3', o['MUSIC3-LICENSE']['written_authorization_above_usd']==20000000, o['ZIMAGE-APACHE']['license']=='Apache-2.0', o['SEEDVR2-APACHE']['license']=='Apache-2.0', o['FLASHVSR-APACHE']['license']=='Apache-2.0', o['SDXL-LEGACY-PENDING']['status']=='pending', o['H3-LICENSE']['ui_display_string'] in t and o['MUSIC3-LICENSE']['ui_display_string'] in t, re.search(r'\|\s*\*\*T-1\*\*\s*\|[^\n]*商用许可原文',ck) is not None)"` → `True` × 13（**R2 S2-4：末项由恒真的 `'T-1' in ck` 改为可被否证的结构化断言——正则要求 `**T-1**` 行且同行含「商用许可原文」**） | 未闭合（无证据） |
| **C10** 无静默缺能力 | ①unittest G 组 ②逐条真实命令 rc=2 且 stderr 含「本地无对应 / 非首期」 | `out/evidence/N12_unittest.txt` | 逐条：`python adapters/video.py generate --ctx-ir` / `--regenerate` / `python adapters/music.py cover` / `preprocess` / `lyrics` / `python adapters/image.py h3-context-ir` / `generate --engine qwen_image_2512` → 全部 rc=2（`python -c "import subprocess;print([subprocess.run(a).returncode for a in [...]])"` → `[2,...]`） | 未闭合（无证据） |
| **G2** 全局锚点同步 | ①根 `current-note.md` 七字段原文（**主线程 T-M0 在 B0 前创建骨架**，N18 更新；R1 S-11）②Homura 对齐事务记录 | `current-note.md` · Homura 事务 | `python -c "import re;t=open('current-note.md',encoding='utf-8').read();print(len(re.findall(r'^#{2,3} ',t,re.M))>=7 and all(s in t for s in ['已闭合','未闭合','当前不可判定','下一步','回退点','四锚已读']))"` → `True`；Homura 事务 id 在案 | 未闭合（无证据） |

---

## 二、逐点闭合信号（N1–N18）

| 点 | 闭合信号（可机判一句） | 承判据 | 当前三值 |
|---|---|---|---|
| N1 | `README.md` `^## `=10 且 **`DIRS_N1` 16 目录全存在**（`spec.md §八` 逐名） | C8（前置）, C1（前置）, C2（前置） | 未闭合（未开始） |
| N2 | `scripts/preflight_env.py --json` rc=0 且 5 布尔真（含 `d_free_gb≥144`）+ `pagefile_raw` + 留痕文档存在 | C1 | 未闭合（未开始） |
| N3 | `/system_stats` 200；`cmdline`（argv 数组）逐 token 含 `--disable-auto-launch` / `["--reserve-vram","1"]` / 6 目录参数；`browser_spawned_by_engine==false`；`comfyui_version` 非空 | C1 | 未闭合（未开始） |
| N4 | MANIFEST 条数 42、字节 25861543697、42 条含 sha256/domain；`N4_src_before.json` 与复制后源遍历 42 条 `bytes+mtime_ns` 相等 | C2 | 未闭合（未开始） |
| N5 | DOWNLOADS 全部条目字节一致 + sha256 64 位 + source_url/license 非空 + schema 正确 | C2 | 未闭合（未开始） |
| N6 | `import adapters.core` ok + 自测全过 + `--json` 27 键集合相等 + `COMPLIANCE_BANNER` 含两展示串 | C3（直接）, C9（前置） | 未闭合（未开始） |
| N7 | 通用 flags ≥19 注册 + 非法枚举 rc=2 + dry-run 假 client 调用 0 | C3, C4 | 未闭合（未开始） |
| N8 | 并发第二 job `queued` + deadline rc=5 保留 task_id + 四子命令通 + job.json 含 `task_id`/`schema` | C5 | 未闭合（未开始） |
| N9 | 4 引擎模板齐 + 27 键集合相等 + 5 类非法组合 rc=2 | C3, C4, C10（直接）, C7/C6（前置） | 未闭合（未开始） |
| N10 | 三档 dry-run 可渲染 + 27 键 + `768p`→1344×768 + 面积超限/冲突/capability rc=2 | C3, C4, C10（直接）, C7/C6（前置） | 未闭合（未开始） |
| N11 | 三档 dry-run 可渲染 + 27 键 + bf16/tiled off/时长越界/三子命令 rc=2 | C3, C4, C10（直接）, C7/C6（前置） | 未闭合（未开始） |
| N12 | `unittest discover -s tests -v` 通过、≥30 例、8 组齐（C 组 27 键集合相等断言） | C4, C5, C6, C10（直接）, C7（前置） | 未闭合（未开始） |
| N13 | `check_readme_examples.py` rc=0 + 8 docs + `docs/compliance.json` 齐 + `check_compliance.py --json` rc=0 + README §6 写明 rc=5 两义 | C8, C9（直接） | 未闭合（未开始） |
| N14 | sdxl_illustrious 1024² 产物非 0 字节 + sha256 一致 + 尺寸 1024² + ≤300s + fast upscale 2048² | C7 | 未闭合（未开始） |
| N15 | H3 balanced 产物 ffprobe `nb_frames=124` / `24/1` / 有音轨 + ≤300s + fast upscale 存音轨 | C7 | 未闭合（未开始） |
| N16 | Music3 balanced 产物 ffprobe `duration∈(5,31]` / `sample_rate≥32000` / `channels=2` + ≤300s | C7 | 未闭合（未开始） |
| N17 | `reconcile_smoke.py --json` 全绿 + 04 文档四段齐 | C7, C8（直接）, G2（前置） | 未闭合（未开始） |
| N18 | `current-note.md` 七字段齐（更新 T-M0 骨架）+ Homura 事务在案 | G2 | 未闭合（未开始） |

---

## 三、硬闸门

| 闸门 | 内容 | 判据 / 形态 |
|---|---|---|
| **G-1 `[V]` 人类节点（N2）** | 系统改动（页面文件 D 盘 32–64GB + 重启）前必须人类裁决 | `question` 选择题（批准 / 拒绝 / 暂停）+ 附 `preflight_env` 原值输出与预算表（H14）；**末问固定「还有没有需要补充？」** |
| **G-1b `[V]` 人类节点（N3 F-1 / N3 F-2）** | **R1 S-8 补；2026-12-15 人类 [V] 后收窄**：仍开者 = **F-1**（N3 attention 参数 / T-8）与 **F-2**（N3 的 H3 GGUF TE loader 选型 / T-3）→ **待人类再裁（已提请解释）**，进入前各走 `question`（可与 N2 `[V]` 合并，**不得省略**）。**F-3（`sdxl_vae`）= 已裁「不装」→ 本闸门关闭** | 选择题 2–4 项 + 证据；`note.md §七` F-1/F-2 标 `[V·待再裁]`、F-3 标「已裁：不装」 |
| **G-2 `[V]` 人类节点（交付前）** | C1–C10 全绿后最终批准 | 附 `reconcile.json` + `docs/04_smoke_evidence.md` + 待核清单；**GN-004 无 HARD 才可提呈**；并请人类一并裁定 **S-9（`_template` 缺失）**。**本轮状态（2026-12-15）**：**人类 [V] = 批准（四锚草案获批；「点名 Homura 固定后进入执行」）**；附裁 **U-8 = B**（D2 §七 充分、模板缺失不阻断）、**U-10 = 确认 4070**、**F-3 = 不装**、**F-1/F-2 待再裁**（已提请解释）→ **待 Homura 固定**（G-4） |
| **G-3 GN-004 独立观察（四锚草案）** | P-0 之后强制工序：先自检（D3 四步）→ 提交 GN-004 → 迭代至**无 HARD**；**R1（3 HARD）→ R2（3 HARD）→ R3（0 HARD）已返回** | 有 HARD → 修正后**完整重审**；GN-004 反馈是输入、不发放「通过」；**不得向人类询问「要不要先 GN-004」** |
| **G-4 Homura 固定** | 人类 [V] 之后点名 Homura 固定 `.eureka/specs/media-modules/` → `.eureka/.anchors/specs/media-modules/` | 固定完成前**不得进入执行**；规划执行者不得代写 `.anchors` |
| **G-5 通道闸门** | 通道 A 全绿（N12）→ 才准进通道 B（N14–16）；通道 B 全绿（N17）→ 才准提呈人类活测 | 任一通道未全绿即提呈人类 = 违规（AGENTS §4.13） |
| **G-6 写边界闸门** | 规划期只写 `.eureka/specs/media-modules/` 5 件 + `research/DECISIONS.md`（R1 H-3 授权新增，其余 research 只读）；执行期只写本仓；不写仓外、不动 Aki | 写边界越界 → 「计划落盘完成」事件不成立；GN-004 不发起 |
| **G-7 资源门** | 每点 spawn 前 `avail≥6144MB`（目标 8192）、`d_free_gb≥144`（建仓期）/ `≥30`（运行期；177.1−131.7=45.4≥30，见 `topology.md §八 H14`）、GPU 锁空闲 | `preflight_env.py --json`；不满足 → 停手上报 |
| **G-8 双落点闸门** | 每点结论既落主产物，又落第二落点 `out/evidence/N<k>_*` | 缺任一 → 该点不得标 `已闭合` |
| **G-9 证据 schema 闸门**（R1 S-4） | 证据/台账文件须带 `schema` 标识且必含键齐（`spec.md §6.11` 冻结表） | 缺 `schema` 或缺必含键 → 该证据不得作判据证据 |

---

## 四、对照物清单（缺任一 = 组织不可评定，GN-004 直接阻断）

| # | 对照物 | 路径 | 状态 |
|---|---|---|---|
| 1 | 调研笔记 15 件（A–J 含 `G_music_m3_quant_tiers.md` / LEDGER / V1 / V2 / **R1_gn004_review**） | `.eureka/specs/media-modules/research/` | 在场（只读） |
| 2 | X4 规范：`SKILL.md` | `.eureka/skills/X4-kongming-spec-forge/SKILL.md` | 在场 |
| 3 | X4 深页：`四锚规范.md` / `拆点与拓扑.md` / `自检视图.md`（+`生命周期与装配.md` / `装配登记.md`） | `.eureka/skills/X4-kongming-spec-forge/references/` | 在场 |
| 4 | 本任务四锚 + note（5 件） | `.eureka/specs/media-modules/{spec,topology,tasks,checklist,note}.md` | 在场（**draft-2**） |
| 5 | 活性 rules（0–8） | `.eureka/rules/rules-*.md` | 在场 |
| 6 | 形态对照（仓外只读）：宣传模块 `README.md` / `adapters/*` / `docs/00_*` | `D:\eureka_agent\宣传模块\`（只读参考，不进本仓） | 仓外，只读 |
| 7 | **缺失对照物**：`.eureka/specs/_template/`（模板目录） | 本仓不存在 | **记为缺口；人类 [V] 已裁 = B（2026-12-15）**：认定 D2 §七 必备字段充分、`_template` 缺失**不阻断**（不补建模板；本四锚即按 D2 §七 落盘）。GN-004 R1 §五 四条理由在案（有模板才禁跳过 / 字段 8 项逐项在案 / G3 14 项对照物不含 `_template` / 缺口已显式登记）。→ `note.md §五 U-8` 已记「已裁：B」 |
| 8 | **人类冻结决策清单**（R1 H-3 新增） | `.eureka/specs/media-modules/research/DECISIONS.md` | 在场（D-1…D-12 + **D-6a**（2026-12-15 人类确认 4070 订正）共 **13 条 `### D-`**；标「主线程转述件」；4080 原文保留 + `[疑笔误]` 标注） |
| 9 | 逐点委派就绪 brief（R1 S-14 新增；**R2 S2-6 补齐 18/18**） | `tasks.md §4.3`（18 份：N1–N18） | 在场 |

**复算命令（对照物在场性）**：
`python -c "import os;R='.eureka/specs/media-modules/research/';D=os.path.exists(R+'DECISIONS.md');T=open(R+'DECISIONS.md',encoding='utf-8').read();t=open('.eureka/specs/media-modules/tasks.md',encoding='utf-8').read();B=t.split('### 4.3')[1].split('\n---')[0];print(D, sum(1 for l in T.splitlines() if l.startswith('### D-'))==13, len([f for f in os.listdir(R) if f.endswith('.md')])>=18, all(os.path.exists('.eureka/specs/media-modules/'+f) for f in ['spec.md','topology.md','tasks.md','checklist.md','note.md']), os.path.isdir('.eureka/specs/_template'), sum(1 for l in B.splitlines() if l.startswith('| **N'))==18)"` → 期望 **`True True True True False True`**（**末二项固定期望，R3 后按人类裁 U-8 = B 定死**：`_template` isdir = `False` 是**已裁的落盘口径**（不补建模板），不再作条件期望；`### D-` = 13 = D-1..D-12 + D-6a；research md ≥ 18 件（含 R3）；5 件四锚在场；brief 18 份）

---

## 五、待核清单（open；每条带 owner 与升格条件）

| ID | 待核项 | 出处 | owner | 升格 / 影响 |
|---|---|---|---|---|
| **T-1** | 存量 SDXL checkpoint（`illustriousXL20_v20` / `waiIllustriousSDXL_v150` / `realvisxlV50_v50LightningBakedvae`）与 10 组 LoRA 的**商用许可原文** | D §4.2；H §11 | 人类 / 主线程 | 不可商用 → 禁用对应引擎档（重开条件 5，`[V]`） |
| **T-2** | H3 `--te-quant int8` 的 TE 文件名 / 体积（F 只列 `nvfp4_awq` 14.61 / `Q2_K_M` 12.20GiB / `DHQ` 12.65 / `Q4_K_M` 13.58 / `int4` 13.93） | F §2.5 | G-B0（N5） | 未定名 → 该枚举值 rc=2 或待核后补 |
| **T-3** | H3 专用 GGUF TE loader 节点名（stock `CLIPLoaderGGUF` 对 Qwen3-VL/H3 mmproj 合并有缺陷） | F §6.2 | G-B0（N3/N5） | 节点选型 = 分叉 F-2（见 note） |
| **T-4** | **12GB 实测项（4070 无公开实测）**：H3 `safe/balanced` 5s 真实耗时与内存峰；Music3 60s/120s；Z-Image int8 8 步；SeedVR2 3B（图/视频）；FlashVSR 124f 2x；SDXL hires 1.5×/2× | F §4.1（全 `[推断]`）· G §4.1 · H §0 · I §2.1 · J §3 | G-B4（N14–16 冒烟后就地回填） | 超时/换页 → 重开条件 4 |
| **T-5** | ComfyUI portable 实际版本号 + NVIDIA 驱动版本（cu130 需 580 系+ 社区口径） | H §10.1 / H-16 / H-17 | G-B0（N3） | 版本不足 → 重开条件 3 |
| **T-6** | SDXL 系（Illustrious / WAI）是否需外挂 `sdxl_vae`（H-18；RealVis 已 baked VAE；现存两只 VAE 均为 SD1.5 专用，**不可**给 SDXL 用） | H §11.3 | ~~G-B4（N14 观感 + 人类）~~ → **已裁（F-3 = 不装，2026-12-15 人类 [V]）** | **关闭**：**不下载 `sdxl_vae`**、不开放 `--vae`；SDXL 三档用 checkpoint 自带 VAE。素材发灰/发糊须另起追加批 + 新 `[V]`（不得复用本轮裁决） |
| **T-7** | 页面文件当前值（改前原值）+ 是否支持固定大小设置 | 本任务 N2 先读后改 | G-B0（N2） | 改不动 → 重开条件 1 |
| **T-8** | 全局 attention 参数互斥：Z-Image 禁 `--use-sage-attention`（H §3.3）vs FlashVSR/SeedVR2 受益于 sage（I §2.1） | H §3.3 · I §2.1 | 人类 `[V]`（分叉 F-1） | 决定 `comfyui_ctl.py` 启动参数表 |
| **T-9** | 磁盘预算口径差：D-11 记「~123GB」/H3 均衡 28–30GB；F §4.1 套件 31–34GB；**R1+R2 已统一为 131.3–131.7GB（H3 小计 29.3–29.7）+ 建仓期门 144 / 运行期门 30（`topology.md §八 H14`，算式 177.1−131.7=45.4≥30）**；本项仅余「H3 实际下载字节 28–30 vs 29.3–29.7」待 N5 实测核 | D-11 · F §4.1 · `topology.md §八 H14` | G-B0（N2/N5 实测核） | 实测超上界 → 重开条件 2 |
| **T-10** | 既有 10 组 LoRA 的 `domain` 标注（全部按 SDXL 记？`onlyfans makeup XL` 等需按来源核） | H §11.2 · H §6 | G-B0（N4） | 未知域 → 引擎域校验 rc=2 |
| **T-11** | Music3 实际采样率（G §5：实测多 44.1kHz，官方文档写 32kHz `[不确定]`） | G §5 | G-B4（N16） | 契约按「≥32kHz 立体声」留余量；实测填 `docs/04` |

---

## 六、停手条件（任一命中 → 立即停手 / 上报，不叠负载）

1. `avail < 6144MB` 或任一自有进程 RSS > 1GB（AGENTS §4.16-2）；
2. `d_free_gb < 30`（运行期门；写盘会撑爆）或 `< 144` 在建仓期（N5 前；见 `topology.md §八 H14`）；
3. 单次冒烟 elapsed > 300s（硬断言）→ 中断 + 归因（rc / VRAM / 换页）；
4. 出现换页征（Committed 逼近 limit / ComfyUI `Reconnecting` / 系统呆滞）→ 停手降档（H §4.2）；
5. GPU 锁 stale 且 `pid` 不存在 → 清锁并记录；`pid` 存在但 job 无进展 > 120s → 停手上报；
6. 同一判据连续 2 个检查点 `当前不可判定` → 升级请示（rules-5 §2.4）；
7. 许可核查发现不可商用 / 合规冲突 → 停用该档并请示 `[V]`；
8. 任何越界写（仓外 / Aki / `.eureka/rules`）念头 → 停手改走 `[V]` 或放弃。

---

## 七、重开条件（证据面口径）

1. 任一判据的证据复算命令**不可复算**（脚本缺失 / 依赖未装）→ 补脚本后复算，不得以「看过了」代替；
2. `topology.md §九` 任一重开条件命中 → 回重排拓扑并重开本 checklist 的逐点信号；
3. 判据条文变更（`X4` 判据正本 SP-01..SP-09 变化）→ 重跑自检（D3 四步）并**完整重审**；
4. 对照物缺失新增（模板目录以外的新缺件）→ 记缺口并阻断 GN-004；
5. C1–C10 任一被降级为 `当前不可判定` 连续 2 检查点 → 升级请示。

---

## 八、必备字段块（本面）

| 字段 | 内容 |
|---|---|
| **三值状态** | §一 每条判据 / §二 每点，全 `未闭合（无证据 / 未开始）` |
| **三段交接** | §〇 |
| **证据落点** | §一「证据落点」列 + §二 第二落点约定（`out/evidence/N<k>_*`） |
| **失败回退点** | 正本 `topology.md §二` 回退列 + `tasks.md §二` |
| **假设清单** | 正本 `topology.md §八`（H1–H14）；本面不复制 |
| **重开条件** | §七 + 正本 `topology.md §九` |
| **对照物清单** | §四 |
| **G2** | §一 G2 行 + §二 N18 行（写者 = 主线程；未过 G2 不得宣称全局闭合） |

---

## 九、变更区（append-only）

| # | 日期 | 变更 | 依据 |
|---|---|---|---|
| 1 | 2026-12-15 | draft-1 初版：C1–C10 + G2 证据映射 / 18 点闭合信号 / 8 硬闸门 / 对照物 7 条 / 待核 11 条 / 停手 8 条 | spec / topology / tasks draft-1 |
| 2 | 2026-12-15 | **draft-2（GN-004 R1 修正）**：**H-2** C3 复算命令改「27 键集合相等 + len(E)==27 + 三模块各跑 + 失败 stdout 空」；**H-3** 对照物增 #8 `research/DECISIONS.md`（+在场性复算命令）+ #9 briefs；SOFT：S-1（G-7/S-1 门 145、停手 2 改 145、T-9 改口径）、S-4（C1/C2/C5 schema + 必含键断言；C2 补 `N4_src_before.json` 源未变比对）、S-6（源未变命令）、S-7（C9 改 13 项结构化断言 + `check_compliance.py`）、S-5（N1 16 目录）、S-10（C1 逐 token + `browser_spawned_by_engine`）、S-11（G2 行注明 T-M0 创建）、S-8（新 G-1b [V] F-1/F-2/F-3）、S-14（对照物 #9 briefs）、新 G-9 schema 闸门、§〇 三段交接同步 | `research/R1_gn004_review.md` H-2 / H-3 / S-1,S-4,S-5,S-6,S-7,S-8,S-10,S-11,S-14 |
| 3（补记） | 2026-12-15 | **draft-3（GN-004 R2 修正；R3 S3-1 指出的漏行，本轮补记，append-only）**：**P2-3** C3 拆五子句 C3a–C3e + `--quiet` 断言（`checklist C3` 命令加 quiet 单行/无 JSON 断言）；**P2-2** G-7 门改 建仓期 144 / 运行期 30、停手 2 改 `< 30` / `< 144`、N2 行 144、T-9 口径 131.3–131.7；SOFT：S2-3（C2 sha256 全量复算）、S2-4（C9 `T-1` 改正则可否证）、S2-1（硬闸门计数 10）、S2-13（`_template` 期望）；同轮 spec/topology/tasks/note 变更见各文件变更区 | `research/R2_gn004_review.md` P2-2 / P2-3 + S2-1,S2-3,S2-4,S2-13 |
| 4 | 2026-12-15 | **draft-4（人类 [V] 裁决落盘）**：G-2 行记「**人类 [V] = 批准（2026-12-15）；待 Homura 固定**」（附裁 U-8=B / U-10=确认 4070 / F-3=不装 / F-1·F-2 待再裁）；G-1b 收窄为**只开 F-1、F-2**（F-3 已裁「不装」→ 闸门关闭）；G-3 记 R3 = 0 HARD；§四-7 记「**已裁：B**（D2 §七 充分、模板缺失不阻断）」；§四 复算命令末端改**固定期望** `False`（+ `### D-` = 13、research md ≥ 18）；T-6 **关闭**（不下载 sdxl_vae）；文首三值加 [V] 记录；§〇 交接状态同步 | 人类 [V] 2026-12-15（四锚获批 + F-3=不装 + U-8=B + U-10=确认 4070） |
