# Read-only AdMob nusuk revenue diagnosis. CI secrets only, never prints secrets.
import os, json, urllib.request, urllib.parse, urllib.error, collections
from datetime import date, timedelta, datetime, timezone

TARGETS = {
 "com.roidnet.nusuk.hajj.omra":"nusuk",
 "com.roidnet.islamicwallpapers":"islamicwallpapers",
 "com.roidnet.phonewallpaper":"phonewallpaper",
}
IOS_IDS = {"6760889643":"nusuk","6761366387":"islamicwallpapers","6447482174":"phonewallpaper"}

data = urllib.parse.urlencode({"client_id":os.environ["ADMOB_CLIENT_ID"].strip(),
 "client_secret":os.environ["ADMOB_CLIENT_SECRET"].strip(),
 "refresh_token":os.environ["ADMOB_REFRESH_TOKEN"].strip(),"grant_type":"refresh_token"}).encode()
tok = json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", data=data, timeout=60))["access_token"]
H = {"Authorization":"Bearer "+tok}
def http(method, url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
        method=method, headers={**H, "Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8","replace")
        try: return e.code, json.loads(raw)
        except Exception: return e.code, {"raw":raw[:800]}

s, d = http("GET","https://admob.googleapis.com/v1/accounts")
acc_obj = d["account"][0]; acc = acc_obj["name"]
print("ACCOUNT currency=", acc_obj.get("currencyCode"), "tz=", acc_obj.get("reportingTimeZone"), "now_utc=", datetime.now(timezone.utc).isoformat())
def listall(kind, key):
    out, page = [], ""
    while True:
        q = "?pageSize=1000" + (("&pageToken="+urllib.parse.quote(page)) if page else "")
        s, d = http("GET", f"https://admob.googleapis.com/v1/{acc}/{kind}{q}")
        assert s == 200, (kind, s, str(d)[:500])
        out += d.get(key, []); page = d.get("nextPageToken","")
        if not page: return out
apps = listall("apps","apps"); units = listall("adUnits","adUnits")
byapp = collections.defaultdict(list)
for u in units: byapp[u.get("appId")].append(u)
label_of = {}
for a in apps:
    lnk = a.get("linkedAppInfo") or {}; man = a.get("manualAppInfo") or {}
    sid = lnk.get("appStoreId") or ""
    label = TARGETS.get(sid) if a.get("platform")=="ANDROID" else IOS_IDS.get(sid)
    if not label:
        # fallback by name containing nusuk (manual records)
        nm = ((lnk.get("displayName") or "") + " " + (man.get("displayName") or "")).lower()
        if "nusuk" in nm or "نسك" in nm: label = "nusuk"
        else: continue
    label_of[a["appId"]] = (label, a.get("platform"))
    print(f"RECORD {label} {a.get('platform')} tail={a['appId'][-10:]} approval={a.get('appApprovalState')} store_id={sid} name={lnk.get('displayName')!r} units={len(byapp[a['appId']])}")
    for u in sorted(byapp[a["appId"]], key=lambda x: x.get("adFormat") or ""):
        print(f"  UNIT {label} {a.get('platform')} format={u.get('adFormat')} tail={(u.get('adUnitId') or '')[-10:]} name={u.get('displayName')!r}")
print("MATCHED", len(label_of))

today = datetime.now(timezone.utc).date()
start = today - timedelta(days=14)
def dt(x): return {"year":x.year,"month":x.month,"day":x.day}
METRICS = ["ESTIMATED_EARNINGS","IMPRESSIONS","CLICKS","AD_REQUESTS","MATCHED_REQUESTS",
           "MATCH_RATE","SHOW_RATE","IMPRESSION_CTR","IMPRESSION_RPM"]
def report(dims, d0, d1):
    spec = {"dateRange":{"startDate":dt(d0),"endDate":dt(d1)},"dimensions":dims,
            "metrics":METRICS,"localizationSettings":{"currencyCode":"TRY","languageCode":"en-US"}}
    return http("POST", f"https://admob.googleapis.com/v1/{acc}/networkReport:generate", {"reportSpec":spec})
def parse(stream, dims):
    rows=[]
    if not isinstance(stream, list): return rows
    for item in stream:
        if not isinstance(item, dict): continue
        row = item.get("row")
        if not row: continue
        dv, mv = row["dimensionValues"], row["metricValues"]
        def micros(k): return int(mv[k].get("microsValue",0))/1e6 if k in mv else 0.0
        def integ(k): return int(mv[k].get("integerValue",0)) if k in mv else 0
        r = {dim: (dv[dim].get("value") or dv[dim].get("displayLabel") or "") for dim in dims if dim in dv}
        r.update(earn=micros("ESTIMATED_EARNINGS"), imp=integ("IMPRESSIONS"), clk=integ("CLICKS"),
                 req=integ("AD_REQUESTS"), matched=integ("MATCHED_REQUESTS"))
        rows.append(r)
    return rows
def agg(sel):
    e=sum(r["earn"] for r in sel); imp=sum(r["imp"] for r in sel); clk=sum(r["clk"] for r in sel)
    req=sum(r["req"] for r in sel); mat=sum(r["matched"] for r in sel)
    return dict(earn=round(e,2), imp=imp, clk=clk, req=req, matched=mat,
        ecpm=round(e/imp*1000,2) if imp else None,
        ctr_pct=round(clk/imp*100,2) if imp else None,
        match_pct=round(mat/req*100,1) if req else None,
        show_pct=round(imp/mat*100,1) if mat else None,
        req_per_imp=round(req/imp,1) if imp else None)

s, stream = report(["DATE","APP","FORMAT"], start, today)
print("REPORT DATE_APP_FORMAT status=", s, "range=", start, today)
rows = [r for r in parse(stream, ["DATE","APP","FORMAT"]) if r.get("APP") in label_of]
for r in rows:
    r["label"], r["plat"] = label_of[r["APP"]]
days = sorted({r["DATE"] for r in rows})
print("== DAILY per label/platform ==")
for day in days:
    for label in ["nusuk","islamicwallpapers","phonewallpaper"]:
        for plat in ["ANDROID","IOS"]:
            sel=[r for r in rows if r["DATE"]==day and r["label"]==label and r["plat"]==plat]
            if sel: print(f"DAY {day} {label} {plat} {json.dumps(agg(sel))}")
        sel=[r for r in rows if r["DATE"]==day and r["label"]==label]
        if sel: print(f"DAY {day} {label} BOTH {json.dumps(agg(sel))}")
print("== NUSUK FORMAT daily ==")
for day in days:
    for plat in ["ANDROID","IOS"]:
        for f in sorted({r["FORMAT"] for r in rows if r["label"]=="nusuk"}):
            sel=[r for r in rows if r["DATE"]==day and r["label"]=="nusuk" and r["plat"]==plat and r["FORMAT"]==f]
            if sel: print(f"FMT {day} {plat} {f} {json.dumps(agg(sel))}")
# yesterday vs today summary ratios
yday = (today-timedelta(days=1)).strftime("%Y%m%d"); tday = today.strftime("%Y%m%d")
print(f"== COMPARE yesterday={yday} full vs today={tday} partial ==")
for label in ["nusuk","islamicwallpapers","phonewallpaper"]:
    for plat in ["ANDROID","IOS","BOTH"]:
        def sel(day):
            return [r for r in rows if r["DATE"]==day and r["label"]==label and (plat=="BOTH" or r["plat"]==plat)]
        a,b = agg(sel(yday)), agg(sel(tday))
        ratio = round(b["earn"]/a["earn"]*100,1) if a["earn"] else None
        print(f"CMP {label} {plat} yday={json.dumps(a)} today={json.dumps(b)} earn_today_pct_of_yday={ratio}")
for f in sorted({r["FORMAT"] for r in rows if r["label"]=="nusuk"}):
    a=agg([r for r in rows if r["DATE"]==yday and r["label"]=="nusuk" and r["FORMAT"]==f])
    b=agg([r for r in rows if r["DATE"]==tday and r["label"]=="nusuk" and r["FORMAT"]==f])
    print(f"CMP_FMT nusuk {f} yday={json.dumps(a)} today={json.dumps(b)} earn_pct={round(b['earn']/a['earn']*100,1) if a['earn'] else None}")

# account-wide daily
s2, stream2 = report(["DATE"], start, today)
print("REPORT ACCOUNT_DAILY status=", s2)
for r in parse(stream2, ["DATE"]):
    print(f"ACCOUNT_DAY {r['DATE']} {json.dumps(agg([r]))}")

# try version / ad unit dimensions
for dims in [["DATE","APP","APP_VERSION_NAME"],["DATE","APP","AD_UNIT"],["DATE","APP","PLATFORM"]]:
    s3, stream3 = report(dims, today-timedelta(days=3), today)
    print("REPORT_TRY", dims, "status=", s3, ("" if s3==200 else str(stream3)[:400]))
    if s3==200:
        rr=[r for r in parse(stream3, dims) if r.get("APP") in label_of and label_of[r["APP"]][0]=="nusuk"]
        for r in sorted(rr, key=lambda x:(x.get("DATE",""), str(x))):
            print("  VROW", json.dumps({k:v for k,v in r.items() if k!="APP"}), "plat=", label_of[r["APP"]][1])

# Deep cuts: country, version x format, platform x country (last 4 days)
for dims in [["DATE","APP","COUNTRY"],["DATE","APP","FORMAT","APP_VERSION_NAME"],["DATE","APP","COUNTRY","FORMAT"]]:
    s4, stream4 = report(dims, today-timedelta(days=3), today)
    print("DEEP_REPORT", dims, "status=", s4, ("" if s4==200 else str(stream4)[:400]))
    if s4==200:
        rr=[r for r in parse(stream4, dims) if r.get("APP") in label_of and label_of[r["APP"]][0]=="nusuk"]
        # aggregate yesterday vs today by remaining dims
        keys=sorted({tuple(r.get(d,"") for d in dims[2:])+(label_of[r["APP"]][1],) for r in rr})
        for k in keys:
            def sel(day):
                return [r for r in rr if r["DATE"]==day and tuple(r.get(d,"") for d in dims[2:])+(label_of[r["APP"]][1],)==k]
            a,b=agg(sel(yday)),agg(sel(tday))
            if a["earn"]>=1 or b["earn"]>=1 or a["req"]>=200:
                print("DEEP", dims[2:], k, "yday=",json.dumps(a),"today=",json.dumps(b))
print("DONE")

