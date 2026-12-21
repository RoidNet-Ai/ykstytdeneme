#!/usr/bin/env python3
"""Fleet IMAGES audit, all worked apps, read-only. API/CI only.
Guard: package in .github/factory_apps.json AND com.roidnet.* AND not EXCLUDE
(12 unresolved-ownership + ttccoatings suspected client). External/client
apps in the store accounts are never read beyond the account app list filter
(count only, names not reported) and never written.
Apple: screenshots per locale/display-type vs 10, header/search placements,
creative assets waiting in library. Play: phone screenshots vs 8 + feature
graphic + icon per listing language. 429 = hard stop for that provider,
partial results still written. Nothing is uploaded or placed here.
"""
import base64, json, os, sys, time, urllib.error, urllib.request
from collections import Counter
from pathlib import Path
import concurrent.futures as cf

EXCLUDE = {"ttccoatings",
           "ai.math.solver.tutor.camera.exercise", "airesumebuilder.atscv",
           "currency.syria.usd", "godoctory", "hemma.challenge",
           "hifzalquranalkareem", "mental.math.battle", "nusuk.hajj.omra",
           "percentagediscount.calculator", "virtualsim.tempnumber.american",
           "wassel.delivery.order", "wassel.delivery.order.admin"}
ASC_KEY_ID = "XNCL6YSP92"
ASC_ISSUER = "b2ce6a35-e81a-49bf-8d70-71266b8ae739"
BASE = "https://api.appstoreconnect.apple.com"
EDITABLE = {"PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED",
            "METADATA_REJECTED", "INVALID_BINARY", "READY_FOR_REVIEW"}
IN_REVIEW = {"WAITING_FOR_REVIEW", "IN_REVIEW", "PENDING_DEVELOPER_RELEASE",
             "PENDING_APPLE_RELEASE", "PROCESSING_FOR_APP_STORE"}
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"


def worked():
    data = json.loads(Path(".github/factory_apps.json").read_text())
    return [(s, p) for s, p in data.get("apps", [])
            if p.startswith("com.roidnet.") and s not in EXCLUDE]


def b64u(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


class Throttled(Exception):
    pass


class ASC:
    def __init__(self):
        self.token = None; self.at = 0; self.calls = 0
        self.statuses = Counter()

    def _token(self):
        if self.token and time.time() - self.at < 600:
            return self.token
        key = os.environ.get("ASC_KEY_P8") or ""
        if not key:
            raise SystemExit("ASC_KEY_P8 absent")
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec, utils
        pem = key if "BEGIN" in key else (
            "-----BEGIN PRIVATE KEY-----\n" + key +
            "\n-----END PRIVATE KEY-----")
        priv = serialization.load_pem_private_key(pem.encode(), None)
        now = int(time.time())
        head = b64u(json.dumps({"alg": "ES256", "kid": ASC_KEY_ID,
                                "typ": "JWT"}).encode())
        pay = b64u(json.dumps({"iss": ASC_ISSUER, "iat": now,
                               "exp": now + 900,
                               "aud": "appstoreconnect-v1"}).encode())
        der = priv.sign(f"{head}.{pay}".encode(), ec.ECDSA(hashes.SHA256()))
        r, s = utils.decode_dss_signature(der)
        sig = b64u(r.to_bytes(32, "big") + s.to_bytes(32, "big"))
        self.token = f"{head}.{pay}.{sig}"; self.at = time.time()
        return self.token

    def call(self, path):
        req = urllib.request.Request(
            BASE + path if not path.startswith("http") else path,
            headers={"Authorization": f"Bearer {self._token()}",
                     "Accept": "application/json"})
        self.calls += 1; time.sleep(0.3)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                self.statuses[resp.status] += 1
                return resp.status, json.loads(resp.read().decode() or "{}")
        except urllib.error.HTTPError as e:
            self.statuses[e.code] += 1
            if e.code == 429:
                raise Throttled("ASC 429 hard stop")
            try:
                return e.code, json.loads(e.read().decode() or "{}")
            except Exception:
                return e.code, {}

    def get_all(self, path, cap=800):
        items, inc, url = [], [], path
        while url and len(items) < cap:
            st, d = self.call(url)
            if st >= 400:
                return st, items, inc
            items += d.get("data") or []
            inc += d.get("included") or []
            url = (d.get("links") or {}).get("next")
        return 200, items, inc


def apple_audit(apps):
    asc = ASC()
    by_pkg = {p: s for s, p in apps}
    out = {"apps": {}, "throttled": False}
    try:
        st, all_apps, _ = asc.get_all(
            "/v1/apps?limit=200&fields[apps]=bundleId,name")
        out["account_apps_total"] = len(all_apps)
        mine = {}
        for a in all_apps:
            bid = (a.get("attributes") or {}).get("bundleId")
            if bid in by_pkg:
                mine[by_pkg[bid]] = a
        out["excluded_or_external_in_account"] = len(all_apps) - len(mine)
        for slug, pkg in apps:
            rec = {"slug": slug, "package": pkg}
            app = mine.get(slug)
            if not app:
                rec["exists"] = False
                out["apps"][slug] = rec
                continue
            aid = app["id"]
            rec.update(exists=True, app_id=aid)
            st, vers, _ = asc.get_all(
                f"/v1/apps/{aid}/appStoreVersions?limit=10"
                "&filter[platform]=IOS"
                "&fields[appStoreVersions]=versionString,appStoreState,"
                "releaseType,createdDate")
            vs = [{"id": v["id"],
                   "version": (v.get("attributes") or {}).get("versionString"),
                   "state": (v.get("attributes") or {}).get("appStoreState"),
                   "created": (v.get("attributes") or {}).get("createdDate")}
                  for v in vers]
            vs.sort(key=lambda x: x["created"] or "", reverse=True)
            rec["versions"] = [{k: v[k] for k in ("version", "state")}
                                for v in vs]
            target = next((v for v in vs if v["state"] in EDITABLE),
                          vs[0] if vs else None)
            rec["target"] = ({k: target[k] for k in ("version", "state")}
                             if target else None)
            rec["locales"] = {}
            if target:
                st, locs, inc = asc.get_all(
                    f"/v1/appStoreVersions/{target['id']}"
                    "/appStoreVersionLocalizations?limit=50"
                    "&include=appScreenshotSets.appScreenshots,placements")
                if st >= 400:  # nested include rejected: fall back
                    st, locs, inc = asc.get_all(
                        f"/v1/appStoreVersions/{target['id']}"
                        "/appStoreVersionLocalizations?limit=50"
                        "&include=appScreenshotSets")
                sets = {x["id"]: x for x in inc
                        if x.get("type") == "appScreenshotSets"}
                shots = {x["id"]: x for x in inc
                         if x.get("type") == "appScreenshots"}
                pls = {x["id"]: x for x in inc
                       if x.get("type") in ("appStoreVersionLocalization"
                                            "Placements", "placements")}
                for x in locs:
                    loc = (x.get("attributes") or {}).get("locale")
                    rel = x.get("relationships") or {}
                    sids = [s["id"] for s in
                            ((rel.get("appScreenshotSets") or {})
                             .get("data") or [])]
                    setinfo = []
                    for sid in sids:
                        sx = sets.get(sid) or {}
                        disp = (sx.get("attributes") or {}).get(
                            "screenshotDisplayType")
                        srel = ((sx.get("relationships") or {})
                                .get("appScreenshots") or {}).get("data")
                        if srel is not None and shots:
                            ids = [i["id"] for i in srel]
                            states = Counter(
                                ((shots.get(i, {}).get("attributes") or {})
                                 .get("assetDeliveryState") or {}).get("state")
                                for i in ids)
                            count = len(ids)
                        else:
                            st4, shot_list, _ = asc.get_all(
                                f"/v1/appScreenshotSets/{sid}"
                                "/appScreenshots?limit=20")
                            count = len(shot_list)
                            states = Counter(
                                ((sh.get("attributes") or {})
                                 .get("assetDeliveryState") or {}).get("state")
                                for sh in shot_list)
                        setinfo.append({"display": disp, "count": count,
                                        "states": dict(states)})
                    pids = [p["id"] for p in
                            ((rel.get("placements") or {}).get("data") or [])]
                    if pids and pls:
                        ptypes = sorted({(pls[p].get("attributes") or {})
                                         .get("placementType")
                                         for p in pids if p in pls})
                    else:
                        st3, plist, _ = asc.get_all(
                            f"/v1/appStoreVersionLocalizations/{x['id']}"
                            "/placements?limit=50")
                        ptypes = sorted({(p.get("attributes") or {})
                                         .get("placementType")
                                         for p in plist})
                    rec["locales"][loc] = {"sets": setinfo,
                                           "placements": ptypes}
            # library only when a placement is missing somewhere
            missing_pl = any(
                not {"PRODUCT_PAGE_HEADER_ASSET",
                     "APP_STORE_SEARCH_RESULTS_ASSET"} <= set(v["placements"])
                for v in rec["locales"].values()) if rec["locales"] else True
            if missing_pl:
                st, lib = asc.call(f"/v1/apps/{aid}/assetLibrary")
                if isinstance(lib, dict) and lib.get("data"):
                    lid = lib["data"]["id"]
                    st2, assets, _ = asc.get_all(
                        f"/v1/appAssetLibraries/{lid}/images?limit=200")
                    creative = [a for a in assets
                                if (a.get("attributes") or {}).get("category")
                                == "CREATIVE_ASSETS"]
                    rec["library_creative"] = {
                        "total": len(creative),
                        "dims": dict(Counter(
                            f"{(a.get('attributes') or {}).get('width')}x"
                            f"{(a.get('attributes') or {}).get('height')}"
                            for a in creative)),
                        "states": dict(Counter(
                            (a.get("attributes") or {}).get("state")
                            for a in creative))}
            out["apps"][slug] = rec
            print("APPLE", slug, rec.get("target"),
                  "locales", len(rec["locales"]), flush=True)
    except Throttled as e:
        out["throttled"] = True
        out["throttle_note"] = str(e)
        print("APPLE THROTTLED", e, flush=True)
    out["calls"] = asc.calls
    out["statuses"] = {str(k): v for k, v in asc.statuses.items()}
    return out


def play_session():
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession
    info = json.loads(os.environ["PLAY_SA_JSON"])
    creds = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/androidpublisher"])
    return AuthorizedSession(creds)


def play_req(s, method, url):
    try:
        r = s.request(method, url, json={} if method == "POST" else None,
                      timeout=60)
        try:
            d = r.json() if r.text else {}
        except Exception:
            d = {"raw": r.text[:200]}
        return r.status_code, d
    except Exception as e:
        return 0, {"error": type(e).__name__}


def play_one(args):
    slug, pkg = args
    s = play_session()
    out = {"slug": slug, "package": pkg}
    st, ed = play_req(s, "POST", f"{PB}/{pkg}/edits")
    if st == 429:
        out.update(exists=None, throttled=True, status=st)
        return out
    if st >= 400 or "id" not in ed:
        out.update(exists=False, status=st)
        return out
    eid = ed["id"]; out["exists"] = True
    try:
        st, li = play_req(s, "GET", f"{PB}/{pkg}/edits/{eid}/listings")
        locales = [x.get("language") for x in li.get("listings", [])] \
            if isinstance(li, dict) else []
        out["locales"] = {}
        for loc in locales:
            entry = {}
            for typ in ("phoneScreenshots", "featureGraphic", "icon",
                        "sevenInchScreenshots", "tenInchScreenshots"):
                st2, im = play_req(
                    s, "GET",
                    f"{PB}/{pkg}/edits/{eid}/listings/{loc}/{typ}")
                if st2 == 429:
                    out["throttled"] = True
                    entry[typ] = "err429"
                    break
                entry[typ] = len(im.get("images", [])) \
                    if st2 < 400 and isinstance(im, dict) else f"err{st2}"
            out["locales"][loc] = entry
            if out.get("throttled"):
                break
    finally:
        play_req(s, "DELETE", f"{PB}/{pkg}/edits/{eid}")
    print("PLAY", slug, "locales", len(out.get("locales", {})), flush=True)
    return out


def summarize(apple, play, apps):
    slugs = [s for s, _ in apps]
    A = apple["apps"]; P = {r["slug"]: r for r in play}
    def apple_gap(slug):
        r = A.get(slug)
        if not r or not r.get("exists"):
            return None
        gaps = []
        for loc, v in r["locales"].items():
            if not v["sets"] or all(x["count"] == 0 for x in v["sets"]):
                gaps.append(f"{loc}:0-shots")
            for x in v["sets"]:
                if 0 < x["count"] < 10:
                    gaps.append(f"{loc}:{x['display']}={x['count']}/10")
            pl = set(v["placements"])
            if "PRODUCT_PAGE_HEADER_ASSET" not in pl:
                gaps.append(f"{loc}:no-header")
            if "APP_STORE_SEARCH_RESULTS_ASSET" not in pl:
                gaps.append(f"{loc}:no-search")
        return gaps
    def play_gap(slug):
        r = P.get(slug)
        if not r or not r.get("exists"):
            return None
        gaps = []
        for loc, v in r.get("locales", {}).items():
            if isinstance(v.get("phoneScreenshots"), int) \
                    and v["phoneScreenshots"] < 8:
                gaps.append(f"{loc}:phone={v['phoneScreenshots']}/8")
            if v.get("featureGraphic") == 0:
                gaps.append(f"{loc}:no-feature")
            if v.get("icon") == 0:
                gaps.append(f"{loc}:no-icon")
        return gaps
    rows = []
    for slug in slugs:
        ag, pg = apple_gap(slug), play_gap(slug)
        a, p = A.get(slug, {}), P.get(slug, {})
        rows.append({
            "slug": slug,
            "apple_exists": a.get("exists"),
            "apple_target": a.get("target"),
            "apple_gaps": ag,
            "apple_library_creative": a.get("library_creative"),
            "play_exists": p.get("exists"),
            "play_gaps": pg,
            "play_locales": len(p.get("locales", {})),
            "apple_locales": len(a.get("locales", {})),
        })
    zero_shots = [r["slug"] for r in rows if r["apple_gaps"] and
                  any(g.endswith(":0-shots") for g in r["apple_gaps"])]
    summary = {
        "worked_audited": len(slugs),
        "excluded": sorted(EXCLUDE),
        "apple_exists": sum(1 for r in rows if r["apple_exists"]),
        "apple_no_record": [r["slug"] for r in rows
                            if r["apple_exists"] is False],
        "apple_not_checked_throttle": [s for s in slugs if s not in A],
        "play_exists": sum(1 for r in rows if r["play_exists"]),
        "play_no_record": [r["slug"] for r in rows
                           if r["play_exists"] is False],
        "apple_zero_screenshot_locales": zero_shots,
        "apple_under10": [r["slug"] for r in rows if r["apple_gaps"] and
                          any("/10" in g for g in r["apple_gaps"])],
        "apple_no_header_somewhere": [r["slug"] for r in rows
                                      if r["apple_gaps"] and
                                      any(g.endswith(":no-header")
                                          for g in r["apple_gaps"])],
        "apple_no_search_somewhere": [r["slug"] for r in rows
                                      if r["apple_gaps"] and
                                      any(g.endswith(":no-search")
                                          for g in r["apple_gaps"])],
        "apple_complete": [r["slug"] for r in rows
                           if r["apple_gaps"] == []],
        "play_under8": [r["slug"] for r in rows if r["play_gaps"] and
                        any("/8" in g for g in r["play_gaps"])],
        "play_no_feature_somewhere": [r["slug"] for r in rows
                                      if r["play_gaps"] and
                                      any(g.endswith(":no-feature")
                                          for g in r["play_gaps"])],
        "play_complete": [r["slug"] for r in rows if r["play_gaps"] == []],
        "both_complete": [r["slug"] for r in rows
                          if r["apple_gaps"] == [] and r["play_gaps"] == []],
    }
    return summary, rows


def main():
    apps = worked()
    print("WORKED", len(apps), "EXCLUDED", sorted(EXCLUDE), flush=True)
    apple = apple_audit(apps)
    play = list(cf.ThreadPoolExecutor(8).map(play_one, apps))
    summary, rows = summarize(apple, play, apps)
    report = {"summary": summary, "rows": rows,
              "apple": apple, "play": play}
    Path("fleet-images-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1))
    print("SUMMARY", json.dumps(summary, ensure_ascii=False))
    for r in rows:
        if r["apple_gaps"] or r["play_gaps"]:
            print("GAP", json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
