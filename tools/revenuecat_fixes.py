#!/usr/bin/env python3
"""Bulk RevenueCat fixes for worked apps (CI only, API only).

Modes: audit (read-only) | apply. Inputs via env: SLUGS (comma list),
OPS (comma list of credentials,products,offerings,orphans; empty = the
ops configured per slug below).

Identity guard before any write, per app: package from
.github/factory_apps.json (com.roidnet.* only) + Apple record bundle
match (when a record exists) + exactly one RevenueCat project whose
Play package_name and App Store bundle_id both equal the package.
Forbidden slugs are hard-rejected. Credentials are pushed only for
flags RevenueCat reports unconfigured, from CI secrets, never printed.
Orphan deletion only for explicitly configured products that are
attached nowhere and no customer subscription/purchase references. No price changes,
no store submissions, no Apple certificates.
"""
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

MODE = os.environ.get("MODE", "audit").strip().lower()
APPLY = MODE == "apply"
SLUGS = [s.strip() for s in os.environ.get("SLUGS", "").split(",") if s.strip()]
OPS = {s.strip() for s in os.environ.get("OPS", "").split(",") if s.strip()}
FORBIDDEN = {"collage", "collage.arabic", "asvabprep", "ielts", "invoice",
             "visualschedule"}
ASC = "https://api.appstoreconnect.apple.com"
ASC_KEY_ID = os.environ.get("ASC_KEY_ID", "XNCL6YSP92")
ASC_ISSUER_ID = os.environ.get(
    "ASC_ISSUER_ID", "b2ce6a35-e81a-49bf-8d70-71266b8ae739")
RC = "https://api.revenuecat.com/v2"
RC_KEY = os.environ.get("REVENUECAT_DEV_KEY", "").strip()
VENDOR = "91129713"
STOPPED = set()
RESULTS = {}


def log(*args):
    print(*args, flush=True)


def http(method, url, token=None, body=None):
    host = urllib.parse.urlparse(url).netloc
    if host in STOPPED:
        return 429, None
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
            STOPPED.add(host)
            log("THROTTLE 429 from", host, "provider stopped")
        try:
            return e.code, json.loads(e.read().decode("utf-8", "replace")
                                      or "{}")
        except Exception:
            return e.code, None
    except Exception as exc:
        log("HTTP_ERROR", method, host, repr(exc)[:160])
        return 0, None


def b64url(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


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
    for name in ("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON", "FIREBASE_SA_JSON",
                 "PLAY_SA_JSON"):
        raw = os.environ.get(name, "").strip()
        if raw:
            creds = service_account.Credentials.from_service_account_info(
                json.loads(raw),
                scopes=["https://www.googleapis.com/auth/androidpublisher"])
            creds.refresh(GReq())
            return creds.token
    return None


# ------------------------------------------------------------------ config
# Welcome-offering discount packages to ensure: slug -> package key ->
# [(store, store_identifier, type), ...]. Products already exist in RC;
# creation is only a fallback if one is missing.
WELCOME = {
    "sleepresetcoach": {
        "$rc_annual": [
            ("app_store", "com.roidnet.sleepresetcoach.pro_yearly_discount",
             "subscription"),
            ("play_store", "pro_yearly_discount:yearly-discount",
             "subscription")],
        "$rc_lifetime": [
            ("app_store", "com.roidnet.sleepresetcoach.pro_lifetime_offer",
             "non_consumable"),
            ("play_store", "pro_lifetime_discount", "one_time")]},
    "home.cleaning.rotation": {
        "$rc_annual": [
            ("app_store",
             "com.roidnet.home.cleaning.rotation.pro_yearly_discount",
             "subscription"),
            ("play_store", "pro_yearly_discount:yearly-discount",
             "subscription")],
        "$rc_lifetime": [
            ("app_store",
             "com.roidnet.home.cleaning.rotation.pro_lifetime_discount",
             "non_consumable"),
            ("play_store", "pro_lifetime_discount", "one_time")]},
    "mealplangrocerylist": {
        "$rc_annual": [
            ("app_store", "com.roidnet.mealplan.grocerylist.pro_yrdisc",
             "subscription"),
            ("play_store", "pro_yrdisc:yrdisc", "subscription")],
        "$rc_lifetime": [
            ("app_store",
             "com.roidnet.mealplan.grocerylist.pro_lifetime_discount",
             "non_consumable"),
            ("play_store", "pro_lifetime_discount", "one_time")]},
    # Muhammad approved 2026-12-30: petrecords 9.99/6.99,
    # renewalguard 7.99/4.99, homevault 9.99/6.99 (USD lifetime/discount).
    # RevenueCat holds no price; store products carry these prices once
    # store records exist. Discount is a real separate product.
    "petrecords": {"$rc_lifetime": [
        ("app_store", "com.roidnet.petrecords.pro_lifetime_discount", "non_consumable"),
        ("play_store", "pro_lifetime_discount", "one_time")]},
    "renewalguard": {"$rc_lifetime": [
        ("app_store", "com.roidnet.renewalguard.pro_lifetime_discount", "non_consumable"),
        ("play_store", "pro_lifetime_discount", "one_time")]},
    "homevault": {"$rc_lifetime": [
        ("app_store", "com.roidnet.homevault.pro_lifetime_discount", "non_consumable"),
        ("play_store", "pro_lifetime_discount", "one_time")]},
}
# Inactive orphan products eligible for deletion after evidence checks:
# slug -> [(store, store_identifier), ...]
ORPHANS = {
    "nooraniqaida.learnquran": [
        ("play_store",
         "com.roidnet.nooraniqaida.learnquran.pro_yearly:yearly"),
        ("play_store", "com.roidnet.nooraniqaida.learnquran.pro_lifetime")],
    "photo.pdf.scan": [("play_store", "photo_pdf_scan_lifetime")],
    # Fleet products audit 2026-12-21 (run 50896209625): RC products
    # with no matching store product, attached to no entitlement or
    # offering package. Deletion still requires zero customer refs.
    "bedtimestories": [(
        "play_store",
        "com.roidnet.bedtimestories.pro_yearly_discount:yearly-discount")],
    "sleepresetcoach": [(
        "app_store", "com.roidnet.sleepresetcoach.pro_lifetime_discount")],
    "walkingplan": [("play_store", "pro_lifetime"),
                    ("play_store", "pro_lifetime_discount")],
}
# Store products missing from RevenueCat: slug -> [(store, identifier,
# type, entitlement_key)]. Creates the RC product record only and
# attaches it to the entitlement; no offering/package or price change.
LINK = {
    "learnarabic": [("app_store", "com.roidnet.learnarabic.pro_weekly",
                     "subscription", "pro")],
}
PREP_NO_STORE = {
    "attendance", "citation", "ibsdiary", "kneerehab",
    "homevault", "medicationreminder", "menopausetracker", "petrecords",
    "renewalguard",
    "quduratprep", "renovationledger", "weddingledger"}


def configured_ops(slug):
    ops = {"credentials"}
    if slug in ("walkingplan", "phonewallpaper"):
        ops.add("products")
    if slug in WELCOME:
        ops.add("offerings")
    if slug in ORPHANS:
        ops.add("orphans")
    if slug in LINK:
        ops.add("link")
    return ops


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


class App:
    def __init__(self, slug, pkg, apple_id, play_status, project, apps):
        self.slug, self.pkg = slug, pkg
        self.apple_id, self.play_status = apple_id, play_status
        self.project = project
        self.pid = project["id"]
        self.apps = apps
        self.play_app = next(a for a in apps if a["type"] == "play_store")
        self.apple_app = next(a for a in apps if a["type"] == "app_store")
        self.store_of = {a["id"]: a["type"] for a in apps}
        self.app_of = {a["type"]: a for a in apps}
        self.notes = []

    def note(self, text):
        self.notes.append(text)
        log("NOTE", self.slug, text)

    def state(self):
        products, _ = rc_items(f"/projects/{self.pid}/products?limit=100")
        ents = {}
        ent_list, _ = rc_items(f"/projects/{self.pid}/entitlements?limit=100")
        for e in ent_list:
            attached, _ = rc_items(
                f"/projects/{self.pid}/entitlements/{e['id']}/products"
                "?limit=100")
            ents[e["lookup_key"]] = {
                "id": e["id"],
                "products": sorted(
                    (self.store_of.get(p.get("app_id")),
                     p.get("store_identifier")) for p in attached)}
        offs = {}
        off_list, _ = rc_items(f"/projects/{self.pid}/offerings?limit=100")
        for o in off_list:
            pkgs = {}
            pkg_list, _ = rc_items(
                f"/projects/{self.pid}/offerings/{o['id']}/packages"
                "?limit=100")
            for pk in pkg_list:
                attached, _ = rc_items(
                    f"/projects/{self.pid}/packages/{pk['id']}/products"
                    "?limit=100")
                refs = []
                for p in attached:
                    inner = p.get("product") or p
                    refs.append((self.store_of.get(inner.get("app_id")),
                                 inner.get("store_identifier")))
                pkgs[pk["lookup_key"]] = {"id": pk["id"],
                                          "products": sorted(refs)}
            offs[o["lookup_key"]] = {"id": o["id"],
                                      "is_current": bool(o.get("is_current")),
                                      "packages": pkgs}
        apps_now, _ = rc_items(f"/projects/{self.pid}/apps?limit=100")
        flags = {}
        for a in apps_now:
            det = a.get("app_store") or a.get("play_store") or {}
            flags[a["type"]] = {
                **{k: v for k, v in det.items() if isinstance(v, bool)},
                "vendor_set": bool(
                    det.get("app_store_connect_vendor_number"))}
        return {"products": products, "entitlements": ents,
                "offerings": offs, "flags": flags, "apps": apps_now}

    def describe(self, tag, state=None):
        state = state or self.state()
        compact = {
            "slug": self.slug, "package": self.pkg,
            "apple_id": self.apple_id, "play": self.play_status,
            "project": self.pid, "flags": state["flags"],
            "products": sorted(
                [self.store_of.get(p.get("app_id")),
                 p.get("store_identifier"), p.get("state")]
                for p in state["products"]),
            "entitlements": {k: v["products"] for k, v in
                             state["entitlements"].items()},
            "offerings": {k: {pk: v2["products"] for pk, v2 in
                              v["packages"].items()}
                          for k, v in state["offerings"].items()}}
        log(tag, json.dumps(compact, ensure_ascii=False))
        return state

    def find_product(self, state, store, identifier):
        app_id = self.app_of[store]["id"]
        return next((p for p in state["products"]
                     if p.get("app_id") == app_id
                     and p.get("store_identifier") == identifier), None)

    def ensure_product(self, state, store, identifier, typ, name):
        prod = self.find_product(state, store, identifier)
        if prod:
            log("PRODUCT_EXISTS", self.slug, store, identifier, prod["id"],
                prod.get("state"))
            return prod
        if not APPLY:
            log("PLAN_CREATE_PRODUCT", self.slug, store, identifier, typ)
            return None
        st, data = rc("POST", f"/projects/{self.pid}/products", {
            "store_identifier": identifier,
            "app_id": self.app_of[store]["id"], "type": typ,
            "display_name": name})
        log("PRODUCT_CREATE", self.slug, store, identifier, st,
            (data or {}).get("id"))
        if st >= 400:
            self.note(f"create product {identifier} failed {st}")
            return None
        state["products"].append(data)
        return data

    def ensure_entitlement(self, state, key):
        ent = state["entitlements"].get(key)
        if ent:
            return ent
        if not APPLY:
            log("PLAN_CREATE_ENTITLEMENT", self.slug, key)
            return None
        st, data = rc("POST", f"/projects/{self.pid}/entitlements", {
            "lookup_key": key,
            "display_name": key.replace("_", " ").title()})
        log("ENTITLEMENT_CREATE", self.slug, key, st, (data or {}).get("id"))
        if st >= 400:
            self.note(f"create entitlement {key} failed {st}")
            return None
        state["entitlements"][key] = {"id": data["id"], "products": []}
        return state["entitlements"][key]

    def attach_entitlement(self, state, key, prods):
        ent = self.ensure_entitlement(state, key)
        if not ent or not prods:
            return
        have = {(s, i) for s, i in ent["products"]}
        todo = [p for p in prods if p and
                (self.store_of.get(p.get("app_id")),
                 p.get("store_identifier")) not in have]
        if not todo:
            log("ENTITLEMENT_OK", self.slug, key)
            return
        if not APPLY:
            log("PLAN_ENTITLEMENT_ATTACH", self.slug, key,
                [p["store_identifier"] for p in todo])
            return
        st, _ = rc("POST",
                   f"/projects/{self.pid}/entitlements/{ent['id']}"
                   "/actions/attach_products",
                   {"product_ids": [p["id"] for p in todo]})
        log("ENTITLEMENT_ATTACH", self.slug, key, st,
            [p["store_identifier"] for p in todo])
        if st >= 400:
            self.note(f"entitlement {key} attach failed {st}")

    def ensure_package(self, state, offering_key, package_key):
        off = state["offerings"].get(offering_key)
        if off is None:
            if not APPLY:
                log("PLAN_CREATE_OFFERING", self.slug, offering_key)
                return None
            st, data = rc("POST", f"/projects/{self.pid}/offerings", {
                "lookup_key": offering_key,
                "display_name": offering_key.replace("_", " ").title()})
            log("OFFERING_CREATE", self.slug, offering_key, st,
                (data or {}).get("id"))
            if st >= 400:
                self.note(f"create offering {offering_key} failed {st}")
                return None
            off = {"id": data["id"], "is_current": False, "packages": {}}
            state["offerings"][offering_key] = off
        pkg = off["packages"].get(package_key)
        if pkg:
            return pkg
        if not APPLY:
            log("PLAN_CREATE_PACKAGE", self.slug, offering_key, package_key)
            return None
        st, data = rc("POST",
                      f"/projects/{self.pid}/offerings/{off['id']}/packages",
                      {"lookup_key": package_key,
                       "display_name": package_key.replace("$rc_", "")
                       .replace("_", " ").title(),
                       "position": len(off["packages"]) + 1})
        log("PACKAGE_CREATE", self.slug, offering_key, package_key, st,
            (data or {}).get("id"))
        if st >= 400:
            self.note(f"create package {offering_key}/{package_key} {st}")
            return None
        pkg = {"id": data["id"], "products": []}
        off["packages"][package_key] = pkg
        return pkg

    def attach_package(self, state, offering_key, package_key, prods):
        pkg = self.ensure_package(state, offering_key, package_key)
        if not pkg or not prods:
            return
        have = {(s, i) for s, i in pkg["products"]}
        todo = [p for p in prods if p and
                (self.store_of.get(p.get("app_id")),
                 p.get("store_identifier")) not in have]
        if not todo:
            log("PACKAGE_OK", self.slug, offering_key, package_key)
            return
        if not APPLY:
            log("PLAN_PACKAGE_ATTACH", self.slug, offering_key, package_key,
                [p["store_identifier"] for p in todo])
            return
        st, _ = rc("POST",
                   f"/projects/{self.pid}/packages/{pkg['id']}"
                   "/actions/attach_products",
                   {"products": [{"product_id": p["id"],
                                  "eligibility_criteria": "all"}
                                 for p in todo]})
        log("PACKAGE_ATTACH", self.slug, offering_key, package_key, st,
            [p["store_identifier"] for p in todo])
        if st >= 400:
            self.note(f"package {offering_key}/{package_key} attach {st}")

    def customer_refs(self, product_ids):
        """Evidence: (customers_seen, refs) or (None, reason)."""
        customers, st = rc_items(
            f"/projects/{self.pid}/customers?limit=100")
        if st >= 400:
            return None, f"customers list {st}"
        if len(customers) > 1000:
            return None, f"too many customers {len(customers)}"
        refs = []
        for cust in customers:
            cid = urllib.parse.quote(str(cust.get("id")), safe="")
            for kind in ("subscriptions", "purchases"):
                rows, st = rc_items(
                    f"/projects/{self.pid}/customers/{cid}/{kind}"
                    "?limit=100")
                if st >= 400:
                    return None, f"{kind} list {st}"
                for row in rows:
                    if row.get("product_id") in product_ids:
                        refs.append((kind, row.get("product_id"),
                                     row.get("status")))
        return len(customers), refs

    # ---------------------------------------------------------------- ops
    def op_credentials(self, state):
        flags = state["flags"]
        apple_flags = flags.get("app_store") or {}
        body = {"bundle_id": self.pkg}
        if not apple_flags.get("app_store_connect_api_key_configured"):
            body.update({
                "app_store_connect_api_key":
                    os.environ.get("ASC_KEY_P8", "").strip(),
                "app_store_connect_api_key_id": ASC_KEY_ID,
                "app_store_connect_api_key_issuer": ASC_ISSUER_ID})
        if not apple_flags.get("subscription_key_configured"):
            body.update({
                "subscription_private_key":
                    os.environ.get("ASC_SUBSCRIPTION_KEY_P8", "").strip(),
                "subscription_key_id":
                    os.environ.get("ASC_SUBSCRIPTION_KEY_ID", "").strip(),
                "subscription_key_issuer":
                    os.environ.get("ASC_SUBSCRIPTION_ISSUER_ID",
                                   "").strip()})
        if not apple_flags.get("vendor_set"):
            body["app_store_connect_vendor_number"] = VENDOR
        body = {k: v for k, v in body.items() if v}
        if len(body) > 1:
            log("CREDENTIALS_IOS_PLAN", self.slug, sorted(body))
            if APPLY:
                st, _ = rc("POST",
                           f"/projects/{self.pid}/apps/"
                           f"{self.apple_app['id']}",
                           {"app_store": body})
                log("CREDENTIALS_IOS_PUSH", self.slug, st)
                if st >= 400:
                    self.note(f"iOS credentials push failed {st}")
                else:
                    for env_name in ("production", "sandbox"):
                        st2, _ = rc(
                            "POST",
                            f"/projects/{self.pid}/apps/"
                            f"{self.apple_app['id']}/actions/"
                            "configure_app_store_server_notifications",
                            {"environment": env_name, "overwrite": False})
                        log("ASN", self.slug, env_name, st2)
        else:
            log("CREDENTIALS_IOS_OK", self.slug)
        play_flags = flags.get("play_store") or {}
        if not play_flags.get("play_service_account_credentials_configured"):
            sa = ""
            for name in ("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON",
                         "FIREBASE_SA_JSON", "PLAY_SA_JSON"):
                if os.environ.get(name, "").strip():
                    sa = os.environ[name].strip()
                    break
            log("CREDENTIALS_PLAY_PLAN", self.slug, "sa_present", bool(sa))
            if APPLY and sa:
                st, _ = rc("POST",
                           f"/projects/{self.pid}/apps/"
                           f"{self.play_app['id']}",
                           {"play_store": {
                               "package_name": self.pkg,
                               "play_service_account_credentials_json": sa}})
                log("CREDENTIALS_PLAY_PUSH", self.slug, st)
                if st >= 400:
                    self.note(f"Play credentials push failed {st}")
            elif APPLY:
                self.note("no Play service account secret in CI env")
        else:
            log("CREDENTIALS_PLAY_OK", self.slug)

    def op_walkingplan(self, state, play_products):
        wanted = [
            ("com.roidnet.walkingplan.pro_lifetime", "default",
             "Pro Lifetime"),
            ("com.roidnet.walkingplan.pro_lifetime_discount", "welcome",
             "Pro Lifetime Discount")]
        for identifier, offering, name in wanted:
            if identifier not in play_products:
                self.note(f"Play product {identifier} not found; skipped")
                continue
            prod = self.ensure_product(state, "play_store", identifier,
                                       "one_time", name)
            if prod:
                self.attach_entitlement(state, "pro", [prod])
        # Detach the bare-id Play products (no such Play product exists)
        # from entitlement/packages once replacements are attached, but
        # only with evidence no customer references them. The product
        # records themselves are kept, not deleted.
        bare = [self.find_product(state, "play_store", x)
                for x in ("pro_lifetime", "pro_lifetime_discount")]
        bare = [p for p in bare if p]
        bare_ids = {p["store_identifier"]: p["id"] for p in bare}
        attached = []
        for key, ent in state["entitlements"].items():
            ids = [bare_ids[i] for s, i in ent["products"]
                   if s == "play_store" and i in bare_ids]
            if ids:
                attached.append(("entitlement", key, ent["id"], ids))
        for okey, off in state["offerings"].items():
            for pkey, pkg in off["packages"].items():
                ids = [bare_ids[i] for s, i in pkg["products"]
                       if s == "play_store" and i in bare_ids]
                if ids:
                    attached.append(("package", f"{okey}/{pkey}",
                                     pkg["id"], ids))
        if bare and attached:
            seen, refs = self.customer_refs({p["id"] for p in bare})
            log("WALKINGPLAN_BARE_EVIDENCE", self.slug, "customers", seen,
                "refs", refs, "attached", [a[1] for a in attached])
            if seen is None or refs:
                self.note(f"bare products kept attached: customers={seen} "
                          f"refs={refs}")
            elif APPLY:
                for kind, key, rid, ids in attached:
                    base = ("entitlements" if kind == "entitlement"
                            else "packages")
                    st, _ = rc("POST",
                               f"/projects/{self.pid}/{base}/{rid}"
                               "/actions/detach_products",
                               {"product_ids": ids})
                    log("BARE_DETACH", self.slug, kind, key, st)
                    if st >= 400:
                        self.note(f"bare detach {kind}/{key} failed {st}")
            else:
                log("PLAN_BARE_DETACH", self.slug,
                    [a[1] for a in attached])
        # Attach replacements to packages after any detach.
        state2 = self.state() if APPLY else state
        for identifier, offering, _name in wanted:
            prod = self.find_product(state2, "play_store", identifier)
            if prod:
                self.attach_package(state2, offering, "$rc_lifetime",
                                    [prod])

    def op_phonewallpaper(self, state, play_products):
        info = play_products.get("disable_ads")
        if not info or info.get("state") != "ACTIVE":
            self.note(f"Play disable_ads not ACTIVE: {info}; skipped")
            return
        prod = self.ensure_product(state, "play_store", "disable_ads",
                                   "one_time", "Disable Ads")
        if prod:
            self.attach_entitlement(state, "remove_ads", [prod])
            self.attach_package(state, "default", "remove_ads", [prod])

    def op_welcome(self, state):
        for package_key, items in WELCOME[self.slug].items():
            prods = []
            for store, identifier, typ in items:
                prod = self.ensure_product(
                    state, store, identifier, typ,
                    identifier.rsplit(".", 1)[-1].replace("_", " ").title())
                if prod:
                    prods.append(prod)
            self.attach_entitlement(state, "pro", prods)
            self.attach_package(state, "welcome", package_key, prods)

    def op_link(self, state):
        for store, identifier, typ, ent_key in LINK[self.slug]:
            prod = self.ensure_product(
                state, store, identifier, typ,
                identifier.rsplit(".", 1)[-1].replace("_", " ").title())
            if prod:
                self.attach_entitlement(state, ent_key, [prod])

    def op_orphans(self, state):
        for store, identifier in ORPHANS[self.slug]:
            prod = self.find_product(state, store, identifier)
            if not prod:
                log("ORPHAN_ABSENT", self.slug, store, identifier)
                continue
            attached = []
            for key, ent in state["entitlements"].items():
                if (store, identifier) in [tuple(x)
                                           for x in ent["products"]]:
                    attached.append(f"entitlement:{key}")
            for okey, off in state["offerings"].items():
                for pkey, pkg in off["packages"].items():
                    if (store, identifier) in [tuple(x)
                                               for x in pkg["products"]]:
                        attached.append(f"package:{okey}/{pkey}")
            seen, refs = self.customer_refs({prod["id"]})
            log("ORPHAN_EVIDENCE", self.slug, identifier, prod["id"],
                "state", prod.get("state"), "attached", attached,
                "customers", seen, "refs", refs)
            if attached or seen is None or refs:
                self.note(f"orphan {identifier} kept: "
                          f"state={prod.get('state')} attached={attached} "
                          f"customers={seen} refs={refs}")
                continue
            if not APPLY:
                log("PLAN_ORPHAN_DELETE", self.slug, identifier)
                continue
            st, _ = rc("DELETE",
                       f"/projects/{self.pid}/products/{prod['id']}")
            log("ORPHAN_DELETE", self.slug, identifier, st)
            if st >= 400:
                self.note(f"orphan {identifier} delete failed {st}")


def main():
    if MODE not in ("audit", "apply"):
        log("RESULT bad mode", MODE)
        return 2
    if not SLUGS:
        log("RESULT no slugs")
        return 2
    bad = [s for s in SLUGS if s in FORBIDDEN or
           s.startswith(("collage", "invoice"))]
    if bad:
        log("RESULT forbidden slugs refused", bad)
        return 2
    root = Path(__file__).resolve().parent.parent
    data = json.loads((root / ".github" / "factory_apps.json").read_text())
    catalog = dict(data["apps"])
    log("MODE", MODE, "slugs", SLUGS, "ops", sorted(OPS) or "configured")
    log("SECRETS_PRESENT", {n: bool(os.environ.get(n, "").strip()) for n in (
        "ASC_KEY_P8", "REVENUECAT_DEV_KEY", "ASC_SUBSCRIPTION_KEY_P8",
        "ASC_SUBSCRIPTION_KEY_ID", "ASC_SUBSCRIPTION_ISSUER_ID",
        "GOOGLE_PLAY_SERVICE_ACCOUNT_JSON", "FIREBASE_SA_JSON")})
    if not RC_KEY:
        log("RESULT missing REVENUECAT_DEV_KEY")
        return 2

    atoken = asc_token()
    apple_apps, url = [], ASC + "/v1/apps?limit=200"
    while url:
        st, payload = http("GET", url, atoken)
        if st >= 400 or not isinstance(payload, dict):
            log("ASC_APPS_ERR", st)
            break
        apple_apps += payload.get("data", [])
        url = (payload.get("links") or {}).get("next")
    apple_by_bundle = {}
    for a in apple_apps:
        bundle = (a.get("attributes") or {}).get("bundleId") or ""
        if bundle.startswith("com.roidnet."):
            apple_by_bundle.setdefault(bundle, []).append(a["id"])

    ptoken = play_token()
    projects, st = rc_items("/projects?limit=100")
    log("RC_PROJECTS", len(projects), st)
    proj_apps = {}
    for p in projects:
        apps, _ = rc_items(f"/projects/{p['id']}/apps?limit=100")
        proj_apps[p["id"]] = apps

    for slug in SLUGS:
        if STOPPED:
            RESULTS[slug] = "stopped: provider throttled"
            continue
        pkg = catalog.get(slug)
        if not pkg or not pkg.startswith("com.roidnet."):
            RESULTS[slug] = f"guard fail: package {pkg}"
            log("GUARD_FAIL", slug, pkg)
            continue
        apple_ids = apple_by_bundle.get(pkg) or []
        apple_id = apple_ids[0] if apple_ids else None
        # Play record + product states (read-only).
        play_status, play_products = "no_token", {}
        if ptoken:
            base = ("https://androidpublisher.googleapis.com"
                    f"/androidpublisher/v3/applications/{pkg}")
            s1, subs = http("GET", base + "/subscriptions?pageSize=100",
                            ptoken)
            s2, otp = http("GET", base + "/oneTimeProducts?pageSize=100",
                           ptoken)
            if s1 == 404 and s2 == 404:
                play_status = "no_record"
            elif s1 == 200 or s2 == 200:
                play_status = "ok"
                for sub in (subs or {}).get("subscriptions") or []:
                    for bp in sub.get("basePlans") or []:
                        play_products[sub.get("productId")] = {
                            "kind": "subscription",
                            "state": bp.get("state")}
                for prod in (otp or {}).get("oneTimeProducts") or []:
                    for po in prod.get("purchaseOptions") or []:
                        play_products[prod.get("productId")] = {
                            "kind": "one_time", "state": po.get("state")}
            else:
                play_status = f"error {s1}/{s2}"
        hits = []
        for p in projects:
            refs = []
            for a in proj_apps[p["id"]]:
                det = a.get("app_store") or a.get("play_store") or {}
                ref = det.get("bundle_id") or det.get("package_name")
                if ref:
                    refs.append(ref)
            if pkg in refs:
                hits.append(p)
        log("GUARD", slug, pkg, "apple_id", apple_id,
            "apple_records", len(apple_ids), "play", play_status,
            "rc_projects", [p["id"] for p in hits])
        if len(hits) != 1:
            RESULTS[slug] = f"guard fail: {len(hits)} RC projects"
            continue
        project = hits[0]
        apps = proj_apps[project["id"]]
        play_ok = any(a["type"] == "play_store" and
                      (a.get("play_store") or {}).get("package_name") == pkg
                      for a in apps)
        apple_ok = any(a["type"] == "app_store" and
                       (a.get("app_store") or {}).get("bundle_id") == pkg
                       for a in apps)
        if not (play_ok and apple_ok):
            RESULTS[slug] = f"guard fail: rc apps play={play_ok} " \
                            f"apple={apple_ok}"
            continue
        if slug not in PREP_NO_STORE and (not apple_id or
                                          play_status != "ok"):
            RESULTS[slug] = (f"guard fail: apple_id={apple_id} "
                             f"play={play_status}")
            continue
        app = App(slug, pkg, apple_id, play_status, project, apps)
        try:
            state = app.describe("BEFORE")
            ops = configured_ops(slug)
            if OPS:
                ops &= OPS
            log("OPS", slug, sorted(ops))
            if "credentials" in ops:
                app.op_credentials(state)
            if "products" in ops and slug == "walkingplan":
                app.op_walkingplan(state, play_products)
            if "products" in ops and slug == "phonewallpaper":
                app.op_phonewallpaper(state, play_products)
            if "offerings" in ops and slug in WELCOME:
                app.op_welcome(state)
            if "orphans" in ops and slug in ORPHANS:
                app.op_orphans(state)
            if "link" in ops and slug in LINK:
                app.op_link(state)
            app.describe("AFTER")
            RESULTS[slug] = "; ".join(app.notes) if app.notes else "ok"
        except Exception as exc:
            import traceback
            traceback.print_exc()
            RESULTS[slug] = f"exception {repr(exc)[:200]}"
    log("RESULTS", json.dumps(RESULTS, ensure_ascii=False))
    log("RESULT done mode", MODE)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
