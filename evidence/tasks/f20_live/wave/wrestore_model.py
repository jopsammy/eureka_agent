# -*- coding: utf-8 -*-
"""restore kernel model default (Cherry-deepseek/deepseek-flash) — F20 E3 写面最小增量。

背景：opencode.json 于 16:32 被并行支线（F19/madoka 编译）重写后 agent.model 与顶层
model 字段全空 → 核对无模型配置的回合回落 kimi-code-plan-cn/k3-256k（周配额耗尽 →
主回合/子会话全部空回复）。本动作 = 恢复工程基线（deepseek-flash），非新增配置。
"""
import json, os, shutil, time

P = os.path.expanduser("~/.config/opencode/opencode.json")
BAK = P + f".bak_f20wave_{time.strftime('%H%M%S')}"

cfg = json.load(open(P, encoding="utf-8"))
before = {"top_model": cfg.get("model"), "eureka_model": (cfg.get("agent") or {}).get("eureka", {}).get("model")}

shutil.copyfile(P, BAK)
cfg["model"] = "Cherry-deepseek/deepseek-flash"
ag = cfg.setdefault("agent", {})
ag.setdefault("eureka", {})["model"] = "Cherry-deepseek/deepseek-flash"
with open(P, "w", encoding="utf-8") as f:
    json.dump(cfg, f, ensure_ascii=False, indent=2)
print("before:", before)
print("backup:", BAK)
print("after: top=", cfg["model"], "eureka=", cfg["agent"]["eureka"]["model"])
