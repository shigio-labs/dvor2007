import json, collections
d = json.load(open(r"E:\dvor2007\fix\opening\out_F2_20261108_054828\scene_dump.json", encoding="utf-8"))
A = [a for a in d["actors"] if a["lvl"] == "L_Courtyard"]
g = collections.defaultdict(list)
for a in A:
    f = a["f"].split("/")
    key = "/".join(f[1:4]) if len(f) > 3 and f[2] == "Buildings" else "/".join(f[1:3])
    g[key].append(a)
for k, v in sorted(g.items()):
    xs = [a["loc"][0] for a in v]; ys = [a["loc"][1] for a in v]
    print("%-40s n=%4d x[%6d..%6d] y[%6d..%6d]" % (k, len(v), min(xs), max(xs), min(ys), max(ys)))
print("---- cars")
for a in A:
    if a["n"].startswith(("Car_", "PAZ", "Volga", "Vaz", "Bus")) and ("Body" in a["n"] or a["n"].count("_") <= 2):
        print(a["n"], a["c"], a["loc"], a["be"])
print("---- Block_C/B face props sample (y>3000 or x>6000), non-building")
cnt = collections.Counter()
for a in A:
    if "Buildings" in a["f"]: continue
    x, y = a["loc"][0], a["loc"][1]
    if -6000 < x < 9000 and 2500 < y < 7000: cnt[("Yband", a["n"].split("_")[0], (y // 500) * 500)] += 1
    if 5000 < x < 9000 and -4500 < y < 7000: cnt[("Xband", a["n"].split("_")[0], (x // 500) * 500)] += 1
for k, v in sorted(cnt.items()): print(k, v)
