import json, sys
import numpy as np
from PIL import Image, ImageDraw
Image.MAX_IMAGE_PIXELS = None
A = np.array(json.load(open('affine_cur.json'))['to_px'])
to_px = lambda lon, lat: (A[0][0] * lon + A[0][1] * lat + A[0][2], A[1][0] * lon + A[1][1] * lat + A[1][2])
full = Image.open('full.png').convert('RGB'); H = int(sys.argv[2]) if len(sys.argv) > 2 else 130
tiles = []
for a in sys.argv[3:]:
    name, lon, lat = a.split(';'); px, py = map(int, to_px(float(lon), float(lat)))
    x0, y0 = (px - H) // 50 * 50, (py - H) // 50 * 50
    c = full.crop((x0, y0, x0 + 2 * H, y0 + 2 * H)).resize((4 * H, 4 * H), Image.LANCZOS); dr = ImageDraw.Draw(c)
    for g in range(0, 2 * H + 1, 50):
        dr.line((2 * g, 0, 2 * g, 4 * H), fill=(0, 160, 255), width=1); dr.line((0, 2 * g, 4 * H, 2 * g), fill=(0, 160, 255), width=1)
        dr.text((2 * g + 2, 2), str(x0 + g), fill=(0, 90, 220)); dr.text((2, 2 * g + 2), str(y0 + g), fill=(0, 90, 220))
    qx, qy = 2 * (px - x0), 2 * (py - y0); dr.ellipse((qx - 6, qy - 6, qx + 6, qy + 6), outline=(230, 0, 0), width=2)
    dr.text((8, 4 * H - 16), name, fill=(200, 0, 0)); tiles.append(c)
sheet = Image.new('RGB', (len(tiles) * 4 * H, 4 * H), 'white')
for i, t in enumerate(tiles): sheet.paste(t, (i * 4 * H, 0))
sheet.save(sys.argv[1])
