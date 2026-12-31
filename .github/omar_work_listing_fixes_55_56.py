"""Guarded Play listing fix for omar2-audit #55 (visualschedule: missing
support line + discount-offer disclosure) and #56 (sleepresetcoach: missing
privacy/terms lines). Audit prints live tails. Apply appends only missing
lines, explicit send, independent read-back. Our apps only, exact packages."""
import json, os, sys, urllib.error, urllib.parse, urllib.request
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq
mode = sys.argv[1]; assert mode in ("audit", "apply")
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
            raw = resp.read().decode(); return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode("utf-8", "replace")[:1000]}
def api(pkg): return "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/" + urllib.parse.quote(pkg)
def listings(pkg):
    st, edit = call("POST", api(pkg) + "/edits", {}); assert st == 200, edit
    eid = edit["id"]
    st, lst = call("GET", f"{api(pkg)}/edits/{eid}/listings"); assert st == 200, lst
    return eid, lst.get("listings") or []
PRIV = "https://roidnet.com/links/app-privacy.html"
TERMS = "https://roidnet.com/links/app-terms.html"
def fix_visual(lang, full):
    add = []
    if "info@roidnet.com" not in full:
        add.append("للدعم والاستفسار: info@roidnet.com" if lang.startswith("ar") else "Support: info@roidnet.com")
    if lang.startswith("ar"):
        if "أغلقت العرض الأول" not in full:
            add.append("قد يظهر عرض مخفّض إذا أغلقت العرض الأول، وهو يفتح محتوى Pro نفسه تمامًا.")
    else:
        if "close the first offer" not in full:
            add.append("A discounted offer may appear if you close the first offer. It unlocks exactly the same Pro content.")
    return (full.rstrip() + "\n\n" + "\n".join(add) if add else full), add
def fix_sleep(lang, full):
    # en-US is 3935/4000: shorten the closing CTA (same meaning, simpler)
    # and the support label so the two labeled links fit.
    full = full.replace(
        "Download Sleep Reset, set your first sleep window tonight, and let your own sleep diary decide the next small change, one week at a time.",
        "Download Sleep Reset and set your first sleep window tonight.")
    full = full.replace("For support and inquiries: info@roidnet.com",
                        "Support: info@roidnet.com")
    add = []
    if PRIV not in full:
        add.append(("سياسة الخصوصية: " if lang.startswith("ar") else "Privacy Policy: ") + PRIV)
    if TERMS not in full:
        add.append(("الشروط والأحكام: " if lang.startswith("ar") else "Terms of Use: ") + TERMS)
    return (full.rstrip() + "\n\n" + "\n".join(add) if add else full), add
JOBS = [("com.roidnet.visualschedule", fix_visual),
        ("com.roidnet.sleepresetcoach", fix_sleep)]
for pkg, fixer in JOBS:
    eid, items = listings(pkg); changed = []
    print("PKG", pkg, "locales", [x.get("language") for x in items])
    for it in items:
        full = it.get("fullDescription") or ""
        new, added = fixer(it["language"], full)
        print("LOCALE", it.get("language"), "full_len", len(full), "added", added)
        print("TAIL", repr(full[-400:]))
        print("NEW_LEN", pkg, it["language"], len(new))
        if mode == "apply":
            assert len(new) <= 4000, (pkg, it["language"], len(new))
        if mode == "apply" and new != full:
            body = {"language": it["language"], "title": it.get("title"),
                    "shortDescription": it.get("shortDescription"), "fullDescription": new}
            st, d = call("PUT", f"{api(pkg)}/edits/{eid}/listings/{it['language']}", body)
            print("PUT", it["language"], st); assert st == 200, d
            changed.append(it["language"])
    if mode == "audit":
        st, _ = call("DELETE", f"{api(pkg)}/edits/{eid}"); print("AUDIT_EDIT_DELETED", pkg, st); continue
    print("CHANGED", pkg, changed)
    if not changed:
        st, _ = call("DELETE", f"{api(pkg)}/edits/{eid}"); print("NOCHANGE_DELETED", pkg, st); continue
    st, d = call("POST", f"{api(pkg)}/edits/{eid}:validate", {})
    print("VALIDATE", pkg, st); assert st == 200, d
    st, d = call("POST", f"{api(pkg)}/edits/{eid}:commit?changesNotSentForReview=false", {})
    print("COMMIT_SEND", pkg, st, json.dumps(d, ensure_ascii=False)[:500]); assert st == 200, d
    eid2, items2 = listings(pkg)
    for it in items2:
        full = it.get("fullDescription") or ""
        print("READBACK", pkg, it.get("language"), "len", len(full), "tail", repr(full[-400:]))
        if pkg.endswith("visualschedule"):
            assert "info@roidnet.com" in full, it["language"]
        else:
            assert PRIV in full and TERMS in full, it["language"]
    st, _ = call("DELETE", f"{api(pkg)}/edits/{eid2}"); print("READBACK_EDIT_DELETED", pkg, st)
print("DONE_OK")
