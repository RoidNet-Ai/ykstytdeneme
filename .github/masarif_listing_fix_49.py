"""Guarded Play listing/contact fix for omar2-audit #49.
Muhammad confirmed ownership 2026-12-31. Audit prints live state.
Apply: Arabic full description simple Fusha, store contact phone/email/website,
explicit send, independent read-back. No product creation: no code/binary
support is verified, so a product would be useless.
"""
import json, os, sys, urllib.error, urllib.parse, urllib.request
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq
mode = sys.argv[1]
assert mode in ("audit", "apply")
PKG = "com.roidnet.masarif.MoneyManager.SpendingTracker"
creds = service_account.Credentials.from_service_account_info(
    json.loads(os.environ["PLAY_SA_JSON"]),
    scopes=["https://www.googleapis.com/auth/androidpublisher"])
creds.refresh(GReq())
H = {"Authorization": "Bearer " + creds.token, "Content-Type": "application/json"}
def call(method, url, body=None):
    r = urllib.request.Request(url, method=method, headers=H,
        data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            raw = resp.read().decode()
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode("utf-8", "replace")[:1000]}
API = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/" + urllib.parse.quote(PKG)
def read_state():
    st, edit = call("POST", API + "/edits", {}); assert st == 200, edit
    eid = edit["id"]
    st, details = call("GET", f"{API}/edits/{eid}/details"); assert st == 200, details
    st, lst = call("GET", f"{API}/edits/{eid}/listings"); assert st == 200, lst
    st, tracks = call("GET", f"{API}/edits/{eid}/tracks"); assert st == 200, tracks
    return eid, details, lst.get("listings") or [], tracks.get("tracks") or []
def products():
    out = {}
    for kind in ("subscriptions", "oneTimeProducts"):
        st, d = call("GET", f"{API}/{kind}?pageSize=100")
        out[kind] = (st, d)
    return out

AR_FULL = """سجّل دخلك ومصاريفك اليومية في مكان واحد، وتابع ميزانية بيتك بوضوح.

ما الذي يساعدك فيه التطبيق؟
• إضافة الدخل والمصاريف وتعديلها
• تصنيف المصاريف ومتابعة كل تصنيف
• وضع ميزانية شهرية ومتابعة الصرف
• تحديد أهداف ادخار
• تنظيم الفواتير ومواعيدها

وضع المحفظة يساعدك على متابعة رصيدك، ووضع المصاريف الشهرية يساعدك على رؤية صرفك خلال الشهر.

للدعم: info@roidnet.com

شروط الاستخدام: https://roidnet.com/links/app-terms.html
سياسة الخصوصية: https://roidnet.com/links/app-privacy.html"""

eid, details, listings, tracks = read_state()
print("PKG", PKG)
print("DETAILS", json.dumps(details, ensure_ascii=False))
for t in tracks:
    print("TRACK", t.get("track"), json.dumps(t.get("releases"), ensure_ascii=False)[:1000])
for it in listings:
    print("LISTING", it.get("language"), "|TITLE|", it.get("title"), "|SHORT|", it.get("shortDescription"))
    print("FULL_START"); print(it.get("fullDescription") or ""); print("FULL_END")
for kind, (st, d) in products().items():
    print("PRODUCTS", kind, st, json.dumps(d, ensure_ascii=False)[:1000])
if mode == "audit":
    st, _ = call("DELETE", f"{API}/edits/{eid}"); print("AUDIT_EDIT_DELETED", st); sys.exit(0)

changed = []
new_details = dict(details)
new_details["contactEmail"] = "info@roidnet.com"
new_details["contactWebsite"] = "https://roidnet.com"
new_details["contactPhone"] = "+905510185488"
if new_details != details:
    st, d = call("PUT", f"{API}/edits/{eid}/details", new_details)
    print("DETAILS_PUT", st, json.dumps(d, ensure_ascii=False)[:1000]); assert st == 200, d
    changed.append("details")
for it in listings:
    if it.get("language") != "ar":
        continue
    if (it.get("fullDescription") or "") != AR_FULL:
        body = {"language": "ar", "title": it.get("title"), "shortDescription": it.get("shortDescription"), "fullDescription": AR_FULL}
        assert len(body["title"] or "") <= 30 and len(body["shortDescription"] or "") <= 80
        st, d = call("PUT", f"{API}/edits/{eid}/listings/ar", body)
        print("LISTING_PUT", st, json.dumps(d, ensure_ascii=False)[:1000]); assert st == 200, d
        changed.append("ar-full")
print("CHANGED", changed)
if not changed:
    st, _ = call("DELETE", f"{API}/edits/{eid}"); print("NOCHANGE_EDIT_DELETED", st); sys.exit(0)
st, d = call("POST", f"{API}/edits/{eid}:validate", {})
print("VALIDATE", st, d if st != 200 else ""); assert st == 200, d
st, d = call("POST", f"{API}/edits/{eid}:commit?changesNotSentForReview=false", {})
print("COMMIT_SEND_FOR_REVIEW", st, json.dumps(d, ensure_ascii=False)[:1000]); assert st == 200, d
eid2, details2, listings2, tracks2 = read_state()
print("READBACK_DETAILS", json.dumps(details2, ensure_ascii=False))
for it in listings2:
    f = it.get("fullDescription") or ""
    print("READBACK", it.get("language"), "|", it.get("title"), "| full_len", len(f),
          "| masroufati", f.count("مصروفاتي"), "| terms", "app-terms" in f, "| privacy", "app-privacy" in f)
    if it.get("language") == "ar":
        print("READBACK_AR_FULL_START"); print(f); print("READBACK_AR_FULL_END")
        assert f == AR_FULL
assert details2.get("contactPhone") == "+905510185488"
assert details2.get("contactEmail") == "info@roidnet.com"
st, _ = call("DELETE", f"{API}/edits/{eid2}"); print("READBACK_EDIT_DELETED", st)
print("DONE_OK")
