import json
d = json.load(open(r"E:\dvor2007\fix\opening\out_F2_20261108_054828\scene_dump.json", encoding="utf-8"))
for a in d["actors"]:
    f = a["f"]
    if a["lvl"] == "L_Courtyard" and any(f.endswith(x) for x in ("/Instanced", "/Leaves", "/Ground", "/Curbs", "/Playground", "/SmartObjects", "/Benches")):
        print(f.split("/")[-1], a["n"], a["c"], a["bo"], a["be"], a.get("ism"))
