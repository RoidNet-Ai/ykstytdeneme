# Read-only: verify specific AdMob app records and print their ad unit IDs.
# Secrets come from environment variables only and are never printed.
import os, json, urllib.request, urllib.parse, collections

TARGETS = {
    "6758792411": "asvabprep", "5843282098": "asvabprep",
    "7116693095": "nclexrn", "7497159017": "nclexrn",
    "8784997980": "realestateprep", "4654181283": "realestateprep",
    "5361950264": "ielts", "1311024616": "ielts",
    "7660810543": "satprep", "6180207918": "satprep",
    "1231133561": "pmpprep", "8423227874": "pmpprep",
    "2140091790": "anxietytoolkit", "1510335164": "anxietytoolkit",
    "1680996609": "sleepresetcoach", "6449932542": "sleepresetcoach",
    "7695740618": "smallbusinessdeductions", "1752827996": "smallbusinessdeductions",
    "1178112922": "freelancecontracts", "3672414322": "freelancecontracts",
    "4494541408": "toddlerspeech", "8242214727": "toddlerspeech",
    "5500501315": "visualschedule", "2320959152": "visualschedule",
}
EXTRA_NAMES = {"collage.arabic"}
ORDER = {"BANNER": 0, "INTERSTITIAL": 1, "REWARDED": 2, "NATIVE": 3, "APP_OPEN": 4}

data = urllib.parse.urlencode({
    "client_id": os.environ["ADMOB_CLIENT_ID"],
    "client_secret": os.environ["ADMOB_CLIENT_SECRET"],
    "refresh_token": os.environ["ADMOB_REFRESH_TOKEN"],
    "grant_type": "refresh_token",
}).encode()
tok = json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", data=data))["access_token"]

def get(path):
    r = urllib.request.Request("https://admob.googleapis.com" + path,
                               headers={"Authorization": "Bearer " + tok})
    return json.load(urllib.request.urlopen(r))

acc = get("/v1/accounts")["account"][0]["name"]

def listall(kind, key):
    out, page = [], ""
    while True:
        q = "?pageSize=1000" + (("&pageToken=" + urllib.parse.quote(page)) if page else "")
        d = get(f"/v1/{acc}/{kind}{q}")
        out += d.get(key, [])
        page = d.get("nextPageToken", "")
        if not page:
            return out

apps = listall("apps", "apps")
units = listall("adUnits", "adUnits")
byapp = collections.defaultdict(list)
for u in units:
    byapp[u.get("appId")].append(u)

print(f"VERIFY apps={len(apps)} units={len(units)}")
found = set()
for a in sorted(apps, key=lambda x: (x.get("platform") or "", (x.get("displayName") or "").lower())):
    app_id = a.get("appId") or ""
    tail = app_id[-10:]
    man = a.get("manualAppInfo") or {}
    name = a.get("displayName") or man.get("displayName") or ""
    if tail not in TARGETS and name not in EXTRA_NAMES:
        continue
    found.add(tail)
    own = sorted(byapp.get(app_id, []), key=lambda u: ORDER.get(u.get("adFormat"), 99))
    print(f"VERIFY_APP platform={a.get('platform')} tail={tail} appId={app_id} "
          f"name={name!r} manual={man.get('displayName') or ''!r} "
          f"expected={TARGETS.get(tail, 'collage.arabic')!r} "
          f"approval={a.get('appApprovalState')} units={len(own)}")
    for u in own:
        print(f"VERIFY_UNIT tail={tail} format={u.get('adFormat')} "
              f"adUnitId={u.get('adUnitId')} displayName={u.get('displayName')!r} "
              f"types={','.join(u.get('adTypes') or [])}")
print("VERIFY_MISSING", sorted(set(TARGETS) - found))
print("VERIFY_DONE")
