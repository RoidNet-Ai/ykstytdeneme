# Read-only: print full AdMob app/unit ids for named manual apps.
import os, json, urllib.request, urllib.parse, collections
NAMES={"weddingledger","movingday","emergencybinder"}
data=urllib.parse.urlencode({"client_id":os.environ["ADMOB_CLIENT_ID"],"client_secret":os.environ["ADMOB_CLIENT_SECRET"],"refresh_token":os.environ["ADMOB_REFRESH_TOKEN"],"grant_type":"refresh_token"}).encode()
tok=json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token",data=data))["access_token"]
def get(p):
    r=urllib.request.Request("https://admob.googleapis.com"+p,headers={"Authorization":"Bearer "+tok})
    return json.load(urllib.request.urlopen(r))
acc=get("/v1/accounts")["account"][0]["name"]
def listall(kind,key):
    out,page=[],""
    while True:
        q="?pageSize=1000"+(("&pageToken="+urllib.parse.quote(page)) if page else "")
        d=get(f"/v1/{acc}/{kind}{q}"); out+=d.get(key,[]); page=d.get("nextPageToken","")
        if not page: return out
apps=listall("apps","apps"); units=listall("adUnits","adUnits")
by=collections.defaultdict(list)
for u in units: by[u.get("appId")].append(u)
for a in sorted(apps,key=lambda x:(x.get("displayName") or "",x.get("platform") or "")):
    name=a.get("displayName") or (a.get("manualAppInfo") or {}).get("displayName") or ""
    if name not in NAMES: continue
    print(f"OMAR3_APP name={name} platform={a.get('platform')} appId={a.get('appId')} approval={a.get('appApprovalState')} units={len(by[a['appId']])}")
    for u in sorted(by[a["appId"]],key=lambda u:u.get("adFormat") or ""):
        print(f"OMAR3_UNIT name={name} platform={a.get('platform')} format={u.get('adFormat')} adUnitId={u.get('adUnitId')} displayName={u.get('displayName')!r}")
print("OMAR3_DONE")
