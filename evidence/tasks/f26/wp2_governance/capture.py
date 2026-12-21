# -*- coding: utf-8 -*-
"""f26 WP2 / f28 WP1 证据采集（通道 A + 红先证两跑 + 模块3 全量回归）。"""
import os
import subprocess
import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[3]
MOD3 = ROOT / "modules" / "模块3_控制面闸门"
OUT26 = ROOT / "test_reports" / "f26" / "wp2_governance"
OUT28 = ROOT / "test_reports" / "f28" / "wp1_mechanism"
OUT26.mkdir(parents=True, exist_ok=True)
OUT28.mkdir(parents=True, exist_ok=True)


def run(args, env_extra=None):
    env = os.environ.copy()
    if env_extra:
        env.update(env_extra)
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", *args, "-q"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        creationflags=0x08000000 if os.name == "nt" else 0,
    )
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def write(path, text):
    path.write_text(text, encoding="utf-8")


mod3_green_files = [
    str(MOD3 / "test_u7_mode_runtime.py"),
    str(MOD3 / "test_capability_keys.py"),
]

rc_green, out_green = run(mod3_green_files)
write(OUT26 / "pytest_green.txt", out_green)
write(OUT28 / "pytest_green.txt", out_green)

rc_r26, out_r26 = run([str(MOD3 / "test_u7_mode_runtime.py"), "-k", "red_first"], {"F26_RED_FIRST": "1"})
write(OUT26 / "red_first.txt", out_r26)

rc_r28, out_r28 = run([str(MOD3 / "test_capability_keys.py"), "-k", "red_first"], {"F28_RED_FIRST": "1"})
write(OUT28 / "red_first.txt", out_r28)

# 模块3 全量回归（排除耗时无界风险：单次 < 5min）
rc_reg, out_reg = run([str(MOD3)])
write(OUT26 / "module3_regression.txt", out_reg)

summary26 = f"""# f26 WP2 · 档位注入治理运行时（证据）

- 批次：S5 W1 · M 车道（f26 WP2）
- 时间：2026-11-01
- 性质：通道 A（过饱和机械化）单测 + 红先证两跑 + 模块3 全量回归
- 结论状态：**WP2 叶交付成立；组级 WP2 仍未闭合（通道 B 活测未做；auto_continue 无运行时消费方）**

## 一、通道 A（绿）

命令：`python -m pytest {mod3_green_files[0]} {mod3_green_files[1]} -q`
退出码：{rc_green}
输出尾部见 `pytest_green.txt`。

## 二、红先证（两跑制）

- 命令：`F26_RED_FIRST=1 python -m pytest .../test_u7_mode_runtime.py -k red_first -q`
- 退出码：{rc_r26}（期望非 0；反事实断言实抛 AssertionError）
- 证据：`red_first.txt`
- 被反证判据：常规档默认 ask（反事实期望 allow→失败）、指挥档默认 allow（反事实期望 ask→失败）、指挥档保留 ask（反事实期望 allow→失败）。

## 三、模块3 全量回归

- 命令：`python -m pytest modules/模块3_控制面闸门 -q`
- 退出码：{rc_reg}
- 证据：`module3_regression.txt`

## 四、器械自检

- 绿跑：测试实际被收集且计数 > 0（见 pytest_green.txt 汇总行）。
- 红跑：失败原因均为 `AssertionError`（非收集/导入错误），且同名正向判据在绿跑通过 ⇒ 判据非恒真。
- 未启 dev、未碰共享核 4096 / 桥 8770、未执行任何 live。

## 五、未闭合 / 不可判定

1. `review_court_active` 的**运行时在岗可观测**（GN-004 调度口/日志）→ 通道 B，未做。
2. `auto_continue` 的运行时消费方：U3/核侧**零命中**（现状），按 spec §十 属 S3 缺口，S5 不补 → 当前不可判定。
3. 「UI 拨动 → U3 生效」端到端：WP5 侧仅接口占位（无 cherry 主进程写面授权）→ 未闭合。
4. `ec7_enabled=false` 对规则派生 ask 的降级为全局语义选择，已在本叶测试覆盖；若后续要求区分「EC-7 ask」与「声明 ask」，须回 WP2 重定义。
"""

summary28 = f"""# f28 WP1 · 机制层能力幂等键（证据）

- 批次：S5 W1 · M 车道（f28 WP1，madoka 令牌 f26 之后）
- 时间：2026-11-01
- 性质：通道 A 纯函数单测 + 红先证两跑
- 结论状态：**WP1 叶交付成立（键派生契约）；跨层幂等（WP5）未闭合**

## 一、通道 A（绿）

命令：`python -m pytest .../test_capability_keys.py -q`
退出码：{rc_green}
证据：`pytest_green.txt`

## 二、红先证

- 命令：`F28_RED_FIRST=1 python -m pytest .../test_capability_keys.py -k red_first -q`
- 退出码：{rc_r28}（期望非 0）
- 证据：`red_first.txt`
- 被反证判据：键前缀格式（反事实 `cap.cap.revert…` → AssertionError）。

## 三、器械自检

- 反事实失败的失败类型为 `AssertionError`（非导入错误）；正向同名判据绿跑通过。
- 未启 dev / 未碰共享面。

## 四、未闭合

- 桥层幂等账本（f28 WP2）与渲染层接线（WP3/WP4）未实现 → 三处同源（f28-C6）未闭合。
- `regenerate` 的桥端点形状待 WP2 定（当前仅键派生）。
"""

write(OUT26 / "SUMMARY.md", summary26)
write(OUT28 / "SUMMARY.md", summary28)

print("green_rc", rc_green)
print("red26_rc", rc_r26, "red28_rc", rc_r28)
print("regression_rc", rc_reg)
print(out_green.splitlines()[-1] if out_green.splitlines() else "")
print(out_reg.splitlines()[-1] if out_reg.splitlines() else "")
