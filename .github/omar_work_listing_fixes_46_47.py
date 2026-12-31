
"""Guarded Play listing/contact fixes for Omar Work audits #46/#47 (2026-12-31).
Audit prints current details+listings. Apply does only targeted text fixes,
commits sending for review, then independent read-back."""
import json, os, sys, urllib.error, urllib.parse, urllib.request
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq
mode = sys.argv[1]
assert mode in ("audit", "apply", "rewrite")
PKGS = ["com.roidnet.islamicwhatsappstatus", "com.roidnet.ahadith.Qasera.LilAtfaal"]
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
        return e.code, {"error": e.read().decode("utf-8", "replace")[:800]}
def api(pkg):
    return "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/" + urllib.parse.quote(pkg)
def read_state(pkg):
    st, edit = call("POST", api(pkg) + "/edits", {}); assert st == 200, (pkg, edit)
    eid = edit["id"]
    st, details = call("GET", f"{api(pkg)}/edits/{eid}/details"); assert st == 200, details
    st, lst = call("GET", f"{api(pkg)}/edits/{eid}/listings"); assert st == 200, lst
    return eid, details, lst.get("listings") or []

FULLS = {
 "com.roidnet.islamicwhatsappstatus": ("حالات واتساب دينية متنوعة تشاركها بضغطة واحدة، وتعمل بدون إنترنت", """حالات واتساب دينية جاهزة للمشاركة مع الأهل والأصدقاء.

ما الذي تجده في التطبيق؟
• أدعية وأذكار
• آيات قرآنية
• حالات جمعة مباركة
• حالات حزينة
• تهنئة زواج
• حالات إسلامية متنوعة

يعمل التطبيق بدون اتصال بالإنترنت، فتجد الحالات في أي وقت وأي مكان.

واجهة بسيطة وخط واضح، وتصل إلى القسم الذي تريده بسرعة.

للأسئلة والدعم: info@roidnet.com"""),
 "com.roidnet.ahadith.Qasera.LilAtfaal": (None, """أحاديث قصيرة للحفظ تساعدك على تعلّم أحاديث النبي محمد صلى الله عليه وسلم وحفظها بخط واضح.

ما الذي تجده في التطبيق؟
• أكثر من 250 حديثًا مختارًا
• أبواب مرتبة، منها جهاد النفس والأخلاق والأحاديث القصيرة
• قراءة سهلة وخط عريض واضح
• مشاركة الحديث مع الأهل والأصدقاء

يعمل التطبيق بدون اتصال بالإنترنت، فتقرأ الأحاديث في أي وقت وأي مكان.

للدعم: info@roidnet.com"""),
}
for pkg in PKGS:
    eid, details, listings = read_state(pkg)
    print("=" * 30, pkg)
    print("DETAILS", json.dumps(details, ensure_ascii=False))
    for it in listings:
        print("LISTING", it.get("language"), "|TITLE|", it.get("title"), "|SHORT|", it.get("shortDescription"))
        print("FULL_START"); print(it.get("fullDescription") or ""); print("FULL_END")
    if mode == "audit":
        st, _ = call("DELETE", f"{api(pkg)}/edits/{eid}"); print("AUDIT_EDIT_DELETED", st); continue
    # apply targeted fixes only
    changed = []
    if pkg.endswith("ahadith.Qasera.LilAtfaal") and details.get("contactEmail") != "info@roidnet.com":
        details["contactEmail"] = "info@roidnet.com"
        st, d = call("PUT", f"{api(pkg)}/edits/{eid}/details", details)
        print("DETAILS_PUT", st, d if st != 200 else d.get("contactEmail")); assert st == 200, d
        changed.append("contactEmail")
    for it in listings:
        if it.get("language") != "ar":
            continue
        title, short, full = it.get("title") or "", it.get("shortDescription") or "", it.get("fullDescription") or ""
        orig = (title, short, full)
        if pkg.endswith("islamicwhatsappstatus"):
            title = title.replace("واتس اب", "واتساب")
            short = "حالات واتساب دينية متنوعة، مئات الحالات المتجددة بضغطة واحدة"
            full = full.replace("حالات بدون انترنت 2023", "حالات بدون انترنت")
            full = full.replace("تتضمن هذه القسم", "يتضمن هذا القسم")
            full = full.replace("ستجد هنا الحالات الأحدث لعام 2023.", "ستجد هنا أحدث الحالات.")
            full = full.replace("تتضمن هذا القسم", "يتضمن هذا القسم")
        else:
            full = full.replace("احاديث الرسول كامله", "أكثر من 250 حديثًا مختارًا")
            full = full.replace("أحاديث الرسول كاملة", "أكثر من 250 حديثًا مختارًا")
            full = full.replace("هذا الأداة", "هذه الأداة")
        if mode == "rewrite":
            new_short, new_full = FULLS[pkg]
            if new_short: short = new_short
            full = new_full
        assert len(title) <= 30 and len(short) <= 80, (title, short)
        if (title, short, full) != orig:
            body = {"language": "ar", "title": title, "shortDescription": short, "fullDescription": full}
            st, d = call("PUT", f"{api(pkg)}/edits/{eid}/listings/ar", body)
            print("LISTING_PUT", st, d.get("title") if st == 200 else d); assert st == 200, d
            changed.append("ar-listing")
    print("CHANGED", pkg, changed)
    if not changed:
        st, _ = call("DELETE", f"{api(pkg)}/edits/{eid}"); print("NOCHANGE_EDIT_DELETED", st); continue
    st, d = call("POST", f"{api(pkg)}/edits/{eid}:validate", {})
    print("VALIDATE", st, d if st != 200 else ""); assert st == 200, d
    st, d = call("POST", f"{api(pkg)}/edits/{eid}:commit?changesNotSentForReview=false", {})
    print("COMMIT_SEND_FOR_REVIEW", st, d if st != 200 else d.get("id")); assert st == 200, d
    eid2, details2, listings2 = read_state(pkg)
    print("READBACK_EMAIL", details2.get("contactEmail"))
    for it in listings2:
        f = it.get("fullDescription") or ""
        print("READBACK", it.get("language"), "|", it.get("title"), "|", it.get("shortDescription"),
              "| has2023", "2023" in f, "| has_kamela", "كامله" in f, "| full_len", len(f))
    st, _ = call("DELETE", f"{api(pkg)}/edits/{eid2}"); print("READBACK_EDIT_DELETED", st)
