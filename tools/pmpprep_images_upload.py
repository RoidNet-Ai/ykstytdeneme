#!/usr/bin/env python3
"""nclexrn approved phone/feature art PR #18 (efbfe4f) -> Apple + Play.
Upload only: no Apple submission; Play commit sends listing changes for review (authorized).
iPad set missing (Omar personal), deliberately not touched."""
import argparse, hashlib, json, os, sys, time, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from asc_creative_generic import C, say
import requests
from PIL import Image

BUNDLE = "com.roidnet.pmpprep"
ROOT = "art/store/art/final-2026-12-26"
APPLE = [
    ("en-US", "en-US", "APP_IPHONE_67", "en-US/apple-iphone", (1290, 2796)),
    ("ar-SA", "ar-SA", "APP_IPHONE_67", "ar-SA/apple-iphone", (1290, 2796)),
    ("es-MX", "es-MX", "APP_IPHONE_67", "es-MX/apple-iphone", (1290, 2796)),
    ("en-US", "en-US", "APP_IPAD_PRO_3GEN_129", "en-US/apple-ipad", (2048, 2732)),
    ("ar-SA", "ar-SA", "APP_IPAD_PRO_3GEN_129", "ar-SA/apple-ipad", (2048, 2732)),
    ("es-MX", "es-MX", "APP_IPAD_PRO_3GEN_129", "es-MX/apple-ipad", (2048, 2732)),
]
PLAY = []
for _loc, _play in (("en-US", "en-US"), ("ar-SA", "ar"), ("es-MX", "es-419")):
    PLAY += [
        (_play, _loc, "phoneScreenshots", f"{_loc}/play-phone", 8, (1080, 1920)),
        (_play, _loc, "sevenInchScreenshots", f"{_loc}/play-7in", 8, (1200, 1920)),
        (_play, _loc, "tenInchScreenshots", f"{_loc}/play-10in", 8, (1600, 2560)),
        (_play, _loc, "featureGraphic", f"{_loc}/play-feature/feature.png", 1, (1024, 500)),
        (_play, _loc, "icon", "../current/play/en/icon.png", 1, (512, 512)),
    ]

def files_for(rel, count, size):
    path = os.path.join(ROOT, rel)
    if os.path.isdir(path):
        fs = [os.path.join(path, f) for f in sorted(os.listdir(path))
              if (f.endswith(".png") or f.endswith(".jpg")) and f[:2].isdigit()]
    else:
        fs = [path]
    assert len(fs) == count, (rel, len(fs), count)
    for f in fs:
        im = Image.open(f)
        assert im.size == size, (f, im.size, size)
        print("LOCAL", f, im.size, hashlib.sha256(open(f, "rb").read()).hexdigest()[:16], flush=True)
    return fs

def apple(probe):
    if not probe:
        for locale, lang, dtype, folder, size in APPLE:
            files_for(folder, 10, size)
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
    assert all(x in locs for x in ("en-US","ar-SA","es-MX")), locs.keys()
    def sets(loc):
        return {s["attributes"].get("screenshotDisplayType"): s for s in
                c.all(f"/v1/appStoreVersionLocalizations/{locs[loc]}/appScreenshotSets", limit=50)}
    for loc in ("en-US", "ar-SA", "es-MX"):
        for dtype, s in sorted(sets(loc).items()):
            shots = c.all(f"/v1/appScreenshotSets/{s['id']}/appScreenshots", limit=50)
            say("set-before", f"{loc} {dtype} count={len(shots)}")
    if probe:
        return
    for locale, lang, dtype, folder, size in APPLE:
        fs = files_for(folder, 10, size)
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
    if not probe:
        for locale, lang, typ, rel, count, size in PLAY:
            local[(locale, typ)] = files_for(rel, count, size)
    st, edit = call("POST", API + "/edits", {})
    print("EDIT", st, flush=True); assert st == 200, edit
    eid = edit["id"]
    st, lst = call("GET", f"{API}/edits/{eid}/listings")
    langs = [i.get("language") for i in lst.get("listings") or []]
    print("LISTING_LANGS", langs, flush=True)
    st, tr = call("GET", f"{API}/edits/{eid}/tracks")
    for t in tr.get("tracks") or []:
        for rel in t.get("releases") or []:
            print("TRACK", t.get("track"), rel.get("status"), rel.get("versionCodes"), rel.get("name"), flush=True)
    st, det = call("GET", f"{API}/edits/{eid}/details")
    print("DETAILS", st, json.dumps(det)[:400], flush=True)
    assert "en-US" in langs, langs
    if not probe:
        folder = {"en-US": "en-US", "ar": "ar", "es-419": "es-ES"}
        for loc, fold in folder.items():
            base = f"art/store/fastlane/metadata/android/{fold}"
            body = {"language": loc,
                    "title": open(base + "/title.txt").read().strip(),
                    "shortDescription": open(base + "/short_description.txt").read().strip(),
                    "fullDescription": open(base + "/full_description.txt").read().strip()}
            st, d = call("PUT", f"{API}/edits/{eid}/listings/{loc}", body)
            print("LISTING_PUT", loc, st, body["title"], d if st != 200 else "", flush=True)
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
                         rawdata=data, ctype="image/png" if f.endswith(".png") else "image/jpeg")
            img = d.get("image") or {}
            print("UPLOAD", locale, typ, os.path.basename(f), st,
                  (img.get("sha256") or "")[:16], d if st != 200 else "", flush=True)
            assert st == 200, d
            assert (img.get("sha256") or "") == hashlib.sha256(data).hexdigest(), f
    st, d = call("POST", f"{API}/edits/{eid}:validate", {})
    print("VALIDATE", st, d if st != 200 else "", flush=True); assert st == 200, d
    st, d = call("POST", f"{API}/edits/{eid}:commit", {})
    print("COMMIT_SEND", st, d if st != 200 else d.get("id"), flush=True)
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
