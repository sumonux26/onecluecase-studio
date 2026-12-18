"""Flat cartoon objects for the case films: clues, loot, security, places. Each draws centred on (x, y), about 200 units wide at s=1."""
import math, random
import cairocffi as cairo
from base import rrect, text, font, tw, YEL, RED, WHITE
from toon import OUT, LW, fs, ell, diamond, sandwich, bitten_sandwich, star, sparkle

CLUES = ['sandwich', 'receipt', 'phone', 'fingerprint', 'cctv', 'laptop', 'letter', 'ticket', 'key', 'shoeprint', 'cup',
         'cigarette', 'glove', 'plate', 'card', 'passport', 'dna', 'email', 'bottle', 'map', 'photo', 'watch', 'hat', 'tape', 'coin', 'gum']
LOOT = ['diamonds', 'cash', 'gold', 'painting', 'jewels', 'crypto', 'data', 'watches']
SECURITY = ['camera', 'laser', 'lock', 'alarm', 'guard', 'dog', 'safe', 'sensor', 'fence', 'password']
SETTINGS = ['vault', 'museum', 'bank', 'office', 'house', 'street', 'airport', 'harbor', 'shop', 'online']

GREY = (0.72, 0.74, 0.78); DARK = (0.18, 0.19, 0.22); PAPER = (0.97, 0.95, 0.88); BROWN = (0.5, 0.32, 0.16)
GOLD = (1, 0.78, 0.2); GREEN = (0.25, 0.72, 0.35); BLUE = (0.25, 0.5, 0.9)

def _lines(c, x0, x1, y0, n, gap, col=(0.6, 0.6, 0.62), lw=6):
    c.set_source_rgb(*col); c.set_line_width(lw)
    for k in range(n): c.move_to(x0, y0 + k * gap); c.line_to(x1 - (k % 3) * 18, y0 + k * gap)
    c.stroke()

def draw(c, name, x, y, s=1.0, a=1.0, t=0.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    n = name
    if n == 'sandwich': bitten_sandwich(c, 0, 0, 0.9)
    elif n == 'receipt':
        c.new_path(); c.move_to(-60, -100)
        for k in range(7): c.line_to(-60 + k * 20, 100 + (10 if k % 2 else 0))
        c.line_to(60, -100); c.close_path(); fs(c, PAPER); _lines(c, -40, 40, -70, 6, 26); text(c, '$', 0, 85, 34, DARK, 'Anton')
    elif n == 'phone':
        c.new_path(); rrect(c, -55, -100, 110, 200, 20); fs(c, DARK)
        c.new_path(); rrect(c, -42, -80, 84, 150, 8); fs(c, (0.4, 0.75, 1), 5)
        c.set_source_rgb(1, 1, 1); c.arc(0, 85, 7, 0, 2 * math.pi); c.fill()
        c.new_path(); rrect(c, -30, -60, 60, 26, 8); fs(c, WHITE, 3)
    elif n == 'fingerprint':
        c.new_path(); ell(c, 0, 0, 80, 100); fs(c, PAPER)
        c.set_source_rgb(0.25, 0.3, 0.45); c.set_line_width(7)
        for k in range(6): c.new_path(); c.arc(0, 10, 12 + k * 13, math.pi * (1.1 - k * 0.02), math.pi * (2.1 + k * 0.03)); c.stroke()
    elif n in ('cctv', 'camera'):
        c.save(); c.rotate(0.25 * math.sin(t * 1.5))
        c.new_path(); rrect(c, -90, -40, 150, 70, 14); fs(c, (0.92, 0.92, 0.95))
        c.new_path(); c.arc(60, -5, 26, 0, 2 * math.pi); fs(c, DARK)
        c.set_source_rgb(1, 0.15, 0.1); c.arc(-60, -15, 8, 0, 2 * math.pi); c.fill(); c.restore()
        c.new_path(); c.rectangle(-30, 30, 22, 70); fs(c, GREY)
    elif n == 'laptop':
        c.new_path(); rrect(c, -100, -80, 200, 130, 10); fs(c, DARK)
        c.new_path(); rrect(c, -86, -68, 172, 104, 4); fs(c, (0.1, 0.35, 0.2), 4)
        c.set_source_rgb(0.3, 1, 0.5); font(c, 'Courier Prime', 22, True)
        for k in range(4): c.move_to(-76, -44 + k * 24); c.show_text(['> login', '> ****', '> GRANTED', '>_'][k])
        c.new_path(); c.move_to(-120, 50); c.line_to(120, 50); c.line_to(100, 80); c.line_to(-100, 80); c.close_path(); fs(c, GREY)
    elif n in ('letter', 'email'):
        c.new_path(); rrect(c, -100, -65, 200, 130, 8); fs(c, PAPER if n == 'letter' else (0.85, 0.92, 1))
        c.set_source_rgb(*OUT); c.set_line_width(6); c.move_to(-100, -60); c.line_to(0, 10); c.line_to(100, -60); c.stroke()
        if n == 'email': c.new_path(); c.arc(80, -55, 24, 0, 2 * math.pi); fs(c, RED, 5); text(c, '@', 80, -44, 30, WHITE, 'Anton')
    elif n == 'ticket':
        c.new_path(); rrect(c, -110, -50, 220, 100, 12); fs(c, (1, 0.85, 0.4))
        c.set_source_rgb(*OUT); c.set_dash([10, 8]); c.set_line_width(5); c.move_to(50, -50); c.line_to(50, 50); c.stroke(); c.set_dash([])
        text(c, 'TICKET', -30, 14, 34, DARK, 'Anton')
    elif n == 'key':
        c.new_path(); c.arc(-60, 0, 40, 0, 2 * math.pi); fs(c, GOLD); c.new_path(); c.arc(-60, 0, 14, 0, 2 * math.pi); fs(c, (0.15, 0.15, 0.2), 4)
        c.new_path(); c.rectangle(-22, -12, 130, 24); fs(c, GOLD)
        for k in range(2): c.new_path(); c.rectangle(60 + k * 26, 12, 16, 26); fs(c, GOLD, 5)
    elif n == 'shoeprint':
        c.set_source_rgba(0.35, 0.24, 0.15, 0.9)
        for k in range(2):
            c.save(); c.translate(-40 + k * 80, 20 - k * 60); c.rotate(0.15)
            ell(c, 0, -30, 34, 50); c.fill(); ell(c, 0, 45, 26, 28); c.fill(); c.restore()
    elif n == 'cup':
        c.new_path(); c.move_to(-60, -70); c.line_to(60, -70); c.line_to(45, 90); c.line_to(-45, 90); c.close_path(); fs(c, WHITE)
        c.new_path(); c.rectangle(-58, -20, 116, 50); fs(c, BROWN, 5)
        c.new_path(); rrect(c, -68, -95, 136, 28, 8); fs(c, DARK)
    elif n == 'cigarette':
        c.save(); c.rotate(-0.3); c.new_path(); rrect(c, -110, -16, 220, 32, 8); fs(c, WHITE)
        c.new_path(); rrect(c, 50, -16, 60, 32, 6); fs(c, (0.85, 0.55, 0.25)); c.set_source_rgb(1, 0.4, 0.1); c.arc(-110, 0, 14, 0, 2 * math.pi); c.fill(); c.restore()
        c.set_source_rgba(0.8, 0.8, 0.85, 0.6); c.set_line_width(8); c.move_to(-110, 30); c.curve_to(-140, -20, -90, -60, -120, -110); c.stroke()
    elif n == 'glove':
        c.new_path(); rrect(c, -55, -20, 110, 120, 30); fs(c, (0.9, 0.3, 0.3))
        for k in range(4): c.new_path(); rrect(c, -52 + k * 27, -100, 24, 100, 12); fs(c, (0.9, 0.3, 0.3), 5)
        c.new_path(); c.save(); c.translate(65, 10); c.rotate(-0.7); rrect(c, -12, -45, 26, 70, 12); c.restore(); fs(c, (0.9, 0.3, 0.3), 5)
    elif n == 'plate':
        c.new_path(); rrect(c, -130, -50, 260, 100, 12); fs(c, (1, 0.95, 0.55)); text(c, 'X7K 492', 0, 22, 62, DARK, 'Anton')
    elif n == 'card':
        c.new_path(); rrect(c, -110, -70, 220, 140, 14); fs(c, BLUE); c.new_path(); rrect(c, -80, -30, 50, 38, 6); fs(c, GOLD, 4)
        text(c, '•••• 4821', 10, 50, 30, WHITE, 'Anton')
    elif n == 'passport':
        c.new_path(); rrect(c, -75, -100, 150, 200, 12); fs(c, (0.45, 0.12, 0.15))
        c.set_source_rgb(*GOLD); c.set_line_width(5); c.arc(0, -15, 34, 0, 2 * math.pi); c.stroke(); text(c, 'PASSPORT', 0, 62, 26, GOLD, 'Anton')
    elif n == 'dna':
        c.set_line_width(9)
        for k in range(24):
            yy = -110 + k * 10; ph = yy / 40 + t * 2; x1, x2 = 50 * math.sin(ph), -50 * math.sin(ph)
            if k % 3 == 0: c.set_source_rgba(0.6, 0.7, 0.9, 0.9); c.move_to(x1, yy); c.line_to(x2, yy); c.stroke()
            c.set_source_rgb(0.2, 0.75, 1); c.arc(x1, yy, 7, 0, 2 * math.pi); c.fill(); c.set_source_rgb(1, 0.35, 0.5); c.arc(x2, yy, 7, 0, 2 * math.pi); c.fill()
    elif n == 'bottle':
        c.new_path(); rrect(c, -40, -40, 80, 140, 20); fs(c, (0.3, 0.6, 0.35)); c.new_path(); c.rectangle(-16, -100, 32, 64); fs(c, (0.3, 0.6, 0.35))
        c.new_path(); c.rectangle(-36, 10, 72, 50); fs(c, PAPER, 4)
    elif n == 'map':
        c.new_path(); c.move_to(-110, -80); c.line_to(-40, -60); c.line_to(40, -80); c.line_to(110, -60); c.line_to(110, 80); c.line_to(40, 60); c.line_to(-40, 80); c.line_to(-110, 60); c.close_path(); fs(c, (0.9, 0.85, 0.65))
        c.set_source_rgb(*RED); c.set_line_width(8); c.set_dash([14, 10]); c.move_to(-80, 40); c.curve_to(-20, -40, 20, 50, 70, -30); c.stroke(); c.set_dash([])
        c.set_line_width(10); c.move_to(55, -45); c.line_to(85, -15); c.move_to(85, -45); c.line_to(55, -15); c.stroke()
    elif n == 'photo':
        c.new_path(); c.rectangle(-90, -100, 180, 200); fs(c, WHITE)
        c.new_path(); c.rectangle(-72, -82, 144, 130); fs(c, (0.55, 0.7, 0.85), 4)
        c.new_path(); c.arc(0, -25, 32, 0, 2 * math.pi); fs(c, (0.25, 0.25, 0.3), 4); c.new_path(); c.arc(0, 50, 55, math.pi, 2 * math.pi); fs(c, (0.25, 0.25, 0.3), 4)
    elif n in ('watch', 'watches'):
        c.new_path(); c.rectangle(-28, -110, 56, 220); fs(c, BROWN); c.new_path(); c.arc(0, 0, 62, 0, 2 * math.pi); fs(c, GOLD)
        c.new_path(); c.arc(0, 0, 48, 0, 2 * math.pi); fs(c, WHITE, 4)
        c.set_source_rgb(*OUT); c.set_line_width(6); c.move_to(0, 0); c.line_to(0, -36); c.move_to(0, 0); c.line_to(26, 10); c.stroke()
    elif n == 'hat':
        c.new_path(); ell(c, 0, 40, 130, 30); fs(c, DARK); c.new_path(); rrect(c, -70, -60, 140, 105, 30); fs(c, DARK)
        c.new_path(); c.rectangle(-70, 10, 140, 22); fs(c, RED, 4)
    elif n == 'tape':
        c.new_path(); rrect(c, -120, -70, 240, 140, 10); fs(c, DARK)
        for xx in (-55, 55): c.new_path(); c.arc(xx, -5, 30, 0, 2 * math.pi); fs(c, WHITE, 5)
        c.new_path(); c.rectangle(-80, 40, 160, 22); fs(c, PAPER, 3)
    elif n in ('coin', 'crypto'):
        c.new_path(); c.arc(0, 0, 90, 0, 2 * math.pi); fs(c, GOLD); c.new_path(); c.arc(0, 0, 70, 0, 2 * math.pi); fs(c, (1, 0.68, 0.15), 5)
        text(c, 'B' if n == 'crypto' else '$', 0, 34, 100, WHITE, 'Anton')
        if n == 'crypto': c.set_source_rgb(1, 1, 1); c.set_line_width(8); c.move_to(-8, -48); c.line_to(-8, 48); c.move_to(10, -48); c.line_to(10, 48); c.stroke()
    elif n == 'gum':
        c.new_path(); c.move_to(-70, 10); c.curve_to(-80, -60, 60, -70, 70, -10); c.curve_to(90, 50, -40, 70, -70, 10); c.close_path(); fs(c, (1, 0.55, 0.75))
    elif n == 'diamonds':
        for k, (dx, dy, ds) in enumerate(((-55, 20, 0.8), (50, 25, 0.75), (0, -25, 1.0))): diamond(c, dx, dy, ds, glow=k == 2)
    elif n == 'cash':
        for k in range(3):
            c.new_path(); rrect(c, -110 + k * 8, -20 - k * 30, 220, 70, 8); fs(c, (0.45, 0.75, 0.4))
            c.new_path(); c.arc(k * 8, 15 - k * 30, 22, 0, 2 * math.pi); fs(c, (0.3, 0.6, 0.3), 4)
            c.set_source_rgb(0.95, 0.9, 0.7); c.rectangle(-8 + k * 8, -20 - k * 30, 16, 70); c.fill()
    elif n == 'gold':
        for k, (dx, dy) in enumerate(((-60, 30), (60, 30), (0, -30))):
            c.new_path(); c.move_to(dx - 70, dy + 30); c.line_to(dx - 50, dy - 25); c.line_to(dx + 50, dy - 25); c.line_to(dx + 70, dy + 30); c.close_path(); fs(c, GOLD)
            c.set_source_rgba(1, 1, 1, 0.6); c.rectangle(dx - 40, dy - 18, 30, 8); c.fill()
    elif n == 'painting':
        c.new_path(); c.rectangle(-110, -85, 220, 170); fs(c, (0.75, 0.55, 0.2))
        c.new_path(); c.rectangle(-88, -64, 176, 128); fs(c, (0.35, 0.55, 0.75), 4)
        c.new_path(); c.arc(-30, -20, 28, 0, 2 * math.pi); fs(c, (1, 0.85, 0.3), 3)
        c.new_path(); c.move_to(-88, 64); c.line_to(-20, 0); c.line_to(30, 40); c.line_to(60, 10); c.line_to(88, 64); c.close_path(); fs(c, (0.3, 0.55, 0.3), 3)
    elif n == 'jewels':
        c.new_path(); c.set_source_rgb(*GOLD); c.set_line_width(10); c.arc(0, -10, 80, 0.15 * math.pi, 0.85 * math.pi); c.stroke()
        for k in range(7):
            an = (0.18 + k * 0.105) * math.pi; c.new_path(); c.arc(80 * math.cos(an), -10 + 80 * math.sin(an), 13, 0, 2 * math.pi); fs(c, (0.9, 0.2, 0.35) if k == 3 else (0.6, 0.9, 1), 4)
        diamond(c, 0, 95, 0.45, glow=True)
    elif n == 'data':
        c.new_path(); rrect(c, -100, -70, 200, 150, 10); fs(c, (0.95, 0.75, 0.3)); c.new_path(); rrect(c, -100, -90, 90, 30, 8); fs(c, (0.95, 0.75, 0.3), 5)
        text(c, 'TOP SECRET', 0, 25, 34, RED, 'Anton')
    # security
    elif n == 'laser':
        c.set_source_rgba(1, 0.1, 0.1, 0.85); c.set_line_width(6)
        for k in range(4): c.move_to(-110, -80 + k * 50); c.line_to(110, -60 + k * 45 + 10 * math.sin(t * 3 + k)); c.stroke()
        for xx in (-115, 115): c.new_path(); rrect(c, xx - 12, -100, 24, 200, 8); fs(c, DARK, 5)
    elif n == 'lock':
        c.set_source_rgb(*OUT); c.set_line_width(26); c.new_path(); c.arc(0, -30, 48, math.pi, 2 * math.pi); c.stroke()
        c.set_source_rgb(*GREY); c.set_line_width(14); c.new_path(); c.arc(0, -30, 48, math.pi, 2 * math.pi); c.stroke()
        c.new_path(); rrect(c, -75, -30, 150, 120, 16); fs(c, GOLD); c.new_path(); c.arc(0, 20, 14, 0, 2 * math.pi); fs(c, DARK, 3)
    elif n == 'alarm':
        c.new_path(); c.move_to(-60, 60); c.line_to(-50, -40); c.curve_to(-40, -100, 40, -100, 50, -40); c.line_to(60, 60); c.close_path(); fs(c, RED)
        c.new_path(); rrect(c, -80, 55, 160, 34, 8); fs(c, DARK)
        if int(t * 4) % 2: c.set_source_rgba(1, 0.3, 0.2, 0.35); c.arc(0, -10, 130, 0, 2 * math.pi); c.fill()
    elif n == 'guard':
        c.new_path(); c.arc(0, -30, 60, 0, 2 * math.pi); fs(c, (1, 0.85, 0.7)); c.new_path(); rrect(c, -70, -100, 140, 50, 14); fs(c, (0.15, 0.2, 0.4))
        c.new_path(); c.rectangle(-70, -62, 140, 14); fs(c, (0.1, 0.1, 0.15), 4)
        c.new_path(); c.arc(-20, -25, 7, 0, 2 * math.pi); c.arc(20, -25, 7, 0, 2 * math.pi); c.set_source_rgb(*OUT); c.fill()
        c.new_path(); rrect(c, -80, 35, 160, 70, 30); fs(c, (0.15, 0.2, 0.4)); star(c, 30, 60, 16); c.set_source_rgb(*GOLD); c.fill()
    elif n == 'dog':
        c.new_path(); ell(c, 0, 20, 85, 65); fs(c, (0.6, 0.42, 0.25)); c.new_path(); ell(c, -60, -15, 22, 45); fs(c, (0.4, 0.28, 0.16)); c.new_path(); ell(c, 60, -15, 22, 45); fs(c, (0.4, 0.28, 0.16))
        c.new_path(); ell(c, 0, 50, 34, 24); fs(c, (0.85, 0.75, 0.6), 5); c.set_source_rgb(*OUT); c.arc(0, 38, 11, 0, 2 * math.pi); c.fill()
        c.arc(-28, 5, 8, 0, 2 * math.pi); c.fill(); c.arc(28, 5, 8, 0, 2 * math.pi); c.fill()
    elif n == 'safe':
        c.new_path(); rrect(c, -100, -100, 200, 200, 14); fs(c, (0.45, 0.48, 0.55)); c.new_path(); c.arc(0, 0, 50, 0, 2 * math.pi); fs(c, GREY)
        c.save(); c.rotate(t * 2); c.set_source_rgb(*OUT); c.set_line_width(8); c.move_to(0, 0); c.line_to(0, -40); c.stroke(); c.restore()
    elif n == 'sensor':
        c.set_source_rgba(0.3, 0.9, 1, 0.8); c.set_line_width(7)
        for r_ in (30, 60, 90): c.new_path(); c.arc(0, 40, r_, -math.pi * 0.85, -math.pi * 0.15); c.stroke()
        c.new_path(); c.arc(0, 40, 16, 0, 2 * math.pi); fs(c, DARK, 5)
    elif n == 'fence':
        c.set_source_rgb(*GREY); c.set_line_width(6)
        for k in range(-4, 5): c.move_to(k * 28 - 60, -90); c.line_to(k * 28 + 60, 90); c.move_to(k * 28 + 60, -90); c.line_to(k * 28 - 60, 90)
        c.stroke(); c.set_source_rgb(*DARK); c.set_line_width(14); c.move_to(-120, -90); c.line_to(120, -90); c.stroke()
    elif n == 'password':
        c.new_path(); rrect(c, -120, -45, 240, 90, 16); fs(c, WHITE); text(c, '* * * * * *', 0, 22, 54, DARK, 'Anton')
    else:
        c.new_path(); c.arc(0, 0, 80, 0, 2 * math.pi); fs(c, YEL); text(c, '?', 0, 36, 110, DARK, 'Anton')
    c.restore()

def evidence_bag(c, x, y, s, clue, t=0.0, rot=-0.08):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    c.new_path(); rrect(c, -170, -150, 340, 280, 14); c.set_source_rgba(0.85, 0.93, 1, 0.45); c.fill_preserve(); c.set_source_rgb(*OUT); c.set_line_width(7); c.stroke()
    c.new_path(); c.rectangle(-170, -150, 340, 50); fs(c, RED, 7); text(c, 'EVIDENCE', 0, -112, 38, WHITE, 'Anton')
    draw(c, clue, 0, 25, 0.95, t=t)
    c.restore()

# ------------------------------------------------------------------ backdrops (full 1080 x 1920, ground ~1250)
def backdrop(c, kind, W, H, t=0.0, lt=0.0, ground=1250):
    rr = random.Random(11)
    def grad(top, bot, y1=H):
        g = cairo.LinearGradient(0, 0, 0, y1); g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(1, *bot); c.set_source(g); c.paint()
    if kind in ('vault', 'bank'):
        grad((0.13, 0.17, 0.22), (0.05, 0.06, 0.09))
        bw, bh = 120, 84
        for r in range(int(ground // bh) + 1):
            for q in range(W // bw + 1):
                x, y = q * bw, r * bh
                c.new_path(); rrect(c, x + 5, y + 5, bw - 10, bh - 10, 6); c.set_source_rgb(0.3, 0.35, 0.41); c.fill()
                c.set_source_rgb(0.75, 0.65, 0.35); c.arc(x + bw - 26, y + bh / 2, 7, 0, 2 * math.pi); c.fill()
        if kind == 'bank':
            c.set_source_rgba(0, 0, 0, 0.35); c.paint()
            for k in range(4):
                x = 90 + k * 290; c.new_path(); c.rectangle(x, 250, 70, ground - 250); fs(c, (0.85, 0.82, 0.74), 6)
            c.new_path(); c.move_to(20, 250); c.line_to(W / 2, 80); c.line_to(W - 20, 250); c.close_path(); fs(c, (0.85, 0.82, 0.74), 6)
        floor = (0.12, 0.13, 0.15)
    elif kind == 'museum':
        grad((0.55, 0.12, 0.14), (0.3, 0.06, 0.08), ground)
        for k, (x, y, w, h) in enumerate(((60, 380, 300, 220), (430, 300, 240, 330), (740, 380, 290, 220))):
            c.new_path(); c.rectangle(x, y, w, h); fs(c, (0.78, 0.6, 0.25)); c.new_path(); c.rectangle(x + 22, y + 22, w - 44, h - 44)
            fs(c, [(0.3, 0.45, 0.6), (0.6, 0.5, 0.3), (0.3, 0.5, 0.35)][k], 4)
            c.set_source_rgba(1, 0.95, 0.8, 0.12); c.move_to(x + w / 2 - 30, 0); c.line_to(x - 20, y + h); c.line_to(x + w + 20, y + h); c.line_to(x + w / 2 + 30, 0); c.fill()
        floor = (0.35, 0.25, 0.18)
    elif kind in ('office', 'online'):
        grad((0.2, 0.24, 0.3), (0.12, 0.14, 0.18), ground)
        c.new_path(); c.rectangle(140, 220, 800, 520); fs(c, (0.4, 0.6, 0.85))
        c.set_source_rgba(0.92, 0.92, 0.95, 0.9)
        for k in range(14): c.rectangle(140, 228 + k * 37, 800, 20); c.fill()
        if kind == 'online':
            c.set_source_rgba(0.05, 0.08, 0.1, 0.8); c.paint()
            font(c, 'Courier Prime', 34, True)
            for k in range(30):
                c.set_source_rgba(0.3, 1, 0.5, 0.15 + 0.25 * rr.random()); c.move_to(rr.uniform(0, W), (rr.uniform(0, ground) + t * 120 * (1 + k % 3)) % ground)
                c.show_text(''.join(rr.choice('01') for _ in range(6)))
        floor = (0.25, 0.22, 0.2)
    elif kind == 'house':
        grad((0.82, 0.72, 0.55), (0.66, 0.55, 0.4), ground)
        c.new_path(); c.rectangle(620, 260, 340, 360); fs(c, (0.3, 0.35, 0.6)); c.set_source_rgb(1, 1, 0.9); c.arc(860, 340, 26, 0, 2 * math.pi); c.fill()
        c.set_source_rgb(*OUT); c.set_line_width(10); c.move_to(790, 260); c.line_to(790, 620); c.move_to(620, 440); c.line_to(960, 440); c.stroke()
        c.new_path(); c.rectangle(120, 330, 220, 170); fs(c, (0.75, 0.55, 0.25)); c.new_path(); c.rectangle(140, 350, 180, 130); fs(c, (0.4, 0.6, 0.45), 4)
        floor = (0.45, 0.3, 0.2)
    elif kind == 'airport':
        grad((0.35, 0.6, 0.9), (0.75, 0.88, 1), ground)
        c.save(); c.translate((W + 300) - ((t * 120) % (W + 700)), 380); c.scale(1.2, 1.2)
        c.new_path(); rrect(c, -200, -30, 400, 60, 30); fs(c, WHITE); c.new_path(); c.move_to(-40, 0); c.line_to(60, 110); c.line_to(100, 110); c.line_to(40, 0); c.close_path(); fs(c, (0.85, 0.88, 0.92))
        c.new_path(); c.move_to(150, -20); c.line_to(210, -100); c.line_to(230, -100); c.line_to(200, -10); c.close_path(); fs(c, RED); c.restore()
        c.new_path(); c.rectangle(0, ground - 300, W, 300); fs(c, (0.55, 0.6, 0.68))
        for k in range(8): c.set_source_rgb(0.3, 0.45, 0.6); c.rectangle(30 + k * 130, ground - 260, 100, 140); c.fill()
        floor = (0.3, 0.32, 0.36)
    elif kind == 'harbor':
        grad((0.95, 0.6, 0.4), (0.95, 0.8, 0.6), 800)
        c.new_path(); c.rectangle(0, 800, W, ground - 800); fs(c, (0.15, 0.4, 0.6), 0)
        c.new_path(); c.move_to(250, 760); c.line_to(830, 760); c.line_to(760, 880); c.line_to(320, 880); c.close_path(); fs(c, (0.55, 0.15, 0.15))
        for k in range(5): c.new_path(); c.rectangle(330 + k * 90, 690, 80, 70); fs(c, [(0.2, 0.5, 0.8), (0.9, 0.6, 0.2), (0.3, 0.6, 0.3), (0.8, 0.3, 0.3), (0.4, 0.4, 0.7)][k], 5)
        floor = (0.4, 0.33, 0.27)
    elif kind == 'shop':
        grad((0.9, 0.88, 0.95), (0.75, 0.72, 0.82), ground)
        for k in range(3):
            x = 80 + k * 320; c.new_path(); rrect(c, x, 700, 280, 300, 10); fs(c, (0.4, 0.3, 0.5))
            c.new_path(); c.rectangle(x + 15, 715, 250, 120); c.set_source_rgba(0.8, 0.95, 1, 0.6); c.fill_preserve(); c.set_source_rgb(*OUT); c.set_line_width(6); c.stroke()
            diamond(c, x + 140, 780, 0.45, glow=False)
        floor = (0.55, 0.5, 0.6)
    else:  # street at night
        grad((0.06, 0.06, 0.16), (0.26, 0.16, 0.34), ground)
        c.set_source_rgb(1, 0.97, 0.85); c.arc(840, 440, 60, 0, 2 * math.pi); c.fill()
        px = -lt * 15
        for layer, (col, base, hmin, hmax) in enumerate((((0.15, 0.12, 0.27), ground - 100, 300, 600), ((0.1, 0.08, 0.18), ground + 10, 350, 750))):
            x = -100 + px * (0.5 + layer * 0.5)
            while x < W + 200:
                w_ = rr.uniform(150, 260); h_ = rr.uniform(hmin, hmax)
                c.set_source_rgb(*col); c.rectangle(x, base - h_, w_, h_ + 400); c.fill()
                for wy in range(int(base - h_ + 50), int(base) - 40, 70):
                    for wx in range(int(x + 25), int(x + w_ - 40), 55):
                        if rr.random() < 0.5: c.set_source_rgba(1, 0.82, 0.45, 0.85 if layer else 0.5); c.rectangle(wx, wy, 26, 36); c.fill()
                x += w_ + rr.uniform(10, 40)
        floor = (0.2, 0.19, 0.24)
    c.set_source_rgb(*floor); c.rectangle(0, ground, W, H - ground); c.fill()
    c.set_source_rgba(0, 0, 0, 0.2); c.set_line_width(4)
    for k in range(12): c.move_to(W / 2 + (k - 6) * 40, ground); c.line_to(W / 2 + (k - 6) * 260, H); c.stroke()
