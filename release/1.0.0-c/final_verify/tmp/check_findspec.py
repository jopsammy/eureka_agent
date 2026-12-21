import importlib.util, sys, json
out = {"exe": sys.executable, "version": sys.version, "sys_path": sys.path}
for name in ["模块0_核适配层", "模块i_EurekaProkaryon.aep.shard_worker"]:
    try:
        spec = importlib.util.find_spec(name)
        out[name] = {"spec": None if spec is None else {"origin": spec.origin, "loader": type(spec.loader).__name__ if spec.loader else None}}
    except Exception as e:
        out[name] = {"error": repr(e)}
print(json.dumps(out, ensure_ascii=False, indent=2))