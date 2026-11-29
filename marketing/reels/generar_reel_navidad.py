"""Reel vertical de Cajas Navideñas: una pantalla por caja (con su flyer), una grilla de productos
sueltos y cierre. Fondo con destellos dorados animados.

Uso: python3 generar_reel_navidad.py salida.mp4 datos.json
datos.json: {"cajas": [{"flyer", "nombre", "productos"}],
             "sueltos": [{"photo", "short": "Línea 1|Línea 2", "price"}], "footer"}
"""
import json, math, os, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
PUB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'public') + '/'
OUT, DATA = sys.argv[1], json.load(open(sys.argv[2]))
NAVY = (24, 34, 82); NAVY2 = (10, 14, 40); GOLD2 = (246, 212, 98); WHITE = (255, 255, 255); SOFT = (200, 206, 230)
RED = (178, 34, 40)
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

logo = Image.open(PUB + 'logo.png').convert('RGBA'); logo.thumbnail((560, 560), Image.LANCZOS)
gift = Image.open(PUB + 'img/cards/med-navidad.webp').convert('RGBA').resize((300, 300), Image.LANCZOS)

bg = Image.new('RGB', (W, H)); d = ImageDraw.Draw(bg)
for y in range(H):
    t = y / H; d.line([(0, y), (W, y)], fill=tuple(int(NAVY[i] * (1 - t) + NAVY2[i] * t) for i in range(3)))
glow = Image.new('L', (W, H), 0); ImageDraw.Draw(glow).ellipse([100, 1300, 980, 2200], fill=110)
bg = Image.composite(Image.new('RGB', (W, H), (232, 170, 70)), bg, glow.filter(ImageFilter.GaussianBlur(200))).convert('RGBA')

random.seed(7)
SPARKS = [(random.uniform(0, W), random.uniform(0, H), random.uniform(3, 9), random.uniform(20, 70), random.uniform(0, 6.28))
          for _ in range(70)]

def sparkles(t):
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(layer)
    for x, y, r, v, ph in SPARKS:
        yy = (y + v * t) % H; a = int(120 + 110 * math.sin(t * 3 + ph))
        dl.ellipse([x - r, yy - r, x + r, yy + r], fill=(255, 220, 140, max(0, a)))
    return layer.filter(ImageFilter.GaussianBlur(2))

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

def pill(fr, s, y, font, alpha, scale, fill=GOLD2, ink=NAVY):
    if scale <= 0.05 or alpha <= 0: return
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(layer)
    f2 = F(SANS, max(8, int(font.size * scale))); w = dl.textlength(s, font=f2); h = f2.size
    pw, ph = w + 90 * scale, h + 50 * scale
    dl.rounded_rectangle([W / 2 - pw / 2, y, W / 2 + pw / 2, y + ph], ph / 2, fill=fill + (int(255 * alpha),))
    dl.text((W / 2 - w / 2, y + (ph - h) / 2 - 6 * scale), s, font=f2, fill=ink + (int(255 * alpha),))
    fr.alpha_composite(layer)

def framed(path, size):
    im = Image.open(path).convert('RGB').resize((size, size), Image.LANCZOS)
    m = Image.new('L', (size, size), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, size - 1, size - 1], 40, fill=255)
    out = Image.new('RGBA', (size + 16, size + 16), (0, 0, 0, 0))
    ImageDraw.Draw(out).rounded_rectangle([0, 0, size + 15, size + 15], 48, fill=GOLD2 + (255,))
    out.paste(im, (8, 8), m); return out

CAJAS = [dict(c, img=framed(c['flyer'], 940)) for c in DATA['cajas']]

CW, CH, PH = 470, 490, 320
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
    price = money(it['price']); f = F(SANS, 46); pw = dc.textlength(price, font=f) + 60
    dc.rounded_rectangle([(CW - pw) / 2, PH + 102, (CW + pw) / 2, PH + 160], 29, fill=GOLD2)
    dc.text(((CW - pw) / 2 + 30, PH + 106), price, font=f, fill=NAVY)
    return c
CARDS = [make_card(it) for it in DATA['sueltos'][:6]]

def render(kind, t, dur, arg, gt):
    fr = bg.copy(); fr.alpha_composite(sparkles(gt))
    if kind == 'intro':
        paste(fr, logo, W / 2, 560, back(t / 0.8))
        text(fr, 'CAJAS', 930 + 60 * (1 - ease((t - 0.5) / 0.5)), F(SERIF, 150), GOLD2, ease((t - 0.5) / 0.5))
        text(fr, 'NAVIDEÑAS', 1100 + 60 * (1 - ease((t - 0.7) / 0.5)), F(SERIF, 130), GOLD2, ease((t - 0.7) / 0.5))
        text(fr, f'{len(CAJAS)} opciones para regalar', 1300, F(SANS, 58), WHITE, ease((t - 1.0) / 0.5))
        paste(fr, gift, W / 2, 1580, back((t - 1.2) / 0.6) * (1 + 0.03 * math.sin(t * 4)))
    elif kind == 'caja':
        i, c = arg
        text(fr, f'OPCIÓN {i + 1} DE {len(CAJAS)}', 170, F(SANS, 54), GOLD2, ease(t / 0.35))
        a = ease(t / 0.5)
        paste(fr, c['img'], W / 2 + (1 - a) * 300, 860, (0.96 + 0.04 * t / dur) * (0.85 + 0.15 * a), a)
        pill(fr, f"{c['productos']} productos", 1420, F(SANS, 60), ease((t - 0.6) / 0.3), back((t - 0.6) / 0.5),
             fill=RED, ink=WHITE)
    elif kind == 'sueltos':
        text(fr, 'Y TODO PARA TU MESA', 170, F(SANS, 62), GOLD2, ease(t / 0.35))
        for k, c in enumerate(CARDS):
            r, col = divmod(k, 2); x, y = 60 + col * 490, 300 + r * 510
            a = ease((t - 0.15 - 0.12 * k) / 0.4)
            if a > 0:
                fr.alpha_composite(c if a >= 1 else Image.blend(Image.new('RGBA', c.size, (0, 0, 0, 0)), c, a),
                                   (x, int(y + 80 * (1 - a))))
    elif kind == 'outro':
        paste(fr, logo, W / 2, 640, 0.9 * back(t / 0.7))
        text(fr, 'Encargá tu caja', 1030, F(SERIF, 96), WHITE, ease((t - 0.3) / 0.4))
        pill(fr, 'Pedí por WhatsApp', 1210, F(SANS, 70), ease((t - 0.6) / 0.3), back((t - 0.6) / 0.5))
        text(fr, '¡Felices Fiestas!', 1420, F(SERIF, 84), GOLD2, ease((t - 1.0) / 0.4))
    text(fr, DATA.get('footer', ''), 1850, F(SANS, 30), WHITE, 0.6)
    fo = 1 - ease((t - (dur - 0.25)) / 0.25) if kind != 'outro' else 1
    if fo < 1:
        base = bg.copy(); base.alpha_composite(sparkles(gt)); fr = Image.blend(base, fr, max(0, fo))
    return fr.convert('RGB')

scenes = [('intro', 3.0, None)] + [('caja', 3.8, (i, c)) for i, c in enumerate(CAJAS)]
if CARDS: scenes.append(('sueltos', 3.6, None))
scenes.append(('outro', 3.2, None))
total = sum(s[1] for s in scenes)
p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
    '-r', str(FPS), '-i', '-', '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo', '-t', str(total),
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest',
    '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
gt = 0
for kind, dur, arg in scenes:
    for i in range(int(dur * FPS)):
        p.stdin.write(render(kind, i / FPS, dur, arg, gt).tobytes()); gt += 1 / FPS
p.stdin.close(); p.wait()
print('ok', round(total, 1), 's')
