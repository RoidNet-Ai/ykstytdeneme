#!/usr/bin/env python3
"""Bulk products audit for every worked app (read-only, CI only).

Matrix per app from .github/factory_apps.json (com.roidnet.* guard only):
code product ids (public repo, GitHub API) + Google Play subscriptions /
one-time products (state, US price, regions) + Apple IAP/subscriptions
(state, USA price, availability, version/review state) + RevenueCat
project/apps credential flags/products/entitlements/offerings/packages.

Never creates, deletes, reprices, submits, withdraws or publishes.
Secrets come from CI env only and are never printed (booleans only).
Writes products_bulk_audit.json (artifact) and prints one compact line
per app plus a summary. On HTTP 429 from a provider, that provider is
stopped for the rest of the run and marked throttled in the output.
"""
import base64
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ASC = "https://api.appstoreconnect.apple.com"
ASC_KEY_ID = os.environ.get("ASC_KEY_ID", "XNCL6YSP92")
ASC_ISSUER_ID = os.environ.get(
    "ASC_ISSUER_ID", "b2ce6a35-e81a-49bf-8d70-71266b8ae739")
RC = "https://api.revenuecat.com/v2"
CALLS = {}
STOPPED = set()
LOCK = threading.Lock()


def http(method, url, token=None, body=None, raw=False, headers=None):
    host = urllib.parse.urlparse(url).netloc
    with LOCK:
        if host in STOPPED:
            return 429, None
        CALLS[host] = CALLS.get(host, 0) + 1
    h = dict(headers or {})
    if token:
        h["Authorization"] = "Bearer " + token
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            b = r.read()
            if raw:
                return r.status, b.decode("utf-8", "replace")
            return r.status, json.loads(b or b"{}")
    except urllib.error.HTTPError as e:
        if e.code == 429:
            with LOCK:
                STOPPED.add(host)
            print(f"THROTTLE 429 from {host}: provider stopped", flush=True)
        try:
            payload = e.read().decode("utf-8", "replace")
            return e.code, (payload if raw else json.loads(payload or "{}"))
        except Exception:
            return e.code, None
    except Exception:
        return 0, None


def b64url(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


# ------------------------------------------------------------------ tokens
def asc_token():
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    now = int(time.time())
    header = b64url(json.dumps(
        {"alg": "ES256", "kid": ASC_KEY_ID, "typ": "JWT"}).encode())
    claim = b64url(json.dumps({
        "iss": ASC_ISSUER_ID, "iat": now, "exp": now + 1200,
        "aud": "appstoreconnect-v1"}).encode())
    pem = os.environ["ASC_KEY_P8"].strip()
    if "BEGIN" not in pem:
        pem = ("-----BEGIN PRIVATE KEY-----\n" + pem +
               "\n-----END PRIVATE KEY-----")
    key = serialization.load_pem_private_key(pem.encode(), None)
    der = key.sign(f"{header}.{claim}".encode(), ec.ECDSA(hashes.SHA256()))
    r, s = utils.decode_dss_signature(der)
    sig = r.to_bytes(32, "big") + s.to_bytes(32, "big")
    return f"{header}.{claim}.{b64url(sig)}"


def play_token():
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request as GReq
    raw = ""
    for name in ("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON", "FIREBASE_SA_JSON",
                 "PLAY_SA_JSON"):
        if os.environ.get(name, "").strip():
            raw = os.environ[name]
            break
    if not raw:
        return None
    creds = service_account.Credentials.from_service_account_info(
        json.loads(raw),
        scopes=["https://www.googleapis.com/auth/androidpublisher"])
    creds.refresh(GReq())
    return creds.token


# -------------------------------------------------------------------- code
GH = "https://api.github.com"
CODE_FILE_RE = re.compile(
    r"(billing|purchase|paywall|revenue|subscription|entitlement|main|bootstrap|"
    r"in_?app|iap|products?|app_?config|config)", re.I)
SUFFIX_RE = re.compile(
    r"\b(?:[a-z][a-z0-9]*_)+(?:weekly|monthly|yearly|annual|"
    r"lifetime(?:_discount)?|discount)\b|\bremove_ads\b|\bno_ads\b")
QUOTED_RE = re.compile(r"""['"](weekly|monthly|yearly|annual|lifetime)['"]""")


def code_for(slug, pkg, gh_token):
    out = dict(repo=None, status="unknown", suffixes=[], full_ids=[],
               other_full_ids=[], rc_packages=[], offerings=[],
               entitlements=[], sdk_apple_key=False, sdk_google_key=False,
               sdk_test_key=False, files=[])
    if not gh_token:
        out["status"] = "no_github_token"
        return out
    hdr = {"Accept": "application/vnd.github+json",
           "X-GitHub-Api-Version": "2022-11-28"}
    tree = None
    for org in ("RoidNet-Ai", "RoidNet-Projects"):
        st, data = http(
            "GET", f"{GH}/repos/{org}/{urllib.parse.quote(slug, safe='')}"
                   "/git/trees/HEAD?recursive=1", gh_token, headers=hdr)
        if st == 200 and isinstance(data, dict) and data.get("tree"):
            out["repo"] = f"{org}/{slug}"
            tree = data["tree"]
            break
        out.setdefault("repo_status", []).append(st)
    if tree is None:
        out["status"] = "repo_not_readable"
        return out
    cands = []
    for node in tree:
        path = node.get("path") or ""
        if node.get("type") != "blob":
            continue
        if not path.endswith((".dart", ".kt", ".swift", ".java")):
            continue
        if "/test" in path or path.startswith("test/"):
            continue
        if (node.get("size") or 0) > 300000:
            continue
        if CODE_FILE_RE.search(path):
            prio = 0 if re.search(r"billing|purchase|paywall|revenue",
                                  path, re.I) else 1
            cands.append((prio, path))
    cands.sort()
    suffixes, full, other, pkgs, offs, ents = set(), set(), set(), set(), set(), set()
    for _, path in cands[:14]:
        st, text = http(
            "GET", f"{GH}/repos/{out['repo']}/contents/"
                   f"{urllib.parse.quote(path)}", gh_token, raw=True,
            headers={"Accept": "application/vnd.github.raw+json",
                     "X-GitHub-Api-Version": "2022-11-28"})
        if st != 200 or not isinstance(text, str):
            continue
        out["files"].append(path)
        for m in re.findall(r"com\.roidnet\.[\w]+(?:\.[\w]+)*", text):
            if m.startswith(pkg + "."):
                full.add(m[len(pkg) + 1:])
            elif m != pkg:
                other.add(m)
        suffixes.update(SUFFIX_RE.findall(text))
        suffixes.update(QUOTED_RE.findall(text))
        pkgs.update(re.findall(r"\$rc_\w+", text))
        offs.update(re.findall(r"""['"](default|welcome|ad_removal)['"]""",
                               text))
        ents.update(re.findall(
            r"""entitlement\w*\s*[:=(]\s*['"](\w+)['"]""", text, re.I))
        if re.search(r"\bappl_[A-Za-z0-9]{8,}", text):
            out["sdk_apple_key"] = True
        if re.search(r"\bgoog_[A-Za-z0-9]{8,}", text):
            out["sdk_google_key"] = True
        if re.search(r"\btest_[A-Za-z0-9]{8,}", text):
            out["sdk_test_key"] = True
    out.update(status="ok" if out["files"] else "no_billing_files",
               suffixes=sorted(suffixes), full_ids=sorted(full),
               other_full_ids=sorted(other)[:10],
               rc_packages=sorted(pkgs), offerings=sorted(offs),
               entitlements=sorted(ents))
    return out


# -------------------------------------------------------------------- Play
def money(p):
    if not p:
        return None
    return round(float(p.get("units") or 0) + (p.get("nanos") or 0) / 1e9, 2)


def play_for(pkg, token):
    out = dict(status=None, subs=[], one_time=[])
    if not token:
        out["status"] = "no_token"
        return out
    base = ("https://androidpublisher.googleapis.com/androidpublisher/v3"
            f"/applications/{pkg}")
    s1, subs = http("GET", base + "/subscriptions?pageSize=100", token)
    s2, otp = http("GET", base + "/oneTimeProducts?pageSize=100", token)
    out["http"] = [s1, s2]
    if s1 == 404 and s2 == 404:
        out["status"] = "no_record"
        return out
    out["status"] = "ok" if (s1 in (200, 204) or s2 in (200, 204)) else "error"
    for sub in ((subs or {}).get("subscriptions") or []) if s1 == 200 else []:
        plans = []
        for bp in sub.get("basePlans") or []:
            cfgs = bp.get("regionalConfigs") or []
            us = next((c.get("price") for c in cfgs
                       if c.get("regionCode") == "US"), None)
            auto = bp.get("autoRenewingBasePlanType") or {}
            prepaid = bp.get("prepaidBasePlanType") or {}
            plans.append(dict(
                id=bp.get("basePlanId"), state=bp.get("state"),
                period=auto.get("billingPeriodDuration") or
                prepaid.get("billingPeriodDuration"),
                usd=money(us), regions=len(cfgs),
                offers=len(bp.get("offers") or [])))
        out["subs"].append(dict(
            id=sub.get("productId"), plans=plans,
            listings=[l.get("languageCode")
                      for l in sub.get("listings") or []]))
    for p in ((otp or {}).get("oneTimeProducts") or []) if s2 == 200 else []:
        opts = []
        for po in p.get("purchaseOptions") or []:
            cfgs = po.get("regionalPricingAndAvailabilityConfigs") or []
            us = next((c.get("price") for c in cfgs
                       if c.get("regionCode") == "US"), None)
            opts.append(dict(
                id=po.get("purchaseOptionId"), state=po.get("state"),
                usd=money(us), regions=len(cfgs),
                buy=bool(po.get("buyOption")), rent=bool(po.get("rentOption"))))
        out["one_time"].append(dict(
            id=p.get("productId"), options=opts,
            listings=[l.get("languageCode")
                      for l in p.get("listings") or []]))
    return out


# ------------------------------------------------------------------- Apple
def asc_all(token, path):
    out, url = [], ASC + path
    while url:
        st, data = http("GET", url, token)
        if st >= 400 or not isinstance(data, dict):
            return out, st
        out += data.get("data", []) if isinstance(data.get("data"), list) else []
        url = (data.get("links") or {}).get("next")
    return out, 200


def apple_sub_price(token, sid):
    st, data = http(
        "GET", f"{ASC}/v1/subscriptions/{sid}/prices"
               "?filter[territory]=USA&include=subscriptionPricePoint"
               "&limit=50", token)
    if st != 200 or not isinstance(data, dict):
        return None, 0
    points = {i["id"]: (i.get("attributes") or {}).get("customerPrice")
              for i in data.get("included", [])
              if i.get("type") == "subscriptionPricePoints"}
    rows = data.get("data", [])
    usa = None
    for row in rows:
        if not (row.get("attributes") or {}).get("startDate"):
            ppid = (((row.get("relationships") or {})
                     .get("subscriptionPricePoint") or {})
                    .get("data") or {}).get("id")
            usa = points.get(ppid)
    if usa is None and rows:
        ppid = (((rows[0].get("relationships") or {})
                 .get("subscriptionPricePoint") or {})
                .get("data") or {}).get("id")
        usa = points.get(ppid)
    return (float(usa) if usa is not None else None), len(rows)


def apple_iap_price(token, iid):
    st, data = http("GET", f"{ASC}/v2/inAppPurchases/{iid}/iapPriceSchedule"
                           "?include=manualPrices,baseTerritory", token)
    if st != 200 or not isinstance(data, dict) or not data.get("data"):
        return None, 0
    st, dp = http(
        "GET", f"{ASC}/v1/inAppPurchasePriceSchedules/{data['data']['id']}"
               "/manualPrices?include=inAppPurchasePricePoint,territory"
               "&limit=200", token)
    if st != 200 or not isinstance(dp, dict):
        return None, 0
    points = {i["id"]: (i.get("attributes") or {}).get("customerPrice")
              for i in dp.get("included", [])
              if i.get("type") == "inAppPurchasePricePoints"}
    usa, rows = None, dp.get("data", [])
    for row in rows:
        rel = row.get("relationships") or {}
        terr = ((rel.get("territory") or {}).get("data") or {}).get("id")
        if terr == "USA":
            ppid = ((rel.get("inAppPurchasePricePoint") or {})
                    .get("data") or {}).get("id")
            usa = points.get(ppid)
    return (float(usa) if usa is not None else None), len(rows)


def apple_for(pkg, token, app_rec):
    out = dict(status="no_record", id=None, name=None, sku=None,
               versions=[], subs=[], iaps=[])
    if not app_rec:
        return out
    aid = app_rec["id"]
    at = app_rec.get("attributes") or {}
    out.update(status="ok", id=aid, name=at.get("name"), sku=at.get("sku"))
    versions, _ = asc_all(
        token, f"/v1/apps/{aid}/appStoreVersions?limit=5"
               "&fields[appStoreVersions]=versionString,appStoreState,"
               "releaseType")
    for v in versions:
        va = v.get("attributes") or {}
        out["versions"].append(dict(
            version=va.get("versionString"), state=va.get("appStoreState"),
            release_type=va.get("releaseType")))
    groups, _ = asc_all(token, f"/v1/apps/{aid}/subscriptionGroups?limit=50")
    out["groups"] = len(groups)
    for g in groups:
        subs, _ = asc_all(
            token, f"/v1/subscriptionGroups/{g['id']}/subscriptions?limit=50")
        for s in subs:
            sa = s.get("attributes") or {}
            usa, rows = apple_sub_price(token, s["id"])
            out["subs"].append(dict(
                id=sa.get("productId"), state=sa.get("state"),
                period=sa.get("subscriptionPeriod"), usa=usa,
                price_rows=rows, group=g["id"], availability=None))
    iaps, _ = asc_all(token, f"/v1/apps/{aid}/inAppPurchasesV2?limit=50")
    for x in iaps:
        xa = x.get("attributes") or {}
        usa, rows = apple_iap_price(token, x["id"])
        out["iaps"].append(dict(
            id=xa.get("productId"), state=xa.get("state"),
            type=xa.get("inAppPurchaseType"), usa=usa, price_rows=rows,
            availability=None))
    return out


# -------------------------------------------------------------- RevenueCat
RC_KEY = os.environ.get("REVENUECAT_DEV_KEY", "").strip()


def rc_items(path):
    out, url = [], path
    while url:
        st, data = http("GET", RC + url if url.startswith("/") else url,
                        RC_KEY)
        if st >= 400 or not isinstance(data, dict):
            return out, st
        out += data.get("items", [])
        nxt = data.get("next_page")
        url = nxt if nxt else None
    return out, 200


def rc_projects():
    projects, st = rc_items("/projects?limit=100")
    result = []
    def load(p):
        apps, _ = rc_items(f"/projects/{p['id']}/apps?limit=100")
        refs, app_rows = [], []
        for a in apps:
            det = a.get("app_store") or a.get("play_store") or {}
            ref = det.get("bundle_id") or det.get("package_name") or ""
            if ref:
                refs.append(ref)
            app_rows.append(dict(
                id=a.get("id"), type=a.get("type"), name=a.get("name"),
                ref=ref,
                flags={k: v for k, v in det.items()
                       if isinstance(v, bool)},
                vendor_set=bool(det.get(
                    "app_store_connect_vendor_number"))))
        return dict(id=p["id"], name=p.get("name"), refs=refs,
                    apps=app_rows)
    with ThreadPoolExecutor(6) as ex:
        result = list(ex.map(load, projects))
    return result, st


def rc_detail(project):
    pid = project["id"]
    store_of = {a["id"]: a["type"] for a in project["apps"]}
    products, _ = rc_items(f"/projects/{pid}/products?limit=100")
    prod_rows = [dict(id=p.get("id"), store=store_of.get(p.get("app_id")),
                      app_id=p.get("app_id"),
                      store_identifier=p.get("store_identifier"),
                      type=p.get("type"), state=p.get("state"))
                 for p in products]

    def ref(p):
        inner = p.get("product") or p
        return [store_of.get(inner.get("app_id")),
                inner.get("store_identifier")]

    ents = []
    ent_list, _ = rc_items(f"/projects/{pid}/entitlements?limit=100")
    for e in ent_list:
        attached, _ = rc_items(
            f"/projects/{pid}/entitlements/{e['id']}/products?limit=100")
        ents.append(dict(lookup_key=e.get("lookup_key"),
                         products=sorted(ref(p) for p in attached)))
    offs = []
    off_list, _ = rc_items(f"/projects/{pid}/offerings?limit=100")
    for o in off_list:
        pkgs, _ = rc_items(
            f"/projects/{pid}/offerings/{o['id']}/packages?limit=100")
        pkg_rows = []
        for pk in pkgs:
            attached, _ = rc_items(
                f"/projects/{pid}/packages/{pk['id']}/products?limit=100")
            pkg_rows.append(dict(lookup_key=pk.get("lookup_key"),
                                 products=sorted(ref(p) for p in attached)))
        offs.append(dict(lookup_key=o.get("lookup_key"),
                         is_current=bool(o.get("is_current")),
                         packages=pkg_rows))
    return dict(id=pid, name=project["name"], refs=project["refs"],
                apps=project["apps"], products=prod_rows,
                entitlements=ents, offerings=offs)


# -------------------------------------------------------------------- main
def main():
    root = Path(__file__).resolve().parent.parent
    data = json.loads((root / ".github" / "factory_apps.json").read_text())
    apps = [(slug, pkg) for slug, pkg in data["apps"]
            if pkg.startswith("com.roidnet.")]
    only = {x.strip() for x in os.environ.get("ONLY_SLUGS", "").split(",")
            if x.strip()}
    if only:
        apps = [a for a in apps if a[0] in only]
    apple_only = os.environ.get("APPLE_ONLY", "").strip() == "1"
    excluded = len(data["apps"]) - len(apps)
    print(f"APPS total={len(data['apps'])} guarded={len(apps)} "
          f"excluded_non_roidnet={excluded}", flush=True)
    print("SECRETS_PRESENT", {n: bool(os.environ.get(n, "").strip())
          for n in ("ASC_KEY_P8", "REVENUECAT_DEV_KEY", "GH_TOKEN",
                    "GOOGLE_PLAY_SERVICE_ACCOUNT_JSON",
                    "FIREBASE_SA_JSON")}, flush=True)

    gh_token = os.environ.get("GH_TOKEN", "").strip()
    if apple_only:
        code = [dict(status="skipped", suffixes=[]) for _ in apps]
    else:
        with ThreadPoolExecutor(10) as ex:
            code = list(ex.map(lambda a: code_for(a[0], a[1], gh_token), apps))
    print("CODE done", sum(1 for c in code if c["status"] == "ok"),
          "readable of", len(apps), flush=True)

    if apple_only:
        play = [dict(status="skipped", subs=[], one_time=[]) for _ in apps]
    else:
        ptoken = play_token()
        with ThreadPoolExecutor(8) as ex:
            play = list(ex.map(lambda a: play_for(a[1], ptoken), apps))
    print("PLAY done", flush=True)

    atoken = asc_token()
    apple_apps, st = asc_all(atoken, "/v1/apps?limit=200")
    by_bundle = {}
    for a in apple_apps:
        bundle = (a.get("attributes") or {}).get("bundleId") or ""
        if bundle.startswith("com.roidnet."):
            by_bundle.setdefault(bundle, []).append(a)
    print(f"APPLE apps_total={len(apple_apps)} "
          f"roidnet_bundles={len(by_bundle)} status={st}", flush=True)
    apple = []
    for slug, pkg in apps:  # sequential: ASC quota is the constraint
        if "api.appstoreconnect.apple.com" in STOPPED:
            apple.append(dict(status="throttled", id=None, name=None,
                              sku=None, versions=[], subs=[], iaps=[]))
            continue
        rec = apple_for(pkg, atoken, (by_bundle.get(pkg) or [None])[0])
        apple.append(rec)
        print(f"APPLE {slug} {rec['status']}/{len(rec['subs'])}+"
              f"{len(rec['iaps'])}", flush=True)
        time.sleep(0.25)
    for (slug, pkg), rec in zip(apps, apple):
        rec["bundle_records"] = len(by_bundle.get(pkg) or [])
    print("APPLE done", flush=True)

    projects, rc_st = ([], "skipped") if apple_only else rc_projects()
    print(f"RC projects={len(projects)} status={rc_st}", flush=True)
    norm = lambda s: re.sub(r"[^a-z0-9]+", "", (s or "").lower())
    matched, name_only, used = {}, {}, set()
    for slug, pkg in apps:
        hits = [p for p in projects if pkg in p["refs"]]
        if hits:
            matched[slug] = hits
            used.update(p["id"] for p in hits)
        else:
            nhits = [p for p in projects
                     if norm(p.get("name")) == norm(slug)]
            if nhits:
                name_only[slug] = nhits
                used.update(p["id"] for p in nhits)
    detail_ids = {}
    todo = []
    for slug in list(matched) + list(name_only):
        for p in (matched.get(slug) or name_only.get(slug)):
            if p["id"] not in detail_ids:
                detail_ids[p["id"]] = None
                todo.append(p)
    with ThreadPoolExecutor(6) as ex:
        for p, det in zip(todo, ex.map(rc_detail, todo)):
            detail_ids[p["id"]] = det
    print("RC detail done", len(todo), flush=True)

    rows = []
    for i, (slug, pkg) in enumerate(apps):
        rc_row = dict(status="no_project", projects=[])
        hits = matched.get(slug) or name_only.get(slug) or []
        if hits:
            rc_row = dict(
                status="ok" if slug in matched else "name_match_only",
                projects=[detail_ids[p["id"]] for p in hits])
        rows.append(dict(slug=slug, package=pkg, code=code[i],
                         play=play[i], apple=apple[i], rc=rc_row))
        a, p, r, c = apple[i], play[i], rc_row, code[i]
        vstate = (a["versions"][0]["state"] if a["versions"] else "-")
        print(f"APP {slug} | code:{c['status']}/{len(c['suffixes'])} "
              f"play:{p['status']}/{len(p['subs'])}+{len(p['one_time'])} "
              f"apple:{a['status']}/{len(a['subs'])}+{len(a['iaps'])}"
              f"@{vstate} rc:{r['status']}/"
              f"{sum(len(x['products']) for x in r['projects'])}",
              flush=True)

    unmatched = [dict(name=p["name"], refs=p["refs"])
                 for p in projects if p["id"] not in used]
    out = dict(
        generated_at=int(time.time()), total=len(data["apps"]),
        guarded=len(apps), excluded=excluded,
        meta=dict(calls=CALLS, stopped=sorted(STOPPED),
                  rc_projects_total=len(projects),
                  rc_unmatched_projects=unmatched,
                  apple_apps_total=len(apple_apps),
                  apple_roidnet_bundles=len(by_bundle)),
        apps=rows)
    Path("products_bulk_audit.json").write_text(
        json.dumps(out, ensure_ascii=False))
    print("SUMMARY", json.dumps(out["meta"], ensure_ascii=False)[:1500],
          flush=True)
    print("RESULT done", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
