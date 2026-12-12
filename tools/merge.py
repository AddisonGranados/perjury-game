"""Append new batches to the master list (data/puzzles-source.json). Never reorders or
replaces what is already there. Usage (from the tools/ folder):
    python3 merge.py data/new-a.json [data/new-b.json ...]
"""
import json, os, sys
here = os.path.dirname(os.path.abspath(__file__))
src = os.path.join(here, "data", "puzzles-source.json")
cur = json.load(open(src)) if os.path.exists(src) else []
ids = {p["id"] for p in cur}
added = 0
for f in sys.argv[1:]:
    for p in json.load(open(f)):
        p.setdefault("id", "n%d" % p["seed"])
        if p["id"] in ids:
            print("skipped", p["id"], "(already in the list)"); continue
        cur.append(p); ids.add(p["id"]); added += 1
os.makedirs(os.path.dirname(src), exist_ok=True)
json.dump(cur, open(src, "w"), indent=1)
print("added", added, "- the list now has", len(cur), "puzzles")
