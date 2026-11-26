"""jsn-Cosmetics のデータを全部作る：python3 tools/gen.py

・衣装の一覧（jsn_cosmetics_specs.json：Java が読む）
・頭・顔・しっぽの立体モデル（models/cosmetic/*.json）とアイテムの見た目
・服のテクスチャ（スキンと同じ並びの 64×64）とアイコン
・Curios の見た目の枠・タグ・レシピ・名前
"""
import json, math, os, random, shutil
from PIL import Image, ImageDraw

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = f"{ROOT}/src/main/resources"
A = f"{RES}/assets/jsn_cosmetics"
D = f"{RES}/data/jsn_cosmetics"
NS = "jsn_cosmetics"
for p in (f"{A}/models", f"{D}/recipe", f"{A}/textures"):
    shutil.rmtree(p, ignore_errors=True)


def wj(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


def save(im, name):
    p = f"{A}/textures/{name}.png"
    os.makedirs(os.path.dirname(p), exist_ok=True)
    im.save(p)


def hx(s):
    s = s.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3]) + (255,)


def noise_fill(im, base, amt=6, seed=0, box=None):
    rnd = random.Random(seed)
    x0, y0, x1, y1 = box or (0, 0, im.width, im.height)
    for y in range(y0, y1):
        for x in range(x0, x1):
            v = rnd.randint(-amt, amt)
            im.putpixel((x, y), tuple(max(0, min(255, c + v)) for c in base[:3]) + (255,))


def solid(name, rgb, amt=6, seed=0):
    im = Image.new("RGBA", (16, 16)); noise_fill(im, hx(rgb) if isinstance(rgb, str) else rgb, amt, seed); save(im, f"item/{name}")
    return f"{NS}:item/{name}"


# ============================================================ 立体モデルの部品
FACES = ("north", "south", "east", "west", "up", "down")


def auto_uv(face, f, t):
    x1, y1, z1 = f
    x2, y2, z2 = t
    u = {"north": [16 - x2, 16 - y2, 16 - x1, 16 - y1], "south": [x1, 16 - y2, x2, 16 - y1], "east": [16 - z2, 16 - y2, 16 - z1, 16 - y1],
         "west": [z1, 16 - y2, z2, 16 - y1], "up": [x1, z1, x2, z2], "down": [x1, 16 - z2, x2, 16 - z1]}[face]
    for a, b_ in ((0, 2), (1, 3)):
        while min(u[a], u[b_]) < 0:
            u[a] += 16; u[b_] += 16
        while max(u[a], u[b_]) > 16:
            u[a] -= 16; u[b_] -= 16
    return [round(max(0, min(16, v)), 3) for v in u]


def b(x1, y1, z1, x2, y2, z2, tex, rot=None, uv=None, faces=FACES):
    e = {"from": [x1, y1, z1], "to": [x2, y2, z2], "faces": {}}
    for fc in faces:
        t = tex[fc] if isinstance(tex, dict) else tex
        if t is None:
            continue
        e["faces"][fc] = {"texture": "#" + t, "uv": (uv or {}).get(fc) or auto_uv(fc, (x1, y1, z1), (x2, y2, z2))}
    if rot:
        e["rotation"] = rot
    return e


def ring(x1, y1, z1, x2, y2, z2, t, tex):
    """中が空いた四角い輪（王冠・天使の輪・はちまき）"""
    return [b(x1, y1, z1, x2, y2, z1 + t, tex), b(x1, y1, z2 - t, x2, y2, z2, tex),
            b(x1, y1, z1 + t, x1 + t, y2, z2 - t, tex), b(x2 - t, y1, z1 + t, x2, y2, z2 - t, tex)]


# 頭の位置：x 4〜12、y 0〜8、z 4〜12（前が z=4）
# 体の位置：x 4〜12、y 0〜12（y=0 が腰、12 が肩）、z 6〜10（前が z=6）

ITEMS = []
LANG_JA, LANG_EN = {}, {}
RECIPES = []

HEAD_DISPLAY = {"gui": {"rotation": [30, 225, 0], "translation": [0, -2, 0], "scale": [0.9, 0.9, 0.9]},
                "ground": {"rotation": [0, 0, 0], "translation": [0, 1, 0], "scale": [0.4, 0.4, 0.4]},
                "fixed": {"rotation": [0, 0, 0], "translation": [0, -2, 0], "scale": [0.8, 0.8, 0.8]},
                "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 0, 0], "scale": [0.45, 0.45, 0.45]},
                "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 0, 0], "scale": [0.45, 0.45, 0.45]},
                "head": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]}}
TAIL_DISPLAY = {"gui": {"rotation": [30, 135, 0], "translation": [0, 1, 0], "scale": [0.75, 0.75, 0.75]},
                "ground": {"rotation": [0, 0, 0], "translation": [0, 1, 0], "scale": [0.4, 0.4, 0.4]},
                "fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [0.7, 0.7, 0.7]},
                "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 0, 0], "scale": [0.4, 0.4, 0.4]},
                "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 0, 0], "scale": [0.4, 0.4, 0.4]}}


def add_model(id, ja, en, slot, els, tex, hides, recipe, count=1):
    tx = dict(tex)
    tx.setdefault("particle", next(iter(tex.values())))
    m = {"textures": tx, "elements": els, "render_type": "minecraft:cutout"}
    wj(f"{A}/models/cosmetic/{id}.json", m)
    wj(f"{A}/models/item/{id}.json", dict(m, display=TAIL_DISPLAY if slot == "cos_tail" else HEAD_DISPLAY))
    ITEMS.append({"id": id, "slot": slot, "kind": "model", "hides": hides})
    LANG_JA[f"item.{NS}.{id}"] = ja
    LANG_EN[f"item.{NS}.{id}"] = en
    RECIPES.append((id, count) + recipe)


# ------------------------------------------------------------ 耳
EAR_COLORS = {"white": ((240, 240, 240), "白"), "black": ((40, 40, 45), "黒"), "brown": ((130, 85, 50), "茶色"), "gray": ((140, 140, 148), "灰色"),
              "orange": ((222, 120, 45), "橙")}


def ear_tex(name, rgb, inner=(240, 165, 175)):
    fur = solid(f"fur_{name}", rgb, 6, hash(name) & 255)
    im = Image.new("RGBA", (16, 16)); noise_fill(im, inner, 4, 3); save(im, f"item/inner_{name}")
    return {"f": fur, "i": f"{NS}:item/inner_{name}"}


def ears_model(kind):
    if kind == "cat":
        return [b(4.3, 7.8, 6, 6.8, 10.3, 7.5, "f"), b(9.2, 7.8, 6, 11.7, 10.3, 7.5, "f"),
                b(4.8, 8, 5.9, 6.3, 9.8, 6, "i"), b(9.7, 8, 5.9, 11.2, 9.8, 6, "i")]
    if kind == "fox":
        return [b(4, 7.8, 6, 6.8, 11.3, 7.5, "f"), b(9.2, 7.8, 6, 12, 11.3, 7.5, "f"),
                b(4.6, 8, 5.9, 6.2, 10.6, 6, "i"), b(9.8, 8, 5.9, 11.4, 10.6, 6, "i")]
    if kind == "rabbit":
        return [b(5, 7.8, 6.5, 6.6, 14.5, 7.5, "f"), b(9.4, 7.8, 6.5, 11, 14.5, 7.5, "f"),
                b(5.4, 8.5, 6.4, 6.2, 14, 6.5, "i"), b(9.8, 8.5, 6.4, 10.6, 14, 6.5, "i")]
    if kind == "bear":
        return [b(3.8, 7.5, 6, 6, 9.7, 7.5, "f"), b(10, 7.5, 6, 12.2, 9.7, 7.5, "f"), b(4.3, 7.8, 5.9, 5.5, 9.2, 6, "i"), b(10.5, 7.8, 5.9, 11.7, 9.2, 6, "i")]
    if kind == "dog":  # たれ耳
        return [b(3.2, 4.5, 5.5, 4, 8.3, 8, "f"), b(12, 4.5, 5.5, 12.8, 8.3, 8, "f"), b(3.5, 7.5, 5.5, 5, 8.4, 8, "f"), b(11, 7.5, 5.5, 12.5, 8.4, 8, "f")]
    raise ValueError(kind)


for c, (rgb, cja) in EAR_COLORS.items():
    if c == "orange":
        continue
    add_model(f"neko_mimi_{c}", f"{cja}い猫耳" if c in ("white", "black") else f"{cja}の猫耳", f"{c.title()} Cat Ears", "cos_head", ears_model("cat"),
              ear_tex(f"cat_{c}", rgb), ["head"], (["W W", "SWS"], {"W": f"minecraft:{c if c != 'gray' else 'gray'}_wool", "S": "minecraft:string"}))
add_model("kitsune_mimi", "狐耳", "Fox Ears", "cos_head", ears_model("fox"), ear_tex("fox", (222, 120, 45), (250, 245, 240)), ["head"],
          (["W W", "SBS"], {"W": "minecraft:orange_wool", "S": "minecraft:string", "B": "minecraft:sweet_berries"}))
add_model("ookami_mimi", "オオカミの耳", "Wolf Ears", "cos_head", ears_model("fox"), ear_tex("wolf", (200, 200, 205), (235, 235, 235)), ["head"],
          (["W W", "SBS"], {"W": "minecraft:light_gray_wool", "S": "minecraft:string", "B": "minecraft:bone"}))
for c in ("white", "black"):
    add_model(f"usa_mimi_{c}", f"{EAR_COLORS[c][1]}いうさ耳", f"{c.title()} Bunny Ears", "cos_head", ears_model("rabbit"), ear_tex(f"rabbit_{c}", EAR_COLORS[c][0]), ["head"],
              (["W W", "W W", "SCS"], {"W": f"minecraft:{c}_wool", "S": "minecraft:string", "C": "minecraft:carrot"}))
add_model("inu_mimi", "犬耳", "Dog Ears", "cos_head", ears_model("dog"), ear_tex("dog", (190, 140, 90)), ["head"],
          (["W W", "SBS"], {"W": "minecraft:brown_wool", "S": "minecraft:string", "B": "minecraft:bone"}))
add_model("kuma_mimi", "くま耳", "Bear Ears", "cos_head", ears_model("bear"), ear_tex("bear", (130, 85, 50), (200, 160, 120)), ["head"],
          (["W W", "SHS"], {"W": "minecraft:brown_wool", "S": "minecraft:string", "H": "minecraft:honeycomb"}))

# ------------------------------------------------------------ 帽子・アクセサリー
T_STRAW = solid("straw", (225, 195, 120), 12, 5)
T_RED = solid("red_cloth", (200, 40, 40), 5, 6)
T_BLACK = solid("black_cloth", (30, 30, 35), 4, 7)
T_GOLD = solid("gold", (245, 200, 60), 10, 8)
T_WHITE = solid("white_cloth", (245, 245, 245), 4, 9)
T_PURPLE = solid("purple_cloth", (90, 50, 130), 5, 10)
T_PINK = solid("pink_cloth", (240, 140, 180), 5, 11)
T_NAVY = solid("navy_cloth", (40, 50, 95), 5, 12)
im = Image.new("RGBA", (16, 16)); noise_fill(im, (110, 170, 80), 10, 13); d = ImageDraw.Draw(im)
for x, y, col in ((2, 3, (250, 220, 240)), (8, 2, (255, 240, 120)), (12, 6, (240, 120, 150)), (4, 10, (190, 200, 255)), (11, 12, (255, 255, 255))):
    d.ellipse([x - 1.5, y - 1.5, x + 1.5, y + 1.5], fill=col + (255,))
save(im, "item/flowers")
T_FLOWERS = f"{NS}:item/flowers"
im = Image.new("RGBA", (16, 16)); noise_fill(im, (245, 245, 245), 3, 14); d = ImageDraw.Draw(im); d.ellipse([5, 3, 10, 8], fill=(220, 40, 40, 255)); save(im, "item/hachimaki_front")

add_model("mugiwara", "麦わら帽子", "Straw Hat", "cos_head",
          [b(0.5, 7.8, 0.5, 15.5, 8.4, 15.5, "s"), b(4.3, 8.4, 4.3, 11.7, 11, 11.7, "s"), b(4.2, 8.4, 4.2, 11.8, 9.3, 11.8, "r")],
          {"s": T_STRAW, "r": T_RED}, ["head"], (["WWW", "W W", "R  "], {"W": "minecraft:wheat", "R": "minecraft:red_dye"}))
add_model("beret", "ベレー帽", "Beret", "cos_head",
          [b(3.5, 7.8, 3.5, 12.5, 9.3, 12.5, "r", rot={"origin": [8, 8, 8], "axis": "z", "angle": -22.5}), b(7.5, 9.3, 7.5, 8.5, 10, 8.5, "r")],
          {"r": T_RED}, ["head"], (["WWW", " S "], {"W": "minecraft:red_wool", "S": "minecraft:string"}))
add_model("majo_boushi", "魔女の帽子", "Witch Hat", "cos_head",
          [b(1, 7.8, 1, 15, 8.4, 15, "k"), b(4, 8.4, 4, 12, 11, 12, "k"), b(4, 8.4, 4, 12, 9.2, 12, "p"), b(5, 11, 5, 11, 13, 11, "k"),
           b(6, 13, 6.5, 10, 15, 10.5, "k"), b(7, 15, 8, 9, 17, 10.5, "k", rot={"origin": [8, 15, 9], "axis": "x", "angle": 22.5})],
          {"k": T_BLACK, "p": T_PURPLE}, ["head"], ([" W ", "WWW", "P P"], {"W": "minecraft:black_wool", "P": "minecraft:purple_dye"}))
add_model("silk_hat", "シルクハット", "Top Hat", "cos_head",
          [b(2, 7.8, 2, 14, 8.4, 14, "k"), b(4.2, 8.4, 4.2, 11.8, 14, 11.8, "k"), b(4.1, 8.4, 4.1, 11.9, 9.4, 11.9, "r")],
          {"k": T_BLACK, "r": T_RED}, ["head"], (["WWW", "WWW", "WRW"], {"W": "minecraft:black_wool", "R": "minecraft:red_dye"}))
add_model("oukan", "王冠", "Crown", "cos_head",
          ring(4.2, 7.8, 4.2, 11.8, 9.5, 11.8, 0.5, "g") + [b(4.2, 9.5, 4.2, 5.5, 11, 4.7, "g"), b(7.3, 9.5, 4.2, 8.7, 11.5, 4.7, "g"), b(10.5, 9.5, 4.2, 11.8, 11, 4.7, "g"),
                                                       b(4.2, 9.5, 11.3, 5.5, 11, 11.8, "g"), b(10.5, 9.5, 11.3, 11.8, 11, 11.8, "g"), b(7.6, 8.2, 4, 8.4, 9, 4.2, "r")],
          {"g": T_GOLD, "r": T_RED}, ["head"], (["G G", "GRG"], {"G": "minecraft:gold_ingot", "R": "minecraft:redstone"}))
add_model("tiara", "ティアラ", "Tiara", "cos_head",
          [b(5, 7.8, 3.9, 11, 8.6, 4.3, "g"), b(6.5, 8.6, 3.9, 9.5, 9.6, 4.3, "g"), b(7.5, 9.6, 3.9, 8.5, 10.4, 4.3, "g"), b(7.6, 8.8, 3.8, 8.4, 9.4, 3.9, "d"),
           b(4, 7.8, 4.3, 4.3, 8.4, 9, "g"), b(11.7, 7.8, 4.3, 12, 8.4, 9, "g")],
          {"g": "minecraft:block/iron_block", "d": "minecraft:block/diamond_block"}, ["head"], ([" D ", "NNN"], {"D": "minecraft:diamond", "N": "minecraft:iron_nugget"}))
add_model("hana_kanmuri", "花かんむり", "Flower Crown", "cos_head", ring(3.8, 7.6, 3.8, 12.2, 8.8, 12.2, 0.8, "f"),
          {"f": T_FLOWERS}, [], (["PDP", "S S"], {"P": "minecraft:poppy", "D": "minecraft:dandelion", "S": "minecraft:string"}))
for c, cja, col in (("red", "赤", T_RED), ("pink", "ピンク", T_PINK)):
    add_model(f"ribbon_{c}", f"{cja}のリボン", f"{c.title()} Ribbon", "cos_head",
              [b(9, 7.5, 5.5, 10.5, 9, 7, "r"), b(10.5, 7.5, 5.5, 13, 10, 7, "r", rot={"origin": [10.5, 8.2, 6], "axis": "z", "angle": 22.5}),
               b(6.5, 7.5, 5.5, 9, 10, 7, "r", rot={"origin": [9, 8.2, 6], "axis": "z", "angle": -22.5})],
              {"r": col}, [], (["W W", " S "], {"W": f"minecraft:{c}_wool", "S": "minecraft:string"}))
add_model("hachimaki", "はちまき", "Hachimaki Headband", "cos_head",
          [b(3.8, 5, 3.8, 12.2, 6.5, 3.8 + 0.4, {"north": "h", "south": "w", "east": "w", "west": "w", "up": "w", "down": "w"}, uv={"north": [0, 4, 16, 8]})]
          + ring(3.8, 5, 3.8, 12.2, 6.5, 12.2, 0.4, "w")[1:] + [b(7, 4, 12.2, 9, 6.5, 13.5, "w"), b(7.5, 2, 12.5, 8.5, 4, 13, "w")],
          {"w": T_WHITE, "h": f"{NS}:item/hachimaki_front"}, [], (["WRW"], {"W": "minecraft:white_wool", "R": "minecraft:red_dye"}))
add_model("tenshi_no_wa", "天使の輪", "Halo", "cos_head", ring(4.5, 10, 4.5, 11.5, 10.6, 11.5, 0.6, "g"),
          {"g": "minecraft:block/glowstone"}, [], ([" G ", "G G", " G "], {"G": "minecraft:glowstone_dust"}))
add_model("santa_boushi", "サンタの帽子", "Santa Hat", "cos_head",
          [b(3.8, 7.6, 3.8, 12.2, 9, 12.2, "w"), b(4.3, 9, 4.3, 11.7, 11, 11.7, "r"), b(5.5, 11, 6, 10.5, 13, 11, "r"),
           b(7, 12, 9, 10, 14, 12, "r", rot={"origin": [8, 12, 9], "axis": "x", "angle": 45}), b(7.5, 9.5, 13, 9.5, 11.5, 15, "w")],
          {"r": T_RED, "w": T_WHITE}, ["head"], (["  W", "RRR", "WWW"], {"W": "minecraft:white_wool", "R": "minecraft:red_wool"}))

# 顔
def face_plate(name, draw):
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0)); d = ImageDraw.Draw(im); draw(d); save(im, f"item/{name}")
    return f"{NS}:item/{name}"


T_GLASSES = face_plate("glasses", lambda d: (d.ellipse([1, 4, 7, 10], outline=(60, 40, 30, 255)), d.ellipse([9, 4, 15, 10], outline=(60, 40, 30, 255)),
                                             d.line([7, 6, 9, 6], fill=(60, 40, 30, 255))))
T_SUN = face_plate("sunglasses", lambda d: (d.rectangle([0, 5, 7, 9], fill=(20, 20, 25, 255)), d.rectangle([9, 5, 15, 9], fill=(20, 20, 25, 255)),
                                            d.line([7, 6, 9, 6], fill=(20, 20, 25, 255)), d.point([(2, 6), (11, 6)], fill=(120, 140, 170, 255))))


def mask_tex(name, base, draw):
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([1, 0, 14, 15], fill=base); draw(d); save(im, f"item/{name}")
    return f"{NS}:item/{name}"


T_KITSUNE = mask_tex("mask_kitsune", (250, 250, 248, 255), lambda d: (d.polygon([(1, 0), (4, 4), (2, 6)], fill=(250, 250, 248, 255)),
                                                                      d.line([(3, 6), (6, 7)], fill=(210, 30, 30, 255), width=1), d.line([(12, 6), (9, 7)], fill=(210, 30, 30, 255)),
                                                                      d.line([(7, 2), (8, 4)], fill=(210, 30, 30, 255)), d.rectangle([7, 12, 8, 13], fill=(30, 30, 30, 255)),
                                                                      d.line([(5, 9), (3, 10)], fill=(210, 30, 30, 255)), d.line([(10, 9), (12, 10)], fill=(210, 30, 30, 255))))
T_OKAME = mask_tex("mask_okame", (250, 240, 230, 255), lambda d: (d.arc([3, 5, 7, 8], 200, 340, fill=(30, 30, 30, 255)), d.arc([8, 5, 12, 8], 200, 340, fill=(30, 30, 30, 255)),
                                                                  d.ellipse([3, 9, 5, 11], fill=(240, 140, 150, 255)), d.ellipse([10, 9, 12, 11], fill=(240, 140, 150, 255)),
                                                                  d.rectangle([7, 11, 8, 12], fill=(200, 30, 40, 255)), d.point([(5, 2), (10, 2)], fill=(30, 30, 30, 255))))
T_HYOTTOKO = mask_tex("mask_hyottoko", (240, 205, 160, 255), lambda d: (d.ellipse([3, 4, 6, 7], fill=(255, 255, 255, 255), outline=(30, 30, 30, 255)),
                                                                        d.ellipse([9, 5, 11, 7], fill=(255, 255, 255, 255), outline=(30, 30, 30, 255)),
                                                                        d.ellipse([9, 10, 13, 14], outline=(180, 60, 60, 255)), d.line([(3, 2), (6, 3)], fill=(30, 30, 30, 255))))
T_TENGU = mask_tex("mask_tengu", (200, 40, 35, 255), lambda d: (d.line([(2, 4), (6, 6)], fill=(30, 30, 30, 255), width=2), d.line([(13, 4), (9, 6)], fill=(30, 30, 30, 255), width=2),
                                                                d.rectangle([7, 6, 8, 10], fill=(170, 30, 25, 255)), d.line([(4, 12), (11, 12)], fill=(250, 250, 250, 255))))
add_model("megane", "丸メガネ", "Round Glasses", "cos_face",
          [b(4, 3, 3.8, 12, 6, 3.85, {f: ("g" if f in ("north", "south") else None) for f in FACES}, uv={"north": [0, 3, 16, 9], "south": [0, 3, 16, 9]}),
           b(3.7, 4.5, 3.8, 3.8, 5, 9, "k"), b(12.2, 4.5, 3.8, 12.3, 5, 9, "k")],
          {"g": T_GLASSES, "k": T_BLACK}, [], (["N N", "GNG"], {"N": "minecraft:iron_nugget", "G": "minecraft:glass_pane"}))
add_model("sunglasses", "サングラス", "Sunglasses", "cos_face",
          [b(4, 3, 3.8, 12, 6, 3.85, {f: ("g" if f in ("north", "south") else None) for f in FACES}, uv={"north": [0, 3, 16, 9], "south": [0, 3, 16, 9]}),
           b(3.7, 4.5, 3.8, 3.8, 5, 9, "k"), b(12.2, 4.5, 3.8, 12.3, 5, 9, "k")],
          {"g": T_SUN, "k": T_BLACK}, [], (["N N", "GNG"], {"N": "minecraft:iron_nugget", "G": "minecraft:black_stained_glass_pane"}))
for mid, mja, men, tex, item in (("kitsune_men", "狐のお面", "Fox Mask", T_KITSUNE, "minecraft:red_dye"), ("okame_men", "おかめのお面", "Okame Mask", T_OKAME, "minecraft:pink_dye"),
                                 ("hyottoko_men", "ひょっとこのお面", "Hyottoko Mask", T_HYOTTOKO, "minecraft:brown_dye"), ("tengu_men", "天狗のお面", "Tengu Mask", T_TENGU, "minecraft:red_wool")):
    # 頭の横（右）にななめにつける
    add_model(mid, mja, men, "cos_face",
              [b(12.1, 2, 4.5, 12.9, 8.5, 11, {f: ("m" if f in ("east", "west") else "s") for f in FACES}, uv={"east": [0, 0, 16, 16], "west": [0, 0, 16, 16]},
                 rot={"origin": [12.5, 5, 8], "axis": "x", "angle": -22.5})] +
              ([b(12.8, 4.5, 7, 15, 5.5, 9, "s", rot={"origin": [12.5, 5, 8], "axis": "x", "angle": -22.5})] if mid == "tengu_men" else []) +
              [b(3.9, 6, 3.9, 12.1, 6.3, 4.1, "c"), b(3.9, 6, 11.9, 12.1, 6.3, 12.1, "c"), b(3.9, 6, 4.1, 4.1, 6.3, 11.9, "c")],
              {"m": tex, "s": T_WHITE if mid != "tengu_men" else T_RED, "c": T_RED}, [], (["PXP", " S "], {"P": "minecraft:paper", "X": item, "S": "minecraft:string"}))
add_model("mask", "白いマスク", "Face Mask", "cos_face",
          [b(4.6, 0.8, 3.7, 11.4, 3.8, 4, "w"), b(3.8, 2.5, 3.9, 4.6, 2.8, 8, "w"), b(11.4, 2.5, 3.9, 12.2, 2.8, 8, "w")],
          {"w": T_WHITE}, [], (["SWS"], {"S": "minecraft:string", "W": "minecraft:white_carpet"}))

# ------------------------------------------------------------ しっぽ（体の後ろ z=10、腰 y=1 につく）


def tail(kind, f="f", tip="t"):
    if kind == "cat":
        return [b(7.5, 0.5, 10, 8.5, 1.5, 13, f), b(7.5, 1.5, 12.5, 8.5, 7, 13.5, f, rot={"origin": [8, 1.5, 13], "axis": "x", "angle": 22.5})]
    if kind == "fox":
        return [b(6.5, -2, 10, 9.5, 1, 14, f, rot={"origin": [8, 1, 10], "axis": "x", "angle": 22.5}),
                b(6.8, -3.5, 13.5, 9.2, -0.5, 16.5, tip, rot={"origin": [8, 1, 10], "axis": "x", "angle": 22.5})]
    if kind == "rabbit":
        return [b(6.8, 0, 10, 9.2, 2.4, 11.6, f)]
    if kind == "dog":
        return [b(7.3, 1, 10, 8.7, 2.4, 12, f), b(7.3, 2.4, 11.2, 8.7, 4.4, 12.6, f), b(7.3, 4, 10.4, 8.7, 5.2, 11.8, tip)]
    if kind == "wolf":
        return [b(7, -3, 10, 9, -1, 16, f, rot={"origin": [8, 0, 10], "axis": "x", "angle": 22.5}), b(7, -3, 15, 9, -1, 17, tip, rot={"origin": [8, 0, 10], "axis": "x", "angle": 22.5})]
    if kind == "bear":
        return [b(7.3, 0.5, 10, 8.7, 1.9, 11.2, f)]
    if kind == "kyubi":  # 九尾：上に5本、後ろに4本
        out = []
        for ang in (-45, -22.5, 0, 22.5, 45):
            out.append(b(7, 1, 11, 9, 9, 13, f, rot={"origin": [8, 1, 11], "axis": "z", "angle": ang}))
            out.append(b(7.2, 9, 11.2, 8.8, 10.5, 12.8, tip, rot={"origin": [8, 1, 11], "axis": "z", "angle": ang}))
        for ang in (-45, -22.5, 22.5, 45):
            out.append(b(7.2, 0, 10, 8.8, 1.6, 16, f, rot={"origin": [8, 1, 10], "axis": "y", "angle": ang}))
        return out
    raise ValueError(kind)


T_TIPW = solid("tip_white", (248, 248, 248), 3, 21)
for c in ("white", "black", "gray", "brown"):
    add_model(f"neko_shippo_{c}", f"{EAR_COLORS[c][1]}の猫しっぽ", f"{c.title()} Cat Tail", "cos_tail", tail("cat"), {"f": f"{NS}:item/fur_cat_{c}", "t": T_TIPW}, [],
              (["  W", " W ", "S  "], {"W": f"minecraft:{c}_wool", "S": "minecraft:string"}))
add_model("kitsune_shippo", "狐のしっぽ", "Fox Tail", "cos_tail", tail("fox"), {"f": f"{NS}:item/fur_fox", "t": T_TIPW}, [],
          (["  W", " WB", "S  "], {"W": "minecraft:orange_wool", "B": "minecraft:white_wool", "S": "minecraft:string"}))
add_model("kyubi", "九尾のしっぽ", "Nine Tails", "cos_tail", tail("kyubi"), {"f": f"{NS}:item/fur_fox", "t": T_TIPW}, [],
          (["TTT", "TGT", "TTT"], {"T": f"{NS}:kitsune_shippo", "G": "minecraft:gold_ingot"}))
add_model("usagi_shippo", "うさぎのしっぽ", "Bunny Tail", "cos_tail", tail("rabbit"), {"f": f"{NS}:item/fur_rabbit_white", "t": T_TIPW}, [],
          (["W", "S"], {"W": "minecraft:rabbit_hide", "S": "minecraft:string"}))
add_model("inu_shippo", "犬のしっぽ", "Dog Tail", "cos_tail", tail("dog"), {"f": f"{NS}:item/fur_dog", "t": T_TIPW}, [],
          ([" W", "SB"], {"W": "minecraft:brown_wool", "S": "minecraft:string", "B": "minecraft:bone"}))
add_model("ookami_shippo", "オオカミのしっぽ", "Wolf Tail", "cos_tail", tail("wolf"), {"f": f"{NS}:item/fur_wolf", "t": T_TIPW}, [],
          ([" W", "SW"], {"W": "minecraft:light_gray_wool", "S": "minecraft:string"}))
add_model("kuma_shippo", "くまのしっぽ", "Bear Tail", "cos_tail", tail("bear"), {"f": f"{NS}:item/fur_bear", "t": T_TIPW}, [],
          (["W", "H"], {"W": "minecraft:brown_wool", "H": "minecraft:honeycomb"}))

# ============================================================ 服（スキンと同じ並びの 64×64）
# 箱の展開図：(u, v, 幅, 高さ, 奥行き)
PARTS = {"head": (0, 0, 8, 8, 8), "body": (16, 16, 8, 12, 4), "rarm": (40, 16, 4, 12, 4), "larm": (32, 48, 4, 12, 4),
         "rleg": (0, 16, 4, 12, 4), "lleg": (16, 48, 4, 12, 4)}


def faces(part):
    u, v, w, h, dd = PARTS[part]
    return {"top": (u + dd, v, w, dd), "bottom": (u + dd + w, v, w, dd), "right": (u, v + dd, dd, h), "front": (u + dd, v + dd, w, h),
            "left": (u + dd + w, v + dd, dd, h), "back": (u + dd + w + dd, v + dd, w, h)}


class Outfit:
    def __init__(self, seed):
        self.im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
        self.seed = seed

    def fill(self, part, rgb, rows=None, faces_=None, amt=5):
        """part の側面を、上から rows=(y0, y1) 行だけ塗る（None なら全部）"""
        for name, (x, y, w, h) in faces(part).items():
            if faces_ and name not in faces_:
                continue
            if name in ("top", "bottom"):
                if rows and not ((name == "top" and rows[0] == 0) or (name == "bottom" and rows[1] >= PARTS[part][3])):
                    continue
                noise_fill(self.im, rgb, amt, self.seed, (x, y, x + w, y + h))
                continue
            y0, y1 = rows or (0, h)
            noise_fill(self.im, rgb, amt, self.seed + y, (x, y + y0, x + w, y + min(h, y1)))

    def front(self, part, fn):
        x, y, w, h = faces(part)["front"]
        fn(self.d, x, y)

    def back(self, part, fn):
        x, y, w, h = faces(part)["back"]
        fn(self.d, x, y)

    def band(self, part, row, rgb, height=1):
        for name in ("front", "back", "left", "right"):
            x, y, w, h = faces(part)[name]
            self.d.rectangle([x, y + row, x + w - 1, y + row + height - 1], fill=rgb)

    def pattern(self, part, fn):
        for name in ("front", "back", "left", "right"):
            x, y, w, h = faces(part)[name]
            fn(self.d, x, y, w, h)

    def save(self, name):
        save(self.im, f"outfit/{name}")


def dots(rgb, step=3, off=0):
    def f(d, x, y, w, h):
        for yy in range(1, h, step):
            for xx in range((yy // step + off) % 2, w, step):
                d.point((x + xx, y + yy), fill=rgb)
    return f


def flowers(cols, step=4):
    def f(d, x, y, w, h):
        rnd = random.Random(x * 7 + y)
        for yy in range(1, h - 1, step):
            for xx in range(rnd.randint(0, 2), w - 1, step):
                c = cols[rnd.randint(0, len(cols) - 1)]
                d.point([(x + xx, y + yy), (x + xx + 1, y + yy), (x + xx, y + yy + 1)], fill=c)
    return f


OUTFITS = []


def outfit(id, ja, en, hides, icon_cols, recipe, paint):
    o = Outfit(hash(id) & 1023)
    paint(o)
    o.save(id)
    # アイコン（服の形）
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    main, sub = hx(icon_cols[0]), hx(icon_cols[1])
    d.polygon([(4, 2), (6, 2), (8, 4), (10, 2), (12, 2), (15, 5), (13, 7), (12, 6), (12, 14), (4, 14), (4, 6), (3, 7), (1, 5)], fill=main, outline=shade(main, 0.6))
    d.line([(6, 2), (8, 6), (10, 2)], fill=sub)
    d.rectangle([4, 9, 12, 10], fill=sub)
    save(im, f"item/{id}")
    wj(f"{A}/models/item/{id}.json", {"parent": "minecraft:item/generated", "textures": {"layer0": f"{NS}:item/{id}"}})
    ITEMS.append({"id": id, "slot": "cos_outfit", "kind": "outfit", "hides": hides})
    LANG_JA[f"item.{NS}.{id}"] = ja
    LANG_EN[f"item.{NS}.{id}"] = en
    RECIPES.append((id, 1) + recipe)


WHOLE = ["chest", "legs", "feet"]


def robe(o, rgb, obi, pattern=None, collar=(245, 245, 245, 255)):
    """浴衣・着物：体・腕・脚を同じ布で、帯をしめる"""
    for p in ("body", "rarm", "larm", "rleg", "lleg"):
        o.fill(p, rgb, rows=(0, 11) if p in ("rleg", "lleg") else None)
        if pattern:
            o.pattern(p, pattern)
    o.band("body", 7, obi, 2)
    o.front("body", lambda d, x, y: (d.line([(x + 1, y), (x + 4, y + 6)], fill=collar), d.line([(x + 6, y), (x + 4, y + 6)], fill=collar),
                                     d.line([(x + 2, y), (x + 4, y + 4)], fill=shade(hx("#888888"), 1))))


outfit("yukata_ai", "藍の浴衣", "Indigo Yukata", WHOLE, ("#2b3a67", "#f0c040"), (["W W", "WBW", "WWW"], {"W": "minecraft:blue_wool", "B": "minecraft:yellow_wool"}),
       lambda o: robe(o, hx("#2b3a67"), (240, 190, 60, 255), dots((235, 235, 245, 255))))
outfit("yukata_aka", "赤い浴衣", "Red Yukata", WHOLE, ("#c0392b", "#2b3a67"), (["W W", "WBW", "WWW"], {"W": "minecraft:red_wool", "B": "minecraft:blue_wool"}),
       lambda o: robe(o, hx("#c0392b"), (40, 50, 100, 255), flowers([(255, 255, 255, 255), (255, 210, 220, 255)])))
outfit("yukata_asagao", "朝顔の浴衣", "Morning Glory Yukata", WHOLE, ("#f2f2f5", "#c0392b"), (["W W", "WBW", "WCW"], {"W": "minecraft:white_wool", "B": "minecraft:red_wool", "C": "minecraft:cornflower"}),
       lambda o: robe(o, (242, 242, 245, 255), (200, 50, 50, 255), flowers([(70, 80, 210, 255), (150, 70, 200, 255), (60, 150, 70, 255)]), collar=(60, 70, 160, 255)))
outfit("furisode", "振袖", "Furisode Kimono", WHOLE, ("#b0182b", "#e8c050"), (["WGW", "WBW", "WWW"], {"W": "minecraft:red_wool", "B": "minecraft:yellow_wool", "G": "minecraft:gold_nugget"}),
       lambda o: robe(o, hx("#b0182b"), (232, 192, 80, 255), flowers([(255, 200, 220, 255), (240, 200, 90, 255), (255, 255, 255, 255)], 3)))
outfit("jinbei", "甚平", "Jinbei", WHOLE, ("#3a4e6e", "#e8e8e8"), (["W W", "WSW", "W W"], {"W": "minecraft:blue_wool", "S": "minecraft:string"}),
       lambda o: (o.fill("body", hx("#3a4e6e")), o.fill("rarm", hx("#3a4e6e"), rows=(0, 6)), o.fill("larm", hx("#3a4e6e"), rows=(0, 6)),
                  o.fill("rleg", hx("#3a4e6e"), rows=(0, 6)), o.fill("lleg", hx("#3a4e6e"), rows=(0, 6)),
                  o.pattern("body", lambda d, x, y, w, h: [d.point((x + i, y + j), fill=(80, 100, 140, 255)) for i in range(0, w, 2) for j in range(0, h, 2)]),
                  o.front("body", lambda d, x, y: (d.line([(x, y), (x + 5, y + 7)], fill=(230, 230, 230, 255)), d.point([(x + 2, y + 5), (x + 6, y + 5)], fill=(230, 230, 230, 255))))))


def happi(o):
    o.fill("body", hx("#1f4fa0"), rows=(0, 11)); o.fill("rarm", hx("#1f4fa0"), rows=(0, 7)); o.fill("larm", hx("#1f4fa0"), rows=(0, 7))
    o.front("body", lambda d, x, y: (d.rectangle([x + 1, y, x + 2, y + 10], fill=(245, 245, 245, 255)), d.rectangle([x + 5, y, x + 6, y + 10], fill=(245, 245, 245, 255))))
    o.back("body", lambda d, x, y: (d.ellipse([x + 1, y + 1, x + 7, y + 7], outline=(245, 245, 245, 255)), d.line([(x + 4, y + 2), (x + 4, y + 6)], fill=(245, 245, 245, 255)),
                                     d.line([(x + 2, y + 4), (x + 6, y + 4)], fill=(245, 245, 245, 255))))
    o.band("body", 10, (240, 240, 240, 255))


outfit("happi", "はっぴ", "Happi Coat", ["chest"], ("#1f4fa0", "#f5f5f5"), (["W W", "BWB", "W W"], {"W": "minecraft:blue_wool", "B": "minecraft:white_wool"}), happi)


def miko(o):
    for p in ("body", "rarm", "larm"):
        o.fill(p, (248, 248, 248, 255))
    o.fill("body", hx("#c8202a"), rows=(8, 12))
    for p in ("rleg", "lleg"):
        o.fill(p, hx("#c8202a"), rows=(0, 11))
    o.front("body", lambda d, x, y: (d.line([(x + 1, y), (x + 4, y + 6)], fill=(200, 40, 40, 255)), d.line([(x + 6, y), (x + 4, y + 6)], fill=(220, 220, 220, 255))))
    for p in ("rarm", "larm"):
        o.band(p, 11, (200, 40, 40, 255))


outfit("miko", "巫女服", "Shrine Maiden Outfit", WHOLE, ("#f8f8f8", "#c8202a"), (["W W", "WWW", "RRR"], {"W": "minecraft:white_wool", "R": "minecraft:red_wool"}), miko)


def ninja(o):
    for p in ("head", "body", "rarm", "larm", "rleg", "lleg"):
        o.fill(p, (35, 35, 45, 255), amt=4)
    # 目のところだけ開ける
    x, y, w, h = faces("head")["front"]
    for yy in range(3, 5):
        for xx in range(0, 8):
            o.im.putpixel((x + xx, y + yy), (0, 0, 0, 0))
    o.band("body", 8, (120, 30, 30, 255))
    for p in ("rleg", "lleg"):
        o.band(p, 8, (90, 90, 100, 255), 2)


outfit("ninja", "忍者装束", "Ninja Outfit", ["head", "chest", "legs", "feet"], ("#23232d", "#781e1e"), (["WWW", "W W", "WRW"], {"W": "minecraft:black_wool", "R": "minecraft:red_dye"}), ninja)


def maid(o):
    black, white = (30, 30, 38, 255), (248, 248, 248, 255)
    o.fill("body", black); o.fill("rarm", black); o.fill("larm", black)
    for p in ("rleg", "lleg"):
        o.fill(p, black, rows=(0, 6)); o.fill(p, (240, 240, 240, 255), rows=(6, 12))
    o.front("body", lambda d, x, y: (d.rectangle([x + 2, y + 4, x + 5, y + 11], fill=white), d.rectangle([x + 1, y, x + 6, y + 1], fill=white),
                                     d.rectangle([x + 3, y + 1, x + 4, y + 2], fill=(200, 40, 60, 255))))
    for p in ("rleg", "lleg"):
        o.front(p, lambda d, x, y: d.rectangle([x, y, x + 3, y + 4], fill=white))
        o.band(p, 5, white)
    for p in ("rarm", "larm"):
        o.band(p, 10, white, 2)
    # 頭のカチューシャ
    x, y, w, h = faces("head")["top"]
    o.d.rectangle([x, y + 2, x + 7, y + 3], fill=white)
    for name in ("left", "right"):
        x, y, w, h = faces("head")[name]
        o.d.rectangle([x + 2, y, x + 3, y + 1], fill=white)


outfit("maid", "メイド服", "Maid Outfit", WHOLE, ("#1e1e26", "#f8f8f8"), (["BWB", "BWB", "BBB"], {"B": "minecraft:black_wool", "W": "minecraft:white_wool"}), maid)


def butler(o):
    black = (25, 25, 30, 255)
    for p in ("body", "rarm", "larm", "rleg", "lleg"):
        o.fill(p, black)
    o.front("body", lambda d, x, y: (d.rectangle([x + 2, y, x + 5, y + 9], fill=(248, 248, 248, 255)), d.rectangle([x + 3, y, x + 4, y], fill=(30, 30, 30, 255)),
                                     d.rectangle([x + 2, y + 1, x + 5, y + 1], fill=(40, 40, 40, 255)), d.point([(x + 3, y + 4), (x + 3, y + 6)], fill=(200, 200, 200, 255))))
    for p in ("rarm", "larm"):
        o.band(p, 11, (248, 248, 248, 255))


outfit("shitsuji", "執事服", "Butler Suit", WHOLE, ("#19191e", "#f8f8f8"), (["BWB", "BBB", "B B"], {"B": "minecraft:black_wool", "W": "minecraft:white_wool"}), butler)


def sailor(o):
    white, navy, red = (248, 248, 248, 255), (35, 45, 90, 255), (210, 40, 50, 255)
    o.fill("body", white); o.fill("rarm", white); o.fill("larm", white)
    o.fill("body", navy, rows=(10, 12))
    for p in ("rleg", "lleg"):
        o.fill(p, navy, rows=(0, 5))
        o.fill(p, (30, 30, 40, 255), rows=(8, 12))
    o.back("body", lambda d, x, y: (d.rectangle([x, y, x + 7, y + 3], fill=navy), d.line([(x, y + 3), (x + 7, y + 3)], fill=white)))
    o.front("body", lambda d, x, y: (d.polygon([(x, y), (x + 3, y + 4), (x + 4, y + 4), (x + 7, y)], fill=navy), d.rectangle([x + 3, y + 4, x + 4, y + 6], fill=red)))
    for p in ("rarm", "larm"):
        o.band(p, 10, navy, 2)


outfit("sailor", "セーラー服", "Sailor Uniform", WHOLE, ("#f8f8f8", "#232d5a"), (["BWB", "WRW", "BBB"], {"B": "minecraft:blue_wool", "W": "minecraft:white_wool", "R": "minecraft:red_dye"}), sailor)


def gakuran(o):
    black = (22, 22, 28, 255)
    for p in ("body", "rarm", "larm", "rleg", "lleg"):
        o.fill(p, black)
    o.front("body", lambda d, x, y: ([d.point((x + 4, y + i), fill=(230, 190, 60, 255)) for i in (1, 4, 7, 10)], d.rectangle([x, y, x + 7, y], fill=(40, 40, 50, 255))))


outfit("gakuran", "学ラン", "Gakuran Uniform", WHOLE, ("#16161c", "#e6be3c"), (["BGB", "BBB", "B B"], {"B": "minecraft:black_wool", "G": "minecraft:gold_nugget"}), gakuran)
for c, cja, rgb, wool in (("gray", "灰色", "#8c8c94", "gray"), ("pink", "ピンク", "#f0a0c0", "pink"), ("black", "黒", "#2a2a30", "black")):
    def hoodie(o, rgb=rgb):
        col = hx(rgb)
        o.fill("body", col); o.fill("rarm", col); o.fill("larm", col)
        o.front("body", lambda d, x, y: (d.rectangle([x + 1, y + 7, x + 6, y + 10], fill=shade(col, 0.85)), d.point([(x + 3, y + 1), (x + 4, y + 1)], fill=(250, 250, 250, 255)),
                                         d.line([(x + 3, y + 1), (x + 3, y + 4)], fill=(250, 250, 250, 255)), d.line([(x + 4, y + 1), (x + 4, y + 4)], fill=(250, 250, 250, 255))))
        o.back("body", lambda d, x, y: d.rectangle([x + 1, y, x + 6, y + 3], fill=shade(col, 0.85)))
    outfit(f"hoodie_{c}", f"{cja}のパーカー", f"{c.title()} Hoodie", ["chest"], (rgb, "#ffffff"), (["W W", "WSW", "WWW"], {"W": f"minecraft:{wool}_wool", "S": "minecraft:string"}), hoodie)
for c, cja, rgb, sub, wool in (("pink", "ピンク", "#f2a6c8", "#ffffff", "pink"), ("blue", "青", "#6fa6e8", "#ffffff", "light_blue")):
    def dress(o, rgb=rgb, sub=sub):
        col = hx(rgb)
        for p in ("body", "rleg", "lleg"):
            o.fill(p, col, rows=(0, 10) if p != "body" else None)
        o.fill("rarm", col, rows=(0, 4)); o.fill("larm", col, rows=(0, 4))
        o.band("body", 7, hx(sub), 1)
        o.front("body", lambda d, x, y: (d.rectangle([x + 3, y + 6, x + 4, y + 8], fill=hx(sub)), d.point([(x + 2, y + 7), (x + 5, y + 7)], fill=hx(sub))))
        for p in ("rleg", "lleg"):
            o.band(p, 9, hx(sub))
    outfit(f"dress_{c}", f"{cja}のドレス", f"{c.title()} Dress", WHOLE, (rgb, sub), (["W W", "WRW", "WWW"], {"W": f"minecraft:{wool}_wool", "R": "minecraft:white_dye"}), dress)


def santa(o):
    red, white = hx("#c81e28"), (250, 250, 250, 255)
    for p in ("body", "rarm", "larm", "rleg", "lleg"):
        o.fill(p, red)
    o.band("body", 7, (25, 25, 25, 255), 2)
    o.front("body", lambda d, x, y: (d.rectangle([x + 3, y, x + 4, y + 11], fill=white), d.rectangle([x + 3, y + 7, x + 4, y + 8], fill=(230, 190, 60, 255))))
    for p in ("rarm", "larm"):
        o.band(p, 10, white, 2)
    for p in ("rleg", "lleg"):
        o.fill(p, (25, 25, 25, 255), rows=(9, 12))
        o.band(p, 8, white)


outfit("santa", "サンタ服", "Santa Suit", WHOLE, ("#c81e28", "#fafafa"), (["RWR", "RRR", "R R"], {"R": "minecraft:red_wool", "W": "minecraft:white_wool"}), santa)

# ============================================================ 着ぐるみ（服＋耳つきフード＋しっぽ）
KIGU = {
    # id: (日本語, 英語, 毛, お腹, 耳, しっぽ, 羊毛, 特別な材料)
    "cat_white": ("白猫", "White Cat", (238, 238, 236), (250, 235, 235), "cat", "cat", "white", "minecraft:string"),
    "cat_black": ("黒猫", "Black Cat", (40, 40, 46), (70, 70, 78), "cat", "cat", "black", "minecraft:string"),
    "cat_calico": ("三毛猫", "Calico Cat", (240, 236, 228), (252, 250, 245), "cat", "cat", "orange", "minecraft:string"),
    "fox": ("狐", "Fox", (222, 120, 45), (250, 245, 240), "fox", "fox", "orange", "minecraft:sweet_berries"),
    "rabbit": ("うさぎ", "Rabbit", (245, 242, 240), (250, 225, 230), "rabbit", "rabbit", "white", "minecraft:carrot"),
    "bear": ("くま", "Bear", (130, 85, 50), (200, 160, 120), "bear", "bear", "brown", "minecraft:honeycomb"),
    "panda": ("パンダ", "Panda", (245, 245, 245), (250, 250, 250), "bear_black", "bear", "white", "minecraft:bamboo"),
    "shiba": ("柴犬", "Shiba Dog", (214, 150, 80), (250, 245, 235), "cat", "dog", "orange", "minecraft:bone"),
    "tanuki": ("たぬき", "Tanuki", (120, 95, 70), (200, 180, 150), "bear", "fox", "brown", "minecraft:oak_leaves"),
    "wolf": ("オオカミ", "Wolf", (200, 200, 205), (240, 240, 240), "fox", "wolf", "light_gray", "minecraft:bone_block"),
    "polar_bear": ("シロクマ", "Polar Bear", (242, 242, 238), (250, 250, 248), "bear", "bear", "white", "minecraft:salmon"),
    "sheep": ("ヒツジ", "Sheep", (245, 245, 245), (225, 205, 180), "dog", "rabbit", "white", "minecraft:mutton"),
    "pig": ("ブタ", "Pig", (240, 165, 165), (250, 195, 195), "dog", "rabbit", "pink", "minecraft:porkchop"),
    "cow": ("ウシ", "Cow", (245, 245, 245), (240, 180, 175), "dog", "cat", "black", "minecraft:leather"),
    "frog": ("カエル", "Frog", (120, 165, 75), (225, 220, 170), "frog", None, "lime", "minecraft:slime_ball"),
    "axolotl": ("ウーパールーパー", "Axolotl", (240, 160, 190), (250, 200, 215), "gills", "fox", "pink", "minecraft:tropical_fish"),
    "penguin": ("ペンギン", "Penguin", (40, 45, 60), (245, 245, 245), None, None, "black", "minecraft:cod"),
    "chick": ("ひよこ", "Chick", (250, 215, 70), (255, 235, 140), None, "rabbit", "yellow", "minecraft:egg"),
    "enaga": ("シマエナガ", "Long-tailed Tit", (250, 250, 250), (255, 255, 255), None, "enaga", "white", "minecraft:snowball"),
    "capybara": ("カピバラ", "Capybara", (160, 112, 72), (185, 135, 95), "bear", None, "brown", "minecraft:sugar_cane"),
}


def shift(els, dy):
    out = []
    for e in els:
        e = json.loads(json.dumps(e))
        e["from"][1] += dy; e["to"][1] += dy
        if "rotation" in e:
            e["rotation"]["origin"][1] += dy
        out.append(e)
    return out


def hood_ears(kind):
    if kind is None:
        return []
    if kind == "bear_black":
        return [dict(e, faces={k: dict(v, texture="#d") for k, v in e["faces"].items()}) for e in shift(ears_model("bear"), 0.9)]
    if kind == "frog":
        return [b(4.5, 8.8, 3.6, 7, 10.8, 6, "f"), b(9, 8.8, 3.6, 11.5, 10.8, 6, "f"),
                b(5, 9.3, 3.5, 6.5, 10.5, 3.6, "d"), b(9.5, 9.3, 3.5, 11, 10.5, 3.6, "d")]
    if kind == "gills":
        out = []
        for i, yy in enumerate((7, 5.5, 4)):
            out.append(b(1.6 + i * 0.3, yy, 7, 3.3, yy + 1, 8, "i"))
            out.append(b(12.7, yy, 7, 14.4 - i * 0.3, yy + 1, 8, "i"))
        return out
    return shift(ears_model(kind), 0.9)


def hood(kind):
    """頭をおおうフード（顔の前は開いている）"""
    f = "f"
    return [b(3.4, 8, 3.4, 12.6, 8.9, 12.6, f), b(3.4, -0.2, 11.7, 12.6, 8, 12.6, f),
            b(3.3, -0.2, 3.4, 4.1, 8, 11.7, f), b(11.9, -0.2, 3.4, 12.7, 8, 11.7, f),
            b(3.4, 6.6, 3.2, 12.6, 8.9, 4.0, {"north": "q", "south": f, "east": f, "west": f, "up": f, "down": f}, uv={"north": [0, 4, 16, 12]}),
            b(3.4, -0.2, 3.3, 4.6, 6.6, 4.0, f), b(11.4, -0.2, 3.3, 12.6, 6.6, 4.0, f)] + hood_ears(kind)


def enaga_tail():
    return [b(7.4, 0.5, 10, 8.6, 1.3, 16, "d"), b(7.6, 0.5, 16, 8.4, 1.1, 19, "d")]


def kigu_body(o, a, fur, belly):
    for p in ("body", "rarm", "larm", "rleg", "lleg"):
        o.fill(p, fur)
    # お腹
    o.front("body", lambda d, x, y: d.rectangle([x + 2, y + 3, x + 5, y + 11], fill=belly))
    # 手足の先
    paw = shade(fur, 0.8) if a not in ("panda",) else (35, 35, 40, 255)
    for p in ("rarm", "larm"):
        o.fill(p, paw, rows=(10, 12))
    for p in ("rleg", "lleg"):
        o.fill(p, paw, rows=(10, 12))
    if a == "panda":
        for p in ("rarm", "larm", "rleg", "lleg"):
            o.fill(p, (35, 35, 40, 255))
        o.band("body", 0, (35, 35, 40, 255), 3)
    if a == "cow":
        rnd = random.Random(5)
        for p in ("body", "rarm", "larm", "rleg", "lleg"):
            def spots(d, x, y, w, h):
                for _ in range(2):
                    sx, sy = x + rnd.randint(0, w - 2), y + rnd.randint(0, h - 3)
                    d.rectangle([sx, sy, sx + 1, sy + 2], fill=(35, 30, 30, 255))
            o.pattern(p, spots)
    if a == "cat_calico":
        o.back("body", lambda d, x, y: (d.rectangle([x, y + 1, x + 3, y + 5], fill=(225, 130, 50, 255)), d.rectangle([x + 4, y + 6, x + 7, y + 10], fill=(40, 35, 35, 255))))
    if a == "tanuki":
        o.back("body", lambda d, x, y: d.rectangle([x + 1, y + 2, x + 6, y + 9], fill=(90, 70, 50, 255)))
    if a == "enaga":
        o.back("body", lambda d, x, y: (d.rectangle([x, y, x + 1, y + 11], fill=(40, 35, 35, 255)), d.rectangle([x + 6, y, x + 7, y + 11], fill=(40, 35, 35, 255)),
                                         d.rectangle([x + 2, y + 2, x + 5, y + 6], fill=(150, 110, 110, 255))))
    if a == "penguin":
        for p in ("rleg", "lleg"):
            o.fill(p, (240, 150, 40, 255), rows=(10, 12))
    if a == "chick":
        for p in ("rleg", "lleg"):
            o.fill(p, (240, 140, 40, 255), rows=(9, 12))


def hood_face(a, fur):
    im = Image.new("RGBA", (16, 16)); noise_fill(im, fur, 4, 31); d = ImageDraw.Draw(im)
    dark = (30, 25, 25, 255)
    if a == "panda":
        d.ellipse([2, 5, 6, 10], fill=dark); d.ellipse([9, 5, 13, 10], fill=dark)
    d.rectangle([3, 7, 4, 8], fill=dark if a not in ("panda",) else (250, 250, 250, 255)); d.rectangle([11, 7, 12, 8], fill=dark if a != "panda" else (250, 250, 250, 255))
    if a in ("penguin", "chick", "enaga"):
        d.polygon([(7, 9), (9, 9), (8, 11)], fill=(240, 150, 40, 255) if a != "enaga" else dark)
    else:
        d.rectangle([7, 9, 8, 10], fill=(235, 140, 150, 255) if a.startswith("cat") or a in ("rabbit", "pig", "axolotl") else dark)
    save(im, f"item/hoodface_{a}")
    return f"{NS}:item/hoodface_{a}"


for a, (ja, en, fur, belly, ear, tl, wool, extra) in KIGU.items():
    kid = f"kigurumi_{a}"
    fur_c, belly_c = fur + (255,), belly + (255,)
    # 服
    o = Outfit(hash(kid) & 1023)
    kigu_body(o, a, fur_c, belly_c)
    o.save(kid)
    # フード・しっぽ
    tf = solid(f"kfur_{a}", fur, 5, hash(a) & 255)
    tex = {"f": tf, "q": hood_face(a, fur), "i": solid(f"kinner_{a}", (240, 165, 175) if a != "axolotl" else (215, 80, 120), 4, 2),
           "d": solid("kdark", (35, 35, 40), 3, 3), "t": T_TIPW}
    m = {"textures": dict(tex, particle=tf), "elements": hood(ear), "render_type": "minecraft:cutout"}
    wj(f"{A}/models/cosmetic/{kid}_hood.json", m)
    has_tail = tl is not None
    if has_tail:
        els = enaga_tail() if tl == "enaga" else tail(tl, "f", "t" if a in ("fox", "wolf") else "f")
        wj(f"{A}/models/cosmetic/{kid}_tail.json", {"textures": dict(tex, particle=tf), "elements": els, "render_type": "minecraft:cutout"})
    # アイコン：動物の顔
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if ear in ("cat", "fox"):
        d.polygon([(2, 1), (5, 4), (2, 6)], fill=fur_c); d.polygon([(13, 1), (10, 4), (13, 6)], fill=fur_c)
    elif ear == "rabbit":
        d.rectangle([4, 0, 5, 5], fill=fur_c); d.rectangle([10, 0, 11, 5], fill=fur_c)
    elif ear in ("bear", "bear_black"):
        c = (35, 35, 40, 255) if ear == "bear_black" else fur_c
        d.ellipse([1, 2, 5, 6], fill=c); d.ellipse([10, 2, 14, 6], fill=c)
    elif ear == "dog":
        d.ellipse([0, 5, 4, 11], fill=shade(fur_c, 0.85)); d.ellipse([11, 5, 15, 11], fill=shade(fur_c, 0.85))
    d.ellipse([2, 3, 13, 14], fill=fur_c, outline=shade(fur_c, 0.6))
    d.ellipse([4, 6, 11, 13], fill=(240, 205, 175, 255))
    d.point([(6, 8), (9, 8)], fill=(30, 25, 25, 255)); d.point([(7, 10), (8, 10)], fill=(200, 90, 90, 255))
    save(im, f"item/{kid}")
    wj(f"{A}/models/item/{kid}.json", {"parent": "minecraft:item/generated", "textures": {"layer0": f"{NS}:item/{kid}"}})
    ITEMS.append({"id": kid, "slot": "cos_outfit", "kind": "kigurumi", "hides": ["head", "chest", "legs", "feet"], "tail": has_tail})
    LANG_JA[f"item.{NS}.{kid}"] = f"{ja}の着ぐるみ"
    LANG_EN[f"item.{NS}.{kid}"] = f"{en} Kigurumi"
    RECIPES.append((kid, 1, ["WXW", "WWW", "W W"], {"W": f"minecraft:{wool}_wool", "X": extra}))


# ============================================================ 出力
SLOTS = {"cos_head": ("見た目：頭", "Look: Head", 300), "cos_face": ("見た目：顔", "Look: Face", 301),
         "cos_outfit": ("見た目：服", "Look: Outfit", 302), "cos_tail": ("見た目：しっぽ", "Look: Tail", 303)}
# 背中（マント・翼）：tools/back.py
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "back.py"), encoding="utf-8").read())
for sid, (ja, en, order) in SLOTS.items():
    wj(f"{D}/curios/slots/{sid}.json", {"size": 1, "order": order, "add_cosmetic": False, "use_native_gui": True, "render_toggle": True})
    wj(f"{RES}/data/curios/tags/item/{sid}.json", {"replace": False, "values": [f"{NS}:{i['id']}" for i in ITEMS if i["slot"] == sid]})
    LANG_JA[f"curios.identifier.{sid}"] = ja
    LANG_EN[f"curios.identifier.{sid}"] = en
wj(f"{D}/curios/entities/player.json", {"entities": ["minecraft:player"], "slots": list(SLOTS)})

seen = {}
for rid, cnt, pat, keys in RECIPES:
    sig = json.dumps(["".join(keys.get(ch, " ") + "," for ch in row) for row in pat])
    assert sig not in seen, f"レシピがかぶっています: {rid} と {seen[sig]}"
    seen[sig] = rid
    wj(f"{D}/recipe/{rid}.json", {"type": "minecraft:crafting_shaped", "category": "misc", "pattern": pat,
                                  "key": {k: {"item": v} for k, v in keys.items()}, "result": {"id": f"{NS}:{rid}", "count": cnt}})

LANG_JA.update({"itemGroup.jsn_cosmetics": "jsnコスプレ", "tooltip.jsn_cosmetics.slot": "つける場所：%s", "tooltip.jsn_cosmetics.look": "見た目だけ（防御力は変わりません）",
                "tooltip.jsn_cosmetics.hides": "つけているあいだ、%s の見た目をかくします"})
LANG_EN.update({"itemGroup.jsn_cosmetics": "jsn Cosmetics", "tooltip.jsn_cosmetics.slot": "Slot: %s", "tooltip.jsn_cosmetics.look": "Looks only (no armor)",
                "tooltip.jsn_cosmetics.hides": "Hides your %s while worn"})
wj(f"{A}/lang/ja_jp.json", LANG_JA)
wj(f"{A}/lang/en_us.json", LANG_EN)
wj(f"{RES}/jsn_cosmetics_specs.json", {"items": ITEMS})
print(f"衣装 {len(ITEMS)}（頭 {sum(i['slot'] == 'cos_head' for i in ITEMS)}・顔 {sum(i['slot'] == 'cos_face' for i in ITEMS)}・服 {sum(i['slot'] == 'cos_outfit' for i in ITEMS)}・しっぽ {sum(i['slot'] == 'cos_tail' for i in ITEMS)}・背中 {sum(i['slot'] == 'cos_back' for i in ITEMS)}）")
