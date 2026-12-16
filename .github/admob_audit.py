import os, json, urllib.request, urllib.parse, collections, re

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

def norm(s):
    return re.sub(r"[^a-z0-9]+", "", (s or "").lower())

def info(a):
    man = a.get("manualAppInfo") or {}
    lnk = a.get("linkedAppInfo") or {}
    name = a.get("displayName") or man.get("displayName") or lnk.get("displayName") or ""
    return {
        "platform": a.get("platform"),
        "name": name,
        "manual": man.get("displayName") or "",
        "linked_name": lnk.get("displayName") or "",
        "store_id": lnk.get("appStoreId") or "",
        "approval": a.get("appApprovalState") or "",
        "app_tail": (a.get("appId") or "")[-10:],
        "units": len(byapp.get(a["appId"], [])),
        "formats": dict(collections.Counter(u.get("adFormat") for u in byapp.get(a["appId"], []))),
        "has_manual": bool(man),
        "has_linked": bool(lnk),
    }

rows = [info(a) for a in apps]
print(f"AUDIT apps={len(apps)} units={len(units)}")
print("AUDIT platforms", dict(collections.Counter(r["platform"] for r in rows)))
print("AUDIT both_linked_and_manual", sum(1 for r in rows if r["has_linked"] and r["has_manual"]),
      "linked_only", sum(1 for r in rows if r["has_linked"] and not r["has_manual"]),
      "manual_only", sum(1 for r in rows if r["has_manual"] and not r["has_linked"]),
      "neither", sum(1 for r in rows if not r["has_linked"] and not r["has_manual"]))
appids = {a["appId"] for a in apps}
print("AUDIT approval", dict(collections.Counter(r["approval"] for r in rows)))
print("AUDIT orphan_units", sum(1 for u in units if u.get("appId") not in appids))

for r in sorted(rows, key=lambda x: (x["platform"] or "", x["name"].lower())):
    print(f"APP_ROW {r['platform']} units={r['units']} tail={r['app_tail']} "
          f"name={r['name']!r} manual={r['manual']!r} linked_name={r['linked_name']!r} "
          f"store_id={r['store_id']!r} approval={r['approval']} formats={r['formats']}")

# Exact duplicate display name on same platform
names = collections.Counter((r["platform"], norm(r["name"])) for r in rows if norm(r["name"]))
for (p, n), c in sorted(names.items()):
    if c > 1:
        print(f"DUP_EXACT_NAME {c} {p} {n!r}")

# Same store id on same platform = true duplicate linked apps
sids = collections.Counter((r["platform"], r["store_id"]) for r in rows if r["store_id"])
for (p, s), c in sorted(sids.items()):
    if c > 1:
        print(f"DUP_STORE_ID {c} {p} {s!r}")

# Manual (unlinked) app whose name matches a linked app's store-id suffix
# or linked display name on the same platform: likely duplicate pair,
# e.g. manual slug app with units + linked store app with 0 units.
for r in rows:
    if r["has_linked"]:
        continue
    rn = norm(r["manual"] or r["name"])
    if not rn:
        continue
    for o in rows:
        if o is r or o["platform"] != r["platform"] or not o["store_id"]:
            continue
        suffix = norm(o["store_id"].rsplit(".", 1)[-1])
        if rn == suffix or rn == norm(o["store_id"]) or rn == norm(o["linked_name"]):
            print(f"PAIR_MANUAL_LINKED {r['platform']} manual={r['name']!r} units={r['units']} "
                  f"tail={r['app_tail']} <-> linked={o['name']!r} store_id={o['store_id']!r} "
                  f"units={o['units']} tail={o['app_tail']}")

# Focused search for LKBS-like names
for r in rows:
    hay = " ".join([r["name"], r["manual"], r["linked_name"], r["store_id"]]).lower()
    if any(k in hay for k in ("lkbs", "kbs", "kpss", "ekpss")):
        print(f"MATCH_K {r['platform']} units={r['units']} tail={r['app_tail']} "
              f"name={r['name']!r} manual={r['manual']!r} linked_name={r['linked_name']!r} "
              f"store_id={r['store_id']!r} approval={r['approval']} formats={r['formats']}")

for r in rows:
    if r["has_linked"] and r["units"] == 0:
        print(f"LINKED_ZERO_UNITS {r['platform']} name={r['name']!r} store_id={r['store_id']!r} tail={r['app_tail']}")
    if r["units"] != 5 or any(v > 1 for v in r["formats"].values()):
        print(f"APP_ISSUE units={r['units']} {r['platform']} {r['name']!r} {r['formats']}")

print("AUDIT unit_formats", dict(collections.Counter(u.get("adFormat") for u in units)))
print("AUDIT manual_only_names",
      [f"{r['platform']}:{r['name']}({r['units']})" for r in rows if r["has_manual"] and not r["has_linked"]])
