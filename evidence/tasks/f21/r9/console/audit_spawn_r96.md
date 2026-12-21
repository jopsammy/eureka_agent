# F21 R9-6 T3/T4 spawn 旗标审计（全仓清单）

- 扫描根：D:\eureka_agent（排除 opencode/ vscode/ node_modules/ .git/ …）
- spawn 调用点总数：2482；其中**窗口内未见旗标**：2270
- powershell/pwsh 调用点：115；其中无旗标：98
- f17 族调用点（仅列不代改）：105

## A. 无旗标 spawn 点（按文件聚合）

### .opencode/skills/acp-skill-creator-6-1/eval-viewer/generate_review.py
- L291: `result = subprocess.run(`

### .opencode/skills/acp-skill-creator-6-1/scripts/model_runner.py
- L177: `result = subprocess.run(`
- L215: `process = subprocess.Popen(`

### .opencode/skills/anchor-purification/scripts/purify_scan.py
- L292: `r = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"],`

### .opencode/skills/anchor-purification/scripts/selftest.py
- L170: `return subprocess.run([PY] + list(args), capture_output=True, text=True,`

### .trae/AC范式架构pipeline/interfaces/boot.py
- L128: `result = subprocess.run([`

### .trae/AC范式架构pipeline/tests/e2e/conftest.py
- L39: `process = subprocess.Popen(`

### .trae/documents/_ov7_test.py
- L24: `r = subprocess.run(["python", SCAN, "--root", ".trae/specs/_ov7_tmp", "--min-bytes", "1"],`

### .trae/documents/f13-infra-sweep/evidence/T9A/a3_run_tsc.py
- L11: `proc = subprocess.run(cmd, cwd=MODULE8, capture_output=True, text=True, encoding="utf-8", errors="replace")`

### .trae/documents/f13-infra-sweep/evidence/T9A/a3_run_vitest.py
- L18: `proc = subprocess.run(`

### .trae/documents/f13-infra-sweep/evidence/T9A/a5_run_tsc.py
- L18: `proc = subprocess.run(`

### .trae/documents/f13-infra-sweep/evidence/T9A/a5_run_vitest.py
- L16: `proc = subprocess.run(`

### .trae/documents/f13-infra-sweep/evidence/T9A/a6b_a5_mdlt_driver.py
- L113 [PS]: `out = subprocess.run(`
- L122: `out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], capture_output=True, text=True).stdout`
- L168: `subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)`

### .trae/documents/f13-infra-sweep/evidence/T9A/a6b_run_renderer_vitest.py
- L18: `proc = subprocess.run(`

### .trae/documents/f13-infra-sweep/evidence/T9A/a8_mdlt_driver.py
- L210 [PS]: `out = subprocess.run(`
- L392: `subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)`

### .trae/documents/f13-infra-sweep/evidence/T9A/a8_run_build.py
- L13: `proc = subprocess.run(cmd, cwd=MODULE8, capture_output=True, text=True, encoding="utf-8", errors="replace")`

### .trae/documents/f13-infra-sweep/evidence/T9A/a8_wait_ports.py
- L6 [PS]: `out = subprocess.run(`

### .trae/documents/f13-infra-sweep/evidence/T9A/a8b_wait_ports.py
- L7 [PS]: `out = subprocess.run(`

### .trae/documents/f13-infra-sweep/evidence/T9B/b1_mdlt_run.py
- L263: `kill = subprocess.run(["taskkill", "/F", "/IM", "opencode.exe"], capture_output=True, text=True)`
- L281: `relaunch = subprocess.run(`
- L310 [PS]: `out = subprocess.run(`
- L315: `kill = subprocess.run(["taskkill", "/PID", str(bridge_pid), "/F"], capture_output=True, text=True)`

### .trae/documents/f13-infra-sweep/evidence/T9B/run_vitest_capture.mjs
- L5: `import { spawn } from 'node:child_process'`
- L15: `const child = spawn(process.execPath, [vitestEntry, 'run', ...args], {`

### .trae/documents/f13-infra-sweep/evidence/T9C/c2b_run_suite.py
- L16: `r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",`

### .trae/documents/f13-infra-sweep/evidence/T9C/c5_switch_backfill.py
- L37: `subprocess.run(["cmd", "/c", f"taskkill /PID {pid} /T /F"], capture_output=True, text=True)`

### .trae/documents/f13-infra-sweep/evidence/T9C/z_closeout.py
- L85: `netstat = subprocess.run(["cmd", "/c", "netstat -ano | findstr :8770 | findstr LISTENING"], capture_output=True, text=True).stdout.strip()[:200]`

### .trae/documents/f13-infra-sweep/evidence/T9D/d10_probe.py
- L25: `exec(compile(D6.read_text(encoding="utf-8"), str(D6), "exec"), _ns)  # __main__ 守卫不触发`

### .trae/documents/f13-infra-sweep/evidence/T9D/d11_probe.py
- L27: `exec(compile((EV / "d6_direct_probe.py").read_text(encoding="utf-8"), "d6", "exec"), _ns)`

### .trae/documents/f13-infra-sweep/evidence/T9D/d2_perf_run.py
- L397 [PS]: `proc = subprocess.run(["powershell", "-NoProfile", "-Command", PS_TOPMOST, "-on", "on" if on else "off"],`
- L410 [PS]: `proc = subprocess.run(["powershell", "-NoProfile", "-Command", PS_UNOCCLUDE],`

### .trae/documents/f13-infra-sweep/evidence/T9D/d4b_unocclude.py
- L72 [PS]: `subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True)`

### .trae/documents/f13-infra-sweep/evidence/T9D/e7_mdlt_probe.py
- L465: `head = subprocess.run(`

### .trae/documents/f13-infra-sweep/evidence/T9G/g2b_probe_decisive.py
- L51: `proc = subprocess.Popen(`

### .trae/documents/f13-infra-sweep/evidence/T9G/g3b_run.py
- L24: `proc = subprocess.run(cmd, cwd=REPO, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, shell=True)`

### .trae/documents/f13-infra-sweep/evidence/T9G/g6_probe_byteexact.py
- L53: `proc = subprocess.run(`

### .trae/documents/f13-infra-sweep/evidence/T9G/g6_probe_fullcombo.py
- L42: `proc = subprocess.run(`

### .trae/documents/f13-infra-sweep/evidence/T9G/g6_probe_nodeflags.py
- L21: `proc = subprocess.run(`

### .trae/documents/f13-infra-sweep/evidence/T9G/g6_probe_proctree.py
- L16 [PS]: `q = subprocess.run(`

### .trae/documents/f13-infra-sweep/evidence/T9G/g6_probe_shimchain.py
- L22: `proc = subprocess.run(`

### .trae/documents/f13-infra-sweep/evidence/T9G/g6_run_pnpm.py
- L15: `proc = subprocess.run(`

### .trae/documents/f13-infra-sweep/evidence/T9G/g6_run_vitest.py
- L29: `proc = subprocess.run(`

### .trae/documents/f13-infra-sweep/evidence/T9N/e32/red_repro.cjs
- L25: `const { spawn } = require('child_process')`
- L153 [PS]: `const ps = spawn('powershell.exe', ['-NoProfile', '-Command', script], { stdio: ['ignore', 'pipe', 'pipe'] })`

### .trae/documents/f13-infra-sweep/evidence/T9N/e32/run_node.py
- L16: `r = subprocess.run(`

### .trae/documents/f14-session-abstraction/evidence/SB4b/o1/relaunch_bridge.py
- L30: `r = subprocess.run(["taskkill", "/PID", str(old), "/F"],`

### .trae/documents/f14-session-abstraction/evidence/SB4b/o1/run_typecheck.py
- L21: `proc = subprocess.run(`

### .trae/documents/f14-session-abstraction/evidence/SB4b/o1/run_vitest.py
- L33: `proc = subprocess.run(`

### .trae/documents/f14-session-abstraction/evidence/SB8/L1_e59/raw/before_snapshot/bridge_guardian.py
- L94: `def spawn():`
- L98: `return subprocess.Popen(`

### .trae/documents/f14-session-abstraction/evidence/SB8/L1_e59/raw/before_snapshot/cherry-studio-v1.9__src__main__services__OpenCodeKernelManager.ts
- L14: `import { execFileSync, execSync, spawn, type ChildProcess } from 'node:child_process'`

### .trae/documents/f14-session-abstraction/evidence/SB8/L1_e59/raw/before_snapshot/e51b_auto.py
- L65: `r1 = subprocess.run([PY, str(HERE / "e51b_sequence.py"), "A1", "B1"],`
- L71: `r2 = subprocess.run([PY, str(HERE / "e51b_sequence.py"), "A2", "B2"],`

### .trae/documents/f14-session-abstraction/evidence/SB8/L1_e59/raw/before_snapshot/e51b_launch_dev.py
- L25: `proc = subprocess.Popen(`

### .trae/documents/f14-session-abstraction/evidence/SB8/L1_e59/raw/before_snapshot/e51b_sequence.py
- L60: `subprocess.run([PY, str(HERE / "e51b_launch_dev.py"), tag], check=True)`
- L66: `r = subprocess.run(`
- L80: `subprocess.run([PY, str(HERE / "e51b_shutdown_own.py"), tag], check=False)`

### .trae/documents/f14-session-abstraction/evidence/SB8/L1_e59/raw/before_snapshot/e51b_shutdown_own.py
- L23: `r = subprocess.run(["taskkill", "/PID", node_pid, "/T", "/F"], capture_output=True, text=True)`

### .trae/documents/f14-session-abstraction/evidence/SB8/L1_e59/raw/before_snapshot/e51b_wait_ports.py
- L40 [PS]: `r = subprocess.run(`

### .trae/documents/f14-session-abstraction/evidence/SB8/L1_e59/raw/before_snapshot/start_dev.py
- L182: `dev = subprocess.Popen(`

### .trae/documents/f14-session-abstraction/evidence/SB8/L1_e59_f1/batch1/raw/probe_batch1.py
- L59: `out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L192: `def wait_sidecar(path: str, proc: subprocess.Popen, timeout: float = 30.0) -> dict:`
- L214: `proc = subprocess.Popen([PY, LAUNCHER], cwd=_ROOT, env=env,`

### .trae/documents/f14-session-abstraction/evidence/SB8/L1_e59_f1/batch1/raw/probe_ub1_i9.py
- L40: `def wait_sidecar(path: str, proc: subprocess.Popen, timeout: float = 30.0) -> dict:`
- L62: `proc = subprocess.Popen([PY, LAUNCHER], cwd=_ROOT, env=env,`

### .trae/documents/f14-session-abstraction/evidence/SB8/L1_e59_f1/batch1/raw/probe_ub1_natural.py
- L50: `out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`

### .trae/documents/f14-session-abstraction/evidence/SB8/L1_e59_f1/batch4/raw/probe_batch4.py
- L58: `return subprocess.Popen(`

### .trae/documents/f14-session-abstraction/evidence/SB8/L1_e59_f1/batch5/raw/probe_s6_bare_bridge.py
- L55: `proc = subprocess.Popen(`

### .trae/documents/f14-session-abstraction/evidence/SB8/L3_e60_e61/U4b_batch2/before_snapshot/portSpectrum.ts
- L12: `import { execSync } from 'node:child_process'`

### .trae/documents/f14-session-abstraction/evidence/SB8/L3_e60_e61/U4b_batch2/before_snapshot/start_dev.py
- L409: `dev = subprocess.Popen(`

### .trae/documents/f14-session-abstraction/evidence/SB8/L3_e60_e61/raw/before_snapshot/cherry-studio-v1.9__src__main__apiServer__portSpectrum.ts
- L12: `import { execSync } from 'node:child_process'`

### .trae/skills/acp-skill-creator-6-1/eval-viewer/generate_review.py
- L291: `result = subprocess.run(`

### .trae/skills/acp-skill-creator-6-1/scripts/model_runner.py
- L177: `result = subprocess.run(`
- L215: `process = subprocess.Popen(`

### .trae/skills/anchor-purification/scripts/purify_scan.py
- L292: `r = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"],`

### .trae/skills/anchor-purification/scripts/selftest.py
- L170: `return subprocess.run([PY] + list(args), capture_output=True, text=True,`

### cherry-studio-v1.9/out-offset-100/main/index.js
- L44: `let node_child_process = require("node:child_process");`
- L70: `let child_process = require("child_process");`
- L7434: `var match$3 = /^(-?(?:\d+)?\.?\d+) *(milliseconds?|msecs?|ms|seconds?|secs?|s|minutes?|mins?|m|hours?|hrs?|h|days?|d|weeks?|w|years?|yrs?|y)?$/i.exec(str$5);`
- L15189: `return /^function\s+\w*\s*\(\s*\)\s*{\s+\[native code\]\s+}$/i.exec(Function.prototype.toString.call(f$9)) != null;`
- L15230: `var objType = pattern.exec(objString);`
- L16397: `var i$18, l$6, string$10 = config$6._i, match$3 = extendedIsoRegex.exec(string$10) || basicIsoRegex.exec(string$10), allowTime, dateFormat, timeFormat, tzFormat, isoDatesLen = isoD`
- L16400: `for (i$18 = 0, l$6 = isoDatesLen; i$18 < l$6; i$18++) if (isoDates[i$18][1].exec(match$3[1])) {`
- L16410: `for (i$18 = 0, l$6 = isoTimesLen; i$18 < l$6; i$18++) if (isoTimes[i$18][1].exec(match$3[3])) {`
- L16423: `if (match$3[4]) if (tzRegex.exec(match$3[4])) tzFormat = "Z";`
- L16471: `var match$3 = rfc2822.exec(preprocessRFC2822(config$6._i)), parsedArray;`
- L16483: `var matched = aspNetJsonRegex.exec(config$6._i);`
- L16900: `} else if (match$3 = aspNetRegex.exec(input)) {`
- L16910: `} else if (match$3 = isoRegex.exec(input)) {`
- L20147: `while ((next = coerceRtlRegex.exec(version$15)) && (!match$3 || match$3.index + match$3[0].length !== version$15.length)) {`
- L20932: `var m$8 = splitRootRe.exec(p$6);`
- L20944: `var result$1 = nextPartRe.exec(p$6);`
- L20992: `var m$8 = splitRootRe.exec(p$6);`
- L21010: `var result$1 = nextPartRe.exec(p$6);`
- L21859: `var result$1 = /^([a-zA-Z]:|[\\\/]{2}[^\\\/]+[\\\/]+[^\\\/]+)?([\\\/])?([\s\S]*?)$/.exec(path$144);`
- L46987: `var uid$2 = /[^.]+$/.exec(coreJsData$3 && coreJsData$3.keys && coreJsData$3.keys.IE_PROTO || "");`
- L48011: `var result$2 = new regexp.constructor(regexp.source, reFlags.exec(regexp));`
- L50216: `if (!separator.global) separator = RegExp$1(separator.source, toString$17(reFlags.exec(separator)) + "g");`
- L50218: `while (match$3 = separator.exec(substring$1)) var newEnd = match$3.index;`
- L51611: `const truncable = /^(\.?)(.*?)((?:\.[^.]+)?(?:\.tmp-\d{10}[a-f0-9]{6})?)$/.exec(basename$1);`
- L54151: `const matches$1 = RELATIVE_JSON_POINTER$1.exec($data);`
- L57361: `const matches$1 = DATE$2.exec(str$5);`
- L57376: `const matches$1 = TIME$2.exec(str$5);`
- L57386: `const a1 = TIME$2.exec(t1$1);`
- L57387: `const a2 = TIME$2.exec(t2$1);`
- L90768: `(0, node_child_process.execFileSync)(python, [`
- L90933: `const child = (0, child_process.spawn)(shellPath, commandArgs, {`
- L91051: `const nodeProcess = (0, child_process.spawn)(process.execPath, [installScriptPath], { env: {`
- L91100: `const child = (0, child_process.spawn)("where", [command], {`
- L91144: `const child = (0, child_process.spawn)("/bin/sh", [`
- L91205: `const paths$1 = (0, child_process.execFileSync)("where.exe", [name$12], {`
- L91243: `const resolvedPath = (0, child_process.execFileSync)(misePath, ["which", name$12], {`
- L91270: `const firstLine = (0, child_process.execFileSync)("where.exe", ["mise"], {`
- L91300: `if (isWin && !command.toLowerCase().endsWith(".exe")) return (0, child_process.spawn)(command.includes(" ") && !command.startsWith("\"") ? `"${command}"` : command, args, {`
- L91304: `return (0, child_process.spawn)(command, args, baseOptions);`
- L103314: `const matches$1 = DATE$1.exec(str$5);`
- L103330: `const matches$1 = TIME$1.exec(str$5);`
- L103355: `const a1 = TIME$1.exec(t1$1);`
- L103356: `const a2 = TIME$1.exec(t2$1);`
- L107545: `const child = (0, child_process.spawn)(binaryPath, args, {`
- L111721: `const match$3 = TRACE_PARENT_REGEX$1.exec(traceParent);`
- L112254: `const match$3 = TRACE_PARENT_REGEX.exec(traceParent);`
- L116584: `while ((matches$1 = STYLE_REGEX.exec(style)) !== null) {`
- L119081: `var cp$1 = require("child_process");`
- L119086: `const spawned = cp$1.spawn(parsed.command, parsed.args, parsed.options);`
- L119140: `import_cross_spawn = /* @__PURE__ */ __toESM(require_cross_spawn(), 1);`
- L120154: `var childProcess$2 = require("child_process");`
- L120187: `const configMountPoint = /(?<!#.*)root\s*=\s*(?<mountPoint>.*)/g.exec(configContent);`
- L120268: `const subprocess = childProcess$2.spawn(command, cliArguments, childProcessOptions);`
- L126381: `let match$3 = first$1.exec(source);`
- L126387: `while (match$3 = line$1.exec(source)) {`
- L126398: `match$3 = last$2.exec(source);`
- L138816: `while ((match$3 = codePattern.exec(input)) !== null) {`
- L146814: `match$3 = search.exec(value);`
- L148274: `while (match$3 = expression.exec(value)) {`
- L148963: `while (match$3 = eol.exec(value)) {`
- L148990: `while (match$3 = expression.exec(value)) {`
- L149036: `while (match$3 = expression.exec(whole)) positions.push(match$3.index);`
- L149840: `let match$3 = find$5.exec(node$1.value);`
- L149865: `match$3 = find$5.exec(node$1.value);`
- L150019: `const trailExec = /[!"&'),.:;<>?\]}]+$/.exec(url$5);`
- L156651: `while ((match$3 = invalidSegmentPattern.exec(pathOnly)) !== null) invalidSegments.push({`
- L161761: `while ((result$1 = regex$3.exec(str$5)) !== null) segments.push({`
- L173411: `const matches$1 = /(?<colorString>[a-f\d]{6}|[a-f\d]{3})/i.exec(hex$2.toString(16));`
- L182402: `while ((match$3 = invalidSegmentPattern.exec(pathOnly)) !== null) invalidSegments.push({`
- L189747: `const match$3 = /```(xml)?(.*)```/s.exec(cleanedString);`
- L209284: `var match$3 = EXTRACT_TYPE_REGEXP.exec(type$4);`
- L209302: `var match$3 = EXTRACT_TYPE_REGEXP.exec(type$4);`
- L213593: `const match$3 = protocolRegex.exec(urlObject.pathname);`
- L213676: `const match$3 = /^data:(?<type>[^,]*?),(?<data>[^#]*?)(?:#(?<hash>.*))?$/.exec(urlString);`
- L214209: `const adapter$2 = options$1.adapter || /^[^:+]*/.exec(options$1.uri)[0];`
- L217415: `const matches$1 = /(?<socketPath>.+?):(?<path>.+)/.exec(`${url$5.pathname}${url$5.search}`);`
- L232690: `var jsUrl = new RegExp("^\\s*(" + ["app.launchURL", "window.open"].join("|").split(".").join("\\.") + ")\\((?:'|\")([^'\"]*)(?:'|\")(?:,\\s*(\\w+)\\)|\\))", "i").exec((0, _util$1.s`
- L232950: `} else if (m$8 = objRegExp.exec(token$3)) {`
- L243601: `var m$8 = /\.(\d*?)(?:9{5,20}|0{5,20})\d{0,2}(?:e(.+)|$)/.exec(value);`
- L280221: `var m$8 = /Mozilla\/5.0.*?rv:(\d+).*? Gecko/.exec(navigator.userAgent);`
- L283671: `var matches$1 = /bytes (\d+)-(\d+)\/(\d+)/.exec(rangeHeader);`
- L289085: `debug$33.deprecated("Promise.spawn()", "Promise.coroutine()");`
- L294086: `while (p$6 >= lineEnd && (m$8 = linePattern.exec(source))) {`
- L294490: `reg.exec(source);`
- L294491: `while (match$3 = reg.exec(source)) {`
- L296686: `var longFormMatch = /^\{(.*)\}(.*)$/.exec(name$12);`
- L304387: `var externalLinkResult = /\s*HYPERLINK "(.*)"/.exec(code$16);`
- L304389: `var internalLinkResult = /\s*HYPERLINK\s+\\l\s+"(.*)"/.exec(code$16);`
- L306738: `var result$1 = regex$3.exec(string$10);`
- L408800: `while (Rn$2 = xlmlregex.exec(str$5)) switch (Rn$2[3]) {`
- L411464: `while ((res = rtfre.exec(rowtf)) != null) {`
- L417433: `while (Rn$2 = xlmlregex.exec(str$5)) switch (Rn$2[3] = (raw_Rn3 = Rn$2[3]).toLowerCase()) {`
- L420299: `while (Rn$2 = xlmlregex.exec(str$5)) switch (Rn$2[3] = Rn$2[3].replace(/_[\s\S]*$/, "")) {`
- L420566: `while (Rn$2 = xlmlregex.exec(str$5)) switch (Rn$2[3] = Rn$2[3].replace(/_[\s\S]*$/, "")) {`
- L427741: `var m$8 = res[0].exec(str$5);`
- L427746: `m$8 = res[1].exec(str$5);`
- L427761: `while (m$8 = res[0].exec(str$5)) {`
- L427764: `m$8 = res[1].exec(str$5);`
- L427782: `while (m$8 = res[0].exec(str$5)) {`
- L427787: `m$8 = res[1].exec(str$5);`
- L427804: `while (m$8 = res[0].exec(str$5)) {`
- L427807: `m$8 = res[1].exec(str$5);`
- L435808: `while (match$3 = re$13.exec(mark$1.buffer)) {`
- L436039: `if (YAML_DATE_REGEXP$1.exec(data$1) !== null) return true;`
- L436040: `if (YAML_TIMESTAMP_REGEXP$1.exec(data$1) !== null) return true;`
- L436045: `match$3 = YAML_DATE_REGEXP$1.exec(data$1);`
- L436046: `if (match$3 === null) match$3 = YAML_TIMESTAMP_REGEXP$1.exec(data$1);`
- L437168: `while (match$3 = lineRe.exec(string$10)) {`
- L437182: `while (match$3 = breakRe.exec(line$1)) {`
- L437631: `match$3 = /^([0-9]+)\.([0-9]+)$/.exec(args[0]);`
- L439306: `const c$8 = t$21.regex.exec(e$8);`
- L441556: `while ((match$3 = xmlReplacer.exec(str$5)) !== null) {`
- L441575: `while (match$3 = regex$3.exec(data$1)) {`
- L442714: `let m$8 = wordOrNewlineRe.exec(text$8);`
- L442720: `while ((m$8 = wordOrNewlineRe.exec(text$8)) !== null) if (m$8[0] === "\n") inlineTextBuilder.startNewLine();`
- L442731: `let m$8 = wordRe.exec(text$8);`
- L442736: `while ((m$8 = wordRe.exec(text$8)) !== null) inlineTextBuilder.pushWord(transform$4(m$8[0]), noWrap);`
- L442746: `let m$8 = this.newlineOrNonNewlineStringRe.exec(text$8);`
- L442752: `while ((m$8 = this.newlineOrNonNewlineStringRe.exec(text$8)) !== null) if (m$8[0] === "\n") inlineTextBuilder.startNewLine();`
- L442770: `while ((match$3 = this.newlineOrNonWhitespaceRe.exec(text$8)) !== null) if (match$3[0] === "\n") counter++;`
- L443270: `let i$19 = e$8.exec(t$20);`
- L443276: `n$8.push(s$9), i$19 = e$8.exec(t$20);`
- L443281: `return !(null == i$18.exec(t$20));`
- L444063: `const s$9 = V$5.exec(n$9);`
- L445166: `const match$3 = /^data:(?<type>[^,]*?),(?<data>[^#]*?)(?:#(?<hash>.*))?$/.exec(urlString);`
- L447689: `const matches$1 = /(?<socketPath>.+?):(?<path>.+)/.exec(`${url$5.pathname}${url$5.search}`);`
- L448884: `let match$3 = regex$3.exec(string$10);`
- L448891: `match$3 = regex$3.exec(string$10);`
- L448905: `const match$3 = regexName.exec(string$10);`
- L449480: `const match$3 = numRegex.exec(trimmedStr);`
- L451108: `var match$3 = /charset=([A-Za-z0-9_-]+)/.exec(blob$1.type);`
- L472030: `const { spawn: spawn$11 } = require("child_process");`
- L515598: `if ($exec(/^%?[^%]*%?$/, name$12) === null) throw new $SyntaxError("`%` may not be present anywhere but at the beginning and end of the intrinsic name");`
- L517458: `const match$3 = pattern.exec(navigator.userAgent);`
- L518813: `while ((match$3 = invalidSegmentPattern.exec(pathOnly)) !== null) invalidSegments.push({`
- L522828: `const si$2 = /^self-iteration-(\d+)$/.exec(tag);`
- L522830: `const dev = /^dev-(\d+)$/.exec(tag);`
- L525805: `while (match$3 = re$13.exec(mark$1.buffer)) {`
- L526228: `if (YAML_DATE_REGEXP.exec(data$1) !== null) return true;`
- L526229: `if (YAML_TIMESTAMP_REGEXP.exec(data$1) !== null) return true;`
- L526234: `match$3 = YAML_DATE_REGEXP.exec(data$1);`
- L526235: `if (match$3 === null) match$3 = YAML_TIMESTAMP_REGEXP.exec(data$1);`
- L526551: `match$3 = /^([0-9]+)\.([0-9]+)$/.exec(args[0]);`
- L527547: `while (match$3 = lineRe.exec(string$10)) {`
- L527561: `while (match$3 = breakRe.exec(line$1)) {`
- L528327: `while ((next = coerceRtlRegex.exec(version$15)) && (!match$3 || match$3.index + match$3[0].length !== version$15.length)) {`
- L529148: `var uid$2 = /[^.]+$/.exec(coreJsData$2 && coreJsData$2.keys && coreJsData$2.keys.IE_PROTO || "");`
- L530141: `if (currentChannel === null) tag = hrefRegExp.exec(latestRelease.element("link").attribute("href"))[1];`
- L530143: `const hrefElement = hrefRegExp.exec(element$3.element("link").attribute("href"));`
- L530160: `for (const element$3 of feed.getElements("entry")) if (hrefRegExp.exec(element$3.element("link").attribute("href"))[1] === tag) {`
- L530229: `const versionRelease = /\/tag\/v?([^/]+)$/.exec(release$1.element("link").attribute("href"))[1];`
- L530901: `const m$8 = /^multipart\/.+?\s*;\s*boundary=(?:"([^"]+)"|([^\s";]+))\s*$/i.exec(contentType$1);`
- L531769: `var child_process_1$5 = require("child_process");`
- L531845: `const { error: error$19, status, stdout, stderr } = (0, child_process_1$5.spawnSync)(cmd, args, {`
- L531871: `const p$6 = (0, child_process_1$5.spawn)(cmd, args, params);`
- L531925: `var child_process_1$4 = require("child_process");`
- L531996: `(0, child_process_1$4.execFileSync)("mv", [`
- L532009: `(0, child_process_1$4.execFileSync)(destination, [], { env: env$6 });`
- L532339: `var child_process_1$3 = require("child_process");`
- L532373: `isRosetta = (0, child_process_1$3.execFileSync)("sysctl", [sysctlRosettaInfoKey], { encoding: "utf8" }).includes(`${sysctlRosettaInfoKey}: 1`);`
- L532381: `const isArm = (0, child_process_1$3.execFileSync)("uname", ["-a"], { encoding: "utf8" }).includes("ARM");`
- L532544 [PS]: `var child_process_1$2 = require("child_process");`
- L532568 [PS]: `(0, child_process_1$2.execFile)(...preparePowerShellExec(`"Get-AuthenticodeSignature -LiteralPath '${tempUpdateFile}' | ConvertTo-Json -Compress"`, 20 * 1e3), (error$19, stdout, st`
- L532639 [PS]: `(0, child_process_1$2.execFileSync)(...preparePowerShellExec("ConvertTo-Json test", 10 * 1e3));`
- L535714: `var uid$2 = /[^.]+$/.exec(coreJsData && coreJsData.keys && coreJsData.keys.IE_PROTO || "");`
- L551968: `if (!BASE64_REGEX.exec(input)) throw new TypeError(`Invalid base64 string.`);`
- L553645: `const match$3 = RFC3339.exec(value);`
- L553659: `const match$3 = RFC3339_WITH_OFFSET$1.exec(value);`
- L553677: `let match$3 = IMF_FIXDATE$1.exec(value);`
- L553687: `match$3 = RFC_850_DATE$1.exec(value);`
- L553697: `match$3 = ASC_TIME$1.exec(value);`
- L553881: `const matches$1 = RFC3339_WITH_OFFSET.exec(value);`
- L553892: `const [, sign$7, offsetH, offsetM] = /([+-])(\d\d):(\d\d)/.exec(offsetStr) || [`
- L553914: `if (matches$1 = IMF_FIXDATE.exec(value)) [, day, month, year$1, hour, minute, second, fraction] = matches$1;`
- L553915: `else if (matches$1 = RFC_850_DATE.exec(value)) {`
- L553918: `} else if (matches$1 = ASC_TIME.exec(value)) [, month, day, hour, minute, second, fraction, year$1] = matches$1;`
- L561511: `const matches$1 = prefixKeyRegex.exec(sectionName);`
- L580102: `const execPromise = (0, util.promisify)(externalDataInterceptor?.getTokenRecord?.().exec ?? child_process.exec);`
- L585629: `while (part = parser$3.exec(query)) {`
- L585724: `var match$3 = protocolre.exec(address);`
- L585805: `} else if (index$4 = parse$37.exec(address)) {`
- L586067: `return splitPathRe.exec(filename).slice(1);`
- L586280: `const match$3 = re$13.exec(authHeader);`
- L595009: `var execAsync$3 = (0, util.promisify)(require("child_process").exec);`
- L595786: `const checkResult = (0, child_process.spawn)("which", [terminal], { stdio: "pipe" });`
- L603378: `while ((match$3 = attrsRegExp.exec(instruction.body)) !== null) attributes[match$3[1]] = match$3[2] || match$3[3] || match$3[4];`
- L612895: `const simplePath = simplePathPattern.exec(rest$1);`
- L612902: `let proto$4 = protocolPattern.exec(rest$1);`
- L612984: `let port$1 = portPattern.exec(host);`
- L613772: `const t$19 = QUOTE_RE.exec(text$8);`
- L615985: `while ((m$8 = re$13.exec(text$8)) !== null) {`
- L616053: `const m$8 = this.re.schema_at_start.exec(text$8);`
- L625097: `var execAsync$2 = (0, util.promisify)(child_process.exec);`
- L626930: `if (ct$2) res = /charset=([^;]*)/i.exec(ct$2);`
- L626932: `if (!res && str$5) res = /<meta.+?charset=(['"])(.+?)\1/i.exec(str$5);`
- L626934: `res = /<meta[\s]+?http-equiv=(['"])content-type\1[\s]+?content=(['"])(.+?)\2/i.exec(str$5);`
- L626936: `res = /<meta[\s]+?content=(['"])(.+?)\1[\s]+?http-equiv=(['"])content-type\3/i.exec(str$5);`
- L626939: `if (res) res = /charset=(.*)/i.exec(res.pop());`
- L626941: `if (!res && str$5) res = /<\?xml.+?encoding=(['"])(.+?)\1/i.exec(str$5);`
- L627051: `if (/^[a-zA-Z][a-zA-Z\d+\-.]*:/.exec(urlStr)) urlStr = new URL$4(urlStr).toString();`
- L632021: `const regexResult = (/* @__PURE__ */ new RegExp("max-age=([0-9]*)")).exec(cacheControl);`
- L633606: `const result$1 = /serviceAccounts\/(?<email>[^:]+):generateAccessToken$/.exec(this.serviceAccountImpersonationUrl);`
- L634185: `var childProcess$1 = require("child_process");`
- L634197: `const child = childProcess$1.spawn(this.commandComponents[0], this.commandComponents.slice(1), { env: {`
- L634475: `var child_process_1$1 = require("child_process");`
- L634656: `const targetPrincipal = (_c$7 = (_b$3 = /(?<target>[^/]+):(generateAccessToken|generateIdToken)$/.exec(json$3.service_account_impersonation_url)) === null || _b$3 === void 0 ? void`
- L634739: `(0, child_process_1$1.exec)("gcloud config config-helper --format json", (err$2, stdout) => {`
- L635370: `const currentPath = (0, node_child_process.execSync)("reg query \"HKCU\\Environment\" /v Path", { encoding: "utf-8" }).match(/Path\s+REG_\w+\s+(.*)/)?.[1]?.trim() || "";`
- L635372: `(0, node_child_process.execSync)(`reg add "HKCU\\Environment" /v Path /t REG_EXPAND_SZ /d "${currentPath ? `${currentPath};${binDir}` : binDir}" /f`);`
- L635373: `(0, node_child_process.execSync)("setx OPENCLAW_PATH_REFRESH \"\"");`
- L635377: `(0, node_child_process.execSync)(`reg add "HKCU\\Environment" /v Path /t REG_EXPAND_SZ /d "${binDir}" /f`);`
- L635392: `const newPath = ((0, node_child_process.execSync)("reg query \"HKCU\\Environment\" /v Path", { encoding: "utf-8" }).match(/Path\s+REG_\w+\s+(.*)/)?.[1]?.trim() || "").split(";").fi`
- L635393: `if (newPath) (0, node_child_process.execSync)(`reg add "HKCU\\Environment" /v Path /t REG_EXPAND_SZ /d "${newPath}" /f`);`
- L635394: `else (0, node_child_process.execSync)("reg delete \"HKCU\\Environment\" /v Path /f");`
- L635600: `const output = (0, node_child_process.execSync)(`netstat -ano | findstr ":${this.gatewayPort}"`, { encoding: "utf-8" });`
- L635607: `(0, node_child_process.execSync)(`taskkill /PID ${pid} /F`, { stdio: "ignore" });`
- L635611: `(0, node_child_process.execSync)("pkill -9 openclaw", { stdio: "ignore" });`
- L636006 [PS]: `execAsync$1 = (0, node_util.promisify)(node_child_process.exec);`
- L636102: `(0, node_child_process.exec)(`"${runBatPath}"`, { cwd: ovmsDir }, (error$19) => {`
- L636660: `while ((matches$1 = regExp.exec(str$5)) !== null) arr$1.push(matches$1);`
- L637300: `while (match$3 = tokensRE.exec(str$5)) tokens$1[match$3[1]] = match$3[2];`
- L637368: `if (utils_default.isRegExp(parser$3)) return parser$3.exec(value);`
- L638034: `const match$3 = /^([-+\w]{1,25})(:?\/\/|:)/.exec(url$5);`
- L638044: `const match$3 = DATA_URL_PATTERN.exec(uri$5);`
- L640559: `const subnet = constants$1.RE_SUBNET_STRING.exec(address);`
- L640903: `const subnet = constants6.RE_SUBNET_STRING.exec(address);`
- L640911: `const zone = constants6.RE_ZONE_STRING.exec(address);`
- L640939: `result$1 = constants6.RE_URL_WITH_PORT.exec(url$5);`
- L640949: `result$1 = constants6.RE_URL.exec(url$5);`
- L645121: `const parsedToken = parseHashWithOptions.exec(token$3);`
- L656468: `while (match$3 = regex$3.exec(string$10)) if (match$3[0].length > bestMatchLength) {`
- L677282: `const maxAge = /max-age=(?<maxAge>[0-9]+)/.exec(cacheControl)?.groups?.maxAge;`
- L678865: `return /serviceAccounts\/(?<email>[^:]+):generateAccessToken$/.exec(this.serviceAccountImpersonationUrl)?.groups?.email || null;`
- L679615: `var childProcess = require("child_process");`
- L679639: `const child = childProcess.spawn(this.commandComponents[0], this.commandComponents.slice(1), { env: {`
- L679905: `var child_process_1 = require("child_process");`
- L680099: `const targetPrincipal = /(?<target>[^/]+):(generateAccessToken|generateIdToken)$/.exec(json$3.service_account_impersonation_url)?.groups?.target;`
- L680188: `(0, child_process_1.exec)("gcloud config config-helper --format json", (err$2, stdout) => {`
- L690148: `while ((match$3 = invalidSegmentPattern.exec(pathOnly)) !== null) {`
- L702214: `const f$9 = u$33.agentName !== null ? /\(@(.+?) subagent\)/.exec(u$33.agentName) : null;`
- L703536: `return !Y(e$7) || !(t$19 = La.exec(e$7)) ? "" : t$19[1];`
- L704262: `for (l$6.b = n$8, l$6.e = s$8, n$8 += "", s$8 += "", (g$7 = ~s$8.indexOf("random(")) && (s$8 = jt(s$8)), o$6 && (b$7 = [n$8, s$8], o$6(b$7, e$7, t$19), n$8 = b$7[0], s$8 = b$7[1]),`
- L704985: `for (; u$33 = vt.exec(s$8);) m$8 = u$33[0], b$7 = s$8.substring(l$6, u$33.index), _$28 ? _$28 = (_$28 + 1) % 5 : (b$7.substr(-5) === "rgba(" || b$7.substr(-5) === "hsla(") && (_$28`
- L705313: `const m$8 = /^([A-Z]+)\s+(\S+)$/.exec(endpoint);`
- L705592: `const ses = /\b(ses_[A-Za-z0-9]+)\b/.exec(msg$3) ?? /\b(session_\d+_[A-Za-z0-9]+)\b/.exec(msg$3);`
- L705603: `sessionId: /\b(ses_[A-Za-z0-9]+)\b/.exec(line$1)?.[1] ?? null,`
- L705656: `const m$8 = /\]\[([a-z]+)\]/.exec(prefix$1);`
- L706442: `return this.spawn();`
- L706444: `spawn() {`
- L706828: `var execAsync = (0, node_util.promisify)(node_child_process.exec);`
- L707105: `var execFileAsync = (0, node_util.promisify)(node_child_process.execFile);`

### cherry-studio-v1.9/out-offset-100/proxy/index.js
- L262: `while ((matches = regExp.exec(str)) !== null) arr.push(matches);`
- L7760: `var match = EXTRACT_TYPE_REGEXP.exec(type);`
- L7778: `var match = EXTRACT_TYPE_REGEXP.exec(type);`
- L8469: `if ($exec(/^%?[^%]*%?$/, name$1) === null) throw new $SyntaxError("`%` may not be present anywhere but at the beginning and end of the intrinsic name");`
- L9198: `while (match = tokensRE.exec(str)) tokens[match[1]] = match[2];`
- L9266: `if (utils_default.isRegExp(parser)) return parser.exec(value);`
- L9492: `var match = /^(-?(?:\d+)?\.?\d+) *(milliseconds?|msecs?|ms|seconds?|secs?|s|minutes?|mins?|m|hours?|hrs?|h|days?|d|weeks?|w|years?|yrs?|y)?$/i.exec(str);`
- L10521: `const match = /^([-+\w]{1,25})(:?\/\/|:)/.exec(url$3);`
- L10531: `const match = DATA_URL_PATTERN.exec(uri);`
- L13046: `const subnet = constants$1.RE_SUBNET_STRING.exec(address);`
- L13390: `const subnet = constants6.RE_SUBNET_STRING.exec(address);`
- L13398: `const zone = constants6.RE_ZONE_STRING.exec(address);`
- L13426: `result = constants6.RE_URL_WITH_PORT.exec(url$3);`
- L13436: `result = constants6.RE_URL.exec(url$3);`
- L17608: `const parsedToken = parseHashWithOptions.exec(token);`
- L28955: `while (match = regex.exec(string)) if (match[0].length > bestMatchLength) {`

### cherry-studio-v1.9/out-offset-200/main/index.js
- L44: `let node_child_process = require("node:child_process");`
- L70: `let child_process = require("child_process");`
- L7434: `var match$3 = /^(-?(?:\d+)?\.?\d+) *(milliseconds?|msecs?|ms|seconds?|secs?|s|minutes?|mins?|m|hours?|hrs?|h|days?|d|weeks?|w|years?|yrs?|y)?$/i.exec(str$5);`
- L15189: `return /^function\s+\w*\s*\(\s*\)\s*{\s+\[native code\]\s+}$/i.exec(Function.prototype.toString.call(f$9)) != null;`
- L15230: `var objType = pattern.exec(objString);`
- L16397: `var i$18, l$6, string$10 = config$6._i, match$3 = extendedIsoRegex.exec(string$10) || basicIsoRegex.exec(string$10), allowTime, dateFormat, timeFormat, tzFormat, isoDatesLen = isoD`
- L16400: `for (i$18 = 0, l$6 = isoDatesLen; i$18 < l$6; i$18++) if (isoDates[i$18][1].exec(match$3[1])) {`
- L16410: `for (i$18 = 0, l$6 = isoTimesLen; i$18 < l$6; i$18++) if (isoTimes[i$18][1].exec(match$3[3])) {`
- L16423: `if (match$3[4]) if (tzRegex.exec(match$3[4])) tzFormat = "Z";`
- L16471: `var match$3 = rfc2822.exec(preprocessRFC2822(config$6._i)), parsedArray;`
- L16483: `var matched = aspNetJsonRegex.exec(config$6._i);`
- L16900: `} else if (match$3 = aspNetRegex.exec(input)) {`
- L16910: `} else if (match$3 = isoRegex.exec(input)) {`
- L20147: `while ((next = coerceRtlRegex.exec(version$15)) && (!match$3 || match$3.index + match$3[0].length !== version$15.length)) {`
- L20932: `var m$8 = splitRootRe.exec(p$6);`
- L20944: `var result$1 = nextPartRe.exec(p$6);`
- L20992: `var m$8 = splitRootRe.exec(p$6);`
- L21010: `var result$1 = nextPartRe.exec(p$6);`
- L21859: `var result$1 = /^([a-zA-Z]:|[\\\/]{2}[^\\\/]+[\\\/]+[^\\\/]+)?([\\\/])?([\s\S]*?)$/.exec(path$144);`
- L46986: `var uid$2 = /[^.]+$/.exec(coreJsData$3 && coreJsData$3.keys && coreJsData$3.keys.IE_PROTO || "");`
- L48010: `var result$2 = new regexp.constructor(regexp.source, reFlags.exec(regexp));`
- L50215: `if (!separator.global) separator = RegExp$1(separator.source, toString$17(reFlags.exec(separator)) + "g");`
- L50217: `while (match$3 = separator.exec(substring$1)) var newEnd = match$3.index;`
- L51610: `const truncable = /^(\.?)(.*?)((?:\.[^.]+)?(?:\.tmp-\d{10}[a-f0-9]{6})?)$/.exec(basename$1);`
- L54150: `const matches$1 = RELATIVE_JSON_POINTER$1.exec($data);`
- L57360: `const matches$1 = DATE$2.exec(str$5);`
- L57375: `const matches$1 = TIME$2.exec(str$5);`
- L57385: `const a1 = TIME$2.exec(t1$1);`
- L57386: `const a2 = TIME$2.exec(t2$1);`
- L90767: `(0, node_child_process.execFileSync)(python, [`
- L90932: `const child = (0, child_process.spawn)(shellPath, commandArgs, {`
- L91050: `const nodeProcess = (0, child_process.spawn)(process.execPath, [installScriptPath], { env: {`
- L91099: `const child = (0, child_process.spawn)("where", [command], {`
- L91143: `const child = (0, child_process.spawn)("/bin/sh", [`
- L91204: `const paths$1 = (0, child_process.execFileSync)("where.exe", [name$12], {`
- L91242: `const resolvedPath$1 = (0, child_process.execFileSync)(misePath, ["which", name$12], {`
- L91269: `const firstLine = (0, child_process.execFileSync)("where.exe", ["mise"], {`
- L91299: `if (isWin && !command.toLowerCase().endsWith(".exe")) return (0, child_process.spawn)(command.includes(" ") && !command.startsWith("\"") ? `"${command}"` : command, args, {`
- L91303: `return (0, child_process.spawn)(command, args, baseOptions);`
- L103313: `const matches$1 = DATE$1.exec(str$5);`
- L103329: `const matches$1 = TIME$1.exec(str$5);`
- L103354: `const a1 = TIME$1.exec(t1$1);`
- L103355: `const a2 = TIME$1.exec(t2$1);`
- L107544: `const child = (0, child_process.spawn)(binaryPath, args, {`
- L111720: `const match$3 = TRACE_PARENT_REGEX$1.exec(traceParent);`
- L112253: `const match$3 = TRACE_PARENT_REGEX.exec(traceParent);`
- L116583: `while ((matches$1 = STYLE_REGEX.exec(style)) !== null) {`
- L119080: `var cp$1 = require("child_process");`
- L119085: `const spawned = cp$1.spawn(parsed.command, parsed.args, parsed.options);`
- L119139: `import_cross_spawn = /* @__PURE__ */ __toESM(require_cross_spawn(), 1);`
- L120153: `var childProcess$2 = require("child_process");`
- L120186: `const configMountPoint = /(?<!#.*)root\s*=\s*(?<mountPoint>.*)/g.exec(configContent);`
- L120267: `const subprocess = childProcess$2.spawn(command, cliArguments, childProcessOptions);`
- L126380: `let match$3 = first$1.exec(source);`
- L126386: `while (match$3 = line$1.exec(source)) {`
- L126397: `match$3 = last$2.exec(source);`
- L138815: `while ((match$3 = codePattern.exec(input)) !== null) {`
- L146813: `match$3 = search.exec(value);`
- L148273: `while (match$3 = expression.exec(value)) {`
- L148962: `while (match$3 = eol.exec(value)) {`
- L148989: `while (match$3 = expression.exec(value)) {`
- L149035: `while (match$3 = expression.exec(whole)) positions.push(match$3.index);`
- L149839: `let match$3 = find$5.exec(node$1.value);`
- L149864: `match$3 = find$5.exec(node$1.value);`
- L150018: `const trailExec = /[!"&'),.:;<>?\]}]+$/.exec(url$5);`
- L156650: `while ((match$3 = invalidSegmentPattern.exec(pathOnly)) !== null) invalidSegments.push({`
- L161760: `while ((result$1 = regex$3.exec(str$5)) !== null) segments.push({`
- L173410: `const matches$1 = /(?<colorString>[a-f\d]{6}|[a-f\d]{3})/i.exec(hex$2.toString(16));`
- L182401: `while ((match$3 = invalidSegmentPattern.exec(pathOnly)) !== null) invalidSegments.push({`
- L189746: `const match$3 = /```(xml)?(.*)```/s.exec(cleanedString);`
- L209281: `var match$3 = EXTRACT_TYPE_REGEXP.exec(type$4);`
- L209299: `var match$3 = EXTRACT_TYPE_REGEXP.exec(type$4);`
- L213590: `const match$3 = protocolRegex.exec(urlObject.pathname);`
- L213673: `const match$3 = /^data:(?<type>[^,]*?),(?<data>[^#]*?)(?:#(?<hash>.*))?$/.exec(urlString);`
- L214206: `const adapter$2 = options$1.adapter || /^[^:+]*/.exec(options$1.uri)[0];`
- L217412: `const matches$1 = /(?<socketPath>.+?):(?<path>.+)/.exec(`${url$5.pathname}${url$5.search}`);`
- L232687: `var jsUrl = new RegExp("^\\s*(" + ["app.launchURL", "window.open"].join("|").split(".").join("\\.") + ")\\((?:'|\")([^'\"]*)(?:'|\")(?:,\\s*(\\w+)\\)|\\))", "i").exec((0, _util$1.s`
- L232947: `} else if (m$8 = objRegExp.exec(token$3)) {`
- L243598: `var m$8 = /\.(\d*?)(?:9{5,20}|0{5,20})\d{0,2}(?:e(.+)|$)/.exec(value);`
- L280218: `var m$8 = /Mozilla\/5.0.*?rv:(\d+).*? Gecko/.exec(navigator.userAgent);`
- L283668: `var matches$1 = /bytes (\d+)-(\d+)\/(\d+)/.exec(rangeHeader);`
- L289082: `debug$33.deprecated("Promise.spawn()", "Promise.coroutine()");`
- L294083: `while (p$6 >= lineEnd && (m$8 = linePattern.exec(source))) {`
- L294487: `reg.exec(source);`
- L294488: `while (match$3 = reg.exec(source)) {`
- L296683: `var longFormMatch = /^\{(.*)\}(.*)$/.exec(name$12);`
- L304384: `var externalLinkResult = /\s*HYPERLINK "(.*)"/.exec(code$16);`
- L304386: `var internalLinkResult = /\s*HYPERLINK\s+\\l\s+"(.*)"/.exec(code$16);`
- L306735: `var result$1 = regex$3.exec(string$10);`
- L408797: `while (Rn$2 = xlmlregex.exec(str$5)) switch (Rn$2[3]) {`
- L411461: `while ((res = rtfre.exec(rowtf)) != null) {`
- L417430: `while (Rn$2 = xlmlregex.exec(str$5)) switch (Rn$2[3] = (raw_Rn3 = Rn$2[3]).toLowerCase()) {`
- L420296: `while (Rn$2 = xlmlregex.exec(str$5)) switch (Rn$2[3] = Rn$2[3].replace(/_[\s\S]*$/, "")) {`
- L420563: `while (Rn$2 = xlmlregex.exec(str$5)) switch (Rn$2[3] = Rn$2[3].replace(/_[\s\S]*$/, "")) {`
- L427738: `var m$8 = res[0].exec(str$5);`
- L427743: `m$8 = res[1].exec(str$5);`
- L427758: `while (m$8 = res[0].exec(str$5)) {`
- L427761: `m$8 = res[1].exec(str$5);`
- L427779: `while (m$8 = res[0].exec(str$5)) {`
- L427784: `m$8 = res[1].exec(str$5);`
- L427801: `while (m$8 = res[0].exec(str$5)) {`
- L427804: `m$8 = res[1].exec(str$5);`
- L435805: `while (match$3 = re$13.exec(mark$1.buffer)) {`
- L436036: `if (YAML_DATE_REGEXP$1.exec(data$1) !== null) return true;`
- L436037: `if (YAML_TIMESTAMP_REGEXP$1.exec(data$1) !== null) return true;`
- L436042: `match$3 = YAML_DATE_REGEXP$1.exec(data$1);`
- L436043: `if (match$3 === null) match$3 = YAML_TIMESTAMP_REGEXP$1.exec(data$1);`
- L437165: `while (match$3 = lineRe.exec(string$10)) {`
- L437179: `while (match$3 = breakRe.exec(line$1)) {`
- L437628: `match$3 = /^([0-9]+)\.([0-9]+)$/.exec(args[0]);`
- L439303: `const c$8 = t$21.regex.exec(e$8);`
- L441553: `while ((match$3 = xmlReplacer.exec(str$5)) !== null) {`
- L441572: `while (match$3 = regex$3.exec(data$1)) {`
- L442710: `let m$8 = wordOrNewlineRe.exec(text$8);`
- L442716: `while ((m$8 = wordOrNewlineRe.exec(text$8)) !== null) if (m$8[0] === "\n") inlineTextBuilder.startNewLine();`
- L442727: `let m$8 = wordRe.exec(text$8);`
- L442732: `while ((m$8 = wordRe.exec(text$8)) !== null) inlineTextBuilder.pushWord(transform$4(m$8[0]), noWrap);`
- L442742: `let m$8 = this.newlineOrNonNewlineStringRe.exec(text$8);`
- L442748: `while ((m$8 = this.newlineOrNonNewlineStringRe.exec(text$8)) !== null) if (m$8[0] === "\n") inlineTextBuilder.startNewLine();`
- L442766: `while ((match$3 = this.newlineOrNonWhitespaceRe.exec(text$8)) !== null) if (match$3[0] === "\n") counter++;`
- L443266: `let i$19 = e$8.exec(t$20);`
- L443272: `n$8.push(s$9), i$19 = e$8.exec(t$20);`
- L443277: `return !(null == i$18.exec(t$20));`
- L444059: `const s$9 = V$5.exec(n$9);`
- L445162: `const match$3 = /^data:(?<type>[^,]*?),(?<data>[^#]*?)(?:#(?<hash>.*))?$/.exec(urlString);`
- L447685: `const matches$1 = /(?<socketPath>.+?):(?<path>.+)/.exec(`${url$5.pathname}${url$5.search}`);`
- L448880: `let match$3 = regex$3.exec(string$10);`
- L448887: `match$3 = regex$3.exec(string$10);`
- L448901: `const match$3 = regexName.exec(string$10);`
- L449476: `const match$3 = numRegex.exec(trimmedStr);`
- L451104: `var match$3 = /charset=([A-Za-z0-9_-]+)/.exec(blob$1.type);`
- L472026: `const { spawn: spawn$11 } = require("child_process");`
- L515594: `if ($exec(/^%?[^%]*%?$/, name$12) === null) throw new $SyntaxError("`%` may not be present anywhere but at the beginning and end of the intrinsic name");`
- L517454: `const match$3 = pattern.exec(navigator.userAgent);`
- L518809: `while ((match$3 = invalidSegmentPattern.exec(pathOnly)) !== null) invalidSegments.push({`
- L522824: `const si$2 = /^self-iteration-(\d+)$/.exec(tag);`
- L522826: `const dev = /^dev-(\d+)$/.exec(tag);`
- L525801: `while (match$3 = re$13.exec(mark$1.buffer)) {`
- L526224: `if (YAML_DATE_REGEXP.exec(data$1) !== null) return true;`
- L526225: `if (YAML_TIMESTAMP_REGEXP.exec(data$1) !== null) return true;`
- L526230: `match$3 = YAML_DATE_REGEXP.exec(data$1);`
- L526231: `if (match$3 === null) match$3 = YAML_TIMESTAMP_REGEXP.exec(data$1);`
- L526547: `match$3 = /^([0-9]+)\.([0-9]+)$/.exec(args[0]);`
- L527543: `while (match$3 = lineRe.exec(string$10)) {`
- L527557: `while (match$3 = breakRe.exec(line$1)) {`
- L528323: `while ((next = coerceRtlRegex.exec(version$15)) && (!match$3 || match$3.index + match$3[0].length !== version$15.length)) {`
- L529144: `var uid$2 = /[^.]+$/.exec(coreJsData$2 && coreJsData$2.keys && coreJsData$2.keys.IE_PROTO || "");`
- L530137: `if (currentChannel === null) tag = hrefRegExp.exec(latestRelease.element("link").attribute("href"))[1];`
- L530139: `const hrefElement = hrefRegExp.exec(element$3.element("link").attribute("href"));`
- L530156: `for (const element$3 of feed.getElements("entry")) if (hrefRegExp.exec(element$3.element("link").attribute("href"))[1] === tag) {`
- L530225: `const versionRelease = /\/tag\/v?([^/]+)$/.exec(release$1.element("link").attribute("href"))[1];`
- L530897: `const m$8 = /^multipart\/.+?\s*;\s*boundary=(?:"([^"]+)"|([^\s";]+))\s*$/i.exec(contentType$1);`
- L531765: `var child_process_1$5 = require("child_process");`
- L531841: `const { error: error$19, status, stdout, stderr } = (0, child_process_1$5.spawnSync)(cmd, args, {`
- L531867: `const p$6 = (0, child_process_1$5.spawn)(cmd, args, params);`
- L531921: `var child_process_1$4 = require("child_process");`
- L531992: `(0, child_process_1$4.execFileSync)("mv", [`
- L532005: `(0, child_process_1$4.execFileSync)(destination, [], { env: env$6 });`
- L532335: `var child_process_1$3 = require("child_process");`
- L532369: `isRosetta = (0, child_process_1$3.execFileSync)("sysctl", [sysctlRosettaInfoKey], { encoding: "utf8" }).includes(`${sysctlRosettaInfoKey}: 1`);`
- L532377: `const isArm = (0, child_process_1$3.execFileSync)("uname", ["-a"], { encoding: "utf8" }).includes("ARM");`
- L532540 [PS]: `var child_process_1$2 = require("child_process");`
- L532564 [PS]: `(0, child_process_1$2.execFile)(...preparePowerShellExec(`"Get-AuthenticodeSignature -LiteralPath '${tempUpdateFile}' | ConvertTo-Json -Compress"`, 20 * 1e3), (error$19, stdout, st`
- L532635 [PS]: `(0, child_process_1$2.execFileSync)(...preparePowerShellExec("ConvertTo-Json test", 10 * 1e3));`
- L535710: `var uid$2 = /[^.]+$/.exec(coreJsData && coreJsData.keys && coreJsData.keys.IE_PROTO || "");`
- L551960: `if (!BASE64_REGEX.exec(input)) throw new TypeError(`Invalid base64 string.`);`
- L553635: `const match$3 = RFC3339.exec(value);`
- L553649: `const match$3 = RFC3339_WITH_OFFSET$1.exec(value);`
- L553667: `let match$3 = IMF_FIXDATE$1.exec(value);`
- L553677: `match$3 = RFC_850_DATE$1.exec(value);`
- L553687: `match$3 = ASC_TIME$1.exec(value);`
- L553871: `const matches$1 = RFC3339_WITH_OFFSET.exec(value);`
- L553882: `const [, sign$7, offsetH, offsetM] = /([+-])(\d\d):(\d\d)/.exec(offsetStr) || [`
- L553904: `if (matches$1 = IMF_FIXDATE.exec(value)) [, day, month, year$1, hour, minute, second, fraction] = matches$1;`
- L553905: `else if (matches$1 = RFC_850_DATE.exec(value)) {`
- L553908: `} else if (matches$1 = ASC_TIME.exec(value)) [, month, day, hour, minute, second, fraction, year$1] = matches$1;`
- L561488: `const matches$1 = prefixKeyRegex.exec(sectionName);`
- L580089: `const execPromise = (0, util.promisify)(externalDataInterceptor?.getTokenRecord?.().exec ?? child_process.exec);`
- L585616: `while (part = parser$3.exec(query)) {`
- L585711: `var match$3 = protocolre.exec(address);`
- L585792: `} else if (index$4 = parse$37.exec(address)) {`
- L586054: `return splitPathRe.exec(filename).slice(1);`
- L586267: `const match$3 = re$13.exec(authHeader);`
- L594996: `var execAsync$3 = (0, util.promisify)(require("child_process").exec);`
- L595773: `const checkResult = (0, child_process.spawn)("which", [terminal], { stdio: "pipe" });`
- L603365: `while ((match$3 = attrsRegExp.exec(instruction.body)) !== null) attributes[match$3[1]] = match$3[2] || match$3[3] || match$3[4];`
- L612882: `const simplePath = simplePathPattern.exec(rest$1);`
- L612889: `let proto$4 = protocolPattern.exec(rest$1);`
- L612971: `let port$1 = portPattern.exec(host);`
- L613759: `const t$19 = QUOTE_RE.exec(text$8);`
- L615972: `while ((m$8 = re$13.exec(text$8)) !== null) {`
- L616040: `const m$8 = this.re.schema_at_start.exec(text$8);`
- L625084: `var execAsync$2 = (0, util.promisify)(child_process.exec);`
- L626917: `if (ct$2) res = /charset=([^;]*)/i.exec(ct$2);`
- L626919: `if (!res && str$5) res = /<meta.+?charset=(['"])(.+?)\1/i.exec(str$5);`
- L626921: `res = /<meta[\s]+?http-equiv=(['"])content-type\1[\s]+?content=(['"])(.+?)\2/i.exec(str$5);`
- L626923: `res = /<meta[\s]+?content=(['"])(.+?)\1[\s]+?http-equiv=(['"])content-type\3/i.exec(str$5);`
- L626926: `if (res) res = /charset=(.*)/i.exec(res.pop());`
- L626928: `if (!res && str$5) res = /<\?xml.+?encoding=(['"])(.+?)\1/i.exec(str$5);`
- L627038: `if (/^[a-zA-Z][a-zA-Z\d+\-.]*:/.exec(urlStr)) urlStr = new URL$4(urlStr).toString();`
- L632008: `const regexResult = (/* @__PURE__ */ new RegExp("max-age=([0-9]*)")).exec(cacheControl);`
- L633593: `const result$1 = /serviceAccounts\/(?<email>[^:]+):generateAccessToken$/.exec(this.serviceAccountImpersonationUrl);`
- L634172: `var childProcess$1 = require("child_process");`
- L634184: `const child = childProcess$1.spawn(this.commandComponents[0], this.commandComponents.slice(1), { env: {`
- L634462: `var child_process_1$1 = require("child_process");`
- L634643: `const targetPrincipal = (_c$7 = (_b$3 = /(?<target>[^/]+):(generateAccessToken|generateIdToken)$/.exec(json$3.service_account_impersonation_url)) === null || _b$3 === void 0 ? void`
- L634726: `(0, child_process_1$1.exec)("gcloud config config-helper --format json", (err$2, stdout) => {`
- L635357: `const currentPath = (0, node_child_process.execSync)("reg query \"HKCU\\Environment\" /v Path", { encoding: "utf-8" }).match(/Path\s+REG_\w+\s+(.*)/)?.[1]?.trim() || "";`
- L635359: `(0, node_child_process.execSync)(`reg add "HKCU\\Environment" /v Path /t REG_EXPAND_SZ /d "${currentPath ? `${currentPath};${binDir}` : binDir}" /f`);`
- L635360: `(0, node_child_process.execSync)("setx OPENCLAW_PATH_REFRESH \"\"");`
- L635364: `(0, node_child_process.execSync)(`reg add "HKCU\\Environment" /v Path /t REG_EXPAND_SZ /d "${binDir}" /f`);`
- L635379: `const newPath = ((0, node_child_process.execSync)("reg query \"HKCU\\Environment\" /v Path", { encoding: "utf-8" }).match(/Path\s+REG_\w+\s+(.*)/)?.[1]?.trim() || "").split(";").fi`
- L635380: `if (newPath) (0, node_child_process.execSync)(`reg add "HKCU\\Environment" /v Path /t REG_EXPAND_SZ /d "${newPath}" /f`);`
- L635381: `else (0, node_child_process.execSync)("reg delete \"HKCU\\Environment\" /v Path /f");`
- L635587: `const output = (0, node_child_process.execSync)(`netstat -ano | findstr ":${this.gatewayPort}"`, { encoding: "utf-8" });`
- L635594: `(0, node_child_process.execSync)(`taskkill /PID ${pid} /F`, { stdio: "ignore" });`
- L635598: `(0, node_child_process.execSync)("pkill -9 openclaw", { stdio: "ignore" });`
- L635993 [PS]: `execAsync$1 = (0, node_util.promisify)(node_child_process.exec);`
- L636089: `(0, node_child_process.exec)(`"${runBatPath}"`, { cwd: ovmsDir }, (error$19) => {`
- L636647: `while ((matches$1 = regExp.exec(str$5)) !== null) arr$1.push(matches$1);`
- L637287: `while (match$3 = tokensRE.exec(str$5)) tokens$1[match$3[1]] = match$3[2];`
- L637355: `if (utils_default.isRegExp(parser$3)) return parser$3.exec(value);`
- L638021: `const match$3 = /^([-+\w]{1,25})(:?\/\/|:)/.exec(url$5);`
- L638031: `const match$3 = DATA_URL_PATTERN.exec(uri$5);`
- L640546: `const subnet = constants$1.RE_SUBNET_STRING.exec(address);`
- L640890: `const subnet = constants6.RE_SUBNET_STRING.exec(address);`
- L640898: `const zone = constants6.RE_ZONE_STRING.exec(address);`
- L640926: `result$1 = constants6.RE_URL_WITH_PORT.exec(url$5);`
- L640936: `result$1 = constants6.RE_URL.exec(url$5);`
- L645108: `const parsedToken = parseHashWithOptions.exec(token$3);`
- L656455: `while (match$3 = regex$3.exec(string$10)) if (match$3[0].length > bestMatchLength) {`
- L677269: `const maxAge = /max-age=(?<maxAge>[0-9]+)/.exec(cacheControl)?.groups?.maxAge;`
- L678852: `return /serviceAccounts\/(?<email>[^:]+):generateAccessToken$/.exec(this.serviceAccountImpersonationUrl)?.groups?.email || null;`
- L679602: `var childProcess = require("child_process");`
- L679626: `const child = childProcess.spawn(this.commandComponents[0], this.commandComponents.slice(1), { env: {`
- L679892: `var child_process_1 = require("child_process");`
- L680086: `const targetPrincipal = /(?<target>[^/]+):(generateAccessToken|generateIdToken)$/.exec(json$3.service_account_impersonation_url)?.groups?.target;`
- L680175: `(0, child_process_1.exec)("gcloud config config-helper --format json", (err$2, stdout) => {`
- L690135: `while ((match$3 = invalidSegmentPattern.exec(pathOnly)) !== null) {`
- L702201: `const f$9 = u$33.agentName !== null ? /\(@(.+?) subagent\)/.exec(u$33.agentName) : null;`
- L703523: `return !Y(e$7) || !(t$19 = La.exec(e$7)) ? "" : t$19[1];`
- L704249: `for (l$6.b = n$8, l$6.e = s$8, n$8 += "", s$8 += "", (g$7 = ~s$8.indexOf("random(")) && (s$8 = jt(s$8)), o$6 && (b$7 = [n$8, s$8], o$6(b$7, e$7, t$19), n$8 = b$7[0], s$8 = b$7[1]),`
- L704972: `for (; u$33 = vt.exec(s$8);) m$8 = u$33[0], b$7 = s$8.substring(l$6, u$33.index), _$28 ? _$28 = (_$28 + 1) % 5 : (b$7.substr(-5) === "rgba(" || b$7.substr(-5) === "hsla(") && (_$28`
- L705300: `const m$8 = /^([A-Z]+)\s+(\S+)$/.exec(endpoint);`
- L705579: `const ses = /\b(ses_[A-Za-z0-9]+)\b/.exec(msg$3) ?? /\b(session_\d+_[A-Za-z0-9]+)\b/.exec(msg$3);`
- L705590: `sessionId: /\b(ses_[A-Za-z0-9]+)\b/.exec(line$1)?.[1] ?? null,`
- L705643: `const m$8 = /\]\[([a-z]+)\]/.exec(prefix$1);`
- L706429: `return this.spawn();`
- L706431: `spawn() {`
- L706815: `var execAsync = (0, node_util.promisify)(node_child_process.exec);`
- L707092: `var execFileAsync = (0, node_util.promisify)(node_child_process.execFile);`

### cherry-studio-v1.9/out-offset-200/proxy/index.js
- L262: `while ((matches = regExp.exec(str)) !== null) arr.push(matches);`
- L7760: `var match = EXTRACT_TYPE_REGEXP.exec(type);`
- L7778: `var match = EXTRACT_TYPE_REGEXP.exec(type);`
- L8469: `if ($exec(/^%?[^%]*%?$/, name$1) === null) throw new $SyntaxError("`%` may not be present anywhere but at the beginning and end of the intrinsic name");`
- L9198: `while (match = tokensRE.exec(str)) tokens[match[1]] = match[2];`
- L9266: `if (utils_default.isRegExp(parser)) return parser.exec(value);`
- L9492: `var match = /^(-?(?:\d+)?\.?\d+) *(milliseconds?|msecs?|ms|seconds?|secs?|s|minutes?|mins?|m|hours?|hrs?|h|days?|d|weeks?|w|years?|yrs?|y)?$/i.exec(str);`
- L10521: `const match = /^([-+\w]{1,25})(:?\/\/|:)/.exec(url$3);`
- L10531: `const match = DATA_URL_PATTERN.exec(uri);`
- L13046: `const subnet = constants$1.RE_SUBNET_STRING.exec(address);`
- L13390: `const subnet = constants6.RE_SUBNET_STRING.exec(address);`
- L13398: `const zone = constants6.RE_ZONE_STRING.exec(address);`
- L13426: `result = constants6.RE_URL_WITH_PORT.exec(url$3);`
- L13436: `result = constants6.RE_URL.exec(url$3);`
- L17608: `const parsedToken = parseHashWithOptions.exec(token);`
- L28955: `while (match = regex.exec(string)) if (match[0].length > bestMatchLength) {`

### cherry-studio-v1.9/out-offset-20000/main/index.js
- L44: `let node_child_process = require("node:child_process");`
- L70: `let child_process = require("child_process");`
- L7434: `var match$3 = /^(-?(?:\d+)?\.?\d+) *(milliseconds?|msecs?|ms|seconds?|secs?|s|minutes?|mins?|m|hours?|hrs?|h|days?|d|weeks?|w|years?|yrs?|y)?$/i.exec(str$5);`
- L15189: `return /^function\s+\w*\s*\(\s*\)\s*{\s+\[native code\]\s+}$/i.exec(Function.prototype.toString.call(f$9)) != null;`
- L15230: `var objType = pattern.exec(objString);`
- L16397: `var i$18, l$6, string$10 = config$6._i, match$3 = extendedIsoRegex.exec(string$10) || basicIsoRegex.exec(string$10), allowTime, dateFormat, timeFormat, tzFormat, isoDatesLen = isoD`
- L16400: `for (i$18 = 0, l$6 = isoDatesLen; i$18 < l$6; i$18++) if (isoDates[i$18][1].exec(match$3[1])) {`
- L16410: `for (i$18 = 0, l$6 = isoTimesLen; i$18 < l$6; i$18++) if (isoTimes[i$18][1].exec(match$3[3])) {`
- L16423: `if (match$3[4]) if (tzRegex.exec(match$3[4])) tzFormat = "Z";`
- L16471: `var match$3 = rfc2822.exec(preprocessRFC2822(config$6._i)), parsedArray;`
- L16483: `var matched = aspNetJsonRegex.exec(config$6._i);`
- L16900: `} else if (match$3 = aspNetRegex.exec(input)) {`
- L16910: `} else if (match$3 = isoRegex.exec(input)) {`
- L20147: `while ((next = coerceRtlRegex.exec(version$15)) && (!match$3 || match$3.index + match$3[0].length !== version$15.length)) {`
- L20932: `var m$8 = splitRootRe.exec(p$6);`
- L20944: `var result$1 = nextPartRe.exec(p$6);`
- L20992: `var m$8 = splitRootRe.exec(p$6);`
- L21010: `var result$1 = nextPartRe.exec(p$6);`
- L21859: `var result$1 = /^([a-zA-Z]:|[\\\/]{2}[^\\\/]+[\\\/]+[^\\\/]+)?([\\\/])?([\s\S]*?)$/.exec(path$144);`
- L46987: `var uid$2 = /[^.]+$/.exec(coreJsData$3 && coreJsData$3.keys && coreJsData$3.keys.IE_PROTO || "");`
- L48011: `var result$2 = new regexp.constructor(regexp.source, reFlags.exec(regexp));`
- L50216: `if (!separator.global) separator = RegExp$1(separator.source, toString$17(reFlags.exec(separator)) + "g");`
- L50218: `while (match$3 = separator.exec(substring$1)) var newEnd = match$3.index;`
- L51611: `const truncable = /^(\.?)(.*?)((?:\.[^.]+)?(?:\.tmp-\d{10}[a-f0-9]{6})?)$/.exec(basename$1);`
- L54151: `const matches$1 = RELATIVE_JSON_POINTER$1.exec($data);`
- L57361: `const matches$1 = DATE$2.exec(str$5);`
- L57376: `const matches$1 = TIME$2.exec(str$5);`
- L57386: `const a1 = TIME$2.exec(t1$1);`
- L57387: `const a2 = TIME$2.exec(t2$1);`
- L90768: `(0, node_child_process.execFileSync)(python, [`
- L90933: `const child = (0, child_process.spawn)(shellPath, commandArgs, {`
- L91051: `const nodeProcess = (0, child_process.spawn)(process.execPath, [installScriptPath], { env: {`
- L91100: `const child = (0, child_process.spawn)("where", [command], {`
- L91144: `const child = (0, child_process.spawn)("/bin/sh", [`
- L91205: `const paths$1 = (0, child_process.execFileSync)("where.exe", [name$12], {`
- L91243: `const resolvedPath$1 = (0, child_process.execFileSync)(misePath, ["which", name$12], {`
- L91270: `const firstLine = (0, child_process.execFileSync)("where.exe", ["mise"], {`
- L91300: `if (isWin && !command.toLowerCase().endsWith(".exe")) return (0, child_process.spawn)(command.includes(" ") && !command.startsWith("\"") ? `"${command}"` : command, args, {`
- L91304: `return (0, child_process.spawn)(command, args, baseOptions);`
- L103313: `const matches$1 = DATE$1.exec(str$5);`
- L103329: `const matches$1 = TIME$1.exec(str$5);`
- L103354: `const a1 = TIME$1.exec(t1$1);`
- L103355: `const a2 = TIME$1.exec(t2$1);`
- L107544: `const child = (0, child_process.spawn)(binaryPath, args, {`
- L111720: `const match$3 = TRACE_PARENT_REGEX$1.exec(traceParent);`
- L112253: `const match$3 = TRACE_PARENT_REGEX.exec(traceParent);`
- L116583: `while ((matches$1 = STYLE_REGEX.exec(style)) !== null) {`
- L119080: `var cp$1 = require("child_process");`
- L119085: `const spawned = cp$1.spawn(parsed.command, parsed.args, parsed.options);`
- L119139: `import_cross_spawn = /* @__PURE__ */ __toESM(require_cross_spawn(), 1);`
- L120153: `var childProcess$2 = require("child_process");`
- L120186: `const configMountPoint = /(?<!#.*)root\s*=\s*(?<mountPoint>.*)/g.exec(configContent);`
- L120267: `const subprocess = childProcess$2.spawn(command, cliArguments, childProcessOptions);`
- L126380: `let match$3 = first$1.exec(source);`
- L126386: `while (match$3 = line$1.exec(source)) {`
- L126397: `match$3 = last$2.exec(source);`
- L138815: `while ((match$3 = codePattern.exec(input)) !== null) {`
- L146813: `match$3 = search.exec(value);`
- L148273: `while (match$3 = expression.exec(value)) {`
- L148962: `while (match$3 = eol.exec(value)) {`
- L148989: `while (match$3 = expression.exec(value)) {`
- L149035: `while (match$3 = expression.exec(whole)) positions.push(match$3.index);`
- L149839: `let match$3 = find$5.exec(node$1.value);`
- L149864: `match$3 = find$5.exec(node$1.value);`
- L150018: `const trailExec = /[!"&'),.:;<>?\]}]+$/.exec(url$5);`
- L156650: `while ((match$3 = invalidSegmentPattern.exec(pathOnly)) !== null) invalidSegments.push({`
- L161760: `while ((result$1 = regex$3.exec(str$5)) !== null) segments.push({`
- L173410: `const matches$1 = /(?<colorString>[a-f\d]{6}|[a-f\d]{3})/i.exec(hex$2.toString(16));`
- L182401: `while ((match$3 = invalidSegmentPattern.exec(pathOnly)) !== null) invalidSegments.push({`
- L189746: `const match$3 = /```(xml)?(.*)```/s.exec(cleanedString);`
- L209281: `var match$3 = EXTRACT_TYPE_REGEXP.exec(type$4);`
- L209299: `var match$3 = EXTRACT_TYPE_REGEXP.exec(type$4);`
- L213590: `const match$3 = protocolRegex.exec(urlObject.pathname);`
- L213673: `const match$3 = /^data:(?<type>[^,]*?),(?<data>[^#]*?)(?:#(?<hash>.*))?$/.exec(urlString);`
- L214206: `const adapter$2 = options$1.adapter || /^[^:+]*/.exec(options$1.uri)[0];`
- L217412: `const matches$1 = /(?<socketPath>.+?):(?<path>.+)/.exec(`${url$5.pathname}${url$5.search}`);`
- L232687: `var jsUrl = new RegExp("^\\s*(" + ["app.launchURL", "window.open"].join("|").split(".").join("\\.") + ")\\((?:'|\")([^'\"]*)(?:'|\")(?:,\\s*(\\w+)\\)|\\))", "i").exec((0, _util$1.s`
- L232947: `} else if (m$8 = objRegExp.exec(token$3)) {`
- L243598: `var m$8 = /\.(\d*?)(?:9{5,20}|0{5,20})\d{0,2}(?:e(.+)|$)/.exec(value);`
- L280218: `var m$8 = /Mozilla\/5.0.*?rv:(\d+).*? Gecko/.exec(navigator.userAgent);`
- L283668: `var matches$1 = /bytes (\d+)-(\d+)\/(\d+)/.exec(rangeHeader);`
- L289082: `debug$33.deprecated("Promise.spawn()", "Promise.coroutine()");`
- L294083: `while (p$6 >= lineEnd && (m$8 = linePattern.exec(source))) {`
- L294487: `reg.exec(source);`
- L294488: `while (match$3 = reg.exec(source)) {`
- L296683: `var longFormMatch = /^\{(.*)\}(.*)$/.exec(name$12);`
- L304384: `var externalLinkResult = /\s*HYPERLINK "(.*)"/.exec(code$16);`
- L304386: `var internalLinkResult = /\s*HYPERLINK\s+\\l\s+"(.*)"/.exec(code$16);`
- L306735: `var result$1 = regex$3.exec(string$10);`
- L408797: `while (Rn$2 = xlmlregex.exec(str$5)) switch (Rn$2[3]) {`
- L411461: `while ((res = rtfre.exec(rowtf)) != null) {`
- L417430: `while (Rn$2 = xlmlregex.exec(str$5)) switch (Rn$2[3] = (raw_Rn3 = Rn$2[3]).toLowerCase()) {`
- L420296: `while (Rn$2 = xlmlregex.exec(str$5)) switch (Rn$2[3] = Rn$2[3].replace(/_[\s\S]*$/, "")) {`
- L420563: `while (Rn$2 = xlmlregex.exec(str$5)) switch (Rn$2[3] = Rn$2[3].replace(/_[\s\S]*$/, "")) {`
- L427738: `var m$8 = res[0].exec(str$5);`
- L427743: `m$8 = res[1].exec(str$5);`
- L427758: `while (m$8 = res[0].exec(str$5)) {`
- L427761: `m$8 = res[1].exec(str$5);`
- L427779: `while (m$8 = res[0].exec(str$5)) {`
- L427784: `m$8 = res[1].exec(str$5);`
- L427801: `while (m$8 = res[0].exec(str$5)) {`
- L427804: `m$8 = res[1].exec(str$5);`
- L435805: `while (match$3 = re$13.exec(mark$1.buffer)) {`
- L436036: `if (YAML_DATE_REGEXP$1.exec(data$1) !== null) return true;`
- L436037: `if (YAML_TIMESTAMP_REGEXP$1.exec(data$1) !== null) return true;`
- L436042: `match$3 = YAML_DATE_REGEXP$1.exec(data$1);`
- L436043: `if (match$3 === null) match$3 = YAML_TIMESTAMP_REGEXP$1.exec(data$1);`
- L437165: `while (match$3 = lineRe.exec(string$10)) {`
- L437179: `while (match$3 = breakRe.exec(line$1)) {`
- L437628: `match$3 = /^([0-9]+)\.([0-9]+)$/.exec(args[0]);`
- L439303: `const c$8 = t$21.regex.exec(e$8);`
- L441553: `while ((match$3 = xmlReplacer.exec(str$5)) !== null) {`
- L441572: `while (match$3 = regex$3.exec(data$1)) {`
- L442711: `let m$8 = wordOrNewlineRe.exec(text$8);`
- L442717: `while ((m$8 = wordOrNewlineRe.exec(text$8)) !== null) if (m$8[0] === "\n") inlineTextBuilder.startNewLine();`
- L442728: `let m$8 = wordRe.exec(text$8);`
- L442733: `while ((m$8 = wordRe.exec(text$8)) !== null) inlineTextBuilder.pushWord(transform$4(m$8[0]), noWrap);`
- L442743: `let m$8 = this.newlineOrNonNewlineStringRe.exec(text$8);`
- L442749: `while ((m$8 = this.newlineOrNonNewlineStringRe.exec(text$8)) !== null) if (m$8[0] === "\n") inlineTextBuilder.startNewLine();`
- L442767: `while ((match$3 = this.newlineOrNonWhitespaceRe.exec(text$8)) !== null) if (match$3[0] === "\n") counter++;`
- L443267: `let i$19 = e$8.exec(t$20);`
- L443273: `n$8.push(s$9), i$19 = e$8.exec(t$20);`
- L443278: `return !(null == i$18.exec(t$20));`
- L444060: `const s$9 = V$5.exec(n$9);`
- L445163: `const match$3 = /^data:(?<type>[^,]*?),(?<data>[^#]*?)(?:#(?<hash>.*))?$/.exec(urlString);`
- L447686: `const matches$1 = /(?<socketPath>.+?):(?<path>.+)/.exec(`${url$5.pathname}${url$5.search}`);`
- L448881: `let match$3 = regex$3.exec(string$10);`
- L448888: `match$3 = regex$3.exec(string$10);`
- L448902: `const match$3 = regexName.exec(string$10);`
- L449477: `const match$3 = numRegex.exec(trimmedStr);`
- L451105: `var match$3 = /charset=([A-Za-z0-9_-]+)/.exec(blob$1.type);`
- L472027: `const { spawn: spawn$11 } = require("child_process");`
- L515595: `if ($exec(/^%?[^%]*%?$/, name$12) === null) throw new $SyntaxError("`%` may not be present anywhere but at the beginning and end of the intrinsic name");`
- L517455: `const match$3 = pattern.exec(navigator.userAgent);`
- L518810: `while ((match$3 = invalidSegmentPattern.exec(pathOnly)) !== null) invalidSegments.push({`
- L522825: `const si$2 = /^self-iteration-(\d+)$/.exec(tag);`
- L522827: `const dev = /^dev-(\d+)$/.exec(tag);`
- L525802: `while (match$3 = re$13.exec(mark$1.buffer)) {`
- L526225: `if (YAML_DATE_REGEXP.exec(data$1) !== null) return true;`
- L526226: `if (YAML_TIMESTAMP_REGEXP.exec(data$1) !== null) return true;`
- L526231: `match$3 = YAML_DATE_REGEXP.exec(data$1);`
- L526232: `if (match$3 === null) match$3 = YAML_TIMESTAMP_REGEXP.exec(data$1);`
- L526548: `match$3 = /^([0-9]+)\.([0-9]+)$/.exec(args[0]);`
- L527544: `while (match$3 = lineRe.exec(string$10)) {`
- L527558: `while (match$3 = breakRe.exec(line$1)) {`
- L528324: `while ((next = coerceRtlRegex.exec(version$15)) && (!match$3 || match$3.index + match$3[0].length !== version$15.length)) {`
- L529145: `var uid$2 = /[^.]+$/.exec(coreJsData$2 && coreJsData$2.keys && coreJsData$2.keys.IE_PROTO || "");`
- L530138: `if (currentChannel === null) tag = hrefRegExp.exec(latestRelease.element("link").attribute("href"))[1];`
- L530140: `const hrefElement = hrefRegExp.exec(element$3.element("link").attribute("href"));`
- L530157: `for (const element$3 of feed.getElements("entry")) if (hrefRegExp.exec(element$3.element("link").attribute("href"))[1] === tag) {`
- L530226: `const versionRelease = /\/tag\/v?([^/]+)$/.exec(release$1.element("link").attribute("href"))[1];`
- L530898: `const m$8 = /^multipart\/.+?\s*;\s*boundary=(?:"([^"]+)"|([^\s";]+))\s*$/i.exec(contentType$1);`
- L531766: `var child_process_1$5 = require("child_process");`
- L531842: `const { error: error$19, status, stdout, stderr } = (0, child_process_1$5.spawnSync)(cmd, args, {`
- L531868: `const p$6 = (0, child_process_1$5.spawn)(cmd, args, params);`
- L531922: `var child_process_1$4 = require("child_process");`
- L531993: `(0, child_process_1$4.execFileSync)("mv", [`
- L532006: `(0, child_process_1$4.execFileSync)(destination, [], { env: env$6 });`
- L532336: `var child_process_1$3 = require("child_process");`
- L532370: `isRosetta = (0, child_process_1$3.execFileSync)("sysctl", [sysctlRosettaInfoKey], { encoding: "utf8" }).includes(`${sysctlRosettaInfoKey}: 1`);`
- L532378: `const isArm = (0, child_process_1$3.execFileSync)("uname", ["-a"], { encoding: "utf8" }).includes("ARM");`
- L532541 [PS]: `var child_process_1$2 = require("child_process");`
- L532565 [PS]: `(0, child_process_1$2.execFile)(...preparePowerShellExec(`"Get-AuthenticodeSignature -LiteralPath '${tempUpdateFile}' | ConvertTo-Json -Compress"`, 20 * 1e3), (error$19, stdout, st`
- L532636 [PS]: `(0, child_process_1$2.execFileSync)(...preparePowerShellExec("ConvertTo-Json test", 10 * 1e3));`
- L535711: `var uid$2 = /[^.]+$/.exec(coreJsData && coreJsData.keys && coreJsData.keys.IE_PROTO || "");`
- L551961: `if (!BASE64_REGEX.exec(input)) throw new TypeError(`Invalid base64 string.`);`
- L553634: `const match$3 = RFC3339.exec(value);`
- L553648: `const match$3 = RFC3339_WITH_OFFSET$1.exec(value);`
- L553666: `let match$3 = IMF_FIXDATE$1.exec(value);`
- L553676: `match$3 = RFC_850_DATE$1.exec(value);`
- L553686: `match$3 = ASC_TIME$1.exec(value);`
- L553870: `const matches$1 = RFC3339_WITH_OFFSET.exec(value);`
- L553881: `const [, sign$7, offsetH, offsetM] = /([+-])(\d\d):(\d\d)/.exec(offsetStr) || [`
- L553903: `if (matches$1 = IMF_FIXDATE.exec(value)) [, day, month, year$1, hour, minute, second, fraction] = matches$1;`
- L553904: `else if (matches$1 = RFC_850_DATE.exec(value)) {`
- L553907: `} else if (matches$1 = ASC_TIME.exec(value)) [, month, day, hour, minute, second, fraction, year$1] = matches$1;`
- L561488: `const matches$1 = prefixKeyRegex.exec(sectionName);`
- L580092: `const execPromise = (0, util.promisify)(externalDataInterceptor?.getTokenRecord?.().exec ?? child_process.exec);`
- L585615: `while (part = parser$3.exec(query)) {`
- L585710: `var match$3 = protocolre.exec(address);`
- L585791: `} else if (index$4 = parse$37.exec(address)) {`
- L586053: `return splitPathRe.exec(filename).slice(1);`
- L586266: `const match$3 = re$13.exec(authHeader);`
- L594995: `var execAsync$3 = (0, util.promisify)(require("child_process").exec);`
- L595772: `const checkResult = (0, child_process.spawn)("which", [terminal], { stdio: "pipe" });`
- L603364: `while ((match$3 = attrsRegExp.exec(instruction.body)) !== null) attributes[match$3[1]] = match$3[2] || match$3[3] || match$3[4];`
- L612881: `const simplePath = simplePathPattern.exec(rest$1);`
- L612888: `let proto$4 = protocolPattern.exec(rest$1);`
- L612970: `let port$1 = portPattern.exec(host);`
- L613758: `const t$19 = QUOTE_RE.exec(text$8);`
- L615971: `while ((m$8 = re$13.exec(text$8)) !== null) {`
- L616039: `const m$8 = this.re.schema_at_start.exec(text$8);`
- L625083: `var execAsync$2 = (0, util.promisify)(child_process.exec);`
- L626916: `if (ct$2) res = /charset=([^;]*)/i.exec(ct$2);`
- L626918: `if (!res && str$5) res = /<meta.+?charset=(['"])(.+?)\1/i.exec(str$5);`
- L626920: `res = /<meta[\s]+?http-equiv=(['"])content-type\1[\s]+?content=(['"])(.+?)\2/i.exec(str$5);`
- L626922: `res = /<meta[\s]+?content=(['"])(.+?)\1[\s]+?http-equiv=(['"])content-type\3/i.exec(str$5);`
- L626925: `if (res) res = /charset=(.*)/i.exec(res.pop());`
- L626927: `if (!res && str$5) res = /<\?xml.+?encoding=(['"])(.+?)\1/i.exec(str$5);`
- L627037: `if (/^[a-zA-Z][a-zA-Z\d+\-.]*:/.exec(urlStr)) urlStr = new URL$4(urlStr).toString();`
- L632007: `const regexResult = (/* @__PURE__ */ new RegExp("max-age=([0-9]*)")).exec(cacheControl);`
- L633592: `const result$1 = /serviceAccounts\/(?<email>[^:]+):generateAccessToken$/.exec(this.serviceAccountImpersonationUrl);`
- L634171: `var childProcess$1 = require("child_process");`
- L634183: `const child = childProcess$1.spawn(this.commandComponents[0], this.commandComponents.slice(1), { env: {`
- L634461: `var child_process_1$1 = require("child_process");`
- L634642: `const targetPrincipal = (_c$7 = (_b$3 = /(?<target>[^/]+):(generateAccessToken|generateIdToken)$/.exec(json$3.service_account_impersonation_url)) === null || _b$3 === void 0 ? void`
- L634725: `(0, child_process_1$1.exec)("gcloud config config-helper --format json", (err$2, stdout) => {`
- L635356: `const currentPath = (0, node_child_process.execSync)("reg query \"HKCU\\Environment\" /v Path", { encoding: "utf-8" }).match(/Path\s+REG_\w+\s+(.*)/)?.[1]?.trim() || "";`
- L635358: `(0, node_child_process.execSync)(`reg add "HKCU\\Environment" /v Path /t REG_EXPAND_SZ /d "${currentPath ? `${currentPath};${binDir}` : binDir}" /f`);`
- L635359: `(0, node_child_process.execSync)("setx OPENCLAW_PATH_REFRESH \"\"");`
- L635363: `(0, node_child_process.execSync)(`reg add "HKCU\\Environment" /v Path /t REG_EXPAND_SZ /d "${binDir}" /f`);`
- L635378: `const newPath = ((0, node_child_process.execSync)("reg query \"HKCU\\Environment\" /v Path", { encoding: "utf-8" }).match(/Path\s+REG_\w+\s+(.*)/)?.[1]?.trim() || "").split(";").fi`
- L635379: `if (newPath) (0, node_child_process.execSync)(`reg add "HKCU\\Environment" /v Path /t REG_EXPAND_SZ /d "${newPath}" /f`);`
- L635380: `else (0, node_child_process.execSync)("reg delete \"HKCU\\Environment\" /v Path /f");`
- L635586: `const output = (0, node_child_process.execSync)(`netstat -ano | findstr ":${this.gatewayPort}"`, { encoding: "utf-8" });`
- L635593: `(0, node_child_process.execSync)(`taskkill /PID ${pid} /F`, { stdio: "ignore" });`
- L635597: `(0, node_child_process.execSync)("pkill -9 openclaw", { stdio: "ignore" });`
- L635992 [PS]: `execAsync$1 = (0, node_util.promisify)(node_child_process.exec);`
- L636088: `(0, node_child_process.exec)(`"${runBatPath}"`, { cwd: ovmsDir }, (error$19) => {`
- L636646: `while ((matches$1 = regExp.exec(str$5)) !== null) arr$1.push(matches$1);`
- L637286: `while (match$3 = tokensRE.exec(str$5)) tokens$1[match$3[1]] = match$3[2];`
- L637354: `if (utils_default.isRegExp(parser$3)) return parser$3.exec(value);`
- L638020: `const match$3 = /^([-+\w]{1,25})(:?\/\/|:)/.exec(url$5);`
- L638030: `const match$3 = DATA_URL_PATTERN.exec(uri$5);`
- L640545: `const subnet = constants$1.RE_SUBNET_STRING.exec(address);`
- L640889: `const subnet = constants6.RE_SUBNET_STRING.exec(address);`
- L640897: `const zone = constants6.RE_ZONE_STRING.exec(address);`
- L640925: `result$1 = constants6.RE_URL_WITH_PORT.exec(url$5);`
- L640935: `result$1 = constants6.RE_URL.exec(url$5);`
- L645107: `const parsedToken = parseHashWithOptions.exec(token$3);`
- L656454: `while (match$3 = regex$3.exec(string$10)) if (match$3[0].length > bestMatchLength) {`
- L677268: `const maxAge = /max-age=(?<maxAge>[0-9]+)/.exec(cacheControl)?.groups?.maxAge;`
- L678851: `return /serviceAccounts\/(?<email>[^:]+):generateAccessToken$/.exec(this.serviceAccountImpersonationUrl)?.groups?.email || null;`
- L679601: `var childProcess = require("child_process");`
- L679625: `const child = childProcess.spawn(this.commandComponents[0], this.commandComponents.slice(1), { env: {`
- L679891: `var child_process_1 = require("child_process");`
- L680085: `const targetPrincipal = /(?<target>[^/]+):(generateAccessToken|generateIdToken)$/.exec(json$3.service_account_impersonation_url)?.groups?.target;`
- L680174: `(0, child_process_1.exec)("gcloud config config-helper --format json", (err$2, stdout) => {`
- L690134: `while ((match$3 = invalidSegmentPattern.exec(pathOnly)) !== null) {`
- L702200: `const f$9 = u$33.agentName !== null ? /\(@(.+?) subagent\)/.exec(u$33.agentName) : null;`
- L703522: `return !Y(e$7) || !(t$19 = La.exec(e$7)) ? "" : t$19[1];`
- L704248: `for (l$6.b = n$8, l$6.e = s$8, n$8 += "", s$8 += "", (g$7 = ~s$8.indexOf("random(")) && (s$8 = jt(s$8)), o$6 && (b$7 = [n$8, s$8], o$6(b$7, e$7, t$19), n$8 = b$7[0], s$8 = b$7[1]),`
- L704971: `for (; u$33 = vt.exec(s$8);) m$8 = u$33[0], b$7 = s$8.substring(l$6, u$33.index), _$28 ? _$28 = (_$28 + 1) % 5 : (b$7.substr(-5) === "rgba(" || b$7.substr(-5) === "hsla(") && (_$28`
- L705299: `const m$8 = /^([A-Z]+)\s+(\S+)$/.exec(endpoint);`
- L705578: `const ses = /\b(ses_[A-Za-z0-9]+)\b/.exec(msg$3) ?? /\b(session_\d+_[A-Za-z0-9]+)\b/.exec(msg$3);`
- L705589: `sessionId: /\b(ses_[A-Za-z0-9]+)\b/.exec(line$1)?.[1] ?? null,`
- L705642: `const m$8 = /\]\[([a-z]+)\]/.exec(prefix$1);`
- L706428: `return this.spawn();`
- L706430: `spawn() {`
- L706814: `var execAsync = (0, node_util.promisify)(node_child_process.exec);`
- L707091: `var execFileAsync = (0, node_util.promisify)(node_child_process.execFile);`

### cherry-studio-v1.9/out-offset-20000/proxy/index.js
- L262: `while ((matches = regExp.exec(str)) !== null) arr.push(matches);`
- L7760: `var match = EXTRACT_TYPE_REGEXP.exec(type);`
- L7778: `var match = EXTRACT_TYPE_REGEXP.exec(type);`
- L8469: `if ($exec(/^%?[^%]*%?$/, name$1) === null) throw new $SyntaxError("`%` may not be present anywhere but at the beginning and end of the intrinsic name");`
- L9198: `while (match = tokensRE.exec(str)) tokens[match[1]] = match[2];`
- L9266: `if (utils_default.isRegExp(parser)) return parser.exec(value);`
- L9492: `var match = /^(-?(?:\d+)?\.?\d+) *(milliseconds?|msecs?|ms|seconds?|secs?|s|minutes?|mins?|m|hours?|hrs?|h|days?|d|weeks?|w|years?|yrs?|y)?$/i.exec(str);`
- L10521: `const match = /^([-+\w]{1,25})(:?\/\/|:)/.exec(url$3);`
- L10531: `const match = DATA_URL_PATTERN.exec(uri);`
- L13046: `const subnet = constants$1.RE_SUBNET_STRING.exec(address);`
- L13390: `const subnet = constants6.RE_SUBNET_STRING.exec(address);`
- L13398: `const zone = constants6.RE_ZONE_STRING.exec(address);`
- L13426: `result = constants6.RE_URL_WITH_PORT.exec(url$3);`
- L13436: `result = constants6.RE_URL.exec(url$3);`
- L17608: `const parsedToken = parseHashWithOptions.exec(token);`
- L28955: `while (match = regex.exec(string)) if (match[0].length > bestMatchLength) {`

### cherry-studio-v1.9/out-offset-20100/main/index.js
- L44: `let node_child_process = require("node:child_process");`
- L70: `let child_process = require("child_process");`
- L7411: `var match$3 = /^(-?(?:\d+)?\.?\d+) *(milliseconds?|msecs?|ms|seconds?|secs?|s|minutes?|mins?|m|hours?|hrs?|h|days?|d|weeks?|w|years?|yrs?|y)?$/i.exec(str$5);`
- L15166: `return /^function\s+\w*\s*\(\s*\)\s*{\s+\[native code\]\s+}$/i.exec(Function.prototype.toString.call(f$9)) != null;`
- L15207: `var objType = pattern.exec(objString);`
- L16374: `var i$18, l$6, string$10 = config$6._i, match$3 = extendedIsoRegex.exec(string$10) || basicIsoRegex.exec(string$10), allowTime, dateFormat, timeFormat, tzFormat, isoDatesLen = isoD`
- L16377: `for (i$18 = 0, l$6 = isoDatesLen; i$18 < l$6; i$18++) if (isoDates[i$18][1].exec(match$3[1])) {`
- L16387: `for (i$18 = 0, l$6 = isoTimesLen; i$18 < l$6; i$18++) if (isoTimes[i$18][1].exec(match$3[3])) {`
- L16400: `if (match$3[4]) if (tzRegex.exec(match$3[4])) tzFormat = "Z";`
- L16448: `var match$3 = rfc2822.exec(preprocessRFC2822(config$6._i)), parsedArray;`
- L16460: `var matched = aspNetJsonRegex.exec(config$6._i);`
- L16877: `} else if (match$3 = aspNetRegex.exec(input)) {`
- L16887: `} else if (match$3 = isoRegex.exec(input)) {`
- L20124: `while ((next = coerceRtlRegex.exec(version$15)) && (!match$3 || match$3.index + match$3[0].length !== version$15.length)) {`
- L20909: `var m$8 = splitRootRe.exec(p$6);`
- L20921: `var result$1 = nextPartRe.exec(p$6);`
- L20969: `var m$8 = splitRootRe.exec(p$6);`
- L20987: `var result$1 = nextPartRe.exec(p$6);`
- L21836: `var result$1 = /^([a-zA-Z]:|[\\\/]{2}[^\\\/]+[\\\/]+[^\\\/]+)?([\\\/])?([\s\S]*?)$/.exec(path$144);`
- L46964: `var uid$2 = /[^.]+$/.exec(coreJsData$3 && coreJsData$3.keys && coreJsData$3.keys.IE_PROTO || "");`
- L47988: `var result$2 = new regexp.constructor(regexp.source, reFlags.exec(regexp));`
- L50193: `if (!separator.global) separator = RegExp$1(separator.source, toString$17(reFlags.exec(separator)) + "g");`
- L50195: `while (match$3 = separator.exec(substring$1)) var newEnd = match$3.index;`
- L51588: `const truncable = /^(\.?)(.*?)((?:\.[^.]+)?(?:\.tmp-\d{10}[a-f0-9]{6})?)$/.exec(basename$1);`
- L54128: `const matches$1 = RELATIVE_JSON_POINTER$1.exec($data);`
- L57338: `const matches$1 = DATE$2.exec(str$5);`
- L57353: `const matches$1 = TIME$2.exec(str$5);`
- L57363: `const a1 = TIME$2.exec(t1$1);`
- L57364: `const a2 = TIME$2.exec(t2$1);`
- L90697: `(0, node_child_process.execFileSync)(python, [`
- L90862: `const child = (0, child_process.spawn)(shellPath, commandArgs, {`
- L90980: `const nodeProcess = (0, child_process.spawn)(process.execPath, [installScriptPath], { env: {`
- L91029: `const child = (0, child_process.spawn)("where", [command], {`
- L91073: `const child = (0, child_process.spawn)("/bin/sh", [`
- L91134: `const paths$1 = (0, child_process.execFileSync)("where.exe", [name$12], {`
- L91172: `const resolvedPath$1 = (0, child_process.execFileSync)(misePath, ["which", name$12], {`
- L91199: `const firstLine = (0, child_process.execFileSync)("where.exe", ["mise"], {`
- L91229: `if (isWin && !command.toLowerCase().endsWith(".exe")) return (0, child_process.spawn)(command.includes(" ") && !command.startsWith("\"") ? `"${command}"` : command, args, {`
- L91233: `return (0, child_process.spawn)(command, args, baseOptions);`
- L103244: `const matches$1 = DATE$1.exec(str$5);`
- L103260: `const matches$1 = TIME$1.exec(str$5);`
- L103285: `const a1 = TIME$1.exec(t1$1);`
- L103286: `const a2 = TIME$1.exec(t2$1);`
- L107475: `const child = (0, child_process.spawn)(binaryPath, args, {`
- L111651: `const match$3 = TRACE_PARENT_REGEX$1.exec(traceParent);`
- L112184: `const match$3 = TRACE_PARENT_REGEX.exec(traceParent);`
- L116514: `while ((matches$1 = STYLE_REGEX.exec(style)) !== null) {`
- L119011: `var cp$1 = require("child_process");`
- L119016: `const spawned = cp$1.spawn(parsed.command, parsed.args, parsed.options);`
- L119070: `import_cross_spawn = /* @__PURE__ */ __toESM(require_cross_spawn(), 1);`
- L120084: `var childProcess$2 = require("child_process");`
- L120117: `const configMountPoint = /(?<!#.*)root\s*=\s*(?<mountPoint>.*)/g.exec(configContent);`
- L120198: `const subprocess = childProcess$2.spawn(command, cliArguments, childProcessOptions);`
- L126311: `let match$3 = first$1.exec(source);`
- L126317: `while (match$3 = line$1.exec(source)) {`
- L126328: `match$3 = last$2.exec(source);`
- L138700: `while ((match$3 = codePattern.exec(input)) !== null) {`
- L146698: `match$3 = search.exec(value);`
- L148158: `while (match$3 = expression.exec(value)) {`
- L148847: `while (match$3 = eol.exec(value)) {`
- L148874: `while (match$3 = expression.exec(value)) {`
- L148920: `while (match$3 = expression.exec(whole)) positions.push(match$3.index);`
- L149724: `let match$3 = find$5.exec(node$1.value);`
- L149749: `match$3 = find$5.exec(node$1.value);`
- L149903: `const trailExec = /[!"&'),.:;<>?\]}]+$/.exec(url$5);`
- L156535: `while ((match$3 = invalidSegmentPattern.exec(pathOnly)) !== null) invalidSegments.push({`
- L161645: `while ((result$1 = regex$3.exec(str$5)) !== null) segments.push({`
- L173295: `const matches$1 = /(?<colorString>[a-f\d]{6}|[a-f\d]{3})/i.exec(hex$2.toString(16));`
- L182286: `while ((match$3 = invalidSegmentPattern.exec(pathOnly)) !== null) invalidSegments.push({`
- L189631: `const match$3 = /```(xml)?(.*)```/s.exec(cleanedString);`
- L209166: `var match$3 = EXTRACT_TYPE_REGEXP.exec(type$4);`
- L209184: `var match$3 = EXTRACT_TYPE_REGEXP.exec(type$4);`
- L213475: `const match$3 = protocolRegex.exec(urlObject.pathname);`
- L213558: `const match$3 = /^data:(?<type>[^,]*?),(?<data>[^#]*?)(?:#(?<hash>.*))?$/.exec(urlString);`
- L214091: `const adapter$2 = options$1.adapter || /^[^:+]*/.exec(options$1.uri)[0];`
- L217297: `const matches$1 = /(?<socketPath>.+?):(?<path>.+)/.exec(`${url$5.pathname}${url$5.search}`);`
- L232572: `var jsUrl = new RegExp("^\\s*(" + ["app.launchURL", "window.open"].join("|").split(".").join("\\.") + ")\\((?:'|\")([^'\"]*)(?:'|\")(?:,\\s*(\\w+)\\)|\\))", "i").exec((0, _util$1.s`
- L232832: `} else if (m$8 = objRegExp.exec(token$3)) {`
- L243483: `var m$8 = /\.(\d*?)(?:9{5,20}|0{5,20})\d{0,2}(?:e(.+)|$)/.exec(value);`
- L280103: `var m$8 = /Mozilla\/5.0.*?rv:(\d+).*? Gecko/.exec(navigator.userAgent);`
- L283553: `var matches$1 = /bytes (\d+)-(\d+)\/(\d+)/.exec(rangeHeader);`
- L288967: `debug$33.deprecated("Promise.spawn()", "Promise.coroutine()");`
- L293968: `while (p$6 >= lineEnd && (m$8 = linePattern.exec(source))) {`
- L294372: `reg.exec(source);`
- L294373: `while (match$3 = reg.exec(source)) {`
- L296568: `var longFormMatch = /^\{(.*)\}(.*)$/.exec(name$12);`
- L304269: `var externalLinkResult = /\s*HYPERLINK "(.*)"/.exec(code$16);`
- L304271: `var internalLinkResult = /\s*HYPERLINK\s+\\l\s+"(.*)"/.exec(code$16);`
- L306620: `var result$1 = regex$3.exec(string$10);`
- L408682: `while (Rn$2 = xlmlregex.exec(str$5)) switch (Rn$2[3]) {`
- L411346: `while ((res = rtfre.exec(rowtf)) != null) {`
- L417315: `while (Rn$2 = xlmlregex.exec(str$5)) switch (Rn$2[3] = (raw_Rn3 = Rn$2[3]).toLowerCase()) {`
- L420181: `while (Rn$2 = xlmlregex.exec(str$5)) switch (Rn$2[3] = Rn$2[3].replace(/_[\s\S]*$/, "")) {`
- L420448: `while (Rn$2 = xlmlregex.exec(str$5)) switch (Rn$2[3] = Rn$2[3].replace(/_[\s\S]*$/, "")) {`
- L427623: `var m$8 = res[0].exec(str$5);`
- L427628: `m$8 = res[1].exec(str$5);`
- L427643: `while (m$8 = res[0].exec(str$5)) {`
- L427646: `m$8 = res[1].exec(str$5);`
- L427664: `while (m$8 = res[0].exec(str$5)) {`
- L427669: `m$8 = res[1].exec(str$5);`
- L427686: `while (m$8 = res[0].exec(str$5)) {`
- L427689: `m$8 = res[1].exec(str$5);`
- L435690: `while (match$3 = re$13.exec(mark$1.buffer)) {`
- L435921: `if (YAML_DATE_REGEXP$1.exec(data$1) !== null) return true;`
- L435922: `if (YAML_TIMESTAMP_REGEXP$1.exec(data$1) !== null) return true;`
- L435927: `match$3 = YAML_DATE_REGEXP$1.exec(data$1);`
- L435928: `if (match$3 === null) match$3 = YAML_TIMESTAMP_REGEXP$1.exec(data$1);`
- L437050: `while (match$3 = lineRe.exec(string$10)) {`
- L437064: `while (match$3 = breakRe.exec(line$1)) {`
- L437513: `match$3 = /^([0-9]+)\.([0-9]+)$/.exec(args[0]);`
- L439188: `const c$8 = t$21.regex.exec(e$8);`
- L441438: `while ((match$3 = xmlReplacer.exec(str$5)) !== null) {`
- L441457: `while (match$3 = regex$3.exec(data$1)) {`
- L442586: `let m$8 = wordOrNewlineRe.exec(text$8);`
- L442592: `while ((m$8 = wordOrNewlineRe.exec(text$8)) !== null) if (m$8[0] === "\n") inlineTextBuilder.startNewLine();`
- L442603: `let m$8 = wordRe.exec(text$8);`
- L442608: `while ((m$8 = wordRe.exec(text$8)) !== null) inlineTextBuilder.pushWord(transform$4(m$8[0]), noWrap);`
- L442618: `let m$8 = this.newlineOrNonNewlineStringRe.exec(text$8);`
- L442624: `while ((m$8 = this.newlineOrNonNewlineStringRe.exec(text$8)) !== null) if (m$8[0] === "\n") inlineTextBuilder.startNewLine();`
- L442642: `while ((match$3 = this.newlineOrNonWhitespaceRe.exec(text$8)) !== null) if (match$3[0] === "\n") counter++;`
- L443142: `let i$19 = e$8.exec(t$20);`
- L443148: `n$8.push(s$9), i$19 = e$8.exec(t$20);`
- L443153: `return !(null == i$18.exec(t$20));`
- L443935: `const s$9 = V$5.exec(n$9);`
- L445038: `const match$3 = /^data:(?<type>[^,]*?),(?<data>[^#]*?)(?:#(?<hash>.*))?$/.exec(urlString);`
- L447561: `const matches$1 = /(?<socketPath>.+?):(?<path>.+)/.exec(`${url$5.pathname}${url$5.search}`);`
- L448756: `let match$3 = regex$3.exec(string$10);`
- L448763: `match$3 = regex$3.exec(string$10);`
- L448777: `const match$3 = regexName.exec(string$10);`
- L449352: `const match$3 = numRegex.exec(trimmedStr);`
- L450980: `var match$3 = /charset=([A-Za-z0-9_-]+)/.exec(blob$1.type);`
- L471902: `const { spawn: spawn$11 } = require("child_process");`
- L515470: `if ($exec(/^%?[^%]*%?$/, name$12) === null) throw new $SyntaxError("`%` may not be present anywhere but at the beginning and end of the intrinsic name");`
- L517330: `const match$3 = pattern.exec(navigator.userAgent);`
- L518685: `while ((match$3 = invalidSegmentPattern.exec(pathOnly)) !== null) invalidSegments.push({`
- L525534: `while (match$3 = re$13.exec(mark$1.buffer)) {`
- L525957: `if (YAML_DATE_REGEXP.exec(data$1) !== null) return true;`
- L525958: `if (YAML_TIMESTAMP_REGEXP.exec(data$1) !== null) return true;`
- L525963: `match$3 = YAML_DATE_REGEXP.exec(data$1);`
- L525964: `if (match$3 === null) match$3 = YAML_TIMESTAMP_REGEXP.exec(data$1);`
- L526280: `match$3 = /^([0-9]+)\.([0-9]+)$/.exec(args[0]);`
- L527276: `while (match$3 = lineRe.exec(string$10)) {`
- L527290: `while (match$3 = breakRe.exec(line$1)) {`
- L528056: `while ((next = coerceRtlRegex.exec(version$15)) && (!match$3 || match$3.index + match$3[0].length !== version$15.length)) {`
- L528877: `var uid$2 = /[^.]+$/.exec(coreJsData$2 && coreJsData$2.keys && coreJsData$2.keys.IE_PROTO || "");`
- L529870: `if (currentChannel === null) tag = hrefRegExp.exec(latestRelease.element("link").attribute("href"))[1];`
- L529872: `const hrefElement = hrefRegExp.exec(element$3.element("link").attribute("href"));`
- L529889: `for (const element$3 of feed.getElements("entry")) if (hrefRegExp.exec(element$3.element("link").attribute("href"))[1] === tag) {`
- L529958: `const versionRelease = /\/tag\/v?([^/]+)$/.exec(release$1.element("link").attribute("href"))[1];`
- L530630: `const m$8 = /^multipart\/.+?\s*;\s*boundary=(?:"([^"]+)"|([^\s";]+))\s*$/i.exec(contentType$1);`
- L531498: `var child_process_1$5 = require("child_process");`
- L531574: `const { error: error$19, status, stdout, stderr } = (0, child_process_1$5.spawnSync)(cmd, args, {`
- L531600: `const p$6 = (0, child_process_1$5.spawn)(cmd, args, params);`
- L531654: `var child_process_1$4 = require("child_process");`
- L531725: `(0, child_process_1$4.execFileSync)("mv", [`
- L531738: `(0, child_process_1$4.execFileSync)(destination, [], { env: env$6 });`
- L532068: `var child_process_1$3 = require("child_process");`
- L532102: `isRosetta = (0, child_process_1$3.execFileSync)("sysctl", [sysctlRosettaInfoKey], { encoding: "utf8" }).includes(`${sysctlRosettaInfoKey}: 1`);`
- L532110: `const isArm = (0, child_process_1$3.execFileSync)("uname", ["-a"], { encoding: "utf8" }).includes("ARM");`
- L532273 [PS]: `var child_process_1$2 = require("child_process");`
- L532297 [PS]: `(0, child_process_1$2.execFile)(...preparePowerShellExec(`"Get-AuthenticodeSignature -LiteralPath '${tempUpdateFile}' | ConvertTo-Json -Compress"`, 20 * 1e3), (error$19, stdout, st`
- L532368 [PS]: `(0, child_process_1$2.execFileSync)(...preparePowerShellExec("ConvertTo-Json test", 10 * 1e3));`
- L535443: `var uid$2 = /[^.]+$/.exec(coreJsData && coreJsData.keys && coreJsData.keys.IE_PROTO || "");`
- L551697: `if (!BASE64_REGEX.exec(input)) throw new TypeError(`Invalid base64 string.`);`
- L553372: `const match$3 = RFC3339.exec(value);`
- L553386: `const match$3 = RFC3339_WITH_OFFSET$1.exec(value);`
- L553404: `let match$3 = IMF_FIXDATE$1.exec(value);`
- L553414: `match$3 = RFC_850_DATE$1.exec(value);`
- L553424: `match$3 = ASC_TIME$1.exec(value);`
- L553608: `const matches$1 = RFC3339_WITH_OFFSET.exec(value);`
- L553619: `const [, sign$7, offsetH, offsetM] = /([+-])(\d\d):(\d\d)/.exec(offsetStr) || [`
- L553641: `if (matches$1 = IMF_FIXDATE.exec(value)) [, day, month, year$1, hour, minute, second, fraction] = matches$1;`
- L553642: `else if (matches$1 = RFC_850_DATE.exec(value)) {`
- L553645: `} else if (matches$1 = ASC_TIME.exec(value)) [, month, day, hour, minute, second, fraction, year$1] = matches$1;`
- L561235: `const matches$1 = prefixKeyRegex.exec(sectionName);`
- L579830: `const execPromise = (0, util.promisify)(externalDataInterceptor?.getTokenRecord?.().exec ?? child_process.exec);`
- L585355: `while (part = parser$3.exec(query)) {`
- L585450: `var match$3 = protocolre.exec(address);`
- L585531: `} else if (index$4 = parse$37.exec(address)) {`
- L585793: `return splitPathRe.exec(filename).slice(1);`
- L586006: `const match$3 = re$13.exec(authHeader);`
- L594735: `var execAsync$3 = (0, util.promisify)(require("child_process").exec);`
- L595512: `const checkResult = (0, child_process.spawn)("which", [terminal], { stdio: "pipe" });`
- L603104: `while ((match$3 = attrsRegExp.exec(instruction.body)) !== null) attributes[match$3[1]] = match$3[2] || match$3[3] || match$3[4];`
- L612621: `const simplePath = simplePathPattern.exec(rest$1);`
- L612628: `let proto$4 = protocolPattern.exec(rest$1);`
- L612710: `let port$1 = portPattern.exec(host);`
- L613498: `const t$19 = QUOTE_RE.exec(text$8);`
- L615711: `while ((m$8 = re$13.exec(text$8)) !== null) {`
- L615779: `const m$8 = this.re.schema_at_start.exec(text$8);`
- L624823: `var execAsync$2 = (0, util.promisify)(child_process.exec);`
- L626656: `if (ct$2) res = /charset=([^;]*)/i.exec(ct$2);`
- L626658: `if (!res && str$5) res = /<meta.+?charset=(['"])(.+?)\1/i.exec(str$5);`
- L626660: `res = /<meta[\s]+?http-equiv=(['"])content-type\1[\s]+?content=(['"])(.+?)\2/i.exec(str$5);`
- L626662: `res = /<meta[\s]+?content=(['"])(.+?)\1[\s]+?http-equiv=(['"])content-type\3/i.exec(str$5);`
- L626665: `if (res) res = /charset=(.*)/i.exec(res.pop());`
- L626667: `if (!res && str$5) res = /<\?xml.+?encoding=(['"])(.+?)\1/i.exec(str$5);`
- L626777: `if (/^[a-zA-Z][a-zA-Z\d+\-.]*:/.exec(urlStr)) urlStr = new URL$4(urlStr).toString();`
- L631747: `const regexResult = (/* @__PURE__ */ new RegExp("max-age=([0-9]*)")).exec(cacheControl);`
- L633332: `const result$1 = /serviceAccounts\/(?<email>[^:]+):generateAccessToken$/.exec(this.serviceAccountImpersonationUrl);`
- L633911: `var childProcess$1 = require("child_process");`
- L633923: `const child = childProcess$1.spawn(this.commandComponents[0], this.commandComponents.slice(1), { env: {`
- L634201: `var child_process_1$1 = require("child_process");`
- L634382: `const targetPrincipal = (_c$7 = (_b$3 = /(?<target>[^/]+):(generateAccessToken|generateIdToken)$/.exec(json$3.service_account_impersonation_url)) === null || _b$3 === void 0 ? void`
- L634465: `(0, child_process_1$1.exec)("gcloud config config-helper --format json", (err$2, stdout) => {`
- L635096: `const currentPath = (0, node_child_process.execSync)("reg query \"HKCU\\Environment\" /v Path", { encoding: "utf-8" }).match(/Path\s+REG_\w+\s+(.*)/)?.[1]?.trim() || "";`
- L635098: `(0, node_child_process.execSync)(`reg add "HKCU\\Environment" /v Path /t REG_EXPAND_SZ /d "${currentPath ? `${currentPath};${binDir}` : binDir}" /f`);`
- L635099: `(0, node_child_process.execSync)("setx OPENCLAW_PATH_REFRESH \"\"");`
- L635103: `(0, node_child_process.execSync)(`reg add "HKCU\\Environment" /v Path /t REG_EXPAND_SZ /d "${binDir}" /f`);`
- L635118: `const newPath = ((0, node_child_process.execSync)("reg query \"HKCU\\Environment\" /v Path", { encoding: "utf-8" }).match(/Path\s+REG_\w+\s+(.*)/)?.[1]?.trim() || "").split(";").fi`
- L635119: `if (newPath) (0, node_child_process.execSync)(`reg add "HKCU\\Environment" /v Path /t REG_EXPAND_SZ /d "${newPath}" /f`);`
- L635120: `else (0, node_child_process.execSync)("reg delete \"HKCU\\Environment\" /v Path /f");`
- L635326: `const output = (0, node_child_process.execSync)(`netstat -ano | findstr ":${this.gatewayPort}"`, { encoding: "utf-8" });`
- L635333: `(0, node_child_process.execSync)(`taskkill /PID ${pid} /F`, { stdio: "ignore" });`
- L635337: `(0, node_child_process.execSync)("pkill -9 openclaw", { stdio: "ignore" });`
- L635732 [PS]: `execAsync$1 = (0, node_util.promisify)(node_child_process.exec);`
- L635828: `(0, node_child_process.exec)(`"${runBatPath}"`, { cwd: ovmsDir }, (error$19) => {`
- L636386: `while ((matches$1 = regExp.exec(str$5)) !== null) arr$1.push(matches$1);`
- L637026: `while (match$3 = tokensRE.exec(str$5)) tokens$1[match$3[1]] = match$3[2];`
- L637094: `if (utils_default.isRegExp(parser$3)) return parser$3.exec(value);`
- L637760: `const match$3 = /^([-+\w]{1,25})(:?\/\/|:)/.exec(url$5);`
- L637770: `const match$3 = DATA_URL_PATTERN.exec(uri$5);`
- L640285: `const subnet = constants$1.RE_SUBNET_STRING.exec(address);`
- L640629: `const subnet = constants6.RE_SUBNET_STRING.exec(address);`
- L640637: `const zone = constants6.RE_ZONE_STRING.exec(address);`
- L640665: `result$1 = constants6.RE_URL_WITH_PORT.exec(url$5);`
- L640675: `result$1 = constants6.RE_URL.exec(url$5);`
- L644847: `const parsedToken = parseHashWithOptions.exec(token$3);`
- L656194: `while (match$3 = regex$3.exec(string$10)) if (match$3[0].length > bestMatchLength) {`
- L677008: `const maxAge = /max-age=(?<maxAge>[0-9]+)/.exec(cacheControl)?.groups?.maxAge;`
- L678591: `return /serviceAccounts\/(?<email>[^:]+):generateAccessToken$/.exec(this.serviceAccountImpersonationUrl)?.groups?.email || null;`
- L679341: `var childProcess = require("child_process");`
- L679365: `const child = childProcess.spawn(this.commandComponents[0], this.commandComponents.slice(1), { env: {`
- L679631: `var child_process_1 = require("child_process");`
- L679825: `const targetPrincipal = /(?<target>[^/]+):(generateAccessToken|generateIdToken)$/.exec(json$3.service_account_impersonation_url)?.groups?.target;`
- L679914: `(0, child_process_1.exec)("gcloud config config-helper --format json", (err$2, stdout) => {`
- L689874: `while ((match$3 = invalidSegmentPattern.exec(pathOnly)) !== null) {`
- L701926: `const f$9 = u$33.agentName !== null ? /\(@(.+?) subagent\)/.exec(u$33.agentName) : null;`
- L703248: `return !Y(e$7) || !(t$19 = La.exec(e$7)) ? "" : t$19[1];`
- L703974: `for (l$6.b = n$8, l$6.e = s$8, n$8 += "", s$8 += "", (g$7 = ~s$8.indexOf("random(")) && (s$8 = jt(s$8)), o$6 && (b$7 = [n$8, s$8], o$6(b$7, e$7, t$19), n$8 = b$7[0], s$8 = b$7[1]),`
- L704697: `for (; u$33 = vt.exec(s$8);) m$8 = u$33[0], b$7 = s$8.substring(l$6, u$33.index), _$28 ? _$28 = (_$28 + 1) % 5 : (b$7.substr(-5) === "rgba(" || b$7.substr(-5) === "hsla(") && (_$28`
- L705025: `const m$8 = /^([A-Z]+)\s+(\S+)$/.exec(endpoint);`
- L705304: `const ses = /\b(ses_[A-Za-z0-9]+)\b/.exec(msg$3) ?? /\b(session_\d+_[A-Za-z0-9]+)\b/.exec(msg$3);`
- L705315: `sessionId: /\b(ses_[A-Za-z0-9]+)\b/.exec(line$1)?.[1] ?? null,`
- L705368: `const m$8 = /\]\[([a-z]+)\]/.exec(prefix$1);`
- L706154: `return this.spawn();`
- L706156: `spawn() {`
- L706540: `var execAsync = (0, node_util.promisify)(node_child_process.exec);`
- L706817: `var execFileAsync = (0, node_util.promisify)(node_child_process.execFile);`

### cherry-studio-v1.9/out-offset-20100/proxy/index.js
- L262: `while ((matches = regExp.exec(str)) !== null) arr.push(matches);`
- L7760: `var match = EXTRACT_TYPE_REGEXP.exec(type);`
- L7778: `var match = EXTRACT_TYPE_REGEXP.exec(type);`
- L8469: `if ($exec(/^%?[^%]*%?$/, name$1) === null) throw new $SyntaxError("`%` may not be present anywhere but at the beginning and end of the intrinsic name");`
- L9198: `while (match = tokensRE.exec(str)) tokens[match[1]] = match[2];`
- L9266: `if (utils_default.isRegExp(parser)) return parser.exec(value);`
- L9492: `var match = /^(-?(?:\d+)?\.?\d+) *(milliseconds?|msecs?|ms|seconds?|secs?|s|minutes?|mins?|m|hours?|hrs?|h|days?|d|weeks?|w|years?|yrs?|y)?$/i.exec(str);`
- L10521: `const match = /^([-+\w]{1,25})(:?\/\/|:)/.exec(url$3);`
- L10531: `const match = DATA_URL_PATTERN.exec(uri);`
- L13046: `const subnet = constants$1.RE_SUBNET_STRING.exec(address);`
- L13390: `const subnet = constants6.RE_SUBNET_STRING.exec(address);`
- L13398: `const zone = constants6.RE_ZONE_STRING.exec(address);`
- L13426: `result = constants6.RE_URL_WITH_PORT.exec(url$3);`
- L13436: `result = constants6.RE_URL.exec(url$3);`
- L17608: `const parsedToken = parseHashWithOptions.exec(token);`
- L28955: `while (match = regex.exec(string)) if (match[0].length > bestMatchLength) {`

### cherry-studio-v1.9/out-offset-400/main/index.js
- L44: `let node_child_process = require("node:child_process");`
- L70: `let child_process = require("child_process");`
- L7434: `var match$3 = /^(-?(?:\d+)?\.?\d+) *(milliseconds?|msecs?|ms|seconds?|secs?|s|minutes?|mins?|m|hours?|hrs?|h|days?|d|weeks?|w|years?|yrs?|y)?$/i.exec(str$5);`
- L15189: `return /^function\s+\w*\s*\(\s*\)\s*{\s+\[native code\]\s+}$/i.exec(Function.prototype.toString.call(f$9)) != null;`
- L15230: `var objType = pattern.exec(objString);`
- L16397: `var i$18, l$6, string$10 = config$6._i, match$3 = extendedIsoRegex.exec(string$10) || basicIsoRegex.exec(string$10), allowTime, dateFormat, timeFormat, tzFormat, isoDatesLen = isoD`
- L16400: `for (i$18 = 0, l$6 = isoDatesLen; i$18 < l$6; i$18++) if (isoDates[i$18][1].exec(match$3[1])) {`
- L16410: `for (i$18 = 0, l$6 = isoTimesLen; i$18 < l$6; i$18++) if (isoTimes[i$18][1].exec(match$3[3])) {`
- L16423: `if (match$3[4]) if (tzRegex.exec(match$3[4])) tzFormat = "Z";`
- L16471: `var match$3 = rfc2822.exec(preprocessRFC2822(config$6._i)), parsedArray;`
- L16483: `var matched = aspNetJsonRegex.exec(config$6._i);`
- L16900: `} else if (match$3 = aspNetRegex.exec(input)) {`
- L16910: `} else if (match$3 = isoRegex.exec(input)) {`
- L20147: `while ((next = coerceRtlRegex.exec(version$15)) && (!match$3 || match$3.index + match$3[0].length !== version$15.length)) {`
- L20932: `var m$8 = splitRootRe.exec(p$6);`
- L20944: `var result$1 = nextPartRe.exec(p$6);`
- L20992: `var m$8 = splitRootRe.exec(p$6);`
- L21010: `var result$1 = nextPartRe.exec(p$6);`
- L21859: `var result$1 = /^([a-zA-Z]:|[\\\/]{2}[^\\\/]+[\\\/]+[^\\\/]+)?([\\\/])?([\s\S]*?)$/.exec(path$144);`
- L46987: `var uid$2 = /[^.]+$/.exec(coreJsData$3 && coreJsData$3.keys && coreJsData$3.keys.IE_PROTO || "");`
- L48011: `var result$2 = new regexp.constructor(regexp.source, reFlags.exec(regexp));`
- L50216: `if (!separator.global) separator = RegExp$1(separator.source, toString$17(reFlags.exec(separator)) + "g");`
- L50218: `while (match$3 = separator.exec(substring$1)) var newEnd = match$3.index;`
- L51611: `const truncable = /^(\.?)(.*?)((?:\.[^.]+)?(?:\.tmp-\d{10}[a-f0-9]{6})?)$/.exec(basename$1);`
- L54151: `const matches$1 = RELATIVE_JSON_POINTER$1.exec($data);`
- L57361: `const matches$1 = DATE$2.exec(str$5);`
- L57376: `const matches$1 = TIME$2.exec(str$5);`
- L57386: `const a1 = TIME$2.exec(t1$1);`
- L57387: `const a2 = TIME$2.exec(t2$1);`
- L90769: `(0, node_child_process.execFileSync)(python, [`
- L90980: `const child = (0, child_process.spawn)(shellPath, commandArgs, {`
- L91098: `const nodeProcess = (0, child_process.spawn)(process.execPath, [installScriptPath], { env: {`
- L91147: `const child = (0, child_process.spawn)("where", [command], {`
- L91191: `const child = (0, child_process.spawn)("/bin/sh", [`
- L91252: `const paths$1 = (0, child_process.execFileSync)("where.exe", [name$12], {`
- L91290: `const resolvedPath$1 = (0, child_process.execFileSync)(misePath, ["which", name$12], {`
- L91317: `const firstLine = (0, child_process.execFileSync)("where.exe", ["mise"], {`
- L91347: `if (isWin && !command.toLowerCase().endsWith(".exe")) return (0, child_process.spawn)(command.includes(" ") && !command.startsWith("\"") ? `"${command}"` : command, args, {`
- L91351: `return (0, child_process.spawn)(command, args, baseOptions);`
- L103359: `const matches$1 = DATE$1.exec(str$5);`
- L103375: `const matches$1 = TIME$1.exec(str$5);`
- L103400: `const a1 = TIME$1.exec(t1$1);`
- L103401: `const a2 = TIME$1.exec(t2$1);`
- L107590: `const child = (0, child_process.spawn)(binaryPath, args, {`
- L111766: `const match$3 = TRACE_PARENT_REGEX$1.exec(traceParent);`
- L112299: `const match$3 = TRACE_PARENT_REGEX.exec(traceParent);`
- L116629: `while ((matches$1 = STYLE_REGEX.exec(style)) !== null) {`
- L119126: `var cp$1 = require("child_process");`
- L119131: `const spawned = cp$1.spawn(parsed.command, parsed.args, parsed.options);`
- L119185: `import_cross_spawn = /* @__PURE__ */ __toESM(require_cross_spawn(), 1);`
- L120199: `var childProcess$2 = require("child_process");`
- L120232: `const configMountPoint = /(?<!#.*)root\s*=\s*(?<mountPoint>.*)/g.exec(configContent);`
- L120313: `const subprocess = childProcess$2.spawn(command, cliArguments, childProcessOptions);`
- L126426: `let match$3 = first$1.exec(source);`
- L126432: `while (match$3 = line$1.exec(source)) {`
- L126443: `match$3 = last$2.exec(source);`
- L138904: `while ((match$3 = codePattern.exec(input)) !== null) {`
- L146902: `match$3 = search.exec(value);`
- L148362: `while (match$3 = expression.exec(value)) {`
- L149051: `while (match$3 = eol.exec(value)) {`
- L149078: `while (match$3 = expression.exec(value)) {`
- L149124: `while (match$3 = expression.exec(whole)) positions.push(match$3.index);`
- L149928: `let match$3 = find$5.exec(node$1.value);`
- L149953: `match$3 = find$5.exec(node$1.value);`
- L150107: `const trailExec = /[!"&'),.:;<>?\]}]+$/.exec(url$5);`
- L156739: `while ((match$3 = invalidSegmentPattern.exec(pathOnly)) !== null) invalidSegments.push({`
- L161849: `while ((result$1 = regex$3.exec(str$5)) !== null) segments.push({`
- L173499: `const matches$1 = /(?<colorString>[a-f\d]{6}|[a-f\d]{3})/i.exec(hex$2.toString(16));`
- L182490: `while ((match$3 = invalidSegmentPattern.exec(pathOnly)) !== null) invalidSegments.push({`
- L189835: `const match$3 = /```(xml)?(.*)```/s.exec(cleanedString);`
- L209365: `var match$3 = EXTRACT_TYPE_REGEXP.exec(type$4);`
- L209383: `var match$3 = EXTRACT_TYPE_REGEXP.exec(type$4);`
- L213674: `const match$3 = protocolRegex.exec(urlObject.pathname);`
- L213757: `const match$3 = /^data:(?<type>[^,]*?),(?<data>[^#]*?)(?:#(?<hash>.*))?$/.exec(urlString);`
- L214290: `const adapter$2 = options$1.adapter || /^[^:+]*/.exec(options$1.uri)[0];`
- L217496: `const matches$1 = /(?<socketPath>.+?):(?<path>.+)/.exec(`${url$5.pathname}${url$5.search}`);`
- L232771: `var jsUrl = new RegExp("^\\s*(" + ["app.launchURL", "window.open"].join("|").split(".").join("\\.") + ")\\((?:'|\")([^'\"]*)(?:'|\")(?:,\\s*(\\w+)\\)|\\))", "i").exec((0, _util$1.s`
- L233031: `} else if (m$8 = objRegExp.exec(token$3)) {`
- L243682: `var m$8 = /\.(\d*?)(?:9{5,20}|0{5,20})\d{0,2}(?:e(.+)|$)/.exec(value);`
- L280302: `var m$8 = /Mozilla\/5.0.*?rv:(\d+).*? Gecko/.exec(navigator.userAgent);`
- L283752: `var matches$1 = /bytes (\d+)-(\d+)\/(\d+)/.exec(rangeHeader);`
- L289166: `debug$33.deprecated("Promise.spawn()", "Promise.coroutine()");`
- L294167: `while (p$6 >= lineEnd && (m$8 = linePattern.exec(source))) {`
- L294571: `reg.exec(source);`
- L294572: `while (match$3 = reg.exec(source)) {`
- L296767: `var longFormMatch = /^\{(.*)\}(.*)$/.exec(name$12);`
- L304468: `var externalLinkResult = /\s*HYPERLINK "(.*)"/.exec(code$16);`
- L304470: `var internalLinkResult = /\s*HYPERLINK\s+\\l\s+"(.*)"/.exec(code$16);`
- L306819: `var result$1 = regex$3.exec(string$10);`
- L408881: `while (Rn$2 = xlmlregex.exec(str$5)) switch (Rn$2[3]) {`
- L411545: `while ((res = rtfre.exec(rowtf)) != null) {`
- L417514: `while (Rn$2 = xlmlregex.exec(str$5)) switch (Rn$2[3] = (raw_Rn3 = Rn$2[3]).toLowerCase()) {`
- L420380: `while (Rn$2 = xlmlregex.exec(str$5)) switch (Rn$2[3] = Rn$2[3].replace(/_[\s\S]*$/, "")) {`
- L420647: `while (Rn$2 = xlmlregex.exec(str$5)) switch (Rn$2[3] = Rn$2[3].replace(/_[\s\S]*$/, "")) {`
- L427822: `var m$8 = res[0].exec(str$5);`
- L427827: `m$8 = res[1].exec(str$5);`
- L427842: `while (m$8 = res[0].exec(str$5)) {`
- L427845: `m$8 = res[1].exec(str$5);`
- L427863: `while (m$8 = res[0].exec(str$5)) {`
- L427868: `m$8 = res[1].exec(str$5);`
- L427885: `while (m$8 = res[0].exec(str$5)) {`
- L427888: `m$8 = res[1].exec(str$5);`
- L435889: `while (match$3 = re$13.exec(mark$1.buffer)) {`
- L436120: `if (YAML_DATE_REGEXP$1.exec(data$1) !== null) return true;`
- L436121: `if (YAML_TIMESTAMP_REGEXP$1.exec(data$1) !== null) return true;`
- L436126: `match$3 = YAML_DATE_REGEXP$1.exec(data$1);`
- L436127: `if (match$3 === null) match$3 = YAML_TIMESTAMP_REGEXP$1.exec(data$1);`
- L437249: `while (match$3 = lineRe.exec(string$10)) {`
- L437263: `while (match$3 = breakRe.exec(line$1)) {`
- L437712: `match$3 = /^([0-9]+)\.([0-9]+)$/.exec(args[0]);`
- L439387: `const c$8 = t$21.regex.exec(e$8);`
- L441637: `while ((match$3 = xmlReplacer.exec(str$5)) !== null) {`
- L441656: `while (match$3 = regex$3.exec(data$1)) {`
- L442784: `let m$8 = wordOrNewlineRe.exec(text$8);`
- L442790: `while ((m$8 = wordOrNewlineRe.exec(text$8)) !== null) if (m$8[0] === "\n") inlineTextBuilder.startNewLine();`
- L442801: `let m$8 = wordRe.exec(text$8);`
- L442806: `while ((m$8 = wordRe.exec(text$8)) !== null) inlineTextBuilder.pushWord(transform$4(m$8[0]), noWrap);`
- L442816: `let m$8 = this.newlineOrNonNewlineStringRe.exec(text$8);`
- L442822: `while ((m$8 = this.newlineOrNonNewlineStringRe.exec(text$8)) !== null) if (m$8[0] === "\n") inlineTextBuilder.startNewLine();`
- L442840: `while ((match$3 = this.newlineOrNonWhitespaceRe.exec(text$8)) !== null) if (match$3[0] === "\n") counter++;`
- L443340: `let i$19 = e$8.exec(t$20);`
- L443346: `n$8.push(s$9), i$19 = e$8.exec(t$20);`
- L443351: `return !(null == i$18.exec(t$20));`
- L444133: `const s$9 = V$5.exec(n$9);`
- L445236: `const match$3 = /^data:(?<type>[^,]*?),(?<data>[^#]*?)(?:#(?<hash>.*))?$/.exec(urlString);`
- L447759: `const matches$1 = /(?<socketPath>.+?):(?<path>.+)/.exec(`${url$5.pathname}${url$5.search}`);`
- L448954: `let match$3 = regex$3.exec(string$10);`
- L448961: `match$3 = regex$3.exec(string$10);`
- L448975: `const match$3 = regexName.exec(string$10);`
- L449550: `const match$3 = numRegex.exec(trimmedStr);`
- L451178: `var match$3 = /charset=([A-Za-z0-9_-]+)/.exec(blob$1.type);`
- L472100: `const { spawn: spawn$11 } = require("child_process");`
- L515668: `if ($exec(/^%?[^%]*%?$/, name$12) === null) throw new $SyntaxError("`%` may not be present anywhere but at the beginning and end of the intrinsic name");`
- L517528: `const match$3 = pattern.exec(navigator.userAgent);`
- L518883: `while ((match$3 = invalidSegmentPattern.exec(pathOnly)) !== null) invalidSegments.push({`
- L522898: `const si$2 = /^self-iteration-(\d+)$/.exec(tag);`
- L522900: `const dev = /^dev-(\d+)$/.exec(tag);`
- L525875: `while (match$3 = re$13.exec(mark$1.buffer)) {`
- L526298: `if (YAML_DATE_REGEXP.exec(data$1) !== null) return true;`
- L526299: `if (YAML_TIMESTAMP_REGEXP.exec(data$1) !== null) return true;`
- L526304: `match$3 = YAML_DATE_REGEXP.exec(data$1);`
- L526305: `if (match$3 === null) match$3 = YAML_TIMESTAMP_REGEXP.exec(data$1);`
- L526621: `match$3 = /^([0-9]+)\.([0-9]+)$/.exec(args[0]);`
- L527617: `while (match$3 = lineRe.exec(string$10)) {`
- L527631: `while (match$3 = breakRe.exec(line$1)) {`
- L528397: `while ((next = coerceRtlRegex.exec(version$15)) && (!match$3 || match$3.index + match$3[0].length !== version$15.length)) {`
- L529218: `var uid$2 = /[^.]+$/.exec(coreJsData$2 && coreJsData$2.keys && coreJsData$2.keys.IE_PROTO || "");`
- L530211: `if (currentChannel === null) tag = hrefRegExp.exec(latestRelease.element("link").attribute("href"))[1];`
- L530213: `const hrefElement = hrefRegExp.exec(element$3.element("link").attribute("href"));`
- L530230: `for (const element$3 of feed.getElements("entry")) if (hrefRegExp.exec(element$3.element("link").attribute("href"))[1] === tag) {`
- L530299: `const versionRelease = /\/tag\/v?([^/]+)$/.exec(release$1.element("link").attribute("href"))[1];`
- L530971: `const m$8 = /^multipart\/.+?\s*;\s*boundary=(?:"([^"]+)"|([^\s";]+))\s*$/i.exec(contentType$1);`
- L531839: `var child_process_1$5 = require("child_process");`
- L531915: `const { error: error$19, status, stdout, stderr } = (0, child_process_1$5.spawnSync)(cmd, args, {`
- L531941: `const p$6 = (0, child_process_1$5.spawn)(cmd, args, params);`
- L531995: `var child_process_1$4 = require("child_process");`
- L532066: `(0, child_process_1$4.execFileSync)("mv", [`
- L532079: `(0, child_process_1$4.execFileSync)(destination, [], { env: env$6 });`
- L532409: `var child_process_1$3 = require("child_process");`
- L532443: `isRosetta = (0, child_process_1$3.execFileSync)("sysctl", [sysctlRosettaInfoKey], { encoding: "utf8" }).includes(`${sysctlRosettaInfoKey}: 1`);`
- L532451: `const isArm = (0, child_process_1$3.execFileSync)("uname", ["-a"], { encoding: "utf8" }).includes("ARM");`
- L532614 [PS]: `var child_process_1$2 = require("child_process");`
- L532638 [PS]: `(0, child_process_1$2.execFile)(...preparePowerShellExec(`"Get-AuthenticodeSignature -LiteralPath '${tempUpdateFile}' | ConvertTo-Json -Compress"`, 20 * 1e3), (error$19, stdout, st`
- L532709 [PS]: `(0, child_process_1$2.execFileSync)(...preparePowerShellExec("ConvertTo-Json test", 10 * 1e3));`
- L535784: `var uid$2 = /[^.]+$/.exec(coreJsData && coreJsData.keys && coreJsData.keys.IE_PROTO || "");`
- L552038: `if (!BASE64_REGEX.exec(input)) throw new TypeError(`Invalid base64 string.`);`
- L553713: `const match$3 = RFC3339.exec(value);`
- L553727: `const match$3 = RFC3339_WITH_OFFSET$1.exec(value);`
- L553745: `let match$3 = IMF_FIXDATE$1.exec(value);`
- L553755: `match$3 = RFC_850_DATE$1.exec(value);`
- L553765: `match$3 = ASC_TIME$1.exec(value);`
- L553949: `const matches$1 = RFC3339_WITH_OFFSET.exec(value);`
- L553960: `const [, sign$7, offsetH, offsetM] = /([+-])(\d\d):(\d\d)/.exec(offsetStr) || [`
- L553982: `if (matches$1 = IMF_FIXDATE.exec(value)) [, day, month, year$1, hour, minute, second, fraction] = matches$1;`
- L553983: `else if (matches$1 = RFC_850_DATE.exec(value)) {`
- L553986: `} else if (matches$1 = ASC_TIME.exec(value)) [, month, day, hour, minute, second, fraction, year$1] = matches$1;`
- L561578: `const matches$1 = prefixKeyRegex.exec(sectionName);`
- L580175: `const execPromise = (0, util.promisify)(externalDataInterceptor?.getTokenRecord?.().exec ?? child_process.exec);`
- L585698: `while (part = parser$3.exec(query)) {`
- L585793: `var match$3 = protocolre.exec(address);`
- L585874: `} else if (index$4 = parse$37.exec(address)) {`
- L586136: `return splitPathRe.exec(filename).slice(1);`
- L586349: `const match$3 = re$13.exec(authHeader);`
- L595078: `var execAsync$3 = (0, util.promisify)(require("child_process").exec);`
- L595855: `const checkResult = (0, child_process.spawn)("which", [terminal], { stdio: "pipe" });`
- L603447: `while ((match$3 = attrsRegExp.exec(instruction.body)) !== null) attributes[match$3[1]] = match$3[2] || match$3[3] || match$3[4];`
- L612964: `const simplePath = simplePathPattern.exec(rest$1);`
- L612971: `let proto$4 = protocolPattern.exec(rest$1);`
- L613053: `let port$1 = portPattern.exec(host);`
- L613841: `const t$19 = QUOTE_RE.exec(text$8);`
- L616054: `while ((m$8 = re$13.exec(text$8)) !== null) {`
- L616122: `const m$8 = this.re.schema_at_start.exec(text$8);`
- L625166: `var execAsync$2 = (0, util.promisify)(child_process.exec);`
- L626999: `if (ct$2) res = /charset=([^;]*)/i.exec(ct$2);`
- L627001: `if (!res && str$5) res = /<meta.+?charset=(['"])(.+?)\1/i.exec(str$5);`
- L627003: `res = /<meta[\s]+?http-equiv=(['"])content-type\1[\s]+?content=(['"])(.+?)\2/i.exec(str$5);`
- L627005: `res = /<meta[\s]+?content=(['"])(.+?)\1[\s]+?http-equiv=(['"])content-type\3/i.exec(str$5);`
- L627008: `if (res) res = /charset=(.*)/i.exec(res.pop());`
- L627010: `if (!res && str$5) res = /<\?xml.+?encoding=(['"])(.+?)\1/i.exec(str$5);`
- L627120: `if (/^[a-zA-Z][a-zA-Z\d+\-.]*:/.exec(urlStr)) urlStr = new URL$4(urlStr).toString();`
- L632090: `const regexResult = (/* @__PURE__ */ new RegExp("max-age=([0-9]*)")).exec(cacheControl);`
- L633675: `const result$1 = /serviceAccounts\/(?<email>[^:]+):generateAccessToken$/.exec(this.serviceAccountImpersonationUrl);`
- L634254: `var childProcess$1 = require("child_process");`
- L634266: `const child = childProcess$1.spawn(this.commandComponents[0], this.commandComponents.slice(1), { env: {`
- L634544: `var child_process_1$1 = require("child_process");`
- L634725: `const targetPrincipal = (_c$7 = (_b$3 = /(?<target>[^/]+):(generateAccessToken|generateIdToken)$/.exec(json$3.service_account_impersonation_url)) === null || _b$3 === void 0 ? void`
- L634808: `(0, child_process_1$1.exec)("gcloud config config-helper --format json", (err$2, stdout) => {`
- L635439: `const currentPath = (0, node_child_process.execSync)("reg query \"HKCU\\Environment\" /v Path", { encoding: "utf-8" }).match(/Path\s+REG_\w+\s+(.*)/)?.[1]?.trim() || "";`
- L635441: `(0, node_child_process.execSync)(`reg add "HKCU\\Environment" /v Path /t REG_EXPAND_SZ /d "${currentPath ? `${currentPath};${binDir}` : binDir}" /f`);`
- L635442: `(0, node_child_process.execSync)("setx OPENCLAW_PATH_REFRESH \"\"");`
- L635446: `(0, node_child_process.execSync)(`reg add "HKCU\\Environment" /v Path /t REG_EXPAND_SZ /d "${binDir}" /f`);`
- L635461: `const newPath = ((0, node_child_process.execSync)("reg query \"HKCU\\Environment\" /v Path", { encoding: "utf-8" }).match(/Path\s+REG_\w+\s+(.*)/)?.[1]?.trim() || "").split(";").fi`
- L635462: `if (newPath) (0, node_child_process.execSync)(`reg add "HKCU\\Environment" /v Path /t REG_EXPAND_SZ /d "${newPath}" /f`);`
- L635463: `else (0, node_child_process.execSync)("reg delete \"HKCU\\Environment\" /v Path /f");`
- L635669: `const output = (0, node_child_process.execSync)(`netstat -ano | findstr ":${this.gatewayPort}"`, { encoding: "utf-8" });`
- L635676: `(0, node_child_process.execSync)(`taskkill /PID ${pid} /F`, { stdio: "ignore" });`
- L635680: `(0, node_child_process.execSync)("pkill -9 openclaw", { stdio: "ignore" });`
- L636075 [PS]: `execAsync$1 = (0, node_util.promisify)(node_child_process.exec);`
- L636171: `(0, node_child_process.exec)(`"${runBatPath}"`, { cwd: ovmsDir }, (error$19) => {`
- L636729: `while ((matches$1 = regExp.exec(str$5)) !== null) arr$1.push(matches$1);`
- L637369: `while (match$3 = tokensRE.exec(str$5)) tokens$1[match$3[1]] = match$3[2];`
- L637437: `if (utils_default.isRegExp(parser$3)) return parser$3.exec(value);`
- L638103: `const match$3 = /^([-+\w]{1,25})(:?\/\/|:)/.exec(url$5);`
- L638113: `const match$3 = DATA_URL_PATTERN.exec(uri$5);`
- L640628: `const subnet = constants$1.RE_SUBNET_STRING.exec(address);`
- L640972: `const subnet = constants6.RE_SUBNET_STRING.exec(address);`
- L640980: `const zone = constants6.RE_ZONE_STRING.exec(address);`
- L641008: `result$1 = constants6.RE_URL_WITH_PORT.exec(url$5);`
- L641018: `result$1 = constants6.RE_URL.exec(url$5);`
- L645190: `const parsedToken = parseHashWithOptions.exec(token$3);`
- L656537: `while (match$3 = regex$3.exec(string$10)) if (match$3[0].length > bestMatchLength) {`
- L677351: `const maxAge = /max-age=(?<maxAge>[0-9]+)/.exec(cacheControl)?.groups?.maxAge;`
- L678934: `return /serviceAccounts\/(?<email>[^:]+):generateAccessToken$/.exec(this.serviceAccountImpersonationUrl)?.groups?.email || null;`
- L679684: `var childProcess = require("child_process");`
- L679708: `const child = childProcess.spawn(this.commandComponents[0], this.commandComponents.slice(1), { env: {`
- L679974: `var child_process_1 = require("child_process");`
- L680168: `const targetPrincipal = /(?<target>[^/]+):(generateAccessToken|generateIdToken)$/.exec(json$3.service_account_impersonation_url)?.groups?.target;`
- L680257: `(0, child_process_1.exec)("gcloud config config-helper --format json", (err$2, stdout) => {`
- L690217: `while ((match$3 = invalidSegmentPattern.exec(pathOnly)) !== null) {`
- L702283: `const f$9 = u$33.agentName !== null ? /\(@(.+?) subagent\)/.exec(u$33.agentName) : null;`
- L703605: `return !Y(e$7) || !(t$19 = La.exec(e$7)) ? "" : t$19[1];`
- L704331: `for (l$6.b = n$8, l$6.e = s$8, n$8 += "", s$8 += "", (g$7 = ~s$8.indexOf("random(")) && (s$8 = jt(s$8)), o$6 && (b$7 = [n$8, s$8], o$6(b$7, e$7, t$19), n$8 = b$7[0], s$8 = b$7[1]),`
- L705054: `for (; u$33 = vt.exec(s$8);) m$8 = u$33[0], b$7 = s$8.substring(l$6, u$33.index), _$28 ? _$28 = (_$28 + 1) % 5 : (b$7.substr(-5) === "rgba(" || b$7.substr(-5) === "hsla(") && (_$28`
- L705386: `const m$8 = /^([A-Z]+)\s+(\S+)$/.exec(endpoint);`
- L705694: `const ses = /\b(ses_[A-Za-z0-9]+)\b/.exec(msg$3) ?? /\b(session_\d+_[A-Za-z0-9]+)\b/.exec(msg$3);`
- L705705: `sessionId: /\b(ses_[A-Za-z0-9]+)\b/.exec(line$1)?.[1] ?? null,`
- L705758: `const m$8 = /\]\[([a-z]+)\]/.exec(prefix$1);`
- L706546: `return this.spawn();`
- L706548: `spawn() {`
- L706932: `var execAsync = (0, node_util.promisify)(node_child_process.exec);`
- L707209: `var execFileAsync = (0, node_util.promisify)(node_child_process.execFile);`

### cherry-studio-v1.9/out-offset-400/proxy/index.js
- L262: `while ((matches = regExp.exec(str)) !== null) arr.push(matches);`
- L7760: `var match = EXTRACT_TYPE_REGEXP.exec(type);`
- L7778: `var match = EXTRACT_TYPE_REGEXP.exec(type);`
- L8469: `if ($exec(/^%?[^%]*%?$/, name$1) === null) throw new $SyntaxError("`%` may not be present anywhere but at the beginning and end of the intrinsic name");`
- L9198: `while (match = tokensRE.exec(str)) tokens[match[1]] = match[2];`
- L9266: `if (utils_default.isRegExp(parser)) return parser.exec(value);`
- L9492: `var match = /^(-?(?:\d+)?\.?\d+) *(milliseconds?|msecs?|ms|seconds?|secs?|s|minutes?|mins?|m|hours?|hrs?|h|days?|d|weeks?|w|years?|yrs?|y)?$/i.exec(str);`
- L10521: `const match = /^([-+\w]{1,25})(:?\/\/|:)/.exec(url$3);`
- L10531: `const match = DATA_URL_PATTERN.exec(uri);`
- L13046: `const subnet = constants$1.RE_SUBNET_STRING.exec(address);`
- L13390: `const subnet = constants6.RE_SUBNET_STRING.exec(address);`
- L13398: `const zone = constants6.RE_ZONE_STRING.exec(address);`
- L13426: `result = constants6.RE_URL_WITH_PORT.exec(url$3);`
- L13436: `result = constants6.RE_URL.exec(url$3);`
- L17608: `const parsedToken = parseHashWithOptions.exec(token);`
- L28955: `while (match = regex.exec(string)) if (match[0].length > bestMatchLength) {`

### cherry-studio-v1.9/packages/aiCore/src/core/plugins/built-in/toolUsePlugin/promptToolUsePlugin.ts
- L240: `while ((match = toolUsePattern.exec(contentToProcess)) !== null) {`

### cherry-studio-v1.9/playwright-report/trace/assets/codeMirrorModule-Bucv2d7q.js
- L1: `import{q as _u}from"./defaultSettingsView-BEpdCv1S.js";var vi={exports:{}},Ru=vi.exports,ha;function Nt(){return ha||(ha=1,(function(At,Ot){(function(C,De){At.exports=De()})(Ru,(fu`
- L4: ``,t);i==-1&&(i=e.length);var o=e.slice(t,e.charAt(i-1)=="\r"?i-1:i),l=o.indexOf("\r");l!=-1?(n.push(o.slice(0,l)),t+=l+1):(n.push(o),t=i+1)}return n}:function(e){return e.split(/\r`
- L24 [PS]: `outline: none; border-width: 0; outline: none; overflow: hidden; opacity: .05; filter: alpha(opacity=5);`;var v;j&&(v=i.ownerDocument.defaultView.scrollY),r.input.focus(),j&&i.owne`

### cherry-studio-v1.9/playwright-report/trace/assets/defaultSettingsView-BEpdCv1S.js
- L52: ``:this.value}}class Tr extends Xe{constructor(){super(...arguments),this.value=""}ASCIIMatch(e){return this.value.toLowerCase()===e.toLowerCase()}toJSON(){const e=this.constructor.`
- L59: `rgb(0 0 0 / 25%) 0px 6px 12px`},e_=({diff:n,noTargetBlank:e,hideDetails:i})=>{const[s,l]=H.useState(n.diff?"diff":"actual"),[o,u]=H.useState(!1),[f,d]=H.useState(null),[p,m]=H.useS`
- L72: ``)}const C_=fc;function k_(n,e){const{entries:i}=H.useMemo(()=>{if(!n)return{entries:[]};const l=[];function o(f){var m,y,v,S,E,x;const d=l[l.length-1];d&&((m=f.browserMessage)==nu`
- L213: ``,"sy")}catch{e=/(.*?)[ \t]*\r?\n/sy,i=/[ \t]*(.*?)[ \t]*\r?\n/sy}let s=e.exec(n);if(!s)return n;let l=s[1],o=" ",u=e.lastIndex;for(i.lastIndex=u;s=i.exec(n);)s[1]===""?o===``
- L215: ``:(l+=o+s[1],o=" "),u=i.lastIndex;const f=/[ \t]*(.*)/sy;return f.lastIndex=u,s=f.exec(n),l+o+((s==null?void 0:s[1])??"")}function rN(n,e){let i="";for(let s=1;s<n.length-1;++s){co`

### cherry-studio-v1.9/resources/scripts/download.js
- L4: `const { execSync } = require('child_process')`
- L58 [PS]: `execSync(psCommand, { stdio: 'inherit' })`

### cherry-studio-v1.9/resources/scripts/install-bun.js
- L4: `const { execSync } = require('child_process')`
- L144: `const output = execSync('cat /etc/os-release').toString()`

### cherry-studio-v1.9/resources/scripts/install-openclaw.js
- L5: `const { execSync } = require('child_process')`
- L156: `execSync(`tar -xzf "${tempFilename}" -C "${tempExtractDir}"`, { stdio: 'inherit' })`

### cherry-studio-v1.9/resources/scripts/install-ovms.js
- L4 [PS]: `const { execSync } = require('child_process')`
- L70: `execSync(`tar -xf ${tempFilename} -C ${csOvmsDir}`, { stdio: 'inherit' })`
- L146: `execSync(`tar -xf ${tempFilename} -C ${csOvmsDir}`, { stdio: 'inherit' })`
- L188: `const psOutput = execSync(psCommand).toString()`

### cherry-studio-v1.9/resources/scripts/install-uv.js
- L4: `const { execSync } = require('child_process')`
- L75: `execSync(`tar -xzf "${tempFilename}" -C "${tempExtractDir}"`, { stdio: 'inherit' })`
- L167: `const output = execSync('cat /etc/os-release').toString()`

### cherry-studio-v1.9/resources/skills/skill-creator/eval-viewer/generate_review.py
- L291: `result = subprocess.run(`

### cherry-studio-v1.9/resources/skills/skill-creator/scripts/improve_description.py
- L35: `result = subprocess.run(`

### cherry-studio-v1.9/resources/skills/skill-creator/scripts/run_eval.py
- L86: `process = subprocess.Popen(`

### cherry-studio-v1.9/scripts/before-pack.js
- L2: `const { execSync } = require('child_process')`
- L96: `execSync(`node "${path.join(__dirname, 'download-rtk-binaries.js')}" ${platform} ${arch}`, { stdio: 'inherit' })`
- L129: `execSync(`pnpm install`, { stdio: 'inherit' })`

### cherry-studio-v1.9/scripts/download-rtk-binaries.js
- L12: `const { execFileSync } = require('child_process')`

### cherry-studio-v1.9/scripts/skills-check.ts
- L1: `import { execSync } from 'child_process'`
- L74: `const output = execSync('git ls-files -- .agents/skills .claude/skills', {`

### cherry-studio-v1.9/scripts/update-languages.ts
- L1: `import { exec } from 'child_process'`

### cherry-studio-v1.9/scripts/version.js
- L1: `const { execSync } = require('child_process')`
- L5: `function exec(command) {`
- L6: `return execSync(command, { encoding: 'utf8' }).trim()`
- L21: `exec(`pnpm version ${versionType}`)`
- L28: `exec('git add .')`
- L29: `exec(`git commit -m "chore(version): ${newVersion}"`)`
- L30: `exec(`git tag -a v${newVersion} -m "Version ${newVersion}"`)`
- L36: `exec('git push && git push --tags')`

### cherry-studio-v1.9/scripts/win-sign.js
- L1: `const { execSync } = require('child_process')`
- L27: `execSync(signCommand, { stdio: 'inherit' })`

### cherry-studio-v1.9/src/main/apiServer/portSpectrum.ts
- L12: `import { execSync } from 'node:child_process'`

### cherry-studio-v1.9/src/main/mcpServers/filesystem/types.ts
- L4: `import { spawn } from 'child_process'`
- L632: `const child = spawn(binaryPath, args, {`

### cherry-studio-v1.9/src/main/services/BridgeProcessManager.ts
- L15: `import { spawn, type ChildProcess } from 'node:child_process'`
- L59: `return this.spawn()`
- L62: `spawn(): boolean {`

### cherry-studio-v1.9/src/main/services/CodeToolsService.ts
- L23: `import { spawn } from 'child_process'`
- L27: `const execAsync = promisify(require('child_process').exec)`
- L1389: `const checkResult = spawn('which', [terminal], { stdio: 'pipe' })`

### cherry-studio-v1.9/src/main/services/EurekaInstanceLauncher.ts
- L52: `import { type ChildProcess, execSync, spawn } from 'node:child_process'`
- L440: `const si = /^self-iteration-(\d+)$/.exec(tag)`
- L442: `const dev = /^dev-(\d+)$/.exec(tag)`
- L530: `/** netstat 输出来源（默认真实 execSync；测试注入 fixture）。 */`
- L532: `/** spawn 注入点（默认真实 node:child_process.spawn；测试 mock，不真拉进程）。 */`

### cherry-studio-v1.9/src/main/services/FileStorage.ts
- L63: `const { spawn } = require('child_process')`
- L64: `const child = spawn(ripgrepBinaryPath, ['--no-config', '--ignore-case', ...args], {`

### cherry-studio-v1.9/src/main/services/MCPService.ts
- L609: `// by the underlying fetch / child_process, matching v1.8.4 behavior.`

### cherry-studio-v1.9/src/main/services/OpenClawService.ts
- L1: `import { execSync, spawn } from 'node:child_process'`
- L197: `const regQuery = execSync('reg query "HKCU\\Environment" /v Path', { encoding: 'utf-8' })`
- L201: `execSync(`reg add "HKCU\\Environment" /v Path /t REG_EXPAND_SZ /d "${newPath}" /f`)`
- L203: `execSync('setx OPENCLAW_PATH_REFRESH ""')`
- L208: `execSync(`reg add "HKCU\\Environment" /v Path /t REG_EXPAND_SZ /d "${binDir}" /f`)`
- L232: `const regQuery = execSync('reg query "HKCU\\Environment" /v Path', { encoding: 'utf-8' })`
- L237: `execSync(`reg add "HKCU\\Environment" /v Path /t REG_EXPAND_SZ /d "${newPath}" /f`)`
- L239: `execSync('reg delete "HKCU\\Environment" /v Path /f')`
- L517: `const output = execSync(`netstat -ano | findstr ":${this.gatewayPort}"`, { encoding: 'utf-8' })`
- L527: `execSync(`taskkill /PID ${pid} /F`, { stdio: 'ignore' })`
- L534: `execSync('pkill -9 openclaw', { stdio: 'ignore' })`

### cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts
- L14: `import { type ChildProcess, execFileSync, execSync, spawn } from 'node:child_process'`

### cherry-studio-v1.9/src/main/services/OvmsManager.ts
- L1: `import { exec } from 'node:child_process'`
- L167: `exec(`"${runBatPath}"`, { cwd: ovmsDir }, (error) => {`

### cherry-studio-v1.9/src/main/services/ProtocolClient.ts
- L1: `import { exec } from 'node:child_process'`

### cherry-studio-v1.9/src/main/services/__tests__/EurekaInstanceLauncher.f21e4.test.ts
- L71: `({ pid, unref: vi.fn(), on: vi.fn(), kill: vi.fn() }) as unknown as import('node:child_process').ChildProcess`
- L75: `(...a: [string, string[], EurekaSpawnOptions]) => import('node:child_process').ChildProcess`

### cherry-studio-v1.9/src/main/services/__tests__/EurekaInstanceLauncher.f21e5.test.ts
- L90: `({ pid, unref: vi.fn(), on: vi.fn(), kill: vi.fn() }) as unknown as import('node:child_process').ChildProcess`
- L94: `(...a: [string, string[], EurekaSpawnOptions]) => import('node:child_process').ChildProcess`

### cherry-studio-v1.9/src/main/services/__tests__/EurekaInstanceLauncher.f21r4b.test.ts
- L80: `({ pid, unref: vi.fn(), on: vi.fn(), kill: vi.fn() }) as unknown as import('node:child_process').ChildProcess`

### cherry-studio-v1.9/src/main/services/__tests__/EurekaInstanceLauncher.r8.test.ts
- L49: `child: child as unknown as import('node:child_process').ChildProcess,`

### cherry-studio-v1.9/src/main/services/__tests__/LoggerRotation.test.ts
- L1: `import { spawn } from 'child_process'`
- L71 [PS]: `const ps = spawn('powershell.exe', ['-NoProfile', '-Command', script], { stdio: ['ignore', 'pipe', 'pipe'] })`

### cherry-studio-v1.9/src/main/services/__tests__/OpenCodeKernelManager.r92b.test.ts
- L13: `* 纪律：node:child_process 整 mock（不真拉进程，同 u4b 测试先例）。`
- L22: `execSync: vi.fn(),`
- L27: `vi.mock('node:child_process', () => ({`
- L28: `execSync: cpMock.execSync,`
- L31: `default: { execSync: cpMock.execSync, execFileSync: cpMock.execFileSync, spawn: cpMock.spawn }`

### cherry-studio-v1.9/src/main/services/__tests__/OpenCodeKernelManager.u4b.test.ts
- L10: `* - node:child_process 整体 mock（netstat/taskkill/spawn 全确定性；不真拉进程/不真杀）；`
- L14: `* - 器械自检：每个用例先断言 spawn/execSync 调用面（观测动作发生性）。`
- L19: `execSync: vi.fn(),`
- L24: `vi.mock('node:child_process', () => ({`
- L25: `execSync: cpMock.execSync,`
- L28: `default: { execSync: cpMock.execSync, execFileSync: cpMock.execFileSync, spawn: cpMock.spawn }`
- L63: `cpMock.execSync.mockReset().mockReturnValue('')`
- L85: `const taskkills = () => cpMock.execSync.mock.calls.filter((c) => String(c[0]).includes('taskkill'))`
- L166: `cpMock.execSync.mockImplementation((cmd: string) => (String(cmd).includes('netstat') ? NETSTAT_BOTH : ''))`
- L184: `cpMock.execSync.mockImplementation((cmd: string) => (String(cmd).includes('netstat') ? NETSTAT_BOTH : ''))`
- L192: `cpMock.execSync.mockImplementation((cmd: string) => (String(cmd).includes('netstat') ? NETSTAT_BOTH : ''))`
- L207: `cpMock.execSync.mockImplementation((cmd: string) => (String(cmd).includes('netstat') ? NETSTAT_BOTH : ''))`
- L220: `cpMock.execSync.mockImplementation((cmd: string) => (String(cmd).includes('netstat') ? NETSTAT_BOTH : ''))`

### cherry-studio-v1.9/src/main/services/agents/services/__tests__/SessionService.e19.test.ts
- L100: `db.exec(`CREATE TABLE sessions (`
- L115: `db.exec(`CREATE TABLE agents (`

### cherry-studio-v1.9/src/main/services/agents/services/__tests__/SessionService.e62.test.ts
- L122: `db.exec(`CREATE TABLE sessions (`
- L144: `db.exec(`CREATE TABLE agents (`
- L150: `db.exec(`CREATE TABLE channels (`
- L154: `db.exec(`CREATE TABLE task_run_logs (`
- L158: `db.exec(`CREATE TABLE session_messages (`
- L249: `db.exec(q.sql)`

### cherry-studio-v1.9/src/main/services/agents/services/channels/adapters/slack/slackMarkdown.ts
- L28: `while ((match = codePattern.exec(input)) !== null) {`

### cherry-studio-v1.9/src/main/services/blackbox/__tests__/executors.test.ts
- L40: `const r = await exec(bad, 300)`
- L168: `expect(await exec('N5', 50)).toEqual(ok)`
- L169: `expect(await exec('N6', 50)).toEqual(ok)`
- L178: `const r = await exec('N5', 50)`
- L227: `const r = await exec(bad, 300)`

### cherry-studio-v1.9/src/main/services/blackbox/executors.ts
- L37: `const m = /^([A-Z]+)\s+(\S+)$/.exec(endpoint)`

### cherry-studio-v1.9/src/main/services/blackbox/export.ts
- L372: `const ses = /\b(ses_[A-Za-z0-9]+)\b/.exec(msg) ?? /\b(session_\d+_[A-Za-z0-9]+)\b/.exec(msg)`
- L378: `return { level: '-', category: 'unknown', sessionId: /\b(ses_[A-Za-z0-9]+)\b/.exec(line)?.[1] ?? null, line }`
- L450: `const m = /\]\[([a-z]+)\]/.exec(prefix)`

### cherry-studio-v1.9/src/main/services/idepanel/ripgrepSearch.ts
- L15: `import { spawn } from 'node:child_process'`

### cherry-studio-v1.9/src/main/services/ocr/builtin/OvOcrService.ts
- L6: `import { exec } from 'child_process'`

### cherry-studio-v1.9/src/main/utils/__tests__/bundledBinaries.test.ts
- L1: `import { execFileSync } from 'node:child_process'`

### cherry-studio-v1.9/src/main/utils/__tests__/process.test.ts
- L2: `import { execFileSync, spawn } from 'child_process'`
- L31: `vi.mock('child_process')`

### cherry-studio-v1.9/src/main/utils/__tests__/rtk.test.ts
- L4: `vi.mock('node:child_process', () => ({`
- L66: `import { execFile } from 'node:child_process'`

### cherry-studio-v1.9/src/main/utils/__tests__/shell-env.test.ts
- L1: `import { execFileSync, spawn } from 'child_process'`
- L13: `vi.mock('child_process')`

### cherry-studio-v1.9/src/main/utils/process.ts
- L5: `import { type ChildProcess, execFileSync, spawn, type SpawnOptions } from 'child_process'`
- L23: `const nodeProcess = spawn(process.execPath, [installScriptPath], {`
- L106: `const child = spawn('where', [command], {`
- L132: `// with spawn({ shell: false }) which is used by MCP SDK's StdioClientTransport`
- L157: `const child = spawn('/bin/sh', ['-c', 'command -v "$1"', '--', command], {`
- L434: `return spawn(quotedCommand, args, { ...baseOptions, shell: true })`
- L436: `return spawn(command, args, baseOptions)`

### cherry-studio-v1.9/src/main/utils/rtk.ts
- L1: `import { execFile } from 'node:child_process'`

### cherry-studio-v1.9/src/main/utils/shell-env.ts
- L6: `import { execFileSync, spawn } from 'child_process'`
- L215: `const child = spawn(shellPath, commandArgs, {`

### cherry-studio-v1.9/src/renderer/src/aiCore/plugins/deepseekDsmlParserPlugin.ts
- L25: `while ((invokeMatch = INVOKE_RE.exec(dsmlContent)) !== null) {`
- L32: `while ((paramMatch = PARAM_RE.exec(inner)) !== null) {`

### cherry-studio-v1.9/src/renderer/src/services/NotesSearchService.ts
- L115: `while ((match = pattern.exec(line)) !== null) {`

### cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/subagentState.test.ts
- L237: `reg.spawn('c1')`
- L365: `reg.spawn(event.childSessionId)`

### cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts
- L490: `spawn(sessionId: string, at?: number): SubagentStateRecord {`

### cherry-studio-v1.9/src/renderer/src/utils/blacklistMatchPattern.ts
- L44: `const execResult = matchPatternRegExp.exec(pattern)`

### cherry-studio-v1.9/src/renderer/src/utils/citation.ts
- L73: `while ((match = codeBlockRegex.exec(content)) !== null) {`
- L95: `while ((match = regex.exec(content)) !== null) {`

### cherry-studio-v1.9/src/renderer/src/utils/image.ts
- L238: `while ((match = fontFaceRegex.exec(cssText)) !== null) {`
- L244: `while ((urlMatch = fontUrlRegex.exec(block)) !== null) {`

### cherry-studio-v1.9/src/renderer/src/utils/keywordSearch.ts
- L14: `while ((match = pattern.exec(input)) !== null) {`

### cherry-studio-v1.9/src/renderer/src/utils/linkConverter.ts
- L51: `const match = /^\(\[([^\]]+)\]\(([^)]+)\)\)/.exec(substring)`
- L108: `const match = /^\(\[([^\]]+)\]\(([^)]+)\)\)/.exec(substring)`
- L132: `const match = /^\[([^\]]+)\]\(([^)]+)\)/.exec(substring)`
- L210: `while ((match = linkPattern.exec(text)) !== null) {`

### cherry-studio-v1.9/src/renderer/src/utils/naming.ts
- L279: `while ((match = endingPunctuationPattern.exec(candidate)) !== null) {`

### cherry-studio-v1.9/src/renderer/src/utils/shiki.ts
- L201: `while ((match = codeBlockRegex.exec(markdown)) !== null) {`

### cherry-studio/eslint.config.mjs
- L860: `while ((match = templateVarPattern.exec(key)) !== null) {`

### cherry-studio/packages/ui/scripts/icons-pipeline.ts
- L15: `import { spawn } from 'child_process'`
- L84: `const child = spawn(command, args, {`

### cherry-studio/resources/scripts/download.js
- L4: `const { execSync } = require('child_process')`
- L58 [PS]: `execSync(psCommand, { stdio: 'inherit' })`

### cherry-studio/resources/scripts/install-ovms.js
- L4 [PS]: `const { execSync } = require('child_process')`
- L70: `execSync(`tar -xf ${tempFilename} -C ${csOvmsDir}`, { stdio: 'inherit' })`
- L146: `execSync(`tar -xf ${tempFilename} -C ${csOvmsDir}`, { stdio: 'inherit' })`
- L188: `const psOutput = execSync(psCommand).toString()`

### cherry-studio/resources/skills/skill-creator/eval-viewer/generate_review.py
- L291: `result = subprocess.run(`

### cherry-studio/resources/skills/skill-creator/scripts/improve_description.py
- L35: `result = subprocess.run(`

### cherry-studio/resources/skills/skill-creator/scripts/run_eval.py
- L86: `process = subprocess.Popen(`

### cherry-studio/scripts/before-pack.js
- L2: `const { execSync } = require('child_process')`
- L105: `execSync(`node "${path.join(__dirname, 'download-binaries.js')}" ${platform} ${arch}`, { stdio: 'inherit' })`

### cherry-studio/scripts/check-doc-links.ts
- L57: `while ((match = LINK_RE.exec(line)) !== null) {`

### cherry-studio/scripts/check-i18n.ts
- L177: `const literal = literalTCall.exec(content.slice(call.index))`

### cherry-studio/scripts/check-unused-i18n.ts
- L198: `while ((match = COMMENT_T_CALL_RE.exec(comment)) !== null) {`
- L213: `while ((match = DOTTED_KEY_RE.exec(fullText)) !== null) {`

### cherry-studio/scripts/download-binaries.js
- L13: `const { execFileSync } = require('child_process')`

### cherry-studio/scripts/skills-check.ts
- L1: `import { execSync } from 'child_process'`
- L74: `const output = execSync('git ls-files -- .agents/skills .claude/skills', {`

### cherry-studio/scripts/update-languages.ts
- L1: `import { exec } from 'child_process'`

### cherry-studio/scripts/win-sign.js
- L1: `const { execSync } = require('child_process')`
- L27: `execSync(signCommand, { stdio: 'inherit' })`

### cherry-studio/src/main/ai/channels/adapters/slack/slackMarkdown.ts
- L28: `while ((match = codePattern.exec(input)) !== null) {`

### cherry-studio/src/main/ai/mcp/McpRuntimeService.ts
- L687: `// by the underlying fetch / child_process, matching v1.8.4 behavior.`

### cherry-studio/src/main/ai/mcp/servers/filesystem/types.ts
- L5: `import { spawn } from 'child_process'`
- L633: `const child = spawn(ripgrepBinaryPath, args, {`

### cherry-studio/src/main/ai/provider/custom/dmxapi/dmxapiTransport.ts
- L74: `while ((match = MARKDOWN_IMAGE_RE.exec(text)) !== null) urls.add(match[1])`
- L76: `while ((match = PLAIN_URL_RE.exec(text)) !== null) urls.add(match[0])`

### cherry-studio/src/main/ai/runtime/aiSdk/params/features/deepseekDsmlParserPlugin.ts
- L28: `while ((invokeMatch = INVOKE_RE.exec(dsmlContent)) !== null) {`
- L35: `while ((paramMatch = PARAM_RE.exec(inner)) !== null) {`

### cherry-studio/src/main/core/job/JobManager.ts
- L123: `*   - In-process executor only (no worker / child_process pool)`

### cherry-studio/src/main/data/db/__tests__/applyMigrations.test.ts
- L107: `sqlite.exec("INSERT INTO `recreated` VALUES ('p1'); INSERT INTO `recreated_ref` VALUES ('c1', 'p1');")`

### cherry-studio/src/main/data/db/__tests__/ftsRebuild.test.ts
- L45: `if (/^\s*DROP\s+TRIGGER\b/i.test(stmt)) sqlite.exec(stmt)`
- L47: `sqlite.exec(`CREATE TEMP TABLE ${copyTable} AS SELECT * FROM ${quotedTable}`)`
- L48: `sqlite.exec(`DELETE FROM ${quotedTable}`)`
- L49: `sqlite.exec(`INSERT INTO ${quotedTable} (${columnList}) SELECT ${columnList} FROM ${copyTable}`)`
- L50: `sqlite.exec(`DROP TABLE ${copyTable}`)`
- L52: `for (const stmt of ftsStatements) sqlite.exec(stmt)`
- L120: `dbh.sqlite.exec(`DELETE FROM message WHERE id = 'm2'`)`
- L184: `dbh.sqlite.exec(`DELETE FROM agent_session_message WHERE id = 'a2'`)`
- L217: `dbh.sqlite.exec(`UPDATE message SET fts_rowid = NULL WHERE id = 'n1'`)`

### cherry-studio/src/main/data/db/restore/__tests__/checkpoint.test.ts
- L42: `db.exec('CREATE TABLE t (id INTEGER PRIMARY KEY, v TEXT)')`
- L56: `writer.exec('CREATE TABLE t (id INTEGER PRIMARY KEY, v TEXT)')`
- L63: `reader.exec('BEGIN')`
- L69: `reader.exec('COMMIT')`

### cherry-studio/src/main/data/migration/v2/core/__tests__/MigrationEngine.skip.test.ts
- L113: `dbh.sqlite.exec(`
- L124: `dbh.sqlite.exec('DROP TRIGGER skip_sabotage')`

### cherry-studio/src/main/data/migration/v2/migrationDiagnosticBundle.ts
- L79: `const match = LOG_NAME.exec(entry.name)`

### cherry-studio/src/main/data/migration/v2/migrators/__tests__/AgentsMigrator.sessionCache.test.ts
- L25: `database.exec(``

### cherry-studio/src/main/data/migration/v2/migrators/__tests__/AgentsMigrator.task.test.ts
- L41: `db.exec(``
- L59: `db.exec(``
- L72: `db.exec(``
- L291: `db.exec(``
- L303: `db.exec(``

### cherry-studio/src/main/data/migration/v2/migrators/__tests__/KnowledgeVectorMigrator.test.ts
- L122: `db.exec(``
- L2246: `db.exec('DELETE FROM embedding')`

### cherry-studio/src/main/data/migration/v2/migrators/mappings/ChatMappings.ts
- L1023: `const match = BASE64_DATA_URL_RE.exec(dataUrl)`
- L1028: `const match = BASE64_DATA_URL_RE.exec(raw)`
- L1038: `const match = BASE64_DATA_URL_RE.exec(dataUrl)`

### cherry-studio/src/main/data/migration/v2/migrators/utils/logoMigration.ts
- L85: `const match = BASE64_DATA_URL_RE.exec(value)`

### cherry-studio/src/main/data/migration/v2/utils/__tests__/KnowledgeVectorSourceReader.test.ts
- L37: `db.exec(``
- L67: `db.exec(``
- L78: `db.exec(``
- L170: `db.exec(`CREATE TABLE something_else (id TEXT PRIMARY KEY)`)`
- L257: `db.exec(`CREATE TABLE something_else (id TEXT PRIMARY KEY)`)`

### cherry-studio/src/main/data/migration/v2/utils/__tests__/LegacyAgentsDbReader.test.ts
- L28: `db.exec(TABLE_DDL[tableName])`
- L152: `seedDb.exec("INSERT INTO agents (id, name) VALUES ('a1', 'one')")`
- L153: `seedDb.exec("INSERT INTO agents (id, name) VALUES ('a2', 'two')")`

### cherry-studio/src/main/data/migration/v2/utils/localDate.ts
- L5: `const match = LOCAL_DATE_PATTERN.exec(value)`

### cherry-studio/src/main/data/services/utils/__tests__/keysetCursor.test.ts
- L131: `dbh.sqlite.exec(`

### cherry-studio/src/main/data/services/utils/__tests__/orderKey.test.ts
- L56: `dbh.sqlite.exec(`
- L59: `dbh.sqlite.exec(`

### cherry-studio/src/main/data/services/utils/__tests__/singleFileRef.test.ts
- L33: `dbh.sqlite.exec(`

### cherry-studio/src/main/features/fileProcessing/processors/ovocr/__tests__/utils.test.ts
- L1: `import type * as NodeChildProcess from 'node:child_process'`
- L29: `vi.mock('node:child_process', async () => {`
- L30: `const actual = await vi.importActual<typeof NodeChildProcess>('node:child_process')`

### cherry-studio/src/main/features/fileProcessing/processors/ovocr/utils.ts
- L1: `import { exec } from 'node:child_process'`

### cherry-studio/src/main/features/knowledge/KnowledgeService.ts
- L241: `for (let result = regex.exec(line); result !== null; result = regex.exec(line)) {`
- L259: `// Zero-width match: bump lastIndex so exec() advances past the same position.`

### cherry-studio/src/main/features/knowledge/vectorstore/indexStore/BetterSqlite3Driver.ts
- L109: `this.db.exec(statement)`
- L118: `this.db.exec('VACUUM')`

### cherry-studio/src/main/services/BinaryManager.ts
- L1: `import { execFile, execFileSync } from 'node:child_process'`

### cherry-studio/src/main/services/OpenClawService.ts
- L1: `import { execSync } from 'node:child_process'`
- L362: `const output = execSync(`netstat -ano | findstr ":${this.gatewayPort}"`, { encoding: 'utf-8' })`
- L372: `execSync(`taskkill /PID ${pid} /F`, { stdio: 'ignore' })`
- L379: `execSync('pkill -9 openclaw', { stdio: 'ignore' })`

### cherry-studio/src/main/services/OvmsManager.ts
- L1: `import { exec, execFile } from 'node:child_process'`
- L172: `exec(`"${runBatPath}"`, { cwd: ovmsDir }, (error) => {`

### cherry-studio/src/main/services/__tests__/BinaryManager.test.ts
- L76: `vi.mock('node:child_process', () => ({`

### cherry-studio/src/main/services/codeCli/CodeCliService.ts
- L24: `import { execFile, spawn } from 'child_process'`
- L37: `const execAsync = promisify(require('child_process').exec)`
- L710: `const checkResult = spawn('which', [terminal], { stdio: 'pipe' })`
- L778: `// spawn() fails asynchronously (e.g. ENOENT when the fallback terminal is`

### cherry-studio/src/main/services/codeCli/__tests__/CodeCliService.test.ts
- L80: `vi.mock('child_process', () => ({`
- L298: `const { spawn } = await import('child_process')`
- L329: `const { spawn } = await import('child_process')`
- L372: `const { spawn } = await import('child_process')`
- L457: `const { spawn } = await import('child_process')`
- L483: `const { spawn } = await import('child_process')`
- L535: `const { spawn } = await import('child_process')`
- L569: `const { spawn } = await import('child_process')`
- L614: `const { spawn } = await import('child_process')`
- L635: `const { spawn } = await import('child_process')`
- L686: `const { spawn } = await import('child_process')`
- L721: `const { spawn } = await import('child_process')`
- L756: `const { spawn } = await import('child_process')`
- L767: `const { spawn } = await import('child_process')`
- L812: `const { spawn } = await import('child_process')`

### cherry-studio/src/main/services/file/internal/entry/create.ts
- L81: `const match = BASE64_DATA_URI.exec(params.data)`

### cherry-studio/src/main/services/file/tasks/__tests__/contentMetadataGeneration.test.ts
- L103: `dbh.sqlite.exec(`
- L116: `dbh.sqlite.exec('DROP TRIGGER content_generation_sabotage')`

### cherry-studio/src/main/services/file/tree/__tests__/ripgrepTestUtils.ts
- L1: `import { execFileSync } from 'node:child_process'`

### cherry-studio/src/main/services/file/tree/search.ts
- L16: `import { spawn } from 'node:child_process'`
- L98: `const child = spawn(ripgrepBinaryPath, ['--no-config', '--ignore-case', ...args], {`

### cherry-studio/src/main/services/protocol/ProtocolService.ts
- L1: `import { exec } from 'node:child_process'`

### cherry-studio/src/main/services/webSearch/utils/blacklist.ts
- L27: `const execResult = matchPatternRegExp.exec(pattern)`

### cherry-studio/src/main/utils/__tests__/commandResolver.bundledGit.test.ts
- L1: `import { execFileSync, spawn } from 'child_process'`
- L10: `vi.mock('child_process')`

### cherry-studio/src/main/utils/__tests__/commandResolver.test.ts
- L1: `import { execFileSync, spawn } from 'child_process'`
- L17: `vi.mock('child_process')`

### cherry-studio/src/main/utils/__tests__/processRunner.windows.test.ts
- L1: `import type { ChildProcess } from 'node:child_process'`

### cherry-studio/src/main/utils/__tests__/shellEnv.test.ts
- L1: `import { execFile, spawn } from 'child_process'`
- L26: `vi.mock('child_process')`

### cherry-studio/src/main/utils/commandResolver.ts
- L3: `import { execFileSync, spawn } from 'child_process'`
- L55: `const child = spawn('where', [command], {`
- L81: `// with spawn({ shell: false }) which is used by MCP SDK's StdioClientTransport`
- L106: `const child = spawn('/bin/sh', ['-c', 'command -v "$1"', '--', command], {`

### cherry-studio/src/main/utils/downloadAsBase64.ts
- L67: `const encodedMatch = /(?:^|;)\s*filename\*=([^;]+)/i.exec(contentDisposition)`
- L78: `const filenameMatch = /(?:^|;)\s*filename=(?:"([^"]+)"|([^;]+))/i.exec(contentDisposition)`

### cherry-studio/src/main/utils/file/contentHash.ts
- L43: `const match = CONTENT_HASH_PATTERN.exec(value)`

### cherry-studio/src/main/utils/processRunner.ts
- L3: `import { type ChildProcess, spawn, type SpawnOptions } from 'child_process'`
- L35: `const nodeProcess = spawn(process.execPath, [installScriptPath], {`

### cherry-studio/src/main/utils/searchSnippet.ts
- L46: `while ((match = regex.exec(line)) !== null) {`

### cherry-studio/src/main/utils/shellEnv.ts
- L4: `import { execFile, spawn } from 'child_process'`
- L216: `const child = spawn(shellPath, commandArgs, {`

### cherry-studio/src/renderer/components/RichEditor/extensions/yamlFrontMatter.ts
- L49: `const match = /^---\n([\s\S]*?)\n---(?:\n|$)/.exec(src)`

### cherry-studio/src/renderer/components/composer/promptVariables.ts
- L82: `const match = PROMPT_VARIABLE_ID_PATTERN.exec(token.id)`

### cherry-studio/src/renderer/hooks/__tests__/useExecutionOverlay.test.ts
- L193: `const { result } = renderHook(() => useExecutionOverlay(TOPIC, [exec(A, 'anchor-a'), exec(B, 'anchor-b')], ui))`
- L209: `{ initialProps: { execs: [exec(A, 'anchor-1')], ui: ui1 } }`
- L220: `rerender({ execs: [exec(A, 'anchor-2')], ui: ui2 })`
- L233: `{ initialProps: { execs: [exec(A, 'anchor-1')], ui: ui1 } }`
- L241: `rerender({ execs: [exec(A, 'anchor-2')], ui: ui2 })`
- L255: `const { result } = renderHook(() => useExecutionOverlay(TOPIC, [exec(A, 'anchor-a')], ui))`
- L270: `const { result } = renderHook(() => useExecutionOverlay(TOPIC, [exec(A, 'anchor-a')], ui))`
- L282: `const { result } = renderHook(() => useExecutionOverlay(TOPIC, [exec(A, 'anchor-a')], ui))`
- L331: `return useExecutionOverlay(TOPIC, [exec(A, 'anchor-a'), exec(B, 'anchor-b')], ui)`
- L359: `const { result } = renderHook(() => useExecutionOverlay(TOPIC, [exec(A, 'anchor-a')], ui, { onFinish }))`
- L377: `const executions = [exec(A, 'anchor-a')]`
- L400: `const { result } = renderHook(() => useExecutionOverlay(TOPIC, [exec(A, 'anchor-a')], ui))`
- L419: `const { result } = renderHook(() => useExecutionOverlay(TOPIC, [exec(A, 'anchor-a')], ui))`
- L434: `renderHook(() => useExecutionOverlay(TOPIC, [exec(A, 'anchor-a')], ui, { onFinish }))`
- L449: `const { result } = renderHook(() => useExecutionOverlay(TOPIC, [exec(A)], []))`
- L461: `const { result } = renderHook(() => useExecutionOverlay(TOPIC, [exec(A, 'anchor-a')], ui))`
- L484: `{ initialProps: { execs: [exec(A, 'anchor-a')] } }`

### cherry-studio/src/renderer/pages/code/cliConfig/dotenv.ts
- L66: `const match = DOTENV_ENTRY_START.exec(lines[i])`

### cherry-studio/src/renderer/services/NotesSearchService.ts
- L115: `while ((match = pattern.exec(line)) !== null) {`

### cherry-studio/src/renderer/services/aiTransport/__tests__/ExecutionStreamOverlayService.test.ts
- L216: `service.syncExecutions(TOPIC, consumer, [exec(A, 'anchor-a')], getSeed)`
- L241: `service.syncExecutions(TOPIC, consumer, [exec(A, 'anchor-a')], getSeed)`
- L261: `service.syncExecutions(TOPIC, consumer, [exec(A, 'anchor-a')], getSeed)`
- L275: `service.syncExecutions(TOPIC, consumer, [exec(A, 'anchor-a')], getSeed)`
- L292: `service.syncExecutions(TOPIC, consumer, [exec(A, 'anchor-a'), exec(B, 'anchor-b')], seed)`
- L308: `service.syncExecutions(TOPIC, consumer2, [exec(A, 'anchor-a'), exec(B, 'anchor-b')], seed)`
- L323: `service.syncExecutions(TOPIC, consumer, [exec(A, 'anchor-a'), exec(B, 'anchor-b')], seed)`
- L349: `service.syncExecutions(TOPIC, consumer, [exec(A, 'anchor-a')], getSeed)`
- L372: `service.syncExecutions(TOPIC, consumer, [exec(A, 'anchor-a'), exec(B, 'anchor-b')], seed)`
- L389: `service.syncExecutions(TOPIC, consumer, [exec(B, 'anchor-b')], seed)`
- L402: `service.syncExecutions(TOPIC, consumer, [exec(A, 'anchor-a'), exec(B, 'anchor-b')], seed)`
- L421: `service.syncExecutions(TOPIC, consumer, [exec(A, 'anchor-a'), exec(B, 'anchor-b')], seed)`
- L437: `service.syncExecutions(TOPIC, consumer, [exec(A, 'anchor-a')], seed)`
- L457: `service.syncExecutions(TOPIC, consumer, [exec(A, 'anchor-b')], seed)`
- L467: `service.syncExecutions(TOPIC, consumer, [exec(A, 'anchor-a')], seed)`
- L491: `service.syncExecutions(TOPIC, consumer, [exec(A, 'anchor-a'), exec(B, 'anchor-b')], seed)`
- L507: `service.syncExecutions(TOPIC, consumer, [exec(A, 'anchor-a'), exec(B, 'anchor-b')], seed)`
- L524: `service.syncExecutions(TOPIC, consumer1, [exec(A, 'anchor-a')], getSeed)`
- L527: `service.syncExecutions(TOPIC, consumer2, [exec(A, 'anchor-a')], getSeed)`
- L545: `service.syncExecutions(TOPIC, consumer, [exec(A, 'anchor-a')], getSeed)`
- L566: `service.syncExecutions(topicId, consumer, [exec(A, 'anchor-a')], getSeed)`
- L585: `service.syncExecutions(topicId, consumer, [exec(A, 'anchor-a')], getSeed)`
- L597: `service.syncExecutions('leak-0', replacementConsumer, [exec(A, 'anchor-a')], getSeed)`

### cherry-studio/src/renderer/utils/citation.ts
- L27: `while ((match = MARKDOWN_CODE_PATTERN.exec(content)) !== null) {`
- L86: `while ((match = codeBlockRegex.exec(content)) !== null) {`
- L111: `while ((m = regex.exec(content)) !== null) {`

### cherry-studio/src/renderer/utils/image.ts
- L322: `while ((match = fontFaceRegex.exec(cssText)) !== null) {`
- L328: `while ((urlMatch = fontUrlRegex.exec(block)) !== null) {`

### cherry-studio/src/renderer/utils/naming.ts
- L263: `while ((match = endingPunctuationPattern.exec(candidate)) !== null) {`

### cherry-studio/src/renderer/utils/shiki.ts
- L254: `while ((match = codeBlockRegex.exec(markdown)) !== null) {`

### cherry-studio/src/shared/utils/blacklistMatchPattern.ts
- L38: `const execResult = matchPatternRegExp.exec(pattern)`

### cherry-studio/src/shared/utils/keywordSearch.ts
- L14: `while ((match = pattern.exec(input)) !== null) {`

### cherry-studio/v2-refactor-temp/tools/data-classify/scripts/DO-NOT-USE-extract-inventory.js
- L198: `while ((match = getItemRegex.exec(content)) !== null) {`
- L208: `while ((match = setItemRegex.exec(content)) !== null) {`
- L246: `while ((match = objectStyleRegex.exec(content)) !== null) {`
- L251: `while ((match = directStyleRegex.exec(content)) !== null) {`
- L286: `while ((match = tableRegex.exec(content)) !== null) {`
- L398: `while ((match = keyRegex.exec(enumContent)) !== null) {`

### cherry-studio/v2-refactor-temp/tools/data-classify/scripts/DO-NOT-USE-validate-generation.js
- L101: `while ((match = keyPattern.exec(content)) !== null) {`

### evidence/T9N/e27/pre_fix_snapshot/OpenCodeKernelManager.ts
- L14: `import { execFileSync, execSync, spawn, type ChildProcess } from 'node:child_process'`

### evidence/T9N/e31/probe_dev.py
- L33 [PS]: `r = subprocess.run(['powershell', '-NoProfile', '-Command', PS],`

### evidence/T9N/e31/run_green.py
- L64: `r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=cwd, shell=False)`

### evidence/T9N/e31/run_negative.py
- L40: `r = subprocess.run(`

### evidence/T9N/e31/run_red.py
- L30: `r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=cwd, shell=False)`

### evidence/T9N/e31/run_regression.py
- L40: `r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=cwd, shell=False)`

### evidence/T9N/e33/e33_matrix.py
- L100: `proc = subprocess.Popen(`

### evidence/T9N/e33/e33_mini_sse.py
- L110: `proc = subprocess.Popen(`

### evidence/T9N/e35/live_check.py
- L63: `r = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True, timeout=10)`
- L95: `bridge = subprocess.Popen(`

### evidence/T9N/e36/run_test.py
- L12: `r = subprocess.run(`

### modules/模块0_核适配层/test_e22_consumer_advisory.py
- L104: `async def _spawn(config: dict):`

### modules/模块0_核适配层/test_u0_governance_consumer.py
- L262: `async def _mock_spawn(self, config: dict) -> object:`
- L363: `async def _mock_spawn(self, config: dict) -> object:`
- L774: `async def _mock_spawn(self, config: dict) -> object:`
- L943: `async def _mock_spawn(self, config: dict) -> object:`
- L1068: `async def _mock_spawn(self, config: dict) -> object:`

### modules/模块0_核适配层/test_u0_governance_submission.py
- L129: `async def _spawn(config: dict):`
- L303: `async def _spawn(config: dict):`
- L638: `async def _spawn(config: dict):`
- L1090: `async def _spawn(config: dict):`
- L1189: `async def _spawn(config: dict):`

### modules/模块0_核适配层/test_u0_http_bridge.py
- L1127: `async def _mock_spawn(config: dict) -> object:`

### modules/模块0_核适配层/test_u0_p4_process_state.py
- L281: `async def counting_spawn(config):`
- L330: `async def counting_spawn(config):`
- L391: `proc = subprocess.run(`

### modules/模块0_核适配层/test_u0_subagent_spawn_budget.py
- L10: `- 真实入口 = u0_governance_consumer._spawn_homura（非 submission 路径；`await spawn(...)` 前的准入点）；`

### modules/模块0_核适配层/test_u0_subagent_state.py
- L183: `reg.spawn("c1")`
- L284: `reg.spawn(cid)`

### modules/模块0_核适配层/u0_governance_consumer.py
- L64: `# `await spawn(...)` **前**做并发准入（超限 ⇒ ConcurrencyLimitError，fail-loud，不静默放行/`
- L75: `def _admit_spawn(parent_id: str, *, kind: str, ref: str = "") -> str:`
- L623: `spawn_token = _admit_spawn(parent_session_id, kind="homura", ref=_ref_key)`
- L634: `handle = await spawn(spawn_config)`
- L713: `def _dispatch_async_spawn(coro: Any) -> None:`
- L742: `_dispatch_async_spawn(_spawn_homura(gov_event))`
- L883: `spawn_token = _admit_spawn(parent_session_id, kind="geass", ref=ref)`
- L891: `handle = await spawn(spawn_config)`
- L1022: `spawn_token = _admit_spawn(parent_session_id, kind="gn004", ref=ref)`
- L1030: `handle = await spawn(spawn_config)`
- L1713: `_dispatch_async_spawn(_spawn_geass(gov_event))`
- L1745: `_dispatch_async_spawn(_spawn_gn004(gov_event))`

### modules/模块0_核适配层/u0_subagent_state.py
- L376: `def spawn(self, session_id: str, at: Optional[int] = None) -> Dict[str, Any]:`

### modules/模块10_黑盒真相感知/launcher.py
- L31: `p = subprocess.Popen(cmd, cwd=HERE, stdout=sys.stdout, stderr=sys.stderr)`

### modules/模块10_黑盒真相感知/src/collector/orchestrator.ts
- L398: `const sig = n.agentName !== null ? /\(@(.+?) subagent\)/.exec(n.agentName) : null`

### modules/模块10_黑盒真相感知/src/shared/__tests__/depDag.assert.test.ts
- L24: `{ name: 'bare-builtin-import', re: /(?:import|from|require\()\s*['"](?:fs|path|os|child_process|worker_threads|process)['"]/ },`

### modules/模块10_黑盒真相感知/src/shared/__tests__/lexicon.test.ts
- L139: `const http = REASON_PREFIX_RULES[0].re.exec('http_503')`

### modules/模块3_控制面闸门/test_provider_mapper.py
- L288: `for banned in ("subprocess", "spawn(", "os.system", "Popen"):`

### modules/模块3_控制面闸门/test_s3a_e2e_submission.py
- L135: `async def _spawn(config: dict):`

### modules/模块5_独立评测调度/test_s3b_e2e.py
- L209: `async def _spawn(config: dict):`
- L695: `async def _failing_spawn(config: dict):`

### modules/模块8_IDE协同面/run_tests.py
- L32: `r = subprocess.run(ARGS, cwd=REAL, shell=True)`

### modules/模块9_IDE监视宿主/launcher.py
- L31: `p = subprocess.Popen(cmd, cwd=HERE, stdout=sys.stdout, stderr=sys.stderr)`

### modules/模块9_IDE监视宿主/scripts/diagAsarEvents.py
- L16: `proc = subprocess.Popen(`

### modules/模块9_IDE监视宿主/scripts/diagDirAsar.py
- L31: `proc = subprocess.Popen(`
- L47: `subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True)`

### modules/模块9_IDE监视宿主/scripts/runB6Probe.py
- L77: `proc = subprocess.Popen(args, cwd=MODULE9, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,`
- L92: `subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True)`

### modules/模块9_IDE监视宿主/scripts/runElectronProbes.py
- L86: `proc = subprocess.Popen(`
- L108: `subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True)`

### modules/模块9_IDE监视宿主/src/host/__tests__/stress/concurrency.6a4.test.ts
- L45: `// 形态映射登记（显式，不掩盖）：信道 = Node child_process IPC pipe 代替 Electron`
- L58: `import { spawn, type ChildProcess } from 'node:child_process'`
- L250: `const child = spawn(process.execPath, [resolveViteNodeCli(), PROBE_PATH], {`

### modules/模块9_IDE监视宿主/src/host/__tests__/stress/faultInjectionFlood.test.ts
- L17: `import { spawn, type ChildProcess } from 'node:child_process'`
- L112: `const child = spawn(process.execPath, [resolveViteNodeCli(), PROBE_PATH], {`

### modules/模块9_IDE监视宿主/src/host/__tests__/stress/faultInjectionProcess.test.ts
- L26: `import { spawn, type ChildProcess } from 'node:child_process'`
- L76: `const child = spawn(process.execPath, [resolveViteNodeCli(), PROBE_PATH], {`
- L218: `const child = spawn(process.execPath, [resolveViteNodeCli(), FAKE_MAIN_PATH], {`
- L233: `const m = /^FAKE_MAIN_READY child_pid=(\d+)$/.exec(t)`
- L263: `const fakeMain = spawn(`
- L267: ``const c=require('node:child_process').spawn(process.execPath,['-e','setInterval(()=>{},60000)'],{stdio:'ignore'});` +`
- L275: `const m = /CHILD_PID=(\d+)/.exec(String(d))`

### modules/模块9_IDE监视宿主/src/host/__tests__/stress/pathological.6a2.test.ts
- L17: `import { spawn } from 'node:child_process'`
- L314: `const resultB = /RESULT (\{.*\})/.exec(armB.stdout)`

### modules/模块9_IDE监视宿主/src/host/__tests__/stress/probes/fakeMainProbe.ts
- L17: `import { spawn } from 'node:child_process'`
- L33: `const child = spawn(process.execPath, [resolveViteNodeCli(), HOST_PROBE], {`

### modules/模块9_IDE监视宿主/src/host/__tests__/stress/probes/hostProbe.ts
- L6: `* process.parentPort 注入，本探针把 child_process IPC channel 桥成`

### modules/模块9_IDE监视宿主/src/shared/__tests__/depDag.assert.test.ts
- L17: `{ name: 'bare-builtin-import', re: /(?:import|from|require\()\s*['"](?:fs|path|os|child_process|worker_threads|process)['"]/ },`

### run_pnpm.py
- L11: `proc = subprocess.run(cmd, cwd=r'd:\eureka_agent\cherry-studio-v1.9', capture_output=True, text=True,`

### sandbox/f13_t9a6_a5_mdlt.py
- L110 [PS]: `out = subprocess.run(`
- L119: `out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], capture_output=True, text=True).stdout`
- L165: `subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)`

### sandbox/f13_t9a6_build.py
- L66: `proc = subprocess.run(cmd, cwd=MODULE8, capture_output=True, text=True,`

### sandbox/f13_t9a_env_snapshot.py
- L18 [PS]: `r = subprocess.run(`

### sandbox/f7_baseline_probe/g1b/build_assert.py
- L120: `p = subprocess.run([ELECTRON, '-e', script, require_path], capture_output=True, text=True,`

### sandbox/f7_baseline_probe/g1b/fuzz_runner.py
- L49: `proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,`

### sandbox/f7_baseline_probe/g1b/longpath_probe_runner.py
- L41: `proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,`

### sandbox/f7_baseline_probe/g2/g2_runner.py
- L42: `p = subprocess.run(cmd, env=base_env(), capture_output=True, text=True,`
- L53: `r = subprocess.run(['tasklist', '/FI', f'PID eq {pid}', '/NH', '/FO', 'CSV'],`
- L74: `proc = subprocess.Popen(cmd, env=base_env(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,`
- L97: `subprocess.run(['taskkill', '/F', '/PID', str(proc.pid)], capture_output=True)`
- L129: `subprocess.run(['taskkill', '/F', '/PID', str(child_pid)], capture_output=True)`

### sandbox/f7_baseline_probe/g2/probeSession.js
- L75: `this._spawn()`
- L79: `_spawn() {`
- L114: `this._spawn()`

### sandbox/f7_baseline_probe/g3a/ignorepaths_runner.py
- L33: `p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)`

### sandbox/f7_baseline_probe/launcher.py
- L21: `p = subprocess.Popen(cmd, cwd=HERE, stdout=sys.stdout, stderr=sys.stderr)`
- L29: `p = subprocess.Popen(cmd, cwd=HERE, stdout=sys.stdout, stderr=sys.stderr, shell=False)`

### sandbox/f7_baseline_probe/run_remaining.py
- L135: `p = subprocess.Popen([sys.executable, os.path.join(HERE, 'launcher.py')] + args,`

### test_reports/_dev_relaunch.py
- L3: `δ 教训：禁止 subprocess.run(capture_output) 拉永不退出进程——Popen DETACHED 后立即返回。`

### test_reports/dev_slow_probe.py
- L24: `p = subprocess.Popen([NODE, NPMCLI, 'run', 'dev'], cwd=CWD,`

### test_reports/e50_launch_dev.py
- L10: `subprocess.run(`

### test_reports/e51b_live/e51b2_launch_dev.py
- L40: `proc = subprocess.Popen(`

### test_reports/e51b_live/e51b2_run_arm.py
- L797 [PS]: `mp = subprocess.run(`

### test_reports/e51b_live/e51b2_sequence.py
- L102: `_bridge_proc = subprocess.Popen(`
- L122: `subprocess.run(["taskkill", "/PID", str(_bridge_proc.pid), "/T", "/F"],`
- L165: `subprocess.run([PY, str(HERE / "e51b2_launch_dev.py"), tag], check=True)`
- L171: `r = subprocess.run(`
- L185: `subprocess.run([PY, str(HERE / "e51b_shutdown_own.py"), tag], check=False)`

### test_reports/e51b_live/e51b_auto.py
- L72: `r1 = subprocess.run([PY, str(HERE / "e51b_sequence.py"), "A1", "B1"],`
- L78: `r2 = subprocess.run([PY, str(HERE / "e51b_sequence.py"), "A2", "B2"],`

### test_reports/e51b_live/e51b_diag.py
- L142: `subprocess.run([sys.executable, str(HERE / "e51b_launch_dev.py"), TAG], check=True)`
- L154: `subprocess.run([sys.executable, str(HERE / "e51b_shutdown_own.py"), TAG], check=False)`
- L181: `subprocess.run([sys.executable, str(HERE / "e51b_shutdown_own.py"), TAG], check=False)`

### test_reports/e51b_live/e51b_launch_dev.py
- L25: `proc = subprocess.Popen(`

### test_reports/e51b_live/e51b_sequence.py
- L80: `subprocess.run([PY, str(HERE / "e51b_launch_dev.py"), tag], check=True)`
- L86: `r = subprocess.run(`
- L100: `subprocess.run([PY, str(HERE / "e51b_shutdown_own.py"), tag], check=False)`

### test_reports/e51b_live/e51b_shutdown_own.py
- L29: `r = subprocess.run(["taskkill", "/PID", node_pid, "/T", "/F"], capture_output=True, text=True)`

### test_reports/e51b_live/e51b_wait_ports.py
- L44 [PS]: `r = subprocess.run(`

### test_reports/e51b_live/e51c_rerun2_arm.py
- L727 [PS]: `mp = subprocess.run(`

### test_reports/e51b_live/e51c_rerun2_sequence.py
- L110: `_bridge_proc = subprocess.Popen(`
- L130: `subprocess.run(["taskkill", "/PID", str(_bridge_proc.pid), "/T", "/F"],`
- L176: `subprocess.run([PY, str(HERE / "e51b2_launch_dev.py"), tag], check=True)`
- L182: `r = subprocess.run(`
- L196: `subprocess.run([PY, str(HERE / "e51b_shutdown_own.py"), tag], check=False)`

### test_reports/e51b_live/e51c_rerun3_arm.py
- L728 [PS]: `mp = subprocess.run(`

### test_reports/e51b_live/e51c_rerun3_sequence.py
- L110: `_bridge_proc = subprocess.Popen(`
- L130: `subprocess.run(["taskkill", "/PID", str(_bridge_proc.pid), "/T", "/F"],`
- L176: `subprocess.run([PY, str(HERE / "e51b2_launch_dev.py"), tag], check=True)`
- L182: `r = subprocess.run(`
- L196: `subprocess.run([PY, str(HERE / "e51b_shutdown_own.py"), tag], check=False)`

### test_reports/e51b_live/e51c_rerun_arm.py
- L725 [PS]: `mp = subprocess.run(`

### test_reports/e51b_live/e51c_rerun_sequence.py
- L109: `_bridge_proc = subprocess.Popen(`
- L129: `subprocess.run(["taskkill", "/PID", str(_bridge_proc.pid), "/T", "/F"],`
- L175: `subprocess.run([PY, str(HERE / "e51b2_launch_dev.py"), tag], check=True)`
- L181: `r = subprocess.run(`
- L195: `subprocess.run([PY, str(HERE / "e51b_shutdown_own.py"), tag], check=False)`

### test_reports/e51b_live/t12_justify.py
- L170: `subprocess.run([PY, str(HERE / "e51b_launch_dev.py"), "T12"], check=True)`
- L194: `subprocess.run([PY, str(HERE / "e51b_shutdown_own.py"), "T12"], check=False)`
- L269: `subprocess.run([PY, str(HERE / "e51b_shutdown_own.py"), "T12"], check=False)`

### test_reports/f13_ab_inline.py
- L20: `r = subprocess.run(`

### test_reports/f13_b2_batch_run.py
- L35: `r = subprocess.run(`

### test_reports/f13_b3_v3_main_suite.py
- L23: `r = subprocess.run(cmd, cwd=r"d:\eureka_agent", capture_output=True, text=True,`

### test_reports/f13_b3_v3_unittests.py
- L16: `r = subprocess.run(cmd, cwd=r"d:\eureka_agent\cherry-studio-v1.9", capture_output=True,`

### test_reports/f13_b5_d_b5_1_suite_check.py
- L34: `r = subprocess.run(`

### test_reports/f13_b6_env.py
- L36 [PS]: `out = subprocess.run(`

### test_reports/f13_b6a_bridge_proc.py
- L5 [PS]: `out = subprocess.run(`

### test_reports/f13_b6a_lib.py
- L43 [PS]: `out = subprocess.run(`
- L62: `r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)`

### test_reports/f13_b6c_case46.py
- L151 [PS]: `kill = subprocess.run(`

### test_reports/f13_b7_case59_diag.py
- L18 [PS]: `out = subprocess.run(`
- L26 [PS]: `r = subprocess.run(`

### test_reports/f13_b7a_dev_persist.py
- L10: `proc = subprocess.Popen(`

### test_reports/f13_b7a_devdiag.py
- L10: `proc = subprocess.Popen(`

### test_reports/f13_b8_d1_env_doctor.py
- L25 [PS]: `r = subprocess.run(["powershell", "-NoProfile", "-Command", PS],`

### test_reports/f13_b8_d1_step6_envcheck.py
- L90: `r = subprocess.run([sys.executable, r"d:\eureka_agent\test_reports\f13_b8_d1_migrate_check.py"],`

### test_reports/f13_b8_d1_summary.py
- L77: `s["instrument_incident"] = ("面4 首次执行时探针用 subprocess.run(capture_output) 拉 start_dev.py，"`

### test_reports/f13_d4b_regress.py
- L39: `r = subprocess.run([PNPM, 'vitest', '--project', project, '--run', f],`

### test_reports/f13_d9_env_r2.py
- L40 [PS]: `ps = subprocess.run(`

### test_reports/f13_dump_transform.py
- L43: `p = subprocess.run([NODE, path], cwd=CHERRY, capture_output=True,`

### test_reports/f13_run_integration.py
- L9: `r = subprocess.run(`

### test_reports/f13_run_suite.py
- L53: `p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,`

### test_reports/f13_t75_browser_reconcile.py
- L40: `r = subprocess.run(`

### test_reports/f13_t75_d9_browser_batch.py
- L30: `r = subprocess.run(`

### test_reports/f13_t75_d9_regress.py
- L29: `r = subprocess.run([PNPM] + args, cwd=cwd, capture_output=True, text=True,`

### test_reports/f13_t9a4_run.py
- L17: `r = subprocess.run(cmd, cwd=CHERRY, stdout=f, stderr=subprocess.STDOUT)`

### test_reports/f13_t9i2_runner.py
- L30: `proc = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True,`

### test_reports/f13_t9i2_typecheck_runner.py
- L19: `proc = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True,`

### test_reports/f13_t9j3_runner.py
- L28: `proc = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True,`

### test_reports/f13_t9j3_typecheck_runner.py
- L15: `proc = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True,`

### test_reports/f13_t9j_e21_runner.py
- L27: `proc = subprocess.run(cmd, cwd=str(MOD8), capture_output=True, text=True,`

### test_reports/f13_t9k_pytest_runner.py
- L39: `proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True,`

### test_reports/f13_t9k_typecheck.py
- L13: `proc = subprocess.run(cmd, cwd=str(CWD), capture_output=True, text=True,`

### test_reports/f13_t9k_vitest_runner.py
- L23: `proc = subprocess.run(cmd, cwd=str(CWD), capture_output=True, text=True,`

### test_reports/f13_t9m_reg_main_runner.py
- L13: `p = subprocess.run(`

### test_reports/f13_t9m_runner.py
- L29: `p = subprocess.run(`

### test_reports/f13_t9mdlt_dist_build.py
- L13: `proc = subprocess.run(`

### test_reports/f13_t9mdlt_e19_b3.py
- L28: `out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True).stdout`
- L85: `subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)`
- L114: `relaunch = subprocess.run(`

### test_reports/f13_t9mdlt_e19_b4.py
- L34: `out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True).stdout`
- L141: `subprocess.run(["taskkill", "/PID", str(bpid), "/T", "/F"], capture_output=True)`

### test_reports/f13_t9mdlt_final.py
- L21: `o = subprocess.run(["netstat", "-ano"], capture_output=True, text=True).stdout`

### test_reports/f13_t9n6c_run.py
- L14: `p = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True,`

### test_reports/f13_t9n6d_dev.py
- L21 [PS]: `return subprocess.run(['powershell', '-NoProfile', '-Command', cmd],`

### test_reports/f13_t9n6d_suites.py
- L27: `p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, shell=shell,`

### test_reports/f13_t9n_e23_live.py
- L51 [PS]: `r = subprocess.run(`

### test_reports/f13_t9n_e25b_run_suite.py
- L17: `proc = subprocess.run(cmd, cwd=mod_dir, capture_output=True, text=True,`

### test_reports/f13_t9n_e29a_baseline.py
- L26: `p = subprocess.run([NODE, *args], cwd=cwd, capture_output=True, text=True,`

### test_reports/f13_t9n_e29a_live_export.py
- L131 [PS]: `pid_probe = subprocess.run(`

### test_reports/f13_t9n_e29b_beta_proc.py
- L26: `proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,`

### test_reports/f13_t9p1_run.py
- L11: `p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace')`

### test_reports/f16_live/e5_case_lib.py
- L85 [PS]: `out = subprocess.run(`

### test_reports/f16_live/e6_presnap/orchestrator.ts
- L398: `const sig = n.agentName !== null ? /\(@(.+?) subagent\)/.exec(n.agentName) : null`

### test_reports/f16_live/e6_realpkg_replay.mjs
- L23: `const mType = /claim_vs_structure: (\S+) 声称 parent=/.exec(i.detail)`
- L24: `const mPid = /声称 parent=(\S+)/.exec(i.detail)`

### test_reports/f16_live/pw_probe/run_node_probe.py
- L35: `p = subprocess.run([NODE, script, pw_dir, endpoint, timeout_ms],`

### test_reports/f17_r1/f17_r1_run_arm.py
- L144 [f17]: `r = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L578 [f17]: `for line in subprocess.run(`

### test_reports/f17_r1/f17_r1_seq.py
- L146 [f17]: `_bridge_proc = subprocess.Popen(`
- L174 [f17]: `subprocess.run(["taskkill", "/PID", str(_bridge_proc.pid), "/T", "/F"],`
- L185 [f17]: `proc = subprocess.Popen(`
- L211 [f17]: `r = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L273 [f17]: `r = subprocess.run(["taskkill", "/PID", node_pid, "/T", "/F"], capture_output=True, text=True)`
- L376 [f17]: `r = subprocess.run(`

### test_reports/f17_r3/f17_r3_run_arm.py
- L167 [f17]: `r = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L256 [f17]: `r = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L280 [f17]: `subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True)`
- L295 [f17]: `proc = subprocess.Popen(`
- L670 [f17]: `for line in subprocess.run(`

### test_reports/f17_r3/f17_r3_seq.py
- L146 [f17]: `out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L161 [f17]: `_bridge_proc = subprocess.Popen(`
- L185 [f17]: `out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L193 [f17]: `subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True)`
- L196 [f17]: `subprocess.run(["taskkill", "/PID", str(_bridge_proc.pid), "/T", "/F"],`
- L209 [f17]: `proc = subprocess.Popen(`
- L235 [f17]: `r = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L297 [f17]: `r = subprocess.run(["taskkill", "/PID", node_pid, "/T", "/F"], capture_output=True, text=True)`
- L407 [f17]: `r = subprocess.run(`

### test_reports/f17_r4/c/f17_r4c_i7check.py
- L23 [f17]: `out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`

### test_reports/f17_r4/c/f17_r4c_run_arm.py
- L167 [f17]: `r = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L256 [f17]: `r = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L280 [f17]: `subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True)`
- L295 [f17]: `proc = subprocess.Popen(`
- L935 [f17]: `for line in subprocess.run(`

### test_reports/f17_r4/c/f17_r4c_seq.py
- L149 [f17]: `out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L164 [f17]: `_bridge_proc = subprocess.Popen(`
- L188 [f17]: `out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L196 [f17]: `subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True)`
- L199 [f17]: `subprocess.run(["taskkill", "/PID", str(_bridge_proc.pid), "/T", "/F"],`
- L212 [f17]: `proc = subprocess.Popen(`
- L238 [f17]: `r = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L300 [f17]: `r = subprocess.run(["taskkill", "/PID", node_pid, "/T", "/F"], capture_output=True, text=True)`
- L413 [f17]: `r = subprocess.run(`

### test_reports/f17_r4/d/d_d_i7check.py
- L24 [f17]: `out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`

### test_reports/f17_r4/d/d_d_run_arm.py
- L173 [f17]: `r = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L265 [f17]: `r = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L289 [f17]: `subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True)`
- L304 [f17]: `proc = subprocess.Popen(`
- L1459 [f17]: `for line in subprocess.run(`

### test_reports/f17_r4/d/d_d_seq.py
- L190 [f17]: `out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L215 [f17]: `_bridge_proc = subprocess.Popen(`
- L239 [f17]: `out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L247 [f17]: `subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True)`
- L250 [f17]: `subprocess.run(["taskkill", "/PID", str(_bridge_proc.pid), "/T", "/F"],`
- L263 [f17]: `proc = subprocess.Popen(`
- L289 [f17]: `r = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L351 [f17]: `r = subprocess.run(["taskkill", "/PID", node_pid, "/T", "/F"], capture_output=True, text=True)`
- L484 [f17]: `r = subprocess.run(`

### test_reports/f17_r4/d/r6/st1/st1_jslist_check.py
- L17 [f17]: `r = subprocess.run([node, '--check', fp], capture_output=True, text=True, encoding='utf-8', errors='replace')`

### test_reports/f17_r4/f17_r4_vitest_runner.py
- L26 [f17]: `proc = subprocess.run(`

### test_reports/f17_r5/diag/l2_trigger.py
- L68 [f17]: `proc = subprocess.Popen([sys.executable, "-m", "modules.模块0_核适配层.u0_http_bridge"],`
- L119 [f17]: `o = subprocess.run(["netstat", "-ano"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout`
- L122 [f17]: `subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True)`

### test_reports/f17_r5/diag/l5_debug_bridge.py
- L56 [f17]: `proc = subprocess.Popen([sys.executable, str(HERE / "bridge_debug_wrapper.py")],`
- L79 [f17]: `o = subprocess.run(["netstat", "-ano"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout`
- L82 [f17]: `subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True)`

### test_reports/f17_r5/diag/l6_trace_run.py
- L59 [f17]: `proc = subprocess.Popen([sys.executable, str(HERE / "bridge_trace_wrapper.py")],`
- L82 [f17]: `o = subprocess.run(["netstat", "-ano"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout`
- L85 [f17]: `subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True)`

### test_reports/f17_r5/diag/l7_ab.py
- L91 [f17]: `proc = subprocess.Popen([sys.executable, "-m", "modules.模块0_核适配层.u0_http_bridge"],`
- L139 [f17]: `o = subprocess.run(["netstat", "-ano"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout`
- L142 [f17]: `subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True)`

### test_reports/f17_r5/diag/live_watch_L1.py
- L67 [f17]: `proc = subprocess.Popen([sys.executable, "-m", "modules.模块0_核适配层.u0_http_bridge"],`
- L105 [f17]: `out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout`
- L108 [f17]: `subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True)`

### test_reports/f17_r5/f17_r5_i7check.py
- L23 [f17]: `out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`

### test_reports/f17_r5/f17_r5_run_arm.py
- L216 [f17]: `r = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L308 [f17]: `r = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L332 [f17]: `subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True)`
- L347 [f17]: `proc = subprocess.Popen(`
- L1109 [f17]: `for line in subprocess.run(`

### test_reports/f17_r5/f17_r5_seq.py
- L151 [f17]: `return subprocess.Popen(`
- L196 [f17]: `_xr6_proxy_proc = subprocess.Popen(`
- L228 [f17]: `out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L265 [f17]: `out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L274 [f17]: `subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True)`
- L277 [f17]: `subprocess.run(["taskkill", "/PID", str(_bridge_proc.pid), "/T", "/F"],`
- L280 [f17]: `subprocess.run(["taskkill", "/PID", str(_xr6_proxy_proc.pid), "/T", "/F"],`
- L294 [f17]: `proc = subprocess.Popen(`
- L320 [f17]: `r = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L382 [f17]: `r = subprocess.run(["taskkill", "/PID", node_pid, "/T", "/F"], capture_output=True, text=True)`
- L538 [f17]: `r = subprocess.run(`

### test_reports/f17_r5/probe_event_ownership.py
- L54 [f17]: `proc = subprocess.Popen([PY, "-m", "modules.模块0_核适配层.u0_http_bridge"], cwd=r"d:\eureka_agent",`
- L95 [f17]: `out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout`
- L98 [f17]: `subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True)`

### test_reports/f17_r5/probe_event_path.py
- L55 [f17]: `proc = subprocess.Popen([PY, "-m", "modules.模块0_核适配层.u0_http_bridge"], cwd=r"d:\eureka_agent",`
- L98 [f17]: `pids = subprocess.run(["netstat", "-ano"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout`
- L101 [f17]: `subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True)`

### test_reports/f17_r5/run_browser.py
- L31 [f17]: `r = subprocess.run(cmd, cwd=str(CHERRY), env=env, capture_output=True, text=True,`

### test_reports/f17_r5/run_pnpm.py
- L30 [f17]: `r = subprocess.run(cmd, cwd=str(CHERRY), env=env, capture_output=True, text=True,`

### test_reports/f17_r5/run_pnpm_main.py
- L29 [f17]: `r = subprocess.run(cmd, cwd=str(CHERRY), env=env, capture_output=True, text=True,`

### test_reports/f17_r5/run_renderer.py
- L34 [f17]: `r = subprocess.run(cmd, cwd=str(CHERRY), env=env, capture_output=True, text=True,`

### test_reports/f17_r5/run_typecheck.py
- L29 [f17]: `r = subprocess.run(cmd, cwd=str(CHERRY), env=env, capture_output=True, text=True,`

### test_reports/f17_r5/run_typecheck_direct.py
- L19 [f17]: `r = subprocess.run(cmd, cwd=CHERRY, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800)`

### test_reports/f17_r5/run_unit.py
- L29 [f17]: `r = subprocess.run(cmd, cwd=str(CHERRY), env=env, capture_output=True, text=True,`

### test_reports/f17_u1/_check_js.py
- L23: `r = subprocess.run([NODE, "--check", p], capture_output=True, text=True, encoding="utf-8", errors="replace")`

### test_reports/f17_u1/f17_u1_i7check.py
- L25: `r = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`

### test_reports/f17_u1/f17_u1_seq.py
- L153: `_bridge_proc = subprocess.Popen(`
- L176: `out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L184: `subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True)`
- L187: `subprocess.run(["taskkill", "/PID", str(_bridge_proc.pid), "/T", "/F"],`
- L200: `proc = subprocess.Popen(`
- L222: `r = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L282: `r = subprocess.run(["taskkill", "/PID", node_pid, "/T", "/F"], capture_output=True, text=True)`
- L383: `r = subprocess.run(`

### test_reports/f18_a2_tsgo.py
- L26: `r = subprocess.run(cmd, cwd=CHERRY, stdout=f, stderr=subprocess.STDOUT)`

### test_reports/f18_a2_vitest.py
- L23: `r = subprocess.run(cmd, cwd=CHERRY, stdout=f, stderr=subprocess.STDOUT)`

### test_reports/f18_a32_tsgo.py
- L24: `r = subprocess.run(cmd, cwd=CHERRY, stdout=f, stderr=subprocess.STDOUT)`

### test_reports/f18_a32_vitest.py
- L17: `r = subprocess.run(cmd, cwd=CHERRY, stdout=f, stderr=subprocess.STDOUT)`

### test_reports/f18_b2_lib.py
- L31 [PS]: `r = subprocess.run(["powershell", "-Command", ps.format(p=port)],`

### test_reports/f18_b2_occlu.py
- L25 [PS]: `out = subprocess.run(`

### test_reports/f18_b2_procs.py
- L14 [PS]: `r = subprocess.run(["powershell", "-Command", ps], capture_output=True, text=True, timeout=30)`

### test_reports/f18_b2_unblock.py
- L26 [PS]: `out = subprocess.run(`

### test_reports/f18_b2_windowfx.py
- L33 [PS]: `out = subprocess.run(`

### test_reports/f19_live/e2_r2_ablation_runner.py
- L15: `r = subprocess.run(`

### test_reports/f19_live/e3_run_vitest.py
- L37: `proc = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True, encoding="utf-8", errors="replace")`

### test_reports/f19_live/e4_vitest_runner.py
- L17: `r = subprocess.run(`

### test_reports/f19_live/e5_typecheck_runner.py
- L17: `r = subprocess.run(`

### test_reports/f19_live/e6_typecheck_final_runner.py
- L16: `r = subprocess.run(`

### test_reports/f19_live/e6b_detail.py
- L10 [PS]: `r = subprocess.run(["powershell", "-NoProfile", "-Command",`

### test_reports/f19_live/e6b_env_check.py
- L36: `r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)`

### test_reports/f19_live/e6b_f17alive.py
- L10 [PS]: `r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],`

### test_reports/f19_live/e6b_freshness.py
- L11 [PS]: `r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],`

### test_reports/f19_live/e6b_instance_probe.py
- L10 [PS]: `r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],`

### test_reports/f19_live/e6b_newinst.py
- L14 [PS]: `r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],`

### test_reports/f19_live/e6b_spectrum.py
- L34 [PS]: `r = subprocess.run(["powershell", "-NoProfile", "-Command",`
- L55 [PS]: `r = subprocess.run(["powershell", "-NoProfile", "-Command",`

### test_reports/f19_live/e6b_srcfresh.py
- L12 [PS]: `r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],`

### test_reports/f19_live/e6b_window_watch.py
- L12 [PS]: `r = subprocess.run(["powershell", "-NoProfile", "-Command",`
- L54: `p = subprocess.run([sys.executable, "-X", "utf8", "e6b_b5_live_rounds.py"],`

### test_reports/f19_live/e6c_case2_calib.py
- L135 [PS]: `r = subprocess.run(`

### test_reports/f19_live/e6c_restored_construct.py
- L148 [PS]: `r = subprocess.run(`

### test_reports/f19_live/e7a_typecheck.py
- L16: `r = subprocess.run(`

### test_reports/f19_live/e7b_run_typecheck.py
- L31: `proc = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True, encoding="utf-8", errors="replace")`

### test_reports/f19_live/e7b_run_vitest.py
- L35: `proc = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True, encoding="utf-8", errors="replace")`

### test_reports/f19_live/e8nest_construct.py
- L429 [PS]: `r = subprocess.run(`

### test_reports/f19_live/e8nest_faces.py
- L159 [PS]: `r = subprocess.run(`

### test_reports/f19_live/e9_nest2_live.presnap.py
- L639 [PS]: `r = subprocess.run(`

### test_reports/f19_live/e9_nest2_live.py
- L639 [PS]: `r = subprocess.run(`

### test_reports/f19_live/e9_nest2_live_closure.py
- L733: `r = subprocess.run(["netstat", "-ano", "-p", "tcp"], capture_output=True,`

### test_reports/f19_live/e9_nest2_live_closure2.py
- L743: `r = subprocess.run(["netstat", "-ano", "-p", "tcp"], capture_output=True,`

### test_reports/f19_live/e9_nest_live.py
- L71 [PS]: `r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],`

### test_reports/f19_live/e9_run_typecheck.py
- L31: `proc = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True, encoding="utf-8", errors="replace")`

### test_reports/f19_live/e9_run_vitest.py
- L38: `proc = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True, encoding="utf-8", errors="replace")`

### test_reports/f19_live/e9r3_o3_prep_selfcheck.py
- L29: `r1 = subprocess.run([BIN, "debug", "config"], cwd=PROJ, capture_output=True, timeout=120)`
- L33: `r2 = subprocess.run([BIN, "debug", "config"], cwd=PROJ, env=env_temp, capture_output=True, timeout=120)`

### test_reports/f19_live/e9r3_o3_red_runner.py
- L28: `proc = subprocess.Popen(argv, cwd=DIR, env=env, stdout=out, stderr=err)`

### test_reports/f19_live/e9r3b_config_schema_check.py
- L8: `r = subprocess.run([BIN, "debug", "config"], cwd=r"D:\eureka_agent", capture_output=True, timeout=120)`

### test_reports/f19_live/e9r3b_explore_runner.py
- L25: `proc = subprocess.Popen(argv, cwd=DIR, stdout=out, stderr=err)`

### test_reports/f19_live/e9r3b_probe_help.py
- L8: `r = subprocess.run([BIN] + args, cwd=r"D:\eureka_agent", capture_output=True, timeout=120)`

### test_reports/f19_live/e9r3b_trivial_debug.py
- L12: `r = subprocess.run(argv, cwd=r"D:\eureka_agent", capture_output=True, timeout=300)`

### test_reports/f19_live/e9r4b_run_typecheck.py
- L30: `proc = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True, encoding="utf-8", errors="replace")`

### test_reports/f19_live/e9r4b_run_vitest.py
- L35: `proc = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True, encoding="utf-8", errors="replace")`

### test_reports/f20_live/b6/b6_3d_a/run_oxlint.py
- L24: `proc = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True, encoding="utf-8", errors="replace")`

### test_reports/f20_live/b6/b6_3d_a/run_tsgo.py
- L30: `proc = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True, encoding="utf-8", errors="replace")`

### test_reports/f20_live/b6/b6_3d_a/run_vitest.py
- L30: `proc = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True, encoding="utf-8", errors="replace")`

### test_reports/f20_live/b6/c1_3_run_tsgo.py
- L24: `proc = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True, encoding="utf-8", errors="replace")`

### test_reports/f20_live/b6/c1_3_run_vitest.py
- L35: `proc = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True, encoding="utf-8", errors="replace")`

### test_reports/f20_live/b6/c1_3_tsgo_negcontrol.py
- L24: `r = subprocess.run(`
- L35: `r2 = subprocess.run(`

### test_reports/f20_live/b6/c1_final_acceptance/run_tsgo.py
- L30: `proc = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True, encoding="utf-8", errors="replace")`

### test_reports/f20_live/b6/c1_final_acceptance/run_vitest.py
- L30: `proc = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True, encoding="utf-8", errors="replace")`

### test_reports/f20_live/fi2_v2.py
- L67: `subprocess.run(["taskkill", "/PID", str(bpid), "/F"], capture_output=True, timeout=20)`

### test_reports/f20_live/l3/l3_probe.py
- L95 [PS]: `out = subprocess.run(`

### test_reports/f20_live/r1_abort_replay.py
- L301 [PS]: `out = subprocess.run(`
- L745: `subprocess.run(["taskkill", "/PID", str(bpid), "/F"], capture_output=True, timeout=20)`
- L818 [PS]: `out = subprocess.run(`

### test_reports/f20_live/r1_fi_residual.py
- L278: `subprocess.run(["taskkill", "/PID", str(bpid), "/F"], capture_output=True, timeout=20)`
- L361 [PS]: `out = subprocess.run(`
- L389 [PS]: `out = subprocess.run(`

### test_reports/f20_live/wave/w0_envcheck.py
- L50 [PS]: `out = subprocess.run(`
- L76 [PS]: `out = subprocess.run(`

### test_reports/f20_live/wave/wlib.py
- L240 [PS]: `out = subprocess.run(`

### test_reports/f21/d1fix/run_vitest.py
- L26: `r = subprocess.run(cmd, cwd=CHERRY, shell=False)`

### test_reports/f21/e3/sample/xterm.js
- L1: `!function(e,t){if("object"==typeof exports&&"object"==typeof module)module.exports=t();else if("function"==typeof define&&define.amd)define([],t);else{var i=t();for(var s in i)("ob`

### test_reports/f21/e4/run_probe.py
- L33: `r = subprocess.run(`
- L48: `out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True).stdout`

### test_reports/f21/live/apifix/.bundle/probe_api_boot.mjs
- L4019: `import { execSync } from "node:child_process";`

### test_reports/f21/live/apifix/run_probe.py
- L108: `b = subprocess.run([node, NODE_ESBUILD_BUILD], cwd=CHERRY, capture_output=True, text=True, timeout=180)`
- L148: `proc = subprocess.run([node, BUNDLE], cwd=CHERRY, env=env, capture_output=True,`

### test_reports/f21/live/b2/b2_lib.py
- L61: `out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L80 [PS]: `out = subprocess.run(["powershell", "-NoProfile", "-Command", _PS_PROCS],`
- L127: `r = subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],`

### test_reports/f21/live/b2fix/sandbox/assert_config_plane.py
- L37: `proc = subprocess.run([NODE, PROBE, offset_arg], cwd=CHERRY,`

### test_reports/f21/live/b2fix/sandbox/green_build_smoke.py
- L41: `proc = subprocess.run([NODE, EV_CLI, 'build'], cwd=CHERRY, env=env,`

### test_reports/f21/live/b2fix/sandbox/green_dev_cachedir.py
- L47: `proc = subprocess.Popen([NODE, EV_CLI, 'dev', '--rendererOnly'], cwd=CHERRY, env=env,`

### test_reports/f21/live/b2fix/sandbox/green_regression.py
- L16: `proc = subprocess.run(cmd, cwd=CHERRY, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,`

### test_reports/f21/live/b2fix/sandbox/t1_biome_mtime.py
- L36: `proc = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True, encoding='utf-8', errors='replace')`

### test_reports/f21/live/b2fix/sandbox/t2_dual_build.py
- L96: `subprocess.Popen([NODE, build_js, os.path.join(SB, 'projA'), SHARED_OUT, 'AAA'],`
- L98: `subprocess.Popen([NODE, build_js, os.path.join(SB, 'projB'), SHARED_OUT, 'BBB'],`

### test_reports/f21/live/d1live/d1l_k4.py
- L36: `out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"],`

### test_reports/f21/live/d1live/d1l_lib.py
- L72: `out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L87: `r = subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],`
- L119 [PS]: `out = subprocess.run(["powershell", "-NoProfile", "-Command", _PS_PROCS],`
- L143 [PS]: `out = subprocess.run(["powershell", "-NoProfile", "-Command",`

### test_reports/f21/live/dbfix/run_probe.py
- L62: `proc = subprocess.run(`

### test_reports/f21/live/dbfix/run_regression.py
- L12: `proc = subprocess.run(argv, cwd=CHERRY, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)`

### test_reports/f21/live/fix_k1/b2_runner.py
- L42: `r = subprocess.run([sys.executable, "-u", r"d:\eureka_agent\test_reports\f21\live\fix_k1\b2_raw.py"],`

### test_reports/f21/live/fix_k1/run_probe.py
- L24: `p = subprocess.run(`

### test_reports/f21/live/fix_k1/run_typecheck.py
- L16: `p = subprocess.run(cmd, cwd=CHERRY, shell=False, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=420)`

### test_reports/f21/live/r3/run_ta.py
- L22: `p = subprocess.run(cmd, cwd=CHERRY, shell=False, stdout=subprocess.PIPE,`

### test_reports/f21/live/r4seed/r4s_k5.py
- L229: `out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"],`

### test_reports/f21/live/r4seed/r4s_lib.py
- L54: `out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L69: `r = subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],`
- L183 [PS]: `out = subprocess.run(["powershell", "-NoProfile", "-Command", _PS_PROCS],`

### test_reports/f21/live/rverifyB/r1b_case.py
- L101 [PS]: `r = subprocess.run(["powershell", "-NoProfile", "-Command",`

### test_reports/f21/live/rverifyB/rb_common.py
- L133 [PS]: `r = subprocess.run(["powershell", "-NoProfile", "-Command",`

### test_reports/f21/r8/demo/demo_lib.py
- L140 [PS]: `out = subprocess.run(["powershell", "-NoProfile", "-Command", _MEM_PS],`

### test_reports/f21/r8/demo/incident_cleanup_1.py
- L24: `r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)`

### test_reports/f21/r8/demo/pa_demo.py
- L138: `async def confirm_spawn(page, attempts=3):`
- L252: `confirmed, cst, cerrs = await confirm_spawn(page)`

### test_reports/f21/r8/demo2/env_recon.py
- L19: `out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`
- L64 [PS]: `out = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True,`

### test_reports/f21/r8/impl/badge/run_vitest.py
- L29: `p = subprocess.run(`

### test_reports/f21/r8/impl/f1/run_biome_format.py
- L16: `p = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True,`

### test_reports/f21/r8/impl/f1/run_eslint.py
- L16: `p = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True,`

### test_reports/f21/r8/impl/f1/run_eslint_fix.py
- L16: `p = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True,`

### test_reports/f21/r8/impl/f1/run_typecheck.py
- L17: `p = subprocess.run([PNPM, 'run', script], cwd=CHERRY, capture_output=True, text=True,`

### test_reports/f21/r8/impl/f1/run_vitest.py
- L32: `p = subprocess.run(`

### test_reports/f21/r8/impl/f2/run_biome_format.py
- L16: `p = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True,`

### test_reports/f21/r8/impl/f2/run_eslint.py
- L16: `p = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True,`

### test_reports/f21/r8/impl/f2/run_typecheck.py
- L17: `p = subprocess.run([PNPM, 'run', script], cwd=CHERRY, capture_output=True, text=True,`

### test_reports/f21/r8/impl/f2/run_vitest.py
- L30: `p = subprocess.run(`

### test_reports/f21/r8/impl/run_typecheck.py
- L17: `p = subprocess.run([PNPM, 'run', script], cwd=CHERRY, capture_output=True, text=True,`

### test_reports/f21/r8/impl/watcher-path/run_typecheck.py
- L17: `p = subprocess.run([PNPM, 'run', script], cwd=CHERRY, capture_output=True, text=True,`

### test_reports/f21/r8/impl/watcher-path/run_vitest.py
- L27: `p = subprocess.run(`

### test_reports/f21/r9/badge/run_vitest.py
- L28: `p = subprocess.run(`

### test_reports/f21/r9/console/browser_trap.py
- L35: `r = subprocess.run(PS + ['(Get-Process | Select-Object -ExpandProperty Id) -join ","'],`
- L43: `r = subprocess.run(PS + [f'Get-CimInstance Win32_Process -Filter "ProcessId={pid}" | Select-Object ProcessId,ParentProcessId,Name,CreationDate,CommandLine | ConvertTo-Json -Compres`
- L64: `r = subprocess.run(PS + ['Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId,Name,CreationDate,CommandLine | ConvertTo-Json -Compress'],`

### test_reports/f21/r9/console/presnap/test_bridge_supervisor.py
- L118: `child = subprocess.Popen([sys.executable, '-c', child_src],`
- L134: `def test_attach_does_not_spawn():`
- L167: `def test_lock_busy_loser_backoff_no_spawn():`

### test_reports/f21/r9/redcopy/run_vitest.py
- L28: `p = subprocess.run(`

### test_reports/f21/r9/unified/p0_launch.py
- L33 [PS]: `r = subprocess.run(["powershell", "-NoProfile", "-Command", ps],`

### test_reports/f21/r9/unified/p0_proc_map.py
- L25 [PS]: `out = subprocess.run(["powershell", "-NoProfile", "-Command", PS],`
- L66: `ns = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,`

### test_reports/f21/r9/unified/u_lib.py
- L179 [PS]: `out = subprocess.run(`

### test_reports/f7_b6_20260912/m7_probe/runB6GateEarly.py
- L47: `proc = subprocess.Popen(args, cwd=MODULE9, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,`
- L62: `subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True)`

### test_reports/f7_b6_20260912/run_g0g5.py
- L28: `p = subprocess.run([PNPM] + args, cwd=cwd, capture_output=True, text=True,`

### test_reports/f7_g7a_20260913/run_g7a.py
- L41: `p = subprocess.run(args, cwd=cwd, capture_output=True, text=True,`

### test_reports/f7_g7a_20260913/run_gn004fix.py
- L31: `p = subprocess.run(args, cwd=cwd, capture_output=True, text=True,`

### test_reports/f7_g7a_20260913/run_gn004fix2.py
- L20: `p = subprocess.run(args, cwd=cwd, capture_output=True, text=True,`

### test_reports/f7_g7a_20260913/run_gn004fix3.py
- L20: `p = subprocess.run(args, cwd=cwd, capture_output=True, text=True,`

### test_reports/f7_stress_20260912/fault_injection/diag_orphan_platform.py
- L29: `parent = subprocess.Popen(`
- L31: `"const c=require('node:child_process').spawn(process.execPath,['-e','setInterval(()=>{},60000)'],{stdio:'ignore'});"`
- L47: `subprocess.run(["taskkill", "/F", "/PID", str(parent.pid)], capture_output=True)`
- L55: `subprocess.run(["taskkill", "/F", "/PID", str(child_pid)], capture_output=True)`

### test_reports/frontend_gate_G7a_20260913/run_gate.py
- L29: `p = subprocess.run([PNPM] + args, cwd=cwd, capture_output=True, text=True,`

### test_reports/gn004_fix2_verify.py
- L20: `p = subprocess.run(`

### test_reports/oom_watch_20260914/proc_mem_sampler.py
- L116 [PS]: `out = subprocess.run(["powershell", "-NoProfile", "-Command", ROLE_PS],`

### test_reports/sb8_l1/redgreen_cdp.ts
- L16: `import { spawn, type ChildProcess } from 'node:child_process'`
- L105: `return spawn(process.execPath, [TSX, SCRIPT, 'child'], { env, stdio: ['ignore', 'pipe', 'pipe'] })`

### test_reports/sb8_l1/redgreen_dataroots.py
- L50: `r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,`

### test_reports/sb8_l1/redgreen_kernel.ts
- L16: `import { execSync, spawn, type ChildProcess } from 'node:child_process'`
- L92: `return spawn(process.execPath, [TSX, SCRIPT, 'decoy'], {`
- L107: `return spawn(process.execPath, [TSX, SCRIPT, 'killer'], { env, stdio: ['ignore', 'pipe', 'pipe'] })`

### test_reports/sb8_l1_e59_f1/probe_batch4.py
- L58: `return subprocess.Popen(`

### test_reports/sb8_l1_e59_f1/probe_u4.py
- L57: `return subprocess.Popen(`

### test_reports/sb8_l3/crosstalk_probe.py
- L38: `out = subprocess.run(['netstat', '-ano'], capture_output=True, text=True).stdout`
- L68: `proc = subprocess.Popen(`

### test_reports/sb8_l3/live_addressing_probe.py
- L76: `out = subprocess.run(['netstat', '-ano'], capture_output=True, text=True).stdout`

### test_reports/skill_cross_branch/stress/regression-v1.1/_tools/run_reg.py
- L179: `proc = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True,`

### test_reports/skill_cross_branch/stress/round-full/T4/_tools/runner_v2.py
- L76: `r = subprocess.run(`
- L137: `subprocess.run(["taskkill", "/PID", str(st["pid"]), "/T", "/F"], capture_output=True)`

### test_reports/skill_cross_branch/stress/round-full/_tools/run_iso.py
- L154: `proc = subprocess.run(`

### test_reports/skill_cross_branch/stress/round-smoke/_tools/run_batch.py
- L112: `proc = subprocess.run(cmd, cwd=CWD, capture_output=True, text=True,`

### test_reports/skill_cross_branch/stress/round-smoke/_tools/run_instance.py
- L40: `proc = subprocess.run(`

### test_reports/skill_cross_branch/trigger/tools/fixture_runner.py
- L154: `proc = subprocess.run(`

### test_reports/skill_cross_branch/trigger/tools/opencode_probe.py
- L26: `p = subprocess.run(`

### test_reports/skill_cross_branch/trigger/tools/run_cmd_capture.py
- L30: `p = subprocess.run(args, cwd=CWD, capture_output=True, env=env)`

### test_reports/u4b_batch1/_repro_lock_race.py
- L42: `def spawn():`
- L79: `kids = [subprocess.Popen([sys.executable, os.path.abspath(__file__), "_child", mode, out_path, barrier, kill_path],`

### test_reports/u4b_batch1/batch1_controller.py
- L199: `p = subprocess.Popen([PY, os.path.join(HERE, "instance_host.py")],`

### test_reports/u4b_batch1/instance_host.py
- L94: `bridge = spawn()`

### test_reports/u4b_probe_20261003/a_host.py
- L39: `bridge = spawn()`

### test_reports/u4b_probe_20261003/u4b_controller.py
- L163: `proc = subprocess.Popen([OPENCODE, "serve", "--port", str(port)],`
- L211: `ah = subprocess.Popen([PY, os.path.join(HERE, "a_host.py")], cwd=ROOT,`
- L283: `ah2 = subprocess.Popen([PY, os.path.join(HERE, "a_host.py")], cwd=ROOT,`

### tests/integration/conftest.py
- L86: `proc = subprocess.Popen(`
- L222: `self.proc: Optional[subprocess.Popen] = None`
- L224: `self._spawn()`
- L226: `def _spawn(self) -> None:`
- L243: `self._spawn()`

### tests/integration/test_dev_coldstart.py
- L72: `r = subprocess.run(`
- L140: `proc = subprocess.Popen(`
- L152: `subprocess.run(f"taskkill /PID {proc.pid} /T /F", shell=True, capture_output=True)`
- L171: `proc = subprocess.Popen(`
- L181: `subprocess.run(f"taskkill /PID {proc.pid} /T /F", shell=True, capture_output=True)`

### tests/integration/test_fault_injection.py
- L31: `def _spawn_kernel() -> tuple[subprocess.Popen, str, object]:`
- L40: `proc = subprocess.Popen(`

### tests/s3a_task_closure_summary.py
- L277: `proc = subprocess.run(`

### tests/test_bridge_guardian.py
- L117: `def respawn():`
- L119: `return spawn()`
- L122: `spawn(), spawn_fn=respawn,`
- L247: `spawn(), spawn_fn=spawn, health_fn=lambda: None,`
- L296: `def test_a4_stopping_semantics_no_respawn(tmp_path):`
- L305: `proc0 = spawn()`
- L308: `def respawn():`
- L310: `return spawn()`

### tests/test_bridge_supervisor.py
- L118: `child = subprocess.Popen([sys.executable, '-c', child_src],`
- L134: `def test_attach_does_not_spawn():`
- L167: `def test_lock_busy_loser_backoff_no_spawn():`

### tests/test_r93_guardian_strict_bind.py
- L131: `def test_t1_transient_probe_failures_do_not_spawn(tmp_path):`

## B. powershell 调用点全量

- .trae/documents/f13-infra-sweep/evidence/T9A/a6b_a5_mdlt_driver.py:113 [**无旗标**] `out = subprocess.run(`
- .trae/documents/f13-infra-sweep/evidence/T9A/a8b_wait_ports.py:7 [**无旗标**] `out = subprocess.run(`
- .trae/documents/f13-infra-sweep/evidence/T9A/a8_mdlt_driver.py:210 [**无旗标**] `out = subprocess.run(`
- .trae/documents/f13-infra-sweep/evidence/T9A/a8_wait_ports.py:6 [**无旗标**] `out = subprocess.run(`
- .trae/documents/f13-infra-sweep/evidence/T9B/b1_mdlt_run.py:310 [**无旗标**] `out = subprocess.run(`
- .trae/documents/f13-infra-sweep/evidence/T9D/d2_perf_run.py:397 [**无旗标**] `proc = subprocess.run(["powershell", "-NoProfile", "-Command", PS_TOPMOST, "-on", "on" if on else "off"],`
- .trae/documents/f13-infra-sweep/evidence/T9D/d2_perf_run.py:410 [**无旗标**] `proc = subprocess.run(["powershell", "-NoProfile", "-Command", PS_UNOCCLUDE],`
- .trae/documents/f13-infra-sweep/evidence/T9D/d4b_unocclude.py:72 [**无旗标**] `subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True)`
- .trae/documents/f13-infra-sweep/evidence/T9G/g6_probe_proctree.py:16 [**无旗标**] `q = subprocess.run(`
- .trae/documents/f13-infra-sweep/evidence/T9N/e32/red_repro.cjs:153 [**无旗标**] `const ps = spawn('powershell.exe', ['-NoProfile', '-Command', script], { stdio: ['ignore', 'pipe', 'pipe'] })`
- .trae/documents/f14-session-abstraction/evidence/SB8/L1_e59/raw/before_snapshot/e51b_wait_ports.py:40 [**无旗标**] `r = subprocess.run(`
- cherry-studio/resources/scripts/download.js:58 [**无旗标**] `execSync(psCommand, { stdio: 'inherit' })`
- cherry-studio/resources/scripts/install-ovms.js:4 [**无旗标**] `const { execSync } = require('child_process')`
- cherry-studio-v1.9/out-offset-100/main/index.js:532544 [**无旗标**] `var child_process_1$2 = require("child_process");`
- cherry-studio-v1.9/out-offset-100/main/index.js:532568 [**无旗标**] `(0, child_process_1$2.execFile)(...preparePowerShellExec(`"Get-AuthenticodeSignature -LiteralPath '${tempUpdateFile}' | ConvertTo-Json -Compress"`, 20 * 1e3), (error$19, stdout, st`
- cherry-studio-v1.9/out-offset-100/main/index.js:532639 [**无旗标**] `(0, child_process_1$2.execFileSync)(...preparePowerShellExec("ConvertTo-Json test", 10 * 1e3));`
- cherry-studio-v1.9/out-offset-100/main/index.js:636006 [**无旗标**] `execAsync$1 = (0, node_util.promisify)(node_child_process.exec);`
- cherry-studio-v1.9/out-offset-200/main/index.js:532540 [**无旗标**] `var child_process_1$2 = require("child_process");`
- cherry-studio-v1.9/out-offset-200/main/index.js:532564 [**无旗标**] `(0, child_process_1$2.execFile)(...preparePowerShellExec(`"Get-AuthenticodeSignature -LiteralPath '${tempUpdateFile}' | ConvertTo-Json -Compress"`, 20 * 1e3), (error$19, stdout, st`
- cherry-studio-v1.9/out-offset-200/main/index.js:532635 [**无旗标**] `(0, child_process_1$2.execFileSync)(...preparePowerShellExec("ConvertTo-Json test", 10 * 1e3));`
- cherry-studio-v1.9/out-offset-200/main/index.js:635993 [**无旗标**] `execAsync$1 = (0, node_util.promisify)(node_child_process.exec);`
- cherry-studio-v1.9/out-offset-20000/main/index.js:532541 [**无旗标**] `var child_process_1$2 = require("child_process");`
- cherry-studio-v1.9/out-offset-20000/main/index.js:532565 [**无旗标**] `(0, child_process_1$2.execFile)(...preparePowerShellExec(`"Get-AuthenticodeSignature -LiteralPath '${tempUpdateFile}' | ConvertTo-Json -Compress"`, 20 * 1e3), (error$19, stdout, st`
- cherry-studio-v1.9/out-offset-20000/main/index.js:532636 [**无旗标**] `(0, child_process_1$2.execFileSync)(...preparePowerShellExec("ConvertTo-Json test", 10 * 1e3));`
- cherry-studio-v1.9/out-offset-20000/main/index.js:635992 [**无旗标**] `execAsync$1 = (0, node_util.promisify)(node_child_process.exec);`
- cherry-studio-v1.9/out-offset-20100/main/index.js:532273 [**无旗标**] `var child_process_1$2 = require("child_process");`
- cherry-studio-v1.9/out-offset-20100/main/index.js:532297 [**无旗标**] `(0, child_process_1$2.execFile)(...preparePowerShellExec(`"Get-AuthenticodeSignature -LiteralPath '${tempUpdateFile}' | ConvertTo-Json -Compress"`, 20 * 1e3), (error$19, stdout, st`
- cherry-studio-v1.9/out-offset-20100/main/index.js:532368 [**无旗标**] `(0, child_process_1$2.execFileSync)(...preparePowerShellExec("ConvertTo-Json test", 10 * 1e3));`
- cherry-studio-v1.9/out-offset-20100/main/index.js:635732 [**无旗标**] `execAsync$1 = (0, node_util.promisify)(node_child_process.exec);`
- cherry-studio-v1.9/out-offset-400/main/index.js:532614 [**无旗标**] `var child_process_1$2 = require("child_process");`
- cherry-studio-v1.9/out-offset-400/main/index.js:532638 [**无旗标**] `(0, child_process_1$2.execFile)(...preparePowerShellExec(`"Get-AuthenticodeSignature -LiteralPath '${tempUpdateFile}' | ConvertTo-Json -Compress"`, 20 * 1e3), (error$19, stdout, st`
- cherry-studio-v1.9/out-offset-400/main/index.js:532709 [**无旗标**] `(0, child_process_1$2.execFileSync)(...preparePowerShellExec("ConvertTo-Json test", 10 * 1e3));`
- cherry-studio-v1.9/out-offset-400/main/index.js:636075 [**无旗标**] `execAsync$1 = (0, node_util.promisify)(node_child_process.exec);`
- cherry-studio-v1.9/playwright-report/trace/assets/codeMirrorModule-Bucv2d7q.js:24 [**无旗标**] `outline: none; border-width: 0; outline: none; overflow: hidden; opacity: .05; filter: alpha(opacity=5);`;var v;j&&(v=i.ownerDocument.defaultView.scrollY),r.input.focus(),j&&i.owne`
- cherry-studio-v1.9/resources/scripts/download.js:58 [**无旗标**] `execSync(psCommand, { stdio: 'inherit' })`
- cherry-studio-v1.9/resources/scripts/install-ovms.js:4 [**无旗标**] `const { execSync } = require('child_process')`
- cherry-studio-v1.9/src/main/services/__tests__/LoggerRotation.test.ts:71 [**无旗标**] `const ps = spawn('powershell.exe', ['-NoProfile', '-Command', script], { stdio: ['ignore', 'pipe', 'pipe'] })`
- evidence/T9N/e31/probe_dev.py:33 [**无旗标**] `r = subprocess.run(['powershell', '-NoProfile', '-Command', PS],`
- evidence/T9N/e34/green_run.py:78 [有旗标] `out = subprocess.run(['powershell', '-NoProfile', '-Command', cmd],`
- evidence/T9N/e34/green_run.py:89 [有旗标] `gp = subprocess.run(`
- evidence/T9N/e34/red2_run.py:66 [有旗标] `out = subprocess.run(['powershell', '-NoProfile', '-Command', cmd],`
- evidence/T9N/e34/red2_run.py:77 [有旗标] `gp = subprocess.run(`
- evidence/T9N/e34/red_run.py:53 [有旗标] `out = subprocess.run(['powershell', '-NoProfile', '-Command', cmd],`
- evidence/T9N/e34/red_run.py:64 [有旗标] `gp = subprocess.run(`
- evidence/T9N/e34/red_run.py:70 [有旗标] `pp = subprocess.run(`
- sandbox/f13_t9a6_a5_mdlt.py:110 [**无旗标**] `out = subprocess.run(`
- sandbox/f13_t9a_env_snapshot.py:18 [**无旗标**] `r = subprocess.run(`
- test_reports/f13_b6a_bridge_proc.py:5 [**无旗标**] `out = subprocess.run(`
- test_reports/f13_b6a_lib.py:43 [**无旗标**] `out = subprocess.run(`
- test_reports/f13_b6c_case46.py:151 [**无旗标**] `kill = subprocess.run(`
- test_reports/f13_b6_env.py:36 [**无旗标**] `out = subprocess.run(`
- test_reports/f13_b7_case59_diag.py:18 [**无旗标**] `out = subprocess.run(`
- test_reports/f13_b7_case59_diag.py:26 [**无旗标**] `r = subprocess.run(`
- test_reports/f13_b8_d1_env_doctor.py:25 [**无旗标**] `r = subprocess.run(["powershell", "-NoProfile", "-Command", PS],`
- test_reports/f13_d9_env_r2.py:40 [**无旗标**] `ps = subprocess.run(`
- test_reports/f13_t9n6d_dev.py:21 [**无旗标**] `return subprocess.run(['powershell', '-NoProfile', '-Command', cmd],`
- test_reports/f13_t9n_e23_live.py:51 [**无旗标**] `r = subprocess.run(`
- test_reports/f13_t9n_e29a_live_export.py:131 [**无旗标**] `pid_probe = subprocess.run(`
- test_reports/f18_b2_lib.py:31 [**无旗标**] `r = subprocess.run(["powershell", "-Command", ps.format(p=port)],`
- test_reports/f18_b2_occlu.py:25 [**无旗标**] `out = subprocess.run(`
- test_reports/f18_b2_procs.py:14 [**无旗标**] `r = subprocess.run(["powershell", "-Command", ps], capture_output=True, text=True, timeout=30)`
- test_reports/f18_b2_unblock.py:26 [**无旗标**] `out = subprocess.run(`
- test_reports/f18_b2_windowfx.py:33 [**无旗标**] `out = subprocess.run(`
- test_reports/start_dev_fix_selftest.py:24 [有旗标] `out = subprocess.run(`
- test_reports/e51b_live/e51b2_run_arm.py:797 [**无旗标**] `mp = subprocess.run(`
- test_reports/e51b_live/e51b_wait_ports.py:44 [**无旗标**] `r = subprocess.run(`
- test_reports/e51b_live/e51c_rerun2_arm.py:727 [**无旗标**] `mp = subprocess.run(`
- test_reports/e51b_live/e51c_rerun3_arm.py:728 [**无旗标**] `mp = subprocess.run(`
- test_reports/e51b_live/e51c_rerun_arm.py:725 [**无旗标**] `mp = subprocess.run(`
- test_reports/f16_live/e5_case_lib.py:85 [**无旗标**] `out = subprocess.run(`
- test_reports/f19_live/e6b_detail.py:10 [**无旗标**] `r = subprocess.run(["powershell", "-NoProfile", "-Command",`
- test_reports/f19_live/e6b_f17alive.py:10 [**无旗标**] `r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],`
- test_reports/f19_live/e6b_freshness.py:11 [**无旗标**] `r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],`
- test_reports/f19_live/e6b_instance_probe.py:10 [**无旗标**] `r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],`
- test_reports/f19_live/e6b_newinst.py:14 [**无旗标**] `r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],`
- test_reports/f19_live/e6b_spectrum.py:34 [**无旗标**] `r = subprocess.run(["powershell", "-NoProfile", "-Command",`
- test_reports/f19_live/e6b_spectrum.py:55 [**无旗标**] `r = subprocess.run(["powershell", "-NoProfile", "-Command",`
- test_reports/f19_live/e6b_srcfresh.py:12 [**无旗标**] `r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],`
- test_reports/f19_live/e6b_window_watch.py:12 [**无旗标**] `r = subprocess.run(["powershell", "-NoProfile", "-Command",`
- test_reports/f19_live/e6c_case2_calib.py:135 [**无旗标**] `r = subprocess.run(`
- test_reports/f19_live/e6c_restored_construct.py:148 [**无旗标**] `r = subprocess.run(`
- test_reports/f19_live/e8nest_construct.py:429 [**无旗标**] `r = subprocess.run(`
- test_reports/f19_live/e8nest_faces.py:159 [**无旗标**] `r = subprocess.run(`
- test_reports/f19_live/e9_nest2_live.presnap.py:639 [**无旗标**] `r = subprocess.run(`
- test_reports/f19_live/e9_nest2_live.py:639 [**无旗标**] `r = subprocess.run(`
- test_reports/f19_live/e9_nest_live.py:71 [**无旗标**] `r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],`
- test_reports/f20_live/r1_abort_replay.py:301 [**无旗标**] `out = subprocess.run(`
- test_reports/f20_live/r1_abort_replay.py:818 [**无旗标**] `out = subprocess.run(`
- test_reports/f20_live/r1_fi_residual.py:361 [**无旗标**] `out = subprocess.run(`
- test_reports/f20_live/r1_fi_residual.py:389 [**无旗标**] `out = subprocess.run(`
- test_reports/f20_live/l3/l3_probe.py:95 [**无旗标**] `out = subprocess.run(`
- test_reports/f20_live/wave/w0_envcheck.py:50 [**无旗标**] `out = subprocess.run(`
- test_reports/f20_live/wave/w0_envcheck.py:76 [**无旗标**] `out = subprocess.run(`
- test_reports/f20_live/wave/wlib.py:240 [**无旗标**] `out = subprocess.run(`
- test_reports/f21/live/b2/b2_lib.py:80 [**无旗标**] `out = subprocess.run(["powershell", "-NoProfile", "-Command", _PS_PROCS],`
- test_reports/f21/live/d1live/d1l_lib.py:119 [**无旗标**] `out = subprocess.run(["powershell", "-NoProfile", "-Command", _PS_PROCS],`
- test_reports/f21/live/d1live/d1l_lib.py:143 [**无旗标**] `out = subprocess.run(["powershell", "-NoProfile", "-Command",`
- test_reports/f21/live/r4seed/r4s_lib.py:183 [**无旗标**] `out = subprocess.run(["powershell", "-NoProfile", "-Command", _PS_PROCS],`
- test_reports/f21/live/rverifyB/r1b_case.py:101 [**无旗标**] `r = subprocess.run(["powershell", "-NoProfile", "-Command",`
- test_reports/f21/live/rverifyB/rb_common.py:133 [**无旗标**] `r = subprocess.run(["powershell", "-NoProfile", "-Command",`
- test_reports/f21/r8/demo/demo_lib.py:140 [**无旗标**] `out = subprocess.run(["powershell", "-NoProfile", "-Command", _MEM_PS],`
- test_reports/f21/r8/demo2/env_recon.py:64 [**无旗标**] `out = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True,`
- test_reports/f21/r9/console/audit_spawn_r96.py:27 [有旗标] `r"|child_process|spawn\(|execSync|exec\()"`
- test_reports/f21/r9/unified/p0_launch.py:33 [**无旗标**] `r = subprocess.run(["powershell", "-NoProfile", "-Command", ps],`
- test_reports/f21/r9/unified/p0_proc_map.py:25 [**无旗标**] `out = subprocess.run(["powershell", "-NoProfile", "-Command", PS],`
- test_reports/f21/r9/unified/u_lib.py:179 [**无旗标**] `out = subprocess.run(`
- test_reports/oom_watch_20260914/proc_mem_sampler.py:116 [**无旗标**] `out = subprocess.run(["powershell", "-NoProfile", "-Command", ROLE_PS],`
- test_reports/sb8_l3_e2e/e2e_probe.py:384 [有旗标] `p = subprocess.run(`
- test_reports/u4b_batch1/batch1_controller.py:105 [有旗标] `p = subprocess.run(`
- test_reports/u4b_batch1/batch1_controller.py:264 [有旗标] `p = subprocess.run(["powershell", "-NoProfile", "-Command", ps],`
- test_reports/u4b_batch3/u4b_b3_probe.py:110 [有旗标] `p = subprocess.run(`
- test_reports/u4b_batch3/u4b_b3_probe.py:122 [有旗标] `p = subprocess.run(`
- test_reports/u4b_batch3/u4b_b3_probe.py:246 [有旗标] `p = subprocess.run(`
- test_reports/u4b_probe_20261003/u4b_controller.py:110 [有旗标] `p = subprocess.run(`
- test_reports/u4b_probe_20261003/u4b_controller.py:123 [有旗标] `p = subprocess.run(`