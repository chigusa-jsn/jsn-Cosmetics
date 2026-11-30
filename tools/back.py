"""背中の見た目（マント・翼・浮かぶ飾り）。JSN Boss のボスの核で作る。
gen.py の中で exec される（b, solid, wj, ITEMS, LANG_JA, LANG_EN, A, D, NS を使う）。

体の位置：x 4〜12、y 0〜12（y=0 が腰、12 が肩）、z 6〜10（背中が z=10）
種類：back_cape（なびく）・back_wings（左右 _l/_r が羽ばたく）・back_float（ふわふわ浮く）・back_static（くっついたまま）
"""
import math, random
from PIL import Image, ImageDraw

BACK = []   # (id, kind, models{suffix: elements}, textures)


def tex32(name, paint, bg=(0, 0, 0, 0)):
    im = Image.new("RGBA", (32, 32), bg)
    paint(im, ImageDraw.Draw(im))
    p = f"{A}/textures/item/back/{name}.png"
    os.makedirs(os.path.dirname(p), exist_ok=True)
    im.save(p)
    return f"{NS}:item/back/{name}"


def rgb(s, a=255):
    s = s.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), a)


def cloth(im, base, amt=7, seed=1, box=(0, 0, 32, 32)):
    rnd = random.Random(seed)
    for y in range(box[1], box[3]):
        for x in range(box[0], box[2]):
            v = rnd.randint(-amt, amt) - (3 if x % 4 == 0 else 0)
            im.putpixel((x, y), tuple(max(0, min(255, c + v)) for c in base[:3]) + (255,))


def plate(x1, y1, x2, y2, z, t, tex, uv=(0, 0, 16, 16), mirror=False, rot=None):
    """縦の板（z 方向に厚み t）。表と裏に絵を丸ごと貼る"""
    u1, v1, u2, v2 = uv
    front = [u2, v1, u1, v2] if not mirror else [u1, v1, u2, v2]
    back_ = [u1, v1, u2, v2] if not mirror else [u2, v1, u1, v2]
    faces = {"north": {"texture": "#" + tex, "uv": front}, "south": {"texture": "#" + tex, "uv": back_}}
    if t > 0.05:
        edge = [u1, v1, u1 + 0.25, v2]
        faces.update({"east": {"texture": "#" + tex, "uv": edge}, "west": {"texture": "#" + tex, "uv": edge},
                      "up": {"texture": "#" + tex, "uv": [u1, v1, u2, v1 + 0.25]}, "down": {"texture": "#" + tex, "uv": [u1, v2 - 0.25, u2, v2]}})
    e = {"from": [x1, y1, z], "to": [x2, y2, z + t], "faces": faces}
    if rot:
        e["rotation"] = rot
    return e


def flat_h(x1, z1, x2, z2, y, tex, uv=(0, 0, 16, 16)):
    """横の板（上から見える）"""
    return {"from": [x1, y, z1], "to": [x2, y, z2], "faces": {"up": {"texture": "#" + tex, "uv": list(uv)}, "down": {"texture": "#" + tex, "uv": list(uv)}}}


def mirror_x(els, cx=8.0):
    """左右反転（翼の右側を作る）"""
    out = []
    for e in els:
        f, t = e["from"], e["to"]
        n = {"from": [2 * cx - t[0], f[1], f[2]], "to": [2 * cx - f[0], t[1], t[2]], "faces": {}}
        for k, v in e["faces"].items():
            k2 = {"east": "west", "west": "east"}.get(k, k)
            uv = v["uv"]
            n["faces"][k2] = {"texture": v["texture"], "uv": [uv[2], uv[1], uv[0], uv[3]]}
        if "rotation" in e:
            r = dict(e["rotation"])
            r["origin"] = [2 * cx - r["origin"][0], r["origin"][1], r["origin"][2]]
            if r["axis"] in ("y", "z"):
                r["angle"] = -r["angle"]
            n["rotation"] = r
        out.append(n)
    return out


# ------------------------------------------------------------ マントの土台
def cape_tex(name, base, seed, hem=None, pattern=None, trim=None, ragged=False):
    def p(im, d):
        cloth(im, base, 6, seed)
        if trim:
            d.rectangle([0, 0, 1, 31], fill=trim); d.rectangle([30, 0, 31, 31], fill=trim)
        if pattern:
            pattern(im, d)
        if hem:
            hem(im, d)
        if ragged:
            rnd = random.Random(seed + 9)
            for x in range(0, 32, 2):
                h = rnd.randint(1, 4)
                d.rectangle([x, 32 - h, x + 1, 31], fill=(0, 0, 0, 0))
    return tex32(name, p)


def cape(t="c", collar="k", length=-9, wide=0.0, collar_h=1.2):
    """肩から下がるマント（板1枚＋肩にかかるえり）"""
    return [plate(3.2 - wide, length, 12.8 + wide, 12, 10.35, 0.4, t),
            b(3.0 - wide, 12 - collar_h, 5.6, 13.0 + wide, 12.6, 10.9, collar)]


def add_back(id, ja, en, kind, models, textures, mat, core):
    BACK.append((id, kind, models, textures))
    tx = dict(textures)
    tx.setdefault("particle", next(iter(textures.values())))
    allels = []
    for suf, els in models.items():
        wj(f"{A}/models/cosmetic/{id}{suf}.json", {"textures": tx, "elements": els, "render_type": "minecraft:cutout"})
        allels += els
    # アイテムの見た目：大きさに合わせて縮める
    lo = [min(min(e["from"][i], e["to"][i]) for e in allels) for i in range(3)]
    hi = [max(max(e["from"][i], e["to"][i]) for e in allels) for i in range(3)]
    size = max(hi[i] - lo[i] for i in range(3))
    s = round(min(1.0, 15.0 / size), 3)
    c = [(hi[i] + lo[i]) / 2 for i in range(3)]
    tr = [round((8 - c[i]) * s, 2) for i in range(3)]
    disp = {"gui": {"rotation": [15, 200, 0], "translation": tr, "scale": [s, s, s]},
            "ground": {"rotation": [0, 0, 0], "translation": [0, 1, 0], "scale": [s * 0.5] * 3},
            "fixed": {"rotation": [0, 180, 0], "translation": tr, "scale": [s, s, s]},
            "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 0, 0], "scale": [s * 0.4] * 3},
            "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 0, 0], "scale": [s * 0.4] * 3}}
    wj(f"{A}/models/item/{id}.json", {"textures": tx, "elements": allels, "render_type": "minecraft:cutout", "display": disp})
    ITEMS.append({"id": id, "slot": "cos_back", "kind": kind, "hides": []})
    LANG_JA[f"item.{NS}.{id}"] = ja
    LANG_EN[f"item.{NS}.{id}"] = en
    # レシピ：ボスの核1つ＋材料7つ（JSN Boss が入っているときだけ）
    wj(f"{D}/recipe/{id}.json", {
        "neoforge:conditions": [{"type": "neoforge:mod_loaded", "modid": "jsnboss"}],
        "type": "minecraft:crafting_shaped", "category": "misc", "pattern": ["M M", "MCM", "MMM"],
        "key": {"M": {"item": mat}, "C": {"item": f"jsnboss:{core}_core"}}, "result": {"id": f"{NS}:{id}", "count": 1}})


# ============================================================ 1. 炎のマント（炎の騎士）
def flame_hem(im, d):
    rnd = random.Random(3)
    for x in range(0, 32, 3):
        h = rnd.randint(6, 12)
        d.polygon([(x, 32), (x + 1.5, 32 - h), (x + 3, 32)], fill=rgb("FF7A1C"))
        d.polygon([(x + 0.8, 32), (x + 1.5, 32 - h * 0.55), (x + 2.2, 32)], fill=rgb("FFD36B"))
    d.rectangle([0, 18, 31, 18], fill=rgb("B8401A"))


T = {"c": cape_tex("crimson_cape", rgb("1D1A24"), 11, hem=flame_hem, trim=rgb("8A2A0E")),
     "k": tex32("crimson_collar", lambda im, d: (cloth(im, rgb("2A2430"), 5, 2), d.rectangle([0, 28, 31, 31], fill=rgb("FF7A1C"))))}
add_back("crimson_cape", "炎のマント", "Crimson Cape", "back_cape", {"": cape()}, T, "minecraft:black_wool", "crimson")


# ============================================================ 2. 王のマント（ゾンビの王）
def ermine(im, d):
    for y in range(0, 32, 5):
        for x in range((y // 5 % 2) * 3, 32, 6):
            d.rectangle([x, y, x, y + 2], fill=rgb("1A1A1A")); d.point((x - 1, y), fill=rgb("1A1A1A")); d.point((x + 1, y), fill=rgb("1A1A1A"))


T = {"c": cape_tex("royal_cape", rgb("4A1D4F"), 12, trim=rgb("C9A227"),
                   pattern=lambda im, d: [d.rectangle([12, y, 19, y + 1], fill=rgb("C9A227")) for y in (6, 14)]),
     "k": tex32("royal_ermine", lambda im, d: (cloth(im, rgb("F2EFE6"), 4, 3), ermine(im, d)))}
add_back("royal_cape", "王のマント", "Royal Cape", "back_cape",
         {"": cape(length=-11, wide=0.4, collar_h=2.2) + [b(2.6, 9.6, 5.4, 13.4, 10.4, 11.2, "k")]}, T, "minecraft:purple_wool", "corpse_king")


# ============================================================ 3. 深淵のマント（闇の魔導士）
def stars(im, d):
    rnd = random.Random(5)
    for _ in range(14):
        x, y = rnd.randint(1, 30), rnd.randint(1, 26)
        d.point((x, y), fill=rgb("E4C8FF"))
        if rnd.random() < 0.3:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                d.point((x + dx, y + dy), fill=rgb("B06BFF"))
    for y in range(20, 32):
        for x in range(32):
            if (x + y) % 3 == 0:
                c = im.getpixel((x, y))
                im.putpixel((x, y), (min(255, c[0] + 30), c[1], min(255, c[2] + 50), 255))


T = {"c": cape_tex("abyss_cape", rgb("1B1426"), 13, pattern=stars, ragged=True),
     "k": tex32("abyss_collar", lambda im, d: (cloth(im, rgb("2B1A45"), 5, 4), d.rectangle([0, 30, 31, 31], fill=rgb("B06BFF"))))}
add_back("abyss_cape", "深淵のマント", "Abyss Cloak", "back_cape",
         {"": cape(length=-12) + [plate(5.5, 12, 10.5, 15.5, 10.6, 0.4, "k")]}, T, "minecraft:amethyst_shard", "abyss")


# ============================================================ 4. 雷のたてがみマント（雷の獅子）
def bolts(im, d):
    for ox in (6, 20):
        d.line([(ox + 4, 4), (ox, 14), (ox + 5, 14), (ox + 1, 26)], fill=rgb("7FE3FF"), width=2)


T = {"c": cape_tex("thunder_cape", rgb("3A2E22"), 14, pattern=bolts, trim=rgb("7FE3FF")),
     "k": tex32("thunder_mane", lambda im, d: (cloth(im, rgb("C8923A"), 12, 5),
                                               [d.line([(x, 0), (x + 2, 31)], fill=rgb("E8B85A"), width=1) for x in range(0, 32, 4)]))}
add_back("thunder_cape", "雷のたてがみマント", "Thunder Mane Cape", "back_cape",
         {"": cape(length=-6) + [b(2.0, 8.5, 5.0, 14.0, 13.6, 12.2, "k"), b(3.0, 13.6, 7.0, 13.0, 14.6, 11.6, "k")]}, T, "minecraft:yellow_wool", "thunder")


# ============================================================ 5. ツタと花のマント（マザークリーパー）
def leaves(im, d):
    rnd = random.Random(7)
    for _ in range(40):
        x, y = rnd.randint(0, 31), rnd.randint(0, 31)
        d.point((x, y), fill=rgb("8CD86A") if rnd.random() < 0.5 else rgb("2E6A22"))


T = {"c": cape_tex("verdant_cape", rgb("4FA83A"), 15, pattern=leaves, ragged=True),
     "k": tex32("verdant_moss", lambda im, d: (cloth(im, rgb("3E7A2E"), 10, 6), leaves(im, d))),
     "v": tex32("verdant_vine", lambda im, d: [d.rectangle([14, 0, 17, 31], fill=rgb("2E6A22")), [d.rectangle([12 + (y % 8 > 3) * 6, y, 13 + (y % 8 > 3) * 6, y + 2], fill=rgb("5CC045")) for y in range(0, 32, 4)]]),
     "f": tex32("verdant_flower", lambda im, d: (d.rectangle([0, 0, 31, 31], fill=rgb("E04A6A")), d.rectangle([10, 10, 21, 21], fill=rgb("FFD34A"))))}
vines = [plate(x, -12 + (i % 2) * 3, x + 1.0, 4, 11.0, 0.3, "v") for i, x in enumerate((3.6, 6.4, 9.0, 11.6))]
flowers = [b(x, y, 10.6, x + 1.4, y + 1.4, 11.6, "f") for x, y in ((4.2, 8.5), (9.6, 5.0), (6.6, -1.5), (11.0, -5.0), (5.0, -6.5))]
add_back("verdant_cape", "ツタと花のマント", "Vine Blossom Cape", "back_cape", {"": cape(length=-8, t="c", collar="k") + vines + flowers}, T,
         "minecraft:vine", "verdant")


# ============================================================ 6. 鎖狼の毛皮マント（フェンリル）
def chain_link(im, d):
    for y in range(0, 32, 8):
        d.rectangle([12, y, 19, y + 5], outline=rgb("C8CDD4"), width=2)
    d.rectangle([14, 0, 17, 31], fill=None)


T = {"c": tex32("wolf_pelt", lambda im, d: (cloth(im, rgb("8F949C"), 14, 8),
                                             [d.line([(x, 0), (x + 1, 31)], fill=rgb("6A6E76"), width=1) for x in range(1, 32, 3)],
                                             [d.polygon([(x, 32), (x + 2, 25), (x + 4, 32)], fill=(0, 0, 0, 0)) for x in range(0, 32, 5)])),
     "k": tex32("wolf_ruff", lambda im, d: (cloth(im, rgb("B4BAC2"), 14, 9), [d.line([(x, 0), (x - 2, 31)], fill=rgb("8F949C")) for x in range(0, 34, 3)])),
     "g": tex32("wolf_chain", chain_link),
     "o": tex32("wolf_gold", lambda im, d: cloth(im, rgb("F0BC38"), 10, 10))}
add_back("wolf_cape", "鎖狼の毛皮マント", "Chain Wolf Pelt", "back_cape",
         {"": cape(length=-8, wide=0.6) + [b(2.4, 9.8, 5.2, 13.6, 13.0, 11.8, "k"),
                                           plate(5.0, -6, 6.2, 9.8, 11.3, 0.3, "g"), plate(10.0, -3, 11.2, 9.8, 11.3, 0.3, "g"),
                                           b(4.6, -7.2, 11.0, 6.6, -5.6, 11.9, "o"), b(9.6, -4.2, 11.0, 11.6, -2.6, 11.9, "o")]}, T,
         "minecraft:chain", "chain_wolf")


# ============================================================ 7. 風の羽衣（風の猫）
def gale_cloth(im, d):
    cloth(im, rgb("C4F6E4"), 5, 16)
    for y in range(4, 32, 7):
        d.arc([2, y - 4, 29, y + 4], 0, 180, fill=rgb("3AC69A"), width=1)


T = {"c": tex32("gale_scarf", gale_cloth)}
tilt = lambda x: {"origin": [x, 11, 11.2], "axis": "x", "angle": -22.5}
add_back("gale_scarf", "風の羽衣", "Gale Shawl", "back_cape",
         {"": [b(3.0, 10.6, 5.4, 13.0, 12.4, 11.2, "c"),
               plate(3.0, -10, 5.0, 11, 11.2, 0.2, "c", uv=(0, 0, 4, 16), rot=tilt(4)),
               plate(11.0, -12, 13.0, 11, 11.2, 0.2, "c", uv=(4, 0, 8, 16), rot=tilt(12)),
               plate(5.0, 4, 11.0, 11, 11.2, 0.2, "c", uv=(8, 0, 16, 10), rot=tilt(8))]}, T, "minecraft:white_wool", "gale")


# ============================================================ 8. 氷晶の羽（氷の魔女）
def ice_wing(im, d):
    for i, (x, y, w, h) in enumerate(((22, 2, 7, 28), (14, 0, 7, 24), (6, 4, 7, 18), (0, 10, 6, 12))):
        d.polygon([(x + w / 2, y), (x + w, y + h * 0.3), (x + w / 2, y + h), (x, y + h * 0.3)], fill=rgb("9FEFFF", 235), outline=rgb("2A5C9A"))
        d.line([(x + w / 2, y + 2), (x + w / 2, y + h - 2)], fill=rgb("F0FDFF"))


T = {"w": tex32("frost_wing", ice_wing),
     "i": tex32("frost_ice", lambda im, d: (cloth(im, rgb("BFF4FF"), 8, 17), d.line([(0, 0), (31, 31)], fill=rgb("FFFFFF"))))}
wl = [plate(-6, -1, 7.6, 17, 10.8, 0.3, "w"),
      b(4.6, 13.5, 10.6, 6.0, 18, 12.0, "i", rot={"origin": [5.3, 13.5, 11.3], "axis": "z", "angle": 22.5}),
      b(1.2, 11.5, 10.6, 2.4, 15.5, 11.8, "i", rot={"origin": [1.8, 11.5, 11.2], "axis": "z", "angle": 45})]
add_back("frost_wings", "氷晶の羽", "Frostbloom Wings", "back_wings", {"_l": wl, "_r": mirror_x(wl)}, T, "minecraft:packed_ice", "frostbloom")


# ============================================================ 9. 虚空の翼（虚空の監視者）
def void_wing(im, d):
    pts = [(31, 4), (24, 0), (12, 2), (0, 10), (4, 14), (2, 20), (8, 22), (8, 28), (16, 26), (20, 31), (31, 24)]
    d.polygon(pts, fill=rgb("251933"))
    for (x0, y0) in ((24, 0), (12, 2), (0, 10)):
        d.line([(31, 12), (x0, y0)], fill=rgb("C45CFF"), width=1)
    for (x0, y0) in ((2, 20), (8, 28), (20, 31)):
        d.line([(31, 12), (x0, y0)], fill=rgb("6A2E9A"), width=1)
    rnd = random.Random(19)
    for _ in range(10):
        x, y = rnd.randint(12, 28), rnd.randint(6, 24)
        d.point((x, y), fill=rgb("F2D4FF"))
    d.ellipse([22, 9, 27, 14], fill=rgb("C45CFF")); d.ellipse([24, 10, 25, 13], fill=rgb("F2D4FF"))


T = {"w": tex32("void_wing", void_wing)}
wl = [plate(-8, -2, 7.6, 16, 10.8, 0.3, "w")]
add_back("void_wings", "虚空の翼", "Void Wings", "back_wings", {"_l": wl, "_r": mirror_x(wl)}, T, "minecraft:ender_pearl", "void")


# ============================================================ 10. 黒翼（堕ちた戦乙女）
def black_wing(im, d):
    for i, y in enumerate(range(0, 30, 5)):
        x0 = 4 + i * 2
        for x in range(x0, 32, 4):
            d.polygon([(x, y + 2), (x + 4, y), (x + 4, y + 9 + (31 - x) // 6), (x + 1, y + 11 + (31 - x) // 5)],
                      fill=rgb("2A2D36") if (x // 4 + i) % 2 else rgb("3A3F4A"), outline=rgb("15171C"))
    d.line([(31, 1), (4, 3)], fill=rgb("9FF4FF"), width=1)


T = {"w": tex32("fallen_wing", black_wing), "e": tex32("fallen_wing2", lambda im, d: (black_wing(im, d), d.rectangle([0, 0, 31, 3], fill=(0, 0, 0, 0))))}
wl = [plate(-10, -4, 7.6, 16, 10.8, 0.3, "w"), plate(-6, -6, 7.0, 10, 11.4, 0.3, "e")]
add_back("fallen_wings", "黒翼", "Fallen Wings", "back_wings", {"_l": wl, "_r": mirror_x(wl)}, T, "minecraft:feather", "fallen")


# ============================================================ 11. 精霊の光の羽（ユグドラシル）
def fairy_wing(im, d):
    d.ellipse([2, 0, 31, 18], fill=rgb("C8FFE8", 200), outline=rgb("3CB878"))
    d.ellipse([10, 16, 31, 31], fill=rgb("E8FFF6", 200), outline=rgb("3CB878"))
    for (x, y) in ((31, 10), (31, 22)):
        for (x2, y2) in ((6, 6), (14, 2), (24, 2), (14, 26), (22, 30)):
            if (y < 16) == (y2 < 16):
                d.line([(x, y), (x2, y2)], fill=rgb("8CFFD8"), width=1)
    rnd = random.Random(23)
    for _ in range(8):
        d.point((rnd.randint(8, 28), rnd.randint(4, 28)), fill=rgb("FFF6A0"))


T = {"w": tex32("spirit_wing", fairy_wing)}
wl = [plate(-7, -2, 7.6, 16, 10.8, 0.2, "w")]
add_back("spirit_wings", "精霊の光の羽", "Spirit Wings", "back_wings", {"_l": wl, "_r": mirror_x(wl)}, T, "minecraft:glass_pane", "star_tree")


# ============================================================ 12. 剣の翼（影刃竜）
T = {"s": tex32("blade_steel", lambda im, d: (cloth(im, rgb("C8CCD4"), 6, 24), d.rectangle([0, 0, 31, 3], fill=rgb("F4F6FA")))),
     "r": tex32("blade_red", lambda im, d: cloth(im, rgb("FF3048"), 8, 25)),
     "h": tex32("blade_hilt", lambda im, d: cloth(im, rgb("22232C"), 6, 26))}


def sword(z, ang, length):
    """背中から扇形に広がる剣（z 軸でかたむける）"""
    rot = {"origin": [8, 7, z], "axis": "z", "angle": ang}
    y0 = 9.5
    return [b(7.2, y0, z, 8.8, y0 + length, z + 0.5, "s", rot=rot),
            b(7.8, y0 + 1, z + 0.5, 8.2, y0 + length - 2, z + 0.6, "r", rot=rot),
            b(6.0, y0 - 0.7, z - 0.1, 10.0, y0, z + 0.6, "h", rot=rot),
            b(7.6, y0 - 3.2, z, 8.4, y0 - 0.7, z + 0.5, "h", rot=rot),
            b(7.4, y0 - 4.0, z - 0.05, 8.6, y0 - 3.2, z + 0.55, "r", rot=rot)]


els = []
for ang in (-45, -22.5, 0, 22.5, 45):
    els += sword(11.6 + abs(ang) / 30, ang, 15 if ang == 0 else 13)
add_back("blade_wings", "剣の翼", "Blade Wings", "back_float", {"": els}, T, "minecraft:iron_ingot", "shadow_blade")


# ============================================================ 13. 狐火の輪（光の白狐）
def foxfire(im, d):
    d.polygon([(16, 0), (27, 13), (26, 25), (16, 31), (6, 25), (5, 13)], fill=rgb("9FDCFF"))
    d.polygon([(16, 7), (23, 17), (21, 26), (16, 29), (11, 26), (9, 17)], fill=rgb("E4F6FF"))
    d.polygon([(16, 15), (19, 21), (16, 27), (13, 21)], fill=rgb("FFFFFF"))


T = {"f": tex32("foxfire_flame", foxfire)}
els = []
for k in range(7):
    a = math.radians(-90 + k * 30)
    x, y = 8 + math.sin(a) * 10, 8 + math.cos(a) * 9
    els.append(plate(round(x - 1.8, 2), round(y - 2.4, 2), round(x + 1.8, 2), round(y + 2.4, 2), 13.2, 0.6, "f"))
add_back("foxfire_ring", "狐火の輪", "Foxfire Halo", "back_float", {"": els}, T, "minecraft:glowstone_dust", "foxfire")


# ============================================================ 14. 苔岩の甲羅（岩の巨人）
def rock(im, d):
    cloth(im, rgb("8A8376"), 12, 28)
    rnd = random.Random(29)
    for _ in range(9):
        x, y = rnd.randint(0, 28), rnd.randint(0, 28)
        d.rectangle([x, y, x + 3, y + 2], fill=rgb("5E584E"))


def moss(im, d):
    cloth(im, rgb("4E7A34"), 12, 30)
    for x in range(0, 32, 3):
        d.rectangle([x, 26, x + 1, 31], fill=(0, 0, 0, 0)) if (x // 3) % 2 else None


T = {"r": tex32("boulder_rock", rock), "m": tex32("boulder_moss", moss),
     "g": tex32("boulder_gem", lambda im, d: (cloth(im, rgb("4FE0A0"), 10, 31), d.rectangle([4, 4, 12, 12], fill=rgb("C8FFE8"))))}
els = [b(3.4, 0.5, 10, 12.6, 11.5, 13.2, "r"), b(4.4, 1.5, 13.2, 11.6, 10.5, 14.4, "r"),
       b(3.0, 9.0, 9.6, 13.0, 12.2, 13.8, "m"), b(4.0, 10.5, 13.4, 12.0, 11.4, 14.6, "m"),
       b(5.2, 6.0, 14.0, 6.8, 9.5, 15.6, "g", rot={"origin": [6, 6, 14.5], "axis": "z", "angle": 22.5}),
       b(9.2, 3.5, 14.0, 10.6, 8.0, 15.8, "g", rot={"origin": [10, 3.5, 14.5], "axis": "z", "angle": -22.5}),
       b(7.2, 8.6, 13.8, 8.6, 13.0, 15.0, "g")]
add_back("boulder_shell", "苔岩の甲羅", "Mossy Boulder Shell", "back_static", {"": els}, T, "minecraft:mossy_cobblestone", "boulder")


# ============================================================ 15. 機械脚のバックパック（鋼鉄の機甲蜘蛛）
T = {"m": tex32("mecha_plate", lambda im, d: (cloth(im, rgb("7A8089"), 6, 32), [d.rectangle([x, y, x, y], fill=rgb("3A3F47")) for x in (3, 28) for y in (3, 28)],
                                               d.line([(0, 16), (31, 16)], fill=rgb("5A6069")))),
     "o": tex32("mecha_orange", lambda im, d: (cloth(im, rgb("FF9A2A"), 8, 33), d.rectangle([12, 12, 19, 19], fill=rgb("FFE0A0")))),
     "d": tex32("mecha_dark", lambda im, d: cloth(im, rgb("33383F"), 5, 34))}
els = [b(4.5, 2, 10, 11.5, 11, 13, "m"), b(6.5, 6, 13, 9.5, 9, 13.6, "o"), b(5, 11, 10.5, 11, 12, 12.5, "d")]
legs = []
for j, (y, ang) in enumerate(((10, 22.5), (6.5, 0), (3, -22.5))):
    rot = {"origin": [11.5, y, 11.5], "axis": "z", "angle": ang}
    legs += [b(11.5, y - 0.6, 11.0, 17.5, y + 0.6, 12.0, "m", rot=rot),
             b(16.8, y - 0.8, 10.9, 18.2, y + 0.8, 12.1, "o", rot=rot),
             b(17.5, y - 6.0, 11.1, 18.5, y - 0.6, 11.9, "d", rot=rot)]
els += legs + mirror_x(legs)
add_back("mecha_legs", "機械脚のバックパック", "Mecha Leg Pack", "back_static", {"": els}, T, "minecraft:copper_ingot", "mecha")


# ============================================================ 16. 泡沫のマント（泡沢の水馬ケルピー）
def kelp(im, d):
    for x0 in (4, 13, 22, 28):
        for y in range(0, 32):
            x = x0 + round(math.sin(y * 0.45 + x0) * 1.5)
            d.point((x, y), fill=rgb("2E7A3A")); d.point((x + 1, y), fill=rgb("4FA84A"))
    for (cx, cy, r) in ((8, 6, 2), (18, 12, 3), (10, 20, 2), (25, 24, 2), (16, 27, 1)):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=rgb("E4FBFF"))
        d.point((cx - r // 2, cy - r // 2), fill=rgb("FFFFFF"))


def foam_hem(im, d):
    for x in range(0, 32, 4):
        d.ellipse([x - 1, 27, x + 4, 32], fill=rgb("E4FBFF"))
        d.ellipse([x + 1, 28, x + 3, 30], fill=rgb("9FE8FF"))


T = {"c": cape_tex("tidal_cape", rgb("1E5E72"), 41, pattern=kelp, hem=foam_hem),
     "k": tex32("tidal_foam", lambda im, d: (cloth(im, rgb("BFEFFF"), 8, 42), [d.ellipse([x, y, x + 4, y + 4], outline=rgb("FFFFFF")) for x, y in ((2, 3), (14, 8), (24, 2), (8, 18), (22, 20))])),
     "b": tex32("tidal_bubble", lambda im, d: (d.rectangle([0, 0, 31, 31], fill=rgb("8FE0FF")), d.rectangle([4, 4, 12, 12], fill=rgb("FFFFFF"))))}
bubbles = [b(x, y, 10.8, x + sz, y + sz, 10.8 + sz, "b") for x, y, sz in ((4.0, 6.0, 1.4), (10.0, 2.5, 1.0), (6.8, -3.0, 1.2), (11.2, -7.0, 0.8), (3.6, -8.5, 1.0))]
add_back("tidal_cape", "泡沫のマント", "Seafoam Cape", "back_cape", {"": cape(length=-10, collar_h=1.8) + bubbles}, T, "minecraft:kelp", "tidal")


# ============================================================ 17. 双骨の翼（双魂の骨騎士）
def bone_wing(im, d):
    root, elbow = (31, 5), (17, 3)
    tips = ((1, 1), (0, 13), (5, 24), (14, 31))
    d.line([root, elbow], fill=rgb("8A96A0"), width=5)
    d.line([root, elbow], fill=rgb("E4ECF2"), width=3)
    for t in tips:
        d.line([elbow, t], fill=rgb("8A96A0"), width=4)
        d.line([elbow, t], fill=rgb("D4E0E8"), width=2)
        d.ellipse([t[0] - 2, t[1] - 2, t[0] + 2, t[1] + 2], fill=rgb("F0F6FA"), outline=rgb("8A96A0"))
    d.ellipse([elbow[0] - 3, elbow[1] - 3, elbow[0] + 3, elbow[1] + 3], fill=rgb("F0F6FA"), outline=rgb("8A96A0"))
    for t in tips[1:]:        # 骨のあいだに青い魂の火
        m = ((elbow[0] + t[0]) // 2, (elbow[1] + t[1]) // 2)
        d.point(m, fill=rgb("7FB0FF")); d.point((m[0] + 1, m[1]), fill=rgb("C8E0FF"))


T = {"w": tex32("bone_wing", bone_wing)}
wl = [plate(-9, -3, 7.6, 16, 10.8, 0.3, "w")]
add_back("bone_wings", "双骨の翼", "Twin Bone Wings", "back_wings", {"_l": wl, "_r": mirror_x(wl)}, T, "minecraft:bone", "twin_bone")


# ============================================================ 18. 三面王の武具（三面六臂のミノタウロス）
def arms(im, d):
    # 弓（左上→右下にかかる弧）
    d.arc([1, 1, 31, 31], 190, 350, fill=rgb("5A3A1E"), width=4)
    d.arc([2, 2, 30, 30], 192, 348, fill=rgb("A8784A"), width=2)
    d.line([(2, 13), (30, 13)], fill=rgb("F0E8D8"), width=1)
    # 斧（右上→左下）
    d.line([(25, 5), (4, 30)], fill=rgb("3A2414"), width=4)
    d.line([(25, 5), (4, 30)], fill=rgb("8A5A32"), width=2)
    d.polygon([(19, 1), (31, 0), (31, 14), (24, 12), (21, 7)], fill=rgb("9AA6B8"), outline=rgb("2A2E36"))
    d.point((26, 7), fill=rgb("C86BFF")); d.point((27, 7), fill=rgb("C86BFF"))
    d.line([(30, 1), (30, 13)], fill=rgb("F4F8FC"), width=1)


T = {"a": tex32("labyrinth_arms", arms),
     "o": tex32("labyrinth_orb", lambda im, d: (d.rectangle([0, 0, 31, 31], fill=rgb("8A3ACC")), d.rectangle([6, 6, 14, 14], fill=rgb("E0B8FF")))),
     "s": tex32("labyrinth_strap", lambda im, d: (cloth(im, rgb("5A3A22"), 6, 43), d.rectangle([12, 12, 19, 19], fill=rgb("C8A040"))))}
els = [plate(-1.0, -3.0, 17.0, 15.0, 10.6, 0.4, "a"),
       b(3.6, 7.0, 10.0, 12.4, 8.2, 10.7, "s", rot={"origin": [8, 7.6, 10.3], "axis": "z", "angle": 45}),
       b(7.0, 5.2, 11.0, 9.0, 7.2, 13.0, "o"),
       b(6.6, 4.8, 11.4, 9.4, 7.6, 12.6, "o", rot={"origin": [8, 6.2, 12], "axis": "z", "angle": 45})]
add_back("labyrinth_arms", "三面王の武具", "Labyrinth King's Arms", "back_static", {"": els}, T, "minecraft:leather", "labyrinth")


# ============================================================ 19. 夜翼（明けない夜の怪鳥）
def night_wing(im, d):
    for i, y in enumerate(range(0, 30, 5)):
        x0 = 2 + i * 2
        for x in range(x0, 32, 4):
            tip = (31 - x) // 5
            d.polygon([(x, y + 2), (x + 4, y), (x + 4, y + 9 + tip), (x + 1, y + 11 + tip)],
                      fill=rgb("1C2234") if (x // 4 + i) % 2 else rgb("2A3350"), outline=rgb("0C0F18"))
            d.point((x + 1, y + 10 + tip), fill=rgb("9FF0FF"))
    rnd = random.Random(44)
    for _ in range(9):
        d.point((rnd.randint(8, 30), rnd.randint(2, 26)), fill=rgb("E8F8FF"))
    # 翼の形に切り抜く（先がとがった羽）
    mask = Image.new("L", (32, 32), 0)
    ImageDraw.Draw(mask).polygon([(31, 2), (18, 0), (0, 4), (3, 9), (0, 14), (5, 18), (3, 23), (10, 25), (11, 31), (20, 29), (31, 26)], fill=255)
    im.paste(Image.new("RGBA", (32, 32), (0, 0, 0, 0)), (0, 0), Image.eval(mask, lambda v: 255 - v))
    d.line([(31, 2), (0, 4)], fill=rgb("9FF0FF"), width=1)


T = {"w": tex32("night_wing", night_wing)}
wl = [plate(-11, -4, 7.6, 17, 10.8, 0.3, "w")]
add_back("night_wings", "夜翼", "Nightwing", "back_wings", {"_l": wl, "_r": mirror_x(wl)}, T, "minecraft:phantom_membrane", "nightwing")


# ============================================================ 20. 五元竜の翼（五つ首の終焉竜）
def dragon_wing(im, d):
    root = (31, 3)
    tips = ((0, 0), (0, 13), (4, 24), (14, 31), (26, 31))
    d.polygon([root] + list(tips) + [(31, 24)], fill=rgb("3A1F5A"))
    for k in range(len(tips) - 1):      # 膜の切れ込み
        a, c = tips[k], tips[k + 1]
        m = ((a[0] + c[0]) / 2 + 4, (a[1] + c[1]) / 2 + 1)
        d.polygon([a, m, c], fill=(0, 0, 0, 0))
    for y in range(32):
        for x in range(32):
            p = im.getpixel((x, y))
            if p[3] and (x * 3 + y) % 11 == 0:
                im.putpixel((x, y), rgb("5A2E8A"))
    for t, col in zip(tips, ("FFFFFF", "FF7040", "8FE8FF", "FFE060", "FFF4D8")):
        d.line([root, t], fill=rgb(col), width=1)
    d.ellipse([27, 0, 31, 5], fill=rgb("C45CFF"))


T = {"w": tex32("five_dragon_wing", dragon_wing),
     "h": tex32("five_dragon_horn", lambda im, d: (cloth(im, rgb("2A1A3A"), 6, 45), d.rectangle([0, 0, 31, 6], fill=rgb("C45CFF"))))}
wl = [plate(-12, -5, 7.6, 18, 10.8, 0.3, "w"),
      b(5.4, 13.0, 10.6, 6.6, 18.5, 11.8, "h", rot={"origin": [6, 13, 11.2], "axis": "z", "angle": 22.5})]
add_back("five_dragon_wings", "五元竜の翼", "Five-Element Dragon Wings", "back_wings", {"_l": wl, "_r": mirror_x(wl)}, T,
         "minecraft:popped_chorus_fruit", "five_dragon")


# ============================================================ 21. カエルのリュック（毒沼の大ガエル）
def frog_skin(im, d):
    cloth(im, rgb("4F7030"), 10, 46)
    rnd = random.Random(47)
    for _ in range(14):
        x, y = rnd.randint(1, 30), rnd.randint(1, 30)
        d.rectangle([x, y, x + 1, y], fill=rgb("2C4418"))
    for _ in range(5):
        x, y = rnd.randint(2, 29), rnd.randint(2, 29)
        d.rectangle([x, y, x + 1, y + 1], fill=rgb("C86BFF"))


def frog_eye(im, d):
    d.rectangle([0, 0, 31, 31], fill=rgb("FFC838"))
    d.rectangle([0, 0, 31, 3], fill=rgb("E8A018"))
    d.rectangle([4, 13, 27, 18], fill=rgb("100A04"))
    d.rectangle([5, 6, 9, 9], fill=rgb("FFF4C0"))


T = {"s": tex32("frog_pack_skin", frog_skin),
     "b": tex32("frog_pack_belly", lambda im, d: (cloth(im, rgb("C9C47A"), 8, 48), d.line([(0, 16), (31, 16)], fill=rgb("8A8648"), width=2))),
     "e": tex32("frog_pack_eye", frog_eye),
     "t": tex32("frog_pack_strap", lambda im, d: cloth(im, rgb("5A3A22"), 6, 49))}
els = [b(3.0, 1.5, 10.0, 13.0, 9.5, 14.0, "s"),                 # 体（リュック本体）
       b(3.5, 1.0, 13.6, 12.5, 6.0, 14.4, "b"),                 # おなかのポケット
       b(3.5, 9.0, 11.0, 6.5, 11.5, 14.0, "s"), b(9.5, 9.0, 11.0, 12.5, 11.5, 14.0, "s"),   # 目のふくらみ
       b(3.8, 9.6, 13.6, 6.2, 11.2, 14.2, "e"), b(9.8, 9.6, 13.6, 12.2, 11.2, 14.2, "e"),   # 目
       b(2.0, 0.5, 11.0, 4.5, 1.5, 13.5, "s"), b(11.5, 0.5, 11.0, 14.0, 1.5, 13.5, "s"),    # 前足
       b(3.6, 9.4, 9.6, 4.6, 10.6, 10.2, "t"), b(11.4, 9.4, 9.6, 12.4, 10.6, 10.2, "t")]    # 肩ひもの留め具
add_back("frog_pack", "カエルのリュック", "Frog Backpack", "back_static", {"": els}, T, "minecraft:slime_ball", "venom")


# ============================================================ 22. 背中のキノコ（キノコの王様）
def shroom_cap(im, d):
    cloth(im, rgb("A8542A"), 10, 50)
    rnd = random.Random(51)
    for _ in range(7):
        x, y = rnd.randint(2, 27), rnd.randint(2, 27)
        d.ellipse([x, y, x + 3, y + 3], fill=rgb("F4E8C8"))
        d.point((x + 1, y + 1), fill=rgb("8FF0E0"))


T = {"c": tex32("shroom_cap", shroom_cap),
     "s": tex32("shroom_stem", lambda im, d: cloth(im, rgb("E8DCC0"), 6, 52)),
     "g": tex32("shroom_gold", lambda im, d: (cloth(im, rgb("D8A820"), 6, 53), d.rectangle([12, 12, 19, 19], fill=rgb("4AD8C8")))),
     "m": tex32("shroom_moss", lambda im, d: cloth(im, rgb("5A8A3A"), 14, 54))}
els = [b(3.0, 1.0, 10.0, 13.0, 3.0, 11.0, "m"),                                   # 背中の苔
       # 大きいキノコ（冠つき）
       b(7.0, 3.0, 10.4, 9.0, 8.0, 12.4, "s"), b(5.0, 8.0, 9.4, 11.0, 10.0, 13.4, "c"), b(6.0, 10.0, 10.4, 10.0, 11.0, 12.4, "c"),
       b(7.2, 11.0, 10.6, 8.8, 11.8, 12.2, "g"),
       # 小さいキノコ2つ
       b(3.6, 2.0, 10.4, 4.6, 5.0, 11.4, "s"), b(2.6, 5.0, 9.9, 5.6, 6.2, 11.9, "c"),
       b(11.6, 2.5, 10.4, 12.6, 4.5, 11.4, "s"), b(10.8, 4.5, 9.9, 13.4, 5.5, 11.9, "c")]
add_back("shroom_back", "背中のキノコ", "Mushroom Patch", "back_static", {"": els}, T, "minecraft:red_mushroom", "spore")

# 背中の枠の名前
SLOTS["cos_back"] = ("見た目：背中", "Look: Back", 304)
