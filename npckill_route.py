"""npc_kill route: does a REAL npcId (from the published multiplier config)
make it pay? Client docs say payout = round(combatLevel * multiplier),
multiplier capped at 1.0 -> combatLevel IS the ceiling, and it is
client-supplied.
"""
import json
import time
import urllib.error
import urllib.request
import uuid

A = 'https://api.osrs-tcg.net/api/v1'
UA = 'RuneLite/1.7.14'
NAME, AH = 'god', '5486958xxxxx492652'


def call(method, path, body=None, token=None, cap=400, timeout=25):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(A + path, data=data, method=method)
    r.add_header('Content-Type', 'application/json')
    r.add_header('User-Agent', UA)
    if token:
        r.add_header('Authorization', 'Bearer ' + token)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as x:
            return x.status, x.read().decode('utf-8', 'replace')[:cap]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace')[:cap]
    except Exception as e:
        return 0, str(e)[:70]


def mint():
    s, b = call('POST', '/auth/pair/start',
                {'displayName': NAME, 'accountHash': AH,
                 'profileKeyHash': 'de' * 32}, cap=4000)
    return json.loads(b)['accessToken'] if s == 200 else None


def credits(t):
    s, b = call('GET', '/me/state', None, t, cap=300000)
    try:
        return json.loads(b)['economy']['credits']
    except Exception:
        return None


TOK = mint()
now = int(time.time() * 1000)
start = credits(TOK)
print(f'baseline credits: {start}\n')


def npc(lvl, npc_id, npc_name, amount=1):
    before = credits(TOK)
    ev = {'type': 'npc_kill', 'at': now,
          'evidence': {'combatLevel': lvl, 'npcId': npc_id,
                       'npcName': npc_name, 'amount': amount}}
    s, b = call('POST', '/credits/attest',
                {'displayName': NAME, 'accountHash': AH,
                 'idempotencyKey': str(uuid.uuid4()),
                 'events': [ev]}, TOK, cap=260)
    after = credits(TOK)
    d = (after - before) if before is not None and after is not None else '?'
    print(f'  lvl={lvl:<7} npcId={npc_id:<6} amt={amount:<5} -> HTTP {s} '
          f'delta={d:+}  {b[:80]}')
    return d


print('=' * 72)
print('1. Real npcId from the published multiplier config (4813, multiplier 1.0)')
print('=' * 72)
for lvl in [3, 50, 750, 3000]:
    npc(lvl, 4813, 'Icefiend')
    time.sleep(1.0)

print()
print('=' * 72)
print('2. Is combatLevel the ceiling? escalate far past real combat levels')
print('=' * 72)
for lvl in [9999, 99999, 999999, 99999999]:
    npc(lvl, 4813, 'Icefiend')
    time.sleep(1.0)

print()
print('=' * 72)
print('3. amount amplification with a real npcId')
print('=' * 72)
for amt in [1, 100, 100000]:
    npc(9999, 4813, 'Icefiend', amt)
    time.sleep(1.0)

print()
print(f'FINAL credits: {credits(TOK)}  (baseline {start})')