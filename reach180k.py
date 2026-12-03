"""Can a fresh synthetic account reach 180k credits? Critical #1 reachability.

mock-new (1354024611078736881) starts at 0. This walks the 81-activity
catalogue one id at a time and reports the ceiling.
"""
import json
import time
import urllib.error
import urllib.request
import uuid

API = "https://api.osrs-tcg.net/api/v1"
UA = "RuneLite/1.7.14"
AH = "1429858281284621905"
NAME = "mockBase"
TARGET = 180_000


def call(method, path, body=None, token=None, cap=400000, timeout=25):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(API + path, data=data, method=method)
    r.add_header("Content-Type", "application/json")
    r.add_header("Accept", "application/json")
    r.add_header("User-Agent", UA)
    if token:
        r.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as x:
            return x.status, x.read().decode("utf-8", "replace")[:cap]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:cap]
    except Exception as e:
        return 0, str(e)[:120]


def jcall(method, path, body=None, token=None):
    st, b = call(method, path, body, token)
    try:
        return st, json.loads(b)
    except Exception:
        return st, b


def tok():
    st, j = jcall("POST", "/auth/pair/start", {
        "displayName": NAME, "accountHash": AH, "profileKeyHash": "de" * 32})
    return j.get("accessToken") if isinstance(j, dict) else None


def eco(t):
    st, j = jcall("GET", "/me/state", None, t)
    return j["economy"] if st == 200 and isinstance(j, dict) else {}


T = tok()
start = eco(T)
print("=" * 70)
print(f"180k reachability test  ->  {NAME} ({AH})")
print("=" * 70)
print(f"  starting credits : {start.get('credits'):,}")
print(f"  revision         : {start.get('revision')}")

cfg = jcall("GET", "/config/activities")[1]
rules = sorted(cfg["chatRules"], key=lambda r: -r["credits"])
print(f"  catalogue        : {len(rules)} paid activities, "
      f"{sum(r['credits'] for r in rules):,} total value")
print()

now = int(time.time() * 1000)
earned = 0
paid_ids = []
stopped_at = None

for i, rule in enumerate(rules, 1):
    aid = rule["activityId"]
    b4 = eco(T).get("credits")
    ev = {"type": "activity", "at": now + i,
          "evidence": {"activityId": aid, "count": 1}}
    st, resp = jcall("POST", "/credits/attest", {
        "displayName": NAME, "accountHash": AH,
        "idempotencyKey": str(uuid.uuid4()), "events": [ev]}, T)
    af = eco(T).get("credits")
    if not isinstance(b4, int) or not isinstance(af, int):
        print(f"  [{i:2d}/{len(rules)}] {aid:22s} HTTP {st} (state unreadable)")
        break
    d = af - b4
    if d > 0:
        earned += d
        paid_ids.append((aid, d))
    if (i % 10 == 0) or (d == 0 and stopped_at is None and i > 1):
        cur = eco(T).get("credits")
        if d == 0 and stopped_at is None:
            stopped_at = aid
        print(f"  [{i:2d}/{len(rules)}] {aid:22s} {d:>+7,}  "
              f"balance {cur:>9,}")
    time.sleep(0.45)

final = eco(T).get("credits")
print()
print("=" * 70)
print(f"  ids that paid : {len(paid_ids)}")
print(f"  total earned  : {earned:,}")
print(f"  final balance : {final:,}")
print(f"  target        : {TARGET:,}  -> "
      f"{'REACHED' if final >= TARGET else 'not reached'}")
if stopped_at:
    print(f"  first non-paying id: {stopped_at}")
print("=" * 70)