"""Overlay effects: outlined text, stamps, typed boxes, tags, red circles, sirens, bars, vault door."""
import math
import cairocffi as cairo
from base import W, H, clamp, seg, eout, back, lerp, font, tw, text, rrect, YEL, RED, WHITE
from toon import OUT, LW, fs, ell, limb
BLUE = (0.25, 0.55, 1.0)

def outline_text(c, s, x, y, size, col=WHITE, lw=14, a=1.0, name='Anton'):
    font(c, name, size); w = tw(c, s); c.new_path(); c.move_to(x - w / 2, y); c.text_path(s)
    c.set_source_rgba(0, 0, 0, a); c.set_line_width(lw); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    c.set_source_rgba(*col, a); c.fill()

def stamp(c, s, x, y, size, col, p, rot=-0.1):
    if p <= 0: return
    sc = lerp(2.0, 1, eout(p)); a = clamp(p * 2.5)
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(sc, sc)
    font(c, 'Anton', size); w = tw(c, s)
    c.new_path(); rrect(c, -w / 2 - 26, -size * 0.92, w + 52, size * 1.2, 12); c.set_source_rgba(1, 1, 1, 0.85 * a); c.fill_preserve()
    c.set_source_rgba(*col, a); c.set_line_width(size * 0.09); c.stroke()
    text(c, s, 0, 0, size, col, 'Anton', alpha=a); c.restore()

def typed_box(c, s, x, y, size, p, sub=None, pin=True):
    """location card: black box, white typewriter text appearing letter by letter"""
    if p <= 0: return
    n = int(len(s) * clamp(p * 1.6)); a = clamp(p * 6)
    font(c, 'Courier Prime', size, True); w = tw(c, s) + (70 if pin else 0) + 50
    c.new_path(); rrect(c, x - w / 2, y - size * 1.05, w, size * 1.55 + (size * 0.9 if sub else 0), 12); c.set_source_rgba(0.05, 0.05, 0.07, 0.88 * a); c.fill()
    c.set_source_rgba(*RED, a); c.rectangle(x - w / 2, y - size * 1.05, 10, size * 1.55 + (size * 0.9 if sub else 0)); c.fill()
    tx = x - w / 2 + 30
    if pin:
        c.set_source_rgba(*RED, a); c.arc(tx + 20, y - size * 0.35, 16, 0, 2 * math.pi); c.fill(); c.move_to(tx + 6, y - size * 0.25); c.line_to(tx + 20, y + 8); c.line_to(tx + 34, y - size * 0.25); c.fill()
        c.set_source_rgba(1, 1, 1, a); c.arc(tx + 20, y - size * 0.35, 6, 0, 2 * math.pi); c.fill(); tx += 60
    text(c, s[:n] + ('_' if n < len(s) else ''), tx, y, size, WHITE, 'Courier Prime', 'l', alpha=a, bold=True)
    if sub and p > 0.6: text(c, sub, tx, y + size * 0.95, size * 0.62, YEL, 'Courier Prime', 'l', alpha=clamp((p - 0.6) * 4), bold=True)

def tag(c, x, y, s, p, col=YEL):
    """yellow evidence marker tent"""
    if p <= 0: return
    sc = back(clamp(p)); c.save(); c.translate(x, y); c.scale(sc, sc)
    c.new_path(); c.move_to(-48, 30); c.line_to(-34, -40); c.line_to(34, -40); c.line_to(48, 30); c.close_path(); fs(c, col, 6)
    text(c, s, 0, 12, 52, (0.08, 0.08, 0.08), 'Anton'); c.restore()

def red_circle(c, x, y, rx, ry, p, lw=10):
    if p <= 0: return
    c.save(); c.translate(x, y); c.scale(rx, ry); c.new_path()
    c.arc(0, 0, 1, -math.pi * 0.6, -math.pi * 0.6 + 2.15 * math.pi * clamp(p)); c.restore()
    c.set_source_rgba(*RED, 0.95); c.set_line_width(lw); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()

def xmark(c, x, y, r, p):
    if p <= 0: return
    c.set_source_rgba(*RED, 0.95); c.set_line_width(16); c.set_line_cap(cairo.LINE_CAP_ROUND)
    q1 = clamp(p * 2); q2 = clamp(p * 2 - 1)
    c.move_to(x - r, y - r); c.line_to(x - r + 2 * r * q1, y - r + 2 * r * q1); c.stroke()
    if q2 > 0: c.move_to(x + r, y - r); c.line_to(x + r - 2 * r * q2, y - r + 2 * r * q2); c.stroke()

def siren(c, t, a):
    if a <= 0: return
    on = int(t * 6) % 2
    for side, col in ((0, RED if on else BLUE), (1, BLUE if on else RED)):
        x = 0 if side == 0 else W
        g = cairo.RadialGradient(x, H * 0.45, 50, x, H * 0.45, 900); g.add_color_stop_rgba(0, *col, 0.45 * a); g.add_color_stop_rgba(1, *col, 0)
        c.set_source(g); c.paint()

def police_tape(c, y, rot, p, txt='POLICE LINE  DO NOT CROSS  '):
    if p <= 0: return
    c.save(); c.translate(W / 2, y); c.rotate(rot); L = 1500 * eout(p)
    c.new_path(); c.rectangle(-750, -38, L, 76); c.set_source_rgb(1, 0.85, 0.1); c.fill_preserve(); c.set_source_rgb(*OUT); c.set_line_width(5); c.stroke()
    c.rectangle(-750, -38, L, 76); c.clip()
    font(c, 'Anton', 46); x = -740
    while x < 760: text(c, txt, x, 17, 46, (0.08, 0.08, 0.08), 'Anton', 'l'); x += tw(c, txt) + 10
    c.restore()

def vault_door(c, cx, cy, R, rot, glow=0.0):
    if glow > 0:
        g = cairo.RadialGradient(cx, cy, R * 0.6, cx, cy, R * 1.5); g.add_color_stop_rgba(0, 1, 0.85, 0.3, 0.5 * glow); g.add_color_stop_rgba(1, 1, 0.85, 0.3, 0)
        c.set_source(g); c.arc(cx, cy, R * 1.5, 0, 2 * math.pi); c.fill()
    c.new_path(); c.arc(cx, cy, R + 40, 0, 2 * math.pi); fs(c, (0.32, 0.34, 0.38))
    g = cairo.RadialGradient(cx - 120, cy - 140, 40, cx, cy, R); g.add_color_stop_rgb(0, 0.85, 0.87, 0.9); g.add_color_stop_rgb(1, 0.5, 0.52, 0.56)
    c.new_path(); c.arc(cx, cy, R, 0, 2 * math.pi); c.set_source(g); c.fill_preserve(); c.set_source_rgb(*OUT); c.set_line_width(LW); c.stroke()
    for k in range(16):
        a = k * math.pi / 8; c.new_path(); c.arc(cx + (R - 34) * math.cos(a), cy + (R - 34) * math.sin(a), 16, 0, 2 * math.pi); fs(c, (0.7, 0.72, 0.76), 4)
    c.new_path(); c.arc(cx, cy, R * 0.32, 0, 2 * math.pi); fs(c, (0.62, 0.64, 0.68))
    for k in range(3):
        a = rot + k * 2 * math.pi / 3; limb(c, cx, cy, cx + R * 0.4 * math.cos(a), cy + R * 0.4 * math.sin(a), 20, (0.55, 0.57, 0.6))
    c.new_path(); c.arc(cx, cy, 34, 0, 2 * math.pi); fs(c, (0.45, 0.47, 0.5))

def bars(c, yb, n=8, x0=70, step=135, top=280, length=1300):
    for k in range(n):
        x = x0 + k * step; c.new_path(); rrect(c, x - 18, yb + top, 36, length, 18); fs(c, (0.25, 0.26, 0.3))
    c.new_path(); rrect(c, 30, yb + top - 20, W - 60, 50, 12); fs(c, (0.25, 0.26, 0.3)); c.new_path(); rrect(c, 30, yb + top + length - 300, W - 60, 50, 12); fs(c, (0.25, 0.26, 0.3))

