#!/usr/bin/env python3
import sys
from pathlib import Path

for name in sys.argv[1:]:
    d = Path(name).read_text(encoding="utf-8").strip()
    print(name, "chars=", len(d), "has_dquote=", '"' in d, "single_line=", "\n" not in d, "under1024=", len(d) <= 1024)
