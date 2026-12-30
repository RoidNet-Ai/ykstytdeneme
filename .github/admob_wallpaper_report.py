# Read-only AdMob wallpaper investigation. CI secrets only, never prints secrets.
import os, json, urllib.request, urllib.parse, urllib.error, collections
from datetime import date, timedelta, datetime, timezone

TARGETS = {  # android store_id -> label ; ios matched by linked store id below
 "com.roidnet.islamicwallpapers":"islamicwallpapers",
 "com.roidnet.phonewallpaper":"phonewallpaper",
 "com.roidnet.luxury.hearts.wallpapers":"luxury.hearts.wallpapers",
 "com.roidnet.rose.flower.wallpapers":"rose.flower.wallpapers",
 "com.roidnet.wallpapers.backgrounds.offline":"wallpapers.backgrounds.offline",
 "com.roidnet.wallpapers.letters.backgrounds":"wallpapers.letters.backgrounds",
}
IOS_IDS = {"6761366387":"islamicwallpapers","6447482174":"phonewallpaper",
 "6762037962":"luxury.hearts.wallpapers","6762045863":"rose.flower.wallpapers",
 "6761616010":"wallpapers.backgrounds.offline","6761933198":"wallpapers.letters.backgrounds"}

data = urllib.parse.urlencode({"client_id":os.environ["ADMOB_CLIENT_ID"].strip(),
 "client_secret":os.environ["ADMOB_CLIENT_SECRET"].strip(),
 "refresh_token":os.environ["ADMOB_REFRESH_TOKEN"].strip(),"grant_type":"refresh_token"}).encode()
tok = json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", data=data, timeout=60))["access_token"]
H = {"Authorization":"Bearer "+tok}
def http(method, url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
        method=method, headers={**H, "Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8","replace")
        try: return e.code, json.loads(raw)
        except Exception: return e.code, {"raw":raw[:800]}

s, d = http("GET","https://admob.googleapis.com/v1/accounts")
acc_obj = d["account"][0]; acc = acc_obj["name"]
print("ACCOUNT keys=", sorted(acc_obj.keys()))
print("ACCOUNT currencyCode=", acc_obj.get("currencyCode"), "reportingTimeZone=", acc_obj.get("reportingTimeZone"))
def listall(kind, key):
    out, page = [], ""
    while True:
        q = "?pageSize=1000" + (("&pageToken="+urllib.parse.quote(page)) if page else "")
        s, d = http("GET", f"https://admob.googleapis.com/v1/{acc}/{kind}{q}")
        assert s == 200, (kind, s, str(d)[:500])
        out += d.get(key, []); page = d.get("nextPageToken","")
        if not page: return out
apps = listall("apps","apps"); units = listall("adUnits","adUnits")
print(f"TOTAL apps={len(apps)} units={len(units)}")
print("APP_OBJECT_KEYS", sorted({k for a in apps for k in a.keys()}))
print("UNIT_OBJECT_KEYS", sorted({k for u in units for k in u.keys()}))
byapp = collections.defaultdict(list)
for u in units: byapp[u.get("appId")].append(u)

label_of = {}   # appId -> (label, platform)
for a in apps:
    lnk = a.get("linkedAppInfo") or {}; man = a.get("manualAppInfo") or {}
    sid = lnk.get("appStoreId") or ""
    label = TARGETS.get(sid) if a.get("platform")=="ANDROID" else IOS_IDS.get(sid)
    if not label: continue
    label_of[a["appId"]] = (label, a.get("platform"))
    print(f"RECORD {label} {a.get('platform')} tail={a['appId'][-10:]} approval={a.get('appApprovalState')} "
          f"store_id={sid} linked_name={lnk.get('displayName')!r} manual_name={man.get('displayName')!r} "
          f"displayName={a.get('displayName')!r} units={len(byapp[a['appId']])}")
    for u in sorted(byapp[a["appId"]], key=lambda x: x.get("adFormat") or ""):
        print(f"  UNIT {label} {a.get('platform')} format={u.get('adFormat')} tail={(u.get('adUnitId') or '')[-10:]} "
              f"name={u.get('displayName')!r} types={u.get('adTypes')}")
print("MATCHED_RECORDS", len(label_of))

# Date windows: complete days ending yesterday (UTC), plus today partial separately.
today = datetime.now(timezone.utc).date()
end = today - timedelta(days=1); start28 = end - timedelta(days=27); start7 = end - timedelta(days=6)
print(f"WINDOWS today_utc={today} complete7={start7}..{end} complete28={start28}..{end}")
def dt(x): return {"year":x.year,"month":x.month,"day":x.day}
METRICS = ["ESTIMATED_EARNINGS","IMPRESSIONS","CLICKS","AD_REQUESTS","MATCHED_REQUESTS",
           "MATCH_RATE","SHOW_RATE","IMPRESSION_CTR","IMPRESSION_RPM"]
def report(dims, d0, d1, currency):
    spec = {"dateRange":{"startDate":dt(d0),"endDate":dt(d1)},"dimensions":dims,
            "metrics":METRICS,"localizationSettings":{"currencyCode":currency,"languageCode":"en-US"}}
    return http("POST", f"https://admob.googleapis.com/v1/{acc}/networkReport:generate", {"reportSpec":spec})

s, stream = report(["DATE","APP","FORMAT"], start28, today, "TRY")
print("REPORT_FORMAT status=", s, "rows=", len(stream) if isinstance(stream, list) else str(stream)[:600])
rows = []
if s == 200 and isinstance(stream, list):
    for item in stream:
        if not isinstance(item, dict): continue
        if "header" in item: print("REPORT_HEADER", json.dumps(item["header"])[:500])
        if "footer" in item: print("REPORT_FOOTER", json.dumps(item["footer"])[:500])
        row = item.get("row")
        if not row: continue
        dv, mv = row["dimensionValues"], row["metricValues"]
        aid = dv["APP"]["value"]
        if aid not in label_of: continue
        def micros(k): return int(mv[k].get("microsValue",0))/1e6 if k in mv else 0.0
        def integ(k): return int(mv[k].get("integerValue",0)) if k in mv else 0
        def dbl(k): return float(mv[k].get("doubleValue",0)) if k in mv else 0.0
        rows.append(dict(day=dv["DATE"]["value"], app=aid, fmt=dv["FORMAT"]["value"],
            earn=micros("ESTIMATED_EARNINGS"), imp=integ("IMPRESSIONS"), clk=integ("CLICKS"),
            req=integ("AD_REQUESTS"), matched=integ("MATCHED_REQUESTS"),
            match_rate=dbl("MATCH_RATE"), show_rate=dbl("SHOW_RATE"),
            ctr=dbl("IMPRESSION_CTR"), rpm=micros("IMPRESSION_RPM")))
print("TARGET_ROWS", len(rows))
if rows: print("SAMPLE_ROW", json.dumps(rows[0]))

def agg(sel):
    e=sum(r["earn"] for r in sel); imp=sum(r["imp"] for r in sel); clk=sum(r["clk"] for r in sel)
    req=sum(r["req"] for r in sel); mat=sum(r["matched"] for r in sel)
    return dict(earn=round(e,2), imp=imp, clk=clk, req=req, matched=mat,
        ecpm=round(e/imp*1000,2) if imp else None,
        ctr_pct=round(clk/imp*100,2) if imp else None,
        match_pct=round(mat/req*100,1) if req else None,
        show_pct=round(imp/mat*100,1) if mat else None)
def dstr(x): return x.strftime("%Y%m%d")
windows = {"7d":(dstr(start7),dstr(end)), "28d":(dstr(start28),dstr(end)), "today_partial":(dstr(today),dstr(today))}
for w,(a,b) in windows.items():
    print(f"== WINDOW {w} {a}..{b} TRY ==")
    for label in TARGETS.values():
        for plat in ("ANDROID","IOS"):
            aids=[aid for aid,(l,p) in label_of.items() if l==label and p==plat]
            sel=[r for r in rows if r["app"] in aids and a<=r["day"]<=b]
            print(f"APP {w} {label} {plat} {json.dumps(agg(sel))}")
        aids=[aid for aid,(l,p) in label_of.items() if l==label]
        sel=[r for r in rows if r["app"] in aids and a<=r["day"]<=b]
        print(f"APP {w} {label} BOTH {json.dumps(agg(sel))}")
    aids=list(label_of)
    sel=[r for r in rows if r["app"] in aids and a<=r["day"]<=b]
    print(f"ALL6 {w} {json.dumps(agg(sel))}")
    # by format (both platforms, all 6, and islamic+phone separately)
    for scope, scope_aids in [("ALL6",aids),
        ("islamicwallpapers",[x for x,(l,p) in label_of.items() if l=="islamicwallpapers"]),
        ("phonewallpaper",[x for x,(l,p) in label_of.items() if l=="phonewallpaper"])]:
        fmts=sorted({r["fmt"] for r in rows if r["app"] in scope_aids})
        for f in fmts:
            sel=[r for r in rows if r["app"] in scope_aids and r["fmt"]==f and a<=r["day"]<=b]
            print(f"FORMAT {w} {scope} {f} {json.dumps(agg(sel))}")

print("== DAILY 28d+today TRY (both platforms per app) ==")
days=sorted({r["day"] for r in rows})
for day in days:
    parts=[]
    for label in TARGETS.values():
        aids=[aid for aid,(l,p) in label_of.items() if l==label]
        sel=[r for r in rows if r["app"] in aids and r["day"]==day]
        g=agg(sel); parts.append(f"{label}={g['earn']}/{g['imp']}imp")
    sel=[r for r in rows if r["day"]==day]
    print(f"DAY {day} ALL6_earn={agg(sel)['earn']} ALL6_imp={agg(sel)['imp']} | "+" ".join(parts))
# Account-wide daily total for context (all apps, DATE only)
s2, stream2 = report(["DATE"], start28, today, "TRY")
print("REPORT_ACCOUNT_DAILY status=", s2)
if s2==200 and isinstance(stream2,list):
    for item in stream2:
        row=item.get("row") if isinstance(item,dict) else None
        if not row: continue
        dv,mv=row["dimensionValues"],row["metricValues"]
        print(f"ACCOUNT_DAY {dv['DATE']['value']} earn={int(mv['ESTIMATED_EARNINGS'].get('microsValue',0))/1e6:.2f} "
              f"imp={mv['IMPRESSIONS'].get('integerValue')} clk={mv['CLICKS'].get('integerValue')}")
print("DONE")
