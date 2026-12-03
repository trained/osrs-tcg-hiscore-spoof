import json
import time
import urllib.error
import urllib.request

A = 'https://api.osrs-tcg.net'
M = 'https://mod.osrs-tcg.net'
UA = 'RuneLite/1.7.14'
BR = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0.0.0'

# accountHash -> last known displayName (from earlier verified reads)
ACCOUNTS = [
    ('god', '5486958030802492652'),
    ('maanc', '7046016758970150976'),
    ('soup', '-3192944215481648809'),
    ('Mr Orb', '-1446618554933303108'),
    ('Mr Orb (0962deb0)', '4015620635821352253'),
    ('Hare 2669', '6295262014923583797'),
    ('Botnetanyaho', '8728331604869271751'),
]


def get(host, p, tok=None, ua=UA, cap=200000, timeout=20):
    r = urllib.request.Request(host + p)
    r.add_header('User-Agent', ua)
    r.add_header('Accept', 'application/json')
    if tok:
        r.add_header('Authorization', 'Bearer ' + tok)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as x:
            return x.status, x.read().decode('utf-8', 'replace')[:cap]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace')[:cap]
    except Exception as e:
        return 0, str(e)[:80]


def post(host, p, body, ua=UA, cap=200000, timeout=20):
    d = json.dumps(body).encode()
    r = urllib.request.Request(host + p, data=d, method='POST')
    r.add_header('User-Agent', ua)
    r.add_header('Content-Type', 'application/json')
    r.add_header('Accept', 'application/json')
    try:
        with urllib.request.urlopen(r, timeout=timeout) as x:
            return x.status, x.read().decode('utf-8', 'replace')[:cap]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace')[:cap]
    except Exception as e:
        return 0, str(e)[:80]


def code_of(body):
    try:
        return json.loads(body).get('error', {}).get('code', '?')
    except Exception:
        return body[:40]


print(f'{"name":18s} {"accountHash":20s} {"pair/start":>11s}  {"public profile":>15s}  notes')
print('-' * 92)

rows = []
for name, ah in ACCOUNTS:
    s, b = post(A, '/api/v1/auth/pair/start',
                {'displayName': name, 'profileKeyHash': 'de' * 32, 'accountHash': ah},
                cap=4000)
    pair = code_of(b) if s != 200 else 'OK'
    tok = None
    if s == 200:
        try:
            tok = json.loads(b)['accessToken']
        except Exception:
            tok = None

    # public profile is the cleanest liveness signal
    ps, pb = get(A, '/api/v1/players/' + name.replace(' ', '%20') + '/stats', ua=BR, cap=120)
    pub = f'{ps} {code_of(pb)}' if ps != 200 else '200 OK'

    note = ''
    if s == 200 and tok:
        ss, sb = get(A, '/api/v1/me/state', tok, cap=200000)
        if ss == 200:
            d = json.loads(sb)
            e = d['economy']
            note = (f"creds={e['credits']} unique={d['stats']['uniqueOwned']} "
                    f"migrated={d['account']['migrated']}")
            # restore the displayName in case a prior script changed it
            cur = d['account']['displayName']
            if cur != name:
                post(A, '/api/v1/auth/pair/start',
                     {'displayName': name, 'profileKeyHash': 'de' * 32, 'accountHash': ah},
                     cap=200)
                note += f'  [renamed back from {cur!r}]'
        else:
            note = f'me/state {ss} {code_of(sb)}'
    rows.append((name, ah, s, pair, pub, note))
    print(f'{name:18s} {ah:20s} {str(s)+" "+pair:>11s}  {pub:>15s}  {note}')
    time.sleep(1.2)

print()
alive = [r for r in rows if r[2] == 200]
dead = [r for r in rows if r[2] != 200]
print(f'ALIVE ({len(alive)}): ' + ', '.join(r[0] for r in alive))
print(f'BLOCKED ({len(dead)}): ' + ', '.join(f'{r[0]}={r[3]}' for r in dead))
