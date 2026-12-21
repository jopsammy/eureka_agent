# -*- coding: utf-8 -*-
import json
from pathlib import Path

path = Path(r"D:\eureka_agent\current-note.md")
text = path.read_text(encoding="utf-8")
lines = text.split("\n")

# This anchor file has no closing frontmatter delimiter; insert before first level-2 section.
first_section = next(i for i, line in enumerate(lines) if line.startswith("## "))

for idx, line in enumerate(lines):
    if line.startswith("status_now: "):
        old_now = json.loads(line[len("status_now: "):])
        new_now = (
            "2026-12-21 15:15 — 【1.0.0-i 已出包：About 页定稿——zh-cn 小字改「愿你的事业在这个智能膨胀的时代永远坦途」，"
            "新增内测小字「该版本为内测版本，没有任何升级功能；后续升级时建议彻底删除后再安装其他版本，避免残留与冲突」"
            "（版本 Tag 下方 BetaNotice，12px/可换行，三语同步）；搜索机制不变，核对锁定新安装/无设置默认搜索方案 free"
            "（UI + 内核，无默认 deepseek 模板，补回归测试）；版本 1.0.0-i。"
            "打包受宿主 commit 内存约束：attempt1/3 的 NSIS `7za -mx=9` 报 `Can't allocate required memory!` exit 8，"
            "attempt2/4 的重复 electron-vite renderer 构建原生内存失败；attempt5 核对复用同源码有效 out 并以一次性 env "
            "`ELECTRON_BUILDER_COMPRESSION_LEVEL=5` 直接 electron-builder 成功（237.31s）。"
            "最终 `dist/Eureka-Agent-1.0.0-i-x64-setup.exe` 846,085,679B / sha256 `804aee46…23c062`（`-mx=5`，较 h +39,541,270B/+4.903%）；"
            "独立复核 PASS（About 4 / 搜索 UI 31 / pytest 86 passed），完整发布未闭合（未安装/未真机首启/未实机 UI）；"
            "F1–F6 与 pre-h 源基线等非阻断见 `release_1_0_0_i/final_verify/REPORT.md`】前序："
            + old_now
        )
        lines[idx] = "status_now: " + json.dumps(new_now, ensure_ascii=False)
    elif line.startswith("status_open: "):
        new_open = (
            "**开放支线仅两项：1) 打包编译（1.0.0-i 已出包：`dist/Eureka-Agent-1.0.0-i-x64-setup.exe` "
            "846,085,679B sha256 `804aee467be532401269a6e2af96bb57b683438979eef1c7b93f8f528923c062`，2026-12-21 14:55；"
            "目标机安装/首启/实机 About 页视觉/搜索默认免费/多开/干净机/签名信任链未验；本轮一次性 `-mx=5` 压缩回退使包体较 h +39.5MB，"
            "需恢复 `-mx=9` 时应在可用 commit 内存充足环境重建；既有 F1–F6 未改待裁决）；"
            "2) 黄金基线 `f24-golden-baseline`（+ `f24-beta-final-freeze` 子线）**。"
            "其余支线已全部闭合（2026-12-19 人类反馈；含人类活测座签/最后装修）；"
            "残余按人类 2026-12-10 / 2026-12-19 口径视作 accepted（逐条指针 = 各冻结区 note + `ANCHORSHISTORY §七-10/§七-11`）。"
            "锚点净化（激进档）已完成：历史断面 → 归档 `34_current-note_history_20261219.md`。"
        )
        lines[idx] = "status_open: " + json.dumps(new_open, ensure_ascii=False)

section = """## 2026-12-21 15:15 · 1.0.0-i 定稿：About 文案与内测提醒、搜索默认免费核对锁定、环境受限打包回退

> **G2**：主线程已同步本文件 status_now/status_open 与本节。人类定稿要求：① About 页小字改为「愿你的事业在这个智能膨胀的时代永远坦途」并新增内测小字「该版本为内测版本，没有任何升级功能；后续升级时建议彻底删除后再安装其他版本，避免残留与冲突」；② 搜索机制不变，新安装/无设置用户默认免费；③ 定稿 1.0.0-i。

- **W1 改动（三叶并行，均先写变更档）**
  - About（叶 `ses_d68b7eec0ffedCgoXIl2rq4g2J`）：`AboutSettings.tsx` 在版本 Tag 下方新增 `BetaNotice` 小字（`data-eureka-about-beta-notice="true"`；12px / `--color-text-3` / 行高 1.5 / margin-top 8px / 可换行）；`zh-cn/zh-tw/en-us` 同步 description 与 `betaNotice`；新增 `AboutSettings.eureka.test.tsx` 4 用例；变更档 `20261221_模块0_关于我们页定稿文案.md`。
  - 搜索默认（叶 `ses_d68b7d4f8ffe3zQR9lrK7SUxLD`）：核对 UI `DEFAULT_SEARCH_FILES_INPUT.searchProvider='free'`、缺失/非法/legacy 回落 free；内核 `DEFAULT_SEARCH_PROVIDER = FREE_SEARCH_PROVIDER`，无配置/无 env（即使有 DeepSeek/Exa/Parallel key）仍 `('free', None)`；无默认 deepseek 模板/种子；未改生产代码，补 UI `{search:{}}` 与内核常量/隔离测试；变更档 `20261221_模块i_搜索默认免费定稿核对.md`。
  - 版本（叶 `ses_d68b7c895ffezG2Y01R4oxXjnx`）：`package.json` 只改 `version` 1.0.0-h→1.0.0-i；变更档 `20261221_模块0_版本号1.0.0-i.md`。
- **W2 打包（叶 `ses_d68b155b9ffe83subzjleAKeoZ`）**：旧 1.0.0-h dist 已归档 `test_reports/release_1_0_0_i/dist_1.0.0-h_archive/`（setup sha 未变）。因宿主 commit 内存吃紧：attempt1/3 `pnpm pack:win:x64` 仅 NSIS `7za -mx=9` 报 `Can't allocate required memory!` exit 8；attempt2 renderer 构建 `0xC0000005`；attempt4 带 env=5 但仍在重复 renderer build 报 `memory allocation of 4951147 bytes failed`（0xC0000409）。attempt5 核对复用同源码 attempt3 renderer + attempt4 main/preload/proxy，直接 `pnpm exec electron-builder --win --x64`（子进程仅 env `ELECTRON_BUILDER_COMPRESSION_LEVEL=5`，不改仓库配置）rc0/237.31s 成功；`-mx=5` 使 setup 较 h +39,541,270B（+4.903%）。preflight 332/0/0。
  - 最终 setup：`D:\\eureka_agent\\cherry-studio-v1.9\\dist\\Eureka-Agent-1.0.0-i-x64-setup.exe` — **846,085,679 B**，mtime `2026-12-21T14:55:51`，sha256 `804aee467be532401269a6e2af96bb57b683438979eef1c7b93f8f528923c062`；PE MZ；FileVersion/ProductVersion `1.0.0-i`；raw `requireAdministrator`；dist 顶层 setup / `builder-debug.yml` / `win-unpacked`（2,311 files / 3,266,845,804 B）；`app.asar` 224,215,855 B sha `8db2a3c5c694efb1f86b028b46099a5df7bb8ab928d806f4d67aa449130c66b9`；package=1.0.0-i；asar `out/main` 与磁盘一致；manifest 组件 1.0.0-i；`builtin_tools` 源/staged/win sha `a0061eb9…cac2f` 含 `DEFAULT_SEARCH_PROVIDER = FREE_SEARCH_PROVIDER`；无 pycache/test_context；seed/TUI/KEEP/openapi/session 与 h 不变。
- **W3 独立复核 `test_reports/release_1_0_0_i/final_verify/REPORT.md`（叶 `ses_d68999413ffeg0HLwgrCArxmAy`）**：PASS（无阻断）。独立复跑 About 4 / 搜索 UI 31 / pytest 86 passed；独立复算 setup 与 asar、扫描 About 三语/`data-eureka-about-beta-notice`、隔离探针 free、核对旧 g/f/h 归档。非阻断 FINDINGS：attempt2 日志仅显 0xC0000005（是否内存失败 UNDECIDABLE）、attempt5 元数据 start/end 标签偏差、`-mx=5` 由 env/源码/size 推断而无直接 argv 日志、out 跨 attempt 复用（已校验时间/源/asar 一致）、FileDescription=package.description 同 h、无 pre-h 源基线（git 非该版本）。未验：安装器实跑、真机首启、实机 UI/多开/搜索、干净机、签名。
- **X6 skill 更新**（叶 `ses_d68996c7affeVarISyHFyNtqos`）：`X6-eureka-packaging-intent/SKILL.md` 新增 I-26 / A40 / §3.1 1.0.0-i / §4.4 第 20 项 / P-54 / changelog，493 行（≤500）；报告 `test_reports/release_1_0_0_i/x6_skill_update/REPORT.md`。
- **残余/待人类**：目标机实装 1.0.0-i 验证 About 页文案与换行视觉、搜索默认免费、首启/多开；如需恢复 `-mx=9` 应在 commit 内存充足时重建；F1–F6 未改；干净机/签名未验。
"""

# Insert before the existing first section.
new_lines = lines[:first_section] + [section, ""] + lines[first_section:]
path.write_text("\n".join(new_lines), encoding="utf-8", newline="\n")
print("updated", path, "lines", len(new_lines))
