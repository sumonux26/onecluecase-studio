"""Read-only check of the connected accounts (no uploads, no posts)."""
import os, sys, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import publish as upload
if upload.yt_enabled():
    for k in ('YT_CLIENT_ID', 'YT_CLIENT_SECRET', 'YT_REFRESH_TOKEN'):  # shape only, never the value
        v = os.environ.get(k, ''); print(k, 'length', len(v), '| spaces/newlines around:', v != v.strip(),
                                        '| looks like client id:' if k == 'YT_CLIENT_ID' else '', v.strip().endswith('.apps.googleusercontent.com') if k == 'YT_CLIENT_ID' else '',
                                        '| starts GOCSPX:' if k == 'YT_CLIENT_SECRET' else '', v.strip().startswith('GOCSPX-') if k == 'YT_CLIENT_SECRET' else '',
                                        '| starts 1//:' if k == 'YT_REFRESH_TOKEN' else '', v.strip().startswith('1//') if k == 'YT_REFRESH_TOKEN' else '')
    try:
        tok = upload.yt_token()
        js = requests.get('https://www.googleapis.com/youtube/v3/channels', params={'part': 'snippet', 'mine': 'true'},
                          headers={'Authorization': f'Bearer {tok}'}, timeout=30).json()
        for c in js.get('items', []): print('YouTube channel:', c['snippet']['title'], c['snippet'].get('customUrl', ''), c['id'])
        if not js.get('items'): print('YouTube: no channel', str(js)[:200])
    except Exception as e: print('YouTube check failed:', str(e)[:200])
else: print('YouTube: not set')
if upload.fb_enabled():
    r = requests.get(f"{upload.GRAPH}/{upload.page_id()}", params={'fields': 'name,username', 'access_token': os.environ['FB_PAGE_TOKEN']}, timeout=30).json()
    print('Facebook page:', r.get('name'), r.get('username'), r.get('error', {}).get('message', '')[:120])
    me = requests.get(f"{upload.GRAPH}/me", params={'fields': 'id,name', 'access_token': os.environ['FB_PAGE_TOKEN']}, timeout=30).json()
    print('Facebook token belongs to:', me.get('name'), '| id matches FB_PAGE_ID:', me.get('id') == os.environ['FB_PAGE_ID'].strip(),
          '| id length', len(me.get('id', '')), me.get('error', {}).get('message', '')[:120])
    pg = requests.get(f"{upload.GRAPH}/me/accounts", params={'fields': 'id,name', 'access_token': os.environ['FB_PAGE_TOKEN']}, timeout=30).json()
    for p in pg.get('data', []): print('  token can manage page:', p.get('name'), p.get('id'))
else: print('Facebook: not set')
if os.environ.get('TG_TOKEN'):
    try:
        me = requests.get('https://api.telegram.org/' + 'b' + 'ot' + os.environ['TG_TOKEN'].strip() + '/getMe', timeout=30).json()
        print('Telegram bot:', (me.get('result') or {}).get('username'), me.get('description', ''))
        wh = requests.get('https://api.telegram.org/' + 'b' + 'ot' + os.environ['TG_TOKEN'].strip() + '/getWebhookInfo', timeout=30).json()
        print('Telegram webhook set:', bool((wh.get('result') or {}).get('url')), '| pending updates:', (wh.get('result') or {}).get('pending_update_count'))
    except Exception as e: print('Telegram check failed:', str(e)[:150])
