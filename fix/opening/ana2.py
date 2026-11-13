import json, collections
d = json.load(open(r"E:\dvor2007\fix\opening\out_F2_20261108_054828\scene_dump.json", encoding="utf-8"))
A = [a for a in d["actors"] if a["lvl"] == "L_Courtyard"]
fold = collections.Counter("/".join(a["f"].split("/")[:2]) for a in A)
print("FOLDERS", dict(fold))
pref = collections.Counter(a["n"].split("_")[0] for a in A)
print("PREFIX", dict(pref.most_common(60)))
print("---- detail")
for k, v in d["detail"].items():
    print(k, len(v))
    for c in v[:14]: print("   ", c.get("c"), c.get("n"), c.get("mesh", "").split("/")[-1], c.get("rel"))
print("---- spanning > 30m or ISM>50")
for a in A:
    if a.get("ism", 0) > 50 or max(a["be"][0], a["be"][1]) > 1500:
        print(a["n"], a["f"], a["bo"], a["be"], a.get("ism"))
