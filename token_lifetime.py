import base64
import json
import time
import urllib.error
import urllib.request

A = 'https://api.osrs-tcg.net'
M = 'https://mod.osrs-tcg.net'
UA = 'RuneLite/1.7.14'
SOUP = '-3192944215481648809'


def call(h, m, p, body=None, tok=None, cap=300, timeout=20):
    d = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(h + p, data=d, method=m)
    r.add_header('User-Agent', UA)
    r.add_header('Accept', 'application/json')
    if d is not None:
        r.add_header('Content-Type', 'application/json')
    if tok:
        r.add_header('Authorization', 'Bearer ' + tok)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as x:
            return x.status, x.read().decode('utf-8', 'replace')[:cap]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace')[:cap]
    except Exception as e:
        return 0, str(e)[:70]


def mint(n=None, ah=SOUP, name='soup'):
    s, b = call(A, 'POST', '/api/v1/auth/pair/start',
                {'displayName': name, 'profileKeyHash': (n or 'de') * 32,
                 'accountHash': ah}, cap=4000)
    return json.loads(b) if s == 200 else None


S = mint()
T1, R1 = S['accessToken'], S['refreshToken']
pl = json.loads(base64.urlsafe_b64decode(T1.split('.')[1] + '=='))

print('=== token claims ===')
print(' ', json.dumps(pl))
print('  lifetime:', pl['exp'] - pl['iat'], 'seconds')
print('  revocable id present (jti):', 'jti' in pl, '| sid:', pl.get('sid'))
print()

print('=== revocation / logout endpoints that exist ===')
found = False
for h, label in [(A, 'api'), (M, 'mod')]:
    for p in ['/api/v1/auth/logout', '/api/v1/auth/revoke',
              '/api/v1/auth/sessions/revoke', '/api/v1/auth/sessions',
              '/api/v1/me/logout', '/api/v1/auth/token/revoke',
              '/api/v1/auth/session/revoke']:
        s2, b2 = call(h, 'POST', p, {'refreshToken': R1}, T1)
        if s2 != 404:
            found = True
            print(f'  {label} {s2} POST {p:34s} {b2[:80]}')
if not found:
    print('  NONE - no logout, revoke, or session-management endpoint exists')

print()
print('=== does a new pair/start invalidate the previous token? ===')
print('  old token before      :', call(A, 'GET', '/api/v1/me/state', None, T1, cap=60)[0])
T2 = mint('aa')['accessToken']
old = call(A, 'GET', '/api/v1/me/state', None, T1, cap=60)[0]
print('  old token after new   :', old, '<- 200 means stolen token survives re-pairing')
print('  new token             :', call(A, 'GET', '/api/v1/me/state', None, T2, cap=60)[0])

print()
print('=== concurrent token cap ===')
toks = []
for i in range(5):
    m = mint(f'{i:02x}')
    if m:
        toks.append(m['accessToken'])
alive = [t for t in toks
         if call(A, 'GET', '/api/v1/me/state', None, t, cap=60)[0] == 200]
print(f'  minted 5, {len(alive)}/5 still valid'
      + ('  <- no per-account session cap' if len(alive) > 1 else ''))

print()
print('=== refresh rotation: are OLD access tokens killed on refresh? ===')
S2 = mint('bb')
a_old = S2['accessToken']
call(A, 'POST', '/api/v1/auth/refresh',
     {'refreshToken': S2['refreshToken'], 'profileKeyHash': 'bb' * 32}, cap=4000)
print('  pre-refresh token :', call(A, 'GET', '/api/v1/me/state', None, a_old, cap=60)[0])
