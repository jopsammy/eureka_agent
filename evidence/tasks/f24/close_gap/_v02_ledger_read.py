import io, json
sub = "f13b4-c18-ask-1182076"
for f in [r"D:\eureka_agent\test_reports\instances\dev-11\submission_events.jsonl", r"D:\eureka_agent\test_reports\instances\dev-11\events.jsonl"]:
    print("=====", f)
    for line in io.open(f, encoding="utf-8"):
        if sub in line:
            d = json.loads(line)
            print(json.dumps(d, ensure_ascii=False)[:600])
