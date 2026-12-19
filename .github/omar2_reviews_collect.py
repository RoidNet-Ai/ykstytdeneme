"""Collect store reviews for the board: Play (read) today, Apple once the key allows it.

Writes reviews.enc.json (AES-GCM with OMAR2_BOARD_KEY) as an artifact. Read-only.
"""
import base64, json, os, time, urllib.error, urllib.parse, urllib.request

from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq

SCOPE = "https://www.googleapis.com/auth/androidpublisher"
API = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/"
WINDOW_DAYS = 30
ONLY = [p for p in (os.environ.get("REVIEWS_ONLY") or "").split(",") if p]


def log(m):
    print("REVIEWS", m, flush=True)


creds = service_account.Credentials.from_service_account_info(
    json.loads(os.environ["PLAY_SA_JSON"]), scopes=[SCOPE])
creds.refresh(GReq())
H = {"Authorization": "Bearer " + creds.token}


def get(url):
    req = urllib.request.Request(url, headers=H)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return e.code, None
    except Exception:
        return 0, None


pkgs = [p.strip() for p in open(".github/omar2_reviews_apps.txt").read().split() if p.strip()]
if ONLY:
    pkgs = ONLY
names = {}
try:
    names = json.load(open(".github/omar2_reviews_names.json"))
except Exception:
    pass

cutoff = time.time() - WINDOW_DAYS * 86400
apps, total, unanswered_all, stars_all = [], 0, 0, []
for i, pkg in enumerate(pkgs):
    st, d = get(API + urllib.parse.quote(pkg) + "/reviews?maxResults=100")
    if st != 200 or not d:
        log(f"{pkg} -> {st}")
        continue
    rows = []
    for rv in (d.get("reviews") or []):
        cmts = rv.get("comments") or []
        user = next((c.get("userComment") for c in cmts if c.get("userComment")), None)
        if not user:
            continue
        ts = ((user.get("lastModified") or {}).get("seconds")) or ((user.get("reviewSubmittedTimeMillis") or 0) / 1000)
        try:
            ts = float(ts or 0)
        except Exception:
            ts = 0.0
        dev = next((c.get("developerComment") for c in cmts if c.get("developerComment")), None)
        answered = dev is not None
        rows.append(dict(rid=rv.get("reviewId"), text=(user.get("text") or "")[:600], stars=user.get("starRating"),
                         at=int(ts), answered=answered,
                         reply=((dev or {}).get("text") or "")[:800] or None,
                         replied_at=int(((dev or {}).get("lastModified") or {}).get("seconds") or 0) or None,
                         lang=user.get("reviewerLanguage"), version=user.get("appVersionName")))
    if not rows:
        continue
    rows.sort(key=lambda x: x["at"], reverse=True)
    un = sum(1 for x in rows if not x["answered"])
    st_avg = [x["stars"] for x in rows if x.get("stars")]
    apps.append(dict(package=pkg, name=names.get(pkg) or pkg, total=len(rows), unanswered=un,
                     avg=(sum(st_avg) / len(st_avg) if st_avg else None), reviews=rows[:20]))
    total += len(rows)
    unanswered_all += un
    stars_all += st_avg
    if i % 10 == 0:
        log(f"{i + 1}/{len(pkgs)}")

out = dict(generated_at=int(time.time() * 1000), window_days=WINDOW_DAYS,
           totals=dict(reviews=total, unanswered=unanswered_all,
                       avg=(sum(stars_all) / len(stars_all) if stars_all else None),
                       apps=len(apps)),
           apps=sorted(apps, key=lambda a: (-a["unanswered"], -(a["total"]))))
raw = json.dumps(out, ensure_ascii=False).encode()
key = bytes.fromhex(os.environ["OMAR2_BOARD_KEY"])
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
nonce = os.urandom(12)
ct = AESGCM(key).encrypt(nonce, raw, None)
open("reviews.enc.json", "w").write(json.dumps(dict(
    v=1, nonce=base64.b64encode(nonce).decode(), ct=base64.b64encode(ct).decode())))
log(json.dumps(out["totals"], ensure_ascii=False))
