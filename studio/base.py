"""Shared helpers: canvas size, easing, text, timeline."""
import os, math
import soundfile as sf
import cairocffi as cairo

W, H, FPS, SR = 1080, 1920, 30, 24000
LEAD, GAP, TAIL = 0.35, 0.28, 1.8
RED = (0.86, 0.16, 0.14); WHITE = (1, 1, 1); INK = (0.11, 0.1, 0.09); YEL = (1, 0.82, 0.2)
CYAN = (0.25, 0.9, 1.0); GREEN = (0.3, 1.0, 0.55)

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def seg(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
def ease(u): u = clamp(u); return u * u * (3 - 2 * u)
def eout(u): u = clamp(u); return 1 - (1 - u) ** 3
def back(u):
    u = clamp(u); s = 1.7; u -= 1; return u * u * ((s + 1) * u + s) + 1
def lerp(a, b, u): return a + (b - a) * u

def font(c, name, size, bold=False):
    c.select_font_face(name, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)

def tw(c, s): return c.text_extents(s)[4]

def text(c, s, x, y, size, col=WHITE, name='Anton', align='c', alpha=1.0, bold=False, track=0):
    font(c, name, size, bold)
    w = tw(c, s) + track * max(0, len(s) - 1)
    x0 = x - w / 2 if align == 'c' else (x - w if align == 'r' else x)
    c.set_source_rgba(*col, alpha)
    if track:
        for ch in s:
            c.move_to(x0, y); c.show_text(ch); x0 += tw(c, ch) + track
    else:
        c.move_to(x0, y); c.show_text(s)
    return w

def rrect(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def wrap(c, s, maxw):
    out, cur = [], ''
    for w in s.split():
        t = (cur + ' ' + w).strip()
        if tw(c, t) > maxw and cur: out.append(cur); cur = w
        else: cur = t
    if cur: out.append(cur)
    return out

def surf_from(arr):
    """uint8 HxWx3 -> cairo surface"""
    h, w = arr.shape[:2]
    a = np.zeros((h, w, 4), np.uint8); a[..., 0] = arr[..., 2]; a[..., 1] = arr[..., 1]; a[..., 2] = arr[..., 0]; a[..., 3] = 255
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    np.frombuffer(s.get_data(), np.uint8).reshape(h, s.get_stride() // 4, 4)[:, :w] = a
    s.mark_dirty(); return s

def noise_tex(w, h, base, amt, seed, blur=1):
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, (h // blur + 1, w // blur + 1)).astype(np.float32)
    n = np.kron(n, np.ones((blur, blur), np.float32))[:h, :w]
    fine = rng.normal(0, 1, (h, w)).astype(np.float32)
    v = 0.6 * n + 0.4 * fine
    arr = np.clip(np.array(base, np.float32)[None, None] * 255 * (1 + amt * v[..., None]), 0, 255).astype(np.uint8)
    return surf_from(arr)

# ------------------------------------------------------------------ timeline / audio
def timeline(lines, vo):
    d = []
    for i, l in enumerate(lines):
        p = os.path.join(vo, f'{i:02d}.wav')
        d.append(sf.info(p).duration if os.path.exists(p) else max(1.5, len(l.split()) / 2.8))
    S, t = [], LEAD
    for x in d: S.append(t); t += x + GAP
    return S, d, t - GAP + TAIL

