"""Read-only ANR/crash vitals probe for com.roidnet.phonewallpaper, by version.

Play Developer Reporting API (v1beta1), scope playdeveloperreporting.
Queries anrRateMetricSet + crashRateMetricSet over the last 28 complete days,
split by versionCode (and apiLevel for ANR), prints freshness, per-version
user-weighted rates and daily rows for the worst version. No writes, no
secrets printed. Guarded to the one package.
"""
import datetime, json, os, urllib.error, urllib.request
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq

PKG = "com.roidnet.phonewallpaper"
assert os.environ.get("PKG", PKG) == PKG
BASE = "https://playdeveloperreporting.googleapis.com/v1beta1"
SCOPE = "https://www.googleapis.com/auth/playdeveloperreporting"

creds = service_account.Credentials.from_service_account_info(
    json.loads(os.environ["PLAY_SA_JSON"]), scopes=[SCOPE])
creds.refresh(GReq())
H = {"Authorization": "Bearer " + creds.token, "Content-Type": "application/json"}


def call(method, url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=H, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode()[:500]}
    except Exception as e:
        return 0, {"error": repr(e)[:200]}


def dim(row, name):
    for d in row.get("dimensions") or []:
        if d.get("dimension") == name:
            return d.get("stringValue") or d.get("intValue") or d.get("value")
    return None


def metric(row, name):
    for m in row.get("metrics") or []:
        if m.get("metric") == name:
            v = m.get("decimalValue") or {}
            try:
                return float(v.get("value"))
            except (TypeError, ValueError):
                return None
    return None


def start_time(row):
    s = (row.get("startTime") or {})
    return f"{s.get('year')}-{int(s.get('month',0)):02d}-{int(s.get('day',0)):02d}"


end = datetime.date.today() - datetime.timedelta(days=1)
start = end - datetime.timedelta(days=27)
spec = {"aggregationPeriod": "DAILY",
        "startTime": {"year": start.year, "month": start.month, "day": start.day},
        "endTime": {"year": end.year, "month": end.month, "day": end.day}}
print(f"ANR_VITALS package={PKG} window={start}..{end} (28d, daily)")

for ms, rate_key, up_key in [
        ("anrRateMetricSet", "anrRate", "userPerceivedAnrRate"),
        ("crashRateMetricSet", "crashRate", "userPerceivedCrashRate")]:
    st, d = call("GET", f"{BASE}/apps/{PKG}/{ms}")
    fresh = (d or {}).get("freshnessInfo") or {}
    print(f"DESCRIBE {ms} status={st} freshness={json.dumps(fresh)[:300]} "
          f"err={(d or {}).get('error','')[:200]}")
    for dims in (["versionCode"], ["versionCode", "apiLevel"]):
        body = {"timelineSpec": spec, "dimensions": dims,
                "metrics": [rate_key, up_key, "distinctUsers"], "pageSize": 1000}
        st, d = call("POST", f"{BASE}/apps/{PKG}/{ms}:query", body)
        rows = (d or {}).get("rows") or []
        print(f"QUERY {ms} dims={'+'.join(dims)} status={st} rows={len(rows)} "
              f"err={(d or {}).get('error','')[:200]}")
        if st != 200 or not rows:
            continue
        # Aggregate daily rows per dimension tuple, user-weighted.
        agg = {}
        for r in rows:
            key = tuple(str(dim(r, x)) for x in dims)
            rate, up, users = metric(r, rate_key), metric(r, up_key), metric(r, "distinctUsers") or 0
            if rate is None:
                continue
            c = agg.setdefault(key, {"rate_w": 0.0, "up_w": 0.0, "users": 0.0, "days": 0})
            c["rate_w"] += rate * users
            c["up_w"] += (up or 0) * users
            c["users"] += users
            c["days"] += 1
        for key, c in sorted(agg.items(), key=lambda kv: -(kv[1]["rate_w"])):
            users = c["users"]
            print(f"  {ms} {'/'.join(dims)}={'/'.join(key)} days={c['days']} "
                  f"distinctUsers_sum={users:.0f} "
                  f"{rate_key}={(c['rate_w']/users if users else 0):.5f} "
                  f"{up_key}={(c['up_w']/users if users else 0):.5f}")
        if dims == ["versionCode"]:
            print(f"  {ms} daily rows (date versionCode rate userPerceived users):")
            for r in sorted(rows, key=lambda r: (start_time(r), str(dim(r, 'versionCode')))):
                print(f"    {start_time(r)} v={dim(r,'versionCode')} "
                      f"rate={metric(r, rate_key)} up={metric(r, up_key)} "
                      f"users={metric(r, 'distinctUsers')}")
print("ANR_VITALS done (read-only)")
