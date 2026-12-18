"""One Clue Case film: 8 narration lines, 8 fixed beats (hook, setup, target, crime, slip, found, caught, question).
Every action lands on the word the narrator says (word times from align.py). Picture, captions and a soft investigation mix."""
import os, sys, math, random, subprocess, re, json
import numpy as np, soundfile as sf
import cairocffi as cairo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import W, H, FPS, clamp, seg, ease, eout, back, lerp, font, tw, text, rrect, timeline, YEL, RED, WHITE
from toon import OUT, LW, SKIN, fs, limb, ell, star, sparkle, diamond, person, car, trashbag, pine, bush, pop, dust, burst, flies
from fx import outline_text, stamp, typed_box, tag, red_circle, xmark, siren, police_tape, vault_door, bars
import objects as O
from align import align
import sound

PALS = [None, {'stripe': (0.55, 0.12, 0.12), 'hat': (0.35, 0.1, 0.1)}, {'stripe': (0.12, 0.25, 0.5), 'hat': (0.1, 0.18, 0.35)}]
GROUND = 1250

def norm(w): return re.sub(r'[^a-z0-9]', '', w.lower())

class Film:
    def __init__(self, ep, vo):
        self.ep, self.vo = ep, vo
        self.lines = [b['line'] for b in ep['beats']]
        self.S, self.D, self.T = timeline(self.lines, vo)
        self.T += 0.6; self.NF = int(self.T * FPS)
        self.cut = self.S[1:] + [self.T + 9]
        self.words = []
        for i, l in enumerate(self.lines):
            ws = l.split(); lens = [len(w) + 1 + (6 if w[-1] in '.?!' else 3 if w[-1] in ',;:' else 0) for w in ws]; tot = sum(lens); acc = 0; row = []
            for w_, ln in zip(ws, lens): row.append((norm(w_), self.S[i] + self.D[i] * acc / tot)); acc += ln
            pth = os.path.join(vo, f'{i:02d}.wav')
            if os.path.exists(pth):
                try:
                    rel, _ = align(l, pth); row = [(x, self.S[i] + r) for (x, _), r in zip(row, rel)]
                except Exception: pass
            self.words.append(row)
        self.crew = max(1, min(3, int(ep.get('crew', 1))))
        self.villain = ep.get('villain', 'thief') if ep.get('villain') in ('thief', 'suit') else 'thief'
        self.finder = ep.get('finder', 'detective') if ep.get('finder') in ('detective', 'farmer', 'suit') else 'detective'
        self.setting = ep.get('setting') if ep.get('setting') in O.SETTINGS else 'vault'
        self.loot = ep.get('loot') if ep.get('loot') in O.LOOT else 'cash'
        self.clue = ep.get('clue') if ep.get('clue') in O.CLUES else 'fingerprint'
        self.sec = [s for s in ep.get('security', []) if s.get('icon') in O.SECURITY][:4] or [{'icon': 'camera', 'label': 'CAMERAS'}, {'icon': 'lock', 'label': 'LOCKS'}, {'icon': 'alarm', 'label': 'ALARMS'}]
        self.items = [x for x in ep.get('found_items', []) if x in O.CLUES and x != self.clue][:2]
        rg = np.random.default_rng(3); self.grain = []
        for k in range(4):
            g = rg.normal(128, 40, (480, 270)).clip(0, 255).astype(np.uint8); sfc = cairo.ImageSurface(cairo.FORMAT_ARGB32, 270, 480)
            buf = np.frombuffer(sfc.get_data(), np.uint8).reshape(480, sfc.get_stride() // 4, 4)
            buf[:, :270, 0] = g; buf[:, :270, 1] = g; buf[:, :270, 2] = g; buf[:, :270, 3] = 255; sfc.mark_dirty(); self.grain.append(sfc)
        self.punch, self.shakes = [], []
        for i in (0, 3, 4, 6): self.punch.append(self.k(i))
        self.shakes = [(self.k(0), 12), (self.k(6), 14), (self.k(4), 8)]

    # ---------- timing
    def w(self, i, word, nth=0):
        hits = [t for (x, t) in self.words[i] if x == norm(word)]
        return hits[min(nth, len(hits) - 1)] if hits else None

    def k(self, i):
        """time of the beat's key word (falls back to 60% into the line)"""
        b = self.ep['beats'][i]; t = self.w(i, b.get('word', '')) if b.get('word') else None
        return t if t is not None else self.S[i] + self.D[i] * 0.6

    def E(self, i): return self.S[i] + self.D[i]
    def label(self, i, default=''): return (self.ep['beats'][i].get('label') or default).upper()[:26]

    # ---------- overlays
    def captions(self, c, t):
        for i, row in enumerate(self.words):
            if self.S[i] - 0.05 <= t < self.S[i] + self.D[i] + 0.2:
                raw = self.lines[i].split()
                k = max([j for j in range(len(row)) if row[j][1] <= t] or [0])
                c0 = (k // 2) * 2; chunk = [w.upper() for w in raw[c0:c0 + 2]]
                font(c, 'Anton', 92); ws = [tw(c, w + ' ') for w in chunk]; T = sum(ws)
                sc = min(1.0, 980 / max(1, T)) * (1 + 0.07 * (1 - eout(seg(t, row[k][1], row[k][1] + 0.12))))
                c.save(); c.translate(W / 2, 1680); c.scale(sc, sc); x = -T / 2
                for j, w in enumerate(chunk):
                    c.new_path(); c.move_to(x, 0); c.text_path(w); c.set_source_rgb(0, 0, 0); c.set_line_width(16); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
                    c.set_source_rgb(*(YEL if c0 + j == k else WHITE)); c.fill(); x += ws[j]
                c.restore(); return

    def top(self, c, t):
        g = cairo.LinearGradient(0, 0, 0, 300); g.add_color_stop_rgba(0, 0, 0, 0, 0.55); g.add_color_stop_rgba(1, 0, 0, 0, 0); c.set_source(g); c.rectangle(0, 0, W, 300); c.fill()
        font(c, 'Courier Prime', 30, True); s = 'CASE FILE  ' + str(self.ep.get('number', 1)).zfill(3); w = tw(c, s) + 40
        c.set_source_rgba(*RED, 0.95); rrect(c, W / 2 - w / 2, 64, w, 52, 6); c.fill()
        if int(t * 2) % 2: c.set_source_rgba(1, 1, 1, 1); c.arc(W / 2 - w / 2 + 22, 90, 7, 0, 2 * math.pi); c.fill()
        text(c, s, W / 2 + 8, 101, 30, WHITE, 'Courier Prime', bold=True)
        title = self.ep.get('title', 'THE CASE').upper(); font(c, 'Anton', 88); sz = min(88, 88 * 980 / max(1, tw(c, title)))
        outline_text(c, title, W / 2, 205, sz)

    def frame(self, c, t):
        S = self.S; i = 0
        for k_, s in enumerate(S):
            if t >= s - 0.05: i = k_
        nxt = self.cut[i] - 0.05 if i < len(S) - 1 else 1e9
        u = ease(seg(t, nxt - 0.25, nxt)) if i < len(S) - 1 else 0
        z = 1 + 0.035 * seg(t, S[i], self.cut[i]) + sum(0.045 * math.exp(-(t - te) * 7) for te in self.punch if 0 <= t - te < 1.2)
        shake = sum(a * (1 - seg(t, t0, t0 + 0.3)) for t0, a in self.shakes if t0 <= t < t0 + 0.3)
        if u > 0:
            c.save(); c.translate(-u * W, 0); self.scene(c, i, t); c.restore()
            c.save(); c.translate((1 - u) * W, 0); self.scene(c, i + 1, t); c.restore()
        else:
            rr = random.Random(int(t * 60))
            c.save(); c.translate(W / 2 + rr.uniform(-shake, shake), H / 2 + rr.uniform(-shake, shake)); c.scale(z, z); c.translate(-W / 2, -H / 2)
            self.scene(c, i, t); c.restore()
        g = cairo.RadialGradient(W / 2, H / 2, 450, W / 2, H / 2, 1200); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.5)
        c.set_source(g); c.paint()
        c.save(); c.scale(4, 4); c.set_source_surface(self.grain[int(t * 12) % 4], 0, 0); c.get_source().set_filter(cairo.FILTER_NEAREST)
        c.set_operator(cairo.OPERATOR_OVERLAY); c.paint_with_alpha(0.07); c.restore()
        self.top(c, t); self.captions(c, t)

    def scene(self, c, i, t):
        c.save(); c.rectangle(0, 0, W, H); c.clip()
        [self.s0, self.s1, self.s2, self.s3, self.s4, self.s5, self.s6, self.s7][i](c, t)
        c.restore()

    def dim(self, c, a):
        c.set_source_rgba(0, 0, 0, a); c.paint()

    def thieves(self, c, t, y, expr, scale=1.0, enter=None, props=None, look=None):
        xs = {1: [W / 2], 2: [360, 720], 3: [270, W / 2, 810]}[self.crew]; heads = []
        for k, x in enumerate(xs):
            pk = back(seg(t, enter + k * 0.1, enter + 0.4 + k * 0.1)) if enter is not None else 1
            if pk <= 0: heads.append(None); continue
            sc = scale * (1.05 if (self.crew == 3 and k == 1) or self.crew == 1 else 0.92)
            lk = look or (math.sin(t * 1.7 + k * 2) * 0.7, -0.2)
            pr = (props or {}).get(k)
            hands, head = person(c, x, lerp(H + 600, y, pk), sc, self.villain, expr if isinstance(expr, str) else expr[k], lk,
                                 arms=(0.3, 2.6) if pr == 'diamond' else (0.25, -0.25), prop=pr, t=t + k, pal=PALS[k] if self.villain == 'thief' else None, flip=k == len(xs) - 1 and len(xs) > 1)
            heads.append(head)
        return xs, heads

    # ---------------------------------------------------------------- beats
    def s0(self, c, t):   # hook: crew shows the loot, the clue drops on them, bars slam
        i = 0; S, kt, E = self.S[i], self.k(i), self.E(i)
        O.backdrop(c, self.setting, W, H, t, ground=GROUND); self.dim(c, 0.45)
        g = cairo.RadialGradient(W / 2, 700, 30, W / 2, 700, 420); g.add_color_stop_rgba(0, 1, 0.85, 0.4, 0.55); g.add_color_stop_rgba(1, 1, 0.85, 0.4, 0); c.set_source(g); c.paint()
        O.draw(c, self.loot, W / 2, 700 + 12 * math.sin(t * 2), 1.9 * pop(t, S, 0.35), t=t)
        p = pop(t, S + 0.25, 0.25)
        if p > 0:
            lb = self.label(i, 'THE PERFECT CRIME'); font(c, 'Anton', 58); w = tw(c, lb) + 70
            c.save(); c.translate(W / 2, 420); c.rotate(-0.05); c.scale(p, p); c.new_path(); rrect(c, -w / 2, -62, w, 100, 14); fs(c, RED)
            text(c, lb, 0, 22, 58, WHITE, 'Anton'); c.restore()
        bonk = t > kt
        xs, heads = self.thieves(c, t, 1500, 'shock' if bonk else 'grin', enter=S + 0.1)
        hd = heads[len(heads) // 2] or (W / 2, 1000); ht = hd[1] - 110
        if t > kt - 0.55:
            q = seg(t, kt - 0.55, kt); yy = lerp(-150, ht, q * q) if t < kt else ht - 140 * math.sin(seg(t, kt, kt + 0.45) * math.pi) + 320 * seg(t, kt + 0.45, kt + 0.8)
            O.draw(c, self.clue, hd[0] + 120 * seg(t, kt, kt + 0.8), yy, 0.7, t=t)
        if bonk:
            for k_ in range(5):
                an = t * 5 + k_ * 2 * math.pi / 5; c.set_source_rgb(*YEL); star(c, hd[0] + 150 * math.cos(an), ht + 30 + 40 * math.sin(an), 24); c.fill()
            pb = pop(t, kt, 0.18) * (1 - seg(t, E - 0.5, E - 0.2))
            if pb > 0: burst(c, hd[0] + 240, ht - 40, 150 * pb, 'BONK!', (1, 0.5, 0.2), 0.15)
        tb = max(kt + 0.6, E - 0.45)
        if t > tb:
            bars(c, lerp(-1700, 0, eout(seg(t, tb, tb + 0.25))), top=820, length=900); siren(c, t, seg(t, tb, tb + 0.2))

    def s1(self, c, t):   # setup: place card, the villain walks in (disguised if needed)
        i = 1; S, kt, E = self.S[i], self.k(i), self.E(i)
        O.backdrop(c, self.setting, W, H, t, lt=t - S, ground=GROUND)
        typed_box(c, self.ep.get('place', 'UNKNOWN').upper()[:22], W / 2, 400, 46, seg(t, S + 0.1, S + 1.3), sub=str(self.ep.get('year', '')))
        disguise = bool(self.ep.get('disguise'))
        kind = 'suit' if disguise else self.villain
        arrive = clamp((t - S) / max(0.8, (kt - S)))
        x = lerp(-200, W / 2, eout(arrive)); walking = arrive < 1
        hands, head = person(c, x, 1560, 1.25, kind, 'wink' if t > kt else 'smirk', (1, -0.1), walk=(t * 9) if walking else None,
                             arms=(0.3, -0.3), prop='briefcase' if disguise else 'sack', t=t)
        p = seg(t, kt, kt + 0.25)
        if p > 0: stamp(c, self.label(i, 'UNDERCOVER'), W / 2, 620, 92, RED, p, -0.08)
        if t > kt: sparkle(c, head[0] + 140, head[1] - 60, 30 * abs(math.sin(t * 6)), 0.9)

    def target(self, c, cx, cy, t, glow=0.0):
        st = self.setting
        if st in ('vault', 'bank'): vault_door(c, cx, cy, 300, t * 0.6, glow=glow)
        elif st == 'museum':
            O.draw(c, 'painting', cx, cy, 2.6, t=t)
            c.set_source_rgb(0.7, 0.1, 0.12); c.set_line_width(14); c.move_to(cx - 330, cy + 300); c.curve_to(cx - 150, cy + 360, cx + 150, cy + 360, cx + 330, cy + 300); c.stroke()
        elif st == 'online': O.draw(c, 'laptop', cx, cy, 2.6, t=t)
        else: O.draw(c, 'safe', cx, cy, 2.6, t=t)

    def s2(self, c, t):   # target + security layers pop around it, then "UNBREAKABLE"
        i = 2; S, kt, E = self.S[i], self.k(i), self.E(i)
        g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, 0.08, 0.1, 0.16); g.add_color_stop_rgb(1, 0.02, 0.03, 0.05); c.set_source(g); c.paint()
        cx, cy = W / 2, 900
        self.target(c, cx, cy, t, glow=0.4)
        n = len(self.sec); t_end = max(S + 0.6, min(kt, E - 0.4)) if kt > S + 0.8 else E - 0.4
        for j, sc in enumerate(self.sec):
            tj = self.w(i, sc.get('word', '')) or (S + 0.25 + (t_end - S - 0.25) * j / max(1, n))
            an = -math.pi / 2 + (j - (n - 1) / 2) * 0.9; ox, oy = cx + 400 * math.cos(an + math.pi / 2) * (1 if j % 2 else -1), cy - 380 + j * 230
            ox = 190 if j % 2 == 0 else W - 190
            p = pop(t, tj, 0.3)
            if p > 0:
                c.save(); c.translate(ox, oy); c.scale(p, p)
                c.new_path(); c.arc(0, 0, 105, 0, 2 * math.pi); fs(c, WHITE); O.draw(c, sc['icon'], 0, -5, 0.68, t=t)
                lb = sc.get('label', '').upper()[:12]
                if lb:
                    font(c, 'Anton', 34); w = tw(c, lb) + 26; c.new_path(); rrect(c, -w / 2, 98, w, 50, 10); fs(c, (0.08, 0.08, 0.1), 5); text(c, lb, 0, 136, 34, YEL, 'Anton')
                c.restore()
        p = seg(t, kt, kt + 0.25)
        if p > 0 and kt < E - 0.2: stamp(c, self.label(i, 'UNBREAKABLE'), W / 2, 1420, 110, RED, p, -0.06)

    def s3(self, c, t):   # crime: loot flies into the sacks, counter, then GONE
        i = 3; S, kt, E = self.S[i], self.k(i), self.E(i)
        O.backdrop(c, self.setting, W, H, t, ground=GROUND); self.dim(c, 0.35)
        c.set_source_rgba(0, 0, 0, 0.25); c.paint()
        src = (W / 2, 560)
        O.draw(c, self.loot, src[0], src[1], 1.4, t=t)
        props = {k: 'sack' for k in range(self.crew)}
        xs, heads = self.thieves(c, t, 1560, 'grin', scale=0.95, props=props)
        t0, t1 = S + 0.3, max(S + 1.2, kt)
        for j in range(16):
            tj = t0 + (t1 - t0) * j / 16; q = seg(t, tj, tj + 0.55)
            if 0 < q < 1:
                tx = xs[j % len(xs)] + 70; ty = 1560 - 250
                x = lerp(src[0], tx, q); y = lerp(src[1], ty, q) - 260 * math.sin(q * math.pi)
                O.draw(c, self.loot if self.loot not in ('painting', 'data') else 'cash', x, y, 0.35, t=t)
        amt = str(self.ep.get('amount', '')).upper()[:18]
        if amt:
            p = pop(t, kt - 0.05, 0.3)
            if p > 0:
                c.save(); c.translate(W / 2, 900); c.scale(p, p); font(c, 'Anton', 120); w = tw(c, amt) + 80
                c.new_path(); rrect(c, -w / 2, -110, w, 150, 20); c.set_source_rgba(0, 0, 0, 0.75); c.fill(); outline_text(c, amt, 0, 10, 120, (0.4, 1, 0.5), 12); c.restore()
        p = seg(t, E - 0.35, E - 0.1)
        if p > 0: stamp(c, self.label(i, 'GONE'), W / 2, 1150, 130, RED, p, -0.1)

    def s4(self, c, t):   # the slip: getaway car, the clue flies out, MISTAKE
        i = 4; S, kt, E = self.S[i], self.k(i), self.E(i)
        lt = t - S; O.backdrop(c, 'street', W, H, t, lt=lt * 3, ground=GROUND)
        cx = lerp(-300, W + 400, seg(t, S, E + 0.2)) if t < kt else lerp(-300, W + 400, seg(kt, S, E + 0.2)) + (t - kt) * 500
        car(c, cx, 1450, 1.15, t=t, who='panic' if t > kt - 0.4 else 'grin')
        for k_ in range(3): dust(c, cx - 260 - k_ * 60, 1440, (t * 3 + k_ * 0.3) % 1, 1.0)
        if t > kt:
            q = seg(t, kt, kt + 0.7); x0 = lerp(-300, W + 400, seg(kt, S, E + 0.2)) - 60
            x = lerp(x0, x0 - 260, q); y = lerp(1250, 1480, q) - 280 * math.sin(q * math.pi)
            ox, oy = (x, y) if q < 1 else (x0 - 260, 1480)
            O.draw(c, self.clue, ox, oy, 0.75, t=t)
            if q >= 1:
                red_circle(c, ox, oy, 150, 120, seg(t, kt + 0.7, kt + 1.1))
                stamp(c, self.label(i, 'MISTAKE'), W / 2, 820, 120, RED, seg(t, kt + 0.75, kt + 1.0), -0.08)
            if self.clue == 'sandwich' and q >= 1: flies(c, ox, oy - 60, t)

    def s5(self, c, t):   # found: someone finds the clue; the items pop out; red circle on the clue
        i = 5; S, kt, E = self.S[i], self.k(i), self.E(i)
        g = cairo.LinearGradient(0, 0, 0, GROUND); g.add_color_stop_rgb(0, 0.55, 0.75, 0.9); g.add_color_stop_rgb(1, 0.85, 0.9, 0.85); c.set_source(g); c.paint()
        for k_ in range(6): pine(c, 80 + k_ * 190, GROUND + 20, 1.0 + 0.2 * (k_ % 2))
        c.set_source_rgb(0.35, 0.55, 0.28); c.rectangle(0, GROUND, W, H); c.fill()
        for k_ in range(4): bush(c, 120 + k_ * 280, GROUND + 60, 0.9)
        x = lerp(-200, 300, eout(seg(t, S, S + 1.2)))
        person(c, x, 1600, 1.1, self.finder, 'curious' if t < kt else 'shock', (1, 0.3), walk=(t * 9) if t < S + 1.2 else None, arms=(0.3, 2.2), prop='magnifier', t=t)
        things = self.items + [self.clue]; n = len(things); tk = []
        for j, th in enumerate(things):
            wd = (self.ep['beats'][i].get('item_words') or [None] * 3)
            tj = self.w(i, wd[j]) if j < len(wd) and wd[j] else None
            tj = tj or (kt if th == self.clue else S + 0.9 + (kt - S - 0.9) * (j + 1) / (n + 0.5))
            tk.append(tj)
            px, py = 640 + j * 190, 1440 - (j % 2) * 150
            if th == self.clue: px, py = 720, 1100
            p = pop(t, tj, 0.3)
            if p > 0:
                if th == self.clue:
                    g = cairo.RadialGradient(px, py, 10, px, py, 260); g.add_color_stop_rgba(0, 1, 0.95, 0.6, 0.6 * p); g.add_color_stop_rgba(1, 1, 0.95, 0.6, 0); c.set_source(g); c.arc(px, py, 260, 0, 2 * math.pi); c.fill()
                O.draw(c, th, px, py, (1.1 if th == self.clue else 0.6) * p, t=t)
                tag(c, px + 90, py + 110, str(j + 1), seg(t, tj + 0.1, tj + 0.4))
        red_circle(c, 720, 1100, 220, 170, seg(t, kt + 0.15, kt + 0.6))
        lb = self.label(i, '')
        if lb: stamp(c, lb, W / 2, 620, 96, RED, seg(t, kt + 0.4, kt + 0.65), -0.07)

    def s6(self, c, t):   # caught: the clue is matched, bars slam on the villain
        i = 6; S, kt, E = self.S[i], self.k(i), self.E(i)
        g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, 0.05, 0.12, 0.2); g.add_color_stop_rgb(1, 0.02, 0.04, 0.08); c.set_source(g); c.paint()
        c.set_source_rgba(0.3, 0.8, 1, 0.08); c.set_line_width(2)
        for k_ in range(0, W, 60): c.move_to(k_, 0); c.line_to(k_, H)
        for k_ in range(0, H, 60): c.move_to(0, k_); c.line_to(W, k_)
        c.stroke()
        O.evidence_bag(c, 300, 700, 1.0 * pop(t, S, 0.3), self.clue, t=t)
        tm = S + 0.25 * self.D[i]
        if t > S + 0.3:
            sy = 560 + 300 * (0.5 + 0.5 * math.sin((t - S) * 5)) if t < tm + 0.5 else None
            if sy: c.set_source_rgba(0.3, 1, 0.6, 0.8); c.set_line_width(6); c.move_to(120, sy); c.line_to(480, sy); c.stroke()
        hands, head = person(c, 780, 1500, 1.05, self.villain, 'shock' if t > tm + 0.5 else 'smirk', (-1, -0.2), t=t, sweat_on=t > tm + 0.5, pal=PALS[0])
        p = pop(t, tm + 0.5, 0.25)
        if p > 0:
            c.save(); c.translate(530, 640); c.scale(p, p); c.new_path(); rrect(c, -170, -50, 340, 90, 14); fs(c, (0.2, 0.8, 0.4))
            text(c, self.label(i, 'MATCH'), 0, 22, 56, WHITE, 'Anton'); c.restore()
            c.set_source_rgba(0.2, 0.8, 0.4, 0.9 * p); c.set_line_width(8); c.set_dash([18, 12]); c.move_to(430, 700); c.line_to(head[0] - 60, head[1]); c.stroke(); c.set_dash([])
        if t > kt - 0.1:
            bars(c, lerp(-1700, 0, eout(seg(t, kt - 0.1, kt + 0.15))), top=880, length=900); siren(c, t, seg(t, kt, kt + 0.2))
        sen = str(self.ep.get('sentence', '')).upper()[:20]
        if sen: stamp(c, sen, W / 2, 1180, 110, RED, seg(t, kt + 0.3, kt + 0.55), -0.08)

    def s7(self, c, t):   # question for the comments
        i = 7; S, kt, E = self.S[i], self.k(i), self.E(i)
        g = cairo.LinearGradient(0, 0, 0, 1000); g.add_color_stop_rgb(0, 0.04, 0.05, 0.14); g.add_color_stop_rgb(1, 0.13, 0.12, 0.27); c.set_source(g); c.paint()
        rr = random.Random(2)
        for k_ in range(60): c.set_source_rgba(1, 1, 1, 0.35 + 0.35 * math.sin(t * 3 + k_)); c.arc(rr.uniform(0, W), rr.uniform(0, 950), rr.uniform(1.5, 3.5), 0, 2 * math.pi); c.fill()
        c.set_source_rgb(0.12, 0.22, 0.15); c.move_to(0, 1000); c.curve_to(400, 930, 700, 1040, W, 960); c.line_to(W, 1100); c.line_to(0, 1100); c.fill()
        c.set_source_rgb(0.3, 0.21, 0.13); c.rectangle(0, 1080, W, H); c.fill()
        cx, cy = W / 2, 1380
        g = cairo.RadialGradient(cx, cy, 20, cx, cy, 340); g.add_color_stop_rgba(0, 0.6, 0.95, 1, 0.45); g.add_color_stop_rgba(1, 0.6, 0.95, 1, 0); c.set_source(g); c.arc(cx, cy, 340, 0, 2 * math.pi); c.fill()
        O.draw(c, self.loot, cx, cy + 10 * math.sin(t * 2), 1.3, t=t)
        for k_ in range(4): sparkle(c, cx - 180 + 120 * k_, cy - 150 + 30 * math.sin(t * 3 + k_), 22 * abs(math.sin(t * 5 + k_)), 0.9)
        lb = self.label(i, '')
        if lb: stamp(c, lb, W / 2, 560, 104, RED, seg(t, S + 0.2, S + 0.45), -0.08)
        for k_, (qx, qy) in enumerate(((170, 820), (910, 760), (240, 1180), (860, 1150))):
            pp = pop(t, kt + 0.1 + k_ * 0.12)
            if pp > 0: c.save(); c.translate(qx, qy + 12 * math.sin(t * 4 + k_)); c.scale(pp, pp); outline_text(c, '?', 0, 40, 130, YEL, 14); c.restore()
        p = pop(t, kt - 0.05, 0.3)
        if p > 0:
            c.save(); c.translate(W / 2, 800); c.scale(p, p); c.new_path(); rrect(c, -420, -95, 840, 200, 26); c.set_source_rgba(0, 0, 0, 0.75); c.fill()
            outline_text(c, 'COMMENT YOUR GUESS', 0, 30, 84, YEL, 12); c.restore()
            outline_text(c, 'NEXT CASE TOMORROW', W / 2, 990, 56, WHITE, 10, clamp((t - kt - 0.8) * 3))

    # ---------------------------------------------------------------- sound
    def audio(self, path):
        S = self.S; k = self.k; E = self.E; mx = sound.Mixer(self.T); f = mx.sfx
        self.bed(mx)
        for c_ in self.cut[:-1]: f(c_ - 0.25, 'whoosh', 0.12)
        f(S[0] + 0.1, 'pop', 0.35); f(S[0] + 0.25, 'stamp', 0.35); f(k(0) - 0.55, 'whistle', 0.4); f(k(0), 'boing', 0.45)
        tb = max(k(0) + 0.6, E(0) - 0.45); f(tb, 'bars', 0.45); mx.sting(tb, 'hit')
        for q in range(14): f(S[1] + 0.1 + q * 0.06, 'clunk', 0.1)
        q = 0
        while S[1] + (q + 0.5) * 0.35 < k(1): f(S[1] + (q + 0.5) * 0.35, 'step', 0.45); q += 1
        f(k(1), 'stamp', 0.4); f(k(1) + 0.05, 'twinkle', 0.4)
        f(S[2] + 0.1, 'creak', 0.3)
        n = len(self.sec); t_end = max(S[2] + 0.6, min(k(2), E(2) - 0.4)) if k(2) > S[2] + 0.8 else E(2) - 0.4
        for j, sc in enumerate(self.sec): f((self.w(2, sc.get('word', '')) or (S[2] + 0.25 + (t_end - S[2] - 0.25) * j / max(1, n))) - 0.05, 'clunk', 0.5)
        if k(2) < E(2) - 0.2: f(k(2), 'stamp', 0.45); f(k(2), 'scan', 0.3)
        t0, t1 = S[3] + 0.3, max(S[3] + 1.2, k(3))
        for j in range(16): f(t0 + (t1 - t0) * j / 16, 'clank', 0.3); f(t0 + (t1 - t0) * j / 16 + 0.5, 'clink', 0.4)
        f(k(3), 'tada', 0.4); f(E(3) - 0.3, 'stamp', 0.5); mx.sting(E(3) - 0.3, 'hit')
        f(S[4], 'engine', 0.6); f(k(4) - 0.4, 'screech', 0.3); f(k(4) - 0.05, 'gasp', 0.55); f(k(4), 'whoosh', 0.35); f(k(4) + 0.7, 'thud', 0.5); f(k(4) + 0.8, 'stamp', 0.45)
        q = 0
        while S[5] + (q + 0.5) * 0.35 < S[5] + 1.2: f(S[5] + (q + 0.5) * 0.35, 'step', 0.45); q += 1
        f(S[5] + 0.9, 'rustle', 0.4); f(k(5) - 0.05, 'tada', 0.6); f(k(5) + 0.2, 'paper', 0.4)
        f(S[6] + 0.35, 'scan', 0.6); tm = S[6] + 0.25 * self.D[6]; f(tm + 0.5, 'ding', 0.6); f(k(6) - 0.1, 'bars', 0.55); mx.sting(k(6), 'hit')
        if self.ep.get('sentence'): f(k(6) + 0.3, 'stamp', 0.45)
        f(S[7] + 0.2, 'stamp', 0.4); f(k(7), 'pop', 0.4); f(S[7] + 0.3, 'shimmer', 0.4)
        tracks = []
        for i in range(len(self.lines)):
            pth = os.path.join(self.vo, f'{i:02d}.wav')
            if os.path.exists(pth):
                a, sr = sf.read(pth, dtype='float32'); tracks.append((S[i], a if a.ndim == 1 else a.mean(1), sr))
        self.master(mx, tracks, path)

    def bed(self, mx):
        n = mx.n; t = np.arange(n) / sound.SR
        drone = sum(sound.lp(sound.saw(f, n) + sound.saw(f * 1.004, n, 0.37), 0.02) for f in (73.42, 110.0))
        drone *= (0.6 + 0.4 * np.sin(2 * np.pi * 0.05 * t)).astype(np.float32); mx.mus += drone * 0.05
        beat = 60 / 92; b = 0
        while b * beat < self.T - 1.0:
            t0 = b * beat; fast = self.S[3] <= t0 < self.S[5]
            q = np.arange(int(0.25 * sound.SR)) / sound.SR
            if b % 2 == 0 or fast: mx.put(mx.mus, t0, np.sin(2 * np.pi * (48 + 40 * np.exp(-q * 25)) * q) * np.exp(-q * 12) * 0.35)
            qq = np.arange(int(0.03 * sound.SR)) / sound.SR
            mx.put(mx.mus, t0 + beat / 2, sound.hp(sound.noise(len(qq), b), 0.5) * np.exp(-qq * 120) * 0.05)
            if b % 4 == 0: mx.put(mx.mus, t0, sound.ks([293.7, 349.2, 440.0, 415.3][(b // 4) % 4], 1.4, 0.995, 0.4, b) * 0.12)
            b += 1

    def master(self, mx, tracks, path):
        SR = sound.SR; n = mx.n; vo = np.zeros(n, np.float32)
        for t0, a, sr in tracks:
            if sr != SR: a = np.interp(np.arange(0, len(a), sr / SR), np.arange(len(a)), a).astype(np.float32)
            mx.put(vo, t0, a)
        vo = sound.hp(vo, 0.01)
        speech = np.convolve(np.abs(vo), np.ones(2200) / 2200, 'same') > 0.01
        vo *= 0.14 / (np.sqrt(np.mean(vo[speech] ** 2)) + 1e-9); vo = np.tanh(vo / 0.45) * 0.45
        bed = sound.reverb(mx.mus, 1.6, 0.25); fx = sound.reverb(mx.fx, 0.9, 0.15)
        bed *= 0.14 * 10 ** (-20 / 20) / (np.sqrt(np.mean(bed ** 2)) + 1e-9)
        envv = np.convolve(np.abs(vo), np.ones(3000) / 3000, 'same'); duck = 1 - 0.5 * np.clip(envv * 18, 0, 1)
        fx *= 0.3 / (np.max(np.abs(fx)) + 1e-9)
        mix = vo + bed * duck + fx * (1 - 0.35 * np.clip(envv * 18, 0, 1))
        tt = np.arange(n) / SR; mix *= np.clip(tt / 0.04, 0, 1) * np.clip((self.T - tt) / 0.8, 0, 1)
        mix = mix * (0.89 / (np.max(np.abs(mix)) + 1e-9))
        sf.write(path, mix.astype(np.float32), SR, subtype='PCM_16')

def render(ep, vo, out, still=None):
    film = Film(ep, vo)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    if still:
        outs = []
        for ts in still:
            c.save(); c.set_source_rgb(0, 0, 0); c.paint(); film.frame(c, ts); c.restore(); p = f'{out}_{ts}.png'; surf.write_to_png(p); outs.append(p)
        return film, outs
    wav = out + '.wav'; film.audio(wav); tmp = out + '.tmp.mp4'
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-i', wav, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                           '-shortest', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    for fr in range(film.NF):
        c.save(); c.set_source_rgb(0, 0, 0); c.paint(); film.frame(c, fr / FPS); c.restore(); surf.flush(); ff.stdin.write(bytes(surf.get_data()))
    ff.stdin.close()
    if ff.wait() != 0: raise RuntimeError('ffmpeg failed')
    os.replace(tmp, out + '.mp4'); os.remove(wav)
    return out + '.mp4', film.T

def probe(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path], capture_output=True, text=True)
    try: return float(r.stdout.strip()), 0
    except Exception: return 0.0, 0
