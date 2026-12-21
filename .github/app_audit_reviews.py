"""Read-only Play reviews for one package: star counts + negative texts. No writes."""
import json, os, sys, urllib.error, urllib.parse, urllib.request, collections, datetime
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq
pkg = sys.argv[1]
creds = service_account.Credentials.from_service_account_info(
    json.loads(os.environ["PLAY_SA_JSON"]),
    scopes=["https://www.googleapis.com/auth/androidpublisher"])
creds.refresh(GReq())
H = {"Authorization": "Bearer " + creds.token}
rows, token = [], None
for page in range(10):
    url = ("https://androidpublisher.googleapis.com/androidpublisher/v3/applications/"
           + urllib.parse.quote(pkg) + "/reviews?maxResults=100")
    if token: url += "&token=" + urllib.parse.quote(token)
    r = urllib.request.Request(url, headers=H)
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            d = json.loads(resp.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        print("REVIEWS_HTTP", e.code, e.read().decode("utf-8","replace")[:500]); sys.exit(1)
    for rv in d.get("reviews") or []:
        user = next((c.get("userComment") for c in rv.get("comments") or [] if c.get("userComment")), None)
        if not user: continue
        ts = int(((user.get("lastModified") or {}).get("seconds")) or 0)
        rows.append(dict(stars=user.get("starRating"), text=(user.get("text") or "").strip(),
                         at=ts, lang=user.get("reviewerLanguage"), version=user.get("appVersionName")))
    token = (d.get("tokenPagination") or {}).get("nextPageToken")
    if not token: break
rows.sort(key=lambda x: x["at"], reverse=True)
print("REVIEWS_PACKAGE", pkg)
print("REVIEWS_TOTAL_RETURNED", len(rows))
print("REVIEWS_STARS", dict(sorted(collections.Counter(r["stars"] for r in rows).items())))
if rows:
    print("REVIEWS_RANGE", datetime.datetime.utcfromtimestamp(rows[-1]["at"]).date(), datetime.datetime.utcfromtimestamp(rows[0]["at"]).date())
neg = [r for r in rows if (r["stars"] or 5) <= 3]
print("REVIEWS_NEGATIVE", len(neg))
for r in neg[:60]:
    date = datetime.datetime.utcfromtimestamp(r["at"]).date() if r["at"] else "-"
    print("NEG", r["stars"], date, r["lang"], r["version"], "|", r["text"][:400].replace("\n"," "))

# --- Store listing audit (read-only edit, deleted after) ---
API = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/" + urllib.parse.quote(pkg)
def call(method, url):
    r = urllib.request.Request(url, method=method, headers={**H, "Content-Type": "application/json"},
                               data=b"{}" if method == "POST" else None)
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return resp.status, json.loads(resp.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode("utf-8","replace")[:300]}
st, edit = call("POST", API + "/edits")
print("LISTING_EDIT", st)
if st == 200:
    eid = edit["id"]
    st, det = call("GET", f"{API}/edits/{eid}/details")
    print("LISTING_DETAILS", st, json.dumps(det, ensure_ascii=False)[:800])
    st, lst = call("GET", f"{API}/edits/{eid}/listings")
    for item in (lst.get("listings") or []):
        print("LISTING", item.get("language"), "| title:", item.get("title"),
              "| short:", (item.get("shortDescription") or "")[:120],
              "| full_len:", len(item.get("fullDescription") or ""))
        for typ in ["icon", "featureGraphic", "phoneScreenshots", "sevenInchScreenshots", "tenInchScreenshots"]:
            st2, imgs = call("GET", f"{API}/edits/{eid}/listings/{item.get('language')}/{typ}")
            arr = imgs.get("images") or []
            print("IMAGES", item.get("language"), typ, len(arr), [i.get("url") for i in arr][:3])
    st, _ = call("DELETE", f"{API}/edits/{eid}")
    print("LISTING_EDIT_DELETED", st)
