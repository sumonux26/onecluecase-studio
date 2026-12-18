"""Rough word timing from the narration audio: long pauses anchor the punctuation, syllables share the rest."""
import re, numpy as np, soundfile as sf

def syl(w):
    w = w.lower()
    if re.search(r'\d', w): return 1.3 * len(re.sub(r'\D', '', w))
    core = re.sub(r'[^A-Za-z]', '', w)
    if len(core) > 1 and core.isupper(): return len(core)
    w = re.sub(r'[^a-z]', '', w)
    n = len(re.findall(r'[aeiouy]+', w)) - (1 if w.endswith('e') and not w.endswith('le') and len(w) > 3 else 0)
    return max(1, n)

def align(line, wav):
    a, sr = sf.read(wav)
    if a.ndim > 1: a = a.mean(1)
    hop = int(sr * 0.01); e = np.array([np.sqrt(np.mean(a[k:k + hop] ** 2)) for k in range(0, len(a) - hop, hop)])
    sil = e < e.max() * 0.04; dur = len(a) / sr
    gaps = []; k = 0
    while k < len(sil):
        if sil[k]:
            j = k
            while j < len(sil) and sil[j]: j += 1
            if j - k >= 6 and k > 5 and j < len(sil) - 5: gaps.append((k / 100, j / 100))
            k = j
        else: k += 1
    words = line.split()
    breaks = [i for i, w in enumerate(words[:-1]) if w[-1] in ',.?!;:']
    sy = [syl(w) + (2 if w[-1] in '.?!' else 1 if w[-1] in ',;:' else 0) for w in words]; tot = sum(sy)
    cum = np.cumsum(sy) / tot * dur                    # expected end time of every word
    use = []; last = -1
    for bi, b in enumerate(breaks):
        exp_t = cum[b]; best = None
        for gi, g in enumerate(gaps):
            if gi <= last: continue
            if len(gaps) - gi < len(breaks) - bi: break  # leave enough gaps for the later breaks
            sc = abs((g[0] + g[1]) / 2 - exp_t) - 1.5 * (g[1] - g[0])
            if best is None or sc < best[0]: best = (sc, gi)
        if best is None: use = []; break
        last = best[1]; use.append(gaps[best[1]])
    if len(use) != len(breaks): use, breaks = [], []
    # segments of words and their time spans
    bounds = [0] + [b + 1 for b in breaks] + [len(words)]
    spans = []; t0 = 0.0
    for gi in range(len(bounds) - 1):
        t1 = use[gi][0] if gi < len(use) else dur
        spans.append((bounds[gi], bounds[gi + 1], t0, t1)); t0 = use[gi][1] if gi < len(use) else dur
    out = []
    for (i0, i1, s, e_) in spans:
        ws = [syl(w) for w in words[i0:i1]]; tot = sum(ws); acc = 0
        for w in ws: out.append(s + (e_ - s) * acc / tot); acc += w
    return out, dur
