#!/usr/bin/env python3
"""Factory read-only collector. Runs in CI where store credentials already
live as secrets. Reads Play / Apple / AdMob / RevenueCat, builds
evidence-backed links + readings, encrypts the payload with a public key
(private key stays on the owner's machine) and writes
factory-payload.enc.json. Logs counts only, never finance or credentials.
A failing provider never blocks another; absence is reported, never zero.

App list is DERIVED, not fixed: seed overrides (known app_id<->package
pairs) + .github/factory_apps.json (worked apps pushed by the owner's
sync from the refreshed catalog and confirmed registry) + live discovery
from the accounts themselves (App Store Connect bundle ids, AdMob linked
store ids, RevenueCat project apps). A new app that exists in any
account appears on its own in the next daily run. Only confirmed,
evidence-backed links are emitted; ambiguous matches are skipped and
counted in notes, never guessed.
"""
import base64, collections, csv, gzip, io, json, os, re, time
import urllib.error, urllib.parse, urllib.request
from datetime import date, timedelta
from pathlib import Path

# Known app_id <-> package pairs where the suffix alone would be wrong
# (e.g. mealplangrocerylist -> com.roidnet.mealplan.grocerylist).
SEED = [["islamicquiz", "com.roidnet.islamicquiz"], ["asvabprep", "com.roidnet.asvabprep"], ["awscloudpractitioner", "com.roidnet.awscloudpractitioner"], ["bedtimestories", "com.roidnet.bedtimestories"], ["budgetplanner", "com.roidnet.budgetplanner"], ["home.cleaning.rotation", "com.roidnet.home.cleaning.rotation"], ["ielts", "com.roidnet.ielts"], ["mealplangrocerylist", "com.roidnet.mealplan.grocerylist"], ["nclexrn", "com.roidnet.nclexrn"], ["photo.pdf.scan", "com.roidnet.photo.pdf.scan"], ["pmpprep", "com.roidnet.pmpprep"], ["realestateprep", "com.roidnet.realestateprep"], ["satprep", "com.roidnet.satprep"], ["securityplusprep", "com.roidnet.securityplusprep"], ["travel.packinglist", "com.roidnet.travel.packinglist"], ["walkingplan", "com.roidnet.walkingplan"], ["anxietytoolkit", "com.roidnet.anxietytoolkit"], ["cdl", "com.roidnet.cdlprep"], ["citizen", "com.roidnet.citizenshiptest"], ["collage.arabic", "com.roidnet.collage.arabic"], ["dgsprep", "com.roidnet.dgsprep"], ["ehliyetsinav", "com.roidnet.ehliyetsinav"], ["ekpssprep", "com.roidnet.ekpssprep"], ["freelancecontracts", "com.roidnet.freelancecontracts"], ["hijri", "com.roidnet.agecalculator.hijri"], ["invoice", "com.roidnet.invoice"], ["jamiya", "com.roidnet.savingscircle.organizer"], ["kpssales", "com.roidnet.kpssales"], ["learnarabic", "com.roidnet.learnarabic"], ["migrainediary", "com.roidnet.migrainediary"], ["nooraniqaida.learnquran", "com.roidnet.nooraniqaida.learnquran"], ["series7series63", "com.roidnet.series7series63"], ["sleep", "com.roidnet.sleepsounds.whitenoise"], ["sleepresetcoach", "com.roidnet.sleepresetcoach"], ["smallbusinessdeductions", "com.roidnet.smallbusinessdeductions"], ["toddlerspeech", "com.roidnet.toddlerspeech"], ["turkishforarabic", "com.roidnet.turkishforarabic"], ["vape", "com.roidnet.quitvaping.vapefree"], ["visualschedule", "com.roidnet.visualschedule"], ["yds", "com.roidnet.yds"], ["ykstytdeneme", "com.roidnet.ykstytdeneme"], ["zakat", "com.roidnet.zakatcalculator"]]
PUBKEY = """-----BEGIN PUBLIC KEY-----
MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAmFVr20df5hYc5dzqiEQX
YORgFVl5v15ULOpzT36Oat9JruQ8/KuRAHMuk1Wi5e+DU4AOlOc90X8pBIRJ4Rji
le9kGn+x9asKZyYxDdpJMf6/PU2/fxmRhMSsVmzXHmF9tYjv9WhQPwxTvEpLxf21
0hIB+1kXztz0gXLZC52nw9El5CJ/aXBMEYjBow2pcBMttwl0H03uBGY+9CUZDLQC
1YZnEIbX++7fMbX7lgXduEgGWT6M0oloAno7mFYC9SB06cQz4gtEOgYBRUzlVSNf
dMIMVRBPOZbZcLw6msuCwh6RhJp5EtlvMP0rEf4D/GVorCzO7OF11LknVK3cUcRa
XQIDAQAB
-----END PUBLIC KEY-----"""
VENDOR = "91129713"
ASC_KEY_ID = "XNCL6YSP92"
ASC_ISSUER = "b2ce6a35-e81a-49bf-8d70-71266b8ae739"
END = date.today() - timedelta(days=1)
START = END - timedelta(days=89)  # last 90 complete days
PERIOD = (str(START), str(END))
NOW = int(time.time() * 1000)
norm = lambda s: re.sub(r"[^a-z0-9]+", "", (s or "").lower())
APP_ID_OK = re.compile(r"^[a-z0-9][a-z0-9._-]{0,119}$")
notes = {}

def http(method, url, headers=None, body=None, raw=False):
    data = None
    h = dict(headers or {})
    if body is not None:
        if isinstance(body, dict):
            data = json.dumps(body).encode(); h["Content-Type"] = "application/json"
        else:
            data = body
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            b = r.read()
            return r.status, (b if raw else json.loads(b or b"{}"))
    except urllib.error.HTTPError as e:
        return e.code, None
    except Exception:
        return 0, None

def reading(provider, account, source, data=None, error=None, currency=""):
    return dict(provider=provider, account_id=account, period_start=PERIOD[0],
                period_end=PERIOD[1], currency=currency, at=NOW, source=source,
                data=data, error=error)

def derive_apps(seed_pairs, discovered_packages):
    """Seed pairs win; discovered com.roidnet.* packages become apps with
    app_id = package suffix. Collisions (same app_id, other package, or
    same package under another app_id) are dropped and counted."""
    apps, by_pkg, dropped = [], {}, 0
    for app_id, pkg in seed_pairs:
        if app_id in {a for a, _ in apps} or pkg in by_pkg:
            continue
        apps.append([app_id, pkg]); by_pkg[pkg] = app_id
    known_ids = {a for a, _ in apps}
    for pkg in sorted(discovered_packages):
        if not pkg or not pkg.startswith("com.roidnet.") or pkg in by_pkg:
            continue
        app_id = pkg[len("com.roidnet."):]
        if not APP_ID_OK.match(app_id) or ".." in app_id or app_id in known_ids:
            dropped += 1
            continue
        apps.append([app_id, pkg]); by_pkg[pkg] = app_id; known_ids.add(app_id)
    return apps, dropped

def load_seed_file():
    path = os.environ.get("FACTORY_APPS_FILE") or str(
        Path(__file__).resolve().parent / "factory_apps.json")
    try:
        data = json.loads(Path(path).read_text())
        pairs = [[a, p] for a, p in data.get("apps", [])
                 if APP_ID_OK.match(a or "") and (p or "").startswith("com.roidnet.")]
        notes["seed_file_apps"] = len(pairs)
        return pairs
    except Exception:
        notes["seed_file_apps"] = 0
        return []

# ---------- AdMob ----------
def admob_fetch():
    body = urllib.parse.urlencode({
        "client_id": os.environ["ADMOB_CLIENT_ID"],
        "client_secret": os.environ["ADMOB_CLIENT_SECRET"],
        "refresh_token": os.environ["ADMOB_REFRESH_TOKEN"],
        "grant_type": "refresh_token"}).encode()
    s, d = http("POST", "https://oauth2.googleapis.com/token", body=body)
    tok = d["access_token"]; H = {"Authorization": "Bearer " + tok}
    s, d = http("GET", "https://admob.googleapis.com/v1/accounts", H)
    acc = d["account"][0]["name"]  # accounts/pub-...
    def listall(kind, key):
        rows, page = [], ""
        while True:
            q = "?pageSize=1000" + (("&pageToken=" + urllib.parse.quote(page)) if page else "")
            s, d = http("GET", f"https://admob.googleapis.com/v1/{acc}/{kind}{q}", H)
            rows += d.get(key, []); page = d.get("nextPageToken", "")
            if not page: return rows
    apps, units = listall("apps", "apps"), listall("adUnits", "adUnits")
    def dt(x): return dict(year=x.year, month=x.month, day=x.day)
    spec = dict(dateRange={"startDate": dt(START), "endDate": dt(END)},
                dimensions=["DATE", "APP"], metrics=["ESTIMATED_EARNINGS", "IMPRESSIONS", "CLICKS"],
                localizationSettings={"currencyCode": "USD", "languageCode": "en-US"})
    s, stream = http("POST", f"https://admob.googleapis.com/v1/{acc}/networkReport:generate",
                     H, {"reportSpec": spec})
    earn = {}
    if s == 200 and isinstance(stream, list):
        for item in stream:
            row = item.get("row") if isinstance(item, dict) else None
            if not row: continue
            aid = row["dimensionValues"]["APP"]["value"]
            dv = row["dimensionValues"]["DATE"]["value"]
            day = date(int(dv[:4]), int(dv[4:6]), int(dv[6:]))
            v = row["metricValues"]
            e = earn.setdefault(aid, dict(amount=0.0, impressions=0, clicks=0,
                windows={str(w): dict(amount=0.0, impressions=0, clicks=0) for w in (7, 30, 90)},
                daily={}))
            amt = int(v["ESTIMATED_EARNINGS"]["microsValue"]) / 1e6
            imp = int(v["IMPRESSIONS"]["integerValue"]); clk = int(v["CLICKS"]["integerValue"])
            e["amount"] += amt; e["impressions"] += imp; e["clicks"] += clk
            e["daily"][str(day)] = e["daily"].get(str(day), 0.0) + amt
            for w in (7, 30, 90):
                if day > END - timedelta(days=w):
                    ww = e["windows"][str(w)]
                    ww["amount"] += amt; ww["impressions"] += imp; ww["clicks"] += clk
    notes["admob_apps"] = len(apps); notes["admob_earn_rows"] = len(earn)
    for e in earn.values(): e["daily"] = [dict(date=k, amount=v) for k, v in sorted(e["daily"].items())]
    discovered = {(a.get("linkedAppInfo") or {}).get("appStoreId") or ""
                  for a in apps if a.get("platform") == "ANDROID"}
    return dict(acc=acc, apps=apps, units=units, earn=earn,
                discovered={p for p in discovered if p.startswith("com.roidnet.")})

def admob_emit(out, APPS, f):
    acc, apps, earn = f["acc"], f["apps"], f["earn"]
    byapp = collections.Counter(u.get("appId") for u in f["units"])
    for app_id, pkg in APPS:
        if app_id == "nooraniqaida.learnquran":
            out[app_id]["links"].append(dict(provider="admob", account_id=acc,
                status="not_applicable", platform="", scope="app",
                evidence="owner rule: no ads in this app", verified_at=NOW))
            continue
        for platform in ("ANDROID", "IOS"):
            cands = []
            for a in apps:
                if a.get("platform") != platform: continue
                lnk = a.get("linkedAppInfo") or {}; man = a.get("manualAppInfo") or {}
                name = a.get("displayName") or man.get("displayName") or lnk.get("displayName") or ""
                store = lnk.get("appStoreId") or ""
                ev = None
                if platform == "ANDROID" and store == pkg:
                    ev = "admob linkedAppInfo.appStoreId == package"
                elif norm(name).startswith(norm(app_id)) and byapp.get(a["appId"], 0) >= 5:
                    ev = "admob manual record name matches app, 5+ units"
                if ev: cands.append((a, ev))
            if len(cands) != 1:
                if cands: notes[f"admob_ambig_{app_id}_{platform}"] = len(cands)
                continue
            a, ev = cands[0]
            out[app_id]["links"].append(dict(provider="admob", account_id=acc,
                external_id=a["appId"],
                platform=platform.lower(), scope="app", status="confirmed",
                evidence=ev, verified_at=NOW))
            e = earn.get(a["appId"])
            out[app_id]["readings"].append(reading(
                "AdMob", acc, "admob-network-report",
                data=dict(platform=platform.lower(), **e) if e else None,
                error=None if e else "no_rows", currency="USD"))

# ---------- Apple ----------
def apple_fetch():
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    key = serialization.load_pem_private_key(os.environ["ASC_KEY_P8"].encode(), None)
    def b64(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
    head = b64(json.dumps({"alg": "ES256", "kid": ASC_KEY_ID, "typ": "JWT"}).encode())
    pay = b64(json.dumps({"iss": ASC_ISSUER, "iat": int(time.time()),
                          "exp": int(time.time()) + 900,
                          "aud": "appstoreconnect-v1"}).encode())
    sig = key.sign(f"{head}.{pay}".encode(), ec.ECDSA(hashes.SHA256()))
    r, s_ = utils.decode_dss_signature(sig)
    jwt = f"{head}.{pay}." + b64(r.to_bytes(32, "big") + s_.to_bytes(32, "big"))
    H = {"Authorization": "Bearer " + jwt}
    base = "https://api.appstoreconnect.apple.com/v1"
    apps, url = [], f"{base}/apps?limit=200&fields[apps]=bundleId,name"
    while url:
        s, d = http("GET", url, H)
        if s != 200: raise RuntimeError(f"asc apps {s}")
        apps += d["data"]; url = (d.get("links") or {}).get("next")
    notes["apple_apps"] = len(apps)
    sales, sales_days, sales_status = {}, [], collections.Counter()
    for back in range(1, 91):
        day = END - timedelta(days=back - 1)
        q = urllib.parse.urlencode({"filter[frequency]": "DAILY",
            "filter[reportDate]": str(day), "filter[reportSubType]": "SUMMARY",
            "filter[reportType]": "SALES", "filter[vendorNumber]": VENDOR})
        # ASC salesReports requires the gzip Accept header; without it
        # every day returns 406 (verified 2026-12-19).
        s, raw = http("GET", f"{base}/salesReports?{q}",
                      {**H, "Accept": "application/a-gzip"}, raw=True)
        sales_status[s] += 1
        if s == 200 and raw:
            text = gzip.decompress(raw).decode("utf-8", "replace")
            for row in csv.DictReader(io.StringIO(text), delimiter="\t"):
                aid = str(row.get("Apple Identifier") or "")
                agg = sales.setdefault(aid, dict(units=0, proceeds=0.0, day=str(day),
                    windows={str(w): dict(units=0, proceeds=0.0) for w in (7, 30, 90)}))
                u = int(float(row.get("Units") or 0))
                pr = float(row.get("Developer Proceeds") or 0) * u
                agg["units"] += u; agg["proceeds"] += pr
                for w in (7, 30, 90):
                    if day > END - timedelta(days=w):
                        agg["windows"][str(w)]["units"] += u
                        agg["windows"][str(w)]["proceeds"] += pr
            sales_days.append(str(day))
    notes["apple_sales_days"] = len(sales_days)
    notes["apple_sales_apps"] = len(sales)
    notes["apple_sales_status"] = {str(k): v for k, v in sorted(sales_status.items())}
    # Precise reason when the sales report returns nothing: the dashboard
    # shows this instead of a bare "unavailable".
    reason = None
    if not sales_days:
        if sales_status.get(403): reason = "apple_sales_forbidden"
        elif sales_status.get(404): reason = "apple_sales_not_found"
        else: reason = "apple_sales_unavailable"
    discovered = {a["attributes"]["bundleId"] for a in apps
                  if (a["attributes"].get("bundleId") or "").startswith("com.roidnet.")}
    return dict(H=H, base=base, apps=apps, sales=sales,
                sales_days=len(sales_days), sales_reason=reason,
                discovered=discovered)

def apple_emit(out, APPS, f):
    by_bundle = {a["attributes"]["bundleId"]: a for a in f["apps"]}
    for app_id, pkg in APPS:
        a = by_bundle.get(pkg) or next((x for b, x in by_bundle.items()
                                        if norm(b) == norm(pkg)), None)
        if not a: continue
        aid = a["id"]
        out[app_id]["bundle"] = a["attributes"]["bundleId"]
        out[app_id]["links"].append(dict(provider="apple", account_id="asc",
            external_id=aid, platform="ios", scope="app", status="confirmed",
            evidence="asc bundleId match", verified_at=NOW))
        s, d = http("GET", f"{f['base']}/apps/{aid}/appStoreVersions?limit=1"
                           "&fields[appStoreVersions]=versionString,appStoreState", f["H"])
        state = version = None
        localizations = []
        if s == 200 and d.get("data"):
            at = d["data"][0]["attributes"]
            state, version = at.get("appStoreState"), at.get("versionString")
            vid = d["data"][0]["id"]
            s3, loc = http("GET", f"{f['base']}/appStoreVersions/{vid}"
                           "/appStoreVersionLocalizations?limit=50"
                           "&fields[appStoreVersionLocalizations]=locale", f["H"])
            if s3 == 200:
                for entry in (loc or {}).get("data", []):
                    locale = (entry.get("attributes") or {}).get("locale")
                    images = 0
                    previews = []
                    s4, sets = http("GET", f"{f['base']}/appStoreVersionLocalizations/"
                                    f"{entry['id']}/appScreenshotSets?limit=50", f["H"])
                    if s4 == 200:
                        for st in (sets or {}).get("data", []):
                            s5, shots = http("GET", f"{f['base']}/appScreenshotSets/"
                                             f"{st['id']}/appScreenshots?limit=50", f["H"])
                            if s5 == 200:
                                rows = (shots or {}).get("data", [])
                                images += len(rows)
                                for row in rows:
                                    at = row.get("attributes") or {}
                                    tpl = (at.get("imageAsset") or {}).get("templateUrl")
                                    if tpl and len(previews) < 24:
                                        # Public Apple CDN preview; the
                                        # dashboard allowlists mzstatic only.
                                        url = (tpl.replace("{w}", "400")
                                               .replace("{h}", "0")
                                               .replace("{c}", "bb")
                                               .replace("{f}", "png"))
                                        previews.append(dict(
                                            kind=(st.get("attributes") or {})
                                            .get("screenshotDisplayType") or "iphone",
                                            url=url))
                    if locale:
                        localizations.append(dict(locale=locale, images=images, shots=previews))
        # Products programmatically: subscription groups' subscriptions +
        # one-time in-app purchases, counts and ids only.
        sub_ids, iap_ids = [], []
        s6, groups = http("GET", f"{f['base']}/apps/{aid}/subscriptionGroups?limit=50", f["H"])
        if s6 == 200:
            for g in (groups or {}).get("data", []):
                s7, subs = http("GET", f"{f['base']}/subscriptionGroups/{g['id']}"
                                "/subscriptions?limit=50"
                                "&fields[subscriptions]=productId,state", f["H"])
                if s7 == 200:
                    sub_ids += [(x.get("attributes") or {}).get("productId")
                                for x in (subs or {}).get("data", [])]
        s8, iaps = http("GET", f"{f['base']}/apps/{aid}/inAppPurchasesV2?limit=50"
                        "&fields[inAppPurchases]=productId,state", f["H"])
        if s8 == 200:
            iap_ids = [(x.get("attributes") or {}).get("productId")
                       for x in (iaps or {}).get("data", [])]
        products = dict(subscriptions=len([x for x in sub_ids if x]),
                        one_time=len([x for x in iap_ids if x]),
                        total=len([x for x in sub_ids + iap_ids if x]),
                        ids=[x for x in sub_ids + iap_ids if x][:30])
        sales = f["sales"].get(aid)
        if sales is None and f["sales_days"] >= 85:
            # Reports returned for (nearly) every day and this app has no
            # row: a real zero from the source, not an invented one.
            sales = dict(units=0, proceeds=0.0,
                         windows={str(w): dict(units=0, proceeds=0.0)
                                  for w in (7, 30, 90)})
        out[app_id]["readings"].append(reading("Apple", "asc", "app-store-connect",
            data=dict(state=state, version=version, products=products,
                      localizations=localizations, sales=sales,
                      sales_unavailable_reason=None if sales else f["sales_reason"])))

# ---------- Play ----------
def parse_installs_csv(text):
    """Play installs overview CSV -> {date: daily device installs}."""
    out = {}
    for row in csv.DictReader(io.StringIO(text)):
        day = (row.get("Date") or "").strip()
        val = row.get("Daily Device Installs") or row.get("Daily User Installs")
        if not day or val is None: continue
        try: out[day] = out.get(day, 0) + int(float(str(val).replace(",", "")))
        except ValueError: continue
    return out

def play_downloads(H, pkg):
    """Installs from the Play Console reports bucket (GCS). Without the
    bucket name the reason is explicit; nothing is invented."""
    bucket = os.environ.get("PLAY_REPORTS_BUCKET") or ""
    if not bucket:
        return None, "play_reports_bucket_not_configured"
    prefix = urllib.parse.quote(f"stats/installs/installs_{pkg}_", safe="")
    s, d = http("GET", f"https://storage.googleapis.com/storage/v1/b/{bucket}"
                       f"/o?prefix={prefix}", H)
    if s == 403: return None, "play_reports_forbidden"
    if s != 200 or not d: return None, "play_reports_unavailable"
    daily = {}
    for item in (d.get("items") or []):
        if "_overview.csv" not in item["name"]: continue
        s2, raw = http("GET", "https://storage.googleapis.com/storage/v1/b/"
                              f"{bucket}/o/{urllib.parse.quote(item['name'], safe='')}?alt=media",
                       H, raw=True)
        if s2 != 200 or not raw: continue
        for enc in ("utf-16", "utf-8-sig"):
            try:
                parsed = parse_installs_csv(raw.decode(enc)); break
            except Exception:
                parsed = {}
        daily.update(parsed)
    rows = {d: v for d, v in daily.items() if PERIOD[0] <= d <= PERIOD[1]}
    if not rows: return None, "play_reports_no_rows"
    windows = {str(w): dict(units=sum(v for d, v in rows.items()
                                      if d > str(END - timedelta(days=w))))
               for w in (7, 30, 90)}
    return dict(count=sum(rows.values()), windows=windows), None

def play_emit(out, APPS):
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request as GReq
    info = json.loads(os.environ["PLAY_SA_JSON"])
    creds = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/androidpublisher",
                      "https://www.googleapis.com/auth/devstorage.read_only"])
    creds.refresh(GReq())
    H = {"Authorization": "Bearer " + creds.token}
    ok = dl_ok = 0
    for app_id, pkg in APPS:
        base = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{pkg}"
        s1, subs = http("GET", base + "/subscriptions?pageSize=100", H)
        s2, otp = http("GET", base + "/oneTimeProducts?pageSize=100", H)
        if s1 == 200 or s2 == 200:
            ok += 1
            localizations, version, track_state = [], None, "reported"
            se, edit = http("POST", base + "/edits", H, {})
            edit_id = (edit or {}).get("id") if se == 200 else None
            if edit_id:
                try:
                    sl, listings = http("GET", f"{base}/edits/{edit_id}/listings", H)
                    langs = [x.get("language") for x in (listings or {}).get("listings", [])] if sl == 200 else []
                    for lang in [x for x in langs if x][:10]:
                        images = 0
                        shots = []
                        for kind in ("phoneScreenshots", "sevenInchScreenshots",
                                     "tenInchScreenshots", "featureGraphic", "icon"):
                            si, imgs = http("GET", f"{base}/edits/{edit_id}/listings/"
                                            f"{lang}/{kind}", H)
                            if si == 200:
                                rows = (imgs or {}).get("images", [])
                                images += len(rows)
                                for row in rows:
                                    if row.get("url") and len(shots) < 24:
                                        shots.append(dict(kind=kind,
                                                          url=row["url"]))
                        localizations.append(dict(locale=lang, images=images, shots=shots))
                    st_, tracks = http("GET", f"{base}/edits/{edit_id}/tracks", H)
                    if st_ == 200:
                        for tr in (tracks or {}).get("tracks", []):
                            for rel in tr.get("releases", []):
                                if rel.get("versionCodes"):
                                    version = str(max(int(c) for c in rel["versionCodes"]
                                                      if str(c).isdigit()))
                                    track_state = rel.get("status") or track_state
                finally:
                    http("DELETE", f"{base}/edits/{edit_id}", H)
            downloads, dl_reason = play_downloads(H, pkg)
            if downloads: dl_ok += 1
            out[app_id]["links"].append(dict(provider="play", account_id="play",
                external_id=pkg, platform="android", scope="app", status="confirmed",
                evidence="androidpublisher products readable for package",
                verified_at=NOW))
            out[app_id]["readings"].append(reading("Play", "play", "androidpublisher",
                data=dict(state=track_state, version=version,
                          localizations=localizations,
                          products=dict(
                              subscriptions=len((subs or {}).get("subscriptions", [])) if s1 == 200 else None,
                              one_time=len((otp or {}).get("oneTimeProducts", [])) if s2 == 200 else None,
                              total=(len((subs or {}).get("subscriptions", [])) if s1 == 200 else 0)
                                    + (len((otp or {}).get("oneTimeProducts", [])) if s2 == 200 else 0),
                              ids=([x.get("productId") for x in (subs or {}).get("subscriptions", [])]
                                   + [x.get("productId") for x in (otp or {}).get("oneTimeProducts", [])])[:30]),
                          downloads=downloads, downloads_unavailable_reason=dl_reason)))
        else:
            out[app_id]["readings"].append(reading("Play", "play", "androidpublisher",
                error="not_found" if s1 == 404 else "unavailable"))
    notes["play_ok"] = ok
    notes["play_downloads_apps"] = dl_ok
    notes["play_reports_bucket"] = bool(os.environ.get("PLAY_REPORTS_BUCKET"))

# ---------- RevenueCat ----------
def revenuecat_fetch():
    key = os.environ.get("REVENUECAT_DEV_KEY") or ""
    notes["rc_key_present"] = bool(key)
    if not key: return None
    H = {"Authorization": "Bearer " + key}
    projects, url = [], "https://api.revenuecat.com/v2/projects?limit=100"
    while url:
        s, d = http("GET", url, H)
        if s != 200: raise RuntimeError(f"rc projects {s}")
        projects += d.get("items", []); url = d.get("next_page")
        if url and not url.startswith("http"): url = "https://api.revenuecat.com" + url
    notes["rc_projects"] = len(projects)
    proj_apps, discovered = {}, set()
    for proj in projects:
        pid = proj["id"]
        s, d = http("GET", f"https://api.revenuecat.com/v2/projects/{pid}/apps?limit=100", H)
        if s != 200: continue
        refs = []
        for a in d.get("items", []):
            ref = (a.get("app_store") or {}).get("bundle_id") or \
                  (a.get("play_store") or {}).get("package_name") or ""
            if ref: refs.append(ref)
            if ref.startswith("com.roidnet."): discovered.add(ref)
        proj_apps[pid] = refs
    return dict(H=H, projects=projects, proj_apps=proj_apps, discovered=discovered)

def revenuecat_emit(out, APPS, f):
    if f is None:
        for app_id, _ in APPS:
            out[app_id]["readings"].append(reading("RevenueCat", "revenuecat",
                "revenuecat-overview", error="unavailable"))
        return
    pkg2app = {p: a for a, p in APPS}
    norm2app = {norm(p): a for a, p in APPS}
    for proj in f["projects"]:
        pid = proj["id"]
        matched = set()
        for ref in f["proj_apps"].get(pid, []):
            if ref in pkg2app: matched.add(pkg2app[ref])
            elif norm(ref) in norm2app: matched.add(norm2app[norm(ref)])
        if len(matched) != 1: continue
        app_id = matched.pop()
        if any(l["provider"] == "revenuecat" for l in out[app_id]["links"]):
            notes[f"rc_dup_{app_id}"] = pid; continue
        out[app_id]["links"].append(dict(provider="revenuecat", account_id="revenuecat",
            external_id=pid, platform="all", scope="app", status="confirmed",
            evidence="rc project apps bundle/package match, single app",
            verified_at=NOW))
        s, d = http("GET", f"https://api.revenuecat.com/v2/projects/{pid}/metrics/overview", f["H"])
        metrics = [dict(id=m["id"], value=m["value"], unit=str(m.get("unit") or ""),
                        period=str(m.get("period") or ""))
                   for m in (d or {}).get("metrics", [])
                   if type(m.get("value")) in (int, float)] if s == 200 else []
        out[app_id]["readings"].append(reading("RevenueCat", "revenuecat",
            "revenuecat-overview", data=dict(metrics=metrics) if metrics else None,
            error=None if metrics else "no_rows"))

def main():
    fetched = {}
    for name, fn in [("admob", admob_fetch), ("apple", apple_fetch),
                     ("revenuecat", revenuecat_fetch)]:
        try:
            fetched[name] = fn(); notes[name + "_fetch"] = "ok"
        except Exception as e:
            fetched[name] = None; notes[name + "_fetch"] = f"failed:{type(e).__name__}"
    discovered = set()
    for f in fetched.values():
        if f: discovered |= f.get("discovered") or set()
    seed = SEED + load_seed_file()
    APPS, dropped = derive_apps(seed, discovered)
    notes["apps_seed"] = len({a for a, _ in seed})
    notes["apps_discovered_packages"] = len(discovered)
    notes["apps_total"] = len(APPS)
    notes["apps_dropped_collision"] = dropped
    out = {a: dict(app_id=a, package=p, bundle=p, links=[], readings=[])
           for a, p in APPS}
    emitters = [("admob", lambda: admob_emit(out, APPS, fetched["admob"])
                 if fetched["admob"] else None),
                ("apple", lambda: apple_emit(out, APPS, fetched["apple"])
                 if fetched["apple"] else None),
                ("play", lambda: play_emit(out, APPS)),
                ("revenuecat", lambda: revenuecat_emit(out, APPS, fetched["revenuecat"]))]
    for name, fn in emitters:
        try:
            fn(); notes[name] = "ok"
        except Exception as e:
            notes[name] = f"failed:{type(e).__name__}"
    payload = dict(period=PERIOD, collected_at=NOW, notes=notes,
                   apps=[out[a] for a, _ in APPS])
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    pub = serialization.load_pem_public_key(PUBKEY.encode())
    aes = AESGCM.generate_key(256); nonce = os.urandom(12)
    ct = AESGCM(aes).encrypt(nonce, json.dumps(payload).encode(), None)
    enc = dict(key=base64.b64encode(pub.encrypt(aes, padding.OAEP(
                   mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(),
                   label=None))).decode(),
               nonce=base64.b64encode(nonce).decode(),
               ct=base64.b64encode(ct).decode())
    open("factory-payload.enc.json", "w").write(json.dumps(enc))
    counts = {p: sum(1 for a in payload["apps"] for l in a["links"]
                     if l["provider"] == p and l.get("status") == "confirmed")
              for p in ("play", "apple", "admob", "revenuecat")}
    print("FACTORY_COLLECT", json.dumps(dict(notes=notes, links=counts)))

if __name__ == "__main__":
    main()
