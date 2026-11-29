"""Reel vertical con grillas de productos (hasta 6 por pantalla), agrupados por categoría.

Uso: python3 generar_reel_grilla.py salida.mp4 datos.json
datos.json: {"title", "subtitle", "footer", "groups": [{"group", "items": [{"short": "Línea 1|Línea 2",
             "price", "promo" (o null), "photo"}]}]}
"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
PUB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'public') + '/'
OUT, DATA = sys.argv[1], json.load(open(sys.argv[2]))
NAVY = (31, 44, 98); NAVY2 = (14, 20, 52); GOLD2 = (246, 212, 98); WHITE = (255, 255, 255); SOFT = (200, 206, 230)
SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
_fc = {}
def F(p, s):
    if (p, s) not in _fc: _fc[(p, s)] = ImageFont.truetype(p, s)
    return _fc[(p, s)]
def money(v): return '$' + f'{int(round(v)):,}'.replace(',', '.')
def ease(t): t = max(0, min(1, t)); return 1 - (1 - t) ** 3
def back(t):
    t = max(0, min(1, t)); c = 1.7; return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2

logo = Image.open(PUB + 'logo.png').convert('RGBA'); logo.thumbnail((620, 620), Image.LANCZOS)

bg = Image.new('RGB', (W, H)); d = ImageDraw.Draw(bg)
for y in range(H):
    t = y / H; d.line([(0, y), (W, y)], fill=tuple(int(NAVY[i] * (1 - t) + NAVY2[i] * t) for i in range(3)))
glow = Image.new('L', (W, H), 0); ImageDraw.Draw(glow).ellipse([140, 420, 940, 1220], fill=80)
bg = Image.composite(Image.new('RGB', (W, H), (232, 190, 92)), bg, glow.filter(ImageFilter.GaussianBlur(160))).convert('RGBA')

CW, CH, PH = 470, 490, 320  # card width/height, photo height

def make_card(it):
    c = Image.new('RGBA', (CW, CH), (0, 0, 0, 0)); dc = ImageDraw.Draw(c)
    dc.rounded_rectangle([0, 0, CW - 1, CH - 1], 36, fill=(255, 255, 255, 22), outline=GOLD2 + (200,), width=3)
    ph = Image.open(it['photo']).convert('RGB')
    r = max(CW / ph.width, PH / ph.height); ph = ph.resize((int(ph.width * r) + 1, int(ph.height * r) + 1), Image.LANCZOS)
    ph = ph.crop(((ph.width - CW) // 2, (ph.height - PH) // 2, (ph.width - CW) // 2 + CW, (ph.height - PH) // 2 + PH))
    m = Image.new('L', (CW, PH), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, CW - 1, PH + 40], 36, fill=255)
    c.paste(ph, (0, 0), m)
    l1, l2 = (it['short'].split('|') + [''])[:2]
    for txt, y, f, col in ((l1, PH + 14, F(SANS, 34), WHITE), (l2, PH + 56, F(SANS, 28), SOFT)):
        while dc.textlength(txt, font=f) > CW - 30: f = F(SANS, f.size - 1)
        dc.text(((CW - dc.textlength(txt, font=f)) / 2, y), txt, font=f, fill=col)
    price = money(it['promo'] if it.get('promo') else it['price'])
    f = F(SANS, 46); pw = dc.textlength(price, font=f) + 60
    dc.rounded_rectangle([(CW - pw) / 2, PH + 102, (CW + pw) / 2, PH + 160], 29, fill=GOLD2)
    dc.text(((CW - pw) / 2 + 30, PH + 106), price, font=f, fill=NAVY)
    return c

def text(fr, s, y, font, fill, alpha=1):
    if alpha <= 0: return
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(layer)
    dl.text(((W - dl.textlength(s, font=font)) / 2, y), s, font=font, fill=fill + (int(255 * min(1, alpha)),))
    fr.alpha_composite(layer)

def paste(fr, im, cx, cy, scale=1, alpha=1):
    if scale <= 0.01 or alpha <= 0: return
    im2 = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS) if scale != 1 else im.copy()
    if alpha < 1: im2.putalpha(im2.getchannel('A').point(lambda v: int(v * alpha)))
    fr.alpha_composite(im2, (int(cx - im2.width / 2), int(cy - im2.height / 2)))

def pill(fr, s, y, font, alpha, scale):
    if scale <= 0.05 or alpha <= 0: return
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(layer)
    f2 = F(SANS, max(8, int(font.size * scale))); w = dl.textlength(s, font=f2); h = f2.size
    pw, ph = w + 90 * scale, h + 50 * scale
    dl.rounded_rectangle([W / 2 - pw / 2, y, W / 2 + pw / 2, y + ph], ph / 2, fill=GOLD2 + (int(255 * alpha),))
    dl.text((W / 2 - w / 2, y + (ph - h) / 2 - 6 * scale), s, font=f2, fill=NAVY + (int(255 * alpha),))
    fr.alpha_composite(layer)

# build pages of up to 6
pages = []
for g in DATA['groups']:
    items = g['items']
    for i in range(0, len(items), 6):
        chunk = items[i:i + 6]; n = (len(items) + 5) // 6
        title = g['group'] + (f'  {i // 6 + 1}/{n}' if n > 1 else '')
        pages.append((title, [make_card(it) for it in chunk]))
total_items = sum(len(g['items']) for g in DATA['groups'])

def slots(n):
    rows = (n + 1) // 2; top = 300 if rows == 3 else (420 if rows == 2 else 640)
    out = []
    for k in range(n):
        r, col = divmod(k, 2)
        x = 60 + col * 490 if not (k == n - 1 and n % 2) else (W - CW) // 2
        out.append((x, top + r * 510))
    return out

def render(kind, t, dur, page=None):
    fr = bg.copy()
    if kind == 'intro':
        paste(fr, logo, W / 2, 720, back(t / 0.8))
        text(fr, DATA.get('title', ''), 1150 + 60 * (1 - ease((t - 0.5) / 0.5)), F(SERIF, 130), GOLD2, ease((t - 0.5) / 0.5))
        text(fr, DATA.get('subtitle', ''), 1310, F(SANS, 64), WHITE, ease((t - 0.8) / 0.5))
        pill(fr, f'{total_items} productos', 1440, F(SANS, 60), ease((t - 1.1) / 0.3), back((t - 1.1) / 0.5))
    elif kind == 'page':
        title, cards = page
        text(fr, title, 170, F(SANS, 64), GOLD2, ease(t / 0.35))
        for k, ((x, y), c) in enumerate(zip(slots(len(cards)), cards)):
            tt = t - 0.15 - 0.12 * k; a = ease(tt / 0.4)
            if a > 0:
                fr.alpha_composite(c if a >= 1 else Image.blend(Image.new('RGBA', c.size, (0, 0, 0, 0)), c, a),
                                   (int(x), int(y + 80 * (1 - a))))
    elif kind == 'outro':
        paste(fr, logo, W / 2, 700, 0.85 * back(t / 0.7))
        pill(fr, 'Pedí por WhatsApp', 1130, F(SANS, 70), ease((t - 0.4) / 0.3), back((t - 0.4) / 0.5))
        text(fr, 'Te esperamos', 1320, F(SERIF, 80), WHITE, ease((t - 0.8) / 0.4))
    text(fr, DATA.get('footer', ''), 1850, F(SANS, 30), WHITE, 0.6)
    fo = 1 - ease((t - (dur - 0.25)) / 0.25) if kind != 'outro' else 1
    if fo < 1: fr = Image.blend(bg, fr, max(0, fo))
    return fr.convert('RGB')

scenes = [('intro', 2.6, None)] + [('page', 3.4 if len(p[1]) > 3 else 2.8, p) for p in pages] + [('outro', 3.0, None)]
total = sum(s[1] for s in scenes)
p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
    '-r', str(FPS), '-i', '-', '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo', '-t', str(total),
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest',
    '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
for kind, dur, page in scenes:
    for i in range(int(dur * FPS)):
        p.stdin.write(render(kind, i / FPS, dur, page).tobytes())
p.stdin.close(); p.wait()
print('ok', round(total, 1), 's', len(pages), 'pantallas')
