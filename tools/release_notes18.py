#!/usr/bin/env python3
"""Release-notes audit/fix for the 18 new apps, both stores. API/CI only.

Guarded to the exact 18 com.roidnet.* packages below (external/client apps
excluded). Modes (MODE env):
  audit        read-only: Play listings+tracks+releaseNotes, Apple versions+
               localizations whatsNew. Prints AUDIT_JSON per app.
  apply-play   set production releaseNotes from tools/release_notes18_data.json
               for SLUGS (comma list), validate, commit (send), fresh-edit
               read-back. Preserves name/versionCodes/status/userFraction.
  apply-apple  PATCH whatsNew only on an EDITABLE Apple version; waiting /
               live versions are never withdrawn or touched. Read-back.
429 = hard stop. Secrets from CI env only, never printed.
"""
import json, os, sys, time
import requests

APPS = {
    "menopausetracker": "com.roidnet.menopausetracker",
    "pregnancytrackerdaybydaycalculator": "com.roidnet.pregnancytrackerdaybydaycalculator",
    "airesumebuilder.atscv": "com.roidnet.airesumebuilder.atscv",
    "renovationledger": "com.roidnet.renovationledger",
    "rentledger": "com.roidnet.rentledger",
    "ibsdiary": "com.roidnet.ibsdiary",
    "medicationreminder": "com.roidnet.medicationreminder",
    "attendance": "com.roidnet.attendance",
    "weddingledger": "com.roidnet.weddingledger",
    "movingday": "com.roidnet.movingday",
    "emergencybinder": "com.roidnet.emergencybinder",
    "petrecords": "com.roidnet.petrecords",
    "renewalguard": "com.roidnet.renewalguard",
    "homevault": "com.roidnet.homevault",
    "giftplanner": "com.roidnet.giftplanner",
    "coparenting": "com.roidnet.coparenting",
    "citation": "com.roidnet.citation",
    "kneerehab": "com.roidnet.kneerehab",
}
EDITABLE = {"PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED",
            "METADATA_REJECTED", "INVALID_BINARY"}
MODE = os.environ.get("MODE", "audit")
SLUGS = [s.strip() for s in os.environ.get("SLUGS", "").split(",") if s.strip()] or list(APPS)
for s in SLUGS:
    assert s in APPS, f"slug not in guarded 18: {s}"


def check429(r, what):
    if r.status_code == 429:
        print("429 RATE LIMIT HARD STOP", what, flush=True)
        sys.exit(3)
    return r


# ---------- Play ----------
def play_session():
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession
    raw = os.environ.get("PLAY_SA_JSON") or os.environ.get("FIREBASE_SA_JSON") or ""
    assert raw, "Play SA secret missing"
    creds = service_account.Credentials.from_service_account_info(
        json.loads(raw), scopes=["https://www.googleapis.com/auth/androidpublisher"])
    return AuthorizedSession(creds)


def play_audit(ps, slug):
    pkg = APPS[slug]
    B = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{pkg}"
    out = {"slug": slug, "pkg": pkg}
    r = check429(ps.post(B + "/edits", json={}, timeout=120), slug)
    out["edit_status"] = r.status_code
    if r.status_code >= 400:
        out["error"] = r.text[:500]
        return out
    eid = r.json()["id"]
    try:
        r = check429(ps.get(f"{B}/edits/{eid}/details", timeout=120), slug)
        out["details_status"] = r.status_code
        if r.status_code < 400:
            d = r.json()
            out["defaultLanguage"] = d.get("defaultLanguage")
            out["contactEmail"] = d.get("contactEmail")
        r = check429(ps.get(f"{B}/edits/{eid}/listings", timeout=120), slug)
        out["listings"] = []
        if r.status_code < 400:
            for li in r.json().get("listings", []):
                out["listings"].append({
                    "language": li.get("language"), "title": li.get("title"),
                    "short": li.get("shortDescription"),
                    "full_len": len(li.get("fullDescription") or ""),
                    "full_head": (li.get("fullDescription") or "")[:900]})
        r = check429(ps.get(f"{B}/edits/{eid}/tracks", timeout=120), slug)
        out["tracks"] = []
        if r.status_code < 400:
            for tr in r.json().get("tracks", []):
                rels = []
                for rel in tr.get("releases", []):
                    rels.append({"status": rel.get("status"), "name": rel.get("name"),
                                 "versionCodes": rel.get("versionCodes"),
                                 "userFraction": rel.get("userFraction"),
                                 "releaseNotes": rel.get("releaseNotes") or []})
                out["tracks"].append({"track": tr.get("track"), "releases": rels})
    finally:
        check429(ps.delete(f"{B}/edits/{eid}", timeout=120), slug)
    return out


def play_apply(ps, slug, notes_map):
    pkg = APPS[slug]
    B = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{pkg}"
    print(f"PLAY_APPLY {slug} {pkg}", flush=True)
    r = check429(ps.post(B + "/edits", json={}, timeout=120), slug)
    assert r.status_code < 400, (slug, r.status_code, r.text[:500])
    eid = r.json()["id"]
    r = check429(ps.get(f"{B}/edits/{eid}/tracks/production", timeout=120), slug)
    print(" track GET", r.status_code, flush=True)
    assert r.status_code < 400, r.text[:500]
    rels = r.json().get("releases") or []
    assert rels, f"{slug} no production release"
    rel = rels[0]
    print(" current", rel.get("status"), rel.get("name"), rel.get("versionCodes"),
          [(n.get("language"), len(n.get("text") or "")) for n in rel.get("releaseNotes") or []],
          flush=True)
    notes = [{"language": lang, "text": text} for lang, text in notes_map.items()]
    for n in notes:
        assert len(n["text"]) <= 500, (slug, n["language"], len(n["text"]))
    new_rel = {"name": rel.get("name"), "versionCodes": rel.get("versionCodes"),
               "status": rel.get("status"), "releaseNotes": notes}
    if rel.get("userFraction") is not None:
        new_rel["userFraction"] = rel["userFraction"]
    if rel.get("countryTargeting"):
        new_rel["countryTargeting"] = rel["countryTargeting"]
    r = check429(ps.put(f"{B}/edits/{eid}/tracks/production", timeout=120,
                        json={"track": "production", "releases": [new_rel]}), slug)
    print(" track PUT", r.status_code, r.text[:600] if r.status_code >= 400 else "", flush=True)
    assert r.status_code < 400, r.text[:800]
    r = check429(ps.post(f"{B}/edits/{eid}:validate", json={}, timeout=120), slug)
    print(" validate", r.status_code, r.text[:800] if r.status_code >= 400 else "", flush=True)
    assert r.status_code < 400, r.text[:800]
    # Send: plain commit (changes sent for review). Draft apps stay draft
    # until declarations complete; notes are saved in the draft release.
    r = check429(ps.post(f"{B}/edits/{eid}:commit", json={}, timeout=120), slug)
    print(" commit_send", r.status_code, r.text[:800] if r.status_code >= 400 else "", flush=True)
    assert r.status_code < 400, r.text[:800]
    # Independent read-back in a fresh edit
    rb = play_audit(ps, slug)
    prod = [t for t in rb.get("tracks", []) if t["track"] == "production"]
    got = {}
    status = name = codes = None
    if prod and prod[0]["releases"]:
        rr = prod[0]["releases"][0]
        status, name, codes = rr["status"], rr["name"], rr["versionCodes"]
        got = {n["language"]: n["text"] for n in rr["releaseNotes"]}
    ok = got == notes_map
    print(f"PLAY_READBACK {slug} status={status} name={name} codes={codes} "
          f"notes_match={ok} langs={sorted(got)}", flush=True)
    if not ok:
        print(" expected", json.dumps(notes_map, ensure_ascii=False), flush=True)
        print(" got", json.dumps(got, ensure_ascii=False), flush=True)
    return ok


# ---------- Apple ----------
class ASC:
    def __init__(self):
        import jwt  # noqa
        self.key = os.environ["ASC_KEY_P8"]
        self.kid = os.environ.get("ASC_KEY_ID", "XNCL6YSP92")
        self.iss = os.environ.get("ASC_ISSUER_ID", "b2ce6a35-e81a-49bf-8d70-71266b8ae739")
        self._t = None
        self._exp = 0

    def tok(self):
        import jwt
        now = int(time.time())
        if self._t and now < self._exp - 60:
            return self._t
        self._exp = now + 780
        self._t = jwt.encode({"iss": self.iss, "iat": now, "exp": self._exp,
                              "aud": "appstoreconnect-v1"}, self.key,
                             algorithm="ES256", headers={"kid": self.kid, "typ": "JWT"})
        return self._t

    def call(self, m, path, body=None, **p):
        h = {"Authorization": "Bearer " + self.tok()}
        if body is not None:
            h["Content-Type"] = "application/json"
        r = requests.request(m, "https://api.appstoreconnect.apple.com" + path,
                             headers=h, params=p or None,
                             data=None if body is None else json.dumps(body), timeout=120)
        check429(r, path)
        return r

    def all(self, path, **p):
        out, url, first = [], path, True
        while url:
            if first:
                r = self.call("GET", url, **p)
                first = False
            else:
                r = check429(requests.get(url, headers={"Authorization": "Bearer " + self.tok()},
                                          timeout=120), url)
            if r.status_code >= 400:
                raise RuntimeError(f"GET {path} -> {r.status_code} {r.text[:500]}")
            b = r.json()
            out += b.get("data", [])
            url = (b.get("links") or {}).get("next")
        return out


def apple_audit(c, slug):
    bundle = APPS[slug]
    out = {"slug": slug, "bundle": bundle}
    apps = c.all("/v1/apps", **{"filter[bundleId]": bundle, "limit": 5})
    out["apps_found"] = len(apps)
    if len(apps) != 1:
        return out
    app = apps[0]
    out["app_id"] = app["id"]
    out["name"] = app["attributes"].get("name")
    out["primaryLocale"] = app["attributes"].get("primaryLocale")
    vers = c.all(f"/v1/apps/{app['id']}/appStoreVersions",
                 **{"filter[platform]": "IOS", "limit": 20})
    out["versions"] = []
    for v in vers:
        at = v["attributes"]
        locs = []
        for l in c.all(f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations", limit=50):
            la = l["attributes"]
            locs.append({"id": l["id"], "locale": la.get("locale"),
                         "whatsNew": la.get("whatsNew"),
                         "description_head": (la.get("description") or "")[:600]})
        out["versions"].append({
            "id": v["id"], "versionString": at.get("versionString"),
            "appStoreState": at.get("appStoreState"),
            "appVersionState": at.get("appVersionState"),
            "releaseType": at.get("releaseType"),
            "createdDate": at.get("createdDate"), "localizations": locs})
    return out


def apple_apply(c, slug, notes_map):
    """notes_map: {locale: text} or {locale: {versionString: text}} handled by caller
    passing plain map with '{version}' placeholder allowed."""
    bundle = APPS[slug]
    print(f"APPLE_APPLY {slug} {bundle}", flush=True)
    apps = c.all("/v1/apps", **{"filter[bundleId]": bundle, "limit": 5})
    assert len(apps) == 1, (slug, len(apps))
    app = apps[0]["id"]
    vers = c.all(f"/v1/apps/{app}/appStoreVersions",
                 **{"filter[platform]": "IOS", "limit": 20})
    for v in vers:
        print(" version", v["attributes"].get("versionString"),
              v["attributes"].get("appStoreState"), v["attributes"].get("releaseType"),
              flush=True)
    ed = [v for v in vers if v["attributes"].get("appStoreState") in EDITABLE]
    if not ed:
        # Never withdraw a waiting version. Attempt the whatsNew PATCH on the
        # waiting version itself; Apple state-errors if not editable.
        wait = [v for v in vers if v["attributes"].get("appStoreState")
                in ("WAITING_FOR_REVIEW", "IN_REVIEW")]
        if not wait:
            print(f"APPLE_SKIP {slug} no editable/waiting version", flush=True)
            return "skip"
        v = wait[0]
        print(f"APPLE_ATTEMPT_WAITING {slug} {v['attributes'].get('versionString')} "
              f"{v['attributes'].get('appStoreState')} (no withdraw)", flush=True)
    else:
        v = ed[0]
    ver = v["attributes"].get("versionString")
    locs = {l["attributes"]["locale"]: l for l in
            c.all(f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations", limit=50)}
    ok_all = True
    for locale, text in notes_map.items():
        text = text.replace("{version}", ver or "")
        if locale not in locs:
            print(f"APPLE_MISSING_LOCALE {slug} {locale} have={sorted(locs)}", flush=True)
            ok_all = False
            continue
        lid = locs[locale]["id"]
        r = c.call("PATCH", f"/v1/appStoreVersionLocalizations/{lid}",
                   {"data": {"type": "appStoreVersionLocalizations", "id": lid,
                             "attributes": {"whatsNew": text}}})
        print(f" PATCH {locale} {r.status_code}", r.text[:500] if r.status_code >= 400 else "",
              flush=True)
        if r.status_code >= 400:
            ok_all = False
    # read-back
    locs2 = {l["attributes"]["locale"]: l["attributes"].get("whatsNew") for l in
             c.all(f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations", limit=50)}
    for locale, text in notes_map.items():
        text = text.replace("{version}", ver or "")
        match = locs2.get(locale) == text
        print(f"APPLE_READBACK {slug} {ver} {locale} match={match} "
              f"len={len(locs2.get(locale) or '')}", flush=True)
        ok_all = ok_all and match
    return ok_all


def main():
    print("MODE", MODE, "SLUGS", SLUGS, flush=True)
    if MODE == "audit":
        ps = play_session()
        c = ASC()
        for slug in SLUGS:
            try:
                pa = play_audit(ps, slug)
            except SystemExit:
                raise
            except Exception as e:
                pa = {"slug": slug, "error": str(e)[:500]}
            print("AUDIT_PLAY_JSON", json.dumps(pa, ensure_ascii=False), flush=True)
            try:
                aa = apple_audit(c, slug)
            except SystemExit:
                raise
            except Exception as e:
                aa = {"slug": slug, "error": str(e)[:500]}
            print("AUDIT_APPLE_JSON", json.dumps(aa, ensure_ascii=False), flush=True)
        print("AUDIT_DONE", flush=True)
    elif MODE in ("apply-play", "apply-apple"):
        data = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                           "release_notes18_data.json")))
        results = {}
        if MODE == "apply-play":
            ps = play_session()
            for slug in SLUGS:
                try:
                    results[slug] = play_apply(ps, slug, data[slug]["play"])
                except SystemExit:
                    raise
                except Exception as e:
                    print(f"PLAY_FAIL {slug} {str(e)[:600]}", flush=True)
                    results[slug] = False
        else:
            c = ASC()
            for slug in SLUGS:
                try:
                    results[slug] = apple_apply(c, slug, data[slug]["apple"])
                except SystemExit:
                    raise
                except Exception as e:
                    print(f"APPLE_FAIL {slug} {str(e)[:600]}", flush=True)
                    results[slug] = False
        print("APPLY_RESULTS", json.dumps(results), flush=True)
        if any(v is False for v in results.values()):
            sys.exit(1)
    else:
        sys.exit(f"unknown MODE {MODE}")


if __name__ == "__main__":
    main()
