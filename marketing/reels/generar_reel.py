import subprocess, math, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
import os
PUB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'public') + '/'
OUT = sys.argv[1]
NAVY = (31, 44, 98); NAVY2 = (14, 20, 52); GOLD = (232, 190, 92); GOLD2 = (246, 212, 98); WHITE = (255, 255, 255)
SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
F = lambda p, s: ImageFont.truetype(p, s)

def load(p, size):
    im = Image.open(PUB + p).convert('RGBA'); im.thumbnail((size, size), Image.LANCZOS); return im

logo = load('logo.png', 620)
icons = {k: load(v, 520) for k, v in {
    'fiambre': 'icon-fiambreria.jpg', 'market': 'icon-market.png',
    'navidad': 'img/cards/med-navidad.webp', 'golo': 'img/cards/med-golosinas.webp'}.items()}
# round-mask square icons
for k in ('fiambre', 'market'):
    im = icons[k]; m = Image.new('L', im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, im.size[0]-1, im.size[1]-1], 90, fill=255)
    im.putalpha(m)
for k in ('navidad', 'golo'):
    icons[k] = icons[k].resize((520, 520), Image.LANCZOS)

# background: vertical navy gradient with soft gold glow
bg = Image.new('RGB', (W, H))
d = ImageDraw.Draw(bg)
for y in range(H):
    t = y / H; d.line([(0, y), (W, y)], fill=tuple(int(NAVY[i]*(1-t)+NAVY2[i]*t) for i in range(3)))
glow = Image.new('L', (W, H), 0); ImageDraw.Draw(glow).ellipse([140, 420, 940, 1220], fill=90)
glow = glow.filter(ImageFilter.GaussianBlur(160))
bg = Image.composite(Image.new('RGB', (W, H), GOLD), bg, glow)

def ease(t): t = max(0, min(1, t)); return 1 - (1 - t) ** 3
def back(t):
    t = max(0, min(1, t)); c = 1.7; return 1 + (c+1)*(t-1)**3 + c*(t-1)**2

def text(fr, s, y, font, fill, alpha=1, dx=0):
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(layer)
    w = dl.textlength(s, font=font)
    dl.text(((W - w) / 2 + dx, y), s, font=font, fill=fill + (int(255 * alpha),))
    fr.alpha_composite(layer)
    return w

def paste(fr, im, cx, cy, scale=1, alpha=1):
    if scale <= 0.01 or alpha <= 0: return
    im2 = im.resize((max(1, int(im.width*scale)), max(1, int(im.height*scale))), Image.LANCZOS)
    if alpha < 1:
        a = im2.getchannel('A').point(lambda v: int(v*alpha)); im2.putalpha(a)
    fr.alpha_composite(im2, (int(cx - im2.width/2), int(cy - im2.height/2)))

def pill(fr, s, y, font, alpha=1, scale=1):
    dl = ImageDraw.Draw(fr); w = dl.textlength(s, font=font); h = font.size
    pw, ph = (w + 90) * scale, (h + 50) * scale
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d2 = ImageDraw.Draw(layer)
    d2.rounded_rectangle([W/2-pw/2, y, W/2+pw/2, y+ph], ph/2, fill=GOLD2 + (int(255*alpha),))
    if scale > 0.6:
        f2 = F(SANS, int(font.size*scale)); w2 = d2.textlength(s, font=f2)
        d2.text((W/2-w2/2, y + (ph - f2.size)/2 - 6*scale), s, font=f2, fill=NAVY + (int(255*alpha),))
    fr.alpha_composite(layer)

def badge(fr):  # sample marker so it is never posted by mistake
    text(fr, DATA.get('footer', ''), 1820, F(SANS, 34), (255, 255, 255), 0.6)

import json
DATA = json.load(open(sys.argv[2]))
def money(v): return '$' + f'{int(round(v)):,}'.replace(',', '.')
OFFERS = []
for o in DATA['offers']:
    ph = Image.open(o['photo']).convert('RGBA'); s = min(ph.size)
    ph = ph.crop(((ph.width-s)//2, (ph.height-s)//2, (ph.width+s)//2, (ph.height+s)//2)).resize((700, 700), Image.LANCZOS)
    m = Image.new('L', ph.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, 699, 699], 70, fill=255); ph.putalpha(m)
    fr_ = Image.new('RGBA', (724, 724), (0, 0, 0, 0)); ImageDraw.Draw(fr_).rounded_rectangle([0, 0, 723, 723], 82, fill=GOLD2 + (255,))
    fr_.alpha_composite(ph, (12, 12))
    key = 'p%d' % len(OFFERS); icons[key] = fr_
    pct = round(100 * (1 - o['promo'] / o['price']))
    OFFERS.append((key, o['label'], o['name'], o['unit'], money(o['price']), money(o['promo']), pct))

scenes = [('intro', 2.6)] + [('offer', 3.0, o) for o in OFFERS] + [('navidad', 3.0), ('outro', 3.0)]
total = sum(s[1] for s in scenes)

def render(scene, t, dur):
    fr = bg.copy().convert('RGBA'); kind = scene[0]
    fade_out = 1 - ease((t - (dur - 0.25)) / 0.25)
    if kind == 'intro':
        paste(fr, logo, W/2, 780, back(t/0.8), 1)
        text(fr, DATA.get('title', 'OFERTAS'), 1220 + 60*(1-ease((t-0.5)/0.5)), F(SERIF, 130), GOLD2, ease((t-0.5)/0.5))
        text(fr, DATA.get('subtitle', 'DE LA SEMANA'), 1370 + 60*(1-ease((t-0.75)/0.5)), F(SANS, 78), WHITE, ease((t-0.75)/0.5))
    elif kind == 'offer':
        ic, cat, name, unit, old, new, pct = scene[2]
        slide = (1 - ease(t/0.5)) * W
        text(fr, cat, 150, F(SANS, 56), GOLD2, ease(t/0.4), dx=slide*0.3)
        paste(fr, icons[ic], W/2 + slide, 660, 0.86 + 0.03*t)
        bs = back((t-0.5)/0.4)
        if bs > 0:
            b = Image.new('RGBA', (230, 230), (0, 0, 0, 0)); db = ImageDraw.Draw(b)
            db.ellipse([0, 0, 229, 229], fill=(214, 48, 49, 255)); f = F(SANS, 64); tx = f'-{pct}%'
            db.text((115 - db.textlength(tx, font=f)/2, 78), tx, font=f, fill=WHITE)
            paste(fr, b.rotate(-12, resample=Image.BICUBIC), W/2 + 300 + slide, 360, bs)
        text(fr, name, 1030, F(SANS, 76), WHITE, ease((t-0.3)/0.4), dx=-slide*0.5)
        text(fr, unit, 1130, F(SANS, 52), (200, 206, 230), ease((t-0.4)/0.4))
        a = ease((t-0.6)/0.4)
        w = text(fr, 'Antes ' + old, 1250, F(SANS, 58), (180, 186, 210), a)
        if a > 0:
            dl = ImageDraw.Draw(fr); x0 = (W-w)/2; prog = ease((t-0.9)/0.35)
            dl.line([(x0, 1290), (x0 + w*prog, 1290)], fill=(240, 90, 90), width=7)
        s = back((t-1.1)/0.5)
        pill(fr, 'AHORA ' + new, 1380, F(SANS, 110), min(1, max(0, (t-1.1)/0.2)), s if s > 0 else 0)
    elif kind == 'navidad':
        paste(fr, icons['navidad'], W/2, 700, back(t/0.7) * (1 + 0.03*math.sin(t*4)))
        text(fr, '¿Ya encargaste tu', 1080, F(SANS, 70), WHITE, ease((t-0.3)/0.4))
        text(fr, 'CAJA NAVIDEÑA?', 1180, F(SERIF, 104), GOLD2, ease((t-0.5)/0.4))
        text(fr, 'Hacé tu pedido', 1350, F(SANS, 54), (200, 206, 230), ease((t-0.8)/0.4))
    elif kind == 'outro':
        paste(fr, logo, W/2, 700, 0.85 * back(t/0.7))
        pill(fr, 'Pedí por WhatsApp', 1130, F(SANS, 70), ease((t-0.4)/0.3), max(0, back((t-0.4)/0.5)))
        text(fr, 'Te esperamos', 1320, F(SERIF, 80), WHITE, ease((t-0.8)/0.4))
        fade_out = 1
    badge(fr)
    if fade_out < 1:
        fr = Image.blend(bg.convert('RGBA'), fr, max(0, fade_out))
    return fr.convert('RGB')

p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
    '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
    '-f', 'lavfi', '-i', f'anullsrc=r=44100:cl=stereo', '-t', str(total),
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p',
    '-c:a', 'aac', '-shortest', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
for sc in scenes:
    dur = sc[1]; n = int(dur * FPS)
    for i in range(n):
        p.stdin.write(render(sc, i / FPS, dur).tobytes())
p.stdin.close(); p.wait()
print('ok', total)
