"""2D cartoon 'mini movie' engine for the investigation channel.
Characters act the story out in drawn scenes (no stock images).  usage: python toon.py heist2d out/name [still times...]"""
import os, sys, math, random, subprocess
import numpy as np, soundfile as sf
import cairocffi as cairo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import (W, H, FPS, SR, clamp, seg, ease, eout, back, lerp, font, tw, text, rrect, timeline, YEL, RED, WHITE)

OUT = (0.07, 0.06, 0.09); LW = 7
SKIN = (1.0, 0.84, 0.68); SKIN2 = (0.93, 0.72, 0.56)
rng0 = random.Random(1)

def fs(c, col, lw=LW, a=1.0):
    c.set_source_rgba(*col, a); c.fill_preserve(); c.set_source_rgba(*OUT, a); c.set_line_width(lw); c.stroke()

def limb(c, x0, y0, x1, y1, w, col, a=1.0):
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_source_rgba(*OUT, a); c.set_line_width(w + 2 * LW); c.move_to(x0, y0); c.line_to(x1, y1); c.stroke()
    c.set_source_rgba(*col, a); c.set_line_width(w); c.move_to(x0, y0); c.line_to(x1, y1); c.stroke()

def ell(c, x, y, rx, ry):
    c.save(); c.translate(x, y); c.scale(rx, ry); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()

def star(c, x, y, r, n=5, inner=0.45, rot=0):
    c.new_path()
    for k in range(2 * n):
        rr = r if k % 2 == 0 else r * inner; a = rot + k * math.pi / n - math.pi / 2
        (c.move_to if k == 0 else c.line_to)(x + rr * math.cos(a), y + rr * math.sin(a))
    c.close_path()

def sparkle(c, x, y, r, a=1.0):
    c.set_source_rgba(1, 1, 1, a); star(c, x, y, r, 4, 0.22); c.fill()

def diamond(c, x, y, s, a=1.0, glow=True):
    if glow:
        g = cairo.RadialGradient(x, y, 0, x, y, 90 * s); g.add_color_stop_rgba(0, 0.6, 0.95, 1, 0.55 * a); g.add_color_stop_rgba(1, 0.6, 0.95, 1, 0)
        c.set_source(g); c.arc(x, y, 90 * s, 0, 2 * math.pi); c.fill()
    c.new_path(); c.move_to(x - 40 * s, y - 15 * s); c.line_to(x - 22 * s, y - 38 * s); c.line_to(x + 22 * s, y - 38 * s); c.line_to(x + 40 * s, y - 15 * s); c.line_to(x, y + 40 * s); c.close_path()
    fs(c, (0.62, 0.93, 1.0), 5 * max(0.6, s), a)
    c.set_source_rgba(1, 1, 1, 0.7 * a); c.move_to(x - 22 * s, y - 38 * s); c.line_to(x - 8 * s, y - 15 * s); c.line_to(x, y + 40 * s); c.move_to(x - 40 * s, y - 15 * s); c.line_to(x + 40 * s, y - 15 * s); c.set_line_width(3); c.stroke()

def sandwich(c, x, y, s, a=1.0, bite=True):
    c.save(); c.translate(x, y); c.scale(s, s)
    rrect(c, -110, 10, 220, 36, 16); fs(c, (0.93, 0.74, 0.42), 6, a)
    for k in range(5): c.new_path(); c.arc(-80 + k * 40, 4, 24, 0, 2 * math.pi); fs(c, (0.82, 0.18, 0.2), 4, a)
    for k in range(4): c.set_source_rgba(1, 0.85, 0.8, a); c.arc(-62 + k * 40, 2, 5, 0, 2 * math.pi); c.fill()
    c.new_path(); c.move_to(-112, -6); c.curve_to(-60, -20, 60, 8, 112, -8); c.line_to(112, 6); c.curve_to(60, 20, -60, -6, -112, 8); c.close_path(); fs(c, (0.45, 0.8, 0.3), 4, a)
    c.new_path(); c.move_to(-115, -10); c.curve_to(-115, -70, 115, -70, 115, -10); c.close_path(); fs(c, (0.95, 0.72, 0.38), 6, a)
    for k in range(6): c.set_source_rgba(1, 0.95, 0.8, a); ell(c, -70 + k * 28, -40 - (k % 2) * 8, 4, 2.5); c.fill()
    c.restore()

def bitten_sandwich(c, x, y, s, a=1.0):
    c.push_group(); sandwich(c, x, y, s, a)
    c.set_operator(cairo.OPERATOR_CLEAR)
    for k in range(3): c.new_path(); c.arc(x + 118 * s, y + (-40 + k * 30) * s, 26 * s, 0, 2 * math.pi); c.fill()
    c.set_operator(cairo.OPERATOR_OVER); c.pop_group_to_source(); c.paint()

# ------------------------------------------------------------------ characters
def face(c, hx, hy, r, expr, look=(0, 0), mask=False, blink=False, t=0):
    ex = r * 0.36; ey = -r * 0.08
    if mask:
        c.new_path(); rrect(c, hx - r * 0.98, hy + ey - r * 0.3, r * 1.96, r * 0.56, r * 0.2); c.set_source_rgb(0.1, 0.1, 0.12); c.fill()
    big = expr in ('shock', 'panic')
    for side in (-1, 1):
        x = hx + side * ex; y = hy + ey
        if expr == 'dizzy':
            c.set_source_rgb(*OUT); c.set_line_width(6)
            for k in range(14):
                aa = k * 0.7 + t * 8 * side; rr = 3 + k * 1.4
                (c.move_to if k == 0 else c.line_to)(x + rr * math.cos(aa), y + rr * math.sin(aa))
            c.stroke(); continue
        if (blink or (expr == 'wink' and side == 1) or expr == 'sad_closed'):
            c.set_source_rgb(*OUT); c.set_line_width(7); c.move_to(x - r * 0.18, y); c.curve_to(x - 8, y + 10, x + 8, y + 10, x + r * 0.18, y); c.stroke(); continue
        rx, ry = (r * 0.21, r * 0.27) if big else (r * 0.17, r * 0.22)
        c.new_path(); ell(c, x, y, rx, ry); fs(c, WHITE, 5)
        pr = r * (0.075 if big else 0.1)
        c.set_source_rgb(*OUT); c.arc(x + look[0] * rx * 0.45, y + look[1] * ry * 0.45, pr, 0, 2 * math.pi); c.fill()
        c.set_source_rgb(1, 1, 1); c.arc(x + look[0] * rx * 0.45 - pr * 0.35, y + look[1] * ry * 0.45 - pr * 0.4, pr * 0.35, 0, 2 * math.pi); c.fill()
    # brows
    c.set_source_rgb(*OUT); c.set_line_width(9); c.set_line_cap(cairo.LINE_CAP_ROUND)
    by = hy + ey - r * (0.42 if big else 0.36)
    tilt = {'smirk': (0.1, -0.25), 'grin': (-0.1, -0.1), 'shock': (-0.15, -0.15), 'panic': (0.35, 0.35), 'sad': (0.3, 0.3), 'angry': (-0.35, -0.35),
            'wink': (-0.05, 0.15), 'sly': (-0.3, 0.05), 'curious': (0.0, -0.35), 'dizzy': (0, 0), 'happy': (-0.1, -0.1)}.get(expr, (0, 0))
    for side, tl in ((-1, tilt[0]), (1, tilt[1])):
        xin = hx + side * (ex - r * 0.17); xout = hx + side * (ex + r * 0.17)
        c.move_to(xin, by - tl * r * 0.28); c.line_to(xout, by + tl * r * 0.28)
    c.stroke()
    # mouth
    my = hy + r * 0.42; c.set_line_width(7)
    if expr in ('grin', 'happy'):
        c.new_path(); c.move_to(hx - r * 0.36, my - 8); c.curve_to(hx - r * 0.3, my + r * 0.4, hx + r * 0.3, my + r * 0.4, hx + r * 0.36, my - 8); c.close_path(); fs(c, (0.45, 0.08, 0.1), 6)
        c.set_source_rgb(1, 1, 1); c.rectangle(hx - r * 0.28, my - 6, r * 0.56, r * 0.1); c.fill()
    elif expr in ('shock', 'curious'):
        c.new_path(); ell(c, hx, my + 6, r * (0.14 if expr == 'shock' else 0.08), r * (0.2 if expr == 'shock' else 0.1)); fs(c, (0.45, 0.08, 0.1), 6)
    elif expr == 'panic':
        c.new_path()
        for k in range(7): (c.move_to if k == 0 else c.line_to)(hx - r * 0.3 + k * r * 0.1, my + (6 if k % 2 else -6))
        c.stroke()
    elif expr in ('sad', 'sad_closed'):
        c.new_path(); c.move_to(hx - r * 0.25, my + 14); c.curve_to(hx - 10, my - 12, hx + 10, my - 12, hx + r * 0.25, my + 14); c.stroke()
    elif expr == 'dizzy':
        c.new_path(); c.move_to(hx - r * 0.2, my); c.curve_to(hx - 10, my + 14, hx + 10, my - 14, hx + r * 0.2, my); c.stroke()
    else:   # smirk / sly / wink / angry
        c.new_path(); c.move_to(hx - r * 0.25, my + 4); c.curve_to(hx - 5, my + 16, hx + r * 0.15, my + 10, hx + r * 0.3, my - 10); c.stroke()

def sweat(c, x, y, s, a=1.0):
    c.new_path(); c.move_to(x, y - 22 * s); c.curve_to(x + 16 * s, y, x + 14 * s, y + 14 * s, x, y + 14 * s); c.curve_to(x - 14 * s, y + 14 * s, x - 16 * s, y, x, y - 22 * s)
    fs(c, (0.55, 0.85, 1), 4, a)

def person(c, x, y, s=1.0, kind='thief', expr='smirk', look=(0, 0), walk=None, arms=(0.25, -0.25), tilt=0.0,
           prop=None, prop_s=1.0, flip=False, t=0.0, blink=False, sweat_on=False, sit=False, pal=None):
    """y = ground. arms: angle of each arm from straight down (radians, + = forward/right). returns hand positions."""
    c.save(); c.translate(x, y); c.scale(-s if flip else s, s)
    c.set_source_rgba(0, 0, 0, 0.28); ell(c, 10, 2, 120, 20); c.fill()
    c.rotate(tilt)
    if walk is None and not sit:
        br = math.sin(t * 3.2) * 0.018; c.scale(1 + br, 1 - br)
    blink = blink or (t % 3.3) < 0.12
    pants = {'thief': (0.16, 0.17, 0.22), 'suit': (0.15, 0.18, 0.3), 'farmer': (0.25, 0.42, 0.72), 'detective': (0.3, 0.27, 0.25)}[kind]
    shoe = (0.12, 0.1, 0.1) if kind != 'farmer' else (0.35, 0.22, 0.12)
    ph = walk if walk is not None else None
    hipy = -120 if not sit else -60
    for side in (-1, 1):
        sw = math.sin(ph + (0 if side < 0 else math.pi)) * 36 if ph is not None else 0
        lift = max(0, math.cos(ph + (0 if side < 0 else math.pi))) * 14 if ph is not None else 0
        fx, fy = (side * 30 + sw, -lift) if not sit else (side * 30 + 60, -10)
        limb(c, side * 28, hipy, fx, fy - 18, 40, pants)
        c.new_path(); ell(c, fx + 14, fy - 10, 34, 18); fs(c, shoe, 6)
    # torso
    tw_, th_ = 160, 150; ty = hipy - th_ + 10
    c.new_path(); rrect(c, -tw_ / 2, ty, tw_, th_, 46)
    if kind == 'thief':
        c.save(); c.clip_preserve(); c.set_source_rgb(0.96, 0.96, 0.96); c.fill_preserve()
        c.set_source_rgb(*((pal or {}).get('stripe', (0.12, 0.12, 0.14))))
        for k in range(6): c.rectangle(-tw_, ty + 8 + k * 26, 2 * tw_, 13)
        c.fill(); c.restore(); c.set_source_rgb(*OUT); c.set_line_width(LW); rrect(c, -tw_ / 2, ty, tw_, th_, 46); c.stroke()
    elif kind == 'suit':
        fs(c, (0.16, 0.2, 0.34))
        c.new_path(); c.move_to(-34, ty + 4); c.line_to(0, ty + 70); c.line_to(34, ty + 4); c.close_path(); fs(c, WHITE, 5)
        c.new_path(); c.move_to(0, ty + 14); c.line_to(-12, ty + 30); c.line_to(0, ty + 80); c.line_to(12, ty + 30); c.close_path(); fs(c, (0.85, 0.15, 0.15), 4)
    elif kind == 'detective':
        c.new_path(); rrect(c, -tw_ / 2 - 6, ty, tw_ + 12, th_ + 70, 40); fs(c, (0.8, 0.66, 0.44))
        c.new_path(); c.move_to(-30, ty + 4); c.line_to(0, ty + 80); c.line_to(30, ty + 4); c.close_path(); fs(c, (0.95, 0.95, 0.95), 5)
        c.new_path(); c.move_to(0, ty + 18); c.line_to(-10, ty + 34); c.line_to(0, ty + 82); c.line_to(10, ty + 34); c.close_path(); fs(c, (0.2, 0.3, 0.55), 4)
        c.new_path(); c.move_to(-34, ty + 2); c.line_to(-60, ty + 70); c.line_to(-20, ty + 60); c.close_path(); fs(c, (0.72, 0.58, 0.38), 5)
        c.new_path(); c.move_to(34, ty + 2); c.line_to(60, ty + 70); c.line_to(20, ty + 60); c.close_path(); fs(c, (0.72, 0.58, 0.38), 5)
        c.new_path(); c.rectangle(-tw_ / 2 - 6, ty + 100, tw_ + 12, 18); fs(c, (0.55, 0.42, 0.25), 5)
        for k in range(2): c.new_path(); c.arc(-22 + k * 44, ty + 140, 7, 0, 2 * math.pi); fs(c, (0.4, 0.3, 0.2), 3)
    else:
        fs(c, (0.85, 0.28, 0.24))
        c.new_path(); rrect(c, -62, ty + 50, 124, th_ - 50, 20); fs(c, pants, 6)
        c.set_source_rgb(*OUT); c.set_line_width(12); c.move_to(-44, ty + 52); c.line_to(-40, ty + 8); c.move_to(44, ty + 52); c.line_to(40, ty + 8); c.stroke()
    # arms
    hands = []
    sleeve = {'thief': (0.96, 0.96, 0.96), 'suit': (0.16, 0.2, 0.34), 'farmer': (0.85, 0.28, 0.24), 'detective': (0.8, 0.66, 0.44)}[kind]
    for side, ang in ((-1, arms[0]), (1, arms[1])):
        sx, sy = side * 72, ty + 30; L = 125
        hx_, hy_ = sx + math.sin(ang) * L, sy + math.cos(ang) * L
        limb(c, sx, sy, hx_, hy_, 34, sleeve)
        c.new_path(); c.arc(hx_, hy_, 22, 0, 2 * math.pi); fs(c, SKIN, 6)
        hands.append((hx_, hy_))
    # props in the right hand
    if prop == 'briefcase':
        hx_, hy_ = hands[1]; c.new_path(); rrect(c, hx_ - 60, hy_ + 10, 120, 85, 10); fs(c, (0.4, 0.24, 0.12))
        c.set_source_rgb(*OUT); c.set_line_width(8); c.arc(hx_, hy_ + 10, 20, math.pi, 2 * math.pi); c.stroke()
    elif prop == 'sack':
        hx_, hy_ = hands[1]; r = 70 * prop_s
        c.new_path(); c.move_to(hx_ - 14, hy_ + 6); c.curve_to(hx_ - r * 1.3, hy_ + r * 0.6, hx_ - r * 1.1, hy_ + r * 2.3, hx_ + r * 0.2, hy_ + r * 2.2)
        c.curve_to(hx_ + r * 1.5, hy_ + r * 2.1, hx_ + r * 1.1, hy_ + r * 0.5, hx_ + 14, hy_ + 6); c.close_path(); fs(c, (0.8, 0.66, 0.44))
        text(c, '$', hx_ + r * 0.05, hy_ + r * 1.6, 70 * prop_s, (0.35, 0.25, 0.12), 'Anton')
    elif prop == 'diamond':
        hx_, hy_ = hands[1]; diamond(c, hx_, hy_ - 50, 1.1 * prop_s)
    elif prop == 'magnifier':
        hx_, hy_ = hands[1]; limb(c, hx_, hy_, hx_ + 40, hy_ - 70, 14, (0.4, 0.25, 0.15))
        c.new_path(); c.arc(hx_ + 62, hy_ - 112, 48, 0, 2 * math.pi); c.set_source_rgba(0.75, 0.95, 1, 0.35); c.fill_preserve(); c.set_source_rgb(*OUT); c.set_line_width(14); c.stroke()
    elif prop == 'sandwich':
        hx_, hy_ = hands[1]; sandwich(c, hx_ + 10, hy_ - 20, 0.55)
    elif prop == 'stick':
        hx_, hy_ = hands[1]; limb(c, hx_, hy_ - 60, hx_ + 20, 0 - 10, 10, (0.5, 0.33, 0.18))
    # head
    r = 100; hy = ty - r + 22
    c.new_path(); c.arc(0, hy, r, 0, 2 * math.pi); fs(c, SKIN)
    c.set_source_rgba(*SKIN2, 0.6); c.arc(-r * 0.55, hy + r * 0.3, r * 0.16, 0, 2 * math.pi); c.arc(r * 0.55, hy + r * 0.3, r * 0.16, 0, 2 * math.pi); c.fill()
    if kind == 'thief':
        hat = (pal or {}).get('hat', (0.14, 0.14, 0.17)); hat2 = tuple(min(1, v + 0.06) for v in hat)
        c.new_path(); c.arc(0, hy - 8, r + 4, math.pi * 1.02, math.pi * 1.98); c.close_path(); fs(c, hat)
        c.new_path(); rrect(c, -r - 6, hy - 40, 2 * r + 12, 34, 14); fs(c, hat2)
        c.new_path(); c.arc(0, hy - r - 6, 20, 0, 2 * math.pi); fs(c, hat2)
        c.set_source_rgba(0.3, 0.25, 0.22, 0.55)
        rr = random.Random(5)
        for k in range(26): c.arc(rr.uniform(-r * 0.55, r * 0.55), hy + rr.uniform(r * 0.45, r * 0.8), 2.4, 0, 2 * math.pi); c.new_sub_path()
        c.fill()
    elif kind == 'suit':
        c.new_path(); c.arc(0, hy - 6, r + 2, math.pi * 1.05, math.pi * 1.95); c.close_path(); fs(c, (0.22, 0.14, 0.1))
        c.new_path(); rrect(c, -r * 0.95, hy - r * 0.92, r * 1.9, 30, 10); fs(c, (0.12, 0.12, 0.14))
        c.new_path(); rrect(c, -r * 0.62, hy - r * 1.42, r * 1.24, r * 0.58, 16); fs(c, (0.12, 0.12, 0.14))
        c.set_source_rgb(0.75, 0.15, 0.15); c.rectangle(-r * 0.6, hy - r * 0.98, r * 1.2, 12); c.fill()
    elif kind == 'detective':
        c.new_path(); c.move_to(-r * 1.25, hy - r * 0.55); c.curve_to(-r * 0.6, hy - r * 0.75, r * 0.6, hy - r * 0.75, r * 1.25, hy - r * 0.55)
        c.curve_to(r * 0.6, hy - r * 0.48, -r * 0.6, hy - r * 0.48, -r * 1.25, hy - r * 0.55); c.close_path(); fs(c, (0.35, 0.25, 0.17))
        c.new_path(); c.move_to(-r * 0.68, hy - r * 0.62); c.curve_to(-r * 0.7, hy - r * 1.45, r * 0.7, hy - r * 1.45, r * 0.68, hy - r * 0.62); c.close_path(); fs(c, (0.4, 0.29, 0.2))
        c.set_source_rgb(0.15, 0.1, 0.08); c.rectangle(-r * 0.66, hy - r * 0.8, r * 1.32, 16); c.fill()
    else:  # farmer: flat cap + mustache
        c.new_path(); c.move_to(-r * 1.02, hy - r * 0.25); c.curve_to(-r, hy - r * 1.25, r, hy - r * 1.25, r * 1.02, hy - r * 0.25); c.line_to(r * 1.45, hy - r * 0.2); c.close_path(); fs(c, (0.45, 0.33, 0.2))
    face(c, 0, hy, r, expr, look, mask=(kind == 'thief'), blink=blink, t=t)
    if kind == 'farmer':
        c.new_path(); c.move_to(-r * 0.45, hy + r * 0.32); c.curve_to(-r * 0.2, hy + r * 0.12, r * 0.2, hy + r * 0.12, r * 0.45, hy + r * 0.32); c.curve_to(r * 0.2, hy + r * 0.42, -r * 0.2, hy + r * 0.42, -r * 0.45, hy + r * 0.32)
        fs(c, (0.88, 0.88, 0.9), 5)
    if kind == 'suit':   # fake mustache = disguise
        c.new_path(); c.move_to(-r * 0.4, hy + r * 0.3); c.curve_to(-r * 0.15, hy + r * 0.08, r * 0.15, hy + r * 0.08, r * 0.4, hy + r * 0.3); c.curve_to(r * 0.1, hy + r * 0.22, -r * 0.1, hy + r * 0.22, -r * 0.4, hy + r * 0.3); fs(c, (0.22, 0.14, 0.1), 4)
    if sweat_on:
        sweat(c, r * 0.85, hy - r * 0.45 + (t * 60) % 30, 1.2)
    c.restore()
    return [((-h[0] if flip else h[0]) * s + x, h[1] * s + y) for h in hands], (x, y + hy * s)

def car(c, x, y, s, flip=False, t=0.0, who='panic'):
    c.save(); c.translate(x, y); c.scale(-s if flip else s, s)
    c.new_path(); rrect(c, -230, -150, 460, 110, 40); fs(c, (0.85, 0.2, 0.2))
    c.new_path(); c.move_to(-130, -150); c.curve_to(-110, -250, 110, -250, 150, -150); c.close_path(); fs(c, (0.78, 0.16, 0.16))
    c.new_path(); c.move_to(-100, -158); c.curve_to(-85, -228, 0, -228, 0, -158); c.close_path(); fs(c, (0.7, 0.88, 1.0), 5)
    c.new_path(); c.move_to(18, -158); c.line_to(18, -225); c.curve_to(90, -225, 115, -200, 128, -158); c.close_path(); fs(c, (0.7, 0.88, 1.0), 5)
    # driver head in the back window
    c.save(); c.new_path(); c.move_to(-100, -158); c.curve_to(-85, -228, 0, -228, 0, -158); c.close_path(); c.clip()
    c.new_path(); c.arc(-50, -175, 45, 0, 2 * math.pi); fs(c, SKIN, 5)
    c.new_path(); c.arc(-50, -183, 47, math.pi, 2 * math.pi); c.close_path(); fs(c, (0.14, 0.14, 0.17), 5)
    face(c, -50, -175, 45, who, (-1, 0), mask=True, t=t)
    c.restore()
    for wx in (-140, 140):
        c.new_path(); c.arc(wx, -40, 48, 0, 2 * math.pi); fs(c, (0.15, 0.15, 0.17))
        c.new_path(); c.arc(wx, -40, 20, 0, 2 * math.pi); fs(c, (0.75, 0.75, 0.78), 4)
        c.set_source_rgb(*OUT); c.set_line_width(4); a = -t * 20
        c.move_to(wx, -40); c.line_to(wx + 18 * math.cos(a), -40 + 18 * math.sin(a)); c.stroke()
    c.set_source_rgb(1, 0.95, 0.5); ell(c, 222, -110, 12, 18); c.fill()
    c.restore()

def trashbag(c, x, y, s, rot=0, open_=0.0):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    c.new_path(); c.move_to(-20, -100); c.curve_to(-130, -60, -120, 60, 0, 60); c.curve_to(120, 60, 130, -60, 20, -100); c.close_path(); fs(c, (0.12, 0.14, 0.12))
    c.set_source_rgba(1, 1, 1, 0.15); c.set_line_width(10); c.move_to(-60, -40); c.curve_to(-70, 0, -50, 30, -30, 40); c.stroke()
    if open_ < 0.5:
        c.new_path(); c.move_to(-20, -100); c.line_to(-34, -130); c.line_to(0, -112); c.line_to(34, -130); c.line_to(20, -100); c.close_path(); fs(c, (0.12, 0.14, 0.12), 5)
    c.restore()

def pine(c, x, y, s, col=(0.13, 0.35, 0.22)):
    c.new_path(); c.move_to(x - 8 * s, y); c.line_to(x - 8 * s, y - 40 * s); c.line_to(x + 8 * s, y - 40 * s); c.line_to(x + 8 * s, y); c.close_path(); c.set_source_rgb(0.3, 0.2, 0.12); c.fill()
    for k in range(3):
        w = (70 - k * 16) * s; yy = y - 30 * s - k * 45 * s
        c.new_path(); c.move_to(x - w, yy); c.line_to(x, yy - 80 * s); c.line_to(x + w, yy); c.close_path(); c.set_source_rgb(*col); c.fill()

def bush(c, x, y, s, col=(0.2, 0.5, 0.25)):
    c.new_path()
    for (dx, dy, r) in ((-80, 0, 70), (0, -30, 90), (85, 0, 70), (-30, 10, 70), (40, 10, 70)): c.new_sub_path(); c.arc(x + dx * s, y + dy * s, r * s, 0, 2 * math.pi)
    fs(c, col)

def pop(t, t0, d=0.3): return back(seg(t, t0, t0 + d))

def dust(c, x, y, age, s=1.0, col=(0.85, 0.82, 0.78)):
    """puff of dust that grows and fades over 0.6 s"""
    if not (0 <= age < 0.6): return
    u = age / 0.6
    for k in range(5):
        a = -math.pi + k * math.pi / 4; r = (14 + 30 * u) * s
        c.set_source_rgba(*col, 0.7 * (1 - u)); c.arc(x + math.cos(a) * 60 * u * s, y + math.sin(a) * 25 * u * s - 10 * s, r, 0, 2 * math.pi); c.fill()

def burst(c, x, y, r, word, col=YEL, rot=-0.1, a=1.0):
    c.save(); c.translate(x, y); c.rotate(rot)
    c.new_path()
    for k in range(24):
        rr = r if k % 2 == 0 else r * 0.68; an = k * math.pi / 12
        (c.move_to if k == 0 else c.line_to)(rr * math.cos(an), rr * 0.75 * math.sin(an))
    c.close_path(); fs(c, col, 8, a)
    font(c, 'Anton', r * 0.55); ww = tw(c, word); c.new_path(); c.move_to(-ww / 2, r * 0.2); c.text_path(word)
    c.set_source_rgba(*OUT, a); c.set_line_width(10); c.stroke_preserve(); c.set_source_rgba(1, 1, 1, a); c.fill(); c.restore()

def flies(c, x, y, t, n=3, a=1.0):
    for k in range(n):
        ph = t * (5 + k) + k * 2.1
        fx = x + 110 * math.cos(ph) * (1 + 0.2 * k); fy = y + 60 * math.sin(ph * 1.7)
        c.set_source_rgba(*OUT, a); c.arc(fx, fy, 8, 0, 2 * math.pi); c.fill()
        c.set_source_rgba(1, 1, 1, 0.6 * a); ell(c, fx - 6, fy - 10, 8, 5); c.fill(); ell(c, fx + 6, fy - 10, 8, 5); c.fill()
        c.set_source_rgba(*OUT, 0.35 * a); c.set_line_width(2); c.set_dash([4, 6])
        c.move_to(fx, fy); c.line_to(x + 110 * math.cos(ph - 0.5) * (1 + 0.2 * k), y + 60 * math.sin((ph - 0.5) * 1.7)); c.stroke(); c.set_dash([])

# ------------------------------------------------------------------ the film
