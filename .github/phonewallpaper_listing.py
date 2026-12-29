#!/usr/bin/env python3
"""phonewallpaper listing text revival (guarded, API/CI only).

Modes: inspect | apply_play | apply_apple
Play: keep title/full, change shortDescription EN/AR only, validate,
commit changesNotSentForReview=false (explicit send), fresh-edit read-back.
Refuses if a production draft release exists (would be sent unintentionally).
Apple: keep name/title. Promo text on live + editable version localizations.
Subtitle + keywords on editable version/appInfo; if none and nothing in
review, create next-patch editable version (AFTER_APPROVAL, not submitted,
no build attached). Never withdraws a live/waiting version.
"""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request

MODE = sys.argv[1] if len(sys.argv) > 1 else "inspect"
assert MODE in ("inspect", "apply_play", "apply_apple"), MODE
PKG = "com.roidnet.phonewallpaper"
BUNDLE = "com.roidnet.phonewallpaper"

SUBTITLE = {"en": "Islamic, Hearts & Dark Themes",
            "ar": "إسلامية وقلوب وخلفيات سوداء"}
KEYWORDS = {
    "en": "background,lockscreen,home,flowers,gold,rose,aesthetic,amoled,black,ramadan,arabic,letters,nature,hd",
    "ar": "خلفية,قفل,رمضان,ورد,داكنة,ذهبي,طبيعة,هاتف,جديدة,حروف,بلدان,بنات,شاشة,صور,أنيقة,هادئة,ألوان,مفضلة",
}
PROMO = {
    "en": "New Islamic, hearts, flowers and dark AMOLED wallpapers for your home and lock screen. Save favorites and set a fresh look in seconds.",
    "ar": "خلفيات إسلامية وقلوب وورد وخلفيات داكنة لشاشة القفل والرئيسية. احفظ المفضلة وغيّر شكل هاتفك بسرعة.",
}
PLAY_SHORT = {
    "en": "Islamic, hearts, flowers & dark AMOLED wallpapers for home and lock screen.",
    "ar": "خلفيات إسلامية وقلوب وورد وداكنة لشاشة القفل والرئيسية بجودة عالية.",
}
for k, v in SUBTITLE.items(): assert len(v) <= 30, (k, len(v))
for k, v in KEYWORDS.items(): assert len(v) <= 100, (k, len(v))
for k, v in PROMO.items(): assert len(v) <= 170, (k, len(v))
for k, v in PLAY_SHORT.items(): assert len(v) <= 80, (k, len(v))

def lang_key(locale):
    if locale.startswith("en"): return "en"
    if locale.startswith("ar"): return "ar"
    return None

# ---------------- Google Play ----------------
def play_session():
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession
    info = json.loads(os.environ["PLAY_SA_JSON"])
    creds = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/androidpublisher"])
    return AuthorizedSession(creds)

PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"

def preq(s, method, url, body=None):
    r = s.request(method, url, json=body, timeout=60)
    if r.status_code == 429:
        print("HARD STOP 429 Play"); os._exit(2)
    try: d = r.json() if r.text else {}
    except Exception: d = {"raw": r.text[:400]}
    return r.status_code, d

def play_state(s):
    st, ed = preq(s, "POST", f"{PB}/{PKG}/edits", {})
    print("PLAY edit create", st)
    assert st == 200 and "id" in ed, ed
    eid = ed["id"]
    st, lst = preq(s, "GET", f"{PB}/{PKG}/edits/{eid}/listings")
    print("PLAY listings get", st)
    listings = lst.get("listings") or []
    for it in listings:
        print("PLAY_LISTING", json.dumps({
            "language": it.get("language"), "title": it.get("title"),
            "shortDescription": it.get("shortDescription"),
            "full_len": len(it.get("fullDescription") or ""),
            "video": it.get("video")}, ensure_ascii=False))
    st, tr = preq(s, "GET", f"{PB}/{PKG}/edits/{eid}/tracks")
    print("PLAY tracks get", st)
    tracks = {}
    for t in tr.get("tracks", []):
        tracks[t.get("track")] = [
            {"status": r.get("status"), "name": r.get("name"),
             "versionCodes": r.get("versionCodes") or []}
            for r in t.get("releases", [])]
    print("PLAY_TRACKS", json.dumps(tracks, ensure_ascii=False))
    return eid, listings, tracks

def do_play(apply):
    s = play_session()
    eid, listings, tracks = play_state(s)
    if not apply:
        st, _ = preq(s, "DELETE", f"{PB}/{PKG}/edits/{eid}")
        print("PLAY inspect edit deleted", st)
        return
    prod = tracks.get("production", [])
    drafts = [r for r in prod if r["status"] == "draft"]
    assert not drafts, f"production draft exists, refusing listing commit: {drafts}"
    assert any(r["status"] in ("completed", "inProgress") for r in prod), prod
    targets = {}
    for it in listings:
        k = lang_key(it.get("language") or "")
        if k and k not in targets:
            targets[k] = it
    assert set(targets) == {"en", "ar"}, f"EN/AR listings not both found: {list(targets)}"
    for k, it in targets.items():
        body = {"language": it["language"], "title": it["title"],
                "shortDescription": PLAY_SHORT[k],
                "fullDescription": it.get("fullDescription") or ""}
        if it.get("video"): body["video"] = it["video"]
        st, d = preq(s, "PUT", f"{PB}/{PKG}/edits/{eid}/listings/{it['language']}", body)
        print("PLAY_LISTING_PUT", it["language"], st,
              json.dumps({"title": d.get("title"), "short": d.get("shortDescription")},
                         ensure_ascii=False) if st == 200 else d)
        assert st == 200, d
        assert d.get("title") == it["title"], "title changed!"
    st, d = preq(s, "POST", f"{PB}/{PKG}/edits/{eid}:validate", {})
    print("PLAY validate", st, d if st != 200 else "")
    assert st == 200, d
    st, d = preq(s, "POST",
                 f"{PB}/{PKG}/edits/{eid}:commit?changesNotSentForReview=false", {})
    print("PLAY COMMIT_SEND_FOR_REVIEW", st, d.get("id") if st == 200 else d)
    assert st == 200, d
    # independent read-back, fresh edit
    eid2, listings2, tracks2 = play_state(s)
    got = {}
    for it in listings2:
        k = lang_key(it.get("language") or "")
        if k and k not in got: got[k] = it
    for k in ("en", "ar"):
        assert got[k].get("shortDescription") == PLAY_SHORT[k], (k, got[k])
        assert got[k].get("title") == targets[k]["title"], (k, "title drift")
        print("PLAY_READBACK_OK", got[k]["language"], "|", got[k]["title"], "|",
              got[k]["shortDescription"])
    st, _ = preq(s, "DELETE", f"{PB}/{PKG}/edits/{eid2}")
    print("PLAY readback edit deleted", st)

# ---------------- Apple ASC ----------------
ASC = "https://api.appstoreconnect.apple.com"
EDITABLE = {"PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED",
            "METADATA_REJECTED"}
LIVE = {"READY_FOR_SALE", "READY_FOR_DISTRIBUTION"}
IN_REVIEW = {"WAITING_FOR_REVIEW", "IN_REVIEW", "PENDING_DEVELOPER_RELEASE",
             "PENDING_APPLE_RELEASE", "PROCESSING_FOR_DISTRIBUTION"}

def asc_token():
    import jwt
    now = int(time.time())
    return jwt.encode(
        {"iss": os.environ["ASC_ISSUER_ID"], "iat": now, "exp": now + 900,
         "aud": "appstoreconnect-v1"},
        os.environ["ASC_KEY_P8"].strip(), algorithm="ES256",
        headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})

def areq(method, path, body=None, params=None):
    url = path if path.startswith("http") else ASC + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": "Bearer " + asc_token(),
        "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            raw = resp.read().decode()
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        if e.code == 429:
            print("HARD STOP 429 ASC", raw[:300]); os._exit(2)
        try: d = json.loads(raw)
        except Exception: d = {"raw": raw[:600]}
        return e.code, d

def aget_all(path, params=None):
    out, url, first = [], path, True
    while url:
        st, d = areq("GET", url, params=params if first else None)
        first = False
        assert st == 200, (path, st, d)
        out += d.get("data", [])
        url = (d.get("links") or {}).get("next")
    return out

def apple_state():
    apps = aget_all("/v1/apps", {"filter[bundleId]": BUNDLE, "limit": 5})
    print("ASC_APPS", [(a["id"], a["attributes"].get("name"),
                        a["attributes"].get("bundleId"),
                        a["attributes"].get("primaryLocale")) for a in apps])
    assert len(apps) == 1 and apps[0]["attributes"].get("bundleId") == BUNDLE
    app_id = apps[0]["id"]
    infos = aget_all(f"/v1/apps/{app_id}/appInfos", {"limit": 10})
    info_locs = {}
    for info in infos:
        locs = aget_all(f"/v1/appInfos/{info['id']}/appInfoLocalizations",
                        {"limit": 50})
        info_locs[info["id"]] = locs
        print("ASC_APPINFO", info["id"], info["attributes"].get("state"),
              [(l["attributes"].get("locale"), l["attributes"].get("name"),
                l["attributes"].get("subtitle")) for l in locs])
    versions = aget_all(f"/v1/apps/{app_id}/appStoreVersions",
                        {"limit": 20, "filter[platform]": "IOS"})
    ver_locs = {}
    for v in versions:
        a = v["attributes"]
        locs = aget_all(
            f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations",
            {"limit": 50})
        ver_locs[v["id"]] = locs
        st, b = areq("GET", f"/v1/appStoreVersions/{v['id']}/build")
        build = ((b.get("data") or {}).get("attributes") or {}).get("version")
        print("ASC_VERSION", v["id"], a.get("versionString"),
              a.get("appStoreState"), a.get("releaseType"), "build", build)
        for l in locs:
            la = l["attributes"]
            print("ASC_VER_LOC", a.get("versionString"), la.get("locale"),
                  "| keywords:", la.get("keywords"),
                  "| promo:", la.get("promotionalText"),
                  "| desc_len:", len(la.get("description") or ""))
    return app_id, infos, info_locs, versions, ver_locs

def patch_loc(kind, loc_id, attrs):
    st, d = areq("PATCH", f"/v1/{kind}/{loc_id}",
                 {"data": {"type": kind, "id": loc_id, "attributes": attrs}})
    print("ASC_PATCH", kind, loc_id, sorted(attrs), st,
          "" if st == 200 else json.dumps(d, ensure_ascii=False)[:600])
    assert st == 200, d
    return d["data"]

def do_apple(apply):
    app_id, infos, info_locs, versions, ver_locs = apple_state()
    if not apply:
        return
    def vstate(v): return v["attributes"].get("appStoreState")
    live = [v for v in versions if vstate(v) in LIVE]
    editable = [v for v in versions if vstate(v) in EDITABLE]
    in_review = [v for v in versions if vstate(v) in IN_REVIEW]
    print("ASC_CLASSIFY live", [(v["attributes"]["versionString"], vstate(v)) for v in live],
          "editable", [(v["attributes"]["versionString"], vstate(v)) for v in editable],
          "in_review", [(v["attributes"]["versionString"], vstate(v)) for v in in_review])
    assert live, "no live version found, refusing"
    live_v = live[0]

    # 1) Promotional text on live version (editable without new version)
    for l in ver_locs[live_v["id"]]:
        k = lang_key(l["attributes"].get("locale") or "")
        if k:
            patch_loc("appStoreVersionLocalizations", l["id"],
                      {"promotionalText": PROMO[k]})

    # 2) Editable version for keywords/subtitle; never withdraw anything
    if editable:
        edit_v = editable[0]
        print("ASC_EDITABLE_EXISTING", edit_v["attributes"]["versionString"],
              vstate(edit_v))
    elif in_review:
        print("ASC_BLOCKED subtitle/keywords: version in review, not withdrawing:",
              [(v["attributes"]["versionString"], vstate(v)) for v in in_review])
        edit_v = None
    else:
        cur = live_v["attributes"]["versionString"]
        parts = cur.split(".")
        parts[-1] = str(int(parts[-1]) + 1)
        nxt = ".".join(parts)
        st, d = areq("POST", "/v1/appStoreVersions", {"data": {
            "type": "appStoreVersions",
            "attributes": {"platform": "IOS", "versionString": nxt,
                           "releaseType": "AFTER_APPROVAL"},
            "relationships": {"app": {"data": {"type": "apps", "id": app_id}}}}})
        print("ASC_CREATE_VERSION", nxt, st,
              "" if st in (200, 201) else json.dumps(d, ensure_ascii=False)[:800])
        assert st in (200, 201), d
        edit_v = d["data"]
        print("ASC_EDITABLE_CREATED", nxt, edit_v["id"],
              "PREPARE_FOR_SUBMISSION expected; not submitted, no build")

    if edit_v is not None:
        # refresh localizations of editable version + appInfos
        locs = aget_all(
            f"/v1/appStoreVersions/{edit_v['id']}/appStoreVersionLocalizations",
            {"limit": 50})
        have = {}
        for l in locs:
            k = lang_key(l["attributes"].get("locale") or "")
            if k and k not in have: have[k] = l
        live_locs = {}
        for l in ver_locs[live_v["id"]]:
            k = lang_key(l["attributes"].get("locale") or "")
            if k and k not in live_locs: live_locs[k] = l
        for k in ("en", "ar"):
            if k in have:
                patch_loc("appStoreVersionLocalizations", have[k]["id"],
                          {"keywords": KEYWORDS[k], "promotionalText": PROMO[k]})
            else:
                src = live_locs[k]["attributes"]
                attrs = {"locale": src["locale"], "keywords": KEYWORDS[k],
                         "promotionalText": PROMO[k],
                         "description": src.get("description"),
                         "supportUrl": src.get("supportUrl"),
                         "marketingUrl": src.get("marketingUrl"),
                         "whatsNew": src.get("whatsNew")}
                attrs = {a: b for a, b in attrs.items() if b}
                st, d = areq("POST", "/v1/appStoreVersionLocalizations",
                             {"data": {"type": "appStoreVersionLocalizations",
                                       "attributes": attrs,
                                       "relationships": {"appStoreVersion": {
                                           "data": {"type": "appStoreVersions",
                                                    "id": edit_v["id"]}}}}})
                print("ASC_CREATE_VER_LOC", k, attrs["locale"], st,
                      "" if st in (200, 201) else json.dumps(d, ensure_ascii=False)[:600])
                assert st in (200, 201), d
        # subtitle on editable appInfo
        infos2 = aget_all(f"/v1/apps/{app_id}/appInfos", {"limit": 10})
        edit_infos = [i for i in infos2
                      if i["attributes"].get("state") in EDITABLE]
        print("ASC_APPINFOS_AFTER", [(i["id"], i["attributes"].get("state"))
                                     for i in infos2])
        assert edit_infos, "no editable appInfo for subtitle"
        einfo = edit_infos[0]
        elocs = aget_all(f"/v1/appInfos/{einfo['id']}/appInfoLocalizations",
                         {"limit": 50})
        ehave = {}
        for l in elocs:
            k = lang_key(l["attributes"].get("locale") or "")
            if k and k not in ehave: ehave[k] = l
        # live appInfo localizations as title source (keep title exactly)
        live_info = [i for i in infos
                     if i["attributes"].get("state") in LIVE]
        live_ilocs = {}
        if live_info:
            for l in info_locs[live_info[0]["id"]]:
                k = lang_key(l["attributes"].get("locale") or "")
                if k and k not in live_ilocs: live_ilocs[k] = l
        for k in ("en", "ar"):
            if k in ehave:
                before_name = ehave[k]["attributes"].get("name")
                d = patch_loc("appInfoLocalizations", ehave[k]["id"],
                              {"subtitle": SUBTITLE[k]})
                assert d["attributes"].get("name") == before_name, "name drift"
                print("ASC_SUBTITLE_OK", ehave[k]["attributes"].get("locale"),
                      "| name kept:", before_name, "| subtitle:",
                      d["attributes"].get("subtitle"))
            else:
                src = live_ilocs[k]["attributes"]
                attrs = {"locale": src["locale"], "name": src["name"],
                         "subtitle": SUBTITLE[k],
                         "privacyPolicyUrl": src.get("privacyPolicyUrl")}
                attrs = {a: b for a, b in attrs.items() if b}
                st, d = areq("POST", "/v1/appInfoLocalizations",
                             {"data": {"type": "appInfoLocalizations",
                                       "attributes": attrs,
                                       "relationships": {"appInfo": {
                                           "data": {"type": "appInfos",
                                                    "id": einfo["id"]}}}}})
                print("ASC_CREATE_INFO_LOC", k, attrs["locale"], st,
                      "" if st in (200, 201) else json.dumps(d, ensure_ascii=False)[:600])
                assert st in (200, 201), d

    # 3) Independent read-back
    print("=== ASC READBACK ===")
    app_id2, infos3, info_locs3, versions3, ver_locs3 = apple_state()
    ok = True
    newest_live_id = next((v["id"] for v in versions3
                           if v["attributes"].get("appStoreState") in LIVE), None)
    for v in versions3:
        stt = v["attributes"].get("appStoreState")
        if stt in LIVE and v["id"] != newest_live_id:
            continue  # old replaced versions keep historical promo
        for l in ver_locs3[v["id"]]:
            k = lang_key(l["attributes"].get("locale") or "")
            if not k: continue
            la = l["attributes"]
            if stt in LIVE:
                good = la.get("promotionalText") == PROMO[k]
                print("READBACK_LIVE_PROMO", la.get("locale"), good)
                ok = ok and good
            if stt in EDITABLE:
                good = (la.get("keywords") == KEYWORDS[k]
                        and la.get("promotionalText") == PROMO[k])
                print("READBACK_EDITABLE_KW_PROMO", la.get("locale"), good)
                ok = ok and good
    for info in infos3:
        if info["attributes"].get("state") in EDITABLE:
            for l in info_locs3[info["id"]]:
                k = lang_key(l["attributes"].get("locale") or "")
                if not k: continue
                good = l["attributes"].get("subtitle") == SUBTITLE[k]
                print("READBACK_SUBTITLE", l["attributes"].get("locale"), good,
                      "| name:", l["attributes"].get("name"))
                ok = ok and good
    print("ASC_READBACK_ALL_OK", ok)
    assert ok

if MODE == "inspect":
    do_play(False)
    do_apple(False)
elif MODE == "apply_play":
    do_play(True)
elif MODE == "apply_apple":
    do_apple(True)
print("DONE", MODE)
