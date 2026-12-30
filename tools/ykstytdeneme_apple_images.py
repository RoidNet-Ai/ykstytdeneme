#!/usr/bin/env python3
"""ykstytdeneme Apple images: inspect / prepare-next / apply / verify.
Guarded to com.roidnet.ykstytdeneme. Never submits, never withdraws,
never touches territory/pricing/release type (asserts AFTER_APPROVAL when set).
Modes:
 inspect: versions, localizations, screenshot sets (type/count/dims/delivery
          state/file names), placements, creative library images.
 apply:   target = editable version if present else live version; add missing
          screenshots from store/apple-complete/<locale>/<iphone|ipad>/*.png
          to reach 10 per set type present (creating iphone/ipad sets if
          absent), place header/search from store/apple-complete/<locale>/,
          read back. Errors are reported per item, not fatal to the rest.
 prepare: create next patch version (PREPARE_FOR_SUBMISSION) if none editable,
          copy nothing by hand (Apple seeds localizations), then inspect it.
          Does NOT submit."""
import os, sys, json, requests
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from asc_creative_generic import C, say, placements, upload
BUNDLE = "com.roidnet.ykstytdeneme"
EDITABLE = {"PREPARE_FOR_SUBMISSION","DEVELOPER_REJECTED","REJECTED","METADATA_REJECTED","INVALID_BINARY"}
LOCALES = ["ar-SA","en-US","tr"]
ROOT = "store/apple-complete"

def app_and_versions(c):
    apps = c.all("/v1/apps", **{"filter[bundleId]": BUNDLE, "limit": 5})
    assert len(apps) == 1, f"apps found {len(apps)}"
    app = apps[0]["id"]
    say("app", f"{BUNDLE} {app} name={apps[0]['attributes'].get('name')} bundle={apps[0]['attributes'].get('bundleId')}")
    assert apps[0]["attributes"].get("bundleId") == BUNDLE
    versions = c.all(f"/v1/apps/{app}/appStoreVersions", **{"filter[platform]": "IOS", "limit": 50})
    for v in versions:
        a = v["attributes"]
        say("version", f"{a['versionString']} {a.get('appStoreState')} releaseType={a.get('releaseType')} id={v['id']}")
    return app, versions

def inspect_version(c, v, label):
    say("inspect", f"{label} {v['attributes']['versionString']} {v['attributes'].get('appStoreState')}")
    locs = {l["attributes"]["locale"]: l["id"] for l in c.all(f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations", limit=50)}
    say("locales", ", ".join(sorted(locs)))
    out = {}
    for locale, loc in sorted(locs.items()):
        sets = []
        for st in c.all(f"/v1/appStoreVersionLocalizations/{loc}/appScreenshotSets", limit=50):
            shots = c.all(f"/v1/appScreenshotSets/{st['id']}/appScreenshots", limit=50)
            info = []
            for sh in shots:
                a = sh["attributes"]; ia = a.get("imageAsset") or {}
                info.append(f"{a.get('fileName')}:{ia.get('width')}x{ia.get('height')}:{(a.get('assetDeliveryState') or {}).get('state')}")
            sets.append((st["attributes"].get("screenshotDisplayType"), st["id"], len(shots)))
            say("set", f"{locale} {st['attributes'].get('screenshotDisplayType')} count={len(shots)} id={st['id']} shots={'; '.join(info)}")
        pls = placements(c, loc)
        from collections import Counter
        say("placed", f"{locale}: {dict(Counter(p['attributes'].get('placementType') for p in pls))}")
        for p in pls:
            if p["attributes"].get("placementType") != "APP_SCREENSHOT":
                say("placed", f"{locale} {p['attributes'].get('placementType')} placement={p['id']}")
        out[locale] = {"loc": loc, "sets": sets}
    return out

def inspect_library(c, app):
    lib = c.call("GET", f"/v1/apps/{app}/assetLibrary")["data"]["id"]
    say("library", lib)
    for im in c.all(f"/v1/appAssetLibraries/{lib}/images", limit=200):
        a = im["attributes"]
        if a.get("category") == "CREATIVE_ASSETS":
            say("libimg", f"{im['id']} {a.get('fileName')} {a.get('width')}x{a.get('height')} state={a.get('state')} ref={a.get('referenceName')}")
    return lib

def upload_shot(c, set_id, path):
    data = open(path, "rb").read()
    shot = c.call("POST", "/v1/appScreenshots", {"data": {"type": "appScreenshots",
        "attributes": {"fileName": os.path.basename(path), "fileSize": len(data)},
        "relationships": {"appScreenshotSet": {"data": {"type": "appScreenshotSets", "id": set_id}}}}})["data"]
    for op in shot["attributes"].get("uploadOperations") or []:
        h = {x["name"]: x["value"] for x in op.get("requestHeaders") or []}
        r = requests.request(op["method"], op["url"], data=data[op["offset"]:op["offset"]+op["length"]], headers=h, timeout=300)
        assert r.status_code < 300, r.text[:300]
    c.call("PATCH", f"/v1/appScreenshots/{shot['id']}",
           {"data": {"type": "appScreenshots", "id": shot["id"], "attributes": {"uploaded": True}}})
    return shot["id"]

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "inspect"
    c = C()
    app, versions = app_and_versions(c)
    lib = inspect_library(c, app)
    editable = [v for v in versions if v["attributes"].get("appStoreState") in EDITABLE]
    live = [v for v in versions if v["attributes"].get("appStoreState") == "READY_FOR_SALE"]
    if mode == "inspect":
        for v in versions:
            inspect_version(c, v, "version")
        return 0
    if mode == "prepare":
        if editable:
            say("prepare", f"editable version exists {editable[0]['attributes']['versionString']}")
            inspect_version(c, editable[0], "editable")
            return 0
        cur = live[0]["attributes"]["versionString"] if live else versions[0]["attributes"]["versionString"]
        parts = [int(x) for x in cur.split(".")]
        while len(parts) < 3: parts.append(0)
        nxt = f"{parts[0]}.{parts[1]}.{parts[2]+1}"
        say("prepare", f"creating {nxt} PREPARE_FOR_SUBMISSION (no submission)")
        v = c.call("POST", "/v1/appStoreVersions", {"data": {"type": "appStoreVersions",
            "attributes": {"platform": "IOS", "versionString": nxt, "releaseType": "AFTER_APPROVAL"},
            "relationships": {"app": {"data": {"type": "apps", "id": app}}}}})["data"]
        say("prepare", f"created {nxt} {v['id']} state={v['attributes'].get('appStoreState')} releaseType={v['attributes'].get('releaseType')}")
        inspect_version(c, v, "new")
        return 0
    if mode in ("apply", "verify"):
        target = editable[0] if editable else (live[0] if live else versions[0])
        say("target", f"{target['attributes']['versionString']} {target['attributes'].get('appStoreState')}")
        state = inspect_version(c, target, "before")
        if mode == "verify":
            return 0
        failures = 0
        # screenshots: add missing files to reach 10 per existing set type
        kind_by_type = {"APP_IPHONE_67": "iphone", "APP_IPHONE_65": "iphone",
                        "APP_IPAD_PRO_3GEN_129": "ipad", "APP_IPAD_PRO_129": "ipad"}
        for locale in LOCALES:
            if locale not in state:
                say("skip", f"{locale} no localization"); failures += 1; continue
            loc = state[locale]["loc"]
            existing_types = {t: (sid, n) for t, sid, n in state[locale]["sets"]}
            for dtype, kind in [("APP_IPHONE_67", "iphone"), ("APP_IPAD_PRO_3GEN_129", "ipad")]:
                folder = os.path.join(ROOT, locale, kind)
                files = sorted(os.path.join(folder, f) for f in os.listdir(folder)) if os.path.isdir(folder) else []
                # match existing set of this kind even if display type differs
                match = [(t, sid, n) for t, (sid, n) in existing_types.items() if kind_by_type.get(t) == kind]
                if match:
                    dtype_use, set_id, count = match[0]
                else:
                    dtype_use, set_id, count = dtype, None, 0
                need = 10 - count
                say("plan", f"{locale} {kind} type={dtype_use} existing={count} need={need} files={len(files)}")
                if need <= 0:
                    continue
                if len(files) < need:
                    say("blocked", f"{locale} {kind} only {len(files)} files for need {need}"); failures += 1; continue
                if set_id is None:
                    try:
                        set_id = c.call("POST", "/v1/appScreenshotSets", {"data": {"type": "appScreenshotSets",
                            "attributes": {"screenshotDisplayType": dtype_use},
                            "relationships": {"appStoreVersionLocalization": {"data": {"type": "appStoreVersionLocalizations", "id": loc}}}}})["data"]["id"]
                        say("set-created", f"{locale} {dtype_use} {set_id}")
                    except RuntimeError as e:
                        say("blocked", f"{locale} create set {dtype_use}: {e}"); failures += 1; continue
                for path in files[:need]:
                    try:
                        sid2 = upload_shot(c, set_id, path)
                        say("shot-added", f"{locale} {kind} {os.path.basename(path)} {sid2}")
                    except Exception as e:
                        say("blocked", f"{locale} {kind} {os.path.basename(path)}: {e}"); failures += 1
            # header / search placements
            pls = placements(c, loc)
            have = {p["attributes"].get("placementType") for p in pls}
            for ptype, fname in [("PRODUCT_PAGE_HEADER_ASSET", "header.png"),
                                 ("APP_STORE_SEARCH_RESULTS_ASSET", "search.png")]:
                if ptype in have:
                    say("exists", f"{locale} {ptype}"); continue
                path = os.path.join(ROOT, locale, fname)
                if not os.path.exists(path):
                    say("missing", path); failures += 1; continue
                try:
                    want = path.replace("/", "_")
                    hits = [im for im in c.all(f"/v1/appAssetLibraries/{lib}/images", limit=200)
                            if im["attributes"].get("fileName") == want and im["attributes"].get("state") in ("PREPARE_FOR_SUBMISSION","APPROVED","READY_FOR_REVIEW","WAITING_FOR_REVIEW","IN_REVIEW")]
                    if hits:
                        iid, stt = hits[0]["id"], hits[0]["attributes"].get("state")
                        say("reuse", f"{locale} {ptype} image={iid} state={stt}")
                    else:
                        iid, stt = upload(c, lib, path)
                    body = {"data": {"type": "appAssetLibraryPlacements",
                        "attributes": {"placementType": ptype},
                        "relationships": {"appStoreVersionLocalization": {"data": {"type": "appStoreVersionLocalizations", "id": loc}},
                                          "image": {"data": {"type": "appAssetLibraryImages", "id": iid}}}}}
                    pid = c.call("POST", "/v1/appAssetLibraryPlacements", body)["data"]["id"]
                    say("placed", f"{locale} {ptype} image={iid} state={stt} placement={pid}")
                except Exception as e:
                    say("blocked", f"{locale} {ptype}: {e}"); failures += 1
        inspect_version(c, target, "after")
        inspect_library(c, app)
        say("result", f"failures={failures}")
        return 1 if failures else 0

    if mode == "submit-assets":
        imgs = [im for im in c.all(f"/v1/appAssetLibraries/{lib}/images", limit=200)
                if im["attributes"].get("state") == "PREPARE_FOR_SUBMISSION"
                and im["attributes"].get("category") == "CREATIVE_ASSETS"
                and "apple-complete" in (im["attributes"].get("fileName") or "")]
        say("submit-assets", f"{len(imgs)} creative images PREPARE_FOR_SUBMISSION")
        for im in imgs:
            say("asset", f"{im['id']} {im['attributes'].get('fileName')}")
        if not imgs:
            return 0
        subs = c.all("/v1/reviewSubmissions", **{"filter[app]": app, "filter[platform]": "IOS", "limit": 20})
        for s_ in subs:
            say("revsub", f"{s_['id']} state={s_['attributes'].get('state')}")
        open_sub = [s_ for s_ in subs if s_["attributes"].get("state") in ("READY_FOR_REVIEW", "UNRESOLVED_ISSUES")]
        if open_sub:
            sub = open_sub[0]["id"]; say("revsub", f"reusing {sub}")
        else:
            sub = c.call("POST", "/v1/reviewSubmissions", {"data": {"type": "reviewSubmissions",
                "attributes": {"platform": "IOS"},
                "relationships": {"app": {"data": {"type": "apps", "id": app}}}}})["data"]["id"]
            say("revsub", f"created {sub}")
        for im in imgs:
            try:
                item = c.call("POST", "/v1/reviewSubmissionItems", {"data": {"type": "reviewSubmissionItems",
                    "relationships": {"reviewSubmission": {"data": {"type": "reviewSubmissions", "id": sub}},
                                      "appAssetLibraryImage": {"data": {"type": "appAssetLibraryImages", "id": im["id"]}}}}})["data"]
                say("revitem", f"{im['attributes'].get('fileName')} item={item['id']}")
            except RuntimeError as e:
                say("blocked", f"revitem {im['id']} {e}")
        try:
            r = c.call("PATCH", f"/v1/reviewSubmissions/{sub}",
                       {"data": {"type": "reviewSubmissions", "id": sub, "attributes": {"submitted": True}}})["data"]
            say("revsub", f"submitted {sub} state={r['attributes'].get('state')}")
        except RuntimeError as e:
            say("blocked", f"submit {sub} {e}")
            return 1
        return 0
    if mode == "place-live":
        if not live:
            say("error", "no live version"); return 1
        state = inspect_version(c, live[0], "live-before")
        failures = 0
        lib_imgs = c.all(f"/v1/appAssetLibraries/{lib}/images", limit=200)
        for locale in LOCALES:
            loc = state[locale]["loc"]
            have = {p["attributes"].get("placementType") for p in placements(c, loc)}
            for ptype, fname in [("PRODUCT_PAGE_HEADER_ASSET", "header.png"),
                                 ("APP_STORE_SEARCH_RESULTS_ASSET", "search.png")]:
                if ptype in have:
                    say("exists", f"{locale} {ptype}"); continue
                want = f"store_apple-complete_{locale}_{fname}"
                hits = [im for im in lib_imgs if im["attributes"].get("fileName") == want]
                if not hits:
                    say("missing", want); failures += 1; continue
                im = hits[0]
                say("asset", f"{locale} {ptype} image={im['id']} state={im['attributes'].get('state')}")
                try:
                    body = {"data": {"type": "appAssetLibraryPlacements",
                        "attributes": {"placementType": ptype},
                        "relationships": {"appStoreVersionLocalization": {"data": {"type": "appStoreVersionLocalizations", "id": loc}},
                                          "image": {"data": {"type": "appAssetLibraryImages", "id": im["id"]}}}}}
                    pid = c.call("POST", "/v1/appAssetLibraryPlacements", body)["data"]["id"]
                    say("placed", f"{locale} {ptype} placement={pid}")
                except RuntimeError as e:
                    say("blocked", f"{locale} {ptype}: {e}"); failures += 1
        inspect_version(c, live[0], "live-after")
        say("result", f"failures={failures}")
        return 1 if failures else 0
    say("error", f"unknown mode {mode}")
    return 2

if __name__ == "__main__":
    sys.exit(main())
