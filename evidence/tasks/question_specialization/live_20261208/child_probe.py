import sys, os, json
SESS_DIR = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\session"
sys.path.insert(0, SESS_DIR)
os.chdir(SESS_DIR)
out = {"probe": "read-only import of deployed execution._turn_system_and_tools / _strip_question_for_child"}
try:
    import execution as ex
    names = []
    for spec in ex.TOOL_SPECS:
        fn = spec.get("function") or {}
        names.append(fn.get("name"))
    out["TOOL_SPECS_has_question"] = ("question" in names)
    out["TOOL_SPECS_len"] = len(names)

    class FakeSess:
        pass

    def mk(parent_id, metadata):
        s = FakeSess()
        s.parent_id = parent_id
        s.metadata = metadata
        s.agent = "eureka"
        return s

    root = mk("", {})
    child = mk("ses_some_parent", {"task_depth": 1})
    child2 = mk("", {"task_depth": 2})  # metadata-only child

    b = lambda s, c: "SYS"

    st_r, tools_r = ex._turn_system_and_tools(root, None, "请使用工具完成", system_builder=b)
    st_c, tools_c = ex._turn_system_and_tools(child, None, "请使用工具完成", system_builder=b)
    st_c2, tools_c2 = ex._turn_system_and_tools(child2, None, "请使用工具完成", system_builder=b)

    def names_of(tools):
        if tools is None:
            return None
        return [(t.get("function") or {}).get("name") for t in tools]

    rn = names_of(tools_r); cn = names_of(tools_c); c2n = names_of(tools_c2)
    out["root"] = {"question_present": bool(rn and "question" in rn), "n_tools": (len(rn) if rn else None)}
    out["child_parent_id"] = {"question_present": bool(cn and "question" in cn), "n_tools": (len(cn) if cn else None), "is_None": tools_c is None}
    out["child_metadata_depth"] = {"question_present": bool(c2n and "question" in c2n), "n_tools": (len(c2n) if c2n else None), "is_None": tools_c2 is None}
    # also direct helper
    direct = ex._strip_question_for_child(child, ex.TOOL_SPECS)
    dn = names_of(direct)
    out["strip_helper_child_question_present"] = bool(dn and "question" in dn)
    out["verdict"] = {
        "root_keeps_question": out["root"]["question_present"] is True,
        "child_parent_strips": (out["child_parent_id"]["question_present"] is False),
        "child_metadata_strips": (out["child_metadata_depth"]["question_present"] is False),
    }
    out["ok"] = all(out["verdict"].values())
except Exception as e:
    import traceback
    out["error"] = f"{type(e).__name__}: {e}"
    out["trace"] = traceback.format_exc()[-800:]

print(json.dumps(out, ensure_ascii=False, indent=2))
open(r"D:\eureka_agent\test_reports\question_specialization\live_20261208\child_strip_probe.json","w",encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=2))
