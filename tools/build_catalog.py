"""衣装カタログ（HTML 1枚）：python3 tools/build_catalog.py <絵のフォルダ> <出力.html>"""
import base64, io, json, os, sys
from PIL import Image
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
IMG, OUT = sys.argv[1], sys.argv[2]
items = json.load(open(f"{ROOT}/src/main/resources/jsn_cosmetics_specs.json", encoding="utf-8"))["items"]
ja = json.load(open(f"{ROOT}/src/main/resources/assets/jsn_cosmetics/lang/ja_jp.json", encoding="utf-8"))
img = {}
for it in items:
    buf = io.BytesIO(); Image.open(f"{IMG}/{it['id']}.png").save(buf, "WEBP", lossless=True)
    img[it["id"]] = "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()
WA = ("yukata", "furisode", "jinbei", "happi", "miko", "ninja")
data = {"img": img, "kigu": [], "ears": [], "tail": [], "hat": [], "face": [], "wa": [], "west": []}
for it in items:
    i = it["id"]
    g = "kigu" if it["kind"] == "kigurumi" else ("ears" if "mimi" in i else "hat") if it["slot"] == "cos_head" else {"cos_tail": "tail", "cos_face": "face"}.get(it["slot"]) or ("wa" if i.startswith(WA) else "west")
    tags = []
    if "chest" in it["hides"] and "legs" not in it["hides"]:
        tags.append("上だけ")
    data[g].append({"id": i, "name": ja[f"item.jsn_cosmetics.{i}"], "tags": tags})
html = open(f"{ROOT}/tools/catalog_template.html", encoding="utf-8").read().replace("__TOTAL__", str(len(items))).replace("__DATA__", json.dumps(data, ensure_ascii=False))
open(OUT, "w", encoding="utf-8").write(html)
print(OUT, len(html) // 1024, "KB")
