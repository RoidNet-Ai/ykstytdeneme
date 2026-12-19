#!/usr/bin/env python3
"""Omar 2 read-only audit, hosted in ykstytdeneme (public host, existing CI secrets).
Reads Apple / Google Play / AdMob / RevenueCat + dashboard answers + code version.
Never writes to any store. Play uses an edit that is deleted uncommitted (standard
read pattern). External/client apps are excluded by identity guard before any call.
Report: omar2-report.md + omar2-report.json. Secrets are never printed.
"""
import argparse, base64, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone

ASC_KEY_ID = "XNCL6YSP92"  # public identifier, same as factory_collect.py
ASC_ISSUER = "b2ce6a35-e81a-49bf-8d70-71266b8ae739"

def http(method, url, headers=None, data=None):
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read().decode("utf-8", "replace")
            try: return r.status, json.loads(body) if body else {}
            except json.JSONDecodeError: return r.status, {"raw": body[:300]}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try: return e.code, json.loads(raw)
        except json.JSONDecodeError: return e.code, {"raw": raw[:300]}
    except Exception as e:
        return 0, {"error": type(e).__name__}

def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()

def asc_token():
    key = os.environ.get("ASC_KEY_P8") or ""
    if not key: return None
    try:
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec, utils
        pem = key if "BEGIN" in key else "-----BEGIN PRIVATE KEY-----\n" + key + "\n-----END PRIVATE KEY-----"
        priv = serialization.load_pem_private_key(pem.encode(), None)
        now = int(time.time())
        head = b64u(json.dumps({"alg": "ES256", "kid": ASC_KEY_ID, "typ": "JWT"}).encode())
        pay = b64u(json.dumps({"iss": ASC_ISSUER, "iat": now, "exp": now + 900,
                               "aud": "appstoreconnect-v1"}).encode())
        der = priv.sign(f"{head}.{pay}".encode(), ec.ECDSA(hashes.SHA256()))
        r, s = utils.decode_dss_signature(der)
        sig = b64u(r.to_bytes(32, "big") + s.to_bytes(32, "big"))
        return f"{head}.{pay}.{sig}"
    except Exception:
        return None

def apple(package):
    tok = asc_token()
    if not tok: return {"available": False, "reason": "ASC_KEY_P8 absent or invalid"}
    H = {"Authorization": f"Bearer {tok}", "Accept": "application/json"}
    q = urllib.parse.urlencode({"filter[bundleId]": package, "limit": 5})
    st, data = http("GET", f"https://api.appstoreconnect.apple.com/v1/apps?{q}", H)
    items = data.get("data", []) if isinstance(data, dict) else []
    if not items: return {"available": st == 200, "status": st, "apps_found": 0}
    app = items[0]; aid = app["id"]
    out = {"available": True, "id": aid, "name": app["attributes"].get("name"),
           "bundleId": app["attributes"].get("bundleId"),
           "primaryLocale": app["attributes"].get("primaryLocale")}
    st, v = http("GET", f"https://api.appstoreconnect.apple.com/v1/apps/{aid}/appStoreVersions?limit=5", H)
    out["versions"] = [{"version": x["attributes"].get("versionString"),
                        "state": x["attributes"].get("appStoreState"),
                        "releaseType": x["attributes"].get("releaseType")}
                       for x in v.get("data", [])] if isinstance(v, dict) else []
    if v.get("data"):
        vid = v["data"][0]["id"]
        st, loc = http("GET", f"https://api.appstoreconnect.apple.com/v1/appStoreVersions/{vid}/appStoreVersionLocalizations?limit=50", H)
        locs = loc.get("data", []) if isinstance(loc, dict) else []
        out["locales"] = [x["attributes"].get("locale") for x in locs]
        shots = 0
        for x in locs[:10]:
            st, ss = http("GET", f"https://api.appstoreconnect.apple.com/v1/appStoreVersionLocalizations/{x['id']}/appScreenshotSets?limit=20", H)
            for sset in (ss.get("data", []) if isinstance(ss, dict) else []):
                st, im = http("GET", f"https://api.appstoreconnect.apple.com/v1/appScreenshotSets/{sset['id']}/appScreenshots?limit=20", H)
                shots += len(im.get("data", [])) if isinstance(im, dict) else 0
        out["screenshots_counted"] = shots
    st, iap = http("GET", f"https://api.appstoreconnect.apple.com/v1/apps/{aid}/inAppPurchasesV2?limit=50", H)
    out["iap"] = [{"productId": x["attributes"].get("productId"), "state": x["attributes"].get("state")}
                  for x in iap.get("data", [])] if isinstance(iap, dict) else []
    st, grp = http("GET", f"https://api.appstoreconnect.apple.com/v1/apps/{aid}/subscriptionGroups?limit=10", H)
    subs = []
    for g in (grp.get("data", []) if isinstance(grp, dict) else []):
        st, sp = http("GET", f"https://api.appstoreconnect.apple.com/v1/subscriptionGroups/{g['id']}/subscriptions?limit=50", H)
        subs += [{"productId": x["attributes"].get("productId"), "state": x["attributes"].get("state")}
                 for x in sp.get("data", [])] if isinstance(sp, dict) else []
    out["subscriptions"] = subs
    return out

def play(package):
    raw = os.environ.get("PLAY_SA_JSON") or ""
    if not raw: return {"available": False, "reason": "PLAY_SA_JSON absent"}
    try:
        from google.oauth2 import service_account
        from google.auth.transport.requests import Request as GReq
        creds = service_account.Credentials.from_service_account_info(
            json.loads(raw), scopes=["https://www.googleapis.com/auth/androidpublisher"])
        creds.refresh(GReq()); token = creds.token
    except Exception as e:
        return {"available": False, "reason": f"auth failed: {type(e).__name__}"}
    H = {"Authorization": f"Bearer {token}", "Accept": "application/json",
         "Content-Type": "application/json"}
    base = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{urllib.parse.quote(package, safe='')}"
    out = {"available": False}
    st, edit = http("POST", base + "/edits", H, b"{}")
    if st >= 400 or not edit.get("id"):
        out["edit_status"] = st; return out
    eid = edit["id"]
    try:
        st, listings = http("GET", f"{base}/edits/{eid}/listings", H)
        ls = listings.get("listings", []) if isinstance(listings, dict) else []
        out["listings"] = [{"language": x.get("language"), "title": x.get("title")} for x in ls]
        imgs = {}
        for x in ls[:10]:
            lang = x.get("language")
            for kind in ("phoneScreenshots", "featureGraphic", "icon"):
                st, im = http("GET", f"{base}/edits/{eid}/listings/{lang}/{kind}", H)
                imgs.setdefault(lang, {})[kind] = len(im.get("images", [])) if isinstance(im, dict) else 0
        out["images"] = imgs
        st, tracks = http("GET", f"{base}/edits/{eid}/tracks", H)
        out["tracks"] = [{"track": t.get("track"),
                          "releases": [{"status": r.get("status"),
                                        "versionCodes": r.get("versionCodes")}
                                       for r in t.get("releases", [])]}
                         for t in (tracks.get("tracks", []) if isinstance(tracks, dict) else [])]
    finally:
        http("DELETE", f"{base}/edits/{eid}", H)  # uncommitted edit deleted: no store change
    st, prods = http("GET", base + "/inappproducts", H)
    out["inappproducts"] = [p.get("sku") for p in prods.get("inappproduct", [])] if isinstance(prods, dict) else []
    st, subs = http("GET", base + "/subscriptions", H)
    out["subscriptions"] = [s.get("productId") for s in subs.get("subscriptions", [])] if isinstance(subs, dict) else []
    out["available"] = True
    return out

def admob(package, slug):
    cid, secret, refresh = (os.environ.get("ADMOB_CLIENT_ID"), os.environ.get("ADMOB_CLIENT_SECRET"),
                            os.environ.get("ADMOB_REFRESH_TOKEN"))
    if not (cid and secret and refresh): return {"available": False, "reason": "ADMOB_* absent"}
    form = urllib.parse.urlencode({"client_id": cid, "client_secret": secret,
                                   "refresh_token": refresh, "grant_type": "refresh_token"}).encode()
    st, tok = http("POST", "https://oauth2.googleapis.com/token",
                   {"Content-Type": "application/x-www-form-urlencoded"}, form)
    if st != 200 or "access_token" not in tok:
        return {"available": False, "status": st, "reason": "oauth refresh failed"}
    H = {"Authorization": f"Bearer {tok['access_token']}", "Accept": "application/json"}
    st, accounts = http("GET", "https://admob.googleapis.com/v1/accounts", H)
    accts = accounts.get("account", []) if isinstance(accounts, dict) else []
    if not accts: return {"available": False, "status": st}
    name = accts[0]["name"]
    st, apps = http("GET", f"https://admob.googleapis.com/v1/{name}/apps?pageSize=1000", H)
    all_apps = apps.get("apps", []) if isinstance(apps, dict) else []
    matched = []
    for a in all_apps:
        linked = (a.get("linkedAppInfo") or {}).get("appStoreId", "")
        manual = (a.get("manualAppInfo") or {}).get("displayName", "")
        if linked == package or slug.lower() in manual.lower().replace(" ", ""):
            matched.append({"name": a.get("name"), "platform": a.get("platform"),
                            "appStoreId": linked, "displayName": manual})
    st, units = http("GET", f"https://admob.googleapis.com/v1/{name}/adUnits?pageSize=1000", H)
    all_units = units.get("adUnits", []) if isinstance(units, dict) else []
    for m in matched:
        m["units"] = sum(1 for u in all_units if u.get("appId") == m["name"].split("/")[-1]
                         or u.get("appId") == m["name"])
    return {"available": True, "apps_total": len(all_apps), "matched": matched,
            "units_total": len(all_units)}

def revenuecat(slug):
    key = os.environ.get("REVENUECAT_DEV_KEY") or ""
    if not key: return {"available": False, "reason": "REVENUECAT_DEV_KEY absent"}
    H = {"Authorization": f"Bearer {key}", "Accept": "application/json"}
    st, data = http("GET", "https://api.revenuecat.com/v2/projects?limit=100", H)
    items = data.get("items", []) if isinstance(data, dict) else []
    matched = [p for p in items if slug.lower() in (p.get("name") or "").lower().replace(" ", "")]
    out = {"available": st == 200, "projects_total": len(items), "matched": []}
    for p in matched:
        entry = {"id": p.get("id"), "name": p.get("name")}
        st, apps = http("GET", f"https://api.revenuecat.com/v2/projects/{p['id']}/apps?limit=50", H)
        entry["apps"] = [{"type": a.get("type"), "bundle_id": (a.get("app_store") or {}).get("bundle_id"),
                          "package_name": (a.get("play_store") or {}).get("package_name")}
                         for a in (apps.get("items", []) if isinstance(apps, dict) else [])]
        st, prods = http("GET", f"https://api.revenuecat.com/v2/projects/{p['id']}/products?limit=100", H)
        entry["products"] = [x.get("store_identifier") for x in
                             (prods.get("items", []) if isinstance(prods, dict) else [])]
        out["matched"].append(entry)
    return out

def dashboard(slug):
    url = f"https://raw.githubusercontent.com/RoidNet-Ai/roidnet-dashboard/main/apps/data/{slug}.json"
    st, data = http("GET", url, {"Accept": "application/json"})
    if st != 200 or not isinstance(data, dict):
        return {"available": False, "status": st, "url": f"https://roidnet-ai.github.io/roidnet-dashboard/apps/#{slug}"}
    keys = sorted(data.keys())
    pkg = data.get("package") or data.get("packageName") or (data.get("basics") or {}).get("package")
    return {"available": True, "url": f"https://roidnet-ai.github.io/roidnet-dashboard/apps/#{slug}",
            "top_keys": keys, "package_in_answers": pkg}

def code_version(slug):
    tok = os.environ.get("GITHUB_TOKEN") or ""
    H = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if tok: H["Authorization"] = f"Bearer {tok}"
    st, data = http("GET", f"https://api.github.com/repos/RoidNet-Ai/{slug}/contents/pubspec.yaml", H)
    if st != 200 or not isinstance(data, dict) or "content" not in data:
        return {"available": False, "status": st, "repo": f"RoidNet-Ai/{slug}"}
    text = base64.b64decode(data["content"]).decode("utf-8", "replace")
    m = re.search(r"^version:\s*(\S+)", text, re.M)
    return {"available": True, "repo": f"RoidNet-Ai/{slug}", "version": m.group(1) if m else None}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--app", required=True)
    ap.add_argument("--package", required=True)
    args = ap.parse_args()
    if not args.package.startswith("com.roidnet."):
        print(json.dumps({"blocked": "external/client app excluded by identity guard",
                          "app": args.app, "package": args.package}, ensure_ascii=False))
        return 2
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    r = {"app": args.app, "package": args.package, "mode": "read-only", "checked_at": now,
         "code": code_version(args.app), "apple": apple(args.package),
         "google_play": play(args.package), "admob": admob(args.package, args.app),
         "revenuecat": revenuecat(args.app), "dashboard_answers": dashboard(args.app)}
    problems = []
    def prob(title, sev, evidence, fix, owner):
        problems.append({"title": title, "severity": sev, "evidence": evidence,
                         "fix": fix, "owner": owner,
                         "verify": "Re-run Omar 2 host audit and confirm the evidence changed."})
    if not r["apple"].get("available") or r["apple"].get("apps_found") == 0:
        prob("Apple app not readable/found", "high", json.dumps(r["apple"])[:200],
             "Verify bundle id and ASC access.", "Musa/Muse")
    if not r["google_play"].get("available"):
        prob("Google Play not readable", "high", json.dumps(r["google_play"])[:200],
             "Verify package and Play service account access.", "Musa/Muse")
    if r["admob"].get("available") and not r["admob"].get("matched"):
        prob("No AdMob record matched", "medium", f"apps_total={r['admob'].get('apps_total')}",
             "Match/rename the correct AdMob record; never guess.", "Musa/Muse")
    if r["revenuecat"].get("available") and not r["revenuecat"].get("matched"):
        prob("No RevenueCat project matched", "medium",
             f"projects_total={r['revenuecat'].get('projects_total')}",
             "Create/link the project and match products.", "Musa/Muse")
    if not r["dashboard_answers"].get("available"):
        prob("Dashboard answers page missing", "medium", r["dashboard_answers"].get("url", ""),
             "Add the app answers page per dashboard template.", "Musa/Muse")
    elif r["dashboard_answers"].get("package_in_answers") not in (None, args.package):
        prob("Dashboard answers package mismatch", "high",
             f"dashboard={r['dashboard_answers'].get('package_in_answers')} live={args.package}",
             "Correct dashboard answers to live identity.", "Musa/Muse")
    if r["apple"].get("available") and r["apple"].get("screenshots_counted") == 0:
        prob("Apple screenshots counted zero", "high", "screenshots_counted=0",
             "Omar 1 prepares store images; Muse reviews before upload.", "Omar 1")
    r["problems"] = problems
    with open("omar2-report.json", "w") as f: json.dump(r, f, ensure_ascii=False, indent=2)
    lines = [f"# Omar 2 audit report — {args.app}", "",
             "To: Omar 1 and Musa/Muse", f"Checked: {now} (host run, read-only)",
             f"Package/bundle: {args.package}", "",
             "## Verdict",
             f"{'Problems found: ' + str(len(problems)) if problems else 'No blocking mismatch found by this probe.'}",
             "", "## Problems"]
    if not problems: lines.append("- None found by this probe.")
    for i, p in enumerate(problems, 1):
        lines += [f"### {i}. {p['title']}", f"- Severity: {p['severity']}",
                  f"- Evidence: {p['evidence']}", f"- Proposed fix: {p['fix']}",
                  f"- Owner: {p['owner']}", f"- Verification after fix: {p['verify']}", ""]
    lines += ["## Matching matrix",
              "| Check | Code | Apple | Google Play | AdMob | RevenueCat | Dashboard answers | Verdict |",
              "|---|---|---|---|---|---|---|---|",
              f"| Identity | {r['code'].get('repo')} | {r['apple'].get('bundleId')} | {args.package} | matched={len(r['admob'].get('matched', []))} | matched={len(r['revenuecat'].get('matched', []))} | {r['dashboard_answers'].get('package_in_answers')} | see problems |",
              f"| Version | {r['code'].get('version')} | {(r['apple'].get('versions') or [{}])[0].get('version')} {(r['apple'].get('versions') or [{}])[0].get('state')} | tracks={len(r['google_play'].get('tracks', []))} | - | - | - | see problems |",
              f"| Images | - | screenshots={r['apple'].get('screenshots_counted')} | {json.dumps(r['google_play'].get('images', {}))[:120]} | - | - | - | see problems |",
              f"| Products | - | iap={len(r['apple'].get('iap', []))} subs={len(r['apple'].get('subscriptions', []))} | iap={len(r['google_play'].get('inappproducts', []))} subs={len(r['google_play'].get('subscriptions', []))} | units_total={r['admob'].get('units_total')} | products={sum(len(m.get('products', [])) for m in r['revenuecat'].get('matched', []))} | - | see problems |",
              "", "## Dashboard answers vs live reality",
              f"- Dashboard page: {r['dashboard_answers'].get('url')}",
              f"- Available: {r['dashboard_answers'].get('available')}; package in answers: {r['dashboard_answers'].get('package_in_answers')}",
              "", "## Raw evidence (no secrets, no financial values)",
              "```json", json.dumps(r, ensure_ascii=False, indent=2)[:9000], "```"]
    report = "\n".join(lines)
    with open("omar2-report.md", "w") as f: f.write(report)
    print(report)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
