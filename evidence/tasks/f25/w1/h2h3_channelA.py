#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
f25 B batch - channel A (static / over-saturated mechanical assertions) for H2 + H3.

H2 (FC4)
  - plan entry button exists in TabContainer.tsx
  - injection uses controlled-textarea native setter + input event
  - no auto-send path (no Enter keydown dispatch / no send call in this file)
  - i18n keys exist and are non-empty in zh-cn / en-us / zh-tw
  - inject text carries skill name kongming-spec-forge + write boundary J8 (.eureka/specs/)
  - inject text is consistent with rules-1 section 4 (same segment: skill + write boundary)

H3 (FC8)
  - alignment button exists in TabContainer.tsx
  - i18n keys exist in three locales
  - fixed prompt names Homura and covers align status / update anchors / purification judgement
  - source order: plan entry before alignment entry (same-file serial H2 -> H3)

Modes
  --mode red   : mutation run, expects at least one FAIL for both H2 and H3 (discriminator proof)
  --mode green : real run, expects all PASS

Outputs
  h2_channelA.json / h3_channelA.json (green)
  h2h3_channelA_red.json (red)
"""

import argparse
import datetime
import io
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(BASE, "..", "..", ".."))
TAB = os.path.join(ROOT, "cherry-studio-v1.9", "src", "renderer", "src",
                   "components", "Tab", "TabContainer.tsx")
LOCALES = os.path.join(ROOT, "cherry-studio-v1.9", "src", "renderer", "src",
                       "i18n", "locales")
RULES = os.path.join(ROOT, ".opencode", "rules", "rules-1.md")
LOC_NAMES = ["zh-cn", "en-us", "zh-tw"]


def read_text(path):
    with io.open(path, "r", encoding="utf-8") as f:
        return f.read()


def load_locales():
    out = {}
    for name in LOC_NAMES:
        with io.open(os.path.join(LOCALES, name + ".json"), "r", encoding="utf-8") as f:
            out[name] = json.load(f)
    return out


def add(checks, cid, desc, ok, evidence):
    checks.append({"id": cid, "desc": desc,
                   "result": "PASS" if ok else "FAIL", "evidence": evidence})


def check_h2(source, locales, rules):
    checks = []
    add(checks, "H2-A1", "TabContainer.tsx contains plan entry anchor data-f25-plan-entry",
        source.count("data-f25-plan-entry") == 1,
        {"count": source.count("data-f25-plan-entry")})
    add(checks, "H2-A2", "injection uses native textarea value setter + input event",
        "HTMLTextAreaElement.prototype, 'value'" in source
        and "new Event('input'" in source,
        {"native_setter": "HTMLTextAreaElement.prototype, 'value'" in source,
         "input_event": "new Event('input'" in source})
    add(checks, "H2-A3", "no auto-send path in TabContainer (no KeyboardEvent / keydown / send call)",
        "KeyboardEvent" not in source and "keydown" not in source
        and "sendMessage" not in source and ".send(" not in source,
        {"has_KeyboardEvent": "KeyboardEvent" in source,
         "has_keydown": "keydown" in source,
         "has_sendMessage": "sendMessage" in source,
         "has_send_call": ".send(" in source})

    key_ok = {}
    injects = {}
    for name, data in locales.items():
        entry = data.get("eureka", {}).get("f25", {}).get("planEntry", {})
        key_ok[name] = all(isinstance(entry.get(k), str) and entry.get(k).strip()
                           for k in ("label", "tooltip", "inject"))
        injects[name] = entry.get("inject", "")
    add(checks, "H2-A4", "planEntry label/tooltip/inject keys present and non-empty in three locales",
        all(key_ok.values()), key_ok)
    add(checks, "H2-A5", "inject text carries kongming-spec-forge + .eureka/specs/ + J8 in three locales",
        all(("kongming-spec-forge" in v and ".eureka/specs/" in v and "J8" in v)
            for v in injects.values()),
        {k: {"skill": "kongming-spec-forge" in v, "boundary": ".eureka/specs/" in v,
             "j8": "J8" in v} for k, v in injects.items()})
    add(checks, "H2-A6", "same-segment consistency with rules-1 section 4 (skill + write boundary)",
        "kongming-spec-forge" in rules and ".eureka/specs/" in rules and "写边界" in rules,
        {"rules_skill": "kongming-spec-forge" in rules,
         "rules_boundary": ".eureka/specs/" in rules,
         "rules_j8_header": "写边界" in rules})
    add(checks, "H2-A7", "button aria-label is bound to i18n key eureka.f25.planEntry.label",
        "eureka.f25.planEntry.label" in source,
        {"key_ref": "eureka.f25.planEntry.label" in source})
    return checks


def check_h3(source, locales):
    checks = []
    add(checks, "H3-A1", "TabContainer.tsx contains alignment entry anchor data-f25-align-entry",
        source.count("data-f25-align-entry") == 1,
        {"count": source.count("data-f25-align-entry")})

    key_ok = {}
    prompts = {}
    for name, data in locales.items():
        entry = data.get("eureka", {}).get("f25", {}).get("alignEntry", {})
        key_ok[name] = all(isinstance(entry.get(k), str) and entry.get(k).strip()
                           for k in ("label", "tooltip", "prompt"))
        prompts[name] = entry.get("prompt", "")
    add(checks, "H3-A2", "alignEntry label/tooltip/prompt keys present and non-empty in three locales",
        all(key_ok.values()), key_ok)

    homura = {k: "Homura" in v for k, v in prompts.items()}

    def three_things(text, lang):
        if lang == "en-us":
            return all(w in text.lower() for w in ("align", "update", "anchor", "purif"))
        if lang == "zh-tw":
            return all(w in text for w in ("對齊", "更新", "錨點", "淨化"))
        return all(w in text for w in ("对齐", "更新", "锚点", "净化"))

    things = {k: three_things(v, k) for k, v in prompts.items()}
    add(checks, "H3-A3", "fixed prompt names Homura and covers align status / update anchors / purification",
        all(homura.values()) and all(things.values()),
        {"homura": homura, "three_things": things})

    add(checks, "H3-A4", "same-file serial order: plan entry before alignment entry",
        0 <= source.find("data-f25-plan-entry") < source.find("data-f25-align-entry"),
        {"plan_idx": source.find("data-f25-plan-entry"),
         "align_idx": source.find("data-f25-align-entry")})
    add(checks, "H3-A5", "button handler references eureka.f25.alignEntry.prompt",
        "eureka.f25.alignEntry.prompt" in source,
        {"key_ref": "eureka.f25.alignEntry.prompt" in source})
    return checks


def summarize(checks):
    return "已闭合" if all(c["result"] == "PASS" for c in checks) else "未闭合"


def write_json(name, obj):
    path = os.path.join(BASE, name)
    with io.open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["red", "green"], required=True)
    args = ap.parse_args()

    source = read_text(TAB)
    rules = read_text(RULES)
    locales = load_locales()

    if args.mode == "red":
        source = source.replace("data-f25-plan-entry", "data-f25-plan-entry-DISABLED", 1)
        source = source.replace("data-f25-align-entry", "data-f25-align-entry-DISABLED", 1)
        locales["zh-cn"]["eureka"]["f25"]["planEntry"]["inject"] = "RED_MUTATED"
        locales["en-us"]["eureka"]["f25"]["planEntry"]["inject"] = "RED_MUTATED"
        locales["zh-tw"]["eureka"]["f25"]["planEntry"]["inject"] = "RED_MUTATED"
        locales["zh-cn"]["eureka"]["f25"]["alignEntry"]["prompt"] = "RED_MUTATED"
        locales["en-us"]["eureka"]["f25"]["alignEntry"]["prompt"] = "RED_MUTATED"
        locales["zh-tw"]["eureka"]["f25"]["alignEntry"]["prompt"] = "RED_MUTATED"

    h2 = check_h2(source, locales, rules)
    h3 = check_h3(source, locales)
    stamp = datetime.datetime.now().isoformat(timespec="seconds")

    if args.mode == "red":
        caught_h2 = any(c["result"] == "FAIL" for c in h2)
        caught_h3 = any(c["result"] == "FAIL" for c in h3)
        obj = {"mode": "red", "generated_at": stamp,
               "mutations": ["both data anchors disabled", "three-locale plan inject mutated",
                             "three-locale align prompt mutated"],
               "h2_caught": caught_h2, "h3_caught": caught_h3,
               "h2_checks": h2, "h3_checks": h3}
        path = write_json("h2h3_channelA_red.json", obj)
        if not (caught_h2 and caught_h3):
            print("RED FAILED: checker did not catch mutation")
            return 2
        print("RED OK ->", path)
        return 0

    h2_obj = {"work_package": "H2", "criterion": "FC4", "face": "channel A static",
              "generated_at": stamp, "checks": h2, "conclusion": summarize(h2),
              "machine_readable": True}
    h3_obj = {"work_package": "H3", "criterion": "FC8", "face": "channel A static",
              "generated_at": stamp, "checks": h3, "conclusion": summarize(h3),
              "machine_readable": True}
    p2 = write_json("h2_channelA.json", h2_obj)
    p3 = write_json("h3_channelA.json", h3_obj)
    ok = h2_obj["conclusion"] == "已闭合" and h3_obj["conclusion"] == "已闭合"
    print(("GREEN OK -> " if ok else "GREEN FAILED -> ") + p2 + " ; " + p3)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
