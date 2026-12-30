#!/usr/bin/env python3
"""rose.flower.wallpapers ASC host tool (Muhammad fleet ads-fix order).

Modes: state | prepare | submit | verify
- state/verify: read-only evidence.
- prepare: create/patch version 1.0.6 AFTER_APPROVAL, whatsNew, review notes.
- submit: review submission with the appStoreVersion item ONLY. Approved
  subscriptions are printed and explicitly excluded, never added.
Auth from env only: ASC_KEY_P8, ASC_KEY_ID, ASC_ISSUER_ID, BUNDLE_ID.
"""
import json, os, sys, time
import jwt, requests

API = "https://api.appstoreconnect.apple.com"
BUNDLE = os.environ.get("BUNDLE_ID", "com.roidnet.rose.flower.wallpapers")
APP_ID = "6762045863"
VERSION = os.environ.get("VERSION", "1.0.6")
BUILD_NUMBER = os.environ.get("BUILD_NUMBER", "8")
MODE = sys.argv[1] if len(sys.argv) > 1 else "state"

WHATS_NEW = {
    "en-US": ("Ads fix and smoother browsing\n"
              "- Ads now load only when they are needed, with no wasted requests\n"
              "- Smoother wallpaper grid and image loading\n"
              "- Small stability improvements\n\n"
              "Thank you for using Rose Flower Wallpapers."),
    "ar-SA": ("إصلاح الإعلانات وتصفح أسلس\n"
              "- تُحمَّل الإعلانات الآن عند الحاجة فقط دون طلبات زائدة\n"
              "- شبكة خلفيات وتحميل صور أسلس\n"
              "- تحسينات صغيرة في الثبات\n\n"
              "شكرًا لاستخدامك خلفيات ورود."),
}

REVIEW_NOTES = """App Review Notes - Rose Flower Wallpapers (version 1.0.6)

Purpose and audience:
Rose Flower Wallpapers is a wallpaper app for a general audience. It offers 522 bundled rose and flower images in high quality. Users browse categories, open an image in a full screen viewer, save it to the Photos app, mark favorites, and share images. The app works in English and Arabic. All wallpaper images are bundled inside the app; there is no user account and no sign-in.

How to access the features:
- No account or demo login is needed. Open the app and the wallpaper grid is shown right away.
- Tap any wallpaper to open the full screen viewer. From there the user can save the image to Photos (the app asks for photo library add permission), add it to favorites, or share it.
- On iOS, setting a wallpaper is done by saving the image to Photos first and then choosing it in iOS Settings, because iOS does not allow apps to set the wallpaper directly. The in-app set buttons save the image to the gallery on iOS.
- Favorites and Settings are in the bottom bar. Settings contains the premium subscription card, restore purchases, language choice, privacy policy, terms, feedback, and a contact button. No phone number is shown as text in the app.
- Some wallpapers are marked premium. A premium wallpaper can be opened by watching a rewarded ad, or by subscribing. Free wallpapers open with no ad and no purchase.

In-app purchases (auto-renewable subscriptions, one group "Premium Access", already approved and unchanged in this version):
- rose.flower.wallpapers.mo - Monthly premium subscription, USD 1.99 per month in the USA storefront. It removes all ads and unlocks all premium wallpapers.
- rose.flower.wallpapers.yr - Yearly premium subscription, USD 14.99 per year in the USA storefront. It removes all ads and unlocks all premium wallpapers.
- Prices in other storefronts are the Apple-equalized equivalents. Restore Purchases is available in Settings. The subscription card shows the live StoreKit price, the period, and links to the Terms of Use (EULA) and Privacy Policy.

External services:
- Google AdMob for ads (banner, interstitial, rewarded, native, and app open formats), with Unity Ads mediation. Ads are removed completely for premium subscribers.
- Ads are non-personalized only. The app does not ask for App Tracking Transparency permission and does not track users. A UMP consent flow is included where required.
- Firebase Analytics and Crashlytics for anonymous usage statistics and crash reports.
- Cloud Firestore only receives feedback text that the user types and sends voluntarily from Settings, together with app version, language, and device system. No name, email, or account is collected.
- StoreKit for subscriptions. There is no other backend and no user-generated public content.

Regional differences:
The app is the same in all regions. Only the interface language (English or Arabic) and the storefront subscription prices differ. There is no region-locked content.

Regulated or protected material:
The app contains only decorative flower photography bundled with the app. It does not contain medical, financial, gambling, or other regulated content, and it does not use third-party protected material, brands, or celebrity images. It is not made for kids; the age rating answers declare advertising.

What changed in 1.0.6:
Ads fix only: ad requests are no longer wasted. Ads load only when a placement is actually shown, retries are bounded, and no test ad units are used. This matches the Google Play ads-fix release. No new features, no new data collection, subscriptions unchanged.
"""


class Client:
    def __init__(self):
        self.key = os.environ["ASC_KEY_P8"].strip()
        if "BEGIN PRIVATE KEY" not in self.key:
            import base64
            try:
                self.key = base64.b64decode(self.key).decode()
            except Exception:
                self.key = self.key.replace("\\n", "\n")
        self.kid = os.environ["ASC_KEY_ID"]
        self.iss = os.environ["ASC_ISSUER_ID"]
        self._tok, self._exp = None, 0

    def token(self):
        now = int(time.time())
        if self._tok and now < self._exp - 60:
            return self._tok
        self._exp = now + 780
        self._tok = jwt.encode(
            {"iss": self.iss, "iat": now, "exp": self._exp,
             "aud": "appstoreconnect-v1"}, self.key, algorithm="ES256",
            headers={"kid": self.kid, "typ": "JWT"})
        return self._tok

    def call(self, method, path, body=None, **params):
        h = {"Authorization": "Bearer " + self.token()}
        if body is not None:
            h["Content-Type"] = "application/json"
        r = requests.request(method, API + path, headers=h,
                             params=params or None,
                             data=None if body is None else json.dumps(body),
                             timeout=120)
        print(method, path.split("?")[0], "->", r.status_code, flush=True)
        if r.status_code >= 300:
            print(r.text[:3000], flush=True)
        return r.status_code, (r.json() if r.content else {})

    def must(self, method, path, body=None, **params):
        st, d = self.call(method, path, body, **params)
        if st >= 300:
            raise SystemExit(f"ASC {method} {path} -> {st}")
        return d

    def all(self, path, **params):
        out, url, first = [], path, True
        while url:
            if first:
                st, d = self.call("GET", url, **params)
                if st >= 300:
                    return out
                first = False
            else:
                d = requests.get(url, headers={
                    "Authorization": "Bearer " + self.token()},
                    timeout=120).json()
            out += d.get("data", [])
            url = (d.get("links") or {}).get("next")
        return out


def get_app(c):
    apps = c.all("/v1/apps", **{"filter[bundleId]": BUNDLE, "limit": 5})
    print("APPS", [(a["id"], a["attributes"].get("name"),
                    a["attributes"].get("bundleId")) for a in apps])
    assert apps, "no ASC app for " + BUNDLE
    assert apps[0]["id"] == APP_ID, f"app id {apps[0]['id']} != {APP_ID}"
    return apps[0]["id"]


def get_versions(c, app):
    vs = c.all(f"/v1/apps/{app}/appStoreVersions",
               **{"filter[platform]": "IOS", "limit": 50})
    for v in vs:
        a = v["attributes"]
        print("VERSION", a.get("versionString"), a.get("appStoreState"),
              a.get("appVersionState"), "releaseType", a.get("releaseType"),
              "copyright", repr(a.get("copyright")), "id", v["id"])
    return vs


def find_version(vs):
    return next((v for v in vs
                 if v["attributes"].get("versionString") == VERSION), None)


def report(c, app, vs):
    builds = c.all("/v1/builds", **{"filter[app]": app, "limit": 50,
                                    "sort": "-uploadedDate"})
    maxb = 0
    for b in builds:
        pre = (c.call("GET", f"/v1/builds/{b['id']}/preReleaseVersion")[1]
               .get("data") or {})
        print("BUILD", (pre.get("attributes") or {}).get("version"),
              b["attributes"].get("version"),
              b["attributes"].get("processingState"),
              b["attributes"].get("uploadedDate"),
              "expired", b["attributes"].get("expired"), "id", b["id"])
        try:
            maxb = max(maxb, int(b["attributes"].get("version")))
        except Exception:
            pass
    print("MAX_BUILD_NUMBER", maxb)
    for v in vs[:4]:
        vs_ = v["attributes"].get("versionString")
        bld = c.call("GET", f"/v1/appStoreVersions/{v['id']}/build")[1].get("data")
        print("VERSION_BUILD", vs_,
              (bld or {}).get("attributes", {}).get("version") if bld else None,
              (bld or {}).get("attributes", {}).get("processingState") if bld else None,
              (bld or {}).get("id"))
        rd = c.call("GET",
                    f"/v1/appStoreVersions/{v['id']}/appStoreReviewDetail")[1].get("data")
        ra = (rd or {}).get("attributes") or {}
        print("REVIEW_DETAIL", vs_, "id", (rd or {}).get("id"),
              "notesLen", len(ra.get("notes") or ""),
              "contact", ra.get("contactFirstName"), ra.get("contactLastName"),
              ra.get("contactEmail"), ra.get("contactPhone"),
              "demoRequired", ra.get("demoAccountRequired"))
        for loc in c.all(f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations",
                         limit=50):
            a = loc["attributes"]
            desc = a.get("description") or ""
            counts = {}
            for s in c.all(f"/v1/appStoreVersionLocalizations/{loc['id']}/appScreenshotSets",
                           limit=50):
                shots = c.all(f"/v1/appScreenshotSets/{s['id']}/appScreenshots",
                              limit=50)
                counts[s["attributes"].get("screenshotDisplayType")] = (
                    len(shots),
                    sorted({(x["attributes"].get("assetDeliveryState") or {}).get("state")
                            for x in shots}))
            pls = c.all(f"/v1/appStoreVersionLocalizations/{loc['id']}/placements",
                        limit=50)
            print("LOC", vs_, a.get("locale"), "descLen", len(desc),
                  "terms", "app-terms" in desc, "privacy", "app-privacy" in desc,
                  "whatsNewLen", len(a.get("whatsNew") or ""),
                  "keywordsLen", len(a.get("keywords") or ""),
                  "support", a.get("supportUrl"), "marketing", a.get("marketingUrl"),
                  "promoLen", len(a.get("promotionalText") or ""),
                  "shots", counts,
                  "placements", sorted(p["attributes"].get("placementType") for p in pls))
    st, d = c.call("GET", f"/v2/appAvailabilities/{app}")
    av = d.get("data") or {}
    print("AVAILABILITY", st, av.get("id"))
    if av.get("id"):
        terr = c.all(f"/v2/appAvailabilities/{av['id']}/territoryAvailabilities",
                     limit=200)
        print("TERRITORIES total", len(terr), "available",
              sum(1 for x in terr if x["attributes"].get("available")))
    for g in c.all(f"/v1/apps/{app}/subscriptionGroups", limit=20):
        print("SUBGROUP", g["id"], g["attributes"].get("referenceName"))
        for x in c.all(f"/v1/subscriptionGroups/{g['id']}/subscriptions", limit=50):
            print("SUB", x["attributes"].get("productId"),
                  x["attributes"].get("state"),
                  x["attributes"].get("subscriptionPeriod"), x["id"])
            for sv in c.all(f"/v1/subscriptions/{x['id']}/versions", limit=20):
                print(" SUBVERSION", sv["id"], sv["attributes"])
    for iap in c.all(f"/v1/apps/{app}/inAppPurchasesV2", limit=50):
        print("IAP", iap["attributes"].get("productId"),
              iap["attributes"].get("state"), iap["id"])
    for sub in c.all(f"/v1/apps/{app}/reviewSubmissions", limit=50,
                     **{"filter[platform]": "IOS"}):
        items = c.all(f"/v1/reviewSubmissions/{sub['id']}/items", limit=50)
        rels = []
        for i in items:
            for rel, rv in (i.get("relationships") or {}).items():
                dd = rv.get("data") or {}
                if dd.get("id"):
                    rels.append((rel, dd["id"], i["attributes"].get("state")))
        print("REVIEW_SUBMISSION", sub["id"], sub["attributes"], "items", rels)
    certs = c.all("/v1/certificates", limit=100)
    print("PINNED_CERT_PRESENT",
          any(x["id"] == "ZJCMV85R8V" for x in certs))
    profiles = c.all("/v1/profiles", limit=200,
                     **{"filter[profileType]": "IOS_APP_STORE"})
    mine = [p for p in profiles
            if p["attributes"].get("name") == BUNDLE + " appstore ci"]
    print("PROFILE_MINE", [(p["id"], p["attributes"].get("profileState"),
                            p["attributes"].get("expirationDate")) for p in mine])


def prepare(c, app):
    vs = get_versions(c, app)
    ver = find_version(vs)
    if not ver:
        d = c.must("POST", "/v1/appStoreVersions", {"data": {
            "type": "appStoreVersions",
            "attributes": {"platform": "IOS", "versionString": VERSION,
                           "releaseType": "AFTER_APPROVAL",
                           "copyright": "2026 RoidNet"},
            "relationships": {"app": {"data": {"type": "apps", "id": app}}}}})
        ver = d["data"]
        print("CREATED_VERSION", VERSION, ver["id"], ver["attributes"])
    else:
        a = ver["attributes"]
        if a.get("releaseType") != "AFTER_APPROVAL" or not a.get("copyright"):
            c.must("PATCH", f"/v1/appStoreVersions/{ver['id']}", {"data": {
                "type": "appStoreVersions", "id": ver["id"],
                "attributes": {"releaseType": "AFTER_APPROVAL",
                               "copyright": a.get("copyright") or "2026 RoidNet"}}})
            print("PATCHED_VERSION releaseType AFTER_APPROVAL")
    # whatsNew per locale (create localization if missing, copy-safe)
    locs = c.all(f"/v1/appStoreVersions/{ver['id']}/appStoreVersionLocalizations",
                 limit=50)
    by_locale = {l["attributes"].get("locale"): l for l in locs}
    print("LOCALES", sorted(by_locale))
    for locale, text in WHATS_NEW.items():
        loc = by_locale.get(locale)
        if not loc:
            print("LOCALE_MISSING", locale, "- not creating empty localization")
            continue
        attrs = {"whatsNew": text}
        desc = loc["attributes"].get("description") or ""
        if desc and "app-terms" not in desc:
            attrs["description"] = desc.rstrip() + (
                "\n\nTerms of Use (EULA): https://roidnet.com/links/app-terms.html"
                "\nPrivacy Policy: https://roidnet.com/links/app-privacy.html")
            print("DESC_FOOTER_ADDED", locale)
        c.must("PATCH", f"/v1/appStoreVersionLocalizations/{loc['id']}",
               {"data": {"type": "appStoreVersionLocalizations",
                         "id": loc["id"], "attributes": attrs}})
        print("WHATS_NEW_SET", locale, len(text))
    # Review detail: notes + phone, preserve contact identity
    rd = c.call("GET",
                f"/v1/appStoreVersions/{ver['id']}/appStoreReviewDetail")[1].get("data")
    if rd:
        ra = rd.get("attributes") or {}
        attrs = {"notes": REVIEW_NOTES, "demoAccountRequired": False,
                 "contactPhone": "+905510185488"}
        for k in ("contactFirstName", "contactLastName", "contactEmail"):
            if ra.get(k):
                attrs[k] = ra[k]
        c.must("PATCH", f"/v1/appStoreReviewDetails/{rd['id']}",
               {"data": {"type": "appStoreReviewDetails", "id": rd["id"],
                         "attributes": attrs}})
        print("REVIEW_NOTES_SET len", len(REVIEW_NOTES))
    else:
        print("REVIEW_DETAIL_MISSING - will be created by Apple on submit prep")
    vs = get_versions(c, app)
    report(c, app, vs)
    print("PREPARE DONE")


def submit(c, app):
    vs = get_versions(c, app)
    ver = find_version(vs)
    assert ver, f"version {VERSION} not found"
    a = ver["attributes"]
    assert a.get("releaseType") == "AFTER_APPROVAL", a.get("releaseType")
    bld = c.call("GET", f"/v1/appStoreVersions/{ver['id']}/build")[1].get("data")
    assert bld, "no build attached"
    ba = bld["attributes"]
    print("ATTACHED_BUILD", ba.get("version"), ba.get("processingState"), bld["id"])
    assert ba.get("processingState") == "VALID", ba
    assert int(ba.get("version")) >= int(BUILD_NUMBER), ba
    # Subscriptions: print + exclude (approved, unchanged)
    for g in c.all(f"/v1/apps/{app}/subscriptionGroups", limit=20):
        for x in c.all(f"/v1/subscriptionGroups/{g['id']}/subscriptions", limit=50):
            print("SUB_EXCLUDED", x["attributes"].get("productId"),
                  x["attributes"].get("state"))
    if a.get("appStoreState") in ("WAITING_FOR_REVIEW", "IN_REVIEW"):
        print("ALREADY_SUBMITTED", a.get("appStoreState"))
        report(c, app, vs)
        return
    subs = c.all(f"/v1/apps/{app}/reviewSubmissions", limit=50,
                 **{"filter[platform]": "IOS"})
    rs_id = None
    for rs in subs:
        if rs["attributes"].get("state") == "READY_FOR_REVIEW":
            items = c.all(f"/v1/reviewSubmissions/{rs['id']}/items", limit=50)
            rel_ids = []
            for i in items:
                for rel, rv in (i.get("relationships") or {}).items():
                    dd = rv.get("data") or {}
                    if dd.get("id"):
                        rel_ids.append((rel, dd["id"]))
            print("READY_SUBMISSION_CANDIDATE", rs["id"], rel_ids)
            if all(rel == "appStoreVersion" and rid == ver["id"]
                   for rel, rid in rel_ids):
                rs_id = rs["id"]
                print("REUSE reviewSubmission", rs_id)
                break
            print("SKIP submission with non-version items (subs excluded rule)")
    if not rs_id:
        d = c.must("POST", "/v1/reviewSubmissions", {"data": {
            "type": "reviewSubmissions", "attributes": {"platform": "IOS"},
            "relationships": {"app": {"data": {"type": "apps", "id": app}}}}})
        rs_id = d["data"]["id"]
        print("CREATED reviewSubmission", rs_id, d["data"]["attributes"])
    items = c.all(f"/v1/reviewSubmissions/{rs_id}/items", limit=50)
    existing = []
    for i in items:
        for rel, rv in (i.get("relationships") or {}).items():
            dd = rv.get("data") or {}
            if dd.get("id"):
                existing.append((rel, dd["id"]))
    print("EXISTING_ITEMS", existing)
    assert all(rel == "appStoreVersion" for rel, _ in existing), existing
    if ("appStoreVersion", ver["id"]) not in existing:
        c.must("POST", "/v1/reviewSubmissionItems", {"data": {
            "type": "reviewSubmissionItems",
            "relationships": {
                "reviewSubmission": {"data": {"type": "reviewSubmissions",
                                              "id": rs_id}},
                "appStoreVersion": {"data": {"type": "appStoreVersions",
                                             "id": ver["id"]}}}}})
        print("ADDED_ITEM appStoreVersion only", VERSION)
    d = c.must("PATCH", f"/v1/reviewSubmissions/{rs_id}", {"data": {
        "type": "reviewSubmissions", "id": rs_id,
        "attributes": {"submitted": True}}})
    print("SUBMITTED", d["data"]["attributes"])
    deadline = time.time() + 600
    while time.time() < deadline:
        vs = get_versions(c, app)
        ver = find_version(vs)
        state = ver["attributes"].get("appStoreState")
        print("VERSION_STATE_POLL", state, flush=True)
        if state in ("WAITING_FOR_REVIEW", "IN_REVIEW"):
            break
        time.sleep(20)
    report(c, app, get_versions(c, app))
    ver = find_version(get_versions(c, app))
    assert ver["attributes"].get("appStoreState") in (
        "WAITING_FOR_REVIEW", "IN_REVIEW"), ver["attributes"]
    print("SUBMIT DONE WAITING_FOR_REVIEW")


def verify(c, app):
    vs = get_versions(c, app)
    report(c, app, vs)
    ver = find_version(vs)
    assert ver, f"version {VERSION} missing"
    a = ver["attributes"]
    print("VERIFY_VERSION", VERSION, a.get("appStoreState"),
          a.get("releaseType"))
    assert a.get("appStoreState") in ("WAITING_FOR_REVIEW", "IN_REVIEW"), a
    assert a.get("releaseType") == "AFTER_APPROVAL", a
    bld = c.call("GET", f"/v1/appStoreVersions/{ver['id']}/build")[1].get("data")
    assert bld and bld["attributes"].get("processingState") == "VALID", bld
    assert int(bld["attributes"].get("version")) >= int(BUILD_NUMBER), bld
    print("VERIFY_BUILD", bld["attributes"].get("version"), "VALID", bld["id"])
    print("VERIFY DONE")


def main():
    c = Client()
    app = get_app(c)
    if MODE == "state":
        report(c, app, get_versions(c, app))
        print("STATE DONE")
    elif MODE == "prepare":
        prepare(c, app)
    elif MODE == "submit":
        submit(c, app)
    elif MODE == "verify":
        verify(c, app)
    else:
        raise SystemExit("unknown mode " + MODE)


if __name__ == "__main__":
    main()
