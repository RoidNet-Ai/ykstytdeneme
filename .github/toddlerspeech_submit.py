#!/usr/bin/env python3
"""toddlerspeech Apple submit (Muhammad order 2026-12-26: China SECURITY +
AI-generated-content forms Active Dec 26 2026, submit NOW).

Guarded to exact bundle com.roidnet.toddlerspeech / app 6848825122.
inspect = live matrix: identity, build, review notes, territories/CHN,
Apple+Play+RevenueCat products/prices/entitlement.
submit = same checks as hard gates, then ONE combined review submission
(version + IAP versions + subscription versions + group version),
AFTER_APPROVAL, independent read-back. Secrets from CI env, never printed.
429 = hard stop. No certificates touched.
"""
import base64, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from collections import Counter

BUNDLE = "com.roidnet.toddlerspeech"
APP_ID = "6848825122"
VERSION = "1.1.0"
ASC_KEY_ID = "XNCL6YSP92"
ASC_ISSUER = "b2ce6a35-e81a-49bf-8d70-71266b8ae739"
ASC = "https://api.appstoreconnect.apple.com"
MODE = os.environ.get("MODE", "inspect")
statuses = Counter()


def b64u(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def http(method, url, token=None, body=None):
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Accept": "application/json", "Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    time.sleep(0.12)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read().decode("utf-8", "replace")
            statuses[resp.status] += 1
            return resp.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        statuses[e.code] += 1
        if e.code == 429:
            print("HARD STOP 429 rate limit", url.split("?")[0]); sys.exit(2)
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"raw": raw[:400]}


class ASCClient:
    def __init__(self):
        self.token = None; self.at = 0

    def tok(self):
        if self.token and time.time() - self.at < 600:
            return self.token
        key = os.environ.get("ASC_KEY_P8") or ""
        if not key:
            raise SystemExit("ASC_KEY_P8 absent")
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec, utils
        pem = key if "BEGIN" in key else (
            "-----BEGIN PRIVATE KEY-----\n" + key + "\n-----END PRIVATE KEY-----")
        priv = serialization.load_pem_private_key(pem.encode(), None)
        now = int(time.time())
        head = b64u(json.dumps({"alg": "ES256", "kid": ASC_KEY_ID, "typ": "JWT"}).encode())
        pay = b64u(json.dumps({"iss": ASC_ISSUER, "iat": now, "exp": now + 900,
                               "aud": "appstoreconnect-v1"}).encode())
        der = priv.sign(f"{head}.{pay}".encode(), ec.ECDSA(hashes.SHA256()))
        r, s = utils.decode_dss_signature(der)
        self.token = f"{head}.{pay}.{b64u(r.to_bytes(32,'big') + s.to_bytes(32,'big'))}"
        self.at = time.time()
        return self.token

    def call(self, method, path, body=None):
        url = path if path.startswith("http") else ASC + path
        return http(method, url, self.tok(), body)

    def all(self, path):
        items, included, url = [], [], path
        while url:
            st, d = self.call("GET", url)
            if st >= 400 or not isinstance(d, dict):
                print("GET_ALL_FAIL", st, path.split("?")[0], err(d)); return st, items, included
            items += d.get("data") or []
            included += d.get("included") or []
            url = (d.get("links") or {}).get("next")
        return 200, items, included


def err(d):
    if isinstance(d, dict) and d.get("errors"):
        return "; ".join(f"{e.get('status')} {e.get('code')} {e.get('title')} "
                         f"{e.get('detail','')}" for e in d["errors"])[:900]
    return str(d)[:400]


def sub_price(asc, sid):
    st, d = asc.call("GET", f"/v1/subscriptions/{sid}/prices"
                     "?filter[territory]=USA&include=subscriptionPricePoint&limit=50")
    if st != 200:
        return None
    points = {i["id"]: (i.get("attributes") or {}).get("customerPrice")
              for i in d.get("included", []) if i.get("type") == "subscriptionPricePoints"}
    rows = d.get("data", [])
    for row in rows:
        if not (row.get("attributes") or {}).get("startDate"):
            pp = (((row.get("relationships") or {}).get("subscriptionPricePoint") or {})
                  .get("data") or {}).get("id")
            if points.get(pp) is not None:
                return float(points[pp])
    if rows:
        pp = (((rows[0].get("relationships") or {}).get("subscriptionPricePoint") or {})
              .get("data") or {}).get("id")
        return float(points[pp]) if points.get(pp) is not None else None
    return None


def iap_price(asc, iid):
    st, d = asc.call("GET", f"/v2/inAppPurchases/{iid}/iapPriceSchedule"
                     "?include=manualPrices,baseTerritory")
    if st != 200 or not d.get("data"):
        return None
    st, dp = asc.call("GET", f"/v1/inAppPurchasePriceSchedules/{d['data']['id']}"
                      "/manualPrices?include=inAppPurchasePricePoint,territory&limit=200")
    if st != 200:
        return None
    points = {i["id"]: (i.get("attributes") or {}).get("customerPrice")
              for i in dp.get("included", []) if i.get("type") == "inAppPurchasePricePoints"}
    for row in dp.get("data", []):
        rel = row.get("relationships") or {}
        if ((rel.get("territory") or {}).get("data") or {}).get("id") == "USA":
            pp = ((rel.get("inAppPurchasePricePoint") or {}).get("data") or {}).get("id")
            return float(points[pp]) if points.get(pp) is not None else None
    return None


def money(p):
    if not p:
        return None
    return round(float(p.get("units") or 0) + (p.get("nanos") or 0) / 1e9, 2)


def play_matrix():
    raw = (os.environ.get("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON")
           or os.environ.get("FIREBASE_SA_JSON") or "")
    if not raw:
        print("PLAY no service account secret"); return {}
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request as GReq
    creds = service_account.Credentials.from_service_account_info(
        json.loads(raw), scopes=["https://www.googleapis.com/auth/androidpublisher"])
    creds.refresh(GReq())
    base = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{BUNDLE}"
    out = {}
    st, d = http("GET", base + "/subscriptions?pageSize=100", creds.token)
    print("PLAY subscriptions status", st)
    for sub in (d.get("subscriptions") or []) if st == 200 else []:
        for bp in sub.get("basePlans") or []:
            us = next((c.get("price") for c in bp.get("regionalConfigs") or []
                       if c.get("regionCode") == "US"), None)
            auto = bp.get("autoRenewingBasePlanType") or {}
            print(f"PLAY_SUB {sub.get('productId')} plan={bp.get('basePlanId')} "
                  f"state={bp.get('state')} period={auto.get('billingPeriodDuration')} usd={money(us)}")
            out[sub.get("productId")] = money(us)
    st, d = http("GET", base + "/oneTimeProducts?pageSize=100", creds.token)
    print("PLAY oneTimeProducts status", st)
    for p in (d.get("oneTimeProducts") or []) if st == 200 else []:
        for po in p.get("purchaseOptions") or []:
            us = next((c.get("price") for c in po.get("regionalPricingAndAvailabilityConfigs") or []
                       if c.get("regionCode") == "US"), None)
            print(f"PLAY_IAP {p.get('productId')} option={po.get('purchaseOptionId')} "
                  f"state={po.get('state')} usd={money(us)}")
            out[p.get("productId")] = money(us)
    # production track read-back via throwaway edit
    st, d = http("POST", base + "/edits", creds.token, {})
    if st in (200, 201) and d.get("id"):
        eid = d["id"]
        st2, d2 = http("GET", f"{base}/edits/{eid}/tracks/production", creds.token)
        for rel in (d2.get("releases") or []) if st2 == 200 else []:
            print(f"PLAY_TRACK production status={rel.get('status')} "
                  f"codes={rel.get('versionCodes')} name={rel.get('name')}")
        http("DELETE", f"{base}/edits/{eid}", creds.token)
    else:
        print("PLAY edit insert status", st, err(d))
    return out


def rc_matrix():
    key = (os.environ.get("REVENUECAT_DEV_KEY") or "").strip()
    if not key:
        print("RC no dev key"); return {}, []
    RC = "https://api.revenuecat.com/v2"

    def items(path):
        out, url = [], path
        while url:
            st, d = http("GET", RC + url if url.startswith("/") else url, key)
            if st >= 400 or not isinstance(d, dict):
                print("RC_FAIL", st, path); return out
            out += d.get("items", [])
            url = d.get("next_page")
        return out

    proj = None
    for p in items("/projects?limit=100"):
        apps = items(f"/projects/{p['id']}/apps?limit=100")
        refs = []
        for a in apps:
            det = a.get("app_store") or a.get("play_store") or {}
            ref = det.get("bundle_id") or det.get("package_name") or ""
            if ref:
                refs.append(ref)
        if BUNDLE in refs:
            proj = (p, apps)
            print(f"RC_PROJECT id={p['id']} name={p.get('name')} refs={refs}")
            for a in apps:
                det = a.get("app_store") or a.get("play_store") or {}
                flags = {k: v for k, v in det.items() if isinstance(v, bool)}
                print(f"RC_APP id={a.get('id')} type={a.get('type')} name={a.get('name')} flags={flags}")
            break
    if not proj:
        print("RC_PROJECT NOT FOUND for bundle"); return {}, []
    p, apps = proj
    store_of = {a["id"]: a.get("type") for a in apps}
    by_store = {}
    for pr in items(f"/projects/{p['id']}/products?limit=100"):
        store = store_of.get(pr.get("app_id"))
        print(f"RC_PRODUCT store={store} id={pr.get('store_identifier')} "
              f"type={pr.get('type')} state={pr.get('state')}")
        by_store.setdefault(store, set()).add(pr.get("store_identifier"))

    def ref(x):
        inner = x.get("product") or x
        return [store_of.get(inner.get("app_id")), inner.get("store_identifier")]

    ent_ids = []
    for e in items(f"/projects/{p['id']}/entitlements?limit=100"):
        attached = sorted(ref(x) for x in items(
            f"/projects/{p['id']}/entitlements/{e['id']}/products?limit=100"))
        print(f"RC_ENTITLEMENT {e.get('lookup_key')} products={attached}")
        ent_ids += [a[1] for a in attached]
    for o in items(f"/projects/{p['id']}/offerings?limit=100"):
        pkgs = []
        for pk in items(f"/projects/{p['id']}/offerings/{o['id']}/packages?limit=100"):
            attached = sorted(ref(x) for x in items(
                f"/projects/{p['id']}/packages/{pk['id']}/products?limit=100"))
            pkgs.append((pk.get("lookup_key"), attached))
        print(f"RC_OFFERING {o.get('lookup_key')} current={o.get('is_current')} packages={pkgs}")
    return by_store, ent_ids


def territories(asc):
    st, d = asc.call("GET", f"/v1/apps/{APP_ID}/appAvailabilityV2")
    if st >= 400 or not d.get("data"):
        print("AVAILABILITY_FAIL", st, err(d)); return {}
    avid = d["data"]["id"]
    st, tas, _ = asc.all(f"/v2/appAvailabilities/{avid}/territoryAvailabilities"
                         "?limit=200&include=territory")
    rows = {}
    # territory code via relationship id when included; else fetch included map
    st2, d2 = asc.call("GET", f"/v2/appAvailabilities/{avid}/territoryAvailabilities"
                       "?limit=200&include=territory")
    for x in (d2.get("data") or []):
        code = (((x.get("relationships") or {}).get("territory") or {}).get("data") or {}).get("id")
        a = x.get("attributes") or {}
        rows[code] = {"row": x["id"], "available": bool(a.get("available")),
                      "contentStatuses": a.get("contentStatuses")}
    avail = sum(1 for r in rows.values() if r["available"])
    unavail = sorted(c for c, r in rows.items() if not r["available"])
    print(f"TERRITORIES total={len(rows)} available={avail} unavailable={unavail}")
    print(f"CHN {rows.get('CHN')}")
    print(f"USA {rows.get('USA')}")
    from collections import Counter as _C
    print("CONTENT_STATUS_COUNTER", dict(_C(tuple(sorted(r["contentStatuses"] or [])) for r in rows.values())))
    return rows


def main():
    print("MODE", MODE)
    asc = ASCClient()
    st, d = asc.call("GET", f"/v1/apps?filter[bundleId]={BUNDLE}&limit=5")
    apps = d.get("data") or []
    print(f"apps_lookup status={st} count={len(apps)}")
    if st >= 400 or len(apps) != 1 or apps[0]["id"] != APP_ID:
        print("STOP identity", err(d)); return 1
    a = apps[0].get("attributes") or {}
    print(f"APP id={APP_ID} name={a.get('name')} bundle={a.get('bundleId')} "
          f"sku={a.get('sku')} primaryLocale={a.get('primaryLocale')}")
    if a.get("bundleId") != BUNDLE:
        print("STOP bundle mismatch"); return 1

    st, vers, vinc = asc.all(
        f"/v1/apps/{APP_ID}/appStoreVersions?limit=10&filter[platform]=IOS&include=build"
        "&fields[appStoreVersions]=versionString,appStoreState,releaseType,copyright"
        "&fields[builds]=version,processingState,expired")
    builds = {x["id"]: x.get("attributes") or {} for x in vinc if x.get("type") == "builds"}
    target = None
    for v in vers:
        va = v.get("attributes") or {}
        brel = (((v.get("relationships") or {}).get("build") or {}).get("data") or {})
        b = builds.get(brel.get("id")) or {}
        print(f"VERSION id={v['id']} v={va.get('versionString')} state={va.get('appStoreState')} "
              f"release={va.get('releaseType')} copyright={va.get('copyright')} "
              f"build={b.get('version')} build_state={b.get('processingState')} expired={b.get('expired')}")
        if va.get("versionString") == VERSION:
            target, tbuild = v, b
    if not target:
        print("STOP version not found"); return 1
    va = target.get("attributes") or {}
    vid = target["id"]
    st, d = asc.call("GET", f"/v1/appStoreVersions/{vid}/build")
    bd = d.get("data") or {}
    ba = bd.get("attributes") or {}
    print(f"ATTACHED_BUILD status={st} id={bd.get('id')} version={ba.get('version')} "
          f"state={ba.get('processingState')} expired={ba.get('expired')} "
          f"usesNonExemptEncryption={ba.get('usesNonExemptEncryption')} uploaded={ba.get('uploadedDate')}")
    if bd.get("id"):
        tbuild = ba
    st, blist, _ = asc.all(f"/v1/builds?filter[app]={APP_ID}&limit=10&sort=-uploadedDate"
                           "&fields[builds]=version,processingState,expired,uploadedDate,usesNonExemptEncryption")
    for b in blist:
        print(f"BUILD {b['id']} {(b.get('attributes') or {})}")

    st, d = asc.call("GET", f"/v1/appStoreVersions/{vid}/appStoreReviewDetail")
    rd = (d.get("data") or {}).get("attributes") or {}
    notes = rd.get("notes") or ""
    print(f"REVIEW_DETAIL status={st} notes_len={len(notes)} "
          f"contact={rd.get('contactFirstName')} {rd.get('contactLastName')} "
          f"email={rd.get('contactEmail')} phone={rd.get('contactPhone')} demo={bool(rd.get('demoAccountName'))}")
    print("REVIEW_NOTES_BEGIN"); print(notes); print("REVIEW_NOTES_END")

    rows = territories(asc)

    apple = {}   # productId -> (usa, state, kind, rec_id, version_ids)
    items = [("appStoreVersion", vid, VERSION)]
    st, iaps, _ = asc.all(f"/v1/apps/{APP_ID}/inAppPurchasesV2?limit=50")
    for x in iaps:
        xa = x.get("attributes") or {}
        usa = iap_price(asc, x["id"])
        print(f"APPLE_IAP {xa.get('productId')} state={xa.get('state')} "
              f"type={xa.get('inAppPurchaseType')} usa={usa} id={x['id']}")
        apple[xa.get("productId")] = (usa, xa.get("state"))
        st2, ivs, _ = asc.all(f"/v2/inAppPurchases/{x['id']}/versions?limit=50")
        for iv in ivs:
            print(f" IAPVERSION {iv['id']} state={(iv.get('attributes') or {}).get('state')}")
            if (iv.get("attributes") or {}).get("state") not in ("APPROVED", "REJECTED"):
                items.append(("inAppPurchaseVersion", iv["id"], xa.get("productId")))
    st, groups, _ = asc.all(f"/v1/apps/{APP_ID}/subscriptionGroups?limit=10")
    print(f"GROUPS count={len(groups)}")
    for g in groups:
        st2, gvs, _ = asc.all(f"/v1/subscriptionGroups/{g['id']}/versions?limit=50")
        for gv in gvs:
            print(f" GROUPVERSION {gv['id']} state={(gv.get('attributes') or {}).get('state')}")
            if (gv.get("attributes") or {}).get("state") not in ("APPROVED", "REJECTED"):
                items.append(("subscriptionGroupVersion", gv["id"], "group"))
        st2, subs, _ = asc.all(f"/v1/subscriptionGroups/{g['id']}/subscriptions?limit=50")
        for s in subs:
            sa = s.get("attributes") or {}
            usa = sub_price(asc, s["id"])
            print(f"APPLE_SUB {sa.get('productId')} state={sa.get('state')} "
                  f"period={sa.get('subscriptionPeriod')} usa={usa} id={s['id']}")
            apple[sa.get("productId")] = (usa, sa.get("state"))
            st3, svs, _ = asc.all(f"/v1/subscriptions/{s['id']}/versions?limit=50")
            for sv in svs:
                print(f" SUBVERSION {sv['id']} state={(sv.get('attributes') or {}).get('state')}")
                if (sv.get("attributes") or {}).get("state") not in ("APPROVED", "REJECTED"):
                    items.append(("subscriptionVersion", sv["id"], sa.get("productId")))

    st, rsubs, _ = asc.all(f"/v1/apps/{APP_ID}/reviewSubmissions?limit=10&filter[platform]=IOS")
    for s in rsubs:
        sa = s.get("attributes") or {}
        print(f"REVIEW_SUBMISSION {s['id']} state={sa.get('state')} submitted={sa.get('submittedDate')}")

    play = play_matrix()
    rc_by_store, rc_ent = rc_matrix()

    def norm(pid):
        x = (pid or "").split(":")[0]
        x = x.replace(BUNDLE + ".", "")
        x = x.replace("discount.", "")
        return x
    apple_norm = {norm(k): v for k, v in apple.items()}
    apple_ids = set(apple_norm); play_ids = set(play)
    rc_apple = set()
    rc_play = set()
    for store, ids in rc_by_store.items():
        if store and "app_store" in str(store):
            rc_apple |= {norm(i) for i in ids}
        elif store and "play" in str(store):
            rc_play |= {norm(i) for i in ids}
        else:
            print("RC unknown store type", store, ids)
    print("MATRIX apple_ids", sorted(apple_ids))
    print("MATRIX play_ids", sorted(play_ids))
    print("MATRIX rc_apple_ids", sorted(rc_apple))
    print("MATRIX rc_play_ids", sorted(rc_play))
    price_mismatch = []
    for pid in sorted(apple_ids & play_ids):
        au, pu = apple_norm[pid][0], play[pid]
        print(f"PRICE {pid} apple_usa={au} play_usd={pu}")
        if au is None or pu is None or abs(au - pu) > 0.005:
            price_mismatch.append(pid)
    print("ITEMS_TO_SUBMIT", items)
    print("statuses", dict(statuses))

    if MODE != "submit":
        print("RESULT INSPECT_DONE")
        return 0

    if MODE == "submit" and tbuild.get("processingState") != "VALID":
        # attach newest VALID non-expired build for this version if unattached
        cand = [b for b in blist if (b.get("attributes") or {}).get("processingState") == "VALID"
                and not (b.get("attributes") or {}).get("expired")]
        if cand and not bd.get("id"):
            st, d = asc.call("PATCH", f"/v1/appStoreVersions/{vid}/relationships/build",
                             {"data": {"type": "builds", "id": cand[0]["id"]}})
            print("attach_build", cand[0]["id"], st, err(d) if st >= 400 else "ok")
            if st < 400:
                tbuild = cand[0].get("attributes") or {}
    # ---- hard gates ----
    gates = []
    if va.get("appStoreState") not in ("PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED",
                                      "REJECTED", "METADATA_REJECTED"):
        gates.append(f"version state {va.get('appStoreState')}")
    if tbuild.get("processingState") != "VALID" or tbuild.get("expired"):
        gates.append(f"build {tbuild}")
    if len(notes) < 400:
        gates.append(f"review notes len {len(notes)}")
    if len(rows) != 175 or sum(1 for r in rows.values() if r["available"]) != 175:
        gates.append("territories not 175/175")
    chn = rows.get("CHN") or {}
    usa_row = rows.get("USA") or {}
    # CANNOT_SELL+AVAILABLE_FOR_SALE_UNRELEASED_APP on all 175 (incl USA,
    # inspect run 51962195233) = unreleased-app status, not a China block.
    # China gate: CHN available and no China-specific status beyond USA.
    if not chn.get("available") or sorted(chn.get("contentStatuses") or []) != sorted(usa_row.get("contentStatuses") or []):
        gates.append(f"CHN differs from USA chn={chn} usa={usa_row}")
    if len(apple) != 6:
        gates.append(f"apple products {len(apple_ids)} != 6")
    bad_states = {k: v[1] for k, v in apple.items()
                  if v[1] not in ("READY_TO_SUBMIT", "APPROVED")}
    if bad_states:
        gates.append(f"product states {bad_states}")
    if apple_ids != play_ids:
        gates.append(f"apple/play id mismatch {apple_ids ^ play_ids}")
    if rc_apple and rc_apple != apple_ids:
        gates.append(f"rc apple mismatch {rc_apple ^ apple_ids}")
    if rc_play and rc_play != play_ids:
        gates.append(f"rc play mismatch {rc_play ^ play_ids}")
    if not rc_apple and not rc_play:
        gates.append("revenuecat products not found")
    if price_mismatch:
        gates.append(f"price mismatch {price_mismatch}")
    if gates:
        print("GATE_FAIL", gates); return 1
    print("GATES_OK")

    if va.get("releaseType") != "AFTER_APPROVAL":
        st, d = asc.call("PATCH", f"/v1/appStoreVersions/{vid}",
                         {"data": {"type": "appStoreVersions", "id": vid,
                                   "attributes": {"releaseType": "AFTER_APPROVAL"}}})
        print("release_patch", st, err(d) if st >= 400 else "ok")
        if st >= 400:
            return 1

    drafts = [s for s in rsubs if (s.get("attributes") or {}).get("state") == "READY_FOR_REVIEW"]
    if drafts:
        sub_id = drafts[0]["id"]; print("REUSE_DRAFT", sub_id, "drafts", len(drafts))
    else:
        st, d = asc.call("POST", "/v1/reviewSubmissions",
                         {"data": {"type": "reviewSubmissions",
                                   "attributes": {"platform": "IOS"},
                                   "relationships": {"app": {"data": {"type": "apps", "id": APP_ID}}}}})
        print("create_submission", st, err(d) if st >= 400 else "ok")
        if st >= 400:
            return 1
        sub_id = d["data"]["id"]; print("CREATED_SUBMISSION", sub_id)

    for kind, rid, label in items:
        body = {"data": {"type": "reviewSubmissionItems",
                         "relationships": {
                             "reviewSubmission": {"data": {"type": "reviewSubmissions", "id": sub_id}},
                             kind: {"data": {"type": kind + "s", "id": rid}}}}}
        st, d = asc.call("POST", "/v1/reviewSubmissionItems", body)
        print(f"ADD_ITEM {kind} {label} {rid} -> {st}", err(d) if st >= 400 else "ok")

    st, d = asc.call("PATCH", f"/v1/reviewSubmissions/{sub_id}",
                     {"data": {"type": "reviewSubmissions", "id": sub_id,
                               "attributes": {"submitted": True}}})
    print("SUBMIT_PATCH", st, err(d) if st >= 400 else json.dumps((d.get("data") or {}).get("attributes")))
    submit_st = st

    # independent read-back
    time.sleep(5)
    st, d = asc.call("GET", f"/v1/reviewSubmissions/{sub_id}")
    print("READBACK_SUBMISSION", sub_id, (d.get("data") or {}).get("attributes"))
    st, d = asc.call("GET", f"/v1/appStoreVersions/{vid}"
                     "?fields[appStoreVersions]=versionString,appStoreState,releaseType&include=build"
                     "&fields[builds]=version,processingState")
    va2 = (d.get("data") or {}).get("attributes") or {}
    b2 = [x.get("attributes") for x in d.get("included", []) if x.get("type") == "builds"]
    print("READBACK_VERSION", va2, "build", b2)
    st, its, inc = asc.all(f"/v1/reviewSubmissions/{sub_id}/items?limit=50"
                           "&include=appStoreVersion,inAppPurchaseVersion,"
                           "subscriptionVersion,subscriptionGroupVersion")
    print("READBACK_ITEMS count", len(its),
          [(i.get("type"), i.get("id")) for i in inc])
    rows2 = territories(asc)
    ok = (submit_st < 400
          and va2.get("appStoreState") == "WAITING_FOR_REVIEW"
          and va2.get("releaseType") == "AFTER_APPROVAL"
          and len(rows2) == 175
          and sum(1 for r in rows2.values() if r["available"]) == 175)
    print("RESULT", "SUBMITTED WAITING_FOR_REVIEW AFTER_APPROVAL 175/175" if ok
          else "SUBMIT_NOT_CONFIRMED")
    print("statuses", dict(statuses))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
