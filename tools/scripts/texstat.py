from PIL import Image, ImageStat
for p in [r"D:\asset\stage7\kitchen_cabinet_gltf\textures\TT_checker_2048x2048_UV_GRID_baseColor.png", r"D:\asset\stage7\radiator_gltf\textures\Material_baseColor.png"]:
    im = Image.open(p).convert("RGB"); s = ImageStat.Stat(im)
    sm = im.resize((16, 16))
    cols = sorted(set(sm.getdata()))
    hues = im.resize((64,64)).convert("HSV"); hs = ImageStat.Stat(hues)
    print(p.split("\\")[-1], im.size, "mean", [round(x) for x in s.mean], "std", [round(x) for x in s.stddev], "hsv mean", [round(x) for x in hs.mean], "distinct16", len(cols))
