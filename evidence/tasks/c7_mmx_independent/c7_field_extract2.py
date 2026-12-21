#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""C7 independent extractor v2 (per-endpoint): recursive request-body field paths
from the official OpenAPI json files, expanding $ref.
Written by the C7 reviewer. Reads ONLY docs/_raw/*.json (never 00_*_spec.md, never
adapter source), so its output is independent of the implementer's tables.

usage: python c7_field_extract2.py <raw_dir> <image|video|music>
"""
import json
import os
import sys

FILE_GROUPS = {
    "image": ["image_text2image.json", "image_image2image.json", "image_h3_gen.json",
              "image_h3_edit.json", "image_h3_ctxir.json"],
    "video": ["video_t2v.json", "video_i2v.json", "video_s2v.json", "video_fl2v.json",
              "video_v2.json"],
    "music": ["music_openapi.json", "music_lyrics.json"],
}


def resolve(node, schemas, depth=0):
    if depth > 25 or not isinstance(node, dict):
        return node if isinstance(node, dict) else {}
    ref = node.get("$ref")
    if not ref:
        return node
    name = ref.split("/")[-1]
    target = dict(schemas.get(name, {}))
    for k, v in node.items():
        if k != "$ref":
            target.setdefault(k, v)
    return resolve(target, schemas, depth + 1)


def walk(node, schemas, prefix, out):
    node = resolve(node, schemas)
    props = node.get("properties")
    if not isinstance(props, dict):
        items = node.get("items")
        if items:
            walk(items, schemas, prefix + "[]", out)
        for key in ("allOf", "oneOf", "anyOf"):
            for sub in node.get(key, []) or []:
                walk(sub, schemas, prefix, out)
        return
    for name, sub in props.items():
        path = name if not prefix else prefix + "." + name
        out.append(path)
        walk(sub, schemas, path, out)


def main():
    raw_dir, group = sys.argv[1], sys.argv[2]
    allf = []
    for fname in FILE_GROUPS[group]:
        fpath = os.path.join(raw_dir, fname)
        if not os.path.exists(fpath):
            print("!! MISSING RAW FILE: %s" % fname)
            continue
        with open(fpath, "r", encoding="utf-8") as fh:
            doc = json.load(fh)
        schemas = (doc.get("components") or {}).get("schemas") or {}
        print("\n########## %s" % fname)
        for path, ops in (doc.get("paths") or {}).items():
            for method, op in ops.items():
                if method.lower() not in ("post", "get", "put", "delete"):
                    continue
                rb = (op or {}).get("requestBody")
                if not rb:
                    continue
                for _ct, media in ((rb.get("content") or {})).items():
                    out = []
                    walk((media or {}).get("schema") or {}, schemas, "", out)
                    seen, uniq = set(), []
                    for p in out:
                        if p not in seen:
                            seen.add(p)
                            uniq.append(p)
                    print("--- %s %s  (%d fields)" % (method.upper(), path, len(uniq)))
                    for p in uniq:
                        print("   " + p)
                    allf.extend(uniq)
    seen, uniq = set(), []
    for p in allf:
        if p not in seen:
            seen.add(p)
            uniq.append(p)
    print("\n###### %s GROUP UNION: %d distinct field paths" % (group.upper(), len(uniq)))
    for p in uniq:
        print("   " + p)


if __name__ == "__main__":
    main()
