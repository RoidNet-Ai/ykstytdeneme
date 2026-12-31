"""Guarded Play listing fix for com.roidnet.realestateprep only.

Google policy rejection 2026-12-31: Misleading Claims / Missing Source Link
for Government Information. Adds official .gov source links next to each
named agency and a visible not-a-government-entity disclaimer to the en-US
full description, keeping all other listing text intact.
Modes: inspect (read-only) | apply (edit + validate + commit + read-back).
"""
import json, os, re, sys, urllib.error, urllib.parse, urllib.request
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq

PKG = "com.roidnet.realestateprep"
MODE = os.environ.get("MODE", "inspect")
assert MODE in ("inspect", "apply"), MODE

creds = service_account.Credentials.from_service_account_info(
    json.loads(os.environ["PLAY_SA_JSON"]),
    scopes=["https://www.googleapis.com/auth/androidpublisher"])
creds.refresh(GReq())
H = {"Authorization": "Bearer " + creds.token, "Content-Type": "application/json"}
API = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/" + urllib.parse.quote(PKG)

def call(method, url, body=None):
    r = urllib.request.Request(url, method=method, headers=H,
                               data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            raw = resp.read().decode()
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode("utf-8", "replace")[:2000]}

DISCLAIMER = ("This app does not represent a government entity and is not "
              "affiliated with any government agency.")
AGENCIES = [
    (r"\bHUD\b", "https://www.hud.gov"),
    (r"Department of Justice", "https://www.justice.gov"),
    (r"\bEPA\b", "https://www.epa.gov"),
    (r"\bCFPB\b", "https://www.consumerfinance.gov"),
]

def transform(full):
    out = full
    for pattern, url in AGENCIES:
        if url in out:
            print("LINK_ALREADY_PRESENT", url)
            continue
        m = re.search(pattern, out)
        assert m, f"agency not found for {url}"
        out = out[:m.end()] + f" ({url})" + out[m.end():]
        print("LINK_INSERTED", url, "after", m.group(0))
    if DISCLAIMER not in out:
        parts = out.split("\n\n", 1)
        if len(parts) == 2:
            out = parts[0] + "\n\n" + DISCLAIMER + "\n\n" + parts[1]
        else:
            out = DISCLAIMER + "\n\n" + out
        print("DISCLAIMER_INSERTED")
    else:
        print("DISCLAIMER_ALREADY_PRESENT")
    return out

def read_listing(eid):
    st, d = call("GET", f"{API}/edits/{eid}/listings")
    assert st == 200, d
    listings = d.get("listings") or []
    print("LISTING_LANGUAGES", [x.get("language") for x in listings])
    for x in listings:
        if x.get("language") == "en-US":
            return x
    raise AssertionError("en-US listing missing")

def show(tag, item):
    full = item.get("fullDescription") or ""
    print(tag, "title=", item.get("title"))
    print(tag, "short=", item.get("shortDescription"))
    print(tag, "full_len=", len(full))
    print(tag + "_FULL_BEGIN")
    print(full)
    print(tag + "_FULL_END")
    return full

st, edit = call("POST", API + "/edits", {})
print("EDIT_CREATE", st)
assert st == 200, edit
eid = edit["id"]

if MODE == "inspect":
    item = read_listing(eid)
    show("INSPECT", item)
    st, tracks = call("GET", f"{API}/edits/{eid}/tracks")
    print("TRACKS", st, json.dumps(tracks)[:3000])
    st, _ = call("DELETE", f"{API}/edits/{eid}")
    print("EDIT_DELETED", st)
    sys.exit(0)

# apply
item = read_listing(eid)
before = show("BEFORE", item)
after = transform(before)
print("AFTER_LEN", len(after), "BEFORE_LEN", len(before))
assert len(after) <= 4000
body = {"language": "en-US", "title": item.get("title"),
        "shortDescription": item.get("shortDescription"),
        "fullDescription": after}
st, d = call("PUT", f"{API}/edits/{eid}/listings/en-US", body)
print("LISTING_PUT", st, d if st != 200 else "ok")
assert st == 200, d
st, d = call("POST", f"{API}/edits/{eid}:validate", {})
print("VALIDATE", st, json.dumps(d)[:2000] if st != 200 else "ok")
# Validate itself refuses when Google will not auto-send (observed
# 2026-12-31 run 52909575086); that is not fatal to saving the edit.

st, d = call("POST", f"{API}/edits/{eid}:commit?changesNotSentForReview=false", {})
print("COMMIT_SEND_FOR_REVIEW", st, json.dumps(d)[:2000])
sent = (st == 200)
if not sent:
    print("COMMIT_SEND_REFUSED_TRYING_NOT_SENT")
    st2, d2 = call("POST", f"{API}/edits/{eid}:commit?changesNotSentForReview=true", {})
    print("COMMIT_NOT_SENT", st2, json.dumps(d2)[:2000])
    assert st2 == 200, d2
    # One explicit pending-send attempt in a fresh empty edit (the fleet
    # play_pending_send pattern): sends the saved changes if Google allows.
    st3, edit3 = call("POST", API + "/edits", {})
    print("PENDING_SEND_EDIT", st3)
    if st3 == 200:
        eid3 = edit3["id"]
        st4, d4 = call("POST", f"{API}/edits/{eid3}:commit?changesNotSentForReview=false", {})
        print("PENDING_SEND_COMMIT", st4, json.dumps(d4)[:2000])
        sent = (st4 == 200)
        if not sent:
            st5, _ = call("DELETE", f"{API}/edits/{eid3}")
            print("PENDING_SEND_EDIT_DELETED", st5)
print("SENT_FOR_REVIEW", sent)

# Independent read-back in a fresh edit.
st, edit2 = call("POST", API + "/edits", {})
assert st == 200, edit2
eid2 = edit2["id"]
item2 = read_listing(eid2)
full2 = show("READBACK", item2)
checks = {
    "hud_link": "https://www.hud.gov" in full2,
    "doj_link": "https://www.justice.gov" in full2,
    "epa_link": "https://www.epa.gov" in full2,
    "cfpb_link": "https://www.consumerfinance.gov" in full2,
    "disclaimer": DISCLAIMER in full2,
    "title_unchanged": item2.get("title") == item.get("title"),
    "short_unchanged": item2.get("shortDescription") == item.get("shortDescription"),
}
print("READBACK_CHECKS", json.dumps(checks))
st, _ = call("DELETE", f"{API}/edits/{eid2}")
print("READBACK_EDIT_DELETED", st)
assert all(checks.values()), checks
print("DONE sent_for_review=", sent)
