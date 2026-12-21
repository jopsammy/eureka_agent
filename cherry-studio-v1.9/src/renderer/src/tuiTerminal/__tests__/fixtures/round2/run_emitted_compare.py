# -*- coding: utf-8 -*-
"""Round2 emitted cross-language comparison harness.

Requires module16 `src/ui/cjk.rs` to expose `pub fn normalize_visible`.
Materializes a temporary Rust probe under %TEMP%/opencode/round2_X/emitted_probe
(which `#[path]`-includes the module16 cjk.rs read-only), builds offline, runs
normalize_visible on round2/corpus.tsv -> rust_emitted_widths.json, then runs
compare_emitted.mts (JS provider) -> emitted_compare.json + emitted_compare.log.

Rust emitted width uses cjk::grapheme_width / cjk::display_width and ratatui
Line::width per grapheme (ratatui CellWidth rule, incl. +1 for U+FF9E/U+FF9F).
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
PROBE = TEMP_BASE / "emitted_probe"
TARGET = PROBE / "target"
CHERRY = ROOT / "cherry-studio-v1.9"
TSX = CHERRY / "node_modules" / ".bin" / "tsx.cmd"
CORPUS = HERE / "corpus.tsv"
RUST_JSON = HERE / "rust_emitted_widths.json"
COMPARE_LOG = HERE / "emitted_compare.log"
CJK_RS = ROOT / "modules" / "模块16_TUI终端面" / "src" / "ui" / "cjk.rs"
NO_WINDOW = 0x08000000 if os.name == "nt" else 0

CARGO_TOML = '[package]\nname = "emitted_width_probe"\nversion = "0.1.0"\nedition = "2021"\n\n[dependencies]\nunicode-width = "=0.2.3"\nunicode-segmentation = "=1.13.3"\nratatui = "0.30.2"\n\n[profile.release]\nopt-level = 2\n'

MAIN_RS = 'use std::env;\nuse std::fs;\nuse std::io::{self, BufRead, Write};\nuse unicode_segmentation::UnicodeSegmentation;\n\n#[path = "D:/eureka_agent/modules/模块16_TUI终端面/src/ui/cjk.rs"]\nmod cjk;\n\nfn parse_hex_line(line: &str) -> (String, String, String) {\n    let mut parts = line.splitn(3, \'\\t\');\n    let id = parts.next().unwrap_or("").to_string();\n    let cat = parts.next().unwrap_or("").to_string();\n    let hexpart = parts.next().unwrap_or("");\n    let text: String = hexpart\n        .split_whitespace()\n        .filter_map(|h| u32::from_str_radix(h, 16).ok())\n        .filter_map(char::from_u32)\n        .collect();\n    (id, cat, text)\n}\n\nfn json_escape(s: &str) -> String {\n    let mut out = String::new();\n    for ch in s.chars() {\n        match ch {\n            \'"\' => out.push_str("\\\\\\""),\n            \'\\\\\' => out.push_str("\\\\\\\\"),\n            c if (c as u32) < 0x20 => out.push_str(&format!("\\\\u{:04x}", c as u32)),\n            c => out.push(c),\n        }\n    }\n    out\n}\n\nfn hex_of(s: &str) -> String {\n    s.chars()\n        .map(|c| format!("{:X}", c as u32))\n        .collect::<Vec<_>>()\n        .join(" ")\n}\n\nfn main() {\n    let args: Vec<String> = env::args().collect();\n    let path = &args[1];\n    let file = fs::File::open(path).expect("open corpus");\n    let reader = io::BufReader::new(file);\n    let stdout = io::stdout();\n    let mut out = io::BufWriter::new(stdout.lock());\n    writeln!(out, "[").unwrap();\n    let mut first = true;\n    for line in reader.lines() {\n        let line = line.unwrap();\n        let trimmed = line.trim();\n        if trimmed.is_empty() || trimmed.starts_with(\'#\') {\n            continue;\n        }\n        let (id, cat, text) = parse_hex_line(&line);\n        let emitted = cjk::normalize_visible(&text);\n        let graphemes: Vec<&str> = emitted.graphemes(true).collect();\n        let gwidths: Vec<usize> = graphemes.iter().map(|g| cjk::grapheme_width(g)).collect();\n        let gratatui: Vec<usize> = graphemes\n            .iter()\n            .map(|g| ratatui::text::Line::from(*g).width())\n            .collect();\n        let gsum: usize = gwidths.iter().sum();\n        let display_w = cjk::display_width(&emitted);\n        let ratatui_line_w = ratatui::text::Line::from(emitted.as_str()).width();\n        let ghex: Vec<String> = graphemes.iter().map(|g| hex_of(g)).collect();\n        if !first {\n            writeln!(out, ",").unwrap();\n        }\n        first = false;\n        write!(\n            out,\n            "  {{\\"id\\":\\"{}\\",\\"category\\":\\"{}\\",\\"original_hex\\":\\"{}\\",\\"emitted_hex\\":\\"{}\\",\\"emitted_text\\":\\"{}\\",\\"grapheme_hex\\":[{}],\\"grapheme_widths\\":[{}],\\"ratatui_grapheme_widths\\":[{}],\\"grapheme_sum\\":{},\\"display_width\\":{},\\"ratatui_line_width\\":{}}}",\n            id,\n            cat,\n            hex_of(&text),\n            hex_of(&emitted),\n            json_escape(&emitted),\n            ghex.iter().map(|h| format!("\\"{}\\"", h)).collect::<Vec<_>>().join(","),\n            gwidths.iter().map(|w| w.to_string()).collect::<Vec<_>>().join(","),\n            gratatui.iter().map(|w| w.to_string()).collect::<Vec<_>>().join(","),\n            gsum,\n            display_w,\n            ratatui_line_w\n        )\n        .unwrap();\n    }\n    writeln!(out, "\\n]").unwrap();\n}\n'


def main():
    if not CJK_RS.exists() or "pub fn normalize_visible" not in CJK_RS.read_text(encoding="utf-8"):
        msg = "SKIPPED: module16 cjk.rs does not yet expose pub fn normalize_visible; rerun after leaf R lands.\n"
        COMPARE_LOG.write_text(msg, encoding="utf-8")
        print(msg)
        return 0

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

    exe = TARGET / "release" / ("emitted_width_probe.exe" if os.name == "nt" else "emitted_width_probe")
    r = subprocess.run(
        [str(exe), str(CORPUS)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
        creationflags=NO_WINDOW,
    )
    if r.returncode != 0:
        print(r.stderr or "")
        return 1
    RUST_JSON.write_text(r.stdout, encoding="utf-8")
    print("wrote", RUST_JSON, len(r.stdout), "chars")

    r = subprocess.run(
        [str(TSX), str(HERE / "compare_emitted.mts"), "--verbose"],
        cwd=str(CHERRY), capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=180, creationflags=NO_WINDOW,
    )
    COMPARE_LOG.write_text((r.stdout or "") + (r.stderr or ""), encoding="utf-8")
    print(r.stdout or "")
    if r.stderr:
        print(r.stderr[:2000])
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
