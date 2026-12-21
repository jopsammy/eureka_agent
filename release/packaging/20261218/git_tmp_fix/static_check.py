import re
bp = open(r"D:\eureka_agent\cherry-studio-v1.9\scripts\before-pack.js", encoding="utf-8").read()
checks = {
 "tmp_ensure_line": "runtimeEnsureDir(path.join(gitDir, 'tmp'))" in bp,
 "keep_txt_write": "path.join(gitDir, 'tmp', 'KEEP.txt')" in bp,
 "preflight_copy_bash_regex": bool(re.search(r"copyFileSync\(shExe,\s*bashExe\)", bp)) and "path.join(binDir, 'bash.exe')" in bp,
 "preflight_bash_version": "execFileSync(bashExe, ['--version']" in bp and "/GNU bash/i" in bp,
 "assert_git_tmp": "'git/tmp'" in bp[bp.index('function assertRuntimeBundle'):bp.index('function stageRuntimeBundle')],
 "forbidden_scans_only_modules": bp.count("function inspectStagedRuntimeModules")==1 and "git/tmp" not in bp[bp.index("function inspectStagedRuntimeModules"):bp.index("function stagePythonRuntime")],
}
print(checks)
