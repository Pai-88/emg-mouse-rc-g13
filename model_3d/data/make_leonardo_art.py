"""Draws the Leonardo board artwork (solder mask, copper, vias, silkscreen) as a texture. 60 px per mm."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import random, math, os
random.seed(7)
S = 60; W, H = 68.6, 53.4
MASK, TRACE, POUR = (4, 72, 64), (16, 104, 92), (8, 82, 73)
im = Image.new('RGB', (int(W * S), int(H * S)), MASK); d = ImageDraw.Draw(im)
P = lambda x, y: (x * S, (H - y) * S)
F = lambda mm, n='Arial Bold': ImageFont.truetype(f'/System/Library/Fonts/Supplemental/{n}.ttf', int(mm * S))
def line(pts, w, c=TRACE): d.line([P(*p) for p in pts], fill=c, width=int(w * S), joint='curve')
def disc(x, y, r, c): a, b = P(x, y); d.ellipse((a - r * S, b - r * S, a + r * S, b + r * S), fill=c)
def rect(x0, y0, x1, y1, c): a, b = P(x0, y1), P(x1, y0); d.rectangle((*a, *b), fill=c)
GOLD, HOLE, TIN, SILK = (196, 160, 84), (18, 20, 20), (196, 198, 198), (238, 240, 236)
for _ in range(26):                                              # copper pour islands
    x, y = random.uniform(2, 60), random.uniform(6, 44); rect(x, y, x + random.uniform(3, 9), y + random.uniform(2, 6), POUR)
mx, my = 43.5, 17.5                                              # ATmega32U4 centre
DIG = [18.8 + 2.54 * i for i in range(10)] + [45.72 + 2.54 * i for i in range(8)]
POW = [27.94 + 2.54 * i for i in range(8)]; ANA = [50.8 + 2.54 * i for i in range(6)]
def route(x0, y0, x1, y1):                                       # 45 degree autoroute look
    dx, dy = x1 - x0, y1 - y0; k = min(abs(dx), abs(dy)); m = random.uniform(.2, .8)
    sx, sy = math.copysign(1, dx), math.copysign(1, dy)
    if abs(dy) > abs(dx): a = (abs(dy) - k) * m; line([(x0, y0), (x0, y0 + sy * a), (x0 + sx * k, y0 + sy * (a + k)), (x1, y1)], .2)
    else: a = (abs(dx) - k) * m; line([(x0, y0), (x0 + sx * a, y0), (x0 + sx * (a + k), y0 + sy * k), (x1, y1)], .2)
for i, x in enumerate(DIG): route(mx - 4 + i * .5, my + 6.4, x, 50.2)
for i, x in enumerate(POW[2:] + ANA): route(mx - 4 + i * .65, my - 6.4, x, 3.4)
for i in range(11): route(mx - 6.4, my - 4 + i * .8, 15 + i * .55, 8 + i * 3.1)
for i in range(8): route(mx + 6.4, my - 3 + i * .8, 62.5 + (i % 2) * 2.5, 22 + (i // 2) * 2.54)
for _ in range(60):
    x, y = random.uniform(6, 62), random.uniform(6, 46); route(x, y, x + random.uniform(-9, 9), y + random.uniform(-7, 7))
for _ in range(150):
    x, y = random.uniform(4, 65), random.uniform(6, 47); disc(x, y, .33, GOLD); disc(x, y, .16, HOLE)
for x in DIG: disc(x, 50.8, .85, TIN)
for x in POW + ANA: disc(x, 2.54, .85, TIN)
for k in range(11):                                             # MCU footprint pads
    o = (k - 5) * .8
    for a in ((mx + o - .25, my + 5.2, mx + o + .25, my + 7.2), (mx + o - .25, my - 7.2, mx + o + .25, my - 5.2),
              (mx - 7.2, my + o - .25, mx - 5.2, my + o + .25), (mx + 5.2, my + o - .25, mx + 7.2, my + o + .25)): rect(*a, TIN)
im = im.filter(ImageFilter.GaussianBlur(1.0)); d = ImageDraw.Draw(im)
def text(s, x, y, mm, rot=0, col=SILK, anchor='mm', box=None, n='Arial Bold'):
    f = F(mm, n); l, t, r, b = f.getbbox(s); pad = int(.45 * S) if box else 4
    t2 = Image.new('RGBA', (r - l + 2 * pad, b - t + 2 * pad), (*box, 255) if box else (0, 0, 0, 0))
    ImageDraw.Draw(t2).text((pad - l, pad - t), s, font=f, fill=col)
    t2 = t2.rotate(rot, expand=True, resample=Image.BICUBIC); a, b2 = P(x, y)
    im.paste(t2, (int(a - t2.width / 2), int(b2 - t2.height / 2)), t2)
for s, x in zip(['SCL', 'SDA', 'AREF', 'GND', '~13', '12', '~11', '~10', '~9', '8'] + ['7', '~6', '~5', '4', '~3', '2', 'TX1>1', 'RX1<0'], DIG):
    if s == 'GND': text(s, x, 46.4, 1.25, 90, (10, 60, 58), box=SILK)
    else: text(s, x, 46.4 - (.6 if len(s) > 4 else 0), 1.35, 90)
for s, x in zip(['', 'IOREF', 'RESET', '3.3V', '5V', 'GND', 'GND', 'Vin'], POW):
    if s == 'GND': text(s, x, 6.9, 1.25, 90, (10, 60, 58), box=SILK)
    elif s: text(s, x, 7.1, 1.3, 90)
for i, x in enumerate(ANA): text(f'A{i}', x, 6.4, 1.4, 90)
text('POWER', 36, 10.3, 1.5, 0, (10, 60, 58), box=SILK); text('ANALOG IN', 57.4, 9.4, 1.5, 0, (10, 60, 58), box=SILK)
text('DIGITAL  (PWM ~)', 46, 42.6, 1.6, 0, (10, 60, 58), box=SILK)
cx, cy = 38.2, 36.6                                              # infinity-loop mark and names
for sx in (-1, 1):
    a, b = P(cx + sx * 2.45, cy); r = 2.5 * S; d.ellipse((a - r, b - r, a + r, b + r), outline=SILK, width=int(.85 * S))
d.line([P(cx - 3.3, cy), P(cx - 1.7, cy)], fill=SILK, width=int(.5 * S)); d.line([P(cx + 1.7, cy), P(cx + 3.3, cy)], fill=SILK, width=int(.5 * S)); d.line([P(cx + 2.5, cy - .8), P(cx + 2.5, cy + .8)], fill=SILK, width=int(.5 * S))
text('ARDUINO', cx, 31.6, 2.5); text('LEONARDO', 54, 36.6, 2.7, 0, (10, 60, 58), box=SILK)
text('ARDUINO.CC', 57.5, 13.2, 1.4); text('ICSP', 64.2, 33.2, 1.2); text('RESET', 6.5, 44.4, 1.2)
for s, x in (('ON', 14.5), ('RX', 14.5), ('TX', 14.5), ('L', 14.5)): pass
for s, y in (('L', 27.4), ('TX', 24.6), ('RX', 21.8), ('ON', 19)): text(s, 12.4, y, 1.15)
for x, y in ((14, 2.5), (15.3, 50.7), (66.1, 7.6), (66.1, 35.5)): disc(x, y, 2.3, GOLD if False else (28, 96, 92)); disc(x, y, 1.6, (150, 150, 146))
im.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'textures', 'leonardo_top.png'))
