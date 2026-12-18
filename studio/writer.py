"""Writes one One Clue Case episode with Gemini: a fact check (Google Search grounded when available), then 8 narration lines
mapped onto the 8 fixed beats, plus the HalfTheMan-style thumbnail words and a story title. Checked against what the engine can draw."""
import json, re
import gemini
import objects as O

FACTS = """Research this real case and give a short, accurate fact sheet (plain text, max 180 words):
{topic}
Include: where and when, who did it, what was stolen or done, how much it was worth, the security or plan,
the ONE small mistake or clue that gave them away (or the key clue if never solved), how they were found, the outcome (sentence) and anything still unknown.
Only facts you are confident about; mark anything uncertain with (uncertain)."""

RULES = """You write one episode of ONE CLUE CASE: a 45-55 second vertical cartoon Short about a REAL crime (heists, frauds, thefts, hacks)
where one tiny mistake or clue cracked the case. Calm British narrator, simple English for phone viewers worldwide. Family-friendly cartoon tone:
no gore, no weapons details, no victims' suffering, never glorify crime. Stick to the facts below; never invent names, numbers or events.

Case: {topic}
Fact sheet:
{facts}
{notes}
The film has 8 fixed beats, one narration line each (together 95-125 words; each line 8-20 words):
 1 hook   - the most surprising contrast in one line (e.g. "This gang beat the safest vault on Earth. Then a sandwich sent them to prison.")
 2 setup  - where and when, who, and how they got in or prepared
 3 target - what they went after and the security around it (name 3-4 security things)
 4 crime  - how it was done and how much was taken
 5 slip   - the tiny mistake, said in a way that makes the viewer lean in
 6 found  - who found the clue and what was there
 7 caught - how the clue matched them and what happened (arrest, sentence)
 8 question - an open question for the comments (e.g. "But most of the diamonds were never found. Where would you hide them?")

Return ONLY one JSON object (no markdown):
{{
 "title": "on-screen case name, 2-4 words UPPERCASE, max 22 chars, e.g. THE SANDWICH HEIST",
 "thumb_words": ["ONE word, WHITE", "ONE word, RED, ends with a period"]  (2 short punchy words for the thumbnail, e.g. ["ONE", "BITE."], ["ONE", "EMAIL."], ["WRONG", "PLATE."]),
 "money": "big value for the thumbnail tag, max 14 chars, e.g. $100 MILLION, or \\"\\"",
 "yt_title": "story-style YouTube title, 50-80 chars, curiosity + the twist, e.g. He Robbed the World's Safest Vault... Then His Lunch Got Him Caught",
 "description": "2-3 short factual sentences about the case",
 "tags": ["8-12 lowercase tags"],
 "place": "City, Country (max 22 chars)", "year": "e.g. 2003",
 "setting": SETTING, "villain": "thief" or "suit" (suit = fraudster / disguised insider), "crew": 1-3 (how many to draw),
 "disguise": true/false (did they pose as someone else), "finder": "detective", "farmer" (an ordinary local person) or "suit" (an official / employee),
 "loot": LOOT, "clue": CLUE, "found_items": [0-2 other CLUE items found with it],
 "security": [3-4 of {{"icon": SECURITY, "label": "max 12 chars UPPERCASE", "word": "the word in line 3 that names it"}}],
 "amount": "what was taken, max 16 chars, e.g. $100 MILLION",
 "sentence": "outcome stamp, max 18 chars, e.g. 10 YEARS, ARRESTED, or \\"\\"",
 "beats": [8 of {{"line": "narration", "word": "ONE word copied exactly from this line where the main action lands", "label": "short stamp text, max 20 chars UPPERCASE, or \\"\\""}}]
}}
Word picks: beat 1 = the clue word (e.g. sandwich); beat 2 = a word for the disguise or entry; beat 3 = the word for how strong it was;
beat 4 = the amount word; beat 5 = the action of the mistake (dumped, forgot, posted); beat 6 = the clue word; beat 7 = the arrest word (prison, arrested, jail);
beat 8 = the question word (where, who, what).
Labels: beat 1 a 2-5 word hook stamp (e.g. SAFEST VAULT ON EARTH), beat 2 (e.g. UNDERCOVER), beat 3 (e.g. UNBREAKABLE), beat 4 (e.g. GONE),
beat 5 (e.g. MISTAKE), beat 6 (e.g. THE CLUE), beat 7 (e.g. DNA MATCH), beat 8 (e.g. NEVER FOUND).
SETTING one of: {settings}
LOOT one of: {loot}
CLUE one of: {clues}
SECURITY one of: {security}
Pick the closest item when nothing fits exactly. No emojis."""

def _words(s): return len(re.findall(r"[\w'$%]+", s or ''))
def _norm(w): return re.sub(r'[^a-z0-9]', '', w.lower())

def problems(ep):
    p = []
    try:
        beats = ep.get('beats') or []
        if len(beats) != 8: p.append('"beats" must have exactly 8 items'); return p
        wc = sum(_words(b.get('line', '')) for b in beats)
        if not 80 <= wc <= 140: p.append(f'lines total {wc} words; need 95-125')
        for i, b in enumerate(beats):
            n = _words(b.get('line', ''))
            if not 5 <= n <= 24: p.append(f'beat {i + 1} line has {n} words; need 8-20')
            if _norm(b.get('word', '')) not in [_norm(w) for w in b.get('line', '').split()]: p.append(f'beat {i + 1} "word" must be one word copied from its line')
            if len(b.get('label') or '') > 24: p.append(f'beat {i + 1} label too long')
        for k, n in (('title', 24), ('yt_title', 95), ('place', 26)):
            if not ep.get(k) or len(ep[k]) > n: p.append(f'"{k}" missing or longer than {n}')
        tw = ep.get('thumb_words') or []
        if len(tw) != 2 or any(len(x) > 9 for x in tw): p.append('"thumb_words" must be 2 short words (max 9 letters each)')
        for k, allowed in (('setting', O.SETTINGS), ('loot', O.LOOT), ('clue', O.CLUES)):
            if ep.get(k) not in allowed: p.append(f'"{k}" must be one of {allowed}')
        if ep.get('villain') not in ('thief', 'suit'): p.append('"villain" must be thief or suit')
        if ep.get('finder') not in ('detective', 'farmer', 'suit'): p.append('"finder" must be detective, farmer or suit')
        sec = ep.get('security') or []
        if not 2 <= len(sec) <= 4 or any(s.get('icon') not in O.SECURITY for s in sec): p.append(f'"security" needs 3-4 items with icon from {O.SECURITY}')
    except Exception as e:
        p.append(f'bad structure: {e}')
    return p

def facts(topic):
    prompt = FACTS.format(topic=topic)
    try: txt, m = gemini.generate(prompt, search=True, temperature=0.2)
    except gemini.QuotaExhausted: txt, m = gemini.generate(prompt, temperature=0.2)
    return txt.strip()[:2500]

def write(topic, notes=None, previous=None, fact_sheet=None):
    fs_ = fact_sheet or facts(topic)
    nt = ''
    if notes: nt = f"Owner's change request (follow it): {notes}\nPrevious version: {json.dumps(previous, ensure_ascii=False)[:2500] if previous else ''}\n"
    base = RULES.format(topic=topic, facts=fs_, notes=nt, settings=', '.join(O.SETTINGS), loot=', '.join(O.LOOT), clues=', '.join(O.CLUES), security=', '.join(O.SECURITY))
    fix = []
    for attempt in range(3):
        prompt = base + ("\n\nYour last answer had these problems, fix them all:\n- " + '\n- '.join(fix) if fix else '')
        try:
            txt, model = gemini.generate(prompt, json_out=True, temperature=0.75)
            ep = gemini.parse_json(txt)
        except gemini.QuotaExhausted: raise
        except Exception as e: fix = [f'answer was not valid JSON ({str(e)[:80]})']; continue
        fix = problems(ep)
        if not fix:
            ep['topic'] = topic; ep['facts'] = fs_
            ep['title'] = ep['title'].upper(); ep['thumb_words'] = [x.upper() for x in ep['thumb_words']]
            return ep, model
    raise ValueError('episode failed checks: ' + '; '.join(fix))

def topic_ideas(avoid, n=6):
    txt, _ = gemini.generate(
        f"Give {n} REAL, well documented crime cases (heists, thefts, frauds, hacks; no murders) where one small mistake or clue cracked the case, "
        "or a famous clue left a mystery. Each as one line: 'Case name year: the clue in a few words'.\n"
        f"Do NOT repeat these: {json.dumps(avoid[-80:])}\nReturn ONLY a JSON array of strings.", json_out=True, temperature=0.9)
    return [str(x) for x in gemini.parse_json(txt)][:n]

def as_text(ep):
    out = [ep.get('yt_title', ''), f"{ep.get('title')} · {ep.get('place')} {ep.get('year')} · clue: {ep.get('clue')}", '']
    out += [f"{i + 1}. {b['line']}" for i, b in enumerate(ep['beats'])]
    if ep.get('facts'): out += ['', 'Facts used:', ep['facts'][:900]]
    return '\n'.join(out)
