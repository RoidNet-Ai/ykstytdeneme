import json, os, base64, urllib.request, urllib.parse, datetime

def http(method, url, headers, body=None):
    if isinstance(body, dict):
        body = json.dumps(body).encode()
        headers = dict(headers, **{"Content-Type": "application/json"})
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            raw = r.read()
            try:
                return r.status, json.loads(raw.decode() or "null")
            except Exception:
                return r.status, None
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode() or "null")
        except Exception:
            return e.code, None

cid, sec, ref = os.environ["ADMOB_CLIENT_ID"], os.environ["ADMOB_CLIENT_SECRET"], os.environ["ADMOB_REFRESH_TOKEN"]
form = urllib.parse.urlencode({"client_id": cid, "client_secret": sec, "refresh_token": ref,
                               "grant_type": "refresh_token"}).encode()
s, tok = http("POST", "https://oauth2.googleapis.com/token",
              {"Content-Type": "application/x-www-form-urlencoded"}, form)
assert s == 200 and tok and "access_token" in tok, "oauth failed %s" % s
H = {"Authorization": "Bearer " + tok["access_token"]}
s, accs = http("GET", "https://admob.googleapis.com/v1/accounts", H)
acc = ((accs or {}).get("account") or [{}])[0].get("name")
assert acc, "no account"

END = datetime.date.today() - datetime.timedelta(days=1)
START = END - datetime.timedelta(days=179)

def report(dims, metrics):
    spec = dict(dateRange={"startDate": dict(year=START.year, month=START.month, day=START.day),
                           "endDate": dict(year=END.year, month=END.month, day=END.day)},
                dimensions=dims, metrics=metrics,
                localizationSettings={"currencyCode": "USD", "languageCode": "en-US"})
    s, stream = http("POST", "https://admob.googleapis.com/v1/%s/networkReport:generate" % acc, H,
                     {"reportSpec": spec})
    return s, stream or []

METRICS = ["ESTIMATED_EARNINGS", "IMPRESSIONS", "AD_REQUESTS", "CLICKS"]
s1, plat = report(["DATE", "PLATFORM"], METRICS)
s2, appr = report(["DATE", "APP"], ["ESTIMATED_EARNINGS", "IMPRESSIONS"])
print("status platform=%s app=%s rows=%d/%d" % (s1, s2, len(plat), len(appr)))
print("window %s..%s" % (START, END))

def num(v):
    return int(v.get("microsValue", "0")) / 1e6 if "microsValue" in v else int(v.get("integerValue", "0"))

platform_daily, app_daily, plat_seen = {}, {}, set()
for item in plat:
    row = item.get("row") or {}
    dv = row.get("dimensionValues") or {}
    if not dv:
        continue
    p = dv.get("PLATFORM", {}).get("value", "?")
    d = dv.get("DATE", {}).get("value", "")
    day = "%s-%s-%s" % (d[:4], d[4:6], d[6:])
    plat_seen.add(p)
    m = row.get("metricValues") or {}
    cell = platform_daily.setdefault(p, {}).setdefault(day, [0.0, 0, 0, 0])
    cell[0] += num(m.get("ESTIMATED_EARNINGS", {}))
    cell[1] += num(m.get("IMPRESSIONS", {}))
    cell[2] += num(m.get("AD_REQUESTS", {}))
    cell[3] += num(m.get("CLICKS", {}))

for item in appr:
    row = item.get("row") or {}
    dv = row.get("dimensionValues") or {}
    if not dv:
        continue
    a = dv.get("APP", {}).get("value", "?")
    d = dv.get("DATE", {}).get("value", "")
    day = "%s-%s-%s" % (d[:4], d[4:6], d[6:])
    m = row.get("metricValues") or {}
    cur = app_daily.setdefault(a, {})
    cur[day] = cur.get(day, 0.0) + num(m.get("ESTIMATED_EARNINGS", {}))

print("platforms seen:", sorted(plat_seen))

out = {"window": [str(START), str(END)], "platform_daily": platform_daily,
       "app_daily": app_daily, "platforms": sorted(plat_seen), "status": [s1, s2]}
key = bytes.fromhex(os.environ["OMAR2_BOARD_KEY"].strip())
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
nonce = os.urandom(12)
ct = AESGCM(key).encrypt(nonce, json.dumps(out).encode(), None)
json.dump({"nonce": base64.b64encode(nonce).decode(), "ct": base64.b64encode(ct).decode()},
          open("admob-split.enc.json", "w"))
print("wrote admob-split.enc.json")
