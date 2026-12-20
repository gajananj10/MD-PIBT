"""Compare full solution path arrays of two variants run on identical configs.
usage: compare_paths.py OUTDIR REF_VARIANT OTHER_VARIANT [OUT_JSON]"""
import json, os, sys
import numpy as np
out, ref, oth = sys.argv[1:4]
rows = []
for f in sorted(os.listdir(os.path.join(out, "paths"))):
    if not f.startswith(ref + "__"):
        continue
    g = oth + f[len(ref):]
    pa, pb = os.path.join(out, "paths", f), os.path.join(out, "paths", g)
    if not os.path.exists(pb):
        rows.append({"config": f[len(ref) + 2:-4], "identical": None, "note": "missing"}); continue
    a, b = np.load(pa), np.load(pb)
    rows.append({"config": f[len(ref) + 2:-4], "identical": bool(a.shape == b.shape and np.array_equal(a, b)),
                 "T_ref": a.shape[0], "T_other": b.shape[0]})
n = sum(1 for r in rows if r["identical"])
print(f"{oth} vs {ref}: identical full paths {n}/{len(rows)}")
for r in rows:
    if not r["identical"]: print("  DIFF", r)
if len(sys.argv) > 4:
    json.dump(rows, open(sys.argv[4], "w"), indent=1)
