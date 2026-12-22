#!/usr/bin/env python3
"""nclexrn approved phone/feature art PR #18 (efbfe4f) -> Apple + Play.
Upload only: no Apple submission; Play commit changesNotSentForReview=true.
iPad set missing (Omar personal), deliberately not touched."""
import argparse, hashlib, json, os, sys, time, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from asc_creative_generic import C, say
import requests
from PIL import Image

BUNDLE = "com.roidnet.nclexrn"
ROOT = "art/store/art/emulator-2026-12-22"
APPLE = [  # locale, art lang, display type, folder, size
    ("en-GB", "en", "APP_IPHONE_67", "apple", (1290, 2796)),
    ("ar-SA", "ar", "APP_IPHONE_67", "apple", (1290, 2796)),
    ("en-GB", "en", "APP_IPHONE_61", "small", (1179, 2556)),
    ("ar-SA", "ar", "APP_IPHONE_61", "small", (1179, 2556)),
]
PLAY = [  # locale, art lang, image type, path, count, size
    ("en-US", "en", "phoneScreenshots", "play/en", 8, (1080, 1920)),
    ("ar", "ar", "phoneScreenshots", "play/ar", 8, (1080, 1920)),
    ("en-US", "en", "sevenInchScreenshots", "play7/en", 8, (1200, 1920)),
    ("ar", "ar", "sevenInchScreenshots", "play7/ar", 8, (1200, 1920)),
    ("en-US", "en", "tenInchScreenshots", "play10/en", 8, (1600, 2560)),
    ("ar", "ar", "tenInchScreenshots", "play10/ar", 8, (1600, 2560)),
    ("en-US", "en", "featureGraphic", "play/en/feature.png", 1, (1024, 500)),
    ("ar", "ar", "featureGraphic", "play/ar/feature.png", 1, (1024, 500)),
    ("en-US", "en", "icon", "play/en/icon-512x512.png", 1, (512, 512)),
    ("ar", "ar", "icon", "play/ar/icon-512x512.png", 1, (512, 512)),
]

def files_for(rel, count, size):
    path = os.path.join(ROOT, rel)
    if os.path.isdir(path):
        fs = [os.path.join(path, f) for f in sorted(os.listdir(path))
              if f.endswith(".png") and f[:2].isdigit()]
    else:
        fs = [path]
    assert len(fs) == count, (rel, len(fs), count)
    for f in fs:
        im = Image.open(f)
        assert im.size == size, (f, im.size, size)
        print("LOCAL", f, im.size, hashlib.sha256(open(f, "rb").read()).hexdigest()[:16], flush=True)
    return fs

def apple(probe):
    for locale, lang, dtype, folder, size in APPLE:
        files_for(f"{folder}/{lang}", 10, size)
    c = C()
    apps = c.all("/v1/apps", **{"filter[bundleId]": BUNDLE, "limit": 5})
    assert len(apps) == 1, len(apps)
    app = apps[0]["id"]; say("app", f"{BUNDLE} {app} {apps[0]['attributes'].get('name')}")
    versions = c.all(f"/v1/apps/{app}/appStoreVersions", **{"filter[platform]": "IOS", "limit": 50})
    for v in versions:
        say("version", f"{v['attributes']['versionString']} {v['attributes'].get('appStoreState')}")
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
    for loc in ("en-GB", "ar-SA"):
        for dtype, s in sorted(sets(loc).items()):
            shots = c.all(f"/v1/appScreenshotSets/{s['id']}/appScreenshots", limit=50)
            say("set-before", f"{loc} {dtype} count={len(shots)}")
    if probe:
        return
    for locale, lang, dtype, folder, size in APPLE:
        fs = files_for(f"{folder}/{lang}", 10, size)
        existing = sets(locale).get(dtype)
        if existing:
            set_id = existing["id"]
            for sh in c.all(f"/v1/appScreenshotSets/{set_id}/appScreenshots", limit=50):
                c.call("DELETE", f"/v1/appScreenshots/{sh['id']}")
                say("deleted", f"{locale} {dtype} {sh['id']}")
        else:
            set_id = c.call("POST", "/v1/appScreenshotSets", {"data": {
                "type": "appScreenshotSets",
                "attributes": {"screenshotDisplayType": dtype},
                "relationships": {"appStoreVersionLocalization": {
                    "data": {"type": "appStoreVersionLocalizations", "id": locs[locale]}}}}})["data"]["id"]
            say("set-created", f"{locale} {dtype} {set_id}")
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
            say("shot", f"{locale} {dtype} {os.path.basename(f)} {shot['id']}")
        # order + wait complete
        try:
            c.call("PATCH", f"/v1/appScreenshotSets/{set_id}/relationships/appScreenshots",
                   {"data": [{"type": "appScreenshots", "id": i} for i in ids]})
            say("ordered", f"{locale} {dtype}")
        except Exception as e:
            say("order-skip", f"{locale} {dtype} {e}")
        for _ in range(30):
            shots = c.all(f"/v1/appScreenshotSets/{set_id}/appScreenshots", limit=50)
            states = [(s["attributes"].get("assetDeliveryState") or {}).get("state") for s in shots]
            if len(shots) == 10 and all(s == "COMPLETE" for s in states):
                break
            time.sleep(10)
        shots = c.all(f"/v1/appScreenshotSets/{set_id}/appScreenshots", limit=50)
        states = [(s["attributes"].get("assetDeliveryState") or {}).get("state") for s in shots]
        names = [s["attributes"].get("fileName") for s in shots]
        say("verify", f"{locale} {dtype} count={len(shots)} states={states} names={names}")
        assert len(shots) == 10 and all(s == "COMPLETE" for s in states), (locale, dtype, states)

def play(probe):
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request as GReq
    raw = os.environ.get("PLAY_SA_JSON") or os.environ.get("PLAY_SA_JSON2") or ""
    assert raw, "Play service account secret empty"
    creds = service_account.Credentials.from_service_account_info(
        json.loads(raw), scopes=["https://www.googleapis.com/auth/androidpublisher"])
    creds.refresh(GReq())
    H = {"Authorization": "Bearer " + creds.token}
    API = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/" + BUNDLE
    UP = "https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/" + BUNDLE
    def call(method, url, body=None, rawdata=None, ctype="application/json"):
        headers = dict(H); headers["Content-Type"] = ctype
        data = rawdata if rawdata is not None else (json.dumps(body).encode() if body is not None else None)
        r = urllib.request.Request(url, method=method, headers=headers, data=data)
        try:
            with urllib.request.urlopen(r, timeout=120) as resp:
                txt = resp.read().decode()
                return resp.status, json.loads(txt or "{}")
        except urllib.error.HTTPError as e:
            return e.code, {"error": e.read().decode("utf-8", "replace")[:800]}
    local = {}
    for locale, lang, typ, rel, count, size in PLAY:
        local[(locale, typ)] = files_for(rel, count, size)
    st, edit = call("POST", API + "/edits", {})
    print("EDIT", st, flush=True); assert st == 200, edit
    eid = edit["id"]
    st, lst = call("GET", f"{API}/edits/{eid}/listings")
    langs = [i.get("language") for i in lst.get("listings") or []]
    print("LISTING_LANGS", langs, flush=True)
    assert "en-US" in langs, langs
    if "ar" not in langs:
        base = "art/fastlane/metadata/android/ar-SA"
        body = {"language": "ar",
                "title": open(base + "/title.txt").read().strip(),
                "shortDescription": open(base + "/short_description.txt").read().strip(),
                "fullDescription": open(base + "/full_description.txt").read().strip()}
        st, d = call("PUT", f"{API}/edits/{eid}/listings/ar", body)
        print("CREATE_AR_LISTING", st, body["title"], d if st != 200 else "", flush=True)
        assert st == 200, d
    for locale, lang, typ, rel, count, size in PLAY:
        st, d = call("GET", f"{API}/edits/{eid}/listings/{locale}/{typ}")
        print("BEFORE", locale, typ, st, "count", len(d.get("images") or []), flush=True)
    if probe:
        st, _ = call("DELETE", f"{API}/edits/{eid}")
        print("PROBE_EDIT_DELETED", st, flush=True)
        return
    for locale, lang, typ, rel, count, size in PLAY:
        st, d = call("DELETE", f"{API}/edits/{eid}/listings/{locale}/{typ}")
        print("DELETE_OLD", locale, typ, st, flush=True)
        for f in local[(locale, typ)]:
            data = open(f, "rb").read()
            st, d = call("POST", f"{UP}/edits/{eid}/listings/{locale}/{typ}",
                         rawdata=data, ctype="image/png")
            img = d.get("image") or {}
            print("UPLOAD", locale, typ, os.path.basename(f), st,
                  (img.get("sha256") or "")[:16], d if st != 200 else "", flush=True)
            assert st == 200, d
            assert (img.get("sha256") or "") == hashlib.sha256(data).hexdigest(), f
    st, d = call("POST", f"{API}/edits/{eid}:validate", {})
    print("VALIDATE", st, d if st != 200 else "", flush=True); assert st == 200, d
    st, d = call("POST", f"{API}/edits/{eid}:commit?changesNotSentForReview=true", {})
    print("COMMIT_NOT_SENT", st, d if st != 200 else d.get("id"), flush=True)
    if st != 200 and "sent for review automatically" in str(d):
        # Upload-only order: committing would send for review, so discard edit.
        st2, _ = call("DELETE", f"{API}/edits/{eid}")
        print("PLAY_COMMIT_BLOCKED_AUTO_SEND edit_deleted", st2, flush=True)
        print("PLAY_RESULT NOT_COMMITTED_AUTO_SEND", flush=True)
        return
    assert st == 200, d
    st, edit2 = call("POST", API + "/edits", {}); assert st == 200, edit2
    eid2 = edit2["id"]; ok = True
    for locale, lang, typ, rel, count, size in PLAY:
        st, d = call("GET", f"{API}/edits/{eid2}/listings/{locale}/{typ}")
        imgs = d.get("images") or []
        want = [hashlib.sha256(open(f, "rb").read()).hexdigest() for f in local[(locale, typ)]]
        got = [i.get("sha256") for i in imgs]
        match = got == want
        print("READBACK", locale, typ, st, "count", len(imgs), "sha_match", match, flush=True)
        ok = ok and match
    st, _ = call("DELETE", f"{API}/edits/{eid2}")
    print("READBACK_EDIT_DELETED", st, flush=True)
    print("PLAY_RESULT", "OK" if ok else "MISMATCH", flush=True)
    assert ok

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--only", choices=["apple", "play", "both"], default="both")
    a = ap.parse_args()
    if a.only in ("apple", "both"):
        apple(a.probe)
    if a.only in ("play", "both"):
        play(a.probe)
    print("RESULT OK probe=" + str(a.probe), flush=True)
    return 0

if __name__ == "__main__":
    sys.exit(main())
