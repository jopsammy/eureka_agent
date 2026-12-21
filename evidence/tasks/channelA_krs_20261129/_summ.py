import json, pathlib
p = pathlib.Path(r"test_reports\channelA_krs_20261129\run1c_core")
print("STDOUT:", (p/"01_python/stdout.log").read_text(encoding="utf-8",errors="replace").strip())
r = json.loads((p/"01_python/resources.json").read_text(encoding="utf-8"))
print("avail_min_mb:", r["avail_mb_min"], "| child_rss_max_mb:", r["child_rss_mb_max"], "| blocked:", r["blocked_reason"])
o = json.loads((p/"01_python/orphans.json").read_text(encoding="utf-8"))
print("orphans:", o["orphans"], "| kill_method:", o["kill_method"])
s = json.loads((p/"summary.json").read_text(encoding="utf-8"))
print("summary counts:", s["counts"], "| exit:", s["exit_code"], "| wall:", s["cases"][0]["wall_actual"])
