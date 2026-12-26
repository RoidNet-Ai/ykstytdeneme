#!/usr/bin/env python3
"""Restore mainland China (CHN) availability for toddlerspeech only.

Guard: exact bundle com.roidnet.toddlerspeech. Official ASC API only.
Reads version/build/products/submission, PATCHes the CHN territory
availability to available=true, keeps release AFTER_APPROVAL, reads back.
Never submits. Secrets from CI env only, never printed. 429 hard stop.
"""
import base64, json, os, sys, time, urllib.error, urllib.request
from collections import Counter

BUNDLE = "com.roidnet.toddlerspeech"
ASC_KEY_ID = "XNCL6YSP92"
ASC_ISSUER = "b2ce6a35-e81a-49bf-8d70-71266b8ae739"
BASE = "https://api.appstoreconnect.apple.com"


def b64u(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


class ASC:
    def __init__(self):
        self.token = None
        self.token_at = 0
        self.statuses = Counter()

    def _token(self):
        if self.token and time.time() - self.token_at < 600:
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
        self.token = f"{head}.{pay}.{b64u(r.to_bytes(32, 'big') + s.to_bytes(32, 'big'))}"
        self.token_at = time.time()
        return self.token

    def call(self, method, path, body=None):
        url = path if path.startswith("http") else BASE + path
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": f"Bearer {self._token()}",
            "Accept": "application/json", "Content-Type": "application/json"})
        time.sleep(0.12)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read().decode("utf-8", "replace")
                self.statuses[resp.status] += 1
                return resp.status, (json.loads(raw) if raw else {})
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", "replace")
            self.statuses[e.code] += 1
            if e.code == 429:
                print("HARD STOP 429 rate limit"); sys.exit(2)
            try:
                return e.code, json.loads(raw)
            except Exception:
                return e.code, {"raw": raw[:300]}

    def get_all(self, path):
        items, included, url = [], [], path
        while url:
            st, d = self.call("GET", url)
            if st >= 400 or not isinstance(d, dict):
                return st, items, included, d
            items += d.get("data") or []
            included += d.get("included") or []
            url = (d.get("links") or {}).get("next")
        return 200, items, included, {}


def err_text(d):
    if isinstance(d, dict):
        errs = d.get("errors") or []
        if errs:
            return "; ".join(f"{e.get('status')} {e.get('code')} {e.get('title')}" for e in errs)[:400]
    return str(d)[:300]


def territories(asc, aid):
    st, tas, tinc, d = asc.get_all(
        f"/v2/appAvailabilities/{aid}/territoryAvailabilities?limit=200&include=territory")
    rows = {}
    for x in tas:
        code = (((x.get("relationships") or {}).get("territory") or {}).get("data") or {}).get("id")
        rows[code] = {"row_id": x["id"], "available": bool((x.get("attributes") or {}).get("available")),
                      "content_statuses": (x.get("attributes") or {}).get("contentStatuses")}
    return st, rows


def main():
    asc = ASC()
    st, d = asc.call("GET", f"/v1/apps?filter[bundleId]={BUNDLE}&limit=5")
    apps = (d.get("data") or []) if isinstance(d, dict) else []
    print(f"apps_lookup status={st} count={len(apps)}")
    if st >= 400 or len(apps) != 1:
        print("STOP identity not proven:", err_text(d)); return 1
    app = apps[0]
    aid = app["id"]
    attrs = app.get("attributes") or {}
    print(f"app_id={aid} name={attrs.get('name')} bundle={attrs.get('bundleId')} "
          f"primary_locale={attrs.get('primaryLocale')}")
    if attrs.get("bundleId") != BUNDLE:
        print("STOP bundle mismatch"); return 1

    st, vers, vinc, d = asc.get_all(
        f"/v1/apps/{aid}/appStoreVersions?limit=5&filter[platform]=IOS&include=build"
        "&fields[appStoreVersions]=versionString,appStoreState,releaseType"
        "&fields[builds]=version,processingState")
    builds = {x["id"]: x.get("attributes") or {} for x in vinc if x.get("type") == "builds"}
    target = None
    for v in vers:
        va = v.get("attributes") or {}
        brel = (((v.get("relationships") or {}).get("build") or {}).get("data") or {})
        b = builds.get(brel.get("id")) or {}
        print(f"version id={v['id']} version={va.get('versionString')} state={va.get('appStoreState')} "
              f"release={va.get('releaseType')} build={b.get('version')} build_state={b.get('processingState')}")
        if va.get("versionString") == "1.1.0":
            target = v
    if not target:
        print("STOP version 1.1.0 not found"); return 1
    ta = target.get("attributes") or {}

    st, iaps, _, d = asc.get_all(f"/v1/apps/{aid}/inAppPurchasesV2?limit=50"
                                 "&fields[inAppPurchases]=productId,state")
    print(f"iap status={st} count={len(iaps)}")
    for x in iaps:
        xa = x.get("attributes") or {}
        print(f"  iap {xa.get('productId')} {xa.get('state')}")
    st, subs, _, d = asc.get_all(f"/v1/apps/{aid}/subscriptionGroups?limit=10")
    print(f"subscription_groups status={st} count={len(subs)}")
    for g in subs:
        st2, ss, _, d2 = asc.get_all(
            f"/v1/subscriptionGroups/{g['id']}/subscriptions?limit=50"
            "&fields[subscriptions]=productId,state")
        print(f"  group {g['id']} subscriptions status={st2} count={len(ss)}")
        for x in ss:
            xa = x.get("attributes") or {}
            print(f"    sub {xa.get('productId')} {xa.get('state')}")

    st, rsubs, _, d = asc.get_all(f"/v1/apps/{aid}/reviewSubmissions?limit=10&filter[platform]=IOS")
    print(f"review_submissions status={st} count={len(rsubs)}")
    for x in rsubs:
        xa = x.get("attributes") or {}
        print(f"  submission {x['id']} state={xa.get('state')} submitted={xa.get('submittedDate')}")

    st, rows = territories(asc, aid)
    avail = sum(1 for r in rows.values() if r["available"])
    unavail = sorted(c for c, r in rows.items() if not r["available"])
    print(f"territories_before status={st} total={len(rows)} available={avail} unavailable={unavail}")
    print(f"chn_before={rows.get('CHN')}")
    if "CHN" not in rows:
        print("STOP CHN row missing"); return 1

    if not rows["CHN"]["available"]:
        body = {"data": {"type": "territoryAvailabilities", "id": rows["CHN"]["row_id"],
                         "attributes": {"available": True}}}
        st, d = asc.call("PATCH", f"/v1/territoryAvailabilities/{rows['CHN']['row_id']}", body)
        print(f"chn_patch status={st} {err_text(d) if st >= 400 else 'ok'}")
        if st >= 400:
            return 1
    else:
        print("chn already available, no patch")

    if ta.get("releaseType") != "AFTER_APPROVAL":
        body = {"data": {"type": "appStoreVersions", "id": target["id"],
                         "attributes": {"releaseType": "AFTER_APPROVAL"}}}
        st, d = asc.call("PATCH", f"/v1/appStoreVersions/{target['id']}", body)
        print(f"release_patch status={st} {err_text(d) if st >= 400 else 'ok'}")
        if st >= 400:
            return 1

    # Independent read-back
    st, rows2 = territories(asc, aid)
    avail2 = sum(1 for r in rows2.values() if r["available"])
    unavail2 = sorted(c for c, r in rows2.items() if not r["available"])
    print(f"territories_after status={st} total={len(rows2)} available={avail2} unavailable={unavail2}")
    print(f"chn_after={rows2.get('CHN')}")
    st, d = asc.call("GET", f"/v1/appStoreVersions/{target['id']}"
                            "?fields[appStoreVersions]=versionString,appStoreState,releaseType")
    va = ((d.get("data") or {}).get("attributes") or {}) if isinstance(d, dict) else {}
    print(f"version_after status={st} version={va.get('versionString')} state={va.get('appStoreState')} "
          f"release={va.get('releaseType')}")
    ok = (avail2 == 175 and len(rows2) == 175 and rows2.get("CHN", {}).get("available")
          and va.get("releaseType") == "AFTER_APPROVAL")
    print("RESULT", "OK 175/175 CHN restored AFTER_APPROVAL not submitted" if ok else "MISMATCH")
    print("statuses", dict(asc.statuses))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
