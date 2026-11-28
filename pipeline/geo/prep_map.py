"""Build the globe texture (dark Blue Marble + borders) and a country-id raster, equirectangular 8192x4096."""
import json, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
Image.MAX_IMAGE_PIXELS = None
import os
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
W, H = 8192, 4096

tex = Image.open(f"{A}/earth-blue-marble.jpg").convert("RGB").resize((W, H), Image.BICUBIC)
tex = ImageEnhance.Color(tex).enhance(0.55)
tex = ImageEnhance.Brightness(tex).enhance(0.62)
tex = ImageEnhance.Contrast(tex).enhance(1.15)

gj = json.load(open(f"{A}/ne_50m_admin_0_countries.geojson"))
ids = Image.new("L", (W, H), 0)
di = ImageDraw.Draw(ids)
borders = Image.new("L", (W, H), 0)
db = ImageDraw.Draw(borders)
codes = ["-"]

def px(lon, lat):
    return ((lon + 180) / 360 * W, (90 - lat) / 180 * H)

for f in gj["features"]:
    code = f["properties"].get("ADM0_A3") or f["properties"].get("ISO_A3")
    codes.append(code)
    k = len(codes) - 1
    g = f["geometry"]
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    for poly in polys:
        for ri, ring in enumerate(poly):
            pts = [px(lo, la) for lo, la in ring]
            if ri == 0: di.polygon(pts, fill=k)
            db.line(pts + [pts[0]], fill=255, width=3)

borders = borders.filter(ImageFilter.GaussianBlur(0.8))
b = np.asarray(borders, np.float32)[..., None] / 255 * 0.55
t = np.asarray(tex, np.float32)
t = t * (1 - b) + np.array([215, 225, 240], np.float32) * b
np.save(f"{A}/tex.npy", t.astype(np.uint8))
np.save(f"{A}/ids.npy", np.asarray(ids, np.uint8))
json.dump(codes, open(f"{A}/codes.json", "w"))
print("countries", len(codes) - 1)
