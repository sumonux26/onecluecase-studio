"""One Clue Case studio: real case -> fact sheet + 8-line script (Gemini) -> cartoon Short (bm_george voice) + HalfTheMan-style thumbnail
-> owner approves in Telegram -> posted at the next slot on YouTube and the Facebook Page. Runs on GitHub Actions; state in state/state.json."""
import datetime as dt, json, os, random, re, shutil, sys, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gemini, writer, voice, case, thumb, telegram as tg, publish

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
STATE = os.path.join(ROOT, 'state', 'state.json')
WORK = os.path.join(ROOT, 'work')
CFG = json.load(open(os.path.join(ROOT, 'config.json')))
TOPICS = json.load(open(os.path.join(ROOT, 'topics.json')))
EPFILE = os.path.join(ROOT, 'episodes.json')
READY = {e['id']: e for e in (json.load(open(EPFILE)) if os.path.exists(EPFILE) else [])}

def publish_hold_days(): return int(os.environ.get('FB_HOLD_DAYS', '10'))

def fb_resched_drafts(st):
    """one time: Facebook drafts made before the 10-day rule become scheduled posts, 3 hours apart"""
    if not DRAFT or st.get('fb_resched_done'): return
    old = [p for p in st.get('posted', []) if p.get('facebook') and p.get('at', '') >= '2026-12-19T11:05']
    base = int(now().timestamp()) + publish_hold_days() * 86400; ok, bad = [], []
    for k, p in enumerate(old):
        err = publish.fb_schedule(p['facebook'], base + k * 3 * 3600)
        (bad if err else ok).append(p.get('title', '')[:45] + (f' -> {err[:120]}' if err else ''))
    st['fb_resched_done'] = True
    if old: say(st, f"📅 Facebook drafts -> scheduled ({len(ok)}/{len(old)}), from " + dt.datetime.utcfromtimestamp(base).strftime('%d %b') + ", 3h apart. App: Content → Reels → Scheduled → Publish now" + ('\n⚠️ failed:\n' + '\n'.join(bad) if bad else ''))

def now(): return dt.datetime.now(dt.timezone.utc)
DRAFT = CFG.get('post_mode', 'draft') == 'draft'   # draft: every finished video goes straight to YouTube (private) and Facebook (draft); the owner publishes by hand
def bd_day(iso): return (dt.datetime.fromisoformat(iso) + dt.timedelta(hours=6)).date()
def made_today(st): return sum(1 for v in st['items'].values() if v.get('created') and v['stage'] != 'dropped' and bd_day(v['created']) == (now() + dt.timedelta(hours=6)).date())
def log(*a): print(now().strftime('%H:%M:%S'), *a, flush=True)

def load():
    if os.path.exists(STATE): return json.load(open(STATE))
    return {'tg_chat': None, 'tg_offset': 0, 'items': {}, 'used_topics': [], 'posted': [], 'paused': False, 'case_no': 0}

def save(st):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump(st, open(STATE, 'w'), indent=1, ensure_ascii=False)

def say(st, text, rows=None):
    if st.get('tg_chat'):
        try: return tg.send_long(st['tg_chat'], text, rows)
        except Exception as e: log('telegram send failed:', str(e)[:200])

ACTIVE = ('need_script', 'make')
WAITING = ('preview', 'approved')
OPEN = ACTIVE + WAITING

def current_slot():
    n = now(); span = CFG.get('slot_hours', 4)
    for h in sorted(CFG['slots_utc'], reverse=True):
        start = n.replace(hour=h, minute=0, second=0, microsecond=0)
        if start > n: start -= dt.timedelta(days=1)
        if n - start < dt.timedelta(hours=span): return start.strftime('%Y-%m-%dT%H')
    return None

def next_slot_text():
    n = now(); best = None
    for h in CFG['slots_utc']:
        t = n.replace(hour=h, minute=0, second=0, microsecond=0)
        if t <= n: t += dt.timedelta(days=1)
        best = t if best is None or t < best else best
    return (best + dt.timedelta(hours=6)).strftime('%-I:%M %p') + ' Bangladesh time'

def open_items(st, stages=OPEN):
    return sorted([k for k, v in st['items'].items() if v['stage'] in stages])

def due_new_item(st):
    if st['paused'] or open_items(st, ACTIVE): return False
    if DRAFT: return not open_items(st) and made_today(st) < CFG.get('per_day', len(CFG['slots_utc']))
    return len(open_items(st)) < CFG.get('queue', 2)

def pick_topic(st, user_topic=None):
    if user_topic:
        topic, tid = user_topic, 'u-' + re.sub(r'\W+', '-', user_topic.lower())[:40]
    else:
        used = set(st['used_topics']); ready = [k for k in READY if k not in used]
        if ready:
            tid = ready[0]; topic = READY[tid].get('yt_title', tid)
            iid = now().strftime('%Y%m%d%H%M%S')
            st['items'][iid] = {'stage': 'need_script', 'topic': topic, 'ready': tid, 'created': now().isoformat()}
            st['used_topics'].append(tid); log('new case (ready script):', topic)
            return iid
        pool = [t for t in TOPICS if t['id'] not in used]
        if pool: pick = pool[0] if not st['posted'] and pool[0]['id'] == 'antwerp-2003' else random.choice(pool); topic, tid = pick['topic'], pick['id']
        else:
            done = [t['topic'] for t in TOPICS] + [p['topic'] for p in st['posted']]
            try: ideas = [i for i in writer.topic_ideas(done) if i not in done]
            except gemini.QuotaExhausted: log('gemini quota: topic later'); return
            if not ideas: return
            topic = ideas[0]; tid = 'g-' + re.sub(r'\W+', '-', topic.lower())[:40]
    iid = now().strftime('%Y%m%d%H%M%S')
    st['items'][iid] = {'stage': 'need_script', 'topic': topic, 'created': now().isoformat()}
    st['used_topics'].append(tid)
    log('new case:', topic)
    return iid

def make_script(st, iid, notes=None):
    it = st['items'][iid]
    if not it.get('ready'):
        it['ready'] = next((t['id'] for t in TOPICS if t['topic'] == it['topic'] and t['id'] in READY), None)
    if it.get('ready') in READY and not notes:
        ep = json.loads(json.dumps(READY[it['ready']])); ep['topic'] = it['topic']
        it.update(script=ep, stage='make', script_model='hand-written'); shutil.rmtree(os.path.join(WORK, iid), ignore_errors=True); return
    try: ep, model = writer.write(it['topic'], notes=notes, previous=it.get('script'), fact_sheet=(it.get('script') or {}).get('facts'))
    except gemini.QuotaExhausted as e:
        log('gemini quota: script later |', str(e)[:300])
        if notes or not it.get('quota_told'):
            it['quota_told'] = True; say(st, "⚠️ Gemini can't write right now (free tier not available on this key). " + ("Your change will be made when it works again." if notes else "I'll use the ready scripts."))
        if not notes and not it.get('ready'): it['stage'] = 'dropped'
        return
    except Exception as e:
        log('script failed:', str(e)[:300]); it['script_fail'] = it.get('script_fail', 0) + 1
        if it['script_fail'] >= 3: it['stage'] = 'dropped'; say(st, f"⚠️ Couldn't write a good script for \"{it['topic']}\". Skipped it.")
        return
    it.update(script=ep, stage='make', script_model=model)
    shutil.rmtree(os.path.join(WORK, iid), ignore_errors=True)

def make_video(st, iid):
    it = st['items'][iid]; ep = it['script']
    ep['number'] = it.setdefault('number', st.get('case_no', 0) + 1 + len(open_items(st, WAITING)))
    d = os.path.join(WORK, iid); os.makedirs(d, exist_ok=True)
    vo = os.path.join(d, 'vo'); lines = [b['line'] for b in ep['beats']]
    log('voice'); sp = CFG.get('voice_speed', 1.12)
    speech = voice.synth(lines, vo, CFG.get('voice'), speed=sp)
    if speech > CFG.get('max_speech', 52): voice.synth(lines, vo, CFG.get('voice'), speed=min(1.3, sp * speech / CFG.get('max_speech', 52)))
    log('render'); out = None
    for attempt in range(2):
        try: out, secs = case.render(ep, vo, os.path.join(d, 'case')); break
        except Exception as e: log('render failed:', traceback.format_exc()[-800:])
    if out is None:
        it['render_fail'] = it.get('render_fail', 0) + 1
        if it['render_fail'] >= 2: it['stage'] = 'need_script'; it.pop('script', None)
        return
    recent = [v.get('thumb_look') for _, v in sorted(st['items'].items()) if v.get('thumb_look') and v is not it][-2:]
    th = os.path.join(d, 'thumb.jpg')
    try: it['thumb_look'] = thumb.make_portrait(ep, th, recent)        # 9:16 cover, a different look from the last two
    except Exception as e: log('portrait cover failed, 16:9 one instead:', str(e)[:200]); th = thumb.make(ep, th)
    it.update(stage='preview', video=out, thumb=th, duration=round(secs, 1))
    try:
        it['video_url'] = publish.public_url(out, f'oc_{iid}.mp4'); it['thumb_url'] = publish.public_url(th, f'oc_{iid}_thumb.jpg')
    except Exception as e: log('could not store video:', str(e)[:200])
    if DRAFT: it['stage'] = 'approved'; return
    say(st, '📝 Script (check the facts):\n\n' + writer.as_text(ep))
    try: tg.send_photo(st['tg_chat'], th, 'Thumbnail')
    except Exception as e: log('thumb send failed:', str(e)[:200])
    cap = f"🎬 CASE {ep['number']:03d}: {ep.get('yt_title', it['topic'])}  ({int(secs)}s)\nPost it? It goes out at the next free slot on YouTube + Facebook."
    rows = [[('🚀 Post', f'post:{iid}'), ('✏️ Change', f'fix:{iid}')], [('🗑 Drop', f'drop:{iid}')]]
    try: it['tg_msg'] = (tg.send_video(st['tg_chat'], out, cap, rows) or {}).get('message_id')
    except Exception as e:
        log('preview send failed:', str(e)[:200]); say(st, cap + (f"\n{it['video_url']}" if it.get('video_url') else ''), rows)

def fetch(path, url):
    if path and not os.path.exists(path) and url:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        r = publish.requests.get(url, timeout=(30, 600))
        if r.status_code == 200: open(path, 'wb').write(r.content)
    return bool(path) and os.path.exists(path)

UPL = publish
# ------------------------------------------------------------------ YouTube thumbnails: set a while after upload (a Short takes it only once YouTube has processed it)
def queue_thumb(st, iid, vid, thumb, title=''):
    if not (vid and thumb and os.path.exists(thumb)): return
    jpg = os.path.splitext(thumb)[0] + '_yt.jpg'
    try:
        __import__('subprocess').run(['ffmpeg', '-v', 'error', '-y', '-i', thumb, '-q:v', '2', jpg], check=True)
        url = UPL.public_url(jpg, f'th_{iid}.jpg')
    except Exception as e: log('thumbnail store failed:', str(e)[:200]); return
    st.setdefault('thumb_todo', []).append({'vid': vid, 'url': url, 'at': now().isoformat(), 'tries': 0, 'title': title[:60]})

def do_thumbs(st):
    if not st.get('thumb_todo') or not UPL.yt_enabled(): return
    left = []
    for t in st['thumb_todo']:
        if (now() - dt.datetime.fromisoformat(t['at'])).total_seconds() < 15 * 60: left.append(t); continue
        err = ''
        try:
            r = UPL.requests.get(t['url'], timeout=60)
            if r.status_code != 200: err = f'thumbnail file {r.status_code}'
            else:
                os.makedirs(WORK, exist_ok=True); p = os.path.join(WORK, f"th_{t['vid']}.jpg"); open(p, 'wb').write(r.content)
                err = UPL.yt_set_thumb(t['vid'], p)
        except Exception as e: err = str(e)[:300]
        if not err: log('thumbnail set', t['vid']); continue
        t['tries'] += 1; t['err'] = err; t['at'] = now().isoformat(); log('thumbnail failed', t['vid'], err)
        if t['tries'] >= 5: say(st, f"⚠️ YouTube thumbnail not set: {t.get('title', '')}\n{err[:300]}"); continue
        left.append(t)
    st['thumb_todo'] = left

def publish_item(st, iid):
    it = st['items'][iid]; ep = it['script']; res = it.setdefault('posted', {})
    if not fetch(it['video'], it.get('video_url')): log('video file missing, re-render'); it['stage'] = 'make'; return
    fetch(it.get('thumb'), it.get('thumb_url'))
    dur, _ = case.probe(it['video'])
    if dur < 20: log('stored video looks cut off, re-render'); it['stage'] = 'make'; return
    title = ep.get('yt_title', it['topic'])[:90]
    desc = ep.get('description', '') + f"\n\nCase file {ep.get('number', 0):03d}: {ep.get('title', '')}\nNew case every day. Real crimes. One tiny mistake.\n\n#onecluecase #truecrime #heist #shorts"
    if publish.yt_enabled() and 'youtube' not in res:
        try: res['youtube'] = publish.yt_upload(it['video'], title + ' #shorts', desc, ep.get('tags', []), privacy='private' if DRAFT else 'public'); log('youtube', res['youtube']); queue_thumb(st, iid, res['youtube'], it.get('thumb'), title)
        except Exception as e: log('youtube failed:', str(e)[:300]); it['last_error'] = 'youtube: ' + str(e)[:300]
    if publish.fb_enabled() and 'facebook' not in res:
        try: res['facebook'] = publish.fb_reel(it['video'], title + '\n\n' + desc, memo=it, draft=DRAFT); log('facebook', res['facebook'])
        except Exception as e: log('facebook failed:', str(e)[:300]); it['last_error'] = 'facebook: ' + str(e)[:300]
    wanted = [k for k, ok in (('youtube', publish.yt_enabled()), ('facebook', publish.fb_enabled())) if ok]
    if wanted and (all(k in res for k in wanted) or it.get('post_tries', 0) >= 2):
        it['stage'] = 'done'; st['last_post_at'] = now().isoformat(); st['case_no'] = max(st.get('case_no', 0), ep.get('number', 0))
        if it.get('tg_msg'): tg.mark(st['tg_chat'], it.get('tg_msg'), '📥 In drafts' if DRAFT else '✅ Posted')
        st['posted'].append({'id': iid, 'topic': it['topic'], 'title': title, 'at': now().isoformat(), **res})
        if DRAFT:
            links = [f"YouTube (private): https://studio.youtube.com/video/{res['youtube']}/edit"] if 'youtube' in res else []
            if 'facebook' in res: links.append('Facebook: scheduled ' + (dt.datetime.utcnow() + dt.timedelta(days=publish_hold_days())).strftime('%d %b') + ' (app: Content → Reels → Scheduled → Publish now)')
        else:
            links = [f"YouTube: https://youtu.be/{res['youtube']}"] if 'youtube' in res else []
            if 'facebook' in res: links.append('Facebook ✅')
        miss = [k for k in wanted if k not in res]
        say(st, (f"📥 Draft ready: {title}\n" if DRAFT else f"✅ Posted: {title}\n") + '\n'.join(links) + (f"\n⚠️ Not posted on: {', '.join(miss)}\n{it.get('last_error', '')}" if miss else ''))
        shutil.rmtree(os.path.join(WORK, iid), ignore_errors=True)
    elif not wanted:
        log('no accounts connected yet: video stays approved')
    else:
        it['post_tries'] = it.get('post_tries', 0) + 1

HELP = ("Commands:\n/status - what is in the queue\n/next - make a new case now\n/topic <case> - your own case, e.g. /topic Great Train Robbery 1963\n"
        "/postnow - post the next approved video right now\n/pause, /resume\nTo change a video: press ✏️ Change under it, then write what to change.")

def handle(st, ev):
    if st.get('tg_chat') is None:
        if ev['kind'] == 'text' and ev['text'].strip().startswith('/start'):
            st['tg_chat'] = ev['chat']; save(st)
            say(st, "🔎 One Clue Case studio connected. Every finished case comes here for your OK.\n" + HELP)
        return
    if ev['chat'] != st['tg_chat']: return
    if ev['kind'] == 'button':
        try: tg.answer(ev['cb'])
        except Exception as e: log('answer failed (old tap, fine):', str(e)[:120])
        parts = ev['data'].split(':'); act, iid = parts[0], parts[1] if len(parts) > 1 else None
        it = st['items'].get(iid)
        if not it or it['stage'] in ('done', 'dropped'): return
        if act == 'post' and it['stage'] == 'approved':
            tg.mark(st['tg_chat'], ev.get('msg'), '✅ Approved'); return
        if act == 'post' and it['stage'] == 'preview':
            it['stage'] = 'approved'; it['approved_at'] = now().isoformat()
            it['tg_msg'] = ev.get('msg') or it.get('tg_msg'); tg.mark(st['tg_chat'], ev.get('msg'), '✅ Approved')
            ahead = len(open_items(st, ('approved',))) - 1
            say(st, f"👍 Approved: {it['script'].get('yt_title', it['topic'])}\n⏰ Goes out at {next_slot_text()}" + (f" (after {ahead} other)" if ahead > 0 else '') + '.')
        elif act == 'fix':
            for v in st['items'].values(): v.pop('await_notes', None)
            tg.mark(st['tg_chat'], ev.get('msg'), '✏️ Waiting for your changes…')
            it['await_notes'] = True; say(st, f"✏️ What should change in \"{it.get('topic')}\"? Reply with a message.")
        elif act == 'drop':
            tg.mark(st['tg_chat'], ev.get('msg'), '🗑 Dropped')
            it['stage'] = 'dropped'; say(st, '🗑 Dropped. I will make another one.')
    else:
        txt = ev['text'].strip()
        if txt.startswith('/status'):
            rows = [f"• {v.get('topic', '?')[:60]} - {v['stage']}" for k, v in sorted(st['items'].items()) if v['stage'] in OPEN]
            say(st, f"Paused: {st['paused']}\nPosted so far: {len(st['posted'])}\nNext slot: {next_slot_text()}\nQueue:\n" + ('\n'.join(rows) or '(empty)'))
        elif txt.startswith('/postnow'): st['post_now'] = True; say(st, '🚀 Posting the next approved video now…')
        elif txt.startswith('/pause'): st['paused'] = True; say(st, '⏸ Paused. Nothing new will be made or posted.')
        elif txt.startswith('/resume'): st['paused'] = False; say(st, '▶️ Resumed.')
        elif txt.startswith('/next'):
            iid = pick_topic(st)
            if iid: say(st, f"✍️ Making a new case: {st['items'][iid]['topic']}")
        elif txt.startswith('/topic'):
            t = txt[len('/topic'):].strip()
            if t: pick_topic(st, t); say(st, f"✍️ Making your case: {t}")
            else: say(st, 'Write it like: /topic Great Train Robbery 1963')
        elif txt.startswith('/help') or txt.startswith('/start'): say(st, HELP)
        else:
            tgt = [k for k, v in st['items'].items() if v.get('await_notes') and v['stage'] in OPEN] or open_items(st, ('preview',))[-1:]
            if tgt:
                it = st['items'][tgt[0]]; it.update(stage='need_script', notes=txt); it.pop('await_notes', None)
                say(st, f"✍️ Remaking \"{it.get('topic')}\" with your notes …")
            else: say(st, HELP)

def main():
    st = load()
    if tg.enabled():
        try:
            evs, st['tg_offset'] = tg.updates(st.get('tg_offset', 0))
            for ev in evs:
                try: handle(st, ev)
                except Exception as e: log('could not handle', ev.get('kind'), str(e)[:200])
            save(st)
        except Exception as e: log('telegram read failed:', str(e)[:200])
    if not st.get('tg_chat'):
        log('waiting for the owner to send /start in Telegram'); save(st); return
    try:
        if not st['paused']: do_thumbs(st); save(st)
        if not st['paused'] and DRAFT:
            fb_resched_drafts(st); save(st)
            for iid in open_items(st, ('preview', 'approved'))[:1]: publish_item(st, iid); save(st)
        if not st['paused']:
            slot = current_slot(); ready = open_items(st, ('approved',))
            if not DRAFT and slot and ready and slot not in st.setdefault('slots_done', []):
                iid = ready[0]; publish_item(st, iid)
                if st['items'][iid]['stage'] == 'done': st['slots_done'] = (st['slots_done'] + [slot])[-20:]
                save(st)
            if st.pop('post_now', False):
                ready = open_items(st, ('approved',))
                if ready: publish_item(st, ready[0]); save(st)
                else: say(st, 'Nothing approved yet. Press 🚀 Post under a video first.')
            if due_new_item(st): pick_topic(st); save(st)
            for iid in open_items(st, ACTIVE)[:1]:
                it = st['items'][iid]
                if it['stage'] == 'need_script': make_script(st, iid, it.pop('notes', None)); save(st)
                if it['stage'] == 'make': make_video(st, iid); save(st)
    except Exception:
        log('error:\n' + traceback.format_exc()[-1500:])
        say(st, '⚠️ Studio error, will retry next run:\n' + traceback.format_exc()[-600:])
    save(st)

if __name__ == '__main__':
    main()
