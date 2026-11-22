"""衣装の立体の絵（確認・カタログ用）：python3 tools/render_preview.py <バニラのtextures/block> <出力フォルダ>"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import iso as ns_mod
ns = vars(ns_mod)
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
A = f"{ROOT}/src/main/resources/assets/jsn_cosmetics"
OUT = sys.argv[2]
ns["SIZE"] = 220
items = json.load(open(f"{ROOT}/src/main/resources/jsn_cosmetics_specs.json", encoding="utf-8"))["items"]

# マネキン（画素単位：頭 y24-32、体 y12-24、脚 y0-12）
PARTS = {"head": ((4, 24, 4), (12, 32, 12), (0, 0, 8, 8, 8)), "body": ((4, 12, 6), (12, 24, 10), (16, 16, 8, 12, 4)),
         "rarm": ((12, 12, 6), (16, 24, 10), (40, 16, 4, 12, 4)), "larm": ((0, 12, 6), (4, 24, 10), (32, 48, 4, 12, 4)),
         "rleg": ((8, 0, 6), (12, 12, 10), (0, 16, 4, 12, 4)), "lleg": ((4, 0, 6), (8, 12, 10), (16, 48, 4, 12, 4))}


def skin_uv(u, v, w, h, d):
    k = 0.25
    r = {"up": (u + d, v, w, d), "down": (u + d + w, v, w, d), "east": (u, v + d, d, h), "north": (u + d, v + d, w, h),
         "west": (u + d + w, v + d, d, h), "south": (u + d + w + d, v + d, w, h)}
    return {f: [x * k, y * k, (x + ww) * k, (y + hh) * k] for f, (x, y, ww, hh) in r.items()}


def mannequin(tex, inflate=0.0):
    els = []
    for p, (f, t, uv) in PARTS.items():
        uvs = skin_uv(*uv)
        els.append({"from": [f[0] - inflate, f[1] - inflate, f[2] - inflate], "to": [t[0] + inflate, t[1] + inflate, t[2] + inflate],
                    "faces": {fc: {"texture": "#s", "uv": uvs[fc]} for fc in ("north", "south", "east", "west", "up", "down")}})
    return {"textures": {"s": tex}, "elements": els}


from PIL import Image
base = Image.new("RGBA", (64, 64), (200, 200, 205, 255))
os.makedirs(OUT, exist_ok=True)
ns["_tex"]["jsn_cosmetics:x/mannequin"] = base
import numpy as np
for it in items:
    back = (lambda p: np.array([16 - p[0], p[1], 16 - p[2]])) if it["slot"] == "cos_tail" else None
    faces = ns["faces_of"](mannequin("jsn_cosmetics:x/mannequin"), xf=back)
    if it["kind"] in ("outfit", "kigurumi"):
        ns["_tex"][f"o:{it['id']}"] = Image.open(f"{A}/textures/outfit/{it['id']}.png").convert("RGBA")
        faces += ns["faces_of"](mannequin(f"o:{it['id']}", 0.3))
        if it["kind"] == "kigurumi":
            faces += ns["faces_of"](json.load(open(f"{A}/models/cosmetic/{it['id']}_hood.json", encoding="utf-8")), offset=(0, 24, 0))
    else:
        m = json.load(open(f"{A}/models/cosmetic/{it['id']}.json", encoding="utf-8"))
        off = (0, 24, 0) if it["slot"] != "cos_tail" else (0, 12, 0)
        faces += ns["faces_of"](m, offset=off, xf=back)
    # しっぽは後ろなので、後ろから見る
    ns["render"](faces, f"{OUT}/{it['id']}.png")
print(len(items))
