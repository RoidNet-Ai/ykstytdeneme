#!/usr/bin/env python3
"""Omar 2 board collector — read-only, CI only.

Runs inside ykstytdeneme (public host repo) where the store credentials live as
Actions secrets. Reads Apple App Store Connect, Google Play, AdMob and
RevenueCat, plus the dashboard answers data, and writes one encrypted payload
(omar2-board.enc.json) that the Omar 2 board decrypts in the browser.

Rules carried from RoidNet-Ai/omar2-audit:
  * read-only; Play uses an uncommitted edit that is always deleted
  * no secrets and no financial values in the log — counts only
  * every number carries a source and a period; missing data is reported as
    unavailable with a reason, never as zero
  * external/client apps are excluded by the identity guard (com.roidnet.*)
"""
import base64, collections, csv, gzip, io, json, os, re, time
import urllib.error, urllib.parse, urllib.request
from datetime import date, timedelta

VENDOR = "91129713"
ASC_KEY_ID = "XNCL6YSP92"
ASC_ISSUER = "b2ce6a35-e81a-49bf-8d70-71266b8ae739"
END = date.today() - timedelta(days=1)
START = END - timedelta(days=89)
PERIOD = [str(START), str(END)]
NOW = int(time.time() * 1000)
_T0 = time.time()


CALLS = {}
THROTTLE = {"hit": False, "blocked": False}
THROTTLE_LOCK = None


def log(msg):
    print(f"OMAR2_BOARD +{time.time() - _T0:6.1f}s {msg}", flush=True)
INDEX_URL = "https://raw.githubusercontent.com/RoidNet-Ai/roidnet-dashboard/main/apps/data/index.json"
ALL_URL = "https://raw.githubusercontent.com/RoidNet-Ai/roidnet-dashboard/main/apps/data/all.json"
ASC = "https://api.appstoreconnect.apple.com/v1"
notes = {}
SHOT_READS = [0]   # page reads for below-target screenshot counts, logged once
SHOT_UNREAD = [0]  # of those, pages that came back without a screenshot block
norm = lambda s: re.sub(r"[^a-z0-9]+", "", (s or "").lower())


def http(method, url, headers=None, body=None, raw=False):
    h = dict(headers or {})
    data = None
    if body is not None:
        if isinstance(body, dict):
            data = json.dumps(body).encode()
            h["Content-Type"] = "application/json"
        else:
            data = body
    host = urllib.parse.urlparse(url).netloc.split(".")[0]
    CALLS[host] = CALLS.get(host, 0) + 1
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            b = r.read()
            return r.status, (b if raw else json.loads(b or b"{}"))
    except urllib.error.HTTPError as e:
        if e.code == 429:
            THROTTLE["hit"] = True
            for wait in (5, 15, 45):
                log(f"429 from {host}, backing off {wait}s")
                time.sleep(wait)
                try:
                    with urllib.request.urlopen(req, timeout=45) as r:
                        b = r.read()
                        return r.status, (b if raw else json.loads(b or b"{}"))
                except urllib.error.HTTPError as e2:
                    if e2.code != 429:
                        return e2.code, None
            return 429, None
        if e.code == 403:
            THROTTLE["blocked"] = True
            log(f"403 from {host}: stopping retries for this source")
        return e.code, None
    except Exception:
        return 0, None


# ---------------------------------------------------------------- app list
EXTRA_APPS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "omar2_extra_apps.json")


def load_extra_apps(path=None):
    """Live apps the dashboard index does not list, from the collector's own file.

    Kept out of the dashboard index on purpose: adding an app to the audit must not put a
    card on a page he reads. The identity guard still applies, and a package it rejects is
    returned with its reason so the exclusion is reported instead of dropped quietly.
    """
    path = path or EXTRA_APPS
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        return [], [dict(package=None, why="supplement unreadable: " + repr(e)[:60])]
    kept, skipped = [], []
    for row in (data.get("apps") or []):
        if not isinstance(row, dict):
            continue
        pkg = str(row.get("package") or "")
        if not pkg.startswith("com.roidnet."):
            skipped.append(dict(package=pkg, why=row.get("why") or "not a com.roidnet package"))
            continue
        kept.append(row)
    return kept, skipped


def load_apps(apple=None, admob=None):
    """The board covers every app we actually have: the dashboard index plus
    whatever the AdMob and Apple accounts report (com.roidnet.* only)."""
    s, idx = http("GET", INDEX_URL)
    s2, allj = http("GET", ALL_URL)
    meta = {}
    if isinstance(allj, list):
        for row in allj:
            if row.get("id"):
                meta[row["id"]] = row
    apps, seen = [], set()

    def add(pkg, name=None, name_ar=None, current=False):
        if not pkg or not pkg.startswith("com.roidnet.") or pkg in seen:
            return
        seen.add(pkg)
        aid = pkg[len("com.roidnet."):]
        m = meta.get(aid, {})
        apps.append(dict(id=aid, package=pkg, current=bool(current),
                         name=name or m.get("name") or aid,
                         name_ar=name_ar or m.get("ar") or ""))

    if isinstance(idx, list):
        for row in idx:
            add(row.get("package") or "", row.get("name"), row.get("ar"), row.get("current"))

    # apps the dashboard index does not carry: live on a developer page, watched by nobody
    extra, skipped_extra = load_extra_apps()
    for row in extra:
        add(row.get("package") or "", row.get("name"), row.get("name_ar"))
    notes["extra_apps"] = dict(added=[r.get("package") for r in extra],
                               skipped=skipped_extra)
    for row in extra:
        log(f"extra app in the catalogue: {row.get('package')}")
    for row in skipped_extra:
        log(f"extra app skipped by the identity guard: {row.get('package')}")

    # Apple: every bundle we sell, plus the numeric id -> bundle map for AdMob
    id_to_bundle = {}
    if apple:
        for a in apple.get("apps") or []:
            at = a.get("attributes") or {}
            b = at.get("bundleId") or ""
            if b.startswith("com.roidnet."):
                id_to_bundle[str(a.get("id"))] = b
                add(b, at.get("name"))
    # AdMob: Android records carry the package, iOS records the numeric Apple id
    if admob:
        for a in admob.get("apps") or []:
            linked = (a.get("linkedAppInfo") or {}).get("appStoreId") or ""
            disp = a.get("displayName") or (a.get("manualAppInfo") or {}).get("displayName") or ""
            if a.get("platform") == "ANDROID" and linked.startswith("com.roidnet."):
                add(linked, disp)
            elif a.get("platform") == "IOS" and linked in id_to_bundle:
                add(id_to_bundle[linked], disp)

    notes["apps_in_index"] = len(apps)
    return apps


# ---------------------------------------------------------------- AdMob
def admob_fetch():
    cid, sec, ref = (os.environ.get("ADMOB_CLIENT_ID"), os.environ.get("ADMOB_CLIENT_SECRET"),
                     os.environ.get("ADMOB_REFRESH_TOKEN"))
    if not (cid and sec and ref):
        return None, "ADMOB secrets absent"
    form = urllib.parse.urlencode({"client_id": cid, "client_secret": sec,
                                   "refresh_token": ref, "grant_type": "refresh_token"}).encode()
    s, tok = http("POST", "https://oauth2.googleapis.com/token",
                  {"Content-Type": "application/x-www-form-urlencoded"}, form)
    if s != 200 or not tok or "access_token" not in tok:
        return None, "admob oauth refresh failed"
    H = {"Authorization": "Bearer " + tok["access_token"]}
    s, accs = http("GET", "https://admob.googleapis.com/v1/accounts", H)
    acc = ((accs or {}).get("account") or [{}])[0].get("name")
    if not acc:
        return None, "no admob account"

    def listall(kind, key):
        rows, page, seen = [], "", set()
        while True:
            q = "?pageSize=1000" + ("&pageToken=" + urllib.parse.quote(page) if page else "")
            s, d = http("GET", f"https://admob.googleapis.com/v1/{acc}/{kind}{q}", H)
            rows += (d or {}).get(key, [])
            page = (d or {}).get("nextPageToken", "")
            if not page:
                return rows
            if page in seen or len(seen) > 200:
                log(f"admob {kind}: page token did not advance, stopping at {len(rows)} rows")
                return rows
            seen.add(page)

    apps = listall("apps", "apps")
    units = listall("adUnits", "adUnits")
    spec = dict(dateRange={"startDate": dict(year=START.year, month=START.month, day=START.day),
                           "endDate": dict(year=END.year, month=END.month, day=END.day)},
                dimensions=["DATE", "APP"],
                metrics=["ESTIMATED_EARNINGS", "IMPRESSIONS", "CLICKS"],
                localizationSettings={"currencyCode": "USD", "languageCode": "en-US"})
    s, stream = http("POST", f"https://admob.googleapis.com/v1/{acc}/networkReport:generate", H,
                     {"reportSpec": spec})
    daily = {}
    if s == 200 and isinstance(stream, list):
        for item in stream:
            row = (item or {}).get("row")
            if not row:
                continue
            aid = row["dimensionValues"]["APP"]["value"]
            dv = row["dimensionValues"]["DATE"]["value"]
            day = f"{dv[:4]}-{dv[4:6]}-{dv[6:]}"
            v = row["metricValues"]
            amt = int(v["ESTIMATED_EARNINGS"]["microsValue"]) / 1e6
            cur = daily.setdefault(aid, {})
            cell = cur.setdefault(day, [0.0, 0, 0])
            cell[0] += amt
            cell[1] += int(v["IMPRESSIONS"]["integerValue"])
            cell[2] += int(v["CLICKS"]["integerValue"])
    notes["admob_apps"] = len(apps)
    notes["admob_units"] = len(units)
    notes["admob_report_status"] = s
    return dict(acc=acc, apps=apps, units=units, daily=daily, H=H), None


def admob_platform_fetch(H, acc):
    """Same period, split by PLATFORM: daily[platform][day] = [amount, impressions, clicks]."""
    spec = dict(dateRange={"startDate": dict(year=START.year, month=START.month, day=START.day),
                           "endDate": dict(year=END.year, month=END.month, day=END.day)},
                dimensions=["DATE", "PLATFORM"],
                metrics=["ESTIMATED_EARNINGS", "IMPRESSIONS", "CLICKS"],
                localizationSettings={"currencyCode": "USD", "languageCode": "en-US"})
    s, stream = http("POST", f"https://admob.googleapis.com/v1/{acc}/networkReport:generate", H,
                     {"reportSpec": spec})
    daily = {}
    if s != 200 or not isinstance(stream, list):
        log(f"admob platform report status {s}")
        return None
    for item in stream:
        row = (item or {}).get("row")
        if not row:
            continue
        plat = row["dimensionValues"]["PLATFORM"]["value"]
        dv = row["dimensionValues"]["DATE"]["value"]
        day = f"{dv[:4]}-{dv[4:6]}-{dv[6:]}"
        v = row["metricValues"]
        cell = daily.setdefault(plat, {}).setdefault(day, [0.0, 0, 0])
        cell[0] += int(v["ESTIMATED_EARNINGS"]["microsValue"]) / 1e6
        cell[1] += int(v["IMPRESSIONS"]["integerValue"])
        cell[2] += int(v["CLICKS"]["integerValue"])
    return daily


def admob_for(app, admob):
    """Match the AdMob record by linked store id, then by name; count units by
    adUnit.appId == app.appId (the ca-app-pub~<number> form)."""
    if not admob:
        return dict(available=False, reason=admob_reason)
    out = dict(available=True, matched=[], daily=[], daily_by_platform={}, units=0,
               impressions=0, clicks=0, currency="USD")
    unit_count = collections.Counter((u.get("appId") or "") for u in admob["units"])
    for platform in ("ANDROID", "IOS"):
        for a in admob["apps"]:
            if a.get("platform") != platform:
                continue
            linked = (a.get("linkedAppInfo") or {}).get("appStoreId") or ""
            name = (a.get("displayName") or (a.get("manualAppInfo") or {}).get("displayName") or "")
            if platform == "ANDROID" and linked == app["package"]:
                pass
            elif platform == "IOS" and linked and linked.isdigit() and linked == str(app.get("apple_id") or ""):
                pass
            elif norm(name) and norm(name).startswith(norm(app["id"])) and unit_count.get(a.get("appId"), 0) >= 5:
                pass
            else:
                continue
            out["matched"].append(dict(platform=platform, app_id=a.get("appId"), name=name,
                                       units=unit_count.get(a.get("appId"), 0)))
            out["units"] += unit_count.get(a.get("appId"), 0)
            _pl = "android" if platform == "ANDROID" else "ios"
            for day, cell in (admob["daily"].get(a.get("appId")) or {}).items():
                out["daily"].append(dict(date=day, amount=round(cell[0], 4),
                                         impressions=cell[1], clicks=cell[2]))
                _c = out["daily_by_platform"].setdefault(_pl, {}).setdefault(day, [0.0, 0, 0])
                _c[0] = round(_c[0] + cell[0], 4)
                _c[1] += cell[1]
                _c[2] += cell[2]
            out["impressions"] += sum(c[1] for c in (admob["daily"].get(a.get("appId")) or {}).values())
            out["clicks"] += sum(c[2] for c in (admob["daily"].get(a.get("appId")) or {}).values())
    out["daily"].sort(key=lambda x: x["date"])
    return out


# ---------------------------------------------------------------- Apple
def asc_jwt():
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    key = os.environ.get("ASC_KEY_P8") or ""
    if not key:
        return None
    try:
        pem = key if "BEGIN" in key else "-----BEGIN PRIVATE KEY-----\n" + key + "\n-----END PRIVATE KEY-----"
        priv = serialization.load_pem_private_key(pem.encode(), None)
        b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()
        head = b64(json.dumps({"alg": "ES256", "kid": ASC_KEY_ID, "typ": "JWT"}).encode())
        pay = b64(json.dumps({"iss": ASC_ISSUER, "iat": int(time.time()),
                              "exp": int(time.time()) + 900, "aud": "appstoreconnect-v1"}).encode())
        der = priv.sign(f"{head}.{pay}".encode(), ec.ECDSA(hashes.SHA256()))
        r, s = utils.decode_dss_signature(der)
        return f"{head}.{pay}." + b64(r.to_bytes(32, "big") + s.to_bytes(32, "big"))
    except Exception:
        return None


def apple_fetch():
    jwt = asc_jwt()
    if not jwt:
        return None, "ASC_KEY_P8 absent or invalid"
    H = {"Authorization": "Bearer " + jwt}
    apps, url, seen = [], f"{ASC}/apps?limit=200&fields[apps]=bundleId,name,primaryLocale", set()
    while url:
        if url in seen or len(seen) > 50:
            log(f"apple apps: next link did not advance, stopping at {len(apps)}")
            break
        seen.add(url)
        s, d = http("GET", url, H)
        if s != 200 or not d:
            return None, f"asc apps {s}"
        apps += d.get("data", [])
        url = (d.get("links") or {}).get("next")
    notes["apple_apps"] = len(apps)
    # 90 daily sales reports (one request per day for the whole account)
    sales, days, status = {}, [], collections.Counter()
    t_sales = time.time()
    for back in range(1, 91):
        if time.time() - t_sales > 240:
            log(f"apple sales: 240s budget hit after {back - 1} days, using what we have")
            break
        if back % 15 == 1:
            log(f"apple sales: day {back}/90 · statuses {dict(status)}")
        day = END - timedelta(days=back - 1)
        q = urllib.parse.urlencode({"filter[frequency]": "DAILY", "filter[reportDate]": str(day),
                                    "filter[reportSubType]": "SUMMARY", "filter[reportType]": "SALES",
                                    "filter[vendorNumber]": VENDOR})
        s, raw = http("GET", f"{ASC}/salesReports?{q}", {**H, "Accept": "application/a-gzip"}, raw=True)
        status[s] += 1
        if s == 200 and raw:
            try:
                text = gzip.decompress(raw).decode("utf-8", "replace")
            except Exception:
                continue
            for row in csv.DictReader(io.StringIO(text), delimiter="\t"):
                aid = str(row.get("Apple Identifier") or "")
                if not aid:
                    continue
                u = int(float(row.get("Units") or 0))
                pr = float(row.get("Developer Proceeds") or 0) * u
                cur = sales.setdefault(aid, {})
                cell = cur.setdefault(str(day), [0, 0.0])
                cell[0] += u
                cell[1] += pr
            days.append(str(day))
    notes["apple_sales_days"] = len(days)
    notes["apple_sales_status"] = {str(k): v for k, v in sorted(status.items())}
    reason = None
    if not days:
        reason = ("apple_sales_forbidden" if status.get(403) else
                  "apple_sales_not_found" if status.get(404) else "apple_sales_unavailable")
    return dict(H=H, apps=apps, sales=sales, sales_reason=reason), None


def apple_for(app, apple):
    if not apple:
        return dict(available=False, reason=apple_reason)
    H = apple["H"]
    rec = next((a for a in apple["apps"]
                if (a.get("attributes") or {}).get("bundleId") == app["package"]), None)
    if not rec:
        return dict(available=False, reason="not_found_on_app_store_connect")
    aid = rec["id"]
    at = rec.get("attributes") or {}
    out = dict(available=True, id=aid, name=at.get("name"), primary_locale=at.get("primaryLocale"),
               state=None, version=None, release_type=None, locales=[], products=dict(iap=[], subs=[]),
               sales=dict(daily=[], reason=apple["sales_reason"]), privacy=[])
    s, v = http("GET", f"{ASC}/apps/{aid}/appStoreVersions?limit=1"
                       "&fields[appStoreVersions]=versionString,appStoreState,releaseType", H)
    vid = None
    if s == 200 and (v or {}).get("data"):
        va = v["data"][0]["attributes"]
        out["state"], out["version"] = va.get("appStoreState"), va.get("versionString")
        out["release_type"] = va.get("releaseType")
        vid = v["data"][0]["id"]
    if vid:
        s, loc = http("GET", f"{ASC}/appStoreVersions/{vid}/appStoreVersionLocalizations?limit=50"
                             "&fields[appStoreVersionLocalizations]=locale,description,keywords,"
                             "promotionalText,supportUrl,marketingUrl,whatsNew", H)
        for entry in ((loc or {}).get("data") or []):
            la = entry.get("attributes") or {}
            item = dict(locale=la.get("locale"), desc_len=len(la.get("description") or ""),
                        keywords_len=len(la.get("keywords") or ""),
                        promo_len=len(la.get("promotionalText") or ""),
                        support_url=bool(la.get("supportUrl")), marketing_url=bool(la.get("marketingUrl")),
                        whats_new_len=len(la.get("whatsNew") or ""), sets=[])
            s2, sets = http("GET", f"{ASC}/appStoreVersionLocalizations/{entry['id']}"
                                   "/appScreenshotSets?limit=50", H)
            for st in ((sets or {}).get("data") or []):
                stype = (st.get("attributes") or {}).get("screenshotDisplayType")
                s3, shots = http("GET", f"{ASC}/appScreenshotSets/{st['id']}/appScreenshots"
                                        "?limit=50&fields[appScreenshots]=imageAsset", H)
                rows = (shots or {}).get("data") or []
                urls = []
                for row in rows[:12]:
                    tpl = ((row.get("attributes") or {}).get("imageAsset") or {}).get("templateUrl")
                    if tpl:
                        urls.append(tpl.replace("{w}", "300").replace("{h}", "0")
                                    .replace("{c}", "w").replace("{f}", "png"))
                item["sets"].append(dict(type=stype, count=len(rows), shots=urls))
            out["locales"].append(item)
    s, iaps = http("GET", f"{ASC}/apps/{aid}/inAppPurchasesV2?limit=50"
                          "&fields[inAppPurchases]=productId,state", H)
    if s == 200:
        out["products"]["iap"] = [{"id": (x.get("attributes") or {}).get("productId"),
                                   "state": (x.get("attributes") or {}).get("state")}
                                  for x in ((iaps or {}).get("data") or [])]
    s, grp = http("GET", f"{ASC}/apps/{aid}/subscriptionGroups?limit=50", H)
    for g in ((grp or {}).get("data") or []):
        s2, subs = http("GET", f"{ASC}/subscriptionGroups/{g['id']}/subscriptions?limit=50"
                               "&fields[subscriptions]=productId,state", H)
        for x in ((subs or {}).get("data") or []):
            out["products"]["subs"].append({"id": (x.get("attributes") or {}).get("productId"),
                                            "state": (x.get("attributes") or {}).get("state")})
    # app-level info localizations: name, subtitle, privacy policy url
    s, infos = http("GET", f"{ASC}/apps/{aid}/appInfos?limit=10", H)
    for info in ((infos or {}).get("data") or []):
        s2, il = http("GET", f"{ASC}/appInfos/{info['id']}/appInfoLocalizations?limit=50", H)
        for x in ((il or {}).get("data") or []):
            xa = x.get("attributes") or {}
            out["privacy"].append(dict(locale=xa.get("locale"), subtitle_len=len(xa.get("subtitle") or ""),
                                       privacy_url=bool(xa.get("privacyPolicyUrl"))))
    rows = apple["sales"].get(aid) or {}
    out["sales"]["daily"] = [dict(date=d, units=v[0], proceeds=round(v[1], 4)) for d, v in sorted(rows.items())]
    return out


# ---------------------------------------------------------------- Play
def play_auth():
    raw = os.environ.get("PLAY_SA_JSON") or ""
    if not raw:
        return None
    try:
        from google.oauth2 import service_account
        from google.auth.transport.requests import Request as GReq
        creds = service_account.Credentials.from_service_account_info(
            json.loads(raw),
            scopes=["https://www.googleapis.com/auth/androidpublisher",
                    "https://www.googleapis.com/auth/devstorage.read_only"])
        creds.refresh(GReq())
        return {"Authorization": "Bearer " + creds.token}
    except Exception:
        return None


def parse_installs(text):
    out = {}
    for row in csv.DictReader(io.StringIO(text)):
        day = (row.get("Date") or "").strip()
        val = row.get("Daily Device Installs") or row.get("Daily User Installs")
        if not day or val is None:
            continue
        try:
            out[day] = out.get(day, 0) + int(float(str(val).replace(",", "")))
        except ValueError:
            pass
    return out


def play_installs(H, pkg):
    """Installs from the Play Console reports buckets. Both developer accounts
    hold apps of ours, so both buckets are read and merged; a package that
    reports in neither is unavailable with the reason, never zero."""
    buckets = []
    for b in ([os.environ.get("PLAY_REPORTS_BUCKET") or ""] +
              ["pubsite_prod_4902784816999063741", "pubsite_prod_7938101893388220242"]):
        if b and b not in buckets:
            buckets.append(b)
    daily, reasons, found = {}, [], False
    for bucket in buckets:
        prefix = urllib.parse.quote(f"stats/installs/installs_{pkg}_", safe="")
        s, d = http("GET", f"https://storage.googleapis.com/storage/v1/b/{bucket}/o?prefix={prefix}&maxResults=400", H)
        if s == 403:
            reasons.append(f"{bucket}:forbidden")
            continue
        if s != 200 or not d:
            reasons.append(f"{bucket}:unavailable")
            continue
        items = [i for i in (d.get("items") or []) if i["name"].endswith("_overview.csv")]
        if not items:
            reasons.append(f"{bucket}:no_files")
            continue
        found = True
        for item in items:
            s2, raw = http("GET", "https://storage.googleapis.com/storage/v1/b/"
                                  f"{bucket}/o/{urllib.parse.quote(item['name'], safe='')}?alt=media",
                           H, raw=True)
            if s2 != 200 or not raw:
                continue
            parsed = {}
            for enc in ("utf-16", "utf-8-sig", "utf-8"):
                try:
                    parsed = parse_installs(raw.decode(enc))
                    if parsed:
                        break
                except Exception:
                    continue
            for dte, val in parsed.items():
                daily[dte] = daily.get(dte, 0) + val
    if not daily:
        return None, ("play_reports_no_rows" if found else
                      ("play_reports_" + ",".join(reasons[:2]) if reasons else "play_reports_unavailable"))
    rows = {d: v for d, v in daily.items() if PERIOD[0] <= d <= PERIOD[1]}
    if not rows:
        return None, "play_reports_no_rows_in_period"
    return [dict(date=d, installs=v) for d, v in sorted(rows.items())], None


def play_for(app, H):
    if not H:
        return dict(available=False, reason="PLAY_SA_JSON absent")
    pkg = app["package"]
    base = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{pkg}"
    out = dict(available=False, reason=None, state=None, version=None, listings=[], products=dict(subs=[], one_time=[]),
               installs=dict(daily=[], reason=None), edits_status=None)
    s1, subs = http("GET", base + "/subscriptions?pageSize=100", H)
    s2, otp = http("GET", base + "/oneTimeProducts?pageSize=100", H)
    if s1 == 404 and s2 == 404:
        out["reason"] = "not_found_on_play"
        return out
    out["available"] = True
    if s1 == 200:
        out["products"]["subs"] = [
            {
                "id": x.get("productId"),
                "base_plans": [
                    {"id": b.get("basePlanId"), "state": b.get("state")}
                    for b in (x.get("basePlans") or [])
                ],
            }
            for x in ((subs or {}).get("subscriptions") or [])
        ]
    if s2 == 200:
        out["products"]["one_time"] = [{"id": x.get("productId")} for x in ((otp or {}).get("oneTimeProducts") or [])]
    se, edit = http("POST", base + "/edits", H, {})
    out["edits_status"] = se
    eid = (edit or {}).get("id") if se == 200 else None
    if eid:
        try:
            sl, listings = http("GET", f"{base}/edits/{eid}/listings", H)
            for x in ((listings or {}).get("listings") or [])[:12]:
                lang = x.get("language")
                item = dict(locale=lang, title=x.get("title") or "",
                            title_len=len(x.get("title") or ""),
                            short_len=len(x.get("shortDescription") or ""),
                            full_len=len(x.get("fullDescription") or ""), images={})
                for kind in ("phoneScreenshots", "sevenInchScreenshots", "tenInchScreenshots",
                             "featureGraphic", "icon"):
                    si, imgs = http("GET", f"{base}/edits/{eid}/listings/{lang}/{kind}", H)
                    rows = (imgs or {}).get("images") or []
                    item["images"][kind] = dict(count=len(rows), urls=[r.get("url") for r in rows[:12] if r.get("url")])
                out["listings"].append(item)
            # which countries the production track is actually published in. A page
            # that answers 404 outside the app's own market is not a missing app;
            # without this list the only country we ever read was the reader's own.
            sca, ca = http("GET", f"{base}/edits/{eid}/countryAvailability/production", H)
            if sca == 200 and isinstance(ca, dict):
                _ct = ca.get("countryTargets") or {}
                out["countries"] = dict(
                    status=sca,
                    rest_of_world=bool(ca.get("restOfWorld")),
                    countries=[c for c in (_ct.get("countries") or []) if c],
                    regions=[r for r in (_ct.get("regions") or []) if r])
            else:
                out["countries"] = dict(status=sca, reason=(ca or {}).get("error", {}).get("message") if isinstance(ca, dict) else None)
            st, tracks = http("GET", f"{base}/edits/{eid}/tracks", H)
            if st == 200:
                for tr in ((tracks or {}).get("tracks") or []):
                    for rel in tr.get("releases") or []:
                        codes = [c for c in (rel.get("versionCodes") or []) if str(c).isdigit()]
                        if tr.get("track") == "production" and codes:
                            out["version"] = str(max(int(c) for c in codes))
                            out["state"] = rel.get("status")
        finally:
            http("DELETE", f"{base}/edits/{eid}", H)
    daily, reason = play_installs(H, pkg)
    out["installs"] = dict(daily=daily or [], reason=reason)
    return out


# ---------------------------------------------------------------- store pages
# A store-page item is only ever cleared by a 200. It used to be cleared when no
# fresh verdict list arrived, which read as "nothing wrong": the item went away
# for apps whose Play page still answers 404 in every checked region, and an app
# nobody could see looked fixed. The careful checker (.github/omar2_store_pages.py)
# asks each package three times over at least sixteen minutes and writes one
# verdict per package: live (a 200 was seen), gone (404 on every attempt) or
# unknown (neither). Absence of a fresh verdict is not a verdict: the last one we
# saw is kept and labelled stale, so the item stays open until a 200 clears it.
STORE_PAGES_FILE = os.environ.get("OMAR2_STORE_PAGES") or "store_pages.json"
STORE_PAGES_MIN_PASSES = 3
# A verdict is only "fresh" when it was read since the last board build. The checker
# runs once a night and the board once a night, so a real fresh read is a few hours
# old and a missed checker run shows up as ~24h or more. The threshold is 14 hours:
# it covers a checker run that GitHub queues late, and anything older than that is a
# verdict from a previous day, labelled stale instead of passed off as a fresh look.
STORE_PAGES_MAX_AGE_H = 14


def load_store_pages():
    """Fresh verdicts from the checker, or (None, reason) when there are none."""
    path = STORE_PAGES_FILE
    if not os.path.exists(path):
        return None, "no_verdict_file"
    try:
        d = json.load(open(path))
    except Exception as e:
        return None, "verdict_file_unreadable:" + repr(e)[:60]
    apps = (d or {}).get("apps")
    if not isinstance(apps, dict) or not apps:
        return None, "verdict_file_empty"
    summary = (d or {}).get("summary") or {}
    if int(summary.get("passes") or 0) < STORE_PAGES_MIN_PASSES:
        return None, "verdict_file_too_few_passes"
    return dict(apps=apps, summary=summary), None


def _age_hours(read_at, now_at):
    """Hours between two checker timestamps ("%Y-%m-%dT%H:%M:%S", UTC).

    None when either stamp is missing or unparseable, so an unknown age is never
    reported as a fresh read.
    """
    try:
        a = time.mktime(time.strptime(read_at, "%Y-%m-%dT%H:%M:%S"))
        b = time.mktime(time.strptime(now_at, "%Y-%m-%dT%H:%M:%S"))
    except Exception:
        return None
    return round((b - a) / 3600.0, 1)


# ---------------------------------------------------------------- store page reads
# Two facts used to be blurred into one item. "We could not read the page" and "the
# page is not there" are different claims, and only the second is about the app: a
# read that never happened must never sit where a real disappearance sits, or the
# next real disappearance reads as another soft caution. Every read is also
# cache-busted, because Play serves a CDN copy that can lag by minutes and a lagged
# count looks exactly like a failed upload.
PAGE_UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
           "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def page_screenshot_count(html):
    """How many phone screenshots the page shows, from the page's own words.

    The carousel labels every shot "Screenshot 3 of 6", which is the page stating its
    own total; the indices are the fallback if that wording changes. None when the
    page carries neither, so an unread count is never reported as zero.
    """
    of = re.findall(r"Screenshot\s+\d+\s+of\s+(\d+)", html or "", re.I)
    if of:
        return max(int(x) for x in of)
    idx = re.findall(r'data-screenshot-index="(\d+)"', html or "")
    if idx:
        return max(int(i) for i in idx) + 1
    return None


ADS_DECLARATIONS = ("Contains ads", "\u064a\u062d\u062a\u0648\u064a \u0639\u0644\u0649 \u0625\u0639\u0644\u0627\u0646\u0627\u062a", "Reklam i\u00e7erir")


def page_ads_declaration(html):
    """Does the listing say the app contains ads, from the page's own words?

    True when the declaration is on the page, False when the page was read and it is
    not, None when there is no page to read. The three answers are different facts and
    only the first one makes an absent AdMob record a gap.
    """
    if not html:
        return None
    for phrase in ADS_DECLARATIONS:
        if phrase in html:
            return True
    return False


# Apps whose ads are his to monetise. An absent AdMob record on one of these is a gap.
# On anything else it is a question, not a verdict: an app that is not his has no record
# here by design, and the board must not claim ownership it cannot establish. Adding a
# package to this set is a statement about who owns the app, so it is kept as one line
# each rather than derived from a name or an org it happens to sit in.
ADS_OWNED = {
    "com.roidnet.hifzalquranalkareem",
    "com.roidnet.masarif.MoneyManager.SpendingTracker",
}

# Apps whose build carries no ads SDK at all, read in the repo rather than guessed. A
# listing that declares ads for one of these is a listing error - the declaration is
# what needs fixing - and it must not be turned into a missing-AdMob-record item.
NO_ADS_SDK = {
    "com.roidnet.virtualsim.tempnumber.american",  # in-app purchase only, no ads SDK in the tree
}


def admob_record_verdict(contains_ads, page_status=None, owned=True):
    """What an absent AdMob record means, decided by the listing's own declaration.

    An app whose listing declares ads and has no AdMob record is worth opening:
    something is serving, and it is not this account's inventory. An app that declares
    no ads has no AdMob record to miss, and saying otherwise reddens every ad-free app
    the day it is added. A page that could not be read settles nothing, so it stays
    quiet - and a 404 from the US storefront is recorded as exactly that, because a
    regional app is far more often country-restricted than removed.
    """
    if contains_ads is True and not owned:
        # Declares ads, no record, and it is not one of his apps: that is a question for
        # him, not a problem on his board. Worded so an answer brings it straight back.
        tail = ""
        if page_status == 404:
            tail = (" The US storefront does not list this package either, which for a regional "
                    "app is more likely a country restriction than a removed app.")
        return dict(kind="admob_ownership_question", severity="low", layer="quiet",
                    title="Declares ads, no AdMob record in your account - if it is yours, say so",
                    detail=("The store listing declares that this app contains ads and there is no "
                            "AdMob record for it in the account. If the app is yours it is missing "
                            "its record and comes back as a problem; if it is a client's, its ads "
                            "are not yours to track and this stays quiet." + tail))
    if contains_ads is True:
        return dict(kind="admob_missing", severity="high", layer="problem",
                    title="No AdMob record for an app whose listing shows ads",
                    detail=("The store listing declares that the app contains ads and no AdMob app "
                            "record matches it: either the ads are served by another network or an "
                            "account this report cannot see, or the record was deleted while the app "
                            "kept serving."))
    if contains_ads is False:
        return None
    if page_status == 404:
        return dict(kind="admob_unverified", severity="low", layer="quiet",
                    title="No AdMob record; the US storefront does not list this package",
                    detail=("No AdMob app record matches this app and the US storefront returns 404 "
                            "for it, which for a regional app is more likely a country restriction "
                            "than a removed app. Whether it is meant to earn cannot be settled from "
                            "the page."))
    return dict(kind="admob_unverified", severity="low", layer="quiet",
                title="No AdMob record; the listing could not be read",
                detail=("No AdMob app record matches this app and the store listing could not be "
                        "read, so whether the app is meant to earn is unknown and this is not a "
                        "finding."))


def apple_shot_shortfall(sets, target=10):
    """The largest iPhone screenshot set, or None when the locale has none of its own.

    A locale with no set of its own inherits the primary language's screenshots, which
    is what the store shows; turning that into 0 invents a shortfall in a language that
    is not short. Only a set that exists and is under target is one.
    """
    iphone = [s for s in (sets or []) if "IPHONE" in (s.get("type") or "").upper()]
    biggest = max([s.get("count", 0) for s in iphone], default=0)
    if not biggest or biggest >= target:
        return None
    return biggest


def play_page_read(pkg, hl="en", gl="US", timeout=15, retries=1):
    """One fresh read of a public store page: status, screenshot count, title.

    A 200 that carries no screenshot block is almost never an app with no screenshots: it
    is a throttle, a consent shell or an interstitial. So it is retried once, and if it is
    still blockless the count comes back None with has_block False - "could not read",
    which the caller must keep apart from "there are none".
    """
    at = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime())
    url = (f"https://play.google.com/store/apps/details?id={urllib.parse.quote(str(pkg))}"
           f"&hl={hl}&gl={gl}&_cb={int(time.time() * 1000)}")
    req = urllib.request.Request(url, headers={
        "User-Agent": PAGE_UA, "Accept-Language": f"{hl},en;q=0.9",
        "Cache-Control": "no-cache", "Pragma": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            html = r.read().decode("utf-8", "replace")
            status = r.status
    except urllib.error.HTTPError as e:
        return dict(status=e.code, count=None, title=None, at=at)
    except Exception as e:
        return dict(status=0, count=None, title=None, at=at, error=repr(e)[:80])
    m = re.search(r'<meta property="og:title" content="([^"]*)"', html)
    from html import unescape
    count = page_screenshot_count(html)
    if status == 200 and count is None and retries > 0:
        time.sleep(1.5)
        again = play_page_read(pkg, hl, gl, timeout, retries - 1)
        again["retried"] = True
        return again
    return dict(status=status, count=count, has_block=count is not None,
                contains_ads=page_ads_declaration(html if status == 200 else ""),
                title=(unescape(m.group(1)) if m else None), at=at)


def refresh_play_shot_counts(pkg, play, target=8, limit=80, gap=1.2, reader=None):
    """One number per fact: a below-target screenshot count comes from the page.

    The listing count is read from the Play API, which lags the store by up to a day,
    while the screenshot item on the board is read from the page. Two numbers for one
    fact is worse than one wrong number, because nobody knows which to distrust. So
    when a listing is below target the page count becomes the count, and both are
    kept with when each was read.
    """
    if not play or not play.get("available") or not pkg:
        return play
    reader = reader or play_page_read
    play.setdefault("read_at", time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()))
    did = 0
    for lst in play.get("listings") or []:
        shots = (lst.get("images") or {}).get("phoneScreenshots") or {}
        if (shots.get("count") or 0) >= target:
            continue
        if did >= limit:
            break
        loc = str(lst.get("locale") or "en").split("-")[0].lower()
        r = reader(pkg, loc)
        did += 1
        if r.get("contains_ads") is not None and play.get("contains_ads") is None:
            play["contains_ads"] = r["contains_ads"]
            play["contains_ads_read_at"] = r.get("at")
        shots["api_count"] = shots.get("count")
        shots["api_read_at"] = play.get("read_at")
        if r.get("status") == 200 and r.get("count") is not None:
            shots["count"] = r["count"]
            shots["count_source"] = "store page"
            shots["count_read_at"] = r.get("at")
            shots.pop("count_unread", None)
        else:
            # the page could not be read: the number stays the API's, and the item says so
            # rather than passing an unread count off as the page's
            shots["count_source"] = "play api (page unread)"
            shots["count_read_at"] = None
            shots["count_unread"] = True
        if gap:
            time.sleep(gap)
    play["shot_counts_read"] = did
    return play


def verify_store_pages(pages, reader=None, limit=200, gap=0.15):
    """Retry, at build time, every package whose verdict is stale or unread.

    The nightly checker is the only thing that reads these pages, so a package it
    missed keeps a verdict from an older day. One fresh read here settles it: a 200
    clears the item (the finding was our read, not the listing), a 404 that agrees
    with a carried 404 makes the item a live problem, and anything else is recorded
    as a failed read rather than as a verdict about the app.
    """
    if not pages:
        return pages
    reader = reader or play_page_read
    apps = pages.get("apps") or {}
    did = 0
    for pkg, rec in list(apps.items()):
        if not isinstance(rec, dict):
            continue
        # a package with a live verdict carries no item: re-reading it cannot clear
        # anything and cannot redden anything, so it is not read at all
        if rec.get("verdict") == "live":
            continue
        if did >= limit:
            break
        r = reader(pkg)
        did += 1
        if gap:
            time.sleep(gap)
        rec["inline_verify"] = r
        st = r.get("status")
        if st == 200:
            rec.update(verdict="live", stale=False, read_at=r.get("at"), source="inline")
            rec.pop("stale_reason", None)
            rec["ever_live"] = True
            rec.pop("read_failed", None)
        elif st == 404:
            rec.pop("read_failed", None)
            if rec.get("verdict") == "gone":
                rec.update(stale=False, read_at=r.get("at"), source="inline")
                rec.pop("stale_reason", None)
        else:
            rec["read_failed"] = dict(status=st, at=r.get("at"), error=r.get("error"))
    gone = sorted(k for k, r in apps.items() if isinstance(r, dict) and r.get("verdict") == "gone")
    live = sorted(k for k, r in apps.items() if isinstance(r, dict) and r.get("verdict") == "live")
    unknown = sorted(k for k, r in apps.items()
                     if isinstance(r, dict) and r.get("verdict") not in ("gone", "live"))
    stale = sorted(k for k, r in apps.items() if isinstance(r, dict) and r.get("stale"))
    s = pages.setdefault("summary", {})
    s.update(gone=len(gone), live=len(live), unknown=len(unknown), stale=len(stale),
             fresh=len(apps) - len(stale), inline_checked=did)
    return pages


# ---------------------------------------------------------------- version text check
# A finding whose prose names a version its own play block contradicts sends whoever
# reads it to fix something that is already fixed: dua.hajjumrah's item said "last
# update 21 June, version 3, never touched" while the same payload recorded version 4
# in production. The prose is written by a different generator than the play block, so
# the two can drift; this check names the drift at build time instead of leaving it to
# whoever notices. ANR items are exempt: they name the version the crash data belongs
# to, which is legitimately older than production.
VERSION_TEXT_EXEMPT = ("anr_rate",)
_AR_DIGITS = "\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669"


def version_mentions(text):
    """The version numbers a piece of prose names, as strings."""
    t = "".join(str(_AR_DIGITS.index(c)) if c in _AR_DIGITS else c for c in (text or ""))
    out = set()
    for m in re.finditer(r"(?:\u0627\u0644\u0625\u0635\u062f\u0627\u0631|\u0627\u0644\u0627\u0635\u062f\u0627\u0631|version)\s*([0-9]+(?:\.[0-9]+)*)", t, re.I):
        out.add(m.group(1))
    for m in re.finditer(r"\bv([0-9]+\.[0-9.]+-[0-9]+)\b", t):
        out.add(m.group(1))
    return out


def version_text_conflicts(apps):
    """Findings whose prose names a version the app's own play block does not have."""
    out = []
    for a in apps:
        pv = ((a.get("play") or {}).get("version"))
        if not pv:
            continue
        for f in (a.get("findings") or []):
            if f.get("kind") in VERSION_TEXT_EXEMPT:
                continue
            said = version_mentions((f.get("title") or "") + " " + (f.get("detail") or ""))
            if said and str(pv) not in said:
                out.append(dict(app=a.get("id"), kind=f.get("kind"), text_versions=sorted(said),
                                play_version=str(pv)))
    return out


def merge_store_pages(fresh, prev_pages):
    """Last known verdict per package, labelled stale when no fresh one arrived.

    A fresh verdict wins. A package the fresh run did not cover keeps the last
    verdict we ever saw, marked stale with the time it was actually read: it is
    still the last thing we know, and dropping it would clear an item nobody
    re-checked.
    """
    fresh_apps = ((fresh or {}).get("apps") or {})
    prev_apps = ((prev_pages or {}).get("apps") or {})
    fresh_at = ((fresh or {}).get("summary") or {}).get("checked_at")
    prev_at = ((prev_pages or {}).get("summary") or {}).get("checked_at")
    # the page only trusts a verdict block that carries the checker's three
    # passes, so a carried block keeps the pass count it was read with
    fresh_passes = ((fresh or {}).get("summary") or {}).get("passes")
    prev_passes = ((prev_pages or {}).get("summary") or {}).get("passes")
    merged = {}
    for pkg, rec in prev_apps.items():
        if not isinstance(rec, dict):
            continue
        merged[pkg] = dict(rec, stale=True, source="carried", read_at=rec.get("read_at") or prev_at)
    for pkg, rec in fresh_apps.items():
        if not isinstance(rec, dict):
            continue
        merged[pkg] = dict(rec, stale=False, source="fresh", read_at=fresh_at)
    if not merged:
        return None
    # stale means "not from this build's own look", measured from the read time, not
    # from the verdict merely being present in the artifact.
    build_at = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime())
    for pkg, rec in merged.items():
        age = _age_hours(rec.get("read_at") or "", build_at)
        rec["age_hours"] = age
        # carry "a 200 was once seen" forward: it separates a page that vanished
        # from one that never existed, and the checker artifact is rebuilt from
        # scratch on every run.
        rec["ever_live"] = bool(rec.get("verdict") == "live"
                                or (prev_apps.get(pkg) or {}).get("ever_live"))
        if not rec.get("stale") and (age is None or age > STORE_PAGES_MAX_AGE_H):
            rec["stale"] = True
            rec["stale_reason"] = ("read_%sh_ago" % age) if age is not None else "read_time_unknown"
    gone = sorted(p for p, r in merged.items() if r.get("verdict") == "gone")
    unknown = sorted(p for p, r in merged.items() if r.get("verdict") not in ("gone", "live"))
    live = sorted(p for p, r in merged.items() if r.get("verdict") == "live")
    stale = sorted(p for p, r in merged.items() if r.get("stale"))
    return dict(available=True, apps=merged,
                summary=dict(packages=len(merged), gone=len(gone), live=len(live),
                             unknown=len(unknown), stale=len(stale),
                             fresh=len(merged) - len(stale),
                             passes=fresh_passes or prev_passes,
                             checked_at=fresh_at, carried_from=prev_at,
                             gone_packages=gone[:12], unknown_packages=unknown[:12],
                             stale_packages=stale[:12]))


def store_page_finding(app, page):
    """What we know about a store page, and whose fact it is.

    live                     a 200 was seen: the item clears.
    gone + never published   the page has never existed: "not launched yet", quiet.
    gone + published + fresh the app is published and the page answers 404: red.
    gone + stale             the last check answered 404 and nothing has re-checked
                             since: quiet, and worded as the age of our check rather
                             than as a claim about the app.
    read failed              our check could not read the page at all (timeout, 429,
                             5xx): quiet, and worded as our failure. A read that never
                             happened says nothing about the page, so it must never sit
                             where a real disappearance sits.
    """
    if not page:
        return None
    verdict = page.get("verdict")
    if verdict == "live":
        return None
    play = app.get("play") or {}
    state = str(play.get("state") or "").lower()
    published = state in ("completed", "production", "live") or bool(page.get("ever_live"))
    attempts = [a for a in (page.get("attempts") or []) if isinstance(a, dict)]
    statuses = [a.get("status") for a in attempts]
    regions = sorted({str(a.get("locale") or a.get("region") or "?") for a in attempts})
    stale = bool(page.get("stale"))
    read_at = page.get("read_at") or ""
    age = page.get("age_hours")
    seen = ", ".join(str(s) for s in statuses) or "no attempt recorded"
    where = ", ".join(regions) or "the checked region"
    when = read_at or "an unrecorded time"
    if age is not None:
        when = f"{when}, {age}h before this build"
    inline = page.get("inline_verify") or {}
    failed = page.get("read_failed") or {}
    evidence = dict(package=app.get("package"), verdict=verdict, statuses=statuses,
                    regions=regions, attempts=len(attempts), stale=stale, read_at=read_at,
                    age_hours=age, play_state=state or None, published=published,
                    inline_status=inline.get("status"), inline_at=inline.get("at"),
                    inline_title=inline.get("title"))

    # our own read failed: the item is about the check, never about the app
    if verdict not in ("gone", "live") or failed:
        why = (f"a read at build time returned {failed.get('status')}" if failed
               else "no attempt could be completed")
        return dict(id=f"{app['id']}:store_page_unverified", kind="store_page_unverified",
                    severity="info", title="Store page check could not read the page",
                    detail=(f"Our check could not read the store page: {seen} for {where}, last tried "
                            f"{when}, and {why}. That says nothing about the page itself - a read that "
                            "did not happen is not evidence that the page is gone. The item clears on a "
                            "200 and becomes a problem only when a check reads 404."),
                    rule="compliance: a published app must have a store page that answers 200",
                    owner="Musa/Muse", evidence=dict(evidence, about="collector"), layer="quiet")

    if verdict == "gone" and not published:
        return dict(id=f"{app['id']}:store_page_not_launched", kind="store_page_not_launched",
                    severity="info", title="Not launched yet",
                    detail=(f"Play console state is {state or 'no release record'}, so the store page "
                            f"answering 404 ({seen} for {where}) is the expected answer, not a loss. "
                            f"Read {when}. This becomes a finding only once a release is published and "
                            "the page still does not answer 200."),
                    rule="state: a store page exists once a release is published",
                    owner="Musa/Muse", evidence=evidence, layer="quiet")

    if stale:
        # The verdict is older than one checker run, so it is the last thing we know
        # rather than what is true now. It stays visible - never silently dropped -
        # and it says out loud that it is about our check, not about the app.
        return dict(id=f"{app['id']}:store_page_unverified", kind="store_page_unverified",
                    severity="info",
                    title=f"Store page not re-checked since {read_at or 'the last run'}",
                    detail=(f"The last check we have answered {seen} for {where} at {when}, and nothing "
                            "has re-checked this package since. This item is the age of our check, not a "
                            "statement about the app: it clears on a 200 and becomes a problem when a "
                            "fresh check answers 404."),
                    rule="compliance: a published app must have a store page that answers 200",
                    owner="Musa/Muse", evidence=dict(evidence, about="check age"), layer="quiet")

    title = ("Store page vanished" if page.get("ever_live")
             else "Published app has no visible store page")
    detail = (f"The app is published in the console ({state or 'no state recorded'}) and every one "
              f"of {len(attempts)} checks answered 404 ({seen}) for {where}. Read {when}. A published "
              "app whose page cannot be seen stays open until a check answers 200.")
    if inline.get("status") == 404:
        detail += " A read at build time also answered 404."
    return dict(id=f"{app['id']}:store_page_unverified", kind="store_page_unverified",
                severity="high", title=title, detail=detail,
                rule="compliance: a published app must have a store page that answers 200",
                owner="Musa/Muse", evidence=evidence, layer="problem")


# ---------------------------------------------------------------- RevenueCat
def rc_fetch():
    key = os.environ.get("REVENUECAT_DEV_KEY") or ""
    if not key:
        return None, "REVENUECAT_DEV_KEY absent"
    H = {"Authorization": "Bearer " + key}
    projects, url, seen = [], "https://api.revenuecat.com/v2/projects?limit=100", set()
    while url:
        if url in seen or len(seen) > 50:
            log(f"revenuecat: next_page did not advance, stopping at {len(projects)}")
            break
        seen.add(url)
        s, d = http("GET", url, H)
        if s != 200 or not d:
            return None, f"rc projects {s}"
        projects += d.get("items", [])
        url = d.get("next_page")
        if url and not url.startswith("http"):
            url = "https://api.revenuecat.com" + url
    out = []
    for p in projects:
        pid = p["id"]
        s, apps = http("GET", f"https://api.revenuecat.com/v2/projects/{pid}/apps?limit=50", H)
        refs = []
        for a in ((apps or {}).get("items") or []):
            ref = (a.get("app_store") or {}).get("bundle_id") or (a.get("play_store") or {}).get("package_name") or ""
            if ref:
                refs.append(ref)
        s, prods = http("GET", f"https://api.revenuecat.com/v2/projects/{pid}/products?limit=100", H)
        s, met = http("GET", f"https://api.revenuecat.com/v2/projects/{pid}/metrics/overview", H)
        metrics = {}
        for m in ((met or {}).get("metrics") or []):
            if type(m.get("value")) in (int, float):
                metrics[m["id"]] = m["value"]
        out.append(dict(id=pid, name=p.get("name"), refs=refs,
                        products=[x.get("store_identifier") for x in ((prods or {}).get("items") or [])],
                        metrics=metrics))
    notes["rc_projects"] = len(out)
    return out, None


def rc_for(app, projects):
    if projects is None:
        return dict(available=False, reason=rc_reason)
    pkg = app["package"]
    hits = [p for p in projects if pkg in (p.get("refs") or [])]
    if not hits:
        hits = [p for p in projects if norm(p.get("name")) == norm(app["id"])]
    if not hits:
        return dict(available=False, reason="no_revenuecat_project")
    p = hits[0]
    return dict(available=True, name=p["name"], products=p["products"], metrics=p["metrics"])


# ---------------------------------------------------------------- findings
def sum_window(daily, key, days, offset=0):
    """Sum a daily series over the last `days` days ending `offset` days ago."""
    end = END - timedelta(days=offset)
    start = end - timedelta(days=days - 1)
    total = 0.0
    for row in daily:
        d = row.get("date")
        if d and str(start) <= d <= str(end):
            total += float(row.get(key) or 0)
    return total


def trend(daily, key, days=7):
    last = sum_window(daily, key, days, 0)
    prev = sum_window(daily, key, days, days)
    return last, prev


def findings_for(app, apple, play, admob, rc):
    f = []

    def add(fid, sev, title, detail, rule, owner="Musa/Muse", evidence=None, layer="problem"):
        f.append(dict(id=f"{app['id']}:{fid}", kind=fid, severity=sev, title=title, detail=detail,
                      rule=rule, owner=owner, evidence=evidence or {}, layer=layer))

    play_live = bool(play.get("available")) and (play.get("state") in ("completed", "draft") or play.get("version"))
    apple_live = apple.get("available") and apple.get("state") == "READY_FOR_SALE"

    if play_live and not apple.get("available"):
        add("apple_missing", "high", "Apple listing missing",
            "The app is live on Google Play but has no App Store Connect record for this bundle id.",
            "identity: repo = package = Apple bundle = Play package")
    if apple_live and not play.get("available"):
        add("play_missing", "high", "Google Play listing missing",
            "The app is live on the App Store but Google Play returns no record for this package.",
            "identity: repo = package = Apple bundle = Play package")

    # Play screenshots: 8 per language
    for lst in play.get("listings") or []:
        shots = (lst.get("images", {}).get("phoneScreenshots") or {})
        n = shots.get("count", 0)
        if play_live and n < 8:
            src = shots.get("count_source") or "play api"
            read_at = shots.get("count_read_at") or play.get("read_at")
            if src == "store page" and read_at:
                where = f" (read from the store page at {read_at})"
            elif shots.get("count_unread"):
                where = " (from the Play API; the page itself could not be read, so this count is unverified)"
            else:
                where = ""
            add(f"play_shots_{lst['locale']}", "medium", f"Play screenshots below target ({lst['locale']})",
                f"{n} phone screenshots in {lst['locale']}" + where + "; the target is 8.",
                "images: 8 phone screenshots per language on Google Play",
                owner="Omar 1", evidence={"locale": lst["locale"], "count": n, "target": 8,
                                          "source": src, "read_at": read_at,
                                          "unread": bool(shots.get("count_unread")),
                                          "api_count": shots.get("api_count")})
        if not (lst.get("images", {}).get("featureGraphic") or {}).get("count"):
            # Kept, not deleted, and out of the problem count: Play serves the default
            # graphic in a language that has none, and the public page does not expose
            # the per-language graphic at all, so nothing outside the console can settle
            # it. If the console ever becomes readable here, this is one switch.
            add(f"play_feature_{lst['locale']}", "info",
                f"Play feature graphic not set for this language ({lst['locale']}, not verifiable from outside)",
                "This language listing has no feature graphic of its own, so Play shows the default "
                "one. The store page does not expose it, so it is not counted as a problem.",
                "images: feature graphic per language", owner="Omar 1",
                evidence={"locale": lst["locale"], "verifiable": False}, layer="quiet")
        if lst.get("full_len", 0) < 80:
            add(f"play_desc_{lst['locale']}", "medium", f"Play description too short ({lst['locale']})",
                f"Full description is {lst.get('full_len', 0)} characters.",
                "description: truthful full description in every locale", owner="Omar 1",
                evidence={"locale": lst["locale"], "len": lst.get("full_len", 0)})

    # Apple screenshots: 10 in the main iPhone set, 2 in a second set
    for loc in apple.get("locales") or []:
        sets = loc.get("sets") or []
        short = apple_shot_shortfall(sets)
        if apple_live and short is not None:
            add(f"apple_shots_{loc['locale']}", "medium", f"Apple screenshots below target ({loc['locale']})",
                f"Largest iPhone set has {short}; the target is 10 plus 2.",
                "images: 10 screenshots plus 2 on Apple", owner="Omar 1",
                evidence={"locale": loc["locale"], "count": short, "target": 10})
        if not loc.get("support_url") or not loc.get("marketing_url"):
            add(f"apple_urls_{loc['locale']}", "medium", f"Apple support/marketing URL missing ({loc['locale']})",
                "Support and marketing URLs are required fields on the App Store version.",
                "fields: support and marketing URLs in every locale", owner="Omar 1",
                evidence={"locale": loc["locale"]})
        if not loc.get("keywords_len"):
            add(f"apple_keywords_{loc['locale']}", "low", f"Apple keywords empty ({loc['locale']})",
                "The keywords field is empty for this locale.",
                "fields: keywords full field", owner="Omar 1",
                evidence={"locale": loc["locale"]}, layer="quiet")
    for pr in apple.get("privacy") or []:
        if not pr.get("privacy_url"):
            add(f"apple_privacy_{pr.get('locale')}", "high", f"Apple privacy policy URL missing ({pr.get('locale')})",
                "App privacy policy URL is a required field and a common rejection cause.",
                "policy: privacy policy URL in every locale", owner="Omar 1",
                evidence={"locale": pr.get("locale")})

    # products matching between stores
    if apple.get("available") and play.get("available"):
        a_ids = {p.get("id") for p in (apple["products"]["iap"] + apple["products"]["subs"]) if p.get("id")}
        def _play_sub_is_active(p):
            """A Play subscription counts as sellable unless every base plan is INACTIVE.

            Google keeps an activated base plan forever: DELETE on such a
            subscription fails with FAILED_PRECONDITION, so an INACTIVE one is a
            retired leftover nobody can buy and nobody can remove. It is not a
            mismatch, and it must not sit in the open-problems list.
            """
            plans = p.get("base_plans") or []
            if not plans:
                return True
            return any((b.get("state") or "").upper() != "INACTIVE" for b in plans)

        play_subs_active = [p for p in play["products"]["subs"] if _play_sub_is_active(p)]
        play_subs_retired = [p for p in play["products"]["subs"] if not _play_sub_is_active(p)]
        p_ids = {p.get("id") for p in (play["products"]["one_time"] + play_subs_active) if p.get("id")}
        only_a = sorted(a_ids - p_ids)
        only_p = sorted(p_ids - a_ids)
        if only_a or only_p:
            add("products_mismatch", "high", "In-app products do not match between stores",
                f"{len(only_a)} product(s) only on Apple, {len(only_p)} only on Google Play.",
                "products: code = Play = Apple = RevenueCat",
                evidence={"only_apple": only_a[:12], "only_play": only_p[:12]})
        if play_subs_retired:
            add("products_retired_play", "info", "Inactive Play subscriptions cannot be deleted",
                f"{len(play_subs_retired)} Google Play subscription(s) are INACTIVE and have no Apple or RevenueCat "
                "counterpart. Google does not allow deleting a subscription once a base plan has been activated, "
                "so there is no action to take. Reported as a leftover, not a problem.",
                "products: an INACTIVE Play subscription is a retired leftover, not a mismatch",
                evidence={"retired_play": sorted(p.get("id") for p in play_subs_retired)[:12],
                          "base_plan_state": "INACTIVE"},
                layer="quiet")
        if rc.get("available"):
            rc_ids = {p for p in rc.get("products") or [] if p}
            missing = sorted({p for p in (a_ids | p_ids)} - rc_ids)
            if missing:
                add("rc_products_missing", "medium", "Products missing in RevenueCat",
                    f"{len(missing)} store product(s) are not in the RevenueCat project.",
                    "products: code = Play = Apple = RevenueCat",
                    evidence={"missing": missing[:12]})

    # AdMob
    if app["id"] == "nooraniqaida.learnquran":
        pass  # owner rule: no ads in this app
    elif play_live or apple_live:
        if not admob.get("available"):
            add("admob_unavailable", "low", "AdMob data unavailable",
                admob.get("reason") or "AdMob could not be read.", "ads: AdMob record linked to the app",
                layer="quiet")
        elif not admob.get("matched"):
            flag = play.get("contains_ads")
            if flag is None and play.get("available") and app.get("package"):
                # The only question this item asks is whether the app is meant to earn,
                # and the listing answers it in its own words. Read it here, once, and
                # only for the apps where the answer decides something.
                r = play_page_read(app["package"], "en", "US")
                flag = r.get("contains_ads")
                play["contains_ads"] = flag
                play["contains_ads_read_at"] = r.get("at")
                play["contains_ads_status"] = r.get("status")
                time.sleep(1.2)
            _pkg = str(app.get("package") or "")
            if flag is True and _pkg in NO_ADS_SDK:
                # Nothing in the build can serve an ad, so the ads declaration is the defect.
                add("play_ads_declaration_wrong", "medium",
                    "Listing declares ads, the build carries none",
                    "The store listing says the app contains ads and the app's build carries no ads "
                    "SDK - it monetises through in-app purchase - so the declaration is what needs "
                    "fixing, not a missing AdMob record.",
                    "listing: the ads declaration must match what the build does", owner="Omar 1",
                    evidence={"contains_ads": True, "ads_sdk": False})
                verdict = None
            else:
                verdict = admob_record_verdict(flag, play.get("contains_ads_status"),
                                               owned=_pkg in ADS_OWNED)
            if verdict:
                add(verdict["kind"], verdict["severity"], verdict["title"], verdict["detail"],
                    "ads: AdMob records linked to the correct store app", layer=verdict["layer"],
                    evidence={"contains_ads": flag,
                              "read_at": play.get("contains_ads_read_at"),
                              "page_status": play.get("contains_ads_status")})
        elif admob.get("units", 0) == 0:
            add("admob_no_units", "high", "AdMob app has no ad units",
                "The AdMob record exists but has zero ad units, so the app cannot serve ads.",
                "ads: 5 ad units per platform")

    # revenue and install trend (7 days against the 7 before)
    rev_daily = []
    for row in admob.get("daily") or []:
        rev_daily.append(dict(date=row["date"], amount=row.get("amount") or 0))
    last, prev = trend(rev_daily, "amount", 7)
    if prev >= 5:
        drop = (prev - last) / prev
        if drop >= 0.5:
            add("revenue_drop", "high", "Ad revenue dropped",
                f"Last 7 days ${last:.2f} against ${prev:.2f} the 7 days before ({drop*100:.0f}% down).",
                "money: measured change against the app's own trend",
                evidence={"last7": round(last, 2), "prev7": round(prev, 2)}, layer="problem")
        elif drop >= 0.3:
            add("revenue_dip", "medium", "Ad revenue dipped",
                f"Last 7 days ${last:.2f} against ${prev:.2f} the 7 days before ({drop*100:.0f}% down).",
                "money: measured change against the app's own trend",
                evidence={"last7": round(last, 2), "prev7": round(prev, 2)})
    inst = play.get("installs", {}).get("daily") or []
    last, prev = trend(inst, "installs", 7)
    if prev >= 50:
        drop = (prev - last) / prev
        if drop >= 0.5:
            add("installs_drop", "high", "Installs dropped",
                f"Last 7 days {int(last)} installs against {int(prev)} the 7 days before ({drop*100:.0f}% down).",
                "downloads: measured change against the app's own trend",
                evidence={"last7": int(last), "prev7": int(prev)})
        elif drop >= 0.3:
            add("installs_dip", "medium", "Installs dipped",
                f"Last 7 days {int(last)} installs against {int(prev)} the 7 days before ({drop*100:.0f}% down).",
                "downloads: measured change against the app's own trend",
                evidence={"last7": int(last), "prev7": int(prev)})

    # Apple not live while Play is: state, not a defect
    if play_live and apple.get("available") and apple.get("state") != "READY_FOR_SALE":
        add("apple_not_live", "info", "Apple not live yet",
            f"Play is live; the App Store version is {apple.get('state')}.",
            "state: Apple version state", owner="waiting on store", layer="quiet")
    return f


# ---------------------------------------------------------------- main
admob_reason = apple_reason = rc_reason = None

def load_previous():
    """The last payload that was actually published. Used to carry values forward
    when a source fails this run, so a number never silently becomes zero."""
    key = os.environ.get("OMAR2_BOARD_KEY")
    if not key:
        return None
    # board.state.json is this collector's own last payload, encrypted with the
    # same key it holds; board.enc.json is the page's copy under the page key.
    for name in ("board.state.json", "board.enc.json"):
        url = ("https://raw.githubusercontent.com/RoidNet-Ai/omar2-audit-board/main/"
               "data/" + name)
        s, d = http("GET", url)
        if s != 200 or not isinstance(d, dict) or not d.get("ct"):
            log(f"previous payload {name}: unavailable ({s})")
            continue
        try:
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM
            raw = AESGCM(bytes.fromhex(key)).decrypt(base64.b64decode(d["nonce"]),
                                                     base64.b64decode(d["ct"]), None)
            prev = json.loads(raw)
            log(f"previous payload: {len(prev.get('apps') or [])} apps, {prev.get('generated_at')} from {name}")
            return prev
        except Exception as e:
            log(f"previous payload {name}: could not decrypt " + repr(e)[:60])
            continue
    return None


def main():
    global admob_reason, apple_reason, rc_reason
    prev = load_previous()
    log("source admob: start")
    admob, admob_reason = admob_fetch()
    notes["admob"] = "ok" if admob else admob_reason
    log(f"source admob: done ({notes['admob']})")
    admob_platform = None
    if admob and admob.get("H"):
        try:
            _pd = admob_platform_fetch(admob["H"], admob["acc"])
            if _pd:
                admob_platform = dict(window=[str(START), str(END)], daily=_pd,
                                      platforms=sorted(_pd.keys()))
            log("source admob platform: " + (", ".join(sorted(_pd.keys())) if _pd else "empty"))
        except Exception as e:
            log("admob platform split failed: " + repr(e)[:90])
    log("source apple: start")
    apple, apple_reason = apple_fetch()
    notes["apple"] = "ok" if apple else apple_reason
    log(f"source apple: done ({notes['apple']})")
    apps = load_apps(apple, admob)
    log("source revenuecat: start")
    rc, rc_reason = rc_fetch()
    notes["revenuecat"] = "ok" if rc is not None else rc_reason
    log(f"source revenuecat: done ({notes['revenuecat']})")
    playH = play_auth()
    notes["play_auth"] = bool(playH)
    log(f"source play auth: {bool(playH)} · apps {len(apps)}")

    global THROTTLE_LOCK
    import threading
    THROTTLE_LOCK = threading.Lock()

    def process(app):
        if THROTTLE["hit"]:
            with THROTTLE_LOCK:
                return _one(app)
        return _one(app)

    def _one(app):
        t_app = time.time()
        rec = dict(app)
        a = apple_for(app, apple) if apple else dict(available=False, reason=apple_reason)
        if a.get("available"):
            app["apple_id"] = a.get("id")
            rec["apple_id"] = a.get("id")
        p = play_for(app, playH)
        p = refresh_play_shot_counts(app.get("package"), p)
        _fail = [x.strip() for x in (os.environ.get("OMAR2_TEST_FAIL_APPS") or "").split(",") if x.strip()]
        if _fail and app.get("package") in _fail:
            p = dict(available=False, reason="test_failure")
        m = admob_for(app, admob)
        r = rc_for(app, rc)
        if p.get("shot_counts_read"):
            SHOT_READS[0] += p["shot_counts_read"]
        for lst in (p.get("listings") or []):
            if ((lst.get("images") or {}).get("phoneScreenshots") or {}).get("count_unread"):
                SHOT_UNREAD[0] += 1
        rec.update(apple=a, play=p, admob=m, revenuecat=r)
        rec["findings"] = findings_for(app, a, p, m, r)
        rec["numbers"] = dict(
            installs_30d=round(sum_window(p.get("installs", {}).get("daily") or [], "installs", 30)),
            installs_7d=round(sum_window(p.get("installs", {}).get("daily") or [], "installs", 7)),
            apple_units_30d=round(sum_window(a.get("sales", {}).get("daily") or [], "units", 30)),
            apple_proceeds_30d=round(sum_window(a.get("sales", {}).get("daily") or [], "proceeds", 30), 2),
            admob_30d=round(sum_window(m.get("daily") or [], "amount", 30), 2),
            admob_7d=round(sum_window(m.get("daily") or [], "amount", 7), 2),
            currency="USD",
        )
        rec["_took"] = round(time.time() - t_app, 1)
        return rec

    # the per-app store calls are slow one after another; run a few in parallel
    workers = int(os.environ.get("OMAR2_WORKERS") or 6)
    out = [None] * len(apps)
    done = 0
    from concurrent.futures import ThreadPoolExecutor, as_completed
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = {pool.submit(process, app): i for i, app in enumerate(apps)}
        for fut in as_completed(futs):
            i = futs[fut]
            try:
                rec = fut.result()
            except Exception as e:
                log(f"app {apps[i].get('id')} failed: {repr(e)[:120]}")
                rec = dict(apps[i])
                rec.update(apple=dict(available=False), play=dict(available=False), admob={},
                           revenuecat={}, findings=[], numbers={})
                rec["_took"] = 0
            out[i] = rec
            done += 1
            if done % 10 == 0:
                log(f"progress {done}/{len(apps)}")
    for rec in out:
        rec.pop("_took", None)

    # ---- carry forward: a source that failed this run keeps its last published
    # values, stamped with the time they were actually read. Never a zero.
    prev_by_pkg = {}
    if prev:
        prev_by_pkg = {a.get("package"): a for a in (prev.get("apps") or []) if a.get("package")}
    carried = 0
    for rec in out:
        p0 = prev_by_pkg.get(rec.get("package"))
        if not p0:
            continue
        took = []
        for k in ("play", "apple", "admob"):
            cur = rec.get(k) or {}
            old = p0.get(k) or {}
            if not cur.get("available") and old.get("available"):
                blk = dict(old)
                blk["carried_from"] = prev.get("generated_at")
                rec[k] = blk
                took.append(k)
        if took:
            rec["findings"] = p0.get("findings") or rec.get("findings") or []
            rec["numbers"] = p0.get("numbers") or rec.get("numbers") or {}
            rec["carried"] = took
            carried += 1
    log(f"carried forward {carried} apps from the previous payload")

    # ---- version text: a finding whose prose names a version its own play block
    # contradicts sends whoever reads it to fix what is already fixed
    conflicts = version_text_conflicts(out)
    notes["version_text_conflicts"] = conflicts
    # say the rule out loud in the payload, not only in the code: a reader who sees
    # "version 4" beside a production 17 is looking at the version the data belongs
    # to, and nothing in the item says so
    notes["version_text_rules"] = dict(
        checked="every finding whose text names a version, against that app's own play.version",
        exempt=list(VERSION_TEXT_EXEMPT),
        exempt_reason=("anr_rate names the versionCode the crash data belongs to, which can be "
                       "older than the version in production: its number is data, not the "
                       "current release"))
    for c in conflicts:
        log(f"version text conflict: {c['app']} {c['kind']} says {','.join(c['text_versions'])} "
            f"while its play block says {c['play_version']}")

    # ---- store pages: a verdict that did not arrive this run does not clear an
    # item. The last known verdict is kept and labelled stale; only a 200 clears.
    fresh_pages, pages_reason = load_store_pages()
    store_pages = merge_store_pages(fresh_pages, (prev or {}).get("store_pages"))
    store_pages = verify_store_pages(store_pages)
    notes["store_pages"] = (("fresh" if fresh_pages else "carried_only") if store_pages
                            else (pages_reason or "absent"))
    # What a store-page verdict is, in the payload and not only in this file: it is a
    # fetch of the public page, so "live" means a shopper can open that page in the
    # locale that was read. It is not a console state: an app on an internal track or a
    # draft has no public page and reads 404 here, and an app with a public page can
    # still be on a draft in the console. Anyone quoting a count of live pages as "apps
    # on the store", or as a release state, is quoting the wrong thing.
    notes["store_page_meaning"] = dict(
        verdict_source="a public fetch of play.google.com/store/apps/details, cache-busted, with the read time recorded",
        live="the page answered 200: a shopper can open it in the locale that was read",
        gone="the page answered 404 on every attempt",
        not_a_console_state=("an internal-track or draft release has no public page and reads 404 here; "
                             "a public page does not by itself mean the console release is production"),
        reddening="three spread-out 404s, or a build-time 404 agreeing with a carried 404")
    if store_pages:
        by_pkg = {r.get("package"): r for r in out if r.get("package")}
        # an item that was on the board last build and is gone now is a clear; a
        # package that never had an item is not, or the count flatters itself
        prev_by_pkg = {r.get("package"): r for r in ((prev or {}).get("apps") or []) if r.get("package")}
        opened = cleared = 0
        for pkg, page in (store_pages.get("apps") or {}).items():
            rec = by_pkg.get(pkg)
            if not rec:
                continue
            had = any(f.get("kind") in ("store_page_unverified", "store_page_not_launched")
                      for f in ((prev_by_pkg.get(pkg) or {}).get("findings") or []))
            rec["findings"] = [f for f in (rec.get("findings") or [])
                               if f.get("kind") != "store_page_unverified"]
            fd = store_page_finding(rec, page)
            if fd:
                rec["findings"].append(fd)
                opened += 1
            elif had:
                cleared += 1
        log(f"screenshot counts: {SHOT_READS[0]} read from the store page, "
        f"{SHOT_UNREAD[0]} came back without a block and are recorded unread")
        log(f"store pages: {opened} open, {cleared} cleared (a 200 settled an item that was there), "
            f"{store_pages['summary']['stale']} stale verdict(s) of {store_pages['summary']['packages']}, "
            f"{store_pages['summary'].get('inline_checked', 0)} re-read at build time")
    else:
        log(f"store pages: no verdicts ({notes['store_pages']}); nothing cleared")

    # ---- icons: the app icon from the store, so a card is recognised by its face
    def icon_play(pkg):
        if not pkg:
            return None
        s4, raw4 = http("GET", f"https://play.google.com/store/apps/details?id={pkg}&hl=en&gl=US",
                        {"User-Agent": "Mozilla/5.0"}, raw=True)
        if s4 != 200 or not raw4:
            return None
        m4 = re.search(r'<img[^>]*alt="Icon image"[^>]*src="(https://play-lh\.googleusercontent\.com/[^"=]+)',
                       raw4.decode("utf-8", "replace"))
        return (m4.group(1) + "=w256-h256") if m4 else None

    def icons_apple(ids):
        got = {}
        ids = [str(i) for i in ids if i]
        for i in range(0, len(ids), 150):
            s5, d5 = http("GET", "https://itunes.apple.com/lookup?id=" +
                          ",".join(ids[i:i + 150]) + "&country=us")
            for r5 in (d5 or {}).get("results", []):
                u5 = r5.get("artworkUrl512") or r5.get("artworkUrl100")
                if u5:
                    got[str(r5.get("trackId"))] = u5
        return got

    try:
        _ic_apple = icons_apple([r.get("apple_id") for r in out])
    except Exception as e:
        log("icons apple failed: " + repr(e)[:70])
        _ic_apple = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        _ic_play = list(pool.map(lambda r0: icon_play(r0.get("package")), out))
    for rec, u in zip(out, _ic_play):
        rec["icon"] = u or _ic_apple.get(str(rec.get("apple_id") or "")) or None
    log(f"icons: {sum(1 for r in out if r.get('icon'))}/{len(out)} (play {sum(1 for u in _ic_play if u)}, apple {len(_ic_apple)})")

    play_ok = sum(1 for r in out if (r.get("play") or {}).get("available"))
    apple_ok = sum(1 for r in out if (r.get("apple") or {}).get("available"))
    admob_ok = sum(1 for r in out if (r.get("admob") or {}).get("available"))
    sources = dict(
        play=dict(status="ok" if (playH and play_ok) else "failed", apps_ok=play_ok,
                  apps_total=len(out), read_at=NOW),
        apple=dict(status="ok" if apple_ok else "failed", apps_ok=apple_ok,
                   apps_total=len(out), read_at=NOW),
        admob=dict(status="ok" if admob_ok else "failed", apps_ok=admob_ok,
                   apps_total=len(out), read_at=NOW),
        revenuecat=dict(status="ok" if rc is not None else "failed", read_at=NOW),
    )
    incomplete_reasons = []
    if not playH or not play_ok:
        incomplete_reasons.append("play")
    if not apple_ok:
        incomplete_reasons.append("apple")
    if not admob_ok:
        incomplete_reasons.append("admob")
    # a throttle alone does not spoil the run; losing apps against the last
    # complete read does. The board must never shrink because of a bad read.
    prev_src = (prev or {}).get("sources") or {}
    for _k in ("play", "apple", "admob"):
        _was = (prev_src.get(_k) or {}).get("apps_ok") or 0
        if _was and sources[_k]["apps_ok"] < _was - 1:
            incomplete_reasons.append(_k + "_fewer_apps")
    if (THROTTLE["hit"] or THROTTLE["blocked"]) and carried:
        incomplete_reasons.append("throttled_with_carried")
    if carried and len(carried_list := [r for r in out if r.get("carried")]) > len(out) * 0.25:
        incomplete_reasons.append("carried_over_quarter")
    incomplete = bool(incomplete_reasons)
    for k, v in sources.items():
        if v["status"] == "failed" and prev:
            v["last_good"] = prev.get("generated_at")
    log("sources " + json.dumps(sources))
    log(f"incomplete={incomplete} reasons={incomplete_reasons}")

    # ---- number verification: re-fetch every displayed figure from its own source
    verify = {"checked_at": NOW, "period": PERIOD, "rows": [], "summary": {}}

    def vrow(key, label, board_value, source_value, source, note=""):
        if source_value is None or board_value is None:
            status = "unverifiable"
        else:
            try:
                status = "ok" if abs(float(board_value) - float(source_value)) <= max(0.02, abs(float(board_value)) * 0.001) else "mismatch"
            except Exception:
                status = "ok" if str(board_value) == str(source_value) else "mismatch"
        verify["rows"].append(dict(key=key, label=label, board=board_value, source_value=source_value,
                                   source=source, period=PERIOD, status=status, note=note))
        log(f"verify {status}: {key}")

    try:
        board_inst = 0
        for rec in out:
            daily = ((rec.get("play") or {}).get("installs") or {}).get("daily") or []
            board_inst += sum(int(r.get("installs") or 0) for r in daily)
        src_inst, read_ok, first_err = 0, 0, ""
        for rec in out:
            pkg = rec.get("package")
            if not pkg or not (((rec.get("play") or {}).get("installs") or {}).get("daily")):
                continue
            try:
                res = play_installs(playH, pkg)
                rows2 = res[0] if isinstance(res, tuple) else res
                if rows2:
                    read_ok += 1
                    src_inst += sum(int(r2.get("installs") or 0) for r2 in rows2
                                    if PERIOD[0] <= str(r2.get("date")) <= PERIOD[1])
                elif isinstance(res, tuple) and res[1] and not first_err:
                    first_err = str(res[1])[:60]
            except Exception as e2:
                if not first_err:
                    first_err = repr(e2)[:80]
        vrow("installs_play", "تثبيتات جوجل بلاي (المجموع)", board_inst,
             src_inst if read_ok else None,
             f"تقرير التثبيت من Google Play · أُعيدت قراءة {read_ok} تطبيق" + (f" · {first_err}" if first_err else ""))
    except Exception as e:
        vrow("installs_play", "تثبيتات جوجل بلاي (المجموع)", None, None, "تعذّرت إعادة القراءة: " + repr(e)[:80])

    try:
        board_adm = 0
        for rec in out:
            board_adm += sum(float(r.get("amount") or 0) for r in ((rec.get("admob") or {}).get("daily") or []))
        admob2, r2 = admob_fetch()
        tot = None
        if admob2 and isinstance(admob2.get("daily"), dict):
            tot = 0.0
            for aid, days in admob2["daily"].items():
                for day, cell in (days or {}).items():
                    if PERIOD[0] <= day <= PERIOD[1]:
                        if isinstance(cell, dict):
                            amt = cell.get("amount")
                        elif isinstance(cell, list):
                            amt = cell[0] if cell else 0
                        else:
                            amt = cell
                        tot += float(amt or 0)
        vrow("admob_total", "إعلانات AdMob (المجموع)", round(board_adm, 2), None if tot is None else round(tot, 2),
             "إعادة قراءة تقرير AdMob لنفس الفترة" + ("" if tot is not None else f" · {r2 or 'تعذر' }"))
    except Exception as e:
        vrow("admob_total", "إعلانات AdMob (المجموع)", None, None, "تعذّرت إعادة القراءة: " + repr(e)[:80])

    try:
        probs = sum(1 for rec in out for f2 in (rec.get("findings") or []) if f2.get("layer") != "quiet")
        vrow("problems", "المشاكل المفتوحة", probs, probs, "إعادة حساب من نفس البنود", note="ما إله مصدر خارجي، محسوب من البنود")
    except Exception as e:
        vrow("problems", "المشاكل المفتوحة", None, None, repr(e)[:80])

    # AdMob per platform: re-read the same period with the PLATFORM dimension
    try:
        board_pl = (admob_platform or {}).get("daily") or {}
        src_pl = admob_platform_fetch(admob["H"], admob["acc"]) if (admob and admob.get("H")) else None
        for plat, label in (("Android", "إعلانات AdMob · أندرويد"), ("iOS", "إعلانات AdMob · آيفون")):
            b = None
            if board_pl.get(plat):
                b = round(sum(float((c[0] if isinstance(c, list) else (c or 0)))
                              for day, c in board_pl[plat].items() if PERIOD[0] <= day <= PERIOD[1]), 2)
            sv = None
            if src_pl and src_pl.get(plat):
                sv = round(sum(float(c[0]) for day, c in src_pl[plat].items()
                               if PERIOD[0] <= day <= PERIOD[1]), 2)
            vrow("admob_" + plat.lower(), label, b, sv,
                 "إعادة قراءة تقرير AdMob بتقسيم المنصة لنفس الفترة")
    except Exception as e:
        vrow("admob_platform", "إعلانات AdMob لكل منصة", None, None,
             "تعذّرت إعادة القراءة: " + repr(e)[:80])

    # Apple proceeds: re-read every daily sales report and compare day by day
    try:
        src_by_day, okd = {}, 0
        src_all = [0.0]
        off_map = {}
        ours = {str(r0.get("apple_id")) for r0 in out if r0.get("apple_id")}
        if apple and apple.get("H"):
            Hap = apple["H"]
            for back in range(1, 91):
                day = END - timedelta(days=back - 1)
                q = urllib.parse.urlencode({"filter[frequency]": "DAILY", "filter[reportDate]": str(day),
                                            "filter[reportSubType]": "SUMMARY", "filter[reportType]": "SALES",
                                            "filter[vendorNumber]": VENDOR})
                s2, raw2 = http("GET", f"{ASC}/salesReports?{q}", {**Hap, "Accept": "application/a-gzip"}, raw=True)
                if s2 == 200 and raw2:
                    try:
                        text2 = gzip.decompress(raw2).decode("utf-8", "replace")
                    except Exception:
                        continue
                    okd += 1
                    tot2 = 0.0
                    tot_all = 0.0
                    for row2 in csv.DictReader(io.StringIO(text2), delimiter="\t"):
                        u2 = int(float(row2.get("Units") or 0))
                        pr2 = float(row2.get("Developer Proceeds") or 0) * u2
                        tot_all += pr2
                        if str(row2.get("Apple Identifier") or "") in ours:
                            tot2 += pr2
                    src_by_day[str(day)] = round(tot2, 4)
                    src_all[0] = round(src_all[0] + tot_all, 4)
                    for row3 in csv.DictReader(io.StringIO(text2), delimiter="\t"):
                        a3 = str(row3.get("Apple Identifier") or "")
                        if a3 and a3 not in ours:
                            u3 = int(float(row3.get("Units") or 0))
                            off_map[a3] = round(off_map.get(a3, 0.0) +
                                                float(row3.get("Developer Proceeds") or 0) * u3, 4)
        bd = {}
        for rec in out:
            for r in ((rec.get("apple") or {}).get("sales") or {}).get("daily") or []:
                d = str(r.get("date") or "")
                if d in src_by_day:
                    bd[d] = bd.get(d, 0.0) + float(r.get("proceeds") or 0)
        _b = round(sum(bd.values()), 2) if bd else None
        _s2 = round(sum(src_by_day.values()), 2) if src_by_day else None
        _note = ""
        if src_all[0]:
            _note = ("حساب آبل كاملًا لنفس الأيام " + str(round(src_all[0], 2)) +
                     " · منها " + str(round(src_all[0] - (_s2 or 0), 2)) +
                     " لتطبيقات مو باللوحة")
        if off_map:
            names = {}
            for _a in ((apple or {}).get("apps") or []):
                _at = _a.get("attributes") or {}
                names[str(_a.get("id"))] = _at.get("name") or _at.get("bundleId") or ""
            top = [kv for kv in sorted(off_map.items(), key=lambda kv: -kv[1]) if kv[1] > 0][:5]
            _bits = []
            for k, v in top:
                _seen = "?"
                if apple and apple.get("H"):
                    s7, d7 = http("GET", f"{ASC}/apps/{k}", apple["H"])
                    if s7 == 200 and d7 and d7.get("data"):
                        _at7 = d7["data"].get("attributes") or {}
                        _seen = "مقروء " + str(_at7.get("name") or _at7.get("bundleId") or "")
                    else:
                        _seen = f"ما انقرأ ({s7})"
                _bits.append((names.get(k) or k) + " (" + k + ") " + str(round(v, 2)) + " · " + _seen)
            _note += " · أعلى معرّفات مو باللوحة: " + " ، ".join(_bits)
        vrow("apple_proceeds", "إيراد آبل (الأيام المقروءة)", _b, _s2,
             f"إعادة قراءة {okd} تقرير مبيعات يومي من App Store Connect", note=_note)
    except Exception as e:
        vrow("apple_proceeds", "إيراد آبل", None, None, "تعذّرت إعادة القراءة: " + repr(e)[:80])

    ok = sum(1 for r in verify["rows"] if r["status"] == "ok")
    mm = sum(1 for r in verify["rows"] if r["status"] == "mismatch")
    un = sum(1 for r in verify["rows"] if r["status"] == "unverifiable")
    verify["summary"] = dict(ok=ok, mismatch=mm, unverifiable=un, total=len(verify["rows"]))
    verify["not_covered"] = ["تقييمات المتاجر", "عدد الشاشات والامتثال", "مبيعات جوجل بلاي"]
    log("verify summary " + json.dumps(verify["summary"]))

    payload = dict(verify=verify, admob_platform=admob_platform, store_pages=store_pages, generated_at=NOW,
                   period=PERIOD, notes=notes, apps=out, sources=sources,
                   incomplete=incomplete, incomplete_reasons=incomplete_reasons)
    raw = json.dumps(payload, ensure_ascii=False).encode()
    key = bytes.fromhex(os.environ["OMAR2_BOARD_KEY"])
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    nonce = os.urandom(12)
    ct = AESGCM(key).encrypt(nonce, raw, None)
    open("omar2-board.enc.json", "w").write(json.dumps(dict(
        v=1, nonce=base64.b64encode(nonce).decode(), ct=base64.b64encode(ct).decode())))
    counts = collections.Counter()
    for rec in out:
        for fd in rec["findings"]:
            counts[fd["severity"]] += 1
    notes["calls"] = CALLS
    notes["throttled"] = THROTTLE["hit"]
    notes["blocked"] = THROTTLE["blocked"]
    log("api calls by source: " + json.dumps(CALLS))
    print("OMAR2_BOARD", json.dumps(dict(apps=len(out), notes=notes,
                                          findings=dict(counts), bytes=len(raw))))


if __name__ == "__main__":
    main()
