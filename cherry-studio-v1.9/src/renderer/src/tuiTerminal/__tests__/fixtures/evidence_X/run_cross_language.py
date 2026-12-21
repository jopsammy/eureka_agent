# -*- coding: utf-8 -*-
"""Reproduce the cross-language width comparison end to end.

Steps:
1. Materialize the temporary Rust probe ONLY under %TEMP%/opencode/tui_width_probe
   (never inside the repository) using unicode-width 0.2.3 + unicode-segmentation 1.13.3.
2. Build offline and run `corpus corpus.tsv` -> evidence_X/rust_widths.json.
3. Run JS provider comparison (tsx) -> evidence_X/corpus_compare.json/log.
4. Run vitest renderer test -> evidence_X/green_vitest.log.
"""
import os
import pathlib
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TEMP_PROJ = pathlib.Path(os.environ.get("TEMP", r"C:\Users\jopsa\AppData\Local\Temp")) / "opencode" / "tui_width_probe"
RUST_TARGET = TEMP_PROJ / "target"
EVIDENCE = HERE
CORPUS = EVIDENCE / "corpus.tsv"
RUST_JSON = EVIDENCE / "rust_widths.json"

CARGO_TOML = r"""[package]
name = "tui_width_probe"
version = "0.1.0"
edition = "2021"

[dependencies]
unicode-width = "=0.2.3"
unicode-segmentation = "=1.13.3"

[profile.release]
opt-level = 2
"""

MAIN_RS = r"""use std::env;
use std::fs;
use std::io::{self, BufRead, Write};
use unicode_segmentation::UnicodeSegmentation;
use unicode_width::{UnicodeWidthChar, UnicodeWidthStr};

fn char_w(c: char) -> usize {
    UnicodeWidthChar::width(c).unwrap_or(0)
}

fn parse_hex_line(line: &str) -> (String, String, String) {
    let mut parts = line.splitn(3, '\t');
    let id = parts.next().unwrap_or("").to_string();
    let cat = parts.next().unwrap_or("").to_string();
    let hexpart = parts.next().unwrap_or("");
    let text: String = hexpart
        .split_whitespace()
        .filter_map(|h| u32::from_str_radix(h, 16).ok())
        .filter_map(char::from_u32)
        .collect();
    (id, cat, text)
}

fn corpus(args: &[String]) {
    let path = &args[2];
    let file = fs::File::open(path).expect("open corpus");
    let reader = io::BufReader::new(file);
    let stdout = io::stdout();
    let mut out = io::BufWriter::new(stdout.lock());
    writeln!(out, "[").unwrap();
    let mut first = true;
    for line in reader.lines() {
        let line = line.unwrap();
        let trimmed = line.trim();
        if trimmed.is_empty() || trimmed.starts_with('#') {
            continue;
        }
        let (id, cat, text) = parse_hex_line(&line);
        let graphemes: Vec<&str> = text.graphemes(true).collect();
        let total = UnicodeWidthStr::width(text.as_str());
        let gwidths: Vec<String> = graphemes
            .iter()
            .map(|g| UnicodeWidthStr::width(*g).to_string())
            .collect();
        let ghex: Vec<String> = graphemes
            .iter()
            .map(|g| {
                g.chars()
                    .map(|c| format!("{:X}", c as u32))
                    .collect::<Vec<_>>()
                    .join(" ")
            })
            .collect();
        if !first {
            writeln!(out, ",").unwrap();
        }
        first = false;
        write!(
            out,
            "  {{\"id\":\"{}\",\"category\":\"{}\",\"grapheme_hex\":[{}],\"grapheme_widths\":[{}],\"total_width\":{}}}",
            id,
            cat,
            ghex.iter()
                .map(|h| format!("\"{}\"", h))
                .collect::<Vec<_>>()
                .join(","),
            gwidths.join(","),
            total
        )
        .unwrap();
    }
    writeln!(out, "\n]").unwrap();
}

fn ranges_from_set(pred: impl Fn(u32) -> bool) -> Vec<(u32, u32)> {
    let mut out = Vec::new();
    let mut start: Option<u32> = None;
    for cp in 0u32..=0x10FFFF {
        let ok = char::from_u32(cp).map(|c| pred(c as u32)).unwrap_or(false);
        match (ok, start) {
            (true, None) => start = Some(cp),
            (false, Some(s)) => {
                out.push((s, cp - 1));
                start = None;
            }
            _ => {}
        }
    }
    if let Some(s) = start {
        out.push((s, 0x10FFFF));
    }
    out
}

fn emit_tables() {
    // Width ranges where single-char width != 1 (control => 0, wide => 2).
    let mut ranges: Vec<(u32, u32, u8)> = Vec::new();
    let mut cur: Option<(u32, u8)> = None;
    for cp in 0u32..=0x10FFFF {
        let w = char::from_u32(cp).map(|c| char_w(c) as u8);
        if let Some(w) = w {
            if w != 1 {
                match cur {
                    Some((s, cw)) if cw == w => {}
                    Some((s, cw)) => {
                        ranges.push((s, cp - 1, cw));
                        cur = Some((cp, w));
                    }
                    None => cur = Some((cp, w)),
                }
            } else if let Some((s, cw)) = cur.take() {
                ranges.push((s, cp - 1, cw));
            }
        }
    }
    if let Some((s, cw)) = cur {
        ranges.push((s, 0x10FFFF, cw));
    }
    println!("// width ranges [start, end, width] count={}", ranges.len());
    println!("export const WIDTH_RANGES: ReadonlyArray<readonly [number, number, 0 | 2]> = [");
    for (s, e, w) in &ranges {
        println!("  [0x{:X}, 0x{:X}, {}],", s, e, w);
    }
    println!("];");

    // Widen set: width(c)==1 and width(c + FE0F)==2.
    let widen: Vec<(u32, u32)> = ranges_from_set(|cp| {
        let c = char::from_u32(cp).unwrap();
        if char_w(c) != 1 {
            return false;
        }
        let mut s = String::new();
        s.push(c);
        s.push('\u{FE0F}');
        UnicodeWidthStr::width(s.as_str()) == 2
    });
    println!("// widen (VS16) ranges count={}", widen.len());
    println!("export const WIDEN_RANGES: ReadonlyArray<readonly [number, number]> = [");
    for (s, e) in &widen {
        println!("  [0x{:X}, 0x{:X}],", s, e);
    }
    println!("];");

    // Emoji-join set: c participates as emoji left side in ZWJ+grinning sequence width 2.
    let emoji_join: Vec<(u32, u32)> = ranges_from_set(|cp| {
        let c = char::from_u32(cp).unwrap();
        let mut s = String::new();
        s.push(c);
        s.push('\u{200D}');
        s.push('\u{1F600}');
        UnicodeWidthStr::width(s.as_str()) == 2 && char_w(c) >= 1
    });
    println!("// emoji-join ranges count={}", emoji_join.len());
    println!("export const EMOJI_JOIN_RANGES: ReadonlyArray<readonly [number, number]> = [");
    for (s, e) in &emoji_join {
        println!("  [0x{:X}, 0x{:X}],", s, e);
    }
    println!("];");

    // Emoji presentation after ZWJ (right side): width("X + ZWJ + c") == 2 while width(c) == 2 (or 1+?)
    let emoji_right: Vec<(u32, u32)> = ranges_from_set(|cp| {
        let c = char::from_u32(cp).unwrap();
        if char_w(c) != 2 {
            return false;
        }
        let mut s = String::new();
        s.push('\u{1F600}');
        s.push('\u{200D}');
        s.push(c);
        UnicodeWidthStr::width(s.as_str()) == 2
    });
    println!("// emoji-right (width==2) ranges count={}", emoji_right.len());
    println!("export const EMOJI_RIGHT_RANGES: ReadonlyArray<readonly [number, number]> = [");
    for (s, e) in &emoji_right {
        println!("  [0x{:X}, 0x{:X}],", s, e);
    }
    println!("];");

    // text-presentation-shrink set: width(c)==2 and width(c + FE0E)==1
    let shrink: Vec<(u32, u32)> = ranges_from_set(|cp| {
        let c = char::from_u32(cp).unwrap();
        if char_w(c) != 2 {
            return false;
        }
        let mut s = String::new();
        s.push(c);
        s.push('\u{FE0E}');
        UnicodeWidthStr::width(s.as_str()) == 1
    });
    println!("// shrink (VS15) ranges count={}", shrink.len());
    println!("export const SHRINK_RANGES: ReadonlyArray<readonly [number, number]> = [");
    for (s, e) in &shrink {
        println!("  [0x{:X}, 0x{:X}],", s, e);
    }
    println!("];");
}

fn explore() {
    let samples = [
        "a", "中", "😀", "⚠", "⚠️", "\u{26A0}\u{FE0E}", "😀\u{FE0E}",
        "❤", "❤️", "❤\u{FE0E}", "👨‍👩‍👧‍👦", "👍🏽", "🇨", "🇨🇳", "🇨🇳🇺",
        "1", "1\u{20E3}", "1️⃣", "#️⃣", "*️⃣", "e\u{0301}",
        "☀", "\u{2600}", "\u{2600}\u{FE0F}", "\u{2600}\u{FE0E}",
        "😀\u{200D}\u{1F600}", "❤️\u{200D}\u{1F525}",
        "\u{17D8}", "\u{115F}", "\u{2D31}\u{2D7F}\u{2D65}",
        "لا", "\u{644}\u{627}", "א\u{200D}ל",
    ];
    for s in samples {
        let gs: Vec<&str> = s.graphemes(true).collect();
        println!(
            "{:?} chars={:?} total={} graphemes={:?} gwidths={:?}",
            s,
            s.chars().map(|c| format!("U+{:04X}", c as u32)).collect::<Vec<_>>(),
            UnicodeWidthStr::width(s),
            gs,
            gs.iter().map(|g| UnicodeWidthStr::width(*g)).collect::<Vec<_>>()
        );
    }
}

fn main() {
    let args: Vec<String> = env::args().collect();
    let mode = args.get(1).map(|s| s.as_str()).unwrap_or("explore");
    match mode {
        "explore" => explore(),
        "emit" => emit_tables(),
        "corpus" => corpus(&args),
        _ => eprintln!("unknown mode"),
    }
}
"""

NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def run(cmd, cwd=None, timeout=240):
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
        creationflags=NO_WINDOW,
    )
    if proc.returncode != 0:
        print(proc.stdout or "")
        print(proc.stderr or "")
    return proc


def main():
    (TEMP_PROJ / "src").mkdir(parents=True, exist_ok=True)
    (TEMP_PROJ / "Cargo.toml").write_text(CARGO_TOML, encoding="utf-8")
    (TEMP_PROJ / "src" / "main.rs").write_text(MAIN_RS, encoding="utf-8")

    env = os.environ.copy()
    env["CARGO_TARGET_DIR"] = str(RUST_TARGET)
    build = subprocess.run(
        ["cargo", "build", "--offline", "--release", "--manifest-path", str(TEMP_PROJ / "Cargo.toml")],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=240,
        env=env,
        creationflags=NO_WINDOW,
    )
    print(build.stderr or "")
    if build.returncode != 0:
        print(build.stdout or "")
        return 1

    exe = RUST_TARGET / "release" / ("tui_width_probe.exe" if os.name == "nt" else "tui_width_probe")
    corpus = subprocess.run(
        [str(exe), "corpus", str(CORPUS)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
        creationflags=NO_WINDOW,
    )
    if corpus.returncode != 0:
        print(corpus.stderr or "")
        return 1
    RUST_JSON.write_text(corpus.stdout, encoding="utf-8")
    print("wrote", RUST_JSON, len(corpus.stdout), "chars")

    rc = run(["python", str(HERE / "run_compare.py")], cwd=ROOT, timeout=120).returncode
    if rc != 0:
        return rc
    rc = run(["python", str(HERE / "run_vitest.py"), "green_vitest.log"], cwd=ROOT, timeout=300).returncode
    return rc


if __name__ == "__main__":
    sys.exit(main())
