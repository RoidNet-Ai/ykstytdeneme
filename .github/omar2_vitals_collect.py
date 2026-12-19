"""Collect Play vitals (crash + ANR) for the board: last 7 days, split by version code.

Writes vitals.json encrypted with OMAR2_BOARD_KEY. Read-only.
"""
import base64, json, os, time, urllib.error, urllib.request
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq

SCOPE = "https://www.googleapis.com/auth/playdeveloperreporting"
BASE = "https://playdeveloperreporting.googleapis.com/v1beta1"


def log(m):
    print("VITALS", m, flush=True)


creds = service_account.Credentials.from_service_account_info(
    json.loads(os.environ["PLAY_SA_JSON"]), scopes=[SCOPE])
creds.refresh(GReq())
H = {"Authorization": "Bearer " + creds.token, "Content-Type": "application/json"}


def call(method, url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=H, method=method)
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode()[:200]}
    except Exception as e:
        return 0, {"error": repr(e)[:120]}


import datetime
end = datetime.date.today() - datetime.timedelta(days=1)
start = end - datetime.timedelta(days=6)
spec = {"aggregationPeriod": "DAILY",
        "startTime": {"year": start.year, "month": start.month, "day": start.day},
        "endTime": {"year": end.year, "month": end.month, "day": end.day}}


def num(v):
    try:
        return float(v)
    except Exception:
        return None


def _dec(v):
    if isinstance(v, dict):
        for k in ("value", "doubleValue", "intValue", "decimalValue"):
            if k in v:
                inner = v[k]
                return _dec(inner)
        return None
    return num(v)


def metric(m, key):
    if isinstance(m, list):
        for item in m:
            if not isinstance(item, dict):
                continue
            if item.get("metric") == key or key in item:
                for k in (key, "value", "decimalValue", "doubleValue", "intValue"):
                    if k in item:
                        got = _dec(item[k])
                        if got is not None:
                            return got
                return None
        return None
    v = (m or {}).get(key)
    if isinstance(v, dict):
        for k in ("value", "doubleValue", "intValue", "decimalValue"):
            if k in v:
                inner = v[k]
                if isinstance(inner, dict):
                    return num(inner.get("value"))
                return num(inner)
        return None
    return num(v)


def dim(r, name):
    ds = r.get("dimensions") or []
    if isinstance(ds, list):
        for d in ds:
            if isinstance(d, dict) and (d.get("dimension") == name or name in d):
                v = d.get(name)
                return v.get("value") if isinstance(v, dict) else v
    if isinstance(ds, dict):
        v = ds.get(name)
        return v.get("value") if isinstance(v, dict) else v
    for d in ds:
        if isinstance(d, dict) and (d.get("dimension") == name or name in d):
            for k in ("value", "stringValue", "intValue"):
                if k in d:
                    return d[k]
            v = d.get(name)
            if isinstance(v, dict):
                for k in ("value", "stringValue", "intValue"):
                    if k in v:
                        return v[k]
            return v
    return None


def query(pkg, ms, metrics):
    st, d = call("POST", f"{BASE}/apps/{pkg}/{ms}:query",
                 {"timelineSpec": spec, "dimensions": ["versionCode"], "metrics": metrics, "pageSize": 500})
    if st != 200:
        return st, []
    rows = d.get("rows") or []
    if rows and not SAMPLE.get("done"):
        SAMPLE["done"] = True
        log("sample row: " + json.dumps(rows[0], ensure_ascii=False)[:600])
    return st, rows


SAMPLE = {}
pkgs = [p.strip() for p in open(".github/omar2_reviews_apps.txt").read().split() if p.strip()]
names = {}
try:
    names = json.load(open(".github/omar2_reviews_names.json"))
except Exception:
    pass

apps, status = [], {}
for i, pkg in enumerate(pkgs):
    stc, rows = query(pkg, "crashRateMetricSet", ["crashRate", "userPerceivedCrashRate", "distinctUsers"])
    sta, rows_a = query(pkg, "anrRateMetricSet", ["anrRate", "userPerceivedAnrRate", "distinctUsers"])
    status[f"{stc}/{sta}"] = status.get(f"{stc}/{sta}", 0) + 1
    if stc != 200 or sta != 200:
        continue
    def agg(rows, rate_key, up_key):
        per_version = {}
        total_w = 0.0
        weighted = 0.0
        for r in rows:
            m = r.get("metrics") or {}
            v = dim(r, "versionCode")
            rate = metric(m, rate_key)
            users = metric(m, "distinctUsers")
            if rate is None:
                continue
            users = users or 0
            weighted += rate * users
            total_w += users
            vv = str(v)
            cell = per_version.setdefault(vv, {"rate": 0.0, "users": 0.0})
            cell["rate"] += rate * users
            cell["users"] += users
        for k, c in per_version.items():
            c["rate"] = (c["rate"] / c["users"]) if c["users"] else 0.0
        worst = max(per_version.items(), key=lambda kv: kv[1]["rate"] * (kv[1]["users"] or 1)) if per_version else None
        return dict(rate=(weighted / total_w) if total_w else 0.0, users=total_w,
                    worst_version=(worst[0] if worst else None),
                    worst_rate=(worst[1]["rate"] if worst else None))
    c = agg(rows, "crashRate", "userPerceivedCrashRate")
    a = agg(rows_a, "anrRate", "userPerceivedAnrRate")
    if not c["users"] and not a["users"]:
        continue
    apps.append(dict(package=pkg, name=names.get(pkg) or pkg,
                     crash_rate=round(c["rate"], 5), crash_users=round(c["users"]),
                     crash_version=c["worst_version"], crash_version_rate=round(c["worst_rate"] or 0, 5),
                     anr_rate=round(a["rate"], 5), anr_users=round(a["users"]),
                     anr_version=a["worst_version"], anr_version_rate=round(a["worst_rate"] or 0, 5)))
    if i % 10 == 0:
        log(f"{i + 1}/{len(pkgs)}")

out = dict(generated_at=int(time.time() * 1000), window=[str(start), str(end)],
           status=status, apps=sorted(apps, key=lambda a: -(a["crash_rate"] + a["anr_rate"])))
raw = json.dumps(out, ensure_ascii=False).encode()
key = bytes.fromhex(os.environ["OMAR2_BOARD_KEY"])
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
nonce = os.urandom(12)
ct = AESGCM(key).encrypt(nonce, raw, None)
open("vitals.json", "w").write(json.dumps(dict(v=1, nonce=base64.b64encode(nonce).decode(),
                                               ct=base64.b64encode(ct).decode())))
log(f"apps with vitals {len(apps)} · status {status}")
