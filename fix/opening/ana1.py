import json, collections, sys
d = json.load(open(r"E:\dvor2007\fix\opening\out_F2_20261108_054828\scene_dump.json", encoding="utf-8"))
A = d["actors"]
by = collections.Counter((a["lvl"], a["f"].split("/")[0]) for a in A)
for k, v in sorted(by.items()): print(k, v)
print("---- detail")
for k, v in d["detail"].items():
    print(k)
    for c in v: print("   ", c.get("c"), c.get("n"), c.get("mesh", "")[-60:], c.get("rel"))
print("---- big ISM / spanning")
for a in A:
    if a["lvl"] == "L_Courtyard" and (a.get("ism", 0) > 50 or max(a["be"][0], a["be"][1]) > 3000):
        print(a["n"], a["c"], a["f"], a["bo"], a["be"], a.get("ism"))
