#!/usr/bin/env python3
"""ibsdiary Apple prep: audit/apply metadata gaps + Omar iPhone
screenshots + header/search placements + product review screenshots.
Guarded to com.roidnet.ibsdiary only; app id resolved by bundle.
NO submission; final set incl. iPad 10/lang, NO certificates.
429 = hard stop (asc_creative_generic C raises; checked here)."""
import hashlib, json, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from asc_creative_generic import C, say, upload as lib_upload, placements
import requests
from PIL import Image

SLUG = os.environ.get("SLUG","")
BUNDLE = "com.roidnet." + SLUG
APP_ID = os.environ.get("APPLE_APP_ID", "")  # resolved by bundle in main
MODE = os.environ.get("MODE", "audit")
ART = os.environ.get("ART_ROOT", "store/screenshots")
TARGET_VERSION = os.environ.get("TARGET_VERSION", "")
EDITABLE = {"PREPARE_FOR_SUBMISSION","DEVELOPER_REJECTED","REJECTED","METADATA_REJECTED","INVALID_BINARY"}
KEYWORDS = {}  # keywords set by prepare
WHATS_NEW = {}
FAIL = []

def call(c, m, path, body=None, ok=(200,201,204)):
    try:
        return c.call(m, path, body, ok=ok)
    except RuntimeError as e:
        if "-> 429" in str(e):
            say("429", "HARD STOP"); sys.exit(3)
        raise

def try_call(c, m, path, body=None):
    try:
        return 200, call(c, m, path, body)
    except RuntimeError as e:
        msg = str(e)
        code = 0
        for cand in (400,403,404,409,422):
            if f"-> {cand}" in msg: code = cand
        return code, {"error": msg[:600]}

def upload_bytes(c, reserve_path, reserve_body, patch_type, data, label):
    created = call(c, "POST", reserve_path, reserve_body)["data"]
    rid = created["id"]
    for op in created["attributes"].get("uploadOperations") or []:
        h = {x["name"]: x["value"] for x in op.get("requestHeaders") or []}
        r = requests.request(op["method"], op["url"],
                             data=data[op["offset"]:op["offset"]+op["length"]],
                             headers=h, timeout=300)
        assert r.status_code < 300, (label, r.status_code, r.text[:300])
    call(c, "PATCH", f"{reserve_path}/{rid}", {"data": {
        "type": patch_type, "id": rid,
        "attributes": {"uploaded": True,
                       "sourceFileChecksum": hashlib.md5(data).hexdigest()}}})
    say("uploaded", f"{label} {rid}")
    return rid

def audit(c, tag):
    st = {}
    app = call(c, "GET", f"/v1/apps/{APP_ID}")["data"]
    a = app["attributes"]
    say(tag, f"app {app['id']} bundle={a.get('bundleId')} name={a.get('name')!r} primaryLocale={a.get('primaryLocale')} contentRights={a.get('contentRightsDeclaration')}")
    assert a.get("bundleId") == BUNDLE
    vers = c.all(f"/v1/apps/{APP_ID}/appStoreVersions", **{"filter[platform]":"IOS","limit":20})
    ver = None
    for v in vers:
        va = v["attributes"]
        say(tag, f"version {va.get('versionString')} {va.get('appStoreState')} releaseType={va.get('releaseType')} copyright={va.get('copyright')!r} id={v['id']}")
        if va.get("appStoreState") in EDITABLE: ver = v
    st["ver"] = ver
    for b in c.all(f"/v1/apps/{APP_ID}/builds", limit=20):
        ba = b["attributes"]
        say(tag, f"build {ba.get('version')} {ba.get('processingState')} uploaded={ba.get('uploadedDate')} expired={ba.get('expired')} id={b['id']}")
    for ai in c.all(f"/v1/apps/{APP_ID}/appInfos", limit=10):
        _, c1 = try_call(c, "GET", f"/v1/appInfos/{ai['id']}/primaryCategory")
        _, c2 = try_call(c, "GET", f"/v1/appInfos/{ai['id']}/secondaryCategory")
        say(tag, f"appInfo {ai['id']} state={ai['attributes'].get('state')} primary={(c1.get('data') or {}).get('id')} secondary={(c2.get('data') or {}).get('id')}")
        _, ard = try_call(c, "GET", f"/v1/appInfos/{ai['id']}/ageRatingDeclaration")
        say(tag, "ageRating " + json.dumps((ard.get("data") or {}).get("attributes"), sort_keys=True))
        for l in c.all(f"/v1/appInfos/{ai['id']}/appInfoLocalizations", limit=50):
            la = l["attributes"]
            say(tag, f"infoLoc {la.get('locale')} name={la.get('name')!r} subtitle={la.get('subtitle')!r} privacy={la.get('privacyPolicyUrl')}")
    locs = {}
    if ver:
        for l in c.all(f"/v1/appStoreVersions/{ver['id']}/appStoreVersionLocalizations", limit=50):
            la = l["attributes"]; locs[la["locale"]] = l
            desc = la.get("description") or ""
            say(tag, f"vloc {la.get('locale')} descLen={len(desc)} terms={'app-terms' in desc} privacy={'app-privacy' in desc} kwLen={len(la.get('keywords') or '')} kw={la.get('keywords')!r} support={la.get('supportUrl')} marketing={la.get('marketingUrl')} promoLen={len(la.get('promotionalText') or '')} whatsNewLen={len(la.get('whatsNew') or '')}")
            for s in c.all(f"/v1/appStoreVersionLocalizations/{l['id']}/appScreenshotSets", limit=50):
                shots = c.all(f"/v1/appScreenshotSets/{s['id']}/appScreenshots", limit=50)
                dims = sorted({f"{(x['attributes'].get('imageAsset') or {}).get('width')}x{(x['attributes'].get('imageAsset') or {}).get('height')}" for x in shots})
                states = sorted({(x['attributes'].get('assetDeliveryState') or {}).get('state') for x in shots})
                names = [x['attributes'].get('fileName') for x in shots]
                say(tag, f"shots {la.get('locale')} {s['attributes'].get('screenshotDisplayType')} count={len(shots)} states={states} dims={dims} names={names}")
            ps = placements(c, l["id"])
            say(tag, f"placements {la.get('locale')} " + (", ".join(p['attributes'].get('placementType','?')+"="+p['id'] for p in ps) or "none"))
        _, rd = try_call(c, "GET", f"/v1/appStoreVersions/{ver['id']}/appStoreReviewDetail")
        rda = (rd.get("data") or {}).get("attributes") or {}
        notes = rda.get("notes") or ""
        say(tag, f"reviewDetail notes_len={len(notes)} email={rda.get('contactEmail')} phone_set={bool(rda.get('contactPhone'))} demoRequired={rda.get('demoAccountRequired')} notes_products={all(p in notes for p in ['pro_monthly','pro_yearly','pro_lifetime','pro_yearly_discount','pro_lifetime_discount'])}")
        _, bd = try_call(c, "GET", f"/v1/appStoreVersions/{ver['id']}/build")
        say(tag, f"attachedBuild {(bd.get('data') or {}).get('id')} {((bd.get('data') or {}).get('attributes') or {}).get('version')}")
    st["locs"] = locs
    code, av = try_call(c, "GET", f"/v1/apps/{APP_ID}/appAvailabilityV2")
    if av.get("data"):
        tas = c.all(f"/v2/appAvailabilities/{av['data']['id']}/territoryAvailabilities", limit=200)
        avail = [t for t in tas if (t.get("attributes") or {}).get("available")]
        say(tag, f"availability total={len(tas)} available={len(avail)} newTerritories={av['data']['attributes'].get('availableInNewTerritories')}")
    else:
        say(tag, f"availability MISSING code={code}")
    # products
    st["subs"] = []; st["iaps"] = []
    for g in c.all(f"/v1/apps/{APP_ID}/subscriptionGroups", limit=50):
        say(tag, f"group {g['id']} {g['attributes'].get('referenceName')}")
        gl = [l['attributes'].get('locale') for l in c.all(f"/v1/subscriptionGroups/{g['id']}/subscriptionGroupLocalizations", limit=50)]
        say(tag, f"groupLocs {gl}")
        for s in c.all(f"/v1/subscriptionGroups/{g['id']}/subscriptions", limit=50):
            sa = s["attributes"]
            loc = [l['attributes'].get('locale') for l in c.all(f"/v1/subscriptions/{s['id']}/subscriptionLocalizations", limit=50)]
            code, rs = try_call(c, "GET", f"/v1/subscriptions/{s['id']}/appStoreReviewScreenshot")
            rsid = (rs.get("data") or {}).get("id")
            say(tag, f"SUB {sa.get('productId')} state={sa.get('state')} period={sa.get('subscriptionPeriod')} locs={loc} reviewShot={rsid} id={s['id']}")
            st["subs"].append(s)
    for i in c.all(f"/v1/apps/{APP_ID}/inAppPurchasesV2", limit=50):
        ia = i["attributes"]
        loc = [l['attributes'].get('locale') for l in c.all(f"/v2/inAppPurchases/{i['id']}/inAppPurchaseLocalizations", limit=50)]
        code, rs = try_call(c, "GET", f"/v2/inAppPurchases/{i['id']}/appStoreReviewScreenshot")
        rsid = (rs.get("data") or {}).get("id")
        say(tag, f"IAP {ia.get('productId')} state={ia.get('state')} type={ia.get('inAppPurchaseType')} locs={loc} reviewShot={rsid} id={i['id']}")
        st["iaps"].append(i)
    return st

def main():
    c = C()
    apps = c.all("/v1/apps", **{"filter[bundleId]": BUNDLE, "limit": 5})
    assert len(apps) == 1, [(x["id"], x["attributes"].get("bundleId")) for x in apps]
    globals()["APP_ID"] = apps[0]["id"]
    say("mode", f"{MODE} art={ART} target_version={TARGET_VERSION}")
    st = audit(c, "AUDIT")
    if MODE != "apply":
        say("result", "audit only"); return 0
    ver = st["ver"]; assert ver, "no editable version"
    va = ver["attributes"]; attrs = {}
    if TARGET_VERSION and va.get("versionString") != TARGET_VERSION: attrs["versionString"] = TARGET_VERSION
    if va.get("releaseType") != "AFTER_APPROVAL": attrs["releaseType"] = "AFTER_APPROVAL"
    if not va.get("copyright"): attrs["copyright"] = "2026 RoidNet"
    if attrs:
        call(c, "PATCH", f"/v1/appStoreVersions/{ver['id']}",
             {"data": {"type": "appStoreVersions", "id": ver["id"], "attributes": attrs}})
        say("patched", f"version {attrs}")
    # keywords / whatsNew gaps
    for locale, l in st["locs"].items():
        la = l["attributes"]; patch = {}
        if locale in KEYWORDS and len(la.get("keywords") or "") < len(KEYWORDS[locale]):
            patch["keywords"] = KEYWORDS[locale]
        # whatsNew is not editable on a first version (409 STATE_ERROR,
        # run 52572383670); only patch keywords here.
        if patch:
            code, d = try_call(c, "PATCH", f"/v1/appStoreVersionLocalizations/{l['id']}",
                {"data": {"type": "appStoreVersionLocalizations", "id": l["id"], "attributes": patch}})
            say("patched", f"vloc {locale} {list(patch)} kwLen={len(patch.get('keywords',''))} code={code}")
            if code not in (0,200,201): FAIL.append(f"vloc {locale} {d}")
    # screenshots iPhone 1320x2868 x10 per locale
    for locale, lang in (("en-US","en"), ("ar-SA","ar")):
        assert locale in st["locs"], f"missing locale {locale}"
        import glob as _g
        files = sorted(_g.glob(f"{ART}/app-store/{lang}/[0-9][0-9].png"))
        say("iphone-files", f"{locale} count={len(files)}")
        if not files:
            FAIL.append(f"screenshots {locale} none in repo"); continue
        if len(files) != 10:
            FAIL.append(f"screenshots {locale} count {len(files)} != 10")
        for f in files:
            im = Image.open(f)
            if im.size != (1320,2868): say("iphone-size", f"{f} {im.size}")
        loc_id = st["locs"][locale]["id"]
        sets = {s["attributes"].get("screenshotDisplayType"): s for s in
                c.all(f"/v1/appStoreVersionLocalizations/{loc_id}/appScreenshotSets", limit=50)}
        dtype = "APP_IPHONE_67"  # 1320x2868 accepted here; APP_IPHONE_69 is not a valid enum (409 run 52572383670)
        if dtype in sets:
            set_id = sets[dtype]["id"]
            for sh in c.all(f"/v1/appScreenshotSets/{set_id}/appScreenshots", limit=50):
                call(c, "DELETE", f"/v1/appScreenshots/{sh['id']}")
                say("deleted", f"{locale} old shot {sh['id']}")
        else:
            code, d = try_call(c, "POST", "/v1/appScreenshotSets", {"data": {
                "type": "appScreenshotSets",
                "attributes": {"screenshotDisplayType": dtype},
                "relationships": {"appStoreVersionLocalization": {
                    "data": {"type": "appStoreVersionLocalizations", "id": loc_id}}}}})
            if code not in (0,200,201):
                say("blocked", f"{locale} create set {dtype} code={code} {d}")
                FAIL.append(f"screenshot set {locale}"); continue
            set_id = d["data"]["id"]; say("set-created", f"{locale} {dtype} {set_id}")
        ids = []
        for f in files:
            data = open(f,"rb").read()
            ids.append(upload_bytes(c, "/v1/appScreenshots", {"data": {
                "type": "appScreenshots",
                "attributes": {"fileName": os.path.basename(f), "fileSize": len(data)},
                "relationships": {"appScreenshotSet": {
                    "data": {"type": "appScreenshotSets", "id": set_id}}}}},
                "appScreenshots", data, f"{locale} {os.path.basename(f)}"))
        try:
            call(c, "PATCH", f"/v1/appScreenshotSets/{set_id}/relationships/appScreenshots",
                 {"data": [{"type": "appScreenshots", "id": i} for i in ids]})
            say("ordered", f"{locale} {dtype}")
        except RuntimeError as e:
            say("order-skip", f"{locale} {e}")
        for _ in range(30):
            shots = c.all(f"/v1/appScreenshotSets/{set_id}/appScreenshots", limit=50)
            states = [(s["attributes"].get("assetDeliveryState") or {}).get("state") for s in shots]
            if len(shots) == len(files) and all(s == "COMPLETE" for s in states): break
            time.sleep(10)
        shots = c.all(f"/v1/appScreenshotSets/{set_id}/appScreenshots", limit=50)
        states = [(s["attributes"].get("assetDeliveryState") or {}).get("state") for s in shots]
        say("verify", f"{locale} {dtype} count={len(shots)} states={states}")
        if not (len(shots) == len(files) and all(s == "COMPLETE" for s in states)):
            FAIL.append(f"screenshots {locale}")
    # iPad screenshots only if complete approved 10/lang present in art
    import glob as _glob
    for locale, lang in (("en-US","en"), ("ar-SA","ar")):
        files = sorted(_glob.glob(f"{ART}/ipad/{lang}/*.png")) or sorted(_glob.glob(f"{ART}/app-store-ipad/{lang}/*.png"))
        if len(files) != 10:
            say("ipad-skip", f"{locale} files={len(files)} (need 10)"); continue
        for f in files:
            im = Image.open(f); assert im.size in ((2064,2752),(2048,2732)), (f, im.size)
        loc_id = st["locs"][locale]["id"]
        sets = {x["attributes"].get("screenshotDisplayType"): x for x in
                c.all(f"/v1/appStoreVersionLocalizations/{loc_id}/appScreenshotSets", limit=50)}
        set_id = None
        for dtype in ("APP_IPAD_PRO_3GEN_129","APP_IPAD_PRO_129"):
            if dtype in sets:
                set_id = sets[dtype]["id"]
                for sh in c.all(f"/v1/appScreenshotSets/{set_id}/appScreenshots", limit=50):
                    call(c, "DELETE", f"/v1/appScreenshots/{sh['id']}")
                break
            code, d = try_call(c, "POST", "/v1/appScreenshotSets", {"data": {
                "type": "appScreenshotSets",
                "attributes": {"screenshotDisplayType": dtype},
                "relationships": {"appStoreVersionLocalization": {
                    "data": {"type": "appStoreVersionLocalizations", "id": loc_id}}}}})
            say("ipad-set", f"{locale} {dtype} code={code}")
            if code in (0,200,201):
                set_id = d["data"]["id"]; break
        if not set_id:
            FAIL.append(f"ipad set {locale}"); continue
        ids = []
        for f in files:
            data = open(f,"rb").read()
            ids.append(upload_bytes(c, "/v1/appScreenshots", {"data": {
                "type": "appScreenshots",
                "attributes": {"fileName": os.path.basename(f), "fileSize": len(data)},
                "relationships": {"appScreenshotSet": {
                    "data": {"type": "appScreenshotSets", "id": set_id}}}}},
                "appScreenshots", data, f"ipad {locale} {os.path.basename(f)}"))
        try:
            call(c, "PATCH", f"/v1/appScreenshotSets/{set_id}/relationships/appScreenshots",
                 {"data": [{"type": "appScreenshots", "id": i} for i in ids]})
        except RuntimeError as e:
            say("ipad-order-skip", f"{locale} {e}")
        for _ in range(30):
            shots = c.all(f"/v1/appScreenshotSets/{set_id}/appScreenshots", limit=50)
            states = [(x["attributes"].get("assetDeliveryState") or {}).get("state") for x in shots]
            if len(shots) == 10 and all(x == "COMPLETE" for x in states): break
            time.sleep(10)
        shots = c.all(f"/v1/appScreenshotSets/{set_id}/appScreenshots", limit=50)
        states = [(x["attributes"].get("assetDeliveryState") or {}).get("state") for x in shots]
        say("ipad-verify", f"{locale} count={len(shots)} states={states}")
        if not (len(shots) == 10 and all(x == "COMPLETE" for x in states)):
            FAIL.append(f"ipad screenshots {locale}")
    # header/search placements (replace)
    lib = call(c, "GET", f"/v1/apps/{APP_ID}/assetLibrary")["data"]["id"]
    say("library", lib)
    for locale, lang in (("en-US","en"), ("ar-SA","ar")):
        loc_id = st["locs"][locale]["id"]
        existing = {p["attributes"].get("placementType"): p for p in placements(c, loc_id)}
        for ptype, candidates, size in (
            ("PRODUCT_PAGE_HEADER_ASSET", [f"{ART}/header/{lang}/header.png", f"{ART}/app-store-header/{lang}/header.png", f"{ART}/app-store/{lang}/header.png"], (3840,1646)),
            ("APP_STORE_SEARCH_RESULTS_ASSET", [f"{ART}/search-ads/{lang}/search.png", f"{ART}/app-store/{lang}/search.png"], (3840,2560))):
            path = next((p for p in candidates if os.path.exists(p)), candidates[0])
            if not os.path.exists(path):
                say("missing", f"{locale} {ptype} {path}"); FAIL.append(f"placement {locale} {ptype} missing"); continue
            im = Image.open(path)
            if im.size != size:
                say("wrong-size", f"{locale} {ptype} {path} {im.size} != {size}"); FAIL.append(f"placement {locale} {ptype} size {im.size}"); continue
            iid, state = lib_upload(c, lib, path)
            if ptype in existing:
                code, d = try_call(c, "DELETE", f"/v1/appAssetLibraryPlacements/{existing[ptype]['id']}")
                say("deleted", f"{locale} {ptype} old placement code={code}")
            code, d = try_call(c, "POST", "/v1/appAssetLibraryPlacements", {"data": {
                "type": "appAssetLibraryPlacements",
                "attributes": {"placementType": ptype},
                "relationships": {
                    "appStoreVersionLocalization": {"data": {"type": "appStoreVersionLocalizations", "id": loc_id}},
                    "image": {"data": {"type": "appAssetLibraryImages", "id": iid}}}}})
            say("placed", f"{locale} {ptype} image={iid} state={state} code={code} placement={(d.get('data') or {}).get('id')}")
            if code not in (0,200,201): FAIL.append(f"placement {locale} {ptype} {d}")
    # product review screenshots (Settings Pro frame, en 10)
    import glob as _gg
    _shots = sorted(_gg.glob(f"{ART}/app-store/en/[0-9][0-9].png"))
    review_img = _shots[-1] if _shots else f"{ART}/app-store/en/10.png"
    data = open(review_img,"rb").read()
    for s in st["subs"]:
        pid = s["attributes"].get("productId")
        code, rs = try_call(c, "GET", f"/v1/subscriptions/{s['id']}/appStoreReviewScreenshot")
        if (rs.get("data") or {}).get("id"):
            say("exists", f"{pid} review screenshot {(rs['data']['id'])}"); continue
        try:
            upload_bytes(c, "/v1/subscriptionAppStoreReviewScreenshots", {"data": {
                "type": "subscriptionAppStoreReviewScreenshots",
                "attributes": {"fileName": "10.png", "fileSize": len(data)},
                "relationships": {"subscription": {"data": {"type": "subscriptions", "id": s["id"]}}}}},
                "subscriptionAppStoreReviewScreenshots", data, f"review {pid}")
        except Exception as e:
            say("blocked", f"review {pid} {e}"); FAIL.append(f"review {pid}")
    for i in st["iaps"]:
        pid = i["attributes"].get("productId")
        code, rs = try_call(c, "GET", f"/v2/inAppPurchases/{i['id']}/appStoreReviewScreenshot")
        if (rs.get("data") or {}).get("id"):
            say("exists", f"{pid} review screenshot {(rs['data']['id'])}"); continue
        try:
            upload_bytes(c, "/v1/inAppPurchaseAppStoreReviewScreenshots", {"data": {
                "type": "inAppPurchaseAppStoreReviewScreenshots",
                "attributes": {"fileName": "10.png", "fileSize": len(data)},
                "relationships": {"inAppPurchaseV2": {"data": {"type": "inAppPurchases", "id": i["id"]}}}}},
                "inAppPurchaseAppStoreReviewScreenshots", data, f"review {pid}")
        except Exception as e:
            say("blocked", f"review {pid} {e}"); FAIL.append(f"review {pid}")
    time.sleep(20)
    audit(c, "AFTER")
    say("result", f"failures={FAIL}")
    return 1 if FAIL else 0

if __name__ == "__main__":
    sys.exit(main())
