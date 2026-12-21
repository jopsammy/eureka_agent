#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""C7 three-way diff: official OpenAPI field path  <->  adapter flag  <->  spec doc table.

Sources are all re-derived by this script:
  A) official fields  : recomputed here from docs/_raw/*.json (same walker as
                        c7_field_extract2.py, oneOf/anyOf/allOf aware)
  B) adapter flags    : re-parsed here from real `<sub> --help` output
                        (argparse option-definition lines only)
  C) spec doc table   : field names scraped from the `| ... |` tables of
                        docs/00_image_spec.md / 00_video_spec.md / 00_music_spec.md

Normalisation: official path -> kebab, strip [] and join on '.'.
  style.style_weight          -> style-style-weight
  subject_reference[].image_file -> subject-reference-image-file
Only exact/normalised equality is "mechanical match"; anything left over is
printed for MANUAL adjudication (the script never invents an alias silently).

usage: python c7_diff.py <image|video|music>
"""
import json
import os
import re
import subprocess
import sys

RAW = "宣传模块/docs/_raw"
OUT = "test_reports/c7_mmx_independent"
ADAPTER = {"image": "宣传模块/adapters/mmx_image.py",
           "video": "宣传模块/adapters/mmx_video.py",
           "music": "宣传模块/adapters/mmx_music.py"}
SPEC = {"image": "宣传模块/docs/00_image_spec.md",
        "video": "宣传模块/docs/00_video_spec.md",
        "music": "宣传模块/docs/00_music_spec.md"}
GROUP = {
    "image": ["image_text2image.json", "image_image2image.json", "image_h3_gen.json",
              "image_h3_edit.json", "image_h3_ctxir.json"],
    "video": ["video_t2v.json", "video_i2v.json", "video_s2v.json", "video_fl2v.json",
              "video_v2.json"],
    "music": ["music_openapi.json", "music_lyrics.json"],
}
# subcommand -> [(raw file, endpoint path, [schema variant selectors])]
SUB2EP = {
    "image": {
        "generate":        [("image_text2image.json", "/v1/image_generation", None)],
        "subject-ref":     [("image_image2image.json", "/v1/image_generation", None)],
        "h3-generate":     [("image_h3_gen.json", "/v1/images/generations", None)],
        "h3-edit":         [("image_h3_edit.json", "/v1/images/edits", 0)],
        "h3-edit-upload":  [("image_h3_edit.json", "/v1/images/edits", 1)],
        "h3-context-ir":   [("image_h3_ctxir.json", "/v1/h3_image_context_ir", None)],
    },
    "video": {
        "generate":    [("video_t2v.json", "/v1/video_generation", None),
                        ("video_i2v.json", "/v1/video_generation", None),
                        ("video_s2v.json", "/v1/video_generation", None),
                        ("video_fl2v.json", "/v1/video_generation", None)],
        "v2-generate": [("video_v2.json", "/v2/video_generation", None),
                        ("video_v2.json", "/v2/h3_context_ir", None),
                        ("video_v2.json", "/v2/video_regeneration", None)],
    },
    "music": {
        "generate":   [("music_openapi.json", "/v1/music_generation", None)],
        "cover":      [("music_openapi.json", "/v1/music_generation", None)],
        "preprocess": [("music_openapi.json", "/v1/music_cover_preprocess", None)],
        "lyrics":     [("music_lyrics.json", "/v1/lyrics_generation", None)],
    },
}
# fields that only apply to a *different* usage of the same endpoint
CONDITIONAL = {
    ("music", "generate"): {"audio_url", "audio_base64", "cover_feature_id"},
}
OPT_RE = re.compile(r"^  (?:-[A-Za-z], )?(--[A-Za-z][A-Za-z0-9-]*)", re.MULTILINE)


def resolve(node, schemas, depth=0):
    if depth > 25 or not isinstance(node, dict):
        return node if isinstance(node, dict) else {}
    ref = node.get("$ref")
    if not ref:
        return node
    tgt = dict(schemas.get(ref.split("/")[-1], {}))
    for k, v in node.items():
        if k != "$ref":
            tgt.setdefault(k, v)
    return resolve(tgt, schemas, depth + 1)


def walk(node, schemas, prefix, out):
    node = resolve(node, schemas)
    props = node.get("properties")
    if not isinstance(props, dict):
        if node.get("items"):
            walk(node["items"], schemas, prefix + "[]", out)
        for key in ("allOf", "oneOf", "anyOf"):
            for sub in node.get(key, []) or []:
                walk(sub, schemas, prefix, out)
        return
    for name, sub in props.items():
        p = name if not prefix else prefix + "." + name
        out.append(p)
        walk(sub, schemas, p, out)


def official(fname, path, variant):
    with open(os.path.join(RAW, fname), encoding="utf-8") as fh:
        doc = json.load(fh)
    schemas = (doc.get("components") or {}).get("schemas") or {}
    rb = doc["paths"][path]["post"]["requestBody"]
    sch = rb["content"]["application/json"]["schema"]
    if variant is not None:
        sch = sch["oneOf"][variant]
    out = []
    walk(sch, schemas, "", out)
    seen, uniq = set(), []
    for p in out:
        if p not in seen:
            seen.add(p)
            uniq.append(p)
    return uniq


def kebab(path):
    return path.replace("[]", "").replace(".", "-")


def flags_of(cap, sub):
    p = subprocess.run([sys.executable, ADAPTER[cap], sub, "--help"],
                       capture_output=True, timeout=180)
    txt = (p.stdout + b"\n" + p.stderr).decode("utf-8", "replace")
    return sorted(set(OPT_RE.findall(txt)) - {"--help"})


def doc_fields(cap):
    """Scrape API field names out of the spec-doc tables (3rd source)."""
    names = set()
    with open(SPEC[cap], encoding="utf-8") as fh:
        for line in fh:
            if not line.lstrip().startswith("|"):
                continue
            for cell in line.split("|"):
                c = cell.strip().strip("`")
                if re.fullmatch(r"[a-z][a-z0-9_]*(\[\])?(\.[a-z][a-z0-9_]*)*", c):
                    names.add(c)
    return names


def main():
    cap = sys.argv[1]
    print("=" * 78)
    print("C7 THREE-WAY DIFF :: %s" % cap)
    print("=" * 78)
    gflags = set(f for f in flags_of(cap, "--help") if True) if False else set()
    top = subprocess.run([sys.executable, ADAPTER[cap], "--help"],
                         capture_output=True, timeout=180)
    glob = set(OPT_RE.findall((top.stdout + b"\n" + top.stderr).decode("utf-8", "replace")))
    docf = doc_fields(cap)
    print("spec-doc (%s) scraped API-field tokens: %d" % (SPEC[cap], len(docf)))
    for sub, eps in SUB2EP[cap].items():
        off = []
        for fname, path, var in eps:
            for f in official(fname, path, var):
                if f not in off:
                    off.append(f)
        cond = CONDITIONAL.get((cap, sub), set())
        off_core = [f for f in off if f not in cond]
        fl = set(flags_of(cap, sub))
        fl_api = fl - glob
        off_k = {kebab(f): f for f in off_core}
        matched = sorted(set(off_k) & fl_api)
        miss = [off_k[k] for k in sorted(set(off_k) - fl_api)]
        extra = sorted(fl_api - set(off_k))
        print("\n--- %s  (official core fields=%d, non-global flags=%d)"
              % (sub, len(off_core), len(fl_api)))
        print("    MATCHED mechanically  : %d" % len(matched))
        print("    OFFICIAL-not-matched  : %d  %s" % (len(miss), miss))
        print("    FLAG-not-official     : %d  %s" % (len(extra), extra))
        if cond:
            print("    (skipped as conditional/other-usage of same endpoint: %s)"
                  % sorted(cond))
        docmiss = [f for f in off_core if f not in docf and kebab(f) not in docf]
        print("    official-not-in-spec-doc: %d %s" % (len(docmiss), docmiss))


if __name__ == "__main__":
    main()
