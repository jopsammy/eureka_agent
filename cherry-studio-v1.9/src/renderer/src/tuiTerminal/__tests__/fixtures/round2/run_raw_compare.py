# -*- coding: utf-8 -*-
"""Round2 raw cross-language comparison harness (Rust unicode-width 0.2.3 vs JS provider).

Materializes the temporary Rust probe under %TEMP%/opencode/round2_X/probe (never in repo),
builds offline, runs corpus mode on round2/corpus.tsv -> round2/rust_raw_widths.json,
then runs compare_raw.mts via tsx -> round2/raw_compare.json + raw_compare.log.
"""
import os
import pathlib
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TEMP_BASE = pathlib.Path(os.environ.get("TEMP", r"C:\Users\jopsa\AppData\Local\Temp")) / "opencode" / "round2_X"
PROBE = TEMP_BASE / "probe"
TARGET = PROBE / "target"
CHERRY = ROOT / "cherry-studio-v1.9"
TSX = CHERRY / "node_modules" / ".bin" / "tsx.cmd"
CORPUS = HERE / "corpus.tsv"
RUST_JSON = HERE / "rust_raw_widths.json"
COMPARE_LOG = HERE / "raw_compare.log"
NO_WINDOW = 0x08000000 if os.name == "nt" else 0

CARGO_TOML = '[package]\nname = "rend_width_probe"\nversion = "0.1.0"\nedition = "2021"\n\n[dependencies]\nunicode-width = "=0.2.3"\nunicode-segmentation = "=1.13.3"\n\n[profile.release]\nopt-level = 2\n'

MAIN_RS = 'use std::env;\nuse std::fs;\nuse std::io::{self, BufRead, Write};\nuse unicode_segmentation::UnicodeSegmentation;\nuse unicode_width::{UnicodeWidthChar, UnicodeWidthStr};\n\nfn single_w(c: char) -> usize {\n    UnicodeWidthChar::width(c).unwrap_or(0)\n}\n\nfn parse_hex_line(line: &str) -> (String, String, String) {\n    let mut parts = line.splitn(3, \'\\t\');\n    let id = parts.next().unwrap_or("").to_string();\n    let cat = parts.next().unwrap_or("").to_string();\n    let hexpart = parts.next().unwrap_or("");\n    let text: String = hexpart\n        .split_whitespace()\n        .filter_map(|h| u32::from_str_radix(h, 16).ok())\n        .filter_map(char::from_u32)\n        .collect();\n    (id, cat, text)\n}\n\nfn json_escape(s: &str) -> String {\n    let mut out = String::new();\n    for ch in s.chars() {\n        match ch {\n            \'"\' => out.push_str("\\\\\\""),\n            \'\\\\\' => out.push_str("\\\\\\\\"),\n            c if (c as u32) < 0x20 => out.push_str(&format!("\\\\u{:04x}", c as u32)),\n            c => out.push(c),\n        }\n    }\n    out\n}\n\nfn corpus(path: &str) {\n    let file = fs::File::open(path).expect("open corpus");\n    let reader = io::BufReader::new(file);\n    let stdout = io::stdout();\n    let mut out = io::BufWriter::new(stdout.lock());\n    writeln!(out, "[").unwrap();\n    let mut first = true;\n    for line in reader.lines() {\n        let line = line.unwrap();\n        let trimmed = line.trim();\n        if trimmed.is_empty() || trimmed.starts_with(\'#\') {\n            continue;\n        }\n        let (id, cat, text) = parse_hex_line(&line);\n        let graphemes: Vec<&str> = text.graphemes(true).collect();\n        let total = UnicodeWidthStr::width(text.as_str());\n        let gwidths: Vec<usize> = graphemes.iter().map(|g| UnicodeWidthStr::width(*g)).collect();\n        let gsum: usize = gwidths.iter().sum();\n        let char_ws: Vec<usize> = text.chars().map(single_w).collect();\n        let ghex: Vec<String> = graphemes\n            .iter()\n            .map(|g| {\n                g.chars()\n                    .map(|c| format!("{:X}", c as u32))\n                    .collect::<Vec<_>>()\n                    .join(" ")\n            })\n            .collect();\n        if !first {\n            writeln!(out, ",").unwrap();\n        }\n        first = false;\n        write!(\n            out,\n            "  {{\\"id\\":\\"{}\\",\\"category\\":\\"{}\\",\\"text\\":\\"{}\\",\\"grapheme_hex\\":[{}],\\"grapheme_widths\\":[{}],\\"grapheme_sum\\":{},\\"total_width\\":{},\\"char_widths\\":[{}]}}",\n            id,\n            cat,\n            json_escape(&text),\n            ghex.iter().map(|h| format!("\\"{}\\"", h)).collect::<Vec<_>>().join(","),\n            gwidths.iter().map(|w| w.to_string()).collect::<Vec<_>>().join(","),\n            gsum,\n            total,\n            char_ws.iter().map(|w| w.to_string()).collect::<Vec<_>>().join(",")\n        )\n        .unwrap();\n    }\n    writeln!(out, "\\n]").unwrap();\n}\n\nfn ranges_from_set(pred: impl Fn(char) -> bool) -> Vec<(u32, u32)> {\n    let mut out = Vec::new();\n    let mut start: Option<u32> = None;\n    for cp in 0u32..=0x10FFFF {\n        let ok = char::from_u32(cp).map(|c| pred(c)).unwrap_or(false);\n        match (ok, start) {\n            (true, None) => start = Some(cp),\n            (false, Some(s)) => {\n                out.push((s, cp - 1));\n                start = None;\n            }\n            _ => {}\n        }\n    }\n    if let Some(s) = start {\n        out.push((s, 0x10FFFF));\n    }\n    out\n}\n\nfn single_ranges() {\n    // every scalar whose single-char width != 1, emitting raw width (controls None -> 0)\n    let mut out: Vec<(u32, u32, u8)> = Vec::new();\n    let mut cur: Option<(u32, u8)> = None;\n    for cp in 0u32..=0x10FFFF {\n        let Some(c) = char::from_u32(cp) else { continue };\n        let w = single_w(c) as u8;\n        if w != 1 {\n            match cur {\n                Some((s, cw)) if cw == w => {}\n                Some((s, cw)) => {\n                    out.push((s, cp - 1, cw));\n                    cur = Some((cp, w));\n                }\n                None => cur = Some((cp, w)),\n            }\n        } else if let Some((s, cw)) = cur.take() {\n            out.push((s, cp - 1, cw));\n        }\n    }\n    if let Some((s, cw)) = cur {\n        out.push((s, 0x10FFFF, cw));\n    }\n    print!("{{\\"ranges\\":[");\n    for (i, (s, e, w)) in out.iter().enumerate() {\n        if i > 0 { print!(","); }\n        print!("[{},{},{}]", s, e, w);\n    }\n    println!("]}}");\n}\n\nfn sets_ranges() {\n    let widen = ranges_from_set(|c| {\n        if single_w(c) != 1 { return false; }\n        let mut s = String::new();\n        s.push(c);\n        s.push(\'\\u{FE0F}\');\n        UnicodeWidthStr::width(s.as_str()) == 2\n    });\n    let shrink = ranges_from_set(|c| {\n        if single_w(c) != 2 { return false; }\n        let mut s = String::new();\n        s.push(c);\n        s.push(\'\\u{FE0E}\');\n        UnicodeWidthStr::width(s.as_str()) == 1\n    });\n    let join = ranges_from_set(|c| {\n        if single_w(c) < 1 { return false; }\n        let mut s = String::new();\n        s.push(c);\n        s.push(\'\\u{200D}\');\n        s.push(\'\\u{1F600}\');\n        UnicodeWidthStr::width(s.as_str()) == 2\n    });\n    let right = ranges_from_set(|c| {\n        if single_w(c) != 2 { return false; }\n        let mut s = String::new();\n        s.push(\'\\u{1F600}\');\n        s.push(\'\\u{200D}\');\n        s.push(c);\n        UnicodeWidthStr::width(s.as_str()) == 2\n    });\n    let dump = |name: &str, rs: &[(u32, u32)]| {\n        print!("\\"{}\\":[", name);\n        for (i, (s, e)) in rs.iter().enumerate() {\n            if i > 0 { print!(","); }\n            print!("[{},{}]", s, e);\n        }\n        print!("]");\n    };\n    print!("{{");\n    dump("widen", &widen);\n    print!(",");\n    dump("shrink", &shrink);\n    print!(",");\n    dump("join", &join);\n    print!(",");\n    dump("right", &right);\n    println!("}}");\n}\n\nfn modbase_ranges() {\n    let ranges = ranges_from_set(|c| {\n        let w = single_w(c);\n        if w == 0 { return false; }\n        let mut s = String::new();\n        s.push(c);\n        s.push(\'\\u{1F3FD}\');\n        UnicodeWidthStr::width(s.as_str()) < w + 2\n    });\n    print!("{{\\"modbase\\":[");\n    for (i, (s, e)) in ranges.iter().enumerate() {\n        if i > 0 { print!(","); }\n        print!("[{},{}]", s, e);\n    }\n    println!("]}}");\n}\n\nfn khmer_probe() {\n    // Which Khmer codepoints trigger the KHMER_COENG_ELIGIBLE_LETTER state?\n    // coeng + c: width is 0 when c carries the eligible state (1 + (-1)), else width(c).\n    let mut eligible = Vec::new();\n    for cp in 0u32..=0x17FF {\n        if let Some(c) = char::from_u32(cp) {\n            if cp >= 0x1780 && cp <= 0x17AF {\n                let mut s = String::new();\n                s.push(\'\\u{17D2}\');\n                s.push(c);\n                if UnicodeWidthStr::width(s.as_str()) == 0 {\n                    eligible.push(cp);\n                }\n            }\n        }\n    }\n    // probe a handful of patterns\n    let samples = [\n        "\\u{1780}\\u{17D2}\\u{1780}",\n        "\\u{1780}\\u{17D2}\\u{1781}",\n        "A\\u{17D2}\\u{1780}",\n        "\\u{17D2}\\u{1780}",\n        "\\u{1781}\\u{17D2}\\u{1798}\\u{17C2}\\u{179A}",\n        "\\u{17D2}",\n        "\\u{1780}\\u{17D2}",\n    ];\n    print!("{{\\"eligible\\":[");\n    for (i, cp) in eligible.iter().enumerate() {\n        if i > 0 { print!(","); }\n        print!("{}", cp);\n    }\n    print!("],\\"samples\\":[");\n    for (i, s) in samples.iter().enumerate() {\n        if i > 0 { print!(","); }\n        print!("{{\\"hex\\":\\"{}\\",\\"width\\":{}}}", s.chars().map(|c| format!("{:X}", c as u32)).collect::<Vec<_>>().join(" "), UnicodeWidthStr::width(*s));\n    }\n    println!("]}}");\n}\n\nfn main() {\n    let args: Vec<String> = env::args().collect();\n    let mode = args.get(1).map(|s| s.as_str()).unwrap_or("corpus");\n    match mode {\n        "corpus" => corpus(&args[2]),\n        "single_ranges" => single_ranges(),\n        "sets_ranges" => sets_ranges(),\n        "modbase_ranges" => modbase_ranges(),\n        "khmer_probe" => khmer_probe(),\n        _ => eprintln!("unknown mode"),\n    }\n}\n'


def run(cmd, cwd=None, timeout=300, env=None, stdout_path=None):
    print(">>>", cmd, flush=True)
    proc = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        shell=False,
        env=env,
        creationflags=NO_WINDOW,
    )
    if stdout_path is not None:
        stdout_path.write_text(proc.stdout or "", encoding="utf-8")
    if proc.returncode != 0:
        print(proc.stdout or "")
        print(proc.stderr or "")
    return proc


def main():
    (PROBE / "src").mkdir(parents=True, exist_ok=True)
    (PROBE / "Cargo.toml").write_text(CARGO_TOML, encoding="utf-8")
    (PROBE / "src" / "main.rs").write_text(MAIN_RS, encoding="utf-8")

    env = os.environ.copy()
    env["CARGO_TARGET_DIR"] = str(TARGET)
    build = subprocess.run(
        ["cargo", "build", "--offline", "--release", "--manifest-path", str(PROBE / "Cargo.toml")],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300, env=env,
        creationflags=NO_WINDOW,
    )
    print(build.stderr or "")
    if build.returncode != 0:
        print(build.stdout or "")
        return 1

    exe = TARGET / "release" / ("rend_width_probe.exe" if os.name == "nt" else "rend_width_probe")
    r = run([str(exe), "corpus", str(CORPUS)], timeout=120)
    if r.returncode != 0:
        return r.returncode
    RUST_JSON.write_text(r.stdout, encoding="utf-8")
    print("wrote", RUST_JSON, len(r.stdout), "chars")

    r = run([str(TSX), str(HERE / "compare_raw.mts")], cwd=CHERRY, timeout=180)
    COMPARE_LOG.write_text((r.stdout or "") + (r.stderr or ""), encoding="utf-8")
    print(r.stdout or "")
    if r.stderr:
        print(r.stderr[:2000])
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
