# -*- coding: utf-8 -*-
import py_compile

p = r"D:\eureka_agent\test_reports\r17\_harness\stop_pilot_r17.py"
s = open(p, encoding="utf-8").read()
old = '''        if args.mode == "child-stop":
            _tgt = rec.get("child_stop_target")
            _tgt_k = None
            for _ in range(50):  # \u6709\u754c ~10s \u6620\u5c04\u6ede\u540e\u91cd\u8bd5\uff0c\u975e\u65e0\u754c\u7b49\u5f85
                try:
                    _tgt_k = L.kernel_ids_for([_tgt]).get(_tgt) if _tgt else None
                except Exception:  # noqa: BLE001
                    _tgt_k = None
                if _tgt_k:
                    break
                await asyncio.sleep(0.2)
            rec["child_stop_target_kernel"] = _tgt_k
            term_k = _tgt_k or root_k
            rec["terminal_kernel_scope"] = "child" if _tgt_k else "child_unresolved->root_fallback"
        else:
            term_k = root_k
            rec["terminal_kernel_scope"] = "root"'''
assert old in s, "block not found"
new = '''        # AB-CONTROL: intentionally UNFIXED (child branch reverted to ROOT terminal) to prove RED.
        rec["child_stop_target_kernel"] = None
        term_k = root_k
        rec["terminal_kernel_scope"] = "root"'''
out = s.replace(old, new)
q = r"D:\eureka_agent\test_reports\r18\_ab\stop_pilot_unfixed_r18.py"
open(q, "w", encoding="utf-8").write(out)
py_compile.compile(q, doraise=True)
print("wrote+compiled", q)
