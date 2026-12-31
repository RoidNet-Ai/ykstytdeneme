"""Guarded Play listing fix for omar2-audit #50 (duplicate support line) and
#52 (draft residue at top of mileagetracker full descriptions, 4 locales).
Audit prints live heads. Apply strips only the residue/duplicate, explicit
send, independent read-back. Discount products are NOT touched: fleet rule,
shown only after first paywall closes (verified in code 2026-12-31)."""
import json, os, re, sys, urllib.error, urllib.parse, urllib.request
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
def clean_mileage(full):
    lines = full.split("\n"); i = 0; dropped = []
    while i < len(lines) and len(dropped) < 4:
        line = lines[i].strip()
        if line == "" and dropped: i += 1; continue
        if line.startswith("**"):
            dropped.append(line); i += 1; continue
        break
    if not dropped: return full, dropped
    out = "\n".join(lines[i:]).lstrip("\n")
    assert len(out) > 500 and not out.startswith("**"), out[:200]
    return out, dropped
def clean_meal(full):
    if "For support and inquiries: info@roidnet.com" in full and "\nSupport: info@roidnet.com" in full:
        return full.replace("\nSupport: info@roidnet.com", "", 1), ["duplicate support line"]
    return full, []
JOBS = [("com.roidnet.mileagetracker", clean_mileage),
        ("com.roidnet.mealplan.grocerylist", clean_meal)]
for pkg, cleaner in JOBS:
    eid, items = listings(pkg); changed = []
    print("PKG", pkg, "locales", [x.get("language") for x in items])
    for it in items:
        full = it.get("fullDescription") or ""
        new, dropped = cleaner(full)
        print("LOCALE", it.get("language"), "full_len", len(full), "dropped", dropped)
        print("HEAD", repr(full[:300]))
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
        print("READBACK", pkg, it.get("language"), "len", len(full), "head", repr(full[:160]))
        assert not full.lstrip().startswith("**"), (pkg, it.get("language"))
        if pkg.endswith("grocerylist"):
            assert full.count("info@roidnet.com") <= 1 or "Support: info@roidnet.com" not in full
    st, _ = call("DELETE", f"{api(pkg)}/edits/{eid2}"); print("READBACK_EDIT_DELETED", pkg, st)
print("DONE_OK")
