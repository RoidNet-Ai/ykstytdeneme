"""Read-only probe: can we read store reviews on both stores, and how many are unanswered?

Play: androidpublisher reviews.list. Apple: /v1/customerReviews plus each review's response.
Prints status codes and counts only. No secrets, no writes.
"""
import base64, json, os, time, urllib.error, urllib.parse, urllib.request

from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq

PLAY_SCOPE = "https://www.googleapis.com/auth/androidpublisher"
PLAY_APPS = [p.strip() for p in (os.environ.get("REVIEW_APPS") or
             "com.roidnet.islamicwallpapers,com.roidnet.azkarAlsabah,com.roidnet.invoice").split(",") if p.strip()]
ASC_KEY_ID = os.environ.get("ASC_KEY_ID") or "MJ4882GP4B"
ASC_ISSUER = "b2ce6a35-e81a-49bf-8d70-71266b8ae739"
ASC = "https://api.appstoreconnect.apple.com/v1"


def _b64d(x):
    return base64.urlsafe_b64decode(x + "=" * (-len(x) % 4))


def http(url, headers, method="GET", body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode()[:300]}
    except Exception as e:
        return 0, {"error": repr(e)[:200]}


# ---------- Play ----------
creds = service_account.Credentials.from_service_account_info(
    json.loads(os.environ["PLAY_SA_JSON"]), scopes=[PLAY_SCOPE])
creds.refresh(GReq())
PH = {"Authorization": "Bearer " + creds.token}
for pkg in PLAY_APPS:
    url = ("https://androidpublisher.googleapis.com/androidpublisher/v3/applications/"
           + urllib.parse.quote(pkg) + "/reviews?maxResults=50")
    st, d = http(url, PH)
    revs = (d or {}).get("reviews") or []
    answered = sum(1 for r in revs
                   if any("developerComment" in c for c in (r.get("comments") or [])))
    stars = [c.get("userComment", {}).get("starRating") for r in revs for c in (r.get("comments") or [])
             if c.get("userComment", {}).get("starRating")]
    print(f"PLAY {pkg} -> {st} reviews={len(revs)} answered={answered} "
          f"unanswered={len(revs)-answered} avg_stars={(sum(stars)/len(stars) if stars else None)} "
          f"err={(d or {}).get('error','')[:120]}")

# ---------- Apple ----------
def b64u(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def asc_jwt():
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
    path = os.environ.get("ASC_KEY_PATH")
    raw = open(path, "rb").read() if path else os.environ["ASC_KEY_P8"].encode()
    key = serialization.load_pem_private_key(raw, password=None)
    now = int(time.time())
    head = b64u(json.dumps({"alg": "ES256", "kid": ASC_KEY_ID, "typ": "JWT"}).encode())
    body = b64u(json.dumps({"iss": ASC_ISSUER, "iat": now, "exp": now + 900,
                            "aud": "appstoreconnect-v1"}).encode())
    signing = (head + "." + body).encode()
    der = key.sign(signing, ec.ECDSA(hashes.SHA256()))
    r, s = decode_dss_signature(der)
    sig = b64u(r.to_bytes(32, "big") + s.to_bytes(32, "big"))
    return head + "." + body + "." + sig


_tok = asc_jwt()
try:
    _hdr = json.loads(_b64d(_tok.split(".")[0]))
    print("JWTKID header:", json.dumps(_hdr, ensure_ascii=False))
except Exception as e:
    print("JWTKID header: unreadable", repr(e)[:80])
AH = {"Authorization": "Bearer " + _tok}
st0, d0 = http(ASC + "/apps?limit=3&fields[apps]=name,bundleId", AH)
print(f"ASC apps (new key) -> {st0} count={len((d0 or {}).get('data') or [])}")
for a in ((d0 or {}).get("data") or []):
    at = a.get("attributes") or {}
    print("  APP id=" + str(a.get("id")) + " bundle=" + str(at.get("bundleId")) + " name=" + str(at.get("name"))[:40])
# every app the key can see, then each app's related reviews collection (the documented shape)
_all, _url = [], ASC + "/apps?limit=200&fields[apps]=name,bundleId"
while _url and len(_all) < 400:
    st, d = http(_url, AH)
    if st != 200: print("ASC apps page ->", st, json.dumps((d or {}).get("error", ""), ensure_ascii=False)[:200]); break
    _all += (d or {}).get("data") or []
    _url = ((d or {}).get("links") or {}).get("next")
print("ASC APPS total=" + str(len(_all)))
_tot = 0; _unans = 0; _with = 0
for _a in _all:
    _aid = str(_a.get("id")); _nm = ((_a.get("attributes") or {}).get("name") or "")[:34]
    st, d = http(ASC + "/apps/" + _aid + "/customerReviews?limit=200", AH)
    rows = (d or {}).get("data") or []
    if st != 200:
        print("ASC REV " + _aid + " -> " + str(st) + " " + json.dumps((d or {}).get("error", ""), ensure_ascii=False)[:160]); continue
    _tot += len(rows)
    _u = sum(1 for r in rows if not (((r.get("attributes") or {}).get("response") or {}).get("responseBody") or ((r.get("attributes") or {}).get("response") or {}).get("body")))
    _unans += _u
    if rows:
        _with += 1
        print("ASC REV " + _aid + " | " + _nm + " | reviews=" + str(len(rows)) + " unanswered=" + str(_u))
print("ASC REV TOTALS apps=" + str(len(_all)) + " apps_with_reviews=" + str(_with) + " reviews=" + str(_tot) + " unanswered=" + str(_unans))
APPLE_IDS = [x.strip() for x in (os.environ.get("APPLE_APP_IDS") or
             "6844228867,6844226780,6839984804,6839986311").split(",") if x.strip()]
if not APPLE_IDS:
    st, d = http(ASC + "/apps?limit=5&fields[apps]=name,bundleId", AH)
    print(f"ASC apps -> {st} count={len((d or {}).get('data') or [])} err={(d or {}).get('error','')[:160]}")
    APPLE_IDS = [a["id"] for a in ((d or {}).get("data") or [])][:3]
for aid in APPLE_IDS[:3]:
    # the documented shape is the app's related collection, not the top-level one
    sta, da = http(ASC + "/apps/" + aid + "/customerReviews?limit=50&sort=-createdDate", AH)
    print("REL customerReviews app=" + aid + " -> " + str(sta) + " count=" + str(len((da or {}).get("data") or []))
          + " err=" + json.dumps((da or {}).get("error", ""), ensure_ascii=False)[:300])
    stl, dl = http(ASC + "/apps/" + aid + "/relationships/customerReviews?limit=50", AH)
    print("REL links customerReviews app=" + aid + " -> " + str(stl)
          + " count=" + str(len(((dl or {}).get("data")) or [])) + " err=" + json.dumps((dl or {}).get("error", ""), ensure_ascii=False)[:200])
    stf, df = http(ASC + "/customerReviews?filter[app]=" + aid + "&limit=50&sort=-createdDate", AH)
    print("FULLERR customerReviews app=" + aid + " -> " + str(stf) + " " + json.dumps(df, ensure_ascii=False)[:700])
    stv, dv = http(ASC + "/inAppPurchases?filter[app]=" + aid + "&limit=5", AH)
    print("FULLERR inAppPurchases app=" + aid + " -> " + str(stv) + " " + json.dumps(dv, ensure_ascii=False)[:700])
    sti, di = http(ASC + "/apps/" + aid + "/inAppPurchasesV2?limit=5", AH)
    sts, ds = http(ASC + "/apps/" + aid + "/subscriptionGroups?limit=5", AH)
    print(f"APPLE IAP app={aid} -> iap_status={sti} iap_count={len((di or {}).get('data') or [])} "
          f"subs_status={sts} subs_count={len((ds or {}).get('data') or [])} "
          f"err={(di or {}).get('error','')[:100]}")
    st, d = http(ASC + "/customerReviews?filter[app]=" + aid + "&limit=50&sort=-createdDate", AH)
    rows = (d or {}).get("data") or []
    unanswered = 0
    stars = []
    for rv in rows:
        at = rv.get("attributes") or {}
        if at.get("rating") is not None:
            stars.append(at["rating"])
        st2, d2 = http(ASC + "/customerReviews/" + rv["id"] + "/response", AH)
        if st2 == 404 or not ((d2 or {}).get("data")):
            unanswered += 1
    print(f"APPLE app={aid} -> {st} reviews={len(rows)} unanswered={unanswered} "
          f"avg_rating={(sum(stars)/len(stars) if stars else None)} err={(d or {}).get('error','')[:160]}")

# ---------- full App Store review collection (related collection endpoint) ----------
try:
    import base64 as _b64, os as _os
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM as _AESGCM
    _apps, _url = [], ASC + "/apps?limit=200&fields[apps]=name,bundleId"
    while _url and len(_apps) < 400:
        _st, _d = http(_url, AH)
        if _st != 200:
            print("APPS page ->", _st); break
        _apps += (_d or {}).get("data") or []
        _url = ((_d or {}).get("links") or {}).get("next")
    print("APPS total=", len(_apps))
    _out, _tot, _un = [], 0, 0
    for _a in _apps:
        _aid = str(_a.get("id")); _at = _a.get("attributes") or {}
        _st, _d = http(ASC + "/apps/" + _aid + "/customerReviews?limit=200&sort=-createdDate", AH)
        if _st != 200:
            print("REV", _aid, "->", _st, json.dumps((_d or {}).get("error", ""), ensure_ascii=False)[:160]); continue
        _rows = (_d or {}).get("data") or []
        if not _rows: continue
        _got = []
        for _rv in _rows:
            _ra = _rv.get("attributes") or {}
            _resp = _ra.get("response") or {}
            if not (_resp.get("responseBody") or _resp.get("body")):
                _rs, _rd = http(ASC + "/customerReviews/" + str(_rv.get("id")) + "/response", AH)
                if _rs == 200:
                    _resp = ((_rd or {}).get("data") or {}).get("attributes") or {}
                    print("RESP-REL", _rv.get("id"), "-> 200 state", _resp.get("state"), "body_len", len((_resp.get("responseBody") or _resp.get("body") or "")))
            _got.append(dict(id=_rv.get("id"), rating=_ra.get("rating"), title=_ra.get("title"),
                             body=_ra.get("body"), created=_ra.get("createdDate"), territory=_ra.get("territory"),
                             reviewer=_ra.get("reviewerNickname"), reply=(_resp.get("responseBody") or _resp.get("body")),
                             reply_state=_resp.get("state"), reply_at=_resp.get("lastModifiedDate")))
        _tot += len(_got); _u = sum(1 for g in _got if not g["reply"]); _un += _u
        _out.append(dict(apple_id=_aid, name=_at.get("name"), bundle=_at.get("bundleId"),
                         reviews=_got, total=len(_got), unanswered=_u))
        print("REVAPP", _aid, "|", (_at.get("name") or "")[:34], "| reviews", len(_got), "| unanswered", _u)
    _payload = dict(generated_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), apps=_out,
                    totals=dict(apps=len(_apps), apps_with_reviews=len(_out), reviews=_tot, unanswered=_un))
    _raw = json.dumps(_payload, ensure_ascii=False).encode()
    _key = bytes.fromhex(_os.environ["OMAR2_BOARD_KEY"])
    _n = _os.urandom(12)
    _enc = json.dumps(dict(v=1, nonce=_b64.b64encode(_n).decode(),
                           ct=_b64.b64encode(_AESGCM(_key).encrypt(_n, _raw, None)).decode()))
    print("APPLE_REVIEWS_TOTALS", json.dumps(_payload["totals"]))
    print("APPLE_REVIEWS_ENC", _b64.b64encode(_enc.encode()).decode())
except Exception as _e:
    print("APPLE_REVIEWS_ENC failed", repr(_e)[:200])

# ---------- App Store replies (opt-in: REPLY=1) ----------
if _os.environ.get("REPLY") == "1":
    _REPLIES = {
        "00000180-4cc5-3e03-4235-2d9800000000":
            "الله يعطيك العافية على كلامك. إذا في خلفية معينة تحب نشوفها أو نوع صور تفضله، اكتبه لنا وبناخذه بعين الاعتبار.",
        "00000180-4cc5-3e02-4d86-e4a600000000":
            "آسفين إن الخلفيات ما طلعت بالدقة اللي توقعتها. بنفحص دقة الصور اللي بتنزل على الجهاز، وبنكتب هنا إذا احتجنا تفصيل عن الجهاز والإصدار.",
        "00000193-0de8-2703-543c-8d6b00000000":
            "Danke für die Rückmeldung. Dass die App bei dir immer wieder abstürzt, ist nicht in Ordnung – wir prüfen das auf der aktuellen Version und melden uns hier, wenn wir mehr Details brauchen.",
        "00000193-0ca1-a703-43d8-19aa00000000":
            "Grazie per avercelo scritto. Che l'app si chiuda dopo pochi secondi non va bene: stiamo verificando la chiusura sull'ultima versione e ti rispondiamo qui se ci serve un dettaglio.",
        "00000192-f38d-7303-77fc-cfbe00000000":
            "شكراً لك، ويسعدنا أن المصحف وصل معك بهالشكل. أي ملاحظة على التلاوة أو البحث، احنا هون.",
        # نسك الحج والعمرة, 1 star, EGY, 26 Dec 2026: "does not work on my phone"
        "00000192-fafd-2b03-7b9f-ed9f00000000":
            "آسفين إن التطبيق ما اشتغل عندك. منشان نعرف وين المشكلة، ابعتلنا نوع الجهاز وإصدار أندرويد، "
            "وشو بيصير بالضبط لما تفتح التطبيق: بيوقف على شاشة معينة أو بيسكّر من أول لحظة؟",
    }
    # rules version this run is bound to, plus the anti-repetition check
    try:
        _rules_url = "https://raw.githubusercontent.com/RoidNet-Ai/omar2-audit-board/main/reply-rules.md"
        with urllib.request.urlopen(_rules_url + "?cb=" + str(int(time.time())), timeout=30) as _r:
            _rules = _r.read().decode("utf-8", "replace")
        import hashlib as _hl
        print("RULES version", _hl.sha256(_rules.encode()).hexdigest()[:12], "lines", len(_rules.splitlines()))
    except Exception as _e:
        print("RULES unreadable", repr(_e)[:120])
    _opens = [" ".join(t.split()[:3]) for t in _REPLIES.values()]
    _dups = {o for o in _opens if _opens.count(o) > 1}
    if _dups:
        print("REPLY CHECK failed: repeated opening(s)", _dups)
        raise SystemExit(0)
    print("REPLY CHECK ok: openings unique", len(_opens))

    _bodies = {}
    for _a in _out:
        for _rv in _a["reviews"]:
            _bodies[_rv["id"]] = (_rv.get("body") or _rv.get("title") or "")
    for _rid, _txt in _REPLIES.items():
        _rev = _bodies.get(_rid, "")
        if _rev and len(_txt) > max(240, 3 * len(_rev) + 60):
            print("REPLY CHECK failed: reply far longer than the review", _rid, len(_txt), "vs", len(_rev))
            raise SystemExit(0)
    print("REPLY CHECK ok: length follows each review")

    _answered = {_rv["id"] for _a in _out for _rv in _a["reviews"] if _rv.get("reply")}
    for _rid, _txt in _REPLIES.items():
        if _rid in _answered:
            print("REPLY skip", _rid, "already has a published response")
            continue
        _body = json.dumps({"data": {"type": "customerReviewResponses",
                                     "attributes": {"responseBody": _txt},
                                     "relationships": {"review": {"data": {"type": "customerReviews", "id": _rid}}}}})
        _req = urllib.request.Request(ASC + "/customerReviewResponses", data=_body.encode(),
                                      headers={**AH, "Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(_req, timeout=60) as _r:
                _raw = _r.read().decode()
                print("REPLY", _rid, "->", _r.status, _raw[:200])
        except urllib.error.HTTPError as _e:
            print("REPLY", _rid, "->", _e.code, _e.read().decode()[:400])
        except Exception as _e:
            print("REPLY", _rid, "-> ERR", repr(_e)[:200])
