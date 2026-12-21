import io
src = io.open(r"d:\eureka_agent\test_reports\f13_b4_case18_ask.py", encoding="utf-8").read()
lines = src.splitlines(keepends=True)
out = []
inserted = False
for ln in lines:
    if (not inserted) and "excluded_alternatives" in ln:
        out.append('        f"contract 填 {{\\"semver\\": \\"1.0.0->1.0.1\\", \\"impact\\": \\"f24 B02-V02 EC-7 请示链路探针（contract 型信封必填）\\"}}，" \n')
        inserted = True
    out.append(ln)
assert inserted
src = "".join(out)
src = src.replace('from test_reports.f13_b3_lib import inject, locate_target_session, wait_done  # noqa: E402',
                  'from test_reports.f24.close_gap._v02_adapter import install as _install; _install()  # noqa: E402\nfrom test_reports.f13_b3_lib import inject, locate_target_session, wait_done  # noqa: E402')
io.open(r"d:\eureka_agent\test_reports\f24\close_gap\b02_v02_case18_adapted.py", "w", encoding="utf-8").write(src)
print("ok")
