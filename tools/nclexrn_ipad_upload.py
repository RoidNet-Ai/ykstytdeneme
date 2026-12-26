#!/usr/bin/env python3
"""nclexrn iPad screenshots (2026-12-26 freeze capture) -> Apple only.
Guarded to com.roidnet.nclexrn, en-GB + ar-SA, APP_IPAD_PRO_3GEN_129, 10 each
at 2048x2732. Phone sets are read before/after and must not change.
No submission, no territory/release/pricing change."""
import argparse, hashlib, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from asc_creative_generic import C, say
import requests
from PIL import Image

BUNDLE = "com.roidnet.nclexrn"
ROOT = os.environ.get("ART_ROOT", "art/store/art/ipad-2026-12-26")
SETS = [("en-GB", "en"), ("ar-SA", "ar")]
DTYPE = "APP_IPAD_PRO_3GEN_129"
SIZE = (2048, 2732)

def files_for(lang):
    path = os.path.join(ROOT, lang)
    fs = [os.path.join(path, f) for f in sorted(os.listdir(path))
          if f.endswith(".png") and f[:2].isdigit()]
    assert len(fs) == 10, (path, len(fs))
    for f in fs:
        im = Image.open(f)
        assert im.size == SIZE, (f, im.size)
        print("LOCAL", f, im.size, hashlib.sha256(open(f, "rb").read()).hexdigest()[:16], flush=True)
    return fs

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", action="store_true")
    a = ap.parse_args()
    local = {lang: files_for(lang) for _, lang in SETS}
    c = C()
    apps = c.all("/v1/apps", **{"filter[bundleId]": BUNDLE, "limit": 5})
    assert len(apps) == 1, len(apps)
    app = apps[0]["id"]; say("app", f"{BUNDLE} {app} {apps[0]['attributes'].get('name')}")
    versions = c.all(f"/v1/apps/{app}/appStoreVersions", **{"filter[platform]": "IOS", "limit": 50})
    for v in versions:
        say("version", f"{v['attributes']['versionString']} {v['attributes'].get('appStoreState')} releaseType={v['attributes'].get('releaseType')}")
    ed = [v for v in versions if v["attributes"].get("appStoreState") == "PREPARE_FOR_SUBMISSION"]
    assert ed, "no PREPARE_FOR_SUBMISSION version; refusing"
    v = ed[0]
    locs = {l["attributes"]["locale"]: l["id"] for l in
            c.all(f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations", limit=50)}
    say("locales", ", ".join(sorted(locs)))
    assert "en-GB" in locs and "ar-SA" in locs, locs.keys()
    def sets(loc):
        return {s["attributes"].get("screenshotDisplayType"): s for s in
                c.all(f"/v1/appStoreVersionLocalizations/{locs[loc]}/appScreenshotSets", limit=50)}
    def summary(tag):
        out = {}
        for loc, _ in SETS:
            for dtype, s in sorted(sets(loc).items()):
                shots = c.all(f"/v1/appScreenshotSets/{s['id']}/appScreenshots", limit=50)
                states = [(x["attributes"].get("assetDeliveryState") or {}).get("state") for x in shots]
                out[(loc, dtype)] = (len(shots), tuple(states), tuple(x["attributes"].get("fileName") for x in shots))
                say(tag, f"{loc} {dtype} count={len(shots)} states={states}")
        return out
    before = summary("set-before")
    if a.probe:
        print("RESULT OK probe=True"); return 0
    for locale, lang in SETS:
        fs = local[lang]
        existing = sets(locale).get(DTYPE)
        if existing:
            set_id = existing["id"]
            for sh in c.all(f"/v1/appScreenshotSets/{set_id}/appScreenshots", limit=50):
                c.call("DELETE", f"/v1/appScreenshots/{sh['id']}")
                say("deleted", f"{locale} {DTYPE} {sh['id']}")
        else:
            set_id = c.call("POST", "/v1/appScreenshotSets", {"data": {
                "type": "appScreenshotSets",
                "attributes": {"screenshotDisplayType": DTYPE},
                "relationships": {"appStoreVersionLocalization": {
                    "data": {"type": "appStoreVersionLocalizations", "id": locs[locale]}}}}})["data"]["id"]
            say("set-created", f"{locale} {DTYPE} {set_id}")
        ids = []
        for f in fs:
            data = open(f, "rb").read()
            shot = c.call("POST", "/v1/appScreenshots", {"data": {
                "type": "appScreenshots",
                "attributes": {"fileName": os.path.basename(f), "fileSize": len(data)},
                "relationships": {"appScreenshotSet": {
                    "data": {"type": "appScreenshotSets", "id": set_id}}}}})["data"]
            for op in shot["attributes"].get("uploadOperations") or []:
                h = {x["name"]: x["value"] for x in op.get("requestHeaders") or []}
                r = requests.request(op["method"], op["url"],
                                     data=data[op["offset"]:op["offset"] + op["length"]],
                                     headers=h, timeout=300)
                assert r.status_code < 300, r.text[:300]
            c.call("PATCH", f"/v1/appScreenshots/{shot['id']}", {"data": {
                "type": "appScreenshots", "id": shot["id"],
                "attributes": {"uploaded": True,
                               "sourceFileChecksum": hashlib.md5(data).hexdigest()}}})
            ids.append(shot["id"])
            say("shot", f"{locale} {DTYPE} {os.path.basename(f)} {shot['id']}")
        c.call("PATCH", f"/v1/appScreenshotSets/{set_id}/relationships/appScreenshots",
               {"data": [{"type": "appScreenshots", "id": i} for i in ids]})
        say("ordered", f"{locale} {DTYPE}")
        for _ in range(30):
            shots = c.all(f"/v1/appScreenshotSets/{set_id}/appScreenshots", limit=50)
            states = [(s["attributes"].get("assetDeliveryState") or {}).get("state") for s in shots]
            if len(shots) == 10 and all(s == "COMPLETE" for s in states):
                break
            time.sleep(10)
        shots = c.all(f"/v1/appScreenshotSets/{set_id}/appScreenshots", limit=50)
        states = [(s["attributes"].get("assetDeliveryState") or {}).get("state") for s in shots]
        names = [s["attributes"].get("fileName") for s in shots]
        say("verify", f"{locale} {DTYPE} count={len(shots)} states={states} names={names}")
        assert len(shots) == 10 and all(s == "COMPLETE" for s in states), (locale, states)
        assert names == [os.path.basename(f) for f in fs], (locale, names)
    after = summary("set-after")
    for k, val in before.items():
        if k[1] != DTYPE:
            assert after.get(k) == val, ("phone set changed", k, val, after.get(k))
    print("PHONE_UNCHANGED OK")
    print("RESULT OK probe=False")
    return 0

if __name__ == "__main__":
    sys.exit(main())
