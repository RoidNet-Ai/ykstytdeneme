#!/usr/bin/env python3
"""AdMob read + RevenueCat setup for petrecords/renewalguard/homevault.

Guarded to exactly these three Muhammad apps (com.roidnet.<slug>).
AdMob: read-only (create API is 403 limited-access account-wide; never
attempted here). RevenueCat: audit | apply via API v2 with CI secrets.
Standard product only: pro_lifetime 6.99 USD decided in each repo
(Play id pro_lifetime, App Store id com.roidnet.<slug>.pro_lifetime).
Discount/welcome product is PENDING Muhammad's price decision: the
welcome offering + empty $rc_lifetime package are prepared, no discount
product is created and no price is set. Secret values never printed;
public SDK keys (goog_/appl_, publishable) are printed for repo-secret
sealing, same precedent as airesume_atscv_revenuecat.py.
"""
import json
import os
import urllib.error
import urllib.parse
import urllib.request

MODE = os.environ.get("MODE", "audit").strip().lower()
APPLY = MODE == "apply"
SLUGS = ["citation", "kneerehab"]
RC = "https://api.revenuecat.com/v2"
RC_KEY = os.environ.get("REVENUECAT_DEV_KEY", "").strip()
VENDOR = "91129713"
ASC_KEY_ID = os.environ.get("ASC_KEY_ID", "XNCL6YSP92")
ASC_ISSUER_ID = os.environ.get(
    "ASC_ISSUER_ID", "b2ce6a35-e81a-49bf-8d70-71266b8ae739")
ERRORS = []


def log(*args):
    print(*args, flush=True)


def http(method, url, token=None, body=None):
    headers = {}
    if token:
        headers["Authorization"] = "Bearer " + token
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method,
                                 headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        if e.code == 429:
            log("THROTTLE 429", urllib.parse.urlparse(url).netloc)
        try:
            return e.code, json.loads(
                e.read().decode("utf-8", "replace") or "{}")
        except Exception:
            return e.code, None
    except Exception as exc:
        log("HTTP_ERROR", method, repr(exc)[:160])
        return 0, None


# ------------------------------------------------------------------ AdMob
def admob_audit():
    data = urllib.parse.urlencode({
        "client_id": os.environ["ADMOB_CLIENT_ID"],
        "client_secret": os.environ["ADMOB_CLIENT_SECRET"],
        "refresh_token": os.environ["ADMOB_REFRESH_TOKEN"],
        "grant_type": "refresh_token",
    }).encode()
    tok = json.load(urllib.request.urlopen(
        "https://oauth2.googleapis.com/token", data=data))["access_token"]

    def get(path):
        r = urllib.request.Request(
            "https://admob.googleapis.com" + path,
            headers={"Authorization": "Bearer " + tok})
        return json.load(urllib.request.urlopen(r))

    acc = get("/v1/accounts")["account"][0]["name"]

    def listall(kind, key):
        out, page = [], ""
        while True:
            q = "?pageSize=1000" + (
                "&pageToken=" + urllib.parse.quote(page) if page else "")
            d = get(f"/v1/{acc}/{kind}{q}")
            out += d.get(key, [])
            page = d.get("nextPageToken", "")
            if not page:
                return out

    apps = listall("apps", "apps")
    units = listall("adUnits", "adUnits")
    byapp = {}
    for u in units:
        byapp.setdefault(u.get("appId"), []).append(u)
    log("ADMOB_TOTAL apps", len(apps), "units", len(units))
    for slug in SLUGS:
        pkg = f"com.roidnet.{slug}"
        for platform in ("ANDROID", "IOS"):
            hits = []
            for a in apps:
                if a.get("platform") != platform:
                    continue
                man = a.get("manualAppInfo") or {}
                lnk = a.get("linkedAppInfo") or {}
                names = {a.get("displayName"), man.get("displayName"),
                         lnk.get("displayName")}
                if slug in names or lnk.get("appStoreId") == pkg:
                    hits.append(a)
            if not hits:
                log("ADMOB_MISSING", slug, platform, pkg)
                continue
            for a in hits:
                own = byapp.get(a["appId"], [])
                log("ADMOB_FOUND", slug, platform, "appId", a["appId"],
                    "name", repr(a.get("displayName")),
                    "manual", repr((a.get("manualAppInfo") or {})
                                   .get("displayName")),
                    "linked", repr((a.get("linkedAppInfo") or {})
                                   .get("displayName")),
                    "store_id", repr((a.get("linkedAppInfo") or {})
                                     .get("appStoreId")),
                    "approval", a.get("appApprovalState"),
                    "units", len(own))
                for u in sorted(own, key=lambda x: x.get("adFormat") or ""):
                    log("ADMOB_UNIT", slug, platform, u.get("adFormat"),
                        u.get("adUnitId"), repr(u.get("displayName")))


# -------------------------------------------------------------- RevenueCat
def rc(method, path, body=None):
    st, data = http(method, RC + path, RC_KEY, body)
    if st >= 400:
        log("RC_ERR", method, path, st, json.dumps(data)[:300])
    return st, data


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


def pem(raw):
    raw = (raw or "").strip()
    if raw and "BEGIN" not in raw:
        raw = ("-----BEGIN PRIVATE KEY-----\n" + raw +
               "\n-----END PRIVATE KEY-----")
    return raw


def flags_of(app):
    det = app.get(app["type"]) or {}
    return {**{k: v for k, v in det.items() if isinstance(v, bool)},
            "vendor_set": bool(det.get("app_store_connect_vendor_number"))}


def ensure_credentials(slug, pid, play_app, apple_app):
    af = flags_of(apple_app)
    body = {"bundle_id": f"com.roidnet.{slug}"}
    if not af.get("app_store_connect_api_key_configured"):
        body.update({
            "app_store_connect_api_key": pem(os.environ.get("ASC_KEY_P8", "")),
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
        log("CREDENTIALS_IOS_PLAN", slug, sorted(body))
        if APPLY:
            st, _ = rc("POST", f"/projects/{pid}/apps/{apple_app['id']}",
                       {"app_store": body})
            log("CREDENTIALS_IOS_PUSH", slug, st)
            if st >= 400:
                ERRORS.append(f"{slug} iOS credentials push {st}")
            else:
                for env_name in ("production", "sandbox"):
                    st2, _ = rc(
                        "POST",
                        f"/projects/{pid}/apps/{apple_app['id']}/actions/"
                        "configure_app_store_server_notifications",
                        {"environment": env_name, "overwrite": False})
                    log("ASN", slug, env_name, st2)
    else:
        log("CREDENTIALS_IOS_OK", slug)
    pf = flags_of(play_app)
    if not pf.get("play_service_account_credentials_configured"):
        sa = ""
        for name in ("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON", "FIREBASE_SA_JSON",
                     "PLAY_SA_JSON"):
            if os.environ.get(name, "").strip():
                sa = os.environ[name].strip()
                break
        log("CREDENTIALS_PLAY_PLAN", slug, "sa_present", bool(sa))
        if APPLY and sa:
            st, _ = rc("POST", f"/projects/{pid}/apps/{play_app['id']}",
                       {"play_store": {
                           "package_name": f"com.roidnet.{slug}",
                           "play_service_account_credentials_json": sa}})
            log("CREDENTIALS_PLAY_PUSH", slug, st)
            if st >= 400:
                ERRORS.append(f"{slug} Play credentials push {st}")
        elif APPLY:
            ERRORS.append(f"{slug} no Play SA secret in CI env")
    else:
        log("CREDENTIALS_PLAY_OK", slug)


def state_of(slug, pid, apps):
    store_of = {a["id"]: a["type"] for a in apps}
    products, _ = rc_items(f"/projects/{pid}/products?limit=100")
    ents = {}
    ent_list, _ = rc_items(f"/projects/{pid}/entitlements?limit=100")
    for e in ent_list:
        attached, _ = rc_items(
            f"/projects/{pid}/entitlements/{e['id']}/products?limit=100")
        ents[e["lookup_key"]] = {
            "id": e["id"],
            "products": sorted([store_of.get(p.get("app_id")),
                                p.get("store_identifier")]
                               for p in attached)}
    offs = {}
    off_list, _ = rc_items(f"/projects/{pid}/offerings?limit=100")
    for o in off_list:
        pkgs = {}
        pkg_list, _ = rc_items(
            f"/projects/{pid}/offerings/{o['id']}/packages?limit=100")
        for pk in pkg_list:
            attached, _ = rc_items(
                f"/projects/{pid}/packages/{pk['id']}/products?limit=100")
            refs = []
            for p in attached:
                inner = p.get("product") or p
                refs.append([store_of.get(inner.get("app_id")),
                             inner.get("store_identifier")])
            pkgs[pk["lookup_key"]] = {"id": pk["id"],
                                      "products": sorted(refs)}
        offs[o["lookup_key"]] = {"id": o["id"],
                                 "is_current": bool(o.get("is_current")),
                                 "packages": pkgs}
    apps_now, _ = rc_items(f"/projects/{pid}/apps?limit=100")
    return {"products": products, "entitlements": ents, "offerings": offs,
            "apps": apps_now, "store_of": store_of}


def describe(tag, slug, pid, project_name, state):
    compact = {
        "slug": slug, "project": pid, "project_name": project_name,
        "apps": [{"id": a["id"], "type": a["type"], "name": a.get("name"),
                  "identifier": (a.get(a["type"]) or {}).get("package_name")
                  or (a.get(a["type"]) or {}).get("bundle_id"),
                  "flags": flags_of(a)} for a in state["apps"]],
        "products": sorted([state["store_of"].get(p.get("app_id")),
                            p.get("store_identifier"), p.get("type"),
                            p.get("state"), p["id"]]
                           for p in state["products"]),
        "entitlements": {k: v["products"]
                         for k, v in state["entitlements"].items()},
        "offerings": {k: {"is_current": v["is_current"],
                          "packages": {pk: pv["products"] for pk, pv
                                       in v["packages"].items()}}
                      for k, v in state["offerings"].items()},
    }
    log(tag, json.dumps(compact, ensure_ascii=False))
    return compact


def revenuecat():
    if not RC_KEY:
        log("FATAL REVENUECAT_DEV_KEY empty")
        return 2
    projects, st = rc_items("/projects?limit=100")
    log("RC_PROJECTS_TOTAL", len(projects), st)
    proj_apps = {}
    for p in projects:
        apps, _ = rc_items(f"/projects/{p['id']}/apps?limit=100")
        proj_apps[p["id"]] = apps

    for slug in SLUGS:
        pkg = f"com.roidnet.{slug}"
        matches = []
        for p in projects:
            apps = proj_apps[p["id"]]
            hit = [a for a in apps
                   if (a.get("play_store") or {}).get("package_name") == pkg
                   or (a.get("app_store") or {}).get("bundle_id") == pkg]
            if hit:
                matches.append((p, apps))
            elif p.get("name") == slug:
                log("RC_NAME_ONLY_MATCH", slug, p["id"], p.get("name"),
                    [(a["type"], (a.get(a["type"]) or {}).get("package_name")
                      or (a.get(a["type"]) or {}).get("bundle_id"))
                     for a in apps])
                matches.append((p, apps))
        if len(matches) > 1:
            log("FATAL multiple RC projects", slug,
                [m[0]["id"] for m in matches])
            ERRORS.append(f"{slug} multiple RC projects")
            continue
        if matches:
            project, apps = matches[0]
            log("RC_PROJECT_EXISTS", slug, project["id"], project.get("name"))
        else:
            log("RC_PROJECT_MISSING", slug, pkg)
            if not APPLY:
                log("PLAN_CREATE_PROJECT", slug,
                    "+ play/app_store apps + pro_lifetime x2 + entitlement"
                    " pro + offerings default/welcome + credentials")
                continue
            st, data = rc("POST", "/projects", {"name": slug})
            log("RC_PROJECT_CREATE", slug, st, (data or {}).get("id"))
            if st >= 400 or not (data or {}).get("id"):
                ERRORS.append(f"{slug} create project {st}")
                continue
            project, apps = data, []
            projects.append(project)
            proj_apps[project["id"]] = apps
        pid = project["id"]

        # apps
        def app_of(typ):
            return next((a for a in apps if a.get("type") == typ), None)

        for typ, name, extra in [
                ("play_store", f"{slug} (Google Play)",
                 {"play_store": {"package_name": pkg}}),
                ("app_store", f"{slug} (App Store)",
                 {"app_store": {"bundle_id": pkg}})]:
            existing = app_of(typ)
            if existing:
                det = existing.get(typ) or {}
                ident = det.get("package_name") or det.get("bundle_id")
                log("RC_APP_EXISTS", slug, typ, existing["id"], ident)
                if ident != pkg:
                    log("FATAL app identity mismatch", slug, typ, ident)
                    ERRORS.append(f"{slug} {typ} identity {ident}")
                continue
            if not APPLY:
                log("PLAN_CREATE_APP", slug, typ, pkg)
                continue
            st, data = rc("POST", f"/projects/{pid}/apps",
                          {"name": name, "type": typ, **extra})
            log("RC_APP_CREATE", slug, typ, st, (data or {}).get("id"))
            if st >= 400 or not (data or {}).get("id"):
                ERRORS.append(f"{slug} create app {typ} {st}")
            else:
                apps.append(data)
        play_app, apple_app = app_of("play_store"), app_of("app_store")
        if not play_app or not apple_app:
            if APPLY:
                ERRORS.append(f"{slug} store apps incomplete")
            continue

        state = state_of(slug, pid, apps)
        describe("RC_BEFORE", slug, pid, project.get("name"), state)

        ensure_credentials(slug, pid, play_app, apple_app)

        # standard product pro_lifetime (6.99 USD decided in repo)
        store_app = {"play_store": play_app, "app_store": apple_app}
        wanted = []
        for ident, typ in [("pro_weekly","subscription"),("pro_monthly","subscription"),
                           ("pro_yearly","subscription"),("pro_lifetime","one_time"),
                           ("pro_yearly_discount","subscription"),
                           ("pro_lifetime_discount","one_time")]:
            wanted.append(("play_store", ident, typ))
            wanted.append(("app_store", f"{pkg}.{ident}",
                           "non_consumable" if typ=="one_time" else "subscription"))
        prods = []
        for store, identifier, typ in wanted:
            prod = next((p for p in state["products"]
                         if p.get("app_id") == store_app[store]["id"]
                         and p.get("store_identifier") == identifier), None)
            if prod:
                log("PRODUCT_EXISTS", slug, store, identifier, prod["id"],
                    prod.get("type"), prod.get("state"))
                prods.append(prod)
                continue
            if not APPLY:
                log("PLAN_CREATE_PRODUCT", slug, store, identifier, typ)
                continue
            st, data = rc("POST", f"/projects/{pid}/products", {
                "store_identifier": identifier,
                "app_id": store_app[store]["id"], "type": typ,
                "display_name": identifier.replace("_"," ").title()})
            if st == 409:
                # Same app already has a (bare-id) "Pro Lifetime" product;
                # display_name must be unique per app in RevenueCat.
                st, data = rc("POST", f"/projects/{pid}/products", {
                    "store_identifier": identifier,
                    "app_id": store_app[store]["id"], "type": typ,
                    "display_name": f"{identifier} {slug}"})
            log("PRODUCT_CREATE", slug, store, identifier, typ, st,
                (data or {}).get("id"))
            if st >= 400 or not (data or {}).get("id"):
                ERRORS.append(f"{slug} create product {store} {st}")
            else:
                prods.append(data)
                state["products"].append(data)

        if APPLY and prods:
            # Superseded bare App Store product (pro_lifetime): ASC IDs are
            # bundle-prefixed fleet-wide and a package cannot hold two
            # products from the same app. Detach+delete the bare record
            # only with zero customer references (airesume precedent).
            bare = [x for x in state["products"]
                    if x.get("app_id") == apple_app["id"]
                    and x.get("store_identifier") == "pro_lifetime"]
            prefixed = [x for x in prods
                        if x.get("store_identifier") == f"{pkg}.pro_lifetime"]
            if bare and prefixed:
                customers, cst = rc_items(
                    f"/projects/{pid}/customers?limit=100")
                refs = []
                for cust in customers:
                    cid = urllib.parse.quote(str(cust.get("id")), safe="")
                    for kind in ("subscriptions", "purchases"):
                        rows, _ = rc_items(
                            f"/projects/{pid}/customers/{cid}/{kind}"
                            "?limit=100")
                        refs += [r for r in rows
                                 if r.get("product_id") == bare[0]["id"]]
                log("BARE_EVIDENCE", slug, "customers", len(customers),
                    "refs", len(refs))
                if cst >= 400 or refs:
                    ERRORS.append(f"{slug} bare product kept refs={len(refs)}")
                else:
                    ent0 = state["entitlements"].get("pro")
                    if ent0:
                        st, _ = rc(
                            "POST",
                            f"/projects/{pid}/entitlements/{ent0['id']}"
                            "/actions/detach_products",
                            {"product_ids": [bare[0]["id"]]})
                        log("BARE_ENTITLEMENT_DETACH", slug, st)
                    for off_key, off in state["offerings"].items():
                        for pk_key, package in off["packages"].items():
                            if ["app_store", "pro_lifetime"] in \
                                    package["products"]:
                                st, _ = rc(
                                    "POST",
                                    f"/projects/{pid}/packages/"
                                    f"{package['id']}/actions/detach_products",
                                    {"product_ids": [bare[0]["id"]]})
                                log("BARE_PACKAGE_DETACH", slug, off_key,
                                    pk_key, st)
                                package["products"] = [
                                    r for r in package["products"]
                                    if r != ["app_store", "pro_lifetime"]]
                    st, _ = rc("DELETE",
                               f"/projects/{pid}/products/{bare[0]['id']}")
                    log("BARE_PRODUCT_DELETE", slug, st)
                    if st >= 400:
                        ERRORS.append(f"{slug} bare delete {st}")
                    if ent0:
                        ent0["products"] = [
                            r for r in ent0["products"]
                            if r != ["app_store", "pro_lifetime"]]
            # entitlement pro
            ent = state["entitlements"].get("pro")
            if not ent:
                st, data = rc("POST", f"/projects/{pid}/entitlements",
                              {"lookup_key": "pro", "display_name": "Pro"})
                log("ENTITLEMENT_CREATE", slug, st, (data or {}).get("id"))
                if st >= 400:
                    ERRORS.append(f"{slug} create entitlement {st}")
                else:
                    ent = {"id": data["id"], "products": []}
                    state["entitlements"]["pro"] = ent
            if ent:
                have = {(s, i) for s, i in ent["products"]}
                store_of = {a["id"]: a["type"] for a in apps}
                todo = [p for p in prods
                        if (store_of.get(p.get("app_id")),
                            p.get("store_identifier")) not in have]
                if todo:
                    st, _ = rc("POST",
                               f"/projects/{pid}/entitlements/{ent['id']}"
                               "/actions/attach_products",
                               {"product_ids": [p["id"] for p in todo]})
                    log("ENTITLEMENT_ATTACH", slug, st,
                        [p["store_identifier"] for p in todo])
                    if st >= 400:
                        ERRORS.append(f"{slug} entitlement attach {st}")
                else:
                    log("ENTITLEMENT_OK", slug)

            # offerings default (current) + welcome (empty, pending price)
            for off_key in ("default", "welcome"):
                off = state["offerings"].get(off_key)
                if not off:
                    st, data = rc("POST", f"/projects/{pid}/offerings", {
                        "lookup_key": off_key,
                        "display_name": off_key.title()})
                    log("OFFERING_CREATE", slug, off_key, st,
                        (data or {}).get("id"))
                    if st >= 400 or not (data or {}).get("id"):
                        ERRORS.append(f"{slug} create offering {off_key} {st}")
                        continue
                    off = {"id": data["id"], "is_current": False,
                           "packages": {}}
                    state["offerings"][off_key] = off
                if off_key == "default" and not off.get("is_current"):
                    st, _ = rc("POST",
                               f"/projects/{pid}/offerings/{off['id']}",
                               {"is_current": True})
                    log("OFFERING_SET_CURRENT", slug, off_key, st)
                    if st >= 400:
                        ERRORS.append(f"{slug} set current {st}")
                # package key: keep existing lifetime package in default
                pkg_key = "$rc_lifetime"
                if off_key == "default" and "lifetime" in off["packages"]:
                    pkg_key = "lifetime"
                package = off["packages"].get(pkg_key)
                if not package:
                    st, data = rc(
                        "POST",
                        f"/projects/{pid}/offerings/{off['id']}/packages",
                        {"lookup_key": pkg_key,
                         "display_name": "Lifetime", "position": 1})
                    log("PACKAGE_CREATE", slug, off_key, pkg_key, st,
                        (data or {}).get("id"))
                    if st >= 400 or not (data or {}).get("id"):
                        ERRORS.append(
                            f"{slug} create package {off_key} {st}")
                        continue
                    package = {"id": data["id"], "products": []}
                    off["packages"][pkg_key] = package
                if True:
                    have = {(s, i) for s, i in package["products"]}
                    store_of = {a["id"]: a["type"] for a in apps}
                    want_discount = off_key == "welcome"
                    todo = [p for p in prods
                            if ("discount" in p.get("store_identifier","")) == want_discount
                            and (store_of.get(p.get("app_id")),
                                p.get("store_identifier")) not in have]
                    if todo:
                        st, _ = rc(
                            "POST",
                            f"/projects/{pid}/packages/{package['id']}"
                            "/actions/attach_products",
                            {"products": [{"product_id": p["id"],
                                           "eligibility_criteria": "all"}
                                          for p in todo]})
                        log("PACKAGE_ATTACH", slug, off_key, pkg_key, st,
                            [p["store_identifier"] for p in todo])
                        if st >= 400:
                            ERRORS.append(f"{slug} package attach {st}")
                    else:
                        log("PACKAGE_OK", slug, off_key, pkg_key)
                log("PACKAGE_DONE", slug, off_key, pkg_key)

        # independent read-back + public SDK keys
        state2 = state_of(slug, pid, apps)
        describe("RC_AFTER", slug, pid, project.get("name"), state2)
        for a in state2["apps"]:
            if a["type"] in ("play_store", "app_store"):
                keys, kst = rc_items(
                    f"/projects/{pid}/apps/{a['id']}/public_api_keys"
                    "?limit=100")
                log("PUBLIC_KEYS", slug, a["type"], kst,
                    json.dumps(keys)[:800])
    log("ERRORS", json.dumps(ERRORS))
    return 1 if ERRORS else 0


def main():
    log("MODE", MODE, "slugs", SLUGS)
    log("SECRETS_PRESENT", {n: bool(os.environ.get(n, "").strip()) for n in (
        "ADMOB_CLIENT_ID", "ASC_KEY_P8", "REVENUECAT_DEV_KEY",
        "ASC_SUBSCRIPTION_KEY_P8", "ASC_SUBSCRIPTION_KEY_ID",
        "ASC_SUBSCRIPTION_ISSUER_ID", "GOOGLE_PLAY_SERVICE_ACCOUNT_JSON",
        "FIREBASE_SA_JSON")})
    admob_audit()
    return revenuecat()


if __name__ == "__main__":
    raise SystemExit(main())
