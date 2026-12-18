"""HalfTheMan-style thumbnail for a case: blurred set, a shocked villain with the loot, a smug detective holding the clue in an
EVIDENCE bag, a 2-word white/red headline and a money tag. Makes a 1280x720 (YouTube) image."""
import math
import numpy as np
from PIL import Image, ImageFilter
import cairocffi as cairo
from base import font, tw, text, rrect, YEL, RED, WHITE
from toon import OUT, diamond, person
import objects as O

def to_pil(surf):
    w, h = surf.get_width(), surf.get_height()
    a = np.frombuffer(surf.get_data(), np.uint8).reshape(h, surf.get_stride() // 4, 4)[:, :w].copy()
    return Image.fromarray(a[..., [2, 1, 0, 3]], 'RGBA')

def background(setting, W, H):
    sc = 1080 / W
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    c.save(); c.scale(W / 1080, W / 1080); c.translate(0, -(1920 - H / (W / 1080)) * 0.45)
    O.backdrop(c, setting, 1080, 1920, 0.5); c.restore()
    gl = cairo.RadialGradient(W * 0.92, 0, 10, W * 0.92, 0, W * 0.6); gl.add_color_stop_rgba(0, 1, 0.15, 0.1, 0.5); gl.add_color_stop_rgba(1, 1, 0.15, 0.1, 0); c.set_source(gl); c.paint()
    gl = cairo.RadialGradient(W * 0.5, H * 0.35, 20, W * 0.5, H * 0.45, W * 0.55); gl.add_color_stop_rgba(0, 0.7, 0.9, 1, 0.2); gl.add_color_stop_rgba(1, 0, 0, 0, 0); c.set_source(gl); c.paint()
    im = to_pil(s).filter(ImageFilter.GaussianBlur(5))
    yy, xx = np.mgrid[0:H, 0:W]; d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
    dark = np.clip((d - 0.55) * 1.4, 0, 0.75) + 0.2
    arr = np.array(im).astype(np.float32); arr[..., :3] *= (1 - np.clip(dark, 0, 0.85)[..., None])
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), 'RGBA')

def make(ep, path, W=1280, H=720):
    villain = ep.get('villain', 'thief') if ep.get('villain') in ('thief', 'suit') else 'thief'
    clue = ep.get('clue') if ep.get('clue') in O.CLUES else 'fingerprint'
    loot = ep.get('loot') if ep.get('loot') in O.LOOT else 'cash'
    bg = background(ep.get('setting', 'vault'), W, H)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    hands, head = person(c, 250, 800, 1.3, villain, 'shock', (0.9, -0.3), arms=(0.35, -0.3), prop='sack', prop_s=1.2, t=0.5, sweat_on=True)
    hx, hy = hands[1]
    if loot in ('diamonds', 'jewels'):
        for k in range(4): diamond(c, hx - 40 + k * 32, hy + 22 - (k % 2) * 12, 0.36, glow=False)
    else: O.draw(c, loot, hx, hy + 10, 0.4)
    hands, _ = person(c, 1040, 810, 1.25, 'detective', 'smirk', (-1, -0.3), arms=(0.2, 2.05), flip=True, t=0.3)
    bx, by = hands[1][0] - 150 * 1.25, hands[1][1] - 60 * 1.25; bs = 1.19
    g = cairo.RadialGradient(bx, by, 10, bx, by, 300); g.add_color_stop_rgba(0, 1, 0.92, 0.5, 0.7); g.add_color_stop_rgba(1, 1, 0.92, 0.5, 0); c.set_source(g); c.arc(bx, by, 300, 0, 2 * math.pi); c.fill()
    O.evidence_bag(c, bx, by, bs, clue)
    act = to_pil(s)
    a = np.array(act.split()[3]).astype(np.float32)
    sh = Image.fromarray((a * 0.8).astype(np.uint8)).filter(ImageFilter.GaussianBlur(18)); shadow = Image.new('RGBA', (W, H), (0, 0, 0, 255)); shadow.putalpha(sh)
    bg.alpha_composite(shadow, (14, 18))
    edge = act.split()[3].filter(ImageFilter.GaussianBlur(4)); rim = Image.new('RGBA', (W, H), (150, 230, 255, 255)); rim.putalpha(edge.point(lambda v: int(min(255, v * 0.55))))
    bg.alpha_composite(rim, (-5, -4)); bg.alpha_composite(act)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    c.save(); c.translate(bx, by + 30 * bs); c.scale(200 * bs, 105 * bs); c.new_path(); c.arc(0, 0, 1, -2.0, -2.0 + 2.1 * math.pi); c.restore()
    c.set_source_rgb(*RED); c.set_line_width(14 * bs); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    words = (ep.get('thumb_words') or ['ONE', 'CLUE.'])[:2]; size = 170
    font(c, 'Anton', size); size = min(size, 170 * 430 / max(tw(c, w_) for w_ in words))
    for s_, col, dy in ((words[0], WHITE, 0), (words[1], RED, size * 0.95)):
        font(c, 'Anton', size); c.new_path(); c.move_to(40, 165 + dy); c.text_path(s_)
        c.set_source_rgb(0, 0, 0); c.set_line_width(size * 0.15); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve(); c.set_source_rgb(*col); c.fill()
    money = str(ep.get('money') or ep.get('amount') or '').upper()[:14]
    if money:
        font(c, 'Anton', 54); w = tw(c, money) + 50; mx, my = 1240 - w, 630
        c.new_path(); rrect(c, mx, my, w, 74, 12); c.set_source_rgba(0.05, 0.05, 0.07, 0.92); c.fill_preserve(); c.set_source_rgb(*YEL); c.set_line_width(4); c.stroke()
        text(c, money, mx + w / 2, my + 57, 54, YEL, 'Anton')
    bg.alpha_composite(to_pil(s)); bg.convert('RGB').save(path, quality=92)
    return path
