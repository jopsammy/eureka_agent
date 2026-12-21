#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""C7 inspector: dump one schema's properties (type/default/enum/required/description)
or one endpoint's query parameters, straight from the official OpenAPI json.

usage:
  python c7_dump.py <json_file> schema <SchemaName>
  python c7_dump.py <json_file> params <path> [method]
  python c7_dump.py <json_file> paths
"""
import json
import sys


def main():
    f, mode = sys.argv[1], sys.argv[2]
    with open(f, "r", encoding="utf-8") as fh:
        doc = json.load(fh)
    schemas = (doc.get("components") or {}).get("schemas") or {}
    if mode == "paths":
        for p, ops in (doc.get("paths") or {}).items():
            for m in ops:
                print("%-7s %s" % (m.upper(), p))
        return
    if mode == "schema":
        name = sys.argv[3]
        sc = schemas.get(name)
        if sc is None:
            print("NO SUCH SCHEMA: %s" % name)
            print("available: " + ", ".join(sorted(schemas)))
            return
        print("### schema %s  required=%s" % (name, sc.get("required")))
        for k, v in (sc.get("properties") or {}).items():
            print("  - %s | type=%s | default=%s | enum=%s" %
                  (k, v.get("type"), v.get("default"), v.get("enum")))
            d = (v.get("description") or "").replace("\n", " / ")
            if d:
                print("      desc: " + d[:400])
        return
    if mode == "params":
        path = sys.argv[3]
        method = (sys.argv[4] if len(sys.argv) > 4 else "get").lower()
        op = doc["paths"][path][method]
        print("### %s %s parameters:" % (method.upper(), path))
        for prm in op.get("parameters") or []:
            print("  - %s | in=%s | required=%s | type=%s | default=%s | enum=%s" %
                  (prm.get("name"), prm.get("in"), prm.get("required"),
                   (prm.get("schema") or {}).get("type"),
                   (prm.get("schema") or {}).get("default"),
                   (prm.get("schema") or {}).get("enum")))
            d = (prm.get("description") or "").replace("\n", " / ")
            if d:
                print("      desc: " + d[:300])
        return
    print("unknown mode")


if __name__ == "__main__":
    main()
