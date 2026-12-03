import json
import urllib.error
import urllib.request

B = 'https://api.osrs-tcg.net/api/v1'
UA = 'RuneLite/1.7.14'
KNOWN = {
    '4015620635821352253': 'Mr Orb',
    '8728331604869271751': 'Botnetanyaho',
    '6295262014923583797': 'Hare 2669',
    '5486958030802492652': 'god',
    '7046016758970150976': 'maanc',
    '-3192944215481648809': 'soup',
}


def call(m, p, body=None, tok=None, cap=200000):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(B + p, data=data, method=m)
    r.add_header('Content-Type', 'application/json')
    r.add_header('User-Agent', UA)
    if tok:
        r.add_header('Authorization', 'Bearer ' + tok)
    try:
        with urllib.request.urlopen(r, timeout=25) as x:
            return x.status, x.read().decode()[:cap]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:cap]
    except Exception as e:
        return 0, str(e)[:80]


for ah, name in KNOWN.items():
    s, b = call('POST', '/auth/pair/start',
                {'displayName': name, 'profileKeyHash': 'de' * 32, 'accountHash': ah})
    tok = json.loads(b)['accessToken'] if s == 200 else None
    if not tok:
        print(f'  {ah:20s} pair/start -> {s}  {b[:50]}')
        continue
    st = json.loads(call('GET', '/me/state', None, tok)[1])
    a = st['account']
    ok = a['displayName'] == name
    print(f'  {ah:20s} -> {a["displayName"]!r:16s} {"OK" if ok else "MISMATCH"}')
