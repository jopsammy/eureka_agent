import hashlib
import json
import os
import re

BASE = r"D:\eureka_agent\test_reports\kongming_homura_anchor_20261107"
X4 = [
    r"D:\eureka_agent\.eureka\skills\X4-kongming-spec-forge",
    r"D:\eureka_agent\.opencode\skills\X4-kongming-spec-forge",
    r"D:\opencode与deepseek原生输出测试\.opencode\skills\X4-kongming-spec-forge",
]
G3 = [
    r"D:\eureka_agent\.eureka\skills\G3-gn004-eurekaspec-review\SKILL.md",
    r"D:\eureka_agent\.opencode\skills\G3-gn004-eurekaspec-review\SKILL.md",
    r"D:\opencode与deepseek原生输出测试\.opencode\skills\G3-gn004-eurekaspec-review\SKILL.md",
]
RULES_1 = [
    r"D:\eureka_agent\.eureka\rules\rules-1.md",
    r"D:\eureka_agent\.opencode\rules\rules-1.md",
    r"D:\opencode与deepseek原生输出测试\.opencode\rules\rules-1.md",
    r"D:\机械化内存整理\.opencode\rules\rules-1.md",
]
ROOTS = [
    r"D:\eureka_agent\.eureka",
    r"D:\eureka_agent\.opencode",
    r"D:\机械化内存整理\.opencode",
    r"D:\opencode与deepseek原生输出测试\.opencode",
]


def read(path):
    with open(path, encoding="utf-8", errors="ignore") as fh:
        return fh.read()


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def main():
    result = {"x4": [], "g3": [], "rules": {}, "old_active": {}, "anchor_paths": {}, "dirs": {}}
    for root in X4:
        for base, _dirs, files in os.walk(root):
            for name in files:
                path = os.path.join(base, name)
                text = read(path)
                result["x4"].append(
                    {
                        "path": os.path.relpath(path, root),
                        "sha256": sha(path),
                        "t1": text.count("T1"),
                        "homura": text.count("Homura"),
                        "gn004": text.count("GN-004"),
                    }
                )
    for path in G3:
        text = read(path)
        result["g3"].append(
            {
                "file": path,
                "sha256": sha(path),
                "old_selfcheck_ref": text.count("T1自检视图"),
                "new_selfcheck_ref": text.count("GN-004 审查前自检视图"),
            }
        )
    for path in RULES_1:
        text = read(path)
        result["rules"][path] = {
            "t1": text.count("T1"),
            "draft": text.count(".eureka/specs"),
            "fixed": text.count(".eureka/.anchors/specs"),
            "homura": text.count("Homura"),
        }
    old_pattern = re.compile(r"(?<!X4-)kongming-spec-forge|(?<!G3-)gn004-eurekaspec-review")
    for root in ROOTS:
        hits = []
        for base, _dirs, files in os.walk(root):
            if any(part in base for part in (".git", "node_modules")):
                continue
            for name in files:
                if not name.endswith((".md", ".json", ".jsonc")):
                    continue
                path = os.path.join(base, name)
                text = read(path)
                for match in old_pattern.finditer(text):
                    hits.append((os.path.relpath(path, root), match.group(0)))
        result["old_active"][root] = hits
    for root in ROOTS:
        found = []
        for base, _dirs, files in os.walk(root):
            if any(part in base for part in (".git", "node_modules", "archive", "documents")):
                continue
            for name in files:
                if not name.endswith((".md", ".json", ".jsonc")):
                    continue
                path = os.path.join(base, name)
                text = read(path)
                if ".eureka/specs" in text or ".eureka/.anchors/specs" in text:
                    found.append(
                        {
                            "file": os.path.relpath(path, root),
                            "draft": text.count(".eureka/specs"),
                            "fixed": text.count(".eureka/.anchors/specs"),
                        }
                    )
        result["anchor_paths"][root] = found
    result["dirs"] = {
        "machine_x4": os.path.exists(r"D:\机械化内存整理\.opencode\skills\X4-kongming-spec-forge"),
        "native_old_k": os.path.exists(r"D:\opencode与deepseek原生输出测试\.opencode\skills\kongming-spec-forge"),
        "native_old_g": os.path.exists(r"D:\opencode与deepseek原生输出测试\.opencode\skills\gn004-eurekaspec-review"),
    }
    with open(os.path.join(BASE, "static_audit.json"), "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    print(os.path.join(BASE, "static_audit.json"))


if __name__ == "__main__":
    main()
