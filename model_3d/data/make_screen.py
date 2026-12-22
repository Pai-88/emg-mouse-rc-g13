"""Laptop screen picture: a pointer and a target, purely decorative (no recorded data)."""
from PIL import Image, ImageDraw, ImageFont
import os, math
W, H = 1920, 1200
im = Image.new('RGB', (W, H)); px = im.load()
for y in range(H):
    for x in range(W):
        t = (x / W * .5 + y / H * .5); g = max(0, 1 - math.hypot(x - 1300, y - 350) / 1300)
        px[x, y] = (int(14 + 30 * t + 40 * g), int(30 + 40 * t + 90 * g), int(58 + 60 * t + 110 * g))
d = ImageDraw.Draw(im); f = lambda s: ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', s)
d.rounded_rectangle((360, 170, 1560, 1000), 22, fill=(246, 247, 249)); d.rounded_rectangle((360, 170, 1560, 230), 22, fill=(226, 229, 233)); d.rectangle((360, 205, 1560, 230), fill=(226, 229, 233))
for i, c in enumerate(((255, 95, 87), (254, 188, 46), (40, 200, 64))): d.ellipse((385 + i * 34, 190, 405 + i * 34, 210), fill=c)
cx, cy = 960, 615
for r, c in ((210, (214, 226, 240)), (140, (168, 196, 230)), (70, (52, 120, 210))): d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=c)
for s, x, y in (('UP', 960, 300), ('DOWN', 960, 930), ('LEFT', 520, 615), ('RIGHT', 1400, 615)): d.text((x, y), s, font=f(46), fill=(90, 100, 115), anchor='mm')
k = 3.4; pts = [(0, 0), (0, 17), (4, 13.2), (6.8, 19.6), (9.6, 18.4), (6.9, 12.2), (12.2, 12)]
d.polygon([(1035 + x * k, 560 + y * k) for x, y in pts], fill=(10, 10, 12)); d.line([(1035 + x * k, 560 + y * k) for x, y in pts + pts[:1]], fill=(255, 255, 255), width=5, joint='curve')
im.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'textures', 'screen.png'))
