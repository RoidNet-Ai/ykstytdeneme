
import os,json,urllib.request,urllib.parse,collections
data=urllib.parse.urlencode({"client_id":os.environ["ADMOB_CLIENT_ID"],"client_secret":os.environ["ADMOB_CLIENT_SECRET"],"refresh_token":os.environ["ADMOB_REFRESH_TOKEN"],"grant_type":"refresh_token"}).encode()
tok=json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token",data=data))["access_token"]
def get(path):
    r=urllib.request.Request("https://admob.googleapis.com"+path,headers={"Authorization":"Bearer "+tok})
    return json.load(urllib.request.urlopen(r))
acc=get("/v1/accounts")["account"][0]["name"]
def listall(kind,key):
    out=[]; page=""
    while True:
        q="?pageSize=1000"+(("&pageToken="+urllib.parse.quote(page)) if page else "")
        d=get(f"/v1/{acc}/{kind}{q}")
        out+=d.get(key,[])
        page=d.get("nextPageToken","")
        if not page: return out
apps=listall("apps","apps"); units=listall("adUnits","adUnits")
print(f"AUDIT apps={len(apps)} units={len(units)}")
print("AUDIT platforms",dict(collections.Counter(a.get("platform") for a in apps)))
print("AUDIT linked",sum(1 for a in apps if a.get("linkedAppInfo")), "manual",sum(1 for a in apps if a.get("manualAppInfo")))
names=collections.Counter((a.get("platform"),(a.get("manualAppInfo",{}).get("displayName") or a.get("linkedAppInfo",{}).get("displayName") or "").strip().lower()) for a in apps)
for (p,n),c in names.items():
    if c>1: print(f"AUDIT DUP_APP {c} {p} {n!r}")
byapp=collections.defaultdict(list)
for u in units: byapp[u.get("appId")].append(u)
appids={a["appId"] for a in apps}
print("AUDIT orphan_units",sum(1 for u in units if u.get("appId") not in appids))
for a in sorted(apps,key=lambda x:(x.get("manualAppInfo",{}).get("displayName") or x.get("linkedAppInfo",{}).get("displayName") or "").lower()):
    name=a.get("manualAppInfo",{}).get("displayName") or a.get("linkedAppInfo",{}).get("displayName") or ""
    us=byapp.get(a["appId"],[]); fmts=collections.Counter(u.get("adFormat") for u in us)
    if len(us)!=5 or any(v>1 for v in fmts.values()) or not name.strip():
        print(f"AUDIT APP_ISSUE units={len(us)} {a.get('platform')} {name!r} {dict(fmts)}")
print("AUDIT unit_formats",dict(collections.Counter(u.get("adFormat") for u in units)))
