#!/usr/bin/env python3
"""Diagnose/fix app-ads.txt verification for Photo to PDF & Compress (iOS). CI only.

Guarded to exactly one app: bundle com.roidnet.photo.pdf.scan, ASC id 6847138170.
Modes: inspect (read-only) | fix (PATCH marketingUrl to https://roidnet.com on
version localizations whose host is not roidnet.com, then independent re-read).
Never withdraws a version, never creates a version, never touches other apps.
"""
import base64, json, os, sys, time, urllib.error, urllib.parse, urllib.request

MODE = sys.argv[1] if len(sys.argv) > 1 else "inspect"
APP_ID = "6847138170"
BUNDLE = "com.roidnet.photo.pdf.scan"
SITE = "https://roidnet.com"
PUB_LINE = "google.com, pub-1953373847953177, DIRECT, f08c47fec0942fa0"


def http(method, url, headers=None, body=None):
    data = None
    h = dict(headers or {})
    if body is not None:
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            b = r.read()
            try:
                return r.status, (json.loads(b) if b else {}), r.geturl()
            except Exception:
                return r.status, {"raw": b.decode("utf-8", "replace")}, r.geturl()
    except urllib.error.HTTPError as e:
        b = e.read()
        try:
            return e.code, json.loads(b or b"{}"), url
        except Exception:
            return e.code, {"raw": b.decode("utf-8", "replace")[:500]}, url
    except Exception as e:
        return 0, {"err": str(e)[:200]}, url


def host(u):
    try:
        return urllib.parse.urlparse(u or "").netloc.lower()
    except Exception:
        return ""


# ---- 1. app-ads.txt live ----
for url in ("https://roidnet.com/app-ads.txt", "https://www.roidnet.com/app-ads.txt"):
    s, d, final = http("GET", url, {"User-Agent": "Mozilla/5.0 (compatible; app-ads-check)"})
    raw = d.get("raw", "") if isinstance(d, dict) else ""
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    print("APPADS", url, "status", s, "final", final, "lines", len(lines),
          "pub_line_exact", PUB_LINE in lines)
    for ln in lines[:10]:
        print("APPADS_LINE", ln)


# ---- 1b. Crawler access: robots + Google user agents ----
for ua in ("Mediapartners-Google", "Googlebot/2.1 (+http://www.google.com/bot.html)"):
    s, d, final = http("GET", "https://roidnet.com/app-ads.txt", {"User-Agent": ua})
    raw = d.get("raw", "") if isinstance(d, dict) else ""
    print("APPADS_UA", ua.split("/")[0], "status", s, "pub_line", PUB_LINE in raw)
s, d, final = http("GET", "https://roidnet.com/robots.txt", {"User-Agent": "Mediapartners-Google"})
raw = d.get("raw", "") if isinstance(d, dict) else ""
print("ROBOTS status", s, "final", final, "blocks_app_ads", "app-ads" in raw.lower())
print("ROBOTS_BODY", raw[:300].replace("\n", " | "))

# ---- 2. Public store page (what AdMob crawler sees) ----
s, d, _ = http("GET", f"https://itunes.apple.com/lookup?id={APP_ID}&country=us")
res = (d.get("results") or [{}])[0] if isinstance(d, dict) else {}
print("ITUNES", s, "trackName", res.get("trackName"), "version", res.get("version"),
      "sellerName", res.get("sellerName"), "sellerUrl", res.get("sellerUrl"),
      "bundleId", res.get("bundleId"), "releaseDate", res.get("releaseDate"),
      "currentVersionReleaseDate", res.get("currentVersionReleaseDate"))

# ---- 3. AdMob record ----
body = urllib.parse.urlencode({
    "client_id": os.environ["ADMOB_CLIENT_ID"],
    "client_secret": os.environ["ADMOB_CLIENT_SECRET"],
    "refresh_token": os.environ["ADMOB_REFRESH_TOKEN"],
    "grant_type": "refresh_token",
}).encode()
req = urllib.request.Request("https://oauth2.googleapis.com/token", data=body, method="POST")
tok = json.loads(urllib.request.urlopen(req, timeout=60).read())["access_token"]
H = {"Authorization": "Bearer " + tok}
s, d, _ = http("GET", "https://admob.googleapis.com/v1/accounts", H)
acc = d["account"][0]["name"]
print("ADMOB account", acc)
apps, page = [], ""
while True:
    q = "?pageSize=1000" + (("&pageToken=" + urllib.parse.quote(page)) if page else "")
    s, d, _ = http("GET", f"https://admob.googleapis.com/v1/{acc}/apps{q}", H)
    apps += d.get("apps", [])
    page = d.get("nextPageToken", "")
    if not page:
        break
print("ADMOB total", len(apps))
for a in apps:
    lnk = a.get("linkedAppInfo") or {}
    man = a.get("manualAppInfo") or {}
    name = lnk.get("displayName") or man.get("displayName") or ""
    sid = str(lnk.get("appStoreId") or "")
    if sid in (APP_ID, BUNDLE) or "Photo to PDF" in name:
        print("ADMOB_APP", a.get("appId"), a.get("platform"),
              "approval", a.get("appApprovalState"),
              "linkedStoreId", sid or "-", "linkedName", lnk.get("displayName"),
              "manualName", man.get("displayName"))

# ---- 4. ASC state ----
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, utils

key = serialization.load_pem_private_key(os.environ["ASC_KEY_P8"].encode(), None)


def b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


head = b64(json.dumps({"alg": "ES256", "kid": "XNCL6YSP92", "typ": "JWT"}).encode())
pay = b64(json.dumps({"iss": "b2ce6a35-e81a-49bf-8d70-71266b8ae739",
                      "iat": int(time.time()), "exp": int(time.time()) + 1200,
                      "aud": "appstoreconnect-v1"}).encode())
sig = key.sign(f"{head}.{pay}".encode(), ec.ECDSA(hashes.SHA256()))
r, s_ = utils.decode_dss_signature(sig)
AH = {"Authorization": "Bearer " + f"{head}.{pay}." + b64(r.to_bytes(32, "big") + s_.to_bytes(32, "big"))}
base = "https://api.appstoreconnect.apple.com/v1"

s, d, _ = http("GET", f"{base}/apps/{APP_ID}?fields[apps]=bundleId,name,sku,primaryLocale", AH)
at = (d.get("data") or {}).get("attributes", {})
print("ASC_APP", s, at)
assert at.get("bundleId") == BUNDLE, "bundle guard failed, aborting"

s, d, _ = http("GET", f"{base}/apps/{APP_ID}/appInfos?limit=10", AH)
for info in d.get("data", []):
    print("ASC_APPINFO", info["id"], info["attributes"].get("appStoreState"),
          info["attributes"].get("state"))
    s2, d2, _ = http("GET", f"{base}/appInfos/{info['id']}/appInfoLocalizations?limit=50"
                            "&fields[appInfoLocalizations]=locale,name,subtitle,privacyPolicyUrl,privacyChoicesUrl", AH)
    for loc in d2.get("data", []):
        print("ASC_INFO_LOC", loc["attributes"])


def read_versions():
    s, d, _ = http("GET", f"{base}/apps/{APP_ID}/appStoreVersions?limit=10"
                          "&fields[appStoreVersions]=versionString,appStoreState,releaseType,platform,createdDate", AH)
    out = []
    for v in d.get("data", []):
        va = v["attributes"]
        print("ASC_VERSION", v["id"], va)
        s2, d2, _ = http("GET", f"{base}/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=50"
                                "&fields[appStoreVersionLocalizations]=locale,marketingUrl,supportUrl", AH)
        locs = d2.get("data", []) if s2 == 200 else []
        for loc in locs:
            print("ASC_VER_LOC", va.get("versionString"), va.get("appStoreState"), loc["attributes"])
        out.append((v, locs))
    return out


versions = read_versions()

# ---- 5. Fix ----
if MODE == "fix":
    for v, locs in versions:
        va = v["attributes"]
        for loc in locs:
            m = loc["attributes"].get("marketingUrl")
            if host(m) in ("roidnet.com", "www.roidnet.com"):
                print("FIX_SKIP_OK", va.get("versionString"), loc["attributes"].get("locale"), m)
                continue
            s3, d3, _ = http("PATCH", f"{base}/appStoreVersionLocalizations/{loc['id']}", AH,
                             {"data": {"type": "appStoreVersionLocalizations", "id": loc["id"],
                                       "attributes": {"marketingUrl": SITE}}})
            print("FIX_PATCH", va.get("versionString"), va.get("appStoreState"),
                  loc["attributes"].get("locale"), "was", m, "->", s3,
                  "" if s3 == 200 else json.dumps(d3)[:400])
    print("READBACK")
    read_versions()
print("DONE", MODE)
