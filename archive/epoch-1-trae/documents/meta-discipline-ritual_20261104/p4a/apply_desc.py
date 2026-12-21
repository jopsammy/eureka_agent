import hashlib
import os

BASE = r"D:\eureka_agent\.trae\documents\meta-discipline-ritual_20261104\p4a"
DESC = open(os.path.join(BASE, "new_description.txt"), encoding="utf-8").read().rstrip("\r\n")
PATHS = [
    r"D:\eureka_agent\.opencode\skills\G0-meta-discipline-ritual\SKILL.md",
    r"D:\eureka_agent\.eureka\skills\G0-meta-discipline-ritual\SKILL.md",
    r"D:\机械化内存整理\.opencode\skills\G0-meta-discipline-ritual\SKILL.md",
]


def split_fm(data):
    nl = b"\r\n" if b"\r\n" in data else b"\n"
    rest = data[len(b"---" + nl):]
    sep = nl + b"---" + nl
    i = rest.find(sep)
    assert i >= 0
    return rest[:i], rest[i + len(sep):], nl


pre_full = hashlib.sha256(open(PATHS[0], "rb").read()).hexdigest()
pre_body = hashlib.sha256(split_fm(open(PATHS[0], "rb").read())[1]).hexdigest()
print("pre_full", pre_full)
print("pre_body", pre_body)

for p in PATHS:
    data = open(p, "rb").read()
    fm, body, nl = split_fm(data)
    newfm = ("name: G0-meta-discipline-ritual" + nl.decode() + 'description: "' + DESC + '"').encode("utf-8")
    open(p, "wb").write(b"---" + nl + newfm + nl + b"---" + nl + body)

post = []
for p in PATHS:
    data = open(p, "rb").read()
    fm, body, nl = split_fm(data)
    post.append((p, hashlib.sha256(data).hexdigest(), hashlib.sha256(body).hexdigest(), len(data)))
for x in post:
    print("POST", x[0], "full", x[1], "body", x[2], "bytes", x[3])
print("full_all_equal", len(set(x[1] for x in post)) == 1)
print("body_unchanged", all(x[2] == pre_body for x in post))

data = open(PATHS[0], "rb").read()
fm, body, nl = split_fm(data)
fms = fm.decode("utf-8")
print("fm_name_ok", "name: G0-meta-discipline-ritual" in fms)
print("fm_desc_ok", 'description: "' in fms)
try:
    import yaml
    obj = yaml.safe_load(fms)
    print("yaml_ok", isinstance(obj, dict) and obj.get("name") == "G0-meta-discipline-ritual" and isinstance(obj.get("description"), str) and len(obj["description"]) > 0)
except Exception as e:
    print("yaml_unavailable_or_error", type(e).__name__, str(e)[:120])

for k in ["检查", "排查", "分析", "诊断", "验证", "复核", "结论", "报告", "自己复核", "独立审查", "对抗验证", "盲复算", "日志", "CSV", "数据源", "再查一次", "最终回复"]:
    print("hook", k, "OK" if k in DESC else "MISSING")
