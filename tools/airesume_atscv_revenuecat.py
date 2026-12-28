#!/usr/bin/env python3
"""airesumebuilder.atscv RevenueCat setup (CI only, API only, idempotent).

Modes: audit (read-only) | apply.
Guarded to package/bundle com.roidnet.airesumebuilder.atscv only.
Creates (only if missing): RC project, Play Store + App Store apps,
6 products per store app, entitlement pro attached to all 12,
offerings default (current) + discount with packages, pushes store
credentials from CI secrets only for flags RC reports unconfigured.
Never prints secret values; public SDK keys (goog_/appl_) are printed.
No store submission, no price changes in stores, no certificates.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

MODE = os.environ.get("MODE", "audit").strip().lower()
APPLY = MODE == "apply"
PKG = "com.roidnet.airesumebuilder.atscv"
PROJECT_NAME = "airesumebuilder.atscv"
APPLE_ID = "6825751601"
RC = "https://api.revenuecat.com/v2"
RC_KEY = os.environ.get("REVENUECAT_DEV_KEY", "").strip()
ASC_KEY_ID = os.environ.get("ASC_KEY_ID", "XNCL6YSP92")
ASC_ISSUER_ID = os.environ.get(
    "ASC_ISSUER_ID", "b2ce6a35-e81a-49bf-8d70-71266b8ae739")
VENDOR = "91129713"
ERRORS = []
_last_call = [0.0]


def log(*args):
    print(*args, flush=True)


def rc(method, path, body=None):
    # Pace calls: project_configuration domain limit is 60/min.
    wait = 1.05 - (time.time() - _last_call[0])
    if wait > 0:
        time.sleep(wait)
    _last_call[0] = time.time()
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Authorization": "Bearer " + RC_KEY}
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(RC + path, data=data, method=method,
                                 headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            parsed = json.loads(raw or "{}")
        except Exception:
            parsed = {"raw": raw[:500]}
        log("RC_ERR", method, path, e.code, json.dumps(parsed)[:500])
        if e.code == 429:
            log("429 HARD STOP")
            sys.exit(3)
        return e.code, parsed
    except Exception as exc:
        log("RC_HTTP_ERROR", method, path, repr(exc)[:200])
        return 0, {}


def rc_items(path):
    out, url = [], path
    while url:
        st, data = rc("GET", url)
        if st >= 400 or not isinstance(data, dict):
            return out, st
        out += data.get("items", [])
        nxt = data.get("next_page")
        url = nxt.replace(RC, "") if nxt else None
    return out, 200


# product id -> (type per store, display name, designed price note)
# (logical id, kind, display name, Play store_identifier)
# RevenueCat rejects bare Play subscription identifiers (422:
# must follow 'subscriptionId:basePlanId'); base plan ids follow the
# fleet convention (pro_yearly:yearly, pro_yearly_discount:yearly-discount).
PRODUCTS = [
    ("pro_weekly", "subscription", "Pro Weekly", "pro_weekly:weekly"),
    ("pro_monthly", "subscription", "Pro Monthly", "pro_monthly:monthly"),
    ("pro_yearly", "subscription", "Pro Yearly", "pro_yearly:yearly"),
    ("pro_lifetime", "lifetime", "Pro Lifetime", "pro_lifetime"),
    ("pro_yearly_discount", "subscription", "Pro Yearly Discount",
     "pro_yearly_discount:yearly-discount"),
    ("pro_lifetime_discount", "lifetime", "Pro Lifetime Discount",
     "pro_lifetime_discount"),
]
OFFERINGS = {
    "default": [("$rc_weekly", "pro_weekly"),
                ("$rc_monthly", "pro_monthly"),
                ("$rc_annual", "pro_yearly"),
                ("$rc_lifetime", "pro_lifetime")],
    "discount": [("yearly_discount", "pro_yearly_discount"),
                 ("lifetime_discount", "pro_lifetime_discount")],
}


def pem(raw):
    raw = (raw or "").strip()
    if raw and "BEGIN" not in raw:
        raw = ("-----BEGIN PRIVATE KEY-----\n" + raw +
               "\n-----END PRIVATE KEY-----")
    return raw


def find_project():
    projects, st = rc_items("/projects?limit=100")
    log("PROJECTS_TOTAL", len(projects), "list_status", st)
    if st >= 400:
        ERRORS.append(f"list projects failed {st}")
        return None, []
    matches = []
    for proj in projects:
        apps, ast = rc_items(f"/projects/{proj['id']}/apps?limit=100")
        if ast >= 400:
            log("APPS_LIST_FAIL", proj["id"], proj.get("name"), ast)
            continue
        hit = [a for a in apps
               if (a.get("play_store") or {}).get("package_name") == PKG
               or (a.get("app_store") or {}).get("bundle_id") == PKG]
        if hit or proj.get("name") == PROJECT_NAME:
            matches.append((proj, apps))
            log("PROJECT_MATCH", proj["id"], proj.get("name"),
                [(a["id"], a["type"]) for a in apps])
    return projects, matches


def main():
    if not RC_KEY:
        log("FATAL REVENUECAT_DEV_KEY empty in CI env")
        return 2
    log("MODE", MODE, "package", PKG, "apple_id", APPLE_ID)
    _, matches = find_project()
    if len(matches) > 1:
        log("FATAL multiple RC projects match package/name:",
            [m[0]["id"] for m in matches])
        return 2
    if matches:
        project, apps = matches[0]
        log("PROJECT_EXISTS", project["id"], project.get("name"))
    else:
        log("PROJECT_MISSING no project for", PKG)
        if not APPLY:
            log("PLAN_CREATE_PROJECT", PROJECT_NAME,
                "+ play_store/app_store apps + 12 products + entitlement"
                " pro + offerings default/discount + credentials")
            log("RESULT", json.dumps({"mode": MODE, "project": None}))
            return 0
        st, data = rc("POST", "/projects", {"name": PROJECT_NAME})
        log("PROJECT_CREATE", st, (data or {}).get("id"))
        if st >= 400 or not (data or {}).get("id"):
            ERRORS.append(f"create project failed {st}: "
                          f"{json.dumps(data)[:400]}")
            log("RESULT", json.dumps({"mode": MODE, "project": None,
                                      "errors": ERRORS}))
            return 1
        project, apps = data, []
    pid = project["id"]

    # ---- apps -------------------------------------------------------
    def app_of(typ):
        return next((a for a in apps if a.get("type") == typ), None)

    wanted_apps = [
        ("play_store", "airesumebuilder.atscv (Google Play)",
         {"play_store": {"package_name": PKG}}),
        ("app_store", "airesumebuilder.atscv (App Store)",
         {"app_store": {"bundle_id": PKG}}),
    ]
    for typ, name, extra in wanted_apps:
        existing = app_of(typ)
        if existing:
            det = existing.get(typ) or {}
            ident = det.get("package_name") or det.get("bundle_id")
            log("APP_EXISTS", typ, existing["id"], ident)
            if ident != PKG:
                log("FATAL app identity mismatch", typ, ident)
                return 2
            continue
        if not APPLY:
            log("PLAN_CREATE_APP", typ, PKG)
            continue
        body = {"name": name, "type": typ, **extra}
        st, data = rc("POST", f"/projects/{pid}/apps", body)
        log("APP_CREATE", typ, st, (data or {}).get("id"))
        if st >= 400 or not (data or {}).get("id"):
            ERRORS.append(f"create app {typ} failed {st}: "
                          f"{json.dumps(data)[:400]}")
        else:
            apps.append(data)
    play_app, apple_app = app_of("play_store"), app_of("app_store")
    if APPLY and (not play_app or not apple_app):
        log("RESULT", json.dumps({"mode": MODE, "project": pid,
                                  "errors": ERRORS}))
        return 1
    if not APPLY and (not play_app or not apple_app):
        log("RESULT", json.dumps({"mode": MODE, "project": pid,
                                  "apps": [(a["id"], a["type"])
                                           for a in apps]}))
        return 0
    store_app = {"play_store": play_app, "app_store": apple_app}
    store_of = {a["id"]: a["type"] for a in apps}

    # ---- credentials (only unconfigured flags) ----------------------
    def flags_of(app):
        det = app.get(app["type"]) or {}
        return {**{k: v for k, v in det.items() if isinstance(v, bool)},
                "vendor_set": bool(
                    det.get("app_store_connect_vendor_number"))}

    if APPLY:
        af = flags_of(apple_app)
        body = {"bundle_id": PKG}
        if not af.get("app_store_connect_api_key_configured"):
            body.update({
                "app_store_connect_api_key": pem(
                    os.environ.get("ASC_KEY_P8", "")),
                "app_store_connect_api_key_id": ASC_KEY_ID,
                "app_store_connect_api_key_issuer": ASC_ISSUER_ID})
        if not af.get("subscription_key_configured"):
            body.update({
                "subscription_private_key": pem(
                    os.environ.get("ASC_SUBSCRIPTION_KEY_P8", "")),
                "subscription_key_id": os.environ.get(
                    "ASC_SUBSCRIPTION_KEY_ID", "").strip(),
                "subscription_key_issuer": os.environ.get(
                    "ASC_SUBSCRIPTION_ISSUER_ID", "").strip()})
        if not af.get("vendor_set"):
            body["app_store_connect_vendor_number"] = VENDOR
        body = {k: v for k, v in body.items() if v}
        if len(body) > 1:
            log("CREDENTIALS_IOS_PLAN", sorted(body))
            st, data = rc("POST", f"/projects/{pid}/apps/{apple_app['id']}",
                          {"app_store": body})
            log("CREDENTIALS_IOS_PUSH", st)
            if st >= 400:
                ERRORS.append(f"iOS credentials push failed {st}: "
                              f"{json.dumps(data)[:400]}")
            else:
                for env_name in ("production", "sandbox"):
                    st2, _ = rc(
                        "POST",
                        f"/projects/{pid}/apps/{apple_app['id']}/actions/"
                        "configure_app_store_server_notifications",
                        {"environment": env_name, "overwrite": False})
                    log("ASN", env_name, st2)
        else:
            log("CREDENTIALS_IOS_OK")
        pf = flags_of(play_app)
        if not pf.get("play_service_account_credentials_configured"):
            sa = ""
            for env_name in ("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON",
                             "FIREBASE_SA_JSON", "PLAY_SA_JSON"):
                if os.environ.get(env_name, "").strip():
                    sa = os.environ[env_name].strip()
                    break
            log("CREDENTIALS_PLAY_PLAN sa_present", bool(sa))
            if sa:
                st, data = rc(
                    "POST", f"/projects/{pid}/apps/{play_app['id']}",
                    {"play_store": {
                        "package_name": PKG,
                        "play_service_account_credentials_json": sa}})
                log("CREDENTIALS_PLAY_PUSH", st)
                if st >= 400:
                    ERRORS.append(f"Play credentials push failed {st}: "
                                  f"{json.dumps(data)[:400]}")
            else:
                ERRORS.append("no Play service account secret in CI env")
        else:
            log("CREDENTIALS_PLAY_OK")

    # ---- products ---------------------------------------------------
    products, _ = rc_items(f"/projects/{pid}/products?limit=100")

    def find_product(store, identifier):
        return next((p for p in products
                     if p.get("app_id") == store_app[store]["id"]
                     and p.get("store_identifier") == identifier), None)

    created = {}  # (store, identifier) -> product
    for identifier, kind, display, play_identifier in PRODUCTS:
        for store in ("play_store", "app_store"):
            if kind == "subscription":
                typ = "subscription"
            else:
                typ = "one_time" if store == "play_store" \
                    else "non_consumable"
            # ASC rejected bare pro_* (duplicate in team, prepare run
            # 52262844149); Apple IDs are bundle-prefixed fleet-wide.
            store_identifier = (play_identifier if store == "play_store"
                                else f"{PKG}.{identifier}")
            prod = find_product(store, store_identifier)
            if prod:
                log("PRODUCT_EXISTS", store, identifier, prod["id"],
                    prod.get("type"), prod.get("state"))
                created[(store, identifier)] = prod
                continue
            if not APPLY:
                log("PLAN_CREATE_PRODUCT", store, store_identifier, typ)
                continue
            st, data = rc("POST", f"/projects/{pid}/products", {
                "store_identifier": store_identifier,
                "app_id": store_app[store]["id"],
                "type": typ, "display_name": display})
            log("PRODUCT_CREATE", store, store_identifier, typ, st,
                (data or {}).get("id"))
            if st >= 400 or not (data or {}).get("id"):
                ERRORS.append(f"create product {store} {store_identifier} "
                              f"failed {st}: {json.dumps(data)[:400]}")
            else:
                products.append(data)
                created[(store, identifier)] = data

    # ---- entitlement pro --------------------------------------------
    ents, _ = rc_items(f"/projects/{pid}/entitlements?limit=100")
    ent = next((e for e in ents if e.get("lookup_key") == "pro"), None)
    if ent:
        log("ENTITLEMENT_EXISTS", ent["id"])
    elif APPLY:
        st, data = rc("POST", f"/projects/{pid}/entitlements",
                      {"lookup_key": "pro", "display_name": "Pro"})
        log("ENTITLEMENT_CREATE", st, (data or {}).get("id"))
        if st >= 400:
            ERRORS.append(f"create entitlement failed {st}: "
                          f"{json.dumps(data)[:400]}")
        else:
            ent = data
    else:
        log("PLAN_CREATE_ENTITLEMENT pro")
    if APPLY and ent and created:
        attached, _ = rc_items(
            f"/projects/{pid}/entitlements/{ent['id']}/products?limit=100")
        have = {p["id"] for p in attached}
        todo = [p for p in created.values() if p["id"] not in have]
        if todo:
            st, data = rc(
                "POST",
                f"/projects/{pid}/entitlements/{ent['id']}"
                "/actions/attach_products",
                {"product_ids": [p["id"] for p in todo]})
            log("ENTITLEMENT_ATTACH", st, len(todo))
            if st >= 400:
                ERRORS.append(f"entitlement attach failed {st}: "
                              f"{json.dumps(data)[:400]}")
        else:
            log("ENTITLEMENT_ATTACH_OK")

    # ---- offerings + packages ---------------------------------------
    offerings, _ = rc_items(f"/projects/{pid}/offerings?limit=100")
    off_by_key = {o["lookup_key"]: o for o in offerings}
    for off_key, pkgs in OFFERINGS.items():
        off = off_by_key.get(off_key)
        if off:
            log("OFFERING_EXISTS", off_key, off["id"],
                "is_current", off.get("is_current"))
        elif APPLY:
            st, data = rc("POST", f"/projects/{pid}/offerings", {
                "lookup_key": off_key,
                "display_name": off_key.title()})
            log("OFFERING_CREATE", off_key, st, (data or {}).get("id"))
            if st >= 400:
                ERRORS.append(f"create offering {off_key} failed {st}: "
                              f"{json.dumps(data)[:400]}")
                continue
            off = data
            off_by_key[off_key] = off
        else:
            log("PLAN_CREATE_OFFERING", off_key)
            continue
        if APPLY and off_key == "default" and not off.get("is_current"):
            st, data = rc("POST", f"/projects/{pid}/offerings/{off['id']}",
                          {"is_current": True})
            log("OFFERING_SET_CURRENT", off_key, st)
            if st >= 400:
                ERRORS.append(f"set current offering failed {st}: "
                              f"{json.dumps(data)[:400]}")
        existing_pkgs, _ = rc_items(
            f"/projects/{pid}/offerings/{off['id']}/packages?limit=100")
        pkg_by_key = {p["lookup_key"]: p for p in existing_pkgs}
        for position, (pkg_key, identifier) in enumerate(pkgs, start=1):
            pkg = pkg_by_key.get(pkg_key)
            if pkg:
                log("PACKAGE_EXISTS", off_key, pkg_key, pkg["id"])
            elif APPLY:
                st, data = rc(
                    "POST", f"/projects/{pid}/offerings/{off['id']}/packages",
                    {"lookup_key": pkg_key,
                     "display_name": pkg_key.replace("$rc_", "")
                     .replace("_", " ").title(),
                     "position": position})
                log("PACKAGE_CREATE", off_key, pkg_key, st,
                    (data or {}).get("id"))
                if st >= 400:
                    ERRORS.append(f"create package {off_key}/{pkg_key} "
                                  f"failed {st}: {json.dumps(data)[:400]}")
                    continue
                pkg = data
            else:
                log("PLAN_CREATE_PACKAGE", off_key, pkg_key)
                continue
            if not APPLY:
                continue
            want = [created[(s, identifier)] for s in
                    ("play_store", "app_store")
                    if (s, identifier) in created]
            attached, _ = rc_items(
                f"/projects/{pid}/packages/{pkg['id']}/products?limit=100")
            have_ids = {(p.get("product") or p).get("id")
                        for p in attached}
            todo = [p for p in want if p["id"] not in have_ids]
            if todo:
                st, data = rc(
                    "POST",
                    f"/projects/{pid}/packages/{pkg['id']}"
                    "/actions/attach_products",
                    {"products": [{"product_id": p["id"],
                                   "eligibility_criteria": "all"}
                                  for p in todo]})
                log("PACKAGE_ATTACH", off_key, pkg_key, st,
                    [p["store_identifier"] for p in todo])
                if st >= 400:
                    ERRORS.append(f"package attach {off_key}/{pkg_key} "
                                  f"failed {st}: {json.dumps(data)[:400]}")
            else:
                log("PACKAGE_ATTACH_OK", off_key, pkg_key)

    # ---- detach/delete superseded bare App Store products -------------
    if APPLY:
        old_bare = [p for p in products
                    if p.get("app_id") == store_app["app_store"]["id"]
                    and p.get("store_identifier") in
                    {i for i, _, _, _ in PRODUCTS}]
        if old_bare and ent:
            st, data = rc("POST",
                f"/projects/{pid}/entitlements/{ent['id']}"
                "/actions/detach_products",
                {"product_ids": [p["id"] for p in old_bare]})
            log("OLD_BARE_ENTITLEMENT_DETACH", st,
                [p["store_identifier"] for p in old_bare])
        for off_key, pkgs in OFFERINGS.items():
            off = off_by_key.get(off_key)
            if not off or not old_bare:
                continue
            existing_pkgs, _ = rc_items(
                f"/projects/{pid}/offerings/{off['id']}/packages?limit=100")
            for pkg in existing_pkgs:
                st, data = rc("POST",
                    f"/projects/{pid}/packages/{pkg['id']}"
                    "/actions/detach_products",
                    {"product_ids": [p["id"] for p in old_bare]})
                log("OLD_BARE_PACKAGE_DETACH", off_key,
                    pkg.get("lookup_key"), st)
        for p in old_bare:
            st, data = rc("DELETE", f"/projects/{pid}/products/{p['id']}")
            log("OLD_BARE_PRODUCT_DELETE", p["store_identifier"], st)

    # ---- independent read-back --------------------------------------
    apps_now, _ = rc_items(f"/projects/{pid}/apps?limit=100")
    for a in apps_now:
        store_of[a["id"]] = a["type"]
    products_now, _ = rc_items(f"/projects/{pid}/products?limit=100")
    ents_now, _ = rc_items(f"/projects/{pid}/entitlements?limit=100")
    ent_now = {}
    for e in ents_now:
        attached, _ = rc_items(
            f"/projects/{pid}/entitlements/{e['id']}/products?limit=100")
        ent_now[e["lookup_key"]] = sorted(
            [store_of.get(p.get("app_id")), p.get("store_identifier")]
            for p in attached)
    offs_now, _ = rc_items(f"/projects/{pid}/offerings?limit=100")
    off_now = {}
    for o in offs_now:
        pkg_list, _ = rc_items(
            f"/projects/{pid}/offerings/{o['id']}/packages?limit=100")
        pkgs = {}
        for pk in pkg_list:
            attached, _ = rc_items(
                f"/projects/{pid}/packages/{pk['id']}/products?limit=100")
            refs = []
            for p in attached:
                inner = p.get("product") or p
                refs.append([store_of.get(inner.get("app_id")),
                             inner.get("store_identifier")])
            pkgs[pk["lookup_key"]] = sorted(refs)
        off_now[o["lookup_key"]] = {
            "id": o["id"], "is_current": bool(o.get("is_current")),
            "packages": pkgs}
    public_keys = {}
    for a in apps_now:
        if a["type"] in ("play_store", "app_store"):
            keys, kst = rc_items(
                f"/projects/{pid}/apps/{a['id']}/public_api_keys?limit=100")
            public_keys[a["type"]] = {"status": kst, "keys": keys}
            log("PUBLIC_KEYS", a["type"], kst, json.dumps(keys)[:600])
    result = {
        "mode": MODE,
        "project": pid,
        "project_name": project.get("name"),
        "apps": [{"id": a["id"], "type": a["type"], "name": a.get("name"),
                  "identifier": (a.get(a["type"]) or {}).get(
                      "package_name") or (a.get(a["type"]) or {}).get(
                      "bundle_id"),
                  "flags": flags_of(a)} for a in apps_now],
        "products": sorted(
            [store_of.get(p.get("app_id")), p.get("store_identifier"),
             p.get("type"), p.get("state"), p["id"]]
            for p in products_now),
        "entitlements": ent_now,
        "offerings": off_now,
        "public_keys": public_keys,
        "errors": ERRORS,
    }
    log("RESULT", json.dumps(result, ensure_ascii=False))
    if APPLY:
        want_products = ({("play_store", p) for _, _, _, p in PRODUCTS}
                         | {("app_store", f"{PKG}.{i}")
                            for i, _, _, _ in PRODUCTS})
        have_products = {(store_of.get(p.get("app_id")),
                          p.get("store_identifier"))
                         for p in products_now}
        missing = sorted(want_products - have_products)
        if missing:
            log("MISSING_PRODUCTS", missing)
            return 1
        if len(ent_now.get("pro", [])) < 12:
            log("ENTITLEMENT_INCOMPLETE", ent_now.get("pro"))
            return 1
        for off_key, pkgs in OFFERINGS.items():
            got = off_now.get(off_key, {}).get("packages", {})
            for pkg_key, identifier in pkgs:
                refs = {(r[0], r[1]) for r in got.get(pkg_key, [])}
                play_id = next(p for i, _, _, p in PRODUCTS
                               if i == identifier)
                if refs != {("play_store", play_id),
                            ("app_store", f"{PKG}.{identifier}")}:
                    log("PACKAGE_INCOMPLETE", off_key, pkg_key, refs)
                    return 1
        if not off_now.get("default", {}).get("is_current"):
            log("DEFAULT_NOT_CURRENT")
            return 1
        if ERRORS:
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
